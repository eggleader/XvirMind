#!/usr/bin/env bash
set -euo pipefail

if [ ! -f pipelines/registry.yaml ]; then
  echo "missing pipelines/registry.yaml" >&2
  exit 1
fi

if ! grep -q '^workflows:' pipelines/registry.yaml; then
  echo "invalid registry format: workflows key missing" >&2
  exit 1
fi

echo "workflow_contract: pass"
