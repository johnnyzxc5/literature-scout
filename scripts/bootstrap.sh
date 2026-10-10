#!/usr/bin/env sh
set -eu
cd "$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"
extras="${1-all}"
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
target="."
if [ -n "$extras" ]; then target=".[$extras]"; fi
.venv/bin/python -m pip install -e "$target"
.venv/bin/python -m tools.cli init
.venv/bin/python -m tools.cli demo
printf '%s\n' 'Installed. Fill your own .env; run .venv/bin/lit-scout doctor --online.'
