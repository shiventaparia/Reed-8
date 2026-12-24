# Reed-8 full-chip LVS review

**Hold fabrication.** This review concerns the [2 mm IHP SG13G2 die](builds/die/reed8_die.gds).
No mask geometry, RTL, powered netlist or installed PDK was changed. The original
LibreLane comparison and the independent KLayout comparison still fail.
The new Netgen result is a conditional match. The shuttle operator has
not approved these modeling choices.

| Check | Observation |
|---|---|
| [Original Magic and Netgen](builds/die/physical/gds-lvs/state.json) | 60 errors, with differences of 20 devices and 11 nets, four unmatched devices, two unmatched nets and 23 unmatched pins |
| [Reconciled Netgen](builds/die/physical/reconciled/devices.log) | Unique match, no reported property errors, 30 named circuit comparisons. Both top circuits have 575 reduced devices, 450 nets and 15 ideal electrical ports. |
| [Independent hard-metal extraction](builds/die/physical/reconciled/metal.json) | 16 distinct external conductors including both grounds. All 20 bond locations, 127,264 placed cells and 255,865 pin samples checked. |
| [Stock KLayout LVS](builds/die/physical/reconciled/klayout/stock.log) | Mismatch with the original SPICE models. All 16 external ports were extracted. Missing resistor recognition reproduced in isolation. |
| [Antenna after seal and fill](builds/die/physical/reconciled/antenna.lyrdb) | 31 categories, zero markers |
| [Abstract overlap feedback](builds/die/physical/reconciled/obstructions.json) | All 14,676 centers traced to named nets. The failed abstract check is retained. |

## What changed in the comparison

The [reference builder](scripts/reconcile.py) checks the stream, powered Verilog and
decompressed Magic extraction by SHA-256. It uses library pin order and checks
the connections for every instance, including the six intentionally unloaded
clock sinks. The [comparison record](builds/die/physical/reconciled/comparison.json)
identifies the library files, the reference digest and the exact dimensions used.
The original comparison counted several consequences of the same differences.

1. **Bond sites.** The powered netlist contains 20 single-terminal bond references.
   The GDS contains metal, vias and the openings. These cells add no transistor
   to the device extract. Each reference must match its named pad, actual metal
   group and geometry before leaving the device inventory. The hard-metal test
   uses no text-based net joins. [Geometry and groups](builds/die/physical/reconciled/gds.json)
   retain both supply bonds on each of the four supply nets.
2. **Grounds.** Each of the six I/O masters was taken from the actual die.
   With Magic `ngspice(lvs)`, both VSS and IOVSS have separate ports and
   individual `ptap1` paths to substrate in every master. The IHP CDL also
   specifies both taps. See the [input cell](builds/die/physical/reconciled/sg13g2_IOPadIn.spice)
   and [IHP discussion of the ground scheme](https://github.com/IHP-GmbH/IHP-Open-PDK/issues/1247).
   The archived full-die Magic `ngspice()` view treats these taps as ideal
   connections. For that comparison alone the generated reference maps IOVSS
   to VSS, reducing 16 physical ports to 15 electrical ports. This can hide
   a metal short if run alone. The separate metal audit requires distinct
   conductors and verifies all four rail pins at every pad. No resistance,
   noise isolation, latch-up or ESD performance is inferred. Magic pad
   extraction warnings are retained in the per-cell logs.
3. **Resistor bodies.** Two schematic subcircuits use a local `sub!` without
   exporting it. The generated reference explicitly connects that terminal
   through the parent cell to the common substrate. The I/O hierarchy is
   [flattened on both sides](scripts/io_flatten.tcl) for comparison across
   split internal pins. The PDK Netgen tolerances are unchanged.
4. **Clamp diodes.** The pinned [IHP SPICE](https://github.com/IHP-GmbH/IHP-Open-PDK/blob/c4b8b4e5e7a05f375cca3815d51b3a37721fbf5c/ihp-sg13g2/libs.ref/sg13g2_io/spice/sg13g2_io.spi)
   uses 0.64 × 0.48 µm for all three gate diodes. The reference reads
   the cell-specific dimensions directly from the [IHP CDL](https://github.com/IHP-GmbH/IHP-Open-PDK/blob/c4b8b4e5e7a05f375cca3815d51b3a37721fbf5c/ihp-sg13g2/libs.ref/sg13g2_io/cdl/sg13g2_io.cdl).
   N43N43D4R and P8N8D use 0.48 × 0.48 µm. N8N8D uses 0.78 × 0.78 µm.

Two negative controls change disposable reference copies. Netgen rejects a
[clock pad tied to reset](builds/die/physical/reconciled/miswire.log) and reports
[property errors](builds/die/physical/reconciled/property.log) when the P8N8D diode
length changes back to 0.64 µm.

## Independent resistor investigation

The [stock extract](builds/die/physical/reconciled/klayout/stock.cir.gz)
contains no `rppd` devices. In the input protection cell the core and pad
nodes collapse into `core|pad`. The [KLayout derivation](https://github.com/IHP-GmbH/IHP-Open-PDK/blob/c4b8b4e5e7a05f375cca3815d51b3a37721fbf5c/ihp-sg13g2/libs.tech/klayout/tech/lvs/rule_decks/res_derivations.lvs)
requires PolyRes 128/0. The [Magic import rules](https://github.com/IHP-GmbH/IHP-Open-PDK/blob/c4b8b4e5e7a05f375cca3815d51b3a37721fbf5c/ihp-sg13g2/libs.tech/magic/ihp-sg13g2-cifin.tech)
allow either the poly drawing or PolyRes.

The [cell test](scripts/resistor_probe.py) compared polygons on every layer
against the pinned pad library. [Both masters matched](builds/die/physical/reconciled/klayout/resistors.json).
Neither contains 128/0. On scratch cells only, adding 128/0 at the intersection
of layers 5, 111, 14 and 28 recovered [one 1 × 2 µm segment](builds/die/physical/reconciled/klayout/sg13g2_SecondaryProtection-diagnostic.cir)
and [26 segments of 1 × 20 µm](builds/die/physical/reconciled/klayout/sg13g2_RCClampResistor-diagnostic.cir).
This isolates one cause. Other model or connectivity differences may remain.
No modified cell is included as a fabrication input.

## Release decision

The abstract overlaps comprise 2,420 top-metal samples at bonds, 12,056
Metal6 and Via6 samples on the core supply rails, and 200 Metal3 and Via3
samples on five signal nets near the pad ring. A center sample cannot clear
a whole obstruction. The direct Magic GDS extraction had zero overlap markers.

Obtain the operator's accepted I/O library, resistor recognition and
substrate rules. Repeat the complete device comparison, resolve the abstract
obstructions and complete Magic DRC. Review package parasitics, fill-aware
timing, power integrity and pad protection with the provider. The [load sweep](RESULTS.md#timing-and-load-limits)
fails at 2.5 pF. The 2 pF case requires a compatible package and fixture.
For SCL the separate licensed PDK and physical build are still required.

[Reproduce these checks](BUILD.md#6-check-the-supplied-development-snapshot)
