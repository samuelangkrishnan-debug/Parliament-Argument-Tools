# cqpipe — critical questions by finding contested premises

Four separate agents, each with its own prompt file and (optionally) its own model. They never
talk to each other: each stage writes a file, and the next stage reads it.

```
passage
   │
   ▼  1. CONCLUSION agent   whose argument is it, and what is its conclusion (quoted, or marked as inferred
                            with the sentences it's based on; checked by code)
1_conclusion.json
   │
   ▼  2. STRUCTURE agent    "why is this true?" from the conclusion, using only the text (every quote checked)
2_structure.json            code adds how much of the argument rests on each node
   │
   ▼  3. ANALYST agent      sees the whole tree; checks soundness, validity, definition against the
3_analysis.json             WUDC standard; rates importance 1-3; breaks down unclear points; marks duplicates
   │
   ▼  4. code ranks the open points (tree position x importance), then the WRITER agent writes a
                            question + framing for the top 3
4_questions.json            (questions are rule-checked by code; baseline fills any gap)
```

Normal path: **4 model calls per passage.** An agent is retried once if code finds a problem in its
output (a misquote, a missed check, a question that breaks a rule), so a messy passage costs up to 8.

## Setup

```bash
pip install requests                   # the pipeline
pip install sentence-transformers      # only for the official automatic score
export GEMINI_API_KEY=...              # or ANTHROPIC_API_KEY / OPENAI_API_KEY / DEEPSEEK_API_KEY
```

Pick models in `agents.json` (default: Gemini 3.1 Pro for every agent). `default` applies to every agent
unless one overrides it. Providers: `gemini`, `anthropic`, `openai`, `deepseek`. `temperature: null` uses
the model's own default:

```json
"default":  {"provider": "gemini", "model": "gemini-3.1-pro-preview", "temperature": null},
"analyst":  {"provider": "anthropic", "model": "claude-sonnet-5-5"}
```

## Run

```bash
python run.py --data data/validation.json --limit 20                    # the pipeline
python run.py --data data/validation.json --limit 20 --mode baseline    # Prompt 16 alone, to compare
python run.py --data data/validation.json --ids MT_45                   # one passage, to read through
```

Every run gets a folder:

```
runs/<run>/
   config.json         models and settings used
   submission.json     bare questions, shared-task format, for scoring
   framed.json         questions with their framing, for the app
   MT_45/
      1_conclusion.json  2_structure.json  3_analysis.json  4_questions.json
      logs/            the exact prompt each agent received, and its raw reply
```

## Rerun from any stage

Edit a prompt, or fix a file by hand, then rerun only what comes after it:

```bash
python run.py --data data/validation.json --run runs/<run> --from-stage 3    # new analyst, same trees
```

Useful for finding where a bad question came from: fix the tree by hand in `2_structure.json`, rerun
from stage 3, and see whether the question gets better.

## The files

| File | Written by | Contains |
| --- | --- | --- |
| `prompts/1_conclusion.md` | you | Conclusion agent's instructions |
| `prompts/2_structure.md` | you | Structure agent's instructions |
| `prompts/3_analyst.md` | you | Analyst's instructions |
| `prompts/standard.md` | you | The WUDC standard the analyst applies |
| `prompts/4_writer.md` | you | Writer's instructions, framing patterns, question rules |
| `prompts/baseline.md` | Kanadan | Prompt 16, used to compare and as a fallback |
| `cqpipe/stages.py` | code | The four stages: read file, run agent, check output, write file |
| `cqpipe/scoring.py` | code | Load, duplicate grouping, ranking |
| `cqpipe/checks.py` | code | Quote matching, structure checks, question rules |
| `cqpipe/agents.py` | code | Loads a prompt file, calls the agent's model, logs everything |
| `cqpipe/llm.py` | code | Talks to Anthropic / OpenAI / Gemini; caches every reply in `.cache/` |

## Stage 1 experiments (coverage)

The cheapest way to test a change to the regression: build the trees and targets only (pass 1 comes
from the cache; no terms call, no writer), then measure how many of the benchmark's useful reference
questions the targets cover. Prompt variants live beside the original (`prompts/s1b_regression_v1.md`)
and are swapped in with `--prompt`.

```bash
python3 run.py --data data/validation.json --limit 30 --mode coverage --run runs/cov_v1 --prompt regression=s1b_regression_v1.md
python3 experiments/coverage.py runs/full1 runs/cov_v1          # coverage and per-target labels, side by side
python3 experiments/classify_missed.py runs/cov_v1/coverage/missed_useful.json   # what is still missed, by kind
```

`--no-terms` skips the unclear-terms call in the other modes too (it only feeds clarifications).

## Score

```bash
sh tools/evaluate.sh runs/<run>/submission.json data/validation.json      # official automatic score
python tools/hand_score.py export runs/A/submission.json runs/B/submission.json --out sheet.csv
python tools/hand_score.py score sheet.csv                                # % Useful per run, from your labels
```

The automatic score misses valid questions that don't resemble a reference, so final numbers
come from hand labels (blind: the sheet hides which run each question came from).
Baseline to beat: ELLIS Alicante, 67.6% useful.

## Options

| Flag | Default | What it does |
| --- | --- | --- |
| `--analyst-votes N` | 1 | Run the analyst N times and take the majority (N more calls) |
| `--max-depth N` | 2 | Levels of breakdown before "unclear" counts as contested |
| `--workers N` | 4 | Passages processed in parallel |

## Tests

```bash
python -m tests.test_mt45          # all four agents on MT_45, every retry path, a hand edit + rerun
python -m tests.test_robustness    # quote matching, rules, vote merging, a model returning garbage
```

The tests use a scripted fake model: they prove the code works, not that the questions are good.

## Keeping test passages out of the prompts

Every example in `prompts/` is made up. Don't paste text from `data/validation.json` or `data/test.json`
into a prompt: the agents would then be scored on passages they were shown, and results would look
better than they really are.

## Sam's pipeline (being built stage by stage)

Designed in the "My Pipeline — Design" doc. All four stages are built (Stage 3 in a first version).

**Stage 1: structuring, in two passes.** Pass 1 lists every argumentative statement as an exact
quote, numbered. Pass 2 is the "what must be true?" regression, for the passage's speaker: for each
claim, first list what would have to be true for it to hold (each necessary, together enough; facts,
principles, predictions, values), then match the speaker's points to those requirements. Every
answered requirement is asked "why is this true?" again; whatever the speaker leaves unargued is a
dangling end, and every path ends in one. A point covering only part of a requirement splits it.
Objections hang on the requirement they attack. Code checks each pass, gives one retry with the
problems listed, keeps what is valid, and numbers everything (1, 1.1, 1.1.1, ...). Exactly one tree is
the speaker's MAIN claim (always tree 1); claims that work towards it go under it as requirements, and
claims that don't are side trees. Points the speaker concedes are listed as conceded and can never be
the main claim.

    python3 run.py --data data/validation.json --limit 5 --mode structure

Each passage folder gets `s1_trees.txt` (read this), `s1_trees.json`, `s1_points.json` (pass 1) and
`logs/`. In `s1_trees.json`, `meta` lists anything code had to fix.

Files: `prompts/s1a_points.md`, `prompts/s1b_regression.md` (the prompts), `cqpipe/structuring.py`.
Test: `python3 -m tests.test_structuring`

**Stage 2: the list of targets.** Extracts and labels Stage 1's dangling ends (with their kind), adds
unstated conclusions, unclear terms (one AI call: words the argument depends on that can be read two
ways, both readings required, the word checked against the speaker's point) and set-aside points,
and gives every target its context from the tree: what it is needed for (with the speaker's words
where they argue it), what else that step needs and whether it is argued, and any objection.

    python3 run.py --data data/validation.json --ids <ids> --mode targets --run runs/<name>

Uses the Stage 1 files already in `runs/<name>/<id>/` if they exist, otherwise runs Stage 1 first.
Each passage gets `s2_targets.txt` (read this), `s2_targets.json` and `logs/`.
Files: `prompts/s2_terms.md`, `cqpipe/targets.py`. Test: `python3 -m tests.test_targets`

**Stage 3: choosing what to ask (version 1).** Code only, on the speaker's main argument alone (Stage 1
marks it; claims that work towards it are requirements under it). Two sections, as in the app:
CLARIFICATIONS (unclear conclusions and unclear terms; the viewer can dismiss any they already
understand), then CRITICAL ANALYSIS (dangling ends). Within each, closest to the claim first (the claim
gets 100%, split equally between its requirements, then equally again at each level down; ties: fewer
levels down, then tree order), one target per spot. The benchmark's 3: an unclear conclusion first
(then nobody knows what the argument is), otherwise the critical-analysis questions. Clear unstated
conclusions and set-aside points are not picked. No filter for basic assumptions yet.

    python3 run.py --data data/validation.json --ids <ids> --mode select --run runs/<name>

Runs Stages 1 and 2 first if their files are missing. Each passage gets `s3_chosen.txt` (the benchmark's
3, the two sections, then the full ranking with the reason anything was skipped) and `s3_chosen.json`.
File: `cqpipe/selection.py`. Test: `python3 -m tests.test_selection`

**Stage 4: the writer.** One AI call turns the benchmark's 3 targets, plus the clarifications for the
app, into questions with a framing sentence each. Code checks every question (a single ask ending in
"?", makes sense on its own, mostly the passage's or the target's own words); one retry; the baseline
fills in if fewer than 3 come out. Writes `4_questions.txt` / `4_questions.json`.

**The whole pipeline, then the score:**

    python3 run.py --data data/validation.json --mode full --run runs/<name> --limit 30
    python3 run.py --data data/validation.json --mode baseline --run runs/<name>_base --limit 30
    python3 tools/official_evaluation.py --metric similarity --input_path data/validation.json --submission_path runs/<name>/submission.json --threshold 0.6

`--mode full` reuses any stage already done in that run folder. The run folder gets `submission.json`
(bare questions, for scoring) and `framed.json` (with framings, for the app).
Files: `prompts/s4_questions.md`, `cqpipe/writer.py`. Test: `python3 -m tests.test_writer`

