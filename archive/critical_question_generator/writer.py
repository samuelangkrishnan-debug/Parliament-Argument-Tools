"""Stage 4 of Sam's pipeline: the writer (design doc, 5 Dec; change 16).

One AI call ("questions" agent) turns Stage 3's targets into questions: the benchmark's 3, plus the
clarifications for the app. Each question gets a framing sentence. Code checks every question (a
single ask ending in "?", makes sense on its own, mostly the passage's or the target's own words);
one retry with the problems listed; a question still breaking a rule is kept but noted. If fewer
than 3 benchmark questions come out, the baseline prompt fills the gap (and says so).

Writes 4_questions.json in the format run.py turns into submission.json (bare questions, for
scoring) and framed.json (with framings, for the app), plus 4_questions.txt for reading.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

from .checks import check_question, normalize
from .stages import baseline_questions
from .structuring import _with_retry

BENCHMARK = 3
LABEL = {"dangling end": "NEEDED BUT NOT ARGUED", "not broken down": "STATED BUT NOT SUPPORTED",
         "stated claim": "STATED CLAIM",
         "unclear term": "UNCLEAR TERM", "unclear conclusion": "UNCLEAR CONCLUSION"}


# Words that tell the reader what to conclude instead of letting them examine the point.
LEADING = ("fallac", "emotional appeal", "rhetorical", "straw man", "strawman", "distraction", "merely",
           "simply an", "really just", "biased", "unsubstantiated", "flawed", "fails to", "fail to", "manipulat",
           "logically prove", "conflate", "caricature", "oversimplif")
MAX_WORDS = 30


def leading(q: str) -> list[str]:
    """The question should guide the reader to look, not tell them what the AI thinks."""
    probs = []
    hits = [w for w in LEADING if w in q.lower()]
    if hits:
        probs.append(f"tells the reader what to think ({', '.join(hits)}); ask openly instead")
    if len(q.split()) > MAX_WORDS:
        probs.append(f"too long ({len(q.split())} words); keep it under {MAX_WORDS} and plain")
    return probs


def describe(t: dict) -> str:
    kind = f" ({t['kind']})" if t.get("kind") else ""
    if t["type"] == "unclear term":
        head = f'[{t["id"]}] UNCLEAR TERM: "{t["text"]}" in "{t.get("quote", "")}"'
    else:
        head = f'[{t["id"]}] {LABEL.get(t["type"], t["type"].upper())}{kind}: "{t["text"]}"'
    lines = [head]
    for n in (t.get("context") or {}).get("needed_for") or []:
        said = f' (said: "{n["said"]}")' if n.get("said") else ""
        lines.append(f'     needed for: "{n["text"]}"{said}')
    if t.get("rules_out"):
        lines.append(f'     what it rules out: "{t["rules_out"]}"')
    if t.get("readings"):
        lines.append(f"     reading 1: {t['readings'][0]}")
        lines.append(f"     reading 2: {t['readings'][1]}")
    return "\n".join(lines)


def write_for(item: dict, pdir: Path, agents: dict, targets: list[dict], speaker: str, claim: str,
              label: str = "s4_questions", retries: int = 1) -> tuple[dict, list[str], int]:
    """One "questions" call for these targets; code checks each question; `retries` more tries.
    Returns ({target id: (problem count, question dict)} keeping each target's best version, notes, tries)."""
    passage = item["intervention"]
    by_id = {t["id"]: t for t in targets}
    best: dict[str, tuple[int, dict]] = {}
    if not targets:
        return best, [], 0

    def check(r):
        bad = []
        for q in r.get("questions") or []:
            if not isinstance(q, dict) or q.get("target") not in by_id:
                continue
            t = by_id[q["target"]]
            allowed = " ".join([passage, t.get("text", ""), t.get("rules_out", ""), *(t.get("readings") or [])])
            probs = check_question(str(q.get("question", "")), allowed, (speaker,)) + leading(str(q.get("question", "")))
            if q["target"] not in best or len(probs) < best[q["target"]][0]:
                best[q["target"]] = (len(probs), q)
            if probs:
                bad.append(f'[{q["target"]}] "{q.get("question", "")}": ' + "; ".join(probs))
        missing = [i for i in by_id if i not in best]
        return bad + [f"[{m}] no question written" for m in missing]

    raw, problems, tries = _with_retry(
        agents["questions"], pdir, label, check, retries, passage=passage, speaker=speaker, claim=claim,
        targets="\n".join(describe(t) for t in targets))
    return best, [f"kept with a rule problem after the retry: {p}" for p in problems], tries


def run_writer(item: dict, pdir: Path, agents: dict, retries: int = 1) -> dict:
    s1 = json.loads((pdir / "s1_trees.json").read_text())
    s3 = json.loads((pdir / "s3_chosen.json").read_text())
    passage, speaker = item["intervention"], s3["meta"]["speaker"]
    bench_ids = [t["id"] for t in s3["chosen"]]
    targets = list(s3["chosen"]) + [t for t in s3["clarify"] if t["id"] not in bench_ids]
    by_id = {t["id"]: t for t in targets}
    best, notes, tries = write_for(item, pdir, agents, targets, speaker,
                                   s1["trees"][0]["claim"]["text"] if s1["trees"] else "", retries=retries)

    def build(ids):
        out, seen = [], set()
        for i in ids:
            if i not in best:
                continue
            q = best[i][1]
            text = str(q.get("question", "")).strip()
            if not text or normalize(text) in seen:
                continue
            seen.add(normalize(text))
            framing = str(q.get("framing", "")).strip().rstrip(",;:")
            framing = framing.replace('.".', '."').replace(".”.", ".”")   # no full stop after a quoted one
            if framing and framing.rstrip('"”\'')[-1:] not in (".", "!", "?"):
                framing += "."
            t = by_id[i]
            out.append({"target": i, "type": t["type"], "kind": t.get("kind"), "at": t.get("at"),
                        "question": text, "framing": framing, "framed": f"{framing} {text}".strip()})
        return out

    questions = build(bench_ids)
    clarifications = build([t["id"] for t in s3["clarify"]])
    if len(questions) < BENCHMARK:
        notes.append(f"{len(questions)} question(s) from the pipeline; filled {BENCHMARK - len(questions)} from the baseline")
        questions += baseline_questions(passage, agents["baseline"], BENCHMARK - len(questions),
                                        [q["question"] for q in questions], pdir / "logs")

    out = {"questions": questions[:BENCHMARK], "clarifications": clarifications,
           "meta": {"agent": agents["questions"].name, "model": agents["questions"].model, "attempts": tries,
                    "notes": notes, "time": time.strftime("%Y-%m-%d %H:%M:%S")}}
    (pdir / "4_questions.json").write_text(json.dumps(out, indent=2, ensure_ascii=False))
    lines = [f"BENCHMARK QUESTIONS for {speaker}", ""]
    for q in out["questions"]:
        lines += [f"[{q.get('target') or 'baseline'}] {q.get('framing', '')}", f"   {q['question']}", ""]
    lines += ["CLARIFICATIONS (app)", ""]
    for q in clarifications:
        lines += [f"[{q['target']}] {q['framing']}", f"   {q['question']}", ""]
    if notes:
        lines += ["NOTES"] + [f"  {n}" for n in notes]
    (pdir / "4_questions.txt").write_text("\n".join(lines))
    return out
