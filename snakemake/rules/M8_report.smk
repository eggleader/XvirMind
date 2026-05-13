# M8 AI 报告生成规则
# 综合判读 + 报告生成

# ============================================================
# M8.1 生成 Markdown 报告
# ============================================================
rule M8_generate_report:
    """
    M8.1 生成最终鉴定报告
    """
    input:
        evidence = os.path.join(config['output_dir'], 'VirusIdentification', 'M7_filter', '{sample}_evidence.json'),
        classification = os.path.join(config['output_dir'], 'M6_ictv', '{sample}_classification_summary.tsv'),
        filtered = os.path.join(config['output_dir'], 'VirusIdentification', 'M7_filter', '{sample}_filtered.tsv'),
        viral_contigs = os.path.join(config['output_dir'], 'VirusIdentification', 'M5_classify', '{sample}', 'viral_contigs.fna')
    output:
        report_md = os.path.join(config['output_dir'], 'VirusIdentification', 'M8_report', '{sample}_report.md'),
        report_json = os.path.join(config['output_dir'], 'VirusIdentification', 'M8_report', '{sample}_report.json')
    params:
        python = lambda w: config["software"]["python"],
        report_script = lambda w: config["scripts"]["generate_report"],
        output_dir = lambda w: os.path.join(config['output_dir'], 'M8_report')
    threads: 4
    log:
        os.path.join(config['output_dir'], 'logs', 'M8_report_{sample}.log')
    shell:
        """
        mkdir -p {params.output_dir}

        {params.python} /data/user/guojindan/Projects/XvirMind/scripts/run_generate_report.py \
            --sample {wildcards.sample} \
            --evidence {input.evidence} \
            --classification {input.classification} \
            --filtered {input.filtered} \
            --viral-contigs {input.viral_contigs} \
            --output-md {output.report_md} \
            --output-json {output.report_json} \
            2> {log}
        """
