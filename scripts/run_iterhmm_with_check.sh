#!/bin/bash
# Wrapper script for iterativehmmsearch that handles empty results

OUTPUT_DIR="$1"
shift
ITERHMM_SCRIPT="$1"
shift

# Run the iterativehmmsearch script
python -u "$ITERHMM_SCRIPT" "$@" > /dev/null 2>&1

# Check if the domtblout files have any non-comment lines
DOMTBLOUT_FILES=$(find "$OUTPUT_DIR" -name "hmmsearch.domtblout" 2>/dev/null)
TOTAL_LINES=0
for file in $DOMTBLOUT_FILES; do
    NON_COMMENT=$(grep -v '^#' "$file" 2>/dev/null | wc -l)
    TOTAL_LINES=$((TOTAL_LINES + NON_COMMENT))
done

# If no hits found, create empty output files
if [ "$TOTAL_LINES" -eq 0 ]; then
    echo "qorfid,besthit_hmm,Profile_start,Profile_end,Profile_cov,qseqid,valid_Profile_cov,viral_type" > "$OUTPUT_DIR/coverage.csv"
    touch "$OUTPUT_DIR/putative_markerproteins.seqid.list"
    touch "$OUTPUT_DIR/putative_viralcontigs.seqid.list"
    exit 0
fi

# Otherwise run the parse script
VIRUS_TYPE="$1"  # RNA or DNA
PARSE_SCRIPT="$2"

cd "$OUTPUT_DIR"
if [ ! -e "output_rna" ] && [ ! -e "output_dna" ]; then
    if [ "$VIRUS_TYPE" = "RNA" ]; then
        ln -s . output_rna
    else
        ln -s . output_dna
    fi
fi

python -u "$PARSE_SCRIPT" "$VIRUS_TYPE"

# Move output files
[ -f "coverage.csv" ] && mv coverage.csv "$OUTPUT_DIR/"
[ -f "putative_markerproteins.seqid.list" ] && mv putative_markerproteins.seqid.list "$OUTPUT_DIR/"
[ -f "putative_viralcontigs.seqid.list" ] && mv putative_viralcontigs.seqid.list "$OUTPUT_DIR/"

exit 0