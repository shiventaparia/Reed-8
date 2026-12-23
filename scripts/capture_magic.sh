#!/usr/bin/env bash
# Record progress from a live LibreLane run outside the frozen handoff.
set -eu
run=$1
out=$2
pid=$3
mkdir -p "$out"
cd "$run"
stage=$(find runs/die -mindepth 1 -maxdepth 1 -type d -name '*-magic-drc' | sort | tail -1)
test -n "$stage"
save_status() {
    {
        date -u
        echo "$1"
        echo "Run $run"
        tail -n 8 flow.log
    } > "$out/current.tmp"
    mv "$out/current.tmp" "$out/status.txt"
}
while [ -d "/proc/$pid" ] && [ ! -f "$stage/state_out.json" ]; do
    save_status 'Magic DRC has not returned a result.'
    sleep 60
done
if [ -s "$stage/state_out.json" ]; then
    cp "$stage/state_out.json" "$out/magic-drc-state.json"
    cp -r "$stage/reports" "$out/"
    cp "$stage/magic-drc.log" "$out/"
    save_status 'Magic returned. Check the report and metrics before interpreting the result.'
else
    save_status 'Run ended without a completed Magic DRC state. Inspect flow.log.'
fi
cp flow.log "$out/flow.log"
