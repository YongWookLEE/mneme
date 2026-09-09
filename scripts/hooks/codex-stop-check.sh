#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
if output=$(cd "$PROJECT_ROOT" && "$SCRIPT_DIR/stop-check.sh" 2>&1); then
  printf '{}\n'
  exit 0
fi

printf 'BLOCKED: Codex stop checks failed.\n' >&2
if [ -n "$output" ]; then
  printf '%s\n' "$output" >&2
fi
exit 2
