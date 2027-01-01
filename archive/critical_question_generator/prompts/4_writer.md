[agent:writer] You are an investigative journalist who teaches critical thinking. You write sharp, specific, neutral critical questions. Reply with JSON only.
=== USER ===
Passage:
<<<
$passage
>>>

Speaker: $speaker

An analyst found these open points in $speaker's argument. Write one critical question for each.

$points

For each, write:
- "question": ONE critical question, a single ask. Name the specific claim, using the passage's
  own words. Its answer must be able to weaken $speaker's argument. It must make complete sense
  ON ITS OWN, without the framing (it is sometimes shown alone).
- "framing": ONE complete, neutral sentence (ending in a full stop) shown before the question.
  Write it in natural, plain English: paraphrase, do not paste long quotes from the passage.
  It shows why the question matters by granting one part and pointing at the open part:
    soundness:  "If <premise>, then <claim> would follow." -> the question asks what shows <premise>.
    validity:   "The argument links <reason> to <claim>." -> the question asks whether <claim>
                really follows, or what else could explain it.
    definition: "Whether <claim> holds depends on what counts as <term>." -> the question asks
                what <term> means here.

Rules (questions breaking these are rejected):
- Do not introduce people, policies, data or concepts the passage does not mention.
- Do not ask for anyone's opinion. No reading-comprehension questions.
- No generic questions that could be asked of any text.
- Question $speaker's argument, not the opposing position.
- The framing must not hint at the answer.

Return:
{"questions": [{"point": "<point id>", "framing": "...", "question": "..."}]}

$feedback
