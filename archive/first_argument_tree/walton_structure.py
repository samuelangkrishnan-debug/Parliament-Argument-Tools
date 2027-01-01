"""Stage 2, Walton version: the argument type decides the grouping.

The AI picks the argument type of the conclusion (from the same compendium as the checklist), fills its
slots with the speaker's words, and files each of the speaker's points under the premise it helps to
establish (or names the point that states a premise). A premise with points under it becomes a box in the
tree, worded by the type's own template; a premise nobody argues becomes a checklist suggestion (shown only
when the Checklist switch is on). A premise can have its own type, at most two levels down. Points that fit
no premise hang under the conclusion as their own group, so nothing is dropped.

The result has the same shape as core.stage2's, so stage 3 and the page work unchanged.
"""
from __future__ import annotations

from pathlib import Path

from critical_question_generator.structuring import _with_retry, same_name

from .core import GIST_MIN, GIST_WORDS, JOINERS, _nums, _pid, faithful, fidelity
from .walton import catalogue, describe, library

MAX_DEPTH = 2


def _frames(frame, depth=0):
    """Every (frame, depth) in a nested frame."""
    if not isinstance(frame, dict):
        return
    yield frame, depth
    for pr in frame.get("premises") or []:
        if isinstance(pr, dict) and isinstance(pr.get("frame"), dict):
            yield from _frames(pr["frame"], depth + 1)


def check(raw: dict, statements: list[dict], speaker: str) -> list[str]:
    if not isinstance(raw, dict):
        return ["the answer is not a JSON object"]
    lib = library()["schemes"]
    by_n = {p["n"]: p for p in statements}
    own = {n for n, p in by_n.items() if same_name(p["by"], speaker)}
    own_text = " ".join(by_n[n]["quote"] for n in own)
    problems, seen, points = [], {}, {}
    for p in raw.get("points") or []:
        pid = _pid((p or {}).get("id"))
        if not pid or pid in points:
            problems.append(f"point id {p.get('id')!r} is missing, malformed or used twice; use P1, P2, ...")
            continue
        ns, gist = _nums(p.get("statements")), (p.get("gist") or "").strip()
        points[pid] = ns
        for n in ns:
            if n not in by_n:
                problems.append(f"{pid} has statement {n!r}, which does not exist")
            elif n in seen:
                problems.append(f"statement {n} is in both {seen[n]} and {pid}")
            else:
                seen[n] = pid
        if not ns:
            problems.append(f"{pid} has no statements; every point here is made of the speaker's statements")
            continue
        if not gist or len(gist.split()) > GIST_WORDS:
            problems.append(f"{pid} needs a gist of at most 25 words")
            continue
        if len({by_n[n]["by"].lower() for n in ns if n in by_n}) > 1:
            problems.append(f"{pid} mixes two people's statements")
        ok, new = faithful(gist, own_text if set(ns) <= own else " ".join(by_n[n]["quote"] for n in ns if n in by_n))
        if ok < GIST_MIN:
            problems.append(f"{pid}'s gist uses words the speaker did not ({', '.join(new)})")
        if JOINERS.search(gist):
            problems.append(f"{pid}'s gist joins a claim and its reason; make the reason its own point")
        for f in fidelity(gist, [by_n[n]["quote"] for n in ns if n in by_n]):
            problems.append(f"{pid}'s gist {f}; keep the speaker's claim exactly as strong as they made it")
    for a in raw.get("aside") or []:
        for n in _nums((a or {}).get("statements")):
            if n in seen:
                problems.append(f"statement {n} is both in {seen[n]} and an aside")
            seen[n] = "an aside"
    missing = [n for n in by_n if n not in seen]
    if missing:
        problems.append("these statements are in no point or aside: " + ", ".join(map(str, missing)))

    is_own = lambda pid: pid in points and points[pid] and set(points[pid]) <= own
    used = {}

    def place(pid, where, need_own=True):
        if pid not in points:
            problems.append(f"{where} names {pid!r}, which is not a point")
        elif pid in used:
            problems.append(f"{pid} is placed twice ({used[pid]} and {where}); place each point once")
        else:
            used[pid] = where
            if need_own and not is_own(pid):
                problems.append(f"{pid} is not {speaker}'s; another person's point can only be an objection")

    c = _pid(raw.get("conclusion"))
    place(c, "the conclusion")
    frame = raw.get("frame")
    if not isinstance(frame, dict):
        problems.append('"frame" is missing: give the conclusion an argument type')
    for fr, depth in _frames(frame):
        sid = fr.get("scheme")
        if depth > MAX_DEPTH:
            problems.append(f"frames go at most {MAX_DEPTH} levels down")
            continue
        if sid not in lib:
            problems.append(f"argument type {sid!r} is not in the list; use an exact id")
            continue
        slots = lib[sid].get("variables") or []
        b = fr.get("bindings") or {}
        empty = [v for v in slots if not str(b.get(v) or "").strip()]
        if empty:
            problems.append(f"{sid}: fill every slot with words from the passage; empty: {', '.join(empty)}")
        k, nums = len(lib[sid].get("premises") or []), []
        for pr in fr.get("premises") or []:
            i = (pr or {}).get("i")
            if not isinstance(i, int) or not 1 <= i <= k or i in nums:
                problems.append(f"{sid}: premise {i!r} does not exist or is listed twice (it has {k})")
                continue
            nums.append(i)
            if pr.get("stated_by"):
                place(_pid(pr["stated_by"]), f"{sid} premise {i} (stated_by)")
            for x in pr.get("points") or []:
                place(_pid(x), f"under {sid} premise {i}")
            if len(pr.get("points") or []) > 3 and not pr.get("frame"):
                problems.append(f"{sid} premise {i} has {len(pr['points'])} points straight under it; organise them: "
                                "put each point that supports another point under that point (\"supports\"), or give "
                                "the premise its own argument type")
    for x in raw.get("unfitted") or []:
        place(_pid(x), "unfitted")
    for sup in raw.get("supports") or []:
        claim = _pid((sup or {}).get("claim"))
        if claim not in points:
            problems.append(f"supports: {sup.get('claim')!r} is not a point")
            continue
        for x in (sup or {}).get("points") or []:
            place(_pid(x), f"under {claim}")
    objections = set()
    for o in raw.get("objections") or []:
        pid, against = _pid((o or {}).get("point")), _pid((o or {}).get("against"))
        place(pid, "an objection", need_own=False)
        objections.add(pid)
        if against not in points:
            problems.append(f"objection {pid}: 'against' {o.get('against')!r} is not a point")
    for a in raw.get("answers") or []:
        pid, target = _pid((a or {}).get("point")), _pid((a or {}).get("answers"))
        place(pid, "an answer")
        if target not in objections:
            problems.append(f"answer {pid}: 'answers' {a.get('answers')!r} is not an objection")
    loose = [p for p in points if p not in used]
    if loose:
        problems.append("these points are placed nowhere; file each under a premise, or as unfitted, an objection "
                        "or an answer: " + ", ".join(loose))
    return problems


def build(raw: dict, statements: list[dict], speaker: str) -> tuple[dict, list[str]]:
    """Keep what is valid; turn the argument types into boxes (premises with points) and checklist items
    (premises without). Returns a core.stage2-shaped structure plus 'frames' for the checklist."""
    lib = library()["schemes"]
    by_n = {p["n"]: p for p in statements}
    own = {n for n, p in by_n.items() if same_name(p["by"], speaker)}
    own_text = " ".join(by_n[n]["quote"] for n in own)
    notes, used, points = [], set(), {}
    raw = raw if isinstance(raw, dict) else {}
    for p in raw.get("points") or []:
        pid = _pid((p or {}).get("id"))
        ns = [n for n in _nums((p or {}).get("statements")) if n in by_n and n not in used]
        if not pid or pid in points or not ns:
            continue
        first = by_n[ns[0]]["by"]
        ns = [n for n in ns if by_n[n]["by"] == first]
        used.update(ns)
        quotes = [by_n[n]["quote"] for n in ns]
        gist = (p.get("gist") or "").strip()
        source = own_text if set(ns) <= own else " ".join(quotes)
        if not gist or fidelity(gist, quotes) or faithful(gist, source)[0] < GIST_MIN or len(gist.split()) > GIST_WORDS:
            gist = quotes[0] if not fidelity(quotes[0], quotes) else " … ".join(quotes)
            notes.append(f"{pid}: gist replaced by the speaker's words")
        points[pid] = {"ns": ns, "unstated": False, "gist": gist}
    asides = []
    for a in raw.get("aside") or []:
        ns = [n for n in _nums((a or {}).get("statements")) if n in by_n and n not in used]
        used.update(ns)
        if ns:
            asides.append({"ns": ns, "why": str(a.get("why") or "").strip()})
    is_own = lambda pid: pid in points and set(points[pid]["ns"]) <= own
    placed = set()

    def take(pid):
        pid = _pid(pid)
        if pid in points and pid not in placed and is_own(pid):
            placed.add(pid)
            return pid
        return None

    out = {"conclusion": take(raw.get("conclusion")), "supports": [], "objections": [], "answers": [], "frames": []}
    if not out["conclusion"]:
        cand = [p for p in points if is_own(p)]
        if not cand:
            raise ValueError("no point of the speaker's to start from")
        out["conclusion"] = take(cand[0])
        notes.append(f"no valid conclusion; {cand[0]} used")
    under = {}                                         # points the speaker offers for another point
    for sup in raw.get("supports") or []:
        claim = _pid((sup or {}).get("claim"))
        if claim in points:
            under.setdefault(claim, []).extend(_pid(x) for x in (sup or {}).get("points") or [])
    def hang(pid):
        kids = [x for x in (take(y) for y in under.get(pid, [])) if x]
        for x in kids:
            hang(x)
        if kids:
            out["supports"].append({"claim": pid, "groups": [kids]})
    reserved = {x for xs in under.values() for x in xs}   # these hang under a point, not a premise
    k = [0]

    def lay(frame, claim, depth):
        """The premises of claim's argument type: boxes where argued, checklist items where not."""
        sid = (frame or {}).get("scheme")
        if sid not in lib or depth > MAX_DEPTH:
            return []
        b = {v: str(x).strip() for v, x in ((frame.get("bindings") or {}).items()) if str(x or "").strip()}
        d = describe(sid, b)
        rec = {"claim": claim, "id": sid, "title": d["title"], "bindings": b, "missing": [], "stated": [],
               "assumptions": d["assumptions"], "exceptions": d["exceptions"]}
        group, given = [], {}
        for pr in frame.get("premises") or []:
            if isinstance(pr, dict) and isinstance(pr.get("i"), int) and 1 <= pr["i"] <= len(d["premises"]):
                given.setdefault(pr["i"], pr)
        for i, text in enumerate(d["premises"], 1):
            pr = given.get(i, {})
            node = take(pr.get("stated_by")) if pr.get("stated_by") else None
            kids = [x for x in (take(y) for y in pr.get("points") or [] if _pid(y) not in reserved) if x]
            sub = pr.get("frame") if isinstance(pr.get("frame"), dict) else None
            if node:
                rec["stated"].append({"point": node, "premise": text})
            elif kids or sub:
                k[0] += 1
                node = f"S{k[0]}"
                points[node] = {"ns": [], "unstated": True, "gist": text, "origin": "scheme", "scheme": d["title"]}
            else:
                rec["missing"].append(text)
                continue
            group.append(node)
            below = (lay(sub, node, depth + 1) if sub else []) + kids
            if below:
                out["supports"].append({"claim": node, "groups": [below]})
        out["frames"].append(rec)
        return group

    top = lay(raw.get("frame"), out["conclusion"], 0)
    extra = [x for x in (take(y) for y in raw.get("unfitted") or []) if x]
    for pid in list(placed):
        if not pid.startswith("S"):
            hang(pid)
    left = [x for x in (take(y) for y in reserved) if x]         # their point had no place: keep them
    if left:
        extra += left
        notes.append("filed under a point with no place, kept as unfitted: " + ", ".join(left))
    groups = [g for g in (top, extra) if g]
    if groups:
        out["supports"].append({"claim": out["conclusion"], "groups": groups})
    if not top:
        notes.append("no usable argument type for the conclusion")
    for o in raw.get("objections") or []:
        pid, against = _pid((o or {}).get("point")), _pid((o or {}).get("against"))
        if pid in points and pid not in placed and against in placed:
            placed.add(pid)
            out["objections"].append({"point": pid, "against": against})
    live = {o["point"] for o in out["objections"]}
    for a in raw.get("answers") or []:
        pid, target = _pid((a or {}).get("point")), _pid((a or {}).get("answers"))
        if target in live and take(pid):
            out["answers"].append({"point": pid, "answers": target})
    kk = max([int(p[1:]) for p in points if p.startswith("P")] + [0])
    unplaced = [p for p in points if p not in placed and not p.startswith("S")]
    for n in by_n:
        if n not in used:
            kk += 1
            points[f"P{kk}"] = {"ns": [n], "unstated": False, "gist": by_n[n]["quote"]}
            unplaced.append(f"P{kk}")
    if unplaced:
        notes.append("not placed: " + ", ".join(unplaced))
    out.update(points=points, aside=asides, unplaced=unplaced)
    return out, notes


def stage2w(passage: str, speaker: str, statements: list[dict], pdir: Path, agents: dict, retries: int = 1) -> dict:
    listing = "\n".join(f'{p["n"]}. [{p["by"]}] "{p["quote"]}"' for p in statements)
    raw, problems, tries = _with_retry(agents["structure_walton"], pdir, "a2_structure_walton",
                                       lambda r: check(r, statements, speaker), retries,
                                       passage=passage, speaker=speaker, statements=listing, catalogue=catalogue())
    st, notes = build(raw, statements, speaker)
    st["meta"] = {"model": agents["structure_walton"].model, "attempts": tries, "problems_after_retry": problems,
                  "fixed_by_code": notes, "structure": "walton"}
    return st


def add_frame(m: dict, st: dict) -> None:
    """The checklist from the same argument types: unargued premises, the type's questions, and which of
    the speaker's points state a premise."""
    nid = lambda pid: pid.lower()
    m["schemes"], m["suggestions"]["walton"], m["matches"]["walton"] = {}, [], {}
    for rec in st["frames"]:
        c = nid(rec["claim"])
        m["schemes"][c] = {"id": rec["id"], "title": rec["title"], "bindings": rec["bindings"]}
        for s in rec["stated"]:
            m["matches"]["walton"].setdefault(nid(s["point"]), []).append({"claim": c, "premise": s["premise"], "scheme": rec["title"]})
            if nid(s["point"]) in m["nodes"]:
                m["nodes"][nid(s["point"])]["states"] = {"premise": s["premise"], "scheme": rec["title"]}
        for j, text in enumerate(rec["missing"], 1):
            m["suggestions"]["walton"].append({"id": f"w-{c}-m{j}", "kind": "walton", "role": "premise", "parent": c,
                                               "text": text, "scheme": rec["title"]})
        for j, text in enumerate(rec["assumptions"], 1):
            m["suggestions"]["walton"].append({"id": f"w-{c}-a{j}", "kind": "walton", "role": "question", "parent": c,
                                               "text": text, "lead": "Is it true that", "scheme": rec["title"]})
        for j, text in enumerate(rec["exceptions"], 1):
            m["suggestions"]["walton"].append({"id": f"w-{c}-e{j}", "kind": "walton", "role": "question", "parent": c,
                                               "text": text, "lead": "Could it be that", "scheme": rec["title"]})
    m["meta"]["structure"]["frames"] = [{"claim": nid(r["claim"]), "type": r["title"]} for r in st["frames"]]
