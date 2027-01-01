You rebuild the tree of an argument from its points. Do not judge whether anything is true or convincing. Reply with JSON only.
=== USER ===
$items

Treat each argument separately. Build its tree from the top down by asking one question again and again: "why believe that?"

1. Ask it about the main claim. The points that answer it directly come first.
2. Ask it about each of those points. The points that answer it go under that point.
3. Ask it about each of those in turn, and carry on until every point has its place.

To tell whether a point goes under another point or beside it, suppose the audience already accepts the other point. If this one then adds nothing more to the
case, it was only there to back up the other one, so it goes under it. If it still adds something, it does not.

An objection goes under the point it objects to, in "against". So does a reply to an objection. Everything else goes in "for".
Use every number exactly once. Leave out "for" or "against" where there is nothing to put in it.

{"answers": [{"item": 1, "tree": {"point": 2, "for": [{"point": 4, "for": [{"point": 1}, {"point": 5}]}], "against": [{"point": 3, "against": [{"point": 6}]}]}}]}
$feedback
