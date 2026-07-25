#!/usr/bin/env bash
# Run the Job Finder Engine
cd "$(dirname "$0")"
source ..venv/bin/activate 2>/dev/null || true
python -m app.main
