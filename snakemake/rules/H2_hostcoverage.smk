# H2 宿主覆盖度计算规则
# 使用 Samtools coverage 计算比对覆盖度

# ============================================================
# H2 Samtools coverage calculation
# ============================================================
rule H2_samtools_coverage:
    """
    H2 Calculate per-reference coverage from BAM file
    Output: coverage per marker (CYTB, COI, ND1)
    """
    input:
        bam = os.path.join(config['output_dir'], 'HostIdentification', 'H1_host', 'EukaMarker_Mapping', '1.sortedbam', '{sample}_sorted.bam')
    output:
        coverage = os.path.join(config['output_dir'], 'HostIdentification', 'H1_host', 'EukaMarker_Mapping', '2.filteredcoverage_q0', '{sample}_coverage.txt')
    params:
        samtools = lambda w: config["software"]["samtools"]
    threads: 4
    log:
        os.path.join(config['output_dir'], 'HostIdentification', 'logs', 'H2_coverage_{sample}.log')
    shell:
        """
        mkdir -p $(dirname {output.coverage})

        {params.samtools} coverage --ff UNMAP,SECONDARY,QCFAIL,DUP -H -q 0 {input.bam} | \
            awk '$6>0' | \
            sed 's/^{wildcards.sample}\\t/{wildcards.sample}\\t/g' > {output.coverage}
        """
