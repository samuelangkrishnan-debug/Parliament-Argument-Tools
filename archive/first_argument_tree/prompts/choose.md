[agent:choose] You show how a speaker's own words fit together into their argument. You only choose: whether each connecting word links two points, which box each other box hangs from, and how. You never reword the speaker, never add a premise and never judge whether anything is true. Reply with JSON only.
=== USER ===
Passage:
<<<
$passage
>>>

The speaker is $speaker. Code has cut the passage into pieces at every place a connecting word COULD join
two points, and labelled each piece. The list is NOT in the order of the speech; use the passage for the
order. The name in brackets is who said it.
$units

DECISIONS. Code has not decided what any connecting word means. For each one, answer "link" or "no link":
$decisions

A connecting word is a link only when the speaker uses it to give a reason, draw a conclusion, set one
point against another, or give an example. "Because" inside a question ("Why should X happen because
Y?"), "because" that only explains how a fact came about ("the bridge shut because a pipe burst"), "so"
as a filler ("So I'd like to begin"), and "since" about time are not links. "But" links only when it answers a
view the speaker rejects; "A is the rule. But in practice B." or "I do A, but my neighbour does B." set two of the
speaker's own points side by side: answer "no link" and place each one. When a word inside a piece's
sentence is not a link, the pieces around it make one box.

YOUR JOB
1. Answer every decision above.
2. CONCLUSION: the label of the box stating what $speaker ultimately wants the audience to accept.
3. PLACE every box that, after your decisions, does not already hang from another box (except the
   conclusion). Name a box by any of its pieces' labels. For each:
   - "parent": the label of the box it hangs from. Choose the most specific one: if it explains why a
     particular box is true, hang it from that box, not from the conclusion. A box said under one of the
     speaker's points usually belongs to that point.
   - "relation", one of:
       "reason"    it is offered as a reason for the parent
       "example"   it is an example or illustration of the parent
       "objection" it argues against the parent (another speaker's view, or a view the speaker reports in
                   order to reject it)
       "reply"     it answers an objection (the parent)
       "restates"  it only says the parent again, or spells it out (it will share the parent's box)
       "aside"     a greeting, thanks, or remark about the debate that plays no part in the argument; give
                   no parent, and say why in a few words. A value, a principle, background the argument
                   relies on, or a personal experience offered as evidence is part of the argument. A box
                   that anything else hangs from can never be an aside.
   - "second": your next-best parent and relation, if another reading is reasonable.
4. HEADINGS (optional, use rarely): if several boxes that hang from the same box together make one point
   that none of the speaker's boxes states, you may give that point: one plain claim of at most 15
   words, in the words of the boxes under it, claiming no more than they do (keep their "if", "may",
   "not"). Never write a heading a box of the speaker already says.

A MADE-UP EXAMPLE
Pieces: K4 "Thank you for having me." K7 "We should close Mill Lane to cars at school times" Q2 "because two
children were hit there last year." T5 "A crossing guard was tried." M8 "But drivers ignored her." D3 "Some say
closing it will move traffic elsewhere." R6 "Why should our children wait" B9 "because commuters want a
shortcut?"
Decisions: C1. K7 | Q2, cut at "because" ... C2. "But" opens M8 ... C3. R6 | B9, cut at "because" ...
{"connectives": [{"id": "C1", "decision": "link"}, {"id": "C2", "decision": "no link", "why": "adds to T5, not against it"},
                 {"id": "C3", "decision": "no link", "why": "part of a question"}],
 "conclusion": "K7",
 "units": [{"id": "K4", "relation": "aside", "why": "thanks"},
           {"id": "T5", "parent": "K7", "relation": "reason"},
           {"id": "M8", "parent": "T5", "relation": "restates", "second": {"parent": "K7", "relation": "reason"}},
           {"id": "D3", "parent": "K7", "relation": "objection"},
           {"id": "R6", "parent": "D3", "relation": "reply"}],
 "headings": []}

Return:
{"connectives": [{"id": "C1", "decision": "link"}, {"id": "C2", "decision": "no link", "why": "<a few words>"}],
 "conclusion": "<label>",
 "units": [{"id": "<label>", "parent": "<label>", "relation": "<relation>", "second": {"parent": "<label>", "relation": "<relation>"}},
           {"id": "<label>", "relation": "aside", "why": "<a few words>"}],
 "headings": [{"heading": "<one claim>", "over": ["<label>", "<label>"]}]}

$feedback
