#!/bin/zsh
# Resolve from this file, so launching from the home directory also works.
set -eu
PROJECT_ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$PROJECT_ROOT"
if [[ ! -x .venv/bin/python ]]; then
  print 'Missing project virtual environment. Follow analysis/integrated/README.md setup.'
  exit 1
fi
print 'Open http://127.0.0.1:8765/ in supported desktop Chrome.'
print 'Keep this window open. Press Ctrl+C to stop.'
exec .venv/bin/python -B analysis/integrated/app.py
