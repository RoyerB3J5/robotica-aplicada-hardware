#!/usr/bin/env bash
set -euo pipefail
here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
hito=$(dirname "$here")
description=$(cd -- "$hito/../../brazo_4gdl_description" && pwd)
simdir=${COPPELIASIM_DIR:-/home/royerbj/CoppeliaSim_Edu_V4_7_0_rev4_Ubuntu22_04}
mode=${1:---visual}
if [[ $mode != --visual && $mode != --verificar && $mode != --pausa ]]; then echo "Uso: bash ejecutar.sh --visual | {--verificar|--pausa} DIRECTORIO_NUEVO" >&2; exit 2; fi
if [[ $mode != --visual && ( $# != 2 || -e $2 ) ]]; then echo "Indica un directorio de resultados que no exista" >&2; exit 2; fi
if [[ $mode == --visual && $# -gt 1 ]]; then exit 2; fi
set +u
source /opt/ros/humble/setup.bash
set -u
export ROS_DOMAIN_ID=${ROS_DOMAIN_ID:-83} ROS_LOCALHOST_ONLY=1
work=$(mktemp -d /tmp/ra_base.XXXXXX)
export COPPELIASIM_DIR="$simdir"
export RA_ENSAYO=base RA_CONTROL="$here/control.lua" RA_VISUAL=1 RA_URDF_TMP="$work/modelo.urdf"
/usr/bin/python3 "$hito/generar_modelo.py" "$description" "$RA_URDF_TMP"
cd "$simdir"
export PATH=/usr/bin:/bin:$PATH
cleanup(){ if [[ -n ${sim_pid:-} ]]; then kill -TERM -- "-$sim_pid" 2>/dev/null || true; wait "$sim_pid" 2>/dev/null || true; fi; if [[ -n ${adapter_pid:-} ]]; then kill "$adapter_pid" 2>/dev/null || true; wait "$adapter_pid" 2>/dev/null || true; fi; }
trap cleanup EXIT
export RA_DEBUG="$work/error_lua.log"
if [[ $mode == --visual ]]; then
    /usr/bin/python3 "$here/nodo.py" >"$work/adaptador.log" 2>&1 & adapter_pid=$!
    echo "Arrancando simulación visual. Cmd_vel: /ra_sim/cmd_vel. Registros: $work"
    ./coppeliaSim.sh "-a$hito/escena.lua" -s100000000
elif [[ $mode == --pausa ]]; then
    if pgrep -x coppeliaSim >/dev/null; then
        echo "La prueba de pausa requiere una instancia aislada; hay otro CoppeliaSim activo." >&2
        exit 2
    fi
    if ! /usr/bin/python3 -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1",23000)); s.close()'; then
        echo "El puerto 23000 está ocupado; no se ejecutará la prueba de pausa." >&2
        exit 2
    fi
    export RA_DEBUG="$work/error_lua.log"
    setsid xvfb-run -a ./coppeliaSim.sh "-a$hito/escena.lua" -s100000000 >"$work/coppelia.log" 2>&1 & sim_pid=$!
    /usr/bin/python3 "$here/nodo.py" >"$work/adaptador.log" 2>&1 & adapter_pid=$!
    status=0
    /usr/bin/python3 "$here/probar_pausa.py" "$work/pausa.csv" >"$work/pausa.log" 2>&1 || status=1
    cleanup; unset sim_pid adapter_pid
    cp -r "$work" "$2"
    echo "Resultados: $2"
    exit "$status"
else
    status=0
    for n in 1 2; do
        mkdir "$work/corrida$n"
        export RA_DEBUG="$work/corrida$n/error_lua.log"
        setsid xvfb-run -a ./coppeliaSim.sh "-a$hito/escena.lua" -s100000000 >"$work/corrida$n/coppelia.log" 2>&1 & sim_pid=$!
        /usr/bin/python3 "$here/nodo.py" "$work/corrida$n/datos.csv" >"$work/corrida$n/ros.log" 2>&1 || status=1
        cleanup; unset sim_pid
        /usr/bin/python3 "$here/analizar.py" "$work/corrida$n/datos.csv" >"$work/corrida$n/analisis.log" 2>&1 || status=1
    done
    cp "$RA_URDF_TMP" "$work/modelo_guardado.urdf"
    cp -r "$work" "$2"
    echo "Resultados: $2"
    exit "$status"
fi
