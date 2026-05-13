#!/usr/bin/env bash
set -euo pipefail

# One-command helper for team collaboration:
# - sync latest changes
# - block large files
# - commit and push current updates

REMOTE_NAME="${REMOTE_NAME:-origin}"
REMOTE_URL="${REMOTE_URL:-https://github.com/eggleader/XvirMind.git}"
BRANCH="${BRANCH:-main}"
MAX_FILE_SIZE_MB="${MAX_FILE_SIZE_MB:-50}"
COMMIT_MSG="${1:-}"

print_usage() {
  echo "Usage:"
  echo "  bash scripts/team_sync.sh \"your commit message\""
  echo
  echo "Optional environment variables:"
  echo "  REMOTE_URL=https://github.com/eggleader/XvirMind.git"
  echo "  BRANCH=main"
  echo "  MAX_FILE_SIZE_MB=50"
}

ensure_git_repo() {
  if ! git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
    echo "[INFO] Git repo not found, initializing..."
    git init
  fi
}

ensure_remote() {
  if git remote get-url "${REMOTE_NAME}" >/dev/null 2>&1; then
    local current
    current="$(git remote get-url "${REMOTE_NAME}")"
    if [[ "${current}" != "${REMOTE_URL}" ]]; then
      echo "[INFO] Updating ${REMOTE_NAME} URL"
      git remote set-url "${REMOTE_NAME}" "${REMOTE_URL}"
    fi
  else
    echo "[INFO] Adding remote ${REMOTE_NAME}"
    git remote add "${REMOTE_NAME}" "${REMOTE_URL}"
  fi
}

sync_latest() {
  if git ls-remote --exit-code "${REMOTE_NAME}" "${BRANCH}" >/dev/null 2>&1; then
    echo "[INFO] Syncing from ${REMOTE_NAME}/${BRANCH}"
    git fetch "${REMOTE_NAME}" "${BRANCH}"
    if git show-ref --verify --quiet "refs/heads/${BRANCH}"; then
      git checkout "${BRANCH}" >/dev/null 2>&1 || true
      git pull --rebase "${REMOTE_NAME}" "${BRANCH}"
    else
      git checkout -b "${BRANCH}" "${REMOTE_NAME}/${BRANCH}"
    fi
  else
    echo "[INFO] Remote branch ${BRANCH} does not exist yet, skip pull."
  fi
}

check_large_files() {
  echo "[INFO] Checking large files (>${MAX_FILE_SIZE_MB}MB)..."
  local max_bytes
  max_bytes=$((MAX_FILE_SIZE_MB * 1024 * 1024))

  python3 - <<PY
import os
import subprocess
import sys

max_bytes = int("${max_bytes}")
res = subprocess.run(
    ["git", "ls-files", "-co", "--exclude-standard"],
    capture_output=True,
    text=True,
    check=True,
)
bad = []
for rel in res.stdout.splitlines():
    if not rel:
        continue
    if not os.path.isfile(rel):
        continue
    size = os.path.getsize(rel)
    if size > max_bytes:
        bad.append((rel, size))

if bad:
    print("[ERROR] Found files larger than threshold:")
    for rel, size in sorted(bad, key=lambda x: x[1], reverse=True):
        print(f"  - {rel}: {size / (1024*1024):.2f} MB")
    sys.exit(1)
print("[INFO] Large file check passed.")
PY
}

commit_and_push() {
  git add -A
  if git diff --cached --quiet; then
    echo "[INFO] No changes to commit."
  else
    if [[ -z "${COMMIT_MSG}" ]]; then
      echo "[ERROR] Missing commit message."
      print_usage
      exit 1
    fi
    git commit -m "${COMMIT_MSG}"
  fi
  echo "[INFO] Pushing to ${REMOTE_NAME}/${BRANCH}"
  git push -u "${REMOTE_NAME}" "${BRANCH}"
}

main() {
  ensure_git_repo
  ensure_remote
  sync_latest
  check_large_files
  commit_and_push
  echo "[INFO] Team sync completed."
}

main
