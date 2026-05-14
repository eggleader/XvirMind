#!/usr/bin/env bash
set -euo pipefail

DIR="$(cd "$(dirname "$0")" && pwd)"
EXIT=0

run_gate() {
  local gate="$1"
  echo "[gate] $gate"
  if ! bash "$DIR/$gate"; then
    EXIT=1
  fi
}

run_gate gate_code_style.sh
run_gate gate_tool_contract.sh
run_gate gate_test.sh
run_gate gate_bio_rules.sh
run_gate gate_pipeline.sh
run_gate gate_workflow_contract.sh
run_gate gate_file_integrity.sh

exit "$EXIT"
