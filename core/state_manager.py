from __future__ import annotations


class StateManager:
    def __init__(self, initial_state: str = "ASK") -> None:
        self.current_state = initial_state
        self.history: list[str] = [initial_state]
        self.rollback_count: dict[str, int] = {}
        self.documents: dict[str, dict] = {}

    def advance(self, next_state: str) -> None:
        self.current_state = next_state
        self.history.append(next_state)

    def rollback(self, target_state: str) -> None:
        self.rollback_count[target_state] = self.rollback_count.get(target_state, 0) + 1
        self.current_state = target_state
        self.history.append(f"ROLLBACK->{target_state}")

    def save_documents(self, state: str, docs: dict) -> None:
        self.documents[state] = docs
