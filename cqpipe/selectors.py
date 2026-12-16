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
("Is it true that ...?", "Could it be that <counter-case>?", "Is there evidence that ...?") instead of
by the writer: every selector is scored on the same questions, so the comparison stays fair. About 28
requests for 28 passages: judge 7, assume 7, debate 14.
"""

from __future__ import annotations

import json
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


def line(t: dict) -> str:
    kind = f" ({t['kind']})" if t.get("kind") else ""
    out = [f'[{t["id"]}] at {t["at"]}, {LABEL.get(t["type"], t["type"])}{kind}, share {t["share"]:.0%}: "{t["text"]}"']
    if t.get("rules_out"):
        out.append(f'     the possibility it rules out: "{t["rules_out"]}"')
    chain = (t.get("context") or {}).get("needed_for") or []
    if chain:
        out.append("     needed for: " + " <- ".join(f'{n["id"]} "{n["text"]}"' for n in chain))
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
    if t.get("rules_out"):
        return f"Could it be that {t['rules_out'].rstrip('.')}?"
    if t["type"] == "not broken down":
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
               plain: bool = False) -> str:
    out = [f"=== CASE {pid} ===", "Passage:", "<<<", item["intervention"], ">>>"]
    if plain:   # assume: only the passage and the bare targets
        out += [f"{ctx['speaker']}'s argument needs:"] + [f'[{t["id"]}] "{t["text"]}"' for t in ctx["pool"]]
        return "\n".join(out)
    out += [f'{ctx["speaker"]}\'s main claim: "{ctx["claim"]}"', "Map:", ctx["outline"]]
    if targets:
        out += ["Targets:"] + [line(t) for t in ctx["pool"]]
    if attacks is not None:
        by = {t["id"]: t for t in ctx["pool"]}
        out += ["The critic's attacks:"] + [f'[{a["target"]}] on "{by[a["target"]]["text"]}": {a["attack"]}' for a in attacks]
    return "\n".join(out)


def ask(agent, log_dir: Path, label: str, blocks: dict[str, str]) -> dict:
    """One request for several cases. Returns {case id: entry} for the cases answered."""
    raw = agent.run(log_dir, label, cases="\n\n".join(blocks.values()))
    got = raw.get("cases") if isinstance(raw, dict) else None
    if isinstance(got, list):   # tolerate [{"case": id, ...}]
        got = {str(x.get("case")): x for x in got if isinstance(x, dict)}
    return {k: v for k, v in (got or {}).items() if k in blocks and isinstance(v, dict)}


def batched(agent, log_dir: Path, name: str, blocks: dict[str, str], batch: int, workers: int = 4) -> dict:
    """All cases, BATCH per request, in parallel; one more request for any case left unanswered."""
    ids = list(blocks)
    chunks = [ids[i:i + batch] for i in range(0, len(ids), batch)]
    out: dict = {}

    def go(args):
        k, chunk, tag = args
        return ask(agent, log_dir, f"{name}_{tag}{k + 1}", {i: blocks[i] for i in chunk})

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


# ------------------------------------------------------------------ running (all passages together)

NAMES = ("closeness", "judge", "assume", "debate")   # plus "written": real questions for the pool (fix A)


def run_selectors(items: list[dict], run_dir: Path, agents: dict, names: list[str], batch: int = 4) -> dict:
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
    return {pid: {n: json.loads((run_dir / pid / f"sel_{n}.json").read_text()) for n in names
                  if (run_dir / pid / f"sel_{n}.json").exists()} for pid in ctxs}
