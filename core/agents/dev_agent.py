from __future__ import annotations


class DevAgent:
    def process(self, plan: dict) -> dict:
        return {
            "execution_log": {
                "steps_completed": plan.get("steps", []),
                "steps_failed": [],
            },
            "documents": {"execution_plan": plan},
        }
