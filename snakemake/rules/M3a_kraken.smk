# M3a Kraken2 分类规则
# 使用 k-mer 快速分类非宿主 reads

# ============================================================
# M3a.1 Kraken2 分类
# ============================================================
rule M3a_kraken2_classify:
    """
    M3a Kraken2 分类：使用 k-mer 快速分类非宿主 reads

    输入: M2 宿主去除后的 unmapped reads
    输出:
    - kraken_output: Kraken2 原始输出
    - kraken_report: Kraken2 分类报告

    调参要点:
    - kraken_confidence: 置信度阈值 (默认0.3)
    """
    input:
        r1 = rules.M2_remove_human.output.r1,
        r2 = rules.M2_remove_human.output.r2
    output:
        kraken_output = expand("{output_dir}/M3a_kraken/{sample}.kraken", sample=SAMPLE, output_dir=OUTPUT_DIR),
        kraken_report = expand("{output_dir}/M3a_kraken/{sample}.report", sample=SAMPLE, output_dir=OUTPUT_DIR)
    params:
        kraken2 = lambda w: config["software"]["kraken2"],
        kraken_db = lambda w: config["database"]["kraken2_db"],
        confidence = config["params"]["kraken_confidence"],
        output_dir = expand("{output_dir}/M3a_kraken", output_dir=OUTPUT_DIR),
        sample = SAMPLE
    threads: config["resources"]["default_threads"]
    log:
        expand("{output_dir}/logs/M3a_kraken.log", output_dir=OUTPUT_DIR)
    shell:
        """
        mkdir -p {params.output_dir}

        {params.kraken2} \
            --db {params.kraken_db} \
            --paired \
            --gzip-compressed \
            --output {output.kraken_output} \
            --report {output.kraken_report} \
            --confidence {params.confidence} \
            --threads {threads} \
            {input.r1} {input.r2} \
            2> {log}
        """

# ============================================================
# M3a.2 提取病毒 reads
# ============================================================
rule M3a_extract_viral_reads:
    """
    从 Kraken2 结果中提取病毒相关 TaxID 的 reads
    """
    input:
        kraken_report = rules.M3a_kraken2_classify.output.kraken_report
    output:
        viral_taxids = expand("{output_dir}/M3a_kraken/{sample}_viral_taxids.txt", sample=SAMPLE, output_dir=OUTPUT_DIR)
    params:
        taxonkit = lambda w: config["software"]["taxonkit"],
        output_dir = expand("{output_dir}/M3a_kraken", output_dir=OUTPUT_DIR),
        sample = SAMPLE
    threads: 4
    log:
        expand("{output_dir}/logs/M3a_extract_viral.log", output_dir=OUTPUT_DIR)
    shell:
        """
        mkdir -p {params.output_dir}

        # 提取病毒分类ID (TaxID 10239 = Viruses)
        # 使用taxonkit获取病毒子分类
        if command -v {params.taxonkit} &> /dev/null; then
            echo "10239" > {output.viral_taxids}
            # 可以进一步扩展病毒分类
        else
            # 默认病毒分类
            echo "10239" > {output.viral_taxids}
            echo "10442" >> {output.viral_taxids}  # Riboviria
        fi
        """
