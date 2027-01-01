"""Stage 4 (optional, minimum AI): each step's argument type from the full Walton compendium.

The AI only (a) picks the scheme from a fixed list, (b) fills its slots with short phrases from the
passage and (c) says which of the speaker's reasons state which premise. The premises, assumptions and
exceptions themselves come from the library (argtree/schemes, MPL-2.0; see NOTICE.md), written out in
English by code from the library's own templates. Premises no reason states become suggestions
(shown only when the user switches them on); assumptions and exceptions become the scheme's questions.
"""
from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

import yaml

from critical_question_generator.structuring import _with_retry

LIB = Path(__file__).resolve().parent / "schemes"


@lru_cache(maxsize=1)
def library() -> dict:
    d = yaml.safe_load((LIB / "walton.yml").read_text())
    cats = yaml.safe_load((LIB / "categories.yml").read_text())
    cat_of = {sid: v["title"] for v in cats.values() for sid in v["schemes"]}
    schemes = {s["id"]: {**s, "category": cat_of.get(s["id"], "Other")} for s in d["argument_schemes"]}
    return {"schemes": schemes, "language": d.get("language") or {}, "categories": [v["title"] for v in cats.values()]}


def parse(term: str):
    """'¬p(a,q(b))' -> (True, 'p', ['a', 'q(b)']); 'S' -> (False, 'S', None)."""
    t = term.strip()
    neg = t.startswith("¬")
    t = t.lstrip("¬").strip()
    m = re.match(r"^([A-Za-z_]\w*)\((.*)\)$", t, re.S)
    if not m:
        return neg, t, None
    args, depth, cur = [], 0, ""
    for ch in m.group(2):
        if ch == "," and depth == 0:
            args.append(cur.strip())
            cur = ""
            continue
        depth += ch == "("
        depth -= ch == ")"
        cur += ch
    if cur.strip():
        args.append(cur.strip())
    return neg, m.group(1), args


def go_format(template: str, args: list[str]) -> str:
    """Go's fmt.Sprintf for the verbs the library uses: %s, %v and %[n]s."""
    seq = iter(args)

    def rep(m):
        if m.group(1):
            k = int(m.group(1)) - 1
            return args[k] if 0 <= k < len(args) else m.group(0)
        return next(seq, m.group(0))
    return re.sub(r"%(?:\[(\d+)\])?[sv]", rep, template)


def render(term: str, variables: list[str], bindings: dict, sentence: bool = True) -> str:
    """The library's English for a term, with slots filled from bindings (unfilled: [W])."""
    lang = library()["language"]
    neg, name, args = parse(term)
    if args is None:
        text = bindings.get(name) or (f"[{name}]" if name in variables else name.replace("_", " "))
    else:
        parts = [render(a, variables, bindings, sentence=False) for a in args]
        tpl = lang.get(f"{name}/{len(args)}")
        text = go_format(tpl, parts) if tpl else f"{name.replace('_', ' ')}({', '.join(parts)})"
    text = text.strip()
    if not sentence:
        text = text.rstrip(".")
    if neg:
        body = text.rstrip(".")
        text = "It is not the case that " + (body[:1].lower() + body[1:]) + ("." if sentence else "")
    if sentence and text:
        text = text[:1].upper() + text[1:]
    return text


def describe(sid: str, bindings: dict | None = None) -> dict:
    s = library()["schemes"][sid]
    v, b = s.get("variables") or [], bindings or {}
    r = lambda ts: [render(t, v, b) for t in ts or []]
    return {"id": sid, "title": s["meta"]["title"], "category": s["category"], "variables": v,
            "premises": r(s.get("premises")), "conclusions": r(s.get("conclusions")),
            "assumptions": r(s.get("assumptions")), "exceptions": r(s.get("exceptions"))}


@lru_cache(maxsize=1)
def catalogue() -> str:
    """The whole compendium for the prompt, grouped as in Walton, Reed & Macagno (2008)."""
    lib, lines = library(), []
    for cat in lib["categories"]:
        lines.append(f"\n## {cat}")
        for sid, s in lib["schemes"].items():
            if s["category"] != cat:
                continue
            d = describe(sid)
            prem = " | ".join(f"P{i}: {p.rstrip('.')}" for i, p in enumerate(d["premises"], 1))
            concl = " / ".join(c.rstrip(".") for c in d["conclusions"])
            lines.append(f"- {sid} ({d['title']}). Slots: {', '.join(d['variables'])}. {prem}. CONCLUSION: {concl}")
    return "\n".join(lines)


def steps_of(m: dict) -> list[dict]:
    """Every claim of the speaker's that has reasons, plus each root (a step with no reasons given)."""
    out, roots = [], {r["id"] for r in m["roots"]}
    for nid, n in m["nodes"].items():
        if n.get("speaker") and n.get("role") not in ("objection", "unplaced") and (n["groups"] or nid in roots):
            out.append({"claim": nid, "text": n["text"], "reasons": [x for g in n["groups"] for x in g]})
    return out


def check(raw: dict, steps: list[dict]) -> list[str]:
    lib = library()["schemes"]
    by = {s["claim"]: s for s in steps}
    got = raw.get("steps") if isinstance(raw, dict) else None
    if not isinstance(got, list):
        return ['there is no "steps" list']
    problems, seen = [], set()
    for x in got:
        c = (x or {}).get("claim")
        if c not in by:
            problems.append(f"step {c!r} is not one of the steps given")
            continue
        seen.add(c)
        sid = x.get("scheme")
        if sid == "none":
            continue
        if sid not in lib:
            problems.append(f"step {c}: scheme {sid!r} is not in the list; use an exact id or \"none\"")
            continue
        empty = [v for v in lib[sid].get("variables") or [] if not str((x.get("bindings") or {}).get(v) or "").strip()]
        if empty:
            problems.append(f"step {c}: fill every slot of {sid} with words from the passage; empty: {', '.join(empty)}")
        k = len(lib[sid].get("premises") or [])
        for p in x.get("premises") or []:
            i, st = (p or {}).get("i"), (p or {}).get("stated_by") or []
            if not isinstance(i, int) or not 1 <= i <= k:
                problems.append(f"step {c}: premise number {i!r} does not exist in {sid} (it has {k})")
            bad = [n for n in st if n not in by[c]["reasons"]]
            if bad:
                problems.append(f"step {c}: {bad} are not among this step's reasons")
    missing = [c for c in by if c not in seen]
    if missing:
        problems.append("give a scheme (or \"none\") for every step; missing: " + ", ".join(missing))
    return problems


def add_walton(m: dict, pdir: Path, agents: dict, retries: int = 1) -> dict:
    steps = steps_of(m)
    if not steps:
        return m
    nodes = m["nodes"]
    block = []
    for s in steps:
        block.append(f'[{s["claim"]}] CLAIM: "{s["text"]}"')
        for r in s["reasons"]:
            block.append(f'    reason {r}: "{nodes[r]["text"]}"')
        if not s["reasons"]:
            block.append("    (no reasons given)")
    raw, problems, tries = _with_retry(agents["schemes"], pdir, "a4_schemes", lambda r: check(r, steps), retries,
                                       passage=m["passage"], speaker=m["speaker"], steps="\n".join(block),
                                       catalogue=catalogue())
    lib, by = library()["schemes"], {s["claim"]: s for s in steps}
    m["schemes"], m["suggestions"]["walton"], m["matches"]["walton"] = {}, [], {}
    for x in (raw.get("steps") or []) if isinstance(raw, dict) else []:
        c, sid = (x or {}).get("claim"), (x or {}).get("scheme")
        if c not in by or sid not in lib:
            continue
        slots = set(lib[sid].get("variables") or [])
        b = {k: str(v).strip() for k, v in (x.get("bindings") or {}).items()
             if k in slots and isinstance(v, (str, int, float)) and str(v).strip()}
        d = describe(sid, b)
        stated = {}
        for p in x.get("premises") or []:
            i = (p or {}).get("i")
            if isinstance(i, int) and 1 <= i <= len(d["premises"]):
                stated[i] = [n for n in (p.get("stated_by") or []) if n in by[c]["reasons"]]
        m["schemes"][c] = {"id": sid, "title": d["title"], "category": d["category"], "bindings": b,
                           "conclusion": d["conclusions"][0] if d["conclusions"] else ""}
        for i, text in enumerate(d["premises"], 1):
            if stated.get(i):
                for n in stated[i]:
                    m["matches"]["walton"].setdefault(n, []).append({"claim": c, "premise": text, "scheme": d["title"]})
            else:
                m["suggestions"]["walton"].append({"id": f"w-{c}-p{i}", "kind": "walton", "role": "premise", "parent": c,
                                                   "text": text, "scheme": d["title"]})
        for j, text in enumerate(d["assumptions"], 1):          # what it takes for granted
            m["suggestions"]["walton"].append({"id": f"w-{c}-a{j}", "kind": "walton", "role": "question", "parent": c,
                                               "text": text, "lead": "Is it true that", "scheme": d["title"]})
        for j, text in enumerate(d["exceptions"], 1):           # what would undo it
            m["suggestions"]["walton"].append({"id": f"w-{c}-e{j}", "kind": "walton", "role": "question", "parent": c,
                                               "text": text, "lead": "Could it be that", "scheme": d["title"]})
    m["meta"]["schemes"] = {"model": agents["schemes"].model, "attempts": tries, "problems_after_retry": problems}
    if "phrasing" in agents:
        smooth(m, pdir, agents["phrasing"])
    add_leads(m)
    return m


def add_leads(m: dict) -> None:
    """Assumptions and exceptions read as questions: 'Is it true that ...?', 'Could it be that ...?'."""
    for sug in m["suggestions"]["walton"]:
        lead = sug.pop("lead", None)
        if lead:
            t = sug["text"]
            sug["text"] = f"{lead} {t[:1].lower() + t[1:].rstrip('.?')}?"


def _close(new: str, old: str) -> bool:
    """The rewrite uses the template sentence's own words (4-letter stems, so 'keeps' matches 'keeping')."""
    src = {w[:4] for w in re.findall(r"[a-z]+", old.lower())}
    words = [w for w in re.findall(r"[a-z]+", new.lower()) if len(w) >= 4]
    return bool(new.strip()) and (not words or sum(w[:4] in src for w in words) / len(words) >= 0.75)


def smooth(m: dict, pdir: Path, agent) -> None:
    """One cheap request: template sentences into plain grammar, same words, same meaning. A rewrite that
    brings in words of its own is not used."""
    items = [x for x in m["suggestions"]["walton"]] + [y for ys in m["matches"]["walton"].values() for y in ys]
    pairs = [(x, "text" if "text" in x else "premise") for x in items]
    pairs += [(n, "text") for n in m["nodes"].values() if n.get("origin") == "scheme"]
    smooth_pairs(m, pdir, agent, pairs)


def smooth_pairs(m: dict, pdir: Path, agent, pairs: list) -> None:
    texts = [obj[key] for obj, key in pairs]
    if not texts:
        return
    listing = "\n".join(f"{i}. {t}" for i, t in enumerate(texts, 1))
    try:
        raw = agent.run(pdir / "logs", "a4b_phrasing", sentences=listing, count=len(texts))
    except Exception as e:                                       # the template wording still works
        m["meta"]["phrasing"] = {"failed": f"{type(e).__name__}: {e}"}
        return
    new = raw.get("sentences") if isinstance(raw, dict) else None
    if not isinstance(new, list) or len(new) != len(texts):
        m["meta"]["phrasing"] = {"failed": "wrong number of sentences"}
        return
    kept = 0
    for (obj, key), old, s in zip(pairs, texts, new):
        if isinstance(s, str) and _close(s, old):
            obj[key] = s.strip()
            kept += 1
    m["meta"]["phrasing"] = {"model": agent.model, "rewritten": kept, "of": len(texts)}
