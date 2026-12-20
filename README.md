# Reed-8 | Bit-serial CPU lab

An original 8-bit accumulator machine targeting a future 2 × 2 mm **whole die**.
This is verified generic logic. Physical fit, timing, signoff, fabrication and
silicon performance remain open. See [SCL port notes](SCL.md).

## First run

Use GNU Make, Python 3.10+, Icarus Verilog with vvp, and Yosys with ABC.
On Debian with the packages installed (make, python3, iverilog, yosys) run
from the unpacked project directory.

    make demo INPUT=5 TRACE=+trace
    make all

Expect output 15 after 1360 rising edges excluding reset. Open build/demo.vcd
in GTKWave and inspect phase, dut.bitno, dut.a, dut.ripple and dut.c.
Try INPUT=255 for 128 after 58360 clocks. The test host supplies external
memory, reads a constant input byte at FF and captures writes to FF.
The example adds N + (N-1) + ... + 1 modulo 256. RAM[0] holds the
counter and RAM[1] the subtotal. Zero exits before decrementing.

For a pip-based synthesis alternative, install yowasp-yosys==0.72.0.0.post1310
in a virtual environment and run `make all YOSYS=yowasp-yosys`.
The baseline used this option with Python 3.12.16 and Icarus 13.0.

## Architecture

    Serial RX ---> opcode / operand shifts --> bit selector
                        |                         |
                        |                  one full adder <--> ripple
                        |                         |
                        +--> PC shift / A shift <-+--- logic or load
                                 |
                       TX selects PC, address or A bit 0

Study rtl/reed8.v first. A, PC and arg each shift right with the new bit
entering bit 7. Over eight clocks the first result bit arrives at bit 0.
For FF + 01 the first step emits 0 and holds ripple=1. Each remaining
1 + 0 + carry emits another 0 and propagates 1. On step eight A=00,
C=1 and Z=1. C survives fetch because ripple is separate. Z accumulates
whether every result bit so far was zero. Flags and rotating registers are
architecturally meaningful only at instruction boundaries.

The fetch phase simultaneously transmits the old PC and shifts in PC+1,
using the same sum and cout wires with y=0 and initial carry 1. Taken
branches serially replace PC. The only parallel increment in the RTL
advances a three-bit phase counter. There is no on-chip RAM, ROM, stack,
interrupt controller or external wait-state input.

## Wire protocol

Seven logical signals including the clock. Host drives clk, synchronous
active-high reset and rx. CPU drives tx and phase[2:0]. Sample on rising
edges. Assert reset across at least one rising edge, discard partial host
transactions and start the first fetch on the first released edge.
Reset clears PC, A and C, sets Z and leaves external storage to the host.
Every field transfers least significant bit first. Count from zero on each
phase change. Drive unused RX low. Unused TX is zero.

| Phase | Clocks | Action |
|---|---:|---|
| 0 FETCH | 8 | TX instruction address, PC wraps FF to 00 |
| 1 OPCODE | 4 | RX opcode from addressed word |
| 2 ARG | 8 | RX operand even for HALT and NOP |
| 3 EXEC | 8 | Internal arithmetic, logic, branch or NOP |
| 4 ADDR | 8 | TX data address |
| 5 READ | 8 | RX memory or input byte |
| 6 WRITE | 8 | TX accumulator, host commits after final bit |
| 7 STOP | until reset | Idle |

All instructions begin 0 → 1 → 2. Ordinary operations continue to 3
(28 clocks total), memory operations to 4 then 5 or 6 (36), HALT to 7
(20). The host must supply the first response bit by the next rising edge
after the last address bit. A host-generated clock can pause between edges.
Use a synchronous companion FPGA or equivalent external controller.
This is a custom interface, incompatible with direct SPI flash connections.

## Encoding

256 independent program words, each [11:8] opcode and [7:0] unsigned b.
Data space has 255 RAM bytes and one port in the example host.
Branches use absolute instruction indices. Every A update sets Z for zero.
Only arithmetic replaces C. Loads, logic and control preserve C. Stores,
branches, NOP and HALT preserve A and Z. PC increments even on HALT.

| Hex | Assembly | Effect |
|---|---|---|
| 0 | LDI b | A ← b |
| 1 | ADD b | A ← A+b, C ← overflow past 255 |
| 2 | ADC b | A ← A+b+C, C ← overflow past 255 |
| 3 | SUB b | A ← A−b, C ← old A ≥ b |
| 4 / 5 | ANDI b / XORI b | bitwise AND / XOR with b |
| 6 / 7 | LD b / ST b | read into A / write A at b |
| 8 / 9 | JMP b / JZ b | jump always / if Z |
| A / B | JC b / HALT | jump if C / stop until reset |
| C | ADDM b | add data at b, same flags as ADD |
| D | ORI b | bitwise OR with b |
| E / F | JNZ b / NOP | jump if Z clear / no operation |

Run `python3 reed.py examples/sum.asm` for one three-digit hex word per
line. Use uppercase mnemonics, decimal or 0x literals, labels and semicolon
comments. The demo host is sized for this 13-word program. Adjust its ROM
bounds and expected result when substituting your own program.

## Evidence and limits

* make test runs tests/vectors.py with the byte-level Machine in reed.py.
  tests/check.sv checks phase and TX every nonreset edge plus PC, A, C, Z
  at retirement. Includes PC rollover, reset interruptions, halt stability,
  explicit opcode words, taken and untaken branches and seeded random programs.
* make gates repeats these checks on the generic Yosys netlist. Internal
  register names are used for diagnostics and may differ in other tool builds.
  Each replay covers 540027 edges and 17272 complete instructions.
  make demo separately checks the pins with a responsive host.
* make exhaustive deposits operands and initial state directly into RTL
  at EXEC, then clocks all eight bits for each ADD, ADC with both carries,
  and SUB. All 262144 cases passed. This test isolates execution from decode.
* make synth regenerates build/synth.log and build/gates.v. See build/synth.log
  for generic cell counts and logic depth. Generic synthesis reports
  184 cells including 37 storage bits and 147 combinational cells, with
  11 levels on the longest topological path (op to Z). These are structural
  proxies only. ABC processes combinational partitions between registers.
  No library delays, wires or clock constraints were applied. Simulation
  delays are testbench scheduling choices. No area in mm² or MHz follows.

## Program regression and CI

Run `make all` locally or use the verification workflow on a push, pull
request or manual dispatch. CI pins the checkout action and YoWASP
synthesis package. The Ubuntu runner supplies Icarus and Python, so their
patch versions may change. The job prints the actual versions.

The byte model generates a pin transcript for both RTL and generic gates.
In addition to the straight-line random tests, tests/programs.py builds
64 bounded assembly loops (seeds 0 through 63). The host changes its port
input on each LD FF. The model checks termination and one store to FF per
input. Serial TX is checked bit by bit, including addresses and output
values, for 503 pairs. Coverage requires both outcomes of JC, JZ and JNZ.
The checker holds HALT for 16 clocks before a new reset. Reset sweeps
interrupt a RAM sequence at 128 offsets and port transfers at 72 offsets.
Each case restarts the external model with fresh memory. The suite does
not test external data retention during a CPU reset.

For a failure at zero-based cycle N, inspect line N+1 of build/pins.txt.
Columns give reset, phase, RX, TX, retirement marker, A, PC, C and Z.
The final four fields are checked after the edge only on marked rows.
