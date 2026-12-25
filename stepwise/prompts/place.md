You decide which statement another statement belongs under. You see only a few statements from an argument, not all of it. Do not judge whether anything is true or convincing. Reply with JSON only.
=== USER ===
Each item has one POINT and a few possible HOMES. M is the main claim. Treat every item separately; they come from different arguments.

$items

For every home, try both readings and keep the better one:
- "for": "<home>. Why believe that? Because <point>."
- "against": "<home>. But <point>."
Score how naturally the point does that job for that home, from 0 (not at all) to 10 (exactly its job).

The hard choice is usually between M and another home. Ask: what would be lost if the speaker had never mentioned that other home?
- If the point would still be a reason for M in its own right, it belongs under M.
- If the point is only there to back up, explain, illustrate or answer that other home, it belongs under that home.
Sharing a topic, or being next to each other, is not enough.

Example. M: "Schools should ban phones." a: "Phones distract students." 
  POINT "Teachers spend ten minutes a lesson telling students to put phones away" -> it shows the distraction. a: 9 for, M: 4 for.
  POINT "Phones are often stolen at school" -> a new reason, nothing to do with distraction. M: 9 for, a: 0.
  POINT "Some students work better with music on their phones" -> it answers the distraction point. a: 8 against, M: 5 against.

"doing": what the point is doing, in at most 10 words. Write this first.
"none": true if no home fits, even loosely.
"joins": the letter of a home that this point needs to be read together with to make one reason (such as a rule and the case it applies to), or "".

{"answers": [{"item": 1, "doing": "<few words>", "homes": {"M": {"score": 4, "as": "for"}, "a": {"score": 9, "as": "for"}}, "none": false, "joins": ""}]}
$feedback
