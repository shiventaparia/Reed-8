# Reed-8 engineering results

**Release decision — hold.** The SCL design has no physical build. The
separate IHP 2 mm die has a real, sealed and filled GDS with open
verification findings. Do not submit either as a finished chip. No signoff,
fabrication, package test or measured silicon data is available.

## Deliverables and identity

| Item | Scope | Result |
|---|---|---|
| [Original CPU](rtl/reed8.v) | 8-bit, one serial adder, 16 instructions | Original RTL preserved |
| [SCL profile](build/profile/profile.json) | Public C1D 2 mm configuration | 24 passes, one warning, seven ideal pad tests |
| [IHP standalone macro](builds/ihp/artifacts/chip.gds) | 150 × 150 µm without pads | 24 required automated checks passed, manual review open |
| [IHP full-chip GDS](builds/die/reed8_die.gds) | 2,000 × 2,000 µm with pads, seal and fill | [Conditional Netgen match](LVS.md), independent device LVS failed |
| [Shared tile](Reed-8-TTIHP27a-overlay.zip) | Five files for the official Tiny Tapeout IHP template | Local RTL, generic gates and cocotb passed. Shuttle workflow pending |
| [EdgeWeave update](EdgeWeave/PARALLEL.md) | Concurrent UART and SPI using existing Build 15 | RTL and archived functional gates passed |

The supplied Git bundle verified and its sources matched the supplied CI
tree. The base revision is `20741725e86d7d3d899266e9db2e59db7bec286a`.
The CPU SHA-256 is
`0553cb3d3efa20700d21ecbc8e945dd5416b2050b322d7e985fb14fa1eb3473f`.
The new [wrapper](rtl/reed8_chip.v) adds a five-bit observation register
and a halt indicator. It brings state from 37 to 42 bits. The RAM and
program store are external. The [FPGA companion](host/reed8_host.v) and
[EdgeWeave controller example](bridge/README.md) are outside the die.

## Full chip first

Open the [GDS](builds/die/reed8_die.gds) in KLayout with the matching IHP
layer properties. Select `reed8_die`. The die measures 2 mm on both axes,
with the lower-left corner at zero. The [GDS audit](builds/die/io-audit/gds.json)
records the 1 nm database unit, hierarchy, seal, fill and physical pad centers.
The stream hash is
`7d8744e15be242cf7ff7ed76126ead254c5dc2a03df1417bef8045b5f30e1156`.

![Routed IHP design before adding seal and fill](builds/die/reed8_die.png)

The render is the earlier routed view for legibility. The delivered stream
comes from the KLayout fill stage. [Bond centers](builds/die/io-audit/bonds.csv)
are die coordinates. Six inputs and six outputs connect to twelve signal
pads. Two pads each serve VDD, VSS, IOVDD and IOVSS. The [pin audit](builds/die/io-audit/audit.json)
checks logical pad types, coverage, net names and physical placement.
There is no approved package pin assignment.

The run used LibreLane 3.0.19, chipflow 0.2.0.dev4 and IHP SG13G2 commit
`c4b8b4e5e7a05f375cca3815d51b3a37721fbf5c`. See [tool fingerprints](builds/die/doctor.json),
[input digests](builds/die/inputs.sha256), [configuration](ihp/config.yaml)
and [recorded step evidence](builds/die/checks.tar.gz). The initial seal
step lacked two PDK Python submodules. After initializing their pinned
revisions and verifying inputs, the run resumed at seal creation.
The original failure is in the logs. The launcher now checks the submodules.

### Checks and discrepancies

| Check | Recorded outcome |
|---|---|
| Detailed routing | 51, 6, 1 and finally 0 errors across four iterations. Zero disconnected pins in the [ODB report](builds/die/physical/odb-reportdisconnectedpins.log). |
| Before seal and fill | [Magic vs KLayout XOR](builds/die/physical/klayout-xor.log) reported zero differences. The [antenna checker](builds/die/physical/antenna-state.json) reported zero markers. |
| Filled GDS | [KLayout main DRC](builds/die/physical/drc.klayout.json) had zero reported violations with the configured deep deck, recommended rules excluded. [Density](builds/die/physical/klayout-density.log) passed. Metal1 through Metal5 ranged from 43.07% to 51.59%. |
| Geometric connectivity | [Extended KLayout audit](builds/die/physical/reconciled/metal.json) checked 127,264 placements and 255,865 pin samples across 377 named nets. Zero missing metal, unexpected splits or joins. |
| Post-fill antenna | [KLayout report](builds/die/physical/reconciled/antenna.lyrdb) has 31 rule categories and zero markers on the delivered stream. |
| Abstract extraction | [Netgen](builds/die/physical/lvs.netgen.rpt) uniquely matched the DEF/LEF-derived SPICE against the powered netlist, with library internals black-boxed. The [separate overlap gate](builds/die/physical/lvs-state.json) failed with 14,676 markers. |
| Original direct comparison | **Failed** with [60 LVS errors](builds/die/physical/gds-lvs/state.json). This extraction had zero illegal overlap markers. See [raw comparison](builds/die/physical/gds-lvs/lvs.netgen.rpt). |
| Reconciled device comparison | [Unique Netgen match](builds/die/physical/reconciled/devices.log), 575 reduced devices and 450 nets. [Model assumptions and fault injections](LVS.md) apply. |
| Independent KLayout device LVS | [Failed](builds/die/physical/reconciled/klayout/stock.log). The deck misses resistors in unmodified IHP pad cells. |
| Full Magic GDS DRC | Still running after more than two hours at snapshot time. No passing result claimed. |
| Power and packaging | OpenROAD recorded zero core VDD/VSS grid violations. Source locations and measured activity are unavailable. IR-drop and power estimates are diagnostic only. |

The metal audit uses all seven drawn metal levels and six via levels,
without joining by name. It checks all 20 bond centers and samples one
available LEF location per connected terminal. The [first audit](builds/die/io-audit/metal.json)
omitted core fillers and decaps. The extended audit includes them. Both
omit substrate conduction, contacts below Metal1, transistor properties
and detailed ESD operation. The metal result
cannot clear a transistor-level discrepancy.

The two independent checks used the same density checkpoint as the primary
run. KLayout ran from `KLayout.DRC` through `Checker.KLayoutDRC`, excluding
only the pending Magic checker from this independent branch. The comparison
ran from `Magic.SpiceExtraction` through `Checker.LVS`. The primary flow
keeps the overlap check enabled. All 14,676 [overlap markers](builds/die/physical/feedback.txt)
involve obstruction layers against metal or vias. The
[IHP template](https://github.com/IHP-GmbH/ihp-sg13-librelane-template/blob/a7c0d22970787d7a250992b6cd4cee65a8ad356a/config.yaml)
disables this checker. This handoff records the failure for review.

A second comparison changed only `MAGIC_EXT_USE_GDS` to true, using
[the sealed and filled GDS configuration](builds/die/physical/gds-lvs/config-gds.yaml).
The tool reports a device count difference of 20, net count difference of
11, four unmatched devices, two unmatched nets and 23 unmatched pins.
The 20 physical bond references have no matching element in the extracted
device inventory. There are also RC clamp resistor diagnostics and warnings
about core and I/O ground. **Review ground connectivity before powering or
releasing any hardware.** [The isolated input-pad test](scripts/io_cell.tcl)
reproduced the [same ground warning](builds/die/physical/gds-lvs/isolated/verify.log)
on the untouched IHP library alone. The [follow-up study](LVS.md) checks
the two metal rails separately and models a shared substrate only for the
new device reference. Provider acceptance and repeat verification remain open.

### Timing and load limits

The [SDC](ihp/die.sdc) specifies a 1 MHz host clock, 0.25 ns uncertainty,
a nominal 300 ns sample offset and 2 pF per output. The routed design uses
16 mA output cells. The [three-corner STA report](builds/die/summary.rpt)
uses nominal extracted interconnect. Slacks are in ns.

| Corner | Setup | Hold | Slew and capacitance violations |
|---|---:|---:|---:|
| Fast, 1.32 V core, −40 °C | +246.6667 | +0.1390 | 0 |
| Typical, 1.20 V, 25 °C | +245.0658 | +0.3373 | 0 |
| Slow, 1.08 V, 125 °C | +242.1481 | +0.6894 | 0 |

The earlier 30 mA runs recorded six slew and six capacitance violations at
[5 pF](build/stress/30ma-5pf/summary.rpt), and six slew violations at
[2 pF](build/stress/30ma-2pf/summary.rpt). A new route with 16 mA pads
passed at 2 pF. In the [slow load sweep](builds/die/loads/slow_1p08V_125C.log)
the first failing tested point is 2.5 pF. All six outputs violate both
limits there. The library's slow maximum capacitance is 2.09528 pF.
An ordinary probe or board may exceed the budget. Confirm the complete
fixture load. The design has no measured frequency rating.

The physical pad terminals use inout declarations. Raw STA warns about
reverse-direction paths. A [separate timing view](scripts/die_io.py) uses
the directions inferred from the six input and six output cells. It leaves
the physical netlist intact. All 22 functional minimum and maximum data
paths per corner had positive slack. [The fast report](builds/die/io-audit/fast_1p32V_m40C.log)
still lists 18 unannotated drivers, comprising 12 external pad connections
and six unloaded dummy clock sinks. Some physical-only cells lack Liberty
timing arcs. Repeat STA after package modeling and fill-aware extraction
with accepted corners. No independent RC correlation has been performed.

[The functional netlist replays](builds/die/simulation/result.json)
passed seven tests each without SDF and with minimum, typical and maximum
SDF. The probe observed minimum delays of 0, 1,437, 2,250 and 4,018 ps.
Icarus compatibility copies normalize conditions and omit 30 literal
zero-delay external pad interconnects per corner. Original SDF is retained
in [the timing records](builds/die/sta). All nonzero interconnect and pad
I/O paths were kept. Icarus ignored 42 TIMINGCHECK constructs per corner.
Setup and hold rely on STA. This is digital simulation.

## Logic, macro and shuttle evidence

- [Regression log](build/regression.log) includes 540,027 edge checks each
  at RTL and generic gate level, 17,272 completed instructions, 64 seeded
  programs, 262,144 isolated arithmetic cases, reset interruptions, all
  256 sum inputs on the FPGA companion, write cancellation and input sampling.
- [Formal log](build/formal.log) records two Yosys SAT successes. The first
  checks synchronous reset. The second checks one arbitrary instruction
  over 37 time steps from an assumed FETCH boundary, including phase,
  transfers and final architectural state. It does not prove an unbounded
  software program or physical timing.
- The [padless IHP macro](builds/ihp/result.json) completed all eight stages
  with exit code zero. All 24 required checks passed, including DRC, LVS,
  timing, all 391 routed nets extracted and SDF tests. Its signoff flag
  remains false. [Full run](builds/ihp/full-run.tar.gz) includes stage evidence
  and immutable inputs. This success applies only to that macro.
- [SCL.md](SCL.md) records the 16-slot proposal, external 20 pF assumption,
  unmodeled pad delay warning and required process access. Public profile
  validation cannot determine physical fit or foundry acceptance.
- [Shared-tile tests](build/tile.log) passed all seven cases both at RTL and
  after generic synthesis. [Cocotb](build/cocotb.log) ran three complete
  programs with inputs 0, 5 and 23. Verilator lint passed. The remote
  workflow, placement, capacity and actual shuttle precheck are pending.

## EdgeWeave competition work

The local [source update](EdgeWeave-competition.zip) is based on
[public revision c61ae5e](https://github.com/shiventaparia/EdgeWeave/commit/c61ae5e749d642d4bfcb5dc691f6c04599b163de).
[The patch](EdgeWeave-parallel.patch) applies to that tree. Review it with
`git apply --check` in a clean checkout. No ASIC RTL, placement file, FPGA
source or published workflow was changed. The archived [Build 15 package](build/edge/edgeweave-build15.zip)
and [ten prechecks](build/edge/precheck-build15.zip) are historical
artifacts from [run 49983244782](https://github.com/shiventaparia/EdgeWeave/actions/runs/49983244782).
The GDS and netlist hashes match the published build. The routed setup
slack was zero. No additional physical margin or new hardening is claimed.

The new [single-stream scheduler](EdgeWeave/parallel_bus.py) runs UART TX
and SPI together. The [local regression](build/edge/regression.log) passed
22 Python tests and the protocol suite including 32,768 I²C encodings.
Both RTL and the [routed build 15 functional netlist](build/edge/routed-final.log)
passed all 256 return values and 32 prefix faults, followed by clean recovery.
A one-tick firmware error was caught at tick 104 on RTL. See the
[waveform](build/edge/timing.vcd), [program](build/edge/parallel.ew) and
[host nibbles](build/edge/load.txt). The [eight-lane integration](bridge/README.md)
also runs the two designs together as separate devices.

[Reproduction](BUILD.md) · [Operating guide](BRINGUP.md) · [Where to submit](SUBMIT.md)
