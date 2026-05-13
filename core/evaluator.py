"""
Result Evaluator - 结果评估器
"""
from typing import Dict, List, Any
from enum import Enum


class ResultStatus(Enum):
    SUCCESS = "success"
    FAILURE = "failure"
    UNCERTAIN = "uncertain"


class ResultEvaluator:
    """
    结果评估器 - 校准弃权机制
    检测工具执行结果是否可能存在问题
    """

    def __init__(self, config: Dict = None):
        self.config = config or {}
        self.min_success_score = self.config.get("min_success_score", 0.7)
        self.max_retries = self.config.get("max_retries", 3)

    def evaluate(self, tool_name: str, result: str) -> Dict[str, Any]:
        """
        评估工具执行结果
        """
        # 简单评估：检查是否包含错误关键词
        error_indicators = ["错误", "error", "failed", "exception", "traceback"]
        warning_indicators = ["warning", "warn", "注意"]

        has_error = any(indicator in result.lower() for indicator in error_indicators)
        has_warning = any(indicator in result.lower() for indicator in warning_indicators)

        if has_error:
            return {
                "status": ResultStatus.FAILURE,
                "suggestions": ["检查输入参数是否正确", "确认工具是否可用"]
            }

        if has_warning:
            return {
                "status": ResultStatus.UNCERTAIN,
                "suggestions": ["结果可能存在不确定性，建议人工核对"]
            }

        return {
            "status": ResultStatus.SUCCESS,
            "suggestions": []
        }
