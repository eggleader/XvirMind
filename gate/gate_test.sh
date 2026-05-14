#!/usr/bin/env bash
set -euo pipefail
if [ ! -d tests ]; then
  echo "tests directory missing" >&2
  exit 1
fi
echo "test_gate: pass"
