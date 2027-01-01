# Argument tools for parliaments

Members of parliament hear more arguments than anyone has time to think through, and it is getting easier to ask an AI what to make of them. This project aims for the opposite: AI that helps members follow an argument and question it, and leaves the conclusion to them.

The goal is a tool that works during a debate, while someone is speaking. It would turn speech into text, show how the argument fits together as it is made, and point to what might be worth asking. It would never say who is right.

**Status:** work in progress. One part works so far, the argument tree.

![A short made-up speech about opening a library on Sundays, laid out as a tree. The main claim is on the left and the reasons branch to the right.](docs/example-tree.png)

*Output from an earlier version of the argument tree, for a made-up speech.*

## The parts

| Part | What it does | Status |
| --- | --- | --- |
| Speech to text | Turns what is being said into text | Planned |
| **[Argument tree](argument_tree)** | **Lays out the main claim and the reasons given for it** | **Working on written speeches. This is the current focus** |
| [Guided questions](guided_questions) | Asks questions that point to what the speaker may have left unsaid | Planned |
| Live view | Grows the tree while the speaker talks | [Mock-up only](demos/live-argument-tree.html) |

## Who it is for

Members of parliament and their staff. Members hear many speeches on many subjects, often with little time to prepare a response. The design has smaller parliaments in mind, where each member often covers more subjects.

## Try the argument tree

You need Python 3 and a [Gemini API key](https://aistudio.google.com/apikey). Speeches are sent to Google's Gemini, which may charge for it.

```
pip3 install requests
export GEMINI_API_KEY=your-key-here
python3 -m argument_tree.app
```

Then paste a speech into the page that opens. To see an example without installing anything, download [`demos/argument-tree.html`](demos/argument-tree.html) and open it in a browser.

## How the argument tree works

1. The AI rewords each point so it makes sense on its own, and a second model checks it against the speaker's words.
2. The AI reads the argument three times and says which point supports which.
3. Code combines the three readings into a tree.
4. The reader goes through the tree and decides whether each step follows.

[More detail](docs/how-it-works.md)

## Results so far

On 17 student essays, the argument tree put 67% of points where a person did, up from 60% for the version before. This is a small test, so the real gain could be anywhere from about 0 to 15 points.

It has not been tested on real parliamentary speeches, or with members of parliament, yet.

## Past work

The argument tree came out of three earlier attempts:

- **Sorting live debate into Toulmin's six parts of an argument.** People rarely say most of those parts out loud, so the results were unreliable.
- **Checking arguments with formal logic.** The AI could make almost any argument pass by adding a premise, so a pass told the reader very little.
- **Generating critical questions about a speech.** The trees behind the questions were good, but no way of choosing the best three questions clearly beat chance. So I made the tree itself the tool.

The old tools are in [`archive/`](archive), with a [guide](archive/README.md) that has a picture of each one.

## Next steps

- Repeat the test for political bias on the current version of the argument tree
- Try it on real parliamentary speeches
- Design and build the guided questions
- Add speech to text, then connect the parts so the tree grows while someone speaks

## Repository layout

- `argument_tree/`: the part that works now
- `guided_questions/`: a placeholder until it is built
- `demos/`: example pages
- `data/`: speeches and texts used for testing ([about the speeches](data/README.md))
- `tests/`: checks that run without an API key (`python3 -m tests.test_argument_tree`)
- `docs/`: how it works, and credits
- `archive/`: earlier tools and studies, no longer used

## Credits

I designed the method and made the decisions. AI (Claude) wrote much of the code.

Test data and code by others, with their licences, are listed in [docs/credits.md](docs/credits.md).
