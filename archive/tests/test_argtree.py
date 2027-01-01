"""argtree (the parliamentarian's thinking tree) end to end, with a scripted fake model and a made-up
speech. The structure agent's first reply breaks the rules (a gist that adds words, a point mixing two
speakers, a statement left out, a point with no place); the retry fixes them. The schemes agent's first
reply names a scheme that does not exist. Run:  python3 -m tests.test_argtree"""
import json
import sys
import tempfile
from pathlib import Path

from first_argument_tree import run, walton as W
from first_argument_tree.core import check_structure, faithful, fidelity, repair_structure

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


CHOOSE_CALLS = []
# three readings of the checked version (unit numbers from discourse.segment): they agree on most links,
# two of three call 3 a restatement of 2, two of three set 8 aside, and they disagree three ways on 9
READINGS = [
    {2: (1, "reason"), 3: (2, "restates"), 5: (1, "reason"), 6: (1, "objection"), 8: (None, "aside"), 9: (1, "objection")},
    {2: (1, "reason"), 3: (1, "reason"), 5: (1, "reason"), 6: (1, "objection"), 8: (None, "aside"), 9: (6, "restates")},
    {2: (1, "reason"), 3: (2, "restates"), 5: (1, "reason"), 6: (1, "objection"), 8: (1, "reason"), 9: (None, "aside")}]


def choose_reply(prompt, retry):
    import re
    from first_argument_tree import discourse as D
    _, units = D.segment(prompt.split("<<<\n", 1)[1].split("\n>>>", 1)[0])
    lab, dec = {}, []
    for line in prompt.splitlines():
        m = re.match(r'([A-Z]\d)\. \[\w+\] "(.*?)"', line)
        if m:
            lab[next(u["n"] for u in units if " ".join(u["text"].split()) == m.group(2))] = m.group(1)
        m = re.match(r'(C\d+)\. (.*)', line)
        if m:
            dec.append((m.group(1), m.group(2)))
    assert len(lab) == 9 and len(dec) == 2, (lab, dec)
    assert any(f"if it links, {lab[4]} is a reason for {lab[5]}" in d for _, d in dec), dec           # "So": code proposes, the AI decides
    assert any(f"link only if {lab[6]} is a view the speaker rejects (an objection) and {lab[7]} answers it" in d for _, d in dec), dec  # "But"
    if not retry:
        CHOOSE_CALLS.append(1)
    k = (len(CHOOSE_CALLS) - 1) % 3 + 1                                 # reading 1, 2 or 3
    r = dict(READINGS[k - 1])
    conn = [{"id": c, "decision": "no link" if k == 3 and "answers it" in d else "link"} for c, d in dec]
    if k == 3:
        r[7] = (6, "reply")                                             # no "but" link: it places 7 itself
    out = []
    for n, (par, rel) in r.items():
        if n == 9 and k == 3 and not retry:
            continue                                                   # left out; fixed on the retry
        out.append({"id": lab[n], "relation": rel, **({"parent": lab[par]} if par else {"why": "background"})})
    heads = [{"heading": "Plastic bags on our beaches cost jobs", "over": [lab[2], lab[5]]}] if k < 3 else []
    return json.dumps({"connectives": conn, "conclusion": lab[1], "units": out, "headings": heads})


def fake(system, prompt, sample):
    retry = "previous answer had these problems" in prompt
    if "[agent:choose]" in system:
        return choose_reply(prompt, retry)
    if "[agent:check]" in system:
        import re
        ans = []
        for m in re.finditer(r'(L\d+)\. (.*)\n    A: "(.*)"\n    B: "(.*)"', prompt):
            no = m.group(4).startswith("On some beaches")                # the second check rejects 3 under 2
            ans.append({"id": m.group(1), "answer": "no" if no else "yes"})
        return json.dumps({"answers": ans})
    if "[agent:points]" in system:
        return json.dumps({"points": [{"quote": q} for q in QUOTES]})
    if "[agent:synth]" in system:
        assert "TO FILE: P2, P5" in prompt and '(FIXED: the speaker linked it with "So")' in prompt
        if not retry:
            return json.dumps({"tree": [{"premise": "Plastic bags always cost every job", "children": [{"box": "P2"}]}, {"box": "P5"}]})
        return json.dumps({"tree": [{"premise": "Plastic bags on our beaches cost jobs", "children": [{"box": "P2"}, {"box": "P5"}]}]})
    if "[agent:frame]" in system:
        assert "TO FILE: P2, P5" in prompt and "positive_consequences" in prompt
        g = "clean beaches" if retry else ""
        return json.dumps({"frame": {"scheme": "positive_consequences", "bindings": {"A": "a ban on single-use plastic bags", "G": g},
                                     "premises": [{"i": 1, "stated_by": None, "children": [{"box": "P2"}, {"box": "P5"}]}]},
                           "unfitted": []})
    if "[agent:map]" in system:
        assert '"so": "Tourism is our biggest employer, and tourists come for clean beaches." is a reason for "So litter' in prompt
        U = lambda i, q, by="MINISTER": {"id": i, "by": by, "quote": q}
        units = [U("U1", "We should ban single-use plastic bags, and we should do it this year."),
                 U("U2", "Plastic bags make up a large share of the litter on our beaches."),
                 U("U3", "On some beaches they are most of what volunteers collect." if retry else "On some beaches bags are most of what volunteers collect."),
                 U("U4", "Tourism is our biggest employer, and tourists come for clean beaches."),
                 U("U5", "So litter on beaches costs jobs."), U("U6", "Some say a ban hurts small shops."),
                 U("U7", "But shops in Rwanda adapted within a year."), U("U8", "A ban will hurt the small shops.", "FISHER")]
        links = [{"from": "U2", "to": "U1", "type": "reason", "word": None},
                 {"from": "U4", "to": "U5" if retry else "U1", "type": "reason", "word": "So" if retry else None},
                 {"from": "U5", "to": "U1", "type": "reason", "word": None},
                 {"from": "U6", "to": "U1", "type": "objection", "word": None},
                 {"from": "U7", "to": "U6", "type": "reply", "word": "But"},
                 {"from": "U8", "to": "U1", "type": "objection", "word": None}]
        return json.dumps({"units": units, "conclusion": "U1", "links": links, "same_box": [["U2", "U3"]],
                           "separate": [], "aside": [{"quote": "I grew up by the sea.", "why": "background"}]})
    if "[agent:place]" in system:
        assert "4 is a reason for 5 (\"so\")" in prompt and "7 replies to 6 (\"but\")" in prompt
        assert "TO PLACE: 1, 2, 3, 5, 6, 8, 9" in prompt
        place = [{"n": 2, "supports": 1}, {"n": 3, "same_as": 2}, {"n": 5, "supports": 1},
                 {"n": 6, "objection_to": 1}, {"n": 9, "objection_to": 1}]
        if retry:
            place.append({"n": 8, "aside": "background"})
        else:
            place.append({"n": 3, "supports": 1})                       # placed twice, and 8 left out
        return json.dumps({"conclusion": 1, "place": place})
    if "[agent:structure_walton]" in system:
        assert "positive_consequences" in prompt and '7. [MINISTER] "So litter on beaches costs jobs"' in prompt
        pts = [pt("P1", [1, 2], "We should ban single-use plastic bags this year"),
               pt("P2", [3, 4], "Plastic bags make up a large share of beach litter, on some beaches most of what volunteers collect"),
               pt("P3", [7], "Litter on beaches costs jobs"),
               pt("P4", [5, 6], "Tourism is our biggest employer, and tourists come for clean beaches"),
               pt("P5", [8], "Some say a ban hurts small shops"), pt("P6", [9], "Shops in Rwanda adapted within a year"),
               pt("P7", [11], "A ban will hurt the small shops")]
        inner = {"scheme": "cause_to_effect", "bindings": {"E1": "plastic bags littering our beaches", "E2": "lost tourism jobs"},
                 "premises": [{"i": 1, "points": ["P2"]}, {"i": 2, "stated_by": "P3", "points": ["P4"]}]}
        frame = {"scheme": "positive_consequences", "bindings": {"A": "banning single-use plastic bags", "G": "clean beaches"},
                 "premises": [{"i": 1, "stated_by": None, "points": [] if retry else ["P4"], "frame": inner}]}
        return json.dumps({"points": pts, "conclusion": "P1", "frame": frame, "unfitted": [],
                           "objections": [{"point": "P5", "against": "P1"}, {"point": "P7", "against": "P1"}],
                           "answers": [{"point": "P6", "answers": "P5"}], "aside": [{"statements": [10], "why": "background"}]})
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

    # fix 1: a summary keeps conditions, hedges and negations, and adds no overstatement
    assert fidelity("Shops close", ["Shops may close"]) == ['drops the hedge "may"']
    assert fidelity("A ban is worse", ["a ban would be worse if the plane could land"])[0].startswith("drops the condition")
    assert fidelity("Tourists never come", ["tourists come for clean beaches"])
    assert fidelity("Tourists come for clean beaches", ["and tourists come for clean beaches"]) == []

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

    # a point filed twice keeps the more specific place (free version and Walton version)
    TWICE = json.loads(json.dumps(GOOD))
    TWICE["supports"][1]["groups"] = [["P2", "P3", "P4"]]             # P4 also listed beside the claim it supports
    st, notes = repair_structure(TWICE, statements, "MINISTER")
    assert {"claim": "P3", "groups": [["P4"]]} in st["supports"] and ["P2", "P3"] in st["supports"][1]["groups"], st["supports"]
    from first_argument_tree import walton_structure as WS
    WRAW = {"points": [pt("P1", [1, 2], "We should ban single-use plastic bags this year"),
                       pt("P2", [3, 4], "Plastic bags make up a large share of beach litter, on some beaches most of what volunteers collect"),
                       pt("P3", [7], "Litter on beaches costs jobs"),
                       pt("P4", [5, 6], "Tourism is our biggest employer, and tourists come for clean beaches")],
            "conclusion": "P1", "supports": [{"claim": "P3", "points": ["P4"]}],
            "frame": {"scheme": "positive_consequences", "bindings": {"A": "banning bags", "G": "clean beaches"},
                      "premises": [{"i": 1, "points": ["P2", "P3", "P4"]}]},
            "aside": [{"statements": [8, 9, 10, 11], "why": "test"}]}
    assert any("P4 is placed twice" in p for p in WS.check(WRAW, statements, "MINISTER"))
    st, _ = WS.build(WRAW, statements, "MINISTER")
    assert {"claim": "S1", "groups": [["P2", "P3"]]} in st["supports"] and {"claim": "P3", "groups": [["P4"]]} in st["supports"]
    WRAW["frame"]["premises"][0]["points"] = ["P2", "P3", "P4", "P1"][:3] + []
    WRAW["supports"] = []
    WRAW["points"].append(pt("P5", [8], "Some say a ban hurts small shops")); WRAW["aside"] = [{"statements": [9, 10, 11], "why": "test"}]
    WRAW["frame"]["premises"][0]["points"] = ["P2", "P3", "P4", "P5"]
    assert any("4 points straight under it" in p for p in WS.check(WRAW, statements, "MINISTER"))

    # Walton wording
    d = W.describe("expert_opinion", {"W": "the Treasury", "D": "public finance", "S": "the plan pays for itself"})
    assert d["premises"][0] == "The Treasury is an expert in the public finance domain.", d
    assert W.describe("negative_consequences")["conclusions"][0].startswith("It is not the case that"), "negation"
    assert len(W.library()["schemes"]) == 149 and "## Source-based" in W.catalogue()

    tmp = Path(tempfile.mkdtemp())
    (tmp / "speech.json").write_text(json.dumps({"T1": {"intervention_id": "T1", "intervention": PASSAGE}}))

    # the speaker version (default): the AI maps the speech, bound by the speaker's connectives
    run.main(["--data", str(tmp / "speech.json"), "--out", str(tmp / "outg"), "--cache", str(tmp / "cache")], fake=fake)
    m = json.loads((tmp / "outg/T1/map.json").read_text())
    N, meta = m["nodes"], m["meta"]["structure"]
    assert meta["attempts"] == 2 and meta["problems_after_retry"] == [], meta     # misquote and broken "So", then fixed
    assert N["p1"]["groups"] == [["p2", "p5"]] and N["p5"]["groups"] == [["p4"]], (N["p1"], N["p5"])
    assert N["p2"]["text"] == "Plastic bags make up a large share of the litter on our beaches. On some beaches they are most of what volunteers collect."
    assert N["p5"]["text"] == "Litter on beaches costs jobs." and N["p4"]["link"] == {"word": "So", "said": True, "result": True}
    assert N["p2"]["link"] == {"word": None, "said": False} and N["p6"]["answers"] == ["p7"] and N["p7"]["link"]["word"] == "But"
    assert N["p1"]["objections"] == ["p6", "p9"] and m["aside"][0]["text"] == "I grew up by the sea."
    from first_argument_tree import guided as G
    bad = G.check({"units": [{"id": "U1", "by": "MINISTER", "quote": "Tourism is our biggest employer, and tourists come for clean beaches."},
                             {"id": "U2", "by": "MINISTER", "quote": "So litter on beaches costs jobs."}],
                   "conclusion": "U2", "links": [{"from": "U1", "to": "U2", "type": "reason", "word": "because"}]},
                  PASSAGE, "MINISTER", G.signals(PASSAGE))
    assert any('did not say "because"' in p for p in bad) and any("is in no unit or aside" in p for p in bad)

    # synthesis: AI-inferred main premises over the speaker's boxes, held to their words and links
    run.main(["--data", str(tmp / "speech.json"), "--structure", "synth", "--out", str(tmp / "outy"), "--cache", str(tmp / "cache")], fake=fake)
    m = json.loads((tmp / "outy/T1/map.json").read_text())
    N, meta = m["nodes"], m["meta"]["structure"]["synthesis"]
    assert meta["attempts"] == 2 and meta["problems_after_retry"] == [] and meta["main_premises"] == 1, meta
    assert N["p1"]["groups"] == [["h1"]] and N["h1"]["origin"] == "inferred" and N["h1"]["groups"] == [["p2", "p5"]], N["p1"]
    assert N["p5"]["groups"] == [["p4"]] and N["p4"]["link"]["word"] == "So"                    # the speaker's link held
    assert N["p2"]["link"] == {"word": None, "said": False} and N["p1"]["objections"] == ["p6", "p9"]

    # Walton: the argument type's premises over the speaker's boxes
    run.main(["--data", str(tmp / "speech.json"), "--structure", "frame", "--out", str(tmp / "outf"), "--cache", str(tmp / "cache")], fake=fake)
    m = json.loads((tmp / "outf/T1/map.json").read_text())
    N, meta = m["nodes"], m["meta"]["structure"]["frame"]
    assert meta["attempts"] == 2 and meta["types"] == ["Argument from Positive Consequences"], meta
    assert N["p1"]["groups"] == [["s1"]] and N["s1"]["origin"] == "scheme" and N["s1"]["groups"] == [["p2", "p5"]], N["p1"]
    assert N["s1"]["text"] == "The action a ban on single-use plastic bags brings about clean beaches." and N["p5"]["groups"] == [["p4"]]
    w = m["suggestions"]["walton"]
    assert any(x["role"] == "premise" and x["parent"] == "p1" and x["text"] == "Clean beaches is good." for x in w), w

    # a unit the AI cannot connect goes to the side, with why
    reply = json.loads(fake("[agent:map]", "previous answer had these problems " + "".join(
        [prompt_signals for prompt_signals in [G._signals_text(G.signals(PASSAGE))]]), 0))
    reply["links"] = [l for l in reply["links"] if l["from"] != "U2"]
    reply["same_box"] = []
    reply["unconnected"] = [{"unit": "U2", "why": "no link to the ban"}]
    st, _ = G.assemble(reply, PASSAGE, "MINISTER", G.signals(PASSAGE))
    assert "P2" in st["unplaced"] and st["why"]["P2"] == "no link to the ban", (st["unplaced"], st.get("why"))

    # a list the speaker announces ("First ... Second ...") must hang from one claim
    LIST = ('ADVOCATE: The rule should go, for two reasons: First, it was never approved by the board. '
            'Second, it costs more than it saves. Thank you.')
    sigs = G.signals(LIST)
    assert [x["kind"] for x in sigs] == ["list"], sigs
    U = lambda i, q: {"id": i, "by": "ADVOCATE", "quote": q}
    split = {"units": [U("U1", "The rule should go, for two reasons:"), U("U2", "First, it was never approved by the board."),
                       U("U3", "Second, it costs more than it saves.")], "conclusion": "U1",
             "links": [{"from": "U2", "to": "U1", "type": "reason", "word": None},
                       {"from": "U3", "to": "U2", "type": "reason", "word": None}],
             "aside": [{"quote": "Thank you.", "why": "thanks"}]}
    assert any("items of this list should hang from the same claim" in p for p in G.check(split, LIST, "ADVOCATE", sigs))
    st, notes = G.assemble(split, LIST, "ADVOCATE", sigs)
    assert {"claim": "P1", "groups": [["P2", "P3"]]} in st["supports"], st["supports"]

    # the code version: code splits, the speaker's connectives give the links, the AI places the rest
    run.main(["--data", str(tmp / "speech.json"), "--structure", "code", "--out", str(tmp / "outs"), "--cache", str(tmp / "cache")], fake=fake)
    m = json.loads((tmp / "outs/T1/map.json").read_text())
    N = m["nodes"]
    assert m["meta"]["structure"]["attempts"] == 2 and m["roots"] == [{"id": "p1", "main": True}]
    assert N["p1"]["groups"] == [["p2", "p5"]] and N["p5"]["groups"] == [["p4"]], (N["p1"], N["p5"])
    assert N["p2"]["text"] == "Plastic bags make up a large share of the litter on our beaches. On some beaches they are most of what volunteers collect."
    assert N["p5"]["text"] == "Litter on beaches costs jobs."                      # "So" sits on the link, not in the box
    assert N["p4"]["link"] == {"word": "so", "said": True, "result": True} and N["p2"]["link"] == {"word": None, "said": False}
    assert N["p1"]["objections"] == ["p6", "p9"] and N["p6"]["answers"] == ["p7"] and N["p7"]["link"]["word"] == "but"
    assert m["aside"][0]["text"] == "I grew up by the sea."
    for n in N.values():                                    # every box is the speaker's exact words
        for q in n["quotes"]:
            assert " ".join(PASSAGE[q["span"][0]:q["span"][1]].split()) == q["text"], q

    # the checked version: code lays out what the speaker marked; the AI only chooses, in three shuffled readings
    run.main(["--data", str(tmp / "speech.json"), "--structure", "checked", "--out", str(tmp / "outc"), "--cache", str(tmp / "cache")], fake=fake)
    m = json.loads((tmp / "outc/T1/map.json").read_text())
    N, meta = m["nodes"], m["meta"]["structure"]
    assert [r["attempts"] for r in meta["readings"]] == [1, 1, 2] and m["roots"] == [{"id": "p1", "main": True}], meta
    assert N["p1"]["groups"] == [["h1"]] and N["h1"]["origin"] == "inferred" and N["h1"]["groups"] == [["p2", "p5"]], N["p1"]
    assert N["h1"]["text"] == "Plastic bags on our beaches cost jobs" and N["h1"]["link"]["how"]["checked"] == "yes"
    assert N["p5"]["groups"] == [["p4"]] and N["p4"]["link"]["word"] == "so" and N["p4"]["link"]["said"]
    how = N["p2"]["link"]["how"]
    assert how["agree"] == 3 and how["of"] == 3 and how["checked"] == "yes" and not N["p2"]["link"]["said"], how
    assert N["p1"]["objections"] == ["p6"] and N["p6"]["answers"] == ["p7"] and N["p6"]["link"]["how"]["flags"] == []
    h7 = N["p7"]["link"]
    assert h7["word"] == "but" and h7["said"] and h7["how"]["relation"] == "connective" and h7["how"]["agree"] == 2, h7
    assert sorted(m["unplaced"]) == ["p3", "p9"], m["unplaced"]
    assert "second check disagreed" in N["p3"]["why"] and N["p9"]["why"].startswith("Unclear: the 3 AI readings disagree"), (N["p3"], N["p9"])
    assert m["aside"][0]["text"] == "I grew up by the sea." and meta["check"] == {"yes": 4, "no": 1}, (m["aside"], meta["check"])
    for n in N.values():                                    # every box is the speaker's exact words
        for q in n["quotes"]:
            assert " ".join(PASSAGE[q["span"][0]:q["span"][1]].split()) == q["text"], q
    from first_argument_tree import audit                               # the name-swap audit: same readings, so the same tree
    CHOOSE_CALLS.clear()
    rep = audit.main(["--data", str(tmp / "speech.json"), "--ids", "T1", "--swap", "Rwanda=Kenya", "--out", str(tmp / "aud"),
                      "--cache", str(tmp / "cache_audit")], fake=fake)
    assert rep["T1"]["same"] == rep["T1"]["sentences"] == 9 and rep["T1"]["differences"] == [], rep
    from first_argument_tree import checked as CK, discourse as D
    H = "POSTER: Homework should not count. Why should my grade fall because my notebook is untidy? I get A's on tests, so I know the subject."
    _, hu, hc, hl = CK.layout(H)                            # code finds the candidates; the decisions make the boxes
    assert [c["word"] for c in hc] == ["because", "so"] and all(c["kind"] == "inside" for c in hc), hc
    links, joins = CK.apply({("c", 0): False, ("c", 1): True}, hu, hc, hl)
    rep, out = CK.boxes(hu, links, joins)
    assert CK.box_text(hu, rep, 2) == "Why should my grade fall because my notebook is untidy?" and out == {4: (5, "reason", "so", True)}, (rep, out)
    T = ("ADVOCATE: The suit should go ahead for three reasons: First, my clients own a share of the fund. "
         "That share is property. Second, and independently, they were owed loyalty. In any event, and third, "
         "they can sue for the fund itself. I'd like to begin with the first point. The fund is shared by all.")
    _, us = D.segment(T)
    L = CK.speaker_lists(T, us)
    assert [len(x["items"]) for x in L] == [3] and L[0]["announced"] == 3 and L[0]["preview"] == 1, L
    S = CK.sections(us, L)
    assert S == {3: (0, 2, "under")}, S                                # "I'd like to begin ..." ends the last point

    # the free version, with the checklist and AI suggestions
    pages = run.main(["--data", str(tmp / "speech.json"), "--structure", "free", "--walton", "--ai", "--out", str(tmp / "out"),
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

    run.main(["--data", str(tmp / "speech.json"), "--structure", "free", "--out", str(tmp / "out"), "--page-only"])

    # the Walton version: the argument type's premises are the groups; the AI only files the points
    run.main(["--data", str(tmp / "speech.json"), "--structure", "walton", "--out", str(tmp / "outw"),
              "--cache", str(tmp / "cache")], fake=fake)
    m = json.loads((tmp / "outw/T1/map.json").read_text())
    N = m["nodes"]
    assert m["meta"]["structure"]["attempts"] == 2, m["meta"]["structure"]       # P4 placed twice, then fixed
    assert N["p1"]["groups"] == [["s1"]] and N["s1"]["origin"] == "scheme", N["p1"]
    assert N["s1"]["groups"] == [["s2", "p3"]] and N["s2"]["groups"] == [["p2"]] and N["p3"]["groups"] == [["p4"]]
    assert N["s1"]["text"] == "The action banning single-use plastic bags brings about clean beaches." and N["s1"]["scheme"]
    assert N["s2"]["text"] == "An event plastic bags littering our beaches has occurred."
    w = m["suggestions"]["walton"]
    assert any(x["role"] == "premise" and x["parent"] == "p1" and x["text"] == "Clean beaches is good." for x in w), w
    assert any(x["role"] == "question" and x["text"].startswith("Is it true that") for x in w)
    assert m["matches"]["walton"]["p3"][0]["premise"] == "Event plastic bags littering our beaches causes event lost tourism jobs."
    assert N["p1"]["objections"] == ["p5", "p7"] and m["aside"][0]["text"] == "I grew up by the sea"
    print("test_argtree: all checks passed")


if __name__ == "__main__":
    sys.exit(main())
