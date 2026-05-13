"""
VirusID 工具模块 - 病毒鉴定
整合自 Database/WDL_scripts/PATK_VirusIdentification
"""
import os
import subprocess
import json
from typing import Dict, Any
from tools.base import ToolRegistry, ToolBase


class IterativeHMMSearch(ToolBase):
    """迭代式 HMMsearch 病毒鉴定工具"""

    @property
    def name(self) -> str:
        return "iterative_hmmsearch"

    @property
    def description(self) -> str:
        return """迭代式 HMMsearch 病毒鉴定工具。
        使用 CD-HIT 聚类、hmmbuild 构建迭代 HMM 模型。
        支持 RNA 病毒 (RdRp) 和 DNA 病毒标记基因的迭代式 HMM 搜索。
        输入：ORF 蛋白质序列 (.faa)
        输出：鉴定结果目录"""

    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "输入 ORF 蛋白质序列文件 (.faa)"},
                "hmm_db": {"type": "string", "description": "HMM 数据库文件路径"},
                "output_dir": {"type": "string", "description": "输出目录"},
                "search_type": {"type": "string", "enum": ["RNA", "DNA", "RNA+DNA"], "default": "RNA", "description": "搜索类型"},
                "threads": {"type": "integer", "default": 8, "description": "线程数"},
                "iteration": {"type": "integer", "default": 10, "description": "迭代次数"},
                "evalue": {"type": "string", "default": "1e-10", "description": "E-value 阈值"},
                "motif_cov": {"type": "number", "default": 0.75, "description": "motif 覆盖度阈值"}
            },
            "required": ["query", "hmm_db", "output_dir"]
        }

    def execute(self, query: str, hmm_db: str, output_dir: str,
                search_type: str = "RNA", threads: int = 8,
                iteration: int = 10, evalue: str = "1e-10",
                motif_cov: float = 0.75) -> str:
        os.makedirs(output_dir, exist_ok=True)

        script_path = "scripts/iterativehmmsearch.py"

        if not os.path.exists(script_path):
            return f"错误: 脚本不存在 {script_path}"

        cmd = f"""python {script_path} \
-q {query} \
-d {hmm_db} \
-o {output_dir} \
--threads {threads} \
--iteration {iteration} \
--evalue {evalue} \
--motifcov {motif_cov}"""

        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)

        if result.returncode == 0:
            return f"""HMM 迭代搜索完成！
类型: {search_type}
输入: {query}
输出目录: {output_dir}
{result.stdout[:500] if result.stdout else ''}"""
        else:
            return f"错误: {result.stderr}"


class MMseqsCluster(ToolBase):
    """MMseqs2 序列聚类工具"""

    @property
    def name(self) -> str:
        return "mmseqs_cluster"

    @property
    def description(self) -> str:
        return """MMseqs2 序列聚类工具。
        支持核酸序列 ANI80 聚类和蛋白序列 AAI95 聚类。
        用于病毒鉴定中的冗余序列去重和代表序列选取。
        输入：FASTA 序列
        输出：代表序列 + 聚类表"""

    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "input_fasta": {"type": "string", "description": "输入 FASTA 文件"},
                "output_dir": {"type": "string", "description": "输出目录"},
                "cluster_type": {"type": "string", "enum": ["nucleotide", "protein"], "default": "nucleotide", "description": "聚类类型"},
                "min_seq_id": {"type": "number", "default": 0.8, "description": "最小序列一致性"},
                "coverage": {"type": "number", "default": 0.8, "description": "覆盖度阈值"},
                "threads": {"type": "integer", "default": 4, "description": "线程数"}
            },
            "required": ["input_fasta", "output_dir"]
        }

    def execute(self, input_fasta: str, output_dir: str,
                cluster_type: str = "nucleotide", min_seq_id: float = 0.8,
                coverage: float = 0.8, threads: int = 4) -> str:
        os.makedirs(output_dir, exist_ok=True)

        if cluster_type == "nucleotide":
            prefix = "ANI80"
        else:
            prefix = "AAI95"

        cmd = f"""mmseqs easy-linclust \
--threads {threads} \
--min-seq-id {min_seq_id} \
--cov-mode 1 \
-c {coverage} \
{input_fasta} {output_dir}/{prefix} tmp_mmseqs"""

        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)

        if result.returncode == 0:
            return json.dumps({
                "status": "success",
                "representatives": f"{output_dir}/{prefix}_rep_seq.fasta",
                "cluster_table": f"{output_dir}/{prefix}_cluster.tsv"
            })
        else:
            return f"错误: {result.stderr}"


class CheckVAssess(ToolBase):
    """CheckV 病毒基因组评估工具"""

    @property
    def name(self) -> str:
        return "checkv_assess"

    @property
    def description(self) -> str:
        return """CheckV 病毒基因组质量评估工具。
        评估病毒序列的完整度、基因组类型和污染情况。
        输入：病毒 Contigs (FASTA)
        输出：质量报告"""

    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "contigs": {"type": "string", "description": "输入 contigs FASTA 文件"},
                "output_dir": {"type": "string", "description": "输出目录"},
                "checkv_db": {"type": "string", "description": "CheckV 数据库路径"},
                "threads": {"type": "integer", "default": 8, "description": "线程数"}
            },
            "required": ["contigs", "output_dir"]
        }

    def execute(self, contigs: str, output_dir: str,
                checkv_db: str = None, threads: int = 8) -> str:
        os.makedirs(output_dir, exist_ok=True)

        db_cmd = f"-d {checkv_db}" if checkv_db else ""

        cmd = f"""checkv end_to_end {contigs} {output_dir} \
{db_cmd} -t {threads}"""

        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)

        if result.returncode == 0:
            quality_file = os.path.join(output_dir, "quality_summary.tsv")
            return f"""CheckV 评估完成！
输出目录: {output_dir}
质量报告: {quality_file}"""
        else:
            return f"错误: {result.stderr}"


class HMMsearch(ToolBase):
    """HMMsearch 工具"""

    @property
    def name(self) -> str:
        return "hmmsearch"

    @property
    def description(self) -> str:
        return """HMMsearch - HMMER 工具，用于在序列数据库中搜索 HMM 配置文件。
        适用于病毒标记基因的特异性检测。
        输入：HMM 配置文件 + 查询序列
        输出：搜索结果 (DOMtblout 格式)"""

    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "查询序列文件"},
                "hmm_db": {"type": "string", "description": "HMM 数据库"},
                "output": {"type": "string", "description": "输出文件路径"},
                "evalue": {"type": "string", "default": "1e-10", "description": "E-value"},
                "domtblout": {"type": "boolean", "default": True, "description": "输出 domain table"},
                "threads": {"type": "integer", "default": 8, "description": "线程数"}
            },
            "required": ["query", "hmm_db", "output"]
        }

    def execute(self, query: str, hmm_db: str, output: str,
                evalue: str = "1e-10", domtblout: bool = True,
                threads: int = 8) -> str:
        output_dir = os.path.dirname(output) or "."
        os.makedirs(output_dir, exist_ok=True)

        dom_cmd = "--domtblout" if domtblout else ""

        cmd = f"""hmmsearch \
--cpu {threads} \
-E {evalue} \
-o /dev/null \
{dom_cmd} {output} \
{hmm_db} {query}"""

        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)

        if result.returncode == 0:
            return f"HMMsearch 完成！输出: {output}"
        else:
            return f"错误: {result.stderr}"


class GetorfPredict(ToolBase):
    """getorf ORF 预测工具"""

    @property
    def name(self) -> str:
        return "getorf_predict"

    @property
    def description(self) -> str:
        return """getorf - EMBOSS 工具，用于预测 ORF（开放阅读框）。
        从 DNA 序列中提取可能的蛋白质编码序列。
        输入：Contigs (FASTA)
        输出：ORF 序列 (.faa)"""

    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "contigs": {"type": "string", "description": "输入 contigs FASTA 文件"},
                "output": {"type": "string", "description": "输出文件路径"},
                "min_size": {"type": "integer", "default": 600, "description": "最小 ORF 长度 (nt)"},
                "sample_id": {"type": "string", "description": "样本 ID"}
            },
            "required": ["contigs", "output"]
        }

    def execute(self, contigs: str, output: str,
                min_size: int = 600, sample_id: str = None) -> str:
        output_dir = os.path.dirname(output) or "."
        os.makedirs(output_dir, exist_ok=True)

        if sample_id:
            out_file = os.path.join(output_dir, f"{sample_id}.faa")
        else:
            out_file = output

        cmd = f"getorf -sequence {contigs} {out_file} -minsize {min_size}"

        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)

        if result.returncode == 0:
            return f"ORF 预测完成！输出: {out_file}"
        else:
            return f"错误: {result.stderr}"


def register_all_tools():
    """注册所有病毒鉴定相关工具"""
    ToolRegistry.register(IterativeHMMSearch())
    ToolRegistry.register(MMseqsCluster())
    ToolRegistry.register(CheckVAssess())
    ToolRegistry.register(HMMsearch())
    ToolRegistry.register(GetorfPredict())
