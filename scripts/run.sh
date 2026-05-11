#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

if [ $# -lt 1 ]; then
  echo "Usage: ./scripts/run.sh <proband_name> [additional args...]"
  echo "Example: ./scripts/run.sh TaroYamada"
  exit 1
fi

PROBAND="$1"
shift

cd "${PROJECT_ROOT}"

docker compose run --rm nasa-tlx \
  --proband "${PROBAND}" \
  --output-dir /app/results \
  "$@"