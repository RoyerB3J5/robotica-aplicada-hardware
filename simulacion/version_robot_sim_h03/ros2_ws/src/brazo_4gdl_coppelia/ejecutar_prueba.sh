#!/usr/bin/env bash
set -euo pipefail
here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
description=$(cd -- "$here/../brazo_4gdl_description" && pwd)
simdir=${COPPELIASIM_DIR:-/home/royerbj/CoppeliaSim_Edu_V4_7_0_rev4_Ubuntu22_04}
set +u
source /opt/ros/humble/setup.bash
set -u
tmpdir=$(mktemp -d /tmp/ra_coppelia.XXXXXX)
cleanup() {
    if [[ -n ${sim_pid:-} ]]; then
        kill -TERM -- "-$sim_pid" 2>/dev/null || true
        wait "$sim_pid" 2>/dev/null || true
    fi
    echo "Registros: $tmpdir"
}
trap cleanup EXIT
/usr/bin/python3 - "$description" "$tmpdir/robot.urdf" <<'PY'
from pathlib import Path
import sys
source = Path(sys.argv[1])
text = (source / 'urdf/brazo_4gdl.urdf').read_text()
text = text.replace('package://brazo_4gdl_description/meshes/', str(source / 'meshes') + '/')
Path(sys.argv[2]).write_text(text)
PY
export RA_URDF_TMP="$tmpdir/robot.urdf"
export RA_BRIDGE="$here/puente.lua"
export ROS_DOMAIN_ID=${ROS_DOMAIN_ID:-83}
export ROS_LOCALHOST_ONLY=1
cd "$simdir"
PATH=/usr/bin:/bin:$PATH setsid ./coppeliaSim.sh "-a$here/prueba.lua" -s100000000 >"$tmpdir/coppelia.log" 2>&1 &
sim_pid=$!
/usr/bin/python3 "$here/observar.py" | tee "$tmpdir/observador.log"
