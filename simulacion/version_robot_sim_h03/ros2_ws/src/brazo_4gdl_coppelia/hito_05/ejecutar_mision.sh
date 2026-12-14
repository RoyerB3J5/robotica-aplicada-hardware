#!/usr/bin/env bash
set -euo pipefail
here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
set +u
source /opt/ros/humble/setup.bash
set -u
export ROS_DOMAIN_ID=${ROS_DOMAIN_ID:-83} ROS_LOCALHOST_ONLY=1 RA_MISION_H03=1 RA_NAV_H03=1
pids=()
cleanup() { trap - EXIT INT TERM; for pid in "${pids[@]}"; do kill -INT "$pid" 2>/dev/null || true; done; wait || true; }
trap cleanup EXIT INT TERM
/usr/bin/python3 "$here/mux.py" & pids+=("$!")
/usr/bin/python3 "$here/../hito_04/navegacion.py" & pids+=("$!")
/usr/bin/python3 "$here/mision.py" & pids+=("$!")
echo 'Mux, navegador y coordinador activos. Ctrl-C detiene estos procesos.'
wait -n "${pids[@]}"
