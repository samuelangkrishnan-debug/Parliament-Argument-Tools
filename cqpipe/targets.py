"""Stage 2 of Sam's pipeline: the list of targeted sections (design doc, 5 Dec; change 12).

Stage 1's regression already ends every path in a dangling end: a requirement the speaker never
argues. Stage 2 extracts and labels them, adds what the regression cannot show, and gives every
target its context, so later stages can each read one on its own:

  dangling end        a requirement nobody argues (with its kind: fact, principle, prediction, value)
  unclear conclusion  a claim the speaker argues for but never states, where it is genuinely unclear
                      what they are concluding (same "terms" call: two readings required)
  unstated conclusion an unstated claim that is still clear from the passage (listed, but Stage 3
                      does not pick it)
  not broken down     a requirement the speaker answers but that Stage 1 did not take further (rare)
  stated claim        a requirement the speaker asserts and Stage 1 did break down: still questioned
                      itself, besides its parts (change 28)
  unclear term        a word the argument depends on that can be read two ways (one AI call, "terms"
                      agent: both readings required; code checks the word is in the speaker's point)
  set aside           a point Stage 1 said was not part of any argument: anything asserted can be
                      questioned

Context is built by code from the tree: what the target is needed for (the chain of requirements up
to the claim, with the speaker's words where they argue them), what else that step needs (and
whether the speaker argues it), and any objection raised against it.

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
    """ID -> {"item", "parent" (ID or None), "siblings" (the other requirements of the same parent), "tree"}."""
    idx: dict[str, dict] = {}

    def under(owner, owner_id, tree):
        reqs = owner.get("requirements") or []
        for r in reqs:
            idx[r["id"]] = {"item": r, "parent": owner_id, "siblings": [x for x in reqs if x is not r], "tree": tree}
            under(r, r["id"], tree)

    for t in trees:
        idx[t["id"]] = {"item": t["claim"], "parent": None, "siblings": [], "tree": t}
        under(t, t["id"], t)
    return idx


def _said(item: dict) -> str | None:
    return item.get("quote")


def context(idx: dict[str, dict], at: str | None) -> dict:
    """Everything needed to read the item at `at` on its own, taken from the tree."""
    if at not in idx:
        return {}
    e = idx[at]
    chain, pid = [], e["parent"]
    while pid is not None:
        it = idx[pid]["item"]
        chain.append({"id": pid, "text": it.get("text", ""), "said": _said(it)})
        pid = idx[pid]["parent"]
    ctx = {"needed_for": chain,
           "alongside": [{"id": s["id"], "text": s.get("text", ""), "argued": bool(s.get("answered_by")),
                          "said": _said(s)} for s in e["siblings"]]}
    objs = e["item"].get("objections") or []
    if objs:
        ctx["objections"] = [{"n": o["n"], "by": o["by"], "quote": o["quote"]} for o in objs]
    return ctx


# ------------------------------------------------------------------ unclear terms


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
    conc = raw.get("conclusions") or []
    if not isinstance(conc, list):
        problems.append('"conclusions" must be a list (use [] if there are none)')
        conc = []
    for k, c in enumerate(conc, 1):
        if not isinstance(c, dict) or c.get("at") not in idx or idx[c["at"]]["parent"] is not None:
            problems.append(f"conclusion {k}: 'at' must be the ID of a claim")
            continue
        if not idx[c["at"]]["item"].get("inferred"):
            problems.append(f"conclusion {k}: claim {c['at']} is stated by {speaker}; only [unstated] claims go here")
        r = c.get("readings")
        if (not isinstance(r, list) or len(r) != 2 or not all(isinstance(x, str) and x.strip() for x in r)
                or normalize(r[0]) == normalize(r[1])):
            problems.append(f"conclusion {k}: give exactly two different readings")
        if not (c.get("why_it_matters") or "").strip():
            problems.append(f"conclusion {k}: say why the difference between the readings matters")
    return problems


def keep_conclusions(raw: dict, points: list[dict], speaker: str, idx: dict) -> tuple[dict, list[str]]:
    """at -> the valid unclear-conclusion entry."""
    keep, notes = {}, []
    for c in raw.get("conclusions") or []:
        bad = check_terms({"terms": [], "conclusions": [c]}, points, speaker, idx)
        if bad:
            notes.append("unclear conclusion dropped: " + "; ".join(bad))
        elif c["at"] not in keep:
            keep[c["at"]] = c
    return keep, notes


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


def compile_targets(s1: dict, points: list[dict], terms: list[dict], speaker: str,
                    conclusions: dict | None = None) -> list[dict]:
    idx = index_tree(s1["trees"])
    by_n = {p["n"]: p for p in points}
    out = []

    def walk(owner):
        for r in owner.get("requirements") or []:
            if not r.get("answered_by") and not r.get("requirements"):
                out.append({"type": "dangling end", "kind": r["kind"], "at": r["id"], "text": r["text"],
                            "context": context(idx, r["id"])})
                if r.get("rules_out"):
                    out[-1]["rules_out"] = r["rules_out"]
            elif r.get("answered_by") and not r.get("requirements"):
                out.append({"type": "not broken down", "kind": r["kind"], "at": r["id"], "text": r["text"],
                            "quote": r.get("quote"), "context": context(idx, r["id"])})
            else:
                if r.get("answered_by"):   # change 28: every assertion is questioned, not only its parts
                    out.append({"type": "stated claim", "kind": r["kind"], "at": r["id"], "text": r["text"],
                                "quote": r.get("quote"), "context": context(idx, r["id"])})
            walk(r)

    for t in s1["trees"]:
        if t["claim"].get("inferred"):
            c = (conclusions or {}).get(t["id"])
            row = {"type": "unclear conclusion" if c else "unstated conclusion", "at": t["id"],
                   "text": t["claim"]["text"], "context": {"needed_for": [], "alongside": []}}
            if c:
                row.update(readings=c["readings"], why_it_matters=c["why_it_matters"])
            out.append(row)
        walk(t)
    for t in terms:
        out.append({"type": "unclear term", "at": t.get("at"), "text": t["term"],
                    "quote": by_n[t["point"]]["quote"], "point": t["point"],
                    "readings": t["readings"], "why_it_matters": t["why_it_matters"],
                    "context": context(idx, t.get("at"))})
    for s in s1.get("set_aside") or []:
        if same_name(s.get("by", ""), speaker):
            out.append({"type": "set aside", "at": f"point {s['n']}", "text": s["quote"], "quote": s["quote"],
                        "context": {"set_aside_because": s["why"]}})
    for k, t in enumerate(out, 1):
        t["id"] = f"T{k}"
        tree = idx[t["at"]]["tree"] if t.get("at") in idx else None
        t["tree"] = tree["id"] if tree else None
        t["main"] = bool(tree and tree.get("main"))
    return out


def report(out: dict) -> str:
    ts = out["targets"]
    lines = [f"TARGETS in {out['meta']['speaker']}'s argument ({len(ts)})", ""]
    for t in ts:
        kind = t["type"] + (f" ({t['kind']})" if t.get("kind") else "")
        lines.append(f"{t['id']:<5}{kind:<30}at {t['at'] or '-'}")
        lines.append(f"       {t['text']}")
        if t.get("quote") and t["quote"] != t["text"]:
            lines.append(f'       said: "{t["quote"]}"')
        if t.get("readings"):
            lines.append(f"       reading 1: {t['readings'][0]}")
            lines.append(f"       reading 2: {t['readings'][1]}")
            lines.append(f"       matters because: {t['why_it_matters']}")
        c = t.get("context") or {}
        for n in c.get("needed_for") or []:
            said = f'   (said: "{n["said"]}")' if n.get("said") else ""
            lines.append(f"       needed for {n['id']}: {n['text']}{said}")
        for a in c.get("alongside") or []:
            lines.append(f"       alongside {a['id']} [{'argued' if a['argued'] else 'dangling'}]: {a['text']}")
        for o in c.get("objections") or []:
            lines.append(f"       objection ({o['n']}, {o['by']}): {o['quote']}")
        if c.get("set_aside_because"):
            lines.append(f"       set aside because: {c['set_aside_because']}")
        lines.append("")
    return "\n".join(lines)


# ------------------------------------------------------------------ the stage


def run_targets(item: dict, pdir: Path, agents: dict, retries: int = 1, terms: bool = True) -> dict:
    s1 = json.loads((pdir / "s1_trees.json").read_text())
    points = json.loads((pdir / "s1_points.json").read_text())["points"]
    speaker = s1["meta"]["speaker"]
    idx = index_tree(s1["trees"])
    own = [p for p in points if same_name(p["by"], speaker)]

    if terms:
        raw, problems, tries = _with_retry(
            agents["terms"], pdir, "s2_terms", lambda r: check_terms(r, points, speaker, idx), retries,
            passage=item["intervention"], speaker=speaker,
            outline=outline(s1["trees"], points, s1.get("set_aside") or []),
            points="\n".join(f'{p["n"]}. "{p["quote"]}"' for p in own))
        terms, notes = keep_terms(raw, points, speaker, idx)
        conclusions, notes2 = keep_conclusions(raw, points, speaker, idx)
        notes += notes2
    else:  # --no-terms: skip the clarification call (the benchmark's 3 questions rarely use it)
        terms, conclusions, problems, tries, notes = [], None, [], 0, ["terms call skipped (--no-terms)"]

    out = {"targets": compile_targets(s1, points, terms, speaker, conclusions),
           "meta": {"speaker": speaker, "model": agents["terms"].model, "attempts": {"terms": tries},
                    "problems_after_retry": problems, "fixed_by_code": notes,
                    "left_out": "other people's arguments (run them separately)",
                    "time": time.strftime("%Y-%m-%d %H:%M:%S")}}
    (pdir / "s2_targets.json").write_text(json.dumps(out, indent=2, ensure_ascii=False))
    (pdir / "s2_targets.txt").write_text(report(out))
    return out
