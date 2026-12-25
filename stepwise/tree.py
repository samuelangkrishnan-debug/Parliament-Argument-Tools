"""The parts done by code alone: the speaker's own clues, and the algorithm that builds the tree from the scores.

The tree is the best-scoring one overall (Chu-Liu-Edmonds), as in Evidence Graphs (Peldszus & Stede, EMNLP 2015).
There is no limit on how many reasons sit under a point.
"""
from __future__ import annotations

import math
import re

REASON = {"because", "since", "as", "for"}
CONTRAST = {"but", "however", "yet", "although", "though", "nevertheless", "still", "admittedly", "whereas", "while", "despite", "nonetheless", "even"}
EXAMPLE = {"example", "instance"}
STRENGTH = {"must": "must", "should": "should", "shouldn't": "should", "ought": "should", "may": "might", "might": "might", "could": "might",
            "perhaps": "might", "maybe": "might", "possibly": "might", "probably": "probably", "likely": "probably", "never": "never",
            "always": "always", "all": "all", "every": "all", "most": "most", "many": "many", "some": "some", "often": "often",
            "usually": "often", "sometimes": "sometimes", "rarely": "rarely", "if": "if", "unless": "unless"}


def words(t: str) -> list[str]:
    return re.findall(r"[a-z]+(?:'[a-z]+)?", t.lower().replace("’", "'"))


def points_back(opening: str) -> str:
    """The linking word that suggests a point goes under the one just before it, or ""."""
    w = words(opening)
    for x in w[:1]:
        if x in REASON:
            return x
    for x in w[:3]:
        if x in CONTRAST:
            return x
    return next((x for x in w[:4] if x in EXAMPLE), "")


def strength_changes(statement: str, source: str) -> list[str]:
    """Words like might, most and must that the rewrite added. (Dropped ones are left to the checker: a sentence can hold two points.)"""
    s, o = {STRENGTH[w] for w in words(statement) if w in STRENGTH}, {STRENGTH[w] for w in words(source) if w in STRENGTH}
    return sorted(s - o) if "?" not in source else sorted((s - o) - {"should", "must"})


def best_tree(n: int, root: int, score) -> list[int]:
    """parent[i] for every point, -1 for the root: the tree with the highest total score(child, parent)."""
    def solve(nodes: list, edges: dict) -> set:             # edges: {(parent, child): weight}; returns the edges to keep
        best = {}
        for (u, v), w in edges.items():
            if v not in best or w > edges[(best[v], v)]:
                best[v] = u
        loop = None
        for start in nodes:                                 # do the best choices run in a circle?
            seen, v = [], start
            while v in best and v not in seen:
                seen.append(v)
                v = best[v]
            if v in seen:
                loop = seen[seen.index(v):]
                break
        if not loop:
            return {(u, v) for v, u in best.items()}
        new, small, came = ("loop", *loop), {}, {}          # treat the circle as one point and solve again
        for (u, v), w in edges.items():
            e = (new if u in loop else u, new if v in loop else v)
            if e[0] == e[1]:
                continue
            w -= edges[(best[v], v)] if v in loop else 0
            if e not in small or w > small[e]:
                small[e], came[e] = w, (u, v)
        kept = {came[e] for e in solve([x for x in nodes if x not in loop] + [new], small)}
        entered = {v for _, v in kept}
        return kept | {(best[v], v) for v in loop if v not in entered}

    parent = [-1] * n
    for u, v in solve(list(range(n)), {(u, v): score(v, u) for v in range(n) if v != root for u in range(n) if u != v}):
        parent[v] = u
    return parent


def share(homes: dict) -> dict:
    """Scores out of 10 -> each home's share, squared so a clear winner stays clear."""
    s = {h: max(0.0, float(x)) ** 2 for h, x in homes.items()}
    t = sum(s.values())
    return {h: x / t for h, x in s.items()} if t else {}


def assemble(n: int, root: int, homes: list[dict], hints: list[str]) -> tuple[list[int], list[list[str]]]:
    """homes[i] = {home: score}. Returns (parents, what to check about each point)."""
    p = [share(h) for h in homes]
    parent = best_tree(n, root, lambda c, u: math.log(p[c].get(u, 0) + 1e-4))
    flags = []
    for i in range(n):
        f, ranked = [], sorted(homes[i].items(), key=lambda x: -x[1])
        if i != root:
            if not p[i]:
                f.append("the AI found no home for it")
            elif len(ranked) > 1 and ranked[0][1] - ranked[1][1] < 2:
                f.append("two homes scored almost the same")
            elif parent[i] != ranked[0][0]:
                f.append("moved to stop the tree going in a circle")
            clue = i - 1 if hints[i] and i > 0 else root
            if clue != parent[i]:
                f.append(f'the speaker\'s "{hints[i]}" points to the line before' if hints[i] else "no linking word ties it to this")
        flags.append(f)
    return parent, flags
