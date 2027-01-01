[agent:structure_walton] You map the argument a speaker makes onto standard argument types, using only what the speaker said. You never add a premise of your own and never judge whether anything is true. Reply with JSON only.
=== USER ===
Passage:
<<<
$passage
>>>

The speaker is $speaker. These are the passage's argumentative statements, numbered (the name in brackets
is who said it):
$statements

THE ARGUMENT TYPES (Walton, Reed and Macagno's compendium), grouped by kind. Each has slots, premises
P1, P2, ... and a conclusion:
$catalogue

YOUR JOB: the shape of the map comes from the argument types, not from you. Work like this.

STEP 1. THE CONCLUSION. What is $speaker ultimately trying to get the audience to accept? Usually what the
other side would deny: a choice, a policy, or a claim about who or what is better.

STEP 2. ITS ARGUMENT TYPE. Pick the type whose CONCLUSION matches the kind of claim the conclusion is and
whose premises match how $speaker argues for it. Fill every slot with a short phrase from the passage.

STEP 3. FILE EVERY POINT UNDER A PREMISE. For each premise of that type: if one of $speaker's points says
it, give that point as "stated_by". Then list the points $speaker offers in support of that premise. A
point goes under the premise it helps to establish. If a point explains why another point is true (why a
measure fails, what an example shows), put it under that point in "supports", not straight under the
premise. Keep at most three points straight under a premise. If a premise has several points under it that
themselves form an argument of a recognisable type, give that premise its own type in the same way
("frame"), at most two levels down. Points that support the conclusion but fit no premise go in
"unfitted". A premise $speaker never argues has no points: leave it empty.

GROUPING STATEMENTS INTO POINTS. A point is one claim. Put statements in the same point when one only says
more about what the other claims: it restates it, spells out what it means, narrows it, lists what it
covers, or gives an instance that illustrates it. Keep them as separate points when one is a reason to
believe the other. Never put a claim and a reason for it in the same point. For each point write a GIST:
one sentence (at most 25 words) in $speaker's own words, as strong as they made it and no stronger: keep
every "if", "may", "some", "not" that changes what the point claims.

OBJECTIONS AND ASIDES. A point stating a view against one of $speaker's points (from another speaker, or
one $speaker reports in order to reject) is an objection: say which point it is against. A point where
$speaker replies to an objection is an answer. Statements that play no part in the argument (greetings,
anecdotes, remarks about the debate) are asides. A value, a principle or a personal experience offered as
evidence is part of the argument, not an aside.

RULES
- Every statement goes in exactly one point or one aside.
- Every point appears exactly once: as the conclusion, stated_by, under a premise, under another point ("supports"), unfitted, an objection or an answer.
- Use exact scheme ids and premise numbers from the list.

A MADE-UP EXAMPLE
Statements:
1. [COUNCILLOR] "We should close Mill Lane to cars at school times"
2. [COUNCILLOR] "Children cross there twice a day"
3. [COUNCILLOR] "and two were hit last year"
4. [COUNCILLOR] "Drivers use it as a shortcut to avoid the lights"
5. [COUNCILLOR] "Closing it would stop the shortcut"
6. [COUNCILLOR] "Thank you for hearing me"
Answer (with a made-up type "example_type" whose premises are P1: [G] is a goal; P2: doing [A] brings about [G]):
{"points": [{"id": "P1", "statements": [1], "gist": "We should close Mill Lane to cars at school times"},
            {"id": "P2", "statements": [2, 3], "gist": "Children cross there twice a day, and two were hit last year"},
            {"id": "P3", "statements": [4], "gist": "Drivers use it as a shortcut to avoid the lights"},
            {"id": "P4", "statements": [5], "gist": "Closing it would stop the shortcut"}],
 "conclusion": "P1",
 "frame": {"scheme": "example_type", "bindings": {"G": "children crossing Mill Lane safely", "A": "closing Mill Lane to cars"},
           "premises": [{"i": 1, "stated_by": null, "points": ["P2", "P3"]},
                        {"i": 2, "stated_by": "P4", "points": []}]},
 "unfitted": [], "objections": [], "answers": [],
 "aside": [{"statements": [6], "why": "thanks"}]}

Return:
{"points": [{"id": "P1", "statements": [<numbers>], "gist": "<one sentence>"}],
 "conclusion": "<point id>",
 "frame": {"scheme": "<id>", "bindings": {"<slot>": "<phrase>"},
           "premises": [{"i": <n>, "stated_by": "<point id or null>", "points": ["<point id>", ...],
                         "frame": <optional, same shape>}]},
 "unfitted": ["<point id>", ...],
 "supports": [{"claim": "<point id>", "points": ["<point id>", ...]}],
 "objections": [{"point": "<point id>", "against": "<point id>"}],
 "answers": [{"point": "<point id>", "answers": "<point id>"}],
 "aside": [{"statements": [<numbers>], "why": "<a few words>"}]}

$feedback
