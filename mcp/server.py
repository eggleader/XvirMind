from __future__ import annotations

from mcp.tools.snakemake_runner import snakemake_dry_run, snakemake_run


class XvirMindMCPServer:
    tools = {
        "snakemake_dry_run": snakemake_dry_run,
        "snakemake_run": snakemake_run,
    }


if __name__ == "__main__":
    print("XvirMind MCP scaffold loaded. Configure runtime integration as needed.")
