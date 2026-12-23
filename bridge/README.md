# Two separate chips on eight pins

This simulation uses the unmodified EdgeWeave wrapper as the **only**
source of Reed-8 clock, reset and RX. The host loads EdgeWeave through
its nibble interface, waits for completion, then reverses the sampled
byte. From the project root, run the following with Python 3.10+ and
Icarus Verilog on PATH.

```sh
python bridge/paired.py
python bridge/paired.py --firmware 5
```

The second command prints EdgeWeave assembly. The generated image is a
fixed transaction for one input byte. It clocks the CPU through `LD 0xff`,
`ADD 1`, `ST 0xff` and `HALT`. Every clock checks the three phase bits
before the next rising edge. During writes EdgeWeave also samples TX.
It verifies HALT before releasing the pins. It supplies a deterministic
instruction sequence, so a general program with runtime branches needs
the [FPGA memory host](../BRINGUP.md).

| EdgeWeave lane | Connection | Direction from controller |
|---:|---|---|
| 0 | Clock | Out |
| 1 | Active-high synchronous reset | Out |
| 2 | RX | Out |
| 3 | TX | In |
| 4–6 | Phase, bit 0 first | In |
| 7 | Halted | In |

Each input needs 188–228 of 256 words. The 12 MHz schedule gives a
12-tick minimum CPU clock period. Counter loads can extend the high
time. The four instructions take exactly 120 rising edges following one
reset pulse. The host reports status 8 on a bad phase or missing HALT.
The test injects both errors and verifies a clean retry.

The [RTL test](../build/edge/bridge.log) exercised every input, including
255 wrapping to 0. The [mixed test](../build/edge/bridge-routed.log)
used six inputs, both faults and a retry with EdgeWeave build 15 gates
and Reed-8 RTL. Recreate it with `python bridge/paired.py --netlist design.v`
using the [EdgeWeave model assembly instructions](../EdgeWeave/PARALLEL.md).
These are functional simulations. The chips require separate hardware
or appropriate FPGA instances, a defined idle bias, level compatibility
and timing review. The two projects do not share one physical layout.
