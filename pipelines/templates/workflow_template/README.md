# Workflow Template

## 流程概述

描述该流程的目标、输入、输出和适用场景。

## 目录结构

```
workflow_template/
├── Snakefile
├── config/
│   └── config.yaml
├── rules/
│   └── main.smk
├── data/
│   └── samples.txt
└── README.md
```

## 输入文件格式

`data/samples.txt` 示例：

```
sample_id /path/to/input_1 /path/to/input_2
```

## 必改参数清单

首次运行前至少修改：

- `config/config.yaml`
  - `sample_list` 或 `input_list`
  - `outdir` / `output_dir` / `wdir`
  - `software.*`
  - `database.*`
  - `threads.*`
  - `params.*`

## 最小 dry-run

```bash
snakemake -n -s Snakefile --configfile config/config.yaml
```

## 正式运行

```bash
snakemake -s Snakefile --configfile config/config.yaml -j 8
```

## 输出说明

至少列出 3 个关键输出文件，作为 registry 和 gate 的核验依据。
