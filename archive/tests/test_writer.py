"""Stage 4 of Sam's pipeline (the writer), and the whole pipeline end to end (--mode full) on the
made-up reply thread from test_structuring. The writer's first reply breaks the rules; the retry fixes it.
Run:  python3 -m tests.test_writer"""
import json
import sys
import tempfile
from pathlib import Path

from critical_question_generator import run
from tests import test_targets as s2

GOOD = {   # change 28: the speaker's argued assertions (1.1, 1.3) are targets too, so the ids moved
    "T1": ("The ban rests on the claim that the centre's air is dangerous.",
           "What shows that pollution in the centre is dangerous?"),
    "T5": ("The ban needs cars to be the main source of the centre's pollution.",
           "What shows that cars cause most of the pollution in the centre?"),
    "T6": ("The answer to the shops worry rests on the ban not costing the shops more than it gains.",
           "Would the ban cost the centre's shops more than it gains?"),
    "T9": ("How dangerous twice the safe limit is depends on which limit is meant.",
           "Is \"the safe limit\" the legal limit set by national law, or the level health researchers say causes no harm?"),
}


def questions_reply(retry):
    qs = [{"target": t, "framing": f, "question": q} for t, (f, q) in GOOD.items()]
    if not retry:
        qs[0]["question"] = "what about quantum flux capacitors in Brussels"   # mid-sentence, no "?", new words
        qs.pop()                                                               # T9 missing
    return json.dumps({"questions": qs})


def fake(system, prompt, sample):
    if "[agent:questions]" in system:
        assert "[T5] NEEDED BUT NOT ARGUED (fact)" in prompt and "[T9] UNCLEAR TERM" in prompt, prompt[-1500:]
        assert "[T1] STATED CLAIM (fact)" in prompt, prompt[-1500:]
        assert 'main argument is: "Cars should be banned from the centre"' in prompt
        return questions_reply("previous answer had these problems" in prompt)
    if "[agent:baseline]" in system:
        raise AssertionError("the baseline should not be needed")
    return s2.fake(system, prompt, sample)


def main():
    tmp = Path(tempfile.mkdtemp())
    data = tmp / "data.json"
    data.write_text(json.dumps({"TEST_1": s2.s1.ITEM}))
    sys.argv = ["run.py", "--data", str(data), "--mode", "full", "--run", str(tmp / "run"),
                "--cache", str(tmp / "cache"), "--provider", "x", "--model", "x"]
    run.main(fake=fake)

    pdir = tmp / "run" / "TEST_1"
    out = json.loads((pdir / "4_questions.json").read_text())
    assert out["meta"]["attempts"] == 2 and out["meta"]["notes"] == [], out["meta"]
    assert [q["target"] for q in out["questions"]] == ["T1", "T5", "T6"], out["questions"]
    assert [q["target"] for q in out["clarifications"]] == ["T9"], out["clarifications"]
    assert out["questions"][0]["framed"].startswith("The ban rests on") and out["questions"][0]["question"].endswith("?")

    sub = json.loads((tmp / "run" / "submission.json").read_text())["TEST_1"]
    assert [c["cq"] for c in sub["cqs"]] == [GOOD["T1"][1], GOOD["T5"][1], GOOD["T6"][1]], sub["cqs"]
    framed = json.loads((tmp / "run" / "framed.json").read_text())["TEST_1"]
    assert framed["cqs"][0]["framing"] == GOOD["T1"][0]
    text = (pdir / "4_questions.txt").read_text()
    assert "BENCHMARK QUESTIONS for MAYOR" in text and "CLARIFICATIONS (app)" in text, text
    print(text)
    print("\nwriter tests passed")


if __name__ == "__main__":
    main()
