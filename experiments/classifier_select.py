"""Selector (2): classifiers that score each written pool question as Useful or not, and pick the top 3.
Runs on Sam's machine (needs torch + transformers >= 4.48 + sentence-transformers + scikit-learn).
No Gemini requests.

    python3 experiments/classifier_select.py runs/cov_v1 kanadan   # MidhunKanadan/ModernBERT-CritiQ
    python3 experiments/classifier_select.py runs/cov_v1 ours      # trained here, in seconds
    add --written to score the writer's real questions instead (saved as sel_kanadan_w / sel_ours_w)

kanadan: Kanadan's published ModernBERT classifier (Useful vs Non-Useful; input = intervention +
  question). CAUTION: the Webis 2025 paper says it was fine-tuned on the CQs-Gen validation set (or an
  augmented version), and our test passages come from that set, so its score here may be inflated.
ours: a small classifier trained only on validation passages NOT in the run folder: sentence
  embeddings of the question and passage (stsb-mpnet) + logistic regression, Useful vs the rest.
Writes sel_kanadan.json / sel_ours.json in each passage folder."""
import json, sys
from pathlib import Path
import numpy as np

args = [a for a in sys.argv[1:] if not a.startswith("--")]
run, which = Path(args[0]), args[1]
WRITTEN = "--written" in sys.argv     # score the writer's real questions (fix A); saves sel_<name>_w.json
POOL = "sel_pool_written.json" if WRITTEN else "sel_pool.json"
ref = json.load(open("data/validation.json"))
dirs = sorted(d for d in run.iterdir() if (d / POOL).exists())


def pools():
    for d in dirs:
        pool = [p for p in json.loads((d / POOL).read_text())["pool"] if p.get("question")]
        yield d, pool


def save(d, name, pool, probs, note):
    order = sorted(zip(pool, probs), key=lambda x: (-x[1], -x[0]["share"]))
    name = name + ("_w" if WRITTEN else "")
    (d / f"sel_{name}.json").write_text(json.dumps({
        "picks": [p["target"] for p, _ in order[:3]],
        "detail": [{"target": p["target"], "p_useful": round(float(s), 4), "question": p["question"]} for p, s in order],
        "meta": {"note": note, "pool_size": len(pool)}}, indent=2, ensure_ascii=False))


if which == "kanadan":
    from transformers import pipeline
    clf = pipeline("text-classification", model="MidhunKanadan/ModernBERT-CritiQ", top_k=None, truncation=True)
    for d, pool in pools():
        texts = [f"Intervention: {ref[d.name]['intervention']} [SEP] Critical Question: {p['question']}" for p in pool]
        probs = []
        for res in clf(texts):
            useful = [r["score"] for r in res if r["label"].lower() in ("useful", "label_1", "1")]
            probs.append(useful[0] if useful else 0.0)
        save(d, "kanadan", pool, probs, "MidhunKanadan/ModernBERT-CritiQ; may have seen these passages in training")
        print(d.name, "done")

elif which == "ours":
    from sentence_transformers import SentenceTransformer
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import GroupKFold, cross_val_predict
    from sklearn.metrics import roc_auc_score
    model = SentenceTransformer("stsb-mpnet-base-v2")
    held_out = {d.name for d in dirs}
    train = [(pid, q["cq"], q["label"] == "Useful") for pid, v in ref.items() if pid not in held_out
             for q in (v["cqs"] if isinstance(v.get("cqs"), list) else [])]
    pemb = {pid: e for pid, e in zip(ref, model.encode([v["intervention"] for v in ref.values()]))}

    def feats(pids, qs):
        Q = model.encode(list(qs), normalize_embeddings=True)
        P = np.stack([pemb[p] / np.linalg.norm(pemb[p]) for p in pids])
        return np.hstack([Q, Q * P, (Q * P).sum(1, keepdims=True)])

    X = feats([t[0] for t in train], [t[1] for t in train]); y = np.array([t[2] for t in train])
    lr = LogisticRegression(max_iter=3000, C=0.5, class_weight="balanced")
    cv = cross_val_predict(lr, X, y, groups=[t[0] for t in train], cv=GroupKFold(5), method="predict_proba")[:, 1]
    print(f"trained on {len(train)} reference questions from {len({t[0] for t in train})} other passages "
          f"({y.mean():.0%} Useful); cross-validated AUC {roc_auc_score(y, cv):.3f} (0.5 = guessing)")
    lr.fit(X, y)
    for d, pool in pools():
        probs = lr.predict_proba(feats([d.name] * len(pool), [p["question"] for p in pool]))[:, 1]
        save(d, "ours", pool, probs, "embeddings + logistic regression, trained on other validation passages")
    print(f"wrote sel_ours.json for {len(dirs)} passages")
else:
    sys.exit("which = kanadan | ours")
