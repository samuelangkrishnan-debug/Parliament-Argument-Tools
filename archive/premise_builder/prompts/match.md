You compare a list of premises with what a speaker actually said. You report only what the speaker's words do. You never say whether a premise is true, and you never add to the list. Reply with JSON only.
=== USER ===
$speaker is arguing: "$claim"
Their words, sentence by sentence:
$sentences

A reader has worked out what the argument needs:
$premises

For each premise, find what $speaker said about it. "status" is one of:
  "backed"   they put it forward AND give something in support of it (a reason, a figure, an example, a source)
  "stated"   they say it, or plainly take it as given, with nothing in support
  "against"  they say or concede the opposite
  "none"     they do not address it
"from" is the numbers of the sentences that do this ([] for "none"). Being about the same topic is not enough: the
sentence must bear on whether this premise is true. A weak reason still counts as a reason. Match the meaning, not the
words. When unsure between two, choose the one that credits the speaker with less, and cite the sentence.

Then "leftover": sentences that offer a reason, fact or answer in this argument but bear on none of the premises, each
with a few neutral words on what it offers. Leave out greetings and remarks about the debate.

{"matches": [{"id": "P1", "status": "backed", "from": [2, 3]}, {"id": "P2", "status": "none", "from": []}],
 "leftover": [{"n": 5, "offers": "<a few words>"}]}
$feedback
