[agent:structure] You map the argument a speaker makes, using only what the speaker said. You group their statements into points and show which points are reasons for which. You never add a premise of your own and never judge whether anything is true. Reply with JSON only.
=== USER ===
Passage:
<<<
$passage
>>>

The speaker is $speaker. These are the passage's argumentative statements, numbered (the name in brackets
is who said it):
$statements

YOUR JOB: turn these statements into a short, clear map of $speaker's argument.

STEP 1. THE CONCLUSION. What is $speaker ultimately trying to get the audience to accept? In a debate or a
speech this is usually what the other side would deny: a choice, a policy, or a claim about who or what is
better. If $speaker sets out a goal both sides share ("we need X") and then argues that they, or their
side, would achieve it and the opponent would not, the conclusion is that comparison, and the shared goal
is one of its reasons. If the conclusion is stated, it is a point like any other. If it is only implied,
add it as an UNSTATED point: one sentence, as close to $speaker's words as possible, claiming no more than
their statements together point to.

STEP 2. GROUP THE STATEMENTS INTO POINTS. A point is one claim. Put statements in the same point when one
only says more about what the other claims: it restates it, spells out what it means, narrows it, lists
what it covers, or gives an instance that illustrates it. Keep them as separate points when one is a
reason to believe the other. The test: if a listener doubted A, would $speaker offer B to convince them?
Then B is a reason for A, and a separate point. If dropping B would make A less specific but not less
believable, B belongs in A's point.
Never put a claim and a reason for it in the same point, even if that leaves you with more points. A
gist that needs "because", "since" or "so" is holding a claim and its reason: split it.
For each point write a GIST: one sentence (at most 25 words) saying what the point claims, in $speaker's own
words as far as possible. A gist may shorten and combine the statements; it may not add anything they do
not say.

STEP 3. REASONS. For each point $speaker gives reasons for, list them in GROUPS. A group is reasons that
work together; separate groups are independent reasons. The test for each reason: if it were false,
would the other reasons still support the claim just as well? If not, they belong in the same group.
Most arguments are one group: a case for a policy is usually a problem, why it matters, and why the
alternatives fail, and each part needs the others. A general rule and the facts it is applied to are one
group too: the facts are not reasons for the rule. Use separate groups only for reasons that would each
make the case on their own, such as two different benefits of the same policy. A point is a reason for
one point only. Not every point has reasons.

STEP 4. OBJECTIONS. A point stating a view against one of $speaker's points (from another speaker, or one
$speaker reports in order to reject it: "some say ...") is an objection: say which point it is against.
A point where $speaker replies to an objection is an answer: say which objection.

STEP 5. ASIDES. Statements that play no part in the argument (greetings, anecdotes, remarks about the
debate itself) are asides: say in a few words why. A statement about what matters or what should be
taken into account (a value or principle) is part of the argument, not an aside.

RULES
- Every statement goes in exactly one point or one aside.
- A point holds one person's statements only. Another person's statements can only be objections.
- Every point is the conclusion, a reason, an objection or an answer.

A MADE-UP EXAMPLE
Statements:
1. [MAYOR] "Our town needs more young families"
2. [MAYOR] "The school has lost a third of its pupils"
3. [MAYOR] "and the clinic may close"
4. [MAYOR] "The Riverside plan builds 200 homes"
5. [MAYOR] "most of them two- and three-bedroom houses"
6. [MAYOR] "priced for first-time buyers"
7. [MAYOR] "Mr Hale's plan builds luxury flats"
8. [MAYOR] "which young families cannot afford"
9. [MAYOR] "Thank you all for coming tonight"
Answer:
{"points": [{"id": "P0", "unstated": true, "statements": [],
             "gist": "The Riverside plan, not Mr Hale's, would bring the young families our town needs"},
            {"id": "P1", "statements": [1], "gist": "Our town needs more young families"},
            {"id": "P2", "statements": [2, 3], "gist": "The school has lost a third of its pupils and the clinic may close"},
            {"id": "P3", "statements": [4, 5, 6], "gist": "The Riverside plan builds 200 two- and three-bedroom houses priced for first-time buyers"},
            {"id": "P4", "statements": [7, 8], "gist": "Mr Hale's plan builds luxury flats young families cannot afford"}],
 "conclusion": "P0",
 "supports": [{"claim": "P0", "groups": [["P1", "P3", "P4"]]}, {"claim": "P1", "groups": [["P2"]]}],
 "objections": [], "answers": [],
 "aside": [{"statements": [9], "why": "greeting"}]}
Statements 4, 5 and 6 are one point: 5 and 6 say what the 200 homes are, not why to believe they will be
built. Statements 2 and 3 are one point offered as a reason for P1.

Return the same format:
{"points": [{"id": "P1", "statements": [<numbers>], "gist": "<one sentence>"}],
 "conclusion": "<point id>",
 "supports": [{"claim": "<point id>", "groups": [["<point id>", ...]]}],
 "objections": [{"point": "<point id>", "against": "<point id>"}],
 "answers": [{"point": "<point id>", "answers": "<point id>"}],
 "aside": [{"statements": [<numbers>], "why": "<a few words>"}]}

$feedback
