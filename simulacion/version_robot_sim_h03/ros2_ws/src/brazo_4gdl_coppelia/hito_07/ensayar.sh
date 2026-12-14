#!/usr/bin/env bash
set -euo pipefail
here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
pkg=$(cd -- "$here/.." && pwd); root=$(cd -- "$pkg/../../.." && pwd)
simdir=${COPPELIASIM_DIR:-/home/royerbj/CoppeliaSim_Edu_V4_7_0_rev4_Ubuntu22_04}
case ${1:-todos} in todos) cases=(normal normal parar_viaje parar_manipulacion pausa);; normal|parar_viaje|parar_manipulacion|pausa) cases=("$1");; *) echo 'Uso: bash ensayar.sh [todos|normal|parar_viaje|parar_manipulacion|pausa] [directorio]' >&2; exit 2;; esac
if pgrep -x coppeliaSim >/dev/null; then echo 'CoppeliaSim ya abierto; ensayo cancelado.' >&2; exit 2; fi
/usr/bin/python3 -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1",23000)); s.close()'
set +u; source /opt/ros/humble/setup.bash; set -u
export ROS_DOMAIN_ID=${ROS_DOMAIN_ID:-119} ROS_LOCALHOST_ONLY=1 RA_MISION_H03=1 RA_PINZA_H03=1 RA_PINZA_INICIO_B=0 RA_NAV_H03=1
export RA_ENSAYO=base RA_VISUAL=0 RA_CONTROL="$pkg/hito_02/base/control.lua" COPPELIASIM_DIR="$simdir"
base=${2:-"$root/registros_hito_03"}; mkdir -p "$base"
dir=$(mktemp -d "$base/cierre_$(date +%Y%m%d_%H%M%S)_XXXXXX"); echo "REGISTROS=$dir"
sha256sum "$pkg/hito_02/escena.lua" "$RA_CONTROL" "$pkg/hito_04/navegacion.py" "$pkg/hito_05/mux.py" "$pkg/hito_05/mision.py" "$here/observar.py" > "$dir/versiones.sha256"
printf 'fecha=%s\nROS_DOMAIN_ID=%s\n' "$(date --iso-8601=seconds)" "$ROS_DOMAIN_ID" > "$dir/configuracion.txt"
sim_pid= mux_pid= nav_pid= mission_pid= bag_pid= monitor_pid=
cleanup() {
  [[ -z $sim_pid ]] || kill -CONT -- "-$sim_pid" 2>/dev/null || true
  [[ -z $monitor_pid ]] || kill "$monitor_pid" 2>/dev/null || true
  for p in "$mission_pid" "$nav_pid" "$mux_pid"; do [[ -z $p ]] || kill "$p" 2>/dev/null || true; done
  if [[ -n $bag_pid ]]; then kill -INT -- "-$bag_pid" 2>/dev/null || true; wait "$bag_pid" 2>/dev/null || true; fi
  if [[ -n $sim_pid ]]; then kill -TERM -- "-$sim_pid" 2>/dev/null || true; wait "$sim_pid" 2>/dev/null || true; fi
  sim_pid= mux_pid= nav_pid= mission_pid= bag_pid= monitor_pid=
}
trap cleanup EXIT
for i in "${!cases[@]}"; do
  scenario=${cases[$i]}; run="$dir/$(printf '%02d' "$((i+1))")_$scenario"; mkdir "$run"
  export RA_URDF_TMP="$run/modelo.urdf" RA_DEBUG="$run/error_lua.log"
  /usr/bin/python3 "$pkg/hito_02/generar_modelo.py" "$root/ros2_ws/src/brazo_4gdl_description" "$RA_URDF_TMP"
  (cd "$simdir"; export PATH=/usr/bin:/bin:$PATH; exec setsid xvfb-run -a ./coppeliaSim.sh "-a$pkg/hito_02/escena.lua" -s100000000) >"$run/coppelia.log" 2>&1 & sim_pid=$!
  /usr/bin/python3 "$pkg/hito_05/mux.py" >"$run/mux.log" 2>&1 & mux_pid=$!
  /usr/bin/python3 "$pkg/hito_04/navegacion.py" >"$run/nav.log" 2>&1 & nav_pid=$!
  /usr/bin/python3 "$pkg/hito_05/mision.py" >"$run/mision.log" 2>&1 & mission_pid=$!
  if [[ ${RA_MONITOR_COLISION:-0} == 1 ]]; then
    /usr/bin/python3 "$here/monitor_colisiones.py" >"$run/colisiones.log" 2>&1 & monitor_pid=$!
  fi
  setsid ros2 bag record -s sqlite3 -o "$run/bag" \
    /ra_sim/manual/cmd_vel /ra_sim/auto/cmd_vel /ra_sim/autorizado/cmd_vel /ra_sim/odom /ra_sim/scan /ra_sim/sim_time /ra_sim/wheels_raw \
    /ra_sim/q1_estado /ra_sim/q2_estado /ra_sim/q3_estado /ra_sim/q4_estado \
    /ra_sim/manual/q1_cmd /ra_sim/manual/q2_cmd /ra_sim/manual/q3_cmd /ra_sim/manual/q4_cmd \
    /ra_sim/auto/q1_cmd /ra_sim/auto/q2_cmd /ra_sim/auto/q3_cmd /ra_sim/auto/q4_cmd \
    /ra_sim/autorizado/q1_cmd /ra_sim/autorizado/q2_cmd /ra_sim/autorizado/q3_cmd /ra_sim/autorizado/q4_cmd \
    /ra_sim/manual/garra_cmd /ra_sim/auto/garra_cmd /ra_sim/autorizado/garra_cmd /ra_sim/garra_estado \
    /ra_sim/manual/toma_cmd /ra_sim/auto/toma_cmd /ra_sim/autorizado/toma_cmd /ra_sim/toma_estado /ra_sim/toma_objetivo \
    /ra_sim/manual/tubo_movimiento_cmd /ra_sim/auto/tubo_movimiento_cmd /ra_sim/autorizado/tubo_movimiento_cmd \
    /ra_sim/tubo_movimiento_estado /ra_sim/tubo_pose /ra_sim/autorizado/parada \
    /ra_sim/modo_cmd /ra_sim/modo_estado /ra_sim/mision_cmd /ra_sim/mision_estado /ra_sim/navegacion_cmd /ra_sim/navegacion_estado >"$run/bag.log" 2>&1 & bag_pid=$!
  sleep 4
  result=0
  timeout 460 /usr/bin/python3 "$here/observar.py" "$scenario" "$sim_pid" >"$run/observacion.log" 2>&1 || result=$?
  if [[ -n $monitor_pid ]]; then
    wait "$monitor_pid" || result=1
    monitor_pid=
  fi
  cleanup
  /usr/bin/python3 "$here/verificar_bag.py" "$run/bag" >"$run/verificacion_bag.log" 2>&1 || result=1
  [[ ! -s $RA_DEBUG ]] || result=1
  printf '%s\n' "$result" > "$run/resultado.txt"
  cat "$run/observacion.log" "$run/verificacion_bag.log"
  if [[ -f $run/colisiones.log ]]; then cat "$run/colisiones.log"; fi
  if (( result != 0 )); then echo "FALLO: $run" >&2; exit "$result"; fi
done
echo "OK: ${#cases[@]} ensayos; registros en $dir"
