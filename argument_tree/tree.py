"""The parts done by code alone: a check on rewording, and the algorithm that builds the tree from the readings.

The tree is the best-scoring one overall (Chu-Liu-Edmonds), as in Evidence Graphs (Peldszus & Stede, EMNLP 2015).
There is no limit on how many reasons sit under a point.
"""
from __future__ import annotations

import math
import re

STRENGTH = {"must": "must", "should": "should", "shouldn't": "should", "ought": "should", "may": "might", "might": "might", "could": "might",
            "perhaps": "might", "maybe": "might", "possibly": "might", "probably": "probably", "likely": "probably", "never": "never",
            "always": "always", "all": "all", "every": "all", "most": "most", "many": "many", "some": "some", "often": "often",
            "usually": "often", "sometimes": "sometimes", "rarely": "rarely", "if": "if", "unless": "unless"}


def words(t: str) -> list[str]:
    return re.findall(r"[a-z]+(?:'[a-z]+)?", t.lower().replace("’", "'"))


OPENERS = re.compile(r"^(?:(?:and|but|so|or) )?(?:for example|for instance|first of all|in addition|even though|even if|because|since|as(?! (?:long|soon|far|well)\b)|for"
                     r"|therefore|thus|so|hence|consequently|accordingly|but|however|yet|although|though|nevertheless|nonetheless|still|admittedly|whereas|while|despite"
                     r"|also|moreover|furthermore|besides|additionally|and|plus|secondly|firstly|finally|then)\b", re.I)


def strength_changes(statement: str, source: str) -> list[str]:
    """Words like might, most and must that the rewrite added. (Dropped ones are left to the checker: a sentence can hold two points.)"""
    s, o = {STRENGTH[w] for w in words(statement) if w in STRENGTH}, {STRENGTH[w] for w in words(source) if w in STRENGTH}
    new = s - o - {"should"}                                 # "Keep it open" fairly becomes "it should stay open"; the checker judges those
    return sorted(new - {"must"} if "?" in source else new)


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


def assemble(votes: list[dict], root: int, out: dict, runs: int, readings: list[dict] | None = None) -> tuple[list, list[int]]:
    """Several readings of the same argument -> one tree. votes[i] = {home: count}; out = points already set aside; runs = how many readings.

    A point goes where most readings put it. If no place has more than half, it goes under the narrowest claim that most readings put it
    somewhere below (needs the readings themselves). If they share only the main claim, it is left unplaced, with whatever sits under it.
    Returns (parents: -1 for the main claim, None for a point outside the tree; the unplaced points).
    """
    n = len(votes)
    keep = [i for i in range(n) if i not in out]

    def score(c, u):
        return math.log(votes[keep[c]].get(keep[u], 0) + (0.02 if keep[u] == root else 0.01))
    small = best_tree(len(keep), keep.index(root), score)
    parent, loose = [None] * n, []
    for c, i in enumerate(keep):
        parent[i] = -1 if i == root else keep[small[c]]
    weak = [i for i in keep if i != root and votes[i].get(parent[i], 0) * 2 <= runs]
    above = [{i: _above(r["home"], i) for i in weak} for r in readings or []]
    for i in weak:
        j = parent[i]
        while j != root and sum(j in a[i] for a in above) * 2 <= runs:
            j = parent[j] if parent[j] is not None else root
        parent[i] = j
        if j == root:
            parent[i] = None
            loose.append(i)
    return parent, loose


def _above(home: dict, i: int) -> set:
    """Every point that i sits somewhere below in one reading."""
    seen = set()
    while i in home and home[i] not in seen:
        i = home[i]
        seen.add(i)
    return seen
