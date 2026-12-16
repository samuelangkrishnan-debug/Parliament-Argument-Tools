"""Compare Stage 3 selectors on the same pools. No API calls (needs sentence-transformers).

    python3 experiments/select_eval.py runs/cov_v1             # pool questions built by code
    python3 experiments/select_eval.py runs/cov_v1 --written   # the writer's real questions (fix A),
                                                               # shown beside the code-built score

Each pool question gets the label the official scorer would give it: the label of its most similar
reference question (stsb-mpnet, similarity >= 0.6), else "unmatched" (scores 0). A selector's score
per passage = Useful picks / 3, as in the benchmark. Also shown: random (expected score of 3 random
picks) and oracle (best possible 3 from the pool). Labels are cached beside each pool file."""
import json, sys, collections
from pathlib import Path

args = [a for a in sys.argv[1:] if not a.startswith("--")]
run = Path(args[0])
TH = float(args[1]) if len(args) > 1 else 0.6
WRITTEN = "--written" in sys.argv
ref = json.load(open("data/validation.json"))
model = None
POOLS = {"code": "sel_pool.json", "written": "sel_pool_written.json"}


def labels_for(d, which):
    f = d / POOLS[which].replace(".json", "_labels.json")
    if f.exists():
        return json.loads(f.read_text())
    global model
    if model is None:
        from sentence_transformers import SentenceTransformer
        model = SentenceTransformer("stsb-mpnet-base-v2")
    pool = [p for p in json.loads((d / POOLS[which]).read_text())["pool"] if p.get("question")]
    refs = ref[d.name]["cqs"]
    out = {}
    if pool and refs:
        S = model.similarity(model.encode([p["question"] for p in pool]), model.encode([r["cq"] for r in refs])).numpy()
        for p, row in zip(pool, S):
            j = int(row.argmax())
            out[p["target"]] = {"label": refs[j]["label"] if row[j] >= TH else "unmatched",
                                "similarity": round(float(row[j]), 3), "closest": refs[j]["cq"]}
    f.write_text(json.dumps(out, indent=2, ensure_ascii=False))
    return out


def evaluate(which):
    dirs = sorted(d for d in run.iterdir() if (d / POOLS[which]).exists())
    names = sorted({f.stem[4:] for d in dirs for f in d.glob("sel_*.json")
                    if not f.stem.startswith("sel_pool")})
    score, counts, rows = collections.defaultdict(list), collections.defaultdict(collections.Counter), []
    kinds = collections.defaultdict(collections.Counter)
    for d in dirs:
        lab = labels_for(d, which)
        pool = json.loads((d / POOLS[which]).read_text())["pool"]
        for p in pool:
            kinds[p["type"] + (f" / {p['kind']}" if p.get("kind") else "")][lab.get(p["target"], {}).get("label", "none")] += 1
        useful = [p["target"] for p in pool if lab.get(p["target"], {}).get("label") == "Useful"]
        n = len(pool)
        score["oracle"].append(min(3, len(useful)) / 3)
        score["random"].append((len(useful) / n if n >= 3 else len(useful) / 3) if n else 0)
        row = {"passage": d.name, "pool": n, "useful_in_pool": len(useful)}
        for name in names:
            f = d / f"sel_{name}.json"
            if f.exists():
                picks = json.loads(f.read_text())["picks"][:3]
                ls = [lab.get(p, {}).get("label", "none") for p in picks]
                score[name].append(ls.count("Useful") / 3)
                counts[name].update(ls)
                row[name] = ls.count("Useful")
        rows.append(row)
    return dirs, names, score, counts, rows, kinds


which = "written" if WRITTEN else "code"
dirs, names, score, counts, rows, kinds = evaluate(which)
base = evaluate("code")[2] if WRITTEN else None
print(f"{len(dirs)} passages; pool questions: {'the writer' if WRITTEN else 'built by code'}; threshold {TH}\n")
head = f"{'selector':12s} {'score':>7s}" + (f" {'code-built':>11s}" if WRITTEN else "")
print(head + "   picks labelled Useful / Unhelpful / Invalid / unmatched")
for name in ["oracle"] + names + ["random"]:
    v = score[name]
    c = counts.get(name)
    extra = "   " + " / ".join(str(c[k]) for k in ("Useful", "Unhelpful", "Invalid", "unmatched")) if c else ""
    old = (f" {sum(base[name])/max(1,len(base[name])):11.1%}" if WRITTEN and base.get(name) and not name.endswith("_w")
           else (" " * 12 if WRITTEN else ""))
    print(f"{name:12s} {sum(v)/max(1,len(v)):7.1%}{old}{extra}")
print("\n(oracle = best 3 the pool allows; random = expected score of 3 random picks)\n")
print("per passage: pool size, Useful questions in the pool, Useful picks per selector")
print(f"{'':24s}{'pool':>5s}{'useful':>7s}" + "".join(f"{n[:9]:>10s}" for n in names))
for r in rows:
    print(f"{r['passage']:24s}{r['pool']:5d}{r['useful_in_pool']:7d}" + "".join(f"{r.get(n, '-'):>10}" for n in names))
print("\npool questions by kind: share labelled Useful")
for k, c in sorted(kinds.items(), key=lambda kv: -sum(kv[1].values())):
    t = sum(c.values())
    print(f"  {k:34s} {t:4d}   Useful {c['Useful']/t:.0%}, unmatched {c['unmatched']/t:.0%}")
