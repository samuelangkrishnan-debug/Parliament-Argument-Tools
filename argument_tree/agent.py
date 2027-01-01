"""One AI step: its instructions, its model, and a check on every answer."""
from __future__ import annotations

from pathlib import Path
from string import Template

from .llm import LLM, parse_json

HERE = Path(__file__).resolve().parent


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
