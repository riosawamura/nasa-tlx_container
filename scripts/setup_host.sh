#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

cd "${PROJECT_ROOT}"

XDG_RUNTIME_DIR_VALUE="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"
DBUS_SESSION_BUS_ADDRESS_VALUE="${DBUS_SESSION_BUS_ADDRESS:-unix:path=${XDG_RUNTIME_DIR_VALUE}/bus}"

cat > .env <<EOF
HOST_UID=$(id -u)
HOST_GID=$(id -g)
DISPLAY=${DISPLAY:-:0}
XDG_RUNTIME_DIR=${XDG_RUNTIME_DIR_VALUE}
DBUS_SESSION_BUS_ADDRESS=${DBUS_SESSION_BUS_ADDRESS_VALUE}
XMODIFIERS=${XMODIFIERS:-@im=fcitx}
GTK_IM_MODULE=${GTK_IM_MODULE:-fcitx}
QT_IM_MODULE=${QT_IM_MODULE:-fcitx}
EOF

mkdir -p results
touch results/.gitkeep

echo "Created ${PROJECT_ROOT}/.env"
echo "Prepared ${PROJECT_ROOT}/results"