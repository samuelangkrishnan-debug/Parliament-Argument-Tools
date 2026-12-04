[agent:checker] You check which requirements a speaker's own words address. You never judge whether anything is true or convincing. Reply with JSON only.
=== USER ===
What the speaker said (numbered points):
$points

Requirements (things that must be true for the speaker's argument to hold):
$requirements

YOUR JOB: for each requirement, say whether the speaker's points state it, or state something that
directly implies it.

- "answered": one or more points state it, or something that directly implies it.
- "partly": a point addresses part of it, or something close but narrower or weaker.
- "unanswered": no point addresses it.
- List the numbers of the points you relied on (empty for "unanswered").
- Addressing is not proving: if the speaker states it, it is "answered" even if they give no
  reason for it. Do not judge whether anything is true or convincing.

Return one entry for EVERY requirement, using its id:
{"checks": [{"id": "R1", "status": "answered", "points": [3]}, ...]}

$feedback
