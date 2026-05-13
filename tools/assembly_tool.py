"""
Assembly 工具模块 - 序列组装
"""
import os
import subprocess
from typing import Dict, Any
from tools.base import ToolRegistry, ToolBase


class MegahitAssembly(ToolBase):
    """MEGAHIT 组装工具"""

    @property
    def name(self) -> str:
        return "megahit_assembly"

    @property
    def description(self) -> str:
        return """MEGAHIT de novo 组装工具 - 适用于宏基因组和宏转录组的高效组装器。
        特点：内存高效、支持大规模数据、多 k-mer 策略。
        输入：PE FASTQ clean reads
        输出：组装 Contigs (FASTA)"""

    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "r1": {"type": "string", "description": "输入 FASTQ R1 文件"},
                "r2": {"type": "string", "description": "输入 FASTQ R2 文件"},
                "output_dir": {"type": "string", "description": "输出目录"},
                "min_contig_len": {"type": "integer", "default": 300, "description": "最小 Contig 长度"},
                "k_min": {"type": "integer", "default": 21, "description": "最小 k-mer"},
                "k_max": {"type": "integer", "default": 141, "description": "最大 k-mer"},
                "k_step": {"type": "integer", "default": 12, "description": "k-mer 步长"},
                "threads": {"type": "integer", "default": 12, "description": "线程数"},
                "memory": {"type": "integer", "default": 20, "description": "内存使用 (GB)"}
            },
            "required": ["r1", "r2", "output_dir"]
        }

    def execute(self, r1: str, r2: str, output_dir: str,
                min_contig_len: int = 300, k_min: int = 21, k_max: int = 141,
                k_step: int = 12, threads: int = 12, memory: int = 20) -> str:
        os.makedirs(output_dir, exist_ok=True)

        sample_name = os.path.basename(r1).split("_")[0]
        contigs_out = os.path.join(output_dir, f"{sample_name}.contigs.fa")
        stats_out = os.path.join(output_dir, f"{sample_name}.contigs.stats")

        cmd = f"""megahit \
--memory {memory}000000000 \
--min-contig-len {min_contig_len} \
-t {threads} \
--k-min {k_min} --k-max {k_max} --k-step {k_step} \
--out-dir {output_dir} \
--out-prefix {sample_name} \
-1 {r1} -2 {r2}"""

        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)

        if result.returncode == 0:
            contigs_file = os.path.join(output_dir, f"{sample_name}.contigs.fa")

            # 生成统计
            stats_cmd = f"seqkit stats -la {contigs_file}"
            stats_result = subprocess.run(stats_cmd, shell=True, capture_output=True, text=True)

            return f"""组装完成！
输出 Contigs: {contigs_file}
统计信息:
{stats_result.stdout if stats_result.returncode == 0 else '无法生成统计'}"""
        else:
            return f"错误: {result.stderr}"


class SpadesAssembly(ToolBase):
    """SPAdes 组装工具"""

    @property
    def name(self) -> str:
        return "spades_assembly"

    @property
    def description(self) -> str:
        return """SPAdes de novo 组装工具 - 适用于单细胞和宏基因组组装。
        支持多种读长类型（Illumina、PacBio、Oxford Nanopore）。"""

    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "r1": {"type": "string", "description": "输入 FASTQ R1 文件"},
                "r2": {"type": "string", "description": "输入 FASTQ R2 文件"},
                "output_dir": {"type": "string", "description": "输出目录"},
                "k_sizes": {"type": "string", "default": "auto", "description": "k-mer 大小"},
                "threads": {"type": "integer", "default": 12, "description": "线程数"}
            },
            "required": ["r1", "r2", "output_dir"]
        }

    def execute(self, r1: str, r2: str, output_dir: str,
                k_sizes: str = "auto", threads: int = 12) -> str:
        os.makedirs(output_dir, exist_ok=True)

        cmd = f"""spades.py \
--careful \
-k {k_sizes} \
-t {threads} \
-1 {r1} -2 {r2} \
-o {output_dir}"""

        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)

        if result.returncode == 0:
            contigs_file = os.path.join(output_dir, "contigs.fasta")
            return f"组装完成！输出: {contigs_file}"
        else:
            return f"错误: {result.stderr}"


def register_all_tools():
    """注册所有组装相关工具"""
    ToolRegistry.register(MegahitAssembly())
    ToolRegistry.register(SpadesAssembly())
