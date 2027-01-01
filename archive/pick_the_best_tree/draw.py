"""Speech -> a clear tree of the speaker's argument, printed as plain text.

  python3 -m pick_the_best_tree.draw                      the three test speeches
  python3 -m pick_the_best_tree.draw --text speech.txt --speaker "Minister"

  1 points   restate each point so it stands alone (rhetorical questions become claims), merge repeats, find the conclusion
  2 trees    draw three different trees from the points, from the conclusion down
  3 judge    another model scores them against the speech, picks the best and says what to change
  4 repair   make those changes (skipped if there are none, or if the result breaks a rule)

Four Gemini requests per speech, more if an answer has to be sent back once. The steps follow published systems: restate, merge and
build down from the conclusion (arXiv 2605.13793); several judges, then repair (Glassbox, arXiv 2611.38626).
"""
from __future__ import annotations

import argparse
import json
import random
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from argument_map.build import Agent, claim_problems, content
from argument_map.text import sentences, split_passage

HERE = Path(__file__).resolve().parent
PRO, FLASH = "gemini-3.1-pro-preview", "gemini-3.8-flash"
STEPS = {"points": (FLASH, "medium", "1_points.md"), "trees": (PRO, "high", "2_trees.md"),
         "judge": (FLASH, "medium", "3_judge.md"), "repair": (PRO, "low", "4_repair.md")}
TESTS = [("homework", "data/cmv_attack.json", "CMV_bp4emo"), ("panhandling", "data/cmv_attack.json", "CMV_a6w4um"),
         ("pension", "data/scotus_open.json", "SCOTUS_2019.17-1712_pet")]
MAX_WORDS = 20


def load(cache=".cache", fake=None) -> dict:
    return {k: Agent({"provider": "gemini", "model": m, "thinking": t, "prompt": str(HERE / "prompts" / p)}, cache, fake)
            for k, (m, t, p) in STEPS.items()}


# ------------------------------------------------------------------ rules code can hold

def check_points(raw, text: dict) -> list[str]:
    ps = raw.get("points") if isinstance(raw, dict) else None
    if not isinstance(ps, list) or not ps or not all(isinstance(p, dict) for p in ps):
        return ['"points" is missing']
    out, ids, speech = [], [p.get("id") for p in ps], " ".join(text.values())
    if len(set(ids)) < len(ids):
        out.append("two points share an id")
    if raw.get("conclusion") not in ids:
        out.append('"conclusion" must be the id of a point')
    for p in ps:
        ns = [n for n in p.get("from") or [] if n in text]
        if not ns:
            out.append(f'{p.get("id")}: "from" must list its sentences')
        out += [f'{p.get("id")} {x}' for x in claim_problems(p.get("text"), " ".join(text[n] for n in ns), speech)]
    seen = {n for p in ps for n in p.get("from") or []} | {x.get("n") for x in raw.get("left_out") or [] if isinstance(x, dict)}
    lost = [str(n) for n in text if n not in seen]
    return out + ([f"sentences {', '.join(lost)} are in no point and not left out"] if lost else [])


def walk(t: dict, up=None, d=0):
    yield t, up, d
    for c in t.get("children") or []:
        if isinstance(c, dict):
            yield from walk(c, t, d + 1)


def check_tree(t, unused, points: dict, conclusion: str, text: dict) -> list[str]:
    if not isinstance(t, dict) or not t.get("text"):
        return ["a tree needs a top line"]
    out, used, speech = [], [], " ".join(text.values())
    if conclusion not in (t.get("points") or []):
        out.append(f"the top line must be the conclusion, {conclusion}")
    for n, up, d in walk(t):
        name, ids = f'"{str(n.get("text"))[:50]}"', [i for i in n.get("points") or [] if i in points]
        used += ids
        under = {i for x, _, _ in walk(n) for i in x.get("points") or [] if i in points}
        src = " ".join([text[s] for i in under for s in points[i]["from"] if s in text] + [points[i]["text"] for i in under])
        out += [f"{name} {x}" for x in claim_problems(n.get("text"), src, speech)]
        if len(str(n.get("text")).split()) > MAX_WORDS:
            out.append(f"{name} is too long; at most 15 words")
        if not ids and len(n.get("children") or []) < 2:
            out.append(f"{name} is a heading over fewer than two things; use the point itself")
        if up and content(str(n.get("text"))) == content(str(up.get("text"))):
            out.append(f"{name} repeats the line above it")
        if len(n.get("children") or []) > 5:
            out.append(f"{name} has more than 5 lines under it; group them")
        if d > 4:
            out.append(f"{name} is too deep")
    twice = sorted({i for i in used if used.count(i) > 1})
    if twice:
        out.append(f"points used twice: {', '.join(twice)}")
    lost = [i for i in points if i not in used and i not in {x.get("id") for x in unused or [] if isinstance(x, dict)}]
    return out + ([f"points neither used nor listed as unused: {', '.join(lost)}"] if lost else [])


# ------------------------------------------------------------------ printing

def show(t: dict, points: dict | None = None, d=0) -> str:
    mark = "" if d == 0 else "    " * (d - 1) + "  - "
    ns = sorted({n for i in t.get("points") or [] for n in (points or {}).get(i, {}).get("from", [])})
    tail = "" if points is None else f"  ({', '.join(map(str, ns))})" if ns else "  (heading)"
    return "\n".join([mark + ("AGAINST: " if t.get("against") else "") + str(t["text"]).rstrip(".") + tail] + [show(c, points, d + 1) for c in t.get("children") or []])


# ------------------------------------------------------------------ the four steps

def make(name: str, passage: str, out: Path, agents: dict) -> str:
    who, sents = sentences(passage)
    who, text, log = who or "The speaker", {s["n"]: s["text"] for s in sents}, out / name
    other = split_passage(passage)[1]
    base = {"speaker": who, "sentences": "\n".join(f'{n}. "{t}"' for n, t in text.items()),
            "context": f'\nThey are answering this (context only): "{" ".join(other.split())}"\n' if other else ""}
    notes = []

    p, bad, _ = agents["points"].ask(log, "1_points", lambda r: check_points(r, text), **base)
    if not p.get("points"):
        raise ValueError("no points came back: " + "; ".join(bad[:2]))
    notes += [f"points: {b}" for b in bad]
    points = {x["id"]: x for x in p["points"] if x.get("id") and x.get("text")}
    top = p.get("conclusion") if p.get("conclusion") in points else next(iter(points))
    plist = "\n".join(f'{i}. {x["text"]}' + (" (a view they reject)" if x.get("role") == "rejected" else "") for i, x in points.items())

    def check3(r):
        ts = r.get("trees") if isinstance(r, dict) else None
        if not isinstance(ts, list) or len(ts) < 2:
            return ['"trees" must hold three trees']
        return [f"tree {i}: {b}" for i, t in enumerate(ts[:3], 1) for b in check_tree(t, r.get("unused"), points, top, text)]
    raw, _, _ = agents["trees"].ask(log, "2_trees", check3, points=plist, conclusion=top, **base)
    unused = raw.get("unused") or []
    cands = [(t, check_tree(t, unused, points, top, text)) for t in (raw.get("trees") or [])[:3] if isinstance(t, dict) and t.get("text")]
    if not cands:
        raise ValueError("no tree came back")
    random.Random(name).shuffle(cands)                      # so the judge cannot favour the first one written
    names = dict(zip("XYZ", cands))

    def check_judge(r):
        s = r.get("scores") or {}
        ok = r.get("best") in names and isinstance(r.get("changes"), list) and all(
            isinstance((s.get(k) or {}).get(f), (int, float)) for k in names for f in ("faithful", "clear", "grouped", "complete"))
        return [] if ok else [f'score {", ".join(names)} on all four, name the best, and give "changes"']
    j, bad, _ = agents["judge"].ask(log, "3_judge", check_judge, trees="\n\n".join(f"TREE {k}\n{show(t)}" for k, (t, _) in names.items()), **base)
    if bad:
        notes.append("judge: no usable answer; first tree kept")
    total = {k: sum(v for v in (j.get("scores") or {}).get(k, {}).values() if isinstance(v, (int, float))) for k in names}
    best = j.get("best") if j.get("best") in names else "X"
    tree, bad = names[best]
    changes = [str(c) for c in j.get("changes") or []] if not notes or "judge" not in notes[-1] else []
    before = tree

    todo = changes + [f"Rule broken: {b}" for b in bad]
    if todo:
        r, rbad, _ = agents["repair"].ask(log, "4_repair", lambda r: check_tree(r.get("tree"), r.get("unused"), points, top, text),
                                          points=plist, tree=json.dumps(tree, ensure_ascii=False, indent=1), changes="\n".join(f"- {c}" for c in todo), **base)
        if isinstance(r.get("tree"), dict) and r["tree"].get("text") and len(rbad) <= len(bad):
            tree, unused, bad = r["tree"], r.get("unused") or [], rbad
        else:
            notes.append("repair broke more rules than it fixed; kept the judge's pick")
    notes += [f"still breaks a rule: {b}" for b in bad]
    lost = [f'{x.get("id")}: {points[x["id"]]["text"]} ({x.get("why")})' for x in unused if isinstance(x, dict) and x.get("id") in points]
    lost += [f'sentence {x["n"]}: {text[x["n"]]} ({x.get("why")})' for x in p.get("left_out") or [] if isinstance(x, dict) and x.get("n") in text]
    result = f"{show(tree, points)}\n" + (f"\nNot on the tree\n" + "\n".join("  " + x for x in lost) + "\n" if lost else "")
    detail = (f"{result}\nJudge's scores {j.get('scores')}\nbest {best}, totals {total}\nchanges asked for\n" + "\n".join("  " + c for c in changes) +
              f"\n\nnotes {notes}\n\nPoints\n{plist}\n\nBefore repair\n{show(before, points)}\n\nOther trees\n" +
              "\n\n".join(show(t, points) for k, (t, _) in names.items() if k != best) + "\n")
    log.mkdir(parents=True, exist_ok=True)
    (log / "tree.txt").write_text(detail)
    (log / "tree.json").write_text(json.dumps({"speaker": who, "tree": tree, "points": points, "sentences": text}, ensure_ascii=False, indent=1))
    return result


def main(argv=None, fake=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--text")
    ap.add_argument("--speaker", default="The speaker")
    ap.add_argument("--out", default="runs/trees")
    ap.add_argument("--cache", default=".cache")
    a = ap.parse_args(argv)
    if a.text:
        jobs = [(Path(a.text).stem, f"{a.speaker}: {Path(a.text).read_text().strip()}")]
    else:
        jobs = []
        for name, f, pid in TESTS:
            d = json.loads(Path(f).read_text())
            jobs.append((name, next(i["intervention"] for i in (d.values() if isinstance(d, dict) else d) if i["intervention_id"] == pid)))
    agents, out = load(a.cache, fake), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    print(f"Drawing {len(jobs)} tree{'s' * (len(jobs) > 1)}. This can take up to 10 minutes; nothing prints until a tree is done.", flush=True)

    def one(job):
        try:
            return job[0], make(job[0], job[1], out, agents)
        except Exception as e:                              # one failure does not stop the others
            return job[0], f"FAILED ({type(e).__name__}: {e})\n"
    done = {}
    with ThreadPoolExecutor(3) as pool:
        for name, r in pool.map(one, jobs):
            done[name] = r
            print(f"\n===== {name}\n\n{r}", flush=True)
    (out / "all.txt").write_text("\n".join(f"===== {n}\n\n{r}" for n, r in done.items()))
    print(f"Saved in {out}/all.txt")
    return done


if __name__ == "__main__":
    main()
