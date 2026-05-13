"""
XvirMind Agent 核心类
参考 flu_agent 架构设计，支持 Planner-Executor 模式
"""
import json
import os
import requests
import asyncio
import httpx
from typing import Dict, List, Any, Optional, AsyncGenerator

from .prompts import SYSTEM_PROMPT
from .ask_agent import AskAgent
from .plan_agent import PlanAgent
from .craft_agent import CraftAgent
from .evaluator import ResultEvaluator, ResultStatus
from .session_manager import SessionManager, get_session_manager
from .tools_manager import ToolsManager


class XvirMindAgent:
    """
    XvirMind - 宏转录组病毒检测 Agent
    支持：
    - Planner-Executor 双阶段模式（复杂任务）
    - 直接 FC 模式（简单任务）
    - 工具自动发现与 Function Calling
    - 工作流引擎
    - 知识库上下文注入
    - 会话记忆管理
    """

    def __init__(
        self,
        name: str = "XvirMind",
        model: str = None,
        enable_planner: bool = False,
        planner_threshold: int = 2,
        session_id: str = None,
        _base_url: str = None,
        _api_key: str = None,
    ):
        from tools.base import ToolRegistry
        from tools import discover_and_register_tools

        self.name = name
        self.model = model or os.getenv("LLM_MODEL", "qwen3:4b")
        self.enable_planner = enable_planner
        self.planner_threshold = planner_threshold
        self.session_id = session_id

        # FC 循环配置
        self.max_tool_rounds = 15

        # LLM 配置
        self.llm_base_url = _base_url or os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        self.llm_api_key = _api_key or os.getenv("OLLAMA_API_KEY", "")
        self.llm_timeout = 120
        self.temperature = 0.7

        # 对话历史
        self.conversation_history: List[Dict[str, str]] = []

        # 待保存内容
        self.pending_save: Optional[Dict[str, str]] = None

        # 加载知识库
        self.knowledge_context = self._load_knowledge()

        # 加载工具
        discover_and_register_tools()
        self._load_workflows()

        self.tools = ToolRegistry.to_openai_functions()

        # 构建系统提示词
        self.system_prompt = self._build_system_prompt()

        # 结果评估器
        self.evaluator = ResultEvaluator({
            "min_success_score": 0.7,
            "max_retries": 3,
        })
        self.calibration_enabled = True

        # 会话管理器
        self.session_manager = get_session_manager()
        self.current_session = self.session_manager.create_session()

        print(f"[XvirMind] Agent 初始化完成，已加载 {ToolRegistry.tool_count()} 个工具")

    def _load_knowledge(self) -> str:
        """加载知识库内容"""
        knowledge_dir = "knowledge"
        knowledge_context = []

        if os.path.exists(knowledge_dir):
            for filename in os.listdir(knowledge_dir):
                if filename.endswith('.md'):
                    filepath = os.path.join(knowledge_dir, filename)
                    try:
                        with open(filepath, 'r', encoding='utf-8') as f:
                            content = f.read()
                            knowledge_context.append(f"\n\n=== {filename} ===\n{content}")
                    except Exception as e:
                        print(f"[XvirMind] 警告: 无法加载知识文件 {filename}: {e}")

        return "\n".join(knowledge_context)

    def _load_workflows(self):
        """加载工作流引擎"""
        try:
            from workflow import get_engine
            engine = get_engine()
            wf_count = len(engine.workflows)
            print(f"[XvirMind] 已加载 {wf_count} 个工作流")
        except Exception as e:
            print(f"[XvirMind] 警告: 工作流引擎加载失败: {e}")

    def _build_system_prompt(self) -> str:
        """构建系统提示词"""
        tools_info = "\n".join([
            f"- {t['function']['name']}: {t['function']['description'][:100]}"
            for t in self.tools
        ])

        # 工作流信息
        workflow_info = ""
        try:
            from workflow import list_workflows
            workflows = list_workflows()
            if workflows:
                workflow_info = "\n可用工作流:\n"
                for wf in workflows:
                    workflow_info += f"- {wf['name']}: {wf['description']}"
                    if wf.get("triggers"):
                        workflow_info += f" (关键词: {', '.join(wf['triggers'])})"
                    workflow_info += "\n"
        except Exception:
            pass

        return SYSTEM_PROMPT.format(
            tools_info=tools_info,
            workflow_info=workflow_info,
            knowledge=self.knowledge_context,
        )

    def chat(self, user_input: str) -> str:
        """
        处理用户输入 - 统一 FC 循环模式
        """
        messages = [
            {"role": "system", "content": self.system_prompt},
            *self.conversation_history,
            {"role": "user", "content": user_input}
        ]

        max_rounds = self.max_tool_rounds
        for round_idx in range(max_rounds):
            result = self._call_llm(messages, tools=self.tools)

            if "error" in result:
                error_msg = f"错误: {result['error']}"
                self.conversation_history.append({"role": "user", "content": user_input})
                self.conversation_history.append({"role": "assistant", "content": error_msg})
                return error_msg

            choices = result.get("choices", [])
            if not choices:
                return "错误: LLM 未返回有效响应"

            message = choices[0].get("message", {})
            tool_calls = message.get("tool_calls", [])

            if not tool_calls:
                content = message.get("content", "")
                self.conversation_history.append({"role": "user", "content": user_input})
                self.conversation_history.append({"role": "assistant", "content": content})
                return self._save_result(user_input, content)

            # 执行工具调用
            tool_results = []
            for tc in tool_calls:
                func = tc.get("function", {})
                tool_name = func.get("name")
                args = json.loads(func.get("arguments", "{}"))

                result_str = self._execute_tool(tool_name, args)
                tool_results.append({
                    "tool_call_id": tc.get("id", ""),
                    "content": result_str
                })

                messages.append({"role": "assistant", "content": None, "tool_calls": [tc]})
                messages.append({"role": "tool", "tool_call_id": tc.get("id", ""), "content": result_str})

        result = "已达到最大工具调用轮次，请检查任务是否完成。"
        self.conversation_history.append({"role": "user", "content": user_input})
        self.conversation_history.append({"role": "assistant", "content": result})
        return self._save_result(user_input, result)

    def _save_result(self, user_input: str, result: str) -> str:
        """收集待保存内容"""
        self.pending_save = {
            "user_input": user_input,
            "result": result,
        }
        return result

    def save_pending(self) -> Optional[str]:
        """保存待保存内容到 reports 目录"""
        if not self.pending_save:
            return None

        import datetime

        try:
            reports_dir = "reports"
            os.makedirs(reports_dir, exist_ok=True)

            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"analysis_{timestamp}.md"
            filepath = os.path.join(reports_dir, filename)

            report_content = f"""# XvirMind 分析报告

**时间**: {datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")}

## 用户需求

{self.pending_save['user_input']}

## 分析结果

{self.pending_save['result']}

---
*由 XvirMind v1.0 生成*
"""

            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(report_content)

            self.pending_save = None
            return filepath

        except Exception as e:
            print(f"[XvirMind] 警告: 保存结果失败: {e}")
            return None

    def _execute_tool(self, tool_name: str, args: Dict) -> str:
        """执行工具"""
        from tools.base import ToolRegistry
        from tools import execute_tool

        if not ToolRegistry.has_tool(tool_name):
            available = ", ".join(ToolRegistry._tools.keys())
            return f"错误: 未知工具 '{tool_name}'。\n可用工具: {available}"

        try:
            result = execute_tool(tool_name, **args)
            return result
        except Exception as e:
            return f"工具执行错误: {str(e)}"

    def _call_llm(
        self,
        messages: List[Dict[str, str]],
        tools: List[Dict] = None,
        model: str = None,
        temperature: float = None,
    ) -> Dict[str, Any]:
        """调用 LLM API"""
        model = model or self.model
        temperature = temperature or self.temperature

        headers = {"Content-Type": "application/json"}
        if self.llm_api_key:
            headers["Authorization"] = f"Bearer {self.llm_api_key}"

        payload = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "stream": False
        }

        if tools:
            payload["tools"] = tools

        # 智能拼接 URL
        if self.llm_base_url.endswith("/v1/chat/completions"):
            llm_url = self.llm_base_url
        elif self.llm_base_url.endswith("/v1"):
            llm_url = f"{self.llm_base_url}/chat/completions"
        else:
            llm_url = f"{self.llm_base_url}/v1/chat/completions"

        try:
            response = requests.post(
                llm_url,
                headers=headers,
                json=payload,
                timeout=self.llm_timeout
            )
            response.raise_for_status()
            data = response.json()

            if "choices" not in data:
                if "response" in data:
                    data["choices"] = [{"message": {"role": "assistant", "content": data["response"]}}]
                else:
                    return {"error": f"API 返回格式不兼容: {json.dumps(data, ensure_ascii=False)[:500]}"}

            return data
        except requests.exceptions.Timeout:
            return {"error": f"LLM调用超时（{self.llm_timeout}s），请检查 Ollama 是否运行"}
        except requests.exceptions.ConnectionError:
            return {"error": "无法连接LLM服务，请确认 Ollama 正在运行"}
        except requests.exceptions.HTTPError as e:
            return {"error": f"LLM调用失败: {str(e)}"}
        except Exception as e:
            return {"error": f"LLM调用失败: {str(e)}"}

    def reset_conversation(self):
        """重置对话历史"""
        self.conversation_history = []

    def get_conversation_history(self) -> List[Dict[str, str]]:
        """获取对话历史"""
        return self.conversation_history.copy()
