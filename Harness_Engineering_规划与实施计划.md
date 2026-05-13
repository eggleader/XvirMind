# XvirMind Harness Engineering 规划与实施计划

> 基于《万字干货！Harness Engineering如何工程化落地？》理念，结合 XvirMind 宏转录组病毒检测 Agent 系统的现有架构，设计从0到1的 Harness 工程化落地方案。

---

## 0. 现状诊断与核心问题

### 0.1 当前架构盘点

| 组件 | 现状 | 问题 |
|------|------|------|
| **XvirMindAgent** | FC 循环可用，最多15轮工具调用 | 单 Agent 干到底，角色冲突严重 |
| **AskAgent** | 简化实现，关键词匹配判断澄清 | 不真正理解需求，几乎不生效 |
| **PlanAgent** | 简化实现，数据流校验永远返回 True | 规划能力几乎为零，形同虚设 |
| **CraftAgent** | 纯 Stub，直接返回 `{"status": "success"}` | 完全未接入主流程 |
| **ResultEvaluator** | 仅检查错误关键词 | 无领域级校验能力 |
| **WorkflowEngine** | YAML 定义 + 顺序执行可用 | 无打回/重跑机制，无阶段状态管理 |
| **Snakemake 流水线** | 生产级，已沉淀 `workflow1-6` 实战模板 | 与 Agent 层割裂，缺统一注册、流程契约与复用规范 |
| **ToolRegistry** | 18个工具已注册 | 工具描述不足，缺乏输入输出契约 |
| **知识库** | 4个MD文件，内容较全 | 直接全量灌入 system prompt，上下文膨胀 |
| **知识图谱** | 3个YAML配置 | 仅为数据文件，无查询能力 |
| **MCP** | 不存在 | AI 被锁在本地代码仓和对话上下文 |
| **Scripts/门禁** | ~25个分析脚本 | 仅为流程步骤脚本，无验证门禁 |
| **Rule** | 不存在 | 无工程规矩，AI 行为不可约束 |
| **Skill** | 不存在 | 固定动作每次临场发挥，不稳定 |
| **CLAUDE.md** | 不存在 | Claude Code 缺乏项目上下文 |

### 0.2 核心问题提炼

1. **单 Agent 角色冲突**：一个 Agent 既做需求理解、又做规划、又做开发、又做验证，质量无法收口
2. **Rule 缺位**：AI 没有工程规矩，改完代码不会主动编译/测试/验证
3. **Skill 缺位**：编译、测试、验证等固定动作每次让 AI 自由发挥，结果不稳定
4. **Workflow 无打回**：只有线性前进，没有暂停/打回/重跑的接力规则
5. **Scripts 无门禁**：只有分析脚本，没有"做没做对"的硬检查
6. **Agent 与 Snakemake 割裂**：Agent 层和实际生产流水线是两套独立系统
7. **MCP 缺位**：AI 无法安全接入 CI、数据库管理、报告发布等外部系统
8. **上下文膨胀**：知识库全量灌入 system prompt，随内容增长越来越不可控

---

## 1. 整体架构设计：Harness 全景图

```
┌─────────────────────────────────────────────────────────────────────────┐
│                          XvirMind Harness 全景                          │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                         │
│  ┌───────────────────────────────────────────────────────────────────┐  │
│  │  Layer 1: SPEC 规格设计文档                                       │  │
│  │  定义：需求目标、边界、版本意图、验收标准                          │  │
│  │  产出：docs/spec/ 目录下的结构化规格文档                           │  │
│  └───────────────────────────────────────────────────────────────────┘  │
│                                    │                                    │
│  ┌───────────────────────────────────────────────────────────────────┐  │
│  │  Layer 2: Rule 规矩层                                            │  │
│  │  定义：底线、红线、必须遵守的工程规矩                              │  │
│  │  产出：rules/ 目录下的 .md 规则文件 + CLAUDE.md                   │  │
│  └───────────────────────────────────────────────────────────────────┘  │
│                                    │                                    │
│  ┌───────────────────────────────────────────────────────────────────┐  │
│  │  Layer 3: Skill 标准操作层                                        │  │
│  │  定义：编译、测试、验证、报告等固定动作的标准步骤                  │  │
│  │  产出：skills/ 目录下的 YAML 定义 + 执行脚本                      │  │
│  └───────────────────────────────────────────────────────────────────┘  │
│                                    │                                    │
│  ┌───────────────────────────────────────────────────────────────────┐  │
│  │  Layer 4: Sub Agent 协作层                                       │  │
│  │  定义：需求分析 / 规划 / 开发 / 审查 / 测试 / PM 六大角色        │  │
│  │  产出：core/agents/ 目录下的 Agent 实现 + 契约文件                │  │
│  └───────────────────────────────────────────────────────────────────┘  │
│                                    │                                    │
│  ┌───────────────────────────────────────────────────────────────────┐  │
│  │  Layer 5: Workflow 流程层                                         │  │
│  │  定义：接棒规则、阶段迁移、打回条件、重跑路径                      │  │
│  │  产出：workflow/ 目录下的三层定义（人/系统/角色）                  │  │
│  └───────────────────────────────────────────────────────────────────┘  │
│                                    │                                    │
│  ┌───────────────────────────────────────────────────────────────────┐  │
│  │  Layer 6: Scripts 门禁层                                          │  │
│  │  定义：统一入口的硬检查脚本，做没做对不由 AI 说了算                │  │
│  │  产出：gate/ 目录下的验证脚本 + 总门禁 gate_all.sh                │  │
│  └───────────────────────────────────────────────────────────────────┘  │
│                                    │                                    │
│  ┌───────────────────────────────────────────────────────────────────┐  │
│  │  Layer 7: MCP 外接层                                              │  │
│  │  定义：让 AI 安全接入 Snakemake、数据库管理、CI 等外部系统        │  │
│  │  产出：mcp/ 目录下的 MCP Server 实现                              │  │
│  └───────────────────────────────────────────────────────────────────┘  │
│                                    │                                    │
│  ┌───────────────────────────────────────────────────────────────────┐  │
│  │  Layer 8: dev-map 项目记忆层                                      │  │
│  │  定义：项目结构地图、已实现清单、影响面索引、错题集                │  │
│  │  产出：docs/dev-map/ 目录下的结构化文档                           │  │
│  └───────────────────────────────────────────────────────────────────┘  │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
```

### 1.1 以 Workflows 现有模式作为流水线工程基线

`/data/user/guojindan/Projects/Workflows` 已经沉淀了可复用的生信流程工程化模式（workflow1_upstream 到 workflow6_virus_annotation），应直接升级为 XvirMind 的“流水线标准件”，而不是另起一套新规范。

**统一工程骨架（每个流程必须具备）**：

```
workflowX_xxx/
├── Snakefile
├── config/config.yaml
├── rules/*.smk
├── data/*.txt
├── scripts/ (可链接共享脚本)
├── database/ (可链接共享数据库索引)
├── example/ 或 results/
└── README.md
```

**统一配置契约（config.yaml 最少包含）**：
- `input/sample_list`（输入清单）
- `outdir/wdir/output_dir`（输出根目录）
- `software.*`（工具路径）
- `database.*`（数据库路径）
- `threads/resource.*`（资源配置）
- `params.*`（关键参数）

**统一可运维文档契约（README 最少包含）**：
- 流程步骤图 + 步骤编号（如 U/H/K/Q/V）
- 必改参数清单
- 最小 dry-run 命令（`snakemake -n`）
- 正式运行命令（`-j` 线程）
- 输入格式约束和输出目录说明
- 常见故障与恢复方式

**统一流程编排关系（作为主线默认依赖）**：
- `workflow1_upstream` 产出 clean reads / contigs
- 下游按场景触发 `workflow2/3/4/5`
- `workflow6_virus_annotation` 作为注释增强流程接入

该基线将成为后续所有“新增生信计算流程”的准入模板：先满足骨架与契约，再进入 Harness 调度层。

---

## 2. 目录结构规划

在现有目录基础上新增以下结构和文件：

```
XvirMind/
├── CLAUDE.md                          # [新增] Claude Code 项目上下文
├── rules/                             # [新增] Rule 规矩层
│   ├── 01_coding_standards.md         # 编码规范
│   ├── 02_pipeline_rules.md           # 流水线规矩
│   ├── 03_tool_rules.md               # 工具使用规矩
│   ├── 04_safety_rules.md             # 安全红线
│   └── 05_review_rules.md             # 审查规矩
├── skills/                            # [新增] Skill 标准操作层
│   ├── compile_skill.yaml             # 编译/运行 Skill
│   ├── test_skill.yaml                # 测试 Skill
│   ├── verify_skill.yaml              # 验证 Skill
│   ├── report_skill.yaml              # 报告生成 Skill
│   ├── pipeline_skill.yaml            # 流水线执行 Skill
│   └── execute/                       # Skill 执行脚本
│       ├── compile.sh
│       ├── test.sh
│       ├── verify.sh
│       └── report.sh
├── core/agents/                       # [新增] Sub Agent 协作层
│   ├── __init__.py
│   ├── ask_agent.py                   # [重构] 需求分析 Agent
│   ├── plan_agent.py                  # [重构] 规划 Agent
│   ├── dev_agent.py                   # [新增] 开发 Agent
│   ├── review_agent.py               # [新增] 审查 Agent
│   ├── test_agent.py                  # [新增] 测试 Agent
│   ├── pm_agent.py                    # [新增] PM/流程 Agent
│   ├── contracts/                     # [新增] Agent 契约文件
│   │   ├── ask_contract.md
│   │   ├── plan_contract.md
│   │   ├── dev_contract.md
│   │   ├── review_contract.md
│   │   ├── test_contract.md
│   │   └── pm_contract.md
│   └── prompts/                       # [新增] Agent 专属提示词
│       ├── ask_prompt.md
│       ├── plan_prompt.md
│       ├── dev_prompt.md
│       ├── review_prompt.md
│       ├── test_prompt.md
│       └── pm_prompt.md
├── workflow/                           # [重构] 流程层
│   ├── definitions/                   # [新增] 流程定义文件
│   │   ├── flow_virus_analysis.yaml   # 病毒分析主流程
│   │   ├── flow_tool_dev.yaml         # 工具开发流程
│   │   └── flow_bugfix.yaml           # 缺陷修复流程
│   ├── states/                        # [新增] 阶段状态定义
│   │   └── virus_analysis_states.yaml
│   ├── metatranscriptome.yaml         # [保留] 现有工作流
│   ├── quality_check.yaml             # [保留]
│   └── virus_detection.yaml           # [保留]
├── pipelines/                         # [新增] Snakemake 流水线注册层（对齐 Workflows 模式）
│   ├── registry.yaml                  # 流水线注册表（id/入口/config/输入输出契约）
│   ├── workflow1_upstream/            # [迁入或软链接] 预处理流程
│   ├── workflow2_virusid/             # [迁入或软链接] 病毒鉴定流程
│   ├── workflow3_hostid/              # [迁入或软链接] 宿主鉴定流程
│   ├── workflow4_kraken_bracken/      # [迁入或软链接] 微生物分类流程
│   ├── workflow5_virus_quantification/# [迁入或软链接] 病毒定量流程
│   ├── workflow6_virus_annotation/    # [迁入或软链接] 病毒注释流程
│   └── templates/
│       └── workflow_template/         # [新增] 新流程模板（Snakefile/config/rules/data/README）
├── gate/                              # [新增] Scripts 门禁层
│   ├── gate_all.sh                    # 总门禁脚本
│   ├── gate_code_style.sh             # 代码风格检查
│   ├── gate_tool_contract.sh          # 工具契约检查
│   ├── gate_pipeline.sh               # 流水线验证
│   ├── gate_test.sh                   # 测试门禁
│   ├── gate_bio_rules.sh              # 生信规范检查
│   └── gate_file_integrity.sh         # 文件完整性检查
├── mcp/                               # [新增] MCP 外接层
│   ├── __init__.py
│   ├── server.py                      # MCP Server 主入口
│   ├── tools/                         # MCP 工具定义
│   │   ├── snakemake_runner.py        # Snakemake 流水线执行
│   │   ├── db_manager.py             # 数据库管理
│   │   ├── result_viewer.py          # 结果查看器
│   │   └── report_publisher.py       # 报告发布
│   └── config.json                    # MCP 配置
├── docs/                              # [扩展] 文档层
│   ├── spec/                          # [新增] SPEC 规格文档
│   │   ├── SPEC-v1.0.md              # 病毒检测系统规格
│   │   └── SPEC-tool-dev.md          # 工具开发规格
│   ├── dev-map/                       # [新增] 项目记忆层
│   │   ├── README.md                  # 项目总览地图
│   │   ├── architecture.md            # 架构决策记录
│   │   ├── implemented.md             # 已实现功能清单
│   │   ├── impact_map.md              # 影响面索引
│   │   └── pitfall_log.md             # 错题集/踩坑记录
│   └── workflow_structure.md          # [保留]
├── tests/                             # [新增] 测试目录
│   ├── unit/                          # 单元测试
│   ├── integration/                   # 集成测试
│   └── fixtures/                      # 测试数据
├── core/                              # [重构] 核心 Agent 模块
│   ├── agent.py                       # [重构] 主 Agent → 流程调度器
│   ├── ask_agent.py                   # [迁移→core/agents/]
│   ├── plan_agent.py                  # [迁移→core/agents/]
│   ├── craft_agent.py                 # [删除→拆分为 dev/review/test]
│   ├── evaluator.py                   # [重构] 领域感知评估器
│   ├── session_manager.py             # [保留]
│   ├── tools_manager.py               # [重构] 增强工具描述与契约
│   ├── workflow_engine.py             # [新增] 增强版工作流引擎
│   └── state_manager.py               # [新增] 流程状态管理器
└── ...
```

---

## 3. 分步实施计划

### 阶段 0：基础铺垫（第1周）

> **目标**：建立项目上下文，让 Claude Code 理解这个项目

#### 0.1 创建 CLAUDE.md

这是整个 Harness 的起点。没有 CLAUDE.md，Claude Code 每次进入项目都是"新人"。

```markdown
# XvirMind - 宏转录组未知病毒自动鉴定系统

## 项目简介
XvirMind 是中疾控病毒病所委托的 LLM 驱动生物信息学 Agent 系统，目标是在收到 FASTQ 数据后 20 小时内完成从质控到病毒鉴定的全自动化分析。

## 技术栈
- Agent: OpenAI-compatible API (Ollama/qwen3:4b) + Function Calling
- 流水线: Snakemake (生产级) + YAML WorkflowEngine (Agent层)
- 环境: Conda (xvirmin) / Docker
- 语言: Python 3.10+, Shell

## 关键目录
- core/ — Agent 核心模块
- core/agents/ — Sub Agent 定义（需求/规划/开发/审查/测试/PM）
- tools/ — 工具模块（继承 ToolBase）
- workflow/ — YAML 工作流定义
- snakemake/ — Snakemake 生产流水线
- scripts/ — 分析脚本
- knowledge/ — 知识库
- knowledge_graph/ — 知识图谱配置
- rules/ — 工程规矩
- skills/ — 标准操作 Skill
- gate/ — 门禁验证脚本
- mcp/ — MCP Server
- docs/dev-map/ — 项目记忆

## 工作流
修改任何代码后，必须：
1. 运行对应的 Skill（编译/测试/验证）
2. 跑过 gate/ 下的门禁脚本
3. 更新 docs/dev-map/ 中的相关文档

## 规则
所有工程规矩见 rules/ 目录。核心规则：
- 改完代码必须编译、测试、验证，三步不全过不算完成
- 工具修改必须同步更新契约文件（core/agents/contracts/）
- 不允许 AI 自行判断"没问题"，必须过门禁脚本
- 生信工具路径统一在 snakemake/config/config.yaml 管理
```

#### 0.2 创建 dev-map 初始文档

`docs/dev-map/README.md`：

```markdown
# XvirMind 项目地图

## 架构概览
双引擎架构：Agent 层（YAML WorkflowEngine）+ 生产层（Snakemake）

## 已实现模块
| 模块 | 状态 | 关键文件 | 备注 |
|------|------|---------|------|
| XvirMindAgent FC 循环 | ✅ 可用 | core/agent.py | 单Agent模式，15轮FC |
| 18个工具注册 | ✅ 可用 | tools/*.py | 描述需增强 |
| YAML 工作流引擎 | ✅ 基础可用 | workflow/engine.py | 无打回/重跑 |
| Snakemake 全流程 | ✅ 生产级 | snakemake/rules/*.smk | U1-V1 完整 |
| 知识库 | ✅ 4篇文档 | knowledge/*.md | 全量灌入prompt，需拆分 |
| 知识图谱 | ⚠️ 数据存在 | knowledge_graph/*.yaml | 无查询接口 |
| AskAgent | ⚠️ 简化实现 | core/ask_agent.py | 关键词匹配 |
| PlanAgent | ⚠️ 简化实现 | core/plan_agent.py | 校验永远True |
| CraftAgent | ❌ Stub | core/craft_agent.py | 未接入 |
| MCP | ❌ 不存在 | — | — |
| Rule/Skill/Gate | ❌ 不存在 | — | — |
```

#### 0.3 交付物清单

| 交付物 | 路径 | 说明 |
|--------|------|------|
| CLAUDE.md | `/CLAUDE.md` | Claude Code 项目上下文 |
| dev-map README | `/docs/dev-map/README.md` | 项目总览地图 |
| dev-map architecture | `/docs/dev-map/architecture.md` | 架构决策记录 |
| dev-map implemented | `/docs/dev-map/implemented.md` | 已实现功能清单 |
| dev-map impact_map | `/docs/dev-map/impact_map.md` | 影响面索引 |
| dev-map pitfall_log | `/docs/dev-map/pitfall_log.md` | 错题集 |
| pipelines 注册表初版 | `/pipelines/registry.yaml` | 登记 workflow1-6 的输入输出契约与依赖 |
| 流程模板骨架 | `/pipelines/templates/workflow_template/` | 新增流程统一脚手架 |
| 协作分工文档 | `/docs/collab/module_ownership.md` | 双人模块 owner 与边界 |
| Git 协作策略 | `/docs/collab/git_strategy.md` | 分支、PR、合并、发布规则 |

---

### 阶段 1：Rule 规矩层（第2周）

> **目标**：给 AI 写一套工程规矩，让它知道什么不能乱来

Rule 的核心原则：
- **不是需求文档**，不是设计方案，更不是脚本
- **是带新人时先告诉他的基础原则**
- **是软约束**，不是硬门禁（Scripts 才是硬门禁）
- **宁可少写，不要多写**，Rule 越多，AI 遵守率越低

#### 1.1 Rule 文件设计

**`rules/01_coding_standards.md`** — 编码规范

```markdown
# 编码规范

## R-101: 改完代码必须完成编译、测试和事后验证
你改完代码以后，不能只说"我改好了"。
1. 你必须去编译（或运行语法检查）
2. 你必须去跑测试
3. 你必须去做事后验证
三步不全过，这次开发就不算完成。

## R-102: 不允许使用 emoji
所有代码文件、配置文件、输出报告中，不允许出现 emoji 字符。

## R-103: 文件头部必须声明编码
Python 文件头部必须有 `# -*- coding: utf-8 -*-`。

## R-104: 禁止硬编码路径
不允许在代码中硬编码绝对路径。所有路径通过 config.yaml 或环境变量获取。

## R-105: 工具修改必须同步契约
修改 tools/ 下的任何工具时，必须同步更新 core/agents/contracts/ 下的对应契约文件，
包括：工具名、输入输出格式、数据流约束。
```

**`rules/02_pipeline_rules.md`** — 流水线规矩

```markdown
# 流水线规矩

## R-201: 流水线步骤编号不可跳跃
Snakemake 流水线步骤编号 U1-U6, H1-H5, B1, M5-M8, V1 是固定编号。
新增步骤必须追加到末尾，不能插入中间编号。

## R-202: 质控必须先于一切分析
任何病毒分析流程，第一步必须是 fastp 质控。不允许跳过质控直接进入组装或鉴定。

## R-203: HMM 搜索必须指定数据库类型
调用 hmmsearch 时，必须明确指定 search_type 为 RNA 或 DNA。
不允许使用未指定类型的默认搜索。

## R-204: CheckV 评估不可跳过
病毒鉴定流程中，CheckV 基因组评估步骤不可标记为 skip 或 on_error: continue。

## R-205: 最终报告必须包含所有证据来源
病毒检测报告必须包含：HMM 命中、Diamond/BLAST 比对、CheckV 评估、ICTV 分类。
不允许只依赖单一证据源给出最终结论。

## R-206: 组装结果必须验证 N50 和总长
MEGAHIT 组装完成后，必须使用 seqkit stats 验证 N50 和 contig 总长。
如果 N50 < 500bp 或总长 < 100kb，必须在报告中标注异常。
```

**`rules/03_tool_rules.md`** — 工具使用规矩

```markdown
# 工具使用规矩

## R-301: 只能使用已注册的工具
AI 只能通过 ToolRegistry 调用已注册工具。不允许自己拼命令行执行未注册工具。
如需新工具，必须先实现 ToolBase 子类并注册。

## R-302: 工具调用参数必须符合 schema
每次工具调用的参数必须严格符合该工具的 parameters schema 定义。
不允许传入 schema 中未定义的参数。

## R-303: 数据库路径从配置读取
所有生信数据库路径（HMM、NR、NT、CheckV 等）必须从 snakemake/config/config.yaml 读取。
不允许硬编码数据库路径。

## R-304: 工具执行超时必须处理
所有工具执行必须设置超时。默认超时 3600 秒。
超时后必须返回明确的错误信息，不允许静默挂起。
```

**`rules/04_safety_rules.md`** — 安全红线

```markdown
# 安全红线

## R-401: 不允许删除原始 FASTQ 文件
任何情况下，不允许删除或覆盖用户的原始 FASTQ 输入文件。
质控后的 clean reads 必须输出到新文件。

## R-402: 不允许修改数据库文件
HMM 数据库、NR/NT 数据库等参考数据库是只读的。
不允许任何工具或脚本修改数据库文件。

## R-403: 不允许在报告中伪造数据
病毒检测报告中，未检测到的病毒类型必须标注为"未检出"。
不允许编造检测数据或修改已有结果。

## R-404: 敏感信息不可输出到报告
样本编号、患者信息等敏感数据不应出现在非加密的报告中。
```

**`rules/05_review_rules.md`** — 审查规矩

```markdown
# 审查规矩

## R-501: 代码审查必须独立于开发
开发 Agent 写完代码后，不能自己审查。
必须交由 review_agent 进行独立审查。

## R-502: 审查必须检查影响面
审查代码时，不仅要看改动本身，必须检查：
1. 改动是否影响流水线其他步骤
2. 是否需要同步修改 Snakemake rule
3. 是否需要更新知识库或契约文件

## R-503: 测试不能只测 happy path
每个工具或模块的测试必须包含：
1. 正常输入测试
2. 异常输入测试（空文件、格式错误、超大文件）
3. 边界条件测试
```

#### 1.2 Rule 加载机制

在 `core/agent.py` 中新增 Rule 加载逻辑：

```python
def _load_rules(self) -> str:
    """加载所有 Rule 文件，构建规矩上下文"""
    rules_dir = "rules"
    rules_context = []
    if os.path.exists(rules_dir):
        for filename in sorted(os.listdir(rules_dir)):
            if filename.endswith('.md'):
                filepath = os.path.join(rules_dir, filename)
                with open(filepath, 'r', encoding='utf-8') as f:
                    content = f.read()
                    rules_context.append(content)
    return "\n\n---\n\n".join(rules_context)
```

Rule 内容注入到 system prompt 中，但**只注入与当前阶段相关的 Rule**，不是全量注入。

#### 1.3 交付物清单

| 交付物 | 路径 |
|--------|------|
| 编码规范 | `rules/01_coding_standards.md` |
| 流水线规矩 | `rules/02_pipeline_rules.md` |
| 工具使用规矩 | `rules/03_tool_rules.md` |
| 安全红线 | `rules/04_safety_rules.md` |
| 审查规矩 | `rules/05_review_rules.md` |
| Rule 加载机制 | `core/agent.py` 中新增 `_load_rules()` |

---

### 阶段 2：Skill 标准操作层（第3周）

> **目标**：把编译、测试、验证等固定动作标准化，不让 AI 临场发挥

Skill 的核心原则：
- **不是 Rule**：Rule 说"你必须做"，Skill 说"你应该这样做"
- **是标准操作手册**：固定的步骤序列，不允许跳步
- **与 Rule 配合**：Rule 规定"改完代码必须验证"，Skill 规定"验证的具体步骤"

#### 2.1 Skill 定义格式

每个 Skill 是一个 YAML 文件 + 可选的执行脚本：

```yaml
# skills/compile_skill.yaml
name: compile
description: "编译/语法检查 - 验证代码无语法错误"
triggers:
  - 改完代码
  - 新增模块
  - 修改工具
when: "任何代码文件被修改后，必须执行此 Skill"
steps:
  - name: python_syntax_check
    description: "Python 语法检查"
    command: "python -m py_compile {file}"
    on_fail: "abort"
  - name: import_check
    description: "模块导入检查"
    command: "python -c 'import {module}'"
    on_fail: "abort"
  - name: tool_registry_check
    description: "工具注册完整性检查"
    command: "python -c 'from tools import discover_and_register_tools; discover_and_register_tools(); from tools.base import ToolRegistry; print(f\"已注册 {ToolRegistry.tool_count()} 个工具\")'"
    on_fail: "abort"
output:
  success: "编译检查全部通过"
  failure: "编译检查失败：{step_name} - {error}"
```

#### 2.2 核心 Skill 设计

**`skills/compile_skill.yaml`** — 编译/语法检查

| 步骤 | 命令 | 说明 |
|------|------|------|
| python_syntax_check | `python -m py_compile {file}` | 语法检查 |
| import_check | `python -c 'import {module}'` | 模块导入 |
| tool_registry_check | 验证工具注册完整性 | 注册数量和名称 |

**`skills/test_skill.yaml`** — 测试执行

| 步骤 | 命令 | 说明 |
|------|------|------|
| unit_tests | `pytest tests/unit/ -v` | 单元测试 |
| tool_test | `pytest tests/unit/test_tools.py -v` | 工具测试 |
| integration_test | `pytest tests/integration/ -v` | 集成测试 |

**`skills/verify_skill.yaml`** — 事后验证

| 步骤 | 命令 | 说明 |
|------|------|------|
| gate_check | `bash gate/gate_all.sh` | 总门禁 |
| contract_check | `bash gate/gate_tool_contract.sh` | 契约一致性 |
| bio_rules_check | `bash gate/gate_bio_rules.sh` | 生信规范 |

**`skills/pipeline_skill.yaml`** — 流水线执行

| 步骤 | 命令 | 说明 |
|------|------|------|
| dry_run | `snakemake -n` | 干运行检查 |
| pipeline_run | `snakemake --cores {threads}` | 实际执行 |
| result_verify | `bash gate/gate_pipeline.sh` | 结果验证 |

**`skills/report_skill.yaml`** — 报告生成

| 步骤 | 命令 | 说明 |
|------|------|------|
| data_collect | 收集所有分析结果 | 汇总步骤 |
| format_report | 生成结构化报告 | 格式化 |
| gate_check | `bash gate/gate_file_integrity.sh` | 报告完整性检查 |

#### 2.3 Skill 执行引擎

新增 `core/skill_engine.py`：

```python
class SkillEngine:
    """Skill 执行引擎 - 按 YAML 定义的标准步骤顺序执行"""

    def __init__(self):
        self.skills: Dict[str, dict] = {}
        self._load_skills()

    def _load_skills(self):
        """加载 skills/ 目录下所有 YAML 定义"""
        ...

    def execute_skill(self, skill_name: str, context: dict) -> SkillResult:
        """按步骤执行 Skill，不允许跳步"""
        ...

    def check_skill_required(self, action: str) -> list[str]:
        """根据当前动作判断需要执行哪些 Skill"""
        ...
```

#### 2.4 交付物清单

| 交付物 | 路径 |
|--------|------|
| 编译 Skill | `skills/compile_skill.yaml` + `skills/execute/compile.sh` |
| 测试 Skill | `skills/test_skill.yaml` + `skills/execute/test.sh` |
| 验证 Skill | `skills/verify_skill.yaml` + `skills/execute/verify.sh` |
| 流水线 Skill | `skills/pipeline_skill.yaml` + `skills/execute/pipeline.sh` |
| 报告 Skill | `skills/report_skill.yaml` + `skills/execute/report.sh` |
| Skill 执行引擎 | `core/skill_engine.py` |

---

### 阶段 3：Sub Agent 协作层（第4-5周）

> **目标**：从单 Agent 拆分为多角色协作，解决角色冲突问题

#### 3.1 Agent 角色拆分设计

参照原文"被问题一步步逼出来的"思路，拆分为 6 个 Sub Agent：

```
                    ┌──────────────┐
                    │  PM Agent    │  流程调度、进度管理
                    │  (流程管家)  │
                    └──────┬───────┘
                           │
          ┌────────────────┼────────────────┐
          │                │                │
   ┌──────▼──────┐  ┌──────▼──────┐  ┌──────▼──────┐
   │  Ask Agent  │  │ Plan Agent  │  │  Dev Agent  │
   │  (需求分析) │  │  (技术规划) │  │  (开发执行) │
   └──────┬──────┘  └──────┬──────┘  └──────┬──────┘
          │                │                │
          └────────────────┼────────────────┘
                           │
                  ┌────────▼────────┐
                  │  Review Agent   │  代码审查、质量收口
                  │  (审查官)       │
                  └────────┬────────┘
                           │
                  ┌────────▼────────┐
                  │  Test Agent     │  测试验证、门禁执行
                  │  (测试官)       │
                  └─────────────────┘
```

#### 3.2 各 Agent 详细设计

##### AskAgent — 需求分析 Agent

**职责**：理解用户需求，明确分析目标，产出需求文档

**契约文件** `core/agents/contracts/ask_contract.md`：

```markdown
# AskAgent 契约

## 输入
- 用户原始输入（自然语言）
- conversation_history（对话历史）

## 输出
- status: "clarify" | "ready"
- requirements_doc: 结构化需求文档
  - sample_info: 样本信息（FASTQ路径、样本类型）
  - analysis_goal: 分析目标（病毒类型、分析深度）
  - constraints: 约束条件（时间、资源、特殊要求）
  - questions: 待澄清问题列表

## 约束
- 最多3轮交互
- 必须确认 FASTQ 文件路径
- 必须确认分析目标（全流程/仅质控/仅鉴定等）
- 不允许自行假设缺失信息
```

**核心实现要点**：

```python
class AskAgent:
    """需求分析 Agent - 真正理解用户需求"""

    def __init__(self, llm_client, knowledge_context):
        self.llm_client = llm_client
        self.knowledge = knowledge_context  # 只注入分析流程相关的知识
        self.max_rounds = 3

    def process(self, user_input, conversation_history):
        # 1. 用领域知识判断需求是否完整
        # 2. 识别缺失信息（样本路径? 分析类型? 时间约束?）
        # 3. 生成澄清问题或需求文档
        ...
```

##### PlanAgent — 技术规划 Agent

**职责**：根据需求文档规划分析步骤，校验数据流，产出执行计划

**契约文件** `core/agents/contracts/plan_contract.md`：

```markdown
# PlanAgent 契约

## 输入
- requirements_doc: AskAgent 产出的需求文档
- available_tools: ToolRegistry 中已注册的工具列表
- knowledge: 分析流程知识

## 输出
- plan: 执行计划
  - steps: 步骤列表，每步包含 tool/params/expected_output
  - dataflow: 数据流图（步骤间的输入输出连接）
  - estimated_time: 预估时间
  - risks: 风险点
- dataflow_valid: bool（数据流是否验证通过）

## 约束
- 必须校验每一步的输出格式与下一步的输入格式匹配
- 质控必须为第一步
- 不允许规划不存在的工具
- 必须给出预估时间和资源消耗
```

**核心实现要点** — 真正的数据流校验：

```python
class PlanAgent:
    """技术规划 Agent - 真正校验数据流"""

    def validate_dataflow(self, plan):
        """校验计划中的数据流完整性"""
        for i, step in enumerate(plan.steps[1:], 1):
            prev = plan.steps[i-1]
            # 检查：上一步的输出格式 == 这一步的输入格式
            prev_output_types = self._get_output_types(prev.tool, prev.params)
            curr_input_types = self._get_input_types(step.tool, step.params)
            if not self._types_compatible(prev_output_types, curr_input_types):
                return DataflowError(
                    f"步骤 {prev.name} 输出 {prev_output_types} "
                    f"与步骤 {step.name} 输入 {curr_input_types} 不匹配"
                )
        return DataflowValid()
```

##### DevAgent — 开发执行 Agent

**职责**：按照计划执行工具链，产出代码或分析结果

**契约文件** `core/agents/contracts/dev_contract.md`：

```markdown
# DevAgent 契约

## 输入
- plan: PlanAgent 产出的执行计划
- rules: 当前阶段相关的 Rule
- skills: 可用的 Skill 列表
- tools: ToolRegistry 中的工具

## 输出
- execution_log: 执行日志
  - steps_completed: 已完成步骤
  - steps_failed: 失败步骤及原因
  - artifacts: 产出物列表（文件路径 + 格式）
- self_assessment: 自评
  - confidence: 置信度 (0-1)
  - issues: 发现的问题

## 约束
- 必须按 plan 中的顺序执行
- 每个步骤执行后必须检查输出是否为空/异常
- 改完代码后必须执行 compile_skill
- 不允许跳过 plan 中的任何步骤（除非明确标记 optional）
- 遇到错误必须记录，不允许静默跳过
```

##### ReviewAgent — 审查 Agent

**职责**：独立审查 DevAgent 的产出，检查代码质量和影响面

**契约文件** `core/agents/contracts/review_contract.md`：

```markdown
# ReviewAgent 契约

## 输入
- execution_log: DevAgent 的执行日志
- changed_files: 变更的文件列表
- rules: 审查规矩

## 输出
- review_result:
  - verdict: "pass" | "issues_found" | "reject"
  - issues: 问题列表
    - severity: "critical" | "warning" | "info"
    - file: 文件路径
    - line: 行号
    - description: 问题描述
    - suggestion: 修复建议
  - impact_analysis: 影响面分析
    - affected_modules: 受影响的模块
    - affected_pipeline_steps: 受影响的流水线步骤
    - needs_contract_update: 是否需要更新契约

## 约束
- 必须独立于 DevAgent 运行，不能共享上下文
- 必须检查影响面（不能只看改动本身）
- 必须检查是否需要同步修改 Snakemake rule
- 必须检查是否需要更新知识库
```

##### TestAgent — 测试验证 Agent

**职责**：执行测试和门禁脚本，判断产出是否真正正确

**契约文件** `core/agents/contracts/test_contract.md`：

```markdown
# TestAgent 契约

## 输入
- execution_log: DevAgent 的执行日志
- review_result: ReviewAgent 的审查结果（如有）
- skills: 可用的 Skill 列表
- gates: 可用的门禁脚本

## 输出
- test_result:
  - overall: "pass" | "fail"
  - test_details: 各项测试结果
  - gate_results: 各门禁结果
  - failures: 失败项详情

## 约束
- 必须执行 verify_skill（事后验证）
- 必须跑过 gate_all.sh（总门禁）
- 不允许 AI 自行判断"没问题"，必须过门禁脚本
- 门禁不过就是不过，不允许绕过
```

##### PMAgent — 流程管家 Agent

**职责**：管理流程进度，决定前进/暂停/打回

**契约文件** `core/agents/contracts/pm_contract.md`：

```markdown
# PMAgent 契约

## 输入
- current_state: 当前流程状态
- agent_results: 各 Agent 的产出
- workflow_definition: 流程定义

## 输出
- decision:
  - action: "advance" | "pause" | "rollback" | "escalate"
  - next_stage: 下一阶段
  - rollback_to: 打回到哪个阶段（如 action=rollback）
  - reason: 决策理由
  - required_fixes: 需要修复的问题

## 约束
- Review verdict=reject 时，必须打回到 DevAgent
- Test fail 时，必须打回到 DevAgent
- 连续3次打回到同一阶段，必须 escalate 给人类
- 不允许为了赶进度而跳过审查或测试
```

#### 3.3 Agent 间的文档传递协议

每个 Agent 只看"当前该看的那一份材料"，不是全量上下文：

```
AskAgent 产出 → requirements_doc.md → PlanAgent 读取
PlanAgent 产出 → execution_plan.md → DevAgent 读取
DevAgent 产出 → execution_log.md → ReviewAgent 读取
ReviewAgent 产出 → review_report.md → TestAgent 读取
TestAgent 产出 → test_report.md → PMAgent 读取
PMAgent 决策 → decision.md → 路由到对应 Agent
```

#### 3.4 交付物清单

| 交付物 | 路径 |
|--------|------|
| AskAgent 实现 | `core/agents/ask_agent.py` |
| PlanAgent 实现 | `core/agents/plan_agent.py` |
| DevAgent 实现 | `core/agents/dev_agent.py` |
| ReviewAgent 实现 | `core/agents/review_agent.py` |
| TestAgent 实现 | `core/agents/test_agent.py` |
| PMAgent 实现 | `core/agents/pm_agent.py` |
| 6份契约文件 | `core/agents/contracts/*.md` |
| 6份专属提示词 | `core/agents/prompts/*.md` |
| Agent 间文档传递协议 | `core/agents/__init__.py` 中的路由逻辑 |

---

### 阶段 4：Workflow 流程层（第6周）

> **目标**：定义接棒规则，让前进/暂停/打回/重跑都有明确依据

#### 4.1 流程定义三层结构

在 Harness 中区分两类流程：
- **Agent 协作流程**：Ask/Plan/Dev/Review/Test/Report 的决策流
- **Snakemake 生产流程**：workflow1-6 的计算流

两类流程通过 `pipelines/registry.yaml` 打通：PlanAgent 只规划“调用哪个已注册流水线 + 参数映射”，DevAgent 只执行注册流水线，不直接拼命令。

**第一层：写给人看的流程总览** — `workflow/definitions/flow_virus_analysis.yaml`

```yaml
name: virus_analysis_flow
description: "病毒检测主流程 - 从需求到报告"

stages:
  - name: ask
    description: "需求分析"
    agent: ask_agent
    input: user_input
    output: requirements_doc
    advance_when: "status=ready 且 requirements_doc 非空"

  - name: plan
    description: "技术规划"
    agent: plan_agent
    input: requirements_doc
    output: execution_plan
    advance_when: "dataflow_valid=true 且 plan.steps 非空"
    rollback_to: ask  # 规划失败打回到需求分析

  - name: dev
    description: "开发执行"
    agent: dev_agent
    input: execution_plan
    output: execution_log
    advance_when: "execution_log.steps_completed > 0"
    skills_required: [compile_skill]
    rollback_to: plan  # 执行失败打回到规划

  - name: review
    description: "代码审查"
    agent: review_agent
    input: execution_log
    output: review_report
    advance_when: "review_result.verdict=pass 或 issues_found（非critical）"
    rollback_to: dev  # 审查拒绝打回到开发
    rollback_condition: "verdict=reject 或存在 critical issues"

  - name: test
    description: "测试验证"
    agent: test_agent
    input: execution_log + review_report
    output: test_report
    advance_when: "test_result.overall=pass 且 gate_all.sh 通过"
    rollback_to: dev  # 测试失败打回到开发

  - name: report
    description: "报告生成"
    agent: dev_agent  # 复用开发 Agent
    input: execution_log
    output: final_report
    advance_when: "report 存在且 gate_file_integrity.sh 通过"

rollback_rules:
  - condition: "连续3次打回到同一阶段"
    action: "escalate"
    target: "human"
  - condition: "任何阶段返回 safety_violation"
    action: "abort"
    target: "human"

escalation_rules:
  - condition: "总耗时超过预估时间 200%"
    action: "pause_and_notify"
  - condition: "any agent returns error 3 times consecutively"
    action: "escalate_to_human"
```

**第二层：写给系统看的状态机** — `workflow/states/virus_analysis_states.yaml`

```yaml
flow: virus_analysis_flow

states:
  ASK:
    agent: ask_agent
    transitions:
      CLARIFY: ASK      # 需要澄清，留在当前阶段
      READY: PLAN       # 需求明确，进入规划

  PLAN:
    agent: plan_agent
    transitions:
      PLAN_INVALID: ASK   # 规划无效，打回需求分析
      PLAN_VALID: DEV     # 规划有效，进入开发

  DEV:
    agent: dev_agent
    transitions:
      DEV_FAIL: PLAN      # 开发失败，打回规划
      DEV_DONE: REVIEW    # 开发完成，进入审查

  REVIEW:
    agent: review_agent
    transitions:
      REVIEW_REJECT: DEV    # 审查拒绝，打回开发
      REVIEW_PASS: TEST    # 审查通过，进入测试
      REVIEW_ISSUES: DEV   # 有非关键问题，打回开发修复

  TEST:
    agent: test_agent
    transitions:
      TEST_FAIL: DEV       # 测试失败，打回开发
      TEST_PASS: REPORT    # 测试通过，进入报告

  REPORT:
    agent: dev_agent
    transitions:
      REPORT_FAIL: DEV     # 报告生成失败，打回开发
      REPORT_DONE: DONE    # 报告完成，流程结束

  DONE:
    final: true

error_states:
  ESCALATED: "需要人类介入"
  ABORTED: "流程中止"
```

**第三层：写给角色看的接棒文档** — 嵌入各 Agent 的 prompt 中

```markdown
# PlanAgent 接棒文档

## 你接棒时该读什么
1. requirements_doc.md — AskAgent 产出的需求文档
2. rules/02_pipeline_rules.md — 流水线规矩
3. docs/dev-map/implemented.md — 已实现功能清单

## 你交棒时该写什么
1. execution_plan.md — 执行计划
2. dataflow_validation.md — 数据流校验结果

## 你不需要读什么
- 对话历史（AskAgent 已经把需求提炼成文档了）
- 全部知识库（只看分析流程相关的）
- 其他 Agent 的内部状态
```

#### 4.2 状态管理器

新增 `core/state_manager.py`：

```python
class StateManager:
    """流程状态管理器 - 跟踪当前阶段、历史决策、打回记录"""

    def __init__(self, flow_definition):
        self.current_state = "ASK"
        self.history = []       # 状态迁移历史
        self.rollback_count = {}  # 各阶段被打回次数
        self.documents = {}     # 各阶段的产出文档
        self.start_time = None

    def advance(self, transition, documents):
        """状态前进"""
        ...

    def rollback(self, to_state, reason):
        """打回到指定阶段"""
        self.rollback_count[to_state] = self.rollback_count.get(to_state, 0) + 1
        if self.rollback_count[to_state] >= 3:
            return self.escalate(f"连续3次打回到 {to_state}")
        ...

    def escalate(self, reason):
        """升级到人类"""
        ...

    def get_current_context(self):
        """获取当前阶段需要的上下文（只给当前该看的材料）"""
        state_def = self._get_state_definition(self.current_state)
        context = {
            "state": self.current_state,
            "required_documents": state_def.input_documents,
            "available_rules": state_def.applicable_rules,
            "available_skills": state_def.required_skills,
        }
        return context
```

#### 4.3 增强 WorkflowEngine

重构 `workflow/engine.py`，支持：
- 基于状态机的阶段迁移
- 打回和重跑
- 超时检测
- 升级机制

#### 4.4 交付物清单

| 交付物 | 路径 |
|--------|------|
| 病毒分析流程定义 | `workflow/definitions/flow_virus_analysis.yaml` |
| 工具开发流程定义 | `workflow/definitions/flow_tool_dev.yaml` |
| 缺陷修复流程定义 | `workflow/definitions/flow_bugfix.yaml` |
| 状态机定义 | `workflow/states/virus_analysis_states.yaml` |
| 流水线注册表 | `pipelines/registry.yaml` |
| workflow1-6 契约化接入 | `pipelines/workflow*/`（迁入或软链接） |
| 新流程模板 | `pipelines/templates/workflow_template/` |
| 状态管理器 | `core/state_manager.py` |
| 增强 WorkflowEngine | `core/workflow_engine.py`（重构） |

---

### 阶段 5：Scripts 门禁层（第7周）

> **目标**：让"做没做对"不由 AI 说了算，由脚本检查说了算

#### 5.1 总门禁脚本 `gate/gate_all.sh`

```bash
#!/bin/bash
# gate/gate_all.sh - 总门禁脚本
# 所有检查项必须全部通过，否则整体不通过

GATE_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_DIR="$(cd "$GATE_DIR/.." && pwd)"
EXIT_CODE=0

echo "=========================================="
echo "  XvirMind 总门禁检查"
echo "=========================================="

# 1. 代码风格检查
echo ""
echo "[1/7] 代码风格检查..."
bash "$GATE_DIR/gate_code_style.sh"
[ $? -ne 0 ] && EXIT_CODE=1

# 2. 工具契约检查
echo ""
echo "[2/7] 工具契约检查..."
bash "$GATE_DIR/gate_tool_contract.sh"
[ $? -ne 0 ] && EXIT_CODE=1

# 3. 测试门禁
echo ""
echo "[3/7] 测试门禁..."
bash "$GATE_DIR/gate_test.sh"
[ $? -ne 0 ] && EXIT_CODE=1

# 4. 生信规范检查
echo ""
echo "[4/7] 生信规范检查..."
bash "$GATE_DIR/gate_bio_rules.sh"
[ $? -ne 0 ] && EXIT_CODE=1

# 5. 流水线验证
echo ""
echo "[5/7] 流水线验证..."
bash "$GATE_DIR/gate_pipeline.sh"
[ $? -ne 0 ] && EXIT_CODE=1

# 6. 流程契约检查
echo ""
echo "[6/7] 流程契约检查..."
bash "$GATE_DIR/gate_workflow_contract.sh"
[ $? -ne 0 ] && EXIT_CODE=1

# 7. 文件完整性检查
echo ""
echo "[7/7] 文件完整性检查..."
bash "$GATE_DIR/gate_file_integrity.sh"
[ $? -ne 0 ] && EXIT_CODE=1

echo ""
echo "=========================================="
if [ $EXIT_CODE -eq 0 ]; then
    echo "  ✅ 总门禁通过"
else
    echo "  ❌ 总门禁未通过"
fi
echo "=========================================="

exit $EXIT_CODE
```

#### 5.2 各门禁脚本设计

**`gate/gate_code_style.sh`** — 代码风格检查

检查项：
- Python 文件是否有语法错误
- 是否有 emoji 字符
- 是否有硬编码路径（`/data/user/`, `/home/` 等）
- 是否有 `MessageBox.Show` 或调试用 `print` 残留
- 文件是否超长（> 500 行需标注原因）
- 文件头是否有编码声明

**`gate/gate_tool_contract.sh`** — 工具契约一致性检查

检查项：
- tools/ 下每个工具的 name 是否与 contracts/ 下的文件对应
- 工具的 parameters schema 是否与契约描述一致
- 工具的输入输出格式是否与契约定义匹配
- 新增工具是否已注册到 __init__.py

**`gate/gate_test.sh`** — 测试门禁

检查项：
- 是否存在 tests/ 目录
- 单元测试是否通过
- 测试覆盖率是否达标（> 60%）
- 测试数量是否异常减少（与上次对比）

**`gate/gate_bio_rules.sh`** — 生信规范检查

检查项：
- Snakemake rule 文件中是否所有步骤都有 log 输出
- 流水线步骤编号是否连续
- 工具调用中数据库路径是否来自配置文件
- 是否有硬编码的数据库路径
- HMM 搜索是否指定了 search_type
- CheckV 步骤是否标记为不可跳过

**`gate/gate_pipeline.sh`** — 流水线验证

检查项：
- `snakemake -n` 干运行是否通过
- 关键输出文件是否存在
- 结果文件是否为空
- 报告格式是否完整
- 注册流水线是否存在 `Snakefile/config/rules/README`
- `config.yaml` 是否包含 `software/database/threads(params)` 关键字段

**`gate/gate_workflow_contract.sh`** — 流程契约检查（新增）

检查项：
- `pipelines/registry.yaml` 中每个 workflow 是否可解析
- 注册入口（snakefile/config）路径是否存在
- 输入清单格式声明是否齐全（sample_list/contigs_list 等）
- 输出产物声明是否与实际目录一致
- 新增流程是否基于 `workflow_template` 创建并补齐 README 必改参数清单

**`gate/gate_file_integrity.sh`** — 文件完整性检查

检查项：
- 报告中是否包含所有证据来源
- 输出文件格式是否正确（xlsx/tsv/fasta 等）
- 敏感信息是否已脱敏
- .cs 文件是否在 .csproj 中（如适用）

#### 5.3 门禁与 Skill 的关系

```
Rule: "改完代码必须验证"
  ↓ 规定必须做什么
Skill: verify_skill
  ↓ 规定具体步骤
步骤3: "执行 gate_all.sh"
  ↓ 实际执行检查
Gate: gate_all.sh
  ↓ 返回硬结果
PASS 或 FAIL（AI 无法绕过）
```

#### 5.4 交付物清单

| 交付物 | 路径 |
|--------|------|
| 总门禁 | `gate/gate_all.sh` |
| 代码风格检查 | `gate/gate_code_style.sh` |
| 契约一致性检查 | `gate/gate_tool_contract.sh` |
| 测试门禁 | `gate/gate_test.sh` |
| 生信规范检查 | `gate/gate_bio_rules.sh` |
| 流水线验证 | `gate/gate_pipeline.sh` |
| 流程契约检查 | `gate/gate_workflow_contract.sh` |
| 文件完整性检查 | `gate/gate_file_integrity.sh` |

---

### 阶段 6：MCP 外接层（第8周）

> **目标**：让 AI 安全接入 Snakemake 流水线、数据库管理等外部系统

#### 6.1 MCP Server 设计

```python
# mcp/server.py
"""
XvirMind MCP Server
让 AI 安全接入外部工程系统
"""

class XvirMindMCPServer:
    """MCP Server - 把外部系统能力暴露给 AI"""

    tools = [
        # Snakemake 流水线控制
        "pipeline_list",          # 列出已注册 workflow
        "pipeline_validate",      # 对指定 workflow 执行契约+dry-run 检查
        "snakemake_dry_run",      # 干运行检查
        "snakemake_run",          # 执行流水线
        "snakemake_status",       # 查询执行状态
        "snakemake_report",       # 生成执行报告

        # 数据库管理
        "db_list",                # 列出可用数据库
        "db_check",               # 检查数据库完整性
        "db_download",            # 下载数据库（需确认）
        "db_index_check",         # 检查数据库索引

        # 结果查看
        "result_list",            # 列出分析结果
        "result_view",            # 查看结果详情
        "result_compare",         # 比较不同样本结果

        # 报告发布
        "report_generate",        # 生成报告
        "report_publish",         # 发布报告（需确认）

        # 系统状态
        "system_resources",       # 查看系统资源
        "conda_env_check",        # 检查 Conda 环境
        "docker_status",          # Docker 状态检查
    ]
```

#### 6.2 核心 MCP 工具详细设计

**Snakemake Runner** — `mcp/tools/snakemake_runner.py`

```python
def snakemake_dry_run(config_path: str, targets: list = None) -> dict:
    """干运行检查 - 不实际执行，只检查流程是否可运行"""
    cmd = f"snakemake -n -s Snakefile --configfile {config_path}"
    if targets:
        cmd += f" {' '.join(targets)}"
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    return {
        "success": result.returncode == 0,
        "plan": result.stdout,
        "errors": result.stderr if result.returncode != 0 else None,
    }

def snakemake_run(config_path: str, cores: int = 8, targets: list = None) -> dict:
    """执行 Snakemake 流水线"""
    # 前置检查：数据库完整性、磁盘空间
    pre_check = _pre_flight_check()
    if not pre_check["ready"]:
        return {"success": False, "reason": pre_check["issues"]}

    cmd = f"snakemake --cores {cores} -s Snakefile --configfile {config_path}"
    if targets:
        cmd += f" {' '.join(targets)}"
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=72000)
    return {
        "success": result.returncode == 0,
        "output_dir": _find_output_dir(config_path),
    }
```

**Database Manager** — `mcp/tools/db_manager.py`

```python
def db_check(db_name: str) -> dict:
    """检查指定数据库的完整性和索引状态"""
    db_paths = _load_db_config()
    if db_name not in db_paths:
        return {"exists": False, "error": f"数据库 {db_name} 未配置"}

    path = db_paths[db_name]
    checks = {
        "exists": os.path.exists(path),
        "size_mb": _get_dir_size(path) if os.path.exists(path) else 0,
        "indexed": _check_indexes(path),
        "last_modified": _get_last_modified(path),
    }
    return checks
```

#### 6.3 MCP 配置

```json
// mcp/config.json
{
  "mcpServers": {
    "xvirmind": {
      "command": "python",
      "args": ["mcp/server.py"],
      "env": {
        "PROJECT_DIR": "/data/user/guojindan/Projects/XvirMind",
        "CONDA_ENV": "xvirmin",
        "SNAKEMAKE_DIR": "snakemake"
      }
    }
  }
}
```

#### 6.4 MCP 与 Rule 的配合

MCP 不是 Harness 的主体，而是外接能力接口。它本身也要被 Rule 和 Scripts 管住：

```markdown
## R-601: MCP 调用需要确认
以下 MCP 操作需要人类确认后才能执行：
- snakemake_run（执行流水线）
- db_download（下载数据库）
- report_publish（发布报告）

## R-602: MCP 不允许修改数据库
MCP 工具只能读取和检查数据库，不允许修改或删除数据库文件。

## R-603: 流水线执行前必须干运行
调用 snakemake_run 之前，必须先调用 snakemake_dry_run。
干运行不通过，不允许执行实际运行。
```

#### 6.5 交付物清单

| 交付物 | 路径 |
|--------|------|
| MCP Server 主入口 | `mcp/server.py` |
| Snakemake Runner | `mcp/tools/snakemake_runner.py` |
| 数据库管理器 | `mcp/tools/db_manager.py` |
| 结果查看器 | `mcp/tools/result_viewer.py` |
| 报告发布器 | `mcp/tools/report_publisher.py` |
| MCP 配置 | `mcp/config.json` |
| MCP 相关 Rule | `rules/06_mcp_rules.md` |

---

### 阶段 7：主 Agent 重构与集成（第9-10周）

> **目标**：把前面所有零件组装起来，让 XvirMindAgent 从单 Agent 变成流程调度器

#### 7.1 重构后的 XvirMindAgent

```python
class XvirMindAgent:
    """
    XvirMind Agent v2.0 - 流程调度器
    不再自己做分析，而是调度 Sub Agent 按 Workflow 执行
    """

    def __init__(self, config):
        # 加载 Rule
        self.rules = self._load_rules()

        # 初始化 Sub Agents
        self.agents = {
            "ask": AskAgent(llm_client, knowledge=self._load_knowledge_for("ask")),
            "plan": PlanAgent(llm_client, tools=ToolRegistry.to_openai_functions()),
            "dev": DevAgent(llm_client, tools=ToolRegistry.to_openai_functions(),
                           rules=self.rules, skills=SkillEngine()),
            "review": ReviewAgent(llm_client, rules=self._load_rules_for("review")),
            "test": TestAgent(llm_client, skills=SkillEngine(), gates=GateRunner()),
            "pm": PMAgent(llm_client),
        }

        # 加载 Workflow 定义
        self.workflow = self._load_workflow()

        # 初始化状态管理器
        self.state_manager = StateManager(self.workflow)

        # 初始化 Skill 引擎
        self.skill_engine = SkillEngine()

    def chat(self, user_input: str) -> str:
        """
        处理用户输入 - 多 Agent 协作模式
        """
        # 1. PM Agent 初始化流程
        self.state_manager.start_flow("virus_analysis_flow")

        # 2. 按状态机推进
        while not self.state_manager.is_done():
            current_state = self.state_manager.current_state
            agent_name = self._get_agent_for_state(current_state)

            # 获取当前阶段需要的上下文（只给当前该看的材料）
            context = self.state_manager.get_current_context()

            # 执行当前阶段的 Agent
            agent = self.agents[agent_name]
            result = agent.process(context)

            # 保存产出文档
            self.state_manager.save_documents(current_state, result.documents)

            # PM Agent 决策：前进/打回/升级
            decision = self.agents["pm"].decide(
                current_state=current_state,
                agent_result=result,
                state_manager=self.state_manager,
            )

            if decision.action == "advance":
                self.state_manager.advance(decision.next_stage, result.documents)
            elif decision.action == "rollback":
                self.state_manager.rollback(decision.rollback_to, decision.reason)
            elif decision.action == "escalate":
                return self._escalate_to_human(decision.reason)
            elif decision.action == "pause":
                return self._pause_and_notify(decision.reason)

        # 3. 流程完成，生成最终报告
        return self._generate_final_report()
```

#### 7.2 知识库上下文优化

**现状问题**：4个知识库文件全量灌入 system prompt，上下文膨胀

**解决方案**：按阶段按需注入

```python
def _load_knowledge_for(self, stage: str) -> str:
    """按阶段加载相关知识，不是全量注入"""
    knowledge_map = {
        "ask": ["knowledge/README.md"],  # 只需要分析流程概览
        "plan": ["knowledge/README.md", "knowledge/ictv_guide.md"],  # 规划需要ICTV分类
        "dev": ["knowledge/gene_functions.md", "knowledge/error_troubleshooting.md"],
        "review": ["knowledge/README.md"],  # 审查只需要检查流程合规
        "test": ["knowledge/error_troubleshooting.md"],  # 测试需要排错知识
    }
    files = knowledge_map.get(stage, [])
    return self._load_files(files)
```

#### 7.3 与 Snakemake 的打通

通过 MCP 层，Agent 可以驱动 Snakemake 流水线：

```
用户: "分析这个FASTQ文件"
  → AskAgent: 确认文件路径和分析目标
  → PlanAgent: 从 registry 规划 workflow1 + (workflow2/3/4/5) + workflow6 的组合
  → DevAgent: 调用 MCP pipeline_validate(workflow_id)
  → DevAgent: 调用 MCP snakemake_dry_run 检查
  → DevAgent: 调用 MCP snakemake_run 执行
  → ReviewAgent: 检查执行日志和输出文件
  → TestAgent: 运行 gate/gate_pipeline.sh 验证结果
  → PMAgent: 确认通过，生成报告
```

#### 7.4 交付物清单

| 交付物 | 路径 |
|--------|------|
| 重构后的 XvirMindAgent | `core/agent.py` |
| 状态管理器 | `core/state_manager.py` |
| 知识库按需加载 | `core/knowledge_loader.py` |
| Skill 执行引擎 | `core/skill_engine.py` |
| 门禁运行器 | `core/gate_runner.py` |
| 集成测试 | `tests/integration/test_harness.py` |

---

## 4. 实施时间线总览

```
Week 1   │ 阶段0: 基础铺垫
         │   CLAUDE.md + dev-map 初始文档 + 协作分工/分支策略
         │
Week 2   │ 阶段1: Rule 规矩层
         │   5份 Rule 文件 + 加载机制
         │
Week 3   │ 阶段2: Skill 标准操作层
         │   5个 Skill YAML + 执行脚本 + SkillEngine
         │
Week 4-5 │ 阶段3: Sub Agent 协作层
         │   6个 Agent 实现 + 6份契约 + 6份提示词
         │
Week 6   │ 阶段4: Workflow 流程层
         │   3个流程定义 + 状态机 + StateManager + 增强WorkflowEngine + pipelines registry
         │
Week 7   │ 阶段5: Scripts 门禁层
         │   8个门禁脚本（含 workflow 契约检查）
         │
Week 8   │ 阶段6: MCP 外接层
         │   MCP Server + 流水线注册/校验工具 + 配置
         │
Week 9-10│ 阶段7: 主 Agent 重构与集成
         │   XvirMindAgent v2.0 + 知识库优化 + 集成测试
         │
Week 11-12│ 阶段8: 试运行与加固
         │   端到端测试 + 错题集补全 + 文档完善
         │
贯穿全程 │ 协作节奏
         │   每周一次集成窗口 + 每日异步状态更新 + 双周稳定分支发布
```

---

## 5. 各零件间的协作关系

```
用户输入
  │
  ▼
┌─────────────────────────────────────────────────────┐
│ PMAgent (流程管家)                                   │
│   读取: workflow/definitions/*.yaml                  │
│   决策: advance / rollback / pause / escalate        │
│   依据: StateManager 当前状态 + 各Agent产出          │
└──────────┬──────────────────────────────────────────┘
           │ 调度
           ▼
┌─────────────────────────────────────────────────────┐
│ 当前阶段的 Sub Agent                                 │
│   读取: contracts/ 中的契约文件                       │
│   读取: prompts/ 中的专属提示词                       │
│   读取: rules/ 中当前阶段适用的 Rule                  │
│   读取: 上一个 Agent 的产出文档                       │
│   可用: skills/ 中的标准操作                          │
│   可用: ToolRegistry 中的已注册工具                   │
│   可用: MCP Server 的外接能力                         │
│   产出: 当前阶段的文档 + 执行结果                      │
└──────────┬──────────────────────────────────────────┘
           │ 产出
           ▼
┌─────────────────────────────────────────────────────┐
│ TestAgent (测试官) + Gate Scripts (门禁)              │
│   执行: skills/verify_skill                          │
│   执行: gate/gate_all.sh                             │
│   输出: PASS / FAIL                                  │
│   注意: AI 无法绕过门禁脚本的结果                      │
└──────────┬──────────────────────────────────────────┘
           │ 结果
           ▼
┌─────────────────────────────────────────────────────┐
│ PMAgent 再次决策                                     │
│   PASS → advance 到下一阶段                           │
│   FAIL → rollback 到开发阶段                          │
│   连续3次 → escalate 给人类                           │
└─────────────────────────────────────────────────────┘
```

---

## 6. 双人协作分工与代码更新合并策略

> 场景约束：项目由两人协作，其中一人不在当前服务器，必须通过 Git 远程协作完成任务拆分、评审、合并和发布。

### 6.1 模块化任务分工（按“低耦合+可并行”拆分）

| 模块 | 主要内容 | 建议 Owner | 协作边界 |
|------|----------|-----------|---------|
| M1 Harness 内核 | `core/agent.py`、`core/state_manager.py`、`core/workflow_engine.py` | 你（本机） | 只通过契约与 M2/M3 交互 |
| M2 Agent 契约层 | `core/agents/*`、`contracts/*`、`prompts/*` | 协作者（异地） | 不直接改 Snakemake 细节 |
| M3 流水线注册层 | `pipelines/registry.yaml`、`workflow/definitions/*` | 你（本机） | 只注册已验证 workflow |
| M4 生产流程层 | `pipelines/workflow1-6`、`rules/*.smk`、`config/*.yaml` | 协作者（异地） | 不直接改 Agent 调度逻辑 |
| M5 质量门禁层 | `gate/*`、`skills/*`、`tests/*` | 共同维护（你主责） | 所有模块改动都需经过 |
| M6 文档与运维 | `docs/spec`、`docs/dev-map`、`docs/collab` | 共同维护（协作者主责） | 每次合并必须同步更新 |

**分工原则**：
- 单个任务只允许一个主 Owner，另一个人只做 review，避免并行改同文件
- 跨模块任务拆成“主 PR + 依赖 PR”，先合并契约层再合并实现层
- `pipelines/workflow*` 与 `core/agents/*` 默认禁止同一个 PR 同时大改（减少冲突面）

### 6.2 任务拆分粒度与执行节奏

每个任务都用统一模板登记在 `docs/collab/task_board.md`：

```markdown
- task_id: T-2026-001
  title: workflow6 注册到 pipelines registry
  owner: A(本机) / reviewer: B(异地)
  module: M3
  input: workflow6_virus_annotation/README.md + config.yaml
  output: registry 新条目 + gate_workflow_contract 通过
  branch: feat/T-2026-001-registry-workflow6
  done_definition:
    - 本地 dry-run 通过
    - 相关 gate 通过
    - PR 审查通过并 squash 合并
```

建议节奏：
- 每天异步更新：任务状态、阻塞点、下一步
- 每周固定一次“集成窗口”：统一处理高冲突模块合并
- 双周打一个稳定标签：`release/yyyymmdd`

### 6.3 Git 分支与 PR 策略（适配异地协作）

**分支模型**：
- `main`：稳定可发布，禁止直接 push
- `develop`：日常集成分支
- `feat/*`：功能分支（1 任务 1 分支）
- `fix/*`：缺陷修复分支
- `release/*`：发布准备分支（仅允许修复，不新增功能）

**命名约定**：
- `feat/T-编号-短描述`
- `fix/T-编号-短描述`
- `release/YYYYMMDD`

**PR 合并门槛（必须全部满足）**：
1. 通过 `gate/gate_all.sh`
2. 通过对应最小 dry-run（涉及流程时）
3. 更新相关契约文档（`contracts` / `registry` / `README` 必改参数）
4. 至少 1 位 reviewer 审核通过（另一位成员）
5. 采用 squash merge，保证主干历史可读

### 6.4 冲突与变更管理策略

**避免冲突的前置规则**：
- 高冲突文件（`core/agent.py`、`pipelines/registry.yaml`、`gate/gate_all.sh`）实行“预约编辑”机制
- 合并前先 rebase 到最新 `develop`，再跑最小门禁

**冲突处理流程**：
1. 冲突方先在 PR 留下冲突摘要（文件/原因/建议方案）
2. 主 Owner 提供最终裁决（以模块 owner 为准）
3. 解决后必须补跑 `gate_all.sh` + 关键流程 dry-run
4. 若冲突反复出现（同文件 2 次/周以上），将该文件拆分或重构边界

### 6.5 发布与回滚策略

**发布策略**：
- 双周从 `develop` 切 `release/*`
- release 分支只允许 bugfix、文档和配置修正
- 发布时打 tag：`v0.x.y`

**回滚策略**：
- 若上线后出现阻断问题，优先回滚到上一个 tag
- 紧急修复走 `fix/hotfix-*`，修复后同时回灌 `develop`

### 6.6 交付物清单（协作治理）

| 交付物 | 路径 |
|--------|------|
| 模块分工矩阵 | `docs/collab/module_ownership.md` |
| 任务看板模板 | `docs/collab/task_board.md` |
| Git 分支策略 | `docs/collab/git_strategy.md` |
| PR 模板 | `.github/pull_request_template.md` |
| CODEOWNERS | `.github/CODEOWNERS` |

---

## 7. 关键设计决策与取舍

### 6.1 为什么选择结构化多 Agent 而非去中心化协作

| 方案 | 优势 | 劣势 | 决策 |
|------|------|------|------|
| 单 Agent (现状) | 成本最低 | 角色冲突严重，长链路失稳 | ❌ 不选 |
| 去中心化协作 | 灵活，像AI团队自由讨论 | 路径不稳定，责任边界不清 | ❌ 不选 |
| **结构化多 Agent** | 流程清晰，可审计，可维护 | 前期设计成本高 | ✅ 选择 |

**理由**：生信分析流程天然是线性的（质控→组装→鉴定→报告），结构化协作与领域特性匹配。

### 6.2 为什么 Rule + Skill + Scripts 三层叠加

- **Rule** 是软约束：告诉 AI 什么不能做，但 AI 可能不遵守
- **Skill** 是标准步骤：告诉 AI 具体怎么做，减少临场发挥
- **Scripts** 是硬门禁：直接检查结果，AI 无法绕过

三层叠加是因为单靠任何一层都不够：
- 只靠 Rule → AI 会忘记/忽略/偷懒
- 只靠 Skill → AI 可能不走 Skill
- 只靠 Scripts → 没有引导，AI 不知道该怎么做

### 6.3 为什么 Memory 靠边站

原文的观点我们认同：在团队项目中，结论、红线、错题集应落在文档和脚本中，而非依赖 AI 的 Memory。

- 同一件事，不同 Agent 的 Memory 可能矛盾
- 交接、审计、CI 看不见 Memory
- Memory 是 AI 的事后"我觉得"，文档和脚本是可复查的客观记录

所以 XvirMind 的项目记忆放在 `docs/dev-map/` 下的结构化文档中，而非依赖 LLM 的上下文记忆。

### 6.4 上下文纪律

每个 Agent 只看"当前该看的那一份材料"。原因：
- 上下文越长，重点越散
- 避免 AI 拿到其他阶段的信息后产生干扰
- 和 Workflow 拆阶段、Sub Agent 各看一截文档是同一条思路

---

## 8. 风险与缓解措施

| 风险 | 概率 | 影响 | 缓解措施 |
|------|------|------|---------|
| qwen3:4b 能力不足以支撑多 Agent 协作 | 高 | 高 | 支持切换到更大模型；Agent 间通过文档传递而非共享上下文，降低单次推理复杂度 |
| Rule 过多导致 AI 忽略 | 中 | 中 | 宁少勿多，每个阶段只注入相关 Rule；定期审计 Rule 命中率 |
| 门禁脚本误报 | 中 | 低 | 门禁脚本区分 error 和 warning；warning 不阻塞，error 阻塞 |
| MCP 安全风险 | 低 | 高 | 危险操作需人类确认；MCP 工具只暴露最小必要能力 |
| Snakemake 流水线执行时间过长 | 高 | 中 | MCP snakemake_run 有超时机制；支持 targets 参数只跑部分步骤 |
| Agent 间文档格式不兼容 | 中 | 中 | 契约文件明确定义输入输出格式；门禁脚本包含契约一致性检查 |
| 异地协作导致长期分叉 | 中 | 高 | 统一分支模型（main/develop/feat），每周集成窗口，PR 强制 rebase |
| 高频冲突集中在核心文件 | 中 | 中 | 模块 owner + 预约编辑机制 + 高冲突文件拆分 |
| 合并后漏改文档/契约 | 中 | 中 | PR 模板强制勾选 docs/contract 更新项；`gate_workflow_contract.sh` 阻断 |

---

## 9. 验收标准

### 阶段 0 验收
- [ ] CLAUDE.md 存在且内容覆盖项目关键技术决策
- [ ] dev-map 下 5 个文档齐全
- [ ] `docs/collab/module_ownership.md` 与 `docs/collab/git_strategy.md` 已落地

### 阶段 1 验收
- [ ] 5 份 Rule 文件存在且 Rule 编号连续
- [ ] `_load_rules()` 方法可用，能按阶段注入相关 Rule

### 阶段 2 验收
- [ ] 5 个 Skill YAML 定义存在，每个 Skill 至少有 3 个步骤
- [ ] SkillEngine 能执行 Skill 并返回结果
- [ ] 每个 Skill 对应的执行脚本可独立运行

### 阶段 3 验收
- [ ] 6 个 Sub Agent 均有实现，不再是 Stub
- [ ] 6 份契约文件存在，定义了输入/输出/约束
- [ ] AskAgent 能真正澄清需求（不再是关键词匹配）
- [ ] PlanAgent 能真正校验数据流（不再是永远返回 True）
- [ ] ReviewAgent 能独立审查（不与 DevAgent 共享上下文）

### 阶段 4 验收
- [ ] 至少 2 个流程定义存在（病毒分析 + 工具开发）
- [ ] 状态机定义存在，覆盖所有状态和迁移
- [ ] StateManager 能跟踪状态、处理打回、检测升级
- [ ] 打回机制可用：Review reject → rollback to Dev
- [ ] 连续3次打回到同一阶段 → escalate
- [ ] `pipelines/registry.yaml` 完成 workflow1-6 注册，且字段齐全（入口、配置、输入、输出、依赖）
- [ ] 新增一个示例流程可通过 `workflow_template` 初始化并完成 dry-run

### 阶段 5 验收
- [ ] gate_all.sh 存在且可执行
- [ ] 7 个子门禁脚本存在（含 workflow 契约检查）
- [ ] 总门禁能检测出至少 3 类常见违规（硬编码路径、emoji、契约不一致）
- [ ] 门禁结果不可被 AI 绕过
- [ ] 任意新增流程缺少 README“必改参数清单”时，门禁可阻断

### 阶段 6 验收
- [ ] MCP Server 可启动
- [ ] 至少实现 snakemake_dry_run 和 snakemake_run 两个 MCP 工具
- [ ] MCP 调用受 Rule 约束（执行前必须干运行、危险操作需确认）
- [ ] 可通过 MCP 列出并校验已注册 pipelines（`pipeline_list/pipeline_validate`）

### 阶段 7 验收
- [ ] XvirMindAgent v2.0 能完整走通一次病毒分析流程
- [ ] 知识库按阶段按需注入，不再全量灌入
- [ ] 集成测试通过
- [ ] 整个 Harness 形成"做事→校验→打回→再验证"的完整回路
- [ ] 远程协作者提交的 PR 可在本机完成评审、合并并通过门禁

### 最终验收
- [ ] 输入 FASTQ 文件，系统自动走完 Ask→Plan→Dev→Review→Test→Report 全流程
- [ ] 每个阶段都有文档产出
- [ ] 门禁检查不可绕过
- [ ] 流程可在 20 小时内完成从 FASTQ 到病毒检测报告
- [ ] 连续3次相同输入，产出结果一致（稳定性验证）
- [ ] 新增任一同类生信流程可按模板在 1 天内完成接入（目录骨架、注册表、门禁、dry-run）
- [ ] 双人异地协作下，连续 4 周无“未评审直推 main”与“未过门禁合并”事件
