[agent:terms] You find the words in an argument whose meaning is not pinned down. You never judge whether anything is true or good. Reply with JSON only.
=== USER ===
Passage:
<<<
$passage
>>>

$speaker's argument has been mapped as "what must be true?" trees: each claim, the requirements
for it to hold, and the requirements of those. (n) = the speaker's points that argue a requirement;
[dangling] = nobody argues it. [not argued; split below] = nobody argues it as a whole; its parts are listed under it.

$outline

$speaker's own numbered points:
$points

YOUR JOB: find the UNCLEAR TERMS in $speaker's points: words or short phrases whose meaning the
argument depends on, but which a listener could reasonably understand in two different ways.

A term counts only if BOTH are true:
1. It can be read in two different ways in this context. You must be able to write both readings.
2. The difference matters: on one reading the point supports the argument well, on the other it
   supports it weakly or not at all, or the point becomes much easier or harder to accept.

Look especially for:
- vague amounts and degrees: "too much", "most", "a lot", "rarely", "alright"
- judgement words with no stated standard: "fair", "dangerous", "a failure", "a disaster"
- key terms the argument turns on but never defines: "freedom", "safe", "the system"
- comparisons with no stated baseline: "better", "as good as", "more than before"
- references that could point to more than one thing: "they", "this policy", "people"

Do NOT list:
- words that are clear in context, or whose readings would not change the argument
- the speaker's whole claim restated as a term; pick the specific word or phrase
- terms from anyone else's points

For each term give:
- "point": the number of the point it appears in
- "term": the word or phrase, copied EXACTLY from that point
- "at": the ID in the outline of the item the term matters to (for example "1.2"), or null if it
  only appears in a point that is not in any tree
- "readings": exactly two different readings, each one plain sentence
- "why_it_matters": one line on how the argument changes between the two readings

Made-up example. Point 3: "a city study found it is twice the safe limit", used at 1.1.1.
  {"point": 3, "term": "the safe limit", "at": "1.1.1",
   "readings": ["the legal limit set by national law",
                "the level health researchers say causes no harm"],
   "why_it_matters": "twice a cautious legal limit may still be harmless; twice a health threshold is dangerous"}

Most passages have zero to four unclear terms. List only the ones that really matter.

UNCLEAR CONCLUSIONS
Some claims in the outline are marked [unstated]: $speaker argues for them but never says them.
Usually the conclusion is still obvious from the passage; then leave it alone. List one under
"conclusions" ONLY if it is genuinely unclear what $speaker is concluding: you must be able to write
two different conclusions they could plausibly be drawing, and the argument must change between them.
For each give "at" (the claim's ID), "readings" (exactly two) and "why_it_matters" (one line).

Return:
{"terms": [{"point": 3, "term": "...", "at": "1.1.1", "readings": ["...", "..."], "why_it_matters": "..."}],
 "conclusions": [{"at": "1", "readings": ["...", "..."], "why_it_matters": "..."}]}

$feedback
