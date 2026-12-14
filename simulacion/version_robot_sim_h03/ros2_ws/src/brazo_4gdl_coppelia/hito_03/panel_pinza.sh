#!/usr/bin/env bash
set -euo pipefail
here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
export RA_PINZA_H03=1
exec bash "$here/../hito_02/base/panel/ejecutar.sh" "$@"