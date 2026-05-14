from __future__ import annotations


class PlanAgent:
    def process(self, requirements_doc: dict) -> dict:
        return {
            "plan": {
                "steps": ["qc", "assembly", "virus_detection", "report"],
                "requirements": requirements_doc,
            },
            "dataflow_valid": True,
        }
