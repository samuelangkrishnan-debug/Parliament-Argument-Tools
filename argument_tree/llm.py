"""Provider-agnostic LLM client.

One interface for Anthropic, OpenAI and Gemini, plus:
- an on-disk cache, so re-running an experiment costs nothing for calls already made;
- `call_json`, which parses JSON output and retries with the parse error if the model
  returns something malformed;
- a `sample` index so the same prompt can be sampled several times (for voting) while
  still being cached per sample.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import threading
import time
from pathlib import Path
from typing import Callable, Optional

import requests


class LLMError(RuntimeError):
    pass


class QuotaExhausted(LLMError):
    """The provider's daily request limit is used up. Waiting won't help today, so stop at once."""


def daily_limit(body: str) -> bool:
    """Gemini names the daily quota in its 429 error (e.g. generate_requests_per_model_per_day);
    a per-minute 429 is different and worth waiting out."""
    b = body.lower().replace("_", "").replace(" ", "")
    return "perday" in b or "requestsperday" in b


GEMINI_MAX_OUTPUT = 65536   # Gemini 3.1 Pro's maximum output, thinking included

# List prices in US dollars per million tokens (prompts up to 200K tokens). Hidden thinking is
# billed as output. Used only to report what a run cost; check against the AI Studio billing page.
PRICES = {"gemini-3.1-pro-preview": (2.00, 12.00), "gemini-3-pro-preview": (2.00, 12.00),
          "gemini-3-flash-preview": (0.50, 3.00), "gemini-3.1-flash-lite": (0.25, 1.50),
          "gemini-3.8-flash": (0.75, 3.75),       # rises to (1.50, 7.50) on 1 Jan 2027
          "gemini-3.5-flash-lite": (0.30, 2.50)}


class LLM:
    def __init__(
        self,
        provider: str,
        model: str,
        api_key: Optional[str] = None,
        cache_dir: str | Path = ".cache",
        max_tokens: int = 16000,
        timeout: int = 300,   # a high-thinking regression takes 1-3 minutes; past 5 the request is treated as hung
        fake: Optional[Callable[[str, str, int], str]] = None,
    ):
        """
        provider: "anthropic" | "openai" | "deepseek" | "gemini" | "fake"
        fake:     for tests only, a function (system, prompt, sample) -> text
        """
        self.provider = provider
        self.model = model
        self.max_tokens = max_tokens
        self.timeout = timeout
        self.fake = fake
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self.stats = {"calls": 0, "cache_hits": 0, "json_retries": 0,
                      "input_tokens": 0, "output_tokens": 0, "thinking_tokens": 0, "cost_usd": 0.0}
        self._local = threading.local()

        if provider != "fake":
            env = {"anthropic": "ANTHROPIC_API_KEY", "openai": "OPENAI_API_KEY", "deepseek": "DEEPSEEK_API_KEY",
                   "gemini": "GEMINI_API_KEY"}[provider]
            self.api_key = api_key or os.environ.get(env)
            if not self.api_key:
                raise LLMError(f"No API key: set {env} or pass api_key.")

    # ------------------------------------------------------------------ public

    quota_hit: str | None = None    # set (for every model object) once a daily limit is reached

    def call(self, system: str, prompt: str, temperature: float | None = None, sample: int = 0,
             thinking: str | None = None) -> str:
        """thinking: Gemini 3 thinking level ("low", "medium", "high"); None = the model's default (high)."""
        if thinking == "high":            # the default: same request, same cache entry as leaving it unset
            thinking = None
        key = self._cache_key(system, prompt, temperature, sample, thinking)
        path = self.cache_dir / f"{key}.json"
        if path.exists():
            with self._lock:
                self.stats["cache_hits"] += 1
            return json.loads(path.read_text())["text"]
        if LLM.quota_hit:                 # cached calls above still work; new ones would only be refused
            raise QuotaExhausted(LLM.quota_hit)

        self._local.usage = None
        text = self._call_with_backoff(system, prompt, temperature, sample, thinking)
        usage = self._local.usage
        part = path.with_suffix(f".{threading.get_ident()}.part")      # whole or not at all: another thread may be reading
        part.write_text(json.dumps({"model": self.model, "thinking": thinking, "system": system, "prompt": prompt,
                                    "text": text, "usage": usage}))
        os.replace(part, path)
        with self._lock:
            self.stats["calls"] += 1
            if usage:
                for k in ("input_tokens", "output_tokens", "thinking_tokens"):
                    self.stats[k] += usage[k]
                self.stats["cost_usd"] += usage["cost_usd"]
        return text

    def call_json(self, system: str, prompt: str, temperature: float | None = None, sample: int = 0, retries: int = 2) -> dict:
        """Call and parse a JSON object. On a parse failure, re-ask with the error appended."""
        p = prompt
        last_err = None
        for attempt in range(retries + 1):
            # attempt is folded into the sample index so a retry is not served from cache
            text = self.call(system, p, temperature, sample=sample * 100 + attempt)
            try:
                return parse_json(text)
            except ValueError as e:
                last_err = e
                with self._lock:
                    self.stats["json_retries"] += 1
                p = (
                    prompt
                    + f"\n\nYour previous reply could not be parsed as JSON ({e}). "
                    "Reply with ONE valid JSON object only, no prose, no code fences."
                )
        raise LLMError(f"Model did not return valid JSON after {retries + 1} attempts: {last_err}")

    # ----------------------------------------------------------------- private

    def _cache_key(self, system, prompt, temperature, sample, thinking=None) -> str:
        parts = [self.provider, self.model, system, prompt, temperature, sample]
        if thinking:                       # only when set, so calls cached before this setting existed still match
            parts.append(thinking)
        raw = json.dumps(parts)
        return hashlib.sha256(raw.encode()).hexdigest()[:32]

    def _call_with_backoff(self, system, prompt, temperature, sample, thinking=None) -> str:
        if self.provider == "fake":
            return self.fake(system, prompt, sample)
        delay = 2.0
        for attempt in range(6):
            try:
                if self.provider == "gemini":
                    return self._gemini(system, prompt, temperature, thinking)
                return {"anthropic": self._anthropic, "openai": self._openai, "deepseek": self._openai}[self.provider](
                    system, prompt, temperature
                )
            except requests.HTTPError as e:
                status = e.response.status_code if e.response is not None else 0
                body = e.response.text[:500] if e.response is not None else ""
                if status == 429 and daily_limit(e.response.text if e.response is not None else ""):
                    LLM.quota_hit = f"{self.provider} {self.model}: daily request limit reached"
                    raise QuotaExhausted(LLM.quota_hit) from e
                if status in (429, 500, 502, 503, 529) and attempt < 5:
                    print(f"  ({self.model}: HTTP {status}, retrying in {delay:.0f}s)", flush=True)
                    time.sleep(delay)
                    delay *= 2
                    continue
                body = e.response.text[:500] if e.response is not None else ""
                raise LLMError(f"{self.provider} HTTP {status}: {body}") from e
            except requests.RequestException as e:
                if attempt < 5:
                    why = "no answer within %ds" % self.timeout if isinstance(e, requests.Timeout) else type(e).__name__
                    print(f"  ({self.model}: {why}, retrying in {delay:.0f}s)", flush=True)
                    time.sleep(delay)
                    delay *= 2
                    continue
                raise LLMError(str(e)) from e
        raise LLMError("unreachable")

    def _anthropic(self, system, prompt, temperature) -> str:
        body = {"model": self.model, "max_tokens": self.max_tokens, "system": system,
                "messages": [{"role": "user", "content": prompt}]}
        if temperature is not None:
            body["temperature"] = temperature
        r = requests.post(
            "https://api.anthropic.com/v1/messages",
            headers={"x-api-key": self.api_key, "anthropic-version": "2023-06-01", "content-type": "application/json"},
            json=body,
            timeout=self.timeout,
        )
        r.raise_for_status()
        return "".join(b.get("text", "") for b in r.json()["content"] if b.get("type") == "text")

    def _openai(self, system, prompt, temperature) -> str:
        """OpenAI, and DeepSeek, which uses the same request format."""
        url = ("https://api.deepseek.com/chat/completions" if self.provider == "deepseek"
               else "https://api.openai.com/v1/chat/completions")
        body = {"model": self.model, "max_completion_tokens": self.max_tokens,
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}]}
        if self.provider == "deepseek":
            body["max_tokens"] = body.pop("max_completion_tokens")
        if temperature is not None:
            body["temperature"] = temperature
        r = requests.post(url, headers={"Authorization": f"Bearer {self.api_key}"}, json=body, timeout=self.timeout)
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]

    def _gemini(self, system, prompt, temperature, thinking=None) -> str:
        # Gemini 3 counts its hidden thinking against this limit, so long passages need the full budget.
        config = {"maxOutputTokens": max(self.max_tokens, GEMINI_MAX_OUTPUT)}
        if thinking:
            config["thinkingConfig"] = {"thinkingLevel": thinking}
        if temperature is not None:
            config["temperature"] = temperature
        r = requests.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent",
            params={"key": self.api_key},
            json={
                "systemInstruction": {"parts": [{"text": system}]},
                "contents": [{"role": "user", "parts": [{"text": prompt}]}],
                "generationConfig": config,
            },
            timeout=self.timeout,
        )
        r.raise_for_status()
        data = r.json()
        u = data.get("usageMetadata") or {}
        tin, tout, tthink = u.get("promptTokenCount", 0), u.get("candidatesTokenCount", 0), u.get("thoughtsTokenCount", 0)
        pin, pout = PRICES.get(self.model, (0.0, 0.0))
        self._local.usage = {"input_tokens": tin, "output_tokens": tout, "thinking_tokens": tthink,
                             "cost_usd": round((tin * pin + (tout + tthink) * pout) / 1e6, 6)}
        cand = data["candidates"][0]
        parts = cand.get("content", {}).get("parts", [])
        text = "".join(p.get("text", "") for p in parts if not p.get("thought"))
        if cand.get("finishReason") == "MAX_TOKENS":
            # cut off mid-answer: fail clearly (and don't cache it) rather than retry the same broken call
            raise LLMError("gemini hit its output limit and cut the answer off (finishReason: MAX_TOKENS)")
        if not text:
            raise LLMError(f"gemini returned no text (finishReason: {cand.get('finishReason')})")
        return text


def parse_json(text: str) -> dict:
    """Extract the first JSON object from a model reply (tolerates code fences and stray prose)."""
    t = text.strip()
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", t)
    try:
        obj = json.loads(t)
    except json.JSONDecodeError:
        start, end = t.find("{"), t.rfind("}")
        if start == -1 or end <= start:
            raise ValueError("no JSON object found")
        try:
            obj = json.loads(t[start : end + 1])
        except json.JSONDecodeError as e:
            raise ValueError(str(e))
    if not isinstance(obj, dict):
        raise ValueError("top-level JSON is not an object")
    return obj
