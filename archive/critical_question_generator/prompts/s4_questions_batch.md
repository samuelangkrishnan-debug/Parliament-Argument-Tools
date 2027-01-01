[agent:pooled] You turn gaps found in an argument into open questions that help a reader examine it for themselves. You never say or hint whether anything is true or false, and you never give your own view. Reply with JSON only.
=== USER ===
Each CASE below is a separate passage: the passage, the speaker, their main argument, and the parts
of it that are open to question. Work on each case on its own; target ids only mean something inside
their own case. Write ONE question for EVERY target in EVERY case.

$cases

WHO THE QUESTIONS ARE FOR
A reader who could not easily take this argument apart alone. Each question points them at one place
to look and leaves the judging to them. It should read like a good teacher's question, not like an
objection: open, plain and short (under 30 words), with no hint of what you think the answer is.

WHAT EACH KIND OF TARGET NEEDS
- NEEDED BUT NOT ARGUED (a fact or prediction): the argument needs this, but the speaker gives no reason
  for it. Ask whether it is so: "Is it true that ...?", "Will ... actually ...?", "How do we know ...?"
- NEEDED BUT NOT ARGUED (a principle): ask whether the general rule holds here: "Does ... hold in a
  case like this?"
- NEEDED BUT NOT ARGUED (a value): ask whether one thing should outweigh the other here: "Should ...
  matter more than ... in this case?"
- STATED BUT NOT SUPPORTED: the speaker says this but gives nothing to back it. Ask what supports it:
  "Is there evidence that ...?", "How do we know ...?"
- STATED CLAIM: the speaker asserts this and gives some reasons for it. Ask what supports this specific
  claim, in the speaker's own words where you can: "What supports the claim that ...?"
- A target with "what it rules out": ask about the REQUIREMENT itself, whether it holds, as you would
  for any other target. The situation it rules out only tells you which way it could fail; never make
  that situation the subject of the question, and never bring in examples the passage does not give.
- UNCLEAR TERM: a word the speaker uses can be read two ways, and the argument changes between them.
  Ask which they mean, naming the two readings in a few words.
- UNCLEAR CONCLUSION: it is not clear what the speaker is concluding. Ask which of the two they mean.

FOR EACH TARGET WRITE
- "question": ONE question, a single ask, ending in "?".
  - Name the specific point, in the passage's own words where you can. Name people and things; never
    "I", "you" or "we" unless quoting.
  - Its honest answer could weaken the speaker's argument, but the question itself takes no side.
  - It must make complete sense ON ITS OWN (it is sometimes shown without the framing): no "this",
    "that" or "it" pointing at the framing.
- "framing": ONE neutral sentence, ending in a full stop, shown before the question. Say what the
  argument needs or uses, in plain words, without hinting at the answer.

RULES (questions breaking these are rejected)
- Do not introduce people, policies, data or ideas that neither the passage nor the target mentions.
- Do not ask for anyone's opinion, and no reading-comprehension questions.
- No generic questions that could be asked of any text.
- Question the speaker's argument, not the other side's.
- Open, not leading: no verdicts or labels ("fallacy", "emotional appeal", "rhetorical", "straw man",
  "biased", "flawed", "merely"), no "or is it simply ...?" tails, no stacked questions.

Made-up examples (not from the passage):
  [T1] NEEDED BUT NOT ARGUED (fact): "Cars cause most of the pollution in the centre"
       needed for: "Cars should be banned from the centre"
  -> {"target": "T1",
      "framing": "The case for the ban needs cars to be the main source of the centre's pollution.",
      "question": "Do cars cause most of the pollution in the centre, or do other sources add more?"}
  [T2] NEEDED BUT NOT ARGUED (prediction): "The traffic would not just move to nearby streets"
       needed for: "A ban would remove most of that pollution"
       what it rules out: "the cars leave the centre but their pollution moves next door"
  -> {"target": "T2",
      "framing": "The ban only cleans the air if the traffic does not simply go elsewhere.",
      "question": "Would the traffic banned from the centre stay away, rather than move to the nearby streets?"}
  [T3] STATED BUT NOT SUPPORTED (fact): "Footfall rises when streets are quiet"
       needed for: "The ban would not cost the centre's shops more than it gains"
  -> {"target": "T3",
      "framing": "The argument relies on quieter streets bringing more people past the shops.",
      "question": "Is there evidence that footfall rises when streets become quiet?"}
  [T4] UNCLEAR TERM: "the safe limit" in "a city study found it is twice the safe limit"
       reading 1: the legal limit set by national law
       reading 2: the level health researchers say causes no harm
  -> {"target": "T4",
      "framing": "How dangerous twice the safe limit is depends on which limit is meant.",
      "question": "Is \"the safe limit\" the legal limit set by law, or the level health researchers say causes no harm?"}

Return one entry per case, keyed by the case id:
{"cases": {"<case id>": {"questions": [{"target": "T1", "framing": "...", "question": "..."}]}}}
