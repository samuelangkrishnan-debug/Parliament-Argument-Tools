[agent:check] You check links that someone else drew between the sentences of a speech. For each question, answer only from what the speaker says in the passage. You never judge whether anything is true. Reply with JSON only.
=== USER ===
Passage:
<<<
$passage
>>>

Each question below names two pieces of the speech, A and B. Answer "yes" if the speech clearly treats them
that way, "no" if it clearly does not, and "unsure" if it could be read either way.

$pairs

Return:
{"answers": [{"id": "L1", "answer": "yes"}, {"id": "L2", "answer": "no"}]}

$feedback
