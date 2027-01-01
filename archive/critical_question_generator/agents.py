"""Agents.

An agent = one prompt file + one model. Every call is a fresh request with no memory: the agent
only knows what is pasted into its prompt. Agents never talk to each other; the stages pass
work between them through files.

Each call is logged: the exact prompt sent and the raw reply, under <passage>/logs/.
"""

from __future__ import annotations

import json
from pathlib import Path
from string import Template

from .llm import LLM, LLMError, parse_json

ROOT = Path(__file__).resolve().parent.parent
PROMPTS = Path(__file__).resolve().parent / "prompts"
AGENT_NAMES = ("points", "regression", "terms", "questions", "pooled", "judge", "judge2", "assume2", "attacker2", "defender2", "rebutter", "assume", "attacker", "defender",
               "game_attacker", "game_defender", "game_judge", "debater", "mapper",
               "conclusion", "structure", "analyst", "writer", "baseline")
PROMPT_FILES = {
    "points": "s1a_points.md",   # Sam's pipeline, stage 1 pass 1
    "regression": "s1b_regression.md",  # Sam's pipeline, stage 1 pass 2: what must be true, and what is argued
    "terms": "s2_terms.md",      # Sam's pipeline, stage 2: unclear terms
    "questions": "s4_questions.md",  # Sam's pipeline, stage 4: the writer
    "pooled": "s4_questions_batch.md",  # stage 3 experiments: the writer for whole pools, several passages per call
    "judge": "s3_judge.md",
    "judge2": "s3_judge_v2.md",
    "assume2": "s3_assume_v2.md",      # (3) v2: how likely each necessary link is to break (1-3)
    "attacker2": "s3_attack_v2.md",    # (4) v2: three attacks, burden of proof allowed
    "defender2": "s3_defend_v2.md",    # (4) v2: defends only two, ranks its worries
    "rebutter": "s3_rebut.md",         # (4) v2: does each attack still stand? which to press?  # stage 3 experiment (1) v2: + burden of proof, stay in the argument, not the conclusion      # stage 3 experiment (1): zero-shot pick on importance + contestability
    "game_attacker": "s3_game_attack.md",   # (4) v3: the repeated game, cheap model, many rounds
    "game_defender": "s3_game_defend.md",
    "game_judge": "s3_game_judge.md",
    "debater": "s3_debater.md",              # (6) one top-level debater preps both benches
    "mapper": "g_map_questions.md",          # grading: which opening sentences each justice question goes after
    "assume": "s3_assume.md",    # stage 3 experiment (3): how contestable each target is
    "attacker": "s3_attack.md",  # stage 3 experiment (4): the critic in the debate
    "defender": "s3_defend.md",  # stage 3 experiment (4): the speaker's honest defender
    "conclusion": "1_conclusion.md",
    "structure": "2_structure.md",
    "analyst": "3_analyst.md",
    "writer": "4_writer.md",
    "baseline": "baseline.md",
}


class Agent:
    def __init__(self, name: str, llm: LLM, temperature: float | None = None, prompt_file: str | None = None,
                 thinking: str | None = None):
        self.name = name
        self.llm = llm
        self.temperature = temperature
        self.thinking = thinking
        self.prompt_file = prompt_file or PROMPT_FILES[name]
        text = (PROMPTS / self.prompt_file).read_text()
        system, _, user = text.partition("=== USER ===")
        self.system = system.strip()
        self.template = Template(user.strip())

    @property
    def model(self) -> str:
        return f"{self.llm.provider}:{self.llm.model}"

    def prompt(self, **vars) -> str:
        return self.template.safe_substitute(**{k: ("" if v is None else str(v)) for k, v in vars.items()})

    def run(self, log_dir: Path | None, label: str, sample: int = 0, temperature: float | None = None,
            json_retries: int = 2, **vars) -> dict:
        """Fill the prompt, call the model, return the parsed JSON. If the reply isn't valid JSON,
        ask again (with the parse error) up to `json_retries` times."""
        temp = self.temperature if temperature is None else temperature
        prompt = self.prompt(**vars)
        p = prompt
        for attempt in range(json_retries + 1):
            reply = self.llm.call(self.system, p, temp, sample=sample * 100 + attempt, thinking=self.thinking)
            if log_dir is not None:
                log_dir.mkdir(parents=True, exist_ok=True)
                stem = f"{label}" + (f".json-retry{attempt}" if attempt else "")
                (log_dir / f"{stem}.prompt.txt").write_text(f"[model] {self.model}  [temperature] {temp}  "
                                                           f"[thinking] {self.thinking or 'default'}\n\n"
                                                           f"[system]\n{self.system}\n\n[user]\n{p}")
                (log_dir / f"{stem}.reply.txt").write_text(reply)
            try:
                return parse_json(reply)
            except ValueError as e:
                p = (prompt + f"\n\nYour previous reply could not be parsed as JSON ({e}). "
                     "Reply with ONE valid JSON object only, no prose, no code fences.")
        raise LLMError(f"{self.name}: no valid JSON after {json_retries + 1} attempts")


def load_agents(config: dict, cache_dir: str, fake=None) -> dict[str, Agent]:
    """config = {"default": {"provider": ..., "model": ..., "temperature": 0},
                 "analyst": {"model": ...}, ...}   (per-agent settings override the default)"""
    default = config.get("default", {})
    llms: dict[tuple, LLM] = {}
    agents = {}
    for name in AGENT_NAMES:
        c = {**default, **config.get(name, {})}
        provider = "fake" if fake else c["provider"]
        key = (provider, c["model"])
        if key not in llms:
            llms[key] = LLM(provider, c["model"], cache_dir=cache_dir, fake=fake)
        t = c.get("temperature")
        agents[name] = Agent(name, llms[key], None if t is None else float(t), c.get("prompt"), c.get("thinking"))
    return agents


def load_config(path: str | None, provider: str | None, model: str | None, prompts=(), thinking=()) -> dict:
    """prompts: ["regression=s1b_regression_v1.md", ...] swaps an agent's prompt file (for experiments).
    thinking: ["regression=medium", "all=low", ...] sets Gemini 3's thinking level per agent (default: high)."""
    config = json.loads(Path(path).read_text()) if path else {"default": {}}
    config.setdefault("default", {})
    for p in prompts or ():
        name, _, file = p.partition("=")
        if name not in AGENT_NAMES or not (PROMPTS / file).exists():
            raise SystemExit(f"--prompt {p}: expected <agent>=<file in prompts/>")
        config.setdefault(name, {})["prompt"] = file
    for t in thinking or ():
        name, _, level = t.partition("=")
        if level not in ("low", "medium", "high") or (name != "all" and name not in AGENT_NAMES):
            raise SystemExit(f"--thinking {t}: expected <agent or all>=low|medium|high")
        for n in (AGENT_NAMES if name == "all" else (name,)):
            config.setdefault(n, {})["thinking"] = level
    if provider:
        config["default"]["provider"] = provider
    if model:
        config["default"]["model"] = model
    for k in ("provider", "model"):
        if not config["default"].get(k):
            raise SystemExit(f"Set a default {k}: --{k} or in the config file.")
    return config
