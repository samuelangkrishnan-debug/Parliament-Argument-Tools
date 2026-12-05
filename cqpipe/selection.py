"""Stage 3 of Sam's pipeline: choosing the targets to question (design doc, 5 Dec; changes 13-14).

Version 1, decided by Sam:
- Only the speaker's MAIN argument (Stage 1 marks it; claims that work towards it are already
  requirements under it). Side claims are left out.
- Unclear conclusions and unclear terms first, then dangling ends (and the rare "not broken down").
  An unstated conclusion that is still clear from the passage is not picked, nor are set-aside points.
- Within each group, closest to the claim first: the split-down share (the claim gets 100%, split
  equally between its requirements, then equally again at each level down). Ties: fewer levels down
  first, then tree order.
- One target per spot (the item it is attached to).
- No filter for basic assumptions: the test is how many get chosen without one. The acceptability
  filter is built only if testing shows it is needed.
No AI is used.

Writes s3_chosen.json and s3_chosen.txt (the chosen targets, then the full ranking with reasons).
"""

from __future__ import annotations

import json
import time
from pathlib import Path

CHOOSE = 3                                   # the benchmark asks for 3 questions per passage
GROUPS = {"unclear conclusion": 0, "unclear term": 0, "dangling end": 1, "not broken down": 1}   # lower = first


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


def rank(targets: list[dict], trees: list[dict], choose: int = CHOOSE) -> list[dict]:
    """Every target with its share, its place in the order, and why it was or wasn't chosen."""
    sh = shares(trees)
    main = next((t["id"] for t in trees if t.get("main")), trees[0]["id"] if trees else None)
    rows = []
    for order, t in enumerate(targets):
        r = {**t, "share": round(sh.get(t.get("at"), 0.0), 4), "depth": depth(t.get("at")), "_order": order}
        if t.get("tree") != main:
            r["skip"] = "not in the main argument"
        elif t["type"] not in GROUPS:
            r["skip"] = f"{t['type']}s are not picked"
        rows.append(r)
    rows.sort(key=lambda r: ("skip" in r, GROUPS.get(r["type"], 9), -r["share"], r["depth"], r["_order"]))
    spots, chosen = set(), 0
    for k, r in enumerate(rows, 1):
        r["rank"] = k
        del r["_order"]
        if "skip" in r:
            continue
        if r["at"] in spots:
            r["skip"] = "another target at the same spot was ranked higher"
        elif chosen < choose:
            r["chosen"] = True
            spots.add(r["at"])
            chosen += 1
        else:
            spots.add(r["at"])
    return rows


def report(out: dict) -> str:
    lines = [f"CHOSEN for {out['meta']['speaker']} (main argument; unclear terms first, then closeness; "
             "one per spot; no filter)", ""]
    for k, t in enumerate(out["chosen"], 1):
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
    lines.append("FULL RANKING   (* = chosen)")
    for t in out["ranking"]:
        mark = "*" if t.get("chosen") else " "
        why = f"   [{t['skip']}]" if t.get("skip") else ""
        lines.append(f"{mark}{t['rank']:>3}. {t['share']:>5.0%}  {t['at'] or '-':<12}{t['type']:<20}{t['text'][:80]}{why}")
    return "\n".join(lines)


def run_selection(item: dict, pdir: Path) -> dict:
    s1 = json.loads((pdir / "s1_trees.json").read_text())
    s2 = json.loads((pdir / "s2_targets.json").read_text())
    ranking = rank(s2["targets"], s1["trees"])
    out = {"chosen": [t for t in ranking if t.get("chosen")], "ranking": ranking,
           "meta": {"speaker": s2["meta"]["speaker"],
                    "method": "main argument only; unclear terms first, then closeness (split-down share); "
                              "one per spot; no basic-assumption filter",
                    "time": time.strftime("%Y-%m-%d %H:%M:%S")}}
    (pdir / "s3_chosen.json").write_text(json.dumps(out, indent=2, ensure_ascii=False))
    (pdir / "s3_chosen.txt").write_text(report(out))
    return out
