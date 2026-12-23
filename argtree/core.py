"""Stages 1-3: the speaker's statements, how they fit together, and the map file."""
from __future__ import annotations

import json
import re
import time
from pathlib import Path

from cqpipe.agents import Agent
from cqpipe.llm import LLM
from cqpipe.structuring import (_with_retry, check_points, keep_points, name_of, points_list, same_name,
                                split_passage)

HERE = Path(__file__).resolve().parent
REPO = HERE.parent


def load_agents(config: str | Path = HERE / "agents.json", cache: str = ".cache", fake=None) -> dict:
    """argtree's own agents. Prompts live in argtree/prompts, except the reused cqpipe ones."""
    cfg = json.loads(Path(config).read_text())
    llms, agents = {}, {}
    for name, c in cfg.items():
        if name.startswith("_"):
            continue
        key = ("fake" if fake else c["provider"], c["model"])
        if key not in llms:
            llms[key] = LLM(key[0], c["model"], cache_dir=cache, fake=fake)
        own = HERE / "prompts" / c["prompt"]
        prompt = own if own.exists() else REPO / "prompts" / c["prompt"]
        agents[name] = Agent(name, llms[key], None, str(prompt), c.get("thinking"))
    return agents


# ------------------------------------------------------------------ stage 1: statements

def stage1(passage: str, pdir: Path, agents: dict, retries: int = 1) -> dict:
    raw, problems, tries = _with_retry(agents["points"], pdir, "a1_statements",
                                       lambda r: check_points(r, passage), retries, passage=passage)
    points, notes = keep_points(raw, passage)
    if not points:
        raise ValueError("stage 1 found no argumentative statements")
    return {"points": points, "meta": {"model": agents["points"].model, "attempts": tries,
                                       "problems_after_retry": problems, "fixed_by_code": notes}}


# ------------------------------------------------------------------ stage 2: links

def _ref(x):
    """A claim reference: a statement number (int) or an unstated conclusion id ("U1")."""
    if isinstance(x, bool):
        return None
    if isinstance(x, int):
        return x
    if isinstance(x, str) and re.fullmatch(r"U\d+", x.strip()):
        return x.strip()
    if isinstance(x, str) and x.strip().isdigit():
        return int(x.strip())
    return None


def check_links(raw: dict, points: list[dict], speaker: str) -> list[str]:
    """Everything code can check. Empty list = passes."""
    if not isinstance(raw, dict):
        return ["the answer is not a JSON object"]
    by_n = {p["n"]: p for p in points}
    own = {n for n, p in by_n.items() if same_name(p["by"], speaker)}
    problems, placed = [], {}

    def place(n, role):
        if n not in by_n:
            problems.append(f"{role} uses {n!r}, which is not a statement number")
        elif n in placed:
            problems.append(f"statement {n} is used twice ({placed[n]} and {role}); use each statement once")
        else:
            placed[n] = role

    roots = raw.get("roots") if isinstance(raw.get("roots"), list) else []
    if not roots:
        problems.append('there is no "roots" list, or it is empty')
    unstated = set()
    for r in roots:
        if not isinstance(r, dict):
            problems.append("a root is not an object")
            continue
        if r.get("unstated"):
            rid = _ref(r.get("id"))
            if not isinstance(rid, str) or not (r.get("text") or "").strip():
                problems.append('an unstated root needs an id like "U1" and a text')
            else:
                unstated.add(rid)
        else:
            n = _ref(r.get("n"))
            place(n, "a root")
            if n in by_n and n not in own:
                problems.append(f"root {n} is not {speaker}'s statement; only {speaker}'s statements can be roots")
    claims = set(placed) | unstated
    parent = {}
    for s in raw.get("supports") or []:
        c = _ref((s or {}).get("claim"))
        groups = (s or {}).get("groups")
        if c is None or (isinstance(c, int) and c not in by_n) or (isinstance(c, str) and c not in unstated):
            problems.append(f"supports: claim {s.get('claim')!r} is not a statement number or an unstated root id")
            continue
        if not isinstance(groups, list) or not groups or not all(isinstance(g, list) and g for g in groups):
            problems.append(f"supports for claim {c}: groups must be a non-empty list of non-empty lists")
            continue
        for g in groups:
            for x in g:
                n = _ref(x)
                place(n, f"a reason for {c}")
                if n in by_n and n not in own:
                    problems.append(f"statement {n} is not {speaker}'s; another person's statement can only be an objection")
                if n is not None:
                    parent[n] = c
    for o in raw.get("objections") or []:
        n, a = _ref((o or {}).get("n")), _ref((o or {}).get("against"))
        place(n, "an objection")
        if a is None or (isinstance(a, int) and a not in by_n) or (isinstance(a, str) and a not in unstated):
            problems.append(f"objection {n}: 'against' {o.get('against')!r} is not a claim")
    objections = {_ref(o.get("n")) for o in raw.get("objections") or [] if isinstance(o, dict)}
    for a in raw.get("answers") or []:
        n, t = _ref((a or {}).get("n")), _ref((a or {}).get("answers"))
        place(n, "an answer")
        if n in by_n and n not in own:
            problems.append(f"answer {n} is not {speaker}'s statement")
        if t not in objections:
            problems.append(f"answer {n}: 'answers' {a.get('answers')!r} is not one of the objections")
    for s in raw.get("aside") or []:
        place(_ref((s or {}).get("n")), "an aside")
    missing = [n for n in by_n if n not in placed]
    if missing:
        problems.append("these statements are not placed; put each one somewhere (a reason, an objection, an answer "
                        "or an aside): " + ", ".join(map(str, missing)))
    for n in parent:                                   # a reason cannot (indirectly) support itself
        seen, cur = {n}, parent.get(n)
        while cur is not None:
            if cur in seen:
                problems.append(f"statement {n} ends up supporting itself (a loop); every chain must end at a root")
                break
            seen.add(cur)
            cur = parent.get(cur)
    return problems


def repair_links(raw: dict, points: list[dict], speaker: str) -> tuple[dict, list[str]]:
    """Keeps what is valid after the retry; anything left over goes to 'unplaced' (shown, never dropped)."""
    by_n = {p["n"]: p for p in points}
    own = {n for n, p in by_n.items() if same_name(p["by"], speaker)}
    notes, placed = [], set()
    out = {"roots": [], "supports": [], "objections": [], "answers": [], "aside": [], "unplaced": []}

    def take(n, need_own=False):
        if n not in by_n or n in placed or (need_own and n not in own):
            return False
        placed.add(n)
        return True

    unstated = {}
    for r in raw.get("roots") or []:
        if not isinstance(r, dict):
            continue
        if r.get("unstated") and isinstance(_ref(r.get("id")), str) and (r.get("text") or "").strip():
            unstated[_ref(r["id"])] = r["text"].strip()
            out["roots"].append({"id": _ref(r["id"]), "text": r["text"].strip(), "unstated": True, "main": bool(r.get("main"))})
        elif take(_ref(r.get("n")), need_own=True):
            out["roots"].append({"n": _ref(r.get("n")), "main": bool(r.get("main"))})
    for s in raw.get("supports") or []:
        c = _ref((s or {}).get("claim"))
        if c is None or (isinstance(c, int) and c not in by_n) or (isinstance(c, str) and c not in unstated):
            continue
        groups = []
        for g in (s or {}).get("groups") or []:
            kept = [_ref(x) for x in (g if isinstance(g, list) else []) if take(_ref(x), need_own=True)]
            if kept:
                groups.append(kept)
        if groups:
            out["supports"].append({"claim": c, "groups": groups})
    for o in raw.get("objections") or []:
        n, a = _ref((o or {}).get("n")), _ref((o or {}).get("against"))
        valid_target = (isinstance(a, int) and a in by_n) or (isinstance(a, str) and a in unstated)
        if valid_target and take(n):
            out["objections"].append({"n": n, "against": a})
    objections = {o["n"] for o in out["objections"]}
    for a in raw.get("answers") or []:
        n, t = _ref((a or {}).get("n")), _ref((a or {}).get("answers"))
        if t in objections and take(n, need_own=True):
            out["answers"].append({"n": n, "answers": t})
    for s in raw.get("aside") or []:
        if take(_ref((s or {}).get("n"))):
            out["aside"].append({"n": _ref(s.get("n")), "why": str(s.get("why") or "").strip()})
    out["unplaced"] = [n for n in by_n if n not in placed]
    if out["unplaced"]:
        notes.append("not placed after the retry: " + ", ".join(map(str, out["unplaced"])))
    if not out["roots"]:                                # always something to start from
        first = next((n for n in by_n if n in own and n not in placed), None) or next(iter(own), None)
        if first is not None:
            out["roots"].append({"n": first, "main": True})
            if first in out["unplaced"]:
                out["unplaced"].remove(first)
            notes.append(f"no valid root; statement {first} used as the root")
    if out["roots"] and not any(r.get("main") for r in out["roots"]):
        out["roots"][0]["main"] = True
    # a claim that ended up unplaced loses its supports' anchor: reattach those reasons as unplaced
    claims = {r.get("n", r.get("id")) for r in out["roots"]} | {x for s in out["supports"] for g in s["groups"] for x in g} \
        | {o["n"] for o in out["objections"]} | {a["n"] for a in out["answers"]}
    for s in list(out["supports"]):
        if s["claim"] not in claims:
            out["supports"].remove(s)
            for g in s["groups"]:
                out["unplaced"] += g
            notes.append(f"reasons for {s['claim']} kept as unplaced: their claim is not in the tree")
    return out, notes


def stage2(passage: str, speaker: str, points: list[dict], pdir: Path, agents: dict, retries: int = 1) -> dict:
    statements = "\n".join(f'{p["n"]}. [{p["by"]}] "{p["quote"]}"' for p in points)
    raw, problems, tries = _with_retry(agents["links"], pdir, "a2_links",
                                       lambda r: check_links(r, points, speaker), retries,
                                       passage=passage, speaker=speaker, statements=statements)
    links, notes = repair_links(raw, points, speaker)
    links["meta"] = {"model": agents["links"].model, "attempts": tries, "problems_after_retry": problems,
                     "fixed_by_code": notes}
    return links


# ------------------------------------------------------------------ stage 3: the map file

def node_id(ref) -> str:
    return f"s{ref}" if isinstance(ref, int) else ref.lower()


def stage3(item: dict, speaker: str, points: list[dict], links: dict) -> dict:
    passage = item["intervention"]
    by_n = {p["n"]: p for p in points}
    nodes = {}
    for p in points:
        i = passage.find(p["quote"])
        nodes[node_id(p["n"])] = {"id": node_id(p["n"]), "n": p["n"], "text": p["quote"], "by": p["by"],
                                  "speaker": same_name(p["by"], speaker), "origin": "speaker",
                                  "span": [i, i + len(p["quote"])] if i >= 0 else None,
                                  "groups": [], "objections": [], "answers": []}
    roots = []
    for r in links["roots"]:
        if r.get("unstated"):
            nid = node_id(r["id"])
            nodes[nid] = {"id": nid, "text": r["text"], "by": speaker, "speaker": True, "origin": "unstated",
                          "span": None, "groups": [], "objections": [], "answers": []}
        else:
            nid = node_id(r["n"])
        nodes[nid]["role"] = "conclusion"
        roots.append({"id": nid, "main": bool(r.get("main"))})
    for s in links["supports"]:
        c = node_id(s["claim"])
        for g in s["groups"]:
            ids = [node_id(x) for x in g]
            nodes[c]["groups"].append(ids)
            for x in ids:
                nodes[x]["role"] = "reason"
    for o in links["objections"]:
        nodes[node_id(o["against"])]["objections"].append(node_id(o["n"]))
        nodes[node_id(o["n"])]["role"] = "objection"
    for a in links["answers"]:
        nodes[node_id(a["answers"])]["answers"].append(node_id(a["n"]))
        nodes[node_id(a["n"])]["role"] = "answer"
    for a in links["aside"]:
        nodes[node_id(a["n"])]["role"] = "aside"
        nodes[node_id(a["n"])]["aside_why"] = a["why"]
    for n in links["unplaced"]:
        nodes[node_id(n)]["role"] = "unplaced"
    return {"id": item.get("intervention_id") or "passage", "speaker": speaker, "passage": passage,
            "roots": roots, "nodes": nodes,
            "aside": [node_id(a["n"]) for a in links["aside"]], "unplaced": [node_id(n) for n in links["unplaced"]],
            "suggestions": {"walton": [], "ai": []}, "matches": {"walton": {}, "ai": {}},
            "meta": {"built": time.strftime("%Y-%m-%d %H:%M:%S"), "links": links.get("meta", {})}}


def build_map(item: dict, pdir: Path, agents: dict, walton: bool = True, ai: bool = False, retries: int = 1) -> dict:
    """All stages for one passage. Writes map.json in pdir and returns the map."""
    from . import walton as W, suggest_ai as AI
    pdir.mkdir(parents=True, exist_ok=True)
    passage = item["intervention"]
    speaker = name_of(split_passage(passage)[0])
    s1 = stage1(passage, pdir, agents, retries)
    links = stage2(passage, speaker, s1["points"], pdir, agents, retries)
    m = stage3(item, speaker, s1["points"], links)
    m["meta"]["statements"] = s1["meta"]
    for on, name, step in ((walton, "schemes", lambda: W.add_walton(m, pdir, agents, retries)),
                           (ai, "ai", lambda: AI.add_ai(m, s1["points"], pdir, agents, retries))):
        if not on:
            continue
        try:                                            # a failed suggestion step never costs the map
            step()
        except Exception as e:
            m["meta"][name] = {"failed": f"{type(e).__name__}: {e}"}
            print(f"  {name} step failed ({type(e).__name__}: {e}); the map is kept without it", flush=True)
    (pdir / "map.json").write_text(json.dumps(m, indent=1, ensure_ascii=False))
    return m
