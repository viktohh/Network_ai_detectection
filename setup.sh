#!/usr/bin/env bash
set -euo pipefail

# setup.sh - create virtualenv and install dependencies for the aidetection project
# Usage:
#   chmod +x setup.sh
#   ./setup.sh

ROOT_DIR=$(cd "$(dirname "$0")" && pwd)
cd "$ROOT_DIR"

VENV_DIR="venv"
PYTHON=${PYTHON:-python3}

echo "[1/5] Creating virtual environment in $VENV_DIR"
$PYTHON -m venv "$VENV_DIR"

echo "[2/5] Activating virtual environment"
# shellcheck disable=SC1091
source "$VENV_DIR/bin/activate"

echo "[3/5] Upgrading pip"
python -m pip install --upgrade pip setuptools wheel

REQ_FILE="requirements.txt"
if [[ -f "$REQ_FILE" ]]; then
  echo "[4/5] Installing packages from $REQ_FILE"
  pip install --no-cache-dir -r "$REQ_FILE"
else
  echo "[4/5] requirements.txt not found — installing core packages"
  pip install --no-cache-dir transformers torch flask
fi

echo "[5/5] Verifying imports"
python - <<'PY'
import sys
try:
    import transformers
    from transformers import pipeline
    print('transformers import: OK')
except Exception as e:
    print('transformers import: FAILED:', e)
    sys.exit(2)

try:
    import flask
    print('flask import: OK')
except Exception as e:
    print('flask import: FAILED:', e)
    sys.exit(3)

print('\nSetup finished — virtualenv directory:', '$VENV_DIR')
print('To use it: source venv/bin/activate')
PY

echo "\nDone. Activate the virtualenv with: source $VENV_DIR/bin/activate"

echo "Notes:"
echo " - First import of the transformer model (pipeline) downloads model files (~1–2GB)."
echo " - If you have an NVIDIA GPU and want CUDA-enabled torch, follow instructions at https://pytorch.org to get the correct pip command for your CUDA version."

echo "To start services after activating the venv:"
echo "  python3 syslog_server.py 5140   # run syslog server on port 5140 (no sudo)"
echo "  python3 app.py                  # start Flask dashboard on port 5000"
