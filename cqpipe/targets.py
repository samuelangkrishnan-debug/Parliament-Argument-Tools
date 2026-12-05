"""Stage 2 of Sam's pipeline: the list of targeted sections (design doc, 5 Dec).

Reads Stage 1's s1_trees.json and s1_points.json and compiles everything open to a critical
question in ONE speaker's argument (the passage's own speaker; another person's argument would be
a separate run):

  from Stage 1 (code only)
    missing conclusion / missing warrant / missing premise / unsupported   the gaps Stage 1 labelled
    set aside                                                               points pass 2 said were not
                                                                            part of any argument: anything
                                                                            asserted can be questioned
  new here (one AI call, "terms" agent)
    unclear term     a word the argument depends on that can be read two ways; the agent must give
                     both readings, and code checks the word really is in the speaker's point

Every target then gets its context, built by code from the tree (no AI): the step it belongs to,
the premises it works together with, the chain of points it supports up to the claim, and what
the claim attacks if it is a counter. So each target can be read on its own.

Writes s2_targets.json (for the next stage) and s2_targets.txt (for reading), plus logs/.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

from .checks import normalize
from .structuring import _with_retry, outline, same_name


# ------------------------------------------------------------------ the tree as an index


def index_tree(trees: list[dict]) -> dict[str, dict]:
    """ID -> {"item", "role", "parent" (ID of the point it supports, or None), "branch", "tree"}.
    Relevance items get the ID "<tree> relevance"."""
    idx: dict[str, dict] = {}

    def under(owner, owner_id, tree):
        for b in owner.get("branches") or []:
            for p in b.get("premises") or []:
                idx[p["id"]] = {"item": p, "role": p.get("kind", "claim"), "parent": owner_id,
                                "branch": b, "tree": tree}
                under(p, p["id"], tree)

    for t in trees:
        idx[t["id"]] = {"item": t["claim"], "role": "claim", "parent": None, "branch": None, "tree": t}
        if t.get("relevance"):
            idx[f"{t['id']} relevance"] = {"item": t["relevance"], "role": "relevance", "parent": None,
                                           "branch": None, "tree": t}
        under(t, t["id"], t)
    return idx


def context(idx: dict[str, dict], at: str | None) -> dict:
    """Everything needed to read the item at `at` on its own, taken from the tree."""
    if at not in idx:
        return {}
    e = idx[at]
    t = e["tree"]
    ctx: dict = {}
    if e["branch"] is not None:
        b = e["branch"]
        ctx["step"] = (b.get("gaps_check") or {}).get("gist") or b.get("summary")
        ctx["together_with"] = [{"id": p["id"], "text": p.get("text", ""), "link": p.get("kind") == "link"}
                                for p in b.get("premises") or [] if p["id"] != at]
    chain, pid = [], e["parent"]
    while pid is not None:
        chain.append({"id": pid, "text": idx[pid]["item"].get("text", "")})
        pid = idx[pid]["parent"]
    ctx["supports"] = chain
    if e["role"] == "relevance":
        ctx["counter"] = {"id": t["id"], "text": t["claim"].get("text", "")}
    if t.get("attacks") and t["attacks"] in idx:
        ctx["attacks"] = {"id": t["attacks"], "text": idx[t["attacks"]]["item"].get("text", "")}
    return ctx


# ------------------------------------------------------------------ unclear terms: checks


def check_terms(raw: dict, points: list[dict], speaker: str, idx: dict) -> list[str]:
    terms = raw.get("terms")
    if not isinstance(terms, list):
        return ['there is no "terms" list (use [] if there are none)']
    own = {p["n"]: p for p in points if same_name(p["by"], speaker)}
    problems = []
    for k, t in enumerate(terms, 1):
        if not isinstance(t, dict):
            problems.append(f"term {k} is not an object")
            continue
        n, word = t.get("point"), t.get("term")
        if n not in own:
            problems.append(f"term {k}: point {n!r} is not one of {speaker}'s numbered points")
        elif not isinstance(word, str) or not word.strip() or normalize(word) not in normalize(own[n]["quote"]):
            problems.append(f'term {k}: "{word}" is not in point {n}; copy the term EXACTLY from the point')
        r = t.get("readings")
        if (not isinstance(r, list) or len(r) != 2 or not all(isinstance(x, str) and x.strip() for x in r)
                or normalize(r[0]) == normalize(r[1])):
            problems.append(f"term {k}: give exactly two different readings")
        if t.get("at") is not None and t["at"] not in idx:
            problems.append(f"term {k}: at {t['at']!r} is not an ID in the outline (use null if it is in no tree)")
        if not (t.get("why_it_matters") or "").strip():
            problems.append(f"term {k}: say why the difference between the readings matters")
    return problems


def keep_terms(raw: dict, points: list[dict], speaker: str, idx: dict) -> tuple[list[dict], list[str]]:
    keep, notes, seen = [], [], set()
    for t in raw.get("terms") or []:
        one = {"terms": [t]}
        bad = check_terms(one, points, speaker, idx) if isinstance(t, dict) else ["not an object"]
        if bad:
            notes.append("unclear term dropped: " + "; ".join(bad))
            continue
        key = (t["point"], normalize(t["term"]))
        if key in seen:
            continue
        seen.add(key)
        keep.append(t)
    return keep, notes


# ------------------------------------------------------------------ the list


def compile_targets(s1: dict, points: list[dict], terms: list[dict], speaker: str) -> list[dict]:
    idx = index_tree(s1["trees"])
    by_n = {p["n"]: p for p in points}
    out = []
    for g in s1.get("gaps") or []:
        if not same_name(g["by"], speaker):
            continue
        item = idx.get(g["id"], {}).get("item", {})
        out.append({"type": g["type"], "at": g["id"], "text": g["text"],
                    "quote": item.get("quote"), "context": context(idx, g["id"])})
    for t in terms:
        out.append({"type": "unclear term", "at": t.get("at"), "text": t["term"],
                    "quote": by_n[t["point"]]["quote"], "point": t["point"],
                    "readings": t["readings"], "why_it_matters": t["why_it_matters"],
                    "context": context(idx, t.get("at"))})
    for s in s1.get("set_aside") or []:
        if s["n"] in by_n and same_name(by_n[s["n"]]["by"], speaker):
            out.append({"type": "set aside", "at": f"point {s['n']}", "text": s["quote"], "quote": s["quote"],
                        "context": {"set_aside_because": s["why"]}})
    for k, t in enumerate(out, 1):
        t["id"] = f"T{k}"
    return out


def report(out: dict) -> str:
    ts = out["targets"]
    lines = [f"TARGETS in {out['meta']['speaker']}'s argument ({len(ts)})", ""]
    for t in ts:
        lines.append(f"{t['id']:<5}{t['type']:<20}at {t['at'] or '-'}")
        lines.append(f"       {t['text']}")
        if t.get("quote") and t["quote"] != t["text"]:
            lines.append(f'       said: "{t["quote"]}"')
        if t["type"] == "unclear term":
            lines.append(f"       reading 1: {t['readings'][0]}")
            lines.append(f"       reading 2: {t['readings'][1]}")
            lines.append(f"       matters because: {t['why_it_matters']}")
        c = t.get("context") or {}
        if c.get("step"):
            lines.append(f"       step: {c['step']}")
        for w in c.get("together_with") or []:
            lines.append(f"       with {w['id']}: {'[link] ' if w['link'] else ''}{w['text']}")
        for s in c.get("supports") or []:
            lines.append(f"       supports {s['id']}: {s['text']}")
        if c.get("counter"):
            lines.append(f"       counter {c['counter']['id']}: {c['counter']['text']}")
        if c.get("attacks"):
            lines.append(f"       attacks {c['attacks']['id']}: {c['attacks']['text']}")
        if c.get("set_aside_because"):
            lines.append(f"       set aside because: {c['set_aside_because']}")
        lines.append("")
    return "\n".join(lines)


# ------------------------------------------------------------------ the stage


def run_targets(item: dict, pdir: Path, agents: dict, retries: int = 1) -> dict:
    s1 = json.loads((pdir / "s1_trees.json").read_text())
    points = json.loads((pdir / "s1_points.json").read_text())["points"]
    speaker = s1["meta"]["speaker"]
    idx = index_tree(s1["trees"])
    own = [p for p in points if same_name(p["by"], speaker)]

    raw, problems, tries = _with_retry(
        agents["terms"], pdir, "s2_terms", lambda r: check_terms(r, points, speaker, idx), retries,
        passage=item["intervention"], speaker=speaker,
        outline=outline(s1["trees"], points, s1.get("set_aside") or []),
        points="\n".join(f'{p["n"]}. "{p["quote"]}"' for p in own))
    terms, notes = keep_terms(raw, points, speaker, idx)

    out = {"targets": compile_targets(s1, points, terms, speaker),
           "meta": {"speaker": speaker, "model": agents["terms"].model, "attempts": tries,
                    "problems_after_retry": problems, "fixed_by_code": notes,
                    "left_out": "other people's arguments (run them separately)",
                    "time": time.strftime("%Y-%m-%d %H:%M:%S")}}
    (pdir / "s2_targets.json").write_text(json.dumps(out, indent=2, ensure_ascii=False))
    (pdir / "s2_targets.txt").write_text(report(out))
    return out
