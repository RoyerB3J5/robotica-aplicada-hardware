#!/usr/bin/env bash
set -euo pipefail
here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
case "${1:-A}" in
    A) export RA_PINZA_INICIO_B=0 ;;
    B) export RA_PINZA_INICIO_B=1 ;;
    *) echo 'Uso: bash ejecutar_pinza.sh [A|B]' >&2; exit 2 ;;
esac
if [[ $# -gt 1 ]]; then echo 'Uso: bash ejecutar_pinza.sh [A|B]' >&2; exit 2; fi
export RA_PINZA_H03=1
exec bash "$here/../hito_02/base/ejecutar.sh" --visual