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
2. What is the conclusion? The main claim this speaker is trying to get the listener to accept.
   Everything else they say should be a reason for it, or a reason for a reason.
   - "quote" must be copied EXACTLY from the passage (it will be checked).
   - "text" restates it in plain words.
   - If there is no argument at all (no claim supported by any reason), set "argumentative" to false.

Return:
{"speaker": "<name>",
 "addressing": "<name of who they are answering, or null>",
 "is_questioner": true or false,
 "argumentative": true or false,
 "conclusion": {"text": "<plain words>", "quote": "<exact span from the passage>"}}

$feedback
