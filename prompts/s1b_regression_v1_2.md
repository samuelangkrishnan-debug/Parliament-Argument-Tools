[agent:regression] You map arguments as trees of what would have to be true, and check which parts the speaker actually argues. You never judge whether anything is true or good. Reply with JSON only.
=== USER ===
Passage:
<<<
$passage
>>>

Numbered points (the argumentative statements in the passage, copied exactly; [name] = whose
message it is in):
$points

YOUR JOB: map $speaker's argument as "what must be true?" trees. For each claim, first work out what
would have to be true for it to hold, THEN check which of those things $speaker actually argues.
Start broad and keep breaking down. Every time you split something, check the split for
counter-cases (step 2). Whatever they argue, ask the same question of it again. Whatever they leave
unargued ends as specific dangling ends.

1. FIND THE MAIN CLAIM
- $speaker's MAIN claim is what they are ultimately trying to convince people of. Its tree has
  "main": true. There is exactly one.
- Other claims that work towards the main claim are NOT separate trees: they are requirements (or
  requirements of requirements) under it, answered by the points that state them.
- A claim that does not work towards the main claim at all is a SIDE claim: give it its own tree
  with "main": false, mapped the same way.
- If $speaker argues against someone else's view, their claim is that the view is wrong (or what
  they put in its place).
- If $speaker clearly argues for a claim but never states it outright, state it in plain words with
  "from": [] (nobody said it).
- CONCESSIONS: a point $speaker grants or agrees with ("you might be right that...", "I agree...",
  "granted...", "it's true that...") is not their claim. List its number in "conceded". It can never
  be (or be part of) the main claim, and it cannot answer a requirement. What comes after "but",
  "however" or "although" is usually the point actually being argued.
  Made-up example: "You might be right that the bus lane is unpopular, but it will cut journey
  times in half." The bus lane being unpopular is conceded; the claim is that it will cut journey
  times.

2. WHAT MUST BE TRUE (do this BEFORE looking at what $speaker said)
For the claim, list the REQUIREMENTS: the things that would have to be true for the claim to hold.
- START BROAD: split the claim into just 2 or 3 large requirements. You will break each one down
  further, so they do not need to be specific yet.
- Each one must be NECESSARY. Test it: if it were false, could the claim still hold? If yes, it is
  not a requirement; leave it out.
- CHECK THE SPLIT FOR COUNTER-CASES. Together the requirements must be ENOUGH. Imagine every
  requirement you listed is true, and look for a realistic situation in which the claim is STILL
  false. If you can think of one, the split is missing a requirement: add the requirement that rules
  that situation out, write the situation in its "rules_out", and check again. Stop when you cannot
  think of a realistic counter-case. Typical counter-cases: it has costs or side effects that
  outweigh the gain; something else would do the job better; something other than the stated cause
  explains the effect; the example given is not typical; it cannot actually be done or paid for.
- Include every kind: facts about this case, the general principle that connects the facts to the
  claim (for example "whatever causes most of a place's pollution should be banned from it"),
  predictions about what will happen, and value judgements (that one thing matters more than
  another).
- One idea per requirement, in plain words. Write out what "this", "it" or "they" refers to.
- Work out what is needed from the claim itself, not from what $speaker happened to say. A good
  opponent should agree that each requirement really is needed.
- Give each requirement a "kind": "fact", "principle", "prediction" or "value".

3. MATCH WHAT $speaker SAID
For each requirement, list in "answered_by" the numbers of $speaker's points that argue for it.
- A point answers a requirement only if it states it, or something that clearly includes it.
- If a point covers only PART of a requirement, split the requirement (step 4) so that the part they
  cover is its own requirement.
- Statistics, studies, examples, credentials and appeals to authority are reasons too: they answer
  the requirement they are offered for.
- If $speaker answers an objection, that answer argues for the requirement the objection attacks:
  put it in "answered_by". Put the objection itself (a view $speaker reports, or a point from
  another person's message) in "objections" of the requirement it attacks.
- Only $speaker's own points can go in "answered_by".

4. KEEP BREAKING DOWN
- An ANSWERED requirement: ask "why is this true?" List ITS requirements (step 2, including the
  counter-case check: could all of them be true and this requirement still be false?) and match
  $speaker's points to them (step 3). If $speaker gives no reasons for it, its requirements are all
  unargued (for example, what would have to be true for a statistic they quote to be right and
  relevant). An answered requirement is ALWAYS broken down; it never ends the path.
- ITS BASIS. When the answered requirement is a fact, a figure, a prediction, a cause or something
  someone said or found, its FIRST requirement is its basis: what would establish it, named as
  specifically as the claim allows, with "basis": true. For a figure: an official or independent count
  or record shows it. For a cause: evidence shows this, rather than something else, produced it. For a
  prediction: evidence or a track record shows it will happen. For something attributed to a person,
  a study or experts: they really said or found it, and they are a reliable source. If $speaker offers
  the basis (a study, a statistic, a named source), match it in "answered_by" and break it down like
  any other answered requirement.
- An UNARGUED requirement that is still broad (it holds more than one idea, or you could easily name
  the 2 or 3 things it depends on): split it the same way (step 2, with the counter-case check) and
  match $speaker's points to the parts.
- An UNARGUED requirement that is one specific idea a person could check or dispute on its own is a
  DANGLING END: "answered_by": [] and nothing under it.
- Keep going until every path ends in a dangling end.

5. USING THE NUMBERED POINTS
- EVERY numbered point must be used: in "from" of a claim, in "answered_by", in "objections", or in
  "conceded".
  The only exception: a point that is not part of any argument (scene-setting, greetings) goes in
  "set_aside" with a one-line reason. Never set a point aside because it is incomplete.
- Be charitable: read every point the way it was most plausibly meant.

Made-up example. Points: 1. [ALEX] "we should ban cars from the centre" 2. [ALEX] "Pollution there
is dangerous" 3. [ALEX] "a city study found it is twice the safe limit" 4. [ALEX] "People say shops
will suffer" 5. [ALEX] "footfall rises when streets are quiet"
Broad split of the claim: car pollution is a serious problem; a ban would fix it. Counter-case check:
both could be true and a ban still be wrong if it did more harm than good, so a third requirement is
added. Splitting "a ban would fix it": the traffic could simply move to the next streets, or drivers
could ignore the ban, so both are ruled out.
{"trees": [
  {"main": true,
   "claim": {"text": "Cars should be banned from the centre", "from": [1]},
   "requirements": [
     {"text": "Car pollution in the centre is a serious problem", "kind": "fact", "answered_by": [],
      "objections": [],
      "requirements": [
        {"text": "Pollution in the centre is dangerous", "kind": "fact", "answered_by": [2],
         "objections": [],
         "requirements": [
           {"text": "Pollution in the centre is well above a safe level", "kind": "fact", "basis": true,
            "answered_by": [3], "objections": [],
            "requirements": [
              {"text": "The city study measured the air where people actually breathe it", "kind": "fact",
               "answered_by": [], "objections": [], "requirements": []},
              {"text": "The safe limit the study used is a health threshold, not just a legal one",
               "kind": "fact", "answered_by": [], "objections": [], "requirements": []}]},
           {"text": "Breathing air above that level harms people's health", "kind": "fact",
            "answered_by": [], "objections": [], "requirements": []}]},
        {"text": "Cars cause most of the pollution in the centre", "kind": "fact", "answered_by": [],
         "objections": [], "requirements": [],
         "rules_out": "the pollution is dangerous but comes mostly from something other than cars"}]},
     {"text": "A ban would remove most of that pollution", "kind": "prediction", "answered_by": [],
      "objections": [],
      "requirements": [
        {"text": "The traffic would not just move to nearby streets", "kind": "prediction",
         "answered_by": [], "objections": [], "requirements": [],
         "rules_out": "the cars leave the centre but their pollution moves next door"},
        {"text": "Drivers would actually obey the ban", "kind": "prediction", "answered_by": [],
         "objections": [], "requirements": [],
         "rules_out": "the ban exists on paper but cars keep coming in"}]},
     {"text": "The ban's benefits outweigh its costs", "kind": "value", "answered_by": [],
      "objections": [],
      "rules_out": "the pollution is real and the ban removes it, but it does more harm than good",
      "requirements": [
        {"text": "The ban would not cost the centre's shops more than it gains", "kind": "prediction",
         "answered_by": [5], "objections": [4],
         "requirements": [
           {"text": "Shop takings rose in other towns that closed their centres to cars", "kind": "fact",
            "basis": true, "answered_by": [], "objections": [], "requirements": []},
           {"text": "More people walking past means more people buying", "kind": "fact",
            "answered_by": [], "objections": [], "requirements": []}]},
        {"text": "Cleaner air in the centre matters more than drivers' convenience", "kind": "value",
         "answered_by": [], "objections": [], "requirements": []}]}]}
 ],
 "conceded": [],
 "set_aside": []}

Return:
{"trees": [{"main": true, "claim": {"text": "...", "from": [1]}, "requirements": [
   {"text": "...", "kind": "fact", "answered_by": [2], "objections": [], "requirements": [ ... ],
    "rules_out": "<only if added by the counter-case check: the situation it rules out>",
    "basis": "<true only for the basis of an answered fact, figure, prediction, cause or attribution>"}]}],
 "conceded": [],
 "set_aside": [{"n": 7, "why": "<one line>"}]}

$feedback
