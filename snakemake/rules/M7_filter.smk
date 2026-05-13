# M7 假阳性过滤规则
# 综合多规则过滤

# ============================================================
# M7.1 综合假阳性过滤
# ============================================================
rule M7_false_positive_filter:
    """
    M7.1 综合假阳性过滤：基于统计规则过滤假阳性
    """
    input:
        coverage = os.path.join(config['output_dir'], 'VirusIdentification', 'M5_classify', '{sample}', 'rna_hmm', 'coverage.csv'),
        genus = os.path.join(config['output_dir'], 'VirusIdentification', 'M6_ictv', '{sample}_genus.tsv'),
        family = os.path.join(config['output_dir'], 'VirusIdentification', 'M6_ictv', '{sample}_family.tsv'),
        checkv = os.path.join(config['output_dir'], 'VirusIdentification', 'M5_classify', '{sample}', 'checkv', 'quality_summary.tsv')
    output:
        filtered = os.path.join(config['output_dir'], 'VirusIdentification', 'M7_filter', '{sample}_filtered.tsv'),
        candidates = os.path.join(config['output_dir'], 'VirusIdentification', 'M7_filter', '{sample}_candidates.fa')
    params:
        python = lambda w: config["software"]["python"],
        filter_script = lambda w: config["scripts"]["false_positive_filter"],
        output_dir = lambda w: os.path.join(config['output_dir'], 'M7_filter'),
        min_coverage = config["params"]["min_coverage"],
        min_depth = config["params"]["min_depth"],
        min_reads = config["params"]["min_reads"]
    threads: 4
    log:
        os.path.join(config['output_dir'], 'VirusIdentification', 'logs', 'M7_filter_{sample}.log')
    shell:
        """
        mkdir -p {params.output_dir}

        {params.python} {params.filter_script} \
            --coverage {input.coverage} \
            --genus {input.genus} \
            --family {input.family} \
            --checkv {input.checkv} \
            --output {output.filtered} \
            --candidates {output.candidates} \
            --min-coverage {params.min_coverage} \
            --min-depth {params.min_depth} \
            --min-reads {params.min_reads} \
            2> {log}
        """

# ============================================================
# M7.2 evidence.json 汇总
# ============================================================
rule M7_aggregate_evidence:
    """
    M7.2 evidence.json 汇总
    """
    input:
        qc = os.path.join(config['output_dir'], 'UpstreamPreprocessing', 'filter', '{sample}', '01_fastp.json'),
        rna_hmm = os.path.join(config['output_dir'], 'VirusIdentification', 'M5_classify', '{sample}', 'rna_hmm', 'putative_markerproteins.seqid.list'),
        dna_hmm = os.path.join(config['output_dir'], 'VirusIdentification', 'M5_classify', '{sample}', 'dna_hmm', 'putative_markerproteins.seqid.list'),
        blastx = os.path.join(config['output_dir'], 'VirusIdentification', 'M5_classify', '{sample}', 'blastx_nr', 'blastx_nr.tsv'),
        genus = os.path.join(config['output_dir'], 'VirusIdentification', 'M6_ictv', '{sample}_genus.tsv'),
        filtered = os.path.join(config['output_dir'], 'VirusIdentification', 'M7_filter', '{sample}_filtered.tsv')
    output:
        evidence = os.path.join(config['output_dir'], 'VirusIdentification', 'M7_filter', '{sample}_evidence.json')
    params:
        python = lambda w: config["software"]["python"],
        aggregate_script = lambda w: config["scripts"]["aggregate_evidence"],
        output_dir = lambda w: os.path.join(config['output_dir'], 'M7_filter')
    threads: 4
    log:
        os.path.join(config['output_dir'], 'VirusIdentification', 'logs', 'M7_aggregate_{sample}.log')
    shell:
        """
        mkdir -p {params.output_dir}

        {params.python} /data/user/guojindan/Projects/XvirMind/scripts/run_aggregate_evidence.py \
            --sample {wildcards.sample} \
            --qc {input.qc} \
            --rna-hmm {input.rna_hmm} \
            --dna-hmm {input.dna_hmm} \
            --blastx-nr {input.blastx} \
            --genus {input.genus} \
            --filtered {input.filtered} \
            --output {output.evidence} \
            2> {log}
        """
