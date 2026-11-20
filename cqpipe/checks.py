"""Deterministic checks. Everything here is code, not model judgement.

- quote matching: every stated node must quote the passage (tolerates small differences)
- tree validation: references exist, everything connects to the conclusion, no cycles
- question rules: one question per item, and no new concepts (words not in the passage)
"""

from __future__ import annotations

import difflib
import re
import unicodedata

STOPWORDS = set(
    """a an the and or but if then so of to in on at by for with from as is are was were be been being
    this that these those it its they them their there here what which who whom whose why how when where
    do does did done not no nor can could should would will may might must shall has have had having
    i you he she we me my your our his her us than too very just also about into over under more most
    any some such other only own same both each few all any between because while during before after
    above below up down out off again further once speaker text argument claim claims argued argues says
    said suggest suggests evidence support supports supported example examples specific specifically
    really actually exactly mean meant means define defined definition way ways case cases fact facts
    kind sort part true false whether reason reasons explain explanation basis based assume assumes
    assumption assumptions why""".split()
)


def normalize(s: str) -> str:
    s = unicodedata.normalize("NFKC", s)
    s = s.replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", '"').replace("\u201d", '"')
    s = s.lower()
    s = re.sub(r"\s+'\s*", "'", s)          # "we 're" -> "we're" (US2016 tokenisation)
    s = re.sub(r"[^\w\s']", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def quote_in_passage(quote: str, passage: str, threshold: float = 0.85) -> bool:
    """True if `quote` appears in `passage`, allowing minor differences (punctuation, a dropped word)."""
    q, p = normalize(quote), normalize(passage)
    if not q:
        return False
    if q in p:
        return True
    qt, pt = q.split(), p.split()
    n = len(qt)
    if n == 0 or n > len(pt) + 2:
        return False
    best = 0.0
    for size in (n - 1, n, n + 1):
        if size < 1:
            continue
        for i in range(0, max(1, len(pt) - size + 1)):
            r = difflib.SequenceMatcher(None, qt, pt[i : i + size]).ratio()
            if r > best:
                best = r
                if best >= threshold:
                    return True
    return best >= threshold


def content_words(s: str) -> list[str]:
    return [w for w in normalize(s).split() if len(w) > 2 and w not in STOPWORDS and not w.isdigit()]


def new_concept_ratio(question: str, passage: str, speaker_names: tuple[str, ...] = ()) -> tuple[float, list[str]]:
    """Share of the question's content words that do not appear in the passage (prefix match, so
    'investing' matches 'invest'). Returns (ratio, unmatched words)."""
    passage_words = set(normalize(passage).split()) | {normalize(n) for n in speaker_names}
    stems = {w[:5] for w in passage_words if len(w) >= 5}
    words = content_words(question)
    if not words:
        return 0.0, []
    missing = [w for w in words if w not in passage_words and (len(w) < 5 or w[:5] not in stems)]
    return len(missing) / len(words), missing


def similarity(a: str, b: str) -> float:
    """Overlap of content words (Jaccard, with 5-letter prefix matching). 1.0 = same words."""
    sa = {w[:5] for w in content_words(a)}
    sb = {w[:5] for w in content_words(b)}
    if not sa or not sb:
        return 0.0
    return len(sa & sb) / len(sa | sb)


def check_question(q: str, passage: str, speaker_names: tuple[str, ...] = (), max_new: float = 0.35) -> list[str]:
    """Rule violations for a bare question (empty list = passes)."""
    problems = []
    q = q.strip()
    if q[:1].islower():
        problems.append("starts mid-sentence; the question must make sense on its own, without the framing")
    if not q.endswith("?"):
        problems.append("does not end with a question mark")
    if q.count("?") > 1:
        problems.append("asks more than one question; keep it to a single ask")
    ratio, missing = new_concept_ratio(q, passage, speaker_names)
    if ratio > max_new:
        problems.append(
            f"uses words not in the passage ({', '.join(missing[:6])}); reword using the passage's own terms"
        )
    return problems


def validate_structure(raw: dict, passage: str, n1_inferred: bool = False) -> tuple[dict, list[str]]:
    """Check the structure agent's output. Returns (cleaned, problems).

    Shape: {"nodes": [{"id": "n1", "text": "...", "quote": "..."}],
            "steps": [{"id": "s1", "claim": "n1", "reasons": ["n2"], "link": "linked"}]}
    """
    problems: list[str] = []
    nodes = {n.get("id"): n for n in raw.get("nodes", []) if isinstance(n, dict) and n.get("id")}
    steps = [s for s in raw.get("steps", []) if isinstance(s, dict)]

    if "n1" not in nodes:
        problems.append("there is no node n1 (the conclusion)")
    for nid, n in nodes.items():
        if nid == "n1" and n1_inferred:
            continue  # an unstated conclusion has no quote; stage 1 checked what it is based on
        if not n.get("quote"):
            problems.append(f"node {nid} has no quote; every node must quote the passage")
        elif not quote_in_passage(n["quote"], passage):
            problems.append(f"node {nid}: quote not found in the passage: \"{n['quote'][:80]}\"")

    by_claim = {}
    for i, st in enumerate(steps, 1):
        st.setdefault("id", f"s{i}")
        c = st.get("claim")
        st["reasons"] = [r for r in st.get("reasons", []) if isinstance(r, str)]
        if c not in nodes:
            problems.append(f"step {st['id']}: claim '{c}' is not a node")
        if c in by_claim:
            problems.append(f"node {c} is the claim of two steps; merge their reasons into one step")
        by_claim[c] = st
        for r in st["reasons"]:
            if r not in nodes:
                problems.append(f"step {st['id']}: unknown reason '{r}'")
            if r == c:
                problems.append(f"step {st['id']}: node {c} is given as a reason for itself")
        if st.get("link") not in ("linked", "convergent"):
            st["link"] = "linked"

    seen, on_path = set(), set()

    def visit(nid):
        if nid in on_path:
            problems.append(f"cycle through node {nid}")
            return
        if nid in seen:
            return
        seen.add(nid)
        on_path.add(nid)
        for r in by_claim.get(nid, {}).get("reasons", []):
            if r in nodes:
                visit(r)
        on_path.discard(nid)

    if "n1" in nodes:
        visit("n1")
        for nid in nodes:
            if nid not in seen:
                problems.append(f"node {nid} does not connect to the conclusion n1")
    return {"nodes": list(nodes.values()), "steps": steps}, problems


def prune_structure(raw: dict, passage: str, n1_inferred: bool = False) -> dict:
    """Last resort after a retry: drop bad nodes and broken steps, keep what is valid and connected."""
    nodes = {n["id"]: n for n in raw.get("nodes", [])
             if n.get("id") and ((n["id"] == "n1" and n1_inferred)
                                 or (n.get("quote") and quote_in_passage(n["quote"], passage)))}
    if "n1" not in nodes:
        return {"nodes": [], "steps": []}
    steps, claimed = [], set()
    for st in raw.get("steps", []):
        if st.get("claim") in nodes and st["claim"] not in claimed:
            reasons = [r for r in st.get("reasons", []) if r in nodes and r != st["claim"]]
            if reasons:
                steps.append({**st, "reasons": reasons})
                claimed.add(st["claim"])
    by_claim = {st["claim"]: st for st in steps}
    keep, stack = [], ["n1"]
    while stack:
        nid = stack.pop()
        if nid in keep:
            continue
        keep.append(nid)
        stack += [r for r in by_claim.get(nid, {}).get("reasons", []) if r not in keep]
    steps = [{**st, "reasons": [r for r in st["reasons"] if r in keep]} for st in steps if st["claim"] in keep]
    return {"nodes": [nodes[k] for k in keep], "steps": [st for st in steps if st["reasons"]]}
