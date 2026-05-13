# 上游预处理流程
# 严格按照 /data/user/guojindan/Databases/upstream.smk
# fastp -> prinseq -> bowtie2(rRNA) -> merge -> megahit -> rename_filter

# ============================================================
# 解析样本列表
# ============================================================
from pathlib import Path

with Path(config['sample_list']).open() as fd:
    fcontent = fd.read()

RUN_INDEX = { x[0]:x[2:] for x in list(map(lambda x: x.split(), fcontent.splitlines()))}
SAMPLE_TO_RUNS = { x[1]:[] for x in list(map(lambda x: x.split(), fcontent.splitlines()))}
for line in fcontent.splitlines():
    run, sample, *_ = line.split()
    SAMPLE_TO_RUNS[sample].append(run)

# ============================================================
# U1 fastp 质控
# ============================================================
rule U1_fastp:
    input:
        fq1 = lambda wildcards: RUN_INDEX[wildcards.run_index][0],
        fq2 = lambda wildcards: RUN_INDEX[wildcards.run_index][1]
    output:
        fq1 = temp(os.path.join(config['output_dir'], 'UpstreamPreprocessing', 'filter', "{run_index}", '01_fastp_r1.fq.gz')),
        fq2 = temp(os.path.join(config['output_dir'], 'UpstreamPreprocessing', 'filter', "{run_index}", '01_fastp_r2.fq.gz')),
        stat1 = os.path.join(config['output_dir'], 'UpstreamPreprocessing', 'filter', "{run_index}", '01_fastp_r1.fq.stat.txt'),
        stat2 = os.path.join(config['output_dir'], 'UpstreamPreprocessing', 'filter', "{run_index}", '01_fastp_r2.fq.stat.txt'),
        json = os.path.join(config['output_dir'], 'UpstreamPreprocessing', 'filter', "{run_index}", '01_fastp.json'),
        html = os.path.join(config['output_dir'], 'UpstreamPreprocessing', 'filter', "{run_index}", '01_fastp.html')
    params:
        fastp = lambda w: config["software"]["fastp"],
        seqkit = lambda w: config["software"]["seqkit"],
        fastp_params = config["params"]["fastp"],
        cpu = config["resource"]["fastp"]["cpu"]
    priority: 3
    threads: config["resource"]["fastp"]["cpu"]
    log:
        os.path.join(config['output_dir'], 'UpstreamPreprocessing', 'logs', 'fastp_{run_index}.log')
    shell:
        '''
        {params.fastp} {params.fastp_params} --thread {threads} \
            -i {input.fq1} -o {output.fq1} \
            -I {input.fq2} -O {output.fq2} \
            --json {output.json} --html {output.html} \
            2> {log}

        {params.seqkit} stat -j {threads} {output.fq1} > {output.stat1}
        {params.seqkit} stat -j {threads} {output.fq2} > {output.stat2}
        '''

# ============================================================
# U2 prinseq 去低复杂度 (可选)
# 如果prinseq不存在，则跳过此步骤，直接使用fastp输出
# ============================================================
rule U2_prinseq:
    input:
        fq1 = os.path.join(config['output_dir'], 'UpstreamPreprocessing', 'filter', "{run_index}", '01_fastp_r1.fq.gz'),
        fq2 = os.path.join(config['output_dir'], 'UpstreamPreprocessing', 'filter', "{run_index}", '01_fastp_r2.fq.gz')
    output:
        fq1 = temp(os.path.join(config['output_dir'], 'UpstreamPreprocessing', 'filter', "{run_index}", '02_prinseq_r1.fq.gz')),
        fq2 = temp(os.path.join(config['output_dir'], 'UpstreamPreprocessing', 'filter', "{run_index}", '02_prinseq_r2.fq.gz')),
        stat1 = os.path.join(config['output_dir'], 'UpstreamPreprocessing', 'filter', "{run_index}", '02_prinseq_r1.fq.stat.txt'),
        stat2 = os.path.join(config['output_dir'], 'UpstreamPreprocessing', 'filter', "{run_index}", '02_prinseq_r2.fq.stat.txt')
    params:
        prinseq = lambda w: config["software"]["prinseq"],
        prinseq_params = config["params"]["prinseq"],
        seqkit = lambda w: config["software"]["seqkit"],
        cpu = config["resource"]["prinseq"]["cpu"]
    priority: 4
    threads: config["resource"]["prinseq"]["cpu"]
    log:
        os.path.join(config['output_dir'], 'UpstreamPreprocessing', 'logs', 'prinseq_{run_index}.log')
    shell:
        '''
        # 检查prinseq是否存在
        if command -v {params.prinseq} &> /dev/null; then
            {params.prinseq} {params.prinseq_params} -threads {threads} \
                -fastq {input.fq1} -fastq2 {input.fq2} \
                -out_good {output.fq1} -out_good2 {output.fq2} \
                2>> {log}
            {params.seqkit} stat -j {threads} {output.fq1} > {output.stat1}
            {params.seqkit} stat -j {threads} {output.fq2} > {output.stat2}
        else
            # prinseq不存在，直接复制fastp输出
            cp {input.fq1} {output.fq1}
            cp {input.fq2} {output.fq2}
            cp {input.fq1}.stat {output.stat1} 2>/dev/null || echo "skip" > {output.stat1}
            cp {input.fq2}.stat {output.stat2} 2>/dev/null || echo "skip" > {output.stat2}
            echo "[INFO] prinseq not found, skipped" >> {log}
        fi
        '''

# ============================================================
# U3 bowtie2 去除rRNA
# ============================================================
rule U3_bowtie2_rrna:
    input:
        fq1 = os.path.join(config['output_dir'], 'UpstreamPreprocessing', 'filter', "{run_index}", '02_prinseq_r1.fq.gz'),
        fq2 = os.path.join(config['output_dir'], 'UpstreamPreprocessing', 'filter', "{run_index}", '02_prinseq_r2.fq.gz')
    output:
        fq1 = os.path.join(config['output_dir'], 'UpstreamPreprocessing', 'filter', "{run_index}", 'cleanreads_r1.fq.gz'),
        fq2 = os.path.join(config['output_dir'], 'UpstreamPreprocessing', 'filter', "{run_index}", 'cleanreads_r2.fq.gz'),
        stat1 = os.path.join(config['output_dir'], 'UpstreamPreprocessing', 'filter', "{run_index}", 'cleanreads_r1.fq.stat.txt'),
        stat2 = os.path.join(config['output_dir'], 'UpstreamPreprocessing', 'filter', "{run_index}", 'cleanreads_r2.fq.stat.txt')
    params:
        bowtie2 = lambda w: config["software"]["bowtie2"],
        bowtie2_params = config["params"]["bowtie2"],
        rrna_db = lambda w: config["database"]["rrna_bowtie2"],
        seqkit = lambda w: config["software"]["seqkit"],
        samtools = lambda w: config["software"]["samtools"],
        cpu = config["resource"]["bowtie2"]["cpu"],
        wd = os.path.join(config['output_dir'], 'filter', "{run_index}")
    priority: 5
    threads: config["resource"]["bowtie2"]["cpu"]
    log:
        os.path.join(config['output_dir'], 'UpstreamPreprocessing', 'logs', 'bowtie2_rrna_{run_index}.log')
    shell:
        '''
        {params.bowtie2} {params.bowtie2_params} --threads {threads} \
            -1 {input.fq1} -2 {input.fq2} -x {params.rrna_db} | \
            {params.samtools} fastq -f 4 -1 {output.fq1} -2 {output.fq2} -@ 3 \
            2>> {log}

        {params.seqkit} stat -j {threads} {output.fq1} > {output.stat1}
        {params.seqkit} stat -j {threads} {output.fq2} > {output.stat2}
        '''

# ============================================================
# U4 merge 合并样本
# ============================================================
rule U4_merge:
    input:
        fq1_runs = lambda wildcards: expand(os.path.join(config['output_dir'], 'UpstreamPreprocessing', 'filter', "{run_index}", 'cleanreads_r1.fq.gz'), run_index=SAMPLE_TO_RUNS[wildcards.sample_index]),
        fq2_runs = lambda wildcards: expand(os.path.join(config['output_dir'], 'UpstreamPreprocessing', 'filter', "{run_index}", 'cleanreads_r2.fq.gz'), run_index=SAMPLE_TO_RUNS[wildcards.sample_index])
    output:
        fq1 = os.path.join(config['output_dir'], 'UpstreamPreprocessing', 'merge', "{sample_index}", 'cleanreads_r1.fq'),
        fq2 = os.path.join(config['output_dir'], 'UpstreamPreprocessing', 'merge', "{sample_index}", 'cleanreads_r2.fq'),
        stat1 = os.path.join(config['output_dir'], 'UpstreamPreprocessing', 'merge', "{sample_index}", 'cleanreads_r1.fq.stat.txt'),
        stat2 = os.path.join(config['output_dir'], 'UpstreamPreprocessing', 'merge', "{sample_index}", 'cleanreads_r2.fq.stat.txt')
    params:
        seqkit = lambda w: config["software"]["seqkit"]
    priority: 5
    threads: 4
    log:
        os.path.join(config['output_dir'], 'UpstreamPreprocessing', 'logs', 'merge_{sample_index}.log')
    shell:
        '''
        # 合并时不解压，直接cat（gz文件可以直接cat合并）
        cat {input.fq1_runs} > {output.fq1}
        {params.seqkit} stats -j 1 -a {output.fq1} > {output.stat1}
        cat {input.fq2_runs} > {output.fq2}
        {params.seqkit} stats -j 1 -a {output.fq2} > {output.stat2}
        '''

# ============================================================
# U5 megahit 组装
# ============================================================
rule U5_megahit:
    input:
        fq1 = os.path.join(config['output_dir'], 'UpstreamPreprocessing', 'merge', "{sample_index}", 'cleanreads_r1.fq'),
        fq2 = os.path.join(config['output_dir'], 'UpstreamPreprocessing', 'merge', "{sample_index}", 'cleanreads_r2.fq')
    output:
        fa = os.path.join(config['output_dir'], 'UpstreamPreprocessing', 'assembly', '{sample_index}', '{sample_index}.contigs.fa'),
        stat = os.path.join(config['output_dir'], 'UpstreamPreprocessing', 'assembly', '{sample_index}', '{sample_index}.contigs.stat.txt')
    params:
        megahit = lambda w: config["software"]["megahit"],
        megahit_params = config["params"]["megahit"],
        seqkit = lambda w: config["software"]["seqkit"],
        cpu = config["resource"]["megahit"]["cpu"],
        wd = os.path.join(config['output_dir'], 'UpstreamPreprocessing', 'assembly', '{sample_index}'),
        tmp = os.path.join(config['output_dir'], 'UpstreamPreprocessing', 'assembly', '{sample_index}', 'intermediate_contigs')
    priority: 6
    threads: config["resource"]["megahit"]["cpu"]
    log:
        os.path.join(config['output_dir'], 'UpstreamPreprocessing', 'logs', 'megahit_{sample_index}.log')
    shell:
        '''
        if [ -e "{params.wd}" ]; then
            rm -rf "{params.wd}"
        fi

        # megahit可以直接读取未压缩的fastq文件
        {params.megahit} {params.megahit_params} -t {threads} \
            --out-dir {params.wd} --out-prefix {wildcards.sample_index} \
            -1 {input.fq1} -2 {input.fq2} \
            2>> {log}

        {params.seqkit} stat -j {threads} {output.fa} > {output.stat}

        if [ -e "{params.tmp}" ]; then
            rm -rf {params.tmp}
        fi
        '''

# ============================================================
# U6 rename_filter 重命名+过滤1kb
# ============================================================
rule U6_rename_filter:
    input:
        fa = os.path.join(config['output_dir'], 'UpstreamPreprocessing', 'assembly', '{sample_index}', '{sample_index}.contigs.fa')
    output:
        fa = os.path.join(config['output_dir'], 'UpstreamPreprocessing', 'assembly', '{sample_index}', '{sample_index}.contigs.1kb.renamed.fa')
    params:
        seqkit = lambda w: config["software"]["seqkit"]
    priority: 7
    threads: 4
    log:
        os.path.join(config['output_dir'], 'UpstreamPreprocessing', 'logs', 'rename_filter_{sample_index}.log')
    shell:
        '''
        {params.seqkit} seq -j 1 -m 1000 {input} | sed 's/^>/>{wildcards.sample_index}-/g' > {output} 2>> {log}
        '''

# ============================================================
# U_summary 上游预处理结果汇总
# ============================================================
rule U_summary:
    """
    U_summary 生成上游预处理结果汇总报告
    """
    input:
        assembly = expand(os.path.join(config['output_dir'], 'UpstreamPreprocessing', 'assembly', '{sample}', '{sample}.contigs.1kb.renamed.fa'), sample=SAMPLE_TO_RUNS.keys())
    output:
        summary = os.path.join(config['output_dir'], 'UpstreamPreprocessing', 'U1_U6_summary', 'upstream_summary.tsv'),
        json_summary = os.path.join(config['output_dir'], 'UpstreamPreprocessing', 'U1_U6_summary', 'upstream_summary.json')
    params:
        python = lambda w: config["software"]["python"],
        summarize_script = "/data/user/guojindan/Projects/XvirMind/scripts/summarize_upstream.py",
        output_dir = config['output_dir'],
        sample_list = config['sample_list']
    log:
        os.path.join(config['output_dir'], 'UpstreamPreprocessing', 'logs', 'U_summary.log')
    shell:
        """
        mkdir -p $(dirname {output.summary})

        {params.python} {params.summarize_script} {params.output_dir} {params.sample_list} {output.summary}
        """

# ============================================================
# 最终输出 (all规则)
# ============================================================
rule all_upstream:
    input:
        expand(os.path.join(config['output_dir'], 'UpstreamPreprocessing', 'assembly', '{sample}', '{sample}.contigs.1kb.renamed.fa'), sample=SAMPLE_TO_RUNS.keys()),
        os.path.join(config['output_dir'], 'UpstreamPreprocessing', 'U1_U6_summary', 'upstream_summary.tsv')
