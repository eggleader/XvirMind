"""
Taxonomy 工具模块 - 分类学工具
"""
import os
import subprocess
from typing import Dict, Any
from tools.base import ToolRegistry, ToolBase


class Kraken2Classify(ToolBase):
    """Kraken2 分类工具"""

    @property
    def name(self) -> str:
        return "kraken2_classify"

    @property
    def description(self) -> str:
        return """Kraken2 k-mer 分类工具 - 快速对宏基因组 reads 进行分类。
        使用 MiniKraken2（轻量版）或完整 RefSeq 数据库。
        输入：FASTQ reads
        输出：分类结果（taxonomy ID）"""

    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "r1": {"type": "string", "description": "输入 FASTQ R1"},
                "r2": {"type": "string", "description": "输入 FASTQ R2"},
                "db": {"type": "string", "description": "Kraken2 数据库路径"},
                "output": {"type": "string", "description": "输出文件路径"},
                "confidence": {"type": "number", "default": 0.3, "description": "置信度阈值"},
                "threads": {"type": "integer", "default": 8, "description": "线程数"}
            },
            "required": ["r1", "db", "output"]
        }

    def execute(self, r1: str, db: str, output: str, r2: str = None,
                confidence: float = 0.3, threads: int = 8) -> str:
        output_dir = os.path.dirname(output) or "."
        os.makedirs(output_dir, exist_ok=True)

        r2_cmd = f"-2 {r2}" if r2 else ""

        cmd = f"""kraken2 \
--db {db} \
--confidence {confidence} \
--threads {threads} \
{r2_cmd} \
--paired {r2} {r1} \
--output {output}"""

        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)

        if result.returncode == 0:
            return f"Kraken2 分类完成！输出: {output}"
        else:
            return f"错误: {result.stderr}"


class TaxonkitQuery(ToolBase):
    """TaxonKit 分类学查询工具"""

    @property
    def name(self) -> str:
        return "taxonkit_query"

    @property
    def description(self) -> str:
        return """TaxonKit 分类学处理工具 - 处理 NCBI Taxonomy 数据。
        支持根据 TaxID 获取分类信息、构建分类树等。
        输入：Taxonomy ID
        输出：分类信息"""

    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "taxid": {"type": "string", "description": "Taxonomy ID"},
                "rank": {"type": "string", "description": "要查询的分类等级"},
                "format": {"type": "string", "default": "tsv", "description": "输出格式"}
            },
            "required": ["taxid"]
        }

    def execute(self, taxid: str, rank: str = None, format: str = "tsv") -> str:
        cmd = f"taxonkit lineage {taxid}"

        if rank:
            cmd += f" | taxonkit filter -r {rank}"

        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)

        if result.returncode == 0:
            return result.stdout
        else:
            return f"错误: {result.stderr}"


def register_all_tools():
    """注册所有分类相关工具"""
    ToolRegistry.register(Kraken2Classify())
    ToolRegistry.register(TaxonkitQuery())
