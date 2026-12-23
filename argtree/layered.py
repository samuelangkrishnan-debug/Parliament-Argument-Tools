"""What the synthesis and Walton versions share: the speaker-bound map (guided.py) as a tree of boxes,
which boxes the speaker fixed in place with their own words, and how a new hierarchy is laid over it.

A box is FIXED when the speaker linked it with a connective ("since", "so", "for example"): it always stays
under the box the speaker attached it to, and moves with it. A box is FREE when its place was the AI's
reading (or it hangs straight from the conclusion): the second step may file it anywhere. Objections and
replies, and everything under them, stay where they are.
"""
from __future__ import annotations


def kids_of(st: dict) -> dict:
    out = {}
    for s in st["supports"]:
        for g in s["groups"]:
            out.setdefault(s["claim"], []).extend(g)
    return out


def parent_of(st: dict) -> dict:
    return {x: c for c, xs in kids_of(st).items() for x in xs}


LOCKING = {"because", "since", "as", "given that", "so", "therefore", "thus", "hence", "which means", "that means",
           "this means", "that's why", "that’s why", "which is why", "and so", "as a result", "for example",
           "for instance"}


def fixed(st: dict) -> set:
    """Boxes the speaker placed with a reason, result or example connective. A contrast ("but", "however")
    or an addition ("also", "in addition") says nothing about what a box supports, so it does not fix it."""
    return {p for p, l in st.get("links", {}).items()
            if l.get("said") and str(l.get("word") or "").lower().strip(" ,.") in LOCKING}


def frozen(st: dict) -> set:
    """Objections, replies and everything under them: not moved."""
    kids, out = kids_of(st), set()
    todo = [o["point"] for o in st["objections"]] + [a["point"] for a in st["answers"]]
    while todo:
        x = todo.pop()
        if x not in out:
            out.add(x)
            todo += kids.get(x, [])
    return out


def free(st: dict) -> list:
    """Boxes the second step must file: those hanging straight from the conclusion, not fixed, not frozen.
    (Boxes the map nested under another box come along with it, unless the step moves them.)"""
    fx, fz = fixed(st), frozen(st)
    return [x for x in kids_of(st).get(st["conclusion"], []) if x not in fx and x not in fz]


def movable(st: dict) -> list:
    """Every box the second step may file somewhere else: reachable through supports, not fixed, not frozen."""
    kids, fx, fz = kids_of(st), fixed(st), frozen(st)
    order, todo, seen = [], list(kids.get(st["conclusion"], [])), set()
    while todo:
        x = todo.pop(0)
        if x in seen:
            continue
        seen.add(x)
        if x not in fx and x not in fz:
            order.append(x)
        todo += kids.get(x, [])
    return order


def outline(st: dict) -> str:
    """The map as an indented list for a prompt, marking what is fixed."""
    kids, fx = kids_of(st), fixed(st)
    obj = {}
    for o in st["objections"]:
        obj.setdefault(o["against"], []).append(o["point"])
    rep = {}
    for a in st["answers"]:
        rep.setdefault(a["answers"], []).append(a["point"])
    lines, seen = [], set()

    def text(p):
        return " ".join(st["points"][p]["gist"].split())

    def go(p, depth, how):
        if p in seen:
            return
        seen.add(p)
        lines.append("  " * depth + f"{p}{how}: {text(p)}")
        for x in kids.get(p, []):
            l = st["links"].get(x, {})
            go(x, depth + 1, f' (FIXED: the speaker linked it with "{l.get("word")}")' if x in fx else "")
        for x in obj.get(p, []):
            go(x, depth + 1, " (objection, stays)")
        for x in rep.get(p, []):
            go(x, depth + 1, " (reply, stays)")

    go(st["conclusion"], 0, " (CONCLUSION)")
    return "\n".join(lines)


def relay(st: dict, tree_kids: dict, new_points: dict, notes: list, drop: dict | None = None) -> dict:
    """A new hierarchy over the boxes. tree_kids: {parent: [children]} for the conclusion, the new nodes and
    any box the second step files things under. Fixed boxes keep their speaker parent; frozen ones stay.
    Returns a new stage-2 structure."""
    old_kids, fx, fz = kids_of(st), fixed(st), frozen(st)
    drop = drop or {}                                    # boxes the step left unconnected, with why
    placed = {x for xs in tree_kids.values() for x in xs} | set(drop)
    supports = {}
    for p, xs in tree_kids.items():
        supports.setdefault(p, []).extend(xs)
    for p, xs in old_kids.items():                        # the speaker's own links come along, unchanged
        for x in xs:
            if (x in fx or x in fz) and x not in placed:
                supports.setdefault(p, []).append(x)
                placed.add(x)
    for x in movable(st):                                 # anything the step left out keeps its old place
        if x not in placed:
            p = parent_of(st).get(x, st["conclusion"])
            supports.setdefault(p if p in st["points"] else st["conclusion"], []).append(x)
            placed.add(x)
            if x in free(st):
                notes.append(f"{x} was not filed; kept where the map had it")
    links = dict(st["links"])
    for p, xs in tree_kids.items():
        for x in xs:
            if x in st["points"] and x not in fx:
                links[x] = {"word": None, "said": False}
    points = dict(st["points"]) | new_points
    out = dict(st)
    out.update(points=points, links=links,
               supports=[{"claim": p, "groups": [xs]} for p, xs in supports.items() if xs])
    if drop:                                             # what no longer hangs from the conclusion goes to the side
        reach, todo, kids = set(), [st["conclusion"]], kids_of(out)
        while todo:
            x = todo.pop()
            if x not in reach:
                reach.add(x)
                todo += kids.get(x, [])
        reach |= frozen(st)
        out["unplaced"] = list(dict.fromkeys(list(st.get("unplaced", [])) + [x for x in points if x not in reach and x in st["points"]]))
        out["why"] = dict(st.get("why") or {}) | {b: w for b, w in drop.items()}
        out["supports"] = [x for x in out["supports"] if x["claim"] in reach]
    return out
