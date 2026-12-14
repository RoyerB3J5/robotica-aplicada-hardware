#!/usr/bin/env bash
set -euo pipefail
here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
pkg=$(cd -- "$here/.." && pwd); root=$(cd -- "$pkg/../../.." && pwd)
simdir=${COPPELIASIM_DIR:-/home/royerbj/CoppeliaSim_Edu_V4_7_0_rev4_Ubuntu22_04}
if pgrep -x coppeliaSim >/dev/null; then echo 'CoppeliaSim abierto; ensayo cancelado.' >&2; exit 2; fi
/usr/bin/python3 -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1",23000)); s.close()'
set +u; source /opt/ros/humble/setup.bash; set -u
out=$(mktemp -d /tmp/ra_h03_deriva.XXXXXX)
export ROS_DOMAIN_ID=119 ROS_LOCALHOST_ONLY=1 RA_ENSAYO=base RA_PINZA_H03=1 RA_VISUAL=0
export RA_URDF_TMP="$out/modelo.urdf" RA_CONTROL="$pkg/hito_02/base/control.lua" RA_DEBUG="$out/error_lua.log"
/usr/bin/python3 "$pkg/hito_02/generar_modelo.py" "$root/ros2_ws/src/brazo_4gdl_description" "$RA_URDF_TMP"
(cd "$simdir"; export PATH=/usr/bin:/bin:$PATH; exec setsid xvfb-run -a ./coppeliaSim.sh "-a$pkg/hito_02/escena.lua" -s100000000) >"$out/sim.log" 2>&1 & sim_pid=$!
cleanup(){ kill -TERM -- "-$sim_pid" 2>/dev/null || true; wait "$sim_pid" 2>/dev/null || true; }
trap cleanup EXIT
set +e
timeout 200 /usr/bin/python3 "$here/verificar_deriva.py" >"$out/prueba.log" 2>&1
result=$?
set -e
cat "$out/prueba.log"
if test -s "$RA_DEBUG"; then cat "$RA_DEBUG"; result=1; fi
echo "DIRECTORIO=$out"
exit "$result"
