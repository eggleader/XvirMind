from __future__ import annotations

from pathlib import Path
import yaml


class WorkflowEngine:
    def __init__(self, flow_path: str) -> None:
        self.flow_path = Path(flow_path)
        self.definition = self._load()

    def _load(self) -> dict:
        if not self.flow_path.exists():
            raise FileNotFoundError(f"Workflow definition not found: {self.flow_path}")
        return yaml.safe_load(self.flow_path.read_text(encoding="utf-8"))

    def stages(self) -> list[str]:
        return [s["name"] for s in self.definition.get("stages", [])]
