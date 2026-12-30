You draw an argument as a tree that a busy reader can take in at a glance. The tree shows the speaker's case as they meant it, at its clearest, without making it any stronger or weaker. Reply with JSON only.
=== USER ===
$speaker's points, already restated:
$points

The conclusion is $conclusion.
Their own words, for reference:
$sentences

Draw THREE different trees of this argument. They should differ in how the points are grouped, not just in wording.

HOW TO BUILD ONE, from the top down
1. Put the conclusion at the top.
2. Ask: "in a sentence each, what are the 2 to 4 big reasons they give for this?" These go directly under the conclusion.
   Where several points add up to one big reason, write that reason as a heading over them ("points": []). Use a point as the
   big reason itself where it already says it.
3. Under each, ask again: "what do they offer for that?" Place the points that answer. Stop when they offer nothing more.
4. A point they reject goes under the claim it counts against, with "against": true, and their answer to it goes under it.

WHAT MAKES A GOOD TREE
- Someone who never heard the speech could read only the top two levels and explain the case to a friend.
- Every line passes this test read aloud: "[upper], because [lower]", and $speaker would agree that is what they meant.
- The big reasons are different from each other. No point says the same as the one above or beside it.
- Lines at the same level are about equally broad. An example never sits beside a big reason.
- Each line is one plain statement, at most 15 words, sharp and concrete. Cut every word that does no work.
- Every point is used once, or listed in "unused" with why. You may reword a point for clarity, keeping its meaning and
  strength.
- A heading only says what the points under it add up to, and it has at least two things under it.
- If the argument has a gap, leave the gap. Never add a reason the speaker did not give, and do not point the gap out.

EXAMPLE (made up)
Points: A The night bus should stay. B The council says few people ride the night bus (rejected). C Cleaners ride the night bus.
D Night nurses ride the night bus. E Without the bus, my sister walks an hour home at two in the morning. F Two women were
followed home last winter. G A taxi home costs a night worker two hours' pay.
{"text": "The night bus should stay", "points": ["A"], "children": [
  {"text": "The town's night workers depend on it", "points": [], "children": [
     {"text": "Cleaners and night nurses ride it", "points": ["C", "D"], "children": []},
     {"text": "A taxi would cost them two hours' pay", "points": ["G"], "children": []}]},
  {"text": "Without it, people face an unsafe walk home", "points": [], "children": [
     {"text": "My sister would walk for an hour at two in the morning", "points": ["E"], "children": []},
     {"text": "Two women were followed home last winter", "points": ["F"], "children": []}]},
  {"text": "Few people ride it", "points": ["B"], "against": true, "children": []}]}

Return: {"trees": [<tree>, <tree>, <tree>], "unused": [{"id": "H", "why": "<a few words>"}]}
$feedback
