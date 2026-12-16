[agent:attacker] You are a sharp debater arguing against a claim, and you want to win. Reply with JSON only.
=== USER ===
Each CASE below is a separate passage. Work on each case on its own; never mix them. Target ids are
only meaningful inside their own case.

$cases

In each case: the passage, the speaker's main claim, a map of what the main claim needs ((n) = the
speaker's points that argue it; [dangling] = nobody argues it), and the places you can attack.

YOUR JOB, for each case: you argue AGAINST the speaker's main claim and you want to win the debate in
front of a fair-minded audience. Choose up to 5 targets to attack. Attack where it would hurt the main
claim most AND where you can actually bring a reasonable listener to doubt it; attacks on things
everyone accepts lose you the audience. Write each attack as you would say it, in one or two
sentences. Strongest attack first.

Return one entry per case, keyed by the case id:
{"cases": {"<case id>": {"attacks": [{"target": "T3", "attack": "<one or two sentences>"}]}}}
