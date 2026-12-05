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
LABEL = {"dangling end": "NEEDED BUT NOT ARGUED", "not broken down": "NEEDED BUT NOT ARGUED",
         "unclear term": "UNCLEAR TERM", "unclear conclusion": "UNCLEAR CONCLUSION"}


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
    if t.get("readings"):
        lines.append(f"     reading 1: {t['readings'][0]}")
        lines.append(f"     reading 2: {t['readings'][1]}")
    return "\n".join(lines)


def run_writer(item: dict, pdir: Path, agents: dict, retries: int = 1) -> dict:
    s1 = json.loads((pdir / "s1_trees.json").read_text())
    s3 = json.loads((pdir / "s3_chosen.json").read_text())
    passage, speaker = item["intervention"], s3["meta"]["speaker"]
    bench_ids = [t["id"] for t in s3["chosen"]]
    targets = list(s3["chosen"]) + [t for t in s3["clarify"] if t["id"] not in bench_ids]
    by_id = {t["id"]: t for t in targets}
    notes = []

    best: dict[str, tuple[int, dict]] = {}
    tries = 0
    if targets:
        def check(r):
            bad = []
            for q in r.get("questions") or []:
                if not isinstance(q, dict) or q.get("target") not in by_id:
                    continue
                t = by_id[q["target"]]
                allowed = " ".join([passage, t.get("text", ""), *(t.get("readings") or [])])
                probs = check_question(str(q.get("question", "")), allowed, (speaker,))
                if q["target"] not in best or len(probs) < best[q["target"]][0]:
                    best[q["target"]] = (len(probs), q)
                if probs:
                    bad.append(f'[{q["target"]}] "{q.get("question", "")}": ' + "; ".join(probs))
            missing = [i for i in by_id if i not in best]
            return bad + [f"[{m}] no question written" for m in missing]

        raw, problems, tries = _with_retry(
            agents["questions"], pdir, "s4_questions", check, retries, passage=passage, speaker=speaker,
            claim=s1["trees"][0]["claim"]["text"] if s1["trees"] else "",
            targets="\n".join(describe(t) for t in targets))
        notes += [f"kept with a rule problem after the retry: {p}" for p in problems]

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
            if framing and framing[-1] not in ".!?":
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
