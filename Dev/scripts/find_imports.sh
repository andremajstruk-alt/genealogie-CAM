#!/usr/bin/env bash
# Usage: ./find_imports.sh [répertoire]   (par défaut: .)
ROOT="${1:-.}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
find "$ROOT" -name "*.py" -not -path "*/venv/*" -print0 \
  | xargs -0 awk -f "$SCRIPT_DIR/find_imports.awk" \
  | sort