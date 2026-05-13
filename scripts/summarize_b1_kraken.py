#!/usr/bin/env python
"""
B1 Kraken2 结果汇总脚本
生成细菌/微生物鉴定的详细汇总报告
"""
import os
import sys
import pandas as pd
import json
from pathlib import Path
from collections import defaultdict

def parse_kraken_report(report_file):
    """解析 Kraken2 report 文件"""
    data = []
    with open(report_file, 'r') as f:
        for line in f:
            parts = line.strip().split('\t')
            if len(parts) >= 6:
                try:
                    data.append({
                        'percentage': float(parts[0]),
                        'reads': int(parts[1]),
                        'taxonReads': int(parts[2]),
                        'rank': parts[3],
                        'taxID': parts[4] if parts[4] != '0' else '',
                        'name': parts[5].strip()
                    })
                except (ValueError, IndexError):
                    continue
    return pd.DataFrame(data)

def categorize_taxonomy(df):
    """将分类结果归类到主要分类群"""
    categories = {
        'Viruses': [],
        'Bacteria': [],
        'Archaea': [],
        'Eukaryota': [],
        'Unclassified': [],
        'Other': []
    }

    for _, row in df.iterrows():
        if row['rank'] in ['R', 'R1', 'D', 'D1']:
            continue

        name = row['name'].lower()
        rank = row['rank']

        # 直接通过分类名称判断
        if 'virus' in name and rank == 'D':
            categories['Viruses'].append(row)
        elif row['taxID'] == '2':  # Bacteria taxID
            categories['Bacteria'].append(row)
        elif row['taxID'] == '2157':  # Archaea taxID
            categories['Archaea'].append(row)
        elif row['taxID'] == '131567':  # Cellular organisms
            continue
        elif row['rank'] == 'U':
            categories['Unclassified'].append(row)
        elif row['rank'] == 'D' and row['taxID'] not in ['1', '131567']:
            categories['Other'].append(row)
        else:
            categories['Eukaryota'].append(row)

    return categories

def get_top_taxa(df, rank=None, top_n=20):
    """获取丰度最高的分类群"""
    if rank:
        df = df[df['rank'] == rank]
    return df.nlargest(top_n, 'reads')

def generate_summary_report(kraken_dir, output_file, sample_list_file):
    """生成汇总报告"""
    # 读取样本列表
    samples = []
    with open(sample_list_file, 'r') as f:
        for line in f:
            parts = line.strip().split()
            if len(parts) >= 2:
                run_id = parts[0]
                sample_id = parts[1]
                samples.append({'run': run_id, 'sample': sample_id})

    all_results = []
    sample_summaries = []

    for sample_info in samples:
        run_id = sample_info['run']
        sample_id = sample_info['sample']
        report_file = os.path.join(kraken_dir, run_id, 'kraken2.report.txt')

        if not os.path.exists(report_file):
            print(f"Warning: Report not found for {run_id}: {report_file}")
            continue

        df = parse_kraken_report(report_file)

        # 计算总 reads 数
        total_reads = df[df['rank'] == 'U']['reads'].sum() + df[df['rank'] != 'U'].groupby('taxID')['reads'].first().sum()

        # 获取各类别的 reads 数
        bacteria_reads = df[df['taxID'] == '2']['reads'].sum() if '2' in df['taxID'].values else 0
        virus_reads = df[df['name'].str.contains('virus', case=False, na=False)]['reads'].sum()
        archaea_reads = df[df['taxID'] == '2157']['reads'].sum() if '2157' in df['taxID'].values else 0

        # 获取物种水平的分类
        species_df = df[df['rank'] == 'S']
        top_species = species_df.nlargest(10, 'reads')

        sample_summary = {
            'sample': sample_id,
            'run': run_id,
            'total_classified_reads': df[df['rank'] != 'U']['reads'].sum(),
            'unclassified_reads': df[df['rank'] == 'U']['reads'].sum(),
            'bacteria_reads': bacteria_reads,
            'virus_reads': virus_reads,
            'archaea_reads': archaea_reads,
            'num_species_identified': len(species_df),
            'top_species': top_species[['name', 'reads', 'percentage']].to_dict('records') if len(top_species) > 0 else []
        }
        sample_summaries.append(sample_summary)

        # 添加到完整结果
        df['sample'] = sample_id
        df['run'] = run_id
        all_results.append(df)

    # 合并所有结果
    all_df = pd.concat(all_results, ignore_index=True) if all_results else pd.DataFrame()

    # 生成汇总表格
    summary_df = pd.DataFrame(sample_summaries)

    # 按分类群汇总
    taxonomy_summary = []
    if len(all_df) > 0:
        # Bacteria门水平
        bacteria_df = all_df[all_df['taxID'] == '2']
        if len(bacteria_df) > 0:
            phylum_df = all_df[(all_df['rank'] == 'P') & (all_df['name'] != 'Bacteria')]
            for _, row in phylum_df.iterrows():
                taxonomy_summary.append({
                    'category': 'Phylum',
                    'name': row['name'],
                    'total_reads': row['reads'],
                    'percentage': row['percentage']
                })

    # 保存结果
    os.makedirs(os.path.dirname(output_file), exist_ok=True)

    # 保存 JSON 汇总
    summary_output = output_file.replace('.tsv', '.json')
    with open(summary_output, 'w') as f:
        json.dump({
            'sample_summaries': sample_summaries,
            'taxonomy_summary': taxonomy_summary,
            'total_samples': len(sample_summaries)
        }, f, indent=2, default=str)

    # 保存 TSV 汇总
    summary_df.to_csv(output_file, sep='\t', index=False)

    # 保存完整结果
    if len(all_df) > 0:
        all_df.to_csv(os.path.join(os.path.dirname(output_file), 'all_kraken2_results.tsv'), sep='\t', index=False)

    print(f"Summary saved to {output_file}")
    print(f"JSON summary saved to {summary_output}")
    print(f"Total samples processed: {len(sample_summaries)}")

    return summary_df

if __name__ == '__main__':
    if len(sys.argv) < 4:
        print("Usage: summarize_b1_kraken.py <kraken_dir> <output_file> <sample_list>")
        sys.exit(1)

    kraken_dir = sys.argv[1]
    output_file = sys.argv[2]
    sample_list = sys.argv[3]

    generate_summary_report(kraken_dir, output_file, sample_list)
