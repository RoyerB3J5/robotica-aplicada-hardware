#!/usr/bin/env bash
# Banco visual del candidato de bordes: Ubuntu/WSLg con acceso a pantalla.
set -euo pipefail
here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
root=$(cd -- "$here/.." && pwd)
simdir=${COPPELIASIM_DIR:-/home/royerbj/CoppeliaSim_Edu_V4_7_0_rev4_Ubuntu22_04}
[[ -x "$simdir/coppeliaSim.sh" ]] || { echo "No existe $simdir/coppeliaSim.sh" >&2; exit 2; }
[[ -n ${DISPLAY:-} || -n ${WAYLAND_DISPLAY:-} ]] || { echo 'No hay pantalla WSLg disponible.' >&2; exit 2; }
if pgrep -x coppeliaSim >/dev/null; then echo 'Ya hay un CoppeliaSim abierto: cierralo antes.' >&2; exit 2; fi
set +u; source /opt/ros/humble/setup.bash; set -u
export ROS_DOMAIN_ID=${ROS_DOMAIN_ID:-143} ROS_LOCALHOST_ONLY=1 RA_MISION_H03=1 RA_PINZA_H03=1
mkdir -p "$here/ensayos_experimentales"
out=$(mktemp -d "$here/ensayos_experimentales/visual_bordes_$(date +%Y%m%d_%H%M%S)_XXXXXX")
export RA_ROBOT_SIM_ASSETS="$here/" RA_ROBOT_SIM_SALIDA="$out/" RA_CONTROL_EXPERIMENTAL="$here/carro_h03_ros_paso3_bordes.lua" RA_GUARDIA_H03="$here/vigilancia_planta_h03.lua" RA_RELOJ_H03="$here/reloj_monotono_h03.lua"
mux="$root/ros2_ws/src/brazo_4gdl_coppelia/hito_05/mux.py"
sha256sum "$RA_CONTROL_EXPERIMENTAL" "$RA_GUARDIA_H03" "$RA_RELOJ_H03" "$here/adaptador_joint_states.py" "$here/supervisar_panel_adaptador.sh" "$here/escena_h03_experimental.lua" "$here/mision_robot_sim_h03.py" "$mux" "$here/panel_robot_sim_bordes.py" "$here/panel_paso5.py" "$root/ros2_ws/src/brazo_4gdl_coppelia/hito_02/base/panel/panel.py" "$here/iniciar_mision_visual_bordes.sh" "$here/"*.stl > "$out/versiones.sha256"
printf 'fecha=%s\nROS_DOMAIN_ID=%s\n' "$(date --iso-8601=seconds)" "$ROS_DOMAIN_ID" > "$out/configuracion.txt"
simpid= muxpid= missionpid= panelpid= bagpid= adaptadorpid=
cleanup() {
  trap - EXIT
  # Una segunda interrupción no debe detener la limpieza a medio camino.
  trap '' INT TERM
  [[ -z $panelpid ]] || kill "$panelpid" 2>/dev/null || true
  [[ -z $adaptadorpid ]] || kill "$adaptadorpid" 2>/dev/null || true
  [[ -z $missionpid ]] || kill "$missionpid" 2>/dev/null || true
  [[ -z $muxpid ]] || kill "$muxpid" 2>/dev/null || true
  if [[ -n $bagpid ]]; then kill -INT -- "-$bagpid" 2>/dev/null || true; wait "$bagpid" 2>/dev/null || true; fi
  if [[ -n $simpid ]]; then kill -TERM -- "-$simpid" 2>/dev/null || true; wait "$simpid" 2>/dev/null || true; fi
  [[ -z $panelpid ]] || wait "$panelpid" 2>/dev/null || true
  [[ -z $adaptadorpid ]] || wait "$adaptadorpid" 2>/dev/null || true
  [[ -z $missionpid ]] || wait "$missionpid" 2>/dev/null || true
  [[ -z $muxpid ]] || wait "$muxpid" 2>/dev/null || true
  echo "Registros guardados en: $out"
}
trap cleanup EXIT
trap 'exit 130' INT TERM
(cd "$simdir"; export PATH=/usr/bin:/bin:$PATH; exec setsid ./coppeliaSim.sh "-a$here/escena_h03_experimental.lua" -s100000000) >"$out/coppelia.log" 2>&1 & simpid=$!
/usr/bin/python3 "$here/adaptador_joint_states.py" >"$out/joint_states.log" 2>&1 & adaptadorpid=$!
/usr/bin/python3 "$mux" >"$out/mux.log" 2>&1 & muxpid=$!
/usr/bin/python3 "$here/mision_robot_sim_h03.py" >"$out/mision.log" 2>&1 & missionpid=$!
setsid ros2 bag record -s sqlite3 -o "$out/bag" \
 /ra_sim/manual/cmd_vel /ra_sim/auto/cmd_vel /ra_sim/autorizado/cmd_vel /ra_sim/autorizado/parada \
 /joint_states /ra_sim/odom /ra_sim/scan /ra_sim/sim_time /ra_sim/wheels_raw \
 /ra_sim/q1_estado /ra_sim/q2_estado /ra_sim/q3_estado /ra_sim/q4_estado \
 /ra_sim/manual/q1_cmd /ra_sim/manual/q2_cmd /ra_sim/manual/q3_cmd /ra_sim/manual/q4_cmd \
 /ra_sim/auto/q1_cmd /ra_sim/auto/q2_cmd /ra_sim/auto/q3_cmd /ra_sim/auto/q4_cmd \
 /ra_sim/autorizado/q1_cmd /ra_sim/autorizado/q2_cmd /ra_sim/autorizado/q3_cmd /ra_sim/autorizado/q4_cmd \
 /ra_sim/garra_estado /ra_sim/toma_estado /ra_sim/tubo_movimiento_estado /ra_sim/tubo_pose \
 /ra_sim/manual/garra_cmd /ra_sim/auto/garra_cmd /ra_sim/autorizado/garra_cmd \
 /ra_sim/auto/toma_cmd /ra_sim/autorizado/toma_cmd /ra_sim/auto/tubo_movimiento_cmd /ra_sim/autorizado/tubo_movimiento_cmd \
 /ra_sim/modo_cmd /ra_sim/modo_estado /ra_sim/mision_cmd /ra_sim/mision_estado /ra_sim/navegacion_cmd /ra_sim/navegacion_estado /ra_sim/planta_guardia_estado >"$out/bag.log" 2>&1 & bagpid=$!
/usr/bin/python3 "$here/panel_robot_sim_bordes.py" >"$out/panel.log" 2>&1 & panelpid=$!
echo "REGISTROS=$out"
echo 'CANDIDATO DE BORDES: espera la escena y telemetria; elige AUTO e inicia desde el panel.'
source "$here/supervisar_panel_adaptador.sh"
if ! vigilar_panel_adaptador "$panelpid" "$adaptadorpid"; then exit 1; fi
