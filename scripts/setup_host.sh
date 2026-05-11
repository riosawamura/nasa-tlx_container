#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

cd "${PROJECT_ROOT}"

cat > .env <<EOF
HOST_UID=$(id -u)
HOST_GID=$(id -g)
DISPLAY=${DISPLAY:-:0}
EOF

mkdir -p results
touch results/.gitkeep

echo "Created ${PROJECT_ROOT}/.env"
echo "Prepared ${PROJECT_ROOT}/results"