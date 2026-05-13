# XvirMind 项目

宏转录组未知病毒自动鉴定系统

## 项目简介

XvirMind 是一个基于大语言模型的生物信息学分析 Agent，支持从宏转录组测序数据中自动鉴定已知和未知病毒。

## 核心功能

- **质量控制**: fastp 接头去除、质量过滤、去重复
- **序列组装**: MEGAHIT de novo 组装
- **病毒鉴定**: HMM 迭代搜索 (RdRp/DNA病毒标记基因)
- **分类注释**: MMseqs2 聚类、CheckV 评估
- **报告生成**: 结构化病毒检测报告

## 技术架构

- **Agent框架**: 基于 flu_agent 架构，支持 LLM Function Calling
- **工具管理**: 模块化 ToolBase 设计，易于扩展
- **工作流引擎**: YAML 定义自动化分析流程
- **容器化**: Docker 一键部署
- **知识图谱**: ICTV 分类标准、基因功能注释

## 目录结构

```
XvirMind/
├── agent.py              # Agent 入口
├── core/                 # 核心模块
│   ├── agent.py          # Agent 主类
│   ├── ask_agent.py     # Ask Agent
│   ├── plan_agent.py    # Plan Agent
│   ├── craft_agent.py   # Craft Agent
│   └── ...
├── tools/               # 工具模块
│   ├── qc_tool.py       # 质控工具
│   ├── assembly_tool.py  # 组装工具
│   ├── virusid_tool.py  # 病毒鉴定工具
│   └── ...
├── workflow/           # 工作流定义
├── knowledge/          # 知识库
├── knowledge_graph/    # 知识图谱配置
├── database/           # 数据库目录
├── scripts/            # 分析脚本
├── wdl/               # WDL 工作流
└── docker/            # Docker 配置
```

## 快速开始

### 1. 一键安装

```bash
bash setup.sh
```

### 2. 进入容器

```bash
docker exec -it xvirmin bash
```

### 3. 运行分析

```bash
python agent.py --workflow metatranscriptome_analysis \
    --input-r1 /data/sample_R1.fastq.gz \
    --input-r2 /data/sample_R2.fastq.gz \
    --sample-id Sample001
```

### 4. 交互模式

```bash
python agent.py --interactive
```

## 可用工作流

- `metatranscriptome_analysis`: 宏转录组分析主流程
- `virus_detection`: 病毒检测工作流
- `quality_check`: 质控工作流

## 可用工具

- `fastp_qc`: 质控
- `megahit_assembly`: 组装
- `iterative_hmmsearch`: HMM 病毒鉴定
- `mmseqs_cluster`: 序列聚类
- `checkv_assess`: CheckV 评估
- `diamond_blastx`: Diamond BLASTx
- `blastn_search`: BLASTN

## 数据库

详见 `database/README.md`

## 参考资料

- [flu_agent 项目](https://github.com/lihuyang/flu_agent)
- [ICTV VMR](https://talk.ictv.global/ictv-vmr)
- [HMMER](http://hmmer.org/)
- [MMseqs2](https://github.com/soedinglab/MMseqs2)
- [CheckV](https://bitbucket.org/very_large_msa/checkv/src/master/)

## 团队一键同步脚本

为双人协作提供一键更新、检查和上传：

```bash
bash scripts/team_sync.sh "your commit message"
```

默认行为：

- 自动初始化 git（如果尚未初始化）
- 自动绑定远程仓库 `https://github.com/eggleader/XvirMind.git`
- 自动同步远程 `main`（存在时）
- 提交前检查大文件（默认阈值 50MB）
- 自动提交并 push

可选参数（环境变量）：

```bash
REMOTE_URL=https://github.com/eggleader/XvirMind.git \
BRANCH=main \
MAX_FILE_SIZE_MB=50 \
bash scripts/team_sync.sh "update message"
```
