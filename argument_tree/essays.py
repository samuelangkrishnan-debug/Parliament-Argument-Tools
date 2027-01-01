"""Does the tree nest the way a person's does?  36 whole student essays whose argument trees were drawn by people.

  python3 -m argument_tree.essays            placing points from the points alone, as the tool used to, and with the full text in view, as it does now: 18 essays, once each way
  python3 -m argument_tree.essays --first 36 --readings 3      everything, as the tool runs it: 216 requests

The 45 short texts in argument_tree.test average five points, and people put 61% of those straight under the main claim, so a flat list scores well there.
These essays average 13 points and people put 28% straight under it. The main claim is given, so this measures nesting alone.
The essays (Stab & Gurevych 2017) are for research use. They are fetched once into the cache folder and are not part of this project's files.
"""
from __future__ import annotations

import argparse
import json
import random
import statistics
import threading
from collections import Counter
from pathlib import Path

import requests

from .agent import Agent
from .llm import LLMError, QuotaExhausted
from .link import READINGS, count, spread, whole
from .run import HERE, STRONG, THINK, spent
from .test import bare, mark, ups
from .tree import assemble

URL = "https://raw.githubusercontent.com/UKPLab/acl2017-neural_end2end_am/master/data/conll/Essay_Level/dev.dat"      # 0.3 MB
EACH = 1            # essays per request, as in the tool. With three, Gemini sometimes thought for 20,000+ tokens and ran out of time.


def parse(raw: str) -> list[dict]:
    """One word a line. The first statement of the main claim is the top; later repeats of it are dropped."""
    out = []
    for n, block in enumerate(raw.split("\n\n"), 1):
        parts, text = [], []
        for w, label in ((x[1], x[4]) for x in (l.split("\t") for l in block.split("\n") if l.strip())):
            if label.startswith("B-"):
                text.append(len(parts))
                parts.append(([w], label[2:].split(":")))
            elif label.startswith("I-"):
                parts[-1][0].append(w)
            text.append(w)
        top = next((i for i, (_, l) in enumerate(parts) if l[0] == "MajorClaim"), None)
        if top is None:
            continue
        keep = [i for i, (_, l) in enumerate(parts) if l[0] != "MajorClaim" or i == top]
        home = {i: -1 if i == top else top if l[0] == "Claim" else i + int(l[1]) for i, (_, l) in enumerate(parts) if i in keep}
        if all(h == -1 or h in keep for h in home.values()):
            out.append({"id": f"essay {n}", "speech": " ".join(x if isinstance(x, str) else f"[{keep.index(x) + 1}]" for x in text if isinstance(x, str) or x in keep),
                        "units": [" ".join(parts[i][0]).replace(" ,", ",").replace(" '", "'") for i in keep],
                        "parent": [-1 if home[i] == -1 else keep.index(home[i]) for i in keep]})
    return out


def shape(trees: list[list]) -> dict:
    """How nested are these trees?"""
    placed = [(t, i) for t in trees for i, p in enumerate(t) if p not in (None, -1)]
    return {"top": sum(t[t[i]] == -1 for t, i in placed) / max(1, len(placed)), "depth": sum(len(ups(t, i)) for t, i in placed) / max(1, len(placed)),
            "widest": statistics.mean(max(Counter(p for p in t if p not in (None, -1)).values(), default=0) for t in trees)}


def in_line(texts, trees) -> float:
    """F1 over "this point sits somewhere below that one", the main claim aside: is it in the right branch, even if a level out?"""
    hit = ours = theirs = 0
    for d, t in zip(texts, trees):
        top = {d["parent"].index(-1)}
        for i in range(len(t)):
            a, b = (set(ups(q, i)) - top if q[i] is not None else set() for q in (t, d["parent"]))
            hit, ours, theirs = hit + len(a & b), ours + len(a), theirs + len(b)
    return 200 * hit / max(1, ours + theirs)


def place(texts: list[dict], agent, log: Path, full=False, times=READINGS) -> list[list]:
    jobs = [{"texts": [bare(t) for t in d["units"]], "main": d["parent"].index(-1), "speech": d["speech"] if full else ""} for d in texts]
    out, done, lock, why = [], [0, 0], threading.Lock(), []

    def ask(js, tag, base):
        try:
            got = whole(js, agent, log, tag, base)
        except QuotaExhausted:
            raise
        except LLMError as e:                                # one lost reading must not lose the run
            why.append(str(e)[:300])
            print(f"    one reading failed and is left out ({str(e)[:80]})", flush=True)
            got = [None] * len(js)
        with lock:
            done[0] += 1
            done[1] += got[0] is None
            if done[1] == done[0] == 8:                      # nothing is getting through: say so, and do not score it
                raise QuotaExhausted(f"the first 8 readings all failed ({why[-1] if why else 'no usable answer'})")
            if done[0] % 12 == 0:
                print(f"    {done[0]} of {len(jobs) * times // EACH} readings", flush=True)
        return got
    for j, reads in zip(jobs, spread(jobs, times, ask, "whole", workers=8, size=EACH)):
        got = [r for r in reads if r]
        out.append(assemble(count(got, len(j["texts"]))[0], j["main"], {}, len(got), got)[0] if got else [-1 if i == j["main"] else None for i in range(len(j["texts"]))])
    return out


def sure(texts, a, b, times=4000) -> tuple[float, float]:
    """The 95% range of b's lead over a in points placed right, drawing whole essays again and again."""
    each = [(sum(x == p != -1 for x, p in zip(u, d["parent"])), sum(y == p != -1 for y, p in zip(v, d["parent"])), len(u) - 1) for d, u, v in zip(texts, a, b)]
    rnd, got = random.Random(1), []
    for _ in range(times):
        s = rnd.choices(each, k=len(each))
        got.append(100 * sum(y - x for x, y, _ in s) / sum(n for *_, n in s))
    got.sort()
    return got[int(0.025 * times)], got[int(0.975 * times)]


def main(argv=None, fake=None, raw=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--first", type=int, default=18, help="only the first N essays")
    ap.add_argument("--readings", type=int, default=1, help="readings of each essay; the tool uses 3")
    ap.add_argument("--out", default="runs/argument_tree_essays")
    ap.add_argument("--cache", default=".cache")
    a = ap.parse_args(argv)
    if raw is None:
        f = Path(a.cache) / "essays_dev.dat"
        if not f.is_file():
            r = requests.get(URL, timeout=60)
            r.raise_for_status()
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(r.content.decode("utf-8"))
        raw = f.read_text()
    texts, out, trees = parse(raw)[:a.first], Path(a.out), {}
    agent = lambda prompt: Agent({"provider": "gemini", "model": STRONG, "thinking": THINK["whole"], "prompt": str(prompt)}, a.cache, fake)
    agents = {"old": agent(Path("data/whole_flat.md").resolve()), "new": agent(HERE / "prompts" / "whole.md")}
    print(f"{len(texts)} essays, {sum(len(d['units']) - 1 for d in texts)} points to place. Keep the laptop open. Finished answers are saved.\n", flush=True)
    try:
        for k, name in (("old", "from the points alone, as the tool used to"), ("new", "with the full text in view, as the tool does now")):
            print(f"  placing points {name}", flush=True)
            trees[k] = place(texts, agents[k], out / "logs" / ("text" if k == "new" else k), k == "new", a.readings)
    except QuotaExhausted as e:
        raise SystemExit(f"Stopped: {e}. Finished requests are saved, so the same command carries on from here.")
    people, res = [d["parent"] for d in texts], {}
    flat = [[-1 if p == -1 else d["parent"].index(-1) for p in d["parent"]] for d in texts]
    print(f'\n  {"":<28}{"placed as":>11}{"of the deeper":>15}{"right":>8}{"straight under":>16}{"average":>9}{"longest":>9}\n  {"":<28}{"people did":>11}{"points":>15}{"branch":>8}{"main claim":>16}{"depth":>9}{"list":>9}')
    for name, t in (("People", people), ("A flat list", flat), ("Points alone (before)", trees["old"]), ("With the full text", trees["new"])):
        m, s = mark(texts, t), shape(t)
        res[name] = {**m, **s, "branch": in_line(texts, t)}
        print(f'  {name:<28}{100 * m["right"] / m["points"]:>10.0f}%{100 * m["deep_right"] / max(1, m["deep"]):>14.0f}%{res[name]["branch"]:>8.0f}{100 * s["top"]:>15.0f}%{s["depth"]:>9.1f}{s["widest"]:>9.1f}')
    print('\n  "Right branch" is out of 100: does a point sit below the same claims as in the person\'s tree, even if a level out?')
    lo, hi = sure(texts, trees["old"], trees["new"])
    res["lead"] = [lo, hi]
    print(f'\n  Full text minus points alone, 95% range: {lo:+.0f} to {hi:+.0f} points\n  Mistakes, points alone: {", ".join(f"{k} {v}" for k, v in res["Points alone (before)"]["wrong"].items()) or "none"}'
          f'\n  Mistakes, full text: {", ".join(f"{k} {v}" for k, v in res["With the full text"]["wrong"].items()) or "none"}\n')

    def draw(d, t):
        def line(i, n):
            return ["    " * n + "- " + d["units"][i]] + [x for c, p in enumerate(t) if p == i for x in line(c, n + 1)]
        return "\n".join(line(t.index(-1), 0) + [x for i, p in enumerate(t) if p is None for x in ["(no clear place)"] + line(i, 1)])
    out.mkdir(parents=True, exist_ok=True)
    (out / "side_by_side.txt").write_text("\n\n".join(f"{d['id']}\n\nPERSON\n{draw(d, d['parent'])}\n\nPOINTS ALONE\n{draw(d, trees['old'][k])}\n\nWITH THE FULL TEXT\n{draw(d, trees['new'][k])}\n" for k, d in enumerate(texts)))
    (out / "results.json").write_text(json.dumps({"scores": res, "trees": trees, "texts": [d["id"] for d in texts]}, indent=1))
    print(f"{spent(agents)}. The trees side by side: {out}/side_by_side.txt")
    return res


if __name__ == "__main__":
    main()
