#!/usr/bin/env bash
set -euo pipefail
pose=${1:-toma}
case "$pose" in viaje|aproximacion|toma|entrega) ;; *) echo 'Uso: bash visualizar.sh {viaje|aproximacion|toma|entrega}' >&2; exit 2;; esac
here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
hito02=$(cd -- "$here/../hito_02" && pwd)
description=$(cd -- "$here/../../brazo_4gdl_description" && pwd)
simdir=${COPPELIASIM_DIR:-/home/royerbj/CoppeliaSim_Edu_V4_7_0_rev4_Ubuntu22_04}
if pgrep -x coppeliaSim >/dev/null; then echo 'Cierra la instancia actual de CoppeliaSim antes de abrir este banco.' >&2; exit 2; fi
set +u
source /opt/ros/humble/setup.bash
set -u
out=$(mktemp -d /tmp/ra_hito03_geometria.XXXXXX)
export RA_URDF_TMP="$out/modelo.urdf" RA_POSE="$pose"
/usr/bin/python3 "$hito02/generar_modelo.py" "$description" "$RA_URDF_TMP"
echo "Pose: $pose. Registros: $out. Pulsa Play; cierra la ventana para terminar."
cd "$simdir"
export PATH=/usr/bin:/bin:$PATH
./coppeliaSim.sh "-a$here/escena_geometrica.lua" 2>&1 | tee "$out/coppelia.log"
