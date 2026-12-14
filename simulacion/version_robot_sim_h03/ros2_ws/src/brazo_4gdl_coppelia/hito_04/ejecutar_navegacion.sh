#!/usr/bin/env bash
set -euo pipefail
here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
set +u
source /opt/ros/humble/setup.bash
set -u
export ROS_DOMAIN_ID=${ROS_DOMAIN_ID:-83} ROS_LOCALHOST_ONLY=1 RA_NAV_H03=1
echo "Navegación nominal H03 activa. Usa /ra_sim/navegacion_cmd con A, B o parar."
echo "CoppeliaSim y su adaptador deben estar activos; cierra el panel manual antes de ordenar el movimiento."
exec /usr/bin/python3 "$here/navegacion.py"
