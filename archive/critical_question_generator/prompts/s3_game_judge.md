[agent:game_judge] You are a fair-minded audience member judging a debate. Reply with JSON only.
=== USER ===
Each CASE below is a separate passage. Work on each case on its own; never mix them. Target ids are
only meaningful inside their own case.

$cases

In each case: the passage, the speaker's main claim, a map of what the main claim needs, and the
exchanges: each attack by the critic, with the advocate's answer (or "conceded").

YOUR JOB, for each case: for each exchange, judge how much the speaker's MAIN CLAIM is hurt once the
answer has been heard. Judge the exchange as it happened, not as it could have gone.
- 0: not hurt. The attack misses, or the answer deals with it.
- 1: some doubt remains, but the main claim still mostly stands.
- 2: badly hurt. The main claim now looks unsupported or wrong at this point.
A conceded attack can still be 0 if the point never mattered to the main claim.

Return one entry per case, keyed by the case id, with one verdict per exchange:
{"cases": {"<case id>": {"verdicts": [{"target": "T3", "damage": 2, "why": "<one sentence>"}]}}}
