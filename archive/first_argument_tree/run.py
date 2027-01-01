"""Build argument maps and their interactive pages.

  python3 -m first_argument_tree.run --data data/validation.json --ids CLINTON_199_2 --walton
  python3 -m first_argument_tree.run --text speech.txt --speaker MINISTER --walton --ai

Stages 1-3 (statements, links, map) always run: 2 cheap requests per passage.
--walton adds the argument-type suggestions (1 cheap request). --ai adds the AI suggestions
(the CQ pipeline's regression: 1 Gemini Pro request). Both are off on the page until switched on.
Output: runs/argtree/<id>/map.json and map.html (open the html in a browser).
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

from critical_question_generator.structuring import name_of, split_passage

from .core import HERE, build_map, load_agents
from .page import write_page


def items_from(args) -> list[dict]:
    if args.text:
        text = Path(args.text).read_text().strip()
        if not name_of(split_passage(text)[0]):
            text = f"{args.speaker}: {text}"
        return [{"intervention_id": args.id or Path(args.text).stem, "intervention": text}]
    data = json.loads(Path(args.data).read_text())
    items = list(data.values()) if isinstance(data, dict) else data
    if args.ids:
        want = set(args.ids.split(","))
        items = [i for i in items if i["intervention_id"] in want]
        missing = want - {i["intervention_id"] for i in items}
        if missing:
            sys.exit("not in the data: " + ", ".join(sorted(missing)))
    return items[: args.limit] if args.limit else items


def main(argv=None, fake=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--data", help="a JSON file of passages (CQs-Gen format)")
    src.add_argument("--text", help="a plain text file holding one speech")
    ap.add_argument("--ids", help="comma-separated passage ids (with --data)")
    ap.add_argument("--limit", type=int, help="only the first N passages (with --data)")
    ap.add_argument("--speaker", default="SPEAKER", help="speaker's name if the text has no 'NAME:' at the start")
    ap.add_argument("--id", help="name for the output folder (with --text)")
    ap.add_argument("--walton", action="store_true", help="add argument-type (Walton scheme) suggestions")
    ap.add_argument("--ai", action="store_true", help="add AI suggestions (one Gemini Pro request per passage)")
    ap.add_argument("--structure", choices=["checked", "synth", "frame", "speaker", "code", "free", "walton"], default="speaker",
                    help="checked: code lays out what the speaker marked, the AI only chooses where the rest hangs, in three "
                         "shuffled readings, and a second model checks its links; synth: the map below, then AI-inferred main premises over it; frame: the map, then the "
                         "argument types' premises over it; speaker: the AI maps the speech, bound by the speaker's own connectives (default); code: code "
                         "splits and the AI places only the rest; free: the AI groups the points; walton: the argument "
                         "type's premises are the groups")
    ap.add_argument("--agents", default=str(HERE / "agents.json"))
    ap.add_argument("--out", default="runs/argtree")
    ap.add_argument("--retries", type=int, default=1)
    ap.add_argument("--cache", default=".cache", help="where model replies are saved and reused")
    ap.add_argument("--page-only", action="store_true", help="rebuild map.html from an existing map.json (no requests)")
    args = ap.parse_args(argv)

    out = Path(args.out)
    items = items_from(args)
    agents = None if args.page_only else load_agents(args.agents, cache=args.cache, fake=fake)
    done = []
    for it in items:
        pdir = out / it["intervention_id"]
        t0 = time.time()
        try:
            if args.page_only:
                m = json.loads((pdir / "map.json").read_text())
            else:
                print(f"{it['intervention_id']}: building ...", flush=True)
                m = build_map(it, pdir, agents, walton=args.walton, ai=args.ai, retries=args.retries,
                              structure=args.structure)
            page = write_page(m, pdir / "map.html")
        except Exception as e:                              # keep going with the other passages
            print(f"{it['intervention_id']}: FAILED ({type(e).__name__}: {e})", flush=True)
            continue
        n = len(m["nodes"]) - len(m["unplaced"])
        k = sum(len(x["quotes"]) for x in m["nodes"].values())
        print(f"{it['intervention_id']}: {n} points from {k} statements, {len(m['suggestions']['walton'])} argument-type and "
              f"{len(m['suggestions']['ai'])} AI suggestions, {len(m['unplaced'])} unplaced "
              f"({time.time() - t0:.0f}s) -> {page}", flush=True)
        done.append(page)
    return done


if __name__ == "__main__":
    main()
