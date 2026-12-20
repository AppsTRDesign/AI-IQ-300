#!/usr/bin/env bash
# AI IQ 300 - Linux / macOS baslatici (launcher). Kullanim / usage: ./run.sh [port] [--verbose]
set -euo pipefail
cd "$(dirname "$0")"
if [ ! -x .venv/bin/python ]; then
  echo "Once ./install.sh calistirin / Run ./install.sh first."
  exit 1
fi
PORT=8300
EXTRA=()
for a in "$@"; do
  case "$a" in
    --*) EXTRA+=("$a") ;;
    *) PORT="$a" ;;
  esac
done
exec .venv/bin/python launcher.py --port "$PORT" ${EXTRA[@]+"${EXTRA[@]}"}
