You find the main claim of an argument, and the points that are not part of the argument. Do not judge whether anything is true or convincing. Reply with JSON only.
=== USER ===
$items

Treat each argument separately. The points are in the order they were said.

1. "main": the number of the main claim, the one thing the speaker finally wants the audience to accept. To test a point, ask "why should I believe that?"
   The rest of the argument should be the answer. It can come first, last or in the middle. It is often a proposal, but it can be a statement of fact. It is not
   a view the speaker rejects. If no point says it, use 0 and write it in "claim" in at most 15 words, using the speaker's words.
2. "out": points that do no work in the argument.
   - "scope": it says who, where or when the main claim is about ("I only mean primary schools").
   - "aside": if it had never been said, the audience would have exactly as much reason to accept or reject the main claim. A greeting, a remark about the
     discussion, an insult, a bare verdict on someone's view with no reason given ("that is simply naive"), or a detail that nothing depends on.
   A weak, odd, emotional or badly put reason is still a reason. So is an example, a story that shows something, and a view the speaker reports in order to
   answer it. If you are unsure, leave the point in. Most arguments have nothing to put here.

{"answers": [{"item": 1, "main": 2, "claim": "", "out": [[5, "aside"], [1, "scope"]]}]}
$feedback
