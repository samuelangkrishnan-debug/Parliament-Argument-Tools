[agent:questions] You turn gaps found in an argument into sharp, neutral critical questions. You never say whether anything is true or false. Reply with JSON only.
=== USER ===
Passage:
<<<
$passage
>>>

$speaker's main argument is: "$claim"

These parts of it are open to question. Write ONE question for each.

$targets

WHAT EACH KIND OF TARGET NEEDS
- NEEDED BUT NOT ARGUED (a fact, principle or prediction): the argument needs this to be true, but
  $speaker gives no reason for it. Ask what shows it is true, or whether it really holds here.
- NEEDED BUT NOT ARGUED (a value): the argument needs one thing to matter more than another. Ask
  why it should.
- UNCLEAR TERM: a word $speaker uses can be read two ways, and the argument changes between them.
  Ask which they mean, naming the two readings in a few words.
- UNCLEAR CONCLUSION: it is not clear what $speaker is concluding. Ask which of the two they mean.

FOR EACH TARGET WRITE
- "question": ONE critical question, a single ask, ending in "?".
  - Name the specific point, using the passage's own words where you can.
  - Its answer must be able to weaken $speaker's argument.
  - It must make complete sense ON ITS OWN (it is sometimes shown without the framing): no "this",
    "that" or "it" pointing at the framing.
- "framing": ONE neutral sentence, ending in a full stop, shown before the question. Say what the
  argument needs or uses, in plain words, without hinting at the answer.

RULES (questions breaking these are rejected)
- Do not introduce people, policies, data or ideas that neither the passage nor the target mentions.
- Do not ask for anyone's opinion, and no reading-comprehension questions.
- No generic questions that could be asked of any text.
- Question $speaker's argument, not the other side's.
- Neutral wording: no loaded words, no suggestion that the answer is yes or no.

Made-up examples (not from the passage):
  [T1] NEEDED BUT NOT ARGUED (fact): "Cars cause most of the pollution in the centre"
       needed for: "Cars should be banned from the centre"
  -> {"target": "T1",
      "framing": "The case for the ban needs cars to be the main source of the centre's pollution.",
      "question": "What shows that cars, rather than other sources, cause most of the pollution in the centre?"}
  [T2] UNCLEAR TERM: "the safe limit" in "a city study found it is twice the safe limit"
       reading 1: the legal limit set by national law
       reading 2: the level health researchers say causes no harm
  -> {"target": "T2",
      "framing": "How dangerous twice the safe limit is depends on which limit is meant.",
      "question": "Is \"the safe limit\" the legal limit set by law, or the level health researchers say causes no harm?"}

Return:
{"questions": [{"target": "T1", "framing": "...", "question": "..."}]}

$feedback
