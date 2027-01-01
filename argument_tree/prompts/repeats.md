You find statements that say the same thing twice. Reply with JSON only.
=== USER ===
These statements are in random order.
$points

List every pair where one statement repeats the other. For each pair give two scores from 0 to 10:
- "ab": if a is true, how surely is b true just by what the words mean?
- "ba": if b is true, how surely is a true just by what the words mean?
Both are high only for real repeats. A reason and the claim it supports are not repeats. An example and the point it shows are not repeats. Sharing a topic is not enough.
If there are no repeats, return an empty list.

{"pairs": [{"a": "K", "b": "T", "ab": 9, "ba": 9}]}
$feedback
