"""Stages 1-3: the speaker's statements, grouped into points and fitted together, and the map file."""
from __future__ import annotations

import json
import re
import time
from pathlib import Path

from critical_question_generator.agents import Agent
from critical_question_generator.llm import LLM
from critical_question_generator.structuring import (_with_retry, check_points, keep_points, name_of, points_list, same_name,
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
        prompt = own if own.exists() else REPO / "critical_question_generator" / "prompts" / c["prompt"]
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


# ------------------------------------------------------------------ stage 2: points and how they fit

STOP = set("""about above after again against also because been before being below between both could does
doing down during each even every from further have having here into just like made make many more most much
must only other ought over same should since some such than that their them then there these they this those
through under until very want were what when where which while whom will with would your yours ours also
said says yeah well really going thing things""".split())


def stems(text: str) -> set:
    return {w[:4] for w in re.findall(r"[a-z]+", text.lower()) if len(w) >= 4 and w not in STOP}


def faithful(gist: str, source: str) -> tuple[float, list[str]]:
    """Share of the gist's content words found in the source, and the words that are not."""
    src = stems(source)
    words = [w for w in re.findall(r"[A-Za-z]+", gist) if len(w) >= 4 and w.lower() not in STOP]
    if not words:
        return 1.0, []
    new = [w for w in words if w.lower()[:4] not in src]
    return 1 - len(new) / len(words), new


# What a summary must not lose or add (fix 1). Word lists, so the check is the same for every speaker.
HEDGE = set("""may might could would can perhaps maybe possibly probably likely unlikely seem seems seemed appear
appears apparently some many most few several almost nearly often sometimes usually generally mostly partly""".split())
CONDITION = set("if unless provided assuming whether".split())
NEGATION = set("not no never none nothing nobody neither nor without cannot".split())
OVERSTATE = set("all always every everyone everything completely totally certainly definitely entirely never none nothing".split())


def _words(text: str) -> list[str]:
    return re.findall(r"[a-z]+(?:'[a-z]+)?", text.lower())


def _neg(words) -> bool:
    return any(w in NEGATION or w.endswith("n't") for w in words)


def fidelity(gist: str, quotes: list[str]) -> list[str]:
    """Ways a summary changes what the quotes claim: a condition or hedge dropped, a 'not' added or dropped,
    an overstatement added. Empty list = keeps them."""
    g, qs = _words(gist), [_words(q) for q in quotes]
    every = [w for q in qs for w in q]
    out = []
    for w in sorted({w for w in every if w in CONDITION}):
        if not any(x in CONDITION for x in g):
            out.append(f"drops the condition \"{w} ...\"")
            break
    lost = sorted({w for w in (qs[0] if qs else []) if w in HEDGE} - set(g))   # the main statement's hedges
    if lost and not any(x in HEDGE for x in g):
        out.append(f"drops the hedge \"{lost[0]}\"")
    if _neg(g) and not _neg(every):
        out.append("adds a \"not\" the speaker did not say")
    if qs and all(_neg(q) for q in qs) and not _neg(g):
        out.append("drops the speaker's \"not\"")
    added = sorted({w for w in g if w in OVERSTATE} - set(every))
    if added:
        out.append(f"adds \"{added[0]}\", which overstates what was said")
    return out


GIST_MIN, UNSTATED_MIN, GIST_WORDS = 0.6, 0.5, 30
JOINERS = re.compile(r"\b(because|since|therefore|thus|hence)\b|, so\b|\bso that\b", re.I)


def _pid(x):
    return x.strip().upper() if isinstance(x, str) and re.fullmatch(r"\s*[Pp]\d+\s*", x) else None


def _nums(xs):
    out = []
    for x in xs if isinstance(xs, list) else []:
        if isinstance(x, bool):
            continue
        if isinstance(x, int) or (isinstance(x, str) and x.strip().isdigit()):
            out.append(int(x))
    return out


def check_structure(raw: dict, statements: list[dict], speaker: str, passage: str) -> list[str]:
    """Everything code can check. Empty list = passes."""
    if not isinstance(raw, dict):
        return ["the answer is not a JSON object"]
    by_n = {p["n"]: p for p in statements}
    own = {n for n, p in by_n.items() if same_name(p["by"], speaker)}
    own_text = " ".join(by_n[n]["quote"] for n in own)
    problems, seen, points = [], {}, {}

    def take(n, where):
        if n not in by_n:
            problems.append(f"{where} has statement {n!r}, which does not exist")
        elif n in seen:
            problems.append(f"statement {n} is in both {seen[n]} and {where}; put each statement in one place")
        else:
            seen[n] = where

    for p in raw.get("points") or []:
        pid = _pid((p or {}).get("id"))
        if not pid or pid in points:
            problems.append(f"point id {p.get('id')!r} is missing, malformed or used twice; use P1, P2, ...")
            continue
        ns = _nums(p.get("statements"))
        gist = (p.get("gist") or "").strip()
        implied = bool(p.get("implied") or p.get("unstated"))
        points[pid] = {"ns": ns, "unstated": implied, "gist": gist}
        for n in ns:
            take(n, pid)
        if not gist:
            problems.append(f"{pid} has no gist")
        elif len(gist.split()) > GIST_WORDS:
            problems.append(f"{pid}'s gist is {len(gist.split())} words; keep it to at most 25")
        if implied:
            if ns:
                problems.append(f"{pid} is marked implied but has statements; an implied point has none")
            ok, new = faithful(gist, own_text)
            if ok < UNSTATED_MIN:
                problems.append(f"{pid}'s gist goes beyond what {speaker} said (words not in the passage: "
                                f"{', '.join(new)}); keep to what their statements point to")
            continue
        if not ns:
            problems.append(f"{pid} has no statements; mark it implied, or give it its statements")
            continue
        people = {by_n[n]["by"] for n in ns if n in by_n}
        if len({x.lower() for x in people}) > 1:
            problems.append(f"{pid} mixes statements by {' and '.join(sorted(people))}; a point holds one person's statements")
        ok, new = faithful(gist, own_text if set(ns) <= own else " ".join(by_n[n]["quote"] for n in ns if n in by_n))
        if ok < GIST_MIN:
            problems.append(f"{pid}'s gist uses words the speaker did not ({', '.join(new)}); say only what "
                            f"statements {', '.join(map(str, ns))} say, in their words")
        if JOINERS.search(gist):
            problems.append(f"{pid}'s gist joins a claim and its reason (\"{JOINERS.search(gist).group(0).strip()}\"); "
                            "make the reason its own point")
        for f in fidelity(gist, [by_n[n]["quote"] for n in ns if n in by_n]):
            problems.append(f"{pid}'s gist {f}; keep the speaker's claim exactly as strong as they made it")
    for a in raw.get("aside") or []:
        for n in _nums((a or {}).get("statements")):
            take(n, "an aside")
    missing = [n for n in by_n if n not in seen]
    if missing:
        problems.append("these statements are in no point or aside: " + ", ".join(map(str, missing)))

    is_own = lambda pid: pid in points and (points[pid]["unstated"] or (points[pid]["ns"] and set(points[pid]["ns"]) <= own))
    role = {}

    def give(pid, r):
        if pid not in points:
            problems.append(f"{r} names {pid!r}, which is not a point")
        elif pid in role:
            problems.append(f"{pid} is both {role[pid]} and {r}; a point has one place in the argument")
        else:
            role[pid] = r

    c = _pid(raw.get("conclusion"))
    if not c:
        problems.append('"conclusion" must name one point')
    else:
        give(c, "the conclusion")
        if c in points and not is_own(c):
            problems.append(f"the conclusion {c} is not {speaker}'s")
    parent = {}
    for s in raw.get("supports") or []:
        claim = _pid((s or {}).get("claim"))
        groups = (s or {}).get("groups")
        if claim not in points:
            problems.append(f"supports: claim {s.get('claim')!r} is not a point")
            continue
        if not isinstance(groups, list) or not groups or not all(isinstance(g, list) and g for g in groups):
            problems.append(f"supports for {claim}: groups must be a non-empty list of non-empty lists")
            continue
        for g in groups:
            for x in g:
                pid = _pid(x)
                give(pid, f"a reason for {claim}")
                if pid in points and not is_own(pid):
                    problems.append(f"{pid} is not {speaker}'s; another person's point can only be an objection")
                if pid:
                    parent[pid] = claim
    for o in raw.get("objections") or []:
        pid, against = _pid((o or {}).get("point")), _pid((o or {}).get("against"))
        give(pid, "an objection")
        if against not in points:
            problems.append(f"objection {pid}: 'against' {o.get('against')!r} is not a point")
    objections = {_pid((o or {}).get("point")) for o in raw.get("objections") or []}
    for a in raw.get("answers") or []:
        pid, target = _pid((a or {}).get("point")), _pid((a or {}).get("answers"))
        give(pid, "an answer")
        if pid in points and not is_own(pid):
            problems.append(f"answer {pid} is not {speaker}'s")
        if target not in objections:
            problems.append(f"answer {pid}: 'answers' {a.get('answers')!r} is not an objection")
    under = {}
    for sup in raw.get("supports") or []:
        claim = _pid((sup or {}).get("claim"))
        under[claim] = under.get(claim, 0) + sum(len(g) for g in (sup or {}).get("groups") or [] if isinstance(g, list))
    below = {}
    for sup in raw.get("supports") or []:
        claim = _pid((sup or {}).get("claim"))
        for g in (sup or {}).get("groups") or []:
            for x in g if isinstance(g, list) else []:
                x = _pid(x)
                if x in points:
                    below.setdefault(claim, []).append(points[x]["gist"] + " " + " ".join(by_n[n]["quote"] for n in points[x]["ns"] if n in by_n))
    for pid, pt in points.items():
        if pt["unstated"] and below.get(pid):
            for f in fidelity(pt["gist"], below[pid]):
                if "overstates" in f:
                    problems.append(f"implied {pid} {f} by the points under it")
    for pid, pt in points.items():
        need = 1 if pid == c else 2
        if pt["unstated"] and under.get(pid, 0) < need:
            problems.append(f"{pid} is implied but has {under.get(pid, 0)} point(s) under it; an implied point sums up "
                            f"at least {need} of {speaker}'s points, so give it its points or drop it")
    loose = [pid for pid in points if pid not in role]
    if loose:
        problems.append("these points have no place: make each the conclusion, a reason, an objection or an "
                        "answer, or merge it into the point it describes: " + ", ".join(loose))
    for pid in parent:
        seen_, cur = {pid}, parent.get(pid)
        while cur is not None:
            if cur in seen_:
                problems.append(f"{pid} ends up supporting itself (a loop)")
                break
            seen_.add(cur)
            cur = parent.get(cur)
    return problems


def repair_structure(raw: dict, statements: list[dict], speaker: str) -> tuple[dict, list[str]]:
    """After the retry: keep what is valid. Statements left over become single-statement points shown as
    'not placed' (never dropped); a gist that strays from its statements is replaced by the quotes."""
    by_n = {p["n"]: p for p in statements}
    own = {n for n, p in by_n.items() if same_name(p["by"], speaker)}
    own_text = " ".join(by_n[n]["quote"] for n in own)
    notes, used, points = [], set(), {}
    raw = raw if isinstance(raw, dict) else {}
    for p in raw.get("points") or []:
        pid = _pid((p or {}).get("id"))
        if not pid or pid in points:
            continue
        gist = (p.get("gist") or "").strip()
        if p.get("implied") or p.get("unstated"):
            if gist:
                ok, _ = faithful(gist, own_text)
                points[pid] = {"ns": [], "unstated": True, "gist": gist, "weak": ok < UNSTATED_MIN or len(gist.split()) > GIST_WORDS}
            continue
        ns = [n for n in _nums(p.get("statements")) if n in by_n and n not in used]
        if not ns:
            continue
        first = by_n[ns[0]]["by"]
        ns = [n for n in ns if same_name(by_n[n]["by"], first) or by_n[n]["by"] == first]
        used.update(ns)
        source = own_text if set(ns) <= own else " ".join(by_n[n]["quote"] for n in ns)
        changes = fidelity(gist, [by_n[n]["quote"] for n in ns]) if gist else []
        if changes:
            first = by_n[ns[0]]["quote"]
            gist = first if not fidelity(first, [by_n[n]["quote"] for n in ns]) else " … ".join(by_n[n]["quote"] for n in ns)
            notes.append(f"{pid}: gist {changes[0]}; replaced by the speaker's words")
        elif not gist or faithful(gist, source)[0] < GIST_MIN or len(gist.split()) > GIST_WORDS:
            notes.append(f"{pid}: gist replaced by the speaker's first statement")
            gist = by_n[ns[0]]["quote"]
        points[pid] = {"ns": ns, "unstated": False, "gist": gist}
    asides = []
    for a in raw.get("aside") or []:
        ns = [n for n in _nums((a or {}).get("statements")) if n in by_n and n not in used]
        used.update(ns)
        if ns:
            asides.append({"ns": ns, "why": str(a.get("why") or "").strip()})
    is_own = lambda pid: points[pid]["unstated"] or set(points[pid]["ns"]) <= own
    role, out = {}, {"conclusion": None, "supports": [], "objections": [], "answers": []}
    c = _pid(raw.get("conclusion"))
    if c in points and is_own(c):
        out["conclusion"], role[c] = c, "conclusion"
    # a point filed under two claims keeps the more specific one: the claim that sits under the other
    edges = {}
    for sup in raw.get("supports") or []:
        claim = _pid((sup or {}).get("claim"))
        for g in (sup or {}).get("groups") or []:
            for x in g if isinstance(g, list) else []:
                if _pid(x) and claim:
                    edges.setdefault(claim, set()).add(_pid(x))
    def below(a, b):                                   # is b somewhere under a?
        seen, todo = set(), [a]
        while todo:
            x = todo.pop()
            for y in edges.get(x, ()):
                if y == b:
                    return True
                if y not in seen:
                    seen.add(y); todo.append(y)
        return False
    parents = {}
    for claim, kids in edges.items():
        for x in kids:
            parents.setdefault(x, []).append(claim)
    home = {}
    for x, ps in parents.items():
        best = ps[0]
        for q in ps[1:]:
            if below(best, q) and not below(q, best):
                best = q
        home[x] = best
        if len(ps) > 1:
            notes.append(f"{x} was under {', '.join(ps)}; kept under {best}, the most specific")
    for s in raw.get("supports") or []:
        claim = _pid((s or {}).get("claim"))
        if claim not in points:
            continue
        groups = []
        for g in (s or {}).get("groups") or []:
            kept = [_pid(x) for x in (g if isinstance(g, list) else []) if _pid(x) in points and _pid(x) not in role
                    and is_own(_pid(x)) and _pid(x) != claim and home.get(_pid(x), claim) == claim]
            for x in kept:
                role[x] = "reason"
            if kept:
                groups.append(kept)
        if groups:
            out["supports"].append({"claim": claim, "groups": groups})
    for o in raw.get("objections") or []:
        pid, against = _pid((o or {}).get("point")), _pid((o or {}).get("against"))
        if pid in points and pid not in role and against in points:
            role[pid] = "objection"
            out["objections"].append({"point": pid, "against": against})
    objections = {o["point"] for o in out["objections"]}
    for a in raw.get("answers") or []:
        pid, target = _pid((a or {}).get("point")), _pid((a or {}).get("answers"))
        if pid in points and pid not in role and target in objections and is_own(pid):
            role[pid] = "answer"
            out["answers"].append({"point": pid, "answers": target})
    # an implied point must sum up at least two of the speaker's points (the conclusion: one) and keep to
    # their words; otherwise it goes, and its points move up to where it stood
    changed = True
    while changed:
        changed = False
        for pid in [p for p, pt in points.items() if pt["unstated"]]:
            sup = next((x for x in out["supports"] if x["claim"] == pid), None)
            kids = [x for g in (sup["groups"] if sup else []) for x in g]
            if pid == out["conclusion"] and kids and not points[pid].get("weak"):
                continue
            if pid != out["conclusion"] and len(kids) >= 2 and not points[pid].get("weak"):
                continue
            if pid == out["conclusion"]:
                if kids:
                    continue                       # a weak implied conclusion is kept: there is nothing to fall back to
                out["conclusion"] = None
            for x in out["supports"]:
                x["groups"] = [[y for z in g for y in ([*kids] if z == pid else [z])] for g in x["groups"]]
            if sup:
                out["supports"].remove(sup)
            role.pop(pid, None)
            del points[pid]
            notes.append(f"implied {pid} removed: it did not sum up enough of the speaker's points in their words")
            changed = True
            break
    for o in list(out["objections"]):                # objections to a removed point lose their place
        if o["against"] not in points:
            out["objections"].remove(o); role.pop(o["point"], None)
    live = {o["point"] for o in out["objections"]}
    for a in list(out["answers"]):
        if a["answers"] not in live:
            out["answers"].remove(a); role.pop(a["point"], None)
    for pid in [p for p, pt in points.items() if pt["unstated"] and p not in role and p != out["conclusion"]]:
        del points[pid]                                # an implied point with no place says nothing
        out["supports"] = [x for x in out["supports"] if x["claim"] != pid]
    if not out["conclusion"]:
        cand = [p for p in points if p not in role and is_own(p)] or [p for p in points if is_own(p)]
        if cand:
            out["conclusion"] = cand[0]
            role.setdefault(cand[0], "conclusion")
            notes.append(f"no valid conclusion; {cand[0]} used")
    # everything shown must hang from the conclusion; what does not is listed as not placed
    reach, todo = set(), [out["conclusion"]] if out["conclusion"] else []
    while todo:
        x = todo.pop()
        if x in reach:
            continue
        reach.add(x)
        todo += [y for sup in out["supports"] if sup["claim"] == x for g in sup["groups"] for y in g]
        todo += [o["point"] for o in out["objections"] if o["against"] == x]
        todo += [a["point"] for a in out["answers"] if a["answers"] == x]
    for pid in list(points):
        if pid in reach:
            continue
        role.pop(pid, None)
        if points[pid]["unstated"]:
            del points[pid]
    out["supports"] = [x for x in out["supports"] if x["claim"] in reach]
    out["objections"] = [o for o in out["objections"] if o["point"] in reach]
    out["answers"] = [a for a in out["answers"] if a["point"] in reach]
    k = max([int(p[1:]) for p in points] + [0])
    unplaced = []
    for pid in [p for p in points if p not in role]:
        unplaced.append(pid)
    for n in by_n:
        if n not in used:
            k += 1
            points[f"P{k}"] = {"ns": [n], "unstated": False, "gist": by_n[n]["quote"]}
            unplaced.append(f"P{k}")
    if unplaced:
        notes.append("not placed: " + ", ".join(unplaced))
    out.update(points=points, aside=asides, unplaced=unplaced)
    return out, notes


def stage2(passage: str, speaker: str, statements: list[dict], pdir: Path, agents: dict, retries: int = 1) -> dict:
    listing = "\n".join(f'{p["n"]}. [{p["by"]}] "{p["quote"]}"' for p in statements)
    raw, problems, tries = _with_retry(agents["structure"], pdir, "a2_structure",
                                       lambda r: check_structure(r, statements, speaker, passage), retries,
                                       passage=passage, speaker=speaker, statements=listing)
    st, notes = repair_structure(raw, statements, speaker)
    st["meta"] = {"model": agents["structure"].model, "attempts": tries, "problems_after_retry": problems,
                  "fixed_by_code": notes}
    return st


# ------------------------------------------------------------------ stage 3: the map file

def stage3(item: dict, speaker: str, statements: list[dict], st: dict) -> dict:
    passage = item["intervention"]
    by_n = {p["n"]: p for p in statements}
    nid = lambda pid: pid.lower()
    nodes = {}
    for pid, p in st["points"].items():
        quotes = []
        for n in p["ns"]:
            q = by_n[n]["quote"]
            i = passage.find(q)
            quotes.append({"n": n, "text": q, "span": [i, i + len(q)] if i >= 0 else None})
        by = by_n[p["ns"][0]]["by"] if p["ns"] else speaker
        nodes[nid(pid)] = {"id": nid(pid), "text": p["gist"], "quotes": quotes, "by": by,
                           "speaker": same_name(by, speaker),
                           "origin": p.get("origin") or ("unstated" if p["unstated"] else "speaker"),
                           **({"scheme": p["scheme"]} if p.get("scheme") else {}),
                           "groups": [], "objections": [], "answers": [], "role": "unplaced"}
    c = nid(st["conclusion"]) if st["conclusion"] else next(iter(nodes))
    nodes[c]["role"] = "conclusion"
    for s in st["supports"]:
        for g in s["groups"]:
            nodes[nid(s["claim"])]["groups"].append([nid(x) for x in g])
            for x in g:
                nodes[nid(x)]["role"] = "reason"
    for o in st["objections"]:
        nodes[nid(o["against"])]["objections"].append(nid(o["point"]))
        nodes[nid(o["point"])]["role"] = "objection"
    for a in st["answers"]:
        nodes[nid(a["answers"])]["answers"].append(nid(a["point"]))
        nodes[nid(a["point"])]["role"] = "answer"
    for p, w in (st.get("why") or {}).items():           # why a point was left out of the tree
        if p.lower() in nodes:
            nodes[p.lower()]["why"] = w
    statement_node = {str(q["n"]): n["id"] for n in nodes.values() for q in n["quotes"]}
    asides = [{"text": " … ".join(by_n[n]["quote"] for n in a["ns"]), "why": a["why"],
               "spans": [[passage.find(by_n[n]["quote"]), passage.find(by_n[n]["quote"]) + len(by_n[n]["quote"])]
                         for n in a["ns"] if passage.find(by_n[n]["quote"]) >= 0]} for a in st["aside"]]
    return {"id": item.get("intervention_id") or "passage", "speaker": speaker, "passage": passage,
            "roots": [{"id": c, "main": True}], "nodes": nodes, "statement_node": statement_node,
            "aside": asides, "unplaced": [nid(p) for p in st["unplaced"] if nid(p) != c],
            "suggestions": {"walton": [], "ai": []}, "matches": {"walton": {}, "ai": {}},
            "meta": {"built": time.strftime("%Y-%m-%d %H:%M:%S"), "structure": st.get("meta", {})}}


def build_map(item: dict, pdir: Path, agents: dict, walton: bool = True, ai: bool = False, retries: int = 1,
              structure: str = "speaker") -> dict:
    """All stages for one passage. Writes map.json in pdir and returns the map.
    structure="free": the AI groups the points (stage 2). structure="walton": the argument type's premises
    are the groups, and the AI only files each point under one (walton_structure.py)."""
    from . import walton as W, suggest_ai as AI, walton_structure as WS, speaker_structure as SS, guided as G
    from . import synth as SY, frame as FR, checked as CK
    pdir.mkdir(parents=True, exist_ok=True)
    passage = item["intervention"]
    speaker = name_of(split_passage(passage)[0])
    if structure in ("speaker", "code", "synth", "frame", "checked"):   # the speaker's connectives give the links
        if structure == "checked":                   # code lays out what the speaker marked; the AI only chooses (checked.py)
            speaker, statements, st = CK.stages12(passage, pdir, agents, retries)
        elif structure != "code":                      # the AI maps, bound by them (guided.py)
            speaker, statements, st = G.stages12(passage, pdir, agents, retries)
            if structure == "synth":                 # then the AI writes main premises over the boxes
                st = SY.synthesize(st, passage, speaker, pdir, agents, retries)
            elif structure == "frame":               # then the argument types supply them
                st = FR.fit(st, passage, speaker, pdir, agents, retries)
        else:                                        # code splits; the AI places only the rest (speaker_structure.py)
            speaker, statements, st = SS.stages12(passage, pdir, agents, retries)
        s1 = {"points": statements, "meta": {"split_by": "code"}}
        m = stage3(item, speaker, statements, st)
        for p, l in st["links"].items():
            if p.lower() in m["nodes"]:
                m["nodes"][p.lower()]["link"] = l
        if structure == "frame":                     # the checklist comes from the same argument types
            WS.add_frame(m, st)
            walton = False
            if "phrasing" in agents:
                W.smooth(m, pdir, agents["phrasing"])
            W.add_leads(m)
    else:
        s1 = stage1(passage, pdir, agents, retries)
    if structure in ("speaker", "code", "synth", "frame", "checked"):
        pass
    elif structure == "walton":
        st = WS.stage2w(passage, speaker, s1["points"], pdir, agents, retries)
        m = stage3(item, speaker, s1["points"], st)
        WS.add_frame(m, st)                       # the checklist comes from the same argument types
        walton = False
        if "phrasing" in agents:
            W.smooth(m, pdir, agents["phrasing"])
        W.add_leads(m)
    else:
        st = stage2(passage, speaker, s1["points"], pdir, agents, retries)
        m = stage3(item, speaker, s1["points"], st)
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
