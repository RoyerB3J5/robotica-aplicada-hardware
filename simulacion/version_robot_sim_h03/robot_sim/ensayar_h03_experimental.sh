#!/usr/bin/env bash
set -euo pipefail
here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
simdir=${COPPELIASIM_DIR:-/home/royerbj/CoppeliaSim_Edu_V4_7_0_rev4_Ubuntu22_04}
if pgrep -x coppeliaSim >/dev/null; then echo 'CoppeliaSim abierto; ensayo cancelado.' >&2; exit 2; fi
mkdir -p "$here/ensayos_experimentales"
out=$(mktemp -d "$here/ensayos_experimentales/ensayo_$(date +%Y%m%d_%H%M%S)_XXXXXX")
printf 'REGISTROS=%s\n' "$out"
sha256sum "$here/carro_h03_experimental.lua" "$here/escena_h03_experimental.lua" > "$out/versiones.sha256"
export RA_ROBOT_SIM_ASSETS="$here/" RA_ROBOT_SIM_SALIDA="$out/" RA_CONTROL_EXPERIMENTAL="$here/carro_h03_experimental.lua"
cd "$simdir"
export PATH=/usr/bin:/bin:$PATH
set +e
timeout --signal=TERM --kill-after=5s 60s xvfb-run -a ./coppeliaSim.sh "-a$here/escena_h03_experimental.lua" -s120000 > "$out/coppelia.log" 2>&1
code=$?
set -e
printf 'codigo_proceso=%s\n' "$code" | tee "$out/resultado.txt"
printf 'Ensayo exploratorio: inspeccionar coppelia.log y CSV; proceso terminado no implica mision exitosa.\n'
