"""How much of the benchmark's useful material does Stage 1 find? Compares runs on the same passages.
No API calls; needs sentence-transformers (the scorer's own similarity model).

    python3 experiments/coverage.py runs/full1 runs/cov_v1 [runs/...]

For each run, only the gap targets count (dangling ends and answered-but-not-broken-down), written
as questions ("What shows that ...?"), so runs with and without the terms call compare fairly.
  coverage   share of the reference Useful questions matched (similarity >= 0.6) by some target
  per target what the official scorer would label each target-question: Useful / Unhelpful /
             Invalid (closest reference at >= 0.6), or unmatched. The Useful share is roughly the
             score you'd get by picking targets at random, so it shows how much selection must do.
Writes <run>/coverage/missed_useful.json for experiments/classify_missed.py."""
import json, sys, collections
import numpy as np
from pathlib import Path
from sentence_transformers import SentenceTransformer

runs = [Path(r) for r in sys.argv[1:]]
ref = json.load(open("data/validation.json"))
model = SentenceTransformer("stsb-mpnet-base-v2")
TH = 0.6
GAPS = ("dangling end", "not broken down", "stated claim")
as_q = lambda t: f"What shows that {t['text'].rstrip('.')}?"
# Coverage (best wording): each target also in the open forms the writer now uses (change 18):
# "Is it true that ...?" and, for a counter-case requirement, "Could it be that <the situation>?".
def alt_qs(t):
    out = [f"Is it true that {t['text'].rstrip('.')}?"]
    if t.get("rules_out"):
        out.append(f"Could it be that {t['rules_out'].rstrip('.')}?")
    return out

common = sorted(set.intersection(*[{p.parent.name for p in r.glob("*/s2_targets.json")} for r in runs]))
print(f"{len(common)} passages in all runs\n")
enc = {}
def E(texts):
    new = [t for t in texts if t not in enc]
    if new:
        for t, v in zip(new, model.encode(new)): enc[t] = v
    return [enc[t] for t in texts]

per, summary = collections.defaultdict(dict), {}
for r in runs:
    cov = cov2 = useful_n = targets_n = 0
    labels = collections.Counter(); missed = {}
    for pid in common:
        tg = [t for t in json.load(open(r / pid / "s2_targets.json"))["targets"] if t["type"] in GAPS]
        refs = ref[pid]["cqs"]
        useful = [q["cq"] for q in refs if q["label"] == "Useful"]
        if not tg or not refs: continue
        T = E([as_q(t) for t in tg]); R = E([q["cq"] for q in refs])
        S = model.similarity(T, R).numpy()                  # targets x all references
        ui = [i for i, q in enumerate(refs) if q["label"] == "Useful"]
        hit = (S[:, ui].max(axis=0) >= TH) if ui else []
        c = int(sum(hit)); cov += c; useful_n += len(ui); targets_n += len(tg)
        alts = [q for t in tg for q in alt_qs(t)]
        if alts and ui:
            S2 = model.similarity(E(alts), R).numpy()
            cov2 += int(sum((np.maximum(S[:, ui].max(axis=0), S2[:, ui].max(axis=0))) >= TH))
        else:
            cov2 += c
        for row in S:
            j = row.argmax()
            labels[refs[j]["label"] if row[j] >= TH else "unmatched"] += 1
        missed[pid] = [{"reference": refs[i]["cq"]} for i, h in zip(ui, hit) if not h]
        per[pid][r.name] = (len(tg), c, len(ui))
    (r / "coverage").mkdir(exist_ok=True)
    json.dump(missed, open(r / "coverage" / "missed_useful.json", "w"), indent=1)
    summary[r.name] = (targets_n, cov, useful_n, labels, cov2)

print(f"{'run':14s} {'targets':>8s} {'per passage':>12s} {'coverage':>16s}   targets as questions: Useful / Unhelpful / Invalid / unmatched")
for name, (tn, c, un, lab, c2) in summary.items():
    print(f"{name:14s} {tn:8d} {tn/len(common):12.1f} {c:7d}/{un} ({c/un:.0%})   "
          + " / ".join(f"{lab[k]} ({lab[k]/tn:.0%})" for k in ("Useful", "Unhelpful", "Invalid", "unmatched"))
          + (f"   coverage (best wording): {c2}/{un} ({c2/un:.0%})" if c2 != c else ""))
print("\nper passage: targets, useful references matched / useful references")
print(f"{'':24s}" + "".join(f"{r.name:>18s}" for r in runs))
for pid in common:
    print(f"{pid:24s}" + "".join(f"{per[pid][r.name][0]:>8d} {per[pid][r.name][1]:>3d}/{per[pid][r.name][2]:<4d}" for r in runs))
