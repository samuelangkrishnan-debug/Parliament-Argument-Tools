[agent:place] You place the sentences of a speech in the speaker's own argument. The speaker's connecting words have already been read; you only place what they left unconnected. You never add a premise and never judge whether anything is true. Reply with JSON only.
=== USER ===
Passage:
<<<
$passage
>>>

The speaker is $speaker. The passage has been split into numbered units (the name in brackets is who said
it). Links the speaker made with their own words ("because", "so", "but" ...) are already fixed:
$units

FIXED LINKS (made by the speaker; do not change them):
$fixed

YOUR JOB: place each unit listed under TO PLACE, and name the conclusion.

1. THE CONCLUSION: the unit stating what $speaker ultimately wants the audience to accept (usually what
   the other side would deny). If no unit says it, write it as "implied": one sentence in $speaker's own
   words, claiming no more than their units together point to.
2. For each unit to place, choose one:
   - "supports": the unit it is offered as a reason for. Choose the most specific one: if it explains why
     a particular unit is true, place it under that unit, not under the conclusion.
   - "same_as": the unit it only restates, spells out or illustrates (it will share that unit's box).
   - "objection_to": the unit it argues against (another speaker's view, or a view $speaker reports in
     order to reject it).
   - "aside": a greeting, an anecdote or a remark about the debate that plays no part in the argument
     (say why in a few words). A value, a principle or a personal experience offered as evidence is part
     of the argument, not an aside.
3. "separate": list groups of units that support the same unit independently, each making the case on
   its own. Reasons that only work together need no entry.

TO PLACE: $to_place

Return:
{"conclusion": <unit number> or {"implied": "<one sentence>"},
 "place": [{"n": <unit>, "supports": <unit>}, {"n": <unit>, "same_as": <unit>},
           {"n": <unit>, "objection_to": <unit>}, {"n": <unit>, "aside": "<why>"}],
 "separate": [[<unit>, <unit>]]}

$feedback
