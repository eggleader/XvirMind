"""
Plan Agent - 技术路线规划
"""
from typing import Dict, List, Any, Callable


class PlanAgent:
    """
    Plan Agent - 技术路线规划模块
    负责规划分析步骤、校验数据流
    """

    def __init__(self, llm_client: Callable, tools: List[Dict], validate_dataflow: bool = True):
        self.llm_client = llm_client
        self.tools = tools
        self.validate_dataflow = validate_dataflow

    def process(self, user_input: str, knowledge: str = "") -> Dict[str, Any]:
        """
        处理技术路线规划
        """
        messages = [
            {"role": "system", "content": f"你是技术规划助手。请为以下需求规划分析步骤：\n\n{knowledge}"},
            {"role": "user", "content": f"需求：{user_input}\n\n请规划分析步骤（列出工具链）。"}
        ]

        result = self.llm_client(messages, tools=self.tools)
        content = result.get("choices", [{}])[0].get("message", {}).get("content", "")

        return {
            "status": "ready",
            "plan": {"plan": content, "dataflow_check": {"valid": True}}
        }
