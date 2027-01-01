"""Version 1 of the CQ-tree style: the AI writes main premises over the speaker's boxes ("AI inferred").

Built on the speaker-bound map (guided.py). One request (prompts/synth.md) groups the speaker's boxes under
main premises, up to three levels. Code holds it to the text:
  - a box the speaker linked with their own connective stays under the box they attached it to;
  - every box to file is filed exactly once; objections and replies stay where they are;
  - a main premise has at least two things under it, uses the speaker's words (at least half its content
    words come from the boxes under it) and claims no more than they do (no overstatement, no added
    'not', no condition or hedge dropped from the boxes it sums up);
  - a main premise never joins a claim and its reason ("because", "so" ...).
One retry with the mistakes listed; then code keeps what is valid: a main premise that fails is removed
and its children move up, and an unfiled box keeps its place in the map.
"""
from __future__ import annotations

from pathlib import Path

from critical_question_generator.structuring import _with_retry

from . import layered as L
from .core import GIST_WORDS, JOINERS, faithful, fidelity

MAX_DEPTH, MIN_WORDS = 3, 0.5


def _below_text(item, st, all_text):
    """The speaker's words under a tree item (boxes, and what is attached to them)."""
    kids = L.kids_of(st)
    out = []
    def box(p):
        out.append(st["points"][p]["gist"])
        for x in kids.get(p, []):
            if x in L.fixed(st):
                box(x)
    def walk(it):
        if "box" in it and it["box"] in st["points"]:
            box(it["box"])
        for c in it.get("children") or []:
            walk(c)
    walk(item)
    return " ".join(out)


def check(raw: dict, st: dict) -> list[str]:
    if not isinstance(raw, dict) or not isinstance(raw.get("tree"), list):
        return ['there is no "tree" list']
    todo, fx, fz = set(L.free(st)), L.fixed(st), L.frozen(st)
    ok_to_move = set(L.movable(st))
    problems, seen = [], set()

    def walk(items, depth, path):
        for it in items:
            if not isinstance(it, dict):
                problems.append(f"{path}: an item is not an object")
                continue
            if "box" in it:
                b = it["box"]
                if b not in st["points"]:
                    problems.append(f"{path}: {b!r} is not a box")
                elif b in fx:
                    problems.append(f"{b} is linked by the speaker's own word; leave it under the box they attached it to")
                elif b in fz:
                    problems.append(f"{b} is an objection or reply; it stays where it is")
                elif b in seen:
                    problems.append(f"{b} is filed twice; file each box once")
                elif b == st["conclusion"]:
                    problems.append("the conclusion cannot be filed under itself")
                else:
                    seen.add(b)
                if it.get("children"):
                    walk(it["children"], depth, f"under {b}")
                continue
            text = (it.get("premise") or "").strip()
            kids = it.get("children") or []
            label = f'main premise "{text[:50]}"'
            if not text:
                problems.append(f"{path}: a main premise needs its sentence")
            elif len(text.split()) > GIST_WORDS:
                problems.append(f"{label}: keep it to at most 25 words")
            if depth >= MAX_DEPTH:
                problems.append(f"{label}: at most {MAX_DEPTH} levels of main premises")
            if len(kids) < 2:
                problems.append(f"{label}: it needs at least two things under it, or leave it out")
            if text:
                under = _below_text(it, st, None)
                ok, new = faithful(text, under)
                if ok < MIN_WORDS:
                    problems.append(f"{label}: use the speaker's words from the boxes under it (not theirs: {', '.join(new[:5])})")
                for f in fidelity(text, [under]):
                    if "overstates" in f or "adds a" in f:
                        problems.append(f"{label} {f} by the boxes under it")
                if JOINERS.search(text):
                    problems.append(f"{label}: a main premise states one claim; leave the reasons to the boxes under it")
            walk(kids, depth + 1, label)

    walk(raw["tree"], 0, "the conclusion")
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


def build(raw: dict, st: dict) -> tuple[dict, list[str]]:
    """Keep what is valid; a failing main premise is removed and its children move up."""
    notes, new_points, tree_kids = [], {}, {}
    fx, fz, todo = L.fixed(st), L.frozen(st), set(L.movable(st))
    seen, k = set(), [0]

    def ok_premise(it):
        text = (it.get("premise") or "").strip()
        if not text or len(text.split()) > GIST_WORDS or JOINERS.search(text):
            return None
        under = _below_text(it, st, None)
        if faithful(text, under)[0] < MIN_WORDS or any("overstates" in f or "adds a" in f for f in fidelity(text, [under])):
            return None
        return text

    def walk(items, parent, depth):
        """Children of parent; returns the list placed there."""
        placed = []
        for it in items if isinstance(items, list) else []:
            if not isinstance(it, dict):
                continue
            if "box" in it:
                b = it["box"]
                if b in st["points"] and b in todo and b not in seen:
                    seen.add(b)
                    placed.append(b)
                    if it.get("children"):
                        sub = walk(it["children"], b, depth)
                        if sub:
                            tree_kids.setdefault(b, []).extend(sub)
                continue
            text = ok_premise(it) if depth < MAX_DEPTH else None
            if text:
                k[0] += 1
                hid = f"H{k[0]}"
                sub = walk(it.get("children"), hid, depth + 1)
                if len(sub) >= 2:
                    new_points[hid] = {"ns": [], "unstated": True, "gist": text, "origin": "inferred"}
                    tree_kids[hid] = sub
                    placed.append(hid)
                    continue
                placed.extend(sub)
                notes.append(f'main premise "{text[:40]}" removed: fewer than two things under it')
            else:
                if (it.get("premise") or "").strip():
                    notes.append(f'main premise "{(it.get("premise") or "")[:40]}" removed: it strayed from the speaker\'s words')
                placed.extend(walk(it.get("children"), parent, depth))
        return placed

    drop = {}
    for x in (raw or {}).get("unconnected") or []:
        b = (x or {}).get("box") if isinstance(x, dict) else x
        if b in todo and b not in seen:
            seen.add(b)
            drop[b] = str((x.get("why") if isinstance(x, dict) else "") or "the AI found no link to the argument").strip()
    top = walk((raw or {}).get("tree"), st["conclusion"], 0)
    tree_kids[st["conclusion"]] = top
    out = L.relay(st, tree_kids, new_points, notes, drop)
    return out, notes


def synthesize(st: dict, passage: str, speaker: str, pdir: Path, agents: dict, retries: int = 1) -> dict:
    raw, problems, tries = _with_retry(agents["synth"], pdir, "a3_synth", lambda r: check(r, st), retries,
                                       passage=passage, speaker=speaker, outline=L.outline(st),
                                       free=", ".join(L.free(st)) or "(none)")
    out, notes = build(raw, st)
    out["meta"] = dict(st.get("meta", {})) | {"synthesis": {"model": agents["synth"].model, "attempts": tries,
                                                             "problems_after_retry": problems, "fixed_by_code": notes,
                                                             "main_premises": sum(1 for p in out["points"] if p.startswith("H"))}}
    return out
