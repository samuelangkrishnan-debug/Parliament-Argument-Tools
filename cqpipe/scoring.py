"""Scoring and ranking. Pure code, no model calls.

How much of the argument rests on a point ("load"):
- the conclusion has weight 1;
- linked reasons each carry their claim's full weight (each one is a single point of failure);
- convergent reasons split it (knocking one out leaves the others standing);
- every step away from the conclusion multiplies by `decay` (0.85).

score = load x confidence x importance weight
  confidence = share of analyst votes saying "contested" (1.0 with one vote)
  importance = the analyst's 1-3 rating of how much the argument depends on the point,
               weighted 3 -> 1.0, 2 -> 0.6, 1 -> 0.3
Load comes from the tree's shape; importance from the analyst's judgement. Load alone can't separate
points at the same depth (they tie), which is why importance is there.
"""

from __future__ import annotations

from .checks import normalize, similarity

DECAY = 0.85
IMPORTANCE_WEIGHT = {3: 1.0, 2: 0.6, 1: 0.3}


# ------------------------------------------------------------------ tree


def set_weights(structure: dict) -> None:
    """Adds depth and weight to every node in a structure (in place)."""
    nodes = {n["id"]: n for n in structure["nodes"]}
    by_claim = {s["claim"]: s for s in structure["steps"]}
    for n in nodes.values():
        n["depth"], n["weight"] = None, 0.0
    root = nodes["n1"]
    root["depth"], root["weight"] = 0, 1.0
    frontier = ["n1"]
    while frontier:
        nxt = []
        for nid in frontier:
            step = by_claim.get(nid)
            if not step:
                continue
            parent = nodes[nid]
            share = 1.0 if step["link"] == "linked" or len(step["reasons"]) <= 1 else 1.0 / len(step["reasons"])
            for r in step["reasons"]:
                child = nodes[r]
                w = parent["weight"] * share
                if child["depth"] is None:
                    child["depth"], child["weight"] = parent["depth"] + 1, w
                    nxt.append(r)
                elif w > child["weight"]:
                    child["weight"] = w
        frontier = nxt


def leaves(structure: dict) -> list[str]:
    claims = {s["claim"] for s in structure["steps"]}
    return [n["id"] for n in structure["nodes"] if n["id"] not in claims]


def outline(structure: dict) -> str:
    nodes = {n["id"]: n for n in structure["nodes"]}
    by_claim = {s["claim"]: s for s in structure["steps"]}
    lines = []

    def walk(nid, indent, seen):
        lines.append(f"{'    ' * indent}[{nid}] {nodes[nid]['text']}")
        if nid in seen:
            return
        seen.add(nid)
        for r in by_claim.get(nid, {}).get("reasons", []):
            walk(r, indent + 1, seen)

    walk("n1", 0, set())
    return "\n".join(lines)


def steps_text(structure: dict) -> str:
    nodes = {n["id"]: n for n in structure["nodes"]}
    claims = {s["claim"] for s in structure["steps"]}
    out = []
    for s in structure["steps"]:
        reasons = "; ".join(
            f"[{r}] {nodes[r]['text']}" + (" (supported further)" if r in claims else "") for r in s["reasons"]
        ) or "(none: the claim is simply asserted)"
        out.append(f"{s['id']}: CLAIM [{s['claim']}] {nodes[s['claim']]['text']}\n    REASONS ({s['link']}): {reasons}")
    return "\n".join(out)


# ------------------------------------------------------------------ analysis -> points


def flatten(analysis: dict, structure: dict, max_depth: int = 2) -> list[dict]:
    """Turn the analyst's items (with nested sub_premises) into a flat list of points with load.
    'unclear' with sub-premises -> 'broken down' (its parts are scored instead);
    'unclear' without them, or at the depth cap -> 'contested'."""
    nodes = {n["id"]: n for n in structure["nodes"]}
    steps = {s["id"]: s for s in structure["steps"]}
    points = []

    def add_subs(parent, subs, level):
        n = max(1, len(subs))
        share = 1.0 if parent.get("sub_link", "linked") == "linked" else 1.0 / n
        for s in subs:
            p = {
                "id": s["id"], "kind": s.get("kind") if s.get("kind") in ("soundness", "validity") else "soundness",
                "target": s["id"], "step": parent["step"], "text": s.get("text", ""), "quote": None,
                "inferred": True, "term": None, "warrant": None,
                "status": s.get("status", "unclear"), "confidence": s.get("confidence"),
                "importance": s.get("importance", parent["importance"]),
                "why": s.get("why", ""), "same_as": s.get("same_as"),
                "depth": parent["depth"] + 1, "weight": parent["weight"] * share, "level": level,
            }
            settle(p, s.get("sub_premises") or [], s.get("sub_link"), level)

    def settle(p, subs, sub_link, level):
        if p["status"] not in ("assumable", "contested", "unclear"):
            p["status"] = "unclear"
        if p["status"] == "unclear":
            if subs and level < max_depth:
                p["status"] = "broken down"
            else:
                p["status"] = "contested"
                p["why"] += " (still unclear; treated as contested)"
        if p["confidence"] is None:
            p["confidence"] = {"contested": 1.0, "assumable": 0.0}.get(p["status"], 0.5)
        p["load"] = round(p["weight"] * DECAY ** p["depth"], 4)
        w = IMPORTANCE_WEIGHT.get(p.get("importance", 2), 0.6)
        p["score"] = round(p["load"] * p["confidence"] * w, 4) if p["status"] == "contested" else 0.0
        points.append(p)
        if p["status"] == "broken down":
            add_subs({**p, "sub_link": sub_link or "linked"}, subs, level + 1)

    for it in analysis.get("items", []):
        step = steps[it["step"]]
        kind = it["kind"]
        inferred_node = False
        if kind == "validity":
            claim = nodes[step["claim"]]
            target, text, quote = it["step"], claim["text"], None
            depth, weight = claim["depth"] + 1, claim["weight"]
        else:
            node = nodes[it["node"]]
            target, text, quote = it["node"], node["text"], node.get("quote")
            inferred_node = bool(node.get("inferred"))
            depth, weight = node["depth"], node["weight"]
        p = {
            "id": it["id"], "kind": kind, "target": target, "step": it["step"], "text": text, "quote": quote,
            "inferred": inferred_node, "term": it.get("term"), "warrant": it.get("warrant") or None,
            "status": it.get("status", "unclear"), "confidence": it.get("confidence"), "why": it.get("why", ""),
            "importance": it.get("importance", 2),
            "same_as": it.get("same_as"), "depth": depth, "weight": weight, "level": 0,
        }
        settle(p, it.get("sub_premises") or [], it.get("sub_link"), 0)
    return points


# ------------------------------------------------------------------ ranking


def about(p: dict) -> str:
    """What a point is about, for spotting duplicates."""
    if p["kind"] == "definition":
        return p.get("term") or ""
    if p["kind"] == "validity":
        return p.get("warrant") or p["text"]
    return p["text"]


def rank(points: list[dict], n: int = 3, bonus: float = 0.1, dup_threshold: float = 0.5) -> tuple[list[dict], list[dict]]:
    """Returns (chosen, ranking).
    1. Groups: the analyst's same_as links, plus a word-overlap backstop for anything it missed.
       Only points of the same kind are grouped. Each group is represented by its best member,
       preferring something the speaker actually said (stated beats inferred if within 80%);
       a group of k members gets a (k-1) x 10% bonus: a point reached by several routes matters.
    2. Picks the top n, at most one per (target, kind) unless that leaves fewer than n."""
    open_pts = [p for p in points if p["status"] == "contested"]
    by_id = {p["id"]: p for p in open_pts}

    parent = {pid: pid for pid in by_id}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        if a in by_id and b in by_id and by_id[a]["kind"] == by_id[b]["kind"]:
            parent[find(a)] = find(b)

    for p in open_pts:
        if p.get("same_as"):
            union(p["id"], p["same_as"])
    for a in open_pts:
        for b in open_pts:
            if a["id"] < b["id"] and a["kind"] == b["kind"] and similarity(about(a), about(b)) >= dup_threshold:
                union(a["id"], b["id"])

    groups: dict[str, list[dict]] = {}
    for p in open_pts:
        groups.setdefault(find(p["id"]), []).append(p)

    reps = []
    for members in groups.values():
        members.sort(key=lambda p: -p["score"])
        best = members[0]
        stated = [m for m in members if not m["inferred"]]
        rep = dict(stated[0] if stated and stated[0]["score"] >= 0.8 * best["score"] else best)
        rep["group"] = [m["id"] for m in members]
        rep["rank_score"] = round(best["score"] * (1 + bonus * (len(members) - 1)), 4)
        reps.append(rep)
    reps.sort(key=lambda p: (-p["rank_score"], p["inferred"], p["depth"]))

    chosen: list[dict] = []
    for strict in (True, False):
        for p in reps:
            if len(chosen) >= n:
                break
            if p in chosen:
                continue
            if strict and any(c["target"] == p["target"] and c["kind"] == p["kind"] for c in chosen):
                continue
            chosen.append(p)
    return chosen, reps


def describe(p: dict, structure: dict) -> str:
    """How a chosen point is shown to the writer."""
    nodes = {n["id"]: n for n in structure["nodes"]}
    steps = {s["id"]: s for s in structure["steps"]}
    if p["kind"] == "validity" and not p["inferred"]:
        s = steps[p["step"]]
        reasons = "; ".join(nodes[r]["text"] for r in s["reasons"])
        link = f" Unstated link it relies on: {p['warrant']}." if p.get("warrant") else ""
        return f"[{p['id']}] VALIDITY. Claim: {nodes[s['claim']]['text']}. Reasons given: {reasons}.{link}"
    if p["kind"] == "definition":
        return f"[{p['id']}] DEFINITION. Term: \"{p['term']}\" in the claim: {p['text']}."
    where = (f'quoted: "{p["quote"]}"' if p.get("quote")
             else "not stated in the passage: word the question using the passage's own terms")
    label = "VALIDITY" if p["kind"] == "validity" else "SOUNDNESS"
    return f"[{p['id']}] {label}. {'Link' if label == 'VALIDITY' else 'Premise'} in question: {p['text']} ({where})."


def same_question(a: str, b: str) -> bool:
    return normalize(a) == normalize(b)
