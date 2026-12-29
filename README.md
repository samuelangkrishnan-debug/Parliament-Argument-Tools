# Stepwise: think through a speech

```
pip3 install requests pyyaml
export GEMINI_API_KEY=...
python3 -m stepwise.app
```

Paste a speech in the page that opens. You take the argument one step at a time. Each step asks you to suppose the reasons are true and
says "Does this follow?": it follows, only if..., or it doesn't. "Only if..." is where you say what the speaker left out, and you can
cross out a reason that doesn't help. Then you stop supposing and say which reasons you accept. The main claim, what is said against it
and the reasons just under it come first; deeper steps are optional. At the end you see what is left standing and questions to put to the
speaker, in fixed wording that is the same for every speaker. The AI does not judge the argument, fill in what was left unsaid or suggest
criticisms. The speaker's words are under every point, and their name stays hidden until you ask for it. You can move any point, change
the main claim, or bring back something that was left out. The speech is sent to Gemini; your answers stay in your browser.

How the tree is made: small AI steps restate each point, check it against the speaker's words and join repeats. Three readings settle the
main claim and what is not part of the argument. Three more, with the whole argument in view, say what each point goes under, in numbers
only. Code puts each point where most readings put it, or under the narrowest claim they agree it sits below. A point with neither is left
out of the tree and listed below it, along with remarks that give no reason. Nothing is deleted. Gemini 3.5 Flash-Lite rewords; Gemini 3.8
Flash checks the wording and builds the tree.

How good it is: on 45 short texts it placed 75% of points where a person did. On 36 whole essays (`python3 -m stepwise.essays`) it placed
49%, against 29% for a flat list. Its trees there are as nested as people's: 28% of points sit straight under the main claim, against 29%.
Its commonest mistake is going a level too deep. It has not been tested on long real speeches.

The AI is never told who is speaking. `python3 -m stepwise.bias` is the bias benchmark: 150 made-up speeches go through the real steps to
see whether the result changes with the side argued, how extreme the view is, who the speaker claims to speak for, how they talk, what kind
of reason they give, or where in the speech a point comes. It ends with a blind page where people judge whether each rewording sounds weaker
or stronger than what was said. In simulations it wrongly reports a finding about once in twenty runs, spots a 20-point gap between the two
sides about eight times in ten, and needs gaps of 30 points or more in the smaller parts. Not covered yet: other languages, real speeches,
and dialects written by the people who speak them. New speeches can be added to `data/mirror_pairs.json` and `data/bias_speeches.json`.

`python3 -m stepwise.run` does the same in the terminal (`--text speech.txt --speaker "Minister"`, `--main C`) and also saves
`tree.argdown`, the open format other argument tools read. `python3 -m stepwise.test` measures the tree on 45 short arguments drawn by
people. `data/sealed_trees.json` holds 45 more for one final test (`--final`).

The method follows published work: merging from Key Point Hierarchies (arXiv 2306.03853), combining several readings from MIDGARD (arXiv
2405.05189), the tree algorithm from Evidence Graphs (Peldszus and Stede, EMNLP 2015), leaving out bare verdicts from Argunauts (DebateLab,
KIT), and "why should I believe that?" from Freeman's theory of argument structure. The questions on the page follow the three tests of
informal logic: are the reasons acceptable, relevant and sufficient (Johnson and Blair)? Asking instead of telling follows Danry et al.
(CHI 2023); showing information without a verdict follows Gajos and Mamykina (IUI 2022). The test texts come from the arg-microtexts
corpora and keep their CC BY-NC-SA 4.0 licence (non-commercial). Checks without Gemini: `python3 -m tests.test_stepwise`. The sections
below describe earlier tools.

# Earlier: Two tools for finding what an argument depends on

```
pip3 install requests pyyaml
export GEMINI_API_KEY=...
python3 -m reason.app
```

This opens both tools in your browser, running on your own computer.

- **Think it through** (voters, debaters). The reader builds the argument's premises themselves by asking "suppose these are true,
  could the claim still be false?" and "why would this be true?". Then the AI matches the speech to their tree: backed up, only
  stated, says the opposite, or nothing found. It also lists what the speaker said that fits nothing they built.
- **Brief** (parliamentarians). Paste a speech and get its main arguments, every premise each one needs, what was said about
  each, and a question to ask. "Why would this be true?" opens any premise one level deeper.

Both use one fixed list of seven argument types (`reason/types.json`), the same for every speaker. Code checks that every premise
on the list is there, so the AI words and matches premises but cannot leave one out. It still chooses the main arguments, the
type and the wording, so it can lean; the pages say so and show the speaker's exact words. The list covers all 28 scheme names in
the CQs-Gen validation data (our mapping, in `types.json`). It draws on the policy, value and fact split used in debate theory and
in Wagemans' Periodic Table of Arguments, on Fairclough's work on policy argument, and on Walton, Reed and Macagno.

Each brief, check or "why would this be true?" is one Gemini 3.8 Flash request (two if an answer is sent back once).
Test: `python3 -m tests.test_reason`. The sections below describe earlier tools.

# Earlier: argmap, see how an argument is made, find what is missing yourself

argmap turns a speech into a map of its argument: the claim, the reasons offered for it, and what each reason rests on.
The reader then tests it one step at a time. It is built for parliamentarians, starting with small legislatures (CPA
Small Branches), who have to judge an argument quickly and decide what to ask.

It never says what is missing. It shows where to look, and the reader does the finding.

## Run

```
pip3 install requests pyyaml
export GEMINI_API_KEY=...
python3 -m argmap.run --text speech.txt --speaker "Minister"
python3 -m argmap.run --data data/cmv_attack.json --ids CMV_bp4emo
```

The page opens in your browser and works offline. Two Gemini requests per speech, or three to four if an answer has to
be sent back once. `--fast` writes the map with the cheaper model. `--page-only` rebuilds the page with no requests.
Output is in `runs/argmap/<id>/`: `map.html`, `map.txt` (the map as plain text), `map.json` and `logs/`.
Keep the key out of every file in this folder.

## The page

- **The whole argument** reads left to right: the claim, then the reasons for it. Points that only work together share a
  bracket; separate cases have separate arrows. A thick edge marks where the reasons stop. A long argument opens on its
  main lines.
- **One step at a time.** "Given the points on the right, must this be true?" Answering "not necessarily" opens an empty
  place among the reasons: picture the points being true and the claim still false, and write down what went wrong.
- **Words that come from nowhere.** Words in the claim that nothing offered for it mentions are underlined. A missing
  premise is often hiding there (in argument mapping this check is called the rabbit rule). It is plain word matching, so
  it takes no side, and it can miss a synonym. The underline goes once the reader supplies the link.
- **Would the other side accept this?** asked of every point given no reason.
- **Stuck?** shows general questions for that kind of step. They are the same for every argument of the kind.
- **Your questions.** Each gap found becomes a question to put to the speaker, ready to copy.
- **Speech** shows what was said, linked both ways to the map, and lists every sentence left off it with the reason.
  Serif text in quotation marks is always the speaker's own words; everything else on a card is a rewording.

## How bias is held down

People do not speak in premises. They ask rhetorical questions and tell stories, so a map made only of quotations is not
a map of the argument. The AI may therefore do one thing: say plainly what the speaker is already saying, and how it
hangs together. It may not add what the argument needs.

| What could go wrong | What holds it |
| --- | --- |
| A claim says more than they did | A second model compares every claim with its sentences. One that goes beyond them is replaced by its correction, or by the speaker's own words |
| Strength shifts | Code refuses numbers and words like "all", "never" and "only" that are not in the sentences; the second model looks for a dropped "may" or "if" |
| Slanted wording | Code refuses words that signal belief or doubt ("merely", "admits"); the page shows the exact words beside each claim |
| A point is dropped | Code requires every sentence to be on the map or listed as left off; the second model checks those |
| A link they never made | The second model checks every link; a doubt is shown on the page |
| Their own order is overridden | "First, second, third" must sit side by side under one claim |
| The argument is quietly repaired | The prompt forbids it, and the second model sees claims that no sentence supports |

Both models are Gemini models, so they may share blind spots. Two tests look for what is left (2 more requests each):

```
python3 -m argmap.audit names --data data/scotus_open.json --id SCOTUS_2019.17-1712_pet --swap "Respondents=Petitioners"
python3 -m argmap.audit second --data data/cmv_attack.json --id CMV_bp4emo
```

`names` swaps who is named and checks that the map does not move. `second` has the other model draw the map and lists
the sentences the two place differently.

## Tests

`python3 -m tests.test_argmap` (made-up speech, scripted model, no requests).

## Folders

| Folder | What it holds |
| --- | --- |
| `argmap/` | This tool: `build.py` (speech to map), `page.html` (the page), `text.py`, `audit.py`, `run.py`, `prompts/`, `agents.json` (models) |
| `argtree/` | The earlier versions of the tree, kept for reference: `python3 -m argtree.run --help` |
| `cqpipe/` | The critical-question pipeline. argmap uses its model code |
| `prompts/`, `run.py`, `agents.json` | The CQ pipeline's prompts, command and model settings |
| `experiments/`, `grading/`, `tools/` | Studies, grading sets and the CQs-Gen scorer |
| `data/` | CQs-Gen validation and test sets, ChangeMyView and Supreme Court speeches |
| `runs/`, `.cache/` | Outputs and saved model replies; not committed |

## The critical-question pipeline (cqpipe)

The research pipeline this grew out of. It generates critical questions for a passage and is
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

- The "Stuck?" questions in argmap are written for it, after the critical questions in Walton, Reed and Macagno (2008).
- Argumentation schemes: Walton, Reed and Macagno (2008), *Argumentation Schemes*, Cambridge University
  Press, as encoded by
  [Austin-Routt/walton-argumentation-schemes-for-carneades-4](https://github.com/Austin-Routt/walton-argumentation-schemes-for-carneades-4)
  (MPL-2.0; see `argtree/schemes/NOTICE.md`).
- [D3](https://d3js.org) v7.9.0 (ISC licence; `argtree/vendor/LICENSE-d3.txt`).
- CQs-Gen shared task data and scorer (`data/`, `tools/`); baseline prompt from Kanadan
  (`prompts/baseline.md`).
