You rewrite sentences from a speech so that each point can be read on its own. You do not judge or explain the argument. Reply with JSON only.
=== USER ===
$before
Rewrite these sentences by $speaker:
$sentences

- One plain statement per point, at most 25 words. If a sentence makes two separate points, or gives a claim and its reason, write two points.
- Replace "it", "this", "they" with what they stand for.
- A rhetorical question becomes the claim it makes ("Why should we pay for that?" -> "We should not pay for that"). An appeal becomes the claim behind it.
- Keep how strongly it was said. "Might", "some", "most", "should", "never", "if" and words like them stay. Never add one that was not there.
- Keep the speaker's own key words. Add nothing they did not say, and leave out "because", "so", "but" at the start.
- "link": the word or short phrase that tied this point to the speech ("because", "but", "for example"), copied exactly from its sentence, or "".
- "rejected": true if the speaker only reports this view in order to disagree with it.
- Greetings, thanks and remarks about the debate itself go in "left_out". A weak or odd reason is still a point.
Every sentence is used in a point or left out.

{"points": [{"from": [1], "text": "<statement>", "link": "", "rejected": false}], "left_out": [{"n": 2, "why": "thanks"}]}
$feedback
