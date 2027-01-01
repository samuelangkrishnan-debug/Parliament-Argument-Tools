"""Stage 3 of Sam's pipeline (clarifications, then critical analysis, each by closeness, one per spot;
benchmark 3 = unclear conclusion, then critical analysis), on the made-up reply thread from test_structuring.
Run:  python3 -m tests.test_selection"""
import json
import sys
import tempfile
from pathlib import Path

from critical_question_generator import run
from critical_question_generator.agents import load_agents
from critical_question_generator.selection import rank, run_selection, shares
from critical_question_generator.structuring import run_structuring
from critical_question_generator.targets import run_targets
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
    # the benchmark's 3: no unclear conclusion here, so the closest gaps (stated claims included, change 28)
    assert [t["at"] for t in out["chosen"]] == ["1.1", "1.2", "1.3"], [t["at"] for t in out["chosen"]]
    assert [(t["type"], t["at"]) for t in out["clarify"]] == [("unclear term", "1.1.1")], out["clarify"]
    assert [t["at"] for t in out["critique"]] == ["1.1", "1.2", "1.3", "1.4", "1.3.1", "1.1.1", "1.1.2", "1.1.1.1"], \
        [t["at"] for t in out["critique"]]
    last = out["ranking"][-1]
    assert last["at"] == "point 6" and last["skip"] == "not in the main argument", last
    text = (pdir / "s3_chosen.txt").read_text()
    for part in ("BENCHMARK (3)", "CLARIFICATIONS", "CRITICAL ANALYSIS", "FULL RANKING", "reading 1:"):
        assert part in text, (part, text)
    print(text)

    def t(at, typ, tree="1"):
        return {"at": at, "type": typ, "text": at, "tree": tree}
    trees = [{"id": "1", "main": True, "requirements": [{"id": "1.1", "requirements": []}, {"id": "1.2", "requirements": []}]},
             {"id": "2", "main": False, "requirements": [{"id": "2.1", "requirements": []}]}]
    r = rank([t("2.1", "dangling end", "2"), t("1.1", "unclear term"), t("1.1", "unclear term"),
              t("1.1", "dangling end"), t("1.2", "dangling end"), t("1", "unstated conclusion")], trees)
    assert [x["at"] for x in r["clarify"]] == ["1.1"]                                  # one per spot
    assert [x["at"] for x in r["chosen"]] == ["1.1", "1.2"] and all(x["type"] == "dangling end" for x in r["chosen"])
    why = {(x["at"], x["type"], x.get("skip")) for x in r["ranking"] if x.get("skip")}
    assert ("2.1", "dangling end", "not in the main argument") in why, why             # side claims left out
    assert ("1", "unstated conclusion", "unstated conclusions are not picked") in why, why
    r2 = rank([t("1.1", "unclear term"), t("1.2", "dangling end"), t("1", "unclear conclusion")], trees)
    assert [x["type"] for x in r2["chosen"]] == ["unclear conclusion", "dangling end"], r2["chosen"]   # unclear argument first

    data = tmp / "data.json"
    data.write_text(json.dumps({"TEST_1": s1.ITEM}))
    sys.argv = ["run.py", "--data", str(data), "--mode", "select", "--run", str(tmp / "run"),
                "--cache", str(tmp / "cache2"), "--provider", "x", "--model", "x"]
    run.main(fake=s2.fake)
    assert (tmp / "run" / "TEST_1" / "s3_chosen.json").exists()
    print("\nselection tests passed")


if __name__ == "__main__":
    main()
