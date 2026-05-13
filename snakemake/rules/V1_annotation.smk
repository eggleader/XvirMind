# V1 病毒注释规则
# 使用 DIAMOND 对病毒 contigs 进行宿主预测和功能注释

# ============================================================
# V1.1 Virus annotation against VirusHostDB
# ============================================================
rule V1_virushost_annotation:
    """
    V1.1 Annotate viral contigs against VirusHostDB using DIAMOND
    """
    input:
        viral_contigs = os.path.join(config['output_dir'], 'VirusIdentification', 'M5_classify', '{sample}', 'viral_contigs.fna')
    output:
        annotation = os.path.join(config['output_dir'], 'VirusAnnotation', 'V1_annotation', '{sample}', 'virushost_annotation.tsv'),
        top_hits = os.path.join(config['output_dir'], 'VirusAnnotation', 'V1_annotation', '{sample}', 'top_hits.tsv')
    params:
        diamond = lambda w: config["software"]["diamond"],
        virushostdb = lambda w: config["database"]["virushostdb"],
        cpu = config["resource"]["diamond"]["cpu"],
        evalue = config["params"]["blastx_evalue"],
        identity = config["params"]["diamond_identity"]
    threads: config["resource"]["diamond"]["cpu"]
    log:
        os.path.join(config['output_dir'], 'VirusAnnotation', 'logs', 'V1_virushost_{sample}.log')
    shell:
        """
        mkdir -p $(dirname {output.annotation})

        {params.diamond} blastx \
            --query {input.viral_contigs} \
            --db {params.virushostdb} \
            --out {output.annotation} \
            --outfmt 6 qseqid sseqid pident length evalue bitscore qcovhsp staxids sscinames scomnames \
            --evalue {params.evalue} \
            --id {params.identity} \
            --query-cover 50 \
            --subject-cover 50 \
            --top 10 \
            --threads {threads}
        """

# ============================================================
# V1.2 Summarize virus annotation results
# ============================================================
rule V1_summarize:
    """
    V1.2 Summarize virus annotation results
    """
    input:
        annotations = expand(os.path.join(config['output_dir'], 'VirusAnnotation', 'V1_annotation', '{sample}', 'virushost_annotation.tsv'), sample=SAMPLES)
    output:
        summary = os.path.join(config['output_dir'], 'VirusAnnotation', 'V1_annotation', 'summary', 'virus_annotation_summary.tsv'),
        json_summary = os.path.join(config['output_dir'], 'VirusAnnotation', 'V1_annotation', 'summary', 'virus_annotation_summary.json')
    params:
        python = lambda w: config["software"]["python"],
        summarize_script = "/data/user/guojindan/Projects/XvirMind/scripts/summarize_virus_annotation.py",
        output_dir = config['output_dir'],
        sample_list = config['sample_list']
    log:
        os.path.join(config['output_dir'], 'VirusAnnotation', 'logs', 'V1_summarize.log')
    shell:
        """
        mkdir -p $(dirname {output.summary})

        # Run Python summary script
        {params.python} {params.summarize_script} {params.output_dir} {params.sample_list} {output.summary}
        """

# ============================================================
# V_summary V1 病毒注释结果汇总
# ============================================================
rule V_summary:
    """
    V_summary 生成病毒注释结果汇总报告
    """
    input:
        samplelist = config['sample_list']
    output:
        summary = os.path.join(config['output_dir'], 'VirusAnnotation', 'V1_summary', 'annotation_summary.tsv'),
        json_summary = os.path.join(config['output_dir'], 'VirusAnnotation', 'V1_summary', 'annotation_summary.json')
    params:
        python = lambda w: config["software"]["python"],
        summarize_script = "/data/user/guojindan/Projects/XvirMind/scripts/summarize_virus_annotation.py",
        output_dir = config['output_dir']
    log:
        os.path.join(config['output_dir'], 'logs', 'V_summary.log')
    shell:
        """
        mkdir -p $(dirname {output.summary})

        {params.python} {params.summarize_script} {params.output_dir} {input.samplelist} {output.summary}
        """
