"""Robustness: quote matching quirks, question rules, structure checks, JSON parsing,
analyst vote merging, and a model that returns garbage.  Run:  python -m tests.test_robustness"""
import json, shutil, sys, tempfile
from pathlib import Path

from critical_question_generator import run
from critical_question_generator.checks import check_question, quote_in_passage, validate_structure
from critical_question_generator.llm import parse_json
from critical_question_generator.stages import first_speaker, merge_votes

ROOT = Path(__file__).parent.parent
DATA = json.loads((ROOT / "data" / "validation.json").read_text())
mt = DATA["MT_45"]["intervention"]

# quote matching
p = 'CLINTON: "we \'re working with NATO , the longest military alliance in the history of the world"'
assert quote_in_passage("We're working with NATO, the longest military alliance", p)              # tokenisation
assert quote_in_passage("working with NATO the longest military alliance in history of the world", p)  # dropped word
assert not quote_in_passage("we are leaving NATO immediately", p)                                  # invented
assert quote_in_passage("Claire's absolutely right", mt)                                          # curly apostrophe
print("quote matching ok")

# question rules
assert check_question("What shows that form of capitalism wasn't generating sufficient surpluses?", mt) == []
assert check_question("What did the Federal Reserve do about interest rates in the 1970s?", mt)  # new concepts
assert check_question("Why? And how?", mt)                                                      # two asks
assert check_question("is that the only reason?", mt)                                            # not standalone
print("question rules ok")

# structure checks
_, probs = validate_structure({"nodes": [
    {"id": "n1", "text": "a", "quote": "It didn’t flow into those industrial activities"},
    {"id": "n2", "text": "b", "quote": "that wasn’t making enough money"},
    {"id": "n3", "text": "c", "quote": "where did the money flow"}],
    "steps": [{"id": "s1", "claim": "n1", "reasons": ["n2"]}, {"id": "s2", "claim": "n2", "reasons": ["n1"]}]}, mt)
assert any("cycle" in x for x in probs) and any("n3 does not connect" in x for x in probs), probs
print("structure checks ok")

# JSON parsing, speaker parsing
assert parse_json('Sure!\n```json\n{"a": 1}\n```') == {"a": 1}
r = next(v for v in DATA.values() if v["dataset"] == "us2016reddit")
assert first_speaker(r["intervention"]) == r["intervention"].split(":")[0].strip()
print("parsing ok")

# analyst votes: majority status, confidence, unflagged definitions count as assumable
v = lambda s: {"kind": "soundness", "step": "s1", "node": "n2", "status": s, "why": ""}
d = {"kind": "definition", "step": "s1", "node": "n2", "term": "Sufficient surpluses", "status": "contested", "why": ""}
m = {(x["kind"]): x for x in merge_votes([[v("contested"), d], [v("contested"), dict(d, term="sufficient surpluses")], [v("assumable")]])}
assert m["soundness"]["status"] == "contested" and m["soundness"]["confidence"] == 0.667
assert m["definition"]["status"] == "contested" and m["definition"]["votes"] == ["contested", "contested", "assumable"]
print("vote merging ok")

# an UNSTATED conclusion: stage 1 checks what it's based on; stage 2 accepts n1 with no quote
from critical_question_generator.agents import load_agents
from critical_question_generator.stages import read, stage1_conclusion, stage2_structure
def inferred_fake(system, prompt, sample):
    if "[agent:conclusion]" in system:
        return json.dumps({"speaker": "MT", "addressing": None, "is_questioner": False, "argumentative": True,
                           "conclusion": {"text": "the failure of that form of capitalism explains why money left industry",
                                          "inferred": True, "quote": None,
                                          "based_on": ["that form of capitalism wasn’t generating sufficient surpluses",
                                                       "a sentence the speaker never said"]}})
    return json.dumps({"nodes": [{"id": "n1", "text": "x", "quote": None},
                                 {"id": "n2", "text": "not generating surpluses",
                                  "quote": "that form of capitalism wasn’t generating sufficient surpluses"}],
                       "steps": [{"id": "s1", "claim": "n1", "reasons": ["n2"], "link": "linked"}]})
tmp = Path(tempfile.mkdtemp())
try:
    ag = load_agents({"default": {"provider": "x", "model": "x"}}, str(tmp / "c"), fake=inferred_fake)
    c1 = stage1_conclusion(DATA["MT_45"], tmp / "p", ag)
    assert c1["conclusion"]["inferred"] and c1["conclusion"]["quote"] is None
    assert c1["conclusion"]["based_on"] == ["that form of capitalism wasn’t generating sufficient surpluses"], "invented sentence must be dropped"
    st = stage2_structure(DATA["MT_45"], tmp / "p", ag)
    assert st["nodes"][0]["inferred"] and st["nodes"][0]["quote"] is None and not st["meta"]["notes"], st["meta"]
    print("inferred conclusion ok")
finally:
    shutil.rmtree(tmp)

# a model that returns garbage: every passage still gets 3 questions, from the baseline
def garbage(system, prompt, sample):
    if "[agent:baseline]" in system:
        return '{"questions": ["What shows the surpluses were insufficient?", "Where did the money flow?", "Why not industry?"]}'
    return "Sorry, I can't produce JSON today."
tmp = Path(tempfile.mkdtemp())
try:
    sys.argv = ["run.py", "--data", str(ROOT / "data/validation.json"), "--ids", "MT_45", "--run", str(tmp / "r"),
                "--cache", str(tmp / "c"), "--provider", "anthropic", "--model", "x"]
    run.main(fake=garbage)
    q = json.loads((tmp / "r/MT_45/4_questions.json").read_text())
    assert len(q["questions"]) == 3 and all(x["kind"] == "baseline" for x in q["questions"])
    assert any("pipeline failed" in n for n in q["meta"]["notes"])
    print("garbage-model fallback ok")
finally:
    shutil.rmtree(tmp)
print("\nALL ROBUSTNESS CHECKS PASSED")
