"""
QC 工具模块 - 质量控制
"""
import os
import subprocess
from typing import Dict, Any
from tools.base import ToolRegistry, ToolBase


class FastpQC(ToolBase):
    """Fastp 质控工具"""

    @property
    def name(self) -> str:
        return "fastp_qc"

    @property
    def description(self) -> str:
        return """Fastp 质控工具 - 快速处理 FASTQ 文件的接头去除和质量过滤。
        功能：检测并去除接头序列、质量过滤、去重复、生成 QC 报告。
        输入：PE FASTQ 文件
        输出：Clean reads (FASTQ.gz)、JSON 报告、HTML 报告"""

    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "fq1": {"type": "string", "description": "输入 FASTQ R1 文件路径"},
                "fq2": {"type": "string", "description": "输入 FASTQ R2 文件路径"},
                "output_dir": {"type": "string", "description": "输出目录"},
                "detect_adapter": {"type": "boolean", "default": True, "description": "自动检测接头"},
                "dedup": {"type": "boolean", "default": True, "description": "去重复"},
                "quality_phred": {"type": "integer", "default": 20, "description": "质量阈值 Q20"},
                "length_required": {"type": "integer", "default": 50, "description": "最小读长"},
                "threads": {"type": "integer", "default": 8, "description": "线程数"}
            },
            "required": ["fq1", "fq2", "output_dir"]
        }

    def execute(self, fq1: str, fq2: str, output_dir: str,
                detect_adapter: bool = True, dedup: bool = True,
                quality_phred: int = 20, length_required: int = 50,
                threads: int = 8) -> str:
        os.makedirs(output_dir, exist_ok=True)

        sample_name = os.path.basename(fq1).split("_")[0]
        out_r1 = os.path.join(output_dir, f"{sample_name}_r1.fastp.fq.gz")
        out_r2 = os.path.join(output_dir, f"{sample_name}_r2.fastp.fq.gz")
        json_out = os.path.join(output_dir, f"{sample_name}.json")
        html_out = os.path.join(output_dir, f"{sample_name}.html")

        adapter_cmd = "--detect_adapter_for_pe" if detect_adapter else ""
        dedup_cmd = "--dedup --dup_calc_accuracy 3" if dedup else ""

        cmd = f"""fastp {adapter_cmd} {dedup_cmd} \
--qualified_quality_phred {quality_phred} --average_qual 20 --length_required {length_required} \
--lowcomplexity_filter --correction --thread {threads} \
-i {fq1} -o {out_r1} -I {fq2} -O {out_r2} \
--json {json_out} --html {html_out}"""

        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)

        if result.returncode == 0:
            return f"""质控完成！
输入: {fq1}, {fq2}
输出:
  - Clean R1: {out_r1}
  - Clean R2: {out_r2}
  - 报告: {html_out}"""
        else:
            return f"错误: {result.stderr}"


class SeqkitStats(ToolBase):
    """SeqKit 统计工具"""

    @property
    def name(self) -> str:
        return "seqkit_stats"

    @property
    def description(self) -> str:
        return """SeqKit 序列统计工具 - 计算 FASTA/FASTQ 文件的序列数、总长度、GC含量、平均长度等。"""

    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "file": {"type": "string", "description": "输入 FASTA/FASTQ 文件"},
                "output": {"type": "string", "description": "输出文件路径（可选）"}
            },
            "required": ["file"]
        }

    def execute(self, file: str, output: str = None) -> str:
        cmd = f"seqkit stats -la {file}"
        if output:
            cmd += f" -o {output}"

        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)

        if result.returncode == 0:
            return result.stdout
        else:
            return f"错误: {result.stderr}"


def register_all_tools():
    """注册所有 QC 相关工具"""
    ToolRegistry.register(FastpQC())
    ToolRegistry.register(SeqkitStats())
