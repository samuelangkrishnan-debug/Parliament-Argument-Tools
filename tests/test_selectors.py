"""Stage 3 experiments (cqpipe/selectors.py) on the made-up MAYOR thread, through `--mode selectors`:
the pool (questions built by code), closeness, judge, assume and debate, several passages per request.
Run:  python3 -m tests.test_selectors"""
import json
import re
import sys
import tempfile
from pathlib import Path

import run
from tests import test_targets as s2

calls = []


def cases(prompt):
    """{case id: that case's text} from a batched prompt."""
    parts = re.split(r"=== CASE (\S+) ===", prompt)
    return {parts[i]: parts[i + 1] for i in range(1, len(parts) - 1, 2)}


def fake(system, prompt, sample):
    agent = re.match(r"\[agent:(\w+)\]", system).group(1)
    if agent == "pooled":
        calls.append((agent, sorted(cases(prompt))))
        out = {cid: {"questions": [{"target": i, "framing": "f", "question": f"Does the centre point {i} hold?"}
                                   for i in re.findall(r"\[(T\d+)\] (?:NEEDED|STATED)", text)[1:]]}   # first one left out
               for cid, text in cases(prompt).items()}
        return json.dumps({"cases": out})
    if agent in ("judge", "assume", "attacker", "defender"):
        calls.append((agent, sorted(cases(prompt))))
        out = {}
        for cid, text in cases(prompt).items():
            if agent == "judge":
                ids = re.findall(r"\[(T\d+)\] at ", text)
                out[cid] = {"ratings": [{"target": i, "importance": 2, "contestable": 2} for i in ids],
                            "picks": list(reversed(ids))[:3]}
            elif agent == "assume":
                ids = re.findall(r"\[(T\d+)\] \"", text)
                out[cid] = {"ratings": [{"target": i, "rating": 1 if k == 0 else 3} for k, i in enumerate(ids)]}
            elif agent == "attacker":
                ids = re.findall(r"\[(T\d+)\] at ", text)
                out[cid] = {"attacks": [{"target": i, "attack": f"Attack on {i}."} for i in ids[:2]]
                                       + [{"target": "T99", "attack": "not a target"}]}
            else:
                ids = re.findall(r"\[(T\d+)\] on ", text)
                out[cid] = {"replies": [{"target": ids[0], "matters": "yes", "defence": "common ground", "reply": "r"},
                                        {"target": ids[1], "matters": "yes", "defence": "needs evidence", "reply": "r"}],
                            "focus": [ids[1]]}
        if agent == "judge" and "TEST_2" in out and len(out) > 1:
            del out["TEST_2"]                     # one case left unanswered: asked again on its own
        return json.dumps({"cases": out})
    return s2.fake(system, prompt, sample)


def main():
    tmp = Path(tempfile.mkdtemp())
    data = tmp / "data.json"
    data.write_text(json.dumps({f"TEST_{i}": {**s2.s1.ITEM, "intervention_id": f"TEST_{i}"} for i in (1, 2, 3)}))
    base = ["--data", str(data), "--run", str(tmp / "run"), "--cache", str(tmp / "cache"), "--provider", "x", "--model", "x"]
    sys.argv = ["run.py", "--mode", "targets", "--workers", "1"] + base   # identical passages share cache files
    run.main(fake=s2.fake)
    sys.argv = ["run.py", "--mode", "selectors", "--batch", "2"] + base
    calls.clear()
    run.main(fake=fake)
    # 3 passages, 2 per request: judge 2 (+1 for the case it skipped), assume 2, attacker 2, defender 2
    count = {a: sum(1 for c in calls if c[0] == a) for a in ("judge", "assume", "attacker", "defender")}
    assert count == {"judge": 3, "assume": 2, "attacker": 2, "defender": 2}, calls
    assert ("judge", ["TEST_2"]) in calls, calls

    for pid in ("TEST_1", "TEST_2", "TEST_3"):
        pdir = tmp / "run" / pid
        pool = json.loads((pdir / "sel_pool.json").read_text())["pool"]
        ids = [p["target"] for p in pool]
        assert len(ids) >= 3 and all(p["question"].endswith("?") for p in pool), pool
        sel = {n: json.loads((pdir / f"sel_{n}.json").read_text()) for n in ("closeness", "judge", "assume", "debate")}
        for n, r in sel.items():
            assert len(r["picks"]) == 3 and len(set(r["picks"])) == 3 and set(r["picks"]) <= set(ids), (pid, n, r["picks"])
        assert sel["judge"]["picks"] == list(reversed(ids))[:3], sel["judge"]
        assert ids[0] in sel["assume"]["meta"]["taken_for_granted"], sel["assume"]
        d = sel["debate"]["detail"]
        assert d[0]["defence"] == "needs evidence" and d[0]["focus"] and d[1]["defence"] == "common ground", d
        assert "T99" not in [x["target"] for x in d]
    calls.clear()
    run.main(fake=fake)                            # everything reused: no requests
    assert calls == [], calls
    # fix A: the writer's questions for every pool target, 2 passages per request
    sys.argv = ["run.py", "--mode", "selectors", "--batch", "2", "--selectors", "written"] + base
    run.main(fake=fake)
    assert [c[0] for c in calls] == ["pooled", "pooled"], calls
    w = json.loads((tmp / "run" / "TEST_1" / "sel_pool_written.json").read_text())["pool"]
    assert not w[0]["written"] and w[0]["question"].startswith(("Is it true", "Could it be", "Is there evidence")), w[0]
    assert all(x["written"] and x["question"].startswith("Does the centre point") for x in w[1:]), w
    print("selectors tests passed")


if __name__ == "__main__":
    main()
