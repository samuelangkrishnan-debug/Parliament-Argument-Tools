"""Stage 3 experiments: interchangeable selectors (Sam, 12 Dec).

Every selector gets the same POOL (the critical-analysis targets in the main argument, one per spot)
and returns the 3 it would ask about, best first. They are compared by experiments/select_eval.py on
questions written once for the whole pool, so the only difference between them is the choice.

  closeness  the original Stage 3: split-down share (closeness to the claim), no model.
  judge      (1) one zero-shot call rates every target on importance and contestability and picks 3.
  assume     (3) the original closeness ranking, plus one call rating how contestable each target is
             (1 = taken for granted by practically everyone); score = share x contestability.
  debate     (4) a critic attacks up to 5 targets, the speaker's honest defender answers each
             (does it matter? common ground / needs evidence / concede?) and names where it would
             focus; the clash points that matter and can't be answered from common ground win.
  (2) classifiers (Kanadan's ModernBERT-CritiQ, our own) score the written questions; they need
      torch and run in experiments/classifier_select.py on Sam's machine.

Each writes sel_<name>.json in the passage folder: {"picks": [...], "detail": ..., "meta": ...}.

To save requests (the daily limit counts requests, not tokens), each model call handles BATCH passages
at once ("cases", keyed by passage id), and the pool's questions are built by code from the targets
("Is it true that ...?" or "Is there evidence that ...?"; a counter-case requirement is asked about itself, change 33) instead of
by the writer: every selector is scored on the same questions, so the comparison stays fair. About 28
requests for 28 passages: judge 7, assume 7, debate 14.
"""

from __future__ import annotations

import json
import random
import time
from pathlib import Path

from concurrent.futures import ThreadPoolExecutor

from .selection import CRITIQUE, depth, shares
from .structuring import outline
from .checks import check_question
from .writer import LABEL, describe, leading

N = 3


# ------------------------------------------------------------------ the pool

def load(pdir: Path) -> dict:
    s1 = json.loads((pdir / "s1_trees.json").read_text())
    s2 = json.loads((pdir / "s2_targets.json").read_text())
    points = json.loads((pdir / "s1_points.json").read_text())["points"]
    main = next((t for t in s1["trees"] if t.get("main")), s1["trees"][0] if s1["trees"] else None)
    sh = shares(s1["trees"])
    pool, spots = [], set()
    for order, t in enumerate(s2["targets"]):
        if main is None or t.get("tree") != main["id"] or t["type"] not in CRITIQUE or t["at"] in spots:
            continue
        spots.add(t["at"])
        pool.append({**t, "share": round(sh.get(t["at"], 0.0), 4), "depth": depth(t["at"]), "order": order})
    return {"s1": s1, "s2": s2, "points": points, "main": main, "pool": pool,
            "speaker": s2["meta"]["speaker"], "claim": main["claim"]["text"] if main else "",
            "outline": outline([main], points) if main else ""}


def line(t: dict, question: str | None = None) -> str:
    kind = f" ({t['kind']})" if t.get("kind") else ""
    out = [f'[{t["id"]}] at {t["at"]}, {LABEL.get(t["type"], t["type"])}{kind}, share {t["share"]:.0%}: "{t["text"]}"']
    if t.get("rules_out"):
        out.append(f'     the possibility it rules out: "{t["rules_out"]}"')
    chain = (t.get("context") or {}).get("needed_for") or []
    if chain:
        out.append("     needed for: " + " <- ".join(f'{n["id"]} "{n["text"]}"' for n in chain))
    if question:
        out.append(f'     question: "{question}"')
    return "\n".join(out)


def closeness_order(pool: list[dict]) -> list[dict]:
    return sorted(pool, key=lambda t: (-t["share"], t["depth"], t["order"]))


def fill(picks: list[str], pool: list[dict]) -> list[str]:
    """Top up to 3 (or the pool size) from the closeness order, never repeating."""
    out = [p for i, p in enumerate(picks) if p not in picks[:i]]
    for t in closeness_order(pool):
        if len(out) >= min(N, len(pool)):
            break
        if t["id"] not in out:
            out.append(t["id"])
    return out[:N]


def _ids(pool):
    return {t["id"] for t in pool}


# ------------------------------------------------------------------ pool questions (code, no request)

def templated(t: dict) -> str:
    if t["type"] in ("not broken down", "stated claim"):
        return f"Is there evidence that {t['text'].rstrip('.')}?"
    return f"Is it true that {t['text'].rstrip('.')}?"


def write_pool(pdir: Path, ctx: dict) -> dict:
    f = pdir / "sel_pool.json"
    if f.exists():
        return json.loads(f.read_text())
    out = {"pool": [{"target": t["id"], "at": t["at"], "type": t["type"], "kind": t.get("kind"), "text": t["text"],
                     "share": t["share"], "question": templated(t)} for t in ctx["pool"]],
           "meta": {"questions": "built by code from the targets (no writer call)",
                    "time": time.strftime("%Y-%m-%d %H:%M:%S")}}
    f.write_text(json.dumps(out, indent=2, ensure_ascii=False))
    return out


# ------------------------------------------------------------------ one case in a batched prompt

def case_block(pid: str, item: dict, ctx: dict, targets: bool = True, attacks: list | None = None,
               plain: bool = False, questions: dict | None = None, replies: dict | None = None) -> str:
    out = [f"=== CASE {pid} ===", "Passage:", "<<<", item["intervention"], ">>>"]
    if plain:   # assume: only the passage and the bare targets
        out += [f"{ctx['speaker']}'s argument needs:"] + [f'[{t["id"]}] "{t["text"]}"' for t in ctx["pool"]]
        return "\n".join(out)
    out += [f'{ctx["speaker"]}\'s main claim: "{ctx["claim"]}"', "Map:", ctx["outline"]]
    if targets:
        out += ["Targets:"] + [line(t, (questions or {}).get(t["id"])) for t in ctx["pool"]]
    if attacks is not None:
        by = {t["id"]: t for t in ctx["pool"]}
        if replies is None:
            out += ["The critic's attacks:"] + [f'[{a["target"]}] on "{by[a["target"]]["text"]}": {a["attack"]}' for a in attacks]
        else:   # rebuttal: each attack with the defender's reply, or "let go"
            out += ["Your attacks and the defence:"] + [
                f'[{a["target"]}] on "{by[a["target"]]["text"]}": {a["attack"]}\n     defence: '
                + (f'"{replies[a["target"]]}"' if a["target"] in replies else "(let go, not defended)") for a in attacks]
    return "\n".join(out)


def ask(agent, log_dir: Path, label: str, blocks: dict[str, str], sample: int = 0) -> dict:
    """One request for several cases. Returns {case id: entry} for the cases answered.
    sample: a different number gets a fresh answer instead of the cached one (the game's rounds)."""
    raw = agent.run(log_dir, label, sample=sample, cases="\n\n".join(blocks.values()))
    got = raw.get("cases") if isinstance(raw, dict) else None
    if isinstance(got, list):   # tolerate [{"case": id, ...}]
        got = {str(x.get("case")): x for x in got if isinstance(x, dict)}
    return {k: v for k, v in (got or {}).items() if k in blocks and isinstance(v, dict)}


def batched(agent, log_dir: Path, name: str, blocks: dict[str, str], batch: int, workers: int = 4,
            sample: int = 0) -> dict:
    """All cases, BATCH per request, in parallel; one more request for any case left unanswered."""
    ids = list(blocks)
    chunks = [ids[i:i + batch] for i in range(0, len(ids), batch)]
    out: dict = {}

    def go(args):
        k, chunk, tag = args
        return ask(agent, log_dir, f"{name}_{tag}{k + 1}", {i: blocks[i] for i in chunk}, sample)

    with ThreadPoolExecutor(max_workers=workers) as ex:
        for r in ex.map(go, [(k, c, "") for k, c in enumerate(chunks)]):
            out.update(r)
    missing = [i for i in ids if i not in out]
    if missing:
        for k, c in enumerate([missing[i:i + batch] for i in range(0, len(missing), batch)]):
            out.update(go((k, c, "again")))
    return out


# ------------------------------------------------------------------ scoring each selector's answer

def picks_judge(entry: dict, ctx: dict) -> dict:
    ids = _ids(ctx["pool"])
    picks = [p for p in (entry or {}).get("picks") or [] if p in ids]
    return {"picks": fill(picks, ctx["pool"]), "detail": {"ratings": (entry or {}).get("ratings")},
            "meta": {"answered": bool(entry), "filled": len(set(picks)) < min(N, len(ctx["pool"]))}}


WEIGHT = {1: 0.0, 2: 0.5, 3: 1.0}


def picks_assume(entry: dict, ctx: dict) -> dict:
    rating = {x.get("target"): x.get("rating") for x in (entry or {}).get("ratings") or [] if isinstance(x, dict)}
    rows = []
    for t in ctx["pool"]:
        r = rating.get(t["id"]) if rating.get(t["id"]) in (1, 2, 3) else 2   # unrated: middle
        rows.append({"target": t["id"], "rating": r, "share": t["share"], "score": round(t["share"] * WEIGHT[r], 4),
                     "depth": t["depth"], "order": t["order"]})
    rows.sort(key=lambda x: (-x["score"], -x["rating"], x["depth"], x["order"]))
    return {"picks": fill([x["target"] for x in rows if x["score"] > 0][:N], ctx["pool"]), "detail": rows,
            "meta": {"answered": bool(entry), "taken_for_granted": [x["target"] for x in rows if x["rating"] == 1]}}


MATTERS = {"yes": 1.0, "partly": 0.6, "no": 0.1}
DEFENCE = {"common ground": 0.15, "needs evidence": 1.0, "concede": 1.0}


def attacks_of(entry: dict, ctx: dict) -> list[dict]:
    ids, out, seen = _ids(ctx["pool"]), [], set()
    for x in (entry or {}).get("attacks") or []:
        if isinstance(x, dict) and x.get("target") in ids and x["target"] not in seen:
            seen.add(x["target"])
            out.append({"target": x["target"], "attack": str(x.get("attack", "")).strip()})
    return out[:5]


def picks_debate(attacks: list[dict], entry: dict, ctx: dict) -> dict:
    by = {t["id"]: t for t in ctx["pool"]}
    replies = {x.get("target"): x for x in (entry or {}).get("replies") or [] if isinstance(x, dict)}
    focus = [f for f in (entry or {}).get("focus") or [] if f in by]
    rows = []
    for k, a in enumerate(attacks):
        rep = replies.get(a["target"], {})
        score = MATTERS.get(rep.get("matters"), 0.6) * DEFENCE.get(rep.get("defence"), 1.0)
        score += 0.25 * (a["target"] in focus) + 0.02 * (len(attacks) - k)
        rows.append({"target": a["target"], "attack": a["attack"], "matters": rep.get("matters"),
                     "defence": rep.get("defence"), "reply": rep.get("reply"), "focus": a["target"] in focus,
                     "score": round(score, 3), "share": by[a["target"]]["share"]})
    rows.sort(key=lambda x: (-x["score"], -x["share"]))
    return {"picks": fill([x["target"] for x in rows], ctx["pool"]), "detail": rows,
            "meta": {"attacked": len(attacks), "defended": bool(entry)}}


# ------------------------------------------------------------------ real questions for the whole pool (fix A)

def write_pool_questions(its: dict, ctxs: dict, run_dir: Path, agents: dict, batch: int) -> None:
    """The Stage 4 writer's questions for every pool target ("pooled" agent: several passages per request,
    no retry). Code checks each one (a problem is noted, the question kept); a target left without a
    question keeps its code-built one. Writes sel_pool_written.json in the same shape as sel_pool.json."""
    todo = [p for p in ctxs if not (run_dir / p / "sel_pool_written.json").exists()]
    if not todo:
        return
    blocks = {p: "\n".join([f"=== CASE {p} ===", "Passage:", "<<<", its[p]["intervention"], ">>>",
                            f"Speaker: {ctxs[p]['speaker']}", f'Main argument: "{ctxs[p]["claim"]}"', "Targets:"]
                           + [describe(t) for t in ctxs[p]["pool"]]) for p in todo}
    got = batched(agents["pooled"], run_dir / "_selector_logs", "pooled", blocks, batch)
    for pid in todo:
        ctx, passage = ctxs[pid], its[pid]["intervention"]
        written = {q.get("target"): q for q in (got.get(pid) or {}).get("questions") or [] if isinstance(q, dict)}
        rows = []
        for t in ctx["pool"]:
            q = str((written.get(t["id"]) or {}).get("question", "")).strip()
            allowed = " ".join([passage, t.get("text", ""), t.get("rules_out", "")])
            problems = (check_question(q, allowed, (ctx["speaker"],)) + leading(q)) if q else ["not written"]
            rows.append({"target": t["id"], "at": t["at"], "type": t["type"], "kind": t.get("kind"), "text": t["text"],
                         "share": t["share"], "question": q or templated(t), "written": bool(q), "problems": problems})
        (run_dir / pid / "sel_pool_written.json").write_text(json.dumps(
            {"pool": rows, "meta": {"questions": "Stage 4 writer (pooled), low thinking, no retry",
                                    "time": time.strftime("%Y-%m-%d %H:%M:%S")}}, indent=2, ensure_ascii=False))


# ------------------------------------------------------------------ v2 of (3) and (4) (Sam, 18 Dec)

def branch(at: str) -> str:
    """The top-level branch a target sits in (1.2.3.1 -> 1.2)."""
    return ".".join(at.split(".")[:2])


def picks_assume2(entry: dict, ctx: dict) -> dict:
    """Every requirement is necessary (the regression's negation test), so a chain is as strong as its
    weakest link: rank by how likely each link is to be doubted, not by where it sits. Ties: spread
    across top-level branches, then tree order."""
    rating = {x.get("target"): x.get("rating") for x in (entry or {}).get("ratings") or [] if isinstance(x, dict)}
    rows = [{"target": t["id"], "rating": rating.get(t["id"]) if rating.get(t["id"]) in (1, 2, 3) else 2,
             "branch": branch(t["at"]), "order": t["order"]} for t in ctx["pool"]]
    picks, used = [], set()
    for level in (3, 2, 1):
        tier = sorted((r for r in rows if r["rating"] == level), key=lambda r: r["order"])
        while tier and len(picks) < N:
            fresh = [r for r in tier if r["branch"] not in used]
            r = (fresh or tier)[0]
            picks.append(r["target"]); used.add(r["branch"]); tier.remove(r)
    return {"picks": picks, "detail": rows,
            "meta": {"answered": bool(entry), "taken_for_granted": [r["target"] for r in rows if r["rating"] == 1]}}


def picks_debate2(attacks: list[dict], defence: dict, rebuttal: dict, ctx: dict) -> dict:
    """Scarcity reveals priorities: 3 attacks, 2 defences. An attack that still stands after the defence,
    and that the critic keeps pressing, is a link the speaker can't hold."""
    worry = [w for w in (defence or {}).get("worry") or [] if isinstance(w, str)]
    defended = {d.get("target"): d.get("reply") for d in (defence or {}).get("defend") or [] if isinstance(d, dict)}
    verdict = {v.get("target"): v for v in (rebuttal or {}).get("verdicts") or [] if isinstance(v, dict)}
    press = [p for p in (rebuttal or {}).get("press") or [] if isinstance(p, str)]
    rows = []
    for k, a in enumerate(attacks):
        t = a["target"]
        stands = verdict.get(t, {}).get("stands")
        stands = True if stands is None else bool(stands)
        w = worry.index(t) if t in worry else len(attacks)
        score = 2.0 * stands + 1.0 * (t in press) + 0.2 * (len(attacks) - w) + 0.05 * (len(attacks) - k)
        rows.append({"target": t, "attack": a["attack"], "defended": t in defended, "reply": defended.get(t),
                     "stands": stands, "why": verdict.get(t, {}).get("why"), "pressed": t in press,
                     "worry_rank": w + 1 if t in worry else None, "score": round(score, 3)})
    rows.sort(key=lambda r: -r["score"])
    return {"picks": fill([r["target"] for r in rows], ctx["pool"]), "detail": rows,
            "meta": {"attacked": len(attacks), "defended": bool(defence), "rebutted": bool(rebuttal)}}


# ------------------------------------------------------------------ (4) v3: the repeated game (Sam, 18 Dec)
# Both sides only try to win; the strategic area is what emerges over many cheap rounds (Flash-Lite).
# Each round: the attacker picks 3 attacks, the advocate fights or concedes each (no budget: it fights
# where losing would lose the debate), and an audience judge scores how much each exchange hurts the
# main claim (0-2). Target order is shuffled every round so no target is favoured by its position.
# Picks, from the same rounds (Prakken et al. 2008: choose moves by expected utility = chance of
# success x what it gains; here every link is necessary, so the gain is the same everywhere):
#   game_ev     expected damage per round = how often it is attacked x how much the attack hurts
#   game_clash  how often the advocate chooses to fight for it (where the clash happens)
#   game_freq   how often the attacker chooses it

GAME = ("game_ev", "game_clash", "game_freq")


def shuffled(ctx: dict, r: int, pid: str) -> dict:
    pool = list(ctx["pool"])
    random.Random(f"{pid}-{r}").shuffle(pool)
    return {**ctx, "pool": pool}


def exchanges(pid: str, item: dict, ctx: dict, attacks: list, replies: dict) -> str:
    by = {t["id"]: t for t in ctx["pool"]}
    out = [case_block(pid, item, ctx, targets=False), "The exchanges:"]
    for a in attacks:
        r = replies.get(a["target"])
        out.append(f'[{a["target"]}] on "{by[a["target"]]["text"]}"\n     critic: {a["attack"]}\n     advocate: '
                   + (f'"{r}"' if r else "(conceded)"))
    return "\n".join(out)


def play(its: dict, ctxs: dict, run_dir: Path, agents: dict, batch: int, rounds: int) -> None:
    """Plays rounds 1..rounds for every passage; rounds already in game_rounds.json are kept, so asking
    for more rounds later only plays the new ones. A round a passage did not finish is not saved."""
    log_dir = run_dir / "_selector_logs"
    played = lambda p: (json.loads((run_dir / p / "game_rounds.json").read_text())
                        if (run_dir / p / "game_rounds.json").exists() else [])
    for r in range(1, rounds + 1):
        pending = [p for p in ctxs if r not in {x["round"] for x in played(p)}]
        if not pending:
            continue
        sh = {p: shuffled(ctxs[p], r, p) for p in pending}
        att = batched(agents["game_attacker"], log_dir, f"game_attack_r{r}",
                      {p: case_block(p, its[p], sh[p]) for p in pending}, batch, sample=r)
        attacks = {p: attacks_of(att.get(p), ctxs[p])[:3] for p in pending}
        live = [p for p in pending if attacks[p]]
        dfd = batched(agents["game_defender"], log_dir, f"game_defend_r{r}",
                      {p: case_block(p, its[p], ctxs[p], targets=False, attacks=attacks[p]) for p in live},
                      batch, sample=r) if live else {}
        moves, replies = {}, {}
        for p in live:
            rep = {x.get("target"): x for x in (dfd.get(p) or {}).get("replies") or [] if isinstance(x, dict)}
            moves[p], replies[p] = {}, {}
            for a in attacks[p]:
                x = rep.get(a["target"]) or {}
                text = str(x.get("reply") or "").strip()
                moves[p][a["target"]] = "fight" if x.get("move") == "fight" and text else "concede"
                if moves[p][a["target"]] == "fight":
                    replies[p][a["target"]] = text
        done = [p for p in live if p in dfd]
        jud = batched(agents["game_judge"], log_dir, f"game_judge_r{r}",
                      {p: exchanges(p, its[p], ctxs[p], attacks[p], replies[p]) for p in done},
                      batch, sample=r) if done else {}
        for p in done:
            if p not in jud:
                continue
            v = {x.get("target"): x for x in jud[p].get("verdicts") or [] if isinstance(x, dict)}
            rows = []
            for a in attacks[p]:
                d = (v.get(a["target"]) or {}).get("damage")
                rows.append({"target": a["target"], "attack": a["attack"], "move": moves[p][a["target"]],
                             "reply": replies[p].get(a["target"]), "damage": d if d in (0, 1, 2) else None,
                             "why": (v.get(a["target"]) or {}).get("why")})
            f = run_dir / p / "game_rounds.json"
            f.write_text(json.dumps(sorted(played(p) + [{"round": r, "exchanges": rows}], key=lambda x: x["round"]),
                                    indent=2, ensure_ascii=False))


def picks_game(rounds: list, ctx: dict, how: str) -> dict:
    n = max(len(rounds), 1)
    stat = {t["id"]: {"target": t["id"], "attacked": 0, "fought": 0, "damage": 0} for t in ctx["pool"]}
    for rd in rounds:
        for x in rd["exchanges"]:
            s = stat.get(x["target"])
            if s:
                s["attacked"] += 1
                s["fought"] += x["move"] == "fight"
                s["damage"] += x["damage"] if x["damage"] is not None else 1
    for s in stat.values():
        s["ev"] = round(s["damage"] / n, 3)
    key = {"game_ev": lambda s: (-s["ev"], -s["attacked"]),
           "game_clash": lambda s: (-s["fought"], -s["ev"]),
           "game_freq": lambda s: (-s["attacked"], -s["ev"])}[how]
    rows = sorted((s for s in stat.values() if s["attacked"]), key=key)
    return {"picks": fill([s["target"] for s in rows], ctx["pool"]), "detail": rows, "meta": {"rounds": len(rounds)}}


# ------------------------------------------------------------------ (6) one top-level debater preps both benches (Sam, 20 Dec)
# One answer gives three picks: debater_attack (what the opposition would press), debater_defend (what
# the proposition would most need to protect) and debater (the clash points: ranked by both, so a
# target both benches name comes first).

DEBATER = ("debater", "debater_attack", "debater_defend")


def picks_debater(entry: dict, ctx: dict, how: str) -> dict:
    ids = _ids(ctx["pool"])
    def ranked(side):
        out = []
        for x in (entry or {}).get(side) or []:
            t = x.get("target") if isinstance(x, dict) else x
            if t in ids and t not in out:
                out.append(t)
        return out[:3]
    att, dfd = ranked("attack"), ranked("defend")
    pts = {}
    for side, lst in (("a", att), ("d", dfd)):
        for k, t in enumerate(lst):
            pts.setdefault(t, {"a": 0, "d": 0})[side] = 3 - k
    if how == "debater_attack":
        order = att
    elif how == "debater_defend":
        order = dfd
    else:
        order = sorted(pts, key=lambda t: (-(pts[t]["a"] + pts[t]["d"]), -pts[t]["a"]))
    why = {x.get("target"): x.get("why") for side in ("attack", "defend") for x in (entry or {}).get(side) or []
           if isinstance(x, dict)}
    return {"picks": fill(order, ctx["pool"]),
            "detail": [{"target": t, "attack_rank": att.index(t) + 1 if t in att else None,
                        "defend_rank": dfd.index(t) + 1 if t in dfd else None, "why": why.get(t)} for t in pts],
            "meta": {"answered": bool(entry), "both": [t for t in att if t in dfd]}}


# ------------------------------------------------------------------ running (all passages together)

NAMES = ("closeness", "judge", "judge2", "assume", "assume2", "debate", "debate2", "game", "debater")   # plus "written": real questions for the pool (fix A)


def run_selectors(items: list[dict], run_dir: Path, agents: dict, names: list[str], batch: int = 4,
                  rounds: int = 1) -> dict:
    """Every passage in the run folder that has trees and targets. Returns {passage: {selector: result}}."""
    ctxs, its = {}, {}
    for it in items:
        pdir = run_dir / it["intervention_id"]
        if (pdir / "s2_targets.json").exists():
            ctx = load(pdir)
            if ctx["pool"]:
                ctxs[it["intervention_id"]], its[it["intervention_id"]] = ctx, it
                write_pool(pdir, ctx)
    log_dir = run_dir / "_selector_logs"
    if "written" in names:
        write_pool_questions(its, ctxs, run_dir, agents, batch)
        names = [n for n in names if n != "written"]
    todo = lambda n: [pid for pid in ctxs if not (run_dir / pid / f"sel_{n}.json").exists()]

    def save(pid, name, r):
        r.setdefault("meta", {}).update(time=time.strftime("%Y-%m-%d %H:%M:%S"), pool_size=len(ctxs[pid]["pool"]))
        (run_dir / pid / f"sel_{name}.json").write_text(json.dumps(r, indent=2, ensure_ascii=False))

    if "closeness" in names:
        for pid in todo("closeness"):
            order = closeness_order(ctxs[pid]["pool"])
            save(pid, "closeness", {"picks": [t["id"] for t in order[:N]],
                                    "detail": [{"target": t["id"], "share": t["share"], "depth": t["depth"]} for t in order]})
    if "judge" in names and todo("judge"):
        got = batched(agents["judge"], log_dir, "judge", {p: case_block(p, its[p], ctxs[p]) for p in todo("judge")}, batch)
        for pid in todo("judge"):
            save(pid, "judge", picks_judge(got.get(pid), ctxs[pid]))
    if "judge2" in names and todo("judge2"):   # v2: three general principles, and it sees the written questions
        def qs(p):
            f = run_dir / p / "sel_pool_written.json"
            return {r["target"]: r["question"] for r in json.loads(f.read_text())["pool"]} if f.exists() else {}
        got = batched(agents["judge2"], log_dir, "judge2",
                      {p: case_block(p, its[p], ctxs[p], questions=qs(p)) for p in todo("judge2")}, batch)
        for pid in todo("judge2"):
            save(pid, "judge2", picks_judge(got.get(pid), ctxs[pid]))
    if "assume" in names and todo("assume"):
        got = batched(agents["assume"], log_dir, "assume",
                      {p: case_block(p, its[p], ctxs[p], plain=True) for p in todo("assume")}, batch)
        for pid in todo("assume"):
            save(pid, "assume", picks_assume(got.get(pid), ctxs[pid]))
    if "debate" in names and todo("debate"):
        pending = todo("debate")
        att = batched(agents["attacker"], log_dir, "attack", {p: case_block(p, its[p], ctxs[p]) for p in pending}, batch)
        attacks = {p: attacks_of(att.get(p), ctxs[p]) for p in pending}
        to_defend = {p: case_block(p, its[p], ctxs[p], targets=False, attacks=attacks[p]) for p in pending if attacks[p]}
        dfd = batched(agents["defender"], log_dir, "defend", to_defend, batch) if to_defend else {}
        for pid in pending:
            save(pid, "debate", picks_debate(attacks[pid], dfd.get(pid), ctxs[pid]))
    if "assume2" in names and todo("assume2"):
        got = batched(agents["assume2"], log_dir, "assume2",
                      {p: case_block(p, its[p], ctxs[p], plain=True) for p in todo("assume2")}, batch)
        for pid in todo("assume2"):
            save(pid, "assume2", picks_assume2(got.get(pid), ctxs[pid]))
    if "debate2" in names and todo("debate2"):
        pending = todo("debate2")
        att = batched(agents["attacker2"], log_dir, "attack2", {p: case_block(p, its[p], ctxs[p]) for p in pending}, batch)
        attacks = {p: attacks_of(att.get(p), ctxs[p])[:3] for p in pending}
        live = [p for p in pending if attacks[p]]
        dfd = batched(agents["defender2"], log_dir, "defend2",
                      {p: case_block(p, its[p], ctxs[p], targets=False, attacks=attacks[p]) for p in live}, batch) if live else {}
        replies = {p: {d.get("target"): d.get("reply") for d in (dfd.get(p) or {}).get("defend") or [] if isinstance(d, dict)}
                   for p in live}
        reb = batched(agents["rebutter"], log_dir, "rebut",
                      {p: case_block(p, its[p], ctxs[p], targets=False, attacks=attacks[p], replies=replies[p]) for p in live},
                      batch) if live else {}
        for pid in pending:
            save(pid, "debate2", picks_debate2(attacks[pid], dfd.get(pid), reb.get(pid), ctxs[pid]))
    if "debater" in names and any(not (run_dir / p / "sel_debater.json").exists() for p in ctxs):
        pending = [p for p in ctxs if not (run_dir / p / "sel_debater.json").exists()]
        got = batched(agents["debater"], log_dir, "debater", {p: case_block(p, its[p], ctxs[p]) for p in pending}, batch)
        for pid in pending:
            for how in DEBATER:
                save(pid, how, picks_debater(got.get(pid), ctxs[pid], how))
    if "debater" in names:
        names = [n for n in names if n != "debater"] + list(DEBATER)
    if "game" in names:   # always re-scored from every round played so far
        play(its, ctxs, run_dir, agents, batch, rounds)
        for pid in ctxs:
            f = run_dir / pid / "game_rounds.json"
            if f.exists():
                rds = json.loads(f.read_text())
                for how in GAME:
                    save(pid, how, picks_game(rds, ctxs[pid], how))
        names = [n for n in names if n != "game"] + list(GAME)
    return {pid: {n: json.loads((run_dir / pid / f"sel_{n}.json").read_text()) for n in names
                  if (run_dir / pid / f"sel_{n}.json").exists()} for pid in ctxs}
