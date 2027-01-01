"""Stages 1-2, speaker version: the tree follows the speaker's own connectives.

Code splits the speech and reads the connectives (discourse.py). The AI is asked only to place the units
the speaker left unconnected (mostly how each sentence relates to the main claim) and to name the
conclusion. Every box holds the speaker's exact words; links the speaker made are labelled with their
word ("since", "so", "but"); links the AI made are marked as guesses.

The result has the same shape as core.stage2's, plus 'links' (how each box hangs from its parent).
"""
from __future__ import annotations

import re
from pathlib import Path

from critical_question_generator.structuring import _with_retry, same_name

from .core import UNSTATED_MIN, faithful
from .discourse import segment, strip_opener


def _num(x):
    if isinstance(x, bool):
        return None
    if isinstance(x, int):
        return x
    if isinstance(x, str) and x.strip().isdigit():
        return int(x.strip())
    return None


def to_place(units: list[dict]) -> list[int]:
    return [u["n"] for u in units if not u.get("link")]


def check(raw: dict, units: list[dict], speaker: str) -> list[str]:
    if not isinstance(raw, dict):
        return ["the answer is not a JSON object"]
    by = {u["n"]: u for u in units}
    own = {n for n, u in by.items() if same_name(u["by"], speaker)}
    problems, done = [], {}
    c = raw.get("conclusion")
    cn = _num(c)
    if isinstance(c, dict):
        text = (c.get("implied") or "").strip()
        if not text:
            problems.append('an implied conclusion needs its sentence: {"implied": "..."}')
        elif faithful(text, " ".join(by[n]["text"] for n in own))[0] < UNSTATED_MIN:
            problems.append("the implied conclusion uses words the speaker did not; keep to their words")
    elif cn not in own:
        problems.append(f"the conclusion {c!r} is not one of {speaker}'s units")
    edges = {u["n"]: u["link"]["to"] for u in units if u.get("link")}
    need = [n for n in to_place(units) if n != cn]
    for p in raw.get("place") or []:
        n = _num((p or {}).get("n"))
        if n not in by:
            problems.append(f"place: {p.get('n')!r} is not a unit")
            continue
        if n in done:
            problems.append(f"unit {n} is placed twice; place each unit once")
            continue
        if by[n].get("link"):
            problems.append(f"unit {n} is already linked by the speaker's own words; leave it")
            continue
        if n == cn:
            problems.append(f"unit {n} is the conclusion; do not place it")
            continue
        done[n] = p
        for key in ("supports", "same_as", "objection_to"):
            if key in p:
                t = _num(p[key])
                if t not in by or t == n:
                    problems.append(f"unit {n}: '{key}' {p[key]!r} is not another unit")
                elif key == "supports" and n in own and t not in own:
                    problems.append(f"unit {n} is {speaker}'s; it cannot support another speaker's unit")
                elif key != "objection_to":
                    edges[n] = t
                break
        else:
            if "aside" not in p:
                problems.append(f"unit {n}: say supports, same_as, objection_to or aside")
    missing = [n for n in need if n not in done]
    if missing:
        problems.append("these units are not placed: " + ", ".join(map(str, missing)))
    for n in edges:                                      # nothing may end up supporting itself
        seen, cur = {n}, edges.get(n)
        while cur is not None:
            if cur in seen:
                problems.append(f"unit {n} ends up supporting itself (a loop)")
                break
            seen.add(cur)
            cur = edges.get(cur)
    return problems


def build(raw: dict, units: list[dict], speaker: str) -> tuple[dict, list[str]]:
    """Boxes from units joined by 'same' links; reasons, replies and objections between boxes."""
    raw = raw if isinstance(raw, dict) else {}
    by = {u["n"]: u for u in units}
    own = {n for n, u in by.items() if same_name(u["by"], speaker)}
    notes = []
    link = {}                                            # n -> (to, as, word, said)
    result_word = set()                                  # links whose word opens the claim ("X, so Y")
    for u in units:
        if u.get("link"):
            l = u["link"]
            link[u["n"]] = (l["to"], l["as"], l["word"], l.get("said", True))
            if l.get("result"):
                result_word.add(u["n"])
    c = raw.get("conclusion")
    cn = _num(c) if _num(c) in own else None
    implied = (c.get("implied") or "").strip() if isinstance(c, dict) else ""
    asides, why_unconnected = [], {}
    for p in raw.get("place") or []:
        n = _num((p or {}).get("n"))
        if n not in by or n in link or n == cn:
            continue
        for key, kind in (("supports", "reason"), ("same_as", "same"), ("objection_to", "objection")):
            t = _num(p.get(key)) if key in p else None
            if t in by and t != n:
                if kind == "reason" and n in own and t not in own:
                    continue
                link[n] = (t, kind, None, False)
                break
        else:
            if "aside" in p:
                asides.append({"ns": [n], "why": str(p.get("aside") or "").strip()})
            elif "unconnected" in p:
                why_unconnected[n] = str(p.get("unconnected") or "").strip()
    # cut any loop the AI's links made (the speaker's own links are kept)
    for n in list(link):
        seen, cur = {n}, link.get(n, (None,))[0]
        while cur is not None and cur in link:
            if cur in seen:
                guess = next((x for x in seen if not link[x][3]), None)
                if guess:
                    del link[guess]
                    notes.append(f"unit {guess}: link removed, it made a loop")
                break
            seen.add(cur)
            cur = link[cur][0]
    # boxes: units that restate or illustrate another share its box
    box = {u["n"]: u["n"] for u in units}
    def find(x):
        while box[x] != x:
            x = box[x]
        return x
    for n, (t, kind, _, _) in link.items():
        if kind == "same":
            box[find(n)] = find(t)
    members = {}
    for u in units:
        members.setdefault(find(u["n"]), []).append(u["n"])
    aside_ns = {n for a in asides for n in a["ns"]}
    pid = lambda root: f"P{root}"
    points = {}
    for root, ns in members.items():
        if all(n in aside_ns for n in ns):
            continue
        ns = [n for n in ns if n not in aside_ns]
        texts = [by[n]["text"].replace("\n", " ").strip() for n in ns]
        if link.get(ns[0], (0, 0, None, 0))[2] or by[ns[0]].get("opener") or by[ns[0]].get("starts_with"):
            texts[0] = strip_opener(texts[0])
        texts[0] = re.sub(r"^\s*CMV\s*:\s*", "", texts[0], flags=re.I)   # Reddit's "Change My View" title tag
        points[pid(root)] = {"ns": ns, "unstated": False, "gist": " ".join(texts)}
    if not cn and implied:
        points["P0"] = {"ns": [], "unstated": True, "gist": implied}
        conclusion = "P0"
    else:
        if cn is None:
            cand = [n for n in to_place(units) if n in own] or sorted(own)
            cn = cand[0]
            notes.append(f"no valid conclusion; unit {cn} used")
        conclusion = pid(find(cn))
    supports, objections, answers, links_out = {}, [], [], {}
    for n, (t, kind, word, said) in link.items():
        if kind == "same" or n in aside_ns or t in aside_ns:
            continue
        a, b = pid(find(n)), pid(find(t))
        if a == b or a not in points or b not in points:
            continue
        if a in links_out and links_out[a]["said"] and not said:
            continue                                     # a box keeps the link its speaker made
        links_out[a] = {"word": word, "said": said, **({"result": True} if n in result_word else {})}
        if kind == "reason":
            supports.setdefault(b, {}).setdefault("main", []).append(a)
        elif kind == "reply":
            answers.append({"point": a, "answers": b})
        elif kind == "objection":
            objections.append({"point": a, "against": b})
    # reasons the speaker introduced with "another", "also", "secondly", or the AI marked as separate, get their own group
    sep = {pid(find(n)) for g in raw.get("separate") or [] if isinstance(g, list) and len(g) > 1 for n in (_num(x) for x in g) if n in by}
    sep |= {pid(find(u["n"])) for u in units if u.get("sibling_of")}
    out_supports = []
    for claim, d in supports.items():
        together = [x for x in d["main"] if x not in sep]
        alone = [[x] for x in d["main"] if x in sep]
        groups = ([together] if together else []) + alone
        out_supports.append({"claim": claim, "groups": groups})
    # whatever does not hang from the conclusion is listed, never dropped
    kids = {}
    for s in out_supports:
        for g in s["groups"]:
            for x in g:
                kids.setdefault(s["claim"], []).append(x)
    for o in objections:
        kids.setdefault(o["against"], []).append(o["point"])
    for a in answers:
        kids.setdefault(a["answers"], []).append(a["point"])
    reach, todo = set(), [conclusion]
    while todo:
        x = todo.pop()
        if x not in reach:
            reach.add(x)
            todo += kids.get(x, [])
    unplaced = [p for p in points if p not in reach]
    if unplaced:
        notes.append("not placed: " + ", ".join(unplaced))
    why = {pid(find(n)): w for n, w in why_unconnected.items() if pid(find(n)) in points}
    st = {"_units": units, "why": why, "points": points, "conclusion": conclusion, "supports": out_supports,
          "objections": [o for o in objections if o["point"] in reach],
          "answers": [a for a in answers if a["point"] in reach],
          "aside": asides, "unplaced": unplaced, "links": links_out}
    return st, notes


def stages12(passage: str, pdir: Path, agents: dict, retries: int = 1) -> tuple[str, list[dict], dict]:
    speaker, units = segment(passage)
    if not units:
        raise ValueError("no sentences found")
    listing = "\n".join(f'{u["n"]}. [{u["by"]}] "{u["text"].replace(chr(10), " ")}"' for u in units)
    fixed = "\n".join(f'{u["n"]} {"is a reason for" if u["link"]["as"] == "reason" else "replies to" if u["link"]["as"] == "reply" else "illustrates"} '
                      f'{u["link"]["to"]} ("{u["link"]["word"]}")' for u in units if u.get("link")) or "(none)"
    raw, problems, tries = _with_retry(agents["place"], pdir, "a2_place", lambda r: check(r, units, speaker), retries,
                                       passage=passage, speaker=speaker, units=listing, fixed=fixed,
                                       to_place=", ".join(map(str, to_place(units))))
    st, notes = build(raw, units, speaker)
    st.pop("_units", None)
    said = sum(1 for u in units if u.get("link"))
    st["meta"] = {"model": agents["place"].model, "attempts": tries, "problems_after_retry": problems,
                  "fixed_by_code": notes, "structure": "speaker", "units": len(units), "links_said": said}
    statements = [{"n": u["n"], "quote": u["text"], "by": u["by"]} for u in units]
    return speaker, statements, st
