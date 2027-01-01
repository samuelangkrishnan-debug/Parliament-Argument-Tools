"""End to end on MT_45 with the scripted fake model: all four agents, file handoff, every retry path,
then a hand edit of 3_analysis.json and a rerun from stage 4.
Run:  python -m tests.test_mt45"""
import json
import shutil
import sys
import tempfile
from pathlib import Path

from critical_question_generator import run
from critical_question_generator.checks import check_question, quote_in_passage
from tests import fake_model

ROOT = Path(__file__).parent.parent
ITEM = json.loads((ROOT / "data" / "validation.json").read_text())["MT_45"]


def go(*args):
    sys.argv = ["run.py", "--data", str(ROOT / "data" / "validation.json"), "--ids", "MT_45", *args]
    run.main(fake=fake_model.fake)


def main():
    tmp = Path(tempfile.mkdtemp())
    rd, cache = tmp / "run", str(tmp / "cache")
    try:
        go("--run", str(rd), "--cache", cache, "--provider", "anthropic", "--model", "x")
        p = rd / "MT_45"
        c, st, an, q = (json.loads((p / f).read_text()) for f in
                        ("1_conclusion.json", "2_structure.json", "3_analysis.json", "4_questions.json"))

        print("\n1 CONCLUSION:", c["speaker"], "->", c["conclusion"])
        print("\n2 STRUCTURE")
        for n in st["nodes"]:
            print(f"   {n['id']} depth={n['depth']} weight={n['weight']}  {n['text']}")
        print("\n3 ANALYSIS")
        for it in an["items"]:
            print(f"   {it['id']} {it['kind']:10} {it['status']:9} {it.get('node') or it['step']}  {it['why']}")
            for s in it.get("sub_premises", []):
                print(f"      {s['id']} {s['status']:9} {s['text']}")
        print("\n4 RANKING (code)")
        for r in q["ranking"]:
            print(f"   {r['id']:5} {r['kind']:10} importance={r['importance']} score={r['rank_score']}  group={r['group']}  "
                  f"{(r['term'] or r['text'])[:50]}")
        print("\n4 QUESTIONS")
        for x in q["questions"]:
            print(f"   [{x['kind']}] {x['question']}\n        framed: {x['framed']}")
        print("\nCALLS:", {a: fake_model.calls.count(a) for a in dict.fromkeys(fake_model.calls)})
        print("LOG FILES:", sorted(f.name for f in (p / "logs").iterdir())[:4], "...")

        # ---- what the design requires
        assert fake_model.calls == ["conclusion"] * 2 + ["structure"] * 2 + ["analyst"] * 2 + ["writer"] * 2, \
            "each agent should be retried exactly once after its deliberate mistake"
        assert quote_in_passage(c["conclusion"]["quote"], ITEM["intervention"])
        assert st["nodes"][0]["quote"] == c["conclusion"]["quote"], "n1 must be the stage-1 conclusion"
        assert any(it["kind"] == "validity" and it["step"] == "s2" for it in an["items"]), "missing check should be caught"
        assert q["chosen"] == ["a1", "a2", "a4"], q["chosen"]
        rank_ids = [r["id"] for r in q["ranking"]]
        assert rank_ids.index("a4") < rank_ids.index("a5"), "importance must beat list order (the real-run tie bug)"
        assert any(r["group"] == ["a2", "a3.1"] for r in q["ranking"]), "reworded sub-premise grouped with its stated twin"
        assert {x["kind"] for x in q["questions"]} == {"validity", "soundness", "definition"}
        for x in q["questions"]:
            assert not check_question(x["question"], ITEM["intervention"], ("MT", "Claire")), x["question"]
        assert (p / "logs" / "3_analyst.vote0.try0.prompt.txt").exists()
        sub = json.loads((rd / "submission.json").read_text())
        assert [x["cq"] for x in sub["MT_45"]["cqs"]] == [x["question"] for x in q["questions"]]

        # ---- hand edit: a debater decides "sufficient surpluses" is fine, then reruns stage 4 only
        an["items"] = [it for it in an["items"] if it["kind"] != "definition"]  # both definitions
        (p / "3_analysis.json").write_text(json.dumps(an))
        fake_model.calls.clear()
        go("--run", str(rd), "--cache", cache, "--from-stage", "4", "--provider", "anthropic", "--model", "x")
        q2 = json.loads((p / "4_questions.json").read_text())
        assert "conclusion" not in fake_model.calls and "analyst" not in fake_model.calls, "earlier stages must not rerun"
        assert "a4" not in q2["chosen"] and len(q2["questions"]) == 3
        print("\nAFTER HAND EDIT + rerun from stage 4:", [x["kind"] for x in q2["questions"]], "calls:", fake_model.calls)
        print("\nALL CHECKS PASSED")
    finally:
        shutil.rmtree(tmp)


if __name__ == "__main__":
    main()
