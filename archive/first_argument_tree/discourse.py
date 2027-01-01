"""Stage 1, speaker version: the speech is split by code, and the speaker's own connectives give the links.

No AI here. Sentences come from punctuation (and line breaks, when the next line starts a new sentence).
A sentence is split further only where the speaker joins a claim and its reason or conclusion with a
connective ("because", "since", "as", "so", "therefore", "which means", "that's why"). The connective is
kept: it becomes the label of the link. "If ... then", "for example" and "but" inside a sentence stay in
one box, because there the speaker makes a single, qualified point. Between sentences, an opening
"So ..." or "Therefore ..." takes the previous sentence as its reason; an opening "But ..." or "However ..."
replies to it; an opening "For example ..." illustrates it (same box); an opening "Also ..." or "Another ..."
adds a sibling reason. Everything else is left for the AI to place, and is shown as a guess.

Each unit keeps its exact words and their place in the passage (spans), so nothing is reworded.
"""
from __future__ import annotations

import re

from critical_question_generator.structuring import name_of, split_passage

AFTER_PRONOUN = r"(?=\s+(?:it|it's|they|they're|we|we're|you|you're|i|i'm|he|she|there|the|this|that|these|those|people|our|their|his|her|my|a|an|no|nobody|everyone|most|many|some)\b)"
REASON = {
    "because": r"\bbecause\b",
    "since": r"\bsince" + AFTER_PRONOUN,
    "as": r"(?<!\bsuch)(?<!\bwell)(?<!\bsoon)(?<!\blong)(?<!\bmuch)(?<!\bmany)(?<!\bsame)(?<!\bjust)(?<!\bso),?\s+\bas"
          r"(?=\s+(?:it|it's|they|they're|we|we're|you|you're|i|i'm|he|she|there)\b)",   # 'as it lasts', not 'defined as the
    "given that": r"\bgiven that\b",
}
RESULT = {
    "so": r"(?:,\s*|\s+)\bso" + AFTER_PRONOUN,
    "therefore": r"\btherefore\b",
    "thus": r"\bthus\b",
    "hence": r"\bhence\b",
    "which means": r"\bwhich means\b",
    "that means": r"\bthat means\b",
    "that's why": r"\bthat['’]s why\b",
    "and so": r"\band so\b",
}
OPEN_RESULT = re.compile(r"^(so|therefore|thus|hence|that['’]s why|this means|that means|which is why|as a result|and so)\b[,\s]*", re.I)
OPEN_CONTRAST = re.compile(r"^(but|however|yet|still|nevertheless|on the other hand)\b[,\s]*", re.I)
OPEN_EXAMPLE = re.compile(r"^(for example|for instance|take|like when|e\.g\.)\b[,\s]*", re.I)
OPEN_ADD = re.compile(r"^(also|and also|plus|moreover|furthermore|in addition|another (?:reason|thing|point|problem)|secondly|second|thirdly|third|finally)\b[,\s]*", re.I)
OPEN_REASON = re.compile(r"^(because|since|given that)\b\s+", re.I)       # an opening "As ..." is usually "while"
META = re.compile(r"^\W*(i'?d like|i would like|let me|i want to|i'?ll|i will|we'?ll|let's|i'?m going to)\b", re.I)
ABBREV = {"mr", "mrs", "ms", "dr", "st", "jr", "sr", "vs", "v", "no", "e.g", "i.e", "u.s", "u.k", "etc", "inc", "co", "gen", "sen", "rep", "gov", "prof"}
ENUM = re.compile(r"^(?:(?:and|but|now|in any event)[,\s]+)*(?:and\s+)?(first(?:ly)?|second(?:ly)?|third(?:ly)?|fourth(?:ly)?|finally|lastly)\b"
                  r"[,\s]*(?:and\s+)?", re.I)
ATTRIBUTED = re.compile(r"^(some (?:people )?(?:say|argue|claim|think)|people (?:say|argue|claim)|critics|opponents|they say|you might say|it is said)\b", re.I)


def _sentences(text: str, base: int) -> list[tuple[int, int]]:
    """(start, end) spans of sentences in text, offset by base."""
    spans, start, i = [], 0, 0
    n = len(text)
    while i < n:
        ch = text[i]
        end = None
        if ch in ".!?" and (i + 1 == n or text[i + 1] in " \n\"'”’)"):
            word = re.findall(r"[A-Za-z.]+$", text[start:i])
            if not (ch == "." and word and word[0].lower().strip(".") in ABBREV):   # "Mr. Chief Justice" is one sentence
                end = i + 1
        elif ch == "\n":
            nxt = text[i + 1:].lstrip(" ")
            if not nxt or nxt[:1].isupper() or nxt[:1] in "\"“'‘(" or text[start:i].rstrip().endswith((".", "!", "?")):
                end = i
        if end is not None:
            if text[start:end].strip():
                spans.append((start, end))
            start = end
            while start < n and text[start] in " \n":
                start += 1
            i = start
            continue
        i += 1
    if text[start:].strip():
        spans.append((start, n))
    out = []
    for s, e in spans:                                    # trim quotes and spaces, keep exact positions
        while s < e and text[s] in " \n\"“”'":
            s += 1
        while e > s and text[e - 1] in " \n\"“”":
            e -= 1
        if e > s:
            out.append((base + s, base + e))
    return out


MONTHS = r"january|february|march|april|may|june|july|august|september|october|november|december"


def _temporal_since(before: str, after: str) -> bool:
    """'since' about time ('has changed since I booked in 2009'), not a reason."""
    nxt = " ".join(after.split()[:9]).lower()
    prev = " ".join(before.split()[-8:]).lower()
    return bool(re.search(r"\b(1[89]\d\d|20\d\d|" + MONTHS + r"|ago|then|last|yesterday|before|after|until|birth)\b", nxt)
                or re.search(r"\b(has|have|had|ever|been)\b", prev))


def _clause_splits(sentence: str) -> list[tuple[int, str, str]]:
    """Where to cut a sentence: (position, connective, kind) for reason/result connectives inside it."""
    cuts = []
    for kind, table in (("reason", REASON), ("result", RESULT)):
        for word, pat in table.items():
            for m in re.finditer(pat, sentence, re.I):
                k = m.start() + len(m.group(0)) - len(m.group(0).lstrip(", "))
                if k > 0 and len(sentence[:k].split()) >= 3 and len(sentence[k:].split()) >= 4:
                    if word == "since" and _temporal_since(sentence[:k], sentence[k:]):
                        continue
                    if kind == "result" and META.match(sentence[k + len(word):]):
                        continue
                    cuts.append((k, k + len(word), word, kind))
    for m in re.finditer(r":\s+(?=(?:first(?:ly)?)\b)", sentence, re.I):   # "... for three reasons: First, X"
        k = m.end()
        if len(sentence[:k].split()) >= 3 and len(sentence[k:].split()) >= 4:
            cuts.append((k, k, "first", "list"))
    cuts.sort(key=lambda c: (c[0], -(c[1] - c[0])))
    keep, end = [], -10
    for k, e, word, kind in cuts:                         # one cut per connective: "and so" is one, not "and" + "so"
        if k > end + 1:
            keep.append((k, word, kind))
            end = e
    return keep


def segment(passage: str) -> tuple[str, list[dict]]:
    """The speaker's name and the units of the passage: [{n, text, span, by, open, link, ...}]."""
    own, reply = split_passage(passage)
    speaker = name_of(own)
    units, n = [], 0
    parts = [(own, 0)]
    if reply:
        parts.append((reply, passage.find(reply)))
    for part, base in parts:
        who = name_of(part) or speaker
        body_start = part.find(":") + 1 if name_of(part) else 0
        for s, e in _sentences(part[body_start:], base + body_start):
            sent = passage[s:e]
            sidx = len({u["sentence"] for u in units})
            opener = None
            for kind, rx in (("result", OPEN_RESULT), ("contrast", OPEN_CONTRAST), ("example", OPEN_EXAMPLE),
                             ("add", OPEN_ADD), ("fronted", OPEN_REASON)):
                m = rx.match(sent)
                if m:
                    opener = (kind, m.group(1).lower())
                    break
            cuts = _clause_splits(sent)
            if opener and opener[0] == "fronted" and opener[1] == "since" and _temporal_since("", sent[6:]):
                opener = None                              # "Since before the founding ..." is about time
            if opener and opener[0] == "result" and META.match(OPEN_RESULT.sub("", sent)):
                opener = None                              # "And so I'd like to begin ..." is a signpost
            if opener and opener[0] == "fronted":         # "Because X, Y": X is the reason for Y
                comma = sent.find(",")
                if comma > 0 and len(sent[comma + 1:].split()) >= 3:
                    cuts = [(comma + 1, opener[1], "fronted")] + [c for c in cuts if c[0] > comma + 1]
            pieces, prev = [], 0
            for pos, word, kind in cuts:
                pieces.append((prev, pos, None if not pieces else pieces[-1][3], None))
                pieces[-1] = (pieces[-1][0], pos, pieces[-1][2], (word, kind))
                prev = pos
            pieces.append((prev, len(sent), None, None))
            # pieces[i] = (start, end, _, cut that ENDS it); the cut that starts piece i+1 is pieces[i][3]
            first_unit = len(units)
            for i, (a, b, _, _) in enumerate(pieces):
                t0, t1 = a, b
                while t0 < t1 and sent[t0] in " ,;:—-\n":
                    t0 += 1
                while t1 > t0 and sent[t1 - 1] in " ,;:—-\n":
                    t1 -= 1
                if t1 <= t0:
                    continue
                n += 1
                unit = {"n": n, "text": sent[t0:t1], "span": [s + t0, s + t1], "by": who, "sentence": sidx,
                        "starts_with": None, "link": None}
                if i > 0 and pieces[i - 1][3]:
                    unit["starts_with"] = pieces[i - 1][3]          # (connective, kind) that opens this piece
                units.append(unit)
            sent_units = units[first_unit:]
            if sent_units and opener:
                sent_units[0]["opener"] = opener
            if sent_units and ATTRIBUTED.match(sent):
                sent_units[0]["attributed"] = True
    _explicit_links(units)
    return speaker, units


def _explicit_links(units: list[dict]) -> None:
    """Links the speaker states with a connective. unit['link'] = {to, as, word, said: True}."""
    by_sentence = {}
    for u in units:
        by_sentence.setdefault(u["sentence"], []).append(u)
    order = sorted(by_sentence)
    main = {}                                            # each sentence's main claim (what is not a reason)
    for s in order:
        us = by_sentence[s]
        for i, u in enumerate(us):
            sw = u.get("starts_with")
            if not sw:
                continue
            word, kind = sw
            prev = us[i - 1]
            if kind == "reason":                         # "X because Y": Y supports X
                u["link"] = {"to": prev["n"], "as": "reason", "word": word, "said": True}
            elif kind == "fronted":                      # "Because X, Y": X supports Y
                prev["link"] = {"to": u["n"], "as": "reason", "word": word, "said": True}
            elif kind == "result":                       # "X so Y": X supports Y; the word belongs to Y
                prev["link"] = prev.get("link") or {"to": u["n"], "as": "reason", "word": word, "said": True, "result": True}
        tops = [u for u in us if not u.get("link")]
        main[s] = tops[-1] if tops else us[-1]
    for k, s in enumerate(order):                        # openers that point at the sentence before
        first = by_sentence[s][0]
        op = first.get("opener")
        if not op or k == 0:
            continue
        kind, word = op
        before = main[order[k - 1]]
        if kind == "result" and not before.get("link") and before["by"] == first["by"]:
            before["link"] = {"to": main[s]["n"], "as": "reason", "word": word, "said": True, "result": True}
        elif kind == "contrast":
            main[s]["link"] = main[s].get("link") or {"to": before["n"], "as": "reply", "word": word, "said": True}
        elif kind == "example" and not main[s].get("link"):
            main[s]["link"] = {"to": before["n"], "as": "same", "word": word, "said": True}
        elif kind == "add":
            main[s]["sibling_of"] = before["n"]


def enumerations(passage: str) -> list[list[tuple[int, int]]]:
    """Lists the speaker signposts: sentences opening "First ...", "Second ...", "Finally ..." in order.
    Returns each list as the spans of its items' sentences."""
    own, reply = split_passage(passage)
    body = own.find(":") + 1 if name_of(own) else 0
    lists, cur = [], []
    for s, e in _sentences(own[body:], body):
        m = re.search(r"(?:^|:\s+)(?:(?:and|but|now|in any event)[,\s]+)*(?:and\s+)?"
                      r"(first(?:ly)?|second(?:ly)?|third(?:ly)?|fourth(?:ly)?|finally|lastly)\b", passage[s:e], re.I)
        if not m:
            continue
        w, at = m.group(1).lower(), s + m.start(1)      # "... for three reasons: First, ..." starts the list mid-sentence
        if w.startswith("first"):
            if len(cur) > 1:
                lists.append(cur)
            cur = [(at, e)]
        elif cur:
            cur.append((at, e))
    if len(cur) > 1:
        lists.append(cur)
    return lists


def strip_opener(text: str) -> str:
    """A box shows the words after the connective (the connective sits on the link)."""
    for rx in (ENUM, OPEN_RESULT, OPEN_CONTRAST, OPEN_EXAMPLE, OPEN_REASON, OPEN_ADD):
        m = rx.match(text)
        if m and len(text[m.end():].split()) >= 2:
            text = text[m.end():]
            if rx in (ENUM, OPEN_ADD):                    # "Second, and independently, X" -> "Independently, X"
                text = re.sub(r"^[,\s]*and\s+", "", text)
            break
    for word in sorted(set(REASON) | set(RESULT), key=len, reverse=True):
        m = re.match(r"^" + re.escape(word).replace("\\'", "['’]") + r"\b[,\s]*", text, re.I)
        if m and len(text[m.end():].split()) >= 2:
            text = text[m.end():]
            break
    text = re.sub(r"^[\s,;:—-]+(?:and\s+)?", "", text) if re.match(r"^[\s,;:—-]", text) else text
    return text[:1].upper() + text[1:]
