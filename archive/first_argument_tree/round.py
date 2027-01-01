"""One test round of the checked version: builds the trees for the test speeches and writes a summary
Claude can read (runs/round/summary.txt). 4 requests per speech (3 readings + 1 check).

  python3 -m first_argument_tree.round
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

from .core import build_map, load_agents
from .page import write_page

SPEECHES = [("data/cmv_attack.json", "CMV_bp4emo"), ("data/scotus_open.json", "SCOTUS_2019.17-1712_pet"),
            ("data/scotus_open.json", "SCOTUS_2022.21-454_pet")]


def outline(m: dict) -> list[str]:
    N, lines = m["nodes"], []
    def show(i, d=0, mark=""):
        n = N[i]
        l = n.get("link") or {}
        h = l.get("how") or {}
        tag = (f' [{h["agree"]}/{h["of"]} {h.get("relation", "")}{" check:" + h["checked"] if h.get("checked") else ""}'
               f'{" FLAG: " + " | ".join(h["flags"]) if h.get("flags") else ""}]') if h else ""
        word = f' ({l["word"]})' if l.get("word") else ""
        lines.append("  " * d + f'{mark}{i}{word}{tag} {" ".join(n["text"].split())[:120]}')
        for g in n["groups"]:
            for x in g:
                show(x, d + 1)
        for x in n["objections"]:
            show(x, d + 1, "OBJECTION ")
        for x in n["answers"]:
            show(x, d + 1, "REPLY ")
    show(m["roots"][0]["id"])
    for u in m["unplaced"]:
        lines.append(f'NOT CONNECTED {u}: {" ".join(N[u]["text"].split())[:90]} -- {N[u].get("why", "")}')
    for a in m["aside"]:
        lines.append(f'ASIDE: {" ".join(a["text"].split())[:90]} -- {a["why"]}')
    return lines


def main(argv=None, fake=None):
    out = Path("runs/round")
    agents = load_agents(cache=".cache", fake=fake)
    summary = [time.strftime("round built %Y-%m-%d %H:%M:%S")]
    for data, pid in SPEECHES:
        items = json.loads(Path(data).read_text())
        item = next(i for i in (items.values() if isinstance(items, dict) else items) if i["intervention_id"] == pid)
        print(f"{pid}: building ...", flush=True)
        try:
            m = build_map(item, out / pid, agents, walton=False, structure="checked")
            write_page(m, out / pid / "map.html")
        except Exception as e:
            summary += ["", f"===== {pid}: FAILED ({type(e).__name__}: {e})"]
            print(f"{pid}: FAILED ({type(e).__name__}: {e})", flush=True)
            continue
        meta = {k: v for k, v in m["meta"]["structure"].items() if k not in ("lists",)}
        summary += ["", f"===== {pid}"] + outline(m) + ["meta: " + json.dumps(meta, ensure_ascii=False)]
        print(f"{pid}: done -> {out / pid / 'map.html'}", flush=True)
    (out / "summary.txt").parent.mkdir(parents=True, exist_ok=True)
    (out / "summary.txt").write_text("\n".join(summary) + "\n")
    print(f"summary -> {out / 'summary.txt'}")


if __name__ == "__main__":
    sys.exit(main())
