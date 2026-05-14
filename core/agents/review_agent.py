from __future__ import annotations


class ReviewAgent:
    def process(self, execution_log: dict) -> dict:
        return {
            "review_result": {
                "verdict": "pass",
                "issues": [],
            },
            "documents": {"review_report": execution_log},
        }
