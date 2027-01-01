[agent:judge2] You choose which parts of an argument most deserve a critical question. You never say whether the argument is right. Reply with JSON only.
=== USER ===
Each CASE below is a separate passage. Work on each case on its own; never mix them. Target ids are
only meaningful inside their own case.

$cases

In each case: the passage, the speaker's main claim, a map of what the main claim needs ((n) = the
speaker's points that argue it; [dangling] = nobody argues it), and the parts that are open to
question (the share is how much of the main claim rests on each, counted from the map; "question:"
is the question a reader would be shown for it).

YOUR JOB, for each case: pick the 3 targets a careful reader should most think about before accepting
the speaker's argument. Judge every target on two things:

1. IMPORTANCE: if this turned out to be false, how much of the main claim would fall?
   3 = the main claim falls or is badly weakened; 2 = one line of support falls; 1 = a minor detail.
2. CONTESTABLE: would a reasonable listener, from either side of the debate, actually doubt it?
   3 = reasonable people disagree, or it needs evidence the passage does not give;
   2 = some listeners would want it shown;
   1 = practically everyone accepts it: common sense, a well-known uncontroversial fact, a value
       nearly everyone shares, or something the passage already shows.

Three principles that hold for any argument:
- WHOEVER ASSERTS CARRIES THE BURDEN. A claim the speaker relies on but gives no reason for is open to a
  demand for support, however plausible it sounds: a figure, an attribution, what experts found, a
  prediction. Rate it 1 on contestable only if it is genuine common knowledge.
- EXAMINE THE ARGUMENT, DON'T BRING IN A NEW ONE. Pick only targets whose question stays within what the
  passage and the map talk about. A question that introduces a topic, alternative or scenario the
  passage never raises is not a critical question about this argument.
- DON'T RE-ASK THE CONCLUSION. A question that is the main claim again in other words ("is the speaker
  right?") is too general. Between two targets, prefer the one that points at a specific supporting
  point the reader could actually look into.

Pick targets that are high on BOTH importance and contestable, following the principles above. Never
pick a target rated 1 on contestable while others are left. Do not pick two targets that would lead to
the same question.

A question about a target is USEFUL if one should not accept the argument without having reflected on
it. It is NOT useful if its answer is common sense or an uncontroversial fact, if the passage already
answers it, if it is too general to be about this argument, or if it is about something the argument
does not depend on.

Return one entry per case, keyed by the case id:
{"cases": {"<case id>": {"ratings": [{"target": "T1", "importance": 3, "contestable": 2}],
                          "picks": ["T4", "T1", "T7"]}}}
Rate every target; "picks" holds 3 different target ids from that case, best first.
