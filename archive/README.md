# Archive

Earlier tools and studies. The current tool, `argument_tree/`, uses nothing in here.

## Tools, oldest first

| Folder | What it was | Why it was replaced |
| --- | --- | --- |
| `critical_question_generator/` (was `cqpipe`) | Found the gaps in an argument and picked three questions to ask about it. Open `example.html` to see its output | No way of picking the best three questions clearly beat chance |
| `first_argument_tree/` (was `argtree`) | The first attempt at showing the argument itself as a tree | Used exact quotes, which read badly, and split sentences clumsily |
| `argument_map/` (was `argmap`) | A plain-language map of the argument, made in one request and checked by a second model | Asked the AI to do too much at once |
| `weak_point_finder/` (was `crux`) | A phone page that led the reader to the weakest point of an argument | Readers chose from options the AI had written, so they weren't reasoning for themselves |
| `premise_builder/` (was `reason`) | The reader built the premises themselves, or got a short brief | Its fixed list of argument types was too limiting |
| `pick_the_best_tree/` (was `trees`) | The AI drew three whole trees and another model picked the best | Replaced by `argument_tree/`, where the AI takes small steps and code builds the tree |

## Everything else

| Folder | What it holds |
| --- | --- |
| `experiments/` | Studies of the question generator, and of how trees should nest. The scripts in `nesting_study/` are rough working files that won't run elsewhere |
| `grading_data/` | Supreme Court openings marked with the questions the justices asked |
| `question_scoring/` | Scripts for scoring questions |
| `data/` | Test texts for the tools above |
| `tests/` | Checks that run without an API key |

## Running something

Work from this folder, for example:

```
cd archive
pip3 install requests pyyaml
python3 -m tests.test_argmap
python3 -m premise_builder.app
```

A few files that came from other people without a licence are not included, so some experiments won't run from a fresh copy. They are listed in [credits](../docs/credits.md). The simple comparison prompt here is also a new one, not the one behind the earlier scores.
