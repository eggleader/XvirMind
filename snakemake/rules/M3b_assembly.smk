# M3b MEGAHIT 组装规则
# de novo 组装 + ORF 预测

# ============================================================
# M3b.1 MEGAHIT 组装
# ============================================================
rule M3b_megahit_assembly:
    """
    M3b MEGAHIT 组装：对非宿主 reads 进行 de novo 组装

    输入: M2 宿主去除后的 unmapped reads
    输出: 组装 Contigs (FASTA)

    调参要点:
    - min_contig_len: 最小Contig长度 (默认300)
    - k_min, k_max, k_step: k-mer范围 (默认21-141, 步长12)
    - megahit_memory: 内存大小 GB (默认20)
    """
    input:
        r1 = rules.M2_remove_human.output.r1,
        r2 = rules.M2_remove_human.output.r2
    output:
        contigs = expand("{output_dir}/M3b_assembly/{sample}.contigs.fa", sample=SAMPLE, output_dir=OUTPUT_DIR),
        stats = expand("{output_dir}/M3b_assembly/{sample}.contigs.stats", sample=SAMPLE, output_dir=OUTPUT_DIR)
    params:
        megahit = lambda w: config["software"]["megahit"],
        seqkit = lambda w: config["software"]["seqkit"],
        output_dir = expand("{output_dir}/M3b_assembly", output_dir=OUTPUT_DIR),
        min_contig_len = config["params"]["min_contig_len"],
        k_min = config["params"]["k_min"],
        k_max = config["params"]["k_max"],
        k_step = config["params"]["k_step"],
        megahit_memory = config["params"]["megahit_memory"],
        sample = SAMPLE
    threads: 16
    log:
        expand("{output_dir}/logs/M3b_megahit.log", output_dir=OUTPUT_DIR)
    shell:
        """
        mkdir -p {params.output_dir}

        {params.megahit} \
            --force \
            --memory {params.megahit_memory}000000000 \
            --min-contig-len {params.min_contig_len} \
            -t {threads} \
            --k-min {params.k_min} \
            --k-max {params.k_max} \
            --k-step {params.k_step} \
            --out-dir {params.output_dir} \
            --out-prefix {params.sample} \
            -1 {input.r1} \
            -2 {input.r2} \
            2> {log}

        # 重命名组装结果为标准格式
        if [ -f "{params.output_dir}/{params.sample}.contigs.fa" ]; then
            mv {params.output_dir}/{params.sample}.contigs.fa {output.contigs}
        fi

        # 生成统计
        if [ -f "{output.contigs}" ]; then
            {params.seqkit} stats -a {output.contigs} > {output.stats} 2>> {log}
        fi
        """

# ============================================================
# M3b.2 ORF 预测 (已迁移到M5_getorf_predict)
# 此规则保留用于兼容，实际ORF预测在M5阶段进行
# ============================================================
rule M3b_getorf_predict_compat:
    """
    M3b.2 ORF 预测（兼容版本）
    注意：实际ORF预测已迁移到M5_getorf_predict
    此规则仅在需要跳过M5时使用
    """
    input:
        contigs = rules.M3b_megahit_assembly.output.contigs
    output:
        orfs = expand("{output_dir}/M3b_assembly/{sample}.faa", sample=SAMPLE, output_dir=OUTPUT_DIR)
    params:
        getorf = lambda w: config["software"]["getorf"],
        seqkit = lambda w: config["software"]["seqkit"],
        output_dir = expand("{output_dir}/M3b_assembly", output_dir=OUTPUT_DIR),
        min_orf_size = config["params"]["min_orf_size"],
        sample = SAMPLE
    threads: 4
    log:
        expand("{output_dir}/logs/M3b_getorf.log", output_dir=OUTPUT_DIR)
    shell:
        """
        mkdir -p {params.output_dir}

        {params.getorf} \
            -sequence {input.contigs} \
            -outseq {output.orfs} \
            -minsize {params.min_orf_size} \
            -table 1 \
            2> {log}
        """
