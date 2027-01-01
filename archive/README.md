# Guide to the archive

These are the tools I built before the [argument tree](../argument_tree), plus the studies and test data that went with them. Nothing here is needed to run the current tool. You don't need to read any code to follow this page.

**To see a tool working:** download the repository and double-click the example file named below. It opens in your browser, with no set-up and no API key. On GitHub itself, these files show up as code, so there is a picture of each one here instead.

## The short version

| When | Tool | In one line | What happened to it |
| --- | --- | --- | --- |
| Oct to Dec | [Critical question generator](#1-critical-question-generator) | Reads an argument and writes three questions about its gaps | Couldn't reliably pick the best three questions |
| 22 to 23 Dec | [First argument tree](#2-first-argument-tree) | Shows a speech as a tree, in the speaker's exact words | Exact quotes read badly |
| 24 Dec | [Argument map](#3-argument-map) | The same idea in plain language | Asked the AI to do too much at once |
| 24 Dec | [Weak point finder](#4-weak-point-finder) | Leads you to the point you doubt most | You only chose between ready-made options |
| 24 Dec | [Premise builder](#5-premise-builder) | You work out what an argument needs to be true | Its seven types of argument were too limiting |
| 24 Dec | [Pick the best tree](#6-pick-the-best-tree) | The AI draws three trees and another AI picks one | Replaced by building the tree in small steps |
| 25 Dec on | [Argument tree](../argument_tree) | The AI takes small steps and code builds the tree | **The current tool** |

## The tools

### 1. Critical question generator

*Folder: `critical_question_generator/`. It used to be called `cqpipe`.*

It broke an argument into a tree, looked for gaps in the tree, picked three of the gaps and wrote a question about each.

- **Why it stopped:** the trees were good, but no way of choosing the best three questions clearly beat chance.
- **What lives on:** the idea of making the tree itself the tool, and the code that talks to the AI model.
- **Open first:** `example.html`, which is real output from the tool.

![An argument for banning peanuts on flights, shown as a tree beside the three questions the tool chose](pictures/critical_question_generator.png)

### 2. First argument tree

*Folder: `first_argument_tree/`. It used to be called `argtree`.*

The first try at showing the argument itself. You step through the tree and say whether each point follows. It has several versions, because I tried different ways of grouping the points.

- **Why it stopped:** it used exact quotes, which read badly, and it split sentences clumsily.
- **What lives on:** the idea of showing a speech as a tree you can click through.
- **Open first:** `example.html`.

![A short speech about banning plastic bags, shown as a tree with two objections](pictures/first_argument_tree.png)

### 3. Argument map

*Folder: `argument_map/`. It used to be called `argmap`.*

One AI model rewrote the whole speech as a map in plain language, and a second model checked it.

- **Why it stopped:** it asked the AI to do too much in one go.
- **What lives on:** plain wording instead of quotes, and the code that splits a speech into sentences.
- **Open first:** `example.html`.

![A short speech about scrapping a harbour levy, shown as a map running left to right](pictures/argument_map.png)

### 4. Weak point finder

*Folder: `weak_point_finder/`. It used to be called `crux`, meaning the point an argument turns on.*

You type in what someone is arguing. It then asks what you doubt, one choice at a time, until it reaches the exact point you disagree with and gives you a question to ask. It uses no AI while it runs.

- **Why it stopped:** you picked from options that the AI had written beforehand, so you weren't reasoning for yourself.
- **Open first:** `weak_point_finder.html`. This is the whole tool, so you can try it properly.

![The weak point finder asking what the reader doubts about cutting the fuel levy](pictures/weak_point_finder.png)

### 5. Premise builder

*Folder: `premise_builder/`. It used to be called `reason`.*

It had two halves. In one, you worked out for yourself what an argument needs to be true, then checked that against the speech. In the other, the AI did it for you and wrote a short brief.

- **Why it stopped:** it sorted every argument into one of seven fixed types, which was too limiting.
- **Open first:** `example.html`, which shows a brief. "New speech" and "Why would this be true?" only work with the program running.

![A brief listing what a speech about the fuel levy depends on, with a question for each point](pictures/premise_builder.png)

### 6. Pick the best tree

*Folder: `pick_the_best_tree/`. It used to be called `trees`.*

The AI drew three whole trees of the same speech. Another model chose the best one and asked for fixes.

- **Why it stopped:** it was replaced by the current argument tree, where the AI takes small steps and code puts the tree together.
- **Open first:** `example.txt`. It has no page, only text:

```
The library should stay open on Sundays  (1)
  - Children have nowhere else quiet to study  (2)
      - My son shares a room with two brothers  (3)
  - AGAINST: Sunday opening costs too much  (4)
      - Forty pounds a week is not too much  (5)
```

The examples for tools 2, 3, 5 and 6 use made-up speeches, with the AI's answers written in advance. They show what each tool looked like, not how well it worked. The peanut example in tool 1, and the texts in `run3/` and `run4/`, are public comments and debates by other people, so the opinions in them are theirs.

## The other folders

You can skip all of these unless you want to check how something was tested.

| Folder | What it holds | Worth opening |
| --- | --- | --- |
| `experiments/` | Studies of the question generator and of how trees should be arranged | `run3/` and `run4/`, which show the tool's output on the same six texts before and after a change |
| `experiments/nesting_study/` | Rough working scripts. They won't run on another computer | Nothing |
| `grading_data/` | Openings from US Supreme Court cases, marked with what the justices asked about | Nothing, it is raw data |
| `question_scoring/` | Scripts for marking questions as useful or not | Nothing |
| `data/` | The texts the old tools were tested on, and two old sets of instructions for the AI (the `whole_` files) | Nothing |
| `tests/` | Checks that the old tools still work | Nothing |

## Running the old code

The commands work from inside this folder:

```
cd archive
pip3 install requests pyyaml
python3 -m tests.test_argmap
python3 -m premise_builder.app
```

The test needs no API key. The premise builder needs a Gemini key.

Some files that other people made without a licence are left out, so a few experiments won't run from a fresh copy. They are listed in the [credits](../docs/credits.md). The simple comparison prompt here is also a new one, not the one behind the earlier scores.
