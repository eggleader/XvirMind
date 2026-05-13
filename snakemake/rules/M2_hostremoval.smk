# M2 宿主去除规则
# 使用 Bowtie2 去除人源宿主序列

# ============================================================
# M2 宿主去除
# ============================================================
rule M2_remove_human:
    """
    M2 宿主去除：使用 Bowtie2 去除人源宿主序列

    输入: M1 质控后的 clean reads
    输出: 非宿主 reads (unmapped)

    调参要点:
    - host_index: 宿主基因组索引路径
    - bowtie2参数: --very-sensitive-local --un-conc
    """
    input:
        r1 = rules.M1_fastp_qc.output.r1,
        r2 = rules.M1_fastp_qc.output.r2
    output:
        r1 = expand("{output_dir}/M2_host/{sample}_r1.unmapped.fq.gz", sample=SAMPLE, output_dir=OUTPUT_DIR),
        r2 = expand("{output_dir}/M2_host/{sample}_r2.unmapped.fq.gz", sample=SAMPLE, output_dir=OUTPUT_DIR),
        sam = expand("{output_dir}/M2_host/{sample}.sam", sample=SAMPLE, output_dir=OUTPUT_DIR)
    params:
        bowtie2 = lambda w: config["software"]["bowtie2"],
        samtools = lambda w: config["software"]["samtools"],
        host_index = lambda w: config["database"]["eukamarker_bowtie2"],  # 使用EukaMarker作为宿主索引
        output_dir = expand("{output_dir}/M2_host", output_dir=OUTPUT_DIR),
        sample = SAMPLE
    threads: 12
    log:
        expand("{output_dir}/logs/M2_hostremoval.log", output_dir=OUTPUT_DIR)
    shell:
        """
        mkdir -p {params.output_dir}

        {params.bowtie2} \
            -x {params.host_index} \
            -1 {input.r1} \
            -2 {input.r2} \
            --very-sensitive-local \
            --un-conc {params.output_dir}/{params.sample}_unmapped.fq.gz \
            -S {output.sam} \
            -p {threads} \
            2> {log}

        # 重命名输出文件
        if [ -f "{params.output_dir}/{params.sample}_unmapped.fq.1.gz" ]; then
            mv {params.output_dir}/{params.sample}_unmapped.fq.1.gz {output.r1}
        fi
        if [ -f "{params.output_dir}/{params.sample}_unmapped.fq.2.gz" ]; then
            mv {params.output_dir}/{params.sample}_unmapped.fq.2.gz {output.r2}
        fi
        """
