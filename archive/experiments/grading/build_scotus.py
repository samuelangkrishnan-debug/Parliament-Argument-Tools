"""Build the Supreme Court grading set from ConvoKit's Supreme Court Oral Arguments Corpus. No API calls,
standard Python only. Download one zip per year first (on your Mac; the server is blocked from the VM):

    mkdir -p ext/scotus && cd ext/scotus
    curl -fSL -O https://zissou.infosci.cornell.edu/convokit/datasets/supreme-corpus/supreme-corpus.zip
    unzip -o -q supreme-corpus.zip            (the whole corpus, 1955-2023; only 2019 on is kept)
    cd ../..
    python3 experiments/grading/build_scotus.py ext/scotus [--n 60] [--seed 0]

Since October 2019 each advocate gets about two minutes to open before the justices may interrupt, so the
OPENING is a complete short argument. After it, the justices question that advocate: each justice's questions
go after the parts of the argument they doubt, and the corpus records how each justice then voted.
One item = one advocate's opening (petitioner or respondent; first appearance only, not rebuttal; at most one
per case, side chosen at random), with every justice question put to that advocate and whether that justice
voted against the advocate's side. Which SENTENCES each question goes after is decided once by
map_scotus.py (a cheap model, checked by hand on a sample); then hit = questioned by any justice,
crucial = questioned by a justice who voted against this side.
Writes:
  data/scotus_open.json      the pipeline's input format ("ADVOCATE: <opening>")
  grading_data/scotus_open.json   per opening: sentences with spans, the justices' questions, votes, outcome
                             (sentence labels are filled in by map_scotus.py)
"""
import argparse, json, random, re
from pathlib import Path

PROCEDURAL = re.compile(r"^(thank you|we'?ll hear argument|mr\.|ms\.|general|counsel|justice \w+\?|"
                        r"the case is submitted|rebuttal)", re.I)


def year_of(case_id) -> int | None:
    m = re.match(r"(\d{4})", str(case_id or ""))
    return int(m.group(1)) if m else None


def load_corpus(d: Path, since: int = 2019):
    """Reads line by line and keeps only cases argued from `since` on (the full corpus goes back to 1955)."""
    utts = []
    with open(d / "utterances.jsonl") as f:
        for line in f:
            if since and '"case_id"' in line:
                y = year_of((json.loads(line).get("meta") or {}).get("case_id"))
                if y is not None and y < since:
                    continue
            u = json.loads(line)
            m = u.get("meta") or {}
            utts.append({"id": u["id"], "conv": u.get("conversation_id") or u.get("root"),
                         "speaker": u.get("speaker") or u.get("user"), "text": u.get("text") or "",
                         "type": m.get("speaker_type"), "side": m.get("side"), "case": m.get("case_id"),
                         "t": u.get("timestamp")})
    convs = json.loads((d / "conversations.json").read_text())
    return utts, {k: (v.get("meta") or {}) for k, v in convs.items()}


def segments(utts, convs):
    """One segment per advocate's first turn at the lectern: their opening, then the justices' questions."""
    by_conv = {}
    for u in utts:
        by_conv.setdefault(u["conv"], []).append(u)
    for cid, us in by_conv.items():
        meta = convs.get(cid, {})
        seen, cur = set(), None
        for u in us:   # file order is speaking order
            if u["type"] == "A" and u["speaker"] != (cur or {}).get("advocate"):
                if cur:
                    yield cur
                cur = None
                if u["speaker"] in seen:          # rebuttal: not a new argument
                    continue
                seen.add(u["speaker"])
                side = u["side"]
                if side is None:
                    side = ((meta.get("advocates") or {}).get(u["speaker"]) or {}).get("side")
                cur = {"conv": cid, "case": u["case"] or meta.get("case_id"), "advocate": u["speaker"],
                       "side": side, "opening": [u["text"]], "questions": [], "meta": meta, "open": True}
            elif cur and u["type"] == "A" and u["speaker"] == cur["advocate"]:
                if cur["open"]:
                    cur["opening"].append(u["text"])
            elif cur and u["type"] == "J":
                if cur["open"] and len(u["text"].split()) < 8 and not cur["questions"]:
                    continue                      # "Thank you, counsel." before the opening goes on
                cur["open"] = False
                n, t = len(u["text"].split()), u["text"].strip()   # "Counsel, why ...?" is a question; "Counsel, thank you." is not
                if n >= 8 and ("?" in t or not PROCEDURAL.match(t)):
                    cur["questions"].append({"justice": u["speaker"], "text": u["text"]})
        if cur:
            yield cur


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder", help="folder holding unzipped supreme-YEAR corpora")
    ap.add_argument("--n", type=int, default=60)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", default=".")
    ap.add_argument("--since", type=int, default=2019, help="first year kept (two-minute openings began in October 2019)")
    a = ap.parse_args()
    pool = []
    for d in sorted(p.parent for p in Path(a.folder).rglob("utterances.jsonl")):
        utts, convs = load_corpus(d, a.since)
        for s in segments(utts, convs):
            if s["side"] not in (0, 1):
                continue
            sents = [re.sub(r"\s+", " ", x).strip() for t in s["opening"] for x in t.split("\n")]
            sents = [x for x in sents if x]
            words = sum(len(x.split()) for x in sents)
            if not (80 <= words <= 450) or len(s["questions"]) < 3:
                continue
            votes = {j: v for j, v in (s["meta"].get("votes_side") or {}).items() if v in (0, 1)}
            win = s["meta"].get("win_side")
            pool.append({**s, "sentences": sents, "votes": votes, "win": win, "year": d.name})
    rng = random.Random(a.seed)
    rng.shuffle(pool)
    picked, cases = [], set()
    for s in pool:
        if s["case"] in cases:
            continue
        cases.add(s["case"])
        picked.append(s)
        if len(picked) == a.n:
            break
    data, grading = {}, {}
    for s in picked:
        iid = f"SCOTUS_{s['case']}_{'pet' if s['side'] == 1 else 'res'}"
        text, sents = "ADVOCATE: ", []
        for k, x in enumerate(s["sentences"]):
            if k:
                text += "\n"
            sents.append({"n": k, "text": x, "start": len(text), "end": len(text) + len(x)})
            text += x
        data[iid] = {"intervention_id": iid, "intervention": text, "dataset": "SCOTUS-ConvoKit", "schemes": [], "cqs": []}
        grading[iid] = {"source": "scotus", "case_id": s["case"], "conversation_id": s["conv"], "year": s["year"],
                        "speaker": "ADVOCATE", "advocate": s["advocate"],
                        "side": "petitioner" if s["side"] == 1 else "respondent",
                        "lost": s["win"] in (0, 1) and s["win"] != s["side"],
                        "sentences": sents,
                        "questions": [{"q": k, "justice": q["justice"], "text": q["text"],
                                       "voted_against": (s["votes"].get(q["justice"]) is not None
                                                         and s["votes"][q["justice"]] != s["side"])}
                                      for k, q in enumerate(s["questions"])],
                        "labels": {"hit": "questioned by a justice",
                                   "crucial": "questioned by a justice who voted against this side"}}
    Path(a.out, "data").mkdir(parents=True, exist_ok=True)
    Path(a.out, "grading_data").mkdir(parents=True, exist_ok=True)
    Path(a.out, "data/scotus_open.json").write_text(json.dumps(data, indent=1, ensure_ascii=False))
    Path(a.out, "grading_data/scotus_open.json").write_text(json.dumps(grading, indent=1, ensure_ascii=False))
    print(f"{len(picked)} openings written (from {len(pool)} usable segments in {len(cases)} cases); "
          f"{sum(len(g['questions']) for g in grading.values())} justice questions; "
          f"{sum(g['lost'] for g in grading.values())} on the losing side. Next: map_scotus.py")


if __name__ == "__main__":
    main()
