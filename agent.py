#!/usr/bin/env python3
"""
XvirMind Agent 入口文件
宏转录组未知病毒自动鉴定系统
"""

from core.agent import XvirMindAgent

__all__ = ["XvirMindAgent"]


def create_xvirmin_agent(model: str = None, **kwargs) -> XvirMindAgent:
    """创建 XvirMind Agent"""
    return XvirMindAgent(model=model, **kwargs)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="XvirMind - 宏转录组病毒检测 Agent")
    parser.add_argument("--model", type=str, default=None, help="LLM 模型")
    parser.add_argument("--session-id", type=str, default=None, help="会话 ID")
    parser.add_argument("--workflow", type=str, default=None, help="工作流名称")
    parser.add_argument("--input", type=str, help="输入文件")
    parser.add_argument("--input-r1", type=str, help="输入 FASTQ R1")
    parser.add_argument("--input-r2", type=str, help="输入 FASTQ R2")
    parser.add_argument("--sample-id", type=str, default="sample001", help="样本 ID")
    parser.add_argument("--output-dir", type=str, default="./output", help="输出目录")
    parser.add_argument("--interactive", action="store_true", help="交互模式")
    args = parser.parse_args()

    agent = create_xvirmin_agent(model=args.model, session_id=args.session_id)

    if args.interactive or not args.input:
        print("=== XvirMind 交互模式 ===")
        print("输入 'quit' 退出")
        while True:
            user_input = input("\n> ")
            if user_input.lower() in ["quit", "exit", "q"]:
                break
            if user_input.strip():
                result = agent.chat(user_input)
                print(f"\n{result}")
    else:
        # 单次任务模式
        if args.workflow:
            from tools import execute_tool
            params = {
                "input_file": args.input,
                "input_r1": args.input_r1,
                "input_r2": args.input_r2,
                "sample_id": args.sample_id,
                "output_dir": args.output_dir
            }
            print(f"执行工作流: {args.workflow}")
            result = agent.chat(f"请执行工作流 {args.workflow}，输入文件: {args.input or args.input_r1}")
            print(result)
        else:
            result = agent.chat(f"请分析文件: {args.input}")
            print(result)

    # 询问是否保存结果
    save_path = agent.save_pending()
    if save_path:
        print(f"\n结果已保存: {save_path}")
