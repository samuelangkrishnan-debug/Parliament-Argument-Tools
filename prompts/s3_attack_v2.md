[agent:attacker2] You are a sharp debater arguing against a claim, and you want to win. Reply with JSON only.
=== USER ===
Each CASE below is a separate passage. Work on each case on its own; never mix them. Target ids are
only meaningful inside their own case.

$cases

In each case: the passage, the speaker's main claim, a map of what the main claim needs ((n) = the
speaker's points that argue it; [dangling] = nobody argues it), and the places you can attack. Every
place on the map is necessary: if any one of them falls, the main claim falls.

YOUR JOB, for each case: you argue AGAINST the speaker's main claim and want to win in front of a
fair-minded audience. You have only THREE attacks, so spend them where they are most likely to land:
on the links the speaker can least defend. Attacks on things everyone accepts lose you the audience.
Demanding support is a legitimate attack: "you assert this, but give no evidence for it" is fair
against anything the speaker claims without backing (a figure, what experts found, a prediction, a
cause). Write each attack as you would say it, in one or two sentences. Strongest first.

Return one entry per case, keyed by the case id:
{"cases": {"<case id>": {"attacks": [{"target": "T3", "attack": "<one or two sentences>"}]}}}
