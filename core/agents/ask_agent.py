from __future__ import annotations


class AskAgent:
    def process(self, user_input: str) -> dict:
        return {
            "status": "ready",
            "requirements_doc": {
                "user_input": user_input,
                "analysis_goal": "metatranscriptome_monitoring",
            },
        }
