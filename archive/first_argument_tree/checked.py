"""Stages 1-2, checked version: the AI builds the tree, but only by choosing, and three times.

Code finds the CANDIDATES and nothing else: the sentences (punctuation), the places a sentence could be
cut at a connective ("because", "since", "so", "therefore", "which means" ...), the connectives that open
a sentence ("So ...", "But ...", "For example ..."), and the lists the speaker numbers ("First ...
Second ..."). It decides none of them. The AI decides every one, and every decision is a closed choice:

  DEGREE OF FREEDOM            WHAT THE AI MAY DO                                 HOW IT IS HELD
  the words in a box           none: a box is the speaker's sentence or a piece   built by code from the
                               of it                                              cut positions
  where a box is cut           only at a candidate: "link" (cut, and link as the  closed choice per candidate
                               connective says) or "one point" (no cut)
  what a connective means      link it the way the word points (because: what     code draws the link; the AI
                               follows is a reason; so: what came before is), or  cannot reverse it
                               say it is not a link here (an explanation, part
                               of a question, "So I'd like to begin")
  a numbered list              items hang from the sentence announcing them, or   all items must share one
                               the AI places them, all under the same box         parent (checked)
  where every other box hangs  a parent among the speaker's own boxes, and a      closed lists; one parent;
                               relation: reason, example, objection, reply,       no loops (checked)
                               restates, aside; plus a second choice
  the conclusion               one of the speaker's own boxes                     checked
  leaving something out        only "aside", with a reason, and never a box that  checked; shown at the side
                               something else hangs from
  headings over several boxes  only when no box of the speaker sums them up: at   checked; tagged AI inferred;
                               most 15 words, in their words, hedges kept         needs two readings + check

Then, to catch what the rules cannot:
  - THREE READINGS, SHUFFLED: boxes and candidates are listed in a different order under different labels
    each time (asking the same thing three times repeats the same position bias). Each decision is put to
    a vote: 3 of 3 is used; 2 of 3 is used with the other reading shown; a box the readings place three
    different ways goes to the side as "unclear".
  - CODE FLAGS: a link that leaves the section of the speech the speaker said it in, an objection the
    speaker gave no sign of, a link between boxes far apart that share no key words.
  - A SECOND CHECK: a different model answers yes, no or unsure for each link the AI drew and each
    heading. A link only two readings agreed on, which the check rejects, goes to the side.
"""
from __future__ import annotations

import random
import re
from collections import Counter
from pathlib import Path

from critical_question_generator.structuring import same_name

from . import discourse as D
from .core import JOINERS, faithful, fidelity, stems
from .speaker_structure import build

RELATIONS = ("reason", "example", "objection", "reply", "restates", "aside")
RUNS = 3
HEADING_WORDS = 15
NEAR = 5                                                 # boxes apart before a link with no shared words is flagged
PREVIEW = re.compile(r"\b(two|three|four|five|six|several|a few|a number of|\d+)\s+(?:\w+\s+)?(reasons|things|points|ways|"
                     r"grounds|respects|problems|questions|arguments|issues|parts|steps|requirements|elements|conditions)\b", re.I)
COUNT = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6}
ORDINAL = re.compile(r"\b(first(?:ly)?|second(?:ly)?|third(?:ly)?|fourth(?:ly)?|finally|lastly)\b", re.I)
SIGNPOST = re.compile(r"\b(i'?d like to (?:begin|start|turn|return|go back)|let me (?:begin|start|turn|return|go back)|"
                      r"turning (?:now )?to|i'?ll (?:begin|start|turn) (?:with|to)|i want to (?:begin|start|turn))\b", re.I)
CUE = re.compile(r"\b(but|however|although|though|yet|critics?|opponents?|the other side|my (?:friend|opponent)s?|some (?:people )?"
                 r"(?:say|argue|claim|think)|they (?:say|argue|claim|think)|you might say|it is said|respondents?|petitioners?|"
                 r"position|their brief|disagree|wrong)\b", re.I)
ALPHABET = "BDFGHJKMNQRSTVWXZ"                         # no C or L: those label the decisions and the check
KIND_REL = {"reason": "reason", "reply": "reply", "objection": "objection", "same": "example"}


# ------------------------------------------------------------------ code: the candidates (it decides none)

def speaker_lists(passage: str, units: list[dict]) -> list[dict]:
    """The lists the speaker numbers: items (piece numbers), the piece announcing them, and the count said."""
    by = {u["n"]: u for u in units}
    out = []
    for items in D.enumerations(passage):
        ns = []
        for s, _ in items:
            u = next((u for u in units if u["span"][0] <= s < u["span"][1]), None)
            if u and u["n"] not in ns:
                ns.append(u["n"])
        if len(ns) < 2:
            continue
        prev = by.get(ns[0] - 1)
        m = PREVIEW.search(prev["text"]) if prev and same_name(prev["by"], by[ns[0]]["by"]) else None
        words = []
        for n in ns:
            w = ORDINAL.search(by[n]["text"])
            words.append(w.group(1).lower() if w else None)
        out.append({"items": ns, "preview": prev["n"] if m else None, "words": words,
                    "announced": COUNT.get(m.group(1).lower()) if m else None})
    return out


def sections(units: list[dict], lists: list[dict]) -> dict[int, tuple[int, int, str]]:
    """piece n -> (list index, item n, "under" | "after"): the item of the speaker's list it was said under.
    Between two items it is "under" the first; after the last item nothing marks where that point ends,
    so it is only "after" it. A signpost ("I'd like to begin with ...") ends a section."""
    by = {u["n"]: u for u in units}
    last = max(u["n"] for u in units if same_name(u["by"], units[0]["by"]))
    starts = sorted((L["preview"] or L["items"][0]) for L in lists)
    out = {}
    for li, L in enumerate(lists):
        items = L["items"]
        for j, it in enumerate(items):
            if j + 1 < len(items):
                end, kind = items[j + 1] - 1, "under"
            else:
                end, kind = min([s - 1 for s in starts if s > it] + [last]), "after"
            for n in range(it + 1, end + 1):
                if SIGNPOST.search(by[n]["text"]):
                    break
                if n not in out:
                    out[n] = (li, it, kind)
    return out


def layout(passage: str):
    """Pieces (the finest cut: every candidate cut made), the connective candidates, the lists.
    Each candidate: {kind: inside|between, a, b (pieces, a before b), word, link: (child, parent, as, result) or None}.
    An inside candidate not taken joins a and b into one box; a between candidate not taken is no link."""
    speaker, units = D.segment(passage)
    by = {u["n"]: u for u in units}
    cands = []
    for u in units:
        sw = u.get("starts_with")
        if not sw or sw[1] == "list":                     # ": First, ..." always starts a new piece
            continue
        a, l_u, l_a = by[u["n"] - 1], u.get("link") or {}, by[u["n"] - 1].get("link") or {}
        link = None
        if l_u.get("to") == a["n"]:
            link = (u["n"], a["n"], l_u["as"], bool(l_u.get("result")))
        elif l_a.get("to") == u["n"]:
            link = (a["n"], u["n"], l_a["as"], bool(l_a.get("result")))
        cands.append({"kind": "inside", "a": a["n"], "b": u["n"], "word": sw[0], "link": link})
    for u in units:
        l = u.get("link")
        if l and by[l["to"]]["sentence"] != u["sentence"]:
            a, b = sorted((u["n"], l["to"]))
            cands.append({"kind": "between", "a": a, "b": b, "word": l["word"], "link": (u["n"], l["to"], l["as"], bool(l.get("result")))})
    for u in units:
        u.pop("link", None)
    return speaker, units, cands, speaker_lists(passage, units)


def apply(dec: dict, units, cands, lists):
    """The tree's fixed part under a set of decisions. Returns (links {child: (parent, as, word, result)}, joins [(b, a)])."""
    links, joins = {}, []
    for i, c in enumerate(cands):
        on = dec.get(("c", i), True)
        if c["kind"] == "inside" and not on:
            joins.append((c["b"], c["a"]))
        elif on and c["link"]:
            ch, par, as_, res = c["link"]
            links.setdefault(ch, (par, as_, c["word"], res))
    for j, L in enumerate(lists):
        if dec.get(("l", j), True) and L["preview"]:
            for n, w in zip(L["items"], L["words"]):
                links.setdefault(n, (L["preview"], "reason", w or "first", False))
    return links, joins


def boxes(units, links, joins):
    """rep (smallest piece n) of each piece's box, and each box's link out: {rep: (parent rep, as, word, result)}."""
    up = {u["n"]: u["n"] for u in units}
    def f(x):
        while up[x] != x:
            x = up[x]
        return x
    for b, a in joins + [(ch, l[0]) for ch, l in links.items() if l[1] == "same"]:
        ra, rb = f(a), f(b)
        if ra != rb:
            up[max(ra, rb)] = min(ra, rb)
    rep = {u["n"]: f(u["n"]) for u in units}
    out = {}
    for ch, (par, as_, w, res) in sorted(links.items()):
        if as_ != "same" and rep[ch] != rep[par] and rep[ch] not in out:
            out[rep[ch]] = (rep[par], as_, w, res)
    # a loop among the fixed links (two connectives pointing at each other): drop the later one
    for r in sorted(out):
        seen, cur = {r}, out[r][0]
        while cur in out:
            if cur in seen:
                del out[r]
                break
            seen.add(cur)
            cur = out[cur][0]
    return rep, out


# ------------------------------------------------------------------ one reading

def labels(units: list[dict], seed: str) -> dict[int, str]:
    rng = random.Random(seed)
    pool = [a + str(d) for a in ALPHABET for d in range(2, 10)]
    rng.shuffle(pool)
    return {u["n"]: pool[i] for i, u in enumerate(units)}


def describe(c: dict, lab: dict) -> str:
    A, B, w = lab[c["a"]], lab[c["b"]], c["word"]
    if c["kind"] == "inside":
        if not c["link"]:
            return f'{A} | {B}, cut at “{w}”: if it links, they are two separate boxes; if not, one box.'
        ch, par = c["link"][0], c["link"][1]
        return (f'{A} | {B}, cut at “{w}”: if it links, {lab[ch]} is a reason for {lab[par]}; if not, “{w}” is inside '
                f'one point (an explanation, or part of a question) and {A} {B} are one box.')
    ch, par, as_, _ = c["link"]
    if as_ == "reply":
        return (f'“{w}” opens {lab[ch]}: link only if {lab[par]} is a view the speaker rejects (an objection) and {lab[ch]} '
                f'answers it; if the speaker sets two of their own points side by side, answer "no link" and place both.')
    if as_ == "same":
        return f'“{w}” opens {lab[ch]}: if it links, {lab[ch]} is an example of {lab[par]} and shares its box; if not, no link here.'
    return f'“{w}” opens {lab[max(ch, par)]}: if it links, {lab[ch]} is a reason for {lab[par]}; if not, no link here.'


def prompt_vars(units, speaker, cands, lists, secs, k: int, seed: str):
    """The listing for reading k, shuffled under fresh labels. Returns (vars, piece label -> n, decision label -> key)."""
    lab = labels(units, f"{seed}-{k}")
    rng = random.Random(f"{seed}-{k}-order")
    order = list(units)
    rng.shuffle(order)
    lines = []
    for u in order:
        where = ""
        if u["n"] in secs:
            _, it, kind = secs[u["n"]]
            where = (f"  (said under the speaker's point {lab[it]})" if kind == "under"
                     else f"  (said after the speaker's last point {lab[it]})")
        lines.append(f'{lab[u["n"]]}. [{u["by"]}] "{" ".join(u["text"].split())}"{where}')
    keys = [("c", i) for i in range(len(cands))] + [("l", j) for j in range(len(lists))]
    rng.shuffle(keys)
    dlab, dl = {}, []
    for i, key in enumerate(keys, 1):
        name = f"C{i}"
        dlab[name] = key
        if key[0] == "c":
            dl.append(f"{name}. {describe(cands[key[1]], lab)}")
        else:
            L = lists[key[1]]
            items = ", ".join(lab[n] for n in L["items"])
            dl.append(f"{name}. The speaker numbers {items}" + (f": if it links, they are separate reasons for {lab[L['preview']]}, "
                      f"which announces them; if not, place them yourself, all under the same box." if L["preview"]
                      else ": place them, all under the same box (answer \"no link\")."))
    return ({"speaker": speaker, "units": "\n".join(lines), "decisions": "\n".join(dl) or "(none)"},
            {v: n for n, v in lab.items()}, dlab)


def _pick(x, back):
    if not isinstance(x, dict):
        return None
    rel = str(x.get("relation") or "").strip().lower()
    par = back.get(str(x.get("parent") or "").strip().upper())
    return (par, rel) if rel in RELATIONS else None


def read_one(raw, units, speaker, cands, lists, back, dlab):
    """One reading: its decisions, the boxes they make, where it put the rest. Returns (reading, problems)."""
    raw = raw if isinstance(raw, dict) else {}
    by = {u["n"]: u for u in units}
    own = {n for n, u in by.items() if same_name(u["by"], speaker)}
    fwd = {n: l for l, n in back.items()}
    problems, dec = [], {}
    for x in raw.get("connectives") or []:
        name = str((x or {}).get("id") or "").strip().upper() if isinstance(x, dict) else ""
        d = str((x or {}).get("decision") or "").strip().lower() if isinstance(x, dict) else ""
        if name not in dlab:
            problems.append(f"{name!r} is not a decision label")
        elif d not in ("link", "no link", "one point"):
            problems.append(f'{name}: answer "link" or "no link"')
        else:
            dec[dlab[name]] = d == "link"
    left = [name for name, key in dlab.items() if key not in dec]
    if left:
        problems.append("decide these: " + ", ".join(left))
    links, joins = apply(dec, units, cands, lists)
    rep, out = boxes(units, links, joins)
    L = lambda r: fwd[r]
    c = back.get(str(raw.get("conclusion") or "").strip().upper())
    if c not in own:
        problems.append(f"the conclusion {raw.get('conclusion')!r} is not one of {speaker}'s boxes")
    crep = rep.get(c)
    if crep in out:
        problems.append(f"the conclusion {L(crep)} already hangs from another box by its connective; choose the box at the top")
    place = {}
    for x in raw.get("units") or []:
        if not isinstance(x, dict):
            continue
        name = str(x.get("id") or "").strip().upper()
        n = back.get(name)
        if n is None:
            problems.append(f"{name!r} is not a box label")
            continue
        r = rep[n]
        if r in out:                                       # already hangs by a connective it linked: the link stands
            continue
        if r == crep:
            continue
        if r in place:
            problems.append(f"{name} is placed twice (it shares a box with {L(r)}); place each box once")
            continue
        first = _pick(x, back)
        if not first:
            problems.append(f"{name}: relation must be one of {', '.join(RELATIONS)}")
            continue
        par, rel = first
        if rel != "aside" and (par is None or rep[par] == r):
            problems.append(f"{name}: parent must be another box's label")
            continue
        if rel == "reason" and r in own and par not in own:
            problems.append(f"{name} is {speaker}'s; it cannot be a reason for another speaker's box")
            continue
        second = _pick(x.get("second"), back)
        if second and (second[1] != "aside" and (second[0] is None or rep[second[0]] == r)):
            second = None
        place[r] = (None if rel == "aside" else rep[par], rel, (rep[second[0]] if second and second[0] else None, second[1]) if second else None,
                    str(x.get("why") or "").strip())
    reps = sorted(set(rep.values()))
    missing = [L(r) for r in reps if r not in out and r != crep and r not in place]
    if missing:
        problems.append("these boxes are not placed: " + ", ".join(missing))
    edges = {r: o[0] for r, o in out.items()} | {r: p[0] for r, p in place.items() if p[0] is not None}
    for r in edges:
        seen, cur = {r}, edges.get(r)
        while cur is not None:
            if cur in seen:
                problems.append(f"{L(r)} ends up supporting itself (a loop)")
                break
            seen.add(cur)
            cur = edges.get(cur)
    for r, p in place.items():
        if p[1] == "aside":
            kids = [L(x) for x, t in edges.items() if t == r]
            if kids:
                problems.append(f"{L(r)} is set aside, but {', '.join(kids)} hang from it; place it in the argument, or "
                                "place them elsewhere")
    for j, Lst in enumerate(lists):
        if not dec.get(("l", j), True) or not Lst["preview"]:
            pars = {edges.get(rep[n]) for n in Lst["items"]}
            if len(pars) > 1:
                problems.append("the speaker's numbered items " + ", ".join(fwd[n] for n in Lst["items"]) +
                                " must all hang from the same box")
    heads = []
    for h in raw.get("headings") or []:
        if not isinstance(h, dict):
            continue
        text = " ".join(str(h.get("heading") or "").split())
        over = sorted({rep[back[x]] for x in (str(y).strip().upper() for y in h.get("over") or []) if x in back})
        if not text or len(over) < 2:
            problems.append("a heading needs its words and at least two boxes under it")
            continue
        parents = {edges.get(r) for r in over}
        quotes = [box_text(units, rep, r) for r in over]
        if len(parents) != 1 or None in parents:
            problems.append(f'heading "{text[:40]}": the boxes under it must all hang from the same box')
        elif len(text.split()) > HEADING_WORDS or JOINERS.search(text):
            problems.append(f'heading "{text[:40]}": one plain claim of at most {HEADING_WORDS} words, no "because" or "so"')
        elif faithful(text, " ".join(quotes))[0] < 0.5 or fidelity(text, quotes):
            problems.append(f'heading "{text[:40]}": keep to the words of the boxes under it, claiming no more than they do')
        else:
            heads.append({"text": text, "over": over, "parent": parents.pop()})
    return {"dec": dec, "conclusion": c, "rep": rep, "out": out, "place": place, "heads": heads}, problems


def box_text(units, rep, r) -> str:
    return " ".join(" ".join(u["text"].split()) for u in units if rep[u["n"]] == r)


# ------------------------------------------------------------------ the vote, and code decides the tree

def vote(readings, units, cands, lists) -> dict:
    keys = [("c", i) for i in range(len(cands))] + [("l", j) for j in range(len(lists))]
    dec, dvotes = {}, {}
    for key in keys:
        got = [r["dec"][key] for r in readings if key in r["dec"]]
        yes = sum(got)
        dec[key] = yes * 2 >= len(got) if got else True     # a tie keeps the speaker's word as a link
        dvotes[key] = (yes if dec[key] else len(got) - yes, len(got))
    links, joins = apply(dec, units, cands, lists)
    rep, out = boxes(units, links, joins)
    cs = Counter(rep[r["conclusion"]] for r in readings if r["conclusion"] is not None)
    conclusion = sorted(cs, key=lambda x: (-cs[x], x))[0] if cs else None
    chosen = {}
    for b in sorted(set(rep.values())):
        if b in out or b == conclusion:
            continue
        members = [u["n"] for u in units if rep[u["n"]] == b]
        picks = []
        for r in readings:
            if r["conclusion"] in members:
                continue
            vote_ = None
            for x in sorted({r["rep"][n] for n in members}):
                if x in r["out"]:
                    t = rep[r["out"][x][0]]
                    vote_ = (t, KIND_REL.get(r["out"][x][1], "reason"), None, "")
                    break
                if x in r["place"]:
                    p = r["place"][x]
                    sec = (rep[p[2][0]] if p[2] and p[2][0] else None, p[2][1]) if p[2] else None
                    vote_ = (rep[p[0]] if p[0] is not None else None, p[1], sec, p[3])
                    break
            if vote_ and vote_[0] != b:
                picks.append(vote_)
        tops = Counter(p[0] for p in picks)
        best, k = tops.most_common(1)[0] if tops else (None, 0)
        rels = Counter(p[1] for p in picks if p[0] == best)
        alts = Counter()
        for p in picks:
            if p[0] != best:
                alts[(p[0], p[1])] += 2
            if p[2] and p[2][0] != best:
                alts[p[2]] += 1
        chosen[b] = {"parent": best, "relation": rels.most_common(1)[0][0] if rels else None, "agree": k, "of": len(readings),
                     "picks": picks, "alts": [a for a, _ in alts.most_common()],
                     "why": next((p[3] for p in picks if p[0] == best and p[3]), "")}
    return {"dec": dec, "dvotes": dvotes, "links": links, "joins": joins, "rep": rep, "out": out,
            "conclusion": conclusion, "conclusion_votes": dict(cs), "chosen": chosen}


def short(text: str, n: int = 9) -> str:
    w = " ".join(text.split()).split()
    return " ".join(w[:n]) + ("…" if len(w) > n else "")


def decide(v, units, speaker, cands, lists, secs):
    """Code decides the tree from the vote and sets every link on the pieces. Returns (place for build, how)."""
    by = {u["n"]: u for u in units}
    rep, out, chosen = v["rep"], v["out"], v["chosen"]
    q = lambda r: f'“{short(box_text(units, rep, r))}”'
    how, side = {}, {}
    for u in units:                                       # the connectives the readings took as links
        u.pop("link", None)
    for ch, (par, as_, w, res) in v["links"].items():
        if as_ == "same":
            by[ch]["link"] = {"to": par, "as": "same", "word": w, "said": True}
    for b, a in v["joins"]:
        by[b]["link"] = {"to": a, "as": "same", "word": None, "said": False}
    def carrier(r):                                       # a piece of box r free to carry the box's link out
        return next(u["n"] for u in units if rep[u["n"]] == r and not u.get("link"))
    for r, (t, as_, w, res) in out.items():
        by[carrier(r)]["link"] = {"to": t, "as": as_, "word": w, "said": True, **({"result": True} if res else {})}
    for i, c in enumerate(cands):                         # a connective the readings split on is shown as such
        k, of = v["dvotes"][("c", i)]
        if k < of and c["link"] and v["dec"][("c", i)]:
            r = rep[c["link"][0]]
            if r in out:
                how[r] = {"agree": k, "of": of, "relation": "connective", "word": c["word"],
                          "others": [f"read “{c['word']}” as no link here"] * (of - k), "flags": []}
    def objection_like(r):
        t = box_text(units, rep, r)
        return bool(D.ATTRIBUTED.match(t)) or not same_name(by[r]["by"], speaker) or chosen.get(r, {}).get("relation") == "objection"
    for i, c in enumerate(cands):                         # a speaker's "but" shown as a reply must answer an objection
        if not (c["link"] and v["dec"][("c", i)] and c["link"][2] == "reply"):
            continue
        r = rep[c["link"][0]]
        if r in out and out[r][1] == "reply" and not objection_like(out[r][0]):
            k, of = v["dvotes"][("c", i)]
            h = how.setdefault(r, {"agree": k, "of": of, "relation": "connective", "word": c["word"], "others": [], "flags": []})
            h["flags"].append("Shown as a reply, but what it answers is not an objection: the speaker may be setting two of "
                              "their own points side by side.")
    edges = {r: o[0] for r, o in out.items()}
    kids = Counter()
    for r, o in out.items():
        kids[o[0]] += 1
    for b, c in chosen.items():
        if c["parent"] is not None and c["agree"] >= 2:
            kids[c["parent"]] += 1
    for b, c in chosen.items():                           # what the readings set aside, or disagree on
        if c["agree"] < 2:
            where = "; ".join("set it aside" if p[0] is None else f"put it under {q(p[0])}" for p in c["picks"]) or "none placed it"
            side[b] = ("unconnected", f"Unclear: the {c['of']} AI readings disagree ({where}).")
        elif c["parent"] is None and not kids[b]:
            side[b] = ("aside", c["why"] or f"{c['agree']} of {c['of']} AI readings set it aside.")
        elif c["parent"] is None:                         # set aside, yet other boxes hang from it: keep it in
            c.update(parent=v["conclusion"], relation="reason", aside_kept=True)

    def loops(b, par):
        seen, cur = {b}, par
        while cur is not None:
            if cur in seen:
                return True
            seen.add(cur)
            cur = edges.get(cur)
        return False
    for b in sorted((b for b in chosen if b not in side), key=lambda b: (-chosen[b]["agree"], b)):
        c = chosen[b]
        tries = [(c["parent"], c["relation"], True)] + [(p, r, False) for p, r in c["alts"] if p is not None]
        for par, rel, main in tries:
            if par is None or par in side or par == b or loops(b, par) or rel == "aside":
                continue
            if rel == "reason" and same_name(by[b]["by"], speaker) and not same_name(by[par]["by"], speaker):
                continue
            kind = {"reason": "reason", "example": "reason", "objection": "objection", "reply": "reply", "restates": "same"}[rel]
            piece = carrier(b)
            by[piece]["link"] = {"to": par, "as": kind, "word": None, "said": False}
            edges[b] = par
            agree = c["agree"] if main else sum(1 for p in c["picks"] if p[0] == par)
            flags = []
            if c.get("aside_kept"):
                flags.append("The readings set this aside, but other points hang from it, so it is kept under the conclusion.")
            elif not main:
                flags.append(f"The readings' first choice, under {q(c['parent'])}, would have made a loop; this is their next choice.")
            if rel == "objection" and not (CUE.search(box_text(units, rep, b)) or not same_name(by[b]["by"], speaker)):
                flags.append("Read as an objection, but the speaker gives no sign of one (no “but”, no “they say”).")
            if b in secs and secs[b][2] == "under":
                li, it, _ = secs[b]
                inside = {rep[m] for m, s in secs.items() if s[:2] == (li, it)} | {rep[it]}
                if par not in inside:
                    flags.append(f"Said during the speaker's point {q(rep[it])}, but linked outside it.")
            if par != v["conclusion"] and abs(b - par) > NEAR and not (stems(box_text(units, rep, b)) & stems(box_text(units, rep, par))):
                flags.append("Far from the box it hangs from in the speech, and they share no key words.")
            others = ["set it aside" if p[0] is None else f"put it under {q(p[0])}" for p in c["picks"] if p[0] != par]
            how[b] = {"agree": agree, "of": c["of"], "relation": rel, "others": others, "flags": flags,
                      "child": b, "parent": par, "piece": piece}
            break
        else:
            side[b] = ("unconnected", "Unclear: every place the AI readings gave it would have made a loop.")
    place = {"conclusion": v["conclusion"], "place": [{"n": b, k: why} for b, (k, why) in side.items()],
             "separate": [L["items"] for L in lists]}
    return place, how


# ------------------------------------------------------------------ the second check

QUESTION = {"reason": "Is B offered as a reason for A?", "example": "Is B given as an example of A?",
            "objection": "Does B argue against A?", "reply": "Does B answer A?", "restates": "Does B say the same as A?",
            "heading": "Taken together, do the points in B say A, without A adding anything they do not say?"}


def check_pairs(units, rep, how, heads) -> list[dict]:
    pairs = [{"kind": h["relation"], "child": b, "a": box_text(units, rep, h["parent"]), "b": box_text(units, rep, b)}
             for b, h in how.items() if h["relation"] in QUESTION and "parent" in h]
    for i, h in enumerate(heads):
        pairs.append({"kind": "heading", "head": i, "a": h["text"], "b": " / ".join(box_text(units, rep, r) for r in h["over"])})
    return pairs


def pairs_text(pairs: list[dict], seed: str) -> tuple[str, list[str]]:
    ids = [f"L{i + 1}" for i in range(len(pairs))]
    order = list(range(len(pairs)))
    random.Random(seed + "-check").shuffle(order)
    return "\n".join(f'{ids[i]}. {QUESTION[pairs[i]["kind"]]}\n    A: "{pairs[i]["a"]}"\n    B: "{pairs[i]["b"]}"' for i in order), ids


def answers_of(raw) -> dict:
    return {str((x or {}).get("id") or "").strip().upper(): str((x or {}).get("answer") or "").strip().lower()
            for x in (raw or {}).get("answers") or [] if isinstance(x, dict)}


def check_answers(raw: dict, ids: list[str]) -> list[str]:
    got = answers_of(raw)
    bad = [i for i in ids if got.get(i) not in ("yes", "no", "unsure")]
    return [f"answer yes, no or unsure for: {', '.join(bad)}"] if bad else []


# ------------------------------------------------------------------ headings

def agreed_heads(readings, v, keep=None) -> list[dict]:
    """Headings at least two readings propose over (nearly) the same boxes, still siblings in the tree."""
    rep = v["rep"]
    parent = {rep[n]: rep[l["to"]] for n, l in v.get("_links_now", {}).items()}
    cands = [dict(h, src=i) for i, r in enumerate(readings) for h in r["heads"]] if keep is None else keep
    out, used = [], set()
    for h in cands:
        a = {rep[x] for x in h["over"]} if keep is None else set(h["over"])
        support = h.get("support", 2) if keep is not None else 1 + sum(
            1 for j, r in enumerate(readings) if j != h["src"] and any(
                len(a & {rep[x] for x in g["over"]}) / len(a | {rep[x] for x in g["over"]}) >= 0.67 for g in r["heads"]))
        pars = {parent.get(x) for x in a}
        key = frozenset(a)
        if support >= 2 and len(a) >= 2 and len(pars) == 1 and None not in pars and key not in used:
            used.add(key)
            out.append({"text": h["text"], "over": sorted(a), "parent": pars.pop(), "support": support,
                        **({"checked": h["checked"]} if h.get("checked") else {})})
    return out


def add_heads(st: dict, heads: list[dict], root: dict) -> None:
    for i, h in enumerate(heads, 1):
        hid, members, ppid = f"H{i}", [root[r] for r in h["over"]], root[h["parent"]]
        if any(m is None for m in members) or ppid is None:
            continue
        for s in st["supports"]:
            if s["claim"] == ppid:
                s["groups"] = [[x for x in g if x not in members] for g in s["groups"]]
                s["groups"] = [g for g in s["groups"] if g] + [[hid]]
        st["supports"].append({"claim": hid, "groups": [members]})
        st["points"][hid] = {"ns": [], "unstated": True, "gist": h["text"], "origin": "inferred"}
        st["links"][hid] = {"word": None, "said": False,
                            "how": {"agree": h["support"], "of": RUNS, "relation": "heading", "others": [], "flags": [],
                                    **({"checked": h["checked"]} if h.get("checked") else {})}}


# ------------------------------------------------------------------ the whole step

def hash_text(text: str) -> int:
    h = 0
    for ch in text:
        h = (h * 131 + ord(ch)) % 2_147_483_647
    return h


def stages12(passage: str, pdir: Path, agents: dict, retries: int = 1, runs: int = RUNS):
    speaker, units, cands, lists = layout(passage)
    if not units:
        raise ValueError("no sentences found")
    secs = sections(units, lists)
    seed = str(hash_text(passage))
    readings, meta_runs = [], []
    for k in range(runs):
        vars_, back, dlab = prompt_vars(units, speaker, cands, lists, secs, k, seed)
        feedback, problems, tries = "", [], 0
        for attempt in range(retries + 1):
            tries = attempt + 1
            raw = agents["choose"].run(pdir / "logs", f"a2_choose{k + 1}.try{tries}", sample=attempt, feedback=feedback,
                                       passage=passage, **vars_)
            r, problems = read_one(raw, units, speaker, cands, lists, back, dlab)
            if not problems:
                break
            feedback = ("Your previous answer had these problems. Fix them and return the full JSON again:\n- "
                        + "\n- ".join(problems))
        readings.append(r)
        meta_runs.append({"attempts": tries, "problems_after_retry": problems})
    v = vote(readings, units, cands, lists)
    place, how = decide(v, units, speaker, cands, lists, secs)
    v["_links_now"] = {u["n"]: u["link"] for u in units if u.get("link") and u["link"]["as"] != "same"}
    heads = agreed_heads(readings, v)
    pairs = check_pairs(units, v["rep"], how, heads)
    checked = {}
    if pairs and "check" in agents:
        text, ids = pairs_text(pairs, seed)
        feedback, raw = "", {}
        for attempt in range(retries + 1):
            raw = agents["check"].run(pdir / "logs", f"a3_check.try{attempt + 1}", sample=attempt, feedback=feedback,
                                      passage=passage, pairs=text)
            problems = check_answers(raw, ids)
            if not problems:
                break
            feedback = "Your previous answer had these problems. Fix them and return the full JSON again:\n- " + "\n- ".join(problems)
        got = answers_of(raw)
        checked = {i: got.get(ids[i], "unsure") for i in range(len(pairs))}
        for i, p in enumerate(pairs):
            a = checked[i]
            if p["kind"] == "heading":
                heads[p["head"]]["checked"] = a
                continue
            h = how[p["child"]]
            h["checked"] = a
            if a == "no" and h["agree"] < h["of"]:         # only two readings, and the check says no: to the side
                par = h["parent"]
                by = {u["n"]: u for u in units}
                by[h["piece"]].pop("link", None)
                place["place"].append({"n": p["child"], "unconnected": f"Unclear: {h['agree']} of {h['of']} AI readings "
                                       f"put it under “{short(box_text(units, v['rep'], par))}”, but a second check disagreed."})
                how.pop(p["child"])
        v["_links_now"] = {u["n"]: u["link"] for u in units if u.get("link") and u["link"]["as"] != "same"}
        heads = [h for h in agreed_heads(readings, v, keep=heads) if h.get("checked") != "no"]
    st, notes = build(place, units, speaker)
    root = {n: pid for pid, p in st["points"].items() for n in p["ns"]}
    add_heads(st, heads, {r: root.get(r) for r in set(v["rep"].values())})
    for b, h in how.items():                              # what the page shows about each link the AI decided
        pid = root.get(b)
        if pid in st["links"] and h["relation"] != "restates":
            st["links"][pid]["how"] = {k: x for k, x in h.items() if k not in ("child", "parent", "piece")}
    for p in st["unplaced"]:
        st["why"].setdefault(p, "It hangs from a point that was left out.")
    st.pop("_units", None)
    agree = Counter(h["agree"] for h in how.values() if h["relation"] != "connective")
    taken = sum(1 for key, on in v["dec"].items() if key[0] == "c" and on)
    st["meta"] = {"model": agents["choose"].model, "check_model": agents["check"].model if "check" in agents else None,
                  "structure": "checked", "readings": meta_runs,
                  "conclusion_votes": {str(k): c for k, c in v["conclusion_votes"].items()},
                  "pieces": len(units), "connectives": len(cands), "connectives_taken_as_links": taken,
                  "connectives_split_votes": sum(1 for key, (k, of) in v["dvotes"].items() if k < of),
                  "ai_links_agreed": {f"{k} of {runs}": c for k, c in sorted(agree.items(), reverse=True)},
                  "check": dict(Counter(checked.values())), "headings": len(heads), "lists": lists, "fixed_by_code": notes}
    statements = [{"n": u["n"], "quote": u["text"], "by": u["by"]} for u in units]
    return speaker, statements, st
