"""Version 1: a speech -> a tree of the speaker's argument, in small steps. No step asks an AI to design the tree.

  python3 -m stepwise.run                                   the homework speech
  python3 -m stepwise.run --name panhandling                or pension
  python3 -m stepwise.run --text speech.txt --speaker "Minister"
  python3 -m stepwise.run --main C                          same speech, with point C as the main claim

  1 split      code     sentences, their order, and later their linking words
  2 restate    AI       a few sentences at a time; each point stands alone
  3 check      AI       another model compares each point with the speaker's words; a point that fails twice goes back to those words
  4 repeats    AI+code  two points merge only if each one implies the other
  5 main claim AI       the one decision that needs every point
  6 place      AI       one point at a time, seeing only its possible homes; if none fits, it sees all of them
  7 tree       code     the best-scoring tree, and a "check" mark where the choice was close or the speaker's linking words disagree
"""
from __future__ import annotations

import argparse
import json
import random
import string
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from argmap.build import Agent, content
from argmap.text import sentences
from cqpipe.llm import QuotaExhausted

from .tree import assemble, points_back, strength_changes

HERE = Path(__file__).resolve().parent
SMALL, CHECKER = "gemini-3.5-flash-lite", "gemini-3.8-flash"
THINK = {"restate": "low", "check": "low", "repeats": "low", "main": "medium", "place": "medium", "whole": "medium"}
SPEECHES = {"homework": ("data/cmv_attack.json", "CMV_bp4emo"), "panhandling": ("data/cmv_attack.json", "CMV_a6w4um"),
            "pension": ("data/scotus_open.json", "SCOTUS_2019.17-1712_pet")}
CHUNK = 5                                                    # sentences restated at a time


def load(cache=".cache", fake=None, model=SMALL) -> dict:
    return {k: Agent({"provider": "gemini", "model": CHECKER if k == "check" else model, "thinking": t, "prompt": str(HERE / "prompts" / f"{k}.md")}, cache, fake)
            for k, t in THINK.items()}


def letters(n: int) -> list[str]:
    a = string.ascii_uppercase
    return [a[i] if i < 26 else a[i // 26 - 1] + a[i % 26] for i in range(n)]


def rows(raw, key) -> list[dict]:
    x = raw.get(key) if isinstance(raw, dict) else None
    return [r for r in x if isinstance(r, dict)] if isinstance(x, list) else []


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


def restate(text: dict, who: str, agents: dict, log: Path) -> tuple[list[dict], list[dict], list[str]]:
    ns, chunks = list(text), []
    for i in range(0, len(ns), CHUNK):
        chunks.append((ns[max(0, i - 3):i], ns[i:i + CHUNK]))

    def ask(job, note="", tag=""):
        k, (prev, part) = job
        before = f'Just before this, {who} said (context only, do not rewrite): "{" ".join(text[n] for n in prev)}"\n' if prev else ""
        mine = {n: text[n] for n in part}
        raw, bad, _ = agents["restate"].ask(log, f"2_restate_{k}{tag}", lambda r: check_restate(r, mine), speaker=who, before=before,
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


# ------------------------------------------------------------------ 5 main claim (also used by the test, many texts at a time)

def find_main(texts: dict, agent, log: Path, label: str) -> dict:
    """texts: {item number: [(id, text, rejected)]} -> {item number: {"scores": {id: score}, "stated": bool, "claim": str}}"""
    ids = {k: {str(i) for i, _, _ in ps} for k, ps in texts.items()}

    def good(a):
        return a.get("item") in ids and isinstance(a.get("scores"), dict) and any(str(k) in ids[a["item"]] and number(v) for k, v in a["scores"].items())
    listing = "\n\n".join(f"ARGUMENT {k}\n" + "\n".join(f'{i}. {t}' + (" (a view the speaker rejects)" if r else "") for i, t, r in ps) for k, ps in texts.items())
    raw, _, _ = agent.ask(log, label, lambda r: [f"no scores for argument {k}" for k in ids if k not in {a["item"] for a in rows(r, "answers") if good(a)}], items=listing)
    return {a["item"]: {"scores": {str(k): v for k, v in a["scores"].items() if str(k) in ids[a["item"]] and number(v)},
                        "stated": a.get("stated") is not False, "claim": str(a.get("claim") or "")} for a in rows(raw, "answers") if good(a)}


# ------------------------------------------------------------------ 6 place (the test uses exactly the same questions)

def near_homes(i: int, root: int, texts: list[str]) -> list[int]:
    """The main claim, the points either side, one more before, and the point sharing the most words."""
    rest = [j for j in range(len(texts)) if j not in (i, root)]
    before, after = [j for j in rest if j < i][-2:], [j for j in rest if j > i][:1]
    others = [j for j in rest if j not in before + after]
    mine = content(texts[i])
    alike = max(others, key=lambda j: len(mine & content(texts[j])), default=None)
    extra = [alike] if alike is not None and mine & content(texts[alike]) else []
    return [root] + before + after + extra


def place(jobs: list[dict], agent, log: Path, label: str) -> list[dict]:
    """jobs: [{"texts", "i", "root", "homes"}] -> [{"homes": {j: score}, "as": {j: for/against}, "none", "joins", "doing"}], one request for them all."""
    names, listing = [], []
    for k, b in enumerate(jobs, 1):
        others = [j for j in b["homes"] if j != b["root"]]
        random.Random(f'{k}{b["texts"][b["i"]]}').shuffle(others)     # the order they were said in is kept for the second opinion
        nm = {"M": b["root"], **{a.lower(): j for a, j in zip(letters(len(others)), others)}}
        names.append(nm)
        listing.append(f"ITEM {k}\n" + "\n".join(f'{a}: "{b["texts"][j]}"' for a, j in nm.items()) + f'\nPOINT: "{b["texts"][b["i"]]}"')

    def scores(a):
        nm, h = names[a["item"] - 1], a.get("homes") if isinstance(a.get("homes"), dict) else {}
        return {nm[x]: v for x, v in h.items() if x in nm and isinstance(v, dict) and number(v.get("score"))}

    def good(a):
        return isinstance(a.get("item"), int) and 1 <= a["item"] <= len(jobs) and len(scores(a)) == len(names[a["item"] - 1])
    raw, _, _ = agent.ask(log, label, lambda r: [f"item {k}: score every home it lists" for k in range(1, len(jobs) + 1)
                                                 if k not in {a["item"] for a in rows(r, "answers") if good(a)}], items="\n\n".join(listing))
    got, out = {a["item"]: a for a in rows(raw, "answers") if good(a)}, []
    for k, nm in enumerate(names, 1):
        a = got.get(k)
        s = scores(a) if a else {}
        out.append({"homes": {j: v["score"] for j, v in s.items()}, "as": {j: "against" if v.get("as") == "against" else "for" for j, v in s.items()},
                    "none": bool(a and a.get("none") is True), "joins": nm.get(a.get("joins")) if a and isinstance(a.get("joins"), str) else None,
                    "doing": str(a.get("doing") or "") if a else "", "answered": bool(a)})
    return out


# ------------------------------------------------------------------ the whole thing

def show(points: list[dict], parent: list[int], against: list[bool], flags: list[list[str]], joins: list) -> str:
    out = []

    def line(i, d):
        p = points[i]
        tag = "" if d == 0 or not against[i] else "REPLY: " if against[parent[i]] else "OBJECTION: "
        src = ", ".join(map(str, p["from"])) or "not said outright; worded by the AI"
        out.append("    " * d + ("- " if d else "") + f'{tag}{p["text"]}  [{p["id"]}; {src}]' + (" (own words)" if p.get("own_words") else "") +
                   ("  <-- check" if flags[i] else ""))
        if joins[i] is not None and d and parent[joins[i]] == parent[i]:
            out.append("    " * d + f'  (read together with {points[joins[i]]["id"]})')
        for c in [c for c in range(len(points)) if parent[c] == i]:
            line(c, d + 1)
    line(parent.index(-1), 0)
    return "\n".join(out)


def make(name: str, passage: str, out: Path, agents: dict, main_id: str = "") -> str:
    who, sents = sentences(passage)
    text, log, notes = {s["n"]: s["text"] for s in sents}, out / name, []
    if not text:
        raise ValueError("there is no speech here")
    say = lambda s: print(f"  {s}", flush=True)
    say("restating")
    points, left, bad = restate(text, who or "the speaker", agents, log)
    if not points:
        raise ValueError("no points came back")
    notes += [f"rewording: {b}" for b in bad]
    for p, i in zip(points, letters(len(points))):
        p["id"] = i
    for k, p in enumerate(points):                           # the clue: the linking word the AI copied, or how the sentence opens
        opens = k == 0 or points[k - 1]["from"][-1] != p["from"][0]
        p["hint"] = points_back(p["link"]) or (points_back(text[p["from"][0]]) if opens else "")
    say("checking the wording")
    notes += fidelity(points, text, agents, log)
    say("looking for repeats")
    points, same = merge(points, agents, log)
    say("finding the main claim")
    ids = [p["id"] for p in points]
    m = find_main({1: [(p["id"], p["text"], p["rejected"]) for p in points]}, agents["main"], log, "5_main").get(1)
    ranked = sorted((m or {}).get("scores", {}).items(), key=lambda x: -x[1])
    if main_id:
        if main_id not in ids:
            raise ValueError(f"there is no point {main_id}; the points are {', '.join(ids)}")
        root = ids.index(main_id)
    elif m and not m["stated"] and m["claim"]:
        points.append({"id": "MAIN", "from": [], "text": m["claim"].rstrip("."), "hint": "", "rejected": False})
        root = len(points) - 1
        notes.append("the speaker never states a main claim, so the AI worded one: check it first, or pick a point with --main")
    elif ranked:
        root = ids.index(ranked[0][0])
        close = [i for i, s in ranked[1:] if ranked[0][1] - s < 2]
        notes += [f'the main claim could also be {i}: "{points[ids.index(i)]["text"]}" (to see that tree, add --main {i})' for i in close]
    else:
        raise ValueError("no main claim came back; run it again")

    n, texts = len(points), [p["text"] for p in points]
    todo = [i for i in range(n) if i != root]
    say(f"placing {len(todo)} points, one at a time")

    def one(i):
        a = place([{"texts": texts, "i": i, "root": root, "homes": near_homes(i, root, texts)}], agents["place"], log, f'6_place_{points[i]["id"]}')[0]
        if (a["none"] or max(a["homes"].values(), default=0) < 5) and len(near_homes(i, root, texts)) < n - 1:   # nothing nearby fits: look at every point
            b = place([{"texts": texts, "i": i, "root": root, "homes": [root] + [j for j in range(n) if j not in (i, root)]}], agents["place"], log, f'6_place_{points[i]["id"]}_all')[0]
            a = b if b["answered"] else a
        return a
    with ThreadPoolExecutor(4) as pool:
        got = dict(zip(todo, pool.map(one, todo)))
    blank = {"homes": {}, "as": {}, "joins": None, "doing": "", "none": False, "answered": True}
    placed = [got.get(i, blank) for i in range(n)]
    hints = [p["hint"] for p in points]
    parent, flags = assemble(n, root, [a["homes"] for a in placed], hints)
    against = [parent[i] != -1 and placed[i]["as"].get(parent[i]) == "against" for i in range(n)]

    tree = show(points, parent, against, flags, [a["joins"] for a in placed])
    marks = [f'{points[i]["id"]}: {"; ".join(f)}' for i, f in enumerate(flags) if f]
    result = tree + "\n"
    result += "\nWorth checking\n" + "\n".join("  " + x for x in marks) + "\n" if marks else ""
    result += "\nMerged\n" + "\n".join("  " + x for x in same) + "\n" if same else ""
    result += "\nLeft out\n" + "\n".join(f'  {x["n"]}: {text[x["n"]]} ({x.get("why")})' for x in left) + "\n" if left else ""
    result += "\nNotes\n" + "\n".join("  " + x for x in notes) + "\n" if notes else ""
    scores = "\n".join(f'{points[i]["id"]} ({placed[i]["doing"]}): ' + ", ".join(f'{points[j]["id"]} {s} {placed[i]["as"][j]}' for j, s in sorted(placed[i]["homes"].items(), key=lambda x: -x[1])) for i in todo)
    log.mkdir(parents=True, exist_ok=True)
    (log / "tree.txt").write_text(f"{result}\nEvery score\nMain claim: {ranked}\n{scores}\n\nSpeech\n" + "\n".join(f"{k}. {t}" for k, t in text.items()) + "\n")
    (log / "tree.json").write_text(json.dumps({"speaker": who, "sentences": text, "points": points, "parent": parent, "against": against, "flags": flags, "placed": placed},
                                              ensure_ascii=False, indent=1))
    return result


def spent(agents: dict) -> str:
    s = [a.llm.stats for a in agents.values()]
    return f'{sum(x["calls"] for x in s)} new requests, about ${sum(x["cost_usd"] for x in s):.3f}'


def main(argv=None, fake=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--name", choices=list(SPEECHES), default="homework")
    ap.add_argument("--text")
    ap.add_argument("--speaker", default="The speaker")
    ap.add_argument("--main", default="", help="the letter of the point to use as the main claim")
    ap.add_argument("--model", default=SMALL)
    ap.add_argument("--out", default="runs/stepwise")
    ap.add_argument("--cache", default=".cache")
    a = ap.parse_args(argv)
    if a.text:
        name, passage = Path(a.text).stem, f"{a.speaker}: {Path(a.text).read_text().strip()}"
    else:
        name, (f, pid) = a.name, SPEECHES[a.name]
        d = json.loads(Path(f).read_text())
        passage = next(i["intervention"] for i in (d.values() if isinstance(d, dict) else d) if i["intervention_id"] == pid)
    agents = load(a.cache, fake, a.model)
    try:
        r = make(name, passage, Path(a.out), agents, a.main.strip())
    except QuotaExhausted as e:
        raise SystemExit(f"Stopped: {e}. Run the same command tomorrow; finished steps are saved.")
    except ValueError as e:
        raise SystemExit(f"Stopped: {e}.")
    print(f"\n{r}\n{spent(agents)}. Every score is in {a.out}/{name}/tree.txt")
    return r


if __name__ == "__main__":
    main()
