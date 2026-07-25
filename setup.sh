#!/usr/bin/env bash
# Install dependencies and setup virtual environment
set -e

echo "=== Job Finder Engine Setup ==="

# Create virtual environment
if [ ! -d ".venv" ]; then
    python3 -m venv .venv
    echo "✅ Virtual environment created"
fi

# Activate and install
source ..venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

echo "✅ Dependencies installed"
echo ""
echo "To run:"
echo "  source ..venv/bin/activate"
echo "  python -m app.main"
echo ""
echo "Or use the one-liner:"
echo "  ./run.sh"
