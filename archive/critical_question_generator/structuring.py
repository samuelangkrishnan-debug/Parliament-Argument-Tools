"""Stage 1 of Sam's pipeline: structuring, in two passes (design doc; change 12).

Pass 1 (points agent): list every argumentative statement in the passage as an exact quote.
    Code checks each quote is really in the passage; one retry; quotes still not found are dropped.
    Code numbers the points 1, 2, 3 and records whose message each comes from.
Pass 2 (regression agent): Sam's "what must be true?" regression, for the passage's speaker.
    For each claim: first list the requirements (what would have to be true for it to hold: each
    necessary, together enough), THEN match the speaker's points to them. Every answered requirement
    is asked "why is this true?" again; whatever the speaker leaves unargued is a dangling end, and
    every path ends in one. A point that covers only part of a requirement splits it into the part
    covered and the rest. Objections (views the speaker reports, or the other person's points) hang
    on the requirement they attack; the speaker's answer to them answers that requirement.
    Code checks it all (check_regression); one retry with the problems listed; then keeps what is
    valid (repair_regression) and numbers it: claims 1, 2 / requirements 1.1, 1.2 / under them
    1.1.1, 1.1.2, ...

Writes, per passage:
  s1_points.json  the numbered points
  s1_trees.json   the trees, with IDs and quotes, plus notes on anything code had to fix
  s1_trees.txt    the points and trees as an indented outline, for reading
  logs/           the exact prompt and raw reply of every call
"""

from __future__ import annotations

import json
import re
import string
import time
from pathlib import Path

from .agents import Agent
from .checks import normalize, quote_in_passage

REPLY_MARKER = "< this message is answering to >"
KINDS = ("fact", "principle", "prediction", "value")   # kinds of requirement


# ------------------------------------------------------------------ passage helpers


def split_passage(passage: str) -> tuple[str, str]:
    """(the speaker's own message, the message they reply to or "")."""
    i = passage.find(REPLY_MARKER)
    return (passage, "") if i < 0 else (passage[:i], passage[i + len(REPLY_MARKER):])


def name_of(text: str) -> str:
    m = re.match(r"\s*([^:\n]{1,40}):", text)
    return m.group(1).strip() if m else ""


def same_name(a: str, b: str) -> bool:
    return bool(a) and bool(b) and normalize(a) == normalize(b)


# ------------------------------------------------------------------ pass 1: points


def check_points(raw: dict, passage: str) -> list[str]:
    pts = raw.get("points")
    if not isinstance(pts, list) or not pts:
        return ['there is no "points" list, or it is empty']
    problems = []
    for k, p in enumerate(pts, 1):
        q = p.get("quote") if isinstance(p, dict) else None
        if not isinstance(q, str) or not q.strip():
            problems.append(f"point {k} has no quote")
        elif not quote_in_passage(q, passage):
            problems.append(f'point {k}: not found in the passage, copy it EXACTLY: "{q[:80]}"')
    return problems


def keep_points(raw: dict, passage: str) -> tuple[list[dict], list[str]]:
    """Number the valid points and record whose message each comes from."""
    own, reply = split_passage(passage)
    speaker, replied = name_of(own), name_of(reply)
    points, notes = [], []
    for p in raw.get("points") or []:
        q = p.get("quote") if isinstance(p, dict) else None
        if not isinstance(q, str) or not q.strip():
            continue
        if not quote_in_passage(q, passage):
            notes.append(f'point dropped, not found in the passage: "{q[:80]}"')
            continue
        in_reply = bool(reply) and not quote_in_passage(q, own) and quote_in_passage(q, reply)
        points.append({"n": len(points) + 1, "quote": q.strip(),
                       "message": "replied_to" if in_reply else "speaker",
                       "by": (replied if in_reply else speaker) or "?"})
    return points, notes


def points_list(points: list[dict]) -> str:
    return "\n".join(f'{p["n"]}. [{p["by"]}] "{p["quote"]}"' for p in points)


# ------------------------------------------------------------------ pass 2: walking the trees


def _walk(trees: list[dict]):
    """Yield (path, requirement, tree_index, parent) for every requirement at any depth."""
    def under(owner, path, ti):
        for k, r in enumerate(owner.get("requirements") or [], 1):
            if isinstance(r, dict):
                here = f"{path} > requirement {k}"
                yield here, r, ti, owner
                yield from under(r, here, ti)

    for i, t in enumerate(trees, 1):
        if isinstance(t, dict):
            yield from under(t, f"tree {i}", i)


def _nums(x) -> list:
    return x if isinstance(x, list) else []


# ------------------------------------------------------------------ pass 2: checks


def check_regression(raw: dict, points: list[dict], speaker: str) -> list[str]:
    """Everything the design requires that code can check. Empty list = passes."""
    trees = raw.get("trees")
    if not isinstance(trees, list) or not trees:
        return ['there is no "trees" list, or it is empty']
    by_n = {p["n"]: p for p in points}
    own = {n for n, p in by_n.items() if same_name(p["by"], speaker)}
    problems, used = [], set()
    mains = [t for t in trees if isinstance(t, dict) and t.get("main") is True]
    if len(mains) != 1:
        problems.append(f'exactly one tree must have "main": true (the claim {speaker} is ultimately arguing for); '
                        f"found {len(mains)}. Claims that work towards it go under it as requirements")

    conceded = set()
    for n in _nums(raw.get("conceded")):
        if n not in by_n:
            problems.append(f"'conceded' has {n!r}, which is not a point number")
        else:
            conceded.add(n)
            used.add(n)

    for i, t in enumerate(trees, 1):
        c = t.get("claim") if isinstance(t, dict) else None
        if not isinstance(c, dict) or not (c.get("text") or "").strip():
            problems.append(f"tree {i} has no claim text")
            continue
        if t.get("main") is True and conceded & set(_nums(c.get("from"))):
            problems.append(f"tree {i}: the main claim comes from point(s) {sorted(conceded & set(_nums(c.get('from'))))}, "
                            f"which {speaker} concedes; the main claim is what they argue for, usually after the 'but'")
        for n in _nums(c.get("from")):
            if n not in own:
                problems.append(f"tree {i} claim: 'from' has {n!r}, which is not one of {speaker}'s points")
            used.add(n)
        if not t.get("requirements"):
            problems.append(f"tree {i}: the claim has no requirements; list what would have to be true for it")

    for path, r, ti, parent in _walk(trees):
        if not (r.get("text") or "").strip():
            problems.append(f"{path}: has no text")
        if r.get("kind") not in KINDS:
            problems.append(f'{path}: kind is {r.get("kind")!r}; it must be one of {", ".join(KINDS)}')
        ans = _nums(r.get("answered_by"))
        for n in ans:
            if n in conceded:
                problems.append(f"{path}: 'answered_by' has point {n}, which {speaker} concedes; a conceded point "
                                "does not argue for anything")
            if n not in by_n:
                problems.append(f"{path}: 'answered_by' has {n!r}, which is not a point number")
            elif n not in own:
                problems.append(f"{path}: 'answered_by' has point {n}, which is not {speaker}'s; "
                                "another person's point can only be an objection")
            used.add(n)
        for n in _nums(r.get("objections")):
            if n not in by_n:
                problems.append(f"{path}: 'objections' has {n!r}, which is not a point number")
            used.add(n)
        kids = r.get("requirements") or []
        if ans and not kids:
            problems.append(f"{path} is answered, so ask why it is true: list its requirements "
                            "(dangling ends if the speaker gives no reasons)")

    aside = set()
    for s in raw.get("set_aside") or []:
        n = s.get("n") if isinstance(s, dict) else None
        if n not in by_n:
            problems.append(f"set_aside has {n!r}, which is not a point number")
        elif not (s.get("why") or "").strip():
            problems.append(f"point {n} is set aside without a reason")
        elif n in used:
            problems.append(f"point {n} is both used and set aside; do one or the other")
        else:
            aside.add(n)
    unused = [n for n in by_n if n not in used and n not in aside]
    if unused:
        problems.append("these points are not used: put each in 'answered_by' or 'objections' of the requirement "
                        "it bears on, or set it aside with a reason if it is not part of any argument: "
                        + ", ".join(map(str, unused)))
    return problems


# ------------------------------------------------------------------ pass 2: keep what is valid


def repair_regression(raw: dict, points: list[dict], speaker: str) -> tuple[list[dict], list[str]]:
    """After the retry: fix what code can, drop what it can't. Returns (trees, notes)."""
    notes = []
    by_n = {p["n"]: p for p in points}
    own = {n for n, p in by_n.items() if same_name(p["by"], speaker)}
    quote = lambda ns: " … ".join(by_n[n]["quote"] for n in ns) or None

    conceded = [n for n in _nums(raw.get("conceded")) if n in by_n]
    trees = []
    for t in raw.get("trees") or []:
        c = t.get("claim") if isinstance(t, dict) else None
        if not isinstance(c, dict) or not (c.get("text") or "").strip():
            notes.append("dropped a tree with no claim")
            continue
        frm = [n for n in _nums(c.get("from")) if n in own]
        if t.get("main") is True and set(frm) & set(conceded):
            notes.append(f"main claim: dropped conceded point(s) {sorted(set(frm) & set(conceded))} from it")
            frm = [n for n in frm if n not in conceded]
        trees.append({"speaker": speaker, "main": t.get("main") is True,
                      "claim": {"text": c["text"].strip(), "from": frm, "quote": quote(frm), "inferred": not frm},
                      "requirements": t.get("requirements") or []})

    def clean(owner, path):
        keep = []
        for k, r in enumerate(owner.get("requirements") or [], 1):
            here = f"{path} > requirement {k}"
            if not isinstance(r, dict) or not (r.get("text") or "").strip():
                notes.append(f"{here}: no text, dropped")
                continue
            ans = [n for n in _nums(r.get("answered_by")) if n in own and n not in conceded]
            if len(ans) < len(_nums(r.get("answered_by"))):
                notes.append(f"{here}: dropped answered_by numbers that are not {speaker}'s points")
            obj = [n for n in _nums(r.get("objections")) if n in by_n]
            kind = r.get("kind") if r.get("kind") in KINDS else "fact"
            if kind != r.get("kind"):
                notes.append(f"{here}: kind {r.get('kind')!r} set to fact")
            item = {"text": r["text"].strip(), "kind": kind, "answered_by": ans, "quote": quote(ans),
                    "objections": [{"n": n, "by": by_n[n]["by"], "quote": by_n[n]["quote"]} for n in obj],
                    "requirements": r.get("requirements") or []}
            if (r.get("rules_out") or "").strip():   # V1: added by the counter-case check
                item["rules_out"] = r["rules_out"].strip()
            clean(item, here)
            if ans and not item["requirements"]:
                notes.append(f"{here}: answered but not broken down")
            keep.append(item)
        owner["requirements"] = keep

    for i, t in enumerate(trees, 1):
        clean(t, f"tree {i}")
        if not t["requirements"]:
            notes.append(f"tree {i}: claim has no requirements")
    mains = [t for t in trees if t["main"]]
    if len(mains) != 1 and trees:
        keep = mains[0] if mains else max(trees, key=lambda t: sum(1 for _ in _walk([t])))
        for t in trees:
            t["main"] = t is keep
        notes.append(f"{len(mains)} main claims marked; kept tree {trees.index(keep) + 1} as the main one")
    trees.sort(key=lambda t: not t["main"])          # the main claim is always tree 1

    used = used_points(trees) | set(conceded)
    aside = {s["n"] for s in keep_set_aside(raw, points, used)}
    unused = [n for n in by_n if n not in used and n not in aside]
    if unused:
        notes.append("points neither used nor set aside: " + ", ".join(map(str, unused)))
    if trees:
        trees[0]["conceded"] = [{"n": n, "quote": by_n[n]["quote"]} for n in conceded]
    return trees, notes


def keep_set_aside(raw: dict, points: list[dict], used: set) -> list[dict]:
    """The valid set-aside entries: a real point, with a reason, not used anywhere."""
    by_n = {p["n"]: p for p in points}
    out, seen = [], set()
    for s in raw.get("set_aside") or []:
        n = s.get("n") if isinstance(s, dict) else None
        if n in by_n and n not in used and n not in seen and (s.get("why") or "").strip():
            out.append({"n": n, "quote": by_n[n]["quote"], "why": s["why"].strip(), "by": by_n[n]["by"]})
            seen.add(n)
    return out


def used_points(trees: list[dict]) -> set:
    used = set()
    for t in trees:
        used.update(t["claim"]["from"])
    for _, r, _, _ in _walk(trees):
        used.update(r["answered_by"])
        used.update(o["n"] for o in r["objections"])
    return used


# ------------------------------------------------------------------ IDs


def letters(k: int) -> str:
    """1 -> a, 26 -> z, 27 -> aa."""
    s = ""
    while k:
        k, r = divmod(k - 1, 26)
        s = string.ascii_lowercase[r] + s
    return s


def number(trees: list[dict]) -> list[dict]:
    """Claims 1, 2; requirements 1.1, 1.2; under them 1.1.1, 1.1.2, ... (the ID is the path back)."""
    def under(owner, oid):
        for k, r in enumerate(owner.get("requirements") or [], 1):
            r["id"] = f"{oid}.{k}"
            under(r, r["id"])

    for i, t in enumerate(trees, 1):
        t["id"] = t["claim"]["id"] = str(i)
        under(t, t["id"])
    return trees


# ------------------------------------------------------------------ outline, for reading


def outline(trees: list[dict], points: list[dict], set_aside: list[dict] = (), gaps: list[dict] = ()) -> str:
    lines = ["POINTS (pass 1)"]
    lines += [f'  {p["n"]:>3}. [{p["by"]}] {p["quote"]}' for p in points]
    lines += ["", "TREES (pass 2)   what must be true; (n) = the speaker's points that argue it; "
                  "[dangling] = nobody argues it", ""]

    def under(owner, depth):
        for r in owner.get("requirements") or []:
            said = (f' ({", ".join(map(str, r["answered_by"]))})' if r.get("answered_by")
                    else " [not argued; split below]" if r.get("requirements") else " [dangling]")
            if r.get("answered_by") and not r.get("requirements"):
                said += " [not broken down]"
            lines.append(f"{r['id']:<12}{'  ' * depth}[{r['kind']}] {r['text']}{said}")
            if r.get("rules_out"):
                lines.append(f"{'':<12}{'  ' * (depth + 1)}rules out: {r['rules_out']}")
            for o in r.get("objections") or []:
                lines.append(f"{'':<12}{'  ' * (depth + 1)}objection ({o['n']}, {o['by']}): {o['quote']}")
            under(r, depth + 1)

    for t in trees:
        c = t["claim"]
        said = f' ({", ".join(map(str, c["from"]))})' if c.get("from") else " [unstated]"
        tag = "MAIN" if t.get("main") else "side"
        lines.append(f"{t['id']:<12}[{t.get('speaker') or '?'}, {tag}]  {c['text']}{said}")
        under(t, 1)
        lines.append("")
    conceded = [c for t in trees for c in t.get("conceded") or []]
    if conceded:
        lines.append("CONCEDED (the speaker grants these; never their claim)")
        lines += [f'  {c["n"]:>3}. {c["quote"]}' for c in conceded]
        lines.append("")
    if set_aside:
        lines.append("SET ASIDE (pass 2 says these are not part of any argument: check it didn't drop real reasoning)")
        lines += [f'  {s["n"]:>3}. {s["quote"]}\n         why: {s["why"]}' for s in set_aside]
        lines.append("")
    if gaps:
        lines.append("TARGETS")
        lines += [f'  {g["at"] or "-":<12}{g["type"]:<26}{g["text"]}' for g in gaps]
    return "\n".join(lines)


# ------------------------------------------------------------------ coverage of pass 1


def unlisted_sentences(points: list[dict], passage: str, min_words: int = 6) -> list[str]:
    """Sentences no pass-1 point touches. Information only: usually filler, but could be reasoning
    pass 1 missed (decision 5 says include ALL of it)."""
    quotes = [normalize(p["quote"]) for p in points]
    out = []
    for part in split_passage(passage):
        body = re.sub(r"^\s*[^:\n]{1,40}:", "", part, count=1)
        for s in re.split(r"(?<=[.!?])\s+|\n+", body):
            ns = normalize(s)
            words = set(ns.split())
            if len(ns.split()) < min_words:
                continue
            if not any(q and (q in ns or ns in q or len(set(q.split()) & words) >= 0.6 * min(len(words), len(set(q.split()))))
                       for q in quotes):
                out.append(s.strip())
    return out


# ------------------------------------------------------------------ the stage


def _with_retry(agent: Agent, pdir: Path, label: str, check, retries: int, **vars):
    feedback, raw, problems, attempts = "", {}, [], 0
    for attempt in range(retries + 1):
        attempts = attempt + 1
        raw = agent.run(pdir / "logs", f"{label}.try{attempts}", sample=attempt, feedback=feedback, **vars)
        problems = check(raw)
        if not problems:
            break
        feedback = ("Your previous answer had these problems. Fix them and return the full JSON again:\n- "
                    + "\n- ".join(problems))
    return raw, problems, attempts


HARMLESS = ("is answered, so ask why it is true",)   # code marks these "not broken down"; Stage 2 targets them


def serious(problems: list[str]) -> list[str]:
    """The problems worth paying for a retry (in full1, all 12 regression retries were for harmless ones)."""
    return [p for p in problems if not any(h in p for h in HARMLESS)]


def run_structuring(item: dict, pdir: Path, agents: dict, retries: int = 1) -> dict:
    passage = item["intervention"]
    speaker = name_of(split_passage(passage)[0])
    pdir.mkdir(parents=True, exist_ok=True)

    # pass 1
    raw1, problems1, tries1 = _with_retry(agents["points"], pdir, "s1a_points",
                                          lambda r: check_points(r, passage), retries, passage=passage)
    points, notes1 = keep_points(raw1, passage)
    if not points:
        raise ValueError("pass 1 found no argumentative points")
    (pdir / "s1_points.json").write_text(json.dumps(
        {"points": points, "meta": {"agent": agents["points"].name, "model": agents["points"].model,
                                    "attempts": tries1, "problems_after_retry": problems1,
                                    "fixed_by_code": notes1}}, indent=2, ensure_ascii=False))

    # pass 2: the regression
    raw2, problems2, tries2 = _with_retry(agents["regression"], pdir, "s1b_regression",
                                          lambda r: serious(check_regression(r, points, speaker)), retries,
                                          passage=passage, speaker=speaker, points=points_list(points))
    trees, notes2 = repair_regression(raw2, points, speaker)
    conceded = {c["n"] for t in trees for c in t.get("conceded") or []}
    set_aside = keep_set_aside(raw2, points, used_points(trees) | conceded)
    number(trees)
    out = {
        "trees": trees,
        "set_aside": set_aside,
        "meta": {"model": agents["regression"].model, "speaker": speaker,
                 "attempts": {"points": tries1, "regression": tries2},
                 "problems_after_retry": problems2, "fixed_by_code": notes1 + notes2,
                 "unlisted_sentences": unlisted_sentences(points, passage),
                 "time": time.strftime("%Y-%m-%d %H:%M:%S")},
    }
    (pdir / "s1_trees.json").write_text(json.dumps(out, indent=2, ensure_ascii=False))
    (pdir / "s1_trees.txt").write_text(outline(trees, points, set_aside))
    return out
