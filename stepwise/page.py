"""The tree as one page that works offline (page.html), and as Argdown."""
from __future__ import annotations

import json
from pathlib import Path


def page(data: dict) -> str:
    safe = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    return (Path(__file__).with_name("page.html")).read_text().replace("/*DATA*/null", safe)


def argdown(points: list[dict]) -> str:
    """The same tree in Argdown (argdown.org), the open format other argument tools read. + supports, - attacks."""
    out = []

    def line(p, depth, sign=""):
        said = " ".join(p["said"]).replace("*/", "* /")
        out.append("  " * depth + (sign + " " if sign else "") + f'[{p["id"]}]: {p["text"]}.' + (f"  /* {said} */" if said else ""))
        for c in points:
            if c["under"] == p["id"]:
                line(c, depth + 1, "-" if c["against"] else "+")
    line(next(p for p in points if p["kind"] == "main"), 0)
    return "\n".join(out) + "\n"
