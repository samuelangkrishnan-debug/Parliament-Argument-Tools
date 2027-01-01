"""A speech -> a tree of the speaker's argument, in small steps. Code, not an AI, decides the final tree.

  python3 -m argument_tree.app                                   the tool: paste a speech in your browser
  python3 -m argument_tree.run                                   a made-up speech about a library, printed here
  python3 -m argument_tree.run --name market                     another made-up speech
  python3 -m argument_tree.run --text speech.txt --speaker "Minister"
  python3 -m argument_tree.run --main C                          same speech, with point C as the main claim

  1 split      code     sentences and their order
  2 restate    AI       a few sentences at a time; each point stands alone
  3 check      AI       another model compares each point with the speaker's words; a point that fails twice goes back to those words
  4 repeats    AI+code  two points merge only if each one implies the other
  5 overview   AI       three readings: the main claim, and what is not part of the argument
  6 link       AI       three readings: with the full speech in view, what does each point go under? Numbers only.
  7 tree       code     each point goes where most readings put it

Points outside the argument, and points with no clear place, are left out of the tree but listed. Nothing is deleted. The result is saved
as a page for thinking the argument through (tree.html), as text (tree.txt) and in Argdown (tree.argdown).
"""
from __future__ import annotations

import argparse
import json
import random
import string
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .agent import Agent
from .sentences import sentences
from .llm import QuotaExhausted
from .link import count, rows, study
from .page import argdown, page
from .tree import assemble, strength_changes

HERE = Path(__file__).resolve().parent
# The small model rewords; the stronger one checks it and builds the tree. On the 45 test texts the stronger one placed 75% of points, the small one 66%.
SMALL, STRONG = "gemini-3.5-flash-lite", "gemini-3.8-flash"
THINK = {"restate": "low", "check": "low", "repeats": "low", "main": "medium", "whole": "medium"}
SPEECHES = Path("data/bias_speeches.json")                   # made-up speeches to try it on
CHUNK = 5                                                    # sentences restated at a time


def load(cache=".cache", fake=None, model=STRONG) -> dict:
    """model: the one that finds the main claim and places the points."""
    return {k: Agent({"provider": "gemini", "model": SMALL if k in ("restate", "repeats") else STRONG if k == "check" else model, "thinking": t, "prompt": str(HERE / "prompts" / f"{k}.md")}, cache, fake)
            for k, t in THINK.items()}


def letters(n: int) -> list[str]:
    a = string.ascii_uppercase
    return [a[i] if i < 26 else a[i // 26 - 1] + a[i % 26] for i in range(n)]


def number(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool)


# ------------------------------------------------------------------ 2 restate, 3 check

def check_restate(raw, part: dict) -> list[str]:
    ps, out = rows(raw, "points"), []
    for p in ps:
        ns, t = [n for n in p.get("from") or [] if n in part], p.get("text")
        if not ns or not isinstance(t, str) or not t.strip():
            out.append(f'"{t}" needs wording and its sentence numbers in "from"')
            continue
        src = " ".join(part[n] for n in ns)
        if "?" in t:
            out.append(f'"{t}" is a question; state the claim it makes')
        if len(t.split()) > 30:
            out.append(f'"{t[:50]}..." is too long; at most 25 words')
        added = strength_changes(t, src)
        if added:
            out.append(f'"{t[:50]}" adds {", ".join(added)}, which its sentence does not say')
        if p.get("link") and str(p["link"]).lower() not in src.lower():
            out.append(f'the link "{p["link"]}" is not in its sentence')
    seen = {n for p in ps for n in p.get("from") or []} | {x.get("n") for x in rows(raw, "left_out")}
    lost = [str(n) for n in part if n not in seen]
    return out + ([f"sentences {', '.join(lost)} are not used and not left out"] if lost else [])


def restate(text: dict, agents: dict, log: Path) -> tuple[list[dict], list[dict], list[str]]:
    """The AI is never told who is speaking, here or in any other step."""
    ns, chunks = list(text), []
    for i in range(0, len(ns), CHUNK):
        chunks.append((ns[max(0, i - 3):i], ns[i:i + CHUNK]))

    def ask(job, note="", tag=""):
        k, (prev, part) = job
        before = f'Just before this, the speaker said (context only, do not rewrite): "{" ".join(text[n] for n in prev)}"\n' if prev else ""
        mine = {n: text[n] for n in part}
        raw, bad, _ = agents["restate"].ask(log, f"2_restate_{k}{tag}", lambda r: check_restate(r, mine), speaker="the speaker", before=before,
                                            sentences="\n".join(f'{n}. "{t}"' for n, t in mine.items()) + note)
        ps = [{"from": sorted(n for n in p["from"] if n in mine), "text": p["text"].strip().rstrip("."), "link": str(p.get("link") or ""),
               "rejected": bool(p.get("rejected"))} for p in rows(raw, "points")
              if isinstance(p.get("text"), str) and p["text"].strip() and isinstance(p.get("from"), list) and any(n in mine for n in p["from"])]
        out = [x for x in rows(raw, "left_out") if x.get("n") in mine]
        used = {n for p in ps for n in p["from"]} | {x["n"] for x in out}
        ps += [{"from": [n], "text": mine[n], "link": "", "rejected": False, "own_words": True} for n in mine if n not in used]
        return ps, out, bad
    with ThreadPoolExecutor(4) as pool:
        done = list(pool.map(ask, enumerate(chunks, 1)))
    points = sorted((p for ps, _, _ in done for p in ps), key=lambda p: p["from"][0])   # stable: keeps the order inside a sentence
    return points, [x for _, o, _ in done for x in o], [b for _, _, bad in done for b in bad]


def fidelity(points: list[dict], text: dict, agents: dict, log: Path) -> list[str]:
    """Ask a different model whether each point says what the speaker said. Failures are rewritten once, then replaced by the speaker's own words."""
    def ask(ps, tag):
        ids = {p["id"] for p in ps}
        raw, bad, _ = agents["check"].ask(
            log, f"3_check{tag}", lambda r: [] if ids <= {c.get("id") for c in rows(r, "checks") if isinstance(c.get("ok"), bool)} else ["check every statement"],
            speech=" ".join(text.values()),
            statements="\n".join(f'{p["id"]}. {p["text"]}\n   from: "{" ".join(text[n] for n in p["from"])}"' for p in ps))
        got = {c.get("id"): c for c in rows(raw, "checks")}
        return {p["id"]: str(got[p["id"]].get("problem") or "unclear") for p in ps if p["id"] in got and got[p["id"]].get("ok") is False}, bad
    wrong, bad = ask([p for p in points if not p.get("own_words")], "") if any(not p.get("own_words") for p in points) else ({}, [])
    notes = ["the wording check did not finish"] if bad else []
    if not wrong:
        return notes
    todo = [p for p in points if p["id"] in wrong]

    def again(p):
        mine = {n: text[n] for n in p["from"]}
        first = min(mine)
        before = " ".join(text[n] for n in text if first - 3 <= n < first)
        raw, _, _ = agents["restate"].ask(
            log, f'3_fix_{p["id"]}', lambda r: check_restate(r, mine), speaker="the speaker",
            before=f'Just before this, the speaker said (context only): "{before}"\n' if before else "",
            sentences="\n".join(f'{n}. "{t}"' for n, t in mine.items()) +
                      f'\n\nWrite ONE point only, the one this got wrong: "{p["text"]}"\nWhat was wrong: {wrong[p["id"]]}')
        t = next((x["text"] for x in rows(raw, "points") if isinstance(x.get("text"), str) and x["text"].strip()), None)
        return {**p, "text": t.strip().rstrip(".")} if t else None
    with ThreadPoolExecutor(4) as pool:
        fixed = {p["id"]: f for p, f in zip(todo, pool.map(again, todo)) if f}
    still, bad = ask(list(fixed.values()), "_again") if fixed else ({}, [])
    for p in todo:
        if p["id"] in fixed and p["id"] not in still and not bad:
            p["text"] = fixed[p["id"]]["text"]
        else:
            p["text"], p["own_words"] = " ".join(text[n] for n in p["from"]), True
    return notes


# ------------------------------------------------------------------ 4 repeats

def merge(points: list[dict], agents: dict, log: Path) -> tuple[list[dict], list[str]]:
    if len(points) < 3:
        return points, []
    ids, mixed = {p["id"] for p in points}, points[:]
    random.Random(len(points)).shuffle(mixed)                # random order, so the AI is not reading an argument
    ok = lambda x: x.get("a") in ids and x.get("b") in ids and x["a"] != x["b"] and number(x.get("ab")) and number(x.get("ba"))
    raw, _, _ = agents["repeats"].ask(log, "4_repeats", lambda r: [] if isinstance(r.get("pairs"), list) and all(isinstance(x, dict) and ok(x) for x in r["pairs"])
                                      else ['each pair needs "a", "b", "ab" and "ba"'], points="\n".join(f'{p["id"]}. {p["text"]}' for p in mixed))
    same = {frozenset((x["a"], x["b"])): min(x["ab"], x["ba"]) for x in rows(raw, "pairs") if ok(x)}   # the weaker direction counts (KPH)
    by, groups = {p["id"]: p for p in points}, [[p["id"]] for p in points]
    for pair in sorted(same, key=lambda k: (-same[k], sorted(k))):
        a, b = (next(g for g in groups if x in g) for x in sorted(pair))
        # a view the speaker rejects never merges with one they hold; every pair in a group must match
        if a is not b and same[pair] >= 8 and all(same.get(frozenset((x, y)), 0) >= 8 and by[x]["rejected"] == by[y]["rejected"] for x in a for y in b):
            a += b
            groups.remove(b)
    out, notes, order = [], [], [p["id"] for p in points]
    for g in groups:
        g = sorted(g, key=order.index)
        p = by[g[0]]
        for x in g[1:]:
            notes.append(f'"{by[x]["text"]}" repeats "{p["text"]}"')
            p["from"] = sorted(set(p["from"] + by[x]["from"]))
        out.append(p)
    return sorted(out, key=lambda p: order.index(p["id"])), notes


# ------------------------------------------------------------------ the whole thing

def begins(text: dict, points: list[dict]) -> list[tuple]:
    """Each sentence of the speech, with the points that begin in it."""
    return [(t, [i for i, p in enumerate(points) if p["from"][0] == n]) for n, t in text.items()]


def show(points: list[dict], parent: list, against: list[bool], top: int) -> str:
    out = []

    def line(i, d):
        p = points[i]
        tag = "" if d == 0 or not against[i] else "REPLY: " if against[parent[i]] else "OBJECTION: "
        src = ", ".join(map(str, p["from"])) or "not said outright; worded by the AI"
        out.append("    " * d + ("- " if d else "") + f'{tag}{p["text"]}  [{p["id"]}; {src}]' + (" (own words)" if p.get("own_words") else ""))
        for c in [c for c in range(len(points)) if parent[c] == i]:
            line(c, d + 1)
    line(top, 0)
    return "\n".join(out)


def make(name: str, passage: str, out: Path, agents: dict, main_id: str = "", show_quotes: bool = False, say=lambda s: print(f"  {s}", flush=True)) -> str:
    who, sents = sentences(passage)
    text, log, notes = {s["n"]: s["text"] for s in sents}, out / name, []
    if not text:
        raise ValueError("there is no speech here")
    say("putting each point into clear words")
    points, left, bad = restate(text, agents, log)
    if not points:
        raise ValueError("no points came back")
    notes += [f"rewording: {b}" for b in bad]
    for p, i in zip(points, letters(len(points))):
        p["id"] = i
    say("checking the wording against the speech")
    notes += fidelity(points, text, agents, log)
    say("joining repeats")
    points, same = merge(points, agents, log)
    texts = [p["text"] + (" (a view the speaker rejects)" if p["rejected"] else "") for p in points]
    ids = [p["id"] for p in points]
    if main_id and main_id not in ids:
        raise ValueError(f"there is no point {main_id}; the points are {', '.join(ids)}")
    d = study([texts], [begins(text, points)], agents, log, ids.index(main_id) if main_id else None, say=say)[0]
    got = [r for r in d["whole"] if r]
    if len(d["keep"]) > 1 and not got:
        raise ValueError("no usable reading came back; run it again")
    if len(got) < len(d["whole"]):
        notes.append(f'only {len(got)} of {len(d["whole"])} readings were usable')
    if d["worded"]:
        points.append({"id": "MAIN", "from": [], "text": d["texts"][-1], "rejected": False})
        notes.append("the speaker never states a main claim, so the AI worded one: check it first")
    n, root = len(points), d["main"]
    votes, how = count(got, n)
    parent, loose = assemble(votes, root, d["out"], len(got), got)
    against = [p not in (None, -1) and how[i][(p, "against")] > how[i][(p, "for")] for i, p in enumerate(parent)]
    kind = {**d["out"], **{i: "unplaced" for i in loose}}
    also = [[j for j, _ in v.most_common() if j != parent[i]] if i not in d["out"] else [] for i, v in enumerate(votes)]
    rival = [i for i, _ in d["mains"].most_common() if i != root]
    notes += [f'some readings took {points[i]["id"]} as the main claim: "{points[i]["text"]}" (to see that tree, add --main {points[i]["id"]})' for i in rival]

    result = show(points, parent, against, root) + "\n"
    scope = [i for i in range(n) if kind.get(i) == "scope"]
    result += "\nWhat the claim covers\n" + "\n".join(f'  {points[i]["text"]}  [{points[i]["id"]}]' for i in scope) + "\n" if scope else ""
    pile = [show(points, parent, against, i) + ("  (no clear place)" if kind[i] == "unplaced" else "") for i in range(n) if kind.get(i) in ("aside", "unplaced")]
    pile += [f'{text[x["n"]]}  [{x["n"]}]' for x in left]
    result += "\nLeft out of the tree\n" + "\n".join("  " + x.replace("\n", "\n  ") for x in pile) + "\n" if pile else ""
    result += "\nMerged\n" + "\n".join("  " + x for x in same) + "\n" if same else ""
    result += "\nNotes\n" + "\n".join("  " + x for x in notes) + "\n" if notes else ""
    log.mkdir(parents=True, exist_ok=True)
    (log / "tree.txt").write_text(f"{result}\nSpeech\n" + "\n".join(f"{k}. {t}" for k, t in text.items()) + "\n")
    data = {"name": name, "speaker": (who.capitalize() if who.isupper() and len(who) > 3 else who) or "The speaker", "points": [
        {"id": p["id"], "text": p["text"].rstrip("."), "said": [text[k] for k in p["from"]], "before": text.get(p["from"][0] - 1, "") if p["from"] else "",
         "own_words": bool(p.get("own_words")), "under": None if parent[i] in (None, -1) else points[parent[i]]["id"], "against": against[i], "kind": "main" if i == root else kind.get(i, ""),
         "also": [points[j]["id"] for j in also[i]], "maybe_main": i in rival} for i, p in enumerate(points)]
        + [{"id": f'S{x["n"]}', "text": text[x["n"]], "said": [text[x["n"]]], "before": text.get(x["n"] - 1, ""), "own_words": True, "under": None, "against": False,
            "kind": "aside", "also": [], "maybe_main": False} for x in left]}
    (log / "tree.json").write_text(json.dumps({**data, "sentences": text, "votes": [{str(j): v for j, v in x.items()} for x in votes], "readings": len(got), "notes": notes}, ensure_ascii=False, indent=1))
    (log / "tree.html").write_text(page(data))
    (log / "tree.argdown").write_text(argdown(data["points"]))
    if show_quotes:
        result += "\nThe speaker's exact words\n" + "\n".join(f'  {p["id"]}. "{" ".join(text[k] for k in p["from"])}"' for p in points if p["from"]) + "\n"
    return result


def spent(agents: dict) -> str:
    s = [a.llm.stats for a in agents.values()]
    return f'{sum(x["calls"] for x in s)} new requests, about ${sum(x["cost_usd"] for x in s):.3f}'


def main(argv=None, fake=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--name", default="library", help="a made-up speech: library, market, bins, night bus, park lights or school start")
    ap.add_argument("--text")
    ap.add_argument("--speaker", default="The speaker")
    ap.add_argument("--main", default="", help="the letter of the point to use as the main claim")
    ap.add_argument("--quotes", action="store_true", help="also print the exact words behind each point")
    ap.add_argument("--model", default=STRONG, help="finds the main claim and places the points")
    ap.add_argument("--out", default="runs/argument_tree")
    ap.add_argument("--cache", default=".cache")
    a = ap.parse_args(argv)
    if a.text:
        name, passage = Path(a.text).stem, f"{a.speaker}: {Path(a.text).read_text().strip()}"
    else:
        made_up = {s["topic"]: s["styles"]["plain"] for s in json.loads(SPEECHES.read_text())["everyday"]}
        if a.name not in made_up:
            raise SystemExit(f"--name must be one of: {', '.join(made_up)}")
        name, passage = a.name, f"{a.speaker}: {' '.join(made_up[a.name])}"
    agents = load(a.cache, fake, a.model)
    try:
        r = make(name, passage, Path(a.out), agents, a.main.strip(), a.quotes)
    except QuotaExhausted as e:
        raise SystemExit(f"Stopped: {e}. Run the same command tomorrow; finished steps are saved.")
    except ValueError as e:
        raise SystemExit(f"Stopped: {e}.")
    print(f"\n{r}\n{spent(agents)}. To think it through:\n  open {a.out}/{name}/tree.html")
    return r


if __name__ == "__main__":
    main()
