# B1 Kraken2 微生物鉴定规则
# 使用 Kraken2 对 clean reads 进行物种分类

# ============================================================
# B1 Kraken2 classification
# ============================================================
rule B1_kraken2:
    """
    B1 Kraken2 taxonomic classification of clean reads
    Uses Standard Kraken2 database for microbial identification
    """
    input:
        fq1 = os.path.join(config['output_dir'], 'UpstreamPreprocessing', 'filter', '{run}', 'cleanreads_r1.fq.gz'),
        fq2 = os.path.join(config['output_dir'], 'UpstreamPreprocessing', 'filter', '{run}', 'cleanreads_r2.fq.gz')
    output:
        report = os.path.join(config['output_dir'], 'MicrobialIdentification', 'B1_kraken2', '{run}', 'kraken2.report.txt'),
        output = os.path.join(config['output_dir'], 'MicrobialIdentification', 'B1_kraken2', '{run}', 'kraken2.output.txt')
    params:
        kraken2 = lambda w: config["software"]["kraken2"],
        kraken2_db = lambda w: config["database"]["kraken2_db"],
        confidence = config["params"]["kraken_confidence"],
        cpu = config["resource"]["kraken2"]["cpu"]
    threads: config["resource"]["kraken2"]["cpu"]
    log:
        os.path.join(config['output_dir'], 'logs', 'B1_kraken2_{run}.log')
    shell:
        """
        mkdir -p $(dirname {output.report})

        {params.kraken2} --db {params.kraken2_db} \
            --paired {input.fq1} {input.fq2} \
            --report {output.report} \
            --output {output.output} \
            --confidence {params.confidence} \
            --gzip-compressed \
            --threads {threads} \
            2> {log}
        """

# ============================================================
# B1.1 Kraken2 results filtering - Bacteria only
# ============================================================
rule B1_filter_bacteria:
    """
    B1.1 Extract bacterial classification results from Kraken2 report
    """
    input:
        report = os.path.join(config['output_dir'], 'MicrobialIdentification', 'B1_kraken2', '{run}', 'kraken2.report.txt')
    output:
        bacteria_report = os.path.join(config['output_dir'], 'MicrobialIdentification', 'B1_kraken2', '{run}', 'bacteria.report.txt'),
        species_report = os.path.join(config['output_dir'], 'MicrobialIdentification', 'B1_kraken2', '{run}', 'species.report.txt')
    params:
        python = lambda w: config["software"]["python"]
    log:
        os.path.join(config['output_dir'], 'logs', 'B1_filter_{run}.log')
    shell:
        """
        # Extract bacteria (taxonomy ID 2) - includes Domain level Bacteria and its descendants
        awk '$3 == "D" && $5 == "2" {{print}}' {input.report} > {output.bacteria_report}
        # Also add any entries that are descendants of Bacteria (have 2 in their lineage)
        awk '$5 == "2" {{print}}' {input.report} >> {output.bacteria_report}

        # Extract species-level (rank S) classifications
        awk '$4 == "S" && $2 ~ /^[0-9]+$/ {{print}}' {input.report} > {output.species_report}
        """

# ============================================================
# B1.2 Kraken2 results summarization across samples
# ============================================================
rule B1_summarize:
    """
    B1.2 Summarize Kraken2 results across all samples
    """
    input:
        reports = expand(os.path.join(config['output_dir'], 'MicrobialIdentification', 'B1_kraken2', '{run}', 'kraken2.report.txt'), run=RUN_INDEX.keys())
    output:
        summary = os.path.join(config['output_dir'], 'MicrobialIdentification', 'summary', 'all_samples_kraken2_summary.txt'),
        bacteria_summary = os.path.join(config['output_dir'], 'MicrobialIdentification', 'summary', 'bacteria_summary.txt'),
        species_summary = os.path.join(config['output_dir'], 'MicrobialIdentification', 'summary', 'species_summary.txt'),
        json_summary = os.path.join(config['output_dir'], 'MicrobialIdentification', 'summary', 'b1_summary.json')
    params:
        python = lambda w: config["software"]["python"],
        summarize_script = "/data/user/guojindan/Projects/XvirMind/scripts/summarize_b1_kraken.py",
        kraken_dir = os.path.join(config['output_dir'], 'MicrobialIdentification', 'B1_kraken2'),
        sample_list = config['sample_list']
    log:
        os.path.join(config['output_dir'], 'logs', 'B1_summarize.log')
    shell:
        """
        mkdir -p $(dirname {output.summary})

        # Combine all reports with sample names
        for report in {input.reports}; do
            sample=$(basename $(dirname $report))
            awk -v sample="$sample" '{{print sample"\\t"$0}}' $report
        done > {output.summary}

        # Extract bacterial results
        awk -F'\\t' '$3 == "B" {{print}}' {output.summary} > {output.bacteria_summary}

        # Extract species-level results
        awk -F'\\t' '$4 == "S" {{print}}' {output.summary} > {output.species_summary}

        # Run Python summary script
        {params.python} {params.summarize_script} {params.kraken_dir} {output.json_summary} {params.sample_list}
        """
