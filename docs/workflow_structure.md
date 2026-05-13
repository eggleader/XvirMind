# XvirMind 流程编号和输出结构

## 概述

XvirMind 宏转录组病毒自动鉴定系统包含以下主要流程模块：
- **U1-U6**: 上游预处理
- **H1-H5**: 宿主鉴定
- **B1**: 细菌/微生物鉴定
- **M5-M8**: 下游病毒鉴定
- **V1**: 病毒注释

## 流程模块详解

### U1-U6: 上游预处理

| 步骤 | 规则名称 | 功能 | 主要输入 | 主要输出 |
|------|---------|------|---------|---------|
| U1 | fastp | 原始数据质控和过滤 | 原始 fastq | 质控报告, 过滤后 reads |
| U2 | prinseq | 进一步质控和去重 | fastp 输出 | 去重后的 clean reads |
| U3 | bowtie2 | rRNA 去除 | clean reads | 去除了 rRNA 的 reads |
| U4 | merge | 样本合并 | 多个 run 的 clean reads | 合并的 merged.fastq.gz |
| U5 | megahit | 组装 | merged reads | 组装 contigs |
| U6 | rename | 重命名 contigs | megahit 输出 | 重命名后的 contigs (1kb+) |

### H1-H5: 宿主鉴定 (Host Identification)

| 步骤 | 规则名称 | 功能 | 主要输入 | 主要输出 |
|------|---------|------|---------|---------|
| H1 | bowtie2_mapping | 将 clean reads 比对到 EukaMarker | clean reads | sorted BAM |
| H2 | samtools_coverage | 计算覆盖度 | BAM | coverage.txt |
| H3 | blastn | BLASTN 比对 contigs 到 EukaMarker | 组装序列 | blast 结果 |
| H4 | integrate_results | 整合 coverage 和 blast 结果 | coverage + blast | depths.txt, blastresult.full.txt |
| H5 | summarize | 汇总宿主鉴定结果 | depths + blast | host_identification_summary.xlsx |

### B1: 细菌/微生物鉴定 (Bacterial/Microbial Identification)

| 步骤 | 规则名称 | 功能 | 主要输入 | 主要输出 |
|------|---------|------|---------|---------|
| B1 | kraken2 | Kraken2 物种分类 | clean reads | kraken2.report.txt, kraken2.output.txt |
| B1.1 | filter_bacteria | 提取细菌分类结果 | kraken2.report.txt | bacteria.report.txt, species.report.txt |
| B1.2 | summarize | 汇总所有样本结果 | 所有样本 kraken2 结果 | all_samples_kraken2_summary.txt |

### M5-M8: 下游病毒鉴定 (Downstream Virus Identification)

| 步骤 | 规则名称 | 功能 | 主要输入 | 主要输出 |
|------|---------|------|---------|---------|
| M5 | getorf | ORF 预测 | 组装 contigs | ORF 氨基酸序列 |
| M5 | rna_hmm | RNA 病毒 HMM 搜索 (迭代) | ORFs | RdRp HMM 匹配结果 |
| M5 | dna_hmm | DNA 病毒 HMM 搜索 (迭代) | ORFs | DNA 病毒标记匹配结果 |
| M5 | diamond_blastx | Diamond BLASTx 比对 NR | viral contigs | NR 数据库比对结果 |
| M5 | checkv | CheckV 基因组质量评估 | viral contigs | 质量评估报告 |
| M5 | fetch_viral | 获取病毒 contigs | HMM + blastx 结果 | viral_contigs.fna |
| M6 | ictv | ICTV 物种/属/科划界 | viral contigs | 分类结果 |
| M7 | filter | 假阳性过滤 | 分类结果 | 过滤后的病毒列表 |
| M8 | summarize | 生成汇总表格和序列 | 过滤结果 | Excel 汇总, 序列文件 |

### V1: 病毒注释 (Virus Annotation)

| 步骤 | 规则名称 | 功能 | 主要输入 | 主要输出 |
|------|---------|------|---------|---------|
| V1.1 | virushost_annotation | DIAMOND 比对 VirusHostDB | viral contigs | virushost_annotation.tsv |
| V1.2 | summarize | 汇总病毒注释结果 | 所有样本注释结果 | virus_annotation_summary.tsv |

## 输出目录结构

```
results/
|
|-- U1_U6/                      # 上游预处理
|   |-- filter/                 # U1-U2: 质控和过滤
|   |   |-- {run}/
|   |   |   |-- 01_fastp.json
|   |   |   |-- 01_fastp.html
|   |   |   |-- cleanreads_r1.fq.gz   # rRNA去除后clean reads
|   |   |   |-- cleanreads_r2.fq.gz
|   |-- merge/                  # U4: 样本合并
|   |   |-- {sample}/
|   |       |-- merged.fastq.gz
|   |-- assembly/               # U5-U6: 组装
|       |-- {sample}/
|           |-- {sample}.contigs.1kb.renamed.fa
|
|-- H1_H5/                      # 宿主鉴定
|   |-- H1_host/                # H1-H5: 宿主鉴定结果
|       |-- EukaMarker_Mapping/
|       |   |-- 1.sortedbam/
|       |   |-- 2.filteredcoverage_q0/
|       |-- EukaMarker_megablast/
|       |   |-- 1.result/
|       |   |-- 2.result_filtered/
|       |   |-- 3.check_milestone/
|       |-- depths.txt           # H4: 整合后的覆盖度结果
|       |-- blastresult.full.txt # H4: 整合后的 BLAST 结果
|       |-- host_identification_summary.xlsx  # H5: 宿主鉴定汇总
|   |-- H1_H5_summary/          # 宿主鉴定汇总目录
|       |-- host_summary.tsv
|       |-- host_summary.json
|
|-- B1_kraken2/                 # 细菌/微生物鉴定
|   |-- {run}/
|   |   |-- kraken2.report.txt   # B1: Kraken2 完整报告
|   |   |-- kraken2.output.txt    # B1: Kraken2 详细输出
|   |   |-- bacteria.report.txt    # B1.1: 细菌分类结果
|   |   |-- species.report.txt     # B1.1: 物种分类结果
|   |-- summary/                  # B1.2: 汇总结果
|       |-- all_samples_kraken2_summary.txt
|       |-- bacteria_summary.txt
|       |-- species_summary.txt
|       |-- b1_summary.json       # B1 汇总 JSON
|   |-- B1_summary/               # B1 汇总目录
|       |-- b1_summary.tsv
|       |-- b1_summary.json
|
|-- M5_M8/                      # 下游病毒鉴定
|   |-- M5_classify/            # M5: ORF预测和病毒分类
|   |   |-- {sample}/
|   |       |-- {sample}.faa    # ORF 氨基酸序列
|   |       |-- rna_hmm/        # RNA 病毒 HMM 结果
|   |       |-- dna_hmm/        # DNA 病毒 HMM 结果
|   |       |-- diamond_blastx/  # NR 比对结果
|   |       |-- checkv/         # CheckV 质量评估
|   |       |   |-- quality_summary.tsv
|   |       |-- viral_contigs.fna  # 病毒 contigs
|   |-- M6_ictv/               # M6: ICTV 分类
|   |   |-- {sample}_genus.tsv
|   |   |-- {sample}_family.tsv
|   |   |-- {sample}_classification_summary.tsv
|   |-- M7_filter/            # M7: 假阳性过滤
|   |   |-- {sample}_filtered.tsv
|   |   |-- {sample}_evidence.json
|   |-- M8_report/            # M8: 报告生成
|   |   |-- {sample}_report.md
|   |   |-- {sample}_report.json
|   |-- summary/              # M8: 汇总表
|       |-- tables/
|       |   |-- {sample}_fullinfo.xlsx
|       |   |-- {sample}_vertebrate_viruses.xlsx
|       |   |-- {sample}_viruses.xlsx
|       |-- sequences/
|           |-- {sample}_rep_vert_viruses.fna
|           |-- {sample}_vert_viruses.fna
|           |-- {sample}_rep_vert_viruses.seqid.list
|           |-- {sample}_vert_viruses.seqid.list
|   |-- M5_M8_summary/        # 下游病毒鉴定汇总目录
|       |-- virus_summary.tsv
|       |-- virus_summary.json
|
|-- V1_annotation/            # 病毒注释
|   |-- {sample}/
|   |   |-- virushost_annotation.tsv  # V1.1: VirusHostDB 注释结果
|   |   |-- top_hits.tsv
|   |-- summary/              # V1.2: 汇总结果
|       |-- virus_annotation_summary.tsv
|   |-- V1_summary/          # V1 汇总目录
|       |-- annotation_summary.tsv
|       |-- annotation_summary.json
|
|-- U1_U6_summary/            # 上游预处理汇总目录
|   |-- upstream_summary.tsv
|   |-- upstream_summary.json
|
|-- logs/                     # 日志文件
```

**注意**: `U1_U6/`, `H1_H5/`, `M5_M8/` 是符号链接目录，用于组织结果，实际数据存储在对应的原始目录中。

## 关键文件格式

### kraken2.report.txt (B1 原始结果)
Kraken2 标准报告格式，包含:
- 百分比
- 分类计数
- 高层次计数
- 分类级别 (R, D, P, C, O, F, G, S, etc.)
- Taxonomy ID
- 物种/分类名称

### b1_summary.json (B1 汇总结果)
```json
{
  "sample_summaries": [{
    "sample": "test_sample",
    "total_classified_reads": 690752,
    "unclassified_reads": 1912804,
    "bacteria_reads": 32123,
    "virus_reads": 2624270,
    "archaea_reads": 0,
    "num_species_identified": 17,
    "top_species": [
      {"name": "Alphainfluenzavirus influenzae", "reads": 655180, "percentage": 25.16}
    ]
  }],
  "total_samples": 1
}
```

### depths.txt (H4 整合结果)
```
{sample}\t{rname}\tcoverage\t...
```
- 包含 CYTB, COI, ND1 标记基因
- 覆盖度 >= 40

### host_identification_summary.xlsx (H5 最终结果)
包含以下列:
- sn: 样本名
- CYTB_species, CYTB_pident, CYTB_notbest_genus: CYTB 标记结果
- COI_species, COI_pident, COI_notbest_genus: COI 标记结果
- ND1_species, ND1_pident, ND1_notbest_genus: ND1 标记结果
- inferred_mt_species: 推断的线粒体物种
- species_level_marker_count: 物种级标记数量
- annotated_species_count: 注释物种数量
- known_species: 是否为已知物种
- inferred_mt_genus: 推断的线粒体属

### virushost_annotation.tsv (V1.1 结果)
```
qseqid sseqid pident length evalue bitscore qcovhsp staxids sscinames scomnames
```

## 运行方式

### 完整流程
```bash
snakemake -s Snakefile --configfile snakemake/config/config.yaml -j 16
```

### 仅上游预处理 (U1-U6)
```bash
snakemake -s Snakefile.upstream --configfile snakemake/config/config.yaml -j 16
```

### 仅宿主鉴定 (H1-H5)
```bash
snakemake -s Snakefile.host --configfile snakemake/config/config.yaml -j 16
```

### 仅细菌鉴定 (B1)
```bash
snakemake -s Snakefile.bacterial --configfile snakemake/config/config.yaml -j 16
```

### 仅下游病毒鉴定 (M5-M8)
```bash
snakemake -s Snakefile.downstream --configfile snakemake/config/config.yaml -j 16
```

### 仅病毒注释 (V1)
```bash
snakemake -s Snakefile.virus --configfile snakemake/config/config.yaml -j 16
```

### 运行特定步骤
```bash
snakemake -s Snakefile --configfile snakemake/config/config.yaml -j 16 \
    --until B1_kraken2/test_sample/kraken2.report.txt
```

## 数据库依赖

### 上游预处理 (U1-U6)
- **rRNA Bowtie2 Index**: `/data/user/guojindan/Databases/bowtie2_index/euka_marker`

### 宿主鉴定 (H1-H5)
- **EukaMarker Bowtie2 Index**: `database/host/euka_marker`
- **EukaMarker BLAST Database**: `database/Host_MT_identification/EukaMarker_blastdb/EukaMarker`

### 细菌/微生物鉴定 (B1)
- **Kraken2 Standard Database**: `database/kraken2/Standard_20240112`

### 病毒鉴定 (M5-M8)
- **RdRp HMM**: `database/HMMs/RdRp/rdrpscan_rvmt_fullv2.hmm`
- **DNA Virus HMM**: `database/HMMs/DNA_virusRAPmarker/dnavirus_full.hmm`
- **NR Database (Diamond)**: `database/nr/nr.dmnd`
- **CheckV DB**: `database/checkv/checkv-db-v1.5`
- **VirusHostDB**: `database/virushostdb/virushostdb.formatted.cds.dmnd`

### 病毒注释 (V1)
- **VirusHostDB**: `database/virushostdb/virushostdb.formatted.cds.dmnd`

## 总结脚本

每个模块都有对应的总结脚本，用于生成汇总报告：

| 模块 | 总结脚本 | 输出格式 |
|------|---------|---------|
| U1-U6 | summarize_upstream.py | TSV, JSON |
| H1-H5 | summarize_host.py | TSV, JSON |
| B1 | summarize_b1_kraken.py | TSV, JSON |
| M5-M8 | summarize_virus.py | TSV, JSON |
| V1 | summarize_virus_annotation.py | TSV, JSON |
