#!/usr/bin/env python3
"""Wrapper for iterativehmmsearch that handles crashes and empty results"""
import sys
import os
import subprocess
import glob
import traceback

def main():
    if len(sys.argv) < 6:
        print("Usage: run_iterhmm_safe.py <output_dir> <virus_type> <iterhmm_script> <parse_script> <query> <hmm_db> [iterhmm_args...]", file=sys.stderr)
        sys.exit(1)

    output_dir = sys.argv[1]
    virus_type = sys.argv[2]  # RNA or DNA
    iterhmm_script = sys.argv[3]
    parse_script = sys.argv[4]
    query = sys.argv[5]
    hmm_db = sys.argv[6]
    iterhmm_args = sys.argv[7:]

    os.makedirs(output_dir, exist_ok=True)

    try:
        # Run iterativehmmsearch
        cmd = ['python', '-u', iterhmm_script, '-q', query, '-d', hmm_db, '-o', output_dir] + iterhmm_args
        result = subprocess.run(cmd, capture_output=True, text=True)

        if result.returncode != 0:
            # Check if this is due to empty results (0 hits)
            # If so, create empty output files
            if "No columns to parse" in result.stderr or "EmptyDataError" in result.stderr:
                print(f"[INFO] Empty results detected for {virus_type} HMM search, creating empty outputs")
                create_empty_outputs(output_dir, virus_type)
                sys.exit(0)
            else:
                print(f"[ERROR] iterativehmmsearch.py failed with code {result.returncode}", file=sys.stderr)
                print(result.stderr, file=sys.stderr)
                sys.exit(result.returncode)
    except Exception as e:
        # Check if we already have partial results that we can work with
        domtblout_files = glob.glob(os.path.join(output_dir, 'Iteration_*', 'hmmsearch.domtblout'))
        total_lines = 0
        for f in domtblout_files:
            try:
                with open(f) as fh:
                    for line in fh:
                        if not line.startswith('#'):
                            total_lines += 1
            except:
                pass

        if total_lines == 0:
            print(f"[INFO] Exception and no hits found: {e}", file=sys.stderr)
            create_empty_outputs(output_dir, virus_type)
            sys.exit(0)
        else:
            print(f"[WARN] Exception but hits found, continuing: {e}", file=sys.stderr)

    # Check if there are any hits
    domtblout_files = glob.glob(os.path.join(output_dir, 'Iteration_*', 'hmmsearch.domtblout'))
    total_lines = 0
    for f in domtblout_files:
        try:
            with open(f) as fh:
                for line in fh:
                    if not line.startswith('#'):
                        total_lines += 1
        except:
            pass

    if total_lines == 0:
        print(f"[INFO] No hits found in {virus_type} HMM search, creating empty outputs")
        create_empty_outputs(output_dir, virus_type)
        sys.exit(0)

    # Run parse script
    os.chdir(output_dir)
    symlink_name = 'output_rna' if virus_type == 'RNA' else 'output_dna'
    if not os.path.exists(symlink_name):
        os.symlink('.', symlink_name)

    parse_cmd = ['python', '-u', parse_script, virus_type]
    result = subprocess.run(parse_cmd)

    sys.exit(result.returncode)


def create_empty_outputs(output_dir, virus_type):
    """Create empty placeholder output files"""
    coverage_file = os.path.join(output_dir, 'coverage.csv')
    marker_file = os.path.join(output_dir, 'putative_markerproteins.seqid.list')
    contig_file = os.path.join(output_dir, 'putative_viralcontigs.seqid.list')

    with open(coverage_file, 'w') as f:
        f.write('qorfid,besthit_hmm,Profile_start,Profile_end,Profile_cov,qseqid,valid_Profile_cov,viral_type\n')

    # Create empty files
    with open(marker_file, 'w') as f:
        pass

    with open(contig_file, 'w') as f:
        pass

    print(f"[INFO] Created empty output files in {output_dir}")


if __name__ == '__main__':
    main()
