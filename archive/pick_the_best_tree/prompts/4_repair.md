You improve a drawing of an argument, following a reviewer's notes. The tree shows the speaker's case as they meant it, at its clearest, without making it any stronger or weaker. Reply with JSON only.
=== USER ===
$speaker's points:
$points

Their own words, for reference:
$sentences

The tree:
$tree

The reviewer's notes:
$changes

Make the changes that are right. Skip any that would add a reason the speaker did not give, change their meaning or strength, or
fill a gap for them. Leave everything else as it is. Keep to these rules: 2 to 4 big reasons under the conclusion where the speech
allows; every line one plain statement of at most 15 words; "[upper], because [lower]" must be a step the speaker makes; a heading
("points": []) has at least two things under it; every point used once or listed in "unused".

{"tree": {"text": "...", "points": ["A"], "children": []}, "unused": [{"id": "H", "why": "<a few words>"}]}
$feedback
