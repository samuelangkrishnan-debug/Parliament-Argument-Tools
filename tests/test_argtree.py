"""argtree (the parliamentarian's thinking tree) end to end, with a scripted fake model and a made-up
speech. The structure agent's first reply breaks the rules (a gist that adds words, a point mixing two
speakers, a statement left out, a point with no place); the retry fixes them. The schemes agent's first
reply names a scheme that does not exist. Run:  python3 -m tests.test_argtree"""
import json
import sys
import tempfile
from pathlib import Path

from argtree import run, walton as W
from argtree.core import check_structure, faithful, repair_structure

PASSAGE = ("MINISTER: We should ban single-use plastic bags, and we should do it this year. Plastic bags make up "
           "a large share of the litter on our beaches. On some beaches they are most of what volunteers collect. "
           "Tourism is our biggest employer, and tourists come for clean beaches. So litter on beaches costs jobs. "
           "Some say a ban hurts small shops. But shops in Rwanda adapted within a year. I grew up by the sea. "
           "< this message is answering to > FISHER: A ban will hurt the small shops.")
QUOTES = ["We should ban single-use plastic bags", "and we should do it this year",
          "Plastic bags make up a large share of the litter on our beaches",
          "On some beaches they are most of what volunteers collect", "Tourism is our biggest employer",
          "and tourists come for clean beaches", "So litter on beaches costs jobs", "Some say a ban hurts small shops",
          "But shops in Rwanda adapted within a year", "I grew up by the sea", "A ban will hurt the small shops"]


def pt(pid, ns, gist, **kw):
    return {"id": pid, "statements": ns, "gist": gist, **kw}


GOOD = {"points": [pt("P1", [1, 2], "We should ban single-use plastic bags this year"),
                   pt("P8", [], "Plastic bags on our beaches cost tourism jobs", implied=True),
                   pt("P2", [3, 4], "Plastic bags make up a large share of beach litter, on some beaches most of what volunteers collect"),
                   pt("P3", [7], "Litter on beaches costs jobs"),
                   pt("P4", [5, 6], "Tourism is our biggest employer, and tourists come for clean beaches"),
                   pt("P5", [8], "Some say a ban hurts small shops"),
                   pt("P6", [9], "Shops in Rwanda adapted within a year"),
                   pt("P7", [11], "A ban will hurt the small shops")],
        "conclusion": "P1",
        "supports": [{"claim": "P1", "groups": [["P8"]]}, {"claim": "P8", "groups": [["P2", "P3"]]},
                     {"claim": "P3", "groups": [["P4"]]}],
        "objections": [{"point": "P5", "against": "P1"}, {"point": "P7", "against": "P1"}],
        "answers": [{"point": "P6", "answers": "P5"}],
        "aside": [{"statements": [10], "why": "background"}]}
BAD = {"points": [pt("P1", [1, 2], "We should ban single-use plastic bags this year"),
                  pt("P2", [3, 4], "Plastic pollution devastates marine wildlife and fisheries"),
                  pt("P3", [7, 11], "Litter on beaches costs jobs"),
                  pt("P4", [5, 6], "Tourism is our biggest employer, and tourists come for clean beaches"),
                  pt("P5", [8], "Some say a ban hurts small shops"),
                  pt("P6", [9], "Shops in Rwanda adapted within a year")],
       "conclusion": "P9",
       "supports": [{"claim": "P1", "groups": [["P2", "P3"]]}, {"claim": "P3", "groups": [["P4"]]}],
       "objections": [{"point": "P5", "against": "P1"}], "answers": []}


def req(text, kind, ans=(), obj=(), reqs=()):
    return {"text": text, "kind": kind, "answered_by": list(ans), "objections": list(obj), "requirements": list(reqs)}


def fake(system, prompt, sample):
    retry = "previous answer had these problems" in prompt
    if "[agent:points]" in system:
        return json.dumps({"points": [{"quote": q} for q in QUOTES]})
    if "[agent:structure]" in system:
        assert '7. [MINISTER] "So litter on beaches costs jobs"' in prompt and "11. [FISHER]" in prompt
        return json.dumps(GOOD if retry else BAD)
    if "[agent:schemes]" in system:
        assert "## Reasoning - Practical Reasoning" in prompt and "positive_consequences" in prompt
        assert '[p3] CLAIM: "Litter on beaches costs jobs"' in prompt and "reason p4:" in prompt and "[p8] CLAIM:" in prompt
        p1 = {"claim": "p1", "scheme": "positive_consequences" if retry else "made_up_scheme",
              "bindings": {"A": "banning single-use plastic bags", "G": "keeping tourism jobs", "Z": "ignored"},
              "premises": [{"i": 1, "stated_by": ["p8"]}, {"i": 2, "stated_by": []}]}
        p3 = {"claim": "p3", "scheme": "cause_to_effect", "bindings": {"E1": "beach litter", "E2": "lost jobs"},
              "premises": [{"i": 1, "stated_by": ["p2"]}, {"i": 2, "stated_by": ["p4"]}]}
        return json.dumps({"steps": [p1, p3, {"claim": "p8", "scheme": "none"}]})
    if "[agent:phrasing]" in system:
        lines = [l.split(". ", 1)[1] for l in prompt.splitlines() if l[:1].isdigit() and ". " in l]
        def fix(t):
            if t.startswith("The action banning"):
                return "Banning single-use plastic bags keeps tourism jobs."
            if t.startswith("Keeping tourism jobs"):
                return "Keeping tourism jobs matters enormously for the national economy."   # adds words: not used
            return t
        return json.dumps({"sentences": [fix(t) for t in lines]})
    assert "[agent:regression]" in system and "10. [MINISTER]" in prompt
    shops = req("The ban would not close many small shops", "prediction", [9], [8, 11],
                [req("Shops here are like shops in Rwanda", "fact")])
    jobs = req("Beach litter costs tourism jobs", "fact", [7], [],
               [req("Plastic bags are a large share of beach litter", "fact", [3], [], [req("This was measured", "fact")]),
                req("Tourists choose where to go by how clean the beaches are", "fact", [6])])
    reduce = req("A ban would reduce beach litter", "prediction", [], [],
                 [req("Most bags on our beaches come from local use, not the sea", "fact")])
    return json.dumps({"trees": [{"main": True, "claim": {"text": "Single-use plastic bags should be banned", "from": [1]},
                                  "requirements": [jobs, reduce, shops]}],
                       "set_aside": [{"n": 10, "why": "background"}]})


def main():
    statements = [{"n": i + 1, "quote": q, "by": "FISHER" if i == 10 else "MINISTER"} for i, q in enumerate(QUOTES)]

    # the gist check
    assert faithful("Tourists come for clean beaches", "and tourists come for clean beaches")[0] == 1.0
    ok, new = faithful("Plastic pollution devastates marine wildlife", "Plastic bags make up a large share of the litter")
    assert ok < 0.6 and "devastates" in new, (ok, new)

    # structure checks, on their own
    assert check_structure(GOOD, statements, "MINISTER", PASSAGE) == []
    bad = check_structure(BAD, statements, "MINISTER", PASSAGE)
    for needle in ["P2's gist uses words", "P3 mixes statements", "in no point or aside: 10", "not a point"]:
        assert any(needle in p for p in bad), (needle, bad)
    st, notes = repair_structure(BAD, statements, "MINISTER")
    assert st["points"]["P2"]["gist"].startswith("Plastic bags make up"), st["points"]["P2"]   # replaced by the quotes
    assert st["points"]["P3"]["ns"] == [7] and st["conclusion"] and notes
    left = [p for p in st["unplaced"] if st["points"][p]["ns"] in ([10], [11])]
    assert len(left) == 2, st["unplaced"]                   # leftover statements are kept, as 'not placed'

    # an implied point that sums up only one point is refused, then removed with its point moved up
    THIN = json.loads(json.dumps(GOOD))
    THIN["supports"][1]["groups"] = [["P2"]]
    THIN["supports"][0]["groups"] = [["P8", "P3"]]
    assert any("P8 is implied but has 1 point" in p for p in check_structure(THIN, statements, "MINISTER", PASSAGE))
    st, notes = repair_structure(THIN, statements, "MINISTER")
    assert "P8" not in st["points"] and st["supports"][0]["groups"] == [["P2", "P3"]], st["supports"]
    assert any("implied P8 removed" in n for n in notes)

    # Walton wording
    d = W.describe("expert_opinion", {"W": "the Treasury", "D": "public finance", "S": "the plan pays for itself"})
    assert d["premises"][0] == "The Treasury is an expert in the public finance domain.", d
    assert W.describe("negative_consequences")["conclusions"][0].startswith("It is not the case that"), "negation"
    assert len(W.library()["schemes"]) == 149 and "## Source-based" in W.catalogue()

    # the whole thing
    tmp = Path(tempfile.mkdtemp())
    (tmp / "speech.json").write_text(json.dumps({"T1": {"intervention_id": "T1", "intervention": PASSAGE}}))
    pages = run.main(["--data", str(tmp / "speech.json"), "--walton", "--ai", "--out", str(tmp / "out"),
                      "--cache", str(tmp / "cache")], fake=fake)
    assert len(pages) == 1, pages
    m = json.loads((tmp / "out/T1/map.json").read_text())
    N = m["nodes"]
    assert m["speaker"] == "MINISTER" and m["roots"] == [{"id": "p1", "main": True}]
    assert N["p1"]["groups"] == [["p8"]] and N["p8"]["groups"] == [["p2", "p3"]] and N["p3"]["groups"] == [["p4"]]
    assert N["p8"]["origin"] == "unstated" and N["p8"]["quotes"] == []
    assert N["p1"]["objections"] == ["p5", "p7"] and N["p5"]["answers"] == ["p6"]
    assert [q["n"] for q in N["p2"]["quotes"]] == [3, 4] and N["p1"]["text"] == "We should ban single-use plastic bags this year"
    assert m["aside"][0]["text"] == "I grew up by the sea" and m["unplaced"] == []
    for n in N.values():                                   # every quote points at the speaker's words
        for q in n["quotes"]:
            assert PASSAGE[q["span"][0]:q["span"][1]] == q["text"], q
    assert m["meta"]["structure"]["attempts"] == 2 and m["meta"]["schemes"]["attempts"] == 2

    w = m["suggestions"]["walton"]
    assert m["schemes"]["p1"]["title"] == "Argument from Positive Consequences" and "Z" not in m["schemes"]["p1"]["bindings"]
    assert {"claim": "p1", "premise": "Banning single-use plastic bags keeps tourism jobs.",
            "scheme": "Argument from Positive Consequences"} in m["matches"]["walton"]["p8"]
    assert any(s["id"] == "w-p1-p2" and s["text"] == "Keeping tourism jobs is good." for s in w), w   # rewrite rejected
    assert m["meta"]["phrasing"]["rewritten"] == m["meta"]["phrasing"]["of"] - 1, m["meta"]["phrasing"]
    q = next(s for s in w if s["id"] == "w-p1-a1")
    assert q["text"].startswith("Is it true that ") and q["text"].endswith("?") and "lead" not in q
    assert any(s["id"] == "w-p1-a1" and s["role"] == "question" for s in w)
    assert all(s["kind"] == "walton" and s["parent"] in N for s in w)

    ai = {s["id"]: s for s in m["suggestions"]["ai"]}
    assert ai["ai-1.2"]["parent"] == "p1" and ai["ai-1.2.1"]["parent"] == "ai-1.2", ai
    assert ai["ai-1.1.1.1"]["parent"] == "p2", ai          # under the point that answers its parent
    assert ai["ai-1.3.1"]["parent"] == "p6"
    assert "ai-1.1" not in ai and any(x["requirement"] == "Beach litter costs tourism jobs" for x in m["matches"]["ai"]["p3"])

    html = (tmp / "out/T1/map.html").read_text()
    assert "/*MAP_JSON*/" not in html and "/*D3_JS*/" not in html and "Litter on beaches costs jobs" in html
    assert "cdnjs" not in html and "</script" not in html.split('id="map-data"')[1].split("</script>")[0]

    run.main(["--data", str(tmp / "speech.json"), "--out", str(tmp / "out"), "--page-only"])   # no model needed
    print("test_argtree: all checks passed")


if __name__ == "__main__":
    sys.exit(main())
