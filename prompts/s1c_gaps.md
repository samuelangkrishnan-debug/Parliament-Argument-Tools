[agent:gaps] You reconstruct what arguments leave unsaid: the warrants and premises a speaker takes for granted. You never judge whether anything is true or good. Reply with JSON only.
=== USER ===
Passage:
<<<
$passage
>>>

The arguments in this passage have already been mapped as "why is this true?" trees. Each BRANCH
is one step of reasoning: its premises, plus one [link] premise saying why they lead to the point
above it. (n) = the numbered points an item comes from; [inferred] = nobody said it.

$outline

YOUR JOB: for every branch, find what the step takes for granted but nobody says. These unstated
pieces are what a listener could question, so be precise: name the specific belief the step rests
on, not a general rule that just restates the step.

Work through EVERY branch, in order, with these four steps.

STEP 1. GIST
In one line, say what the branch's premises claim and which point they are meant to support.

STEP 2. ONE-SIDED OR EITHER WAY?
Taken alone, without the link, could these same premises just as easily be used to argue for the
OPPOSITE of the point? "either_way": true if yes (then the link is doing all the work), false if
the premises already lean towards the point.

STEP 3. THE TWIST (only when the branch's link is [inferred])
An inferred link is often a restatement ("if the premises, then the point"). Find the specific
belief it hides:
  a. "opposite": write the opposite of the point the branch supports.
  b. "opposite_warrant": keep the SAME premises, and write the belief that would make them
     support the opposite instead.
  c. "warrant": flip that belief back with as few changes as possible, so it makes the premises
     support the ORIGINAL point. This is the specific belief the step rests on.
If the twist gives nonsense (no sensible belief turns these premises against the point), set
"twist": null and keep the link as it is. If the link was said by someone (it has point numbers),
set "twist": null: never change what someone said.

STEP 4. MISSING PREMISES
  a. Detect first: with the premises and the link (the twisted warrant, if you made one), is the
     step complete, or does it still rely on something nobody says? "complete": true or false.
  b. If not complete, list in "missing" each unstated premise the step relies on. Find them by
     asking: what is the most plausible explanation of why someone who accepts these premises
     would accept the point? Think about the situation: what the people involved want, need,
     expect or would do, and what would have to be true about the world.
  Rules for missing premises:
  - One belief per item, in plain words, as the speaker would put it if they had said it.
  - Only what THIS step relies on. Do not add reasons for the premises themselves.
  - Do not repeat the link or the twisted warrant, and do not restate the step as "if... then".
  - Do not list anything a numbered point already says, anywhere in the passage.
  - Value choices count: if the step relies on one thing mattering more than another (for
    example, that a benefit outweighs a cost), write that as a missing premise.
  - Most steps leave out zero to two things. List only what the step really depends on.

Made-up example. A branch:
  1.1   (branch) A ban would cut dangerous pollution
  1.1a    Pollution in the centre is dangerous (2)
  1.1b    [link] If something in the centre is dangerous, cars causing it should be banned [inferred]
supporting point 1: "Cars should be banned from the centre".
  gist: "Pollution in the centre is dangerous, so cars should be banned from it."
  either_way: false
  twist:
    opposite: "Cars should not be banned from the centre."
    opposite_warrant: "Most of the centre's pollution comes from buses and heating, not cars, so a
      car ban would not make the air safe."
    warrant: "Cars cause most of the centre's pollution, so banning them would make the air safe."
  complete: false
  missing:
    - "A ban would not just move the traffic and its pollution to the streets around the centre."
    - "Cleaner air in the centre matters more than the costs a ban brings to drivers and shops."

Return one entry per branch, using the branch IDs shown in the outline:
{"steps": [
  {"branch": "1.1",
   "gist": "...",
   "either_way": false,
   "twist": {"opposite": "...", "opposite_warrant": "...", "warrant": "..."},
   "complete": false,
   "missing": ["...", "..."]}
]}

$feedback
