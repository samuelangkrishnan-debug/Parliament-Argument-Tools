"""Bring the Colab notebook's scores back: writes sel_modernbert_w.json in each passage folder (top 3
by P(Useful), ties broken by share), so select_eval.py --written and combiner.py can use them.

    python3 experiments/modernbert/import_scores.py runs/cov_v1 ~/Downloads/modernbert_scores.json"""
import json, sys, collections
from pathlib import Path

run, scores = Path(sys.argv[1]), json.load(open(sys.argv[2]))
by = collections.defaultdict(dict)
for s in scores["scores"]:
    by[s["passage"]][s["target"]] = s["p_useful"]
for pid, sc in by.items():
    pool = json.loads((run / pid / "sel_pool_written.json").read_text())["pool"]
    order = sorted(pool, key=lambda p: (-sc.get(p["target"], 0), -p["share"]))
    (run / pid / "sel_modernbert_w.json").write_text(json.dumps({
        "picks": [p["target"] for p in order[:3]],
        "detail": [{"target": p["target"], "p_useful": round(sc.get(p["target"], 0), 4), "question": p["question"]} for p in order],
        "meta": {"note": "ModernBERT-base fine-tuned on validation passages outside the test set (leak-free)",
                 "check": scores.get("check")}}, indent=2, ensure_ascii=False))
print(f"wrote sel_modernbert_w.json for {len(by)} passages; held-out check from training: {scores.get('check')}")
