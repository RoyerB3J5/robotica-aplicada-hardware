#!/usr/bin/env bash
set -euo pipefail
if pgrep -x coppeliaSim >/dev/null; then echo 'CoppeliaSim abierto; se evita abrir otra instancia.' >&2; exit 2; fi
set +u
source /opt/ros/humble/setup.bash
set -u
root=/home/royerbj/proyecto_ra
pkg="$root/ros2_ws/src/brazo_4gdl_coppelia"
out=$(mktemp -d /tmp/ra_h03_pinza.XXXXXX)
case "${1:-A}" in A) inicio_b=0;; B) inicio_b=1;; *) echo 'Uso: bash verificar_pinza.sh [A|B]' >&2; exit 2;; esac
if [[ $# -gt 1 ]]; then echo 'Uso: bash verificar_pinza.sh [A|B]' >&2; exit 2; fi
export RA_URDF_TMP="$out/modelo.urdf" RA_ENSAYO=base RA_PINZA_H03=1 RA_PINZA_INICIO_B="$inicio_b" RA_VISUAL=0 RA_CONTROL="$pkg/hito_02/base/control.lua" RA_DEBUG="$out/error.log" ROS_DOMAIN_ID=119 ROS_LOCALHOST_ONLY=1
/usr/bin/python3 "$pkg/hito_02/generar_modelo.py" "$root/ros2_ws/src/brazo_4gdl_description" "$RA_URDF_TMP"
cd /home/royerbj/CoppeliaSim_Edu_V4_7_0_rev4_Ubuntu22_04
export PATH=/usr/bin:/bin:$PATH
setsid xvfb-run -a ./coppeliaSim.sh "-a$pkg/hito_02/escena.lua" -s100000000 >"$out/sim.log" 2>&1 & task_pid=$!
cleanup(){ kill -TERM -- "-$task_pid" 2>/dev/null || true; wait "$task_pid" 2>/dev/null || true; }
trap cleanup EXIT
set +e
timeout 150 /usr/bin/python3 "$pkg/hito_03/probar_pinza.py" >"$out/test.log" 2>&1
result=$?
set -e
cat "$out/test.log"
if test -s "$RA_DEBUG"; then cat "$RA_DEBUG"; result=1; fi
printf 'DIRECTORIO=%s\n' "$out"
exit "$result"