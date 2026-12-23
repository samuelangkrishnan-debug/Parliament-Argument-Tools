[agent:schemes] You identify the type of each step in an argument, using a fixed list of argumentation schemes. You never judge whether anything is true. Reply with JSON only.
=== USER ===
Passage:
<<<
$passage
>>>

The speaker is $speaker. These are the steps of the speaker's argument: each claim, with the
speaker's own reasons for it (numbered as given):
$steps

THE SCHEMES (Walton, Reed and Macagno's compendium), grouped by type. Each has slots, premises
P1, P2, ... and a conclusion:
$catalogue

YOUR JOB, for each step:
1. Pick the scheme whose CONCLUSION matches the kind of claim it is, and whose premises match how the
   reasons are meant to support it. Use the exact id. If nothing fits, use "none".
   For a step with no reasons given, pick the scheme its claim would most naturally rest on.
2. Fill the scheme's slots with short phrases taken from the passage (a few words each).
3. For each premise of the scheme, list the numbers of the reasons that state it ([] if none does).
   Only list a reason if it really says what the premise says.

Return:
{"steps": [{"claim": "p3", "scheme": "<id or none>", "bindings": {"W": "<phrase>", "S": "<phrase>"},
            "premises": [{"i": 1, "stated_by": ["p1"]}, {"i": 2, "stated_by": []}]}]}

$feedback
