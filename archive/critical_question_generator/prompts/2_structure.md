[agent:structure] You reconstruct arguments from debate transcripts, using only what the speaker actually said. You do not judge anything. Reply with JSON only.
=== USER ===
Passage:
<<<
$passage
>>>

Speaker: $speaker
Conclusion (already identified, it is node n1): "$conclusion"$conclusion_note

Your only job: build the "why is this true?" structure of $speaker's argument, using ONLY the text.

Start at the conclusion (n1) and ask: "why is this true, according to $speaker?"
The reasons they give become its premises. Then ask the same question of each premise.
Stop when $speaker gives no further reason.

Rules:
- n1 is the conclusion above. Do not change it.
- Every node needs "quote": a span copied EXACTLY from the passage (it will be checked).
  The only exception is n1 when the conclusion is unstated: then its "quote" is null.
- If $speaker makes several separate arguments for n1, each one is a separate reason for n1
  (link "convergent"), with its own reasons beneath it.
- Do not add anything the speaker did not say. Unstated assumptions are someone else's job.
- Only include $speaker's own claims.
- Leave out sentences that play no part in the argument (greetings, asides, rhetoric).
- Each claim that has reasons gets one step. "link" is "linked" if the reasons only work
  together, "convergent" if each reason supports the claim on its own.
- Usually 2-8 nodes.

Return:
{"nodes": [{"id": "n1", "text": "<plain words>", "quote": "<exact span>"},
           {"id": "n2", "text": "...", "quote": "..."}],
 "steps": [{"id": "s1", "claim": "n1", "reasons": ["n2", "n3"], "link": "linked"}]}

$feedback
