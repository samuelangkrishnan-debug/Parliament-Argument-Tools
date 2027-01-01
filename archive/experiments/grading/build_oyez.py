"""Build the Supreme Court grading set from Oyez's data (the same transcripts and votes ConvoKit uses), as
mirrored on GitHub by walkerdb/supreme_court_transcripts: one file per case ({term}.{docket}.json) and one per
argument transcript ({term}.{docket}-t01.json). Only the terms needed are fetched (about 150 MB for 2019-2023),
instead of ConvoKit's 1.26 GB corpus. No API calls; standard Python only.

    git clone --depth 1 --filter=blob:none --sparse https://github.com/walkerdb/supreme_court_transcripts ext/oyez
    (cd ext/oyez && git sparse-checkout set --no-cone '/oyez/cases/2019.*' '/oyez/cases/2020.*' '/oyez/cases/2021.*' '/oyez/cases/2022.*' '/oyez/cases/2023.*')
    python3 experiments/grading/build_oyez.py ext/oyez/oyez/cases [--n 60] [--seed 0]

Same output as build_scotus.py (data/scotus_open.json, grading_data/scotus_open.json), so map_scotus.py and grade.py
work unchanged. Since October 2019 each advocate opens with about two uninterrupted minutes, so the OPENING is a
complete short argument; the justices then question that advocate, and Oyez records each justice's vote.
One item = a party's advocate's opening (petitioner or respondent; not an amicus; first appearance only, not
rebuttal; at most one per case, side chosen at random), with every justice question in that advocate's section
and whether that justice voted against the advocate's side. Cases are kept only if they have one decision and
the winning party can be matched to the petitioner or the respondent.
"""
import argparse, json, random, re
from pathlib import Path

PROCEDURAL = re.compile(r"^(thank you|we'?ll hear|we will hear|mr\.|ms\.|general|counsel|justice \w+\?|"
                        r"the case is submitted|rebuttal)", re.I)
ABBR = re.compile(r"\b(Mr|Ms|Mrs|Dr|St|Jr|Sr|No|Nos|Inc|Co|Corp|Ltd|v|vs|U\.S|e\.g|i\.e|cf|etc|Art|Sec|Cir|F|Ct)\.$")


def sentences(text: str) -> list[str]:
    parts, cur = [], ""
    for piece in re.split(r"(?<=[.!?])\s+", re.sub(r"\s+", " ", text).strip()):
        cur = f"{cur} {piece}".strip() if cur else piece
        if not ABBR.search(cur) and len(cur.split()) >= 3:
            parts.append(cur)
            cur = ""
    if cur:
        if parts and len(cur.split()) < 3:
            parts[-1] += " " + cur
        else:
            parts.append(cur)
    return parts


def side_of(desc: str):
    d = (desc or "").lower()
    if "amicus" in d:
        return None
    if "petitioner" in d or "appellant" in d:
        return 1
    if "respondent" in d or "appellee" in d:
        return 0
    return None


def words(s: str) -> set:
    return {w for w in re.findall(r"[a-z0-9]+", (s or "").lower()) if w not in {"et", "al", "inc", "the", "of", "llc", "co"}}


def winner(case: dict):
    """1 petitioner won, 0 respondent won, None unclear."""
    decs = case.get("decisions") or []
    if len(decs) != 1:
        return None
    w = words(decs[0].get("winning_party"))
    a, b = len(w & words(case.get("first_party"))), len(w & words(case.get("second_party")))
    if not w or a == b:
        return None
    return 1 if a > b else 0


def turn_text(t: dict) -> str:
    return " ".join(b.get("text", "") for b in t.get("text_blocks") or [])


def is_justice(sp: dict) -> bool:
    return any((r or {}).get("type") == "scotus_justice" for r in (sp or {}).get("roles") or [])


def items(folder: Path):
    for cf in sorted(folder.glob("*.json")):
        if "-t0" in cf.name:
            continue
        case = json.loads(cf.read_text())
        win = winner(case)
        if win is None:
            continue
        side = {(a.get("advocate") or {}).get("identifier"): side_of(a.get("advocate_description"))
                for a in case.get("advocates") or []}
        votes = {(v.get("member") or {}).get("identifier"): v.get("vote") for v in case["decisions"][0].get("votes") or []}
        seen = set()
        for tf in sorted(folder.glob(cf.stem + "-t0*.json")):
            tr = (json.loads(tf.read_text()).get("transcript") or {})
            for sec in tr.get("sections") or []:
                turns = sec.get("turns") or []
                adv = next((t for t in turns if t.get("speaker") and not is_justice(t["speaker"])), None)
                if adv is None:
                    continue
                aid = adv["speaker"].get("identifier")
                if aid in seen:                       # rebuttal: not a new argument
                    continue
                seen.add(aid)
                s = side.get(aid)
                if s is None:
                    continue
                k = turns.index(adv)
                opening = turn_text(adv)
                qs = []
                for t in turns[k + 1:]:
                    if not is_justice(t.get("speaker")):
                        continue
                    txt = re.sub(r"\s+", " ", turn_text(t)).strip()
                    n = len(txt.split())
                    if n >= 8 and ("?" in txt or not PROCEDURAL.match(txt)):
                        j = t["speaker"].get("identifier")
                        v = votes.get(j)
                        # a justice in the majority voted for the winner; against this side if that is not this side
                        against = None if v not in ("majority", "minority") else ((v == "majority") != (win == s))
                        qs.append({"justice": j, "text": txt, "voted_against": bool(against)})
                yield {"case": cf.stem, "term": case.get("term"), "advocate": aid, "side": s, "won": win == s,
                       "opening": opening, "questions": qs, "name": case.get("name")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder", help="the oyez/cases folder")
    ap.add_argument("--n", type=int, default=60)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", default=".")
    a = ap.parse_args()
    pool = []
    for it in items(Path(a.folder)):
        sents = sentences(it["opening"])
        words_n = sum(len(x.split()) for x in sents)
        if 80 <= words_n <= 450 and len(it["questions"]) >= 3:
            pool.append({**it, "sentences": sents})
    rng = random.Random(a.seed)
    rng.shuffle(pool)
    picked, cases = [], set()
    for it in pool:
        if it["case"] not in cases:
            cases.add(it["case"])
            picked.append(it)
        if len(picked) == a.n:
            break
    data, grading = {}, {}
    for it in picked:
        iid = f"SCOTUS_{it['case']}_{'pet' if it['side'] == 1 else 'res'}"
        text, sents = "ADVOCATE: ", []
        for k, x in enumerate(it["sentences"]):
            if k:
                text += "\n"
            sents.append({"n": k, "text": x, "start": len(text), "end": len(text) + len(x)})
            text += x
        data[iid] = {"intervention_id": iid, "intervention": text, "dataset": "SCOTUS-Oyez", "schemes": [], "cqs": []}
        grading[iid] = {"source": "scotus", "case_id": it["case"], "case_name": it["name"], "term": it["term"],
                        "speaker": "ADVOCATE", "advocate": it["advocate"],
                        "side": "petitioner" if it["side"] == 1 else "respondent", "lost": not it["won"],
                        "sentences": sents,
                        "questions": [{"q": k, **q} for k, q in enumerate(it["questions"])],
                        "labels": {"hit": "questioned by a justice",
                                   "crucial": "questioned by a justice who voted against this side"}}
    Path(a.out, "data").mkdir(parents=True, exist_ok=True)
    Path(a.out, "grading_data").mkdir(parents=True, exist_ok=True)
    Path(a.out, "data/scotus_open.json").write_text(json.dumps(data, indent=1, ensure_ascii=False))
    Path(a.out, "grading_data/scotus_open.json").write_text(json.dumps(grading, indent=1, ensure_ascii=False))
    print(f"{len(picked)} openings written (from {len(pool)} usable openings in {len({p['case'] for p in pool})} cases); "
          f"{sum(len(g['questions']) for g in grading.values())} justice questions; "
          f"{sum(g['lost'] for g in grading.values())} on the losing side. Next: map_scotus.py")


if __name__ == "__main__":
    main()
