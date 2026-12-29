#!/usr/bin/env bash
# Set up the Python environment for building the models in this repo.
#
#   scripts/setup.sh           create .venv (if needed) and install requirements.txt
#   scripts/setup.sh --check   only report whether the environment is ready
#
# Safe to run again: it reuses .venv and only installs what is missing.
# Needs Python 3.11 or newer. The solidcraft wheel bundles its CLI for
# Linux x86_64 and aarch64 (use the devcontainer on macOS or Windows).
set -euo pipefail

repo="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
venv="$repo/.venv"
py="$venv/bin/python"

check() {
  [ -x "$py" ] || { echo "not ready: $venv does not exist (run scripts/setup.sh)"; return 1; }
  "$py" - <<'PY' || return 1
import importlib, sys
missing = []
for mod in ("solidcraft", "shapely", "numpy", "matplotlib", "cv2"):
    try:
        importlib.import_module(mod)
    except ImportError:
        missing.append(mod)
if missing:
    print("not ready: missing " + ", ".join(missing) + " (run scripts/setup.sh)")
    sys.exit(1)
PY
  "$venv/bin/solidcraft" --version >/dev/null 2>&1 || { echo "not ready: solidcraft CLI does not run"; return 1; }
  echo "ready: $("$venv/bin/solidcraft" --version 2>&1 | head -1), python $("$py" -c 'import sys;print(sys.version.split()[0])')"
}

if [ "${1:-}" = "--check" ]; then
  check
  exit $?
fi

if [ ! -x "$py" ]; then
  base="${PYTHON:-python3}"
  "$base" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)' \
    || { echo "error: $base is older than Python 3.11" >&2; exit 1; }
  echo "creating $venv"
  "$base" -m venv "$venv"
fi

"$py" -m pip install --quiet --disable-pip-version-check -r "$repo/requirements.txt"
check
