"""Hand scoring, using the task's three labels (Useful / Unhelpful / Invalid).

The research is clear that LLMs can't be trusted to score questions, and the automatic metric
misses valid questions it can't match to a reference. So final numbers come from hand labels.

1. Export a blind labelling sheet from one or more runs (questions shuffled, run names hidden):
     python question_scoring/hand_score.py export runs/A/submission.json runs/B/submission.json --out sheet.csv
2. Open sheet.csv, fill the `label` column with Useful / Unhelpful / Invalid
   (guidelines: data/guidelines.pdf).
3. Score:
     python question_scoring/hand_score.py score sheet.csv
   Prints % Useful per run (the shared-task score; ELLIS Alicante's winning score was 67.6).
"""

import argparse
import csv
import json
import random
from collections import Counter, defaultdict
from pathlib import Path


def export(paths, out, seed=0):
    rows = []
    for p in paths:
        run = Path(p).parent.name
        sub = json.loads(Path(p).read_text())
        for iid, v in sub.items():
            if v["cqs"] == "Missing CQs":
                continue
            for q in v["cqs"]:
                rows.append({"run": run, "intervention_id": iid, "intervention": v["intervention"], "question": q["cq"]})
    random.Random(seed).shuffle(rows)
    rows.sort(key=lambda r: r["intervention_id"])  # keep one passage's questions together, order within shuffled
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["key", "intervention_id", "intervention", "question", "label"])
        w.writeheader()
        key = {}
        for i, r in enumerate(rows):
            w.writerow({"key": i, "intervention_id": r["intervention_id"], "intervention": r["intervention"],
                        "question": r["question"], "label": ""})
            key[i] = r["run"]
    Path(out).with_suffix(".key.json").write_text(json.dumps(key))
    print(f"Wrote {len(rows)} questions to {out} (run names hidden in {Path(out).with_suffix('.key.json')})")


def score(sheet):
    key = json.loads(Path(sheet).with_suffix(".key.json").read_text())
    by_run = defaultdict(Counter)
    with open(sheet) as f:
        for r in csv.DictReader(f):
            label = r["label"].strip().capitalize()
            if label:
                by_run[key[r["key"]]][label] += 1
    for run, c in sorted(by_run.items()):
        n = sum(c.values())
        print(f"{run}: {100 * c['Useful'] / n:.1f}% useful  (n={n}; Useful {c['Useful']}, "
              f"Unhelpful {c['Unhelpful']}, Invalid {c['Invalid']})")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    e = sp.add_parser("export")
    e.add_argument("submissions", nargs="+")
    e.add_argument("--out", default="sheet.csv")
    s = sp.add_parser("score")
    s.add_argument("sheet")
    a = ap.parse_args()
    export(a.submissions, a.out) if a.cmd == "export" else score(a.sheet)
