# cqpipe — critical questions by finding contested premises

Four separate agents, each with its own prompt file and (optionally) its own model. They never
talk to each other: each stage writes a file, and the next stage reads it.

```
passage
   │
   ▼  1. CONCLUSION agent   whose argument is it, and what is its conclusion (exact quote, checked by code)
1_conclusion.json
   │
   ▼  2. STRUCTURE agent    "why is this true?" from the conclusion, using only the text (every quote checked)
2_structure.json            code adds how much of the argument rests on each node
   │
   ▼  3. ANALYST agent      sees the whole tree; checks soundness, validity, definition against the
3_analysis.json             WUDC standard; breaks down unclear points; marks duplicates
   │
   ▼  4. code ranks the open points, then the WRITER agent writes a question + framing for the top 3
4_questions.json            (questions are rule-checked by code; baseline fills any gap)
```

Normal path: **4 model calls per passage.** An agent is retried once if code finds a problem in its
output (a misquote, a missed check, a question that breaks a rule), so a messy passage costs up to 8.

## Setup

```bash
pip install requests                   # the pipeline
pip install sentence-transformers      # only for the official automatic score
export ANTHROPIC_API_KEY=...           # or OPENAI_API_KEY / GEMINI_API_KEY
```

Pick models in `agents.json`. `default` applies to every agent unless one overrides it:

```json
"default":  {"provider": "anthropic", "model": "claude-sonnet-5-5", "temperature": 0},
"analyst":  {"provider": "gemini", "model": "gemini-2.5-pro"}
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
