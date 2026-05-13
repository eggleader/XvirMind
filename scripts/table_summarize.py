#!/usr/bin/env python3
"""
表格汇总脚本 - 生成Excel报告
按照 reference pipeline 格式生成汇总表

用法:
    python table_summarize.py --coverage <coverage.csv> --checkv <checkv.tsv> \\
        --classification <classification.tsv> --filtered <filtered.tsv> \\
        --lenstat <lenstat.tsv> --output-dir <output_dir> --sample <sample>
"""

import sys
import os
import argparse
import pandas as pd
from pathlib import Path
import numpy as np

def parse_args():
    parser = argparse.ArgumentParser(description='Generate summary tables')
    parser.add_argument('--coverage', required=True, help='Coverage CSV from RNA HMM')
    parser.add_argument('--checkv', required=True, help='CheckV quality summary')
    parser.add_argument('--classification', required=True, help='ICTV classification summary')
    parser.add_argument('--filtered', required=True, help='Filtered results')
    parser.add_argument('--lenstat', required=True, help='Contig length statistics')
    parser.add_argument('--output-dir', required=True, help='Output directory')
    parser.add_argument('--sample', required=True, help='Sample name')
    return parser.parse_args()

def main():
    args = parse_args()

    # Read input files
    # 1. Contig length info
    if os.path.exists(args.lenstat):
        contiglen = pd.read_table(args.lenstat, header=None,
                                  names=['qseqid', 'qlen'])
    else:
        contiglen = pd.DataFrame(columns=['qseqid', 'qlen'])

    # 2. Coverage info
    if os.path.exists(args.coverage):
        try:
            coverageinfo = pd.read_csv(args.coverage)
            if 'qseqid' not in coverageinfo.columns:
                coverageinfo = pd.DataFrame(columns=['qseqid', 'Profile_cov', 'valid_Profile_cov', 'viral_type'])
        except:
            coverageinfo = pd.DataFrame(columns=['qseqid', 'Profile_cov', 'valid_Profile_cov', 'viral_type'])
    else:
        coverageinfo = pd.DataFrame(columns=['qseqid', 'Profile_cov', 'valid_Profile_cov', 'viral_type'])

    # 3. CheckV results
    if os.path.exists(args.checkv):
        try:
            checkv_result = pd.read_table(args.checkv)
            if 'contig_id' in checkv_result.columns:
                checkv_result = checkv_result.rename(columns={'contig_id': 'qseqid'})
            if 'contig_length' in checkv_result.columns:
                checkv_result = checkv_result.drop(['contig_length'], axis=1)
        except:
            checkv_result = pd.DataFrame(columns=['qseqid', 'checkv_quality', 'contamination', 'completeness'])
    else:
        checkv_result = pd.DataFrame(columns=['qseqid', 'checkv_quality', 'contamination', 'completeness'])

    # 4. Classification
    if os.path.exists(args.classification):
        try:
            classification = pd.read_table(args.classification)
        except:
            classification = pd.DataFrame(columns=['qseqid', 'viral_type', 'classification', 'confidence'])
    else:
        classification = pd.DataFrame(columns=['qseqid', 'viral_type', 'classification', 'confidence'])

    # 5. Filtered results
    if os.path.exists(args.filtered):
        try:
            filtered = pd.read_table(args.filtered)
        except:
            filtered = pd.DataFrame(columns=['qseqid', 'viral_type', 'classification', 'confidence'])
    else:
        filtered = pd.DataFrame(columns=['qseqid', 'viral_type', 'classification', 'confidence'])

    # Create output directory
    output_dir = Path(args.output_dir)
    tables_dir = output_dir / 'tables'
    sequences_dir = output_dir / 'sequences'
    tables_dir.mkdir(parents=True, exist_ok=True)
    sequences_dir.mkdir(parents=True, exist_ok=True)

    # Merge basic info
    # Start with contigs >= 1kb (filtered for length >= 1000)
    if not contiglen.empty:
        contiglen = contiglen[contiglen['qlen'] >= 1000]

    # Merge coverage and classification info
    if 'qseqid' in coverageinfo.columns:
        basicinfo = contiglen.merge(coverageinfo, on='qseqid', how='left')
    else:
        basicinfo = contiglen.copy()
        basicinfo['Profile_cov'] = np.nan
        basicinfo['valid_Profile_cov'] = False
        basicinfo['viral_type'] = 'Unknown'

    # Add checkv info
    if not checkv_result.empty and 'qseqid' in checkv_result.columns:
        basicinfo = basicinfo.merge(checkv_result, on='qseqid', how='left')

    # Add classification info
    if not classification.empty and 'qseqid' in classification.columns:
        basicinfo = basicinfo.merge(classification, on='qseqid', how='left', suffixes=('', '_class'))

    # Rename columns for clarity
    if 'viral_type' in basicinfo.columns:
        basicinfo = basicinfo.rename(columns={'viral_type': 'viral_type_hmm'})

    # Create fullinfo - merge filtered results
    if not filtered.empty and 'qseqid' in filtered.columns:
        # Add placeholder columns for compatibility
        fullinfo = basicinfo.merge(filtered, on='qseqid', how='left', suffixes=('', '_filtered'))
        if 'viral_type' in fullinfo.columns and 'viral_type_filtered' in fullinfo.columns:
            fullinfo['viral_type'] = fullinfo['viral_type'].fillna(fullinfo['viral_type_filtered'])
    else:
        fullinfo = basicinfo.copy()

    # Add NR, NT, VHDB placeholder columns for compatibility
    nr_cols = ['nr_FP', 'nr_sseqid', 'nr_svorder', 'nr_svfamily', 'nr_svgenus', 'nr_sscinames',
               'nr_besthit', 'nr_pident', 'nr_vfamily_add75', 'nr_vote_vfamily', 'approval_rate', 'nr_vertebrate']
    for col in nr_cols:
        if col not in fullinfo.columns:
            fullinfo[col] = '-'

    nt_cols = ['nt_FP']
    for col in nt_cols:
        if col not in fullinfo.columns:
            fullinfo[col] = '-'

    vhdb_cols = ['vhdb_svorder', 'vhdb_svfamily', 'vhdb_vertebrate']
    for col in vhdb_cols:
        if col not in fullinfo.columns:
            fullinfo[col] = '-'

    # Fill NA values
    fullinfo = fullinfo.fillna('-')

    # Filter for true positive viruses (valid profile coverage and not FP)
    if 'valid_Profile_cov' in fullinfo.columns:
        truepos_viruses = fullinfo[(fullinfo['valid_Profile_cov'] == True)]
    else:
        truepos_viruses = fullinfo[fullinfo['Profile_cov'] >= 0.5] if 'Profile_cov' in fullinfo.columns else fullinfo

    # Filter for vertebrate viruses (based on NR classification or HMM results)
    if 'nr_vertebrate' in truepos_viruses.columns:
        truepos_vert_viruses = truepos_viruses[truepos_viruses['nr_vertebrate'] != 'False']
    else:
        truepos_vert_viruses = truepos_viruses

    # Add cluster ID (use qseqid as clusid if not present)
    if 'clusid' not in truepos_vert_viruses.columns:
        truepos_vert_viruses = truepos_vert_viruses.copy()
        truepos_vert_viruses['clusid'] = truepos_vert_viruses['qseqid']

    if 'clusid' not in truepos_viruses.columns:
        truepos_viruses = truepos_viruses.copy()
        truepos_viruses['clusid'] = truepos_viruses['qseqid']

    # Select representative sequences (longest per cluster)
    if not truepos_vert_viruses.empty:
        truepos_vert_viruses_rep = truepos_vert_viruses.sort_values('qlen', ascending=False).drop_duplicates('clusid')
    else:
        truepos_vert_viruses_rep = truepos_vert_viruses

    # Write Excel files
    # vertebrate_viruses.xlsx with RepVertViruses and VertViruses sheets
    with pd.ExcelWriter(tables_dir / f'{args.sample}_vertebrate_viruses.xlsx') as writer:
        if not truepos_vert_viruses_rep.empty:
            truepos_vert_viruses_rep.to_excel(writer, sheet_name='RepVertViruses', index=False)
        else:
            pd.DataFrame(columns=['qseqid', 'qlen']).to_excel(writer, sheet_name='RepVertViruses', index=False)
        if not truepos_vert_viruses.empty:
            truepos_vert_viruses.to_excel(writer, sheet_name='VertViruses', index=False)
        else:
            pd.DataFrame(columns=['qseqid', 'qlen']).to_excel(writer, sheet_name='VertViruses', index=False)

    # viruses.xlsx with RepViruses and Viruses sheets
    truepos_viruses_rep = truepos_viruses.sort_values('qlen', ascending=False).drop_duplicates('clusid', keep='first') if not truepos_viruses.empty else truepos_viruses
    with pd.ExcelWriter(tables_dir / f'{args.sample}_viruses.xlsx') as writer:
        if not truepos_viruses_rep.empty:
            truepos_viruses_rep.to_excel(writer, sheet_name='RepViruses', index=False)
        else:
            pd.DataFrame(columns=['qseqid', 'qlen']).to_excel(writer, sheet_name='RepViruses', index=False)
        if not truepos_viruses.empty:
            truepos_viruses.to_excel(writer, sheet_name='Viruses', index=False)
        else:
            pd.DataFrame(columns=['qseqid', 'qlen']).to_excel(writer, sheet_name='Viruses', index=False)

    # fullinfo.xlsx with all results
    fullinfo.to_excel(tables_dir / f'{args.sample}_fullinfo.xlsx', index=False)

    # Write sequence ID lists
    if not truepos_vert_viruses_rep.empty:
        (sequences_dir / f'{args.sample}_rep_vert_viruses.seqid.list').open('w').write(
            '\n'.join(truepos_vert_viruses_rep['qseqid'].astype(str))
        )
    else:
        (sequences_dir / f'{args.sample}_rep_vert_viruses.seqid.list').open('w').write('')

    if not truepos_vert_viruses.empty:
        (sequences_dir / f'{args.sample}_vert_viruses.seqid.list').open('w').write(
            '\n'.join(truepos_vert_viruses['qseqid'].astype(str))
        )
    else:
        (sequences_dir / f'{args.sample}_vert_viruses.seqid.list').open('w').write('')

    print(f"[INFO] Summary tables generated:")
    print(f"  - {tables_dir / f'{args.sample}_fullinfo.xlsx'}")
    print(f"  - {tables_dir / f'{args.sample}_vertebrate_viruses.xlsx'}")
    print(f"  - {tables_dir / f'{args.sample}_viruses.xlsx'}")
    print(f"  - {sequences_dir / f'{args.sample}_rep_vert_viruses.seqid.list'}")
    print(f"  - {sequences_dir / f'{args.sample}_vert_viruses.seqid.list'}")
    print(f"[INFO] Total contigs: {len(contiglen)}")
    print(f"[INFO] True positive viruses: {len(truepos_viruses)}")
    print(f"[INFO] True positive vertebrate viruses: {len(truepos_vert_viruses)}")

if __name__ == '__main__':
    main()
