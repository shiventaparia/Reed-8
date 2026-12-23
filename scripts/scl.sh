#!/usr/bin/env bash
# Invoke only in a storage location approved for the SCL kit and derived data.
set -euo pipefail
cd "$(dirname "$0")/.."
chipflow validate chip.toml --structure-only
: "${SCL_TOOLCHAIN:?Set SCL_TOOLCHAIN to the authorized local SCL toolchain TOML}"
test -f "$SCL_TOOLCHAIN"
chipflow doctor --toolchain "$SCL_TOOLCHAIN" --probe --run-root builds/probes
chipflow validate chip.toml --toolchain "$SCL_TOOLCHAIN"
chipflow build chip.toml --toolchain "$SCL_TOOLCHAIN"
