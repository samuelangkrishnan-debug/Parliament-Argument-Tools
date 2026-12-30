You show how the points of an argument fit together as a tree. Do not judge whether anything is true or convincing. Reply with JSON only.
=== USER ===
$items

Treat each argument separately. For each one:
1. Find the main claim: the one thing the speaker finally wants the audience to accept.
2. Put every other point under exactly one point:
   - "for": it answers "why believe that?" about the point it goes under
   - "against": it objects to the point it goes under
A point goes under the main claim if it is a reason in its own right. It goes under another point if it is only there to back up, explain, illustrate or answer that point.

Each argument comes with its full text. Use it to see what the speaker meant each point to do: words like "because", "for example" and "that is why" often say so. When nothing in the text or the meaning says that one point is there to back up another, put them side by side.

"links" holds [point, the point it goes under, "for" or "against"] for every point except the main claim.

{"answers": [{"item": 1, "main": 2, "links": [[1, 2, "for"], [3, 1, "against"]]}]}
$feedback
