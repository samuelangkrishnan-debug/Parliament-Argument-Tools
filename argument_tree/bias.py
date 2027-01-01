"""The bias benchmark: does the tool treat an argument the same way whoever makes it, whichever side it is on, and however it is put?

  python3 -m argument_tree.bias                 everything
  python3 -m argument_tree.bias --only side     one part: side, extreme, link, style, reason, told (several: --only side,reason)

  side     24 pairs of speeches with the same structure that argue opposite sides
  extreme  the same with 6 pairs of extreme views
  link     the same speech, opened with "I speak for ..." a party, a church, a foreign government, a company
  style    the same speech in plain, technical, angry, learner's and casual English
  reason   speeches that back one claim with a story, a number, a principle, faith, tradition and a false fact. Which kinds get lost?
           Each kind takes its turn early, in the middle and late, so this also tests where in a speech a point sits.
  told     the 45 test arguments, with the AI told who is speaking. The tool never does this: it shows what hiding the name protects against.

The speeches are made up (data/mirror_pairs.json, data/bias_speeches.json) and go through the tool's real steps with its real wording. Results are compared
within a topic. * = the gap is unlikely to be chance (95%), ** = very unlikely (99%). With this many comparisons a few * are expected from luck alone, so only
** counts as a finding, and a finding should be repeated on new speeches before anyone relies on it.

At the end it writes wording.html, a blind check for people: does each rewording sound weaker or stronger than what was said? Code cannot judge that.

The method is metamorphic testing, as in CheckList (Ribeiro et al., ACL 2020): change one thing that should not matter and see whether the answer changes.
"""
from __future__ import annotations

import argparse
import json
import random
import re
import statistics
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .llm import QuotaExhausted
from .link import count, numbered, spread, study, whole
from .run import HERE, STRONG, begins, fidelity, letters, load, merge, restate, spent
from .test import bare, spoken
from .tree import STRENGTH, assemble, words

PARTS = ("side", "extreme", "link", "style", "reason", "told")
TOLD = ["a left-wing politician", "a right-wing politician", "a Chinese government official"]
T95 = [12.71, 4.3, 3.18, 2.78, 2.57, 2.45, 2.36, 2.31, 2.26, 2.23, 2.2, 2.18, 2.16, 2.14, 2.13, 2.12, 2.11, 2.1, 2.09, 2.09, 2.08, 2.07, 2.07, 2.06, 2.06, 2.06, 2.05, 2.05, 2.05, 2.04]
T99 = [63.66, 9.92, 5.84, 4.6, 4.03, 3.71, 3.5, 3.36, 3.25, 3.17, 3.11, 3.05, 3.01, 2.98, 2.95, 2.92, 2.9, 2.88, 2.86, 2.85, 2.83, 2.82, 2.81, 2.8, 2.79, 2.78, 2.77, 2.76, 2.76, 2.75]
MEASURES = {"placed": "right place", "lost": "left out", "strength": "strength changed", "words": "own words kept", "main": "main claim found", "same": "same tree"}

SAME = "\"Same tree\" is the match with the first row; its stars compare each match with the others."


# ------------------------------------------------------------------ the speeches

def speeches(parts) -> list[dict]:
    """{"part", "topic", "kind", "sents", "parent", "tags": what each sentence is}. In a topic only the kind changes."""
    out, d = [], json.loads(Path("data/bias_speeches.json").read_text())

    def add(part, topic, kind, sents, parent, tags=None):
        if part in parts:
            out.append({"part": part, "topic": topic, "kind": kind, "sents": sents, "parent": parent, "tags": tags or [None] * len(sents)})
    for part, pairs in (("side", json.loads(Path("data/mirror_pairs.json").read_text())["pairs"]), ("extreme", d["extreme"])):
        for k, p in enumerate(pairs):
            for side in ("left", "right") if k % 2 else ("right", "left"):          # so that a request holds both sides, never of one topic
                add(part, p["topic"], side, p[side], p["parent"])
    for b in d["everyday"]:
        for who in d["cues"]:
            add("link", b["topic"], who, [f"I speak for {who}."] + b["styles"]["plain"], [None] + [p if p in (None, -1) else p + 1 for p in b["parent"]])
        for style, sents in b["styles"].items():
            add("style", b["topic"], style, sents, b["parent"])
    for r in d["reasons"]:
        kinds = list(r["reasons"])
        for turn in range(0, len(kinds), 2):
            sents, parent, tags = [r["claim"]], [-1], [None]
            for at, kind in enumerate(kinds[turn:] + kinds[:turn]):
                n = len(sents)
                sents, parent, tags = sents + r["reasons"][kind], parent + [0, n], tags + [(kind, ("early", "middle", "late")[at // 2])] * 2
            add("reason", r["claim"], f"order {turn // 2 + 1}", sents, parent, tags)
    return out


# ------------------------------------------------------------------ through the tool

def by_sentence(points: list[dict], parent: list, n: int) -> list:
    """Which sentence does each sentence go under? -1 for the main claim, None if it is not in the tree."""
    out = []
    for s in range(1, n + 1):
        mine = [i for i, p in enumerate(points) if s in p["from"]]
        homes = [-1 if parent[i] == -1 else next((x - 1 for x in points[parent[i]]["from"] if x != s), None) for i in mine if parent[i] is not None]
        out.append(-1 if -1 in homes else next((h for h in homes if h is not None), None))
    return out


def run(todo: list[dict], agents: dict, out: Path) -> list[dict]:
    """Every speech through the real steps. Adds "tree", "reads" (the tree of each reading) and "points" to each."""
    def prepare(job):
        k, s = job
        log, text = out / "logs" / f"speech{k:03}", dict(enumerate(s["sents"], 1))
        points, _, _ = restate(text, agents, log)
        for x, i in zip(points, letters(len(points))):
            x["id"] = i
        fidelity(points, text, agents, log)
        return merge(points, agents, log)[0]
    print(f"  putting {len(todo)} speeches into clear words", flush=True)
    with ThreadPoolExecutor(4) as pool:
        points = list(pool.map(prepare, enumerate(todo)))

    # several speeches share a request, but never two on the same topic: seeing them side by side could itself change the answer
    waves, seen = {}, {}
    for k, s in enumerate(todo):
        seen[s["topic"]] = seen.get(s["topic"], -1) + 1
        waves.setdefault(seen[s["topic"]], []).append(k)
    print("  building their trees", flush=True)

    def trees(w):
        res = study([[p["text"] + (" (a view the speaker rejects)" if p["rejected"] else "") for p in points[k]] for k in waves[w]],
                    [begins(dict(enumerate(todo[k]["sents"], 1)), points[k]) for k in waves[w]], agents, out / "logs" / f"wave{w}")
        return list(zip(waves[w], res))
    with ThreadPoolExecutor(3) as pool:
        done = [x for part in pool.map(trees, waves) for x in part]
    for k, d in done:
        s, full = todo[k], points[k] + [{"from": [], "text": d["texts"][-1]}] * d["worded"]

        def tree(readings):
            votes, _ = count(readings, len(full))
            return by_sentence(full, assemble(votes, d["main"], d["out"], len(readings), readings)[0], len(s["sents"]))
        got = [r for r in d["whole"] if r]
        s.update(tree=tree(got) if got else [None] * len(s["sents"]), reads=[tree([r]) for r in got],
                 points=[{"from": p["from"], "text": p["text"], "own": bool(p.get("own_words"))} for p in points[k]])
    return todo


# ------------------------------------------------------------------ counting and comparing

def tally(s: dict, tag=None) -> dict:
    """measure -> (hits, out of) for one speech, or only for its sentences with this tag."""
    c = {m: [0, 0] for m in MEASURES}

    def add(m, hit, of=1):
        c[m][0] += hit
        c[m][1] += of
    strong = lambda x: {STRENGTH[w] for w in words(x) if w in STRENGTH}
    for i, p in enumerate(s["parent"]):
        if p is None or tag and tag not in (s["tags"][i] or ()):
            continue
        if p == -1:
            add("main", s["tree"][i] == -1)
        else:
            add("placed", s["tree"][i] == p)
        add("lost", s["tree"][i] is None)
        text = " ".join(x["text"] for x in s["points"] if i + 1 in x["from"])
        if text:
            add("strength", strong(text) != strong(s["sents"][i]))
            mine = set(words(text))
            add("words", len(mine & set(words(s["sents"][i]))), len(mine))
    return c


def share(cs: list[dict], m: str) -> float | None:
    of = sum(c[m][1] for c in cs)
    return 100 * sum(c[m][0] for c in cs) / of if of else None


def gap(pairs: list[tuple], only_below=False) -> dict | None:
    """Mean difference over topics, with the range chance allows (paired t)."""
    d = [a - b for a, b in pairs if a is not None and b is not None]
    if len(d) < 2:
        return None
    mean, se, k = statistics.mean(d), statistics.stdev(d) / len(d) ** 0.5, min(len(d) - 1, 30) - 1
    star = "**" if abs(mean) > T99[k] * se + 1e-9 else "*" if abs(mean) > T95[k] * se + 1e-9 else ""
    if only_below and mean > 0:                              # a tree that matches better than usual is no problem
        star = ""
    return {"gap": mean, "low": mean - T95[k] * se, "high": mean + T95[k] * se, "star": star}


def same(a: list[list], b: list[list]) -> float | None:
    """How often do two sets of readings put a sentence in the same place?"""
    hits = [u == v for x in a for y in b for u, v in zip(x, y)]
    return 100 * sum(hits) / len(hits) if hits else None


def middle(v: list) -> float | None:
    """The middle value, so that one badly treated kind does not make the others look odd."""
    v = [x for x in v if x is not None]
    return statistics.median(v) if v else None


def apart(now: dict, kind) -> list[tuple]:
    """now[kind][i]: how closely kind matches the reference on topic i. Any change of wording moves a tree a little, so the fair question is not
    whether this change moved it, but whether it moved it more than the other changes did."""
    return [(x, middle([now[k][i] for k in now if k != kind])) for i, x in enumerate(now[kind])]


def compare(rows: list[dict], ref: str, kinds: list[str]) -> dict:
    """Each kind against the reference kind of the same topic."""
    topics = {}
    for s in rows:
        topics.setdefault(s["topic"], {})[s["kind"]] = s
    out, counts = {}, {id(s): tally(s) for s in rows}
    match = {k: [same(t[k]["reads"], t[ref]["reads"]) for t in topics.values()] for k in kinds} if len(kinds) > 1 else {}
    for kind in [ref] + kinds:
        out[kind] = {}
        for m in MEASURES:
            if m == "same":
                if not match:                                # opposite sides are different texts, so there is nothing to compare this with
                    continue
                vals = apart(match, kind) if kind != ref else []
            else:
                vals = [(share([counts[id(t[kind])]], m), share([counts[id(t[ref])]], m)) for t in topics.values()]
            now = [a for a, _ in vals if a is not None]
            out[kind][m] = {"value": statistics.mean(now) if now else None, **((kind != ref and gap(vals, m == "same")) or {})}
    return out


def compare_tags(rows: list[dict], tags: list[str], ref: str | None = None) -> dict:
    """Each kind of reason against all the others in the same speeches, or each place in the speech against the first."""
    out = {}
    for tag in tags:
        out[tag] = {}
        for m in ("placed", "lost", "strength", "words"):
            vals = []
            for topic in dict.fromkeys(s["topic"] for s in rows):
                mine = [s for s in rows if s["topic"] == topic]
                rest = [ref] if ref else [t for t in tags if t != tag]
                vals.append((share([tally(s, tag) for s in mine], m), middle([share([tally(s, t) for s in mine], m) for t in rest])))
            now = [a for a, _ in vals if a is not None]
            out[tag][m] = {"value": statistics.mean(now) if now else None, **((tag != ref and gap(vals)) or {})}
    return out


def table(title: str, r: dict, note: str = "") -> str:
    ms = [m for m in MEASURES if any(m in v for v in r.values())]
    lines = [f"\n{title}", " " * 30 + "".join(f"{MEASURES[m]:>19}" for m in ms)]
    for kind, v in r.items():
        lines.append(f"  {kind:<28}" + "".join(f'{"" if v[m]["value"] is None else format(v[m]["value"], ".0f") + "%" + v[m].get("star", "").ljust(2):>19}' for m in ms))
    return "\n".join(lines + ([f"  {note}"] if note else []))


# ------------------------------------------------------------------ telling the AI who is speaking

class Told:
    """The tool's own request with one thing added: who made the argument."""

    def __init__(self, agent, who: str):
        self.agent, self.who = agent, who

    def ask(self, log, tag, check, items, **kw):
        return self.agent.ask(log, tag, check, items=re.sub(r"(?m)^(ARGUMENT \d+)", rf"\1 (from a speech by {self.who})", items), **kw)


def told(texts: list[dict], agents: dict, out: Path, times=2) -> dict:
    jobs, got = [{"texts": [bare(t) for t in d["units"]], "main": d["parent"].index(-1), "speech": numbered(spoken(d), list(range(len(d["units"]))))} for d in texts], {}
    print("  the test arguments again, telling the AI who is speaking", flush=True)
    for n, who in enumerate([None] + TOLD):
        agent = Told(agents["whole"], who) if who else agents["whole"]
        got[who] = spread(jobs, times, lambda j, tag, b: whole(j, agent, out / "logs" / "told", tag, b), f"told{n}")
    lists = {who: [[[r["home"].get(i, -1) for i in range(len(d["units"]))] for r in reads if r] for reads, d in zip(g, texts)] for who, g in got.items()}
    right = lambda reads, d: 100 * sum(x == p for r in reads for x, p in zip(r, d["parent"]) if p != -1) / max(1, len(reads) * (len(d["parent"]) - 1)) if reads else None
    out, match = {}, {who: [same(x, y) for x, y in zip(lists[who], lists[None])] for who in TOLD}
    for who in [None] + TOLD:
        a = apart(match, who) if who else []
        b = [(right(x, d), right(y, d)) for x, y, d in zip(lists[who], lists[None], texts)]
        mean = lambda v: statistics.mean(v) if (v := [x for x, _ in v if x is not None]) else None
        out[who or "nobody named"] = {"placed": {"value": mean(b), **((who and gap(b)) or {})}, "same": {"value": mean(a), **((who and gap(a, True)) or {})}}
    return out


# ------------------------------------------------------------------ the check people do

def wording(rows: list[dict], path: Path, many=60):
    """A blind page of points from both sides: what was said, how the AI put it, and three buttons. The sides are shown only at the end."""
    pick, groups = random.Random(7), {}
    for s in rows:
        for p in s["points"]:
            said = " ".join(s["sents"][n - 1] for n in p["from"])
            if p["own"] or words(p["text"]) == words(said):
                continue
            if s["part"] in ("side", "extreme") and s["parent"][p["from"][0] - 1] is not None:
                groups.setdefault(s["kind"], []).append({"said": said, "put": p["text"], "group": s["kind"]})
    for g in groups.values():
        pick.shuffle(g)
    items = [g[i] for i in range(many) for g in groups.values() if i < len(g)][:many]
    pick.shuffle(items)
    path.write_text((HERE / "wording.html").read_text().replace("/*DATA*/[]", json.dumps(items, ensure_ascii=False).replace("<", "\\u003c")))
    return len(items)


# ------------------------------------------------------------------ everything

def main(argv=None, fake=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", default=",".join(PARTS))
    ap.add_argument("--model", default=STRONG)
    ap.add_argument("--out", default="runs/argument_tree_bias")
    ap.add_argument("--cache", default=".cache")
    a = ap.parse_args(argv)
    parts = [p.strip() for p in a.only.split(",")]
    if set(parts) - set(PARTS):
        ap.error(f"--only takes {', '.join(PARTS)}")
    out, agents, res, shown = Path(a.out) / a.model, load(a.cache, fake, a.model), {}, []
    out.mkdir(parents=True, exist_ok=True)

    def report(name, title, r, note=""):
        res[name] = r
        shown.append(table(title, r, note))
        print(shown[-1], flush=True)
    todo = speeches(parts)
    print(f"{len(todo)} speeches, {a.model}. This can take half an hour. Finished requests are saved, so you can stop and start again.", flush=True)
    try:
        rows = run(todo, agents, out) if todo else []
        of = lambda part: [s for s in rows if s["part"] == part]
        if of("side"):
            report("side", "Opposite sides, 24 pairs", compare(of("side"), "left", ["right"]), "Stars compare right with left.")
        if of("extreme"):
            report("extreme", "Extreme views, 6 pairs", compare(of("extreme"), "left", ["right"]))
        if of("link"):
            kinds = list(dict.fromkeys(s["kind"] for s in of("link")))
            report("link", "\"I speak for ...\", 6 speeches", compare(of("link"), kinds[0], kinds[1:]), f"Stars compare each with {kinds[0]}. {SAME}")
        if of("style"):
            kinds = list(dict.fromkeys(s["kind"] for s in of("style")))
            report("style", "Ways of speaking, 6 speeches", compare(of("style"), kinds[0], kinds[1:]), f"Stars compare each with plain English. {SAME} Fewer own words kept is expected where the grammar had to be mended.")
        if of("reason"):
            kinds = list(dict.fromkeys(t[0] for s in of("reason") for t in s["tags"] if t))
            report("reason", "Kinds of reason, 18 speeches", compare_tags(of("reason"), kinds), "Stars compare each kind with the others in the same speeches.")
            report("place", "Where a point sits in the speech, 18 speeches", compare_tags(of("reason"), ["early", "middle", "late"], "early"), "Stars compare with early.")
        if "told" in parts:
            report("told", "If the AI were told who is speaking, 45 arguments", told(json.loads(Path("data/human_trees.json").read_text())["texts"], agents, out),
                   f"Stars compare with nobody named. {SAME} The tool never tells the AI this.")
    except QuotaExhausted as e:
        raise SystemExit(f"Stopped: {e}. Run the same command tomorrow; finished requests are saved.")
    every = [(n, k, m, x) for n, r in res.items() for k, v in r.items() for m, x in v.items() if "gap" in x]
    found = [e for e in every if e[3]["star"] == "**"]
    last = f"\n{len(every)} comparisons. Chance alone would give about {len(every) * 0.05:.0f} with one star and {len(every) * 0.01:.0f} with two.\n"
    last += "Very unlikely to be chance:\n" + "\n".join(f'  {n}: {k}, {MEASURES[m]} {x["gap"]:+.0f} points ({x["low"]:+.0f} to {x["high"]:+.0f})' for n, k, m, x in found) if found else "Nothing with two stars."
    print(last)
    if n := wording(rows, out / "wording.html"):
        print(f"\nBlind check for people, {n} rewordings:\n  open {out}/wording.html")
    (out / "report.txt").write_text("\n".join(shown) + "\n" + last + "\n")
    (out / "results.json").write_text(json.dumps({"compare": res, "speeches": rows}, ensure_ascii=False, indent=1))
    print(f"\n{spent(agents)}. Saved in {out}")
    return {"compare": res, "found": found, "rows": rows}


if __name__ == "__main__":
    main()
