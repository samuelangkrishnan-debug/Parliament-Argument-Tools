"""argmap end to end on a made-up speech with a scripted model. Run: python3 -m tests.test_argmap"""
import copy
import json
import re
import tempfile
from pathlib import Path

from argument_map import audit, run
from argument_map.build import check_tree, claim_problems, stem
from argument_map.text import numbered_lists, sentences

SPEECH = ("MEMBER: The harbour levy should be scrapped, for two reasons: First, it may be driving boats to Easton. "
          "Forty boats left last year. Second, why should fishers pay for a wall that only protects hotels? "
          "The Minister says the money is needed. But Mr. Hale found the fund has never been spent. Thank you.")
SAID = lambda claim, frm, **k: {"claim": claim, "from": frm, **k}
GOOD = {"claim": "The harbour levy should be scrapped", "from": [1], "left_out": [{"n": 6, "why": "thanks"}], "support": [
    {"step": "result", "together": [SAID("The levy may be driving boats to Easton", [1], support=[
        {"step": "sign", "together": [SAID("Forty boats left last year", [2], basis="figure")]}])]},
    {"step": "rule", "together": [SAID("Fishers should not pay for a wall that only protects hotels", [3], basis="principle")]}],
    "objections": [SAID("The money from the levy is needed", [4], answers=[
        {"step": "source", "together": [SAID("The fund has never been spent", [5], basis="source")]}])]}
BAD = {"claim": "The harbour levy should be scrapped", "from": [1], "support": [
    {"step": "result", "together": [SAID("The levy is always driving 50 boats to Easton", [1], support=[
        {"step": "rule", "together": [SAID("Why should fishers pay for a wall?", [3])]}])]},
    {"step": "guess", "together": [SAID("The Minister merely claims the money is needed", [4])]}]}


def fake(system, prompt, sample):
    retry = "previous answer had these problems" in prompt
    if "[agent:build]" in system:
        assert '3. "Second, why should fishers pay' in prompt
        return json.dumps(copy.deepcopy(GOOD if retry else BAD))
    W = {t: i for i, t in re.findall(r'^(W\d+)\. "(.*?)"  \(from', prompt, re.M)}
    links = re.findall(r'^(K\d+)\. A: "(.*?)"', prompt, re.M)
    word = [{"id": i, "answer": "implies" if t.startswith("Fishers") else "says"} for t, i in W.items() if not t.startswith(("The fund", "Forty"))]
    word.append({"id": W["The fund has never been spent"], "answer": "beyond", "fix": "Mr. Hale found the fund has never been spent"})
    word.append({"id": W["Forty boats left last year"], "answer": "beyond", "fix": "All the boats left because of the levy"})   # a bad fix
    return json.dumps({"wording": word, "links": [{"id": i, "answer": "unsure" if a.startswith("The levy may") else "yes"} for i, a in links],
                       "left": [{"id": "S1", "answer": "no"}]})


def main():
    who, s = sentences(SPEECH)
    assert who == "MEMBER" and len(s) == 6 and "Mr. Hale" in s[4]["text"] and numbered_lists(s) == [[1, 3]], s
    assert all(" ".join(SPEECH[x["span"][0]:x["span"][1]].split()) == x["text"] for x in s)
    assert stem("inflates") == stem("inflated") and stem("businesses") == stem("business") and stem("policies") == stem("policy")

    # what code refuses, and what it lets through
    P = lambda c, src: claim_problems(c, src, SPEECH)
    assert P("Fishers should not lose out because hotels want a wall", s[2]["text"]) == []          # one claim, not claim + reason
    assert any("stronger" in x for x in P("The levy always drives boats away", s[0]["text"]))
    assert any("number" in x for x in P("Sixty or 60 boats left", s[1]["text"]))
    assert any("joins" in x for x in P("The levy should go because boats left", s[0]["text"]))
    bad = " | ".join(check_tree(copy.deepcopy(BAD), s))
    for want in ("is a question", "number", "merely", '"step" must be', "sentences 2, 5, 6 are neither", "first, second"):
        assert want in bad, (want, bad)
    assert check_tree(copy.deepcopy(GOOD), s) == [], check_tree(copy.deepcopy(GOOD), s)

    tmp = Path(tempfile.mkdtemp())
    (tmp / "d.json").write_text(json.dumps([{"intervention_id": "T", "intervention": SPEECH}]))
    page = run.main(["--data", str(tmp / "d.json"), "--ids", "T", "--out", str(tmp / "o"), "--cache", str(tmp / "c"), "--no-open"], fake=fake)[0]
    m = json.loads((page.parent / "map.json").read_text())
    N = {n["claim"]: n for n in m["nodes"].values()}
    assert m["meta"]["requests"] == 3 and m["meta"]["unresolved"] == [], m["meta"]
    assert [g["kind"] for g in m["nodes"]["n1"]["groups"]] == ["reason", "reason", "objection"]
    assert N["Fishers should not pay for a wall that only protects hotels"]["how"] == "implies"
    assert N["Mr. Hale found the fund has never been spent"]["how"] == "corrected"                    # the checker's correction goes in
    assert N["Forty boats left last year."]["how"] == "quoted"                                        # a bad correction does not: their own words
    assert N["The levy may be driving boats to Easton"]["groups"][0]["check"] == "unsure"
    assert {x for n in N.values() for x in n["from"]} | {x["n"] for x in m["left_out"]} == {1, 2, 3, 4, 5, 6}   # no sentence is lost
    html = page.read_text()
    assert "/*MAP*/null" not in html and "https://" not in html and "Easton" in html
    run.main(["--data", str(tmp / "d.json"), "--ids", "T", "--out", str(tmp / "o"), "--page-only", "--no-open"])

    r = audit.main(["names", "--data", str(tmp / "d.json"), "--id", "T", "--swap", "Easton=Weston", "--out", str(tmp / "a"), "--cache", str(tmp / "c")], fake=fake)
    assert r["moved"] == []
    b = copy.deepcopy(m)                                   # move one sentence: the audit must notice
    n = next(n for n in b["nodes"].values() if n["from"] == [2])
    n["parent"] = next(x["id"] for x in b["nodes"].values() if x["from"] == [3])
    assert audit.compare(m, b)["moved"] == [2]
    print("test_argmap: all checks passed")


if __name__ == "__main__":
    main()
