#!/usr/bin/env bash
set -euo pipefail
here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
source "$here/supervisar_panel_adaptador.sh"
sleep 5 & panel=$!
(sleep 0.2; exit 2) & adaptador=$!
if vigilar_panel_adaptador "$panel" "$adaptador"; then kill "$panel" 2>/dev/null || true; exit 1; fi
kill "$panel" 2>/dev/null || true; wait "$panel" 2>/dev/null || true
(sleep 0.2; exit 0) & panel=$!
sleep 5 & adaptador=$!
if ! vigilar_panel_adaptador "$panel" "$adaptador"; then kill "$adaptador" 2>/dev/null || true; exit 1; fi
kill "$adaptador" 2>/dev/null || true; wait "$adaptador" 2>/dev/null || true
echo 'OK: salida del adaptador detectada y cierre normal del panel'
