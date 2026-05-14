#!/usr/bin/env bash
set -euo pipefail
if [ ! -f "报告示例_疾控中心关注版.md" ]; then
  echo "report sample markdown missing" >&2
  exit 1
fi
echo "file_integrity: pass"
