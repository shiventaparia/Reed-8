## How it works

Reed-8 is an 8-bit CPU with a single serial adder and 16 instructions.
It has an 8-bit accumulator, a program counter, carry and zero flags.
The host supplies program words and writable memory. No ROM is built in.

## How to test

Select the project and apply a 1 MHz clock. Hold rst_n low for several
rising edges. Set ui_in[3:0] to zero. After reset, sample uo_out[3:1]
for the phase and uo_out[0] for TX. Set ui_in[0] for the next rising
edge on each falling edge. Transfer each field least significant bit
first. A phase change starts a new field.

| Phase | Clocks | Host action |
|---|---:|---|
| 0 | 8 | Collect the PC from TX |
| 1 | 4 | Send the opcode on RX |
| 2 | 8 | Send the operand on RX |
| 3 | 8 | Wait for serial execution |
| 4 | 8 | Collect a data address from TX |
| 5 | 8 | Send a data byte on RX |
| 6 | 8 | Collect a byte from TX and commit the write |
| 7 | Until reset | HALT, uo_out[4] high |

Try just the word B00 at address 0 for a 20-cycle HALT. Then try the
13-word example in test/test.py. At address FF, return input 5 and
expect output 15, followed by HALT at cycle 1360. Other data addresses
use host RAM. For diagnostics, pulse ui_in[1] high for one rising edge,
then read uo_out[5] before each of five shifts with ui_in[2] high.
The captured bits are phase 0 through 2, TX and RX. Shifts insert
ui_in[3]. CPU execution continues during the shift.

## External hardware

A synchronous host such as an FPGA is needed to serve program words and
data bytes on time. Keep the bidirectional pins as inputs. The example
test implements a software host in simulation.
