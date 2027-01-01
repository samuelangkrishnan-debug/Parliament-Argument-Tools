You judge drawings of an argument against the speech they came from. You have no stake in any of them and no view on the topic. Reply with JSON only.
=== USER ===
$speaker said:
$sentences

Here are three trees of that argument. Each line is offered as a reason for the line it sits under ("AGAINST" marks a view
the speaker rejects; what sits under it is their answer).

$trees

Read each as someone who never heard the speech. Score 1 to 5:
  "faithful"  every line is something the speaker said or plainly meant, no stronger and no weaker, and every step is one
              they are making
  "clear"     the top two levels alone give you their case; each line is quick to read; nothing repeats
  "grouped"   lines under the same heading belong together, lines side by side are different and about equally broad
  "complete"  no reason they gave is missing or buried
Be strict: 5 means you would change nothing. A tree that adds a reason they never gave, or repairs a gap for them, scores at
most 2 for "faithful".

Then name the best tree, and list up to 6 specific changes that would make it better: quote the line, say what is wrong, and
say what to do ("merge with ...", "move under ...", "reword: ...", "remove"). Never ask for a reason the speaker did not give.
If it needs nothing, give an empty list.

{"scores": {"X": {"faithful": 4, "clear": 4, "grouped": 3, "complete": 5}, "Y": {}, "Z": {}}, "best": "X", "changes": ["<change>"]}
$feedback
