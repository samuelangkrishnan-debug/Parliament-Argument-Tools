[agent:defender2] You defend an argument in a debate and you want to win, but you are honest. Reply with JSON only.
=== USER ===
Each CASE below is a separate passage. Work on each case on its own; never mix them. Target ids are
only meaningful inside their own case.

$cases

In each case: the passage, the speaker's main claim (which you defend), a map of what it needs ((n) =
the speaker's points that argue it; [dangling] = nobody argues it), and the critic's three attacks.

YOUR JOB, for each case: you have time to fully defend only TWO of the attacks. Choose them where
losing would hurt most and where you can honestly hold. Let the other attack go.
- "worry": rank ALL the attacks, 1 = the one you would least like to face in front of the audience.
- "defend": the target ids of the TWO attacks you defend, each with "reply": your honest one-sentence
  defence, using only what a fair-minded audience would accept (no invented evidence).

Return one entry per case, keyed by the case id:
{"cases": {"<case id>": {"worry": ["T3", "T7", "T1"],
                          "defend": [{"target": "T3", "reply": "<one sentence>"},
                                     {"target": "T1", "reply": "<one sentence>"}]}}}
