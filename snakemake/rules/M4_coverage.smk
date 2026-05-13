# M4 覆盖度分析规则
# 将 clean reads 比对回病毒序列，计算覆盖率

# ============================================================
# M4.1 Bowtie2 覆盖度分析
# ============================================================
rule M4_bowtie2_coverage:
    """
    M4.1 Bowtie2 覆盖度分析
    将 clean reads 比对回病毒 Contigs，计算覆盖率

    输入:
    - r1, r2: M1质控后的clean reads
    - viral_contigs: M5鉴定的病毒Contigs

    输出:
    - bam: 比对结果BAM文件
    - coverage: 位置深度信息

    调参要点:
    - bowtie2参数: --very-sensitive-local
    """
    input:
        r1 = rules.M1_fastp_qc.output.r1,
        r2 = rules.M1_fastp_qc.output.r2,
        viral_contigs = rules.M5_fetch_viral_contigs.output.viral_contigs
    output:
        bam = expand("{output_dir}/M4_coverage/{sample}.bam", sample=SAMPLE, output_dir=OUTPUT_DIR),
        coverage = expand("{output_dir}/M4_coverage/{sample}_coverage.tsv", sample=SAMPLE, output_dir=OUTPUT_DIR)
    params:
        bowtie2 = lambda w: config["software"]["bowtie2"],
        bowtie2_build = lambda w: config["software"]["bowtie2_build"],
        samtools = lambda w: config["software"]["samtools"],
        output_dir = expand("{output_dir}/M4_coverage", output_dir=OUTPUT_DIR),
        sample = SAMPLE,
        index_name = "viral_contigs"
    threads: 12
    log:
        expand("{output_dir}/logs/M4_coverage.log", output_dir=OUTPUT_DIR)
    shell:
        """
        mkdir -p {params.output_dir}

        # 构建Bowtie2索引
        {params.bowtie2_build} \
            {input.viral_contigs} \
            {params.output_dir}/{params.index_name} \
            2>> {log}

        # Bowtie2比对
        {params.bowtie2} \
            -x {params.output_dir}/{params.index_name} \
            -1 {input.r1} \
            -2 {input.r2} \
            --very-sensitive-local \
            -p {threads} \
            2>> {log} | \
            {params.samtools} view -bS - | \
            {params.samtools} sort - -o {output.bam} \
            2>> {log}

        # 计算覆盖度
        {params.samtools} coverage {output.bam} -o {output.coverage} \
            2>> {log}
        """

# ============================================================
# M4.2 计算覆盖度统计
# ============================================================
rule M4_calculate_depth:
    """
    M4.2 计算覆盖度统计
    从coverage结果计算平均深度、深度CV、基因组覆盖率等统计量
    """
    input:
        coverage = rules.M4_bowtie2_coverage.output.coverage
    output:
        depth_stats = expand("{output_dir}/M4_coverage/{sample}_depth_stats.tsv", sample=SAMPLE, output_dir=OUTPUT_DIR)
    params:
        output_dir = expand("{output_dir}/M4_coverage", output_dir=OUTPUT_DIR),
        sample = SAMPLE
    threads: 4
    log:
        expand("{output_dir}/logs/M4_depth_stats.log", output_dir=OUTPUT_DIR)
    shell:
        """
        mkdir -p {params.output_dir}

        # 解析samtools coverage输出，计算统计量
        # 输出格式: REGION	COVERAGE	POS_COVERAGE	MEAN_DEPTH	BASE_Q
        if [ -s "{input.coverage}" ]; then
            tail -n +2 {input.coverage} | \
            awk 'BEGIN {{print "Contig\tAvgDepth\tCoverage\tCV"}}
                 {{sum+=$4; sumsq+=$4*$4; cov+=$3}}
                 END {{mean=sum/NR; var=sumsq/NR-mean*mean; cv=sqrt(var)/mean; print "all\t"mean"\t"cov/NR"\t"cv}}' \
            > {output.depth_stats}
        else
            echo -e "Contig\tAvgDepth\tCoverage\tCV" > {output.depth_stats}
            echo -e "# No coverage data" >> {output.depth_stats}
        fi
        """
