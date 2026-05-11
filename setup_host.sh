#!/bin/bash
set -eu

mkdir -p scripts results

cat > .env <<ENV
HOST_UID=$(id -u)
HOST_GID=$(id -g)
DISPLAY=${DISPLAY:-:0}
ENV

# Permit local Docker containers to connect to the host X11 server.
# Revoke later with: xhost -local:
xhost +local:docker >/dev/null 2>&1 || xhost +local: >/dev/null 2>&1 || true

echo "Created .env and prepared results directory."
echo "Next: docker compose build"
echo "Run:  docker compose run --rm nasa-tlx --proband TaroYamada"
