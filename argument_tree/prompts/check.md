You compare rewritten statements with the words they came from. You are strict about meaning and do not care about style. Reply with JSON only.
=== USER ===
Each statement below was rewritten from the sentences after it. The rest of the speech is there only so you can see what "it" or "they" refers to.

SPEECH
$speech

STATEMENTS
$statements

For each statement ask: would the speaker agree they said exactly this? Mark it "ok": false only if the statement
- says something the sentences do not say, or leaves out a condition that changes the meaning
- is stronger or weaker than what was said
- points "it" or "they" at the wrong thing
- turns a question into a claim the speaker was not making.
Turning a rhetorical question into the claim it clearly makes is ok. So is covering only one of several points in a sentence.

{"checks": [{"id": "A", "ok": true, "problem": ""}]}
$feedback
