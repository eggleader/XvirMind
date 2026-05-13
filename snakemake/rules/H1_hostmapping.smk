# H1 宿主基因比对规则
# 使用 Bowtie2 将 clean reads 比对到 EukaMarker 数据库
# 过滤: AS:i:>100, NM:i:<10, M:<89

# ============================================================
# H1 Bowtie2 mapping to EukaMarker
# ============================================================
rule H1_bowtie2_mapping:
    """
    H1 Bowtie2 mapping to eukaryotic marker database (EukaMarker)
    Filters: AS>100, NM<10, M<89 (soft clips)
    """
    input:
        fq1 = os.path.join(config['output_dir'], 'UpstreamPreprocessing', 'filter', '{sample}', 'cleanreads_r1.fq.gz'),
        fq2 = os.path.join(config['output_dir'], 'UpstreamPreprocessing', 'filter', '{sample}', 'cleanreads_r2.fq.gz')
    output:
        bam = os.path.join(config['output_dir'], 'HostIdentification', 'H1_host', 'EukaMarker_Mapping', '1.sortedbam', '{sample}_sorted.bam')
    params:
        bowtie2 = lambda w: config["software"]["bowtie2"],
        bowtie_index = lambda w: config["database"]["eukamarker_bowtie2"],
        samtools = lambda w: config["software"]["samtools"],
        cpu = config["resource"]["bowtie2"]["cpu"]
    threads: config["resource"]["bowtie2"]["cpu"]
    log:
        os.path.join(config['output_dir'], 'HostIdentification', 'logs', 'H1_bowtie2_{sample}.log')
    shell:
        """
        {params.bowtie2} -x {params.bowtie_index} -1 {input.fq1} -2 {input.fq2} \
            --very-sensitive-local -p {threads} --sensitive-local | \
        perl -ne 'if(/^\@/){{print;}}else{{@a=split /\\s+/;if(@m = $a[5]=~/(\\d+)\\M/g){{$m=0;foreach (@m){{$m += $_;}} if($m<89){{next;}}}};if (/AS:i:(\\d+)\\s+.*NM:i:(\\d+)/){{if (($1>100)&&($2<10)){{print;}}}}}}' | \
        {params.samtools} view -bS -F 4 | \
        {params.samtools} sort -o {output.bam}
        """
