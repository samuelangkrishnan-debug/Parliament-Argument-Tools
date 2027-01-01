"""Build an argument map and open it.

  python3 -m argument_map.run --text speech.txt --speaker "Hon. Member"
  python3 -m argument_map.run --data data/cmv_attack.json --ids CMV_bp4emo

Two Gemini requests per speech (three or four if an answer has to be sent back once).
Writes runs/argmap/<id>/map.html (the page, works offline), map.json and logs/.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
import webbrowser
from pathlib import Path

from .build import HERE, build_map, load_agents
from .text import name_of


def write_page(m: dict, path: Path) -> Path:
    html = (HERE / "page.html").read_text()
    path.write_text(html.replace("/*MAP*/null", json.dumps(m, ensure_ascii=False).replace("</", "<\\/")))
    return path


def outline(m: dict) -> str:
    """The map as plain text (map.txt): quick to read or paste."""
    N, out = m["nodes"], []

    def show(i, d, mark):
        n = N[i]
        note = {"implies": " [implied]", "corrected": " [corrected]", "quoted": " [quoted]"}.get(n["how"], "")
        out.append("  " * d + mark + n["claim"] + note + f"  ({', '.join(map(str, n['from']))})" + (f" <{n['basis']}>" if n.get("basis") else ""))
        for g in n["groups"]:
            for j, k in enumerate(g["kids"]):
                word = {"reason": "because ", "objection": "AGAINST: ", "answer": "ANSWER: "}[g["kind"]] if j == 0 else "    and "
                show(k, d + 1, word + ("(link doubted) " if j == 0 and g.get("check") in ("no", "unsure") else ""))
    show(m["root"], 0, "")
    out += [f"left out: {x['n']} ({x['why']})" + (" (checker disagrees)" if x.get("doubt") else "") for x in m["left_out"]]
    return "\n".join(out) + "\n\n" + json.dumps(m["meta"], ensure_ascii=False) + "\n"


def main(argv=None, fake=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--text", help="a text file holding one speech")
    src.add_argument("--data", help="a JSON file of speeches")
    ap.add_argument("--ids", help="which speeches of --data, separated by commas")
    ap.add_argument("--speaker", default="The speaker", help="who is speaking, if the text does not start with 'NAME:'")
    ap.add_argument("--fast", action="store_true", help="write the tree with the cheaper model")
    ap.add_argument("--out", default="runs/argmap")
    ap.add_argument("--cache", default=".cache")
    ap.add_argument("--page-only", action="store_true", help="rebuild the page from map.json, with no requests")
    ap.add_argument("--no-open", action="store_true", help="do not open the page in the browser")
    a = ap.parse_args(argv)
    if a.text:
        text = Path(a.text).read_text().strip()
        if not name_of(text) or len(name_of(text).split()) > 4:
            text = f"{a.speaker}: {text}"
        items = [{"intervention_id": re.sub(r"\W+", "_", Path(a.text).stem), "intervention": text}]
    else:
        data = json.loads(Path(a.data).read_text())
        items = list(data.values()) if isinstance(data, dict) else data
        if not a.ids:
            sys.exit("say which speeches with --ids")
        want = a.ids.split(",")
        items = [i for i in items if i["intervention_id"] in want]
        lost = set(want) - {i["intervention_id"] for i in items}
        if lost:
            sys.exit("not in the data: " + ", ".join(sorted(lost)))
    agents = None if a.page_only else load_agents(a.fast, a.cache, fake)
    pages = []
    for it in items:
        folder, t0 = Path(a.out) / it["intervention_id"], time.time()
        print(f"{it['intervention_id']}: building (usually 1 to 4 minutes) ..." if agents else it["intervention_id"], flush=True)
        try:
            m = build_map(it, folder, agents) if agents else json.loads((folder / "map.json").read_text())
        except Exception as e:                             # keep going with the other speeches
            print(f"  FAILED ({type(e).__name__}: {e})", flush=True)
            continue
        (folder / "map.txt").write_text(outline(m))
        page = write_page(m, folder / "map.html")
        print(f"  {len(m['nodes'])} claims, {time.time() - t0:.0f}s -> {page}", flush=True)
        for p in m["meta"]["unresolved"]:
            print(f"  note: {p}")
        pages.append(page)
        if not a.no_open:
            webbrowser.open(page.resolve().as_uri())
    return pages


if __name__ == "__main__":
    main()
