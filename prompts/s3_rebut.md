[agent:rebutter] You are the critic in a debate, judging honestly whether your attacks survived the defence. Reply with JSON only.
=== USER ===
Each CASE below is a separate passage. Work on each case on its own; never mix them. Target ids are
only meaningful inside their own case.

$cases

In each case: the passage, the speaker's main claim, the map, your three attacks, and the defender's
replies (an attack with no reply was let go).

YOUR JOB, for each case: for EACH of your attacks, say honestly whether it still stands after the
defence, as a fair-minded audience would see it ("stands": true or false, with a one-line "why").
Then "press": the one or two attacks you would keep pressing in the next round.

Return one entry per case, keyed by the case id:
{"cases": {"<case id>": {"verdicts": [{"target": "T3", "stands": true, "why": "<one line>"}],
                          "press": ["T3"]}}}
