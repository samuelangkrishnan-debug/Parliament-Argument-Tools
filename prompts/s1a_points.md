[agent:points] You find the argumentative statements in debate transcripts and copy them exactly. You never judge them. Reply with JSON only.
=== USER ===
Passage:
<<<
$passage
>>>

YOUR JOB: list every statement in this passage that plays a part in an argument, copied exactly.

An argument is a set of statements where some (premises) give reasons for or against another
(a conclusion). List every statement that plays a part in one: a conclusion, a reason, a piece of
evidence, an objection, or an answer to an objection.

1. WHAT TO LIST
- Statements by anyone in the passage: the speaker, and a moderator or interviewer who asserts
  something.
- If the passage contains "< this message is answering to >", the speaker is replying to the
  message after that marker. List the argumentative statements in BOTH messages.
- Views the speaker reports in order to answer them ("my opponent says...", "some people think...").
- Statistics, studies, examples and facts offered as reasons.
- Credentials and appeals to authority ("I am a doctor", "independent experts have looked at
  this"): they are offered as reasons to believe the speaker.
- Points whose conclusion is cut off or left unfinished: they are still part of an argument.
- Rhetorical questions used to make a point.

2. WHAT TO LEAVE OUT
- Text that is not part of any argument: greetings, thanks, filler, scene-setting, and statements
  that are neither offered as a reason for anything nor argued for.

3. HOW TO COPY
- Copy each statement EXACTLY as written: same words, same order. Do not paraphrase, correct
  grammar, or join separate sentences. Every copy is checked against the passage.
- One point per item. If a sentence makes two separate points, list them as two items, each
  copied exactly.
- You may leave out a linking word at the start, such as "and", "so" or "but".
- List items in the order they appear.

Example (made up):
Passage: "ALEX: Thanks for having me. Look, we should ban cars from the centre. Pollution there is
dangerous: a city study found it is twice the safe limit. People say shops will suffer, but
footfall rises when streets are quiet."
Answer:
{"points": [
  {"quote": "we should ban cars from the centre"},
  {"quote": "Pollution there is dangerous"},
  {"quote": "a city study found it is twice the safe limit"},
  {"quote": "People say shops will suffer"},
  {"quote": "footfall rises when streets are quiet"}
]}
("Thanks for having me" and "Look" are left out: they are not part of the argument.)

Return:
{"points": [{"quote": "<exact words>"}, ...]}

$feedback
