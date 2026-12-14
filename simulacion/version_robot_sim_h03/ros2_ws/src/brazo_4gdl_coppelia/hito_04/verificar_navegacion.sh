#!/usr/bin/env bash
set -euo pipefail
here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
pkg=$(cd -- "$here/.." && pwd)
root=$(cd -- "$pkg/../../.." && pwd)
simdir=${COPPELIASIM_DIR:-/home/royerbj/CoppeliaSim_Edu_V4_7_0_rev4_Ubuntu22_04}
out=$(mktemp -d /tmp/ra_h03_nav.XXXXXX)
if pgrep -x coppeliaSim >/dev/null; then echo 'CoppeliaSim abierto; se evita abrir otra instancia.' >&2; exit 2; fi
if ! /usr/bin/python3 -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1",23000)); s.close()'; then
    echo 'El puerto ZMQ 23000 está ocupado; no se inicia la verificación aislada.' >&2; exit 2
fi
set +u
source /opt/ros/humble/setup.bash
set -u
export ROS_DOMAIN_ID=119 ROS_LOCALHOST_ONLY=1 RA_NAV_H03=1 RA_PINZA_H03=1 RA_PINZA_INICIO_B=0
export RA_ENSAYO=base RA_VISUAL=0 RA_CONTROL="$pkg/hito_02/base/control.lua"
export RA_URDF_TMP="$out/modelo.urdf" RA_DEBUG="$out/error_lua.log" COPPELIASIM_DIR="$simdir"
/usr/bin/python3 "$pkg/hito_02/generar_modelo.py" "$root/ros2_ws/src/brazo_4gdl_description" "$RA_URDF_TMP"
cd "$simdir"
export PATH=/usr/bin:/bin:$PATH
setsid xvfb-run -a ./coppeliaSim.sh "-a$pkg/hito_02/escena.lua" -s100000000 >"$out/coppelia.log" 2>&1 & sim_pid=$!
/usr/bin/python3 "$here/navegacion.py" >"$out/navegacion.log" 2>&1 & nav_pid=$!
cleanup(){
    if [[ -n ${nav_pid:-} ]]; then kill "$nav_pid" 2>/dev/null || true; wait "$nav_pid" 2>/dev/null || true; fi
    if [[ -n ${sim_pid:-} ]]; then kill -TERM -- "-$sim_pid" 2>/dev/null || true; wait "$sim_pid" 2>/dev/null || true; fi
}
trap cleanup EXIT
set +e
timeout 300 /usr/bin/python3 "$here/probar_navegacion.py" "$out/estado.csv" >"$out/prueba.log" 2>&1
result=$?
set -e
cleanup; unset sim_pid nav_pid
cat "$out/prueba.log"
if test -s "$RA_DEBUG"; then cat "$RA_DEBUG"; result=1; fi
printf 'DIRECTORIO=%s\n' "$out"
exit "$result"
