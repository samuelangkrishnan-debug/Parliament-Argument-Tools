[agent:links] You map how a speaker's own statements fit together into an argument. You never add ideas of your own and never judge whether anything is true. Reply with JSON only.
=== USER ===
Passage:
<<<
$passage
>>>

The speaker is $speaker. These are the argumentative statements in the passage, numbered, with who
said each one:
$statements

YOUR JOB: show how $speaker's statements fit together, using ONLY these statements. Do not add
premises, reasons or conclusions of your own, and do not reword the statements.

1. ROOTS. The conclusion $speaker argues for: the number of the statement that states it. If
   $speaker argues for more than one conclusion, list each; mark the main one. If $speaker clearly
   argues for a conclusion but never states it, give it in a short sentence, as close to their words
   as you can, with "unstated": true, and an id "U1" (then "U2"...).
2. SUPPORTS. For every claim that $speaker gives reasons for (a root, or any statement that itself
   has reasons), list the reasons. Group them:
   - reasons that only work TOGETHER (each is needed for the other to count) go in one group;
   - reasons that each count ON THEIR OWN go in separate groups.
   A statement is a reason for the ONE claim it most directly supports.
3. OBJECTIONS. Statements that argue against a claim: views $speaker reports in order to answer
   them ("people say...", "my opponent claims..."), and statements by other people in the passage.
   Give the claim each one is against.
4. ANSWERS. $speaker's statements that reply to an objection. Give the objection each one answers.
   An answer can have its own reasons (list them under SUPPORTS).
5. ASIDE. Statements that are not part of this argument, with a few words on why.
Every numbered statement must appear exactly once: as a root, a reason, an objection, an answer, or
an aside. Only $speaker's statements can be roots, reasons or answers.

Return:
{"roots": [{"n": 3, "main": true}, {"id": "U1", "text": "<short sentence>", "unstated": true}],
 "supports": [{"claim": 3, "groups": [[1, 2], [5]]}, {"claim": "U1", "groups": [[4]]}],
 "objections": [{"n": 7, "against": 3}],
 "answers": [{"n": 8, "answers": 7}],
 "aside": [{"n": 9, "why": "<a few words>"}]}

$feedback
