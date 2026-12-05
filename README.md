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

Designed in the "My Pipeline — Design" doc. Only Stage 1 exists so far.

**Stage 1: structuring and gaps, in three passes.** Pass 1 lists every argumentative statement as an
exact quote, numbered. Pass 2 builds "why is this true?" trees from that list; counters are their own
trees that point at whatever they attack. Pass 3 reconstructs what each step leaves unsaid (enthymeme
reconstruction): for every branch, a gist, whether the premises alone could argue either way, the
"twist" that turns an inferred link into the specific belief it hides (Habernal et al. 2018), then
detect-then-list the missing premises (Stahl et al. 2023; Chakrabarty et al. 2021). Code checks each
pass, gives one retry with the problems listed, keeps what is valid, numbers everything (1, 1.1, 1.1a,
1.1a.1, ...), and labels every question region: missing conclusion, missing warrant, missing premise,
and unsupported (said, but with no reason under it).

    python3 run.py --data data/validation.json --limit 5 --mode structure

Each passage folder gets `s1_trees.txt` (read this; the GAPS list is at the bottom), `s1_trees.json`
(trees, `gaps`, and pass 3's working per branch in `steps`), `s1_points.json` (pass 1) and `logs/`.
In `s1_trees.json`, `meta` lists anything code had to fix.

Files: `prompts/s1a_points.md`, `prompts/s1b_trees.md`, `prompts/s1c_gaps.md` (the prompts), `cqpipe/structuring.py`.
Test: `python3 -m tests.test_structuring`

**Stage 2: the list of targeted sections.** One speaker at a time (the passage's own speaker; another
person's argument would be a separate run). Collects that speaker's gaps from Stage 1, adds the points
pass 2 set aside (anything asserted can be questioned), and finds unclear terms: words the argument
depends on that can be read two ways (one AI call; it must give both readings, and code checks the word
is really in the speaker's point). Code then attaches each target's context from the tree: the step,
the premises it works with, the points it supports up to the claim, and what a counter attacks.

    python3 run.py --data data/validation.json --ids <ids> --mode targets --run runs/<name>

Uses the Stage 1 files already in `runs/<name>/<id>/` if they exist, otherwise runs Stage 1 first.
Each passage gets `s2_targets.txt` (read this) and `s2_targets.json`.
Files: `prompts/s2_terms.md`, `cqpipe/targets.py`. Test: `python3 -m tests.test_targets`

**Old Stage 2 (superseded 5 Dec: finding gaps now happens in Stage 1 pass 3; writes s2_nli_targets).** A set of premises must be true for the argument to hold;
the questions go to the ones the speaker didn't answer, ranked by how central they are.
Splitting is the only generative-AI step (3 runs, keep what 2+ agree on, speaker names masked);
importance, matching and ranking are code, and "answered?" / "necessary?" are checked by a small
local NLI classifier.

    pip3 install torch transformers sentencepiece protobuf     # once, for the NLI checker (~2 GB)
    python3 run.py --data data/validation.json --ids <ids> --mode evaluate --run runs/<name>

Uses the Stage 1 trees already in `runs/<name>/<id>/` if they exist, otherwise runs Stage 1 first.
Each passage gets `s2_targets.txt` (read this) and `s2_targets.json`. Without torch it falls back to
Gemini for the checks (`--checker llm`), and says so.
Files: `prompts/s2_split.md`, `prompts/s2_check.md`, `cqpipe/evaluation.py`. Test: `python3 -m tests.test_evaluation`
