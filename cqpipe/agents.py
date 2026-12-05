"""Agents.

An agent = one prompt file + one model. Every call is a fresh request with no memory: the agent
only knows what is pasted into its prompt. Agents never talk to each other; the stages pass
work between them through files.

Each call is logged: the exact prompt sent and the raw reply, under <passage>/logs/.
"""

from __future__ import annotations

import json
from pathlib import Path
from string import Template

from .llm import LLM, LLMError, parse_json

ROOT = Path(__file__).resolve().parent.parent
PROMPTS = ROOT / "prompts"
AGENT_NAMES = ("points", "trees", "gaps", "terms", "splitter", "checker", "conclusion", "structure", "analyst", "writer", "baseline")
PROMPT_FILES = {
    "points": "s1a_points.md",   # Sam's pipeline, stage 1 pass 1
    "trees": "s1b_trees.md",     # Sam's pipeline, stage 1 pass 2
    "gaps": "s1c_gaps.md",       # Sam's pipeline, stage 1 pass 3: missing warrants and premises
    "terms": "s2_terms.md",      # Sam's pipeline, stage 2: unclear terms
    "splitter": "s2_split.md",   # old NLI stage 2 (superseded 5 Dec): what must be true
    "checker": "s2_check.md",    # old NLI stage 2 (superseded 5 Dec): fallback when NLI is not installed
    "conclusion": "1_conclusion.md",
    "structure": "2_structure.md",
    "analyst": "3_analyst.md",
    "writer": "4_writer.md",
    "baseline": "baseline.md",
}


class Agent:
    def __init__(self, name: str, llm: LLM, temperature: float | None = None):
        self.name = name
        self.llm = llm
        self.temperature = temperature
        text = (PROMPTS / PROMPT_FILES[name]).read_text()
        system, _, user = text.partition("=== USER ===")
        self.system = system.strip()
        self.template = Template(user.strip())

    @property
    def model(self) -> str:
        return f"{self.llm.provider}:{self.llm.model}"

    def prompt(self, **vars) -> str:
        return self.template.safe_substitute(**{k: ("" if v is None else str(v)) for k, v in vars.items()})

    def run(self, log_dir: Path | None, label: str, sample: int = 0, temperature: float | None = None,
            json_retries: int = 2, **vars) -> dict:
        """Fill the prompt, call the model, return the parsed JSON. If the reply isn't valid JSON,
        ask again (with the parse error) up to `json_retries` times."""
        temp = self.temperature if temperature is None else temperature
        prompt = self.prompt(**vars)
        p = prompt
        for attempt in range(json_retries + 1):
            reply = self.llm.call(self.system, p, temp, sample=sample * 100 + attempt)
            if log_dir is not None:
                log_dir.mkdir(parents=True, exist_ok=True)
                stem = f"{label}" + (f".json-retry{attempt}" if attempt else "")
                (log_dir / f"{stem}.prompt.txt").write_text(f"[model] {self.model}  [temperature] {temp}\n\n"
                                                           f"[system]\n{self.system}\n\n[user]\n{p}")
                (log_dir / f"{stem}.reply.txt").write_text(reply)
            try:
                return parse_json(reply)
            except ValueError as e:
                p = (prompt + f"\n\nYour previous reply could not be parsed as JSON ({e}). "
                     "Reply with ONE valid JSON object only, no prose, no code fences.")
        raise LLMError(f"{self.name}: no valid JSON after {json_retries + 1} attempts")


def load_agents(config: dict, cache_dir: str, fake=None) -> dict[str, Agent]:
    """config = {"default": {"provider": ..., "model": ..., "temperature": 0},
                 "analyst": {"model": ...}, ...}   (per-agent settings override the default)"""
    default = config.get("default", {})
    llms: dict[tuple, LLM] = {}
    agents = {}
    for name in AGENT_NAMES:
        c = {**default, **config.get(name, {})}
        provider = "fake" if fake else c["provider"]
        key = (provider, c["model"])
        if key not in llms:
            llms[key] = LLM(provider, c["model"], cache_dir=cache_dir, fake=fake)
        t = c.get("temperature")
        agents[name] = Agent(name, llms[key], None if t is None else float(t))
    return agents


def load_config(path: str | None, provider: str | None, model: str | None) -> dict:
    config = json.loads(Path(path).read_text()) if path else {"default": {}}
    config.setdefault("default", {})
    if provider:
        config["default"]["provider"] = provider
    if model:
        config["default"]["model"] = model
    for k in ("provider", "model"):
        if not config["default"].get(k):
            raise SystemExit(f"Set a default {k}: --{k} or in the config file.")
    return config
