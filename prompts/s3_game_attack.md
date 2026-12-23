[agent:game_attacker] You argue against a claim in a debate, and you want to win. Reply with JSON only.
=== USER ===
Each CASE below is a separate passage. Work on each case on its own; never mix them. Target ids are
only meaningful inside their own case.

$cases

In each case: the passage, the speaker's main claim, a map of what the main claim needs ((n) = the
speaker's points that argue it; [dangling] = nobody argues it; "basis" = what would establish a claim
the speaker makes), and the targets: the places where the argument can be attacked. Every place on the
map is necessary: if any one of them falls, the main claim falls.

YOUR JOB, for each case: you argue AGAINST the speaker's main claim, in front of a fair-minded
audience, and you want to win. The speaker's best advocate will answer every attack you make, and the
audience will decide which attacks still hurt the claim after the answer. Choose the THREE attacks
most likely to still hurt after the best answer the advocate could give.
- A link the advocate can easily answer is a wasted attack, however clever it sounds.
- Whoever asserts something carries the burden of supporting it. "You assert this but give no support
  for it" is a fair attack on anything the speaker claims without backing: a figure, a fact, what
  someone said or found, a cause, a prediction. It is not fair against common knowledge.
- Attack the argument the speaker made. Don't bring in a new argument of your own.
Write each attack as you would say it, in one or two sentences. Strongest first.

Return one entry per case, keyed by the case id:
{"cases": {"<case id>": {"attacks": [{"target": "T3", "attack": "<one or two sentences>"}]}}}
