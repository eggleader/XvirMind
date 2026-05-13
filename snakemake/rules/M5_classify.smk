# M5 Contig 分类注释规则
# HMM 搜索 + Diamond BLASTx + 迭代式病毒鉴定
# 关键环节拆分，支持灵活调参
# 支持多样本，使用 {sample} wildcard

# ============================================================
# M5.0 ORF 预测
# ============================================================
rule M5_getorf_predict:
    """
    M5.0 ORF 预测：使用 getorf 预测 Contigs 上的 ORF
    输入: 组装 Contigs (来自upstream流程)
    输出: 预测的 ORF (氨基酸序列)
    """
    input:
        contigs = os.path.join(config['output_dir'], 'UpstreamPreprocessing', 'assembly', '{sample}', '{sample}.contigs.1kb.renamed.fa')
    output:
        orfs = os.path.join(config['output_dir'], 'VirusIdentification', 'M5_classify', '{sample}', '{sample}.faa')
    params:
        getorf = lambda w: config["software"]["getorf"],
        output_dir = lambda w: os.path.join(config['output_dir'], 'VirusIdentification', 'M5_classify', w.sample),
        min_orf_size = config["params"]["min_orf_size"],
    threads: 4
    log:
        os.path.join(config['output_dir'], 'VirusIdentification', 'logs', 'M5_getorf_{sample}.log')
    shell:
        """
        mkdir -p {params.output_dir}

        {params.getorf} \
            -sequence {input.contigs} \
            -outseq {output.orfs} \
            -minsize {params.min_orf_size} \
            -table 1 \
            -auto \
            2> {log}
        """

# ============================================================
# M5.1 RNA病毒 HMM 迭代鉴定
# ============================================================
rule M5_rna_hmm_iter:
    """
    M5.1 RNA病毒 HMM 迭代鉴定
    使用 iterativehmmsearch.py 进行多轮迭代 HMM 搜索
    """
    input:
        orfs = os.path.join(config['output_dir'], 'VirusIdentification', 'M5_classify', '{sample}', '{sample}.faa')
    output:
        coverage = os.path.join(config['output_dir'], 'VirusIdentification', 'M5_classify', '{sample}', 'rna_hmm', 'coverage.csv'),
        protein_seqids = os.path.join(config['output_dir'], 'VirusIdentification', 'M5_classify', '{sample}', 'rna_hmm', 'putative_markerproteins.seqid.list'),
        contig_seqids = os.path.join(config['output_dir'], 'VirusIdentification', 'M5_classify', '{sample}', 'rna_hmm', 'putative_viralcontigs.seqid.list')
    params:
        python = lambda w: config["software"]["python"],
        iterhmm_script = lambda w: config["scripts"]["iterativehmmsearch"],
        parse_script = lambda w: config["scripts"]["parse_iterhmmresult"],
        rdrp_hmm = lambda w: config["database"]["rdrp_hmm"],
        rdrp_hmm_sensitive = lambda w: config["database"]["rdrp_hmm_full"],
        rna_mode = config["params"]["rna_search_mode"],
        hmm_evalue = config["params"]["hmm_evalue"],
        iteration_time = config["params"]["iteration_time"],
        output_dir = lambda w: os.path.join(config['output_dir'], 'VirusIdentification', 'M5_classify', w.sample, 'rna_hmm')
    threads: 8
    log:
        os.path.join(config['output_dir'], 'VirusIdentification', 'logs', 'M5_rna_hmm_{sample}.log')
    shell:
        """
        mkdir -p {params.output_dir}
        mkdir -p results/logs

        # 根据搜索模式选择HMM
        if [ "{params.rna_mode}" = "sensitive" ]; then
            HMM_DB="{params.rdrp_hmm_sensitive}"
        else
            HMM_DB="{params.rdrp_hmm}"
        fi

        # 运行RNA HMM迭代搜索（使用安全包装器）
        {params.python} -u /data/user/guojindan/Projects/XvirMind/scripts/run_iterhmm_safe.py \
            {params.output_dir} RNA \
            {params.iterhmm_script} \
            {params.parse_script} \
            {input.orfs} \
            "$HMM_DB" \
            --threads {threads} --evalue {params.hmm_evalue} --iteration {params.iteration_time}
        """

# ============================================================
# M5.2 DNA病毒 HMM 迭代鉴定
# ============================================================
rule M5_dna_hmm_iter:
    """
    M5.2 DNA病毒 HMM 迭代鉴定
    """
    input:
        orfs = os.path.join(config['output_dir'], 'VirusIdentification', 'M5_classify', '{sample}', '{sample}.faa')
    output:
        coverage = os.path.join(config['output_dir'], 'VirusIdentification', 'M5_classify', '{sample}', 'dna_hmm', 'coverage.csv'),
        protein_seqids = os.path.join(config['output_dir'], 'VirusIdentification', 'M5_classify', '{sample}', 'dna_hmm', 'putative_markerproteins.seqid.list'),
        contig_seqids = os.path.join(config['output_dir'], 'VirusIdentification', 'M5_classify', '{sample}', 'dna_hmm', 'putative_viralcontigs.seqid.list')
    params:
        python = lambda w: config["software"]["python"],
        iterhmm_script = lambda w: config["scripts"]["iterativehmmsearch"],
        parse_script = lambda w: config["scripts"]["parse_iterhmmresult"],
        dna_hmm = lambda w: config["database"]["dna_hmm"],
        hmm_evalue = config["params"]["hmm_evalue"],
        iteration_time = config["params"]["iteration_time"],
        output_dir = lambda w: os.path.join(config['output_dir'], 'VirusIdentification', 'M5_classify', w.sample, 'dna_hmm')
    threads: 8
    log:
        os.path.join(config['output_dir'], 'VirusIdentification', 'logs', 'M5_dna_hmm_{sample}.log')
    shell:
        """
        mkdir -p {params.output_dir}
        mkdir -p results/logs

        # 运行DNA HMM迭代搜索（使用安全包装器处理空结果）
        {params.python} -u scripts/run_iterhmm_safe.py \
            {params.output_dir} DNA \
            {params.iterhmm_script} \
            {params.parse_script} \
            {input.orfs} \
            {params.dna_hmm} \
            --threads {threads} --evalue {params.hmm_evalue} --iteration {params.iteration_time}
        """

# ============================================================
# M5.3 Diamond BLASTx (NR数据库)
# ============================================================
rule M5_diamond_blastx:
    """
    M5.3 Diamond BLASTx：使用 Diamond 对 Contigs 进行蛋白比对
    """
    input:
        contigs = os.path.join(config['output_dir'], 'UpstreamPreprocessing', 'assembly', '{sample}', '{sample}.contigs.1kb.renamed.fa')
    output:
        blastx = os.path.join(config['output_dir'], 'VirusIdentification', 'M5_classify', '{sample}', 'blastx_nr', 'blastx_nr.tsv')
    params:
        diamond = lambda w: config["software"]["diamond"],
        nr_db = lambda w: config["database"]["nr_db"],
        evalue = config["params"]["blastx_evalue"],
        identity = config["params"]["diamond_identity"],
        output_dir = lambda w: os.path.join(config['output_dir'], 'VirusIdentification', 'M5_classify', w.sample, 'blastx_nr')
    threads: 16
    log:
        os.path.join(config['output_dir'], 'VirusIdentification', 'logs', 'M5_diamond_{sample}.log')
    shell:
        """
        mkdir -p {params.output_dir}

        {params.diamond} blastx \
            -q {input.contigs} \
            -d {params.nr_db} \
            -o {output.blastx} \
            --outfmt 6 qseqid qlen sseqid slen qstart qend sstart send evalue bitscore length pident mismatch gaps stitle qcovhsp scovhsp \
            --evalue {params.evalue} \
            --id {params.identity} \
            --block-size 32.0 \
            --index-chunks 1 \
            --threads {threads} \
            2> {log}
        """

# ============================================================
# M5.4 CheckV 基因组评估
# ============================================================
rule M5_checkv:
    """
    M5.4 CheckV 基因组评估
    """
    input:
        viral_contigs = os.path.join(config['output_dir'], 'VirusIdentification', 'M5_classify', '{sample}', 'viral_contigs.fna')
    output:
        quality = os.path.join(config['output_dir'], 'VirusIdentification', 'M5_classify', '{sample}', 'checkv', 'quality_summary.tsv')
    params:
        checkv = lambda w: config["software"]["checkv"],
        checkv_db = lambda w: config["database"]["checkv_db"],
        output_dir = lambda w: os.path.join(config['output_dir'], 'VirusIdentification', 'M5_classify', w.sample, 'checkv')
    threads: 8
    log:
        os.path.join(config['output_dir'], 'VirusIdentification', 'logs', 'M5_checkv_{sample}.log')
    shell:
        """
        mkdir -p {params.output_dir}

        {params.checkv} end_to_end \
            {input.viral_contigs} \
            {params.output_dir} \
            -d {params.checkv_db} \
            -t {threads} \
            2> {log}
        """

# ============================================================
# M5.5 获取病毒Contigs序列
# ============================================================
rule M5_fetch_viral_contigs:
    """
    M5.5 获取病毒Contigs序列
    """
    input:
        rna_contigs = os.path.join(config['output_dir'], 'VirusIdentification', 'M5_classify', '{sample}', 'rna_hmm', 'putative_viralcontigs.seqid.list'),
        dna_contigs = os.path.join(config['output_dir'], 'VirusIdentification', 'M5_classify', '{sample}', 'dna_hmm', 'putative_viralcontigs.seqid.list'),
        all_contigs = os.path.join(config['output_dir'], 'UpstreamPreprocessing', 'assembly', '{sample}', '{sample}.contigs.1kb.renamed.fa')
    output:
        viral_contigs = os.path.join(config['output_dir'], 'VirusIdentification', 'M5_classify', '{sample}', 'viral_contigs.fna'),
        lenstat = os.path.join(config['output_dir'], 'VirusIdentification', 'M5_classify', '{sample}', 'viral_contigs.lenstat.tsv')
    params:
        seqkit = lambda w: config["software"]["seqkit"],
        output_dir = lambda w: os.path.join(config['output_dir'], 'VirusIdentification', 'M5_classify', w.sample)
    threads: 4
    log:
        os.path.join(config['output_dir'], 'VirusIdentification', 'logs', 'M5_fetch_{sample}.log')
    shell:
        """
        mkdir -p {params.output_dir}

        # 合并所有序列ID
        cat {input.rna_contigs} {input.dna_contigs} 2>/dev/null | sort -u > {params.output_dir}/all_contig_seqid.list

        if [ -s "{params.output_dir}/all_contig_seqid.list" ]; then
            {params.seqkit} grep -f {params.output_dir}/all_contig_seqid.list {input.all_contigs} > {output.viral_contigs}
            {params.seqkit} fx2tab -lni {output.viral_contigs} > {output.lenstat}
        else
            touch {output.viral_contigs}
            touch {output.lenstat}
        fi
        """
