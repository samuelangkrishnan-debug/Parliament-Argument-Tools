"""Who goes under whom: the two questions put to the AI, and how the answers are counted. Used by run.py and test.py alike.

  overview  what is the main claim, and which points are not part of the argument?   3 readings
  whole     with the full speech in view, what does each point go under?             3 readings

The AI answers both with numbers only. Reading more than once and combining follows MIDGARD (ACL 2024). Code combines the trees (tree.py).
data/whole_flat.md is the earlier version of the second question, which showed the points alone. data/whole_topdown.md asks for a nested tree instead,
built from the main claim down. It is not used: it has not been scored.
"""
from __future__ import annotations

import random
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

READINGS = 3
SIZE = 9                                                     # arguments per request, when there are many (the test)


def rows(raw, key="answers") -> list[dict]:
    x = raw.get(key) if isinstance(raw, dict) else None
    return [r for r in x if isinstance(r, dict)] if isinstance(x, list) else []


def whole_number(x) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)


def listing(k: int, texts: list[str], given=None, speech="") -> str:
    return f"ARGUMENT {k}\n" + "\n".join(f"{i}. {t}" for i, t in enumerate(texts, 1)) + (f"\n(The main claim is {given + 1}.)" if given is not None else "") + (f"\n\nTHE FULL TEXT, with each number placed where that point begins\n{speech}" if speech else "")


def put(agent, log: Path, tag: str, items: dict, read, problem: str, accept=None) -> dict:
    """items: {item number: text}. read(item number, answer) -> parsed or None. Sends it back once if anything is missing.
    A good answer is kept whatever the second reply looks like. accept, if given, reads an answer less strictly when no good one came."""
    full, partial = {}, {}

    def missing(raw):
        for a in rows(raw):
            k = a.get("item")
            if not whole_number(k) or k not in items or k in full:
                continue
            if (x := read(k, a)) is not None:
                full[k] = x
            elif accept and (x := accept(k, a)) is not None and len(x) >= len(partial.get(k, ())):
                partial[k] = x
        return [f"argument {k}: {problem}" for k in items if k not in full]
    agent.ask(log, tag, missing, items="\n\n".join(items.values()))
    return {**partial, **full}


def numbered(pieces: list[tuple], keep: list[int]) -> str:
    """The speech with each point's number placed where that point begins. pieces: [(words, [the points that begin there]), ...] in the order spoken.
    Numbers follow keep, as in the list of points; anything set aside stays in the text without a number."""
    return " ".join("".join(f"[{keep.index(i) + 1}] " for i in starts if i in keep) + words for words, starts in pieces)


# ------------------------------------------------------------------ the two questions. base: the number of the first argument in a request

def overview(jobs: list[dict], agent, log: Path, tag: str, base: int) -> list[dict | None]:
    def read(k, a):
        n, m, claim = len(jobs[k - base]["texts"]), a.get("main"), str(a.get("claim") or "").strip()
        if not whole_number(m) or not 0 <= m <= n or (m == 0 and not claim):
            return None
        out = {x[0] - 1: x[1] for x in a.get("out") or [] if isinstance(x, list) and len(x) == 2 and whole_number(x[0]) and 1 <= x[0] <= n and x[0] != m and x[1] in ("aside", "scope")}
        return {"main": m - 1 if m else None, "claim": claim, "out": out}
    got = put(agent, log, tag, {k: listing(k, j["texts"]) for k, j in enumerate(jobs, base)}, read, "give the number of its main claim, or 0 and the claim in words")
    return [got.get(k) for k in range(base, base + len(jobs))]


def links_of(rows_, n: int, skip: int | None) -> dict:
    """[[point, home, "for"/"against"], ...] -> {point: (home, how)}, dropping anything malformed."""
    out = {}
    for x in rows_ if isinstance(rows_, list) else []:
        if isinstance(x, list) and len(x) >= 2 and all(whole_number(v) for v in x[:2]) and 1 <= x[0] <= n and 0 <= x[1] <= n and x[0] != x[1] and x[0] - 1 != skip:
            out[x[0] - 1] = (x[1] - 1 if x[1] else None, "against" if len(x) > 2 and x[2] == "against" else "for")
    return out


def nested(tree, main: int) -> list:
    """{"point": 2, "for": [{"point": 4, ...}], "against": [...]} -> [[point, home, "for"/"against"], ...]. A point named twice is dropped: it has no one place."""
    out, seen, todo = [], Counter(), [(tree, None, "for")]
    while todo:
        x, home, how = todo.pop(0)
        x = {"point": x} if whole_number(x) else x
        if not isinstance(x, dict) or not whole_number(x.get("point")):
            continue
        seen[x["point"]] += 1
        if seen[x["point"]] > 1:
            continue
        if home is not None:
            out.append([x["point"], home, how])
        elif x["point"] != main:
            return []                                        # it must start from the main claim it was given
        todo += [(c, x["point"], k) for k in ("for", "against") for c in (x.get(k) if isinstance(x.get(k), list) else [])]
    return [x for x in out if seen[x[0]] == 1]


def whole(jobs: list[dict], agent, log: Path, tag: str, base: int) -> list[dict | None]:
    """jobs: {"texts", "main", "speech"}; "speech" is left out only to test the points alone. A reading that still misses a few points after being sent back once is used for the points it did place."""
    def links(k, a):
        j = jobs[k - base]
        return {i: v for i, v in links_of(nested(a["tree"], j["main"] + 1) if "tree" in a else a.get("links"), len(j["texts"]), j["main"]).items() if v[0] is not None}

    def full(k, a):
        got = links(k, a)
        return got if len(got) == len(jobs[k - base]["texts"]) - 1 else None

    def most(k, a):
        got = links(k, a)
        return got if len(got) * 10 >= 9 * (len(jobs[k - base]["texts"]) - 1) else None
    got = put(agent, log, tag, {k: listing(k, j["texts"], j["main"], j.get("speech", "")) for k, j in enumerate(jobs, base)}, full,
              "start from its main claim and use every point exactly once", most)
    return [{"home": {i: h for i, (h, _) in got[k].items()}, "as": {i: w for i, (_, w) in got[k].items()}} if k in got else None for k in range(base, base + len(jobs))]


# ------------------------------------------------------------------ several readings of many arguments

def spread(jobs: list[dict | None], times: int, ask, tag: str, workers=4, size=SIZE) -> list[list]:
    """ask(jobs, tag, base) for each reading. Arguments are mixed into different requests each time. -> [reading, ...] per argument. None = skip."""
    many = len(jobs)
    got, work = [[] for _ in range(many)], []
    for s in range(times):
        order = [k for k in range(many) if jobs[k] is not None]
        if many > 1:
            random.Random(s + 1).shuffle(order)
        work += [(s, b // size + 1, order[b:b + size]) for b in range(0, len(order), size)]

    def go(w):
        s, b, part = w
        return s, part, ask([jobs[k] for k in part], f"{tag}_{s + 1}" + (f"_{b}" if many > 1 else ""), s + 1 if many == 1 or size == 1 else 1)      # a new number each time, or a repeat would come from the saved answer
    with ThreadPoolExecutor(workers) as pool:
        for s, part, ans in pool.map(go, work):
            for k, r in zip(part, ans):
                got[k].append((s, r))
    return [[r for _, r in sorted(g, key=lambda x: x[0])] for g in got]


def study(texts: list[list[str]], speeches: list[list[tuple]], agents: dict, log: Path, given=None, times=READINGS, say=lambda s: None) -> list[dict]:
    """Everything the AI is asked about each argument. speeches: the words each argument came from, as numbered() takes them.

    -> per argument: {"texts" (with an unstated main claim added at the end), "worded": bool, "main": i, "mains": Counter, "out": {i: kind}, "out_votes", "whole": [reading, ...]}
    """
    say("finding the main claim, and anything that is not part of the argument")
    first = spread([{"texts": t} for t in texts], times, lambda j, tag, b: overview(j, agents["main"], log, tag, b), "5_overview")
    res = []
    for t, reads in zip(texts, first):
        ok = [r for r in reads if r]
        d = {"texts": list(t), "worded": False, "out_votes": [Counter() for _ in t], "mains": Counter(r["main"] for r in ok if r["main"] is not None), "asked": len(ok)}
        unsaid = [r for r in ok if r["main"] is None]
        d["main"] = given if given is not None else d["mains"].most_common(1)[0][0] if d["mains"] else 0
        if given is None and len(unsaid) * 2 > len(ok):
            d["texts"].append(unsaid[0]["claim"].rstrip("."))
            d["worded"], d["main"] = True, len(t)
            d["out_votes"].append(Counter())
        for r in ok:
            for i, kind in r["out"].items():
                d["out_votes"][i][kind] += 1
        d["out"] = {i: v.most_common(1)[0][0] for i, v in enumerate(d["out_votes"]) if sum(v.values()) * 2 > len(ok) and i != d["main"]}
        d["keep"] = [i for i in range(len(d["texts"])) if i not in d["out"]]
        res.append(d)
    say("working out what goes under what")
    jobs = [{"texts": [d["texts"][i] for i in d["keep"]], "main": d["keep"].index(d["main"]), "speech": numbered(s, d["keep"])} if len(d["keep"]) > 1 else None for d, s in zip(res, speeches)]
    for d, g in zip(res, spread(jobs, times, lambda j, tag, b: whole(j, agents["whole"], log, tag, b), "6_whole")):
        k = d["keep"]
        d["whole"] = [r and {"home": {k[i]: k[j] for i, j in r["home"].items()}, "as": {k[i]: w for i, w in r["as"].items()}} for r in g]
    return res


def count(readings: list[dict], n: int) -> tuple[list[Counter], list[Counter]]:
    """Add readings up: (votes for each home, for/against votes per point and home)."""
    votes, how = [Counter() for _ in range(n)], [Counter() for _ in range(n)]
    for r in readings:
        for i, j in r["home"].items():
            votes[i][j] += 1
            how[i][(j, r["as"].get(i, "for"))] += 1
    return votes, how

