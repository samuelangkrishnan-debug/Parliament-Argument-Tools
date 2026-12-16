[agent:assume] You judge whether ordinary listeners would take a statement for granted. You never say whether it is true. Reply with JSON only.
=== USER ===
Each CASE below is a separate passage. Work on each case on its own; never mix them. Target ids are
only meaningful inside their own case.

$cases

In each case, the speaker's argument needs each listed target to be true. For EACH target: would a
reasonable listener, from either side of that debate, accept it without being shown?
  1 = taken for granted by practically everyone: common sense, a well-known uncontroversial fact, a
      value almost everyone shares, or something the passage itself already shows.
  2 = some listeners would want it shown.
  3 = reasonable people dispute it, or it needs evidence the passage does not give.
Rate how contestable it is, not how important it is and not whether you think it is true.

Made-up examples: "Breathing heavily polluted air harms people's health" -> 1.
"Cars, rather than other sources, cause most of the pollution in the town centre" -> 3.

Return one entry per case, keyed by the case id:
{"cases": {"<case id>": {"ratings": [{"target": "T1", "rating": 2}]}}}
Rate every target in every case.
