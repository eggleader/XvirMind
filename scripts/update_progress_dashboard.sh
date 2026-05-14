#!/usr/bin/env bash
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "$0")/.." && pwd)"

python3 "$PROJECT_ROOT/scripts/generate_progress_dashboard.py"
echo "[DONE] Open: $PROJECT_ROOT/项目进展总览.html"
