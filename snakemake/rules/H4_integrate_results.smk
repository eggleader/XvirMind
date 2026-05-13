# H4 整合宿主鉴定结果规则
# 整合 coverage 和 blastn 结果

# ============================================================
# H4 Integrate host identification results
# ============================================================
rule H4_integrate_results:
    """
    H4 Integrate coverage and BLAST results for host identification
    Filter by marker (CYTB, COI, ND1), coverage >= 40, identity >= 90, length >= 300
    """
    input:
        depths = expand(os.path.join(config['output_dir'], 'HostIdentification', 'H1_host', 'EukaMarker_Mapping', '2.filteredcoverage_q0', '{sample}_coverage.txt'), sample=SAMPLES),
        blastresults = expand(os.path.join(config['output_dir'], 'HostIdentification', 'H1_host', 'EukaMarker_megablast', '2.result_filtered', '{sample}.blastn'), sample=SAMPLES)
    output:
        depthsummary = os.path.join(config['output_dir'], 'HostIdentification', 'H1_host', 'depths.txt'),
        blastsummary = os.path.join(config['output_dir'], 'HostIdentification', 'H1_host', 'blastresult.full.txt')
    log:
        os.path.join(config['output_dir'], 'HostIdentification', 'logs', 'H4_integrate.log')
    shell:
        """
        cat {input.depths} | grep -P '(CYTB|COI[-\\t]|ND1)' | awk '$7>=40' > {output.depthsummary}
        cat {input.blastresults} | grep -P '(CYTB|COI[-\\t]|ND1)' | awk '$4>=90 && $5>=300' > {output.blastsummary}
        """
