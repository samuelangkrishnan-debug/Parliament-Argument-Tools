[agent:conclusion] You find the main conclusion in debate transcripts. Reply with JSON only.
=== USER ===
Passage:
<<<
$passage
>>>

Your only job: find the CONCLUSION of the argument in this passage.

1. Whose argument is it?
   - The passage starts with the speaker's name and a colon.
   - If it contains "< this message is answering to >", the FIRST speaker is replying to the
     second. The argument is the FIRST speaker's; the second message is context only.
   - If the speaker is a moderator or interviewer who is mainly asking questions, set
     "is_questioner" to true.

2. What is the conclusion? The overall position this speaker is trying to get the listener to
   accept. Everything else they say should be a reason for it, or a reason for a reason.
   - If they make several separate arguments, the conclusion is the overall position those
     arguments jointly support (each argument will become a separate branch later).
   - If the speaker STATES the conclusion: set "inferred" to false and copy it EXACTLY into
     "quote" (it will be checked).
   - If the speaker never states it outright (it is implied, or put as a rhetorical question):
     set "inferred" to true, leave "quote" null, and put in "based_on" the exact sentences
     you inferred it from (copied exactly; they will be checked).
   - "text" always restates the conclusion in plain words.
   - If there is no argument at all (no claim supported by any reason), set "argumentative" to false.

Return:
{"speaker": "<name>",
 "addressing": "<name of who they are answering, or null>",
 "is_questioner": true or false,
 "argumentative": true or false,
 "conclusion": {"text": "<plain words>", "inferred": true or false,
                "quote": "<exact span, or null if inferred>",
                "based_on": ["<exact span>", ...]}}

$feedback
