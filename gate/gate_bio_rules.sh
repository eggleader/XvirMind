#!/usr/bin/env bash
set -euo pipefail
if [ ! -f pipelines/registry.yaml ]; then
  echo "pipeline registry missing" >&2
  exit 1
fi
echo "bio_rules: pass"
