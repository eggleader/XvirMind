#!/usr/bin/env python3
"""Wrapper for aggregate_evidence that handles the simplified input format"""
import sys
import os
import json
import argparse
import pandas as pd

def main():
    parser = argparse.ArgumentParser(description='Aggregate Evidence Wrapper')
    parser.add_argument('--sample', required=True)
    parser.add_argument('--qc', required=True)
    parser.add_argument('--seqkit-stats', required=False)  # Not used in simple version
    parser.add_argument('--kraken', required=False)  # Not used in simple version
    parser.add_argument('--assembly-stats', required=False)  # Not used in simple version
    parser.add_argument('--rna-hmm', required=True)
    parser.add_argument('--dna-hmm', required=True)
    parser.add_argument('--blastx-nr', required=True)
    parser.add_argument('--genus', required=True)
    parser.add_argument('--family', required=False)  # Not always used
    parser.add_argument('--filtered', required=True)
    parser.add_argument('--output', required=True)

    args = parser.parse_args()

    evidence = {
        'sample': args.sample,
        'rna_hmm_hits': [],
        'dna_hmm_hits': [],
        'blastx_hits': [],
        'classification': {},
        'filtered_results': {}
    }

    # Read RNA HMM hits
    if os.path.exists(args.rna_hmm):
        with open(args.rna_hmm) as f:
            for line in f:
                if line.strip():
                    evidence['rna_hmm_hits'].append(line.strip())

    # Read DNA HMM hits
    if os.path.exists(args.dna_hmm):
        with open(args.dna_hmm) as f:
            for line in f:
                if line.strip():
                    evidence['dna_hmm_hits'].append(line.strip())

    # Read BLASTx results (if exists and has content)
    if os.path.exists(args.blastx_nr):
        try:
            blastx_df = pd.read_csv(args.blastx_nr, sep='\t')
            if not blastx_df.empty:
                evidence['blastx_hits'] = blastx_df.to_dict('records')
        except:
            pass

    # Read genus classification
    if os.path.exists(args.genus):
        try:
            genus_df = pd.read_csv(args.genus, sep='\t')
            if not genus_df.empty:
                evidence['classification']['genus'] = genus_df.to_dict('records')
        except:
            pass

    # Read filtered results
    if os.path.exists(args.filtered):
        try:
            filtered_df = pd.read_csv(args.filtered, sep='\t')
            if not filtered_df.empty:
                evidence['filtered_results'] = filtered_df.to_dict('records')
        except:
            pass

    # Write output
    with open(args.output, 'w') as f:
        json.dump(evidence, f, indent=2)

    print(f"[INFO] Evidence aggregation complete: {len(evidence['rna_hmm_hits'])} RNA hits, {len(evidence['dna_hmm_hits'])} DNA hits")

if __name__ == '__main__':
    main()
