#!/usr/bin/env bash
# Standalone cell experiments, never writes into the layout or the PDK.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
: "${PDK_DIR:?Set PDK_DIR to the ihp-sg13g2 directory}"
export PDK_DIR=$(realpath "$PDK_DIR")
L="$PDK_DIR/libs.tech/klayout/tech/lvs"
mkdir probes
cd probes
klayout -b -r "$root/scripts/resistor_probe.py" -rd folder="$root/builds/die"
for t in sg13g2_SecondaryProtection sg13g2_RCClampResistor;do
 for which in original diagnostic;do
   name=$t-$which
   klayout -b -r "$L/sg13g2.lvs" -rd input="$PWD/$name.gds" -rd topcell="$t" -rd report="$PWD/$name.lvsdb" -rd target_netlist="$PWD/$name.cir" -rd net_only=true -rd run_mode=deep >"$name.log" 2>&1 || { tail -5 "$name.log"|cut -c1-130;exit 1; }
   echo "$name";grep -ic 'rppd' "$name.cir" || true

 done
done
cat resistors.json
python3 - <<'PY'
from pathlib import Path
import json
for cell,entry in json.loads(Path("resistors.json").read_text()).items():
    before = Path(cell+'-original.cir').read_text()
    after = Path(cell+'-diagnostic.cir').read_text()
    n = entry['expected_segments']
    expected = "rppd w=1u l=" + ("2" if n == 1 else "20") + "u"
    if 'rppd' in before or after.count(expected)!=n:
        raise RuntimeError(cell)
PY
