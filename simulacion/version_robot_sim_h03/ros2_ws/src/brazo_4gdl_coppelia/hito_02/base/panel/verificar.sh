#!/usr/bin/env bash
set -euo pipefail
here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
base=$(dirname "$here"); hito=$(dirname "$base")
description=$(cd -- "$hito/../../brazo_4gdl_description" && pwd)
simdir=${COPPELIASIM_DIR:-/home/royerbj/CoppeliaSim_Edu_V4_7_0_rev4_Ubuntu22_04}
set +u; source /opt/ros/humble/setup.bash; set -u
export ROS_DOMAIN_ID=${ROS_DOMAIN_ID:-83} ROS_LOCALHOST_ONLY=1
work=$(mktemp -d /tmp/ra_panel_verificacion.XXXXXX); echo "Resultados: $work"
export RA_ENSAYO=base RA_CONTROL="$base/control.lua" RA_VISUAL=1 RA_URDF_TMP="$work/modelo.urdf" RA_DEBUG="$work/error_lua.log"
/usr/bin/python3 "$hito/generar_modelo.py" "$description" "$RA_URDF_TMP"
if pgrep -x coppeliaSim >/dev/null; then echo 'La prueba requiere CoppeliaSim aislado.' >&2; exit 2; fi
if ! /usr/bin/python3 -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1",23000)); s.close()'; then echo 'Puerto ZMQ 23000 ocupado.' >&2; exit 2; fi
cd "$simdir"; export PATH=/usr/bin:/bin:$PATH COPPELIASIM_DIR="$simdir"
cleanup(){ kill -TERM -- "-$sim_pid" 2>/dev/null || true; wait "$sim_pid" 2>/dev/null || true; kill "$adapter_pid" 2>/dev/null || true; wait "$adapter_pid" 2>/dev/null || true; }
setsid xvfb-run -a ./coppeliaSim.sh "-a$hito/escena.lua" -s100000000 >"$work/coppelia.log" 2>&1 & sim_pid=$!
trap cleanup EXIT
/usr/bin/python3 "$base/nodo.py" >"$work/adaptador.log" 2>&1 & adapter_pid=$!
QT_QPA_PLATFORM=offscreen /usr/bin/python3 "$here/probar.py" "$work/panel.csv" >"$work/prueba.log" 2>&1 || { cat "$work/prueba.log"; exit 1; }
cat "$work/prueba.log"
