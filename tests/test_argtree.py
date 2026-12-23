"""argtree (the parliamentarian's thinking tree) end to end, with a scripted fake model and a made-up
speech. The links agent's first reply breaks the rules and the retry fixes it; the schemes agent's first
reply names a scheme that does not exist. Run:  python3 -m tests.test_argtree"""
import json
import sys
import tempfile
from pathlib import Path

from argtree import run, walton as W
from argtree.core import check_links, repair_links

PASSAGE = ("MINISTER: We should ban single-use plastic bags. Plastic bags make up a large share of the litter "
           "on our beaches. Tourism is our biggest employer, and tourists come for clean beaches. So litter on "
           "beaches costs jobs. Some say a ban hurts small shops. But shops in Rwanda adapted within a year. "
           "I grew up by the sea. < this message is answering to > FISHER: A ban will hurt the small shops.")
QUOTES = ["We should ban single-use plastic bags", "Plastic bags make up a large share of the litter on our beaches",
          "Tourism is our biggest employer, and tourists come for clean beaches", "So litter on beaches costs jobs",
          "Some say a ban hurts small shops", "But shops in Rwanda adapted within a year", "I grew up by the sea",
          "A ban will hurt the small shops"]
GOOD_LINKS = {"roots": [{"n": 1, "main": True}],
              "supports": [{"claim": 1, "groups": [[4]]}, {"claim": 4, "groups": [[2, 3]]}],
              "objections": [{"n": 5, "against": 1}, {"n": 8, "against": 1}],
              "answers": [{"n": 6, "answers": 5}],
              "aside": [{"n": 7, "why": "background about the speaker"}]}
BAD_LINKS = {"roots": [{"n": 1, "main": True}],
             "supports": [{"claim": 1, "groups": [[4, 8]]}, {"claim": 4, "groups": [[2, 3, 4]]}],
             "objections": [{"n": 5, "against": 1}], "answers": [{"n": 6, "answers": 99}]}


def req(text, kind, ans=(), obj=(), reqs=()):
    return {"text": text, "kind": kind, "answered_by": list(ans), "objections": list(obj), "requirements": list(reqs)}


def fake(system, prompt, sample):
    retry = "previous answer had these problems" in prompt
    if "[agent:points]" in system:
        return json.dumps({"points": [{"quote": q} for q in QUOTES]})
    if "[agent:links]" in system:
        assert '4. [MINISTER] "So litter on beaches costs jobs"' in prompt and "8. [FISHER]" in prompt
        return json.dumps(GOOD_LINKS if retry else BAD_LINKS)
    if "[agent:schemes]" in system:
        assert "## Reasoning - Practical Reasoning" in prompt and "positive_consequences" in prompt
        assert '[s4] CLAIM: "So litter on beaches costs jobs"' in prompt and 'reason s2:' in prompt
        s1 = {"claim": "s1", "scheme": "positive_consequences" if retry else "made_up_scheme",
              "bindings": {"A": "banning single-use plastic bags", "G": "keeping tourism jobs"},
              "premises": [{"i": 1, "stated_by": ["s4"]}, {"i": 2, "stated_by": []}]}
        s4 = {"claim": "s4", "scheme": "cause_to_effect",
              "bindings": {"A": "litter on beaches", "B": "lost jobs"},
              "premises": [{"i": 1, "stated_by": []}, {"i": 2, "stated_by": ["s2", "s3"]}]}
        return json.dumps({"steps": [s1, s4]})
    assert "[agent:regression]" in system and "7. [MINISTER]" in prompt
    shops = req("The ban would not close many small shops", "prediction", [6], [5, 8],
                [req("Shops here are like shops in Rwanda", "fact")])
    jobs = req("Beach litter costs tourism jobs", "fact", [4], [],
               [req("Plastic bags are a large share of beach litter", "fact", [2], [], [req("This was measured", "fact")]),
                req("Tourists choose where to go by how clean the beaches are", "fact", [3])])
    reduce = req("A ban would reduce beach litter", "prediction", [], [],
                 [req("Most bags on our beaches come from local use, not the sea", "fact")])
    return json.dumps({"trees": [{"main": True, "claim": {"text": "Single-use plastic bags should be banned", "from": [1]},
                                  "requirements": [jobs, reduce, shops]}],
                       "set_aside": [{"n": 7, "why": "background"}]})


def main():
    # links checks, on their own
    points = [{"n": i + 1, "quote": q, "by": "FISHER" if i == 7 else "MINISTER"} for i, q in enumerate(QUOTES)]
    assert check_links(GOOD_LINKS, points, "MINISTER") == []
    bad = check_links(BAD_LINKS, points, "MINISTER")
    for needle in ["statement 4 is used twice", "statement 8 is not MINISTER's", "'answers' 99", "not placed", "7"]:
        assert any(needle in p for p in bad), (needle, bad)
    fixed, notes = repair_links(BAD_LINKS, points, "MINISTER")
    assert fixed["supports"] == [{"claim": 1, "groups": [[4]]}, {"claim": 4, "groups": [[2, 3]]}], fixed["supports"]
    assert sorted(fixed["unplaced"]) == [6, 7, 8] and notes, fixed

    # Walton wording
    d = W.describe("expert_opinion", {"W": "the Treasury", "D": "public finance", "S": "the plan pays for itself"})
    assert d["premises"][0] == "The Treasury is an expert in the public finance domain.", d
    assert W.describe("negative_consequences")["conclusions"][0].startswith("It is not the case that"), "negation"
    assert len(W.library()["schemes"]) == 149 and "## Source-based" in W.catalogue()

    # the whole thing
    tmp = Path(tempfile.mkdtemp())
    (tmp / "speech.json").write_text(json.dumps({"T1": {"intervention_id": "T1", "intervention": PASSAGE}}))
    pages = run.main(["--data", str(tmp / "speech.json"), "--walton", "--ai", "--out", str(tmp / "out")], fake=fake)
    assert len(pages) == 1, pages
    m = json.loads((tmp / "out/T1/map.json").read_text())
    N = m["nodes"]
    assert m["speaker"] == "MINISTER" and m["roots"] == [{"id": "s1", "main": True}]
    assert N["s1"]["groups"] == [["s4"]] and N["s4"]["groups"] == [["s2", "s3"]]
    assert N["s1"]["objections"] == ["s5", "s8"] and N["s5"]["answers"] == ["s6"] and m["aside"] == ["s7"]
    for n in N.values():                                   # every span points at the speaker's words
        assert PASSAGE[n["span"][0]:n["span"][1]] == n["text"], n
    assert m["meta"]["links"]["attempts"] == 2 and m["meta"]["schemes"]["attempts"] == 2

    w = m["suggestions"]["walton"]
    assert m["schemes"]["s1"]["title"] == "Argument from Positive Consequences"
    assert {"claim": "s1", "premise": "The action banning single-use plastic bags brings about keeping tourism jobs.",
            "scheme": "Argument from Positive Consequences"} in m["matches"]["walton"]["s4"]
    assert any(s["id"] == "w-s1-p2" and s["text"] == "Keeping tourism jobs is good." for s in w), w
    assert any(s["id"] == "w-s1-a1" and s["role"] == "question" for s in w)
    assert all(s["kind"] == "walton" and s["parent"] in N for s in w)

    ai = {s["id"]: s for s in m["suggestions"]["ai"]}
    assert ai["ai-1.2"]["parent"] == "s1" and ai["ai-1.2.1"]["parent"] == "ai-1.2", ai
    assert ai["ai-1.1.1.1"]["parent"] == "s2", ai          # hangs under the statement that answers its parent
    assert ai["ai-1.3.1"]["parent"] == "s6"
    assert "ai-1.1" not in ai and any(x["requirement"] == "Beach litter costs tourism jobs" for x in m["matches"]["ai"]["s4"])

    html = (tmp / "out/T1/map.html").read_text()
    assert "/*MAP_JSON*/" not in html and "/*D3_JS*/" not in html and "So litter on beaches costs jobs" in html
    assert "cdnjs" not in html and "</script" not in html.split('id="map-data"')[1].split("</script>")[0]

    # page-only rebuild needs no model
    run.main(["--data", str(tmp / "speech.json"), "--out", str(tmp / "out"), "--page-only"])
    print("test_argtree: all checks passed")


if __name__ == "__main__":
    sys.exit(main())
