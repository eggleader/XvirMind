# M1 质控规则
# fastp 质控 + seqkit 统计

# ============================================================
# M1.1 fastp 质控
# ============================================================
rule M1_fastp_qc:
    """
    M1 质控：使用 fastp 进行接头去除、质量过滤、PE overlap 校正
    输入: 原始 FASTQ 文件
    输出: Clean reads + JSON/HTML 报告
    """
    input:
        r1 = config["input"]["r1"].format(sample=SAMPLE),
        r2 = config["input"]["r2"].format(sample=SAMPLE)
    output:
        r1 = expand("{output_dir}/M1_qc/" + SAMPLE + "_r1.clean.fq.gz", output_dir=OUTPUT_DIR),
        r2 = expand("{output_dir}/M1_qc/" + SAMPLE + "_r2.clean.fq.gz", output_dir=OUTPUT_DIR),
        json = expand("{output_dir}/M1_qc/" + SAMPLE + ".json", output_dir=OUTPUT_DIR),
        html = expand("{output_dir}/M1_qc/" + SAMPLE + ".html", output_dir=OUTPUT_DIR)
    params:
        quality_phred = config["params"]["quality_phred"],
        length_required = config["params"]["length_required"],
        detect_adapter = config["params"]["detect_adapter"],
        output_dir = expand("{output_dir}/M1_qc", output_dir=OUTPUT_DIR)
    threads: config["resources"]["default_threads"]
    log:
        expand("{output_dir}/logs/M1_fastp.log", output_dir=OUTPUT_DIR)
    shell:
        """
        mkdir -p {params.output_dir}

        fastp \
            -i {input.r1} \
            -I {input.r2} \
            -o {output.r1} \
            -O {output.r2} \
            --detect_adapter_for_pe \
            --cut_front \
            --cut_tail \
            --cut_window_size 4 \
            --cut_mean_quality {params.quality_phred} \
            --length_required {params.length_required} \
            --json {output.json} \
            --html {output.html} \
            --thread {threads} \
            --report_title "test_sample_fastp_report" \
            2> {log}
        """

# ============================================================
# M1.2 seqkit 统计
# ============================================================
rule M1_seqkit_stats:
    """
    M1 统计：使用 seqkit 统计质控后 reads 数量和质量分布
    """
    input:
        r1 = rules.M1_fastp_qc.output.r1,
        r2 = rules.M1_fastp_qc.output.r2
    output:
        stats = expand("{output_dir}/M1_qc/" + SAMPLE + "_stats.txt", output_dir=OUTPUT_DIR)
    params:
        output_dir = expand("{output_dir}/M1_qc", output_dir=OUTPUT_DIR)
    shell:
        """
        mkdir -p {params.output_dir}

        seqkit stats \
            -a \
            {input.r1} \
            {input.r2} \
            -o {output.stats}
        """
