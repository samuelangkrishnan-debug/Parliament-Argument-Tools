"""Stages 1-2, speaker version (default): the AI maps the speech, bound by the speaker's own connectives.

The AI splits the passage into units (exact quotes) and links them. Code first finds the speaker's
connecting and signposting language ("because", "since", "so", "therefore", "which means", "but",
"however", "for example" ...; discourse.py) and gives it to the AI as binding. Code then checks the map:
every quote is in the passage, every sentence is used, and every signal appears as a link in the
direction it gives, carrying its word. A map that breaks a signal is sent back once with the mistakes
listed; if it still breaks one, code imposes the speaker's link. Links with no connective are the AI's
reading and are marked as such on the page.
"""
from __future__ import annotations

import re
from pathlib import Path

from critical_question_generator.structuring import _with_retry, name_of, same_name, split_passage

from . import discourse as D
from .core import UNSTATED_MIN, faithful
from .speaker_structure import build

TYPES = {"reason", "reply", "example", "objection"}
OPENS = re.compile(r"^(because|since|as|so|therefore|thus|hence|but|however|yet|for example|for instance|and so|"
                   r"which means|that means|that['’]s why|also|another|first|firstly|second|secondly|finally)\b", re.I)


def locate(quote: str, passage: str):
    """(start, end) of a quote in the passage, ignoring differences in spaces and line breaks; or None."""
    words = re.findall(r"\S+", quote or "")
    if not words:
        return None
    m = re.search(r"\s+".join(re.escape(w) for w in words), passage)
    return (m.start(), m.end()) if m else None


def signals(passage: str) -> list[dict]:
    """The speaker's connectives, as binding links between pieces of the passage (spans)."""
    _, units = D.segment(passage)
    by = {u["n"]: u for u in units}
    out = []
    for u in units:
        l = u.get("link")
        if not l:
            continue
        parent = by[l["to"]]
        kind = {"reason": "reason", "reply": "reply", "same": "example"}[l["as"]]
        out.append({"word": l["word"], "kind": kind, "child": u["span"], "parent": parent["span"],
                    "child_text": u["text"], "parent_text": parent["text"], "result": bool(l.get("result")),
                    "binding": kind in ("reason", "example")})   # a contrast can be a reply or two facts set side by side
    for items in D.enumerations(passage):               # "First ... Second ...": one list, one claim
        out.append({"word": " … ".join(passage[s:s + 12].split()[0].strip(",") for s, _ in items), "kind": "list",
                    "items": [list(x) for x in items], "texts": [passage[s:e] for s, e in items], "binding": True})
    return out


def _signals_text(sigs: list[dict]) -> str:
    if not sigs:
        return "   (none found: the speaker uses no connectives, so every link is your judgement)"
    lines = []
    for i, s in enumerate(sigs, 1):
        if s["kind"] == "list":
            items = "; ".join(f'"{" ".join(x.split())[:60]}"' for x in s["texts"])
            lines.append(f'   {i}. "{s["word"]}": {items} are items of one list the speaker announces: they hang from '
                         "the same claim (usually the one that announces the list)")
            continue
        a = " ".join(s["child_text"].split())[:90]
        b = " ".join(s["parent_text"].split())[:90]
        what = {"reason": f'"{a}" is a reason for "{b}"',
                "reply": f'"{a}" is set against "{b}" (not binding: decide whether it replies to an objection, or sets '
                         "two of the speaker's own points side by side as reasons for something else)",
                "example": f'"{a}" is an example of "{b}"'}[s["kind"]]
        lines.append(f'   {i}. "{s["word"]}": {what}')
    return "\n".join(lines)


def _overlap(a, b) -> int:
    return max(0, min(a[1], b[1]) - max(a[0], b[0]))


def _unit_at(span, units):
    best = max(units, key=lambda u: _overlap(u["span"], span), default=None)
    return best if best and _overlap(best["span"], span) > 0 else None


def parse(raw: dict, passage: str, speaker: str):
    """Units with spans, links and the rest, from the AI's answer. Returns (units, problems)."""
    problems, units, ids = [], [], set()
    names = {name_of(p) for p in split_passage(passage) if p} | {speaker}
    for u in raw.get("units") or [] if isinstance(raw, dict) else []:
        uid, quote = str((u or {}).get("id") or "").strip(), (u or {}).get("quote") or ""
        if not uid or uid in ids:
            problems.append(f"unit id {uid!r} is missing or used twice")
            continue
        span = locate(quote, passage)
        if not span:
            problems.append(f"{uid}: the quote is not in the passage word for word: \"{quote[:70]}\"")
            continue
        by = str(u.get("by") or speaker).strip()
        if not any(same_name(by, n) for n in names if n):
            by = speaker
        ids.add(uid)
        units.append({"id": uid, "text": passage[span[0]:span[1]], "span": list(span), "by": by})
    return units, problems


def check(raw: dict, passage: str, speaker: str, sigs: list[dict]) -> list[str]:
    if not isinstance(raw, dict):
        return ["the answer is not a JSON object"]
    units, problems = parse(raw, passage, speaker)
    by = {u["id"]: u for u in units}
    asides = [locate((a or {}).get("quote") or "", passage) for a in raw.get("aside") or []]
    covered = [u["span"] for u in units] + [a for a in asides if a]
    own, reply = split_passage(passage)
    for part in [own] + ([reply] if reply else []):
        base = passage.find(part)
        body = part.find(":") + 1 if name_of(part) else 0
        for s in D._sentences(part[body:], base + body):
            got = sum(_overlap(s, c) for c in covered)
            if got < 0.5 * (s[1] - s[0]):
                problems.append(f"this sentence is in no unit or aside: \"{' '.join(passage[s[0]:s[1]].split())[:80]}\"")
    c = raw.get("conclusion")
    if isinstance(c, dict):
        text = (c.get("implied") or "").strip()
        if not text or faithful(text, own)[0] < UNSTATED_MIN:
            problems.append("an implied conclusion must be one sentence in the speaker's own words")
    elif c not in by or not same_name(by[c]["by"], speaker):
        problems.append(f"the conclusion {c!r} is not one of {speaker}'s units")
    out, boxed = {}, {x for g in raw.get("same_box") or [] if isinstance(g, list) for x in g[1:]}
    unconnected = {str((x or {}).get("unit") if isinstance(x, dict) else x) for x in raw.get("unconnected") or []}
    for l in raw.get("links") or []:
        a, b, t = (l or {}).get("from"), (l or {}).get("to"), (l or {}).get("type")
        if a not in by or b not in by or a == b:
            problems.append(f"link {a!r} -> {b!r}: both ends must be different units")
            continue
        if t not in TYPES:
            problems.append(f"link {a} -> {b}: type must be reason, reply, example or objection")
            continue
        if a in out:
            problems.append(f"{a} has two links going out; give each unit one")
            continue
        w = (l.get("word") or "").strip()
        if w and w.lower() not in (by[a]["text"] + " " + by[b]["text"] + " " + passage[max(0, by[a]["span"][0] - 30):by[a]["span"][0]]).lower():
            problems.append(f"link {a} -> {b}: the speaker did not say \"{w}\" there; use their word or null")
        out[a] = (b, t)
    for u in units:
        if u["id"] not in out and u["id"] != c and u["id"] not in boxed and u["id"] not in unconnected:
            problems.append(f"{u['id']} has no link; link it, box it with the unit it restates, make it an aside, "
                            "or list it as unconnected")
    for a in out:                                        # no loops
        seen, cur = {a}, out[a][0]
        while cur in out:
            if cur in seen:
                problems.append(f"{a} ends up supporting itself (a loop)")
                break
            seen.add(cur)
            cur = out[cur][0]
    for i, s in enumerate(sigs, 1):                      # the speaker's connectives are binding
        if s["kind"] == "list":
            us = [_unit_at(x, units) for x in s["items"]]
            targets = {out.get(u["id"], (None,))[0] for u in us if u and u["id"] not in unconnected}
            if len(targets) > 1:
                problems.append(f'signal {i} ("{s["word"]}"): the items of this list should hang from the same claim; '
                                f'they now hang from {", ".join(sorted(str(x) for x in targets))}')
            continue
        uc, up = _unit_at(s["child"], units), _unit_at(s["parent"], units)
        if not uc or not up or not s["binding"]:
            continue
        if uc is up:
            problems.append(f'signal {i} ("{s["word"]}"): split "{" ".join(uc["text"].split())[:70]}" at "{s["word"]}" '
                            "into two units and link them")
        elif s["kind"] == "example":
            if not (out.get(uc["id"], (None,))[0] == up["id"] or any(uc["id"] in g and up["id"] in g for g in raw.get("same_box") or [])):
                problems.append(f'signal {i} ("{s["word"]}"): {uc["id"]} is an example of {up["id"]}; link it there')
        elif out.get(uc["id"]) != (up["id"], s["kind"]):
            problems.append(f'signal {i} ("{s["word"]}"): link {uc["id"]} to {up["id"]} as a {s["kind"]}, as the speaker does')
    return problems


def assemble(raw: dict, passage: str, speaker: str, sigs: list[dict]) -> tuple[dict, list[str]]:
    """After the retry: keep what is valid, impose the speaker's connectives, and build the tree."""
    raw = raw if isinstance(raw, dict) else {}
    units, _ = parse(raw, passage, speaker)
    notes = []
    for a in raw.get("aside") or []:                     # asides become units placed as asides
        span = locate((a or {}).get("quote") or "", passage)
        if span and not any(_overlap(span, u["span"]) for u in units):
            units.append({"id": f"A{len(units)}", "text": passage[span[0]:span[1]], "span": list(span), "by": speaker,
                          "aside": str(a.get("why") or "").strip()})
    units.sort(key=lambda u: u["span"][0])
    for n, u in enumerate(units, 1):
        u["n"] = n
    by = {u["id"]: u for u in units}
    links = {}
    for l in raw.get("links") or []:
        a, b, t = (l or {}).get("from"), (l or {}).get("to"), (l or {}).get("type")
        if a in by and b in by and a != b and t in TYPES and a not in links:
            w = (l.get("word") or "").strip() or None
            if w and w.lower() not in (by[a]["text"] + " " + by[b]["text"] + " " + passage[max(0, by[a]["span"][0] - 30):by[a]["span"][0]]).lower():
                w = None
            links[a] = (b, t, w)
    unconnected = {}
    for x in raw.get("unconnected") or []:
        uid = (x or {}).get("unit") if isinstance(x, dict) else x
        if uid in by and uid != raw.get("conclusion"):
            unconnected[uid] = str((x.get("why") if isinstance(x, dict) else "") or "").strip()
            links.pop(uid, None)
    for s in sigs:                                       # the speaker's links win
        if s["kind"] == "list":
            us = [u for u in (_unit_at(x, units) for x in s["items"]) if u and u["id"] not in unconnected]
            ts = [links[u["id"]] for u in us if u["id"] in links]
            if ts and len({t[0] for t in ts}) > 1:
                items = {u["id"] for u in us}
                cands = sorted({t[0] for t in ts}, key=lambda x: (x in items, -sum(1 for t in ts if t[0] == x),
                                                                   by[x]["span"][0]))   # not an item; most votes; earliest
                common = cands[0]
                for u in us:
                    if links.get(u["id"], (None,))[0] != common and u["id"] != common:
                        links[u["id"]] = (common, "reason", None)
                notes.append(f'items of the list "{s["word"]}" put under the same claim')
            continue
        uc, up = _unit_at(s["child"], units), _unit_at(s["parent"], units)
        if not uc or not up or not s["binding"] or uc["id"] in unconnected:
            continue
        if uc is up:
            notes.append(f'"{s["word"]}" kept inside one box: {" ".join(uc["text"].split())[:50]}')
            continue
        want = (up["id"], "reason" if s["kind"] == "example" else s["kind"], s["word"])
        have = links.get(uc["id"])
        if not have or have[0] != want[0] or have[1] not in (want[1], "example"):
            if uc["id"] in links:
                notes.append(f'{uc["id"]}: the AI linked it elsewhere; the speaker\'s "{s["word"]}" link imposed')
            links[uc["id"]] = want
        else:
            links[uc["id"]] = (have[0], have[1], have[2] or s["word"])
        if s["result"]:
            uc["result"] = True
    # cut loops the imposed links made, dropping the AI's links first
    for a in list(links):
        seen, cur = [a], links.get(a, (None,))[0]
        while cur in links:
            if cur in seen:
                guess = next((x for x in seen if not links[x][2]), seen[-1])
                links.pop(guess, None)
                notes.append(f"{guess}: link removed, it made a loop")
                break
            seen.append(cur)
            cur = links[cur][0]
    for u in units:
        if u["id"] in links:
            b, t, w = links[u["id"]]
            kind = {"reason": "reason", "example": "reason", "reply": "reply", "objection": "objection"}[t]
            u["link"] = {"to": by[b]["n"], "as": kind, "word": w, "said": bool(w), **({"result": True} if u.get("result") else {})}
        if OPENS.match(u["text"]):
            u["opener"] = True
    c = raw.get("conclusion")
    place = {"conclusion": by[c]["n"] if isinstance(c, str) and c in by else c if isinstance(c, dict) else None, "place": []}
    for g in raw.get("same_box") or []:
        g = [x for x in g if x in by] if isinstance(g, list) else []
        for x in g[1:]:
            if x not in links:
                place["place"].append({"n": by[x]["n"], "same_as": by[g[0]]["n"]})
    for u in units:
        if u.get("aside"):
            place["place"].append({"n": u["n"], "aside": u["aside"]})
        if u["id"] in unconnected:
            place["place"].append({"n": u["n"], "unconnected": unconnected[u["id"]] or "the AI found no link to the argument"})
    place["separate"] = [[by[x]["n"] for x in g if x in by] for g in raw.get("separate") or [] if isinstance(g, list)]
    st, more = build(place, units, speaker)
    return st, notes + more


def stages12(passage: str, pdir: Path, agents: dict, retries: int = 1):
    speaker = name_of(split_passage(passage)[0])
    sigs = signals(passage)
    raw, problems, tries = _with_retry(agents["map"], pdir, "a2_map", lambda r: check(r, passage, speaker, sigs), retries,
                                       passage=passage, speaker=speaker, signals=_signals_text(sigs))
    st, notes = assemble(raw, passage, speaker, sigs)
    units = st.pop("_units")
    st["meta"] = {"model": agents["map"].model, "attempts": tries, "problems_after_retry": problems,
                  "fixed_by_code": notes, "structure": "speaker", "signals": len(sigs),
                  "links_by_speaker": sum(1 for u in units if (u.get("link") or {}).get("said"))}
    statements = [{"n": u["n"], "quote": u["text"], "by": u["by"]} for u in units]
    return speaker, statements, st
