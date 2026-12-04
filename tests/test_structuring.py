"""Stage 1 of Sam's pipeline (two passes), with a scripted fake model and a made-up reply thread.
Each pass's first reply breaks the rules; the retry fixes most, and code repairs the rest.
Run:  python3 -m tests.test_structuring"""
import json
import sys
import tempfile
from pathlib import Path

import run
from cqpipe.agents import load_agents
from cqpipe.structuring import check_gaps, check_points, check_trees, keep_points, letters, run_structuring

PASSAGE = ("MAYOR: Thanks for having me. We should ban cars from the centre. Pollution there is dangerous: "
           "a city study found it is twice the safe limit. People say shops will suffer, but footfall rises "
           "when streets are quiet. I have lived in this city for twenty years now. "
           "< this message is answering to > RESIDENT: Banning cars will kill the shops in the centre.")
ITEM = {"intervention_id": "TEST_1", "intervention": PASSAGE, "dataset": "made_up", "schemes": [], "cqs": []}

GOOD_POINTS = ["We should ban cars from the centre", "Pollution there is dangerous",
               "a city study found it is twice the safe limit", "People say shops will suffer",
               "footfall rises when streets are quiet", "I have lived in this city for twenty years now",
               "Banning cars will kill the shops in the centre"]


def points_reply(retry):
    pts = list(GOOD_POINTS)
    if not retry:
        pts[1] = "Pollution is deadly"                      # not in the passage
    return json.dumps({"points": [{"quote": q} for q in pts]})


def node(label, text, frm, kind=None, branches=None):
    d = {"label": label, "text": text, "from": frm}
    if kind:
        d.update(kind=kind, branches=branches or [])
    return d


def trees_reply(retry):
    pollution = node("L2", "Pollution in the centre is dangerous", [2], "claim",
                     [{"summary": "a study measured it",
                       "premises": [node("L3", "A city study found pollution is twice the safe limit", [3], "claim"),
                                    node("L7", "A city study is a reliable measure of how dangerous the air is",
                                         [], "link")]}])
    trees = [
        {"speaker": "MAYOR", "claim": node("L1", "Cars should be banned from the centre", [1]),
         "attacks": None, "relevance": None,
         "branches": [{"summary": "it cuts dangerous pollution",
                       "premises": [pollution,
                                    node("L4", "If something in the centre is dangerous, cars causing it should be banned",
                                         [], "link")]}]},
        {"speaker": "RESIDENT", "claim": node("L5", "Banning cars will kill the shops in the centre", [7, 4]),
         "attacks": "L1", "relevance": {"text": "If the shops die, the ban costs more than it gains", "from": []},
         "branches": []},
        {"speaker": "MAYOR", "claim": node("L6", "Shops will gain trade, because footfall rises when streets are quiet", [5]),
         "attacks": "L5", "relevance": {"text": "If shops gain trade, the cost to shops disappears", "from": []},
         "branches": []},
    ]
    if retry:                                                # point 6 is fluff: set aside, with a reason
        return json.dumps({"trees": trees, "set_aside": [
            {"n": 6, "why": "Background about the speaker, not offered as a reason for anything"}]})
    trees[0]["branches"][0]["premises"][0]["kind"] = "evidence"   # no longer a kind
    trees[0]["branches"][0]["premises"][0]["branches"][0]["premises"].pop()   # branch with no link
    trees[0]["branches"].append({"summary": "empty", "premises": []})
    trees[0]["claim"]["from"] = [1, 7, 99]                  # reply-message point in MAYOR's tree + a bad number
    trees[1]["claim"]["from"] = [7]                         # leaves point 4 unused
    trees[1]["relevance"] = None                            # counter with no relevance
    trees[2]["attacks"] = "L99"                             # attacks nothing
    trees[2]["claim"]["label"] = "L1"                       # duplicate label
    return json.dumps({"trees": trees, "set_aside": [{"n": 6, "why": ""}]})   # set aside without a reason


def gaps_reply(retry):
    """Pass 3. First try: misses branch 1.1a.1, invents a branch, and leaves a twist half-done."""
    steps = [{"branch": "1.1", "gist": "Pollution in the centre is dangerous, so cars should be banned.",
              "either_way": False,
              "twist": {"opposite": "Cars should not be banned from the centre.",
                        "opposite_warrant": "Most of the pollution comes from buses, so a car ban would not help.",
                        "warrant": "Cars cause most of the centre's pollution, so banning them would make the air safe."},
              "complete": False,
              "missing": ["A ban would not just move the pollution to the streets around the centre."]},
             {"branch": "1.1a.1", "gist": "A study measured twice the safe limit, so pollution is dangerous.",
              "either_way": False, "twist": None, "complete": True, "missing": []}]
    if retry:
        return json.dumps({"steps": steps})
    steps.pop()
    steps.append({"branch": "9.9", "gist": "x", "either_way": False, "twist": None, "complete": True, "missing": []})
    steps[0]["twist"] = {"opposite": "Cars should not be banned from the centre."}
    return json.dumps({"steps": steps})


def fake(system, prompt, sample):
    retry = "previous answer had these problems" in prompt
    if "[agent:points]" in system:
        return points_reply(retry)
    if "[agent:gaps]" in system:
        assert "1.1b" in prompt and "[link]" in prompt and "1.1a.1" in prompt, prompt[-1500:]
        return gaps_reply(retry)
    assert "[agent:trees]" in system and "1. [MAYOR]" in prompt and "7. [RESIDENT]" in prompt, prompt[-800:]
    return trees_reply(retry)


def main():
    tmp = Path(tempfile.mkdtemp())
    agents = load_agents({"default": {"provider": "x", "model": "x"}}, str(tmp / "cache"), fake=fake)

    assert any("not found in the passage" in p for p in check_points(json.loads(points_reply(False)), PASSAGE))
    points, _ = keep_points(json.loads(points_reply(True)), PASSAGE)
    assert [p["message"] for p in points] == ["speaker"] * 6 + ["replied_to"], points
    first = check_trees(json.loads(trees_reply(False)), points, "MAYOR")
    for expected in ("kind is 'evidence'", "has no premises", "message being replied to",
                     "not a point number", "no relevance", "not a label of any point", "used more than once",
                     "not used in any tree", "set aside without a reason", "0 link premises"):
        assert any(expected in x for x in first), (expected, first)

    out = run_structuring(ITEM, tmp / "TEST_1", agents)
    m = out["meta"]
    assert m["attempts"] == {"points": 2, "trees": 2, "gaps": 2}, m
    assert m["problems_after_retry"] == [], m
    assert [s["n"] for s in out["set_aside"]] == [6] and "twenty years" in out["set_aside"][0]["quote"], out["set_aside"]
    t1, t2, t3 = out["trees"]
    assert t1["claim"]["quote"] == GOOD_POINTS[0] and t1["claim"]["inferred"] is False
    link = t1["branches"][0]["premises"][1]
    assert link["id"] == "1.1b" and link["kind"] == "link" and link["inferred"] is True and link["quote"] is None
    # pass 3: the twist replaced the inferred link, the old wording is kept, the missing premise comes after
    assert link["text"].startswith("Cars cause most") and link["draft"].startswith("If something"), link
    assert link["missing"] == "warrant" and link["twist"]["opposite"].startswith("Cars should not"), link
    added = t1["branches"][0]["premises"][2]
    assert added["id"] == "1.1c" and added["missing"] == "premise" and added["from"] == [], added
    study = t1["branches"][0]["premises"][0]["branches"][0]["premises"][0]
    assert study["unsupported"] is True and "missing" not in study, study
    gaps = {g["id"]: g["type"] for g in out["gaps"]}
    assert gaps == {"1.1a.1a": "unsupported", "1.1a.1b": "missing warrant", "1.1b": "missing warrant",
                    "1.1c": "missing premise", "2": "unsupported", "2 relevance": "missing warrant",
                    "3": "unsupported", "3 relevance": "missing warrant"}, gaps
    assert "1" not in gaps and "1.1a" not in gaps          # said, with reasons under them
    assert [s["branch"] for s in out["steps"]] == ["1.1", "1.1a.1"], out["steps"]
    first3 = check_gaps(json.loads(gaps_reply(False)), out["trees"])
    for expected in ("not a branch ID", "no entry", '"twist" needs'):
        assert any(expected in x for x in first3), (expected, first3)
    assert t1["branches"][0]["premises"][0]["branches"][0]["premises"][0]["id"] == "1.1a.1a"
    assert t2["attacks"] == "1" and t3["attacks"] == "2", (t2["attacks"], t3["attacks"])
    assert t3["relevance"]["inferred"] is True
    assert letters(1) == "a" and letters(27) == "aa"
    assert m["unlisted_sentences"] == [], m["unlisted_sentences"]

    text = (tmp / "TEST_1" / "s1_trees.txt").read_text()
    assert "→ attacks 1" in text and "[link]" in text and "7. [RESIDENT]" in text and "SET ASIDE" in text, text
    assert "GAPS" in text and "[missing premise]" in text and "[unsupported]" in text and "twist: opposite" in text, text
    print(text)
    print("notes:", m["fixed_by_code"])

    data = tmp / "data.json"
    data.write_text(json.dumps({"TEST_1": ITEM}))
    sys.argv = ["run.py", "--data", str(data), "--mode", "structure", "--run", str(tmp / "run"),
                "--cache", str(tmp / "cache2"), "--provider", "x", "--model", "x"]
    run.main(fake=fake)
    assert (tmp / "run" / "TEST_1" / "s1_trees.json").exists()
    print("\nstructuring tests passed")


if __name__ == "__main__":
    main()
