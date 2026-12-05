"""Stage 2 of Sam's pipeline: deciding what to question (design doc, Stage 2 backbone and E1-E4).

A set of premises must be true for the argument to hold. The speaker answers some of them. The
targets for critical questions are the ones they don't answer, ranked by how central each is.

Steps, per passage:
  1. Importance (code only). Every point gets the same starting score; strength flows up the tree
     (DF-QuAD); a point's importance = the share of its tree's claim that collapses when the point
     is knocked out. Each of the speaker's trees counts equally.
  2. Splitting (the only generative-AI step). Each of the speaker's claims and supported premises
     is split into the premises that must all be true for it. Run 3 times; a premise is kept only
     if 2+ runs produce it (matched by the checker, not by the AI that wrote it). Speaker names are
     masked in what the splitter sees.
  3. Necessity (checker). A premise the other premises already imply is dropped.
  4. Answered? (checker). Does any of the speaker's own points imply the premise?
     answered / partly / unanswered. A "partly" premise is split one level deeper (same depth for
     every speaker); a value premise is never split further.
  5. Targets (code only): unsupported points, unstated links, unstated claims, and every required
     premise left unanswered, partly answered or a value choice. Ranked by importance only (E3).

The checker is a local NLI classifier by default (same input, same score, no opinions). If it is
not installed, Gemini answers the same narrow questions instead, and the output says so.

Writes s2_nli_targets.json and s2_nli_targets.txt. Superseded on 5 Dec by Stage 1 pass 3 + targets.py.
"""

from __future__ import annotations

import hashlib
import json
import re
import threading
import time
from pathlib import Path

from .agents import Agent
from .checks import similarity
from .structuring import name_of, same_name, split_passage

BASE = 0.5                      # every point's starting score: no point is judged
T_ANSWERED = 0.80               # NLI entailment score at or above which a premise counts as answered
T_PARTLY = 0.45                 # ...at or above which it counts as partly answered
T_NECESSARY = 0.75              # if the other premises imply a premise this strongly, it is dropped
T_SAME = 0.50                   # two premises are "the same" if each implies the other this strongly
NLI_MODEL = "MoritzLaurer/DeBERTa-v3-large-mnli-fever-anli-ling-wanli"
TYPES = ("value", "factual", "prediction", "other")


# ================================================================== checkers


class NLIChecker:
    """Local NLI classifier: entailment probability that `premise` implies `hypothesis`.
    Deterministic; results cached on disk so reruns are instant."""

    name = "nli"

    def __init__(self, model: str = NLI_MODEL, cache_file: str | Path = ".cache/nli.json", batch: int = 16):
        try:
            import torch  # noqa: F401
            from transformers import pipeline
        except ImportError as e:  # pragma: no cover - depends on the machine
            raise RuntimeError("NLI checker needs torch and transformers: "
                               "pip3 install torch transformers sentencepiece protobuf") from e
        import torch
        device = "mps" if getattr(torch.backends, "mps", None) and torch.backends.mps.is_available() else -1
        self.pipe = pipeline("text-classification", model=model, top_k=None, device=device)
        self.model = model
        self.batch = batch
        self.cache_file = Path(cache_file)
        self.cache = json.loads(self.cache_file.read_text()) if self.cache_file.exists() else {}
        self.lock = threading.Lock()

    def _key(self, p, h):
        return hashlib.sha256(json.dumps([self.model, p, h]).encode()).hexdigest()[:24]

    def entail(self, pairs: list[tuple[str, str]]) -> list[float]:
        with self.lock:
            todo = [(p, h) for p, h in dict.fromkeys(pairs) if self._key(p, h) not in self.cache]
            for i in range(0, len(todo), self.batch):
                chunk = todo[i:i + self.batch]
                out = self.pipe([{"text": p, "text_pair": h} for p, h in chunk], truncation=True)
                for (p, h), scores in zip(chunk, out):
                    scores = scores if isinstance(scores, list) else [scores]
                    self.cache[self._key(p, h)] = next((s["score"] for s in scores
                                                        if s["label"].lower().startswith("entail")), 0.0)
            if todo:
                self.cache_file.parent.mkdir(parents=True, exist_ok=True)
                self.cache_file.write_text(json.dumps(self.cache))
            return [self.cache[self._key(p, h)] for p, h in pairs]

    def same(self, a: str, b: str) -> bool:
        ab, ba = self.entail([(a, b), (b, a)])
        return ab >= T_SAME and ba >= T_SAME


class LLMChecker:
    """Fallback when NLI is not installed: Gemini answers the same narrow questions (which points
    state this requirement?). Necessity checks are skipped and matching uses word overlap."""

    name = "llm"

    def __init__(self, agent: Agent):
        self.agent = agent

    def answered(self, requirements: list[dict], points: list[dict], log_dir: Path) -> dict:
        if not requirements:
            return {}
        reqs = "\n".join(f'{r["rid"]}. {r["text"]}' for r in requirements)
        pts = "\n".join(f'{p["n"]}. "{p["quote"]}"' for p in points)
        raw = self.agent.run(log_dir, f"s2_check.{requirements[0]['rid']}", points=pts, requirements=reqs, feedback="")
        score = {"answered": 0.95, "partly": 0.6, "unanswered": 0.0}
        out = {}
        for c in raw.get("checks") or []:
            if isinstance(c, dict) and c.get("id"):
                ns = [n for n in c.get("points") or [] if isinstance(n, int)]
                out[c["id"]] = (score.get(c.get("status"), 0.0), ns[0] if ns else None)
        return out

    def same(self, a: str, b: str) -> bool:
        return similarity(a, b) >= 0.5


# ================================================================== the tree


def _premises(owner):
    for b in owner.get("branches") or []:
        for p in b.get("premises") or []:
            yield p


def _all_nodes(tree):
    """(node, parent) for the claim (the tree itself) and every premise below it."""
    out = [(tree, None)]
    def walk(owner):
        for p in _premises(owner):
            out.append((p, owner))
            walk(p)
    walk(tree)
    return out


def _text(node) -> str:
    return (node.get("claim") or {}).get("text", "") if "claim" in node else node.get("text", "")


# ================================================================== step 1: importance (code only)


def strengths(trees: list[dict], knocked: str | None = None, support: dict | None = None) -> dict[str, float]:
    """DF-QuAD strength of every node, every point starting at BASE. Counters (trees with
    "attacks") pull down the node they attack. `knocked` = an id forced to 0 (the knock-out test).
    If `support` is given, each node's aggregated support (0-1) is recorded in it."""
    attackers: dict[str, list[dict]] = {}
    for t in trees:
        if t.get("attacks"):
            attackers.setdefault(t["attacks"], []).append(t)
    memo: dict[str, float] = {}
    active: set[str] = set()

    def s(node) -> float:
        nid = node["id"]
        if nid == knocked:
            return 0.0
        if nid in memo:
            return memo[nid]
        if nid in active:                          # a cycle of counters: stop at the starting score
            return BASE
        active.add(nid)
        branch = []
        for b in node.get("branches") or []:
            v = 1.0
            for p in b.get("premises") or []:
                v *= s(p)
            branch.append(v)
        sup = 1.0
        for v in branch:
            sup *= 1 - v
        sup = 1 - sup if branch else 0.0
        if support is not None:
            support[nid] = sup
        att = 1.0
        for t in attackers.get(nid, []):
            att *= 1 - s(t)
        att = 1 - att if attackers.get(nid) else 0.0
        v = BASE + (1 - BASE) * (sup - att) if sup >= att else BASE - BASE * (att - sup)
        active.discard(nid)
        memo[nid] = v
        return v

    out = {}
    for t in trees:
        for node, _ in _all_nodes(t):
            out[node["id"]] = s(node)
    return out


def importance(trees: list[dict], tree: dict) -> dict[str, float]:
    """Share of the support for `tree`'s claim that is lost when each point is knocked out (0-1).
    1.0 = the claim loses all its support (the point is on its only route); near 0 = other reasons
    carry the claim without it. The claim itself is 1.0. Measured per tree, so every claim counts
    equally. (Support rather than strength, because every point keeps its starting score even with
    no support, which would squash all the differences.)"""
    sup: dict = {}
    strengths(trees, support=sup)
    base = sup.get(tree["id"], 0.0)
    out = {tree["id"]: 1.0}
    for node, _ in _all_nodes(tree)[1:]:
        ko_sup: dict = {}
        strengths(trees, knocked=node["id"], support=ko_sup)
        ko = ko_sup.get(tree["id"], 0.0)
        out[node["id"]] = round(max(0.0, (base - ko) / base) if base > 0 else 0.0, 4)
    return out


# ================================================================== step 2: splitting (AI) + stability (checker)


def mask_names(text: str, names: dict[str, str]) -> str:
    for real, alias in names.items():
        if real:
            text = re.sub(rf"\b{re.escape(real)}\b", alias, text, flags=re.I)
    return text


def unmask_names(text: str, names: dict[str, str]) -> str:
    for real, alias in names.items():
        if real:
            text = text.replace(alias, real)
    return text


def split_round(statements: list[dict], agent: Agent, checker, runs: int, keep: int, names: dict,
                log_dir: Path, label: str) -> dict[str, list[dict]]:
    """Ask the splitter `runs` times; keep a premise if `keep`+ runs produced it.
    Returns {statement sid: [{"text", "type", "runs"}]}."""
    if not statements:
        return {}
    listing = "\n".join(f'{s["sid"]}. "{mask_names(s["text"], names)}"'
                        + (f' (supports: "{mask_names(s["supports"], names)}")' if s.get("supports") else "")
                        for s in statements)
    per_run: list[dict[str, list[dict]]] = []
    for r in range(runs):
        try:
            raw = agent.run(log_dir, f"{label}.run{r + 1}", sample=r, statements=listing, feedback="")
        except Exception:  # noqa: BLE001  one failed run just means fewer votes
            raw = {}
        got = {}
        for e in raw.get("splits") or []:
            if not isinstance(e, dict) or not isinstance(e.get("premises"), list):
                continue
            ps = []
            for p in e["premises"][:5]:
                if isinstance(p, dict) and (p.get("text") or "").strip():
                    t = p.get("type") if p.get("type") in TYPES else "other"
                    ps.append({"text": unmask_names(p["text"].strip(), names), "type": t})
            got[e.get("id")] = ps
        per_run.append(got)

    out = {}
    for s in statements:
        clusters: list[dict] = []
        for r, got in enumerate(per_run):
            for p in got.get(s["sid"], []):
                for c in clusters:
                    if checker.same(c["text"], p["text"]):
                        c["runs"].add(r)
                        c["types"].append(p["type"])
                        break
                else:
                    clusters.append({"text": p["text"], "runs": {r}, "types": [p["type"]]})
        kept = [{"text": c["text"], "type": max(set(c["types"]), key=c["types"].count), "runs": len(c["runs"])}
                for c in clusters if len(c["runs"]) >= keep]
        out[s["sid"]] = kept
    return out


# ================================================================== steps 3-4: necessity and answered (checker)


def prune_unnecessary(statement: str, premises: list[dict], checker) -> list[dict]:
    """Drop a premise if the others already imply the statement without it (necessity test).
    Only with the NLI checker; never drops everything."""
    if not isinstance(checker, NLIChecker) or len(premises) < 2:
        return premises
    pairs = [(" ".join(q["text"] for j, q in enumerate(premises) if j != i), statement) for i in range(len(premises))]
    scores = checker.entail(pairs)
    kept = [p for p, sc in zip(premises, scores) if sc < T_NECESSARY]
    return kept or premises


def check_answered(reqs: list[dict], evidence: list[dict], checker, points: list[dict], log_dir: Path) -> None:
    """Set each requirement's status and best evidence. `evidence` = the speaker's own statements
    ({"text", "point"}); `points` = their numbered pass-1 points (for the Gemini fallback)."""
    if isinstance(checker, NLIChecker):
        pairs = [(e["text"], r["text"]) for r in reqs for e in evidence]
        scores = checker.entail(pairs) if pairs else []
        k = 0
        for r in reqs:
            best, best_e = 0.0, None
            for e in evidence:
                if scores[k] > best:
                    best, best_e = scores[k], e
                k += 1
            r["score"], r["evidence"] = round(best, 3), best_e
    else:
        res = checker.answered(reqs, points, log_dir)
        by_n = {p["n"]: p for p in points}
        for r in reqs:
            sc, n = res.get(r["rid"], (0.0, None))
            r["score"] = sc
            r["evidence"] = {"text": by_n[n]["quote"], "point": n} if n in by_n else None
    for r in reqs:
        r["status"] = ("answered" if r["score"] >= T_ANSWERED else
                       "partly" if r["score"] >= T_PARTLY else "unanswered")


# ================================================================== the stage


def run_evaluation(item: dict, pdir: Path, agents: dict, checker, runs: int = 3, keep: int = 2,
                   max_depth: int = 2) -> dict:
    s1 = json.loads((pdir / "s1_trees.json").read_text())
    points = json.loads((pdir / "s1_points.json").read_text())["points"]
    trees = s1["trees"]
    own, reply = split_passage(item["intervention"])
    speaker = s1["meta"].get("speaker") or name_of(own)
    names = {speaker: "Speaker A", name_of(reply): "Speaker B"}
    mine = [t for t in trees if same_name(t.get("speaker", ""), speaker)]
    log_dir = pdir / "logs"

    # the speaker's own words: their pass-1 points, and every said item in their trees (plain words)
    my_points = [p for p in points if p.get("message") == "speaker"]
    evidence = [{"text": p["quote"], "point": p["n"]} for p in my_points]
    for t in mine:
        for node, _ in _all_nodes(t):
            item_ = node["claim"] if "claim" in node else node
            if not item_.get("inferred") and item_.get("from"):
                evidence.append({"text": item_["text"], "point": item_["from"][0]})

    # step 1: importance
    imp: dict[str, float] = {}
    for t in mine:
        imp.update(importance(trees, t))

    # step 5a: targets straight from the tree
    targets: list[dict] = []
    for t in mine:
        if t["claim"].get("inferred"):
            targets.append({"kind": "unstated claim", "text": t["claim"]["text"], "where": t["id"],
                            "importance": 1.0, "type": None, "status": "unanswered"})
        for node, parent in _all_nodes(t)[1:]:
            if node.get("branches"):
                continue
            if node.get("kind") == "link" and node.get("inferred"):
                kind = "unstated link"
            elif node.get("inferred"):
                kind = "unstated premise"
            else:
                kind = "unsupported"
            targets.append({"kind": kind, "text": node["text"], "where": node["id"],
                            "supports": _text(parent), "importance": imp.get(node["id"], 0.0),
                            "type": None, "status": "unanswered"})

    # step 2: what to split = each claim + each supported premise (E1)
    statements = []
    for t in mine:
        for node, parent in _all_nodes(t):
            if parent is None or node.get("branches"):
                statements.append({"sid": f"S{len(statements) + 1}", "node": node["id"], "text": _text(node),
                                   "supports": _text(parent) if parent else None,
                                   "importance": imp.get(node["id"], 0.0), "depth": 1})

    splits_out = []
    level = statements
    rid = 0
    for depth in range(1, max_depth + 1):
        if not level:
            break
        got = split_round(level, agents["splitter"], checker, runs, keep, names, log_dir, f"s2_split.level{depth}")
        reqs = []
        for s in level:
            kept = prune_unnecessary(s["text"], got.get(s["sid"], []), checker)
            for p in kept:
                rid += 1
                reqs.append({"rid": f"R{rid}", "text": p["text"], "type": p["type"], "runs": p["runs"],
                             "of": s["sid"], "of_node": s["node"], "of_text": s["text"],
                             "importance": s["importance"], "depth": depth})
        check_answered(reqs, evidence, checker, my_points, log_dir)
        splits_out.extend(reqs)
        nxt = []
        for r in reqs:
            if r["status"] == "partly" and r["type"] != "value" and depth < max_depth:
                nxt.append({"sid": f"S{len(statements) + len(nxt) + 1}", "node": r["rid"], "text": r["text"],
                            "supports": r["of_text"], "importance": r["importance"], "depth": depth + 1})
                r["split_further"] = True
        statements.extend(nxt)
        level = nxt

    # step 5b: targets from the splits
    for r in splits_out:
        if r.get("split_further") and any(c["of_node"] == r["rid"] for c in splits_out):
            continue                                  # its unanswered parts are listed instead
        if r["status"] == "answered":
            continue
        kind = ("value choice" if r["type"] == "value" else
                "partly answered" if r["status"] == "partly" else "missing requirement")
        targets.append({"kind": kind, "text": r["text"], "where": f'needed for {r["of_node"]}',
                        "supports": r["of_text"], "importance": r["importance"], "type": r["type"],
                        "status": r["status"], "score": r.get("score"),
                        "closest": (r["evidence"] or {}).get("text") if r["status"] == "partly" else None})

    # rank by importance only (E3); ties keep tree order
    targets.sort(key=lambda x: -x["importance"])
    for i, t in enumerate(targets, 1):
        t["rank"] = i

    out = {"targets": targets, "requirements": splits_out,
           "meta": {"speaker": speaker, "checker": checker.name, "split_runs": runs, "keep_if_runs": keep,
                    "max_depth": max_depth, "thresholds": {"answered": T_ANSWERED, "partly": T_PARTLY,
                                                           "necessary": T_NECESSARY, "same": T_SAME},
                    "model": agents["splitter"].model, "time": time.strftime("%Y-%m-%d %H:%M:%S")}}
    (pdir / "s2_nli_targets.json").write_text(json.dumps(out, indent=2, ensure_ascii=False))
    (pdir / "s2_nli_targets.txt").write_text(report(out))
    return out


def report(out: dict) -> str:
    m = out["meta"]
    lines = [f"STAGE 2 TARGETS for {m['speaker']}   (checker: {m['checker']}; ranked by importance only)",
             "importance = share of the support for its tree's claim that is lost if this point fails", ""]
    for t in out["targets"]:
        typ = f" [{t['type']}]" if t.get("type") else ""
        lines.append(f"{t['rank']:>3}. {t['importance']:.2f}  {t['kind']}{typ}: {t['text']}")
        lines.append(f"       where: {t['where']}" + (f'  (supports: {t["supports"]})' if t.get("supports") else ""))
        if t.get("closest"):
            lines.append(f"       closest thing they said ({t['score']:.2f}): {t['closest']}")
    lines += ["", "ALL REQUIREMENTS FOUND BY SPLITTING (status, checker score, runs that produced it)"]
    for r in out["requirements"]:
        ev = f' <- "{r["evidence"]["text"]}"' if r.get("evidence") and r["status"] != "unanswered" else ""
        lines.append(f'  {r["rid"]:>4} [{r["status"]}, {r.get("score", 0):.2f}, {r["runs"]}/{m["split_runs"]} runs] '
                     f'needed for {r["of_node"]}: {r["text"]}{ev}')
    return "\n".join(lines) + "\n"
