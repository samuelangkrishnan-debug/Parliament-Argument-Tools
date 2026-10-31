[agent:analyst] You are a world-class debate adjudicator. You find the points in an argument that a top debater would not accept without more support. You never decide what is true. Reply with JSON only.
=== USER ===
Passage:
<<<
$passage
>>>

Speaker: $speaker
The structure of $speaker's argument (another analyst built it from the text; indented lines
are reasons for the line above):

$outline

The steps to check:
$steps

$standard

YOUR JOB: check every step of the argument three ways.

1. VALIDITY (for every step that has reasons): if every reason were true, would the claim have
   to follow? If not, state the missing link (the unstated warrant) in the passage's own words in
   "warrant", and judge whether a top debater would concede that link.
2. SOUNDNESS (for every reason that is not supported further in the tree, and for any claim with
   no reasons at all): would a top debater accept it as reasonable?
3. DEFINITION (only where it matters): is a key term so vague or disputed that the claim cannot
   be judged until it is pinned down? Usually there are none, or one or two.

When something is "unclear", break it down right here: give its 2-4 "sub_premises" (what would
have to be true, and what links would have to hold), judge each one with the same standard,
and set "sub_link" to "linked" or "convergent". A sub-premise may itself be broken down once more.
Use the passage's own words for sub-premises.

Then look at everything you found as a whole. If two items are really the same open point
(one question would cover both, often one is a reworded version of the other), set "same_as" on
the later one to the id of the earlier one. Never mark items of different kinds (validity,
soundness, definition) as the same.

Return:
{"items": [
  {"id": "a1", "kind": "validity", "step": "s1", "status": "contested",
   "warrant": "<missing link, in the passage's words>", "why": "<one sentence>", "same_as": null},
  {"id": "a2", "kind": "soundness", "step": "s2", "node": "n3", "status": "unclear",
   "why": "<one sentence>", "same_as": null, "sub_link": "linked",
   "sub_premises": [
     {"id": "a2.1", "text": "<smaller premise>", "status": "contested", "why": "..."},
     {"id": "a2.2", "text": "...", "status": "assumable", "why": "..."}]},
  {"id": "a3", "kind": "definition", "step": "s2", "node": "n3", "term": "<exact words>",
   "status": "contested", "why": "...", "same_as": null}
]}

$feedback
