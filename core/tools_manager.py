"""
Tools Manager - 工具管理器
"""
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field


@dataclass
class ToolDescriptor:
    """工具描述符"""
    name: str
    description: str
    parameters: Dict = field(default_factory=dict)
    category: str = ""
    tags: List[str] = field(default_factory=list)
    examples: List[str] = field(default_factory=list)
    input_types: List[str] = field(default_factory=list)
    output_types: List[str] = field(default_factory=list)


class ToolsManager:
    """
    工具管理器
    - 工具元数据管理
    - 工具描述增强
    - 数据流校验
    - 工具推荐
    """

    CATEGORIES = {
        "sequence": ["seqkit"],
        "qc": ["fastp", "fastqc", "multiqc", "cutadapt"],
        "assembly": ["megahit", "spades"],
        "alignment": ["bowtie2", "minimap2", "diamond", "blast"],
        "taxonomy": ["kraken2", "taxonkit"],
        "evolution": ["mafft", "trimal", "iqtree"],
        "virusid": ["hmmsearch", "mmseqs", "checkv"],
        "knowledge": ["web_search", "text_processing"],
        "graph": ["kg_query"],
    }

    FORMAT_MAPPING = {
        ".fa": "fasta",
        ".fasta": "fasta",
        ".fq": "fastq",
        ".fastq": "fastq",
        ".fa.gz": "fasta_gz",
        ".fq.gz": "fastq_gz",
        ".bam": "bam",
        ".sam": "sam",
    }

    def __init__(self, config: Dict = None):
        self.config = config or {}
        self.tool_descriptors: Dict[str, ToolDescriptor] = {}
        self._load_builtin_descriptors()

    def _load_builtin_descriptors(self):
        """加载内置工具描述"""
        descriptors = {
            "fastp_qc": ToolDescriptor(
                name="fastp_qc",
                description="快速质控工具，支持接头去除、质量过滤、去重复",
                category="qc",
                tags=["质控", "过滤", "预处理"],
                input_types=["fastq", "fastq_gz"],
                output_types=["fastq", "json", "html"],
                examples=["对双端测序数据进行质控"]
            ),
            "megahit_assembly": ToolDescriptor(
                name="megahit_assembly",
                description="高效 de novo 组装工具，适用于宏基因组和宏转录组",
                category="assembly",
                tags=["组装", "组装", "de novo"],
                input_types=["fastq", "fastq_gz"],
                output_types=["fasta"],
                examples=["对宏转录组数据进行组装"]
            ),
            "iterative_hmmsearch": ToolDescriptor(
                name="iterative_hmmsearch",
                description="迭代式 HMM 搜索，用于病毒标记基因（RdRp/DNA病毒）鉴定",
                category="virusid",
                tags=["病毒鉴定", "HMM", "RdRp"],
                input_types=["fasta", "faa"],
                output_types=["txt", "csv"],
                examples=["对 ORF 序列进行 RNA 病毒鉴定"]
            ),
            "mmseqs_cluster": ToolDescriptor(
                name="mmseqs_cluster",
                description="MMseqs2 序列聚类，用于病毒序列去冗余",
                category="virusid",
                tags=["聚类", "去冗余", "MMseqs2"],
                input_types=["fasta"],
                output_types=["fasta", "tsv"],
                examples=["对病毒 Contigs 进行 ANI80 聚类"]
            ),
        }
        self.tool_descriptors.update(descriptors)

    def get_tools_by_category(self, category: str) -> List[ToolDescriptor]:
        """按分类获取工具"""
        return [d for d in self.tool_descriptors.values() if d.category == category]

    def get_all_categories(self) -> List[str]:
        """获取所有分类"""
        return list(set(d.category for d in self.tool_descriptors.values() if d.category))


# 全局实例
_tools_manager: Optional[ToolsManager] = None


def get_tools_manager() -> ToolsManager:
    global _tools_manager
    if _tools_manager is None:
        _tools_manager = ToolsManager()
    return _tools_manager
