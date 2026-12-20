"""Seeded bounded programs. Every iteration consumes one distinct input event."""
from random import Random
from reed import assemble


def program(seed):
    r = Random(seed)
    length = r.randrange(4, 13)
    counter, temp = r.sample(range(255), 2)
    # The first four pairs guarantee both outcomes for JC and JZ across seeds.
    inputs = [0, 255, 1, 128] + [r.randrange(256) for _ in range(length-4)]
    bias = (0, 1, 128, 255)[seed % 4]
    transform = r.choice(['XORI', 'ANDI', 'ORI', 'ADC', 'SUB'])
    rom = assemble(f"""
        LDI {length}
        ST {counter}
    loop: LD 255
        ST {temp}
        ADD {bias}
        JC carry
        JZ zero
        {transform} {r.randrange(256)}
        JMP emit
    carry: ADC {r.randrange(256)}
        JMP emit
    zero: LDI {r.randrange(256)}
    emit: ADDM {temp}
        ST 255
        LD {counter}
        SUB 1
        ST {counter}
        JNZ loop
        HALT
    """)
    return rom, inputs
