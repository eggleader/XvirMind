#!/usr/bin/env python
"""
M5-M8 下游病毒鉴定结果汇总脚本
生成病毒鉴定、分类和过滤的汇总报告
"""
import os
import sys
import json
import pandas as pd
from pathlib import Path

def parse_coverage_csv(cov_file):
    """解析 coverage CSV 文件"""
    if not os.path.exists(cov_file):
        return None
    try:
        df = pd.read_csv(cov_file)
        return df
    except:
        return None

def parse_checkv_quality(quality_file):
    """解析 CheckV quality summary"""
    if not os.path.exists(quality_file):
        return None
    try:
        df = pd.read_csv(quality_file, sep='\t')
        return df
    except:
        try:
            df = pd.read_csv(quality_file)
            return df
        except:
            return None

def parse_filtered_tsv(filtered_file):
    """解析过滤后的病毒结果"""
    if not os.path.exists(filtered_file):
        return None
    try:
        df = pd.read_csv(filtered_file, sep='\t')
        return df
    except:
        return None

def get_viral_contigs_stats(contigs_file):
    """获取病毒 contigs 统计信息"""
    if not os.path.exists(contigs_file):
        return {'count': 0, 'total_length': 0, 'avg_length': 0}

    count = 0
    total_length = 0
    lengths = []

    with open(contigs_file, 'r') as f:
        for line in f:
            if line.startswith('>'):
                count += 1
            else:
                total_length += len(line.strip())
                lengths.append(len(line.strip()))

    return {
        'count': count,
        'total_length': total_length,
        'avg_length': total_length / count if count > 0 else 0,
        'max_length': max(lengths) if lengths else 0
    }

def generate_virus_summary(output_dir, sample_list, output_file):
    """生成病毒鉴定汇总报告"""
    samples = []
    with open(sample_list, 'r') as f:
        for line in f:
            parts = line.strip().split()
            if len(parts) >= 2:
                run_id = parts[0]
                sample_id = parts[1]
                samples.append({'run': run_id, 'sample': sample_id})

    sample_summaries = []
    all_viruses = []

    for sample_info in samples:
        sample_id = sample_info['sample']

        # M5: ORF 预测和病毒分类统计
        orf_file = os.path.join(output_dir, 'M5_classify', sample_id, f'{sample_id}.faa')
        orf_count = 0
        if os.path.exists(orf_file):
            with open(orf_file, 'r') as f:
                orf_count = sum(1 for line in f if line.startswith('>'))

        # 病毒 contigs 统计
        viral_contigs_file = os.path.join(output_dir, 'M5_classify', sample_id, 'viral_contigs.fna')
        viral_stats = get_viral_contigs_stats(viral_contigs_file)

        # RNA HMM coverage
        rna_coverage_file = os.path.join(output_dir, 'M5_classify', sample_id, 'rna_hmm', 'coverage.csv')
        rna_df = parse_coverage_csv(rna_coverage_file)
        rna_viral_hits = len(rna_df) if rna_df is not None else 0

        # DNA HMM coverage
        dna_coverage_file = os.path.join(output_dir, 'M5_classify', sample_id, 'dna_hmm', 'coverage.csv')
        dna_df = parse_coverage_csv(dna_coverage_file)
        dna_viral_hits = len(dna_df) if dna_df is not None else 0

        # CheckV quality
        checkv_file = os.path.join(output_dir, 'M5_classify', sample_id, 'checkv', 'quality_summary.tsv')
        checkv_df = parse_checkv_quality(checkv_file)
        if checkv_df is not None and len(checkv_df) > 0:
            high_quality = len(checkv_df[checkv_df.get('quality', checkv_df.columns[0] if len(checkv_df.columns) > 0 else '') == 'High'])
            medium_quality = len(checkv_df[checkv_df.get('quality', checkv_df.columns[0] if len(checkv_df.columns) > 0 else '') == 'Medium'])
        else:
            high_quality = medium_quality = 0

        # M6: ICTV 分类统计
        ictv_file = os.path.join(output_dir, 'M6_ictv', f'{sample_id}_classification_summary.tsv')
        ictv_df = parse_filtered_tsv(ictv_file)
        if ictv_df is not None:
            species_classified = len(ictv_df[ictv_df.get('classification_level', '') == 'species']) if 'classification_level' in ictv_df.columns else 0
            genus_classified = len(ictv_df[ictv_df.get('classification_level', '') == 'genus']) if 'classification_level' in ictv_df.columns else 0
        else:
            species_classified = genus_classified = 0

        # M7: 过滤后病毒
        filtered_file = os.path.join(output_dir, 'M7_filter', f'{sample_id}_filtered.tsv')
        filtered_df = parse_filtered_tsv(filtered_file)
        final_virus_count = len(filtered_df) if filtered_df is not None else 0

        # 构建样本汇总
        summary = {
            'sample': sample_id,
            'total_orfs': orf_count,
            'viral_contigs': viral_stats['count'],
            'viral_total_length': viral_stats['total_length'],
            'rna_viral_hits': rna_viral_hits,
            'dna_viral_hits': dna_viral_hits,
            'checkv_high_quality': high_quality,
            'checkv_medium_quality': medium_quality,
            'ictv_species_classified': species_classified,
            'ictv_genus_classified': genus_classified,
            'final_virus_count': final_virus_count
        }
        sample_summaries.append(summary)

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
            'total_viral_contigs': sum(s['viral_contigs'] for s in sample_summaries),
            'total_final_viruses': sum(s['final_virus_count'] for s in sample_summaries),
            'samples_with_high_quality': sum(1 for s in sample_summaries if s['checkv_high_quality'] > 0)
        }, f, indent=2)

    print(f"Summary saved to {output_file}")
    print(f"JSON summary saved to {json_output}")

    return df_summary

if __name__ == '__main__':
    if len(sys.argv) < 4:
        print("Usage: summarize_virus.py <output_dir> <sample_list> <output_file>")
        sys.exit(1)

    output_dir = sys.argv[1]
    sample_list = sys.argv[2]
    output_file = sys.argv[3]

    generate_virus_summary(output_dir, sample_list, output_file)
