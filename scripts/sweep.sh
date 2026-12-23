#!/usr/bin/env bash
set -euo pipefail
scripts=$(cd "$(dirname "$0")" && pwd)
python3 "$scripts/die_io.py" "$1"
cd "$1"
mkdir -p loads
for pair in fast_1p32V_m40C:fast_1p32V_3p6V_m40C typ_1p20V_25C:typ_1p2V_3p3V_25C slow_1p08V_125C:slow_1p08V_3p0V_125C; do
    export CORNER=${pair%:*} IO_CORNER=${pair#*:}
    sta -exit -no_splash "$scripts/load_sweep.tcl" > "loads/$CORNER.log" 2>&1
    sta -exit -no_splash "$scripts/directional.tcl" > "io-audit/$CORNER.log" 2>&1
    if grep -E '^(Error|Warning:)|VIOLATED|No paths found' "io-audit/$CORNER.log"; then
        echo "Review directional timing for $CORNER" >&2
        exit 1
    fi
done
