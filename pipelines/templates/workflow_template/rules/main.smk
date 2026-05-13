SAMPLES = [line.strip().split()[0] for line in open(config["sample_list"]) if line.strip()]

rule mark_done:
    input:
        sample_list=config["sample_list"]
    output:
        done="{outdir}/summary/{sample}.done"
    shell:
        """
        mkdir -p {config[outdir]}/summary
        echo "{wildcards.sample} done" > {output.done}
        """
