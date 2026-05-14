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
  echo
  echo "Required once:"
  echo "  git config --global user.name \"eggleader\""
  echo "  git config --global user.email \"guojd@mail.bnu.edu.cn\""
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
      # Keep this function for clean-tree sync scenarios.
      git pull --rebase --autostash "${REMOTE_NAME}" "${BRANCH}"
    else
      git checkout -b "${BRANCH}" "${REMOTE_NAME}/${BRANCH}"
    fi
  else
    echo "[INFO] Remote branch ${BRANCH} does not exist yet, skip pull."
  fi
}

has_local_commits() {
  git rev-parse --verify HEAD >/dev/null 2>&1
}

ensure_identity() {
  if ! git var GIT_AUTHOR_IDENT >/dev/null 2>&1; then
    echo "[ERROR] Git author identity is not configured."
    echo "Run:"
    echo "  git config --global user.name \"Your Name\""
    echo "  git config --global user.email \"you@example.com\""
    exit 1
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
    git -c alias.commit= commit -m "${COMMIT_MSG}"
  fi

  # Try to fast-forward/rebase before push.
  if git ls-remote --exit-code "${REMOTE_NAME}" "${BRANCH}" >/dev/null 2>&1; then
    echo "[INFO] Rebasing on latest ${REMOTE_NAME}/${BRANCH} before push"
    if ! git pull --rebase "${REMOTE_NAME}" "${BRANCH}"; then
      echo "[WARN] Rebase failed, trying merge with unrelated histories."
      git rebase --abort >/dev/null 2>&1 || true
      if ! git pull --no-rebase --allow-unrelated-histories "${REMOTE_NAME}" "${BRANCH}"; then
        echo "[ERROR] Auto-merge failed. Resolve conflicts, then re-run script."
        exit 1
      fi
    fi
  fi

  echo "[INFO] Pushing to ${REMOTE_NAME}/${BRANCH}"
  git push -u "${REMOTE_NAME}" "${BRANCH}"
}

main() {
  if [[ -z "${COMMIT_MSG}" ]]; then
    echo "[ERROR] Missing commit message."
    print_usage
    exit 1
  fi

  ensure_git_repo
  ensure_remote
  ensure_identity
  # Important:
  # Do not pull before local commit, otherwise dirty working tree blocks rebase.
  # Rebase/pull is handled in commit_and_push() after local changes are committed.
  check_large_files
  commit_and_push

  # First-time initialization case:
  # local repo has just been created and remote branch exists with unrelated history.
  if ! has_local_commits; then
    echo "[WARN] Unexpected state: no local commits after commit step."
    exit 1
  fi

  echo "[INFO] Team sync completed."
}

main
