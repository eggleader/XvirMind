# H3 宿主基因BLAST比对规则
# 使用 BLASTn 将组装序列比对到 EukaMarker 数据库

# ============================================================
# H3 BLASTn against EukaMarker
# ============================================================
rule H3_blastn:
    """
    H3 BLASTN against EukaMarker BLAST database
    """
    input:
        assembly = os.path.join(config['output_dir'], 'UpstreamPreprocessing', 'assembly', '{sample}', '{sample}.contigs.1kb.renamed.fa')
    output:
        result = os.path.join(config['output_dir'], 'HostIdentification', 'H1_host', 'EukaMarker_megablast', '1.result', '{sample}_blast_results.txt'),
        filtered_result = os.path.join(config['output_dir'], 'HostIdentification', 'H1_host', 'EukaMarker_megablast', '2.result_filtered', '{sample}.blastn'),
        milestone = os.path.join(config['output_dir'], 'HostIdentification', 'H1_host', 'EukaMarker_megablast', '3.check_milestone', '{sample}.done')
    params:
        blastn = lambda w: config["software"]["blastn"],
        blast_db = lambda w: config["database"]["eukamarker_blast"],
        cpu = config["resource"]["blastn"]["cpu"]
    threads: config["resource"]["blastn"]["cpu"]
    log:
        os.path.join(config['output_dir'], 'HostIdentification', 'logs', 'H3_blastn_{sample}.log')
    shell:
        """
        mkdir -p $(dirname {output.result})
        mkdir -p $(dirname {output.filtered_result})
        mkdir -p $(dirname {output.milestone})

        {params.blastn} -query {input.assembly} -db {params.blast_db} \
            -outfmt 6 -evalue 1e-5 -max_target_seqs 50 -num_threads {threads} \
            -out {output.result}

        cat {output.result} | sed 's/^/{wildcards.sample}\\t/g' > {output.filtered_result}

        date > {output.milestone}
        """
