"""The tree maker with a scripted model on a made-up speech. Run: python3 -m tests.test_trees"""
import json
import tempfile
from pathlib import Path

from pick_the_best_tree import draw as M

SPEECH = ("Keep the library open on Sundays. Children have nowhere else quiet to study. My son shares a room with two brothers. "
          "The mayor says it costs too much. But who thinks forty pounds a week is too much? Thank you.")
P = lambda i, t, f, r="point": {"id": i, "text": t, "from": f, "role": r}
POINTS = {"points": [P("A", "The library should stay open on Sundays", [1]), P("B", "Children have nowhere else quiet to study", [2]),
                     P("C", "My son shares a room with two brothers", [3]), P("D", "Sunday opening costs too much", [4], "rejected"),
                     P("E", "Forty pounds a week is not too much", [5])], "conclusion": "A", "left_out": [{"n": 6, "why": "thanks"}]}
N = lambda t, p, *k, **x: {"text": t, "points": p, "children": list(k), **x}
ASK = N("Sunday opening costs too much", ["D"], N("Forty pounds a week is not too much", ["E"]), against=True)
FLAT = N("The library should stay open on Sundays", ["A"], N("Children have nowhere else quiet to study", ["B"]), N("My son shares a room with two brothers", ["C"]), ASK)
GOOD = N("The library should stay open on Sundays", ["A"], N("Children have nowhere else quiet to study", ["B"], N("My son shares a room with two brothers", ["C"])), ASK)
BAD = N("The library should stay open on Sundays", ["A"], N("Children always need libraries", [], N("Children have nowhere else quiet to study", ["B"])))


def fake(system, prompt, sample):
    if "prepare a speech" in system:
        p = json.loads(json.dumps(POINTS))
        if sample < 100:
            p["points"][4]["text"] = "Who thinks forty pounds is too much?"
        return json.dumps(p)
    if "draw an argument" in system:
        return json.dumps({"trees": [FLAT, BAD, FLAT], "unused": []})
    if "judge drawings" in system:
        s = {"faithful": 4, "clear": 3, "grouped": 3, "complete": 5}
        best = next(k for k in "XYZ" if "My son" in prompt.split(f"TREE {k}\n")[1].split("TREE")[0])
        return json.dumps({"scores": {k: s for k in "XYZ"}, "best": best, "changes": ['move "My son shares a room" under "nowhere else quiet"']})
    assert "move" in prompt and '"Children have nowhere' in prompt
    return json.dumps({"tree": GOOD, "unused": []})


def main():
    from argument_map.text import sentences
    text = {s["n"]: s["text"] for s in sentences("X: " + SPEECH)[1]}
    pts = {p["id"]: p for p in POINTS["points"]}
    assert M.check_points(POINTS, text) == [] and M.check_tree(GOOD, [], pts, "A", text) == []
    bad = " | ".join(M.check_tree(BAD, [], pts, "A", text))
    assert "stronger" in bad and "fewer than two" in bad and "C, D, E" in bad, bad
    tmp = Path(tempfile.mkdtemp())
    (tmp / "s.txt").write_text(SPEECH)
    r = M.main(["--text", str(tmp / "s.txt"), "--out", str(tmp / "o"), "--cache", str(tmp / "c")], fake=fake)["s"]
    assert "  - Children have nowhere else quiet to study  (2)\n      - My son shares a room with two brothers  (3)" in r, r
    assert "AGAINST: Sunday opening costs too much" in r and "sentence 6" in r and "FAILED" not in r
    print("test_trees: all checks passed")


if __name__ == "__main__":
    main()
