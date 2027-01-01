"""Stage 3 experiments (cqpipe/selectors.py) on the made-up MAYOR thread, through `--mode selectors`:
the pool (questions built by code), closeness, judge, assume and debate, several passages per request.
Run:  python3 -m tests.test_selectors"""
import json
import re
import sys
import tempfile
from pathlib import Path

from critical_question_generator import run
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
    if agent in ("assume2", "attacker2", "defender2", "rebutter"):
        calls.append((agent, sorted(cases(prompt))))
        out = {}
        for cid, text in cases(prompt).items():
            if agent == "assume2":
                ids = re.findall(r"\[(T\d+)\] \"", text)
                # first two targets sit in the same branch in the made-up tree? rate all 3 so ties are broken by branch
                out[cid] = {"ratings": [{"target": i, "rating": 3 if k < 3 else 1} for k, i in enumerate(ids)]}
            elif agent == "attacker2":
                ids = re.findall(r"\[(T\d+)\] at ", text)
                out[cid] = {"attacks": [{"target": i, "attack": f"Attack on {i}."} for i in ids[:4]]}   # 4: one too many
            elif agent == "defender2":
                ids = re.findall(r"\[(T\d+)\] on ", text)
                assert len(ids) == 3, ids
                out[cid] = {"worry": ids, "defend": [{"target": ids[0], "reply": "held"}, {"target": ids[1], "reply": "held"}]}
            else:
                ids = re.findall(r"\[(T\d+)\] on ", text)
                assert '(let go, not defended)' in text and 'defence: "held"' in text, text
                out[cid] = {"verdicts": [{"target": ids[0], "stands": False, "why": "answered"},
                                         {"target": ids[1], "stands": True, "why": "not answered"},
                                         {"target": ids[2], "stands": True, "why": "let go"}],
                            "press": [ids[1]]}
        return json.dumps({"cases": out})
    if agent == "debater":
        calls.append((agent, sorted(cases(prompt))))
        out = {}
        for cid, text in cases(prompt).items():
            ids = re.findall(r"\[(T\d+)\] at ", text)
            out[cid] = {"attack": [{"target": ids[0], "why": "a"}, {"target": ids[1], "why": "b"}, {"target": "T99"}],
                        "defend": [{"target": ids[1], "why": "c"}, {"target": ids[2], "why": "d"}]}
        return json.dumps({"cases": out})
    if agent.startswith("game_"):
        calls.append((agent, sorted(cases(prompt)), sample))
        out = {}
        for cid, text in cases(prompt).items():
            if agent == "game_attacker":
                ids = sorted(re.findall(r"\[(T\d+)\] at ", text), key=lambda i: int(i[1:]))
                pick = ids[:3] if sample // 100 == 1 else [ids[0], ids[3], ids[4]]   # round 1 vs later rounds
                out[cid] = {"attacks": [{"target": i, "attack": f"Attack on {i}."} for i in pick]}
            elif agent == "game_defender":
                ids = re.findall(r"\[(T\d+)\] on ", text)
                out[cid] = {"replies": [{"target": ids[0], "move": "fight", "reply": "held"},
                                        {"target": ids[1], "move": "concede", "reply": ""},
                                        {"target": ids[2], "move": "fight", "reply": ""}]}   # empty fight = concede
            else:
                ids = re.findall(r"\[(T\d+)\] on ", text)
                assert 'advocate: "held"' in text and "advocate: (conceded)" in text, text
                out[cid] = {"verdicts": [{"target": ids[0], "damage": 2}, {"target": ids[1], "damage": 0},
                                         {"target": ids[2], "damage": 7}]}   # 7 is not a damage: counted as 1
        return json.dumps({"cases": out})
    if agent in ("judge", "judge2", "assume", "attacker", "defender"):
        calls.append((agent, sorted(cases(prompt))))
        out = {}
        for cid, text in cases(prompt).items():
            if agent in ("judge", "judge2"):
                ids = re.findall(r"\[(T\d+)\] at ", text)
                if agent == "judge2":
                    assert "BURDEN" in prompt and 'question: "Does the centre point' in text, text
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
    calls.clear()
    sys.argv = ["run.py", "--mode", "selectors", "--batch", "2", "--selectors", "judge2"] + base
    run.main(fake=fake)
    assert [c[0] for c in calls] == ["judge2", "judge2"], calls
    j2 = json.loads((tmp / "run" / "TEST_1" / "sel_judge2.json").read_text())
    assert len(j2["picks"]) == 3, j2
    # v2 of (3) and (4): 3 passages, 2 per request -> 2 requests per agent
    calls.clear()
    sys.argv = ["run.py", "--mode", "selectors", "--batch", "2", "--selectors", "assume2", "debate2"] + base
    run.main(fake=fake)
    assert [c[0] for c in calls].count("assume2") == 2 and [c[0] for c in calls].count("rebutter") == 2, calls
    a2 = json.loads((tmp / "run" / "TEST_1" / "sel_assume2.json").read_text())
    assert len(set(a2["picks"])) == 3 and a2["meta"]["taken_for_granted"], a2
    d2 = json.loads((tmp / "run" / "TEST_1" / "sel_debate2.json").read_text())["detail"]
    assert len(d2) == 3, d2                                   # only 3 attacks kept
    assert d2[0]["stands"] and d2[0]["pressed"] and d2[-1]["stands"] is False, d2
    # v3: the repeated game. Round 1, then 2 more: round 1 is kept and not asked again
    calls.clear()
    sys.argv = ["run.py", "--mode", "selectors", "--batch", "2", "--selectors", "game", "--rounds", "1"] + base
    run.main(fake=fake)
    assert [c[0] for c in calls].count("game_attacker") == 2 and [c[0] for c in calls].count("game_judge") == 2, calls
    calls.clear()
    sys.argv[sys.argv.index("--rounds") + 1] = "3"
    run.main(fake=fake)
    assert {c[2] // 100 for c in calls} == {2, 3} and len(calls) == 2 * 3 * 2, calls   # rounds 2 and 3 only
    rds = json.loads((tmp / "run" / "TEST_1" / "game_rounds.json").read_text())
    assert [r["round"] for r in rds] == [1, 2, 3], rds
    x = rds[0]["exchanges"]
    assert [e["move"] for e in x] == ["fight", "concede", "concede"] and x[2]["damage"] is None, x
    ev = json.loads((tmp / "run" / "TEST_1" / "sel_game_ev.json").read_text())
    det = {d["target"]: d for d in ev["detail"]}
    assert det["T1"]["attacked"] == 3 and det["T1"]["fought"] == 3 and det["T1"]["ev"] == 2.0, det
    assert ev["picks"][0] == "T1" and ev["meta"]["rounds"] == 3 and len(set(ev["picks"])) == 3, ev
    fr = json.loads((tmp / "run" / "TEST_1" / "sel_game_freq.json").read_text())
    assert fr["picks"][0] == "T1", fr
    # (6) the debater: one request per 2 passages, three picks from one answer
    calls.clear()
    sys.argv = ["run.py", "--mode", "selectors", "--batch", "2", "--selectors", "debater"] + base
    run.main(fake=fake)
    assert [c[0] for c in calls] == ["debater", "debater"], calls
    ids = [p["target"] for p in json.loads((tmp / "run" / "TEST_1" / "sel_pool.json").read_text())["pool"]]
    db = {n: json.loads((tmp / "run" / "TEST_1" / f"sel_{n}.json").read_text()) for n in ("debater", "debater_attack", "debater_defend")}
    assert db["debater"]["picks"][0] == ids[1] and db["debater"]["meta"]["both"] == [ids[1]], db["debater"]   # named by both
    assert db["debater_attack"]["picks"][:2] == ids[:2] and db["debater_defend"]["picks"][:2] == ids[1:3], db
    assert all(len(set(r["picks"])) == 3 for r in db.values()), db
    calls.clear()
    run.main(fake=fake)
    assert calls == [], calls                       # reused, no requests
    print("selectors tests passed")


if __name__ == "__main__":
    main()
