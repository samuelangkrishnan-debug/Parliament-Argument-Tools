# argtree: an argument tree you think through yourself

argtree turns a speech into a tree of the speaker's own argument, then walks the reader through it, one
step at a time. It is built for parliamentarians, starting with small legislatures (CPA Small Branches)
with few researchers and many demands on members' time.

The reader does the thinking, and the AI does as little as it can:

- **By default, the tree holds only what the speaker said.** Each box is one of the speaker's points: a
  one-line summary in their own words, with the exact quotes it comes from, linked to where they were said.
  The AI adds no premises of its own, so there is nothing for it to slant.
- **The reader judges each step.** Clicking a point zooms to it and the reasons under it, and the
  question sits on the tree between them: "if all of these are true, must this be true?" (asked of reasons
  that work together as one group). Where no reasons are given, it asks whether to take the point at face
  value. The reader records a verdict, adds the premises they
  think are missing and the questions they want answered (these go into the tree), and keeps notes.
- **Suggestions come only when switched on.** Two switches, both off by default:
  - **Argument-type suggestions** (purple, dashed). Each step is matched to a type of argument from
    Walton, Reed and Macagno's compendium of argumentation schemes. The page shows which of that type's
    usual premises the speaker stated and which they did not, plus that type's standard questions.
  - **AI suggestions** (red, dotted). An AI breakdown of what else would have to be true for the
    argument to hold, from the critical-question pipeline (below).

  Either kind can be installed into the reader's own tree or dismissed.
- **Cheap.** A tree costs one request to Gemini Flash-Lite (the statements) and one to Gemini 3.5 Flash-Lite (the
  structure); the checklist adds one 3.5 Flash-Lite and one 3.1 Flash-Lite request, and AI suggestions one Gemini Pro
  request. Models per step are set in `argtree/agents.json`.

The page is a single HTML file that works offline. The reader's work is saved in their browser and can
be exported to a file and imported again.

## Setup

```
pip3 install requests pyyaml
export GEMINI_API_KEY=...
```

Keep the key out of every file in this folder: set it in the terminal, or in `~/.zshrc`.

## Run

A passage from a dataset:

```
python3 -m argtree.run --data data/validation.json --ids CLINTON_199_2 --walton --ai
open runs/argtree/CLINTON_199_2/map.html
```

Any speech saved as a text file (`--speaker` names the speaker if the text doesn't start with `NAME:`):

```
python3 -m argtree.run --text speech.txt --speaker MINISTER --walton
open runs/argtree/speech/map.html
```

| Flag | What it does |
| --- | --- |
| `--walton` | Adds the checklist (argument types): 2 Flash-Lite requests (choosing the type, then phrasing it) |
| `--ai` | Adds AI suggestions (1 Gemini Pro request) |
| `--ids A,B` / `--limit N` | Which passages of `--data` to build |
| `--page-only` | Rebuilds `map.html` from an existing `map.json`, with no requests (after editing the page) |
| `--out DIR` | Where to write (default `runs/argtree`) |

Each passage gets a folder with `map.json` (the tree), `map.html` (the page) and `logs/` (every prompt
sent and every reply).

## How it works

By default (`--structure speaker`) the tree follows the speaker's own connecting language. Code first
finds the connectives and signposts in the speech ("because", "since", "as", "so", "therefore", "which
means", "for example"; "but"/"however" as advisory contrasts) with `argtree/discourse.py`. One AI request
(`argtree/prompts/map.md`) then splits the speech into units, each an exact quote, and links them, with
those connectives given as binding. Code checks the map (`argtree/guided.py`): every quote is in the speech
word for word, every sentence is used, every link word was actually said, and every binding connective
appears as a link in the direction it gives. A map that breaks one is sent back once with the mistakes
listed; if it still breaks one, code imposes the speaker's link. Links carry the speaker's word on the page
("since…", "…so"); links the speaker gave no word for are marked as the AI's reading. Boxes hold the
speaker's exact words.

Two versions add a CQ-tree-style middle layer on top of that map (each one more request):

- `--structure synth` (`argtree/synth.py`, prompt `synth.md`): the AI groups the speaker's boxes under
  **main premises**, up to three levels, tagged **AI inferred** on the page. Code holds it to the text: a
  box the speaker linked with a reason, result or example connective stays under the box they attached it
  to; every box is filed once; a main premise has at least two things under it, takes at least half its
  content words from the boxes under it, and adds no overstatement and no "not"; a failing one is removed
  and its children move up.
- `--structure frame` (`argtree/frame.py`, prompt `frame.md`): the AI only picks the conclusion's
  argument type from the Walton compendium, fills its slots with phrases from the passage, and files the
  speaker's boxes under that type's premises. A premise with more than three boxes must get its own type,
  so the tree goes down level by level (at most three). Premise wording comes from the compendium's
  templates (then smoothed into plain grammar); a speaker box that says a premise outright is tagged
  "Premise (said)"; premises nobody argues go to the Checklist.

On the page, reasons point up into the claim they support. Reasons that work together join a bar, and
one arrow goes from the bar to the claim; the question sits on that arrow ("Given that X, must it be true
that Y?"). A solid line with a word above the box ("since…") is the speaker's own link; a dashed line is
the AI's reading. Points the AI could not connect to the argument are kept out of the tree and listed under
"not connected" (bottom right), with its reason. Lists the speaker announces ("First … Second …") are a
binding signal too: their items must hang from the same claim.

`--structure code` is the stricter variant: code does the splitting too, and the AI only places what the
speaker left unconnected.

The two earlier versions are kept for comparison: `--structure free` (the AI groups and summarises the
statements, table below) and `--structure walton` (the argument type's premises are the groups).

| Stage | What happens | Model | File |
| --- | --- | --- | --- |
| 1. Statements | Every argumentative statement in the speech, as an exact quote. Code checks each quote is really in the speech. | Flash-Lite | `prompts/s1a_points.md` (shared with the CQ pipeline) |
| 2. Points | Groups the statements into points: statements that only restate, spell out, narrow or illustrate a claim join that claim's point; a statement offered as a reason to believe another stays separate. Each point gets a one-line gist in the speaker's own words (code checks its words come from those statements; if not, the quotes are used instead). Then: the conclusion (what the speaker needs the audience to accept, which may be implied, e.g. a comparison with the opponent), which points support which, in groups (reasons that only work together vs independent ones), objections and replies, asides. Code checks every statement is used once, that only the speaker's points are reasons, and that there are no loops. One retry, then code keeps what is valid; anything left is shown as "not placed", never dropped. | Gemini 3.5 Flash-Lite | `argtree/prompts/structure.md`, `argtree/core.py` |
| 3. The tree | Builds `map.json`: each point with its gist and its quotes, linked to their place in the speech. | code | `argtree/core.py` |
| 4. Argument types (`--walton`) | For each step: the scheme it fits, its slots filled with the speaker's words, and which reasons state which premise. The premises themselves are written by code from the scheme library's own wording, not by the AI. | 3.5 Flash-Lite, then 3.1 Flash-Lite to phrase it | `argtree/prompts/schemes.md`, `argtree/walton.py` |
| 5. AI suggestions (`--ai`) | The CQ pipeline's "what must be true?" breakdown, run on the same statements. What the speaker argued becomes "this covers …" on their statement; the rest becomes AI suggestions under the nearest claim they made. | Gemini Pro | `prompts/s1b_regression_v1.md`, `argtree/suggest_ai.py` |
| Page | The collapsible tree, run-through, switches, notes, speech view and outline. The wording of the run-through prompts is in the `T` block at the top of the script. | — | `argtree/viewer.html`, `argtree/page.py` |

Models per stage are set in `argtree/agents.json`. If stage 4 or 5 fails, the tree is still written
without it.

## Tests

```
python3 -m tests.test_argtree
```

This runs every stage with a scripted fake model (no requests). It proves the code works, not that the
trees are good.

## Folders

| Folder | What it holds |
| --- | --- |
| `argtree/` | The argument tree: stages, prompts, the page, the scheme library (`schemes/`) and the D3 drawing library (`vendor/`) |
| `cqpipe/` | The critical-question pipeline. argtree reuses its statements pass, its "what must be true?" breakdown and its model code |
| `prompts/` | The CQ pipeline's prompts (two are shared with argtree) |
| `run.py`, `agents.json` | The CQ pipeline's command and model settings |
| `experiments/` | Studies: coverage, selectors, the classifier, and `grading/` (ChangeMyView and Supreme Court grading sets) |
| `data/` | CQs-Gen validation and test sets, and the two grading sets |
| `tests/` | Tests with a fake model, one per part |
| `tools/` | The official CQs-Gen scorer and the hand-scoring sheet |
| `runs/`, `.cache/` | Outputs and saved model replies; not committed |

## The critical-question pipeline (cqpipe)

The research pipeline argtree grew out of. It generates critical questions for a passage and is
benchmarked on the CQs-Gen shared task. Changes and results are recorded in the Change Log doc.

1. **Structuring.** The statements pass (shared with argtree), then the "what must be true?"
   regression: for each claim, what would have to be true for it to hold, matched against the
   speaker's points, asked again of every answered requirement, until each path ends in something the
   speaker left unargued. A counter-case check adds the requirements that rule out obvious ways the
   claim could fail. Prompt `prompts/s1b_regression_v1.md`, code `cqpipe/structuring.py`.
2. **Targets.** Dangling ends, points not broken down, stated claims and unclear terms
   (`cqpipe/targets.py`, `prompts/s2_terms.md`).
3. **Selection.** Picks which targets to ask about (`cqpipe/selection.py`; the alternatives tried are in
   `cqpipe/selectors.py`).
4. **Writer.** Turns the chosen targets into questions (`cqpipe/writer.py`, `prompts/s4_questions.md`).

```
python3 run.py --data data/validation.json --mode full --run runs/<name> --limit 30
python3 run.py --data data/validation.json --mode baseline --run runs/<name>_base --limit 30
python3 tools/official_evaluation.py --metric similarity --input_path data/validation.json --submission_path runs/<name>/submission.json --threshold 0.6
```

Other modes: `--mode structure`, `targets`, `select` and `coverage` stop after that stage; each reuses
the stages already in the run folder. `--prompt regression=<file>` swaps in a prompt variant.
Tests: `python3 -m tests.test_structuring` (and `test_targets`, `test_selection`, `test_writer`,
`test_selectors`, `test_grading`).

## Keeping test passages out of the prompts

Every example in a prompt is made up. Never paste text from `data/validation.json` or `data/test.json`
into a prompt: the system would then be scored on passages it was shown. After changing a prompt,
check it shares no 6-word run with either file. The test set stays untouched until final scoring.

## Credits and licences

- Argumentation schemes: Walton, Reed and Macagno (2008), *Argumentation Schemes*, Cambridge University
  Press, as encoded by
  [Austin-Routt/walton-argumentation-schemes-for-carneades-4](https://github.com/Austin-Routt/walton-argumentation-schemes-for-carneades-4)
  (MPL-2.0; see `argtree/schemes/NOTICE.md`).
- [D3](https://d3js.org) v7.9.0 (ISC licence; `argtree/vendor/LICENSE-d3.txt`).
- CQs-Gen shared task data and scorer (`data/`, `tools/`); baseline prompt from Kanadan
  (`prompts/baseline.md`).
