"""
Alignment 工具模块 - 序列比对
"""
import os
import subprocess
from typing import Dict, Any
from tools.base import ToolRegistry, ToolBase


class Bowtie2Align(ToolBase):
    """Bowtie2 比对工具"""

    @property
    def name(self) -> str:
        return "bowtie2_align"

    @property
    def description(self) -> str:
        return """Bowtie2 本地比对工具 - 将 FASTQ reads 比对到参考序列。
        用于宿主去除、rRNA 去除等。
        输入：FASTQ reads + 参考序列索引
        输出：SAM/BAM 文件"""

    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "r1": {"type": "string", "description": "输入 FASTQ R1 文件"},
                "r2": {"type": "string", "description": "输入 FASTQ R2 文件"},
                "index": {"type": "string", "description": "Bowtie2 索引前缀"},
                "output_dir": {"type": "string", "description": "输出目录"},
                "un_conc": {"type": "boolean", "default": True, "description": "输出未比对reads"},
                "threads": {"type": "integer", "default": 8, "description": "线程数"}
            },
            "required": ["r1", "r2", "index", "output_dir"]
        }

    def execute(self, r1: str, r2: str, index: str, output_dir: str,
                un_conc: bool = True, threads: int = 8) -> str:
        os.makedirs(output_dir, exist_ok=True)

        sample_name = os.path.basename(r1).split("_")[0]
        sam_out = os.path.join(output_dir, f"{sample_name}.sam")
        un1_out = os.path.join(output_dir, f"{sample_name}.unpaired.1.fq.gz")
        un2_out = os.path.join(output_dir, f"{sample_name}.unpaired.2.fq.gz")

        unconc_cmd = f"--un-conc-gz {output_dir}/{sample_name}" if un_conc else ""

        cmd = f"""bowtie2 --local --threads {threads} {unconc_cmd} \
-1 {r1} -2 {r2} \
-x {index} \
-S {sam_out}"""

        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)

        if result.returncode == 0:
            return f"""比对完成！
SAM 文件: {sam_out}
未比对 R1: {un1_out}
未比对 R2: {un2_out}"""
        else:
            return f"错误: {result.stderr}"


class DiamondBlastx(ToolBase):
    """Diamond BLASTx 工具"""

    @property
    def name(self) -> str:
        return "diamond_blastx"

    @property
    def description(self) -> str:
        return """Diamond 蛋白比对工具 (BLASTx 模式) - 将核酸序列翻译后比对到蛋白数据库。
        速度比传统 BLAST 快 100-10000 倍。
        输入：Contigs (DNA)
        输出：BLASTx 比对结果 (M8 格式)"""

    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "输入查询文件 (FASTA)"},
                "db": {"type": "string", "description": "Diamond 数据库路径"},
                "output": {"type": "string", "description": "输出文件路径"},
                "evalue": {"type": "string", "default": "1e-5", "description": "E-value 阈值"},
                "max_target_seqs": {"type": "integer", "default": 10, "description": "最大目标序列数"},
                "threads": {"type": "integer", "default": 12, "description": "线程数"}
            },
            "required": ["query", "db", "output"]
        }

    def execute(self, query: str, db: str, output: str,
                evalue: str = "1e-5", max_target_seqs: int = 10,
                threads: int = 12) -> str:
        output_dir = os.path.dirname(output) or "."
        os.makedirs(output_dir, exist_ok=True)

        cmd = f"""diamond blastx \
-q {query} \
-d {db} \
-o {output} \
--outfmt 6 qseqid qlen sseqid slen qstart qend sstart send evalue bitscore length pident \
--evalue {evalue} \
--max-target-seqs {max_target_seqs} \
--block-size 8.0 \
--index-chunks 1 \
--threads {threads}"""

        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)

        if result.returncode == 0:
            return f"BLASTx 比对完成！输出: {output}"
        else:
            return f"错误: {result.stderr}"


class BlastnSearch(ToolBase):
    """BLASTN 核酸比对工具"""

    @property
    def name(self) -> str:
        return "blastn_search"

    @property
    def description(self) -> str:
        return """BLASTN 核酸比对工具 - 将查询序列比对到 NCBI NT 数据库。
        适用于病毒鉴定和分类。
        输入：Contigs (DNA)
        输出：BLASTN 比对结果"""

    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "输入查询文件"},
                "db": {"type": "string", "description": "NT 数据库路径"},
                "output": {"type": "string", "description": "输出文件路径"},
                "evalue": {"type": "string", "default": "1e-5", "description": "E-value"},
                "max_target_seqs": {"type": "integer", "default": 10, "description": "最大目标序列"},
                "threads": {"type": "integer", "default": 16, "description": "线程数"}
            },
            "required": ["query", "db", "output"]
        }

    def execute(self, query: str, db: str, output: str,
                evalue: str = "1e-5", max_target_seqs: int = 10,
                threads: int = 16) -> str:
        output_dir = os.path.dirname(output) or "."
        os.makedirs(output_dir, exist_ok=True)

        cmd = f"""export BLASTDB={db} && blastn \
-query {query} \
-db {db}/nt \
-out {output} \
-task megablast \
-evalue {evalue} \
-max_target_seqs {max_target_seqs} \
-outfmt '6 qseqid qlen saccver slen qstart qend sstart send evalue bitscore length pident staxid ssciname' \
-num_threads {threads}"""

        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)

        if result.returncode == 0:
            return f"BLASTN 比对完成！输出: {output}"
        else:
            return f"错误: {result.stderr}"


def register_all_tools():
    """注册所有比对相关工具"""
    ToolRegistry.register(Bowtie2Align())
    ToolRegistry.register(DiamondBlastx())
    ToolRegistry.register(BlastnSearch())
