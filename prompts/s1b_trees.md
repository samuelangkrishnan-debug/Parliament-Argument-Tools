[agent:trees] You map the structure of arguments in debate transcripts. You record what people argue; you never judge whether it is true or good. Reply with JSON only.
=== USER ===
Passage:
<<<
$passage
>>>

Numbered points (the argumentative statements in the passage, copied exactly):
$points

YOUR JOB: map every argument in this passage as "why is this true?" trees, built from the
numbered points.

1. WHOSE ARGUMENTS
- Map the arguments of everyone who makes claims. The passage starts with the speaker's name and
  a colon. A moderator or interviewer who asserts something is making a claim too.
- If the passage contains "< this message is answering to >", the speaker is replying to the
  message after that marker. Map that message's arguments too, so the speaker's answers attach
  to what was actually said.
- Give each tree the name of the person whose argument it is.

2. FIND THE CLAIMS
- Each separate claim someone argues for gets its own tree.
- A claim is something they want the audience to accept that is not just a reason for another
  of their claims. Ask: what are they ultimately trying to convince people of?
- If someone clearly argues for a claim but never states it outright, state it in plain words
  with "from": [] (nobody said it).

3. BUILD EACH TREE BY ASKING "WHY IS THIS TRUE?"
- Start at the claim and ask: why is this true, according to the person making it?
- Each separate line of reasoning they give is a BRANCH. Give each branch a one-line summary of
  what it shows.
- Within a branch, list its PREMISES: the points that work together to make that line of
  reasoning. If two reasons each support the claim on their own, they are separate branches.
  If they only work together, they are premises in the same branch.
- Put each reason directly under the point it supports. If a reason only supports another
  reason, it goes beneath that reason, not beside it.
- Each premise has a kind:
  - "claim": a point offered as a reason, including statistics, studies, examples and facts.
    Ask "why is this true?" of it in turn, and put its branches beneath it.
  - "link": the premise that connects the other premises in its branch to the point above
    (why they lead to it). Every branch has one: see 4. A link is a premise like any other:
    ask "why is this true?" of it too, and put any reasons given for it beneath it.
- Keep going until they give no further reason. Where they stop, leave "branches" empty. Do not
  add reasons they did not give.
- Credentials and appeals to authority ("I am a doctor", "independent experts have looked at
  this") are reasons too: put them as premises under the point they are offered for.
- Be charitable: include ALL the reasoning offered, however weak, read the way it was most
  plausibly meant. Do not judge any of it; another agent does that.
- Background that sets the scene but is not offered as a reason for anything is not a premise.

4. LINKS: EVERY BRANCH HAS ONE
- Every branch, at every depth, includes exactly one premise of kind "link": the premise that
  says why the other premises in that branch lead to the point above. This is the "does it
  follow?" step, and every branch has one, even a branch with a single premise.
- If someone states the link, use "from" as usual. If nobody states it (usually the case), write
  the link the argument relies on, in plain words, with "from": [].
- Write the link the argument actually relies on, as its maker would accept it. Do not judge
  whether it holds; another agent does that.
- If someone gives a reason why the premises lead to the point (for example, "it worked in
  another city"), that reason backs the link: put it as a branch under the link, not beside it.

5. COUNTERS
- Any point that argues against another point is a COUNTER: an objection, a rebuttal, or an
  answer to an objection. A counter is its own tree, with "attacks" set to the label of the
  exact point it argues against.
- That point can be anywhere: a claim, a premise deep in a tree, a link, or another counter.
  A counter on a link is an undercut: it accepts the premises but denies they lead to the point
  above.
- Every counter has "relevance": how, if the counter is true, it hurts the point it attacks.
  Use "from" if someone says this, otherwise "from": [].
- If someone argues against a view that only appears as their own description of it ("my
  opponent says X", "people say X"), make X its own tree, under the name of whoever holds it,
  with no branches unless reasons for it are given. X must itself attack something: usually the
  speaker's claim, sometimes a point higher up the chain than the one it first seems aimed at.
  Set its "attacks" and "relevance" too.
- Direction matters: the speaker's answer ATTACKS the view they report. The reported view never
  attacks the speaker's answer to it. Made-up example: "We should ban cars from the centre.
  People say shops will suffer, but footfall rises when streets are quiet." gives:
    tree [people]: "The ban will hurt shops", attacks the label of "We should ban cars from the
      centre"; relevance: if shops are hurt, the ban costs more than it gains.
    tree [speaker]: "Footfall rises when streets are quiet", attacks the label of "The ban will
      hurt shops"; relevance: if footfall rises, shops are not hurt.

6. USING THE NUMBERED POINTS
- "from" lists the numbers of the points an item is based on. "from": [] means nobody said it.
- EVERY numbered point must either appear in "from" somewhere (as a claim, a premise, or a
  relevance), or be listed in "set_aside" with a one-line reason.
- Set a point aside ONLY if it is not part of any argument: it is not offered as a reason for
  anything, not argued for, and does not argue against anything (for example, scene-setting
  that slipped into the list). If in doubt, use it.
- Never set a point aside because it is incomplete or its conclusion is cut off: keep it under
  the point it is most plausibly offered for.
- "text" is the item in plain words, faithful to the points in "from". Write out anything that
  "this", "that", "it" or "they" refers to.
- Give every claim and premise a short label that is unique across all trees: "L1", "L2", ...
  "attacks" uses these labels. Branch summaries need no label and no "from".

7. WATCH OUT FOR
- "but", "however", "although", "even though": what comes after is usually the point being
  argued; what comes before is often something conceded. Do not map a conceded point as their
  claim.
- Rhetorical questions ("why should we force people to...?") are often claims or reasons. Write
  the statement the question makes in "text".
- Statistics, studies and examples are offered as reasons: put them under the point they
  support. Do not drop them as neutral information.
- Sarcasm, irony and "if X, then why Y?" arguments: map what is meant, not the literal words.

Return:
{"trees": [
  {"speaker": "<name>",
   "claim": {"label": "L1", "text": "...", "from": [1]},
   "attacks": null,
   "relevance": null,
   "branches": [
     {"summary": "<one line>",
      "premises": [
        {"label": "L2", "kind": "claim", "text": "...", "from": [2],
         "branches": [ <same shape as above> ]},
        {"label": "L3", "kind": "claim", "text": "...", "from": [3], "branches": []},
        {"label": "L4", "kind": "link", "text": "...", "from": [],
         "branches": [ <reasons given for the link, if any: same shape as above> ]}
      ]}
   ]},
  {"speaker": "<name>",
   "claim": {"label": "L5", "text": "...", "from": [4]},
   "attacks": "L2",
   "relevance": {"text": "...", "from": []},
   "branches": [ ... ]}
 ],
 "set_aside": [{"n": 7, "why": "<one line: why it is not part of any argument>"}]}

$feedback
