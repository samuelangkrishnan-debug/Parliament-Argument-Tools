"""Run the pipeline over a CQs-Gen split.

  python run.py --data data/validation.json --limit 20                     # all 4 stages, models from agents.json
  python run.py --data data/validation.json --limit 20 --mode baseline     # Prompt 16 only, for comparison
  python run.py --data data/validation.json --limit 5 --mode structure     # Sam's stage 1 only: the trees
  python run.py --data data/validation.json --limit 5 --mode targets       # Sam's stages 1+2: the list of targets
  python run.py --data data/validation.json --limit 30 --mode coverage --run runs/cov_v1 --prompt regression=s1b_regression_v1.md
                                                                         # cheapest Stage 1 test: trees + targets, no terms, no writer
  python run.py --data data/validation.json --limit 5 --mode select        # Sam's stages 1-3: the 3 chosen targets
  python run.py --data data/validation.json --limit 20 --mode full         # Sam's whole pipeline: questions + submission.json
  python run.py --data data/validation.json --ids MT_45 --provider gemini --model gemini-2.5-pro

  # rerun from a stage, reusing the earlier files (e.g. after editing a prompt or a file by hand)
  python run.py --data data/validation.json --run runs/0425-1530 --from-stage 3

Each passage gets a folder: runs/<run>/<id>/ with 1_conclusion.json ... 4_questions.json and logs/.
The run folder also gets submission.json (bare questions, for scoring) and framed.json (for the app).
"""

import argparse
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from critical_question_generator.agents import load_agents, load_config
from critical_question_generator.llm import LLM, QuotaExhausted
from critical_question_generator.structuring import run_structuring
from critical_question_generator.selection import run_selection
from critical_question_generator.selectors import run_selectors
from critical_question_generator.targets import run_targets
from critical_question_generator.writer import run_writer
from critical_question_generator.stages import read, run_baseline, stage1_conclusion, stage2_structure, stage3_analyst, stage4_writer


def main(fake=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", required=True, help="CQs-Gen split (data/sample.json, validation.json, test.json)")
    ap.add_argument("--config", default=str(Path(__file__).resolve().parent / "agents.json"), help="which model each agent uses")
    ap.add_argument("--provider", help="override the default provider: gemini | anthropic | openai | deepseek")
    ap.add_argument("--model", help="override the default model")
    ap.add_argument("--mode", default="pipeline", choices=["pipeline", "baseline", "structure", "targets", "coverage", "select", "selectors", "full"])
    ap.add_argument("--selectors", nargs="*", default=["closeness", "judge", "assume", "debate"],
                    help="Stage 3 experiments for --mode selectors (in an existing run folder with trees and targets)")
    ap.add_argument("--rounds", type=int, default=1, help="--selectors game: rounds to play (rounds already played are kept)")
    ap.add_argument("--batch", type=int, default=4, help="--mode selectors: passages per request (the daily limit counts requests)")
    ap.add_argument("--prompt", nargs="*", default=[], help="swap an agent's prompt file, e.g. regression=s1b_regression_v1.md")
    ap.add_argument("--thinking", nargs="*", default=[], help="Gemini thinking level per agent, e.g. regression=medium or all=low (default high)")
    ap.add_argument("--no-terms", action="store_true", help="skip the unclear-terms call (clarifications); 'coverage' always skips it")
    ap.add_argument("--run", help="run folder (default: runs/<mode>_<time>)")
    ap.add_argument("--from-stage", type=int, default=1, choices=[1, 2, 3, 4],
                    help="start here, reusing earlier stages' files in --run")
    ap.add_argument("--ids", nargs="*", help="only these intervention ids")
    ap.add_argument("--limit", type=int, help="only the first N interventions")
    ap.add_argument("--dataset", help="only one source: US2016 | rrd | moral_maze_schemes | us2016reddit")
    ap.add_argument("--analyst-votes", type=int, default=1, help="run the analyst N times and take the majority")
    ap.add_argument("--max-depth", type=int, default=2, help="levels of breakdown before 'unclear' counts as contested")
    ap.add_argument("--workers", type=int, default=4, help="passages processed in parallel")
    ap.add_argument("--cache", default=".cache")
    a = ap.parse_args()

    if a.from_stage > 1 and not (a.run and Path(a.run).exists()):
        sys.exit("--from-stage needs an existing --run folder")
    run_dir = Path(a.run or f"runs/{a.mode}_{time.strftime('%m%d-%H%M')}")
    run_dir.mkdir(parents=True, exist_ok=True)

    data = json.loads(Path(a.data).read_text())
    items = list(data.values())
    if a.ids:
        items = [i for i in items if i["intervention_id"] in set(a.ids)]
    if a.dataset:
        items = [i for i in items if i["dataset"] == a.dataset]
    if a.limit:
        items = items[: a.limit]
    if not items:
        sys.exit("No interventions selected.")

    config = load_config(a.config if Path(a.config).exists() else None, a.provider, a.model, a.prompt, a.thinking)
    agents = load_agents(config, a.cache, fake=fake)
    (run_dir / "config.json").write_text(json.dumps({"agents": config, "settings": vars(a)}, indent=2))

    def process(item):
        if LLM.quota_hit:                    # the daily limit is used up: don't start anything new
            raise QuotaExhausted(LLM.quota_hit)
        pdir = run_dir / item["intervention_id"]
        if a.mode == "structure":
            return run_structuring(item, pdir, agents)
        if a.mode == "coverage":             # cheapest test of Stage 1: trees + targets, no terms, no writer
            if not (pdir / "s1_trees.json").exists():
                run_structuring(item, pdir, agents)
            return run_targets(item, pdir, agents, terms=False)
        if a.mode in ("targets", "select"):
            if not (pdir / "s1_trees.json").exists():
                run_structuring(item, pdir, agents)
            if a.mode == "targets" or not (pdir / "s2_targets.json").exists():
                r = run_targets(item, pdir, agents, terms=not a.no_terms)
                if a.mode == "targets":
                    return r
            return run_selection(item, pdir)
        if a.mode == "full":                 # Sam's pipeline, all four stages; reuses any stage already done
            try:
                if not (pdir / "s1_trees.json").exists():
                    run_structuring(item, pdir, agents)
                if not (pdir / "s2_targets.json").exists():
                    run_targets(item, pdir, agents, terms=not a.no_terms)
                if not (pdir / "s3_chosen.json").exists():
                    run_selection(item, pdir)
                return run_writer(item, pdir, agents)
            except QuotaExhausted:
                raise
            except Exception as e:  # noqa: BLE001  never leave a passage without questions
                r = run_baseline(item, pdir, agents)
                r["meta"]["notes"].append(f"pipeline failed ({type(e).__name__}: {e}); used the baseline")
                (pdir / "4_questions.json").write_text(json.dumps(r, indent=2, ensure_ascii=False))
                return r
        if a.mode == "baseline":
            return run_baseline(item, pdir, agents)
        try:
            if a.from_stage <= 1:
                c = stage1_conclusion(item, pdir, agents)
                if not c["argumentative"]:  # nothing to map: go straight to the baseline, and record why
                    r = run_baseline(item, pdir, agents)
                    r["meta"]["notes"].append("conclusion agent found no argument; used the baseline")
                    (pdir / "4_questions.json").write_text(json.dumps(r, indent=2, ensure_ascii=False))
                    return r
            if a.from_stage <= 2:
                stage2_structure(item, pdir, agents)
            if a.from_stage <= 3:
                stage3_analyst(item, pdir, agents, votes=a.analyst_votes)
            return stage4_writer(item, pdir, agents, max_depth=a.max_depth)
        except QuotaExhausted:
            raise
        except Exception as e:  # noqa: BLE001  a stage failed outright: never leave a passage without questions
            r = run_baseline(item, pdir, agents)
            r["meta"]["notes"].append(f"pipeline failed ({type(e).__name__}: {e}); used the baseline")
            (pdir / "4_questions.json").write_text(json.dumps(r, indent=2, ensure_ascii=False))
            return r

    t0, failed = time.time(), []
    if a.mode == "selectors":     # Stage 3 experiments: all passages together, several per request
        try:
            res = run_selectors(items, run_dir, agents, a.selectors, a.batch, a.rounds)
        except QuotaExhausted:
            res = {}
        for k, (iid, r) in enumerate(res.items(), 1):
            print(f"[{k}/{len(res)}] {iid}: " + ("; ".join(f"{n} {', '.join(v['picks'])}" for n, v in r.items())
                                                  or "pool questions written"))
        skipped = [it["intervention_id"] for it in items if it["intervention_id"] not in res]
        if skipped:
            print(f"no trees/targets (run --mode coverage first): {', '.join(skipped)}")
        failed = skipped
    else:
      with ThreadPoolExecutor(max_workers=a.workers) as ex:
        futures = {ex.submit(process, it): it for it in items}
        for k, f in enumerate(as_completed(futures), 1):
            iid = futures[f]["intervention_id"]
            try:
                r = f.result()
                if a.mode == "structure":
                    m = r["meta"]
                    flag = f", {len(m['problems_after_retry'])} problems left" if m["problems_after_retry"] else ""
                    print(f"[{k}/{len(items)}] {iid}: {len(r['trees'])} trees, "
                          f"tries: {m['attempts']['points']} + {m['attempts']['regression']}{flag}")
                    continue
                if a.mode == "select":
                    print(f"[{k}/{len(items)}] {iid}: {len(r['clarify'])} clarifications, {len(r['critique'])} critical; "
                          "benchmark: " + ", ".join(f"{t['at']} ({t['share']:.0%})" for t in r["chosen"]))
                    continue
                if a.mode in ("targets", "coverage"):
                    kinds = {}
                    for t in r["targets"]:
                        kinds[t["type"]] = kinds.get(t["type"], 0) + 1
                    print(f"[{k}/{len(items)}] {iid}: {len(r['targets'])} targets " + str(kinds))
                    continue
                fill = a.mode in ("pipeline", "full") and any("baseline" in n for n in r["meta"]["notes"])
                print(f"[{k}/{len(items)}] {iid}: {len(r['questions'])} questions" + (" (some from baseline)" if fill else ""))
            except QuotaExhausted:
                failed.append(iid)
                print(f"[{k}/{len(items)}] {iid}: not done (daily request limit)")
            except Exception as e:  # noqa: BLE001  keep going; the passage is reported as missing
                failed.append(iid)
                print(f"[{k}/{len(items)}] {iid}: FAILED {type(e).__name__}: {e}")

    if LLM.quota_hit:
        print(f"\nSTOPPED: {LLM.quota_hit}. Nothing more was sent. {len(failed)} passages not done; run the same "
              "command again after the limit resets (finished passages are skipped, cached calls are free).")
    llms = {id(x.llm): x.llm for x in agents.values()}.values()
    spend = {k: sum(l.stats[k] for l in llms) for k in ("calls", "input_tokens", "output_tokens", "thinking_tokens", "cost_usd")}
    (run_dir / "cost.json").write_text(json.dumps(spend, indent=2))
    cost_line = (f"Cost of the new calls: ${spend['cost_usd']:.2f} at list price "
                 f"({spend['input_tokens']:,} in, {spend['output_tokens']:,} out, {spend['thinking_tokens']:,} thinking); "
                 "cached calls cost nothing.")

    if a.mode in ("structure", "targets", "coverage", "select", "selectors"):
        print(cost_line)
        calls = sum(ag.llm.stats["calls"] for ag in {id(x.llm): x for x in agents.values()}.values())
        print(f"\nDone in {time.time() - t0:.0f}s: {len(items) - len(failed)} passages, {len(failed)} failed, "
              f"{calls} new model calls. Read {run_dir}/<id>/" + {"targets": "s2_targets.txt", "coverage": "s2_targets.txt", "select": "s3_chosen.txt"}.get(a.mode, "s1_trees.txt"))
        if a.mode == "coverage":
            print(f"Measure it: python3 experiments/coverage.py runs/full1 {run_dir}")
        if a.mode == "selectors":
            print(f"Compare them: python3 experiments/select_eval.py {run_dir}")
        return

    submission, framed = {}, {}
    for it in items:
        iid = it["intervention_id"]
        base = {k: it[k] for k in ("intervention_id", "intervention", "dataset", "schemes")}
        try:
            qs = read(run_dir / iid, 4)["questions"]
        except FileNotFoundError:
            qs = []
        submission[iid] = {**base, "cqs": [{"id": i, "cq": q["question"]} for i, q in enumerate(qs)] or "Missing CQs"}
        framed[iid] = {**base, "cqs": qs}
    (run_dir / "submission.json").write_text(json.dumps(submission, indent=2, ensure_ascii=False))
    (run_dir / "framed.json").write_text(json.dumps(framed, indent=2, ensure_ascii=False))

    calls = sum(ag.llm.stats["calls"] for ag in {id(x.llm): x for x in agents.values()}.values())
    print(f"\nDone in {time.time() - t0:.0f}s: {len(items) - len(failed)} passages, {len(failed)} failed, "
          f"{calls} new model calls ({calls / max(1, len(items)):.1f} per passage).")
    print(cost_line)
    print(f"Run folder: {run_dir}/   Score: sh question_scoring/evaluate.sh {run_dir}/submission.json {a.data}")


if __name__ == "__main__":
    main()
