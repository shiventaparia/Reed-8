#!/usr/bin/env bash
# Audit this frozen IHP stream in a fresh directory. No PDK edits or uploads.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
: "${PDK_DIR:?Set PDK_DIR to the ihp-sg13g2 directory}"
export PDK_DIR=$(realpath "$PDK_DIR")
export PDK=ihp-sg13g2 PDK_ROOT=$(dirname "$PDK_DIR")
test "$(git -C "$PDK_ROOT" rev-parse HEAD)" = c4b8b4e5e7a05f375cca3815d51b3a37721fbf5c
run=$(mktemp -d "${TMPDIR:-/tmp}/reed8-verify.XXXXXXXX")
echo "Working directory $run"
cd "$run"
mkdir io-audit
cp "$root/builds/die/io-audit/bonds.csv" io-audit/
cp "$root/builds/die/physical/feedback.txt" .
cp "$root/builds/die/reed8_die.gds" .
cp -r "$root/builds/die/netlist" .
REED8_ALL_CELLS=1 klayout -b -r "$root/scripts/gds_audit.py" -rd folder="$run"
pids=()
for g in sg13g2_IOPad*.gds; do
    (
        export CELL=${g%.gds}
        mkdir "$CELL"
        cd "$CELL"
        magic -dnull -noconsole -rcfile "$PDK_DIR/libs.tech/magic/ihp-sg13g2.magicrc" \
            "$root/scripts/taps.tcl" > magic.log 2>&1
        test -s taps.spice
    ) &
    pids+=("$!")
done
for pid in "${pids[@]}"; do wait "$pid"; done
python3 "$root/scripts/reconcile.py"
cp io-audit/obstructions.json evidence/
bash "$root/scripts/resistor_probe.sh"
mkdir evidence/klayout
cp probes/*.cir probes/resistors.json evidence/klayout/
klayout -b -zz -r "$PDK_DIR/libs.tech/klayout/tech/drc/rule_decks/antenna.drc" \
    -rd input="$run/reed8_die.gds" -rd topcell=reed8_die \
    -rd report="$run/evidence/antenna.lyrdb" > evidence/antenna.log 2>&1
python3 - <<'PY'
from xml.etree import ElementTree as ET
r = ET.parse('evidence/antenna.lyrdb').getroot()
if r.tag != 'report-database' or r.find('items') is None or r.findall('.//item'):
    raise SystemExit('Check post-fill antenna report')
print('Post-fill antenna check passed')
PY
echo "Evidence in $run/evidence. Engineering checks only."
if [[ "${1:-}" == "--stock" ]]; then
    # The deck can return exit code zero on a mismatch. Require a positive comparison.
    klayout -b -r "$PDK_DIR/libs.tech/klayout/tech/lvs/sg13g2.lvs" \
        -rd input="$run/reed8_die.gds" -rd schematic="$run/original.cir" \
        -rd topcell=reed8_die -rd report="$run/stock.lvsdb" \
        -rd target_netlist="$run/stock.cir" -rd thr=4 -rd run_mode=deep \
        > evidence/klayout/stock.log 2>&1
    gzip -nc stock.cir > evidence/klayout/stock.cir.gz
    grep -F 'Congratulations! Netlists match.' evidence/klayout/stock.log || {
        echo "Stock KLayout LVS failed. See $run/evidence/klayout/stock.log" >&2
        exit 1
    }
fi
