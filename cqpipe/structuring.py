"""Stage 1 of Sam's pipeline: structuring, in three passes (design doc, decisions 1-18; change 9).

Pass 1 (points agent): list every argumentative statement in the passage as an exact quote.
    Code checks each quote is really in the passage; one retry; quotes still not found are dropped.
    Code numbers the points 1, 2, 3 and records whose message each comes from.
Pass 2 (trees agent): build "why is this true?" trees from the numbered points.
    Said items point at point numbers ("from"), so code copies the exact quotes; "from": [] = inferred.
    Counters are their own trees, with "attacks" pointing at the label of any point in another tree.
    Code checks everything decided (check_trees); one retry with the problems listed, including any
    points not used anywhere; then keeps what is valid (repair).
Code then numbers everything: trees 1, 2 / branches 1.1 / premises 1.1a / deeper 1.1a.1, 1.1a.1a,
and turns each "attacks" label into the ID of the point attacked.
Pass 3 (gaps agent): enthymeme reconstruction, branch by branch (Habernal et al. 2018; Stahl et al.
    2023; Chakrabarty et al. 2021): a gist, whether the premises alone could argue either way, the
    "twist" that turns an inferred link into the specific belief it hides, then detect-then-list the
    missing premises. Code checks every branch is covered; one retry; then swaps in twisted warrants
    (inferred links only, old wording kept as "draft") and adds missing premises after the link, so
    existing IDs never change.
Finally code labels every question region ("gaps"): missing conclusion, missing warrant, missing
premise, and unsupported (said, but with no reasons under it).

Writes, per passage:
  s1_points.json  the numbered points
  s1_trees.json   the trees, with IDs and gap labels, the pass-3 working for each branch ("steps"),
                  the list of question regions ("gaps"), plus notes on anything code had to fix
  s1_trees.txt    the points, trees and gaps as an indented outline, for reading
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
KINDS = ("claim", "link")   # no "evidence" kind: whether a cited fact is solid is the evaluator's call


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


def _items(trees: list[dict]):
    """Yield (path, item, role, tree_index) for every claim, relevance and premise at any depth."""
    def premises(branches, path, ti):
        for j, b in enumerate(branches or [], 1):
            if not isinstance(b, dict):
                continue
            for k, p in enumerate(b.get("premises") or [], 1):
                if isinstance(p, dict):
                    here = f"{path} > branch {j} > premise {k}"
                    yield here, p, "premise", ti
                    yield from premises(p.get("branches"), here, ti)

    for i, t in enumerate(trees, 1):
        if not isinstance(t, dict):
            continue
        if isinstance(t.get("claim"), dict):
            yield f"tree {i} claim", t["claim"], "claim", i
        if isinstance(t.get("relevance"), dict):
            yield f"tree {i} relevance", t["relevance"], "relevance", i
        yield from premises(t.get("branches"), f"tree {i}", i)


def _branches(trees: list[dict]):
    """Yield (path, branch) for every branch at any depth."""
    def under(owner, path):
        for j, b in enumerate(owner.get("branches") or [], 1):
            here = f"{path} > branch {j}"
            yield here, b
            if isinstance(b, dict):
                for k, p in enumerate(b.get("premises") or [], 1):
                    if isinstance(p, dict):
                        yield from under(p, f"{here} > premise {k}")

    for i, t in enumerate(trees, 1):
        if isinstance(t, dict):
            yield from under(t, f"tree {i}")


def _from(item) -> list:
    f = item.get("from")
    return f if isinstance(f, list) else []


# ------------------------------------------------------------------ pass 2: checks (decision 12)


def check_trees(raw: dict, points: list[dict], speaker: str) -> list[str]:
    """Everything the decisions require that code can check. Empty list = passes."""
    trees = raw.get("trees")
    if not isinstance(trees, list) or not trees:
        return ['there is no "trees" list, or it is empty']
    problems = []
    by_n = {p["n"]: p for p in points}

    labels: dict[str, int] = {}
    for path, item, role, ti in _items(trees):
        if role == "relevance":
            continue
        lab = item.get("label")
        if not isinstance(lab, str) or not lab.strip():
            problems.append(f"{path}: has no label")
        elif lab in labels:
            problems.append(f'{path}: label "{lab}" is used more than once; labels must be unique')
        else:
            labels[lab] = ti

    used = set()
    for path, item, role, ti in _items(trees):
        if not (item.get("text") or "").strip():
            problems.append(f"{path}: has no text")
        for n in _from(item):
            if n not in by_n:
                problems.append(f"{path}: 'from' has {n!r}, which is not a point number")
                continue
            used.add(n)
            t = trees[ti - 1]
            if same_name(t.get("speaker", ""), speaker) and by_n[n]["message"] == "replied_to":  # decision 4
                problems.append(f"{path}: uses point {n}, which is from the message being replied to, "
                                f"in a tree under {speaker}'s name")
        if role == "premise":                                                                  # decision 6
            kind = item.get("kind")
            if kind not in KINDS:
                problems.append(f'{path}: kind is {kind!r}; it must be "claim" or "link"')

    for path, b in _branches(trees):                                                           # decision 8
        if not isinstance(b, dict) or not b.get("premises"):
            problems.append(f"{path} has no premises")
            continue
        kinds = [p.get("kind") for p in b["premises"] if isinstance(p, dict)]                  # change 6
        if kinds.count("link") != 1:
            problems.append(f"{path} has {kinds.count('link')} link premises; every branch needs exactly one "
                            '(kind "link": why its other premises lead to the point above)')
        if all(k == "link" for k in kinds):
            problems.append(f"{path} has only a link; it also needs the premises the link connects")

    for i, t in enumerate(trees, 1):                                                           # decision 15
        if not isinstance(t, dict):
            problems.append(f"tree {i} is not an object")
            continue
        a = t.get("attacks")
        if a is None:
            continue
        if a not in labels:
            problems.append(f'tree {i} attacks "{a}", which is not a label of any point')
        elif labels[a] == i:
            problems.append(f'tree {i} attacks "{a}", a point in its own tree; a counter attacks another tree')
        rel = t.get("relevance")
        if not isinstance(rel, dict) or not (rel.get("text") or "").strip():
            problems.append(f"tree {i} is a counter but has no relevance (how it hurts the point it attacks)")

    aside = set()                                                                              # decision 14
    for s in raw.get("set_aside") or []:
        n = s.get("n") if isinstance(s, dict) else None
        if n not in by_n:
            problems.append(f"set_aside has {n!r}, which is not a point number")
        elif not (s.get("why") or "").strip():
            problems.append(f"point {n} is set aside without a reason")
        elif n in used:
            problems.append(f"point {n} is both used in a tree and set aside; do one or the other")
        else:
            aside.add(n)
    unused = [n for n in by_n if n not in used and n not in aside]
    if unused:
        problems.append("these points are not used in any tree: attach each one to exactly one point, "
                        "as a reason or as a counter, or set it aside with a reason if it is not part of "
                        "any argument: " + ", ".join(map(str, unused)))
    return problems


def keep_set_aside(raw: dict, points: list[dict], trees: list[dict]) -> list[dict]:
    """The valid set-aside entries: a real point, with a reason, not used in any tree."""
    by_n = {p["n"]: p for p in points}
    used = {n for _, item, _, _ in _items(trees) for n in item.get("from") or []}
    out, seen = [], set()
    for s in raw.get("set_aside") or []:
        n = s.get("n") if isinstance(s, dict) else None
        if n in by_n and n not in used and n not in seen and (s.get("why") or "").strip():
            out.append({"n": n, "quote": by_n[n]["quote"], "why": s["why"].strip()})
            seen.add(n)
    return out


# ------------------------------------------------------------------ pass 2: keep what is valid


def repair(raw: dict, points: list[dict], speaker: str) -> tuple[list[dict], list[str]]:
    """After the retry: fix what code can, drop what it can't. Returns (trees, notes on what changed).
    Never drops something argued just because a reference is off: it is kept as inferred instead."""
    notes = []
    by_n = {p["n"]: p for p in points}
    trees = [t for t in raw.get("trees") or [] if isinstance(t, dict)
             and isinstance(t.get("claim"), dict) and (t["claim"].get("text") or "").strip()]
    if len(trees) < len(raw.get("trees") or []):
        notes.append("dropped a tree with no claim")

    seen = set()
    for path, item, role, ti in _items(trees):
        t = trees[ti - 1]
        own_tree = same_name(t.get("speaker", ""), speaker)
        keep = []
        for n in _from(item):
            if n not in by_n:
                notes.append(f"{path}: dropped point number {n!r}, which does not exist")
            elif own_tree and by_n[n]["message"] == "replied_to":
                notes.append(f"{path}: dropped point {n}, from the message being replied to")
            elif n not in keep:
                keep.append(n)
        item["from"] = keep
        item["quote"] = " … ".join(by_n[n]["quote"] for n in keep) or None                    # decision 18
        item["inferred"] = not keep
        if role == "relevance":
            continue
        lab = item.get("label")
        if not isinstance(lab, str) or not lab.strip() or lab in seen:
            item["label"] = f"_auto{len(seen) + 1}"
        seen.add(item["label"])
        if role == "premise":
            if item.get("kind") not in KINDS:
                notes.append(f"{path}: kind {item.get('kind')!r} set to claim")
                item["kind"] = "claim"

    def prune(owner, path):
        keep = []
        for j, b in enumerate(owner.get("branches") or [], 1):
            if isinstance(b, dict) and b.get("premises"):
                b["premises"] = [p for p in b["premises"] if isinstance(p, dict)]
                for k, p in enumerate(b["premises"], 1):
                    prune(p, f"{path} > branch {j} > premise {k}")
                if b["premises"]:
                    keep.append(b)
                    continue
            notes.append(f"{path} > branch {j}: no premises, dropped")
        owner["branches"] = keep

    labels = {item["label"]: ti for _, item, role, ti in _items(trees) if role != "relevance"}
    for i, t in enumerate(trees, 1):
        prune(t, f"tree {i}")
        a = t.get("attacks")
        if a is not None and (a not in labels or labels[a] == i):
            notes.append(f'tree {i}: attacked "{a}", which is not a point in another tree; kept as a standalone tree')
            t["attacks"] = None
        if t.get("attacks") is None:
            t["relevance"] = None
        elif not isinstance(t.get("relevance"), dict) or not (t["relevance"].get("text") or "").strip():
            t["relevance"] = None
            notes.append(f"tree {i}: counter with no relevance")

    for path, b in _branches(trees):                                                           # change 6
        n_links = sum(p.get("kind") == "link" for p in b.get("premises") or [])
        if n_links != 1:
            notes.append(f"{path}: {n_links} link premises (should be exactly one)")

    used = {n for _, item, _, _ in _items(trees) for n in item.get("from") or []}
    aside = {s["n"] for s in keep_set_aside(raw, points, trees)}
    unused = [n for n in by_n if n not in used and n not in aside]
    if unused:
        notes.append("points neither used nor set aside: " + ", ".join(map(str, unused)))
    return trees, notes


# ------------------------------------------------------------------ IDs (decision 8)


def letters(k: int) -> str:
    """1 -> a, 26 -> z, 27 -> aa."""
    s = ""
    while k:
        k, r = divmod(k - 1, 26)
        s = string.ascii_lowercase[r] + s
    return s


def number(trees: list[dict]) -> list[dict]:
    """Give every claim, branch and premise its ID (the path back to its claim), then turn each
    counter's "attacks" label into the ID of the point it attacks."""
    def under(owner, oid):
        for j, b in enumerate(owner.get("branches") or [], 1):
            b["id"] = f"{oid}.{j}"
            for k, p in enumerate(b.get("premises") or [], 1):
                p["id"] = f"{b['id']}{letters(k)}"
                under(p, p["id"])

    for i, t in enumerate(trees, 1):
        t["id"] = str(i)
        t["claim"]["id"] = str(i)
        under(t, t["id"])
    ids = {item["label"]: item["id"] for _, item, role, _ in _items(trees) if role != "relevance"}
    for t in trees:
        t["attacks_label"] = t.get("attacks")
        t["attacks"] = ids.get(t["attacks"]) if t.get("attacks") else None
    return trees


# ------------------------------------------------------------------ outline, for reading


def outline(trees: list[dict], points: list[dict], set_aside: list[dict] = (), gaps: list[dict] = ()) -> str:
    lines = ["POINTS (pass 1)"]
    lines += [f'  {p["n"]:>3}. [{p["by"]}] {p["quote"]}' for p in points]
    lines += ["", "TREES (pass 2)   (n) = point numbers it comes from, [inferred] = nobody said it", ""]

    def said(item):
        tag = ""
        if item.get("missing"):
            tag = f" [missing {item['missing']}]"
        elif item.get("unsupported"):
            tag = " [unsupported]"
        if item.get("from"):
            return f' ({", ".join(map(str, item["from"]))}){tag}'
        return tag or " [inferred]"

    def under(owner, depth):
        for b in owner.get("branches") or []:
            flag = "  (premises alone could argue either way)" if (b.get("gaps_check") or {}).get("either_way") else ""
            lines.append(f"{b['id']:<14}{'  ' * depth}(branch) {b.get('summary') or ''}{flag}")
            for p in b.get("premises") or []:
                tag = "[link] " if p.get("kind") == "link" else ""
                lines.append(f"{p['id']:<14}{'  ' * (depth + 1)}{tag}{p.get('text', '')}{said(p)}")
                if p.get("twist"):
                    pad = f"{'':<14}{'  ' * (depth + 2)}"
                    lines.append(f"{pad}twist: opposite = {p['twist']['opposite']}")
                    lines.append(f"{pad}       belief that would argue for it = {p['twist']['opposite_warrant']}")
                    lines.append(f"{pad}       pass-2 wording = {p.get('draft', '')}")
                under(p, depth + 2)

    for t in trees:
        att = f"  → attacks {t['attacks']}" if t.get("attacks") else ""
        lines.append(f"{t['id']:<14}[{t.get('speaker') or '?'}]{att}  {t['claim']['text']}{said(t['claim'])}")
        if t.get("relevance"):
            lines.append(f"{'':<14}  relevance: {t['relevance'].get('text', '')}{said(t['relevance'])}")
        under(t, 1)
        lines.append("")
    if set_aside:
        lines.append("SET ASIDE (pass 2 says these are not part of any argument: check it didn't drop real reasoning)")
        lines += [f'  {s["n"]:>3}. {s["quote"]}\n         why: {s["why"]}' for s in set_aside]
        lines.append("")
    if gaps:
        lines.append("GAPS (question regions: everything nobody said, and everything said with no reason under it)")
        lines += [f'  {g["id"]:<14}{g["type"]:<20}[{g["by"]}] {g["text"]}' for g in gaps]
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


# ------------------------------------------------------------------ pass 3: gaps (change 9)


def _all_branches(trees: list[dict]) -> dict[str, dict]:
    """Branch ID -> branch, for every branch at any depth (after number())."""
    out = {}

    def under(owner):
        for b in owner.get("branches") or []:
            out[b["id"]] = b
            for p in b.get("premises") or []:
                under(p)

    for t in trees:
        under(t)
    return out


def _link(branch: dict) -> dict | None:
    links = [p for p in branch.get("premises") or [] if p.get("kind") == "link"]
    return links[0] if len(links) == 1 else None


def _missing_texts(step: dict) -> list:
    m = step.get("missing")
    if m is None:
        return []
    if not isinstance(m, list):
        return None
    return [x.get("text") if isinstance(x, dict) else x for x in m]


def check_gaps(raw: dict, trees: list[dict]) -> list[str]:
    """Pass 3 must cover every branch, use real branch IDs, and only twist inferred links."""
    steps = raw.get("steps")
    if not isinstance(steps, list):
        return ['there is no "steps" list']
    branches = _all_branches(trees)
    problems, seen = [], set()
    for k, st in enumerate(steps, 1):
        if not isinstance(st, dict):
            problems.append(f"step {k} is not an object")
            continue
        bid = st.get("branch")
        if bid not in branches:
            problems.append(f"step {k}: branch {bid!r} is not a branch ID in the outline")
            continue
        if bid in seen:
            problems.append(f"branch {bid} appears more than once; give one entry per branch")
        seen.add(bid)
        texts = _missing_texts(st)
        if texts is None or any(not isinstance(x, str) or not x.strip() for x in texts):
            problems.append(f'branch {bid}: "missing" must be a list of plain-words premises')
        tw = st.get("twist")
        if tw is not None:
            if not isinstance(tw, dict) or not all(isinstance(tw.get(f), str) and tw[f].strip()
                                                   for f in ("opposite", "opposite_warrant", "warrant")):
                problems.append(f'branch {bid}: "twist" needs "opposite", "opposite_warrant" and "warrant", or null')
            else:
                link = _link(branches[bid])
                if link is not None and link.get("from"):
                    problems.append(f"branch {bid}: its link was said by someone (it has point numbers); "
                                    'set "twist": null and never change what someone said')
    missed = [b for b in branches if b not in seen]
    if missed:
        problems.append("these branches have no entry; work through every branch: " + ", ".join(missed))
    return problems


def apply_gaps(raw: dict, trees: list[dict]) -> tuple[list[dict], list[str]]:
    """Merge pass 3 into the trees. Twisted warrants replace INFERRED links only (old wording kept as
    "draft"); missing premises go after the existing premises, so no existing ID changes.
    Returns (the per-branch working, notes on anything dropped)."""
    branches = _all_branches(trees)
    steps, notes, seen = [], [], set()
    for st in raw.get("steps") or []:
        if not isinstance(st, dict) or st.get("branch") not in branches or st["branch"] in seen:
            notes.append(f"pass 3: dropped an entry for {st.get('branch') if isinstance(st, dict) else st!r}")
            continue
        bid = st["branch"]
        seen.add(bid)
        b = branches[bid]
        b["gaps_check"] = {"gist": st.get("gist"), "either_way": st.get("either_way"),
                           "complete": st.get("complete")}
        tw = st.get("twist")
        link = _link(b)
        if isinstance(tw, dict) and all(isinstance(tw.get(f), str) and tw[f].strip()
                                        for f in ("opposite", "opposite_warrant", "warrant")):
            if link is not None and not link.get("from"):
                link["draft"] = link.get("text")
                link["text"] = tw["warrant"].strip()
                link["twist"] = {"opposite": tw["opposite"].strip(), "opposite_warrant": tw["opposite_warrant"].strip()}
            else:
                notes.append(f"pass 3: branch {bid}: twist ignored, its link was said by someone")
        texts = _missing_texts(st) or []
        for text in texts:
            if not isinstance(text, str) or not text.strip():
                continue
            k = len(b["premises"]) + 1
            b["premises"].append({"label": f"_gap_{bid}_{k}", "kind": "claim", "text": text.strip(),
                                  "from": [], "quote": None, "inferred": True, "missing": "premise",
                                  "branches": [], "id": f"{bid}{letters(k)}"})
        steps.append({"branch": bid, **{k: st.get(k) for k in ("gist", "either_way", "twist", "complete")},
                      "missing": [t.strip() for t in texts if isinstance(t, str) and t.strip()]})
    for bid in branches:
        if bid not in seen:
            notes.append(f"pass 3: branch {bid} was not checked for missing premises")
    return steps, notes


def label_gaps(trees: list[dict]) -> list[dict]:
    """Mark every question region (Sam, 5 Dec) and list them:
       missing conclusion = a claim nobody states;   missing warrant = a link or relevance nobody states;
       missing premise    = added by pass 3;         unsupported = said, but with no reasons under it."""
    gaps = []

    def add(item, gid, by, tree_id):
        if item.get("inferred"):
            item.setdefault("missing", "premise")
        elif not item.get("branches"):
            item["unsupported"] = True
        if item.get("missing") or item.get("unsupported"):
            gaps.append({"id": gid, "type": f"missing {item['missing']}" if item.get("missing") else "unsupported",
                         "text": item.get("text", ""), "by": by, "tree": tree_id})

    def under(owner, by, tree_id):
        for b in owner.get("branches") or []:
            for p in b.get("premises") or []:
                if p.get("inferred") and p.get("kind") == "link":
                    p["missing"] = "warrant"
                add(p, p["id"], by, tree_id)
                under(p, by, tree_id)

    for t in trees:
        by = t.get("speaker") or "?"
        c = t["claim"]
        if c.get("inferred"):
            c["missing"] = "conclusion"
        c["branches"] = t.get("branches") or []      # so "unsupported" sees the tree's reasons
        add(c, t["id"], by, t["id"])
        del c["branches"]
        if t.get("relevance"):
            if t["relevance"].get("inferred"):
                t["relevance"]["missing"] = "warrant"
            add(t["relevance"], f"{t['id']} relevance", by, t["id"])
        under(t, by, t["id"])
    return gaps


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

    # pass 2
    raw2, problems2, tries2 = _with_retry(agents["trees"], pdir, "s1b_trees",
                                          lambda r: check_trees(r, points, speaker), retries,
                                          passage=passage, points=points_list(points))
    trees, notes2 = repair(raw2, points, speaker)
    set_aside = keep_set_aside(raw2, points, trees)
    number(trees)

    # pass 3: what each step leaves unsaid
    tries3, problems3, steps, notes3 = 0, [], [], []
    if _all_branches(trees):
        raw3, problems3, tries3 = _with_retry(agents["gaps"], pdir, "s1c_gaps",
                                              lambda r: check_gaps(r, trees), retries,
                                              passage=passage, outline=outline(trees, points))
        steps, notes3 = apply_gaps(raw3, trees)
    gaps = label_gaps(trees)
    out = {
        "trees": trees,
        "set_aside": set_aside,
        "gaps": gaps,
        "steps": steps,
        "meta": {"model": agents["trees"].model, "speaker": speaker,
                 "attempts": {"points": tries1, "trees": tries2, "gaps": tries3},
                 "problems_after_retry": problems2 + problems3, "fixed_by_code": notes1 + notes2 + notes3,
                 "unlisted_sentences": unlisted_sentences(points, passage),
                 "time": time.strftime("%Y-%m-%d %H:%M:%S")},
    }
    (pdir / "s1_trees.json").write_text(json.dumps(out, indent=2, ensure_ascii=False))
    (pdir / "s1_trees.txt").write_text(outline(trees, points, set_aside, gaps))
    return out
