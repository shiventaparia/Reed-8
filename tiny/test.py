"""Emulate program ROM, byte RAM and the I/O port on Tiny Tapeout pins."""
import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, FallingEdge, Timer

ROM = [0x000, 0x701, 0x6FF, 0x90A, 0x700, 0xC01, 0x701,
       0x600, 0x301, 0x803, 0x601, 0x7FF, 0xB00]


@cocotb.test()
async def run_sum(dut):
    dut.ena.value = 1
    dut.rst_n.value = 0
    dut.ui_in.value = 0
    dut.uio_in.value = 0xA5
    cocotb.start_soon(Clock(dut.clk, 1000, unit="ns").start(start_high=False))
    for value in (0, 5, 23):
        dut.rst_n.value = 0
        dut.ui_in.value = 0
        for _ in range(3):
            await RisingEdge(dut.clk)
        memory, writes = {}, []
        pc = address = data = bit = 0
        previous = None
        for cycle in range(220 + 228*value + 1):
            await Timer(300, unit="ns")
            pins = int(dut.uo_out.value)
            assert int(dut.uio_oe.value) == int(dut.uio_out.value) == 0
            tx, phase = pins & 1, (pins >> 1) & 7
            assert pins >> 4 == int(phase == 7)
            if phase == 7:
                assert cycle == 220 + 228*value
                assert writes == [value*(value+1)//2 % 256]
                dut._log.info("N=%d result=%d clocks=%d", value, writes[0], cycle)
                break
            bit = bit + 1 if phase == previous else 0
            assert bit < (4 if phase == 1 else 8)
            previous = phase
            rx = 0
            if phase == 0:
                pc = (pc if bit else 0) | (tx << bit)
            elif phase == 1:
                rx = (ROM[pc] >> (8+bit)) & 1
            elif phase == 2:
                rx = (ROM[pc] >> bit) & 1
            elif phase == 4:
                address = (address if bit else 0) | (tx << bit)
            elif phase == 5:
                rx = ((value if address == 255 else memory[address]) >> bit) & 1
            elif phase == 6:
                data = (data if bit else 0) | (tx << bit)
                if bit == 7:
                    if address == 255:
                        writes.append(data)
                    else:
                        memory[address] = data
            await FallingEdge(dut.clk)
            dut.rst_n.value = 1
            dut.ui_in.value = rx
            await RisingEdge(dut.clk)
        else:
            raise AssertionError("CPU failed to halt")
        await FallingEdge(dut.clk)
