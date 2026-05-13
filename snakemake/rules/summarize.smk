# M8 Summary 规则
# 生成最终报告和汇总表

# ============================================================
# M8.1 生成汇总表 (Excel)
# ============================================================
rule summarize_tables:
    """
    M8.1 生成汇总表
    合并所有分析结果生成Excel报告
    """
    input:
        coverage = os.path.join(config['output_dir'], 'VirusIdentification', 'M5_classify', '{sample}', 'rna_hmm', 'coverage.csv'),
        checkv = os.path.join(config['output_dir'], 'VirusIdentification', 'M5_classify', '{sample}', 'checkv', 'quality_summary.tsv'),
        classification = os.path.join(config['output_dir'], 'VirusIdentification', 'M6_ictv', '{sample}_classification_summary.tsv'),
        filtered = os.path.join(config['output_dir'], 'VirusIdentification', 'M7_filter', '{sample}_filtered.tsv'),
        lenstat = os.path.join(config['output_dir'], 'VirusIdentification', 'M5_classify', '{sample}', 'viral_contigs.lenstat.tsv')
    output:
        fullinfo = os.path.join(config['output_dir'], 'VirusIdentification', 'summary', 'tables', '{sample}_fullinfo.xlsx'),
        vert_viruses = os.path.join(config['output_dir'], 'VirusIdentification', 'summary', 'tables', '{sample}_vertebrate_viruses.xlsx'),
        viruses = os.path.join(config['output_dir'], 'VirusIdentification', 'summary', 'tables', '{sample}_viruses.xlsx'),
        rep_seqid = os.path.join(config['output_dir'], 'VirusIdentification', 'summary', 'sequences', '{sample}_rep_vert_viruses.seqid.list'),
        vert_seqid = os.path.join(config['output_dir'], 'VirusIdentification', 'summary', 'sequences', '{sample}_vert_viruses.seqid.list')
    params:
        python = lambda w: config["software"]["python"],
        table_script = lambda w: config["scripts"]["table_summarize"],
        output_dir = lambda w: os.path.join(config['output_dir'], 'VirusIdentification', 'summary')
    threads: 4
    log:
        os.path.join(config['output_dir'], 'VirusIdentification', 'logs', 'summarize_tables_{sample}.log')
    shell:
        """
        mkdir -p {params.output_dir}/tables
        mkdir -p {params.output_dir}/sequences

        {params.python} {params.table_script} \
            --coverage {input.coverage} \
            --checkv {input.checkv} \
            --classification {input.classification} \
            --filtered {input.filtered} \
            --lenstat {input.lenstat} \
            --output-dir {params.output_dir} \
            --sample {wildcards.sample} \
            2> {log}
        """

# ============================================================
# M8.2 生成序列文件 (FASTA)
# ============================================================
rule summarize_sequences:
    """
    M8.2 生成序列文件
    根据汇总表提取病毒序列FASTA文件
    """
    input:
        all_contigs = os.path.join(config['output_dir'], 'UpstreamPreprocessing', 'assembly', '{sample}', '{sample}.contigs.1kb.renamed.fa'),
        rep_seqid = os.path.join(config['output_dir'], 'VirusIdentification', 'summary', 'sequences', '{sample}_rep_vert_viruses.seqid.list'),
        vert_seqid = os.path.join(config['output_dir'], 'VirusIdentification', 'summary', 'sequences', '{sample}_vert_viruses.seqid.list')
    output:
        rep_fasta = os.path.join(config['output_dir'], 'VirusIdentification', 'summary', 'sequences', '{sample}_rep_vert_viruses.fna'),
        vert_fasta = os.path.join(config['output_dir'], 'VirusIdentification', 'summary', 'sequences', '{sample}_vert_viruses.fna')
    params:
        seqkit = lambda w: config["software"]["seqkit"]
    threads: 4
    log:
        os.path.join(config['output_dir'], 'VirusIdentification', 'logs', 'summarize_sequences_{sample}.log')
    shell:
        """
        mkdir -p $(dirname {output.rep_fasta})

        if [ -s {input.rep_seqid} ]; then
            {params.seqkit} grep -j1 -f {input.rep_seqid} {input.all_contigs} > {output.rep_fasta}
        else
            touch {output.rep_fasta}
        fi

        if [ -s {input.vert_seqid} ]; then
            {params.seqkit} grep -j1 -f {input.vert_seqid} {input.all_contigs} > {output.vert_fasta}
        else
            touch {output.vert_fasta}
        fi
        """

# ============================================================
# M_summary M5-M8 下游病毒鉴定结果汇总
# ============================================================
rule M_summary:
    """
    M_summary 生成下游病毒鉴定结果汇总报告
    """
    input:
        samplelist = config['sample_list']
    output:
        summary = os.path.join(config['output_dir'], 'VirusIdentification', 'M5_M8_summary', 'virus_summary.tsv'),
        json_summary = os.path.join(config['output_dir'], 'VirusIdentification', 'M5_M8_summary', 'virus_summary.json')
    params:
        python = lambda w: config["software"]["python"],
        summarize_script = "/data/user/guojindan/Projects/XvirMind/scripts/summarize_virus.py",
        output_dir = config['output_dir']
    log:
        os.path.join(config['output_dir'], 'logs', 'M_summary.log')
    shell:
        """
        mkdir -p $(dirname {output.summary})

        {params.python} {params.summarize_script} {params.output_dir} {input.samplelist} {output.summary}
        """
