#!/usr/bin/env python
"""
V1 病毒注释结果汇总脚本
生成 VirusHostDB 病毒-宿主关系注释的汇总报告
"""
import os
import sys
import json
import pandas as pd
from pathlib import Path
from collections import defaultdict

def parse_virushost_annotation(annotation_file):
    """解析 VirusHostDB 注释结果"""
    if not os.path.exists(annotation_file):
        return None
    try:
        # DIAMOND BLASTx 格式
        df = pd.read_csv(annotation_file, sep='\t', header=None,
                        names=['qseqid', 'sseqid', 'pident', 'length', 'evalue', 'bitscore',
                               'qcovhsp', 'staxids', 'sscinames', 'scomnames'])
        return df
    except Exception as e:
        print(f"Error parsing {annotation_file}: {e}")
        return None

def get_top_hosts(annotations_df, top_n=20):
    """获取丰度最高的宿主"""
    if annotations_df is None or len(annotations_df) == 0:
        return []

    host_counts = annotations_df.groupby('sscinames').size().sort_values(ascending=False)
    top_hosts = []
    for host, count in host_counts.head(top_n).items():
        host_data = annotations_df[annotations_df['sscinames'] == host]
        top_hosts.append({
            'host': host,
            'count': int(count),
            'avg_identity': float(host_data['pident'].mean()),
            'avg_length': float(host_data['length'].mean()),
            'avg_evalue': float(host_data['evalue'].mean())
        })
    return top_hosts

def get_virus_taxonomy(annotations_df):
    """获取病毒分类信息"""
    if annotations_df is None or len(annotations_df) == 0:
        return {}

    virus_info = annotations_df.groupby('qseqid').agg({
        'pident': 'max',
        'length': 'max',
        'bitscore': 'max',
        'sscinames': 'first',
        'scomnames': 'first'
    }).to_dict('index')

    return virus_info

def generate_annotation_summary(output_dir, sample_list, output_file):
    """生成病毒注释汇总报告"""
    samples = []
    with open(sample_list, 'r') as f:
        for line in f:
            parts = line.strip().split()
            if len(parts) >= 2:
                run_id = parts[0]
                sample_id = parts[1]
                samples.append({'run': run_id, 'sample': sample_id})

    all_annotations = []
    sample_summaries = []

    for sample_info in samples:
        sample_id = sample_info['sample']

        # 解析注释文件
        annotation_file = os.path.join(output_dir, 'V1_annotation', sample_id, 'virushost_annotation.tsv')
        df = parse_virushost_annotation(annotation_file)

        if df is not None and len(df) > 0:
            df['sample'] = sample_id
            all_annotations.append(df)

            # 获取Top宿主
            top_hosts = get_top_hosts(df, top_n=10)

            # 统计信息
            summary = {
                'sample': sample_id,
                'total_annotations': len(df),
                'unique_viruses': df['qseqid'].nunique(),
                'unique_hosts': df['sscinames'].nunique(),
                'avg_identity': float(df['pident'].mean()),
                'avg_length': float(df['length'].mean()),
                'high_identity_hits': len(df[df['pident'] >= 95]),
                'high_identity_percent': f"{len(df[df['pident'] >= 95]) / len(df) * 100:.1f}%",
                'top_host': top_hosts[0]['host'] if top_hosts else 'N/A',
                'top_host_count': top_hosts[0]['count'] if top_hosts else 0
            }
        else:
            summary = {
                'sample': sample_id,
                'total_annotations': 0,
                'unique_viruses': 0,
                'unique_hosts': 0,
                'avg_identity': 0,
                'avg_length': 0,
                'high_identity_hits': 0,
                'high_identity_percent': '0%',
                'top_host': 'N/A',
                'top_host_count': 0
            }

        sample_summaries.append(summary)

    # 合并所有注释数据
    if all_annotations:
        df_all = pd.concat(all_annotations, ignore_index=True)
        df_all.to_csv(os.path.join(os.path.dirname(output_file), 'all_virushost_annotations.tsv'),
                      sep='\t', index=False)
    else:
        df_all = None

    # 创建汇总 DataFrame
    df_summary = pd.DataFrame(sample_summaries)

    # 保存结果
    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    df_summary.to_csv(output_file, sep='\t', index=False)

    # 保存 JSON 格式
    json_output = output_file.replace('.tsv', '.json')
    with open(json_output, 'w') as f:
        json.dump({
            'samples': sample_summaries,
            'total_samples': len(sample_summaries),
            'total_annotations': sum(s['total_annotations'] for s in sample_summaries),
            'samples_with_annotations': sum(1 for s in sample_summaries if s['total_annotations'] > 0)
        }, f, indent=2)

    print(f"Summary saved to {output_file}")
    print(f"JSON summary saved to {json_output}")

    return df_summary

if __name__ == '__main__':
    if len(sys.argv) < 4:
        print("Usage: summarize_virus_annotation.py <output_dir> <sample_list> <output_file>")
        sys.exit(1)

    output_dir = sys.argv[1]
    sample_list = sys.argv[2]
    output_file = sys.argv[3]

    generate_annotation_summary(output_dir, sample_list, output_file)
