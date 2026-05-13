"""
Ask Agent - 需求理解与澄清
"""
from typing import Dict, List, Any, Callable


class AskAgent:
    """
    Ask Agent - 需求理解模块
    负责与用户多轮交互，明确需求
    """

    def __init__(self, llm_client: Callable, max_rounds: int = 3):
        self.llm_client = llm_client
        self.max_rounds = max_rounds

    def process(self, user_input: str, conversation_history: List[Dict]) -> Dict[str, Any]:
        """
        处理需求理解
        返回: {"status": "clarify"|"ready", "message": "...", "summary": "..."}
        """
        messages = [
            {"role": "system", "content": "你是一个需求分析助手。请分析用户的输入，明确分析目标。"},
            *conversation_history,
            {"role": "user", "content": user_input}
        ]

        result = self.llm_client(messages)
        content = result.get("choices", [{}])[0].get("message", {}).get("content", "")

        # 简单检查是否需要澄清
        if any(kw in user_input.lower() for kw in ["?", "help", "怎么", "如何", "什么"]):
            return {
                "status": "clarify",
                "message": "请告诉我您要分析的样本信息，包括：\n1. FASTQ 文件路径\n2. 样本类型（临床、环境等）\n3. 检测目标（病毒类型、分析深度等）"
            }

        return {
            "status": "ready",
            "summary": user_input
        }
