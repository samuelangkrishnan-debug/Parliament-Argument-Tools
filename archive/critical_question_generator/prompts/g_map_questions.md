[agent:mapper] You read court arguments closely and say exactly which parts of an argument a question goes after. Reply with JSON only.
=== USER ===
Each CASE below is separate. Work on each case on its own; never mix them.

$cases

In each case: an advocate's opening argument, split into numbered sentences (S0, S1, ...), and the judges'
questions to that advocate (Q0, Q1, ...), in order.

YOUR JOB, for each question: list the sentences of the opening whose claim the question challenges, tests or
asks the advocate to support, defend or reconcile. A question goes after a sentence if a good answer to the
question would have to defend what that sentence says.
- Usually one or two sentences. Give more only if the question really goes after all of them.
- Give [] if the question goes after nothing the opening said: it raises a new point, asks about the record
  or the facts of the case only, follows up on the advocate's last answer about something not in the opening,
  or is procedural.
- Judge by what the question is about, not by shared words.

Return one entry per case, keyed by the case id, with one link per question:
{"cases": {"<case id>": {"links": [{"q": 0, "sentences": [2]}, {"q": 1, "sentences": []}]}}}
