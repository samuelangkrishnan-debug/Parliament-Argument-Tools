"""The speech, split into numbered sentences by code. Every claim on the map points back to these."""
from __future__ import annotations

import re

REPLY_MARKER = "< this message is answering to >"
ABBREV = {"mr", "mrs", "ms", "dr", "st", "jr", "sr", "vs", "v", "no", "e.g", "i.e", "u.s", "u.k", "etc", "inc", "co", "gen",
          "sen", "rep", "gov", "prof", "hon", "rt"}
FORUM_TAG = re.compile(r"^\s*CMV\s*:\s*", re.I)            # Reddit's "Change My View" title tag
ORDINAL = re.compile(r"(?:^|:\s+)(?:(?:and|but|now|in any event)[,\s]+)*(?:and\s+)?"
                     r"(first(?:ly)?|second(?:ly)?|third(?:ly)?|fourth(?:ly)?|finally|lastly)\b", re.I)


def split_passage(passage: str) -> tuple[str, str]:
    """(the speaker's own message, the message it answers, or "")."""
    own, _, other = passage.partition(REPLY_MARKER)
    return own, other.strip()


def name_of(text: str) -> str:
    m = re.match(r"\s*([^:\n]{1,40}):", text)
    return m.group(1).strip() if m else ""


def _spans(text: str) -> list[tuple[int, int]]:
    spans, start, i, n = [], 0, 0, len(text)
    while i < n:
        ch, end = text[i], None
        if ch in ".!?" and (i + 1 == n or text[i + 1] in " \n\"'”’)"):
            word = re.findall(r"[A-Za-z.]+$", text[start:i])
            if not (ch == "." and word and (word[0].lower().strip(".") in ABBREV or re.fullmatch(r"[A-Z]", word[0]))):
                end = i + 1
                while end < n and text[end] in "\"'”’)":
                    end += 1
        elif ch == "\n":
            nxt = text[i + 1:].lstrip(" ")
            if not nxt or nxt[:1].isupper() or nxt[:1] in "\"“'‘(-*•\n" or text[start:i].rstrip().endswith((".", "!", "?")):
                end = i
        if end is None:
            i += 1
            continue
        if text[start:end].strip():
            spans.append((start, end))
        start = end
        while start < n and text[start] in " \n":
            start += 1
        i = start
    if text[start:].strip():
        spans.append((start, n))
    return spans


def sentences(passage: str) -> tuple[str, list[dict]]:
    """(speaker, [{n, text, span}]) for the speaker's own message. A span is its exact place in the passage."""
    own, _ = split_passage(passage)
    speaker = name_of(own)
    base = own.find(":") + 1 if speaker else 0
    out = []
    for s, e in _spans(own[base:]):
        s, e = s + base, e + base
        tag = FORUM_TAG.match(passage[s:e]) if not out else None
        if tag:
            s += tag.end()
        while s < e and passage[s] in " \n\"“”":
            s += 1
        while e > s and passage[e - 1] in " \n\"“”":
            e -= 1
        if re.search(r"\w", passage[s:e]):
            out.append({"n": len(out) + 1, "text": " ".join(passage[s:e].split()), "span": [s, e]})
    return speaker, out


def numbered_lists(sents: list[dict]) -> list[list[int]]:
    """Lists the speaker counts out ("First ... Second ... And third ..."), as sentence numbers."""
    lists, cur = [], []
    for s in sents:
        m = ORDINAL.search(s["text"])
        if not m:
            continue
        if m.group(1).lower().startswith("first"):
            if len(cur) > 1:
                lists.append(cur)
            cur = [s["n"]]
        elif cur:
            cur.append(s["n"])
    if len(cur) > 1:
        lists.append(cur)
    return lists
