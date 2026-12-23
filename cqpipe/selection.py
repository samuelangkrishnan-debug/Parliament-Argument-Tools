"""Stage 3 of Sam's pipeline: choosing what to ask (design doc, 5 Dec; changes 13-15).

Two sections, as in the app (Sam, 5 Dec): CLARIFICATIONS first (the viewer can dismiss any they
already understand), then CRITICAL ANALYSIS. The benchmark's limit of 3 questions is the benchmark's,
not the app's.
- Only the speaker's MAIN argument (Stage 1 marks it; claims that work towards it are already
  requirements under it). Side claims are left out.
- Clarifications: unclear conclusions and unclear terms. Critical analysis: dangling ends (and the
  rare "not broken down").
- Within each section, closest to the claim first: the split-down share (the claim gets 100%, split
  equally between its requirements, then equally again at each level down). Ties: fewer levels down,
  then tree order. One target per spot (the item it is attached to).
- Clear unstated conclusions and set-aside points are not picked.
- No filter for basic assumptions: the test is how many get chosen without one; the acceptability
  filter is built only if testing shows it is needed.

The benchmark's 3 (Sam: if the argument itself is unclear, gap questions are pointless; if gap
questions can be asked, unclear wording is not the problem): an unclear CONCLUSION first, since then
nobody knows what the argument is; otherwise the critical-analysis questions. Unclear terms stay in
the clarification section.

No AI is used. Writes s3_chosen.json and s3_chosen.txt.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

BENCHMARK = 3
CLARIFY = ("unclear conclusion", "unclear term")
CRITIQUE = ("dangling end", "not broken down", "stated claim")


def shares(trees: list[dict]) -> dict[str, float]:
    """ID -> share of its claim (claim = 1.0)."""
    out: dict[str, float] = {}

    def under(owner, share):
        reqs = owner.get("requirements") or []
        for r in reqs:
            out[r["id"]] = share / len(reqs)
            under(r, out[r["id"]])

    for t in trees:
        out[t["id"]] = 1.0
        under(t, 1.0)
    return out


def depth(at: str | None) -> int:
    return at.count(".") if at and not at.startswith("point") else 99


def rank(targets: list[dict], trees: list[dict]) -> dict:
    """{"clarify": [...], "critique": [...], "chosen": [...], "ranking": every target with its fate}."""
    sh = shares(trees)
    main = next((t["id"] for t in trees if t.get("main")), trees[0]["id"] if trees else None)
    rows = []
    for order, t in enumerate(targets):
        r = {**t, "share": round(sh.get(t.get("at"), 0.0), 4), "depth": depth(t.get("at")), "order": order}
        if t.get("tree") != main:
            r["skip"] = "not in the main argument"
        elif t["type"] not in CLARIFY + CRITIQUE:
            r["skip"] = f"{t['type']}s are not picked"
        rows.append(r)
    key = lambda r: (-r["share"], r["depth"], r["order"])

    def section(types):
        out, spots = [], set()
        for r in sorted((r for r in rows if "skip" not in r and r["type"] in types), key=key):
            if r["at"] in spots:
                r["skip"] = "another target at the same spot was ranked higher"
                continue
            spots.add(r["at"])
            out.append(r)
        return out

    clarify, critique = section(CLARIFY), section(CRITIQUE)
    chosen, spots = [], set()
    for r in [r for r in clarify if r["type"] == "unclear conclusion"] + critique:
        if len(chosen) < BENCHMARK and r["at"] not in spots:
            chosen.append(r)
            spots.add(r["at"])
    for r in chosen:
        r["benchmark"] = True
    for k, r in enumerate(clarify, 1):
        r["section"], r["place"] = "clarify", k
    for k, r in enumerate(critique, 1):
        r["section"], r["place"] = "critique", k
    rows.sort(key=lambda r: ({"clarify": 0, "critique": 1}.get(r.get("section"), 2), r.get("place", 0), key(r)))
    return {"clarify": clarify, "critique": critique, "chosen": chosen, "ranking": rows}


def _item(lines, k, t):
    kind = t["type"] + (f" ({t['kind']})" if t.get("kind") else "")
    lines.append(f"{k}. {t['id']} at {t['at']}   {kind}   share {t['share']:.0%}")
    lines.append(f"   {t['text']}")
    if t.get("readings"):
        lines.append(f"   reading 1: {t['readings'][0]}")
        lines.append(f"   reading 2: {t['readings'][1]}")
    for n in (t.get("context") or {}).get("needed_for") or []:
        said = f'   (said: "{n["said"]}")' if n.get("said") else ""
        lines.append(f"   needed for {n['id']}: {n['text']}{said}")
    lines.append("")


def report(out: dict) -> str:
    lines = [f"{out['meta']['speaker']}'s main argument", "",
             f"BENCHMARK ({BENCHMARK}): an unclear conclusion first, otherwise the critical-analysis questions", ""]
    for k, t in enumerate(out["chosen"], 1):
        _item(lines, k, t)
    lines += ["CLARIFICATIONS (the viewer can dismiss any they already understand)", ""]
    for k, t in enumerate(out["clarify"], 1):
        _item(lines, k, t)
    if not out["clarify"]:
        lines += ["   none", ""]
    lines += ["CRITICAL ANALYSIS", ""]
    for k, t in enumerate(out["critique"], 1):
        _item(lines, k, t)
    lines.append("FULL RANKING   (B = benchmark)")
    for t in out["ranking"]:
        mark = "B" if t.get("benchmark") else " "
        where = {"clarify": "clarify ", "critique": "critique"}.get(t.get("section"), "        ")
        why = f"   [{t['skip']}]" if t.get("skip") else ""
        lines.append(f"{mark} {where} {t['share']:>5.0%}  {t['at'] or '-':<12}{t['type']:<20}{t['text'][:80]}{why}")
    return "\n".join(lines)


def run_selection(item: dict, pdir: Path) -> dict:
    s1 = json.loads((pdir / "s1_trees.json").read_text())
    s2 = json.loads((pdir / "s2_targets.json").read_text())
    r = rank(s2["targets"], s1["trees"])
    out = {**r, "meta": {"speaker": s2["meta"]["speaker"],
                         "method": "main argument only; clarifications, then critical analysis, each by closeness "
                                   "(split-down share), one per spot; benchmark = unclear conclusion, then critical "
                                   "analysis; no basic-assumption filter",
                         "time": time.strftime("%Y-%m-%d %H:%M:%S")}}
    (pdir / "s3_chosen.json").write_text(json.dumps(out, indent=2, ensure_ascii=False))
    (pdir / "s3_chosen.txt").write_text(report(out))
    return out
