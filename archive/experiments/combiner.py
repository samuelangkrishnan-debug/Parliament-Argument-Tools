"""Stage 3 experiment: a learned combiner (fix 1 for the classifiers, Sam 16 Dec).

Scores every pool question by weighing a few inputs; the weights are learned, not set by hand.
Tested fairly: for each passage, the weights are learned on the OTHER passages only (leave one
passage out), then used to pick that passage's 3. No API calls; needs only numpy.

    python3 experiments/combiner.py runs/cov_v1

Inputs (Sam: keep the tree simple: is it dangling, and where it sits):
  A  tree      dangling (1) or the speaker's stated-but-unsupported point (0); levels below the main
               claim; share of the main claim resting on it
  B  question  echo of the main claim (share of its content words that are in the claim: catches
               re-asking the conclusion); words not in the passage (catches new concepts); length;
               evidence form ("Is there evidence / How do we know / What shows"); "Could / Might" form
  C  ours      our leak-free classifier's P(Useful) for the written question (sel_ours_w.json)
Label: the written question is labelled Useful by the scorer's matching (sel_pool_written_labels.json).
Writes sel_combined.json in each passage folder (the leave-one-out picks with A+B+C), so
experiments/select_eval.py --written shows it beside the other selectors."""
import json, re, sys
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from critical_question_generator.checks import content_words, new_concept_ratio   # noqa: E402

run = Path(sys.argv[1])
ref = json.load(open("data/validation.json"))
GROUPS = {"A": ["dangling", "depth", "share"],
          "B": ["claim_echo", "new_words", "length", "evidence_form", "could_form"],
          "C": ["ours"],
          "M": ["modernbert"]}    # the leak-free ModernBERT (fix 2), once its scores are imported


def load():
    rows = []
    for d in sorted(x for x in run.iterdir() if (x / "sel_pool_written_labels.json").exists()):
        pool = json.loads((d / "sel_pool_written.json").read_text())["pool"]
        lab = json.loads((d / "sel_pool_written_labels.json").read_text())
        ours = {r["target"]: r["p_useful"] for r in json.loads((d / "sel_ours_w.json").read_text())["detail"]} \
            if (d / "sel_ours_w.json").exists() else {}
        mb = {r["target"]: r["p_useful"] for r in json.loads((d / "sel_modernbert_w.json").read_text())["detail"]} \
            if (d / "sel_modernbert_w.json").exists() else {}
        s1 = json.loads((d / "s1_trees.json").read_text())
        main = next((t for t in s1["trees"] if t.get("main")), s1["trees"][0])
        claim = {w[:5] for w in content_words(main["claim"]["text"])}
        passage = ref[d.name]["intervention"]
        for p in pool:
            q = p["question"]
            qw = [w[:5] for w in content_words(q)]
            rows.append({"passage": d.name, "target": p["target"], "y": lab.get(p["target"], {}).get("label") == "Useful",
                         "dangling": float(p["type"] == "dangling end"),
                         "depth": float(p["at"].count(".")),
                         "share": float(p["share"]),
                         "claim_echo": sum(w in claim for w in qw) / max(1, len(qw)),
                         "new_words": new_concept_ratio(q, passage)[0],
                         "length": float(len(q.split())),
                         "evidence_form": float(bool(re.match(r"(is there (any )?evidence|how do we know|what shows|what evidence)", q, re.I))),
                         "could_form": float(bool(re.match(r"(could|might)\b", q, re.I))),
                         "ours": float(ours.get(p["target"], 0.5)),
                         "modernbert": float(mb.get(p["target"], 0.5)), "has_mb": bool(mb)})
    return rows


def fit(X, y, l2=1.0, steps=3000, lr=0.1):
    """Logistic regression by gradient descent (L2-penalised), on standardised inputs."""
    mu, sd = X.mean(0), X.std(0) + 1e-9
    Z = (X - mu) / sd
    w, b = np.zeros(Z.shape[1]), np.log(max(y.mean(), 1e-3) / max(1 - y.mean(), 1e-3))
    for _ in range(steps):
        p = 1 / (1 + np.exp(-(Z @ w + b)))
        g = p - y
        w -= lr * (Z.T @ g / len(y) + l2 * w / len(y))
        b -= lr * g.mean()
    return w, b, mu, sd


def score(model, X):
    w, b, mu, sd = model
    return 1 / (1 + np.exp(-(((X - mu) / sd) @ w + b)))


def leave_one_out(rows, feats, save=False):
    passages = sorted({r["passage"] for r in rows})
    X = np.array([[r[f] for f in feats] for r in rows]); y = np.array([r["y"] for r in rows], float)
    P = np.array([r["passage"] for r in rows])
    useful = []
    for pid in passages:
        tr, te = P != pid, P == pid
        s = score(fit(X[tr], y[tr]), X[te])
        cand = [rows[i] for i in np.where(te)[0]]
        order = sorted(zip(cand, s), key=lambda x: (-x[1], -x[0]["share"]))
        picks = [c["target"] for c, _ in order[:3]]
        useful.append(sum(c["y"] for c, _ in order[:3]) / 3)
        if save:
            (run / pid / "sel_combined.json").write_text(json.dumps({
                "picks": picks, "detail": [{"target": c["target"], "score": round(float(v), 4)} for c, v in order],
                "meta": {"inputs": feats, "note": "weights learned on the other passages (leave one passage out)"}},
                indent=2))
    return sum(useful) / len(useful)


rows = load()
n_pass = len({r["passage"] for r in rows})
print(f"{len(rows)} pool questions in {n_pass} passages; {sum(r['y'] for r in rows)} labelled Useful "
      f"({sum(r['y'] for r in rows)/len(rows):.0%}); random picks would score about that.\n")
print("leave-one-passage-out score (share of the 3 picks labelled Useful), by inputs used:")
combos = [("A  tree only", "A"), ("B  question only", "B"), ("C  ours only", "C"),
          ("A+B", "AB"), ("A+C", "AC"), ("B+C", "BC"), ("A+B+C", "ABC")]
if all(r["has_mb"] for r in rows):
    combos += [("M  ModernBERT only", "M"), ("A+B+M", "ABM"), ("A+B+C+M", "ABCM")]
for name, groups in combos:
    feats = [f for g in groups for f in GROUPS[g]]
    print(f"  {name:18s} {leave_one_out(rows, feats, save=(groups == 'ABC')):6.1%}")
feats = [f for g in "ABC" for f in GROUPS[g]]
w, b, mu, sd = fit(np.array([[r[f] for f in feats] for r in rows]), np.array([r["y"] for r in rows], float))
print("\nweights learned on all passages (inputs standardised, so sizes compare; + = more likely Useful):")
for f, v in sorted(zip(feats, w), key=lambda x: -abs(x[1])):
    print(f"  {f:14s} {v:+.2f}")
print("\nsel_combined.json written (A+B+C); compare with the others: python3 experiments/select_eval.py runs/cov_v1 --written")
