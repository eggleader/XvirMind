#!/usr/bin/env python3
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
import html
import math
import re


@dataclass
class ModuleStatus:
    module_id: str
    name: str
    score: int
    description: str


def pct(existing: int, total: int) -> int:
    if total <= 0:
        return 0
    return int(round(existing * 100.0 / total))


def count_glob(root: Path, pattern: str) -> int:
    return len(list(root.glob(pattern)))


def parse_registered_workflows(registry_path: Path) -> int:
    if not registry_path.exists():
        return 0
    text = registry_path.read_text(encoding="utf-8", errors="ignore")
    return len(re.findall(r"^\s*-\s+id:\s*\"[^\"]+\"", text, flags=re.M))


def phase_score(root: Path, module_scores: dict[str, int]) -> dict[str, int]:
    # Heuristic phase mapping based on current project structure.
    phase0 = min(100, pct(sum(int((root / p).exists()) for p in [
        "Harness_Engineering_规划与实施计划.md",
        "docs/collab/module_ownership.md",
        "docs/collab/git_strategy.md",
    ]), 3))
    phase1 = 10 if (root / "rules").exists() else 0
    phase2 = 30 if (root / "skills").exists() else 5
    phase3 = int(round(module_scores["M1"] * 0.45))
    phase4 = int(round((module_scores["M5"] * 0.6 + module_scores["M6"] * 0.4)))
    phase5 = module_scores["M7"]
    phase6 = 20 if (root / "mcp").exists() else 0
    phase7 = int(round((module_scores["M1"] * 0.6 + module_scores["M6"] * 0.4)))
    return {
        "阶段0 基础铺垫": phase0,
        "阶段1 Rule 规矩层": phase1,
        "阶段2 Skill 标准操作层": phase2,
        "阶段3 Sub Agent 协作层": phase3,
        "阶段4 Workflow 流程层": phase4,
        "阶段5 Scripts 门禁层": phase5,
        "阶段6 MCP 外接层": phase6,
        "阶段7 主 Agent 重构": phase7,
    }


def status_tag(score: int) -> tuple[str, str]:
    if score >= 70:
        return ("s-high", "进展良好")
    if score >= 30:
        return ("s-mid", "部分完成")
    return ("s-low", "待建设")


def color(score: int) -> str:
    if score >= 70:
        return "var(--ok)"
    if score >= 30:
        return "var(--warn)"
    return "var(--risk)"


def build_module_status(root: Path) -> list[ModuleStatus]:
    core_files = [
        "core/agent.py",
        "core/ask_agent.py",
        "core/plan_agent.py",
        "core/session_manager.py",
        "core/tools_manager.py",
        "core/evaluator.py",
    ]
    m1 = pct(sum((root / p).exists() for p in core_files), len(core_files))
    if (root / "core/state_manager.py").exists():
        m1 = min(100, m1 + 15)
    if (root / "core/workflow_engine.py").exists():
        m1 = min(100, m1 + 15)

    m2 = pct(
        sum((root / p).exists() for p in ["models", "training", "notebooks"]),
        3,
    )
    m2 = min(100, m2 + (20 if count_glob(root, "configs/train*") > 0 else 0))

    m3 = pct(sum((root / p).exists() for p in ["frontend", "ui", "web"]), 3)

    m4 = pct(sum((root / p).exists() for p in ["api", "backend", "service"]), 3)

    snk_rules = count_glob(root, "snakemake/rules/*.smk")
    wf_yaml = count_glob(root, "workflow/*.yaml")
    m5 = 0
    if (root / "snakemake/rules").exists():
        m5 += 30
    if snk_rules >= 10:
        m5 += 30
    elif snk_rules > 0:
        m5 += 15
    if wf_yaml >= 3:
        m5 += 20
    elif wf_yaml > 0:
        m5 += 10
    if (root / "Snakefile").exists():
        m5 += 20
    m5 = min(100, m5)

    m6 = 0
    if (root / "pipelines/registry.yaml").exists():
        m6 += 50
    if (root / "pipelines/templates/workflow_template").exists():
        m6 += 30
    if (root / "workflow/definitions").exists():
        m6 += 20
    m6 = min(100, m6)

    m7 = 0
    if (root / "gate").exists():
        m7 += 40
    if (root / "skills").exists():
        m7 += 20
    if (root / "tests").exists():
        m7 += 20
    if (root / "scripts/team_sync.sh").exists():
        m7 += 20
    m7 = min(100, m7)

    collab_docs = count_glob(root, "docs/collab/*.md")
    m8 = 0
    if (root / "Harness_Engineering_规划与实施计划.md").exists():
        m8 += 30
    if collab_docs >= 3:
        m8 += 30
    elif collab_docs > 0:
        m8 += 15
    if (root / "报告示例_疾控中心关注版.md").exists():
        m8 += 20
    if (root / "项目进展总览.html").exists():
        m8 += 20
    m8 = min(100, m8)

    return [
        ModuleStatus("M1", "Agent内核", m1, "调度与智能编排基础"),
        ModuleStatus("M2", "训练层", m2, "模型训练、评估与版本管理"),
        ModuleStatus("M3", "前端层", m3, "交互界面与可视化产品层"),
        ModuleStatus("M4", "后端/API", m4, "服务化接口与任务管理"),
        ModuleStatus("M5", "生信流程", m5, "Snakemake 规则与流程产线"),
        ModuleStatus("M6", "注册与集成", m6, "registry 与流程接入规范"),
        ModuleStatus("M7", "质量治理", m7, "门禁、技能、测试与发布质量"),
        ModuleStatus("M8", "文档协作", m8, "方案、规范、报告与协同文档"),
    ]


def render_html(root: Path) -> str:
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    registry_count = parse_registered_workflows(root / "pipelines/registry.yaml")
    snk_rules = count_glob(root, "snakemake/rules/*.smk")
    collab_count = count_glob(root, "docs/collab/*.md")
    report_count = count_glob(root, "报告示例*.md")

    modules = build_module_status(root)
    module_scores = {m.module_id: m.score for m in modules}
    overall = int(round(sum(module_scores.values()) / len(module_scores)))
    phases = phase_score(root, module_scores)

    module_rows = []
    for m in modules:
        cls, label = status_tag(m.score)
        module_rows.append(
            f"""
            <tr>
              <td>{m.module_id}</td>
              <td>{html.escape(m.name)}</td>
              <td>{m.score}%</td>
              <td><span class="status-tag {cls}">{label}</span></td>
              <td>{html.escape(m.description)}</td>
            </tr>
            """
        )

    phase_bars = []
    for name, score in phases.items():
        phase_bars.append(
            f"""
            <div class="bar-row">
              <div class="bar-head"><span>{html.escape(name)}</span><span>{score}%</span></div>
              <div class="bar-bg"><div class="bar-fill" style="width:{score}%; background:{color(score)}"></div></div>
            </div>
            """
        )

    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>XvirMind 项目进展总览（自动生成）</title>
  <style>
    :root {{
      --bg: #f4f7fb; --card: #fff; --text: #1f2d3d; --muted: #5e6d82; --primary: #2f78ff;
      --ok: #0ea77a; --warn: #f4a100; --risk: #e55353; --line: #e6ecf5;
    }}
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; font-family: "PingFang SC","Microsoft YaHei","Noto Sans CJK SC",sans-serif; color: var(--text); background: var(--bg); }}
    .container {{ max-width: 1280px; margin: 20px auto; padding: 0 16px 24px; }}
    .header {{
      background: linear-gradient(135deg,#1f4fa8,#2f78ff); color:#fff; border-radius:14px; padding:20px 24px;
      box-shadow:0 8px 20px rgba(47,120,255,.25);
    }}
    .header h1 {{ margin:0 0 8px; font-size:28px; }}
    .header p {{ margin:0; font-size:13px; line-height:1.6; opacity:.96; }}
    .grid {{ display:grid; gap:14px; margin-top:14px; }}
    .kpi-grid {{ grid-template-columns:repeat(4,minmax(0,1fr)); }}
    .main-grid {{ grid-template-columns:1fr 1fr; align-items:start; }}
    .card {{ background:var(--card); border-radius:12px; border:1px solid var(--line); padding:16px; box-shadow:0 1px 2px rgba(0,0,0,.03); }}
    .card h2 {{ margin:0 0 10px; font-size:17px; }}
    .kpi .label {{ color:var(--muted); font-size:13px; margin-bottom:8px; }}
    .kpi .value {{ font-size:28px; font-weight:700; margin-bottom:6px; }}
    .kpi .sub {{ color:var(--muted); font-size:12px; }}
    .overall-wrap {{ display:flex; gap:20px; align-items:center; }}
    .donut {{ width:140px; height:140px; border-radius:50%; background:conic-gradient(var(--primary) calc(var(--p)*1%), #e8eef8 0); display:grid; place-items:center; position:relative; }}
    .donut::after {{ content:""; width:98px; height:98px; border-radius:50%; background:#fff; position:absolute; }}
    .donut span {{ position:relative; z-index:2; font-size:24px; font-weight:700; color:var(--primary); }}
    .legend p {{ margin:0 0 6px; font-size:13px; color:var(--muted); line-height:1.6; }}
    .bar-row {{ margin:10px 0 12px; }}
    .bar-head {{ display:flex; justify-content:space-between; font-size:13px; margin-bottom:6px; color:#33475b; }}
    .bar-bg {{ width:100%; height:10px; border-radius:999px; background:#edf2fa; overflow:hidden; }}
    .bar-fill {{ height:100%; border-radius:999px; }}
    .status-tag {{ padding:2px 8px; border-radius:999px; font-size:12px; font-weight:600; border:1px solid transparent; }}
    .s-high {{ color:var(--ok); border-color:#bcebdc; background:#ebfbf5; }}
    .s-mid {{ color:#bd7d00; border-color:#ffe3a9; background:#fff8e8; }}
    .s-low {{ color:var(--risk); border-color:#f8c8c8; background:#fff1f1; }}
    table {{ width:100%; border-collapse:collapse; font-size:13px; }}
    th,td {{ text-align:left; border-bottom:1px solid var(--line); padding:8px 6px; vertical-align:top; }}
    th {{ color:var(--muted); font-weight:600; }}
    .list {{ margin:0; padding-left:18px; color:#33475b; font-size:13px; line-height:1.8; }}
    .footnote {{ margin-top:10px; font-size:12px; color:var(--muted); line-height:1.6; }}
    @media (max-width:980px) {{ .kpi-grid,.main-grid {{ grid-template-columns:1fr; }} }}
  </style>
</head>
<body>
  <div class="container">
    <div class="header">
      <h1>XvirMind 项目进展总览（自动生成）</h1>
      <p>更新时间：{now} ｜ 统计口径：基于当前仓库落地文件自动扫描（适合不定时查看进展）</p>
    </div>

    <div class="grid kpi-grid">
      <div class="card kpi"><div class="label">总体完成度（估算）</div><div class="value">{overall}%</div><div class="sub">M1-M8 模块平均得分</div></div>
      <div class="card kpi"><div class="label">已注册流程</div><div class="value">{registry_count}</div><div class="sub">来自 pipelines/registry.yaml</div></div>
      <div class="card kpi"><div class="label">Snakemake 规则数</div><div class="value">{snk_rules}</div><div class="sub">`snakemake/rules/*.smk`</div></div>
      <div class="card kpi"><div class="label">协作/报告文档</div><div class="value">{collab_count + report_count}</div><div class="sub">collab + 报告样例</div></div>
    </div>

    <div class="grid main-grid">
      <div class="card">
        <h2>总体完成度</h2>
        <div class="overall-wrap">
          <div class="donut" style="--p:{overall}"><span>{overall}%</span></div>
          <div class="legend">
            <p><strong>70%+</strong>：进展良好，接近可交付</p>
            <p><strong>30-69%</strong>：部分完成，仍需核心补齐</p>
            <p><strong>&lt;30%</strong>：待建设或仅完成规划</p>
          </div>
        </div>
      </div>
      <div class="card">
        <h2>阶段进展（自动估算）</h2>
        {"".join(phase_bars)}
      </div>
    </div>

    <div class="card" style="margin-top:14px;">
      <h2>模块进展明细（M1-M8）</h2>
      <table>
        <thead><tr><th style="width:10%">模块</th><th style="width:16%">名称</th><th style="width:12%">完成度</th><th style="width:16%">状态</th><th>说明</th></tr></thead>
        <tbody>
          {"".join(module_rows)}
        </tbody>
      </table>
    </div>

    <div class="grid main-grid">
      <div class="card">
        <h2>当前风险提醒</h2>
        <ul class="list">
          <li>前后端与服务化层若长期缺位，将影响业务可视化交付与运维效率。</li>
          <li>门禁/测试层未完全落地时，版本质量波动风险较高。</li>
          <li>模型训练与判读标准若未固化，AI 输出一致性难以保证。</li>
        </ul>
      </div>
      <div class="card">
        <h2>建议下一步</h2>
        <ul class="list">
          <li>优先补齐 `gate/` 与 `skills/`，建立可执行质量关卡。</li>
          <li>完成流程契约检查脚本，确保新增流程可自动验收。</li>
          <li>推进后端 API 与前端看板最小闭环，支持对外演示。</li>
        </ul>
      </div>
    </div>

    <p class="footnote">
      生成脚本：`scripts/generate_progress_dashboard.py` ｜ 输出文件：`项目进展总览.html`
    </p>
  </div>
</body>
</html>
"""


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    out = root / "项目进展总览.html"
    out.write_text(render_html(root), encoding="utf-8")
    print(f"[OK] Dashboard generated: {out}")


if __name__ == "__main__":
    main()
