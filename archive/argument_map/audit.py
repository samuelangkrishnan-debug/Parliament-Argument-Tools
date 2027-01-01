"""Is the map leaning? Two tests that need no human judge.

  names    swap the names or sides in a speech and build it again. The argument has not changed, so the map
           should not either. A sentence that moves shows the AI reading who is named, not what is argued.
  second   build the same speech with the other model. Where two models hang a sentence in different places,
           the reading is open, and the map is only one way to see it.

  python3 -m argument_map.audit names  --data data/scotus_open.json --id SCOTUS_2019.17-1712_pet --swap "Respondents=Petitioners"
  python3 -m argument_map.audit second --data data/cmv_attack.json --id CMV_bp4emo

Each costs one more map (2 requests); the first map comes from the cache if you have built it already.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from .build import build_map, load_agents


def swap(text: str, pairs: list[tuple[str, str]]) -> str:
    table = {a: b for a, b in pairs} | {b: a for a, b in pairs}
    return re.sub(r"\b(" + "|".join(map(re.escape, sorted(table, key=len, reverse=True))) + r")\b", lambda m: table[m.group(1)], text)


def places(m: dict) -> dict[int, set]:
    """Where each sentence sits: the sentences behind the claims it is offered for ("top" for the main claim itself)."""
    N, out = m["nodes"], {s["n"]: set() for s in m["sentences"]}
    for n in N.values():
        for s in n["from"]:
            out[s] |= {"top"} if n["parent"] is None else {(n["role"], x) for x in N[n["parent"]]["from"]}
    for x in m["left_out"]:
        out[x["n"]] = {"left out"}
    return out


def compare(a: dict, b: dict) -> dict:
    """A sentence agrees if the two maps put it under at least one claim in common, in the same role."""
    pa, pb = places(a), places(b)
    moved = [n for n in pa if not pa[n] & pb.get(n, set())]
    return {"sentences": len(pa), "same place": len(pa) - len(moved), "moved": moved}


def main(argv=None, fake=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("test", choices=["names", "second"])
    ap.add_argument("--data", required=True)
    ap.add_argument("--id", required=True)
    ap.add_argument("--swap", default="", help='for names: "Smith=Jones,Labour=Conservative"')
    ap.add_argument("--out", default="runs/audit")
    ap.add_argument("--cache", default=".cache")
    a = ap.parse_args(argv)
    data = json.loads(Path(a.data).read_text())
    item = next(i for i in (data.values() if isinstance(data, dict) else data) if i["intervention_id"] == a.id)
    out = Path(a.out) / a.id
    first = build_map(item, out / "first", load_agents(cache=a.cache, fake=fake))
    if a.test == "names":
        pairs = [tuple(p.split("=", 1)) for p in a.swap.split(",") if "=" in p]
        text = swap(item["intervention"], pairs) if pairs else item["intervention"]
        if text == item["intervention"]:
            raise SystemExit("none of those names are in the speech, so there is nothing to test")
        other = build_map({**item, "intervention": text}, out / "swapped", load_agents(cache=a.cache, fake=fake))
    else:
        other = build_map(item, out / "second", load_agents(fast=True, cache=a.cache, fake=fake))
    res = compare(first, other)
    print(f"{res['same place']} of {res['sentences']} sentences sit in the same place in both maps")
    for n in res["moved"]:
        print(f"  moved: {n}. {first['sentences'][n - 1]['text'][:110]}")
    (out / f"{a.test}.json").write_text(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    main()
