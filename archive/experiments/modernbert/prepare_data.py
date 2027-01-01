"""Fix 2 for the classifiers: data for a leak-free version of Kanadan's ModernBERT classifier.

    python3 experiments/modernbert/prepare_data.py runs/cov_v1

train.jsonl  the human-labelled reference questions of every validation passage EXCEPT the first 30
             (our test passages: the 28 in runs/cov_v1 plus HOLT_94 and Helen__66), label 1 = Useful.
             The test set (data/test.json) is not touched.
score.jsonl  the writer's questions for our pools (sel_pool_written.json), to be scored after training.
Both go to runs/modernbert/ (not committed); upload them to the Colab notebook train_modernbert.ipynb."""
import json, sys
from pathlib import Path

run = Path(sys.argv[1])
d = json.load(open("data/validation.json"))
held_out = set(list(d)[:30]) | {p.name for p in run.iterdir() if p.is_dir()}
out = Path("runs/modernbert"); out.mkdir(parents=True, exist_ok=True)
n = u = 0
with open(out / "train.jsonl", "w") as f:
    for pid, v in d.items():
        if pid in held_out:
            continue
        for q in v["cqs"]:
            f.write(json.dumps({"passage": pid, "intervention": v["intervention"], "question": q["cq"],
                                "label": int(q["label"] == "Useful")}, ensure_ascii=False) + "\n")
            n += 1; u += q["label"] == "Useful"
m = 0
with open(out / "score.jsonl", "w") as f:
    for p in sorted(run.iterdir()):
        w = p / "sel_pool_written.json"
        if not w.exists():
            continue
        for r in json.loads(w.read_text())["pool"]:
            f.write(json.dumps({"passage": p.name, "target": r["target"], "intervention": d[p.name]["intervention"],
                                "question": r["question"]}, ensure_ascii=False) + "\n")
            m += 1
print(f"train.jsonl: {n} reference questions from {len(d) - len(held_out & set(d))} passages ({u/n:.0%} Useful); "
      f"none from the {len(held_out & set(d))} test passages")
print(f"score.jsonl: {m} pool questions to score")
print(f"Upload both from {out}/ to the Colab notebook experiments/modernbert/train_modernbert.ipynb")
