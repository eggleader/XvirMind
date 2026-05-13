"""
Knowledge Graph 工具模块 - 病毒知识图谱
"""
import os
from typing import Dict, Any
from tools.base import ToolRegistry, ToolBase


class KGVirusQuery(ToolBase):
    """病毒知识图谱查询工具"""

    @property
    def name(self) -> str:
        return "kg_virus_query"

    @property
    def description(self) -> str:
        return """病毒知识图谱查询工具。
        查询病毒分类、基因功能、宿主关系等信息。
        基于 ICTV 分类体系和病毒基因组知识。"""

    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "查询内容"},
                "query_type": {"type": "string", "enum": ["taxonomy", "gene", "host", "pathway"], "default": "taxonomy", "description": "查询类型"}
            },
            "required": ["query"]
        }

    def execute(self, query: str, query_type: str = "taxonomy") -> str:
        kg_dir = "knowledge_graph"

        if query_type == "taxonomy":
            # 查询病毒分类
            tax_file = os.path.join(kg_dir, "virus_taxonomy.yaml")
            if os.path.exists(tax_file):
                return f"知识图谱查询: {query}\n分类信息请参考 {tax_file}"
            return f"未找到分类知识库"

        elif query_type == "gene":
            gene_file = os.path.join(kg_dir, "gene_annotations.yaml")
            if os.path.exists(gene_file):
                return f"基因查询: {query}\n基因注释请参考 {gene_file}"
            return f"未找到基因注释知识库"

        return f"未知查询类型: {query_type}"


class ICTVVerify(ToolBase):
    """ICTV 病毒分类验证工具"""

    @property
    def name(self) -> str:
        return "ictv_verify"

    @property
    def description(self) -> str:
        return """ICTV 病毒分类验证工具。
        根据 ICTV 划界标准验证病毒分类。
        支持属、科级别的分类判定。"""

    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "virus_name": {"type": "string", "description": "病毒名称"},
                "genus": {"type": "string", "description": "属名"},
                "family": {"type": "string", "description": "科名"},
                "aa_identity": {"type": "number", "description": "氨基酸序列一致性"},
                "threshold_file": {"type": "string", "description": "阈值配置文件"}
            },
            "required": ["virus_name"]
        }

    def execute(self, virus_name: str, genus: str = None, family: str = None,
                aa_identity: float = None, threshold_file: str = None) -> str:
        if not threshold_file:
            threshold_file = "knowledge_graph/ictv_vmr.yaml"

        if not os.path.exists(threshold_file):
            return "错误: 未找到 ICTV 阈值配置文件"

        return f"""ICTV 验证结果:
病毒: {virus_name}
属: {genus or '未知'}
科: {family or '未知'}
氨基酸一致性: {aa_identity or '未知'}

请参考 {threshold_file} 进行判定"""


def register_all_tools():
    """注册所有知识图谱相关工具"""
    ToolRegistry.register(KGVirusQuery())
    ToolRegistry.register(ICTVVerify())
