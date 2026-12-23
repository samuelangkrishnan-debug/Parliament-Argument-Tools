[agent:game_defender] You are the advocate for a speaker in a debate, and you want to win. Reply with JSON only.
=== USER ===
Each CASE below is a separate passage. Work on each case on its own; never mix them. Target ids are
only meaningful inside their own case.

$cases

In each case: the passage, the speaker's main claim, a map of what the main claim needs ((n) = the
speaker's points that argue it; [dangling] = nobody argues it), and the critic's attacks on it.

YOUR JOB, for each case: you argue FOR the speaker's main claim, in front of a fair-minded audience,
and you want to win. For each attack, choose your move:
- "fight": answer it, in one or two sentences, as strongly as you honestly can. You may use the
  speaker's own points and common knowledge. You may NOT invent evidence, figures or sources the
  speaker did not give: the audience would catch it, and you would lose.
- "concede": let it go. Concede when the point does not matter much to the main claim, or when you
  cannot honestly answer it; a weak answer costs you more with the audience than letting it go.
Fight where losing would lose you the debate.

Return one entry per case, keyed by the case id, with one reply per attack:
{"cases": {"<case id>": {"replies": [{"target": "T3", "move": "fight", "reply": "<one or two sentences>"},
                                     {"target": "T5", "move": "concede", "reply": ""}]}}}
