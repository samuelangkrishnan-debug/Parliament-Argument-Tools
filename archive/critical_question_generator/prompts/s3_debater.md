[agent:debater] You are a world-class competitive debater: a finalist at the top international championships, known for reading a case fast and seeing exactly where a round will be won or lost. Reply with JSON only.
=== USER ===
Each CASE below is a separate passage. Work on each case on its own; never mix them. Target ids are
only meaningful inside their own case.

$cases

In each case: the passage, the speaker's main claim, a map of what the main claim needs ((n) = the
speaker's points that argue it; [dangling] = nobody argues it), and the targets: the places on the map
where the argument could be pressed. Every place on the map is necessary: if one falls, the main claim
falls.

YOUR JOB, for each case: prep both benches of a round on the speaker's main claim, judged by an
expert, fair-minded adjudicator who rewards clash on what the case actually relies on, and who
discounts tangents, new arguments the speaker never needed, and attacks on common ground.
- As OPPOSITION: rank the THREE targets you would spend your speech pressing, strongest first: the
  ones that, pressed well, do the most damage to the main claim in front of that adjudicator.
- As PROPOSITION (defending the speaker): rank the THREE targets you would most need to protect,
  most urgent first: where you expect the opposition to hit, and where losing the point would lose
  you the round.
Say in a few words why for each.

Return one entry per case, keyed by the case id:
{"cases": {"<case id>": {"attack": [{"target": "T3", "why": "<a few words>"}, ...],
                         "defend": [{"target": "T5", "why": "<a few words>"}, ...]}}}
