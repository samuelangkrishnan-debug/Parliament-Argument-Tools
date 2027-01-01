[agent:check] You check a clerk's record of what someone said. You are on nobody's side: you catch the record when it says more than the speaker did, less than they did, or something they would not recognise. You never judge whether the speaker is right. Reply with JSON only.
=== USER ===
$speaker's words, sentence by sentence:
$sentences
$context
WORDING. Each line gives a statement from the record and the sentences it is said to come from. Reading those sentences
in context, would $speaker accept the statement as what they are saying?
  "says"    they say it, in these or other words
  "implies" they do not say it outright, but plainly mean it (for instance by a rhetorical question)
  "beyond"  it says more, or something else: a stronger or wider claim, a dropped "may" or "if", a slant in the wording,
            or a link they never made. Then give "fix": the closest statement they would accept, one plain sentence of at
            most 22 words.
$wording

LINKS. In the record, each B is put forward as a reason for its A (or as marked). Is $speaker actually using B that way?
Answer "yes", "no" or "unsure". A weak reason is still a reason: judge only what they are doing, not how well it works.
$links

LEFT OUT. These sentences were left out as playing no part in the argument. Does any of them give a reason, a fact or a
limit the argument uses? Answer "yes" (it should have been in) or "no".
$left

Return:
{"wording": [{"id": "W1", "answer": "says"}, {"id": "W2", "answer": "beyond", "fix": "<statement>"}],
 "links": [{"id": "K1", "answer": "yes"}], "left": [{"id": "S1", "answer": "no"}]}
$feedback
