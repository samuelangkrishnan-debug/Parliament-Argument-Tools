"""Stage 2 of Sam's pipeline (deciding what to question), with a scripted splitter and a stand-in
for the NLI model. Stage 1 runs first on the made-up passage from test_structuring.
Run:  python3 -m tests.test_evaluation"""
import json
import sys
import tempfile
from pathlib import Path

import run
from cqpipe.agents import load_agents
from cqpipe.checks import similarity
from cqpipe.evaluation import NLIChecker, importance, mask_names, run_evaluation, strengths
from cqpipe.structuring import run_structuring
from tests import test_structuring as s1


class FakeNLI(NLIChecker):
    """Stand-in for the NLI model: 'implies' = how much the words overlap."""
    name = "nli"

    def __init__(self):
        self.seen = []

    def entail(self, pairs):
        self.seen.extend(pairs)
        out = []
        for p, h in pairs:
            sim = similarity(p, h)
            out.append(0.95 if sim >= 0.6 else 0.48 if sim >= 0.3 else 0.05)   # 0.48: "partly", not "same"
        return out


SPLITS = {
    # statement keyword -> premises the splitter returns on every run
    "Cars should be banned": [
        {"text": "Pollution in the centre is dangerous", "type": "factual"},                 # answered (point 2)
        {"text": "Banning cars in the centre would cut the pollution there", "type": "prediction"},  # partly
        {"text": "Cleaner air in the centre matters more than easy driving", "type": "value"},     # value choice
    ],
    "Pollution in the centre is dangerous": [
        {"text": "The measured pollution level is above the safe limit", "type": "factual"},
    ],
    "cut the pollution": [   # level 2: the partly-answered premise split again
        {"text": "Cars produce most of the pollution in the centre", "type": "factual"},
        {"text": "Banned car trips will not be replaced by other polluting traffic", "type": "prediction"},
    ],
}


def splitter_reply(prompt, sample):
    assert "MAYOR" not in prompt and "RESIDENT" not in prompt, "speaker names must be masked"
    out = []
    for line in prompt.split("\n"):
        if line[:1] == "S" and ". " in line:
            sid, rest = line.split(". ", 1)
            stmt = rest.split(" (supports:")[0]
            prem = []
            for key, ps in SPLITS.items():
                if key.lower() in stmt.lower():
                    prem = list(ps)
                    break
            if sample == 2:                                   # run 3 adds a one-off premise: must be dropped
                prem = prem + [{"text": "Zebra crossings are painted white", "type": "factual"}]
            out.append({"id": sid, "premises": prem})
    return json.dumps({"splits": out})


def fake(system, prompt, sample):
    if "[agent:splitter]" in system:
        return splitter_reply(prompt, sample % 100)
    return s1.fake(system, prompt, sample)


def main():
    tmp = Path(tempfile.mkdtemp())
    agents = load_agents({"default": {"provider": "x", "model": "x"}}, str(tmp / "cache"), fake=fake)
    pdir = tmp / "TEST_1"
    run_structuring(s1.ITEM, pdir, agents)
    trees = json.loads((pdir / "s1_trees.json").read_text())["trees"]

    # importance: the claim is 1.0; its sole branch's link takes all of its support with it
    imp = importance(trees, trees[0])
    assert imp["1"] == 1.0 and imp["1.1b"] == 1.0, imp
    assert 0 < imp["1.1a.1a"] < imp["1.1a"] <= 1.0, imp
    s = strengths(trees)
    assert s["2"] < 0.5 + 1e-9, s                      # RESIDENT's counter is attacked by MAYOR's reply
    assert mask_names("Mayor says the RESIDENT is wrong", {"MAYOR": "Speaker A", "RESIDENT": "Speaker B"}) \
        == "Speaker A says the Speaker B is wrong"

    checker = FakeNLI()
    out = run_evaluation(s1.ITEM, pdir, agents, checker)
    texts = [t["text"] for t in out["targets"]]
    kinds = {t["text"]: t["kind"] for t in out["targets"]}

    assert not any("Zebra" in t for t in texts), "a premise from only 1 of 3 runs must be dropped"
    assert not any("Zebra" in r["text"] for r in out["requirements"])
    assert kinds.get("Cleaner air in the centre matters more than easy driving") == "value choice", kinds
    assert "Pollution in the centre is dangerous" not in [r["text"] for r in out["requirements"]
                                                           if r["status"] != "answered"], "point 2 answers it"
    cut = next(r for r in out["requirements"] if r["text"].startswith("Banning cars in the centre"))
    assert cut["status"] == "partly" and cut.get("split_further"), cut
    assert kinds.get("Banned car trips will not be replaced by other polluting traffic") == "missing requirement", kinds
    assert kinds.get("Cars produce most of the pollution in the centre") == "partly answered", kinds   # at depth limit
    assert "Banning cars in the centre would cut the pollution there" not in texts, "replaced by its parts"
    assert any(t["kind"] == "unstated link" for t in out["targets"])
    assert all(t["importance"] >= u["importance"] for t, u in zip(out["targets"], out["targets"][1:]))
    assert not any(t["where"].startswith("2") for t in out["targets"]), "the RESIDENT's tree gets no questions"
    print((pdir / "s2_nli_targets.txt").read_text())

    # through run.py --mode evaluate (Stage 1 runs first because there are no trees yet)
    data = tmp / "data.json"
    data.write_text(json.dumps({"TEST_1": s1.ITEM}))
    sys.argv = ["run.py", "--data", str(data), "--mode", "evaluate", "--run", str(tmp / "run"),
                "--cache", str(tmp / "cache2"), "--provider", "x", "--model", "x"]
    run.main(fake=fake, checker=FakeNLI())
    assert (tmp / "run" / "TEST_1" / "s2_nli_targets.json").exists()
    print("\nevaluation tests passed")


if __name__ == "__main__":
    main()
