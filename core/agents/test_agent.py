from __future__ import annotations


class TestAgent:
    def process(self, review_result: dict) -> dict:
        return {
            "test_result": {
                "overall": "pass",
                "gate_results": {"gate_all": "pass"},
            },
            "documents": {"test_report": review_result},
        }
