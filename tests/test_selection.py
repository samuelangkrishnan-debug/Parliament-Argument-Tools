"""Stage 3 of Sam's pipeline (choosing the targets: main argument only, unclear terms first, then
closeness, one per spot, no filter), on the made-up reply thread from test_structuring.
Run:  python3 -m tests.test_selection"""
import json
import sys
import tempfile
from pathlib import Path

import run
from cqpipe.agents import load_agents
from cqpipe.selection import rank, run_selection, shares
from cqpipe.structuring import run_structuring
from cqpipe.targets import run_targets
from tests import test_structuring as s1
from tests import test_targets as s2


def main():
    tmp = Path(tempfile.mkdtemp())
    agents = load_agents({"default": {"provider": "x", "model": "x"}}, str(tmp / "cache"), fake=s2.fake)
    pdir = tmp / "TEST_1"
    run_structuring(s1.ITEM, pdir, agents)
    run_targets(s1.ITEM, pdir, agents)

    trees = json.loads((pdir / "s1_trees.json").read_text())["trees"]
    sh = shares(trees)
    assert sh["1"] == 1.0 and sh["1.1"] == 0.25 and sh["1.1.1"] == 0.125 and sh["1.1.1.1"] == 0.125, sh
    assert sh["1.3.1"] == 0.25, sh                                  # an only child carries its parent's share

    out = run_selection(s1.ITEM, pdir)
    # the unclear term first (even though it is deeper), then the closest dangling ends
    assert [(t["type"], t["at"]) for t in out["chosen"]] == [("unclear term", "1.1.1"), ("dangling end", "1.2"),
                                                              ("dangling end", "1.4")], out["chosen"]
    last = out["ranking"][-1]
    assert last["at"] == "point 6" and last["skip"] == "not in the main argument", last
    text = (pdir / "s3_chosen.txt").read_text()
    assert "CHOSEN for MAYOR" in text and "FULL RANKING" in text and "reading 1:" in text, text
    print(text)

    def t(at, typ, tree="1"):
        return {"at": at, "type": typ, "text": at, "tree": tree}
    trees = [{"id": "1", "main": True, "requirements": [{"id": "1.1", "requirements": []}, {"id": "1.2", "requirements": []}]},
             {"id": "2", "main": False, "requirements": [{"id": "2.1", "requirements": []}]}]
    r = rank([t("2.1", "unclear term", "2"), t("1.1", "unclear term"), t("1.1", "unclear term"),
              t("1.1", "dangling end"), t("1.2", "dangling end"), t("1", "unstated conclusion")], trees)
    picked = [(x["at"], x["type"]) for x in r if x.get("chosen")]
    assert picked == [("1.1", "unclear term"), ("1.2", "dangling end")], picked      # one per spot
    r2 = rank([t("1.1", "unclear term"), t("1.2", "dangling end"), t("1", "unclear conclusion")], trees)
    assert [x["type"] for x in r2 if x.get("chosen")] == ["unclear conclusion", "unclear term", "dangling end"]
    why = {(x["at"], x["type"], x.get("skip")) for x in r if x.get("skip")}
    assert ("2.1", "unclear term", "not in the main argument") in why, why           # side claims left out
    assert ("1", "unstated conclusion", "unstated conclusions are not picked") in why, why

    data = tmp / "data.json"
    data.write_text(json.dumps({"TEST_1": s1.ITEM}))
    sys.argv = ["run.py", "--data", str(data), "--mode", "select", "--run", str(tmp / "run"),
                "--cache", str(tmp / "cache2"), "--provider", "x", "--model", "x"]
    run.main(fake=s2.fake)
    assert (tmp / "run" / "TEST_1" / "s3_chosen.json").exists()
    print("\nselection tests passed")


if __name__ == "__main__":
    main()
