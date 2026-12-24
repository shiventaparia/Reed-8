# Building and checking Reed-8

Use a new working directory for each comparison. Preserve the supplied
reports and archive before regenerating any files. The public Git snapshot
includes selected evidence under `build/` and `builds/`. New build files
are ignored by default. Machine-specific user paths were replaced with
relative project paths in public logs and structure checks. The GDS and test results describe
one build. Tool versions, placement and time stamps can change subsequent
streams.

## 1. Logic without a PDK

Use Linux or WSL2, GNU Make, Python 3.11+, Icarus Verilog with vvp, and
Yosys with ABC and SAT. Run in the directory containing the Makefile.
The open environment in step 2 also supplies the HDL tools.

```sh
make all formal
make demo INPUT=5 TRACE=+trace
make demo INPUT=255
```

The first command checks the reference model, RTL, generic gates, arithmetic,
package-facing pins, external host and two bounded SAT properties. Look for
two `SAT proof finished` success messages and the terminal PASS lines.
[BRINGUP.md](BRINGUP.md) explains the program and clock counts. The CI
workflow is a logic regression. Running the local tests does not trigger CI.

## 2. Pinned open tools and PDK-free SCL preview

Use an x86-64 Linux filesystem with Git, GNU Make, Bash and Nix with flakes.
Use a path without whitespace. Allow several GB of disk for the tools and
runs. Full-chip fill and verification can use more than 12 GiB of physical
memory plus swap. Keep builds outside a synchronized directory. The
[open environment script](https://github.com/noslacklabs/tapeout-automation/blob/043c29aeab4cf42b6bdf7b746d7e78146f86f1a7/scripts/setup-open-toolchain.sh)
installs the open toolchain into a separate prefix. It needs network access.

```bash
set -eu
work="$HOME/reed8-tools"
mkdir -p "$work"
git clone https://github.com/noslacklabs/tapeout-automation.git "$work/engine"
git -C "$work/engine" checkout --detach 043c29aeab4cf42b6bdf7b746d7e78146f86f1a7
prefix="$work/open"
bash "$work/engine/scripts/setup-open-toolchain.sh" "$prefix"
export PATH="$prefix/tools/bin:$PATH"
source "$prefix/env.sh"
chipflow doctor --toolchain "$CHIPFLOW_TOOLCHAIN" --pdk ihp-sg13g2
make all formal profile
chipflow validate ihp.toml --structure-only
```

[The profile test](scripts/profile_check.py) reads the C1D public profile
and checks the chip configuration, elaborated design, pad plan, generated
constraints and an idealized wrapper. It removes only disconnected Yosys
`$scopeinfo` metadata in the in-memory model. See
[build/profile](build/profile/profile.json). This path does not load any
SCL process data. Its scripts use chipflow internals at the specified revision.

## 3. IHP open macro

```bash
chipflow validate ihp.toml
chipflow build ihp.toml
```

Read the new run under `builds/ihp/`, especially `result.json`. The
150 µm macro has no bond ring. Its 0.020 pF load models a local connection.
The included [macro run](builds/ihp/full-run.tar.gz) contains the original
per-stage evidence. Use the top-level archive for the complete project.

## 4. IHP full chip

The [IHP full-chip guide](https://ihp-open-pdk-docs.readthedocs.io/en/latest/digital/librelane_full_chip.html)
and [IHP template](https://github.com/IHP-GmbH/ihp-sg13-librelane-template/tree/a7c0d22970787d7a250992b6cd4cee65a8ad356a)
supply the method and the bondpad IP. Initialize the two submodules used by
the seal-ring generator even when the base PDK already passes doctor.

```bash
pdk="$prefix/pdks/ihp-sg13g2-c4b8b4e5e7a0"
export PDK_DIR="$pdk/ihp-sg13g2"
git -C "$pdk" submodule update --init --depth 1 -- \
    ihp-sg13g2/libs.tech/klayout/python/pycell4klayout-api \
    ihp-sg13g2/libs.tech/klayout/python/pypreprocessor
export IHP_TEMPLATE="$work/ihp-template"
git clone https://github.com/IHP-GmbH/ihp-sg13-librelane-template.git "$IHP_TEMPLATE"
git -C "$IHP_TEMPLATE" checkout --detach a7c0d22970787d7a250992b6cd4cee65a8ad356a
export DIE_RUN_ROOT="$work/die-runs"
bash scripts/die.sh
```

Record the printed run directory. The launcher checks the pinned PDK and
template, copies the input files, hashes them, calls doctor and runs the
LibreLane Chip flow. Check `flow.log` and individual step reports, including
any deferred failures. After route and post-route STA are present, run
the following from the project root, replacing the example run variable.

```bash
run="$DIE_RUN_ROOT/reed8.XXXXXXXX"
python3 scripts/die_sim.py "$run"
bash scripts/sweep.sh "$run"
```

Check the new `simulation-*/result.json`, `io-audit/` and `loads/`.
The load sweep intentionally crosses the output limits. A zero script
exit for this sweep does not imply that every tested load passed.
Never substitute one run's netlist, SDF, pin map or metrics for another's.
The packaged results use a compact directory structure. Original absolute
paths in tool logs refer to the build environment.

## 5. Licensed SCL build

Start from a clean source copy in storage authorized for the kit. See
[SCL.md](SCL.md) and the [pinned runtime instructions](https://github.com/noslacklabs/tapeout-automation/blob/043c29aeab4cf42b6bdf7b746d7e78146f86f1a7/toolchains/README.md).
Use the approved local toolchain file with the required paths and hashes
for the licensed PDK and checker. The reference targets WSL Ubuntu 24.04
x86-64 with Yosys 0.33 for synthesis. The IHP toolchain cannot supply these
inputs. In the qualified environment, set `SCL_TOOLCHAIN` to the absolute
path of the local SCL toolchain TOML and run the following.

```bash
bash scripts/scl.sh
```

This entry point first checks structure, runs doctor with probes, validates
the project and starts a development build. It does not submit anything.
Check the generated reports in `builds/scl/` and follow the approval gates
in [SCL.md](SCL.md). Never promote the placeholder ID to a release.

## 6. Check the supplied development snapshot

Use `python scripts/verify_physical.py` for the offline evidence checks
that run in CI. For the [device comparison and fault tests](LVS.md), use the
Linux tools and exported `PDK_DIR` from step 4. Run from the project root.

```bash
bash scripts/recheck_die.sh --stock
```

The script prints a fresh temporary directory. It reruns the metal and pad
extractions, checks the archived full-chip Magic SPICE, builds both references,
runs Netgen and both fault injections, probes the resistor cells and checks
post-fill antenna. The final independent stock KLayout LVS is expected to
exit the script with a failure at this revision. Inspect the new `stock.lvsdb`
in KLayout. Omitting `--stock` runs just the preceding engineering checks.
Neither command runs the long full-chip Magic DRC. Only the pinned stream
and its corresponding archived extraction are accepted by these scripts.

After unpacking, `sha256sum -c SHA256SUMS` checks every packaged file.
`python scripts/package.py` verifies the source, macro run, principal die
results, known discrepancies and shared-tile overlay as a snapshot.
This script deliberately keeps the recorded failures visible. Avoid using
it to evaluate a new design revision with different expected results.

With the matching open environment from step 4, run
`klayout -b -r scripts/gds_audit.py -rd folder=builds/die` to recheck
the supplied GDS, DEF and powered netlist. Set `PDK_DIR` as above for
the individual terminal checks. For the independent ground-label test
use a fresh directory with the original cell library.

```bash
project="$PWD"
(
    cd "$(mktemp -d)"
    magic -dnull -noconsole -rcfile "$PDK_DIR/libs.tech/magic/ihp-sg13g2.magicrc" \
        "$project/scripts/io_cell.tcl"
    grep 'equiv "iovss" "vss"' sg13g2_IOPadIn.ext
)
```

Use `make tile` to regenerate the five-file Tiny Tapeout template overlay
and run both pin tests. The separate [EdgeWeave experiment](EdgeWeave/PARALLEL.md)
and [two-chip demo](bridge/README.md) use Icarus. The archived routed
EdgeWeave model requires the identified model files and netlist.
