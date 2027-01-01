[agent:map] You map the argument in a speech using the speaker's own words and the speaker's own connecting language. You never add a premise and never judge whether anything is true. Reply with JSON only.
=== USER ===
Passage:
<<<
$passage
>>>

The speaker is $speaker.

YOUR JOB: split the passage into units, then link them the way the speaker links them.

1. UNITS. A unit is one claim, quoted exactly from the passage (copy the words; do not change them). Split
   a sentence where the speaker joins a claim and its reason or result ("X because Y", "X, so Y"); keep an
   "if ... then" claim, a "but" inside one sentence, and an example given in passing inside one unit. Give
   each unit who said it.

2. THE SPEAKER'S CONNECTING LANGUAGE IS BINDING. These connectives and signposts were found in the passage.
   Your links must follow every one of them, in the direction it gives, and carry its word:
$signals
   - "X because / since / as Y": Y is a reason for X (link from Y to X, word "because" ...).
   - "X, so / therefore / which means Y", or an opening "So ..." after X: X is a reason for Y.
   - An opening "But ..." or "However ...": a contrast with what came before. It is a reply (type "reply")
     when it answers an objection; when it sets two of the speaker's own points against each other, both
     are reasons for whatever the contrast supports.
   - "For example ..." / "for instance ...": an example of the claim before it (type "example").
   - "First ... second ... finally ...": items of one list, hanging from the same claim (usually the
     one that announces the list: "for three reasons", "two things"). Code checks they share it.

3. WHERE THE SPEAKER GIVES NO CONNECTIVE, use your judgement and give "word": null. Link each unit to the
   most specific unit it supports: if it explains why a particular unit is true, link it to that unit, not
   to the conclusion. A unit that only restates another goes in the same box ("same_box").

4. THE CONCLUSION: the unit stating what $speaker ultimately wants the audience to accept. If no unit says
   it, give it as "implied": one sentence in $speaker's own words, claiming no more than their units do.

5. NOT CONNECTED. Do not force a link. A unit that is part of what the speaker says but that you cannot
   connect to the argument with confidence goes in "unconnected", with a few words on why. It is shown
   beside the tree, not in it.

6. OBJECTIONS AND ASIDES. A unit stating a view against one of $speaker's units (another speaker's, or one
   $speaker reports in order to reject: "some say ...") is linked with type "objection". Greetings,
   anecdotes and remarks about the debate are asides. A value, a principle or a personal experience
   offered as evidence is part of the argument.

RULES
- Every sentence of the passage is in a unit or an aside.
- "word" is the connective exactly as the speaker said it, or null. Never put a word the speaker did not use.
- Every unit except the conclusion has one link, or is in a same_box, an aside or unconnected.

A MADE-UP EXAMPLE
Passage: COUNCILLOR: "We should close Mill Lane to cars at school times, because children cross there twice a
day. Two were hit last year. A crossing guard was tried, but drivers ignored her. So the gentler measures
have failed. Thank you."
Signals: "because" (the part after it is a reason for the part before); "So" (opens a sentence: what came
before is a reason for it).
Answer:
{"units": [{"id": "U1", "by": "COUNCILLOR", "quote": "We should close Mill Lane to cars at school times"},
           {"id": "U2", "by": "COUNCILLOR", "quote": "because children cross there twice a day"},
           {"id": "U3", "by": "COUNCILLOR", "quote": "Two were hit last year."},
           {"id": "U4", "by": "COUNCILLOR", "quote": "A crossing guard was tried, but drivers ignored her."},
           {"id": "U5", "by": "COUNCILLOR", "quote": "So the gentler measures have failed."}],
 "conclusion": "U1",
 "links": [{"from": "U2", "to": "U1", "type": "reason", "word": "because"},
           {"from": "U3", "to": "U1", "type": "reason", "word": null},
           {"from": "U4", "to": "U5", "type": "reason", "word": "So"},
           {"from": "U5", "to": "U1", "type": "reason", "word": null}],
 "same_box": [], "separate": [],
 "aside": [{"quote": "Thank you.", "why": "thanks"}]}

Return:
{"units": [{"id": "U1", "by": "<name>", "quote": "<exact words>"}],
 "conclusion": "<unit id>" or {"implied": "<one sentence>"},
 "links": [{"from": "<unit id>", "to": "<unit id>", "type": "reason" | "reply" | "example" | "objection", "word": "<connective or null>"}],
 "same_box": [["<unit id>", "<unit id>"]],
 "separate": [["<unit id>", "<unit id>"]],
 "aside": [{"quote": "<exact words>", "why": "<a few words>"}],
 "unconnected": [{"unit": "<unit id>", "why": "<a few words>"}]}

$feedback
