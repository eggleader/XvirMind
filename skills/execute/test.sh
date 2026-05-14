#!/usr/bin/env bash
set -euo pipefail
if [ -d tests ]; then
  echo "[test] tests directory exists"
else
  echo "[test] tests directory missing" >&2
  exit 1
fi
