"""
Evolution 工具模块 - 进化分析
"""
import os
import subprocess
from typing import Dict, Any
from tools.base import ToolRegistry, ToolBase


class MafftAlign(ToolBase):
    """MAFFT 多序列比对工具"""

    @property
    def name(self) -> str:
        return "mafft_align"

    @property
    def description(self) -> str:
        return """MAFFT 多序列比对工具 - 高精度多序列比对。
        适用于核酸和蛋白质序列。
        输入：FASTA 多序列
        输出：比对结果 (FASTA/CLUSTAL)"""

    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "input": {"type": "string", "description": "输入 FASTA 文件"},
                "output": {"type": "string", "description": "输出文件路径"},
                "strategy": {"type": "string", "default": "auto", "description": "比对策略"},
                "threads": {"type": "integer", "default": 4, "description": "线程数"}
            },
            "required": ["input", "output"]
        }

    def execute(self, input: str, output: str, strategy: str = "auto",
                threads: int = 4) -> str:
        output_dir = os.path.dirname(output) or "."
        os.makedirs(output_dir, exist_ok=True)

        cmd = f"mafft --{strategy} --thread {threads} {input} > {output}"

        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)

        if result.returncode == 0:
            return f"多序列比对完成！输出: {output}"
        else:
            return f"错误: {result.stderr}"


class IqtreeBuild(ToolBase):
    """IQ-TREE 系统发育树构建工具"""

    @property
    def name(self) -> str:
        return "iqtree_build"

    @property
    def description(self) -> str:
        return """IQ-TREE 最大似然系统发育树构建工具。
        自动选择最佳替换模型，支持Bootstrap评估。
        输入：比对好的 FASTA 序列
        输出：系统发育树 (NEWICK)"""

    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "alignment": {"type": "string", "description": "输入比对文件"},
                "output_dir": {"type": "string", "description": "输出目录"},
                "model": {"type": "string", "default": "TEST", "description": "替换模型"},
                "bootstrap": {"type": "integer", "default": 1000, "description": "Bootstrap 重复数"},
                "threads": {"type": "integer", "default": 4, "description": "线程数"}
            },
            "required": ["alignment", "output_dir"]
        }

    def execute(self, alignment: str, output_dir: str, model: str = "TEST",
                bootstrap: int = 1000, threads: int = 4) -> str:
        os.makedirs(output_dir, exist_ok=True)

        aln_name = os.path.basename(alignment)
        output_prefix = os.path.join(output_dir, aln_name.replace(".afa", "").replace(".fasta", ""))

        cmd = f"""iqtree \
-s {alignment} \
-m {model} \
-b {bootstrap} \
-t AUTO \
-o {output_prefix} \
--threads {threads}"""

        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)

        if result.returncode == 0:
            tree_file = f"{output_prefix}.treefile"
            return f"系统发育树构建完成！输出: {tree_file}"
        else:
            return f"错误: {result.stderr}"


class TrimalTrim(ToolBase):
    """trimAl 序列裁剪工具"""

    @property
    def name(self) -> str:
        return "trimal_trim"

    @property
    def description(self) -> str:
        return """trimAl 自动裁剪工具 - 去除比对中的高噪声区域。
        自动选择最佳阈值进行序列裁剪。
        输入：MAFFT 比对结果
        输出：裁剪后的比对结果"""

    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "input": {"type": "string", "description": "输入比对文件"},
                "output": {"type": "string", "description": "输出文件路径"},
                "method": {"type": "string", "default": "automated1", "description": "裁剪方法"}
            },
            "required": ["input", "output"]
        }

    def execute(self, input: str, output: str, method: str = "automated1") -> str:
        cmd = f"trimal -in {input} -out {output} -{method}"

        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)

        if result.returncode == 0:
            return f"序列裁剪完成！输出: {output}"
        else:
            return f"错误: {result.stderr}"


def register_all_tools():
    """注册所有进化分析相关工具"""
    ToolRegistry.register(MafftAlign())
    ToolRegistry.register(IqtreeBuild())
    ToolRegistry.register(TrimalTrim())
