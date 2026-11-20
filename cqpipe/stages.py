"""The four stages. Each reads the previous stage's file and writes its own:

    <passage folder>/
        1_conclusion.json   conclusion agent : whose argument, and its conclusion (quoted)
        2_structure.json    structure agent  : the "why is this true?" tree, text only
        3_analysis.json     analyst agent    : every step checked for soundness / validity / definition
        4_questions.json    code + writer    : code ranks the open points, the writer writes questions
        logs/               the exact prompt each agent received, and its raw reply

You can edit any file by hand and rerun from the next stage (run.py --from-stage N).
Each stage retries its agent once if code finds a problem in the output.
"""

from __future__ import annotations

import json
import re
import time
from collections import Counter
from pathlib import Path

from .agents import Agent
from .checks import check_question, normalize, prune_structure, quote_in_passage, validate_structure
from .llm import LLMError
from .scoring import describe, flatten, leaves, outline, rank, set_weights, steps_text

STANDARD = (Path(__file__).resolve().parent.parent / "prompts" / "standard.md").read_text().strip()
FILES = {1: "1_conclusion.json", 2: "2_structure.json", 3: "3_analysis.json", 4: "4_questions.json"}


def read(pdir: Path, stage: int) -> dict:
    path = pdir / FILES[stage]
    if not path.exists():
        raise FileNotFoundError(f"{path} is missing: run stage {stage} first")
    return json.loads(path.read_text())


def write(pdir: Path, stage: int, data: dict) -> None:
    pdir.mkdir(parents=True, exist_ok=True)
    (pdir / FILES[stage]).write_text(json.dumps(data, indent=2, ensure_ascii=False))


def meta(agent: Agent, attempts: int, notes: list[str]) -> dict:
    return {"agent": agent.name, "model": agent.model, "attempts": attempts, "notes": notes,
            "time": time.strftime("%Y-%m-%d %H:%M:%S")}


# ============================================================ 1. conclusion


def stage1_conclusion(item: dict, pdir: Path, agents: dict, retries: int = 1) -> dict:
    """Stated conclusion: its quote must be in the passage.
    Unstated (inferred) conclusion: at least one of the sentences it is based on must be."""
    passage, agent, notes = item["intervention"], agents["conclusion"], []
    feedback, r = "", {}

    def problem(concl):
        if concl.get("inferred"):
            good = [b for b in concl.get("based_on") or [] if quote_in_passage(b, passage)]
            return None if good else "none of your 'based_on' sentences were found in the passage; copy them EXACTLY"
        q = concl.get("quote") or ""
        if q and quote_in_passage(q, passage):
            return None
        return (f'your conclusion quote "{q}" was not found in the passage. Copy it EXACTLY, or if the speaker '
                "never states it, set inferred to true and give the sentences it is based on")

    for attempt in range(retries + 1):
        r = agent.run(pdir / "logs", f"1_conclusion.try{attempt}", sample=attempt, passage=passage, feedback=feedback)
        issue = problem(r.get("conclusion") or {})
        if not issue:
            break
        feedback = f"Your previous answer had a problem: {issue}."

    concl = r.get("conclusion") or {}
    inferred = bool(concl.get("inferred"))
    based_on = [b for b in concl.get("based_on") or [] if quote_in_passage(b, passage)]
    quote = concl.get("quote") if not inferred and concl.get("quote") and quote_in_passage(concl["quote"], passage) else None
    if not inferred and quote is None:
        notes.append("conclusion quote could not be verified; treating the conclusion as inferred")
        inferred = True
    out = {
        "speaker": r.get("speaker") or first_speaker(passage),
        "addressing": r.get("addressing"),
        "is_questioner": bool(r.get("is_questioner", False)),
        "argumentative": bool(r.get("argumentative", True)),
        "conclusion": {"text": concl.get("text") or quote or "", "inferred": inferred, "quote": quote,
                       "based_on": based_on},
        "meta": meta(agent, attempt + 1, notes),
    }
    write(pdir, 1, out)
    return out


# ============================================================ 2. structure


def stage2_structure(item: dict, pdir: Path, agents: dict, retries: int = 1) -> dict:
    passage, agent, notes = item["intervention"], agents["structure"], []
    c = read(pdir, 1)
    concl = c["conclusion"]
    inferred = bool(concl.get("inferred"))
    conclusion = concl["text"] if inferred else (concl["quote"] or concl["text"])
    note = (" (the speaker never states this outright; it is inferred from: "
            + "; ".join(f'"{b}"' for b in concl.get("based_on", [])) + ")") if inferred else ""
    feedback, raw, problems = "", {}, ["not run"]
    for attempt in range(retries + 1):
        raw = agent.run(pdir / "logs", f"2_structure.try{attempt}", sample=attempt, passage=passage,
                        speaker=c["speaker"], conclusion=conclusion, conclusion_note=note, feedback=feedback)
        nodes = [n for n in raw.get("nodes", []) if isinstance(n, dict)]
        n1 = next((n for n in nodes if n.get("id") == "n1"), None)
        if n1 is None:
            n1 = {"id": "n1"}
            raw["nodes"] = [n1] + nodes
        n1["text"] = concl["text"] or n1.get("text")  # n1 is fixed by stage 1
        n1["quote"] = None if inferred else concl["quote"]
        raw, problems = validate_structure(raw, passage, n1_inferred=inferred)
        if not problems:
            break
        feedback = "Your previous structure had these problems. Fix them and return the whole structure:\n- " + \
                   "\n- ".join(problems[:10])
    if problems:
        notes.append(f"{len(problems)} problem(s) left after retry, so bad parts were removed: {problems[:3]}")
        raw = prune_structure(raw, passage, n1_inferred=inferred)
    if not raw["nodes"]:
        notes.append("no usable structure; using the conclusion as a bare assertion")
        raw = {"nodes": [{"id": "n1", "text": concl["text"], "quote": concl["quote"]}], "steps": []}
    for n in raw["nodes"]:
        n["inferred"] = bool(n["id"] == "n1" and inferred)
    out = {"speaker": c["speaker"], **raw}
    set_weights(out)
    out["meta"] = meta(agent, attempt + 1, notes)
    write(pdir, 2, out)
    return out


# ============================================================ 3. analyst


def check_analysis(r: dict, structure: dict) -> tuple[list[dict], list[str]]:
    """Keep the analyst's items that refer to real steps and nodes; list what is wrong or missing."""
    nodes = {n["id"] for n in structure["nodes"]}
    steps = {s["id"]: s for s in structure["steps"]}
    problems, items = [], []
    for it in r.get("items", []):
        if not isinstance(it, dict):
            continue
        k, sid = it.get("kind"), it.get("step")
        if k not in ("soundness", "validity", "definition"):
            problems.append(f"item {it.get('id')}: unknown kind '{k}'")
            continue
        if sid not in steps:
            problems.append(f"item {it.get('id')}: unknown step '{sid}'")
            continue
        if k != "validity" and it.get("node") not in nodes:
            problems.append(f"item {it.get('id')}: {k} item needs a valid 'node'")
            continue
        if k == "validity" and not steps[sid]["reasons"]:
            continue
        if k == "definition" and not it.get("term"):
            problems.append(f"item {it.get('id')}: definition item needs a 'term'")
            continue
        it["status"] = it.get("status") if it.get("status") in ("assumable", "contested", "unclear") else "unclear"
        it["importance"] = clamp_importance(it.get("importance"))
        for sub in walk_subs(it):
            sub["importance"] = clamp_importance(sub.get("importance"), default=it["importance"])
        items.append(it)

    ids = [it.get("id") for it in items]
    for i, it in enumerate(items):  # make ids unique and same_as valid
        if not it.get("id") or ids.count(it["id"]) > 1:
            it["id"] = f"a{i + 1}"
    kinds = {it["id"]: it["kind"] for it in items}
    for it in items:
        if it.get("same_as") and kinds.get(it["same_as"]) != it["kind"]:
            it["same_as"] = None

    covered_v = {it["step"] for it in items if it["kind"] == "validity"}
    covered_s = {it["node"] for it in items if it["kind"] == "soundness"}
    for s in structure["steps"]:
        if s["reasons"] and s["id"] not in covered_v:
            problems.append(f"step {s['id']} has no validity check")
    for leaf in leaves(structure):
        if leaf not in covered_s and (leaf != "n1" or not structure["steps"]):
            problems.append(f"reason {leaf} has no soundness check")
    return items, problems


def clamp_importance(v, default: int = 2) -> int:
    try:
        return min(3, max(1, int(v)))
    except (TypeError, ValueError):
        return default


def walk_subs(it: dict):
    for sub in it.get("sub_premises") or []:
        if isinstance(sub, dict):
            yield sub
            yield from walk_subs(sub)


def stage3_analyst(item: dict, pdir: Path, agents: dict, votes: int = 1, retries: int = 1) -> dict:
    passage, agent, notes = item["intervention"], agents["analyst"], []
    st = read(pdir, 2)
    if not st["steps"]:  # a bare assertion: give the analyst a step to check the conclusion's soundness
        st["steps"] = [{"id": "s1", "claim": "n1", "reasons": [], "link": "linked"}]
    vars = dict(passage=passage, speaker=st["speaker"], outline=outline(st), steps=steps_text(st), standard=STANDARD)

    runs = []
    for v in range(votes):
        feedback, items, problems = "", [], ["not run"]
        temperature = None if votes == 1 else 0.7
        for attempt in range(retries + 1):
            try:
                r = agent.run(pdir / "logs", f"3_analyst.vote{v}.try{attempt}", sample=v * 10 + attempt,
                              temperature=temperature, feedback=feedback, **vars)
            except LLMError as e:
                notes.append(f"vote {v}: {e}")
                break
            items, problems = check_analysis(r, st)
            if not problems:
                break
            feedback = "Your previous answer had these problems. Fix them and return ALL items again:\n- " + \
                       "\n- ".join(problems[:10])
        if problems and items:
            notes.append(f"vote {v}: kept {len(items)} valid item(s); unresolved: {problems[:3]}")
        if items:
            runs.append(items)

    items = runs[0] if len(runs) == 1 else merge_votes(runs)
    out = {"items": items, "votes": len(runs), "meta": meta(agent, len(runs), notes)}
    write(pdir, 3, out)
    return out


def merge_votes(runs: list[list[dict]]) -> list[dict]:
    """Several analyst runs -> one list. Items are matched by (kind, step, node, term); the status is
    the majority; confidence = share of runs saying contested (unclear counts half). A definition
    that a run did not flag counts as an 'assumable' vote from that run."""
    def key(it):
        return (it["kind"], it["step"], it.get("node"), normalize(it.get("term") or ""))

    table: dict[tuple, list[dict]] = {}
    for items in runs:
        for it in items:
            table.setdefault(key(it), []).append(it)
    merged = []
    for k, its in table.items():
        statuses = [it["status"] for it in its]
        if k[0] == "definition":
            statuses += ["assumable"] * (len(runs) - len(its))
        c = Counter(statuses)
        top = c.most_common()
        status = "unclear" if len(top) > 1 and top[0][1] == top[1][1] else top[0][0]
        base = dict(next((it for it in its if it["status"] == status), its[0]))
        base["status"] = status
        base["confidence"] = round((c["contested"] + 0.5 * c["unclear"]) / len(statuses), 3)
        base["importance"] = round(sum(it.get("importance", 2) for it in its) / len(its))
        base["votes"] = statuses
        merged.append(base)
    for i, it in enumerate(merged, 1):
        it["id"] = f"a{i}"
        it["same_as"] = None  # ids differ between runs; the word-overlap backstop handles duplicates
    return merged


# ============================================================ 4. rank + write


def stage4_writer(item: dict, pdir: Path, agents: dict, n: int = 3, max_depth: int = 2, retries: int = 1) -> dict:
    passage, agent, notes = item["intervention"], agents["writer"], []
    c, st, an = read(pdir, 1), read(pdir, 2), read(pdir, 3)
    if not st["steps"]:
        st["steps"] = [{"id": "s1", "claim": "n1", "reasons": [], "link": "linked"}]

    points = flatten(an, st, max_depth=max_depth)
    chosen, ranking = rank(points, n=n)
    names = tuple(x for x in (c["speaker"], c.get("addressing")) if x)

    best: dict[str, tuple[int, dict]] = {}
    attempt = -1
    if chosen:
        listing = "\n".join(describe(p, st) for p in chosen)
        feedback = ""
        for attempt in range(retries + 1):
            r = agent.run(pdir / "logs", f"4_writer.try{attempt}", sample=attempt, passage=passage,
                          speaker=c["speaker"], points=listing, feedback=feedback)
            bad = []
            for q in r.get("questions", []):
                if not isinstance(q, dict) or q.get("point") not in {p["id"] for p in chosen}:
                    continue
                probs = check_question(q.get("question", ""), passage, names)
                if q["point"] not in best or len(probs) < best[q["point"]][0]:
                    best[q["point"]] = (len(probs), q)
                if probs:
                    bad.append(f"[{q['point']}] \"{q.get('question', '')}\": " + "; ".join(probs))
            missing = [p["id"] for p in chosen if p["id"] not in best]
            if not bad and not missing:
                break
            feedback = "Fix these problems and return ALL questions again:\n- " + \
                       "\n- ".join(bad + [f"[{m}] no question written" for m in missing])

    questions, seen = [], set()
    for p in chosen:
        if p["id"] not in best:
            continue
        nprob, q = best[p["id"]]
        text = q.get("question", "").strip()
        if not text or normalize(text) in seen:
            continue
        seen.add(normalize(text))
        if nprob:
            notes.append(f"{p['id']}: question kept with {nprob} rule problem(s) after retry")
        framing = q.get("framing", "").strip().rstrip(",;:")
        if framing and framing[-1] not in ".!?":
            framing += "."
        questions.append({"point": p["id"], "kind": p["kind"], "question": text, "framing": framing,
                          "framed": f"{framing} {text}".strip()})

    if len(questions) < n:
        notes.append(f"{len(questions)} question(s) from the analysis; filled {n - len(questions)} from the baseline")
        questions += baseline_questions(passage, agents["baseline"], n - len(questions),
                                        [q["question"] for q in questions], pdir / "logs")

    out = {"questions": questions[:n],
           "chosen": [p["id"] for p in chosen],
           "ranking": [{k: p[k] for k in ("id", "kind", "text", "term", "warrant", "inferred", "depth", "load",
                                          "importance", "confidence", "rank_score", "group", "why")} for p in ranking],
           "meta": {**meta(agent, attempt + 1, notes), "rejected_or_settled": [
               {k: p[k] for k in ("id", "kind", "text", "status", "why")} for p in points if p["status"] != "contested"]}}
    write(pdir, 4, out)
    return out


# ============================================================ baseline


def baseline_questions(passage: str, agent: Agent, n: int, avoid: list[str], log_dir: Path | None) -> list[dict]:
    avoid_txt = ("Do not repeat or rephrase these questions, which have already been asked:\n- " + "\n- ".join(avoid)
                 if avoid else "")
    try:
        r = agent.run(log_dir, "baseline", passage=passage, n=n, avoid=avoid_txt)
    except LLMError:
        return []
    seen, out = {normalize(a) for a in avoid}, []
    for q in r.get("questions", []):
        q = str(q.get("question", "") if isinstance(q, dict) else q).strip()
        if q and normalize(q) not in seen:
            seen.add(normalize(q))
            out.append({"point": None, "kind": "baseline", "question": q, "framing": "", "framed": q})
    return out[:n]


def run_baseline(item: dict, pdir: Path, agents: dict, n: int = 3) -> dict:
    qs = baseline_questions(item["intervention"], agents["baseline"], n, [], pdir / "logs")
    out = {"questions": qs, "chosen": [], "ranking": [], "meta": meta(agents["baseline"], 1, ["baseline mode"])}
    write(pdir, 4, out)
    return out


def first_speaker(passage: str) -> str:
    m = re.match(r"\s*([^:\n]{1,40}):", passage)
    return m.group(1).strip() if m else "the speaker"
