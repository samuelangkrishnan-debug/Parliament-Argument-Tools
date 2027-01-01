"""The grading sets (experiments/grading): the grader places each pick on the speaker's sentences through the
tree; the Supreme Court builder cuts openings and questions; the mapper's links become sentence labels.
Run:  python3 -m tests.test_grading"""
import json, re, sys, tempfile
from pathlib import Path

from critical_question_generator import run
from tests import test_selectors as sel
from tests import test_targets as s2

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments" / "grading"))
import build_scotus, grade, map_scotus   # noqa: E402


def sentences(text: str) -> list[dict]:
    body_end = text.find(" < this message")
    out, start = [], len("MAYOR: ")
    for m in re.finditer(r"[^.!?]+[.!?]", text[start:body_end]):
        a = start + m.start() + (len(m.group()) - len(m.group().lstrip()))
        out.append({"n": len(out), "text": text[a:start + m.end()], "start": a, "end": start + m.end()})
    return out


def main():
    tmp = Path(tempfile.mkdtemp())
    item = {**s2.s1.ITEM, "intervention_id": "TEST_1"}
    (tmp / "data").mkdir()
    (tmp / "data" / "t.json").write_text(json.dumps({"TEST_1": item}))
    base = ["--data", str(tmp / "data" / "t.json"), "--run", str(tmp / "run"), "--cache", str(tmp / "cache"),
            "--provider", "x", "--model", "x"]
    sys.argv = ["run.py", "--mode", "targets", "--workers", "1"] + base
    run.main(fake=s2.fake)
    sys.argv = ["run.py", "--mode", "selectors", "--selectors", "debater"] + base
    run.main(fake=sel.fake)

    text = item["intervention"]
    S = sentences(text)
    for s in S:
        s["crucial"] = "footfall" in s["text"]          # the shops sentence decided it
        s["hit"] = s["crucial"] or "Pollution" in s["text"]
    (tmp / "grading").mkdir()
    (tmp / "grading" / "t.json").write_text(json.dumps({"TEST_1": {"source": "cmv", "sentences": S}}))
    sys.argv = ["grade.py", str(tmp / "run"), str(tmp / "grading" / "t.json"), "--data", str(tmp / "data" / "t.json")]
    grade.main()
    res = json.loads((tmp / "run" / "grade_t.json").read_text())["TEST_1"]
    at = {t["at"]: t["id"] for t in json.loads((tmp / "run" / "TEST_1" / "s2_targets.json").read_text())["targets"]}
    P = res["placed"]
    shops = next(s["n"] for s in S if s["crucial"])
    assert P[at["1.3"]]["direct"] == [shops], P[at["1.3"]]               # a stated claim: its own sentence
    assert P[at["1.3.1"]]["direct"] == [] and P[at["1.3.1"]]["located"] == [shops], P[at["1.3.1"]]   # a hidden gap: the claim above
    assert P[at["1.3.1"]]["via"] == "1.3"
    assert at["1.3"] in res["pool"]["located"]["crucial"] and at["1.3"] in res["pool"]["direct"]["crucial"]
    assert set(res["selectors"]) >= {"debater", "debater_attack", "debater_defend"}, res["selectors"].keys()
    assert grade.expected_any(10, 0) == 0 and grade.expected_any(3, 1) == 1 and abs(grade.expected_any(4, 1) - 0.75) < 1e-9

    # Supreme Court: one opening per advocate's first turn; rebuttals skipped; short procedural lines dropped
    corp = tmp / "scotus" / "supreme-2022"
    corp.mkdir(parents=True)
    U = [("j1", "J", None, "We'll hear argument this morning in Case 1, Smith versus Jones. Mr. A."),
         ("a", "A", 1, "Mr. Chief Justice, and may it please the Court:\n" + "The statute reaches this conduct. " * 12
          + "\nCongress chose broad words on purpose. " * 10),
         ("j2", "J", None, "Counsel, why should we read the statute that broadly when the title says otherwise?"),
         ("a", "A", 1, "Because the text controls."),
         ("j3", "J", None, "Thank you, counsel."),
         ("j1", "J", None, "But how do you square that with our precedent on narrow readings of penal statutes?"),
         ("j3", "J", None, "And what limits your reading, if it reaches all of this conduct and more?"),
         ("b", "A", 0, "Mr. Chief Justice, may it please the Court: too short."),
         ("j2", "J", None, "Is that really all you have to say about the history of the statute here?"),
         ("a", "A", 1, "Rebuttal: briefly, the text controls and the history agrees with us fully.")]
    with open(corp / "utterances.jsonl", "w") as f:
        for k, (sp, ty, side, tx) in enumerate(U):
            f.write(json.dumps({"id": f"u{k}", "conversation_id": "c1", "speaker": sp, "text": tx,
                                "meta": {"speaker_type": ty, "side": side, "case_id": "2022_01"}}) + "\n")
        for k, (sp, ty, side, tx) in enumerate(U):     # the same argument in 2015: before two-minute openings, skipped
            f.write(json.dumps({"id": f"v{k}", "conversation_id": "c2", "speaker": sp, "text": tx,
                                "meta": {"speaker_type": ty, "side": side, "case_id": "2015_07"}}) + "\n")
    (corp / "conversations.json").write_text(json.dumps({"c1": {"meta": {
        "case_id": "2022_01", "win_side": 0, "votes_side": {"j1": 0, "j2": 1, "j3": 0},
        "advocates": {"a": {"side": 1}, "b": {"side": 0}}}}}))
    sys.argv = ["build_scotus.py", str(tmp / "scotus"), "--out", str(tmp / "sc")]
    build_scotus.main()
    G = json.loads((tmp / "sc" / "grading_data" / "scotus_open.json").read_text())
    D = json.loads((tmp / "sc" / "data" / "scotus_open.json").read_text())
    (k, g), = G.items()
    assert k == "SCOTUS_2022_01_pet" and g["lost"] and g["side"] == "petitioner", g
    assert [q["justice"] for q in g["questions"]] == ["j2", "j1", "j3"], g["questions"]   # thanks and rebuttal left out
    assert [q["voted_against"] for q in g["questions"]] == [False, True, True], g["questions"]
    t = D[k]["intervention"]
    assert all(t[s["start"]:s["end"]] == s["text"] for s in g["sentences"]) and t.startswith("ADVOCATE: Mr. Chief")
    map_scotus.label(g, {0: [1], 1: [1, 99], 2: []})       # 99 is not a sentence: ignored
    s1_ = g["sentences"][1]
    assert s1_["hit"] and s1_["crucial"] and s1_["questioned_by"] == ["j1", "j2"], s1_
    assert not g["sentences"][0]["hit"] and g["questions"][1]["sentences"] == [1]
    # Oyez: sentences split without breaking "Mr. Chief Justice"; parties only (no amicus); no rebuttal;
    # a justice in the majority voted against the side that lost
    import build_oyez
    oz = tmp / "oyez"
    oz.mkdir()
    J = lambda i: {"name": i, "identifier": i, "roles": [{"type": "scotus_justice"}]}
    A = lambda i: {"name": i, "identifier": i, "roles": None}
    (oz / "2022.21-1.json").write_text(json.dumps({
        "name": "Smith v. Jones", "term": "2022", "first_party": "Smith, et al.", "second_party": "Jones Corp.",
        "advocates": [{"advocate": {"identifier": "a"}, "advocate_description": "for the Petitioners"},
                      {"advocate": {"identifier": "u"}, "advocate_description": "for the United States, as amicus curiae, supporting Petitioners"},
                      {"advocate": {"identifier": "b"}, "advocate_description": "for the Respondent"}],
        "decisions": [{"winning_party": "Jones Corp.", "votes": [{"member": {"identifier": "j1"}, "vote": "majority"},
                                                                  {"member": {"identifier": "j2"}, "vote": "minority"}]}]}))
    opening = ("Mr. Chief Justice, and may it please the Court: The statute reaches this conduct. "
               + "Congress chose broad words on purpose, as the U.S. Code shows. " * 12)
    turn = lambda sp, txt: {"speaker": sp, "text_blocks": [{"text": txt}]}
    (oz / "2022.21-1-t01.json").write_text(json.dumps({"transcript": {"sections": [
        {"turns": [turn(J("j1"), "We will hear argument this morning in Case 21-1. Mr. A."), turn(A("a"), opening),
                   turn(J("j1"), "Counsel, why should we read the statute that broadly when the title says otherwise?"),
                   turn(A("a"), "Because the text controls."),
                   turn(J("j2"), "And what limits your reading, if it reaches all of this conduct and more?"),
                   turn(J("j1"), "Thank you, counsel.")]},
        {"turns": [turn(A("u"), opening), turn(J("j2"), "Does the government agree with every part of that reading of the statute?")]},
        {"turns": [turn(A("b"), opening), turn(J("j2"), "Why is the title not decisive here, given how narrow it reads to me?")]},
        {"turns": [turn(A("a"), "Rebuttal: the text controls, and the history agrees with us fully on this point.")]}]}}))
    got = list(build_oyez.items(oz))
    assert [(g["advocate"], g["side"], g["won"]) for g in got] == [("a", 1, False), ("b", 0, True)], got
    assert [(q["justice"], q["voted_against"]) for q in got[0]["questions"]] == [("j1", True), ("j2", False)], got[0]
    assert [(q["justice"], q["voted_against"]) for q in got[1]["questions"]] == [("j2", True)], got[1]
    ss = build_oyez.sentences(opening)
    assert ss[0] == "Mr. Chief Justice, and may it please the Court: The statute reaches this conduct.", ss[:2]
    assert ss[1] == "Congress chose broad words on purpose, as the U.S. Code shows.", ss[:2]
    print("grading tests passed")


if __name__ == "__main__":
    main()
