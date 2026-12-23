[agent:frame] You fit a speaker's argument to standard argument types and file the speaker's own boxes under the premises those types need. You never add a premise of your own and never judge whether anything is true. Reply with JSON only.
=== USER ===
Passage:
<<<
$passage
>>>

The speaker is $speaker. Their argument has been split into boxes (each box is their exact words) and
linked. Links marked FIXED are the speaker's own ("since", "so", "for example"): they never change.
$outline

THE ARGUMENT TYPES (Walton, Reed and Macagno's compendium), grouped by kind. Each has slots, premises
P1, P2, ... and a conclusion:
$catalogue

YOUR JOB: the shape of the tree comes from the argument types, not from you.
1. Pick the argument type whose CONCLUSION matches the kind of claim the conclusion is, and whose premises
   match how the speaker argues for it. Fill every slot with a short phrase from the passage.
2. For each premise of that type: if one of the speaker's boxes says it, give it as "stated_by". Then file
   under the premise the boxes that argue for it.
3. A premise with more than three boxes under it must be organised: give it its own argument type (a
   "frame" whose conclusion is that premise) and file those boxes under that type's premises. Go as deep
   as the speaker's argument goes, at most three levels.
4. A box the speaker linked to another with a connective stays under that box: file the box it hangs
   from, and it comes along. Every box listed in TO FILE goes in exactly one place; a box shown nested
   under another (not FIXED) comes along with it unless you file it somewhere else. Boxes that fit no
   premise go in "unfitted". A premise the speaker never argues is left empty.

TO FILE: $free

NOT CONNECTED: if a box in TO FILE has no clear relation to the argument, do not force it in: list it in
"unconnected" with a few words why. It is shown beside the tree.

Return:
{"frame": {"scheme": "<id>", "bindings": {"<slot>": "<phrase>"},
           "premises": [{"i": 1, "stated_by": "<box or null>", "children": [{"box": "P2"}, {"box": "P3"}]},
                        {"i": 2, "stated_by": null,
                         "children": [{"frame": {"scheme": "<id>", "bindings": {...}, "premises": [...]}}]}]},
 "unfitted": ["<box>", ...],
 "unconnected": [{"box": "<box>", "why": "<a few words>"}]}

$feedback
