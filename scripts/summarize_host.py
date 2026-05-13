#!/usr/bin/env python
"""
H1-H5 宿主鉴定结果汇总脚本
生成宿主线粒体标记基因鉴定的汇总报告
"""
import os
import sys
import json
import pandas as pd
from pathlib import Path

def parse_coverage_file(coverage_file):
    """解析 samtools coverage 输出"""
    if not os.path.exists(coverage_file):
        return None
    data = []
    with open(coverage_file, 'r') as f:
        for line in f:
            parts = line.strip().split('\t')
            if len(parts) >= 9:
                try:
                    data.append({
                        'sample': parts[0],
                        'rname': parts[1],
                        'startpos': int(parts[2]),
                        'endpos': int(parts[3]),
                        'numreads': int(parts[4]),
                        'covbases': int(parts[5]),
                        'coverage': float(parts[6]),
                        'meandepth': float(parts[7]),
                        'meanbaseq': float(parts[8]),
                        'meanmapq': float(parts[9]) if len(parts) > 9 else 0
                    })
                except (ValueError, IndexError):
                    continue
    return pd.DataFrame(data) if data else None

def parse_blast_file(blast_file):
    """解析 BLAST 结果"""
    if not os.path.exists(blast_file):
        return None
    data = []
    with open(blast_file, 'r') as f:
        for line in f:
            parts = line.strip().split('\t')
            if len(parts) >= 12:
                try:
                    data.append({
                        'sample': parts[0],
                        'query': parts[1],
                        'rname': parts[2],
                        'pident': float(parts[3]),
                        'length': int(parts[4]),
                        'mismatch': int(parts[5]),
                        'gapopen': int(parts[6]),
                        'qstart': int(parts[7]),
                        'qend': int(parts[8]),
                        'sstart': int(parts[9]),
                        'send': int(parts[10]),
                        'evalue': float(parts[11]),
                        'bitscore': float(parts[12]) if len(parts) > 12 else 0
                    })
                except (ValueError, IndexError):
                    continue
    return pd.DataFrame(data) if data else None

def identify_marker(rname):
    """从参考序列名称中识别标记基因类型"""
    rname_upper = rname.upper()
    if 'CYTB' in rname_upper:
        return 'CYTB'
    elif 'COI' in rname_upper or 'COX' in rname_upper:
        return 'COI'
    elif 'ND1' in rname_upper or 'ND2' in rname_upper:
        return 'ND1'
    elif '12S' in rname_upper or '16S' in rname_upper:
        return 'rRNA'
    return 'Other'

def generate_host_summary(output_dir, sample_list, output_file):
    """生成宿主鉴定汇总报告"""
    samples = []
    with open(sample_list, 'r') as f:
        for line in f:
            parts = line.strip().split()
            if len(parts) >= 2:
                run_id = parts[0]
                sample_id = parts[1]
                samples.append({'run': run_id, 'sample': sample_id})

    all_coverage = []
    all_blast = []
    sample_summaries = []

    for sample_info in samples:
        run_id = sample_info['run']
        sample_id = sample_info['sample']

        # 解析 coverage 文件
        coverage_file = os.path.join(output_dir, 'H1_host', 'EukaMarker_Mapping', '2.filteredcoverage_q0', f'{sample_id}_coverage.txt')
        if os.path.exists(coverage_file):
            df_cov = parse_coverage_file(coverage_file)
            if df_cov is not None and len(df_cov) > 0:
                df_cov['marker'] = df_cov['rname'].apply(identify_marker)
                df_cov['sample'] = sample_id
                all_coverage.append(df_cov)

                # 按标记基因汇总
                marker_stats = df_cov.groupby('marker').agg({
                    'numreads': 'sum',
                    'coverage': 'mean',
                    'meandepth': 'mean'
                }).to_dict()

                # 筛选高质量匹配 (coverage >= 40)
                high_quality = df_cov[df_cov['coverage'] >= 40]
                high_quality_by_marker = high_quality.groupby('marker').size().to_dict()
            else:
                marker_stats = {}
                high_quality_by_marker = {}
        else:
            marker_stats = {}
            high_quality_by_marker = {}

        # 解析 BLAST 文件
        blast_file = os.path.join(output_dir, 'H1_host', 'EukaMarker_megablast', '2.result_filtered', f'{sample_id}.blastn')
        if os.path.exists(blast_file):
            df_blast = parse_blast_file(blast_file)
            if df_blast is not None and len(df_blast) > 0:
                df_blast['marker'] = df_blast['rname'].apply(identify_marker)
                df_blast['sample'] = sample_id
                all_blast.append(df_blast)

                # 高质量 BLAST 匹配 (identity >= 90, length >= 300)
                high_quality_blast = df_blast[(df_blast['pident'] >= 90) & (df_blast['length'] >= 300)]
                blast_stats_by_marker = high_quality_blast.groupby('marker').size().to_dict()
            else:
                blast_stats_by_marker = {}
        else:
            blast_stats_by_marker = {}

        # 构建样本汇总
        summary = {
            'sample': sample_id,
            'run': run_id,
            'total_mapped_reads': sum(marker_stats.get('numreads', {}).values()) if marker_stats else 0,
            'CYTB_coverage': marker_stats.get('coverage', {}).get('CYTB', 0),
            'COI_coverage': marker_stats.get('coverage', {}).get('COI', 0),
            'ND1_coverage': marker_stats.get('coverage', {}).get('ND1', 0),
            'CYTB_high_quality_hits': high_quality_by_marker.get('CYTB', 0),
            'COI_high_quality_hits': high_quality_by_marker.get('COI', 0),
            'ND1_high_quality_hits': high_quality_by_marker.get('ND1', 0),
            'CYTB_blast_hits': blast_stats_by_marker.get('CYTB', 0),
            'COI_blast_hits': blast_stats_by_marker.get('COI', 0),
            'ND1_blast_hits': blast_stats_by_marker.get('ND1', 0)
        }
        sample_summaries.append(summary)

    # 创建汇总 DataFrame
    df_summary = pd.DataFrame(sample_summaries)

    # 合并所有 coverage 数据
    if all_coverage:
        df_all_coverage = pd.concat(all_coverage, ignore_index=True)
        df_all_coverage.to_csv(os.path.join(os.path.dirname(output_file), 'all_coverage_data.tsv'), sep='\t', index=False)
    else:
        df_all_coverage = None

    # 合并所有 BLAST 数据
    if all_blast:
        df_all_blast = pd.concat(all_blast, ignore_index=True)
        df_all_blast.to_csv(os.path.join(os.path.dirname(output_file), 'all_blast_data.tsv'), sep='\t', index=False)
    else:
        df_all_blast = None

    # 保存结果
    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    df_summary.to_csv(output_file, sep='\t', index=False)

    # 保存 JSON 格式
    json_output = output_file.replace('.tsv', '.json')
    with open(json_output, 'w') as f:
        json.dump({
            'samples': sample_summaries,
            'total_samples': len(sample_summaries),
            'samples_with_cytb': sum(1 for s in sample_summaries if s['CYTB_high_quality_hits'] > 0),
            'samples_with_coi': sum(1 for s in sample_summaries if s['COI_high_quality_hits'] > 0),
            'samples_with_nd1': sum(1 for s in sample_summaries if s['ND1_high_quality_hits'] > 0)
        }, f, indent=2)

    print(f"Summary saved to {output_file}")
    print(f"JSON summary saved to {json_output}")

    return df_summary

if __name__ == '__main__':
    if len(sys.argv) < 4:
        print("Usage: summarize_host.py <output_dir> <sample_list> <output_file>")
        sys.exit(1)

    output_dir = sys.argv[1]
    sample_list = sys.argv[2]
    output_file = sys.argv[3]

    generate_host_summary(output_dir, sample_list, output_file)
