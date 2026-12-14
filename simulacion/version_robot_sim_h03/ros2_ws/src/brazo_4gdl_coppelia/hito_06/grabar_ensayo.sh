#!/usr/bin/env bash
# Ctrl-C cierra el bag de forma ordenada.
set -euo pipefail
here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
pkg=$(cd -- "$here/.." && pwd)
root=$(cd -- "$pkg/../../.." && pwd)
if [[ $# -gt 1 ]]; then echo 'Uso: bash grabar_ensayo.sh [directorio_de_registros]' >&2; exit 2; fi
set +u
source /opt/ros/humble/setup.bash
set -u
export ROS_DOMAIN_ID=${ROS_DOMAIN_ID:-83} ROS_LOCALHOST_ONLY=1
base=${1:-"$root/registros_hito_03"}
mkdir -p -- "$base"
dir=$(mktemp -d "$base/ensayo_$(date +%Y%m%d_%H%M%S)_XXXXXX")
{
    printf 'fecha_local=%s\n' "$(date --iso-8601=seconds)"
    printf 'ros_domain_id=%s\n' "$ROS_DOMAIN_ID"
    printf 'ros_localhost_only=%s\n' "$ROS_LOCALHOST_ONLY"
    printf 'escenario=H03; posiciones A/B provisionales; simulacion CoppeliaSim\n'
    printf 'condicion_inicial=registrar_por_operador\nresultado=registrar_por_operador\nvideo=registrar_por_operador\n'
    printf 'ros_distro=%s\n' "${ROS_DISTRO:-desconocida}"
    sha256sum "$root/ros2_ws/src/brazo_4gdl_description/urdf/brazo_4gdl.urdf" \
        "$root/ros2_ws/src/brazo_4gdl_description/meshes/"*.stl \
        "$pkg/hito_02/escena.lua" "$pkg/hito_02/base/control.lua" \
        "$pkg/hito_04/navegacion.py" "$pkg/hito_05/mux.py" "$pkg/hito_05/mision.py" \
        "$pkg/hito_02/base/panel/panel.py"
} > "$dir/configuracion.txt"
echo "Registro: $dir"
echo 'Inicia el ensayo y pulsa Ctrl-C aquí para cerrar el bag.'
ros2 bag record -s sqlite3 -o "$dir/bag" \
 /ra_sim/manual/cmd_vel /ra_sim/auto/cmd_vel /ra_sim/autorizado/cmd_vel \
 /ra_sim/odom /ra_sim/scan /ra_sim/sim_time /ra_sim/wheels_raw \
 /ra_sim/q1_estado /ra_sim/q2_estado /ra_sim/q3_estado /ra_sim/q4_estado \
 /ra_sim/manual/q1_cmd /ra_sim/manual/q2_cmd /ra_sim/manual/q3_cmd /ra_sim/manual/q4_cmd \
 /ra_sim/auto/q1_cmd /ra_sim/auto/q2_cmd /ra_sim/auto/q3_cmd /ra_sim/auto/q4_cmd \
 /ra_sim/autorizado/q1_cmd /ra_sim/autorizado/q2_cmd /ra_sim/autorizado/q3_cmd /ra_sim/autorizado/q4_cmd \
 /ra_sim/manual/garra_cmd /ra_sim/auto/garra_cmd /ra_sim/autorizado/garra_cmd /ra_sim/garra_estado \
 /ra_sim/manual/toma_cmd /ra_sim/auto/toma_cmd /ra_sim/autorizado/toma_cmd /ra_sim/toma_estado /ra_sim/toma_objetivo \
 /ra_sim/manual/tubo_movimiento_cmd /ra_sim/auto/tubo_movimiento_cmd /ra_sim/autorizado/tubo_movimiento_cmd \
 /ra_sim/tubo_movimiento_estado /ra_sim/tubo_pose /ra_sim/autorizado/parada \
 /ra_sim/modo_cmd /ra_sim/modo_estado /ra_sim/mision_cmd /ra_sim/mision_estado \
 /ra_sim/navegacion_cmd /ra_sim/navegacion_estado
