# XvirMind 任务看板（模板）

## 使用说明

- 每个任务一条记录，按 `task_id` 唯一标识。
- 任务状态：`todo` / `in_progress` / `review` / `done` / `blocked`。
- owner 和 reviewer 不能是同一人。

## 任务模板

```yaml
- task_id: T-2026-001
  title: <任务标题>
  status: todo
  module: M1|M2|M3|M4|M5|M6|M7|M8
  owner: A|B
  reviewer: A|B
  branch: feat/T-2026-001-<short-desc>
  input:
    - <输入文件或依赖>
  output:
    - <产出物>
  done_definition:
    - 最小 dry-run 通过（如适用）
    - 对应 gate 通过
    - 文档/契约同步更新
    - PR 审查通过并 squash 合并
  risk:
    - <潜在风险>
  notes: <备注>
```

## 当前任务（示例）

```yaml
- task_id: T-2026-010
  title: 建立 pipelines registry 初版
  status: in_progress
  module: M6
  owner: A
  reviewer: B
  branch: feat/T-2026-010-pipelines-registry
  input:
    - pipelines/workflow1-6
  output:
    - pipelines/registry.yaml
  done_definition:
    - registry 可解析
    - gate_workflow_contract 通过
    - README 对应项已更新
    - PR 审查通过并 squash 合并
  risk:
    - workflow 输入输出字段命名不统一
  notes: 先统一字段映射，再补全各 workflow 条目
```
