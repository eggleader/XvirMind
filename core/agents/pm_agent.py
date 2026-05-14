from __future__ import annotations


class PMAgent:
    def decide(self, state: str, result: dict) -> dict:
        if state == "TEST" and result.get("test_result", {}).get("overall") == "pass":
            return {"action": "advance", "next_stage": "DONE"}
        return {"action": "advance", "next_stage": "NEXT"}
