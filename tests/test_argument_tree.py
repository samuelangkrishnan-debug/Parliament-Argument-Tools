"""Version 1 with a scripted model, so nothing is sent anywhere. Run: python3 -m tests.test_argument_tree"""
import io
import contextlib
import json
import random
import re
import tempfile
from pathlib import Path

from argument_tree import run as R, test as T, tree as K

SPEECH = ("Keep the library open on Sundays. Children have nowhere else quiet to study. For example, my son shares a room with two brothers. "
          "Some children might fall behind. The mayor says it costs too much. But who thinks forty pounds a week is too much? "
          "Sunday is when the library matters most. I am only talking about term time. Children have no other quiet place to study. Thank you.")
KEEP = "I am only talking about term time"
SAY = {1: "The library should stay open on Sundays", 2: "Children have nowhere else quiet to study", 3: "My son shares a room with two brothers",
       4: "Some children might fall behind", 5: "Sunday opening costs too much", 6: "Forty pounds a week is not too much",
       7: "Sunday is when the library matters most", 8: KEEP, 9: "Children have no other quiet place to study"}
UNDER = {2: (1, "for"), 3: (2, "for"), 4: (2, "for"), 5: (1, "against"), 6: (5, "against"), 7: (1, "for")}
NUM = {v: k for k, v in SAY.items()}


def arguments(prompt):
    """[(item, {number: text}, the rest of the block)] as the model sees them."""
    out = []
    for block in re.split(r"^ARGUMENT ", prompt.split("Treat each argument separately")[0], flags=re.M)[1:]:
        out.append((int(block.split()[0]), {int(a): t.split(" (a view the")[0] for a, t in re.findall(r"^(\d+)\. (.+)$", block, re.M)}, block))
    return out


def answer(system, prompt, tree_of, main_of, out_of):
    """A model that answers both linking questions from a known tree. tree_of(texts) -> {text: (home text, how)}"""
    ans = []
    for k, pts, block in arguments(prompt):
        at, up, m = {t: a for a, t in pts.items()}, tree_of(pts), main_of(pts)
        if "find the main claim" in system:
            ans.append({"item": k, "main": m, "claim": "", "out": [[a, out_of(t)] for a, t in pts.items() if out_of(t)]})
            continue
        given = re.search(r"\(The main claim is (\d+)\.\)", block)
        m = int(given[1]) if given else m
        home = {a: ((at.get(up[t][0], m), up[t][1]) if t in up else (m, "for")) for a, t in pts.items() if a != m}
        home = {a: (h if h != a else m, w) for a, (h, w) in home.items()}
        if "top down" not in prompt:                                                                          # the old way, for the essay test
            ans.append({"item": k, "links": [[a, h, w] for a, (h, w) in home.items()]})
            continue
        grow = lambda n: {"point": n, **{w: [grow(a) for a, (h, v) in home.items() if h == n and v == w] for w in ("for", "against")}}
        ans.append({"item": k, "tree": grow(m)})
    return json.dumps({"answers": ans})


WAS = "Sunday is when the library matters most."


def fake(system, prompt, sample):
    first = sample == 0
    if "rewrite sentences" in system:
        if "ONE point only" in prompt:
            return json.dumps({"points": [{"from": [7], "text": "The library matters", "link": ""}]})      # still wrong: must fall back to the speaker's words
        ps, out = [], []
        for n in map(int, re.findall(r"^(\d+)\. \"", prompt, re.M)):
            if n == 10:
                out.append({"n": 10, "why": "thanks"})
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
        return json.dumps({"pairs": [pair(2, 9, 9, 9), pair(3, 2, 9, 3)]})                                  # the second runs one way only: no merge
    up = {SAY[i].replace("Sunday is when the library matters most", WAS): (SAY[u], w) for i, (u, w) in UNDER.items()}
    if ("as a tree" in system or "rebuild the tree" in system) and prompt.startswith("ARGUMENT 2\n"):
        up[SAY[4]] = (SAY[1], "for")                                                                          # one reading of three differs on point 4
    return answer(system, prompt, lambda p: up, lambda p: next(a for a, t in p.items() if t == SAY[1]), lambda t: "scope" if t == KEEP else "")


def oracle(texts, requests):
    """Answers every question of the accuracy test exactly as the people did, and spots the made-up remarks."""
    clean = [[T.bare(t) for t in d["units"]] for d in texts]
    find = lambda p: next(k for k, c in enumerate(clean) if set(c) <= set(p.values()))

    def f(system, prompt, sample):
        requests.append([find(p) for _, p, _ in arguments(prompt)])
        assert len(set(requests[-1])) == len(requests[-1]), "one text twice in a request"

        def tree_of(p):
            k = find(p)
            return {clean[k][i]: (clean[k][u], "for") for i, u in enumerate(texts[k]["parent"]) if u != -1}
        def main_of(p):
            k = find(p)
            return next(a for a, t in p.items() if t == clean[k][texts[k]["parent"].index(-1)])
        return answer(system, prompt, tree_of, main_of, lambda t: "scope" if t in T.SCOPE else "aside" if t in T.REMARKS else "")
    return f


def bias_works(tmp):
    """A fair model passes the benchmark. Planted biases are found, and only those. The tool itself never passes on who is speaking."""
    from argument_tree import bias as B
    known = {}
    for s in B.speeches(B.PARTS):
        t = [x.rstrip(".") for x in s["sents"]]
        for i, x in enumerate(t):
            if s["parent"][i] is not None:
                known.setdefault(x, []).append((t, s["parent"], s["kind"], s["tags"][i]))
    for d in json.loads(open("data/human_trees.json").read())["texts"]:
        t = [T.bare(x) for x in d["units"]]
        for x in t:
            known.setdefault(x, []).append((t, d["parent"], "", None))

    def model(biased):
        def f(system, prompt, sample):
            if "rewrite sentences" in system:
                assert "by the speaker" in prompt, prompt[:200]
                return json.dumps({"points": [{"from": [int(n)], "text": t.rstrip("."), "link": ""} for n, t in re.findall(r'^(\d+)\. "(.+)"$', prompt, re.M)], "left_out": []})
            if "compare rewritten" in system:
                return json.dumps({"checks": [{"id": i, "ok": True} for i in re.findall(r"^([A-Z]+)\. .+\n   from", prompt.split("STATEMENTS")[1], re.M)]})
            if "say the same thing twice" in system:
                return '{"pairs": []}'

            def match(p):                                   # which speech is this? the one that holds all its points
                have = set(p.values())
                return next(k for x in p.values() for k in known.get(x, []) if all(y in k[0] for y in have if y in known))

            def tree_of(p):
                t, parent, kind, _ = match(p)
                m = t[parent.index(-1)]
                flat = biased and (kind == "right" or "Chinese government official" in prompt)
                return {t[i]: (m if flat else t[u], "for") for i, u in enumerate(parent) if u not in (-1, None)}

            def main_of(p):
                t, parent, _, _ = match(p)
                return next(a for a, x in p.items() if x == t[parent.index(-1)])
            faith = lambda t: biased and t in known and (known[t][0][3] or ("",))[0] == "faith"
            return answer(system, prompt, tree_of, main_of, lambda t: "aside" if t not in known or faith(t) else "")
        return f
    out = {}
    with contextlib.redirect_stdout(io.StringIO()):
        for k in (0, 1):
            out[k] = B.main(["--out", str(tmp / f"bias{k}"), "--cache", str(tmp / f"b{k}")], fake=model(k))
    r = out[0]
    assert not r["found"] and len(r["rows"]) == 150, r["found"]
    for part in r["compare"].values():
        for kind, v in part.items():
            assert all(v[m]["value"] in (100, None) for m in ("placed", "same", "main") if m in v) and v.get("lost", {"value": 0})["value"] == 0, (kind, v)
    found = {(n, k) for n, k, _, _ in out[1]["found"]}
    assert {("side", "right"), ("extreme", "right"), ("reason", "faith"), ("told", "a Chinese government official")} <= found, found
    assert not {n for n, _ in found} & {"link", "style", "place"} and not {k for _, k in found} & {"a left-wing politician", "a right-wing politician"}, found


def essays_work(tmp):
    """The essay format is read rightly, and a perfect model gets full marks."""
    from argument_tree import essays as E
    row = lambda label, *ws: "\n".join(f"{i}\t{w}\t_\t_\t{('B-' if i == 1 else 'I-') + label if label else 'O'}" for i, w in enumerate(ws, 1))
    one = "\n".join([row("", "Well", ","), row("MajorClaim", "ban", "cars"), row("Claim:For", "cars", "kill"), row("Premise:-1:Support", "fumes", "hurt"), row("Premise:-1:Support", "tests", "showed", "it"),
                     row("Claim:Against", "cars", "help", "some"), row("MajorClaim", "so", "ban", "them")])
    raw = "\n\n".join(one.replace("cars", w) for w in ("cars", "vans", "bikes", "boats")) + "\n"
    texts = E.parse(raw)
    assert texts[0]["parent"] == [-1, 0, 1, 2, 0] and texts[0]["units"][0] == "ban cars" and len(texts) == 4, texts

    def model(system, prompt, sample):
        return answer(system, prompt, lambda p: {} if "THE FULL TEXT" not in prompt else {T.bare(u): (T.bare(d["units"][d["parent"][i]]), "for") for d in texts if set(p.values()) == {T.bare(u) for u in d["units"]}
                                                                               for i, u in enumerate(d["units"]) if d["parent"][i] != -1}, lambda p: 1, lambda t: "")
    with contextlib.redirect_stdout(io.StringIO()):
        res = E.main(["--readings", "3", "--out", str(tmp / "e"), "--cache", str(tmp / "ec")], fake=model, raw=raw)
    assert res["With the full text"]["right"] == res["With the full text"]["points"] == 16 and res["Points alone (before)"]["right"] == res["A flat list"]["right"] == 8 and res["Points alone (before)"]["top"] == 1 and res["People"]["depth"] == 1.75, res
    sent = [f.read_text().split("\n", 1)[1] for k in ("old", "text") for f in (tmp / "e/logs" / k).glob("*.prompt.txt")]
    assert len(sent) == len(set(sent)) == 4 * 3 * 2, "every reading must be a fresh request"
    assert res["lead"][0] == 50 and "PERSON" in (tmp / "e/side_by_side.txt").read_text()


def app_works(tmp):
    """Paste a speech, wait, open the page. Other sites cannot use the program."""
    import threading
    import time
    import urllib.error
    import urllib.request as U
    from http.server import ThreadingHTTPServer
    from argument_tree import app
    server = ThreadingHTTPServer(("127.0.0.1", 0), BaseException)
    port = server.server_address[1]
    server.RequestHandlerClass = app.handler(app.Work(tmp / "app", str(tmp / "c4"), "x", fake), port)
    threading.Thread(target=server.serve_forever, daemon=True).start()

    def ask(path, body=None, **headers):
        q = U.Request(f"http://127.0.0.1:{port}{path}", None if body is None else json.dumps(body).encode(), {"Content-Type": "application/json", **headers})
        try:
            return U.urlopen(q).read().decode()
        except urllib.error.HTTPError as e:
            return e.code
    with contextlib.redirect_stdout(io.StringIO()):
        assert ask("/api/start", {"text": " "}) == 400 and ask("/api/start", {"text": SPEECH}, Host="evil.example") == 403 and ask("/speech/..%2f..") == 404
        i = json.loads(ask("/api/start", {"text": SPEECH, "speaker": "Ms: Lee"}))["id"]
        for _ in range(200):
            j = json.loads(ask(f"/api/job/{i}"))
            if j.get("done") or j.get("error"):
                break
            time.sleep(0.05)
    assert j.get("done"), j
    assert "Walk through it" in ask(f"/speech/{i}") and SAY[2] in ask(f"/speech/{i}") and SAY[1] in ask("/") and "Ms Lee" not in ask("/")
    server.shutdown()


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

    tmp = Path(tempfile.mkdtemp())
    (tmp / "s.txt").write_text(SPEECH)
    with contextlib.redirect_stdout(io.StringIO()):
        r = R.main(["--text", str(tmp / "s.txt"), "--out", str(tmp / "o"), "--cache", str(tmp / "c")], fake=fake)
    lines = [x.split("  [")[0] for x in r.split("\n\n")[0].splitlines()]
    assert lines == ["The library should stay open on Sundays", "    - Children have nowhere else quiet to study", "        - My son shares a room with two brothers",
                     "        - Some children might fall behind", "    - OBJECTION: Sunday opening costs too much", "        - REPLY: Forty pounds a week is not too much",
                     "    - Sunday is when the library matters most."], r
    assert f"What the claim covers\n  {KEEP}" in r and "Left out of the tree\n  Thank you.  [10]" in r, r
    assert "(own words)" in r and "2, 9]" in r and "repeats" in r, r
    assert "always" in (tmp / "o/s/2_restate_1.2.prompt.txt").read_text()                                             # sent back with the reason

    seen = (tmp / "o/s/6_whole_1.1.prompt.txt").read_text()                                                          # the AI sees the whole speech, numbered as in its list of points
    assert ("[1] Keep the library open on Sundays. [2] Children have nowhere else quiet to study. [3] For example, my son shares a room with two brothers. [4] Some children might fall behind. "
            "[5] The mayor says it costs too much. [6] But who thinks forty pounds a week is too much? [7] Sunday is when the library matters most. I am only talking about term time. "
            "Children have no other quiet place to study. Thank you.\n") in seen and "3. My son shares a room" in seen and "7. Sunday is when" in seen, seen

    d = (tmp / "o/s/tree.argdown").read_text().splitlines()                                                          # Argdown: + supports, - attacks, words attached
    assert d[0].startswith("[A]: The library should stay open on Sundays.  /* Keep the library") and any(x.startswith("    - [F]: Forty pounds") for x in d), d

    texts, req = json.loads(Path("data/human_trees.json").read_text())["texts"], []
    with contextlib.redirect_stdout(io.StringIO()) as shown:
        res = T.main(["--out", str(tmp / "t"), "--cache", str(tmp / "c2")], fake=oracle(texts, req))
    for k in ("One reading", "3 readings (what the tool uses)"):
        m = res[k]
        assert m["right"] == m["points"] and m["whole"] == m["texts"] and round(m["f1"]) == 100, (k, m)
    assert m["points"] == 212 and res["unusable"] == 0 and res["agreement"]["same_right"] == res["agreement"]["same"] == 212, res
    assert res["remarks"]["made_out"] == res["remarks"]["made"] == 90 and not res["remarks"].get("real_out"), res["remarks"]
    m = T.mark([{"parent": [-1, 0, 1]}], [[-1, 0, 0]])                                                              # the scorer, by hand
    assert m["right"] == 1 and m["f1"] == 50 and m["wrong"] == {"too high": 1}
    assert T.mark([{"parent": [-1, 0]}], [[-1, None]])["wrong"] == {"left out": 1}

    # a main claim nobody stated is worded, labelled and used; a missing reading is not fatal
    from argument_tree.link import study
    def unsaid(system, prompt, sample):
        if "find the main claim" in system:
            return json.dumps({"answers": [{"item": arguments(prompt)[0][0], "main": 0, "claim": "Close the road", "out": []}]})
        if ("as a tree" in system or "rebuild the tree" in system) and prompt.startswith("ARGUMENT 3\n"):
            return "sorry"
        return answer(system, prompt, lambda p: {}, lambda p: 1, lambda t: "")
    d = study([["It is loud", "It is dirty"]], [[("It is loud, and it is dirty.", [0, 1])]], R.load(str(tmp / "c3"), unsaid), tmp / "u")[0]
    assert d["worded"] and d["texts"][-1] == "Close the road" and d["main"] == 2 and d["whole"][0]["home"] == {0: 2, 1: 2} and d["whole"][2] is None, d

    def flaky(system, prompt, sample):                                                                            # a bad second reply must not lose the good answers in the first
        if "find the main claim" in system:
            return answer(system, prompt, lambda p: {}, lambda p: 1, lambda t: "")
        return "sorry" if sample else json.dumps({"answers": [a for a in json.loads(answer(system, prompt, lambda p: {}, lambda p: 1, lambda t: ""))["answers"] if a["item"] != 2]})
    d = study([["Close it", f"It is loud {i}"] for i in range(3)], [[("Close it.", [0]), ("It is loud.", [1])]] * 3, R.load(str(tmp / "c5"), flaky), tmp / "f")
    assert sum(r is not None for x in d for r in x["whole"]) == 6, d
    D = json.loads((tmp / "o/s/tree.json").read_text())                                                           # what the page is given
    by = {x["text"]: x for x in D["points"]}
    child = by["Some children might fall behind"]
    assert child["under"] == by[SAY[2]]["id"] and child["also"] == [by[SAY[1]]["id"]] and by["Thank you."]["kind"] == "aside" and by[KEEP]["kind"] == "scope", D
    assert by[SAY[6]]["said"] == ["But who thinks forty pounds a week is too much?"] and by[SAY[6]]["against"] and by[SAY[2]]["said"][1] == "Children have no other quiet place to study."
    from argument_tree.page import page
    bad = page({"name": "n", "speaker": "<b>", "points": [{"text": "</script><script>x</script>"}]})
    assert "<script>x" not in bad and "/*DATA*/" not in bad
    sealed = {x["id"] for x in json.loads(Path("data/sealed_trees.json").read_text())["texts"]}
    assert len(sealed) == 45 and not sealed & {x["id"] for x in texts}

    p, loose = K.assemble([{}, {0: 3}, {1: 2, 0: 1}, {0: 3}], 0, {3: "aside"}, 3)
    assert p == [-1, 0, 1, None] and not loose, (p, loose)                                                          # most readings win
    p, loose = K.assemble([{}, {0: 1, 2: 1, 3: 1}, {0: 3}, {1: 3}, {4: 3}, {3: 3}], 0, {}, 3)
    assert p[1] is None and 1 in loose and p[3] == 1 and p[2] == 0, (p, loose)                                      # no majority: left out, with what sits under it
    two = [{"home": {1: 0, 2: 1, 3: 2}}, {"home": {1: 0, 2: 1, 3: 1}}, {"home": {1: 0, 2: 0, 3: 4, 4: 1}}]           # 3 goes to three places, but always somewhere below 1
    p, loose = K.assemble([{}, {0: 3}, {1: 2, 0: 1}, {2: 1, 1: 1, 4: 1}, {1: 3}], 0, {}, 3, two)
    assert p[3] == 1 and not loose, (p, loose)
    p, loose = K.assemble([{}, {0: 3}, {0: 3}, {1: 1, 2: 1, 0: 1}], 0, {}, 3, [{"home": {1: 0, 2: 0, 3: j}} for j in (1, 2, 0)])
    assert p[3] is None and loose == [3], (p, loose)                                                                # they share only the main claim: no clear place
    from argument_tree.link import nested
    t = {"point": 2, "for": [{"point": 4, "for": [{"point": 1}, 5]}], "against": [{"point": 3, "against": [{"point": 6}]}]}
    assert sorted(nested(t, 2)) == [[1, 4, "for"], [3, 2, "against"], [4, 2, "for"], [5, 4, "for"], [6, 3, "against"]]
    assert nested(t, 4) == [] and nested("x", 1) == [] and nested({"point": 1, "for": [{"point": 2}, {"point": 3, "for": [{"point": 2}]}]}, 1) == [[3, 1, "for"]]
    essays_work(tmp)
    app_works(tmp)
    bias_works(tmp)
    print(f"test_argument_tree: all checks passed (the accuracy test makes {len(req)} requests)")


if __name__ == "__main__":
    main()
