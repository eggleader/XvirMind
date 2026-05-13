# XvirMind 通用模块分工与 Owner 边界

## 目标

在双人异地协作场景下，覆盖工作流、界面、模型训练、后端服务等通用研发模块，明确所有权并降低并行冲突。

## 角色定义

- **A（本机）**：当前服务器主要开发者
- **B（异地）**：远程协作开发者

## 模块 Owner 矩阵（通用研发）

| 模块 ID | 模块范围 | 主 Owner | 备份 Owner | 交付物 |
|---------|----------|----------|-------------|--------|
| M1 | Agent 内核与编排：`core/agent.py` `core/state_manager.py` `core/workflow_engine.py` | A | B | 调度与状态管理稳定可运行 |
| M2 | 算法/模型训练：`models/` `training/` `notebooks/` `configs/train*` | B | A | 可复现实验、可追踪模型版本 |
| M3 | 前端界面：`frontend/` `ui/` `web/` | B | A | 可用界面与关键交互页面 |
| M4 | 后端服务/API：`api/` `backend/` `service/` | A | B | 稳定 API、鉴权与任务编排接口 |
| M5 | 生信流程：`pipelines/workflow*/` `rules/*.smk` `config/*.yaml` | B | A | 生产流程可 dry-run、可执行 |
| M6 | 流程注册与集成：`pipelines/registry.yaml` `workflow/definitions/` | A | B | 注册可解析、可编排 |
| M7 | 质量治理：`gate/` `skills/` `tests/` | A | B | 门禁与测试可阻断不合规变更 |
| M8 | 文档与协作：`docs/spec/` `docs/dev-map/` `docs/collab/` | B | A | 文档与实现同步更新 |

## 建议分工模式（两人协作）

- **A 主责“系统稳定性”**：M1 + M4 + M6 + M7
- **B 主责“算法与产品能力”**：M2 + M3 + M5 + M8

这样可以让一人重点保障平台底座和质量门禁，另一人重点推进模型与业务能力，同时双方保留备份能力。

## 协作规则

1. 单任务单 Owner：同一任务只能有一个主 Owner，另一人默认 reviewer。
2. 跨模块任务拆 PR：先提交契约/接口 PR，再提交实现 PR。
3. 高冲突文件预约编辑：以下文件需在任务看板登记后再改动：
   - `core/agent.py`
   - `pipelines/registry.yaml`
   - `gate/gate_all.sh`
   - `api/openapi.yaml`（或后端路由入口）
   - `frontend/src/routes/*`（或主路由文件）
4. 未经 owner 同意，不跨模块大改对方主责目录。

## 跨模块协作机制（界面/训练/流程都适用）

1. **接口先行**：先冻结接口契约，再并行开发。
   - 前后端：API schema（OpenAPI/JSON schema）
   - 训练与推理：模型输入输出 schema、特征版本
   - 工作流与平台：registry 条目与参数映射
2. **四件套交付**：每个模块变更必须给出
   - 代码
   - 配置
   - 验证证据
   - 文档更新
3. **联调窗口**：固定每周一次跨模块联调，禁止长期“各写各的”。
4. **变更影响声明**：PR 必须标注是否影响 `UI/API/Model/Pipeline`。

## 任务接力标准

任务由 owner 交付时必须包含：

- 变更说明（做了什么、为什么）
- 本地验证结果（按模块最小验证集）
- 影响面说明（涉及模块、兼容性）
- 下一位执行人所需输入（文件路径、参数、注意点）

### 模块最小验证集（示例）

- M2 模型训练：训练可启动、最小样本可收敛、评估脚本可跑通
- M3 前端：关键页面可打开、核心交互可完成、构建通过
- M4 后端：核心 API 可调用、关键用例通过、异常码正确
- M5 流程：`snakemake -n` 通过、关键输出存在
- M7 质量：`gate/gate_all.sh` 通过

## 定期校准

- 每周一次：检查 owner 分配是否造成瓶颈
- 每两周一次：按冲突和吞吐量调整 owner 边界
- 每月一次：复盘“界面/模型/流程”跨模块协作问题并修订规则
