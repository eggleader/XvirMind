"""
工具自动发现与注册
扫描 tools/ 目录下的所有工具模块，自动注册到 ToolRegistry
"""

from .base import ToolRegistry

# 工具模块列表 - 新增工具时在此添加
TOOL_MODULES = [
    "qc_tool",          # 质控（fastp/fastqc/multiqc）
    "assembly_tool",    # 组装（megahit/spades）
    "alignment_tool",   # 比对（bowtie2/minimap2/diamond/blast）
    "taxonomy_tool",    # 分类（kraken2/taxonkit）
    "evolution_tool",   # 进化（mafft/iqtree/trimal）
    "virusid_tool",     # 病毒鉴定（HMM/MMseqs2/CheckV）
    "knowledge_tool",  # 知识库
    "graph_tool",       # 知识图谱
]


def discover_and_register_tools():
    """自动发现并注册所有工具"""
    for module_name in TOOL_MODULES:
        try:
            module = __import__(f"tools.{module_name}",
                                fromlist=["register_all_tools"])
            module.register_all_tools()
            print(f"[XvirMind] 已加载工具模块: {module_name}")
        except ImportError as e:
            print(f"[XvirMind] 警告: 无法加载工具模块 {module_name}: {e}")
        except Exception as e:
            print(f"[XvirMind] 警告: 加载工具模块 {module_name} 时出错: {e}")


def get_available_tools():
    """获取所有可用工具信息"""
    tools = ToolRegistry.list_tools()
    return [
        {
            "name": t.name,
            "description": t.description,
            "parameters": t.parameters
        }
        for t in tools
    ]


def execute_tool(tool_name: str, **kwargs) -> str:
    """执行指定工具"""
    tool = ToolRegistry.get(tool_name)
    if not tool:
        return f"错误: 未知工具 '{tool_name}'"
    return tool.execute(**kwargs)
