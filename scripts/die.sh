#!/usr/bin/env bash
# Launch a new isolated LibreLane Chip run. No PDK download or submission.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
: "${CHIPFLOW_TOOLCHAIN:?Source the open chipflow env.sh first}"
: "${IHP_TEMPLATE:?Set IHP_TEMPLATE to the pinned IHP template checkout}"
test "$(git -C "$IHP_TEMPLATE" rev-parse HEAD)" = a7c0d22970787d7a250992b6cd4cee65a8ad356a
git -C "$IHP_TEMPLATE" diff --quiet HEAD -- ip/sg13g2_bondpad_70x70_novias
PDK_ROOT=$(python3 -c 'import os,tomllib;print(tomllib.load(open(os.environ["CHIPFLOW_TOOLCHAIN"],"rb"))["pdk"]["root"])')
test "$(git -C "$PDK_ROOT" rev-parse HEAD)" = c4b8b4e5e7a05f375cca3815d51b3a37721fbf5c
for module in pycell4klayout-api pypreprocessor; do
    path=ihp-sg13g2/libs.tech/klayout/python/$module
    if [ "$(git -C "$PDK_ROOT/$path" rev-parse HEAD)" != "$(git -C "$PDK_ROOT" rev-parse HEAD:"$path")" ]; then
        echo "Missing or incorrect PDK submodule $path. See BUILD.md." >&2
        exit 2
    fi
done
base="${DIE_RUN_ROOT:-$root/builds/die}"
mkdir -p "$base"
run=$(mktemp -d "$base/reed8.XXXXXXXX")
echo "Run directory $run"
cp -r "$root/rtl" "$run/"
cp "$root"/ihp/{reed8_die.v,config.yaml,die.sdc} "$run/"
cp -r "$IHP_TEMPLATE/ip/sg13g2_bondpad_70x70_novias" "$run/bondpad"
cd "$run"
sha256sum rtl/*.v reed8_die.v config.yaml die.sdc bondpad/{gds,lef}/* > inputs.sha256
chipflow doctor --toolchain "$CHIPFLOW_TOOLCHAIN" --pdk ihp-sg13g2 > doctor.json
python3 - <<'PY'
import os, subprocess, tomllib
from pathlib import Path
tc = tomllib.loads(Path(os.environ['CHIPFLOW_TOOLCHAIN']).read_text())
assert tc['pdk']['commit'] == 'c4b8b4e5e7a05f375cca3815d51b3a37721fbf5c'
env = os.environ.copy()
for key, paths in tc['environment'].items():
    env[key.upper()] = os.pathsep.join(paths)
cmd = [tc['librelane']['executable'], '--manual-pdk', '--pdk-root', tc['pdk']['root'],
       '--pdk', 'ihp-sg13g2', '--run-tag', 'die', '--jobs', '4', 'config.yaml']
with open('flow.log', 'w') as log:
    raise SystemExit(subprocess.call(cmd, env=env, stdout=log, stderr=subprocess.STDOUT))
PY
