#!/usr/bin/env python
"""
U1-U6 上游预处理结果汇总脚本
生成质控、过滤和组装的汇总报告
"""
import os
import sys
import json
import pandas as pd
from pathlib import Path

def parse_fastp_json(json_file):
    """解析 fastp JSON 报告"""
    import json
    if not os.path.exists(json_file):
        return None
    with open(json_file, 'r') as f:
        data = json.load(f)
    return {
        'sample': Path(json_file).parent.name,
        'raw_reads': data.get('summary', {}).get('raw_reads', 0),
        'raw_bases': data.get('summary', {}).get('raw_bases', 0),
        'clean_reads': data.get('summary', {}).get('clean_reads', 0),
        'clean_bases': data.get('summary', {}).get('clean_bases', 0),
        'q30_rate': data.get('summary', {}).get('q30_rate', 0),
        'gc_content': data.get('summary', {}).get('gc_content', 0),
        'duplicate_rate': data.get('duplication', {}).get('rate', 0) if 'duplication' in data else 0
    }

def parse_seqkit_stat(stat_file):
    """解析 seqkit stat 输出"""
    if not os.path.exists(stat_file):
        return None
    with open(stat_file, 'r') as f:
        content = f.read()
    # 解析 JSON 格式的 seqkit stat
    import json
    try:
        data = json.loads(content)
        if data:
            return {
                'num_seqs': data[0].get('num_seqs', 0),
                'sum_len': data[0].get('sum_len', 0),
                'avg_len': data[0].get('avg_len', 0),
                'min_len': data[0].get('min_len', 0),
                'max_len': data[0].get('max_len', 0)
            }
    except:
        return None

def get_assembly_stats(assembly_file):
    """获取组装统计信息"""
    if not os.path.exists(assembly_file):
        return None

    total_len = 0
    contig_count = 0
    lengths = []

    with open(assembly_file, 'r') as f:
        for line in f:
            if line.startswith('>'):
                contig_count += 1
            else:
                total_len += len(line.strip())
                lengths.append(len(line.strip()))

    if lengths:
        lengths.sort(reverse=True)
        n50 = 0
        cumsum = 0
        for length in lengths:
            cumsum += length
            if cumsum >= total_len * 0.5:
                n50 = length
                break

        return {
            'total_length': total_len,
            'contig_count': contig_count,
            'avg_length': total_len / contig_count if contig_count > 0 else 0,
            'max_length': max(lengths) if lengths else 0,
            'n50': n50
        }
    return None

def generate_upstream_summary(output_dir, sample_list, output_file):
    """生成上游预处理汇总报告"""
    samples = []
    with open(sample_list, 'r') as f:
        for line in f:
            parts = line.strip().split()
            if len(parts) >= 2:
                run_id = parts[0]
                sample_id = parts[1]
                samples.append({'run': run_id, 'sample': sample_id})

    results = []

    for sample_info in samples:
        run_id = sample_info['run']
        sample_id = sample_info['sample']

        # 解析 fastp 结果
        fastp_json = os.path.join(output_dir, 'filter', run_id, '01_fastp.json')
        fastp_data = parse_fastp_json(fastp_json)

        # 解析 prinseq 结果
        prinseq_stat = os.path.join(output_dir, 'filter', run_id, '02_prinseq_r1.fq.stat.txt')
        prinseq_data = parse_seqkit_stat(prinseq_stat)

        # 组装结果
        assembly_file = os.path.join(output_dir, 'assembly', sample_id, f'{sample_id}.contigs.1kb.renamed.fa')
        assembly_data = get_assembly_stats(assembly_file)

        result = {
            'sample': sample_id,
            'run': run_id,
            'raw_reads': fastp_data.get('raw_reads', 0) if fastp_data else 0,
            'clean_reads': fastp_data.get('clean_reads', 0) if fastp_data else 0,
            'q30_rate': f"{fastp_data.get('q30_rate', 0)*100:.2f}%" if fastp_data else 'N/A',
            'gc_content': f"{fastp_data.get('gc_content', 0)*100:.2f}%" if fastp_data else 'N/A',
            'duplicate_rate': f"{fastp_data.get('duplicate_rate', 0)*100:.2f}%" if fastp_data else 'N/A',
            'contig_count': assembly_data.get('contig_count', 0) if assembly_data else 0,
            'total_length': assembly_data.get('total_length', 0) if assembly_data else 0,
            'n50': assembly_data.get('n50', 0) if assembly_data else 0,
            'avg_contig_length': f"{assembly_data.get('avg_length', 0):.0f}" if assembly_data else 'N/A'
        }
        results.append(result)

    # 创建汇总 DataFrame
    df = pd.DataFrame(results)

    # 保存结果
    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    df.to_csv(output_file, sep='\t', index=False)

    # 保存 JSON 格式
    json_output = output_file.replace('.tsv', '.json')
    with open(json_output, 'w') as f:
        json.dump({
            'samples': results,
            'total_samples': len(results),
            'total_raw_reads': sum(r['raw_reads'] for r in results),
            'total_clean_reads': sum(r['clean_reads'] for r in results),
            'total_contigs': sum(r['contig_count'] for r in results)
        }, f, indent=2)

    print(f"Summary saved to {output_file}")
    print(f"JSON summary saved to {json_output}")

    return df

if __name__ == '__main__':
    if len(sys.argv) < 4:
        print("Usage: summarize_upstream.py <output_dir> <sample_list> <output_file>")
        sys.exit(1)

    output_dir = sys.argv[1]
    sample_list = sys.argv[2]
    output_file = sys.argv[3]

    generate_upstream_summary(output_dir, sample_list, output_file)
