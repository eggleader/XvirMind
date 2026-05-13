#!/usr/bin/env python3
"""Wrapper for iterativehmmsearch that handles empty results"""
import sys
import os
import subprocess
import glob

def main():
    if len(sys.argv) < 3:
        print("Usage: run_iterhmm.py <output_dir> <virus_type> <iterhmm_script> <parse_script> <iterhmm_args...>", file=sys.stderr)
        sys.exit(1)

    output_dir = sys.argv[1]
    virus_type = sys.argv[2]  # RNA or DNA
    iterhmm_script = sys.argv[3]
    parse_script = sys.argv[4]
    iterhmm_args = sys.argv[5:]

    # Run iterativehmmsearch
    cmd = ['python', '-u', iterhmm_script] + list(iterhmm_args)
    result = subprocess.run(cmd, capture_output=False)

    # Check if there are any hits
    domtblout_files = glob.glob(os.path.join(output_dir, 'Iteration_*', 'hmmsearch.domtblout'))
    total_lines = 0
    for f in domtblout_files:
        with open(f) as fh:
            for line in fh:
                if not line.startswith('#'):
                    total_lines += 1

    if total_lines == 0:
        print(f"[INFO] No hits found in {virus_type} HMM search, creating empty outputs")
        # Create empty output files
        coverage_file = os.path.join(output_dir, 'coverage.csv')
        marker_file = os.path.join(output_dir, 'putative_markerproteins.seqid.list')
        contig_file = os.path.join(output_dir, 'putative_viralcontigs.seqid.list')

        with open(coverage_file, 'w') as f:
            f.write('qorfid,besthit_hmm,Profile_start,Profile_end,Profile_cov,qseqid,valid_Profile_cov,viral_type\n')

        with open(marker_file, 'w') as f:
            pass  # empty file

        with open(contig_file, 'w') as f:
            pass  # empty file

        sys.exit(0)

    # Run parse script
    os.chdir(output_dir)
    symlink_name = 'output_rna' if virus_type == 'RNA' else 'output_dna'
    if not os.path.exists(symlink_name):
        os.symlink('.', symlink_name)

    parse_cmd = ['python', '-u', parse_script, virus_type]
    result = subprocess.run(parse_cmd)

    # Move output files if needed
    for fname in ['coverage.csv', 'putative_markerproteins.seqid.list', 'putative_viralcontigs.seqid.list']:
        src = os.path.join(output_dir, fname)
        if os.path.exists(src):
            # File already in correct location
            pass

    sys.exit(result.returncode)

if __name__ == '__main__':
    main()
