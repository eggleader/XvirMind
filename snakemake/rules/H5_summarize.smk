# H5 宿主鉴定结果汇总规则
# 使用汇总脚本生成最终宿主鉴定结果

# ============================================================
# H5 Summarize host identification results
# ============================================================
rule H5_summarize:
    """
    H5 Summarize host identification results into final Excel report
    Input: depths.txt, blastresult.full.txt from H4
    """
    input:
        depths = os.path.join(config['output_dir'], 'HostIdentification', 'H1_host', 'depths.txt'),
        blastresults = os.path.join(config['output_dir'], 'HostIdentification', 'H1_host', 'blastresult.full.txt'),
        samplelist = config['sample_list']
    output:
        report = os.path.join(config['output_dir'], 'HostIdentification', 'H1_host', 'host_identification_summary.xlsx')
    params:
        python = lambda w: config["software"]["python"],
        summarize_script = "/data/user/guojindan/Projects/XvirMind/scripts/result_summarize_xvirmind.py"
    log:
        os.path.join(config['output_dir'], 'HostIdentification', 'logs', 'H5_summarize.log')
    shell:
        """
        {params.python} {params.summarize_script} {input.depths} {input.blastresults} {input.samplelist} {output.report}
        """

# ============================================================
# H_summary 宿主鉴定结果汇总 (TSV/JSON格式)
# ============================================================
rule H_summary:
    """
    H_summary 生成宿主鉴定结果汇总报告 (TSV/JSON格式)
    """
    input:
        samplelist = config['sample_list']
    output:
        summary = os.path.join(config['output_dir'], 'HostIdentification', 'H1_H5_summary', 'host_summary.tsv'),
        json_summary = os.path.join(config['output_dir'], 'HostIdentification', 'H1_H5_summary', 'host_summary.json')
    params:
        python = lambda w: config["software"]["python"],
        summarize_script = "/data/user/guojindan/Projects/XvirMind/scripts/summarize_host.py",
        output_dir = config['output_dir']
    log:
        os.path.join(config['output_dir'], 'logs', 'H_summary.log')
    shell:
        """
        mkdir -p $(dirname {output.summary})

        {params.python} {params.summarize_script} {params.output_dir} {input.samplelist} {output.summary}
        """
