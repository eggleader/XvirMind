# XvirMind Snakemake 通用规则
# common.smk - 配置加载、辅助函数、WILDCARDS

import os
import sys
from pathlib import Path
from snakemake.logging import logger

# ============================================================
# 配置加载
# ============================================================
configfile: "snakemake/config/config.yaml"

# 确保样本名可用
if not config.get("sample"):
    config["sample"] = "test_sample"

SAMPLE = config["sample"]
OUTPUT_DIR = config["output_dir"].format(sample=SAMPLE)

# 获取脚本目录（绝对路径）
SCRIPT_DIR = Path(config.get("scripts", {}).get("iterativehmmsearch", "scripts")).parent.absolute()
if str(SCRIPT_DIR) == ".":
    SCRIPT_DIR = Path(os.getcwd()) / "scripts"

# ============================================================
# 数据库路径（从配置读取）
# ============================================================
DB_PATHS = {
    # HMM 数据库
    "RdRp_HMM": config["database"]["rdrp_hmm"],
    "RdRp_HMM_full": config["database"]["rdrp_hmm_full"],
    "DNA_HMM": config["database"]["dna_hmm"],

    # EukaMarker (宿主/真核生物标记)
    "EukaMarker_bowtie2": config["database"]["eukamarker_bowtie2"],
    "EukaMarker_blast": config["database"]["eukamarker_blast"],

    # 分类数据库
    "Kraken2": config["database"]["kraken2_db"],
    "NT": config["database"]["nt_db"],
    "NR": config["database"]["nr_db"],

    # 病毒鉴定
    "CheckV": config["database"]["checkv_db"],
    "VirusHostDB": config["database"]["virushostdb"],
}

# ============================================================
# 软件路径（从配置读取）
# ============================================================
SOFTWARE = config.get("software", {})

def get_software(name, default=""):
    """获取软件路径"""
    return SOFTWARE.get(name, default)

# ============================================================
# 脚本路径（从配置读取）
# ============================================================
SCRIPTS = config.get("scripts", {})

def get_script(name, default=""):
    """获取脚本路径"""
    return SCRIPTS.get(name, default)

# ============================================================
# 资源参数
# ============================================================
THREADS = config["resources"]["default_threads"]
MAX_MEMORY_GB = config["resources"]["max_memory_gb"]
TEMP_DIR = config["resources"]["temp_dir"]

# ============================================================
# 搜索类型配置
# ============================================================
SEARCH_VIRAL_TYPE = config.get("search", {}).get("viral_type", "RNA+DNA")
ITERATION_TIME = config.get("params", {}).get("iteration_time", 5)
RNA_SEARCH_MODE = config.get("params", {}).get("rna_search_mode", "sensitive")

# ============================================================
# 辅助函数
# ============================================================

def get_sample_name(fq_file):
    """从 FASTQ 文件路径提取样本名"""
    basename = os.path.basename(fq_file)
    # 移除 _R1/_R2 和 .fastq.gz 后缀
    name = basename.replace("_R1.fastq.gz", "").replace("_R2.fastq.gz", "")
    name = name.replace("_r1.fastq.gz", "").replace("_r2.fastq.gz", "")
    return name

def get_db_path(db_key):
    """获取数据库路径"""
    return DB_PATHS.get(db_key, "")

def ensure_dir(path):
    """确保目录存在"""
    os.makedirs(path, exist_ok=True)
    return path

def get_viral_type_input(wildcards):
    """获取病毒鉴定输入（根据搜索类型）"""
    inputs = []
    if SEARCH_VIRAL_TYPE in ['RNA', 'RNA+DNA']:
        inputs.extend(rules.M5_rna_hmm_iter.output)
    if SEARCH_VIRAL_TYPE in ['DNA', 'RNA+DNA']:
        inputs.extend(rules.M5_dna_hmm_iter.output)
    return inputs

# ============================================================
# 日志规则
# ============================================================
rule create_log:
    """创建日志文件"""
    output:
        log = "{output_dir}/logs/{step}.log"
    shell:
        "mkdir -p $(dirname {output}) && touch {output}"

# ============================================================
# 远程数据库提示
# ============================================================
def check_db_availability(db_key):
    """检查数据库是否可用"""
    db_path = DB_PATHS.get(db_key, "")
    if not db_path:
        return False
    return os.path.exists(db_path)

# ============================================================
# Wildcards 定义
# ============================================================
wildcard_constraints:
    sample = SAMPLE,
    step = "[A-Za-z0-9_]+",
    iter = "[0-9]+"

# ============================================================
# 全局目录创建
# ============================================================
onsuccess:
    shell("echo 'Pipeline completed successfully!'")

onerror:
    shell("echo 'Pipeline failed!' >&2")
