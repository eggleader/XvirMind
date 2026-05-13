# Pipelines Registry

本目录用于管理 XvirMind 的 Snakemake 流水线注册与模板规范。

## 文件说明

- `registry.yaml`：已注册流水线清单（入口、输入输出契约、依赖、命令）。
- `templates/workflow_template/`：新增流程模板骨架。

## 新增流程步骤

1. 复制 `templates/workflow_template/` 并命名为新流程目录。
2. 完成 `Snakefile/config/rules/data/README` 实现。
3. 在 `registry.yaml` 增加 workflow 条目。
4. 执行最小 dry-run：
   - `snakemake -n -s Snakefile --configfile config/config.yaml`
5. 通过 `gate/gate_workflow_contract.sh` 后再发起 PR。
