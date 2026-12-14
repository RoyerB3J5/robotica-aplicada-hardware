#!/usr/bin/env bash
set -euo pipefail
here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
set +u
source /opt/ros/humble/setup.bash
set -u
export ROS_DOMAIN_ID=${ROS_DOMAIN_ID:-83} ROS_LOCALHOST_ONLY=1 RA_MISION_H03=1 RA_PINZA_H03=1
exec /usr/bin/python3 "$here/../hito_02/base/panel/panel.py" "$@"
