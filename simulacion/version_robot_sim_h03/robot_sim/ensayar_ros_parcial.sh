#!/usr/bin/env bash
set -euo pipefail
here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
root=$(cd -- "$here/.." && pwd)
simdir=${COPPELIASIM_DIR:-/home/royerbj/CoppeliaSim_Edu_V4_7_0_rev4_Ubuntu22_04}
if pgrep -x coppeliaSim >/dev/null; then echo 'CoppeliaSim abierto; ensayo cancelado.' >&2; exit 2; fi
mkdir -p "$here/ensayos_experimentales"
out=$(mktemp -d "$here/ensayos_experimentales/ros_$(date +%Y%m%d_%H%M%S)_XXXXXX")
echo "REGISTROS=$out"
set +u; source /opt/ros/humble/setup.bash; set -u
export ROS_DOMAIN_ID=143 ROS_LOCALHOST_ONLY=1 RA_MISION_H03=1 RA_PINZA_H03=1
export RA_ROBOT_SIM_ASSETS="$here/" RA_ROBOT_SIM_SALIDA="$out/" RA_CONTROL_EXPERIMENTAL="$here/${RA_VARIANTE:-carro_h03_ros_parcial.lua}" RA_GUARDIA_H03="$here/vigilancia_planta_h03.lua" RA_RELOJ_H03="$here/reloj_monotono_h03.lua"
sha256sum "$RA_CONTROL_EXPERIMENTAL" "$RA_GUARDIA_H03" "$RA_RELOJ_H03" "$here/adaptador_joint_states.py" "$here/escena_h03_experimental.lua" "$root/ros2_ws/src/brazo_4gdl_coppelia/hito_05/mux.py" "$here/probar_ros_manual.py" "$here/mision_robot_sim_h03.py" "$here/probar_mision_ros.py" "$here/probar_geometria_pinza.py" "$here/probar_joint_states_ros.py" > "$out/versiones.sha256"
(cd "$simdir"; export PATH=/usr/bin:/bin:$PATH; exec setsid xvfb-run -a ./coppeliaSim.sh "-a$here/escena_h03_experimental.lua" -s100000000) >"$out/coppelia.log" 2>&1 & simpid=$!
/usr/bin/python3 "$here/adaptador_joint_states.py" >"$out/joint_states.log" 2>&1 & adaptadorpid=$!
/usr/bin/python3 "$root/ros2_ws/src/brazo_4gdl_coppelia/hito_05/mux.py" >"$out/mux.log" 2>&1 & muxpid=$!
missionpid=
if [[ ${1:-manual} == panel ]]; then
  /usr/bin/python3 "$root/ros2_ws/src/brazo_4gdl_coppelia/hito_05/mision.py" >"$out/mision.log" 2>&1 & missionpid=$!
elif [[ ${1:-manual} == mision || ${1:-manual} == mision_panel || ${1:-manual} == parada ]]; then
  /usr/bin/python3 "$here/mision_robot_sim_h03.py" >"$out/mision.log" 2>&1 & missionpid=$!
fi
bagpid=
if [[ ${1:-manual} == mision_panel || ${1:-manual} == parada || ${1:-manual} == joint ]]; then
  setsid ros2 bag record -s sqlite3 -o "$out/bag" /ra_sim/manual/cmd_vel /ra_sim/auto/cmd_vel /ra_sim/autorizado/cmd_vel /ra_sim/autorizado/parada /joint_states /ra_sim/odom /ra_sim/scan /ra_sim/sim_time /ra_sim/wheels_raw /ra_sim/q1_estado /ra_sim/q2_estado /ra_sim/q3_estado /ra_sim/q4_estado /ra_sim/garra_estado /ra_sim/toma_estado /ra_sim/tubo_movimiento_estado /ra_sim/tubo_pose /ra_sim/modo_cmd /ra_sim/modo_estado /ra_sim/mision_cmd /ra_sim/mision_estado /ra_sim/navegacion_cmd /ra_sim/navegacion_estado /ra_sim/planta_guardia_estado /ra_sim/autorizado/garra_cmd /ra_sim/autorizado/toma_cmd /ra_sim/autorizado/tubo_movimiento_cmd >"$out/bag.log" 2>&1 & bagpid=$!
fi
cleanup() { kill "$adaptadorpid" 2>/dev/null || true; if [[ -n $bagpid ]]; then kill -INT -- "-$bagpid" 2>/dev/null || true; wait "$bagpid" 2>/dev/null || true; bagpid=; fi; [[ -z $missionpid ]] || kill "$missionpid" 2>/dev/null || true; kill "$muxpid" 2>/dev/null || true; kill -TERM -- "-$simpid" 2>/dev/null || true; wait "$muxpid" 2>/dev/null || true; wait "$adaptadorpid" 2>/dev/null || true; wait "$simpid" 2>/dev/null || true; }
trap cleanup EXIT
set +e
if [[ ${1:-manual} == joint ]]; then
  timeout 65 /usr/bin/python3 "$here/probar_joint_states_ros.py" >"$out/prueba.log" 2>&1
elif [[ ${1:-manual} == mision_panel ]]; then
  export RA_TEST_SALIDA="$out/"
  timeout 230 /usr/bin/python3 "$here/probar_panel_mision.py" >"$out/prueba.log" 2>&1
elif [[ ${1:-manual} == mision ]]; then
  timeout 220 /usr/bin/python3 "$here/probar_mision_ros.py" >"$out/prueba.log" 2>&1
elif [[ ${1:-manual} == nav ]]; then
  timeout 165 /usr/bin/python3 "$here/probar_navegacion_ros.py" >"$out/prueba.log" 2>&1
elif [[ ${1:-manual} == panel ]]; then
  export RA_TEST_SALIDA="$out/"
  timeout 55 /usr/bin/python3 "$here/probar_panel_real.py" >"$out/prueba.log" 2>&1
else
  timeout 45 /usr/bin/python3 "$here/probar_ros_manual.py" >"$out/prueba.log" 2>&1
fi
status=$?
set -e
cleanup
trap - EXIT
if [[ -d $out/bag ]]; then ros2 bag info "$out/bag" >"$out/bag_info.log" 2>&1 || status=1; fi
cat "$out/prueba.log"
printf 'codigo_prueba=%s\n' "$status" | tee "$out/resultado.txt"
exit "$status"
