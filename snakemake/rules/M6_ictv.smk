# M6 ICTV 划界规则
# 属级种划界 + 科级判定

# ============================================================
# M6.1 ICTV 病毒分类
# ============================================================
rule M6_ictv_classify:
    """
    M6.1 ICTV 病毒分类
    基于 HMM 命中结果和 BLASTx 结果进行 ICTV 分类
    """
    input:
        viral_proteins = os.path.join(config['output_dir'], 'VirusIdentification', 'M5_classify', '{sample}', '{sample}.faa'),
        viral_contigs = os.path.join(config['output_dir'], 'VirusIdentification', 'M5_classify', '{sample}', 'viral_contigs.fna'),
        rna_hmm = os.path.join(config['output_dir'], 'VirusIdentification', 'M5_classify', '{sample}', 'rna_hmm', 'putative_markerproteins.seqid.list'),
        dna_hmm = os.path.join(config['output_dir'], 'VirusIdentification', 'M5_classify', '{sample}', 'dna_hmm', 'putative_markerproteins.seqid.list'),
        blastx = os.path.join(config['output_dir'], 'VirusIdentification', 'M5_classify', '{sample}', 'blastx_nr', 'blastx_nr.tsv'),
        checkv = os.path.join(config['output_dir'], 'VirusIdentification', 'M5_classify', '{sample}', 'checkv', 'quality_summary.tsv'),
        ictv_config = config["knowledge_graph"]["ictv_thresholds"]
    output:
        genus = os.path.join(config['output_dir'], 'VirusIdentification', 'M6_ictv', '{sample}_genus.tsv'),
        family = os.path.join(config['output_dir'], 'VirusIdentification', 'M6_ictv', '{sample}_family.tsv'),
        summary = os.path.join(config['output_dir'], 'VirusIdentification', 'M6_ictv', '{sample}_classification_summary.tsv')
    params:
        python = lambda w: config["software"]["python"],
        ictv_script = lambda w: config["scripts"]["ictv_classifier"],
        species_threshold = config["params"]["ictv"]["species_aa_identity"],
        genus_threshold = config["params"]["ictv"]["genus_aa_identity"],
        family_threshold = config["params"]["ictv"]["family_aa_identity"],
        output_dir = lambda w: os.path.join(config['output_dir'], 'M6_ictv')
    threads: 4
    log:
        os.path.join(config['output_dir'], 'logs', 'M6_ictv_{sample}.log')
    shell:
        """
        mkdir -p {params.output_dir}

        {params.python} /data/user/guojindan/Projects/XvirMind/scripts/run_ictv.py \
            --proteins {input.viral_proteins} \
            --contigs {input.viral_contigs} \
            --rna-hmm {input.rna_hmm} \
            --dna-hmm {input.dna_hmm} \
            --blastx {input.blastx} \
            --checkv {input.checkv} \
            --ictv-config {input.ictv_config} \
            --output-dir {params.output_dir} \
            --prefix {wildcards.sample} \
            --species-threshold {params.species_threshold} \
            --genus-threshold {params.genus_threshold} \
            --family-threshold {params.family_threshold} \
            2> {log}
        """
