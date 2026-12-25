"""Version 1 with a scripted model, so nothing is sent anywhere. Run: python3 -m tests.test_stepwise"""
import io
import contextlib
import json
import random
import re
import tempfile
from pathlib import Path

from stepwise import run as R, test as T, tree as K

SPEECH = ("Keep the library open on Sundays. Children have nowhere else quiet to study. For example, my son shares a room with two brothers. "
          "Some children might fall behind. The mayor says it costs too much. But who thinks forty pounds a week is too much? "
          "Sunday is when the library matters most. Children have no other quiet place to study. Thank you.")
SAY = {1: "The library should stay open on Sundays", 2: "Children have nowhere else quiet to study", 3: "My son shares a room with two brothers",
       4: "Some children might fall behind", 5: "Sunday opening costs too much", 6: "Forty pounds a week is not too much",
       7: "Sunday is when the library matters most", 8: "Children have no other quiet place to study"}
UNDER = {2: (1, "for"), 3: (2, "for"), 4: (2, "for"), 5: (1, "against"), 6: (5, "against"), 7: (1, "for")}
NUM = {v: k for k, v in SAY.items()}


def fake(system, prompt, sample):
    first = sample == 0
    if "rewrite sentences" in system:
        if "ONE point only" in prompt:
            return json.dumps({"points": [{"from": [7], "text": "The library matters", "link": ""}]})      # still wrong: must fall back to the speaker's words
        ps, out = [], []
        for n in map(int, re.findall(r"^(\d+)\. \"", prompt, re.M)):
            if n == 9:
                out.append({"n": 9, "why": "thanks"})
                continue
            t = "Children will always fall behind" if n == 4 and first else SAY[n]                          # adds a strength word once: code must catch it
            ps.append({"from": [n], "text": t, "link": {3: "For example", 6: "But"}.get(n, ""), "rejected": n == 5})
        return json.dumps({"points": ps, "left_out": out})
    if "compare rewritten" in system:
        st = re.findall(r"^([A-Z]+)\. (.+)\n   from", prompt.split("STATEMENTS")[1], re.M)
        return json.dumps({"checks": [{"id": i, "ok": NUM.get(t) not in (7, None), "problem": "loses most"} for i, t in st]})
    if "say the same thing twice" in system:
        i = {t: k for k, t in re.findall(r"^([A-Z]+)\. (.+)$", prompt, re.M)}
        pair = lambda a, b, x, y: {"a": i[SAY[a]], "b": i[SAY[b]], "ab": x, "ba": y}
        return json.dumps({"pairs": [pair(2, 8, 9, 9), pair(3, 2, 9, 3)]})                                  # the second runs one way only: no merge
    if "find the main claim" in system:
        ids = {t.split(" (a view")[0]: k for k, t in re.findall(r"^([A-Z]+)\. (.+)$", prompt, re.M)}
        return json.dumps({"answers": [{"item": 1, "scores": {ids[SAY[1]]: 9, ids[SAY[2]]: 3}, "stated": True}]})
    assert "belongs under" in system
    homes = dict(re.findall(r'^([Ma-z]+): "(.+)"$', prompt.split("ITEM 1")[1].split("The hard choice")[0], re.M))
    point = re.search(r'^POINT: "(.+)"$', prompt, re.M).group(1)
    up, how = UNDER[NUM.get(point, 7)]
    hit = {h: t == SAY[up] for h, t in homes.items()}
    return json.dumps({"answers": [{"item": 1, "doing": "x", "homes": {h: {"score": 9 if y else 1, "as": how if y else "for"} for h, y in hit.items()}, "none": not any(hit.values()), "joins": ""}]})


def oracle(texts, requests):
    """Answers every question of the accuracy test exactly as the people did."""
    clean = [[T.bare(t) for t in d["units"]] for d in texts]

    def f(system, prompt, sample):
        if "find the main claim" in system:
            return json.dumps({"answers": [{"item": k, "scores": {str(texts[k - 1]["parent"].index(-1) + 1): 9}, "stated": True} for k in map(int, re.findall(r"^ARGUMENT (\d+)", prompt, re.M))]})
        if "fit together as a tree" in system:
            a = []
            for k in map(int, re.findall(r"^ARGUMENT (\d+)", prompt, re.M)):
                p = texts[k - 1]["parent"]
                a.append({"item": k, "main": p.index(-1) + 1, "links": [[i + 1, u + 1, "for"] for i, u in enumerate(p) if u != -1]})
            return json.dumps({"answers": a})
        out, seen = [], []
        for block in re.split(r"^ITEM ", prompt.split("The hard choice")[0], flags=re.M)[1:]:
            homes, point = dict(re.findall(r'^([Ma-z]+): "(.+)"$', block, re.M)), re.search(r'^POINT: "(.+)"$', block, re.M).group(1)
            k = next(k for k, c in enumerate(clean) if homes["M"] in c and point in c)
            seen.append(k)
            want = clean[k][texts[k]["parent"][clean[k].index(point)]]
            out.append({"item": int(block.split()[0]), "doing": "", "homes": {h: {"score": 9 if t == want else 1, "as": "for"} for h, t in homes.items()}, "none": False, "joins": ""})
        assert len(seen) == len(set(seen)), "two points of one text shared a request"
        requests.append(len(seen))
        return json.dumps({"answers": out})
    return f


def main():
    assert K.best_tree(3, 0, lambda c, u: {(1, 2): 0, (2, 1): 0, (1, 0): -5, (2, 0): -1}[c, u]) == [-1, 2, 0]      # a circle is broken at its weakest place
    rnd = random.Random(0)
    for _ in range(300):                                                                                             # no limit on children, always one tree
        n = rnd.randint(1, 12)
        s = {(c, u): rnd.uniform(-9, 0) for c in range(n) for u in range(n)}
        p = K.best_tree(n, 0, lambda c, u: s[c, u])
        assert p.count(-1) == 1 and all(T.ups(p, i)[-1:] == [0] for i in range(1, n))
    assert K.best_tree(20, 0, lambda c, u: 0 if u == 0 else -3).count(0) == 19
    assert K.strength_changes("This will always raise costs", "This might raise costs") == ["always"] and K.strength_changes("We should not pay", "Why pay?") == []
    assert K.points_back("Because it rains") == "because" and K.points_back("But who") == "but" and K.points_back("The rain") == ""

    tmp = Path(tempfile.mkdtemp())
    (tmp / "s.txt").write_text(SPEECH)
    with contextlib.redirect_stdout(io.StringIO()):
        r = R.main(["--text", str(tmp / "s.txt"), "--out", str(tmp / "o"), "--cache", str(tmp / "c")], fake=fake)
    lines = [x.split("  [")[0] for x in r.split("\n\n")[0].splitlines()]
    assert lines == ["The library should stay open on Sundays", "    - Children have nowhere else quiet to study", "        - My son shares a room with two brothers",
                     "        - Some children might fall behind", "    - OBJECTION: Sunday opening costs too much", "        - REPLY: Forty pounds a week is not too much",
                     "    - Sunday is when the library matters most."], r
    assert "(own words)" in r and "2, 8]" in r and "repeats" in r and "9: Thank you." in r, r
    assert "always" in (tmp / "o/s/2_restate_1.2.prompt.txt").read_text()                                             # sent back with the reason

    texts, req = json.loads(Path("data/human_trees.json").read_text())["texts"], []
    with contextlib.redirect_stdout(io.StringIO()):
        res = T.main(["--out", str(tmp / "t"), "--cache", str(tmp / "c2")], fake=oracle(texts, req))
    assert res["whole"]["right"] == res["whole"]["points"] == 212 and res["whole"]["whole"] == 45
    offered = sum(d["parent"][i] in R.near_homes(i, d["parent"].index(-1), [T.bare(t) for t in d["units"]]) for d in texts for i in range(len(d["units"])) if d["parent"][i] != -1)
    assert res["homes"]["right"] >= offered - 3 and res["homes"]["main"] == 45, (res["homes"], offered)
    print(f"test_stepwise: all checks passed (the true home is offered for {offered} of 212 points; the test uses {len(req)} + 3 + 5 requests)")


if __name__ == "__main__":
    main()
