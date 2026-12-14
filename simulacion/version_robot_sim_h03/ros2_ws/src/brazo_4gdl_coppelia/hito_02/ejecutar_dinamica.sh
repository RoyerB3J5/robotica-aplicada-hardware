#!/usr/bin/env bash
set -euo pipefail
mode=${1:-}
case "$mode" in
    rueda|rueda_apoyada|brazo) ;;
    *) echo "Uso: bash ejecutar_dinamica.sh {rueda|rueda_apoyada|brazo} [--verificar]" >&2; exit 2 ;;
esac
if [[ $# -gt 2 || ( $# -eq 2 && $2 != --verificar ) ]]; then
    echo "La única opción adicional es --verificar" >&2
    exit 2
fi
here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
description=$(cd -- "$here/../../brazo_4gdl_description" && pwd)
simdir=${COPPELIASIM_DIR:-/home/royerbj/CoppeliaSim_Edu_V4_7_0_rev4_Ubuntu22_04}
out=$(mktemp -d "/tmp/ra_hito02_${mode}.XXXXXX")
if [[ $mode == rueda_apoyada ]]; then
    export RA_LIMITE=${RA_LIMITE:-0.0015} RA_CONTROL_CERO=${RA_CONTROL_CERO:-0}
    if [[ $RA_LIMITE != 0.0015 && $RA_LIMITE != 0.12 ]]; then
        echo "RA_LIMITE debe ser 0.0015 o 0.12 N·m" >&2; exit 2
    fi
    if [[ $RA_CONTROL_CERO != 0 && $RA_CONTROL_CERO != 1 ]]; then
        echo "RA_CONTROL_CERO debe ser 0 o 1" >&2; exit 2
    fi
else
    unset RA_LIMITE RA_CONTROL_CERO RA_CONTACTOS_DETALLE
fi
export RA_ENSAYO="$mode" RA_URDF_TMP="$out/modelo.urdf" RA_CONTROL="$here/control.lua"
export RA_CSV="$out/respuesta.csv" RA_VISUAL=0
/usr/bin/python3 "$here/generar_modelo.py" "$description" "$RA_URDF_TMP"
echo "Resultados: $out"
cd -- "$simdir"
export PATH=/usr/bin:/bin:$PATH

if [[ ${2:-} == --verificar ]]; then
    xvfb-run -a timeout --kill-after=5s 100s ./coppeliaSim.sh "-a$here/escena.lua" -s9200 -q >"$out/coppelia.log" 2>&1
    /usr/bin/python3 "$here/analizar.py" "$mode" "$RA_CSV"
else
    export RA_VISUAL=1
    echo "Pulsa Play en CoppeliaSim y observa ambos sentidos del movimiento."
    ./coppeliaSim.sh "-a$here/escena.lua"
    if [[ -s $RA_CSV ]]; then
        /usr/bin/python3 "$here/analizar.py" "$mode" "$RA_CSV"
    fi
fi
