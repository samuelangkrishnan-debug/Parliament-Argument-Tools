"""Version 2 of the CQ-tree style: the argument types supply the main premises; the AI only matches and files.

Built on the speaker-bound map (guided.py). One request (prompts/frame.md) picks the conclusion's argument
type from the Walton compendium, fills its slots with phrases from the passage, and files the speaker's
boxes under that type's premises. A premise with more than three boxes must get its own argument type, so
the tree goes down level by level as the CQ trees did (at most three levels). The premise wording comes
from the compendium's templates (smoothed into plain grammar afterwards), never from the AI. Premises nobody
argues become Checklist items. Code checks: exact scheme ids and premise numbers, every slot filled with
words from the passage, every box to file filed once, the speaker's own links kept, crowded premises
organised. One retry; then code keeps what is valid and leaves anything unfiled where the map had it.
"""
from __future__ import annotations

from pathlib import Path

from critical_question_generator.structuring import _with_retry

from . import layered as L
from .core import faithful
from .walton import catalogue, describe, library

MAX_DEPTH, CROWD = 3, 3


def _frames(fr, depth=0):
    if not isinstance(fr, dict):
        return
    yield fr, depth
    for pr in fr.get("premises") or []:
        for c in (pr or {}).get("children") or []:
            if isinstance(c, dict) and isinstance(c.get("frame"), dict):
                yield from _frames(c["frame"], depth + 1)


def check(raw: dict, st: dict, passage: str) -> list[str]:
    if not isinstance(raw, dict) or not isinstance(raw.get("frame"), dict):
        return ['"frame" is missing: give the conclusion an argument type']
    lib = library()["schemes"]
    todo, fx, fz = set(L.free(st)), L.fixed(st), L.frozen(st)
    ok_to_move = set(L.movable(st))
    problems, seen = [], set()

    def place(b, where):
        if b not in st["points"]:
            problems.append(f"{where}: {b!r} is not a box")
        elif b in fx:
            problems.append(f"{b} is linked by the speaker's own word; file the box it hangs from instead")
        elif b in fz:
            problems.append(f"{b} is an objection or reply; it stays where it is")
        elif b in seen:
            problems.append(f"{b} is filed twice; file each box once")
        else:
            seen.add(b)

    for fr, depth in _frames(raw["frame"]):
        sid = fr.get("scheme")
        if depth >= MAX_DEPTH:
            problems.append(f"at most {MAX_DEPTH} levels of argument types")
            continue
        if sid not in lib:
            problems.append(f"argument type {sid!r} is not in the list; use an exact id")
            continue
        b = fr.get("bindings") or {}
        for v in lib[sid].get("variables") or []:
            val = str(b.get(v) or "").strip()
            if not val:
                problems.append(f"{sid}: slot {v} is empty; fill every slot with a phrase from the passage")
            elif faithful(val, passage)[0] < 0.6:
                problems.append(f"{sid}: slot {v} (\"{val[:40]}\") is not in the speaker's words")
        k, nums = len(lib[sid].get("premises") or []), set()
        for pr in fr.get("premises") or []:
            i = (pr or {}).get("i")
            if not isinstance(i, int) or not 1 <= i <= k or i in nums:
                problems.append(f"{sid}: premise {i!r} does not exist or is listed twice (it has {k})")
                continue
            nums.add(i)
            if pr.get("stated_by"):
                place(pr["stated_by"], f"{sid} premise {i}")
            boxes = [c["box"] for c in pr.get("children") or [] if isinstance(c, dict) and "box" in c]
            for x in boxes:
                place(x, f"{sid} premise {i}")
            has_frame = any(isinstance(c, dict) and "frame" in c for c in pr.get("children") or [])
            if len(boxes) > CROWD and not has_frame and depth + 1 < MAX_DEPTH:
                problems.append(f"{sid} premise {i} has {len(boxes)} boxes under it; give it its own argument type "
                                "and file them under that type's premises")
    for x in raw.get("unfitted") or []:
        place(x, "unfitted")
    for x in raw.get("unconnected") or []:
        b = (x or {}).get("box") if isinstance(x, dict) else x
        if b not in ok_to_move:
            problems.append(f"unconnected: {b!r} is not a box you can move")
        elif b in seen:
            problems.append(f"{b} is both filed and unconnected; choose one")
        else:
            seen.add(b)
    missing = [b for b in todo if b not in seen]
    if missing:
        problems.append("these boxes are not filed: " + ", ".join(missing))
    return problems


def build(raw: dict, st: dict) -> tuple[dict, list[str], list[dict]]:
    lib = library()["schemes"]
    todo = set(L.movable(st))
    notes, new_points, tree_kids, frames, seen, k = [], {}, {}, [], set(), [0]

    def take(b):
        if b in st["points"] and b in todo and b not in seen:
            seen.add(b)
            return b
        return None

    def lay(fr, claim, depth):
        """The premises of claim's argument type: boxes where argued, checklist items where not."""
        sid = (fr or {}).get("scheme")
        if sid not in lib or depth >= MAX_DEPTH:
            return []
        b = {v: str(x).strip() for v, x in (fr.get("bindings") or {}).items() if str(x or "").strip()}
        d = describe(sid, b)
        rec = {"claim": claim, "id": sid, "title": d["title"], "bindings": b, "missing": [], "stated": [],
               "assumptions": d["assumptions"], "exceptions": d["exceptions"]}
        given = {}
        for pr in fr.get("premises") or []:
            if isinstance(pr, dict) and isinstance(pr.get("i"), int) and 1 <= pr["i"] <= len(d["premises"]):
                given.setdefault(pr["i"], pr)
        group = []
        for i, text in enumerate(d["premises"], 1):
            pr = given.get(i, {})
            node = take(pr.get("stated_by")) if pr.get("stated_by") else None
            below = []
            for c in pr.get("children") or []:
                if not isinstance(c, dict):
                    continue
                if "box" in c:
                    x = take(c["box"])
                    if x:
                        below.append(x)
                elif isinstance(c.get("frame"), dict):
                    below.append(("frame", c["frame"]))
            if node:
                rec["stated"].append({"point": node, "premise": text})
            elif below:
                k[0] += 1
                node = f"S{k[0]}"
                new_points[node] = {"ns": [], "unstated": True, "gist": text, "origin": "scheme", "scheme": d["title"]}
            else:
                rec["missing"].append(text)
                continue
            kids = []
            for x in below:
                if isinstance(x, tuple):
                    kids += lay(x[1], node, depth + 1)
                else:
                    kids.append(x)
            if kids:
                tree_kids.setdefault(node, []).extend(kids)
            group.append(node)
        frames.append(rec)
        return group

    drop = {}
    for x in (raw or {}).get("unconnected") or []:
        bx = (x or {}).get("box") if isinstance(x, dict) else x
        if take(bx):
            drop[bx] = str((x.get("why") if isinstance(x, dict) else "") or "the AI found no link to the argument").strip()
    top = lay((raw or {}).get("frame"), st["conclusion"], 0)
    if not top:
        notes.append("no usable argument type for the conclusion; the map is kept as it was")
    extra = [x for x in (take(b) for b in (raw or {}).get("unfitted") or []) if x]
    tree_kids[st["conclusion"]] = top + extra
    out = L.relay(st, tree_kids, new_points, notes, drop)
    return out, notes, frames


def fit(st: dict, passage: str, speaker: str, pdir: Path, agents: dict, retries: int = 1) -> dict:
    raw, problems, tries = _with_retry(agents["frame"], pdir, "a3_frame", lambda r: check(r, st, passage), retries,
                                       passage=passage, speaker=speaker, outline=L.outline(st),
                                       free=", ".join(L.free(st)) or "(none)", catalogue=catalogue())
    out, notes, frames = build(raw, st)
    out["frames"] = frames
    out["meta"] = dict(st.get("meta", {})) | {"frame": {"model": agents["frame"].model, "attempts": tries,
                                                         "problems_after_retry": problems, "fixed_by_code": notes,
                                                         "types": [f["title"] for f in frames]}}
    return out
