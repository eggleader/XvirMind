from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import subprocess
import yaml


@dataclass
class SkillResult:
    name: str
    success: bool
    logs: list[str]


class SkillEngine:
    def __init__(self, skills_dir: str = "skills") -> None:
        self.skills_dir = Path(skills_dir)

    def load_skill(self, name: str) -> dict:
        path = self.skills_dir / f"{name}_skill.yaml"
        if not path.exists():
            raise FileNotFoundError(f"Skill definition not found: {path}")
        return yaml.safe_load(path.read_text(encoding="utf-8"))

    def execute(self, name: str) -> SkillResult:
        skill = self.load_skill(name)
        logs: list[str] = []
        for step in skill.get("steps", []):
            cmd = step["command"]
            proc = subprocess.run(cmd, shell=True, text=True, capture_output=True)
            logs.append(f"$ {cmd}")
            logs.append(proc.stdout.strip())
            if proc.returncode != 0:
                logs.append(proc.stderr.strip())
                return SkillResult(name=name, success=False, logs=logs)
        return SkillResult(name=name, success=True, logs=logs)
