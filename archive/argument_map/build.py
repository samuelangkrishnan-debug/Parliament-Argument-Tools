"""Speech -> map. Two AI requests: one writes the tree, a different model checks it. Code holds both to the speech.

The AI may do one thing: say plainly what the speaker is already saying, and how it hangs together. It may not
add what the argument needs. What could still go wrong, and what holds it:

  a claim says more than they did        the second model compares every claim with its sentences; one that goes
                                         beyond them is replaced by its correction, or by the speaker's own words
  strength shifts                        code: numbers, "all/never/only" and "not all" words must be in the sentences
  slanted wording                        code: words that signal belief or doubt are refused unless the speaker used them
  a point is quietly dropped             code: every sentence is on the map or listed as left out; the second model
                                         checks the left-out ones
  a link they never made                 the second model answers yes / no / unsure for every link; the page shows a doubt
  their own order is overridden          code: "First... second... third..." must sit side by side under one claim
  the argument is quietly repaired       the prompt forbids it; the second model sees any claim with no basis in the
                                         sentences; nothing on the page says what is missing
"""
from __future__ import annotations

import json
import random
import re
import time
from pathlib import Path
from string import Template

from critical_question_generator.llm import LLM, parse_json

from .text import numbered_lists, sentences, split_passage

HERE = Path(__file__).resolve().parent
STEPS = ("example", "cause", "result", "rule", "comparison", "source", "sign", "other")
BASES = ("own experience", "example", "figure", "source", "principle", "stated")
MAX_WORDS, MAX_DEPTH = 26, 5
JOINED = re.compile(r"\b(because(?! of)|therefore|thus|hence)\b|, so\b", re.I)
NOT_BECAUSE = re.compile(r"\bnot\b.*\bbecause\b", re.I)      # "should not lose marks because ..." is one claim
ABSOLUTE = {"all", "always", "never", "every", "everyone", "everybody", "nobody", "none", "only", "must", "cannot", "impossible",
            "certainly", "clearly", "obviously", "definitely", "completely", "entirely", "any"}
SLANT = {"merely", "supposedly", "allegedly", "alleges", "alleged", "claims", "claimed", "insists", "admits", "concedes", "rightly",
         "wrongly", "baseless", "unfounded", "misguided", "fails", "ignores", "unfortunately", "fortunately", "mistakenly", "so-called",
         "simply", "speaker", "argues", "asserts"}
STOP = set("the a an and or but of to in on at for with from by as is are was were be been being it its this that these those they them "
           "their there he she his her we us our you your i me my not no do does did has have had will would can could should may might "
           "than then so if when which who whom what how why about into over under more most some such other also just very".split())


def words(t: str) -> list[str]:
    return re.findall(r"[a-z0-9$%][a-z0-9$%'.,-]*[a-z0-9%]|[a-z0-9]", t.lower().replace("’", "'"))


def stem(w: str) -> str:
    """A rough root, so that 'inflates' and 'inflated' count as the same word."""
    w = re.sub(r"'s?$", "", w)
    for end in ("ations", "ation", "ingly", "ings", "ing", "edly", "ies", "ied", "ment", "sses", "ed", "es", "ly", "s", "e"):
        if w.endswith(end) and len(w) - len(end) >= 3 and not w.endswith("ss"):
            return w[: -len(end)] + ("ss" if end == "sses" else "")
    return w[:-1] if w.endswith("y") and len(w) > 4 else w


def content(t: str) -> set[str]:
    return {stem(w) for w in words(t) if w not in STOP and len(w) > 2}


# ------------------------------------------------------------------ the rules code can hold

def claim_problems(claim, src: str, passage: str) -> list[str]:
    """What is wrong with one claim's wording, given the sentences it cites and the whole speech."""
    if not isinstance(claim, str) or not claim.strip():
        return ["has no wording"]
    ws, sw, out = words(claim), set(words(src)), []
    if len(claim.split()) > MAX_WORDS:
        out.append(f"has {len(claim.split())} words; state it in at most 22")
    if "?" in claim:
        out.append("is a question; state the claim it makes")
    if JOINED.search(claim) and not NOT_BECAUSE.search(claim):
        out.append('joins a claim and its reason ("because", "so"); state one of them and put the other in its own box')
    nums = [w for w in ws if re.search(r"\d", w) and w not in sw and re.sub(r"\D", "", w) not in re.sub(r"\D", " ", src).split()]
    if nums:
        out.append(f"uses a number that is not in its sentences ({', '.join(nums)})")
    strong = [w for w in ws if w in ABSOLUTE and w not in sw]
    if strong:
        out.append(f"is stronger than its sentences ({', '.join(strong)})")
    slant = [w for w in ws if w in SLANT and w not in sw]
    if slant:
        out.append(f"uses words that describe or judge the speaker ({', '.join(slant)}); just state the claim")
    c = content(claim)
    new = c - content(passage)
    if c and len(new) > 0.6 * len(c) and len(new) > 3:
        out.append("uses mostly words the speaker never used; keep closer to theirs")
    return out


def walk(node: dict, depth: int = 0, parent: dict | None = None, kind: str = "claim"):
    """(node, depth, parent, kind, siblings group) for every box in the AI's tree, top down."""
    yield node, depth, parent, kind
    for g in node.get("support") or []:
        for k in (g or {}).get("together") or []:
            if isinstance(k, dict):
                yield from walk(k, depth + 1, node, "answer" if kind == "objection" else "reason")
    for o in node.get("objections") or []:
        if isinstance(o, dict):
            if "answers" in o:
                o["support"] = o.pop("answers")
            yield from walk(o, depth + 1, node, "objection")


def cited(node: dict, sents: list[dict]) -> list[int]:
    ok = {s["n"] for s in sents}
    return sorted({n for n in node.get("from") or [] if isinstance(n, int) and not isinstance(n, bool) and n in ok})


def check_tree(raw, sents: list[dict]) -> list[str]:
    if not isinstance(raw, dict) or not raw.get("claim"):
        return ['the answer needs a top "claim"']
    text = {s["n"]: s["text"] for s in sents}
    passage, problems, used, above = " ".join(text.values()), [], set(), {}
    for node, depth, parent, kind in list(walk(raw)):
        name = f'"{str(node.get("claim"))[:60]}"'
        ns = cited(node, sents)
        if not ns:
            problems.append(f'{name}: "from" must list the sentences it comes from')
        used |= set(ns)
        for n in ns:
            if parent is not None:
                above.setdefault(n, set()).add(id(parent))
        for p in claim_problems(node.get("claim"), " ".join(text[n] for n in ns), passage):
            problems.append(f"{name} {p}")
        if depth > MAX_DEPTH:
            problems.append(f"{name} is {depth} levels down; use at most 4")
        if parent and parent.get("claim") and node.get("claim"):
            a, b = content(node["claim"]), content(parent["claim"])
            if a and a == b:
                problems.append(f"{name} only repeats the claim above it; cite its sentences there instead")
        for g in node.get("support") or []:
            if not isinstance(g, dict) or not g.get("together"):
                problems.append(f'{name}: every group needs a "together" list')
            elif g.get("step") not in STEPS:
                problems.append(f'{name}: "step" must be one of {", ".join(STEPS)}')
    out = {x.get("n") for x in raw.get("left_out") or [] if isinstance(x, dict)}
    missing = [n for n in text if n not in used and n not in out]
    if missing:
        problems.append(f"sentences {', '.join(map(str, missing))} are neither on the tree nor in left_out")
    for items in numbered_lists(sents):
        got = [above[n] for n in items if n in above]
        if len(got) > 1 and not set.intersection(*got):
            problems.append(f"sentences {', '.join(map(str, items))} are the speaker's own first, second, ...: put those points side "
                            "by side under one claim")
    return problems


# ------------------------------------------------------------------ the AI's tree -> a flat map

def flatten(raw: dict, sents: list[dict]) -> tuple[dict, list[dict]]:
    """{id: node} in reading order, and what was left out. Anything malformed is dropped, never a sentence."""
    text = {s["n"]: s["text"] for s in sents}
    nodes, used = {}, set()

    def add(n: dict, parent, role) -> str | None:
        ns = cited(n, sents)
        claim = " ".join(str(n.get("claim") or "").split()).rstrip(".")
        if not claim and not ns:
            return None
        nid = f"n{len(nodes) + 1}"
        used.update(ns)
        node = {"id": nid, "claim": claim or text[ns[0]], "from": ns, "role": role, "parent": parent, "how": "says", "groups": []}
        nodes[nid] = node
        for g in n.get("support") or []:
            if isinstance(g, dict):
                role2 = "answer" if role == "objection" else "reason"
                kids = [k for k in (add(x, nid, role2) for x in g.get("together") or [] if isinstance(x, dict)) if k]
                if kids:
                    node["groups"].append({"kids": kids, "kind": role2, "step": g.get("step") if g.get("step") in STEPS else "other"})
        for o in n.get("objections") or []:
            if isinstance(o, dict):
                k = add(o, nid, "objection")
                if k:
                    node["groups"].append({"kids": [k], "kind": "objection", "step": "other"})
        if not node["groups"]:
            node["basis"] = n.get("basis") if n.get("basis") in BASES else "stated"
        return nid
    add(raw, None, "claim")
    whys = {x.get("n"): str(x.get("why") or "").strip() for x in raw.get("left_out") or [] if isinstance(x, dict)}
    left = [{"n": n, "why": whys.get(n) or "the AI did not place this sentence"} for n in text if n not in used]
    return nodes, left


# ------------------------------------------------------------------ the second model

def check_items(nodes: dict, left: list[dict], sents: list[dict], seed: str):
    """The questions for the checker, in a shuffled order so it cannot lean on the tree's own order."""
    text = {s["n"]: s["text"] for s in sents}
    rng = random.Random(seed)
    w = list(nodes)
    k = [(nid, g) for nid in nodes for g in nodes[nid]["groups"]]
    rng.shuffle(w)
    rng.shuffle(k)
    W = {f"W{i}": nid for i, nid in enumerate(w, 1)}
    K = {f"K{i}": x for i, x in enumerate(k, 1)}
    S = {f"S{i}": x["n"] for i, x in enumerate(left, 1)}
    use = {"objection": "B is raised as a point AGAINST A, to be answered", "answer": "B is the speaker's ANSWER to A"}
    lines = {"wording": "\n".join(f'{i}. "{nodes[n]["claim"]}"  (from {", ".join(map(str, nodes[n]["from"])) or "no sentence"})' for i, n in W.items()),
             "links": "\n".join(f'{i}. A: "{nodes[n]["claim"]}"\n    B: ' + " + ".join(f'"{nodes[x]["claim"]}"' for x in g["kids"]) +
                                (f"\n    ({use[g['kind']]})" if g["kind"] in use else "") for i, (n, g) in K.items()) or "(none)",
             "left": "\n".join(f'{i}. {n}. "{text[n]}"' for i, n in S.items()) or "(none)"}
    return lines, W, K, S


def _answers(raw, key) -> dict:
    return {str(x.get("id") or "").strip().upper(): x for x in (raw or {}).get(key) or [] if isinstance(x, dict)}


def check_problems(raw, W, K, S) -> list[str]:
    raw = raw if isinstance(raw, dict) else {}
    out = []
    for key, ids, ok in (("wording", W, ("says", "implies", "beyond")), ("links", K, ("yes", "no", "unsure")), ("left", S, ("yes", "no"))):
        got = _answers(raw, key)
        bad = [i for i in ids if str(got.get(i, {}).get("answer")).lower() not in ok]
        if bad:
            out.append(f'"{key}": answer {" / ".join(ok)} for {", ".join(bad)}')
    return out


def apply_check(raw, nodes, left, sents, W, K, S) -> dict:
    """Corrections go in; doubts are kept to be shown. Returns counts."""
    text = {s["n"]: s["text"] for s in sents}
    passage = " ".join(text.values())
    n = {"says": 0, "implies": 0, "corrected": 0, "quoted": 0, "links doubted": 0, "left out doubted": 0}
    got = _answers(raw, "wording")
    for i, nid in W.items():
        node, a = nodes[nid], got.get(i, {})
        ans = str(a.get("answer") or "").lower()
        src = " ".join(text[x] for x in node["from"])
        if ans == "beyond":
            fix = " ".join(str(a.get("fix") or "").split()).rstrip(".")
            node["was"] = node["claim"]
            if fix and not claim_problems(fix, src, passage):
                node.update(claim=fix, how="corrected")
                n["corrected"] += 1
            else:                                          # no usable correction: their own words, untouched
                node.update(claim=text[node["from"][0]] if node["from"] else node["claim"], how="quoted")
                n["quoted"] += 1
        else:
            node["how"] = ans if ans in ("says", "implies") else "unchecked"
            n[ans] = n.get(ans, 0) + 1
    got = _answers(raw, "links")
    for i, (_, g) in K.items():
        g["check"] = str(got.get(i, {}).get("answer") or "unsure").lower()
        n["links doubted"] += g["check"] != "yes"
    got = _answers(raw, "left")
    for i, x in S.items():
        if str(got.get(i, {}).get("answer")).lower() == "yes":
            next(l for l in left if l["n"] == x)["doubt"] = True
            n["left out doubted"] += 1
    return n


# ------------------------------------------------------------------ running it

class Agent:
    def __init__(self, cfg: dict, cache: str, fake=None):
        self.llm = LLM("fake" if fake else cfg["provider"], cfg["model"], cache_dir=cache, fake=fake, max_tokens=32000)
        self.thinking = cfg.get("thinking")
        system, _, user = (HERE / "prompts" / cfg["prompt"]).read_text().partition("=== USER ===")
        self.system, self.template = system.strip(), Template(user.strip())

    def ask(self, log: Path, label: str, problems_of, retries: int = 1, **vars) -> tuple[dict, list[str], int]:
        """Ask, check the answer, and send it back once with its mistakes listed. Every exchange is logged."""
        feedback, raw, problems = "", {}, []
        for t in range(retries + 1):
            prompt = self.template.safe_substitute(feedback=feedback, **vars)
            reply = self.llm.call(self.system, prompt, None, sample=t, thinking=self.thinking)
            log.mkdir(parents=True, exist_ok=True)
            (log / f"{label}.{t + 1}.prompt.txt").write_text(f"[{self.llm.model}, thinking {self.thinking}]\n{self.system}\n\n{prompt}")
            (log / f"{label}.{t + 1}.reply.txt").write_text(reply)
            try:
                raw = parse_json(reply)
                problems = problems_of(raw)
            except ValueError as e:
                raw, problems = {}, [f"the reply was not valid JSON ({e})"]
            if not problems:
                break
            feedback = "\nYour previous answer had these problems. Fix them and return the whole JSON again:\n- " + "\n- ".join(problems)
        return raw, problems, t + 1


def load_agents(fast=False, cache=".cache", fake=None) -> dict:
    cfg = json.loads((HERE / "agents.json").read_text())
    return {"build": Agent(cfg["build_fast" if fast else "build"], cache, fake), "check": Agent(cfg["check"], cache, fake)}


def build_map(item: dict, folder: Path, agents: dict) -> dict:
    passage = item["intervention"]
    speaker, sents = sentences(passage)
    if not sents:
        raise ValueError("no sentences found")
    speaker = speaker or "The speaker"
    other = split_passage(passage)[1]
    listing = "\n".join(f'{s["n"]}. "{s["text"]}"' for s in sents)
    context = f'\nThey are answering this, which is context only and not part of their argument:\n"{" ".join(other.split())}"\n' if other else ""
    common = {"speaker": speaker, "sentences": listing, "context": context}
    raw, left_wrong, tries = agents["build"].ask(folder / "logs", "1_build", lambda r: check_tree(r, sents), **common)
    if not isinstance(raw, dict) or not raw.get("claim"):
        raise ValueError("the AI returned no usable tree; run it again")
    nodes, left = flatten(raw, sents)
    lines, W, K, S = check_items(nodes, left, sents, item.get("intervention_id", ""))
    craw, cwrong, ctries = agents["check"].ask(folder / "logs", "2_check", lambda r: check_problems(r, W, K, S), **common, **lines)
    counts = apply_check(craw, nodes, left, sents, W, K, S)
    m = {"id": item.get("intervention_id") or "speech", "title": item.get("title") or "", "speaker": speaker, "passage": passage,
         "sentences": sents, "nodes": nodes, "root": "n1", "left_out": left,
         "meta": {"built": time.strftime("%Y-%m-%d %H:%M"), "by": agents["build"].llm.model, "checked_by": agents["check"].llm.model,
                  "requests": tries + ctries, "unresolved": left_wrong + cwrong, "check": counts}}
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "map.json").write_text(json.dumps(m, indent=1, ensure_ascii=False))
    return m
