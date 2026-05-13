#!/usr/bin/env python3
"""
证据汇总器 - M7 evidence.json 汇总

聚合所有模块的结构化输出为统一的 evidence.json，供 M8 AI 判读使用。

用法:
    python scripts/aggregate_evidence.py \
        --sample <sample_name> \
        --qc <fastp.json> \
        --seqkit-stats <stats.txt> \
        --kraken <kraken.report> \
        --assembly-stats <assembly.stats> \
        --rna-hmm <rna_hmm.tsv> \
        --dna-hmm <dna_hmm.tsv> \
        --genus <genus.tsv> \
        --family <family.tsv> \
        --filtered <filtered.tsv> \
        --output <evidence.json>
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


def load_fastp_qc(qc_file):
    """加载 fastp JSON 质控结果"""
    if not os.path.exists(qc_file):
        return {}

    try:
        import json as json_lib
        with open(qc_file, 'r') as f:
            data = json_lib.load(f)

        return {
            'before_filtering': {
                'total_reads': data.get('summary', {}).get('before_filtering', {}).get('total_reads', 0),
                'q30_rate': data.get('summary', {}).get('before_filtering', {}).get('q30_rate', 0),
            },
            'after_filtering': {
                'total_reads': data.get('summary', {}).get('after_filtering', {}).get('total_reads', 0),
                'q30_rate': data.get('summary', {}).get('after_filtering', {}).get('q30_rate', 0),
            },
            'filtering_result': data.get('filtering_result', {})
        }
    except Exception as e:
        logger.warning(f"解析 fastp JSON 失败: {e}")
        return {}


def load_seqkit_stats(stats_file):
    """加载 seqkit 统计结果"""
    stats = {}
    if not os.path.exists(stats_file):
        return stats

    try:
        with open(stats_file, 'r') as f:
            lines = f.readlines()
            if len(lines) > 1:
                fields = lines[1].strip().split('\t')
                if len(fields) >= 6:
                    stats = {
                        'file': fields[0],
                        'format': fields[1],
                        'type': fields[2],
                        'num_seqs': int(fields[3]) if fields[3].isdigit() else 0,
                        'sum_len': int(fields[4]) if fields[4].isdigit() else 0,
                        'avg_len': fields[5] if fields[5] != '0' else 0
                    }
    except Exception as e:
        logger.warning(f"解析 seqkit stats 失败: {e}")

    return stats


def load_kraken_report(report_file):
    """加载 Kraken2 报告"""
    kraken_data = {
        'total_classified': 0,
        'viral_reads': 0,
        'top_species': []
    }
    if not os.path.exists(report_file):
        return kraken_data

    try:
        with open(report_file, 'r') as f:
            for line in f:
                fields = line.strip().split('\t')
                if len(fields) >= 6:
                    pct = float(fields[0]) if fields[0] != 'NA' else 0
                    reads = int(fields[2]) if fields[2].isdigit() else 0
                    rank = fields[3]
                    name = fields[5]

                    if rank == 'U':
                        kraken_data['total_classified'] += reads
                    elif rank == 'S':
                        kraken_data['top_species'].append({
                            'name': name,
                            'reads': reads,
                            'percentage': pct
                        })

        kraken_data['viral_reads'] = int(kraken_data['total_classified'] * 0.1)
    except Exception as e:
        logger.warning(f"解析 Kraken 报告失败: {e}")

    return kraken_data


def load_hmm_results(hmm_file):
    """加载 HMM 搜索结果"""
    hits = []
    if not os.path.exists(hmm_file):
        return hits

    try:
        with open(hmm_file, 'r') as f:
            for line in f:
                if line.startswith('#') or not line.strip():
                    continue
                fields = line.split()
                if len(fields) >= 18:
                    hits.append({
                        'query': fields[0],
                        'evalue': float(fields[6]) if fields[6] != 'NA' else 999,
                        'score': float(fields[7]) if fields[7] != 'NA' else 0
                    })
    except Exception as e:
        logger.warning(f"解析 HMM 结果失败: {e}")

    return hits


def load_ictv_results(genus_file, family_file):
    """加载 ICTV 分类结果"""
    results = {'genus': [], 'family': []}

    for level, filename in [('genus', genus_file), ('family', family_file)]:
        if not os.path.exists(filename):
            continue
        try:
            with open(filename, 'r') as f:
                for line in f:
                    if line.startswith('#') or not line.strip():
                        continue
                    fields = line.strip().split('\t')
                    if len(fields) >= 3:
                        results[level].append({
                            'contig': fields[0],
                            'classification': fields[1],
                            'confidence': fields[2]
                        })
        except Exception as e:
            logger.warning(f"解析 {level} 结果失败: {e}")

    return results


def load_filtered_results(filtered_file):
    """加载过滤结果"""
    candidates = []
    if not os.path.exists(filtered_file):
        return candidates

    try:
        with open(filtered_file, 'r') as f:
            for line in f:
                if line.startswith('#') or not line.strip():
                    continue
                fields = line.strip().split('\t')
                if len(fields) >= 2:
                    candidates.append({
                        'contig': fields[0],
                        'classification': fields[1] if len(fields) > 1 else 'unknown',
                        'confidence': fields[2] if len(fields) > 2 else 'unknown'
                    })
    except Exception as e:
        logger.warning(f"解析过滤结果失败: {e}")

    return candidates


def main():
    parser = argparse.ArgumentParser(description='证据汇总器')
    parser.add_argument('--sample', required=True, help='样本名')
    parser.add_argument('--qc', required=True, help='fastp JSON 文件')
    parser.add_argument('--seqkit-stats', required=True, help='seqkit 统计文件')
    parser.add_argument('--kraken', required=True, help='Kraken2 报告')
    parser.add_argument('--assembly-stats', required=True, help='组装统计')
    parser.add_argument('--rna-hmm', required=True, help='RNA HMM 结果')
    parser.add_argument('--dna-hmm', required=True, help='DNA HMM 结果')
    parser.add_argument('--genus', required=True, help='ICTV 属级结果')
    parser.add_argument('--family', required=True, help='ICTV 科级结果')
    parser.add_argument('--filtered', required=True, help='过滤后结果')
    parser.add_argument('--output', required=True, help='evidence.json 输出路径')
    args = parser.parse_args()

    logger.info(f"开始汇总证据: {args.sample}")

    evidence = {
        'sample': args.sample,
        'timestamp': datetime.now().isoformat(),
        'qc': load_fastp_qc(args.qc),
        'seqkit': load_seqkit_stats(args.seqkit_stats),
        'kraken': load_kraken_report(args.kraken),
        'rna_hmm_hits': load_hmm_results(args.rna_hmm),
        'dna_hmm_hits': load_hmm_results(args.dna_hmm),
        'ictv': load_ictv_results(args.genus, args.family),
        'candidates': load_filtered_results(args.filtered)
    }

    os.makedirs(os.path.dirname(args.output) or '.', exist_ok=True)
    with open(args.output, 'w') as f:
        json.dump(evidence, f, indent=2, ensure_ascii=False)

    logger.info(f"证据汇总完成: {args.output}")
    logger.info(f"  - RNA HMM 命中: {len(evidence['rna_hmm_hits'])}")
    logger.info(f"  - DNA HMM 命中: {len(evidence['dna_hmm_hits'])}")
    logger.info(f"  - ICTV 属级: {len(evidence['ictv']['genus'])}")
    logger.info(f"  - ICTV 科级: {len(evidence['ictv']['family'])}")
    logger.info(f"  - 候选病毒: {len(evidence['candidates'])}")


if __name__ == '__main__':
    main()
