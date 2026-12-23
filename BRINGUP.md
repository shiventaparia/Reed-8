# Running Reed-8 with external memory

The CPU expects a host to provide both program and data. It cannot boot from
unconnected pins or directly from an SPI flash. [host/reed8_host.v](host/reed8_host.v)
is a synthesizable companion for an external FPGA. It is excluded from the
chip's area and layout. [tests/host_tb.sv](tests/host_tb.sv) demonstrates the
complete loader and interface.

## First program

1. Run `make host`. The assembler produces [sum.hex](build/sum.hex), one
   12-bit word per instruction. The testbench loads all 13 words using
   the FPGA loader. Only executed addresses need valid words.
2. Supply a synchronous 10 MHz host clock and assert `host_reset` for at
   least one host clock. During reset, set `load_rom` high with the desired
   byte address and 12-bit word for one host edge per word. RAM writes use
   `load_ram`, addresses 0–254 and the low byte of the load word. Initialize
   any RAM location before its first read. The example initializes its own data.
3. Set both write enables low, apply the input byte to `port_in`, then release
   host reset. The host produces a reset edge on the CPU and a 1 MHz clock.
   Wire `chip_clk`, `chip_reset`, `rx`, `tx` and `phase[2:0]` to their
   namesakes. Keep all three diagnostic inputs low during normal use.
4. Capture `port_out` on the host's one-cycle `port_valid` pulse. The expected
   result for N is N(N+1)/2 modulo 256 after 220 + 228N CPU clocks to HALT,
   excluding reset. For 5, expect 15 and 1,360 clocks. For 255, expect 128
   and 58,360 clocks. The output event precedes HALT by 20 clocks.
5. To restart, assert host reset. This clears host transaction state, cancels
   an incomplete write and preserves prior ROM and RAM contents. The host
   samples `port_in` at the start of a READ from FF, so further changes in
   that byte time do not mix bits. Writes to FF never alter the input.

Use the exact [wire protocol](README.md#wire-protocol) for a different host.
The FPGA implementation needs real clock and pin constraints, compatible
logic levels and a package-specific board design before hardware use.
It has been simulated and checked with Yosys. There is no FPGA bitstream
or package assignment for an unspecified board.

For the IHP die, the current static timing model budgets **2 pF per output**.
At 2.5 pF all six outputs violate the slow-corner capacitance and transition
limits. Include the package, connector, trace, receiver and probe in the
load estimate. Slowing the clock alone does not resolve those limits.
Confirm the actual fixture before ordering parts.

## Observability

| Condition at rising edge | Snapshot action |
|---|---|
| reset = 1 | Clear to zero |
| reset = 0 and diag_capture = 1 | Capture the pre-edge values of RX, TX and phase |
| Only diag_shift = 1 | Shift right with diag_in entering bit 4 |
| Neither control active | Hold |

Read `diag_out` before each shift. The five bits are phase[0], phase[1],
phase[2], TX and RX. Capture has priority over shift. CPU execution proceeds
regardless of the diagnostic controls. The `halted` output is a combinational
decode of STOP. Sample it after propagation has settled. This is a small
observation register, with no JTAG controller or internal scan coverage claim.

## Pin-level acceptance test

[tests/pins_tb.v](tests/pins_tb.v) is the black-box reference. Sample outputs
300 ns after rising, change data on falling, and consume one field bit at
the next rising edge. Check reset and initial flags, carry and borrow, logic
and branches, RAM and FF access, PC wrap and HALT, abort/restart, and the
diagnostic register. A mismatch reports the edge and bit. For hardware,
start with a slow clock only after electrical checks and package approval.
Record the supply conditions, fixture capacitance, temperature and measured
setup/hold margins separately from simulation results.
