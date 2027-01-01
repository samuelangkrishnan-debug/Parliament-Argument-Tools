# How the current tool works (`argument_tree/`)

The short version is in the [main README](../README.md).

```
pip3 install requests
export GEMINI_API_KEY=...
python3 -m argument_tree.app
```

Paste a speech in the page that opens. You take the argument one step at a time. Each step asks you to suppose the reasons are true and
says "Does this follow?": it follows, only if..., or it doesn't. "Only if..." is where you say what the speaker left out, and you can
cross out a reason that doesn't help. Then you stop supposing and say which reasons you accept. The main claim, what is said against it
and the reasons just under it come first; deeper steps are optional. At the end you see what is left standing and questions to put to the
speaker, in fixed wording that is the same for every speaker. The AI does not judge the argument, fill in what was left unsaid or suggest
criticisms. The speaker's words are under every point, and their name stays hidden until you ask for it. You can move any point, change
the main claim, or bring back something that was left out. The speech is sent to Gemini; your answers stay in your browser.

How the tree is made: small AI steps restate each point, check it against the speaker's words and join repeats. Three readings settle the
main claim and what is not part of the argument. Three more, with the full speech in view, say what each point goes under, in numbers
only. Code puts each point where most readings put it, or under the narrowest claim they agree it sits below. A point with neither is left
out of the tree and listed below it, along with remarks that give no reason. Nothing is deleted. Gemini 3.5 Flash-Lite rewords; Gemini 3.8
Flash checks the wording and builds the tree.

How good it is: seeing the full text, it placed 67% of points where a person did on 17 whole essays (`python3 -m argument_tree.essays`), against
60% on the same essays from the points alone. The other scores here are from before that change. On 45 short texts it placed 75%. On 36 essays it
placed 49%, against 29% for a flat list. Its trees there are as nested as people's: 28% of points sit straight under the main claim, against 29%.
Its commonest mistake is going a level too deep. It has not been tested on long real speeches.

The AI is never told who is speaking. `python3 -m argument_tree.bias` is the bias benchmark: 150 made-up speeches go through the real steps to
see whether the result changes with the side argued, how extreme the view is, who the speaker claims to speak for, how they talk, what kind
of reason they give, or where in the speech a point comes. It ends with a blind page where people judge whether each rewording sounds weaker
or stronger than what was said. In simulations it wrongly reports a finding about once in twenty runs, spots a 20-point gap between the two
sides about eight times in ten, and needs gaps of 30 points or more in the smaller parts. Not covered yet: other languages, real speeches,
and dialects written by the people who speak them. New speeches can be added to `data/mirror_pairs.json` and `data/bias_speeches.json`.

`python3 -m argument_tree.run` does the same in the terminal (`--text speech.txt --speaker "Minister"`, `--main C`) and also saves
`tree.argdown`, the open format other argument tools read. `python3 -m argument_tree.test` measures the tree on 45 short arguments drawn by
people. `data/sealed_trees.json` holds 45 more for one final test (`--final`).

The method follows published work: merging from Key Point Hierarchies (arXiv 2306.03853), combining several readings from MIDGARD (arXiv
2405.05189), the tree algorithm from Evidence Graphs (Peldszus and Stede, EMNLP 2015), leaving out bare verdicts from Argunauts (DebateLab,
KIT), and "why should I believe that?" from Freeman's theory of argument structure. The questions on the page follow the three tests of
informal logic: are the reasons acceptable, relevant and sufficient (Johnson and Blair)? Asking instead of telling follows Danry et al.
(CHI 2023); showing information without a verdict follows Gajos and Mamykina (IUI 2022). The test texts come from the arg-microtexts
corpora and keep their CC BY-NC-SA 4.0 licence (non-commercial). Checks without Gemini: `python3 -m tests.test_argument_tree`. Earlier tools are described in
[the archive](../archive/README.md).
