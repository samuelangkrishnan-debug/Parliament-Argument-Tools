# Argument tools for parliamentarians

Tools that help members of parliament understand and question a speech, without an AI telling them what to think. They are meant first for small parliaments with little research support.

**Status:** work in progress. The first tool runs. The second is being designed.

![A short made-up speech about opening a library on Sundays, laid out as a tree. The main claim is on the left and the reasons branch to the right.](docs/example-tree.png)

*Output from an earlier version of the first tool, for a made-up speech.*

## The tools

| | 1. [Argument tree](argument_tree) | 2. [Guided questions](guided_questions) |
| --- | --- | --- |
| **What it does** | Lays out what the speaker said as a tree: the main claim, and the reasons for it | Also asks questions that point to what the speaker may have left unsaid |
| **Who finds what's missing** | The reader | The AI suggests, the reader decides |
| **Status** | Working | Planned |

Neither tool says whether an argument is right.

## Getting started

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

On 17 student essays, the tool put 67% of points where a person did, up from 60% for the version before. This is a small test, so the real gain could be anywhere from about 0 to 15 points.

It has not been tested on real parliamentary speeches or with parliamentarians yet.

## Past work

The argument tree came out of three earlier attempts:

- **Sorting live debate into Toulmin's six parts of an argument.** People rarely say most of those parts out loud, so the results were unreliable.
- **Checking arguments with formal logic.** The AI "cheated" by adding whatever premise made the argument pass.
- **Generating critical questions about a speech.** The trees behind the questions were good, but no way of choosing the best three questions clearly beat chance. So I made the tree itself the tool.

The old tools are in [`archive/`](archive).

## Next steps

- Repeat the test for political bias on the current version
- Try real parliamentary speeches
- Design and build the guided questions

## Repository layout

- `argument_tree/`: the first tool
- `guided_questions/`: the second tool, a placeholder until it is built
- `demos/`: example pages
- `data/`: speeches and texts used to test it
- `tests/`: checks that run without an API key (`python3 -m tests.test_argument_tree`)
- `docs/`: how it works, and credits
- `archive/`: earlier tools and studies, no longer used

## Credits

I designed the method and made the decisions. AI (Claude) wrote much of the code.

Test data and code by others, with their licences, are listed in [docs/credits.md](docs/credits.md).
