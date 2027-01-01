"""Grade Stage 3 selectors by WHERE their picks land, against what really happened to each sentence.
No API calls.

    python3 experiments/grading/grade.py <run folder> grading_data/cmv_attack.json [--data data/cmv_attack.json]

For every pick, the tree says which of the speaker's own sentences it is about:
  direct    the sentences the speaker used to state that point (a stated claim, or a point that argues it)
  located   the same; for a hidden requirement nobody states (a dangling end), the sentences of the nearest
            claim above it that the speaker did state: the question about a hidden gap is a challenge to that claim
A pick counts as CRUCIAL if any of its sentences is crucial (CMV: quoted by a challenger who won the poster's
delta; Supreme Court: questioned by a justice who voted against the advocate's side), and as HIT if any is hit
(attacked / questioned at all). The title of a CMV post (the view itself) is never labelled.
Per selector:
  crucial@3   share of passages where at least one of the 3 picks is crucial
  crucial     share of picks that are crucial;  hit: share of picks that are hit;  unplaced: share with no sentence
random = the expected value of 3 random picks from the same pool; oracle = the best 3 from the pool.
Writes <run>/grade_<set>.json with every pick's sentences and labels.
"""
import argparse, json, math, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from critical_question_generator.selectors import load                       # noqa: E402
from critical_question_generator.targets import index_tree                   # noqa: E402

SKIP = ("sel_pool", "sel_pool_written", "sel_pool_labels", "sel_pool_written_labels")


def spans_of(quote: str, passage: str) -> list[tuple[int, int]]:
    out, i = [], passage.find(quote)
    while quote and i >= 0:
        out.append((i, i + len(quote)))
        i = passage.find(quote, i + 1)
    return out[:1]                                         # first occurrence, as Stage 1 found it


def sentences_of(quotes: list[str], passage: str, sents: list[dict]) -> list[int]:
    hit = set()
    for q in quotes:
        for a, b in spans_of(q.strip(), passage):
            for s in sents:
                if s["start"] < b and a < s["end"]:
                    hit.add(s["n"])
    return sorted(hit)


def quotes_at(item: dict, by_n: dict) -> list[str]:
    nums = item.get("answered_by") or item.get("from") or []
    return [by_n[n]["quote"] for n in nums if n in by_n]


def place(t: dict, idx: dict, by_n: dict, passage: str, sents: list[dict]) -> dict:
    e = idx.get(t["at"])
    own = quotes_at(e["item"], by_n) if e else []
    if t.get("quote") and t["quote"] not in own:
        own.append(t["quote"])
    direct = sentences_of(own, passage, sents)
    located, via = direct, t["at"]
    pid = e["parent"] if e else None
    while not located and pid is not None:              # a hidden gap: the nearest stated claim above it
        located = sentences_of(quotes_at(idx[pid]["item"], by_n), passage, sents)
        via, pid = pid, idx[pid]["parent"]
    return {"direct": direct, "located": located, "via": via}


def flags(ns: list[int], lab: dict) -> tuple[bool, bool]:
    return any(lab[n]["crucial"] for n in ns), any(lab[n]["hit"] for n in ns)


def grade_passage(pdir: Path, passage: str, g: dict, names: list[str]) -> dict:
    ctx = load(pdir)
    idx = index_tree(ctx["s1"]["trees"])
    by_n = {p["n"]: p for p in ctx["points"]}
    sents = [s for s in g["sentences"] if "hit" in s]
    lab = {s["n"]: s for s in sents}
    placed = {t["id"]: place(t, idx, by_n, passage, sents) for t in ctx["pool"]}
    out = {"pool": {}, "selectors": {}}
    for mode in ("located", "direct"):
        c = [tid for tid, p in placed.items() if flags(p[mode], lab)[0]]
        h = [tid for tid, p in placed.items() if flags(p[mode], lab)[1]]
        out["pool"][mode] = {"n": len(placed), "crucial": c, "hit": h}
    for name in names:
        f = pdir / f"sel_{name}.json"
        if not f.exists():
            continue
        picks = [p for p in json.loads(f.read_text())["picks"] if p in placed][:3]
        rows = []
        for tid in picks:
            p = placed[tid]
            row = {"target": tid, **p}
            for mode in ("located", "direct"):
                row[f"{mode}_crucial"], row[f"{mode}_hit"] = flags(p[mode], lab)
            rows.append(row)
        out["selectors"][name] = rows
    out["placed"] = placed
    return out


def expected_any(n: int, k: int, m: int = 3) -> float:
    m = min(m, n)
    return 0.0 if n == 0 else 1 - math.comb(n - k, m) / math.comb(n, m)


def summarise(res: dict, mode: str) -> dict:
    tab = {}
    names = sorted({n for r in res.values() for n in r["selectors"]})
    for name in names:
        rs = [r["selectors"][name] for r in res.values() if name in r["selectors"]]
        picks = [x for rows in rs for x in rows]
        tab[name] = {"passages": len(rs),
                     "crucial@3": sum(any(x[f"{mode}_crucial"] for x in rows) for rows in rs) / max(len(rs), 1),
                     "crucial": sum(x[f"{mode}_crucial"] for x in picks) / max(len(picks), 1),
                     "hit": sum(x[f"{mode}_hit"] for x in picks) / max(len(picks), 1),
                     "unplaced": sum(not x[mode] for x in picks) / max(len(picks), 1)}
    P = [r["pool"][mode] for r in res.values() if r["pool"][mode]["n"]]
    tab["random"] = {"passages": len(P),
                     "crucial@3": sum(expected_any(p["n"], len(p["crucial"])) for p in P) / max(len(P), 1),
                     "crucial": sum(len(p["crucial"]) / p["n"] for p in P) / max(len(P), 1),
                     "hit": sum(len(p["hit"]) / p["n"] for p in P) / max(len(P), 1), "unplaced": None}
    tab["oracle"] = {"passages": len(P), "crucial@3": sum(bool(p["crucial"]) for p in P) / max(len(P), 1),
                     "crucial": sum(min(3, len(p["crucial"])) / min(3, p["n"]) for p in P) / max(len(P), 1),
                     "hit": None, "unplaced": None}
    return tab


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run")
    ap.add_argument("grading")
    ap.add_argument("--data")
    ap.add_argument("--selectors", nargs="*")
    a = ap.parse_args()
    run, gf = Path(a.run), Path(a.grading)
    G = json.loads(gf.read_text())
    D = json.loads(Path(a.data or Path("data") / gf.name).read_text())
    res = {}
    for iid, g in G.items():
        pdir = run / iid
        if not (pdir / "s2_targets.json").exists() or not any("hit" in s for s in g["sentences"]):
            continue
        names = a.selectors or sorted(p.stem[4:] for p in pdir.glob("sel_*.json") if p.stem not in SKIP
                                      and not p.stem.endswith("_labels"))
        res[iid] = grade_passage(pdir, D[iid]["intervention"], g, names)
    if not res:
        sys.exit("nothing to grade: run the pipeline (coverage, then selectors) on these passages first")
    (run / f"grade_{gf.stem}.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
    for mode in ("located", "direct"):
        tab = summarise(res, mode)
        print(f"\n{gf.stem}: {len(res)} passages, picks placed by their {mode.upper()} sentences")
        print(f"{'selector':16s}{'crucial@3':>10s}{'crucial':>9s}{'hit':>7s}{'unplaced':>10s}")
        order = sorted(tab, key=lambda n: (n in ("random", "oracle"), -tab[n]["crucial@3"]))
        fmt = lambda v: f"{v:.0%}" if v is not None else "-"
        for n in order:
            r = tab[n]
            print(f"{n:16s}{fmt(r['crucial@3']):>10s}{fmt(r['crucial']):>9s}{fmt(r['hit']):>7s}{fmt(r['unplaced']):>10s}")


if __name__ == "__main__":
    main()
