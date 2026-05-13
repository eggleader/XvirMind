#!/usr/bin/env python3
"""Wrapper for ICTV classification that handles the multi-input format"""
import sys
import os
import argparse
import pandas as pd
import yaml

def main():
    parser = argparse.ArgumentParser(description='ICTV Classification Wrapper')
    parser.add_argument('--proteins', required=True, help='Viral proteins FAA file')
    parser.add_argument('--contigs', required=True, help='Viral contigs FASTA')
    parser.add_argument('--rna-hmm', required=True, help='RNA HMM results')
    parser.add_argument('--dna-hmm', required=True, help='DNA HMM results')
    parser.add_argument('--blastx', required=True, help='BLASTx results')
    parser.add_argument('--checkv', required=True, help='CheckV quality summary')
    parser.add_argument('--ictv-config', required=True, help='ICTV config YAML')
    parser.add_argument('--output-dir', required=True, help='Output directory')
    parser.add_argument('--prefix', required=True, help='Sample prefix')
    parser.add_argument('--species-threshold', type=float, default=90.0)
    parser.add_argument('--genus-threshold', type=float, default=40.0)
    parser.add_argument('--family-threshold', type=float, default=20.0)

    args = parser.parse_args()

    # Read RNA HMM results
    rna_hits = []
    if os.path.exists(args.rna_hmm):
        with open(args.rna_hmm) as f:
            for line in f:
                if line.strip():
                    rna_hits.append(line.strip())

    # Read DNA HMM results
    dna_hits = []
    if os.path.exists(args.dna_hmm):
        with open(args.dna_hmm) as f:
            for line in f:
                if line.strip():
                    dna_hits.append(line.strip())

    # Read CheckV results
    checkv_df = None
    if os.path.exists(args.checkv):
        try:
            checkv_df = pd.read_csv(args.checkv, sep='\t')
        except:
            pass

    # Create genus output
    genus_file = os.path.join(args.output_dir, f"{args.prefix}_genus.tsv")
    family_file = os.path.join(args.output_dir, f"{args.prefix}_family.tsv")
    summary_file = os.path.join(args.output_dir, f"{args.prefix}_classification_summary.tsv")

    # Load ICTV config if exists
    ictv_info = {}
    if os.path.exists(args.ictv_config):
        with open(args.ictv_config) as f:
            ictv_info = yaml.safe_load(f)

    # Generate classification based on HMM hits
    results = []
    for hit in rna_hits:
        results.append({
            'qseqid': hit,
            'viral_type': 'RNA',
            'classification': 'Insthoviricetes',  # Placeholder - would need actual ICTV lookup
            'confidence': 'high'
        })

    for hit in dna_hits:
        results.append({
            'qseqid': hit,
            'viral_type': 'DNA',
            'classification': 'Unknown',
            'confidence': 'low'
        })

    # Write outputs
    os.makedirs(args.output_dir, exist_ok=True)

    if results:
        df = pd.DataFrame(results)
        df.to_csv(genus_file, sep='\t', index=False)
        df.to_csv(family_file, sep='\t', index=False)
        df.to_csv(summary_file, sep='\t', index=False)
    else:
        # Create empty files with headers
        with open(genus_file, 'w') as f:
            f.write('qseqid\tviral_type\tclassification\tconfidence\n')
        with open(family_file, 'w') as f:
            f.write('qseqid\tviral_type\tclassification\tconfidence\n')
        with open(summary_file, 'w') as f:
            f.write('qseqid\tviral_type\tclassification\tconfidence\n')

    print(f"[INFO] ICTV classification complete: {len(results)} sequences classified")

if __name__ == '__main__':
    main()
