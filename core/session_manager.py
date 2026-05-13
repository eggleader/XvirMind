"""
Session Manager - 会话管理
"""
import uuid
from typing import Dict, List, Any
from datetime import datetime


class Session:
    """会话类"""

    def __init__(self, session_id: str = None):
        self.session_id = session_id or str(uuid.uuid4())[:8]
        self.created_at = datetime.now()
        self.messages: List[Dict] = []

    def add_message(self, role: str, content: str):
        self.messages.append({
            "role": role,
            "content": content,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        })

    def get_history(self) -> List[Dict]:
        return self.messages.copy()


class SessionManager:
    """
    会话管理器
    管理多个用户会话
    """

    def __init__(self):
        self.sessions: Dict[str, Session] = {}

    def create_session(self, session_id: str = None) -> Session:
        session = Session(session_id)
        self.sessions[session.session_id] = session
        return session

    def get_session(self, session_id: str) -> Session:
        return self.sessions.get(session_id)

    def list_sessions(self) -> List[Dict]:
        return [
            {
                "session_id": s.session_id,
                "created_at": s.created_at.strftime("%Y-%m-%d %H:%M:%S"),
                "message_count": len(s.messages)
            }
            for s in self.sessions.values()
        ]


# 全局实例
_session_manager: SessionManager = None


def get_session_manager() -> SessionManager:
    global _session_manager
    if _session_manager is None:
        _session_manager = SessionManager()
    return _session_manager
