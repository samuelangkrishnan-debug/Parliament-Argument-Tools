"""Writes the interactive page for a map: viewer.html with the map's JSON put inside it."""
from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
VIEWER = HERE / "viewer.html"
D3 = HERE / "vendor" / "d3.min.js"          # D3 v7.9.0, ISC licence (vendor/LICENSE-d3.txt), bundled so the page works offline
SLOT, D3_SLOT = "/*MAP_JSON*/", "/*D3_JS*/"


def page(m: dict) -> str:
    html = VIEWER.read_text()
    assert SLOT in html, "viewer.html has lost its data slot"
    data = json.dumps(m, ensure_ascii=False).replace("</", "<\\/").replace("<!--", "<\\!--")
    d3 = D3.read_text().replace("</script", "<\\/script")
    return html.replace(D3_SLOT, d3, 1).replace(SLOT, data, 1)


def write_page(m: dict, path: Path) -> Path:
    path = Path(path)
    path.write_text(page(m))
    return path
