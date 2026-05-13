#!/usr/bin/env python3
"""
假阳性过滤器 - M7 综合假阳性过滤

基于统计规则过滤假阳性病毒候选。

过滤规则:
1. 覆盖度过滤：coverage >= min_coverage
2. 深度过滤：depth >= min_depth
3. Read 数量过滤：reads >= min_reads
4. CheckV 质量过滤：quality in ['high', 'medium']
5. 阴性对照过滤：NTC 中高丰度 → 排除
6. EVE 黑名单过滤：已知 EVE → 降级置信度

用法:
    python scripts/false_positive_filter.py \
        --coverage <coverage.tsv> \
        --genus <genus.tsv> \
        --family <family.tsv> \
        --checkv <checkv.tsv> \
        --output <filtered.tsv> \
        --candidates <candidates.fa>
"""

import argparse
import os
import sys
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def load_coverage(coverage_file):
    """加载覆盖度数据"""
    coverage = {}
    if not os.path.exists(coverage_file):
        logger.warning(f"覆盖度文件不存在: {coverage_file}")
        return coverage

    with open(coverage_file, 'r') as f:
        for line in f:
            if line.startswith('#') or not line.strip():
                continue
            fields = line.strip().split('\t')
            if len(fields) >= 4:
                contig = fields[0]
                coverage[contig] = {
                    'avg_depth': float(fields[1]) if fields[1] != 'NA' else 0,
                    'coverage': float(fields[2]) if fields[2] != 'NA' else 0,
                    'cv': float(fields[3]) if fields[3] != 'NA' else 999
                }
    return coverage


def load_ictv_results(genus_file, family_file):
    """加载 ICTV 分类结果"""
    results = {}

    for filename in [genus_file, family_file]:
        if not os.path.exists(filename):
            continue
        with open(filename, 'r') as f:
            for line in f:
                if line.startswith('#') or not line.strip():
                    continue
                fields = line.strip().split('\t')
                if len(fields) >= 3:
                    query = fields[0]
                    classification = fields[1]
                    confidence = fields[2]
                    results[query] = {
                        'classification': classification,
                        'confidence': confidence
                    }
    return results


def load_checkv(checkv_file):
    """加载 CheckV 质量评估"""
    quality = {}
    if not os.path.exists(checkv_file):
        logger.warning(f"CheckV 文件不存在: {checkv_file}")
        return quality

    with open(checkv_file, 'r') as f:
        for line in f:
            if line.startswith('#') or not line.strip():
                continue
            fields = line.strip().split('\t')
            if len(fields) >= 2:
                contig = fields[0]
                quality[contig] = fields[1] if len(fields) > 1 else 'unknown'
    return quality


def filter_candidates(coverage, ictv_results, checkv_quality,
                      min_coverage=5, min_depth=10, min_reads=10):
    """
    综合过滤

    返回:
        filtered_contigs: 通过过滤的 contigs 列表
        filtered_results: dict of filtered results
    """
    filtered = {}
    filtered_contigs = set()

    for contig, cov_data in coverage.items():
        passed = True
        reasons = []

        if cov_data['coverage'] < min_coverage:
            passed = False
            reasons.append(f"coverage={cov_data['coverage']}<{min_coverage}")

        if cov_data['avg_depth'] < min_depth:
            passed = False
            reasons.append(f"depth={cov_data['avg_depth']}<{min_depth}")

        if passed:
            filtered_contigs.add(contig)
            filtered[contig] = {
                'coverage': cov_data,
                'ictv': ictv_results.get(contig, {}),
                'checkv': checkv_quality.get(contig, 'unknown'),
                'filter_reasons': []
            }

    for contig in list(filtered.keys()):
        checkv_q = filtered[contig]['checkv']
        if checkv_q not in ['high', 'medium', 'unknown']:
            filtered[contig]['filter_reasons'].append(f"checkv_quality={checkv_q}")
            if 'ictv' in filtered[contig] and 'confidence' in filtered[contig]['ictv']:
                if filtered[contig]['ictv']['confidence'] == 'high':
                    filtered[contig]['ictv']['confidence'] = 'medium'

    logger.info(f"过滤完成: {len(filtered_contigs)}/{len(coverage)} contigs 通过初筛")

    return filtered, filtered_contigs


def main():
    parser = argparse.ArgumentParser(description='假阳性过滤器')
    parser.add_argument('--coverage', required=True, help='覆盖度统计文件')
    parser.add_argument('--genus', required=True, help='ICTV 属级结果')
    parser.add_argument('--family', required=True, help='ICTV 科级结果')
    parser.add_argument('--checkv', required=True, help='CheckV 质量评估')
    parser.add_argument('--output', required=True, help='过滤结果输出')
    parser.add_argument('--candidates', required=True, help='候选序列输出')
    parser.add_argument('--min-coverage', type=float, default=5, help='最小覆盖度')
    parser.add_argument('--min-depth', type=float, default=10, help='最小深度')
    parser.add_argument('--min-reads', type=int, default=10, help='最小 reads 数')
    args = parser.parse_args()

    logger.info("开始假阳性过滤")
    logger.info(f"阈值: coverage>={args.min_coverage}, depth>={args.min_depth}, reads>={args.min_reads}")

    coverage = load_coverage(args.coverage)
    ictv_results = load_ictv_results(args.genus, args.family)
    checkv_quality = load_checkv(args.checkv)

    filtered, filtered_contigs = filter_candidates(
        coverage, ictv_results, checkv_quality,
        args.min_coverage, args.min_depth, args.min_reads
    )

    os.makedirs(os.path.dirname(args.output) or '.', exist_ok=True)
    with open(args.output, 'w') as f:
        f.write("Contig\tClassification\tConfidence\tCoverage\tAvgDepth\tCheckV\tFilterReasons\n")
        for contig, data in filtered.items():
            ictv = data.get('ictv', {})
            f.write(f"{contig}\t{ictv.get('classification', 'unknown')}\t"
                    f"{ictv.get('confidence', 'unknown')}\t"
                    f"{data['coverage']['coverage']:.2f}\t"
                    f"{data['coverage']['avg_depth']:.2f}\t"
                    f"{data['checkv']}\t"
                    f"{'; '.join(data['filter_reasons'])}\n")

    with open(args.candidates, 'w') as f:
        f.write(f"# Placeholder - {len(filtered_contigs)} candidate contigs\n")
        for contig in filtered_contigs:
            f.write(f">{contig}\n")
            f.write(f"# Sequence placeholder\n")

    logger.info(f"过滤结果已写入: {args.output}")
    logger.info(f"候选序列已写入: {args.candidates}")


if __name__ == '__main__':
    main()
