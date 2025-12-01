#!/usr/bin/env bash
# Helper script to run the syslog server with the project's virtualenv
# Usage: ./run_syslog_server.sh [port]

set -euo pipefail
PORT=${1:-5150}
ROOT_DIR=$(cd "$(dirname "$0")" && pwd)
VENV_PY="$ROOT_DIR/venv/bin/python"
LOGFILE="$ROOT_DIR/syslog_server.out"

if [ ! -x "$VENV_PY" ]; then
  echo "Virtualenv python not found at $VENV_PY"
  echo "Activate your venv or create one: python3 -m venv venv && source venv/bin/activate && pip install -r requirements.txt"
  exit 1
fi

nohup "$VENV_PY" "$ROOT_DIR/syslog_server.py" "$PORT" \
  &> "$LOGFILE" &

echo "Syslog server started on port $PORT (logs: $LOGFILE)"
echo "To follow logs: tail -f $LOGFILE"
