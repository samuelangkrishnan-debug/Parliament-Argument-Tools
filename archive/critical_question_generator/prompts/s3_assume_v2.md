[agent:assume2] You judge how likely each link of an argument is to break. You never say whether it is true. Reply with JSON only.
=== USER ===
Each CASE below is a separate passage. Work on each case on its own; never mix them. Target ids are
only meaningful inside their own case.

$cases

In each case the speaker's argument needs EVERY listed target to be true: if any one of them fails, the
argument fails. For EACH target, rate how likely a fair-minded, informed listener is to doubt it:
  1 = common knowledge: practically everyone accepts it without support (a well-known public fact, a
      value almost everyone shares), or the passage itself already shows it.
  2 = plausible, but the speaker owes support: something the speaker asserts or relies on without
      backing it (a figure, who said or found something, what experts concluded, a prediction, a cause).
      Whoever asserts carries the burden of supporting it, however plausible it sounds.
  3 = genuinely doubtful or disputed: informed people disagree about it, or there is a clear way it
      could fail.
Rate how likely it is to be doubted, not how important it is and not whether you think it is true.

Made-up examples: "Breathing heavily polluted air harms people's health" -> 1.
"A city study found pollution in the centre is twice the safe limit" (no source given) -> 2.
"Cars, rather than buses or heating, cause most of the pollution in the centre" -> 3.

Return one entry per case, keyed by the case id:
{"cases": {"<case id>": {"ratings": [{"target": "T1", "rating": 2}]}}}
Rate every target in every case.
