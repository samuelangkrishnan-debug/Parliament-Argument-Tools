"""Decide once which opening sentences each justice question goes after, then label the sentences.
Uses the "mapper" agent (3.1 Flash-Lite; several openings per request; about $0.01 an opening).

    python3 experiments/grading/map_scotus.py [--batch 2]

Reads and updates grading_data/scotus_open.json: each question gets "sentences" (the S numbers it goes after);
each sentence gets questioned_by (the justices), hit (questioned by any justice) and crucial (questioned by a
justice who voted against this side). Writes grading_data/scotus_mapping_check.txt: 30 random questions with the
sentences they were linked to, to check by hand before trusting the labels.
"""
import argparse, json, random, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from critical_question_generator.agents import load_agents, load_config     # noqa: E402
from critical_question_generator.selectors import batched                    # noqa: E402

MAXQ, MAXCHARS = 30, 600


def block(iid: str, g: dict) -> str:
    out = [f"=== CASE {iid} ===", "Opening:"]
    out += [f"S{s['n']}. {s['text']}" for s in g["sentences"]]
    out += ["Questions:"] + [f"Q{q['q']}. ({q['justice']}) {q['text'][:MAXCHARS]}" for q in g["questions"][:MAXQ]]
    return "\n".join(out)


def label(g: dict, links: dict) -> None:
    ns = {s["n"] for s in g["sentences"]}
    for q in g["questions"]:
        q["sentences"] = sorted({n for n in links.get(q["q"], []) if n in ns}) if q["q"] < MAXQ else []
    for s in g["sentences"]:
        qs = [q for q in g["questions"] if s["n"] in q.get("sentences", [])]
        s["questioned_by"] = sorted({q["justice"] for q in qs})
        s["hit"] = bool(qs)
        s["crucial"] = any(q["voted_against"] for q in qs)


def main(fake=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", default="grading_data/scotus_open.json")
    ap.add_argument("--config", default="critical_question_generator/agents.json")
    ap.add_argument("--cache", default=".cache")
    ap.add_argument("--batch", type=int, default=2)
    a = ap.parse_args()
    f = Path(a.file)
    G = json.loads(f.read_text())
    todo = {k: block(k, g) for k, g in G.items() if not g.get("mapped")}
    if todo:
        agents = load_agents(load_config(a.config, None, None), a.cache, fake=fake)
        got = batched(agents["mapper"], f.parent / "_mapper_logs", "mapper", todo, a.batch)
        for k in todo:
            if k not in got:
                print(f"{k}: no answer, left unmapped (run again)")
                continue
            links = {}
            for x in got[k].get("links") or []:
                if isinstance(x, dict) and isinstance(x.get("q"), int):
                    links[x["q"]] = [n for n in x.get("sentences") or [] if isinstance(n, int)]
            label(G[k], links)
            G[k]["mapped"] = True
        f.write_text(json.dumps(G, indent=1, ensure_ascii=False))
    done = [g for g in G.values() if g.get("mapped")]
    qs = [(k, q) for k, g in G.items() if g.get("mapped") for q in g["questions"][:MAXQ]]
    rng = random.Random(0)
    lines = []
    for k, q in rng.sample(qs, min(30, len(qs))):
        sents = {s["n"]: s["text"] for s in G[k]["sentences"]}
        lines += [f"[{k}] Q{q['q']} ({q['justice']}): {q['text'][:500]}",
                  *(f"    -> S{n}: {sents[n]}" for n in q["sentences"]), "    -> (nothing in the opening)" * (not q["sentences"]), ""]
    (f.parent / "scotus_mapping_check.txt").write_text("\n".join(lines))
    S = [s for g in done for s in g["sentences"]]
    print(f"{len(done)}/{len(G)} openings mapped; {len(S)} sentences, {sum(s['hit'] for s in S)} questioned, "
          f"{sum(s['crucial'] for s in S)} questioned by a justice who voted against; "
          f"{sum(bool(q['sentences']) for _, q in qs)}/{len(qs)} questions linked to the opening. "
          f"Check by hand: {f.parent / 'scotus_mapping_check.txt'}")


if __name__ == "__main__":
    main()
