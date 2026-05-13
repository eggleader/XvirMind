#!/usr/bin/env python3
"""
报告生成器 - M8 鉴定报告生成

根据 evidence.json 生成结构化鉴定报告。

用法:
    python scripts/generate_report.py \
        --sample <sample_name> \
        --evidence <evidence.json> \
        --interpretation <interpretation.json> \
        --output-md <report.md> \
        --output-json <report.json>
"""

import argparse
import os
import sys
import json
import logging
from datetime import datetime

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def load_evidence(evidence_file):
    """加载 evidence.json"""
    if not os.path.exists(evidence_file):
        logger.error(f"证据文件不存在: {evidence_file}")
        return {}

    with open(evidence_file, 'r') as f:
        return json.load(f)


def load_interpretation(interpretation_file):
    """加载 AI 判读结果"""
    if not os.path.exists(interpretation_file):
        logger.warning(f"判读文件不存在: {interpretation_file}")
        return {'status': 'pending', 'message': 'AI 判读待完成'}

    with open(interpretation_file, 'r') as f:
        return json.load(f)


def generate_markdown_report(sample, evidence, interpretation):
    """生成 Markdown 格式报告"""

    qc = evidence.get('qc', {})
    seqkit = evidence.get('seqkit', {})
    kraken = evidence.get('kraken', {})
    rna_hits = evidence.get('rna_hmm_hits', [])
    dna_hits = evidence.get('dna_hmm_hits', [])
    ictv = evidence.get('ictv', {})
    candidates = evidence.get('candidates', [])

    total_reads_before = qc.get('before_filtering', {}).get('total_reads', 0)
    total_reads_after = qc.get('after_filtering', {}).get('total_reads', 0)
    q30_before = qc.get('before_filtering', {}).get('q30_rate', 0)
    q30_after = qc.get('after_filtering', {}).get('q30_rate', 0)

    report = f"""# 宏转录组病毒鉴定报告

**样本**: {sample}
**日期**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
**版本**: XvirMind v0.2

---

## 1. 样本概览

| 指标 | 值 |
|------|-----|
| 原始 Reads 数 | {total_reads_before:,} |
| 质控后 Reads 数 | {total_reads_after:,} |
| Q30 合格率 (原始) | {q30_before:.2%} |
| Q30 合格率 (质控后) | {q30_after:.2%} |
| 病毒 Reads 估算 | {kraken.get('viral_reads', 'N/A')} |

---

## 2. 病毒检测结果

### 2.1 RNA 病毒检测 (RdRp HMM)

- **HMM 命中数**: {len(rna_hits)}
"""

    if ictv.get('genus'):
        report += "\n| Contig | 分类 | 置信度 |\n|--------|------|--------|\n"
        for item in ictv['genus'][:10]:
            report += f"| {item['contig']} | {item['classification']} | {item['confidence']} |\n"

    report += f"""
### 2.2 DNA 病毒检测 (DNA 病毒 HMM)

- **HMM 命中数**: {len(dna_hits)}
"""

    if ictv.get('family'):
        report += "\n| Contig | 分类 | 置信度 |\n|--------|------|--------|\n"
        for item in ictv['family'][:10]:
            report += f"| {item['contig']} | {item['classification']} | {item['confidence']} |\n"

    report += f"""
---

## 3. 候选病毒列表

| Contig | 分类 | 置信度 | 证据 |
|--------|------|--------|------|
"""

    if candidates:
        for c in candidates[:20]:
            report += f"| {c['contig']} | {c['classification']} | {c['confidence']} | - |\n"
    else:
        report += "| - | - | - | - |\n"

    report += f"""
---

## 4. AI 综合判读

**状态**: {interpretation.get('status', 'unknown')}

{interpretation.get('message', 'AI 判读待完成')}

---

## 5. 审核清单

- [ ] 确认 HMM 命中的 E-value < 1e-5
- [ ] 检查 ICTV 分类结果的置信度
- [ ] 验证候选病毒的覆盖度和深度
- [ ] 排除可能的污染源

---

## 6. 附录

### 6.1 工具版本

- fastp: (见日志)
- MEGAHIT: (见日志)
- HMMER: (见日志)

### 6.2 数据库版本

- RdRp HMM: {evidence.get('timestamp', 'N/A')}
- DNA virus HMM: (见日志)

---

*本报告由 XvirMind 自动生成，供病毒学专家审核*
"""

    return report


def main():
    parser = argparse.ArgumentParser(description='报告生成器')
    parser.add_argument('--sample', required=True, help='样本名')
    parser.add_argument('--evidence', required=True, help='evidence.json 文件')
    parser.add_argument('--interpretation', required=True, help='AI 判读结果')
    parser.add_argument('--output-md', required=True, help='Markdown 报告输出')
    parser.add_argument('--output-json', required=True, help='JSON 报告输出')
    args = parser.parse_args()

    logger.info(f"开始生成报告: {args.sample}")

    evidence = load_evidence(args.evidence)
    interpretation = load_interpretation(args.interpretation)

    md_report = generate_markdown_report(args.sample, evidence, interpretation)

    os.makedirs(os.path.dirname(args.output_md) or '.', exist_ok=True)
    with open(args.output_md, 'w') as f:
        f.write(md_report)

    json_report = {
        'sample': args.sample,
        'timestamp': datetime.now().isoformat(),
        'version': 'XvirMind v0.2',
        'evidence': evidence,
        'interpretation': interpretation,
        'report_md': md_report
    }

    os.makedirs(os.path.dirname(args.output_json) or '.', exist_ok=True)
    with open(args.output_json, 'w') as f:
        json.dump(json_report, f, indent=2, ensure_ascii=False)

    logger.info(f"Markdown 报告: {args.output_md}")
    logger.info(f"JSON 报告: {args.output_json}")
    logger.info("报告生成完成")


if __name__ == '__main__':
    main()
