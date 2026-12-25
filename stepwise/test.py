"""How often does the AI put a point where a person put it?  45 short arguments whose trees were drawn by people.

  python3 -m stepwise.test                 both ways, about 24 requests
  python3 -m stepwise.test --only homes    version 1's way: each point sees only its possible homes
  python3 -m stepwise.test --only whole    the whole argument at once
  python3 -m stepwise.test --model gemini-3.8-flash

Both ways read the same words, with opening words like "because" and "but" removed. In the first, points from the same text never share a
request, so the AI cannot piece the argument together. Texts: data/human_trees.json.
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from cqpipe.llm import QuotaExhausted

from .run import SMALL, find_main, load, near_homes, place, rows, spent
from .tree import assemble, points_back

OPENING = re.compile(r"^(?:and |but |so |or )?(?:because|since|as|for|therefore|thus|so|hence|consequently|accordingly|but|however|yet|although|though|even though"
                     r"|even if|nevertheless|nonetheless|still|admittedly|whereas|while|despite|also|moreover|furthermore|besides|additionally|in addition|and|plus"
                     r"|secondly|firstly|first of all|finally|then|for example|for instance)\b[ ,]*", re.I)
BEFORE = {"everything under the first sentence": 41, "small trained model (RoBERTa)": 64, "Claude, reading the whole text": 77}


def bare(t: str) -> str:
    s = OPENING.sub("", t).strip()
    return s[:1].upper() + s[1:] if s else t


def ups(parent, i):
    out = []
    while parent[i] != -1 and len(out) < len(parent):
        i = parent[i]
        out.append(i)
    return out


def mark(texts: list[dict], got: list[list[int]], flags=None) -> dict:
    r, wrong, lit = Counter(), Counter(), Counter()
    for k, (d, q) in enumerate(zip(texts, got)):
        p = d["parent"]
        r["texts"] += 1
        r["main"] += q[p.index(-1)] == -1
        r["whole"] += p == q
        for i in range(len(p)):
            if flags is not None and q[i] != -1:
                lit[(bool(flags[k][i]), p[i] == q[i])] += 1
            if p[i] == -1:
                continue
            r["points"] += 1
            r["right"] += p[i] == q[i]
            deep = p[p[i]] != -1
            r["deep"] += deep
            r["deep_right"] += deep and p[i] == q[i]
            if p[i] != q[i]:
                wrong["made it the main claim" if q[i] == -1 else "too high" if q[i] in ups(p, i) else "under one of its own reasons" if i in ups(p, q[i])
                      else "under a point it should sit beside" if p[q[i]] == p[i] else "wrong branch"] += 1
    return {**r, "wrong": dict(wrong.most_common()), "lit": {f"{a}{b}": n for (a, b), n in lit.items()}}


def report(name: str, m: dict) -> str:
    pc = lambda a, b: f"{100 * a / b:.0f}%" if b else "-"
    out = [name, f'  points in the right place   {pc(m["right"], m["points"])}  ({m["right"]} of {m["points"]})',
           f'  main claim right            {pc(m["main"], m["texts"])}', f'  deeper points right         {pc(m["deep_right"], m["deep"])}',
           f'  whole tree identical        {pc(m["whole"], m["texts"])}', f'  mistakes                    {", ".join(f"{k} {v}" for k, v in m["wrong"].items()) or "none"}']
    if m["lit"]:
        g = lambda k: m["lit"].get(k, 0)
        on, off = g("TrueTrue") + g("TrueFalse"), g("FalseTrue") + g("FalseFalse")
        out.append(f'  marked "check"              {pc(on, on + off)} of points; right {pc(g("TrueTrue"), on)} of the time, unmarked right {pc(g("FalseTrue"), off)}')
    return "\n".join(out)


def by_homes(texts, agents, log):
    clean, mains = [[bare(t) for t in d["units"]] for d in texts], {}
    for b in range(0, len(texts), 15):
        part = {k: [(i + 1, t, False) for i, t in enumerate(clean[k - 1])] for k in range(b + 1, min(b + 15, len(texts)) + 1)}
        mains |= find_main(part, agents["main"], log, f"main_{b // 15 + 1}")
    roots = [int(max(mains[k]["scores"], key=mains[k]["scores"].get)) - 1 if k in mains else 0 for k in range(1, len(texts) + 1)]
    turn = lambda i, k: i - (i > roots[k])                   # request number: points of one text always fall in different ones
    batches = {}
    for k, c in enumerate(clean):
        for i in range(len(c)):
            if i != roots[k]:
                batches.setdefault((turn(i, k), k % 2), []).append((k, i))
    jobs = sorted(batches.items())

    def go(x):
        (r, h), items = x
        return items, place([{"texts": clean[k], "i": i, "root": roots[k], "homes": near_homes(i, roots[k], clean[k])} for k, i in items], agents["place"], log, f"place_{r + 1}{'ab'[h]}")
    homes = [[{} for _ in c] for c in clean]
    missing = 0
    with ThreadPoolExecutor(4) as pool:
        for items, ans in pool.map(go, jobs):
            for (k, i), a in zip(items, ans):
                homes[k][i] = a["homes"]
                missing += not a["answered"]
    done = [assemble(len(c), roots[k], homes[k], [points_back(t) for t in texts[k]["units"]]) for k, c in enumerate(clean)]
    return [p for p, _ in done], [f for _, f in done], missing


def by_whole(texts, agents, log):
    def go(b):
        part = range(b, min(b + 9, len(texts)))

        def tree(a):
            n = len(texts[a["item"] - 1]["units"])
            p, m = [None] * n, a.get("main")
            if not isinstance(m, int) or not 1 <= m <= n:
                return None
            p[m - 1] = -1
            for x in a.get("links") or []:
                if isinstance(x, list) and len(x) >= 2 and all(isinstance(v, int) and 1 <= v <= n for v in x[:2]) and x[0] != x[1] and x[0] != m:
                    p[x[0] - 1] = x[1] - 1
            return p if None not in p and all(p[(ups(p, i) or [i])[-1]] == -1 for i in range(n)) else None
        good = lambda r: {a["item"]: tree(a) for a in rows(r, "answers") if isinstance(a.get("item"), int) and a["item"] - 1 in part and tree(a)}
        listing = "\n\n".join(f"ARGUMENT {k + 1}\n" + "\n".join(f"{i}. {bare(t)}" for i, t in enumerate(texts[k]["units"], 1)) for k in part)
        raw, _, _ = agents["whole"].ask(log, f"whole_{b // 9 + 1}", lambda r: [f"argument {k + 1}: every point except the main claim needs exactly one home, with no circles" for k in part if k + 1 not in good(r)], items=listing)
        got = good(raw)
        return [got.get(k + 1) for k in part]
    with ThreadPoolExecutor(4) as pool:
        out = [p for ps in pool.map(go, range(0, len(texts), 9)) for p in ps]
    missing = sum(p is None for p in out)
    return [p or [-1] + [0] * (len(d["units"]) - 1) for p, d in zip(out, texts)], missing


def main(argv=None, fake=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", choices=["homes", "whole"])
    ap.add_argument("--model", default=SMALL)
    ap.add_argument("--data", default="data/human_trees.json")
    ap.add_argument("--out", default="runs/stepwise_test")
    ap.add_argument("--cache", default=".cache")
    a = ap.parse_args(argv)
    texts, agents, res = json.loads(Path(a.data).read_text())["texts"], load(a.cache, fake, a.model), {}
    out = Path(a.out) / a.model
    out.mkdir(parents=True, exist_ok=True)
    print(f"{len(texts)} texts, {a.model}. This takes a few minutes.\n", flush=True)
    try:
        if a.only != "whole":
            trees, flags, missing = by_homes(texts, agents, out / "logs")
            res["homes"] = mark(texts, trees, flags) | {"trees": trees, "missing": missing}
            print(report("Each point sees only its possible homes (version 1)", res["homes"]) + (f"\n  no answer for {missing} points" if missing else ""), "\n", flush=True)
        if a.only != "homes":
            trees, missing = by_whole(texts, agents, out / "logs")
            res["whole"] = mark(texts, trees) | {"trees": trees, "missing": missing}
            print(report("Reads the whole argument at once", res["whole"]) + (f"\n  no usable tree for {missing} texts" if missing else ""), "\n", flush=True)
    except QuotaExhausted as e:
        raise SystemExit(f"Stopped: {e}. Run the same command tomorrow; finished requests are saved.")
    print("For comparison, on the same texts: " + ", ".join(f"{k} {v}%" for k, v in BEFORE.items()))
    lines = []
    for k, d in enumerate(texts):
        lines.append(f"\n{d['id']}\n" + "\n".join(f"  {i + 1}. {t}\n       person: {d['parent'][i] + 1 or 'main claim'}" + "".join(f" | {m}: {r['trees'][k][i] + 1 or 'main claim'}" for m, r in res.items())
                                                     + ("" if all(r["trees"][k][i] == d["parent"][i] for r in res.values()) else "   <-- differs") for i, t in enumerate(d["units"])))
    (out / "side_by_side.txt").write_text("\n".join(lines) + "\n")
    (out / "results.json").write_text(json.dumps(res, indent=1))
    print(f"\n{spent(agents)}. Every text side by side: {out}/side_by_side.txt")
    return res


if __name__ == "__main__":
    main()
