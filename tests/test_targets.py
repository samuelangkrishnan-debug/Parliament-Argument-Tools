"""Stage 2 of Sam's pipeline (the list of targeted sections), on the made-up reply thread from
test_structuring. The terms agent's first reply breaks the rules; the retry fixes it.
Run:  python3 -m tests.test_targets"""
import json
import sys
import tempfile
from pathlib import Path

import run
from cqpipe.agents import load_agents
from cqpipe.structuring import run_structuring
from cqpipe.targets import check_terms, index_tree, run_targets
from tests import test_structuring as s1


def terms_reply(retry):
    good = {"point": 3, "term": "the safe limit", "at": "1.1a.1a",
            "readings": ["the legal limit set by national law", "the level health researchers say causes no harm"],
            "why_it_matters": "twice a cautious legal limit may still be harmless"}
    if retry:
        return json.dumps({"terms": [good]})
    return json.dumps({"terms": [
        {**good, "term": "the legal limit"},                                   # not in point 3
        {"point": 7, "term": "kill", "at": "2", "readings": ["close", "lose some trade"],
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

    out = run_targets(s1.ITEM, pdir, agents)
    assert out["meta"]["attempts"] == 2 and out["meta"]["problems_after_retry"] == [], out["meta"]
    got = [(t["type"], t["at"]) for t in out["targets"]]
    assert got == [("unsupported", "1.1a.1a"), ("missing warrant", "1.1a.1b"), ("missing warrant", "1.1b"),
                   ("missing premise", "1.1c"), ("unsupported", "3"), ("missing warrant", "3 relevance"),
                   ("unclear term", "1.1a.1a"), ("set aside", "point 6")], got
    assert [t["id"] for t in out["targets"]][:2] == ["T1", "T2"]
    assert all("RESIDENT" not in json.dumps(t.get("context", {})) or t["at"].startswith("3") for t in out["targets"])

    by_at = {t["at"]: t for t in out["targets"] if t["type"] != "unclear term"}
    c = by_at["1.1c"]["context"]                                               # a missing premise, readable alone
    assert c["step"].startswith("Pollution in the centre") and [w["id"] for w in c["together_with"]] == ["1.1a", "1.1b"]
    assert [s["id"] for s in c["supports"]] == ["1"], c
    deep = by_at["1.1a.1a"]["context"]
    assert [s["id"] for s in deep["supports"]] == ["1.1a", "1"], deep
    rel = by_at["3 relevance"]["context"]                                      # the speaker's counter
    assert rel["counter"]["id"] == "3" and rel["attacks"]["id"] == "2" and "kill the shops" in rel["attacks"]["text"], rel
    assert by_at["point 6"]["context"]["set_aside_because"].startswith("Background")
    term = [t for t in out["targets"] if t["type"] == "unclear term"][0]
    assert term["quote"].startswith("a city study") and len(term["readings"]) == 2

    text = (pdir / "s2_targets.txt").read_text()
    assert "TARGETS in MAYOR's argument (8)" in text and "reading 2:" in text and "supports 1:" in text, text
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
