from __future__ import annotations

import subprocess


def snakemake_dry_run(config_path: str) -> dict:
    cmd = ["snakemake", "-n", "-s", "Snakefile", "--configfile", config_path]
    proc = subprocess.run(cmd, text=True, capture_output=True)
    return {"success": proc.returncode == 0, "stdout": proc.stdout, "stderr": proc.stderr}


def snakemake_run(config_path: str, cores: int = 8) -> dict:
    cmd = ["snakemake", "--cores", str(cores), "-s", "Snakefile", "--configfile", config_path]
    proc = subprocess.run(cmd, text=True, capture_output=True)
    return {"success": proc.returncode == 0, "stdout": proc.stdout, "stderr": proc.stderr}
