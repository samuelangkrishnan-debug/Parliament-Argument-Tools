"""Stage 1 of Sam's pipeline (points, then the "what must be true?" regression), with a scripted fake
model and a made-up reply thread.
Each pass's first reply breaks the rules; the retry fixes most, and code repairs the rest.
Run:  python3 -m tests.test_structuring"""
import json
import sys
import tempfile
from pathlib import Path

from critical_question_generator import run
from critical_question_generator.agents import load_agents
from critical_question_generator.structuring import (outline, check_points, check_regression, keep_points, letters, repair_regression,
                                run_structuring)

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


def req(text, kind, ans=(), obj=(), reqs=()):
    return {"text": text, "kind": kind, "answered_by": list(ans), "objections": list(obj), "requirements": list(reqs)}


def regression_reply(retry):
    study = req("Pollution in the centre is well above a safe level", "fact", [3], [],
                [req("The city study measured the air where people actually breathe it", "fact")])
    pollution = req("Pollution in the centre is dangerous", "fact", [2], [],
                    [study, req("Breathing air above that level harms people's health", "fact")])
    cars = req("Cars cause most of the pollution in the centre", "fact")
    shops = req("The ban would not cost the centre's shops more than it gains", "prediction", [5], [4, 7],
                [req("More people walking past means more people buying", "fact")])
    value = req("Cleaner air in the centre matters more than drivers' convenience", "value")
    claim = {"text": "Cars should be banned from the centre", "from": [1]}
    if retry:                                                # point 6 is fluff: set aside, with a reason
        return json.dumps({"trees": [{"main": True, "claim": claim, "requirements": [pollution, cars, shops, value]}],
                           "set_aside": [{"n": 6, "why": "Background about the speaker, not offered as a reason"}]})
    pollution["kind"] = "evidence"                          # not a kind
    shops["answered_by"] = [5, 7]                           # RESIDENT's point can only be an objection
    shops["objections"] = []                                # leaves point 4 unused
    cars["requirements"] = [req("Cars run on petrol", "fact")]   # a dangling end with something under it
    study["requirements"] = []                              # answered, but not asked "why?" again
    claim = {**claim, "from": [1, 99]}                      # no such point
    return json.dumps({"trees": [{"claim": claim, "requirements": [pollution, cars, shops, value]}],
                       "set_aside": [{"n": 6, "why": ""}]})  # set aside without a reason


def fake(system, prompt, sample):
    retry = "previous answer had these problems" in prompt
    if "[agent:points]" in system:
        return points_reply(retry)
    assert "[agent:regression]" in system and "1. [MAYOR]" in prompt and "7. [RESIDENT]" in prompt, prompt[-800:]
    assert "map MAYOR's argument" in prompt
    return regression_reply(retry)


def main():
    tmp = Path(tempfile.mkdtemp())
    agents = load_agents({"default": {"provider": "x", "model": "x"}}, str(tmp / "cache"), fake=fake)

    assert any("not found in the passage" in p for p in check_points(json.loads(points_reply(False)), PASSAGE))
    points, _ = keep_points(json.loads(points_reply(True)), PASSAGE)
    assert [p["message"] for p in points] == ["speaker"] * 6 + ["replied_to"], points
    first = check_regression(json.loads(regression_reply(False)), points, "MAYOR")
    for expected in ("kind is 'evidence'", "which is not MAYOR's", "is answered, so ask why",
                     "not used", "set aside without a reason", "not one of MAYOR's points", 'exactly one tree must have "main"'):
        assert any(expected in x for x in first), (expected, first)
    assert check_regression(json.loads(regression_reply(True)), points, "MAYOR") == []
    conceding = json.loads(regression_reply(True))
    conceding["conceded"] = [1]                              # the main claim taken from a conceded point
    bad = check_regression(conceding, points, "MAYOR")
    assert any("which MAYOR concedes" in x for x in bad), bad
    trees_c, notes_c = repair_regression(conceding, points, "MAYOR")
    assert trees_c[0]["claim"]["from"] == [] and trees_c[0]["conceded"][0]["n"] == 1, trees_c[0]
    assert any("dropped conceded" in n for n in notes_c), notes_c

    # V1: an unargued requirement may be split further; its parts keep their "rules_out"; only leaves dangle
    v1 = json.loads(regression_reply(True))
    broad = next(r for r in v1["trees"][0]["requirements"] if not r.get("answered_by"))
    broad["requirements"] = [
        {"text": "The new road would not just fill up again", "kind": "prediction", "answered_by": [],
         "objections": [], "requirements": [], "rules_out": "more lanes attract more cars"},
        {"text": "Building it is affordable", "kind": "fact", "answered_by": [], "objections": [], "requirements": []}]
    assert check_regression(v1, points, "MAYOR") == [], check_regression(v1, points, "MAYOR")
    trees_v1, notes_v1 = repair_regression(v1, points, "MAYOR")
    assert not any("dropped" in n for n in notes_v1), notes_v1
    from critical_question_generator.structuring import number
    number(trees_v1)
    kept = next(r for r in trees_v1[0]["requirements"] if r["text"] == broad["text"])
    assert len(kept["requirements"]) == 2 and kept["requirements"][0]["rules_out"] == "more lanes attract more cars", kept
    txt = outline(trees_v1, points)
    assert "[not argued; split below]" in txt and "rules out: more lanes attract more cars" in txt, txt
    from critical_question_generator.targets import compile_targets
    tg = compile_targets({"trees": trees_v1}, points, [], "MAYOR")
    dangling = [t["text"] for t in tg if t["type"] == "dangling end"]
    assert broad["text"] not in dangling and "Building it is affordable" in dangling, dangling
    # change 28: an assertion the speaker argues is questioned itself, besides its parts
    stated = [t for t in tg if t["type"] == "stated claim"]
    argued = [r for r in trees_v1[0]["requirements"] if r.get("answered_by") and r.get("requirements")]
    assert stated and {t["at"] for t in stated} >= {r["id"] for r in argued}, (stated, argued)
    assert all(t["quote"] for t in stated) and not any(t["type"] == "stated claim" and t["at"] == "1" for t in tg)


    out = run_structuring(ITEM, tmp / "TEST_1", agents)
    m = out["meta"]
    assert m["attempts"] == {"points": 2, "regression": 2}, m
    assert m["problems_after_retry"] == [] and m["fixed_by_code"] == [], m
    assert [s["n"] for s in out["set_aside"]] == [6] and "twenty years" in out["set_aside"][0]["quote"], out["set_aside"]
    (t,) = out["trees"]
    assert t["claim"]["quote"] == GOOD_POINTS[0] and t["claim"]["inferred"] is False and t["claim"]["id"] == "1"
    assert t["main"] is True
    ids = []

    def walk(o):
        for r in o["requirements"]:
            ids.append(r["id"])
            walk(r)
    walk(t)
    assert ids == ["1.1", "1.1.1", "1.1.1.1", "1.1.2", "1.2", "1.3", "1.3.1", "1.4"], ids
    r11 = t["requirements"][0]
    assert r11["quote"] == GOOD_POINTS[1] and r11["kind"] == "fact", r11
    shops = t["requirements"][2]
    assert [o["n"] for o in shops["objections"]] == [4, 7] and shops["objections"][1]["by"] == "RESIDENT", shops
    assert letters(1) == "a" and letters(27) == "aa"
    assert m["unlisted_sentences"] == [], m["unlisted_sentences"]

    text = (tmp / "TEST_1" / "s1_trees.txt").read_text()
    assert "[MAYOR, MAIN]" in text and "[dangling]" in text and "objection (7, RESIDENT)" in text and "[value]" in text and "SET ASIDE" in text, text
    print(text)

    data = tmp / "data.json"
    data.write_text(json.dumps({"TEST_1": ITEM}))
    sys.argv = ["run.py", "--data", str(data), "--mode", "structure", "--run", str(tmp / "run"),
                "--cache", str(tmp / "cache2"), "--provider", "x", "--model", "x"]
    run.main(fake=fake)
    assert (tmp / "run" / "TEST_1" / "s1_trees.json").exists()
    print("\nstructuring tests passed")


if __name__ == "__main__":
    main()
