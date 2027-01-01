"""How often does the AI put a point where a person put it?  45 short arguments whose trees were drawn by people.

  python3 -m argument_tree.test                                  about 45 requests, with the model the tool uses
  python3 -m argument_tree.test --model gemini-3.5-flash-lite    the same with another model
  python3 -m argument_tree.test --final                          45 other texts nobody has tested the AI on. Run it once, when the design is finished.

"Links found" is the measure used in published work (F1 for real links). Texts: data/human_trees.json and data/sealed_trees.json.
"""
from __future__ import annotations

import argparse
import itertools
import json
import random
from collections import Counter
from pathlib import Path

from .llm import QuotaExhausted
from .link import READINGS, count, overview, spread, study
from .run import STRONG, load, spent
from .tree import OPENERS, assemble

BEFORE = "every point straight under the true main claim 61%; Gemini 3.5 Flash-Lite 66%; Gemini 3.8 Flash 75%; Claude 77%"
# Made up for this test. The first group should be set aside; the second says what the claim covers.
REMARKS = ["Thank you for the chance to speak on this.", "I have been thinking about this all week.", "People have been talking about this a lot lately.",
           "I read an article about this on the train.", "I will try to keep this short.", "There are many opinions on this question.",
           "My neighbour and I discussed it over dinner.", "This topic comes up every few years.", "I hope I am explaining myself clearly.",
           "Some people's views on this are just silly.", "I was not going to say anything at first.", "Everyone here will have their own view."]
SCOPE = ["I am only talking about this country here.", "I mean this as a general rule, not for every single case.", "I am speaking about the next few years, not forever."]


def bare(t: str) -> str:
    """The point without its opening "because" or "but", as restating leaves it."""
    s = OPENERS.sub("", t).strip(" ,")
    return s[:1].upper() + s[1:] if s else t


def spoken(d: dict) -> list[tuple]:
    """The text itself, linking words and all, with each point where it begins."""
    return [(t, [i]) for i, t in enumerate(d["units"])]


def ups(parent, i):
    out = []
    while parent[i] not in (None, -1) and len(out) < len(parent):
        i = parent[i]
        out.append(i)
    return out


def mark(texts: list[dict], got: list[list]) -> dict:
    r, wrong = Counter(), Counter()
    hit = ours = theirs = 0
    for d, q in zip(texts, got):
        p = d["parent"]
        r["texts"] += 1
        r["main"] += q[p.index(-1)] == -1
        r["whole"] += p == q
        for i, (x, y) in enumerate(zip(p, q)):
            ours += y not in (None, -1)
            theirs += x != -1
            hit += x == y != -1
            if x == -1:
                continue
            r["points"] += 1
            r["right"] += x == y
            r["deep"] += p[x] != -1
            r["deep_right"] += p[x] != -1 and x == y
            if x != y:
                wrong["left out" if y is None else "made it the main claim" if y == -1 else "too high" if y in ups(p, i) else "under one of its own reasons" if y < len(p) and i in ups(p, y)
                      else "under a point it should sit beside" if y < len(p) and p[y] == x else "wrong branch"] += 1
    return {**r, "f1": 200 * hit / max(1, ours + theirs), "wrong": dict(wrong.most_common())}


def drawn(d: dict, readings: list[dict], n: int) -> list:
    """The tree run.py would draw from these readings of one argument, cut back to its n real points."""
    got = [r for r in readings if r]
    votes, _ = count(got, len(d["texts"]))
    return assemble(votes, d["main"], d["out"], len(got), got)[0][:n]


def agreement(texts, res) -> dict:
    """How far can the AI be trusted when its readings agree, and is the right place among its answers when they do not?"""
    r = Counter()
    for d, t in zip(res, texts):
        votes, _ = count([x for x in d["whole"] if x], len(d["texts"]))
        for i, x in enumerate(t["parent"]):
            if x == -1 or not votes[i]:
                continue
            kind = "same" if len(votes[i]) == 1 else "split"
            r[kind] += 1
            r[kind + "_right"] += votes[i].most_common(1)[0][0] == x
            r[kind + "_named"] += x in votes[i]
    return dict(r)


def averaged(texts, res, pick) -> dict:
    """pick(d) -> the ways of choosing readings. Scores are averaged over them."""
    sums, runs = Counter(), len(pick(res[0]))
    for c in range(runs):
        m = mark(texts, [drawn(d, pick(d)[c], len(t["parent"])) for d, t in zip(res, texts)])
        for k, v in m.items():
            if k != "wrong":
                sums[k] += v
    return {**sums, "f1": sums["f1"] / runs}


def line(name: str, m: dict) -> str:
    pc = lambda a, b: f"{100 * m.get(a, 0) / max(1, m.get(b, 0)):.0f}%"
    return f'  {name:<44}{pc("right", "points"):>6}{m["f1"]:>9.0f}{pc("deep_right", "deep"):>9}{pc("whole", "texts"):>9}{pc("main", "texts"):>8}'


HEAD = f'  {"":<44}{"placed":>6}{"links":>9}{"deeper":>9}{"exact":>9}{"main":>8}'


def remarks(texts, agents, log):
    """Slip one or two made-up remarks into each text, then see what gets set aside."""
    rnd, mixed = random.Random(4), []
    for k, d in enumerate(texts):
        mix = [(bare(t), True) for t in d["units"]]
        for x in rnd.sample(REMARKS, 1 if k % 3 == 0 else 2) + ([rnd.choice(SCOPE)] if k % 3 == 0 else []):
            mix.insert(rnd.randint(0, len(mix)), (x, False))
        mixed.append(mix)
    got = spread([{"texts": [t for t, _ in m]} for m in mixed], READINGS, lambda j, tag, b: overview(j, agents["main"], log, tag, b), "remarks")
    r, lost, stayed = Counter(), [], []
    for d, mix, reads in zip(texts, mixed, got):
        ok = [x for x in reads if x]
        for i, (t, real) in enumerate(mix):
            gone = sum(i in x["out"] for x in ok) * 2 > len(ok)
            r["real" if real else "made"] += 1
            r["real_out" if real else "made_out"] += gone
            if gone == real:
                (lost if real else stayed).append(f"{d['id']}: {t}")
    return {**r, "lost": lost, "stayed": stayed}


def main(argv=None, fake=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--first", type=int, default=0, help="only the first N texts")
    ap.add_argument("--model", default=STRONG)
    ap.add_argument("--final", action="store_true", help="the sealed texts; once only")
    ap.add_argument("--out", default="runs/argument_tree_test")
    ap.add_argument("--cache", default=".cache")
    a = ap.parse_args(argv)
    texts = json.loads(Path("data/sealed_trees.json" if a.final else "data/human_trees.json").read_text())["texts"]
    texts, agents, res = texts[:a.first or None], load(a.cache, fake, a.model), {}
    out = Path(a.out) / (a.model + ("_final" if a.final else "") + "_v4")
    out.mkdir(parents=True, exist_ok=True)
    print(f"{len(texts)} texts, {a.model}. This takes a few minutes.\n", flush=True)
    trees = {}
    try:
        s = study([[bare(t) for t in d["units"]] for d in texts], [spoken(d) for d in texts], agents, out / "logs", say=lambda x: print(f"  {x}", flush=True))
        print("\n" + HEAD)
        for name, k in (("One reading", 1), (f"{READINGS} readings (what the tool uses)", READINGS)):
            res[name] = averaged(texts, s, lambda d: [list(c) for c in itertools.combinations(d["whole"], k)])
            print(line(name, res[name]), flush=True)
        trees = [drawn(d, d["whole"], len(t["parent"])) for d, t in zip(s, texts)]
        m, g = mark(texts, trees), agreement(texts, s)
        res["mistakes"], res["agreement"] = m["wrong"], g
        pc = lambda a, b: f"{100 * g.get(a, 0) / max(1, g.get(b, 0)):.0f}%"
        bad = sum(r is None for d in s for r in d["whole"])
        print(f'\n  Readings all agree        {g.get("same", 0)} of {g.get("same", 0) + g.get("split", 0)} points, right {pc("same_right", "same")} of the time'
              f'\n  Readings differ           {g.get("split", 0)} points; the place most chose is right {pc("split_right", "split")}, one of the places named is right {pc("split_named", "split")}'
              f'\n  Mistakes                  {", ".join(f"{k} {v}" for k, v in m["wrong"].items()) or "none"}'
              f'\n  Unusable readings         {bad} of {sum(len(d["whole"]) for d in s)}', flush=True)
        res["unusable"] = bad
        x = res["remarks"] = remarks(texts, agents, out / "logs")
        print(f"  Made-up remarks left out  {x.get('made_out', 0)} of {x['made']}, with {x.get('real_out', 0)} of {x['real']} real points lost\n", flush=True)
    except QuotaExhausted as e:
        raise SystemExit(f"Stopped: {e}. Run the same command tomorrow; finished requests are saved.")
    if not a.final and not a.first:
        print(f"Points placed before: {BEFORE}")
    where = lambda p: "left out" if p is None else "main claim" if p == -1 else p + 1
    lines = [f"\n{d['id']}\n" + "\n".join(f"  {i + 1}. {t}\n       person: {where(d['parent'][i])}" + f" | AI: {where(trees[k][i])}" +
                                           ("" if trees[k][i] == d["parent"][i] else "   <-- differs") for i, t in enumerate(d["units"])) for k, d in enumerate(texts)]
    (out / "side_by_side.txt").write_text("\n".join(lines) + "\n")
    (out / "results.json").write_text(json.dumps({"scores": res, "trees": trees, "texts": [d["id"] for d in texts]}, indent=1))
    print(f"{spent(agents)}. Every text side by side: {out}/side_by_side.txt")
    return res


if __name__ == "__main__":
    main()
