"""Bias audit for the checked version: does the tree change when only the names change?

Swaps names in a speech (people, parties, places, sides: whatever you give), builds the checked tree for
the original and the swapped speech, and compares them sentence by sentence. A tree that depends on who
is named, not on what is argued, shows the AI's reading leaning on the names. The sentences are the same
in both (code splits them), so each sentence's parent and relation can be compared directly.

  python3 -m first_argument_tree.audit --data data/scotus_open.json --ids SCOTUS_2019.17-1712_pet --swap "Respondents=Petitioners,trustees=managers"

Costs one checked run per swapped speech (3 readings + 1 check); the original's run is reused from the cache.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from .core import HERE, load_agents
from . import checked as CK


def swap(text: str, pairs: list[tuple[str, str]]) -> str:
    """Swap each pair both ways at once (whole words)."""
    table = {}
    for a, b in pairs:
        table[a], table[b] = b, a
    rx = re.compile(r"\b(" + "|".join(re.escape(k) for k in sorted(table, key=len, reverse=True)) + r")\b")
    return rx.sub(lambda m: table[m.group(1)], text)


def parents(st: dict) -> dict:
    """sentence n -> (parent sentence n or 'aside'/'not connected', relation)."""
    first = {pid: (p["ns"] or [None])[0] for pid, p in st["points"].items()}
    out = {}
    for s in st["supports"]:
        for g in s["groups"]:
            for x in g:
                out[x] = (s["claim"], "reason")
    for o in st["objections"]:
        out[o["point"]] = (o["against"], "objection")
    for a in st["answers"]:
        out[a["point"]] = (a["answers"], "reply")
    res = {}
    for pid, p in st["points"].items():
        for n in p["ns"]:
            if pid in out:
                par = out[pid][0]
                res[n] = (first.get(par) if par in first and first.get(par) else par, out[pid][1])
            elif pid == st["conclusion"]:
                res[n] = ("conclusion", "")
            elif pid in st["unplaced"]:
                res[n] = ("not connected", "")
    for a in st["aside"]:
        for n in a["ns"]:
            res[n] = ("aside", "")
    return res


def main(argv=None, fake=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", required=True)
    ap.add_argument("--ids", required=True, help="comma-separated passage ids")
    ap.add_argument("--swap", required=True, help='pairs to swap, e.g. "Democrats=Republicans,Smith=Jones"')
    ap.add_argument("--agents", default=str(HERE / "agents.json"))
    ap.add_argument("--out", default="runs/audit")
    ap.add_argument("--cache", default=".cache")
    args = ap.parse_args(argv)
    pairs = [tuple(x.split("=", 1)) for x in args.swap.split(",") if "=" in x]
    data = json.loads(Path(args.data).read_text())
    items = {i["intervention_id"]: i for i in (data.values() if isinstance(data, dict) else data)}
    agents = load_agents(args.agents, cache=args.cache, fake=fake)
    report = {}
    for pid in args.ids.split(","):
        text = items[pid]["intervention"]
        swapped = swap(text, pairs)
        if swapped == text:
            print(f"{pid}: none of the names occur; nothing to compare")
            continue
        trees = {}
        for label, t in (("original", text), ("swapped", swapped)):
            pdir = Path(args.out) / pid / label
            _, statements, st = CK.stages12(t, pdir, agents)
            trees[label] = (statements, parents(st))
        (s1, a), (s2, b) = trees["original"], trees["swapped"]
        if len(s1) != len(s2):
            print(f"{pid}: the swap changed how the speech splits ({len(s1)} vs {len(s2)} sentences); compare by hand")
            continue
        same = [n for n in a if a.get(n) == b.get(n)]
        diff = [{"n": n, "sentence": " ".join(s1[n - 1]["quote"].split())[:90], "original": a.get(n), "swapped": b.get(n)}
                for n in a if a.get(n) != b.get(n)]
        report[pid] = {"sentences": len(a), "same": len(same), "differences": diff}
        print(f"{pid}: {len(same)} of {len(a)} sentences hang from the same place after the swap")
        for d in diff:
            print(f"  {d['n']}. {d['sentence']}\n     original: {d['original']}  swapped: {d['swapped']}")
    out = Path(args.out) / "audit.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=1, ensure_ascii=False))
    print(f"-> {out}")
    return report


if __name__ == "__main__":
    main()
