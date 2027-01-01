"""Stage 2 of Sam's pipeline (the list of targets), on the made-up reply thread from test_structuring.
The terms agent's first reply breaks the rules; the retry fixes it.
Run:  python3 -m tests.test_targets"""
import json
import sys
import tempfile
from pathlib import Path

from critical_question_generator import run
from critical_question_generator.agents import load_agents
from critical_question_generator.structuring import run_structuring
from critical_question_generator.targets import check_terms, compile_targets, index_tree, keep_conclusions, run_targets
from tests import test_structuring as s1


def terms_reply(retry):
    good = {"point": 3, "term": "the safe limit", "at": "1.1.1",
            "readings": ["the legal limit set by national law", "the level health researchers say causes no harm"],
            "why_it_matters": "twice a cautious legal limit may still be harmless"}
    if retry:
        return json.dumps({"terms": [good]})
    return json.dumps({"terms": [
        {**good, "term": "the legal limit"},                                   # not in point 3
        {"point": 7, "term": "kill", "at": "1.3", "readings": ["close", "lose some trade"],
         "why_it_matters": "x"},                                               # RESIDENT's point, not MAYOR's
        {**good, "readings": ["one reading"]},                                 # only one reading
        {**good, "at": "9.9"}]})                                               # no such ID


def fake(system, prompt, sample):
    if "[agent:terms]" in system:
        assert "MAYOR's own numbered points" in prompt and '3. "a city study' in prompt, prompt[-1500:]
        assert '7. "Banning cars' not in prompt                                # only the speaker's points
        return terms_reply("previous answer had these problems" in prompt)
    return s1.fake(system, prompt, sample)


def main():
    tmp = Path(tempfile.mkdtemp())
    agents = load_agents({"default": {"provider": "x", "model": "x"}}, str(tmp / "cache"), fake=fake)
    pdir = tmp / "TEST_1"
    run_structuring(s1.ITEM, pdir, agents)

    trees = json.loads((pdir / "s1_trees.json").read_text())
    points = json.loads((pdir / "s1_points.json").read_text())["points"]
    first = check_terms(json.loads(terms_reply(False)), points, "MAYOR", index_tree(trees["trees"]))
    for expected in ("is not in point 3", "not one of MAYOR's", "exactly two different readings", "not an ID"):
        assert any(expected in x for x in first), (expected, first)

    conc = {"terms": [], "conclusions": [{"at": "1", "readings": ["a", "b"], "why_it_matters": "x"}]}
    assert any("is stated by MAYOR" in x for x in check_terms(conc, points, "MAYOR", index_tree(trees["trees"])))

    # an unstated claim: unclear only if two readings are given, otherwise listed but plain
    unstated = [{"id": "1", "main": True, "speaker": "MAYOR",
                 "claim": {"id": "1", "text": "Something should change", "from": [], "quote": None, "inferred": True},
                 "requirements": [{"id": "1.1", "text": "x", "kind": "fact", "answered_by": [], "quote": None,
                                   "objections": [], "requirements": []}]}]
    ix = index_tree(unstated)
    kept, _ = keep_conclusions({"conclusions": [{"at": "1", "readings": ["ban cars", "charge drivers"],
                                                 "why_it_matters": "different policies"}]}, points, "MAYOR", ix)
    got = compile_targets({"trees": unstated, "set_aside": []}, points, [], "MAYOR", kept)
    assert got[0]["type"] == "unclear conclusion" and got[0]["readings"][1] == "charge drivers", got[0]
    assert compile_targets({"trees": unstated, "set_aside": []}, points, [], "MAYOR")[0]["type"] == "unstated conclusion"

    out = run_targets(s1.ITEM, pdir, agents)
    m = out["meta"]
    assert m["attempts"] == {"terms": 2} and m["problems_after_retry"] == [], m
    got = [(t["type"], t["at"], t.get("kind")) for t in out["targets"]]
    assert got == [("stated claim", "1.1", "fact"), ("stated claim", "1.1.1", "fact"),   # change 28
                   ("dangling end", "1.1.1.1", "fact"), ("dangling end", "1.1.2", "fact"),
                   ("dangling end", "1.2", "fact"), ("stated claim", "1.3", "prediction"),
                   ("dangling end", "1.3.1", "fact"),
                   ("dangling end", "1.4", "value"), ("unclear term", "1.1.1", None),
                   ("set aside", "point 6", None)], got
    assert [t["id"] for t in out["targets"]][:2] == ["T1", "T2"]
    assert all(t["main"] and t["tree"] == "1" for t in out["targets"] if t["type"] != "set aside")
    assert out["targets"][-1]["tree"] is None and out["targets"][-1]["main"] is False

    by_at = {t["at"]: t for t in out["targets"] if t["type"] != "unclear term"}
    deep = by_at["1.1.1.1"]["context"]                                         # readable on its own
    assert [n["id"] for n in deep["needed_for"]] == ["1.1.1", "1.1", "1"], deep
    assert deep["needed_for"][0]["said"].startswith("a city study") and deep["alongside"] == [], deep
    cars = by_at["1.2"]["context"]
    assert [a["id"] for a in cars["alongside"]] == ["1.1", "1.3", "1.4"], cars
    assert [a["argued"] for a in cars["alongside"]] == [True, True, False], cars
    buying = by_at["1.3.1"]["context"]
    assert buying["needed_for"][0]["said"].startswith("footfall rises"), buying
    assert by_at["point 6"]["context"]["set_aside_because"].startswith("Background")
    term = [t for t in out["targets"] if t["type"] == "unclear term"][0]
    assert term["quote"].startswith("a city study") and len(term["readings"]) == 2

    text = (pdir / "s2_targets.txt").read_text()
    assert "TARGETS in MAYOR's argument (10)" in text and "reading 2:" in text and "needed for 1:" in text, text
    assert "alongside 1.4 [dangling]" in text, text
    print(text)

    data = tmp / "data.json"
    data.write_text(json.dumps({"TEST_1": s1.ITEM}))
    sys.argv = ["run.py", "--data", str(data), "--mode", "targets", "--run", str(tmp / "run"),
                "--cache", str(tmp / "cache2"), "--provider", "x", "--model", "x"]
    run.main(fake=fake)
    assert (tmp / "run" / "TEST_1" / "s2_targets.json").exists()
    print("\ntargets tests passed")


if __name__ == "__main__":
    main()
