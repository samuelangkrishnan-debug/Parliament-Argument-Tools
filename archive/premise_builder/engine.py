"""The AI's three small jobs, and the checks that hold it to them.

  match    a reader's own premises -> what the speaker said about each, and what fits none of them
  brief    a speech -> its main arguments, each with every premise its type needs, matched to the speech
  deeper   one premise -> the premises it needs in turn

The list of premise types (types.json) is fixed and the same for every speaker. Code makes sure every premise on
it is there, so the AI cannot leave out an awkward one; it can only word it and match it.
"""
from __future__ import annotations

import json
from pathlib import Path
from string import Template

from argument_map.text import sentences
from critical_question_generator.llm import LLM, parse_json

HERE = Path(__file__).resolve().parent
TYPES = json.loads((HERE / "types.json").read_text())
BY_ID = {t["id"]: t for t in TYPES}
STATUS = ("backed", "stated", "against", "none")
MODEL, THINKING = "gemini-3.8-flash", "low"


def types_text() -> str:
    return "\n".join(f'"{t["id"]}": {t["says"]}\n' + "\n".join(f"    {i}. {p}" for i, p in enumerate(t["premises"], 1)) for t in TYPES)


def _found(x, ok: set, what: str) -> list[str]:
    """Problems with one status and the sentences behind it."""
    s, f = x.get("status"), x.get("from")
    if s not in STATUS:
        return [f"{what}: status must be one of {', '.join(STATUS)}"]
    if not isinstance(f, list) or any(n not in ok for n in f):
        return [f'{what}: "from" must list sentence numbers from the speech']
    if s != "none" and not f:
        return [f'{what}: "{s}" needs the sentences that show it']
    return []


def check_match(raw, ids: list[str], ok: set) -> list[str]:
    got = {str(m.get("id")): m for m in (raw or {}).get("matches") or [] if isinstance(m, dict)}
    out = [f"{i} has no match entry" for i in ids if i not in got]
    for i in ids:
        if i in got:
            out += _found(got[i], ok, i)
    return out


def check_argument(a, ok: set) -> list[str]:
    if not isinstance(a, dict) or not a.get("claim") or a.get("type") not in BY_ID:
        return [f"an argument needs a claim and a type from: {', '.join(BY_ID)}"]
    name, want, ps = f'"{str(a["claim"])[:50]}"', BY_ID[a["type"]]["premises"], a.get("premises") or []
    if len(ps) != len(want):
        return [f'{name}: type "{a["type"]}" needs exactly these {len(want)} premises, in order: ' + "; ".join(want)]
    out = []
    for i, p in enumerate(ps, 1):
        if not isinstance(p, dict) or not str(p.get("text") or "").strip() or not str(p.get("question") or "").strip().endswith("?"):
            out.append(f"{name}, premise {i}: needs its text and a question")
        else:
            out += _found(p, ok, f"{name}, premise {i}")
    return out


class Engine:
    def __init__(self, cache=".cache", fake=None):
        self.llm = LLM("fake" if fake else "gemini", MODEL, cache_dir=cache, fake=fake)

    def ask(self, job: str, check, **vars) -> dict:
        system, _, user = (HERE / "prompts" / f"{job}.md").read_text().partition("=== USER ===")
        feedback, problems = "", []
        for t in range(2):                                  # one second chance, with the mistakes listed
            try:
                raw = parse_json(self.llm.call(system.strip(), Template(user.strip()).safe_substitute(feedback=feedback, **vars), None, sample=t, thinking=THINKING))
                problems = check(raw)
            except ValueError as e:
                raw, problems = {}, [f"not valid JSON ({e})"]
            if not problems:
                return raw
            feedback = "\nYour previous answer had these problems. Fix them and return the whole JSON again:\n- " + "\n- ".join(problems)
        raise ValueError("The AI's answer did not pass the checks twice in a row. Try again. (" + problems[0] + ")")

    def _speech(self, text: str, speaker: str):
        who, s = sentences(f"{speaker or 'The speaker'}: {text}")
        if not s:
            raise ValueError("There is no speech to read.")
        return who, s, "\n".join(f'{x["n"]}. "{x["text"]}"' for x in s), {x["n"] for x in s}

    def match(self, text, claim, premises, speaker="") -> dict:
        who, s, listing, ok = self._speech(text, speaker)
        ids = {f"P{i}": p["id"] for i, p in enumerate(premises, 1)}
        raw = self.ask("match", lambda r: check_match(r, list(ids), ok), speaker=who, claim=claim, sentences=listing,
                       premises="\n".join(f'P{i}. "{p["text"]}"' for i, p in enumerate(premises, 1)))
        got = {m["id"]: m for m in raw["matches"]}
        used = {n for m in got.values() for n in m["from"]}
        left = [x for x in raw.get("leftover") or [] if isinstance(x, dict) and x.get("n") in ok and x["n"] not in used]
        return {"sentences": [x["text"] for x in s],
                "matches": {ids[i]: {"status": got[i]["status"], "from": got[i]["from"] if got[i]["status"] != "none" else []} for i in ids},
                "leftover": [{"n": x["n"], "offers": str(x.get("offers") or "")} for x in left]}

    def brief(self, text, speaker="") -> dict:
        who, s, listing, ok = self._speech(text, speaker)

        def check(r):
            a = (r or {}).get("arguments") if isinstance(r, dict) else None
            return [p for x in a[:4] for p in check_argument(x, ok)] if isinstance(a, list) and a else ['"arguments" is missing or empty']
        raw = self.ask("brief", check, speaker=who, sentences=listing, types=types_text())
        return {"speaker": who, "sentences": [{"n": x["n"], "text": x["text"]} for x in s], "arguments": raw["arguments"][:4]}

    def deeper(self, text, premise, claim, speaker="") -> dict:
        who, _, listing, ok = self._speech(text, speaker)
        raw = self.ask("deeper", lambda r: check_argument(r, ok), speaker=who, sentences=listing, types=types_text(),
                       premise=premise.replace('"', "'"), claim=claim)
        return {"type": raw["type"], "premises": raw["premises"]}
