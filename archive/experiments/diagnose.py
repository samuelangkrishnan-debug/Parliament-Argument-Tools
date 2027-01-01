"""Where does the stack lose? Two checks on a finished run, no API calls.
1. Coverage: does the full target list (Stage 2) contain the reference Useful questions,
   and how much of that survives selection (Stage 3)?
2. Labels by stage: each final question's label (automatic, or hand label when unmatched),
   broken down by target type / kind / depth.
Usage: python3 experiments/diagnose.py runs/full1 runs/base1 [runs/hand1]"""
import json, sys, os, collections
args = [a for a in sys.argv[1:] if not a.startswith("--")]
run, base = args[0], args[1]
hand = args[2] if len(args) > 2 else None
LABELS_ONLY = "--labels-only" in sys.argv
ref = json.load(open("data/validation.json"))
TH = 0.6

def as_q(t):
    # put each target in the writer's usual question form so it compares like with like
    if t["type"] in ("unclear term",): return f"What does the speaker mean by '{t['text']}'?"
    if t["type"] in ("unclear conclusion", "unstated conclusion"): return f"What is the speaker concluding: {t['text']}?"
    return f"What shows that {t['text'].rstrip('.')}?"

def coverage():
  from sentence_transformers import SentenceTransformer
  model = SentenceTransformer("stsb-mpnet-base-v2")
  sub = json.load(open(f"{run}/submission.json"))
  bsub = json.load(open(f"{base}/submission.json"))
  rows, missed = [], {}
  for pid in sub:
      pdir = f"{run}/{pid}"
      if not os.path.exists(f"{pdir}/s2_targets.json"): continue
      targets = json.load(open(f"{pdir}/s2_targets.json"))["targets"]
      chosen = json.load(open(f"{pdir}/s3_chosen.json"))
      chosen_ids = [t["id"] for t in chosen["chosen"]]
      main_ids = [t["id"] for t in targets if t.get("main")]
      useful = [q["cq"] for q in ref[pid]["cqs"] if q["label"] == "Useful"]
      if not useful or not targets: continue
      U = model.encode(useful)
      T = model.encode([as_q(t) for t in targets])
      S = model.similarity(U, T).numpy()          # useful refs x targets
      def covered(ids):
          idx = [i for i, t in enumerate(targets) if t["id"] in ids]
          return int((S[:, idx].max(axis=1) >= TH).sum()) if idx else 0
      W = model.encode([q["cq"] for q in sub[pid]["cqs"]]); B = model.encode([q["cq"] for q in bsub[pid]["cqs"]])
      final = int((model.similarity(U, W).numpy().max(axis=1) >= TH).sum())
      bfinal = int((model.similarity(U, B).numpy().max(axis=1) >= TH).sum())
      # best target per useful ref -> where did it rank?
      rank = [r.get("id") for r in chosen["ranking"]]
      hits = sorted({targets[j]["id"] for j in S.argmax(axis=1)[S.max(axis=1) >= TH]})
      best = S.argmax(axis=1)
      missed.setdefault(pid, [{"reference": useful[i], "closest_target": as_q(targets[best[i]]),
                               "similarity": round(float(S[i, best[i]]), 2)}
                              for i in range(len(useful)) if S[i, best[i]] < TH])
      rows.append(dict(pid=pid, useful=len(useful), targets=len(targets),
                       all=covered({t["id"] for t in targets}), main=covered(set(main_ids)),
                       chosen=covered(set(chosen_ids)), final=final, base=bfinal,
                       hit_ranks=[rank.index(h) + 1 if h in rank else None for h in hits],
                       hit_types=[next(t["type"] for t in targets if t["id"] == h) for h in hits]))
  json.dump(missed, open(f"{run}/missed_useful.json", "w"), indent=1)
  tot = lambda k: sum(r[k] for r in rows)
  print(f"{len(rows)} passages, {tot('useful')} reference Useful questions, {tot('targets')} targets")
  for k, name in [("all", "any target (Stage 2)"), ("main", "targets in the main argument"),
                  ("chosen", "the 3 chosen targets (Stage 3)"), ("final", "the 3 written questions (Stage 4)"),
                  ("base", "the baseline's 3 questions")]:
      print(f"  reference Useful questions matched by {name:38s} {tot(k):4d}  ({tot(k)/tot('useful'):.0%})")
  print("\nper passage: useful refs | targets | matched by all / chosen / final / baseline | rank of matching targets")
  for r in rows:
      print(f"  {r['pid']:22s} {r['useful']:3d} {r['targets']:4d}   {r['all']:3d} {r['chosen']:3d} {r['final']:3d} {r['base']:3d}   {r['hit_ranks']}")
  types = collections.Counter(t for r in rows for t in r["hit_types"])
  print("\nmatching targets by type:", dict(types))

if not LABELS_ONLY: coverage()

# 2. labels of the final questions by target type/kind/depth
ev = json.load(open(f"{run}/submission._eval_similarity_06.json"))
hl, hk = {}, {}
if hand:
    lab = json.load(open(f"{hand}/labels.json")); key = json.load(open(f"{hand}/key.json"))
    for q, v in key.items():
        if v["run"] == os.path.basename(run): hl[(v["passage"], v["question"])] = lab[q]
by = collections.defaultdict(collections.Counter)
for pid, v in ev.items():
    qpath = f"{run}/{pid}/4_questions.json"
    qs = json.load(open(qpath))["questions"] if os.path.exists(qpath) else []
    meta = {q["question"]: q for q in qs}
    for q in v["cqs"]:
        l = q["label"]
        if l == "not_able_to_evaluate": l = {"Y": "Useful", "N": "Not useful"}.get(hl.get((pid, q["cq"])), "skipped/unlabelled")
        m = meta.get(q["cq"])
        key_ = "baseline fill" if m is None or "type" not in m else f"{m['type']}" + (f" / {m.get('kind')}" if m.get("kind") else "") 
        depth = "-" if m is None or "at" not in m else str(m["at"].count(".") + 1)
        by[key_][l] += 1; by["depth " + depth][l] += 1
print("\nfinal questions: label by target type / kind and by depth (1 = claim, 2 = directly under it, ...)")
for k in sorted(by):
    c = by[k]; n = sum(c.values())
    print(f"  {k:32s} n={n:3d}  " + ", ".join(f"{a} {b}" for a, b in c.most_common()))
