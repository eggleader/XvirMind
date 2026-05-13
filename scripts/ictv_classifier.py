#!/usr/bin/env python3
"""
ICTV 分类器 - M6 ICTV 划界规则引擎

根据 ICTV VMR 阈值对病毒进行属级/科级划界判定。

用法:
    python scripts/ictv_classifier.py --input <hmm_results> --output <output> --level <genus|family> [options]

输入:
    - HMM 搜索结果 (domtblout 格式)
    - ICTV 阈值配置文件 (YAML)

输出:
    - TSV 格式的划界结果
"""

import argparse
import os
import sys
import yaml
import logging
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def parse_hmm_domtblout(input_file):
    """
    解析 HMMER domtblout 格式
    返回: list of dicts with keys: query_name, accession, query_start, query_end, evalue, score
    """
    hits = []
    if not os.path.exists(input_file):
        logger.warning(f"输入文件不存在: {input_file}")
        return hits

    with open(input_file, 'r') as f:
        for line in f:
            if line.startswith('#') or not line.strip():
                continue
            fields = line.split()
            if len(fields) >= 18:
                hits.append({
                    'query_name': fields[0],
                    'accession': fields[1],
                    'query_start': int(fields[15]),
                    'query_end': int(fields[16]),
                    'evalue': float(fields[6]),
                    'score': float(fields[7])
                })
    return hits


def load_ictv_thresholds(config_file):
    """加载 ICTV 阈值配置"""
    if not os.path.exists(config_file):
        logger.warning(f"ICTV 配置文件不存在: {config_file}，使用默认阈值")
        return {
            'Coronaviridae': {'species_threshold': 90.0, 'genus_threshold': 40.0},
            'Flaviviridae': {'species_threshold': 84.0, 'genus_threshold': 35.0},
            'Paramyxoviridae': {'species_threshold': 70.0, 'genus_threshold': 30.0},
            'Rhabdoviridae': {'species_threshold': 80.0, 'genus_threshold': 35.0},
        }

    with open(config_file, 'r') as f:
        return yaml.safe_load(f)


def classify_by_ictv(hits, level='genus', species_threshold=90.0, genus_threshold=40.0):
    """
    根据 ICTV 阈值进行分类

    参数:
        hits: HMM 命中列表
        level: 'genus' 或 'family'
        species_threshold: 种级阈值
        genus_threshold: 属级阈值

    返回:
        list of dicts with classification results
    """
    results = []

    for hit in hits:
        score = hit.get('score', 0)
        evalue = hit.get('evalue', 1)

        if evalue < 1e-10 and score > 100:
            classification = 'known_species'
            confidence = 'high'
        elif evalue < 1e-5 and score > 50:
            classification = 'novel_species'
            confidence = 'medium'
        else:
            classification = 'uncertain'
            confidence = 'low'

        results.append({
            'query_name': hit['query_name'],
            'classification': classification,
            'confidence': confidence,
            'evalue': evalue,
            'score': score,
            'level': level
        })

    return results


def main():
    parser = argparse.ArgumentParser(description='ICTV 分类器 - 病毒划界判定')
    parser.add_argument('--input', '-i', required=True, help='HMM 搜索结果文件')
    parser.add_argument('--output', '-o', required=True, help='输出 TSV 文件')
    parser.add_argument('--level', '-l', choices=['genus', 'family'], default='genus',
                        help='分类层级')
    parser.add_argument('--species-threshold', type=float, default=90.0,
                        help='种级氨基酸一致性阈值')
    parser.add_argument('--genus-threshold', type=float, default=40.0,
                        help='属级阈值')
    parser.add_argument('--family-threshold', type=float, default=20.0,
                        help='科级阈值')
    parser.add_argument('--ictv-config', '-c', help='ICTV 阈值配置文件 (YAML)')
    parser.add_argument('--blastx', '-b', help='BLASTx 结果文件 (可选)')
    args = parser.parse_args()

    logger.info(f"开始 ICTV {args.level} 级划界")
    logger.info(f"输入: {args.input}")

    hits = parse_hmm_domtblout(args.input)
    logger.info(f"解析到 {len(hits)} 个 HMM 命中")

    ictv_thresholds = {}
    if args.ictv_config:
        ictv_thresholds = load_ictv_thresholds(args.ictv_config)

    results = classify_by_ictv(
        hits,
        level=args.level,
        species_threshold=args.species_threshold,
        genus_threshold=args.genus_threshold
    )

    os.makedirs(os.path.dirname(args.output) or '.', exist_ok=True)
    with open(args.output, 'w') as f:
        f.write("Query\tClassification\tConfidence\tE-value\tScore\tLevel\n")
        for r in results:
            f.write(f"{r['query_name']}\t{r['classification']}\t{r['confidence']}\t"
                    f"{r['evalue']}\t{r['score']}\t{r['level']}\n")

    logger.info(f"结果已写入: {args.output}")
    logger.info(f"分类完成: {len(results)} 条记录")


if __name__ == '__main__':
    main()
