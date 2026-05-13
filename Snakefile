# XvirMind Snakemake 主入口
# 宏转录组未知病毒自动鉴定系统
#
# 完整流程编号:
#   U1-U6: 上游预处理 (fastp -> prinseq -> bowtie2 -> merge -> megahit -> rename)
#   H1-H5: 宿主鉴定 (bowtie2 -> coverage -> blastn -> integrate -> summarize)
#   B1: 细菌/微生物鉴定 (Kraken2 分类)
#   M5-M8: 下游病毒鉴定 (ORF预测 -> HMM搜索 -> ICTV分类 -> 过滤 -> 报告)
#   V1: 病毒注释 (VirusHostDB 宿主预测)
#
# 使用方法:
#   snakemake -s Snakefile --configfile snakemake/config/config.yaml
#
# 分模块运行:
#   snakemake -s Snakefile.upstream    # 仅上游预处理 U1-U6
#   snakemake -s Snakefile.host        # 仅宿主鉴定 H1-H5
#   snakemake -s Snakefile.bacterial   # 仅细菌鉴定 B1
#   snakemake -s Snakefile.downstream  # 仅下游病毒鉴定 M5-M8
#   snakemake -s Snakefile.virus       # 仅病毒注释 V1

# ============================================================
# 配置
# ============================================================
configfile: "snakemake/config/config.yaml"

# 导入样本列表解析
from pathlib import Path

with Path(config['sample_list']).open() as fd:
    fcontent = fd.read()

RUN_INDEX = { x[0]:x[2:] for x in list(map(lambda x: x.split(), fcontent.splitlines()))}
SAMPLE_TO_RUNS = { x[1]:[] for x in list(map(lambda x: x.split(), fcontent.splitlines()))}
for line in fcontent.splitlines():
    run, sample, *_ = line.split()
    SAMPLE_TO_RUNS[sample].append(run)

SAMPLES = list(SAMPLE_TO_RUNS.keys())
OUTPUT_DIR = config['output_dir']

# ============================================================
# 包含各模块 Snakefile
# ============================================================
# U1-U6 上游预处理规则
include: "snakemake/rules/upstream.smk"

# H1-H5 宿主鉴定规则
include: "snakemake/rules/H1_hostmapping.smk"
include: "snakemake/rules/H2_hostcoverage.smk"
include: "snakemake/rules/H3_hostblast.smk"
include: "snakemake/rules/H4_integrate_results.smk"
include: "snakemake/rules/H5_summarize.smk"

# M5-M8 下游病毒鉴定规则
include: "snakemake/rules/M5_classify.smk"
include: "snakemake/rules/M6_ictv.smk"
include: "snakemake/rules/M7_filter.smk"
include: "snakemake/rules/M8_report.smk"
include: "snakemake/rules/summarize.smk"

# B1 细菌/微生物鉴定规则
include: "snakemake/rules/B1_kraken.smk"

# V1 病毒注释规则
include: "snakemake/rules/V1_annotation.smk"

# ============================================================
# 最终输出规则
# ============================================================
rule all:
    """XvirMind 完整流程最终输出"""
    input:
        # U1-U6 上游预处理
        qc_reports = expand(os.path.join(config['output_dir'], 'filter', '{run}', '01_fastp.html'), run=RUN_INDEX.keys()),
        clean_fastqs = expand(os.path.join(config['output_dir'], 'filter', '{run}', '02_prinseq_r1.fq.gz'), run=RUN_INDEX.keys()),
        merged_fastq = os.path.join(config['output_dir'], 'merge', 'merged.fastq.gz'),
        assembly = expand(os.path.join(config['output_dir'], 'assembly', '{sample}', '{sample}.contigs.1kb.renamed.fa'), sample=SAMPLES),
        u_summary = os.path.join(config['output_dir'], 'U1_U6_summary', 'upstream_summary.tsv'),
        # H1-H5 宿主鉴定
        host_report = os.path.join(config['output_dir'], 'H1_host', 'host_identification_summary.xlsx'),
        h_summary = os.path.join(config['output_dir'], 'H1_H5_summary', 'host_summary.tsv'),
        # B1 细菌/微生物鉴定
        kraken_reports = expand(os.path.join(config['output_dir'], 'B1_kraken2', '{run}', 'kraken2.report.txt'), run=RUN_INDEX.keys()),
        b_summary = os.path.join(config['output_dir'], 'B1_kraken2', 'summary', 'b1_summary.json'),
        # M5-M8 下游病毒鉴定
        orfs = expand(os.path.join(config['output_dir'], 'M5_classify/{sample}/{sample}.faa'), sample=SAMPLES),
        viral_contigs = expand(os.path.join(config['output_dir'], 'M5_classify/{sample}/viral_contigs.fna'), sample=SAMPLES),
        checkv_quality = expand(os.path.join(config['output_dir'], 'M5_classify/{sample}/checkv/quality_summary.tsv'), sample=SAMPLES),
        classification = expand(os.path.join(config['output_dir'], 'M6_ictv/{sample}_classification_summary.tsv'), sample=SAMPLES),
        filtered = expand(os.path.join(config['output_dir'], 'M7_filter/{sample}_filtered.tsv'), sample=SAMPLES),
        evidence = expand(os.path.join(config['output_dir'], 'M7_filter/{sample}_evidence.json'), sample=SAMPLES),
        report_md = expand(os.path.join(config['output_dir'], 'M8_report/{sample}_report.md'), sample=SAMPLES),
        report_json = expand(os.path.join(config['output_dir'], 'M8_report/{sample}_report.json'), sample=SAMPLES),
        fullinfo = expand(os.path.join(config['output_dir'], 'summary/tables/{sample}_fullinfo.xlsx'), sample=SAMPLES),
        m_summary = os.path.join(config['output_dir'], 'M5_M8_summary', 'virus_summary.tsv'),
        # V1 病毒注释
        virus_annotation = expand(os.path.join(config['output_dir'], 'V1_annotation', '{sample}', 'virushost_annotation.tsv'), sample=SAMPLES),
        v_summary = os.path.join(config['output_dir'], 'V1_summary', 'annotation_summary.tsv'),
    message:
        "XvirMind 完整流程完成！"
