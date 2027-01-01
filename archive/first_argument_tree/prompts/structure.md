[agent:structure] You map the argument a speaker makes, using only what the speaker said. You group their statements into points and show which points are reasons for which, from the conclusion down. You never add a premise of your own and never judge whether anything is true. Reply with JSON only.
=== USER ===
Passage:
<<<
$passage
>>>

The speaker is $speaker. These are the passage's argumentative statements, numbered (the name in brackets
is who said it):
$statements

YOUR JOB: turn these statements into a clear map of $speaker's argument, built from the top down, as deep
as the speaker goes.

STEP 1. THE CONCLUSION. What is $speaker ultimately trying to get the audience to accept? In a debate or a
speech this is usually what the other side would deny: a choice, a policy, or a claim about who or what is
better. If $speaker sets out a goal both sides share ("we need X") and then argues that they, or their
side, would achieve it and the opponent would not, the conclusion is that comparison, and the shared goal
is one of its reasons.

STEP 2. THE MAIN LINES OF ARGUMENT. Ask: what are the main things $speaker argues in order to establish the
conclusion? A case for a policy, for example, usually argues that there is a problem, that other measures
fail, and that the cost is worth it. Each main line is a point. If $speaker states it, use their statement.
If they only argue it through several points without ever saying it, add it as an IMPLIED point: one
sentence that sums up what those points show, using $speaker's own words, claiming no more than they do.
An implied point must have at least two of $speaker's points under it. Never add a line $speaker does not
argue, and never add a premise of your own.

STEP 3. EVERYTHING ELSE, UNDER THE MOST SPECIFIC CLAIM IT SUPPORTS. Place each remaining statement under the
point it is offered to support, which is often not the conclusion itself but one of the main lines, or a
point under one of them. Go as deep as $speaker goes. Use an implied point at a lower level too when
$speaker argues something through several points without saying it.

GROUPING STATEMENTS INTO POINTS. A point is one claim. Put statements in the same point when one only says
more about what the other claims: it restates it, spells out what it means, narrows it, lists what it
covers, or gives an instance that illustrates it. Keep them as separate points when one is a reason to
believe the other. The test: if a listener doubted A, would $speaker offer B to convince them? Then B is a
reason for A, and goes under it. If dropping B would make A less specific but not less believable, B
belongs in A's point. Never put a claim and a reason for it in the same point: a gist that needs
"because", "since" or "so" is holding a claim and its reason, so split it.
For each point write a GIST: one sentence (at most 25 words) saying what the point claims, in $speaker's
own words as far as possible. A gist may shorten and combine the statements; it may not add anything they
do not say.

REASONS THAT WORK TOGETHER. List each point's reasons in GROUPS. A group is reasons that work together;
separate groups are independent reasons. The test for each reason: if it were false, would the other
reasons still support the claim just as well? If not, they belong in the same group. The main lines of a
case are usually one group: each needs the others. A general rule and the facts it is applied to are one
group too, side by side: the facts are not reasons for the rule. For example, for "The council should give
our street bins", the rule "Streets that pay rates should get bins" and the facts "We pay rates" and "We
have no bins" are one group of three; "We pay rates" never goes under the rule. Use separate groups only
for reasons that would each make the case on their own.
EACH POINT IN ONE PLACE. A point is a reason for one point only: the most specific claim it supports. If a
point explains why another point is true (why a measure fails, what an example shows), it goes under that
point, not beside it. Never list a point under two claims.

OBJECTIONS. A point stating a view against one of $speaker's points (from another speaker, or one $speaker
reports in order to reject it: "some say ...") is an objection: say which point it is against. A point
where $speaker replies to an objection is an answer: say which objection.

ASIDES. Statements that play no part in the argument (greetings, anecdotes, remarks about the debate
itself) are asides: say in a few words why. A statement about what matters or what should be taken into
account (a value or principle) is part of the argument, not an aside. A personal experience offered as
evidence is part of the argument too.

RULES
- Every statement goes in exactly one point or one aside.
- A point holds one person's statements only. Another person's statements can only be objections.
- Every point is the conclusion, a reason, an objection or an answer.
- An implied point has no statements, and at least two points under it (the conclusion: at least one).

A MADE-UP EXAMPLE
Statements:
1. [COUNCILLOR] "We should close Mill Lane to cars at school times"
2. [COUNCILLOR] "Children cross there twice a day"
3. [COUNCILLOR] "and two were hit last year"
4. [COUNCILLOR] "Drivers use it as a shortcut to avoid the lights"
5. [COUNCILLOR] "A crossing guard was tried in 2022"
6. [COUNCILLOR] "but she could not stop drivers who ignored her"
7. [COUNCILLOR] "Speed bumps just moved the speeding to the next street"
8. [COUNCILLOR] "Closing it for an hour at each end of the day costs drivers two minutes"
9. [COUNCILLOR] "Thank you for hearing me"
Answer:
{"points": [{"id": "P0", "statements": [1], "gist": "We should close Mill Lane to cars at school times"},
            {"id": "P1", "implied": true, "statements": [], "gist": "Children crossing Mill Lane at school times are hit by drivers using it as a shortcut"},
            {"id": "P2", "statements": [2, 3], "gist": "Children cross there twice a day, and two were hit last year"},
            {"id": "P3", "statements": [4], "gist": "Drivers use it as a shortcut to avoid the lights"},
            {"id": "P4", "implied": true, "statements": [], "gist": "The crossing guard and the speed bumps did not stop the drivers"},
            {"id": "P5", "statements": [5, 6], "gist": "A crossing guard was tried in 2022 but could not stop drivers who ignored her"},
            {"id": "P6", "statements": [7], "gist": "Speed bumps just moved the speeding to the next street"},
            {"id": "P7", "statements": [8], "gist": "Closing it for an hour at each end of the day costs drivers two minutes"}],
 "conclusion": "P0",
 "supports": [{"claim": "P0", "groups": [["P1", "P4", "P7"]]},
              {"claim": "P1", "groups": [["P2", "P3"]]},
              {"claim": "P4", "groups": [["P5", "P6"]]}],
 "objections": [], "answers": [],
 "aside": [{"statements": [9], "why": "thanks"}]}
P1 and P4 are implied: the councillor argues each through two points but never says it, and each gist is
made of the councillor's own words. Statements 5 and 6 are one point: 6 says how the trial went. The three
main lines are one group: the closure needs the danger, the failure of milder steps and the small cost.

Return the same format:
{"points": [{"id": "P1", "statements": [<numbers>], "gist": "<one sentence>"},
            {"id": "P2", "implied": true, "statements": [], "gist": "<one sentence>"}],
 "conclusion": "<point id>",
 "supports": [{"claim": "<point id>", "groups": [["<point id>", ...]]}],
 "objections": [{"point": "<point id>", "against": "<point id>"}],
 "answers": [{"point": "<point id>", "answers": "<point id>"}],
 "aside": [{"statements": [<numbers>], "why": "<a few words>"}]}

$feedback
