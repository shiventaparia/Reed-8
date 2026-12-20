"""Generate pin expectations before each rising edge and state after retirement."""
from pathlib import Path
from random import Random
from tests.programs import program
from reed import assemble, Machine, OPS


def stream(m, word):
    op, arg = OPS[word >> 8], word & 255
    # phase, width, rx payload, tx payload
    yield 0, 8, 0, m.pc
    yield 1, 4, word >> 8, 0
    yield 2, 8, arg, 0
    if op in ('LD', 'ST', 'ADDM'):
        yield 4, 8, 0, arg
        if op == 'ST':
            yield 6, 8, 0, m.a
        else:
            yield 5, 8, m.mem[arg], 0
    elif op != 'HALT':
        yield 3, 8, 0, 0


rng = Random(813)
seen = set()
count = 0
f = open('build/pins.txt', 'w')


branches = set()


def run(rom, steps, port=0, cut=None, inputs=None):
    global count
    m = Machine(port)
    print('1 0 0 0 1 0 0 0 1', file=f)
    reads = 0
    for _ in range(steps):
        pc = m.pc
        word = rom[pc]
        if inputs is not None and word == 0x6ff:
            m.mem[255] = inputs[reads]
            reads += 1
        seen.add(word >> 8)
        pins = [(p, (r >> i) & 1, (t >> i) & 1)
                for p, width, r, t in stream(m, word) for i in range(width)]
        m.step(word)
        op = OPS[word >> 8]
        if inputs is not None and op in ('JZ', 'JC', 'JNZ'):
            branches.add((op, m.pc != (pc+1) % 256))
        for i, pin in enumerate(pins):
            if cut is not None and cut == 0:
                return
            if cut is not None:
                cut -= 1
            end = int(i == len(pins)-1)
            print(0, *pin, end, m.a, m.pc, m.c, m.z, file=f)
        count += 1
        if m.stopped:
            for _ in range(16):
                print(0, 7, 0, 0, 1, m.a, m.pc, m.c, m.z, file=f)
            break
    if inputs is not None:
        assert m.stopped and reads == len(m.out) == len(inputs)
    return m


demo = assemble(Path('examples/sum.asm').read_text())
for n in (0, 1, 5, 23, 255):
    m = run(demo, 2000, n)
    assert m.stopped and m.out == [n*(n+1)//2 % 256]
    print(f'sum({n}) -> {m.out[0]}')

# Hand-coded opcodes, both outcomes of every conditional, carry chains.
direct = [0x900+2, 0xb00, 0xa00, 0x0ff, 0x101, 0xa07, 0xb00,
          0x2ff, 0x200, 0x900, 0xe0b, 0x302, 0x7fe, 0x6fe, 0xb00]
m = run(direct, 30)
assert m.stopped and (m.a, m.c, m.pc) == (255, 0, 15)
for offset in range(1, 129):
    run([0x0ff, 0x101, 0x700, 0x600], 4, cut=offset)
run([0xf00]*256, 258)
for _ in range(32):
    run([rng.choice([0,1,2,3,4,5,6,7,12,13,15])*256 + rng.randrange(256)
         for _ in range(256)], 256)
# Interrupt each bit of a port write and read, then restart with a new ROM.
for offset in range(1, 73):
    run([0x6ff, 0x7ff], 2, port=165, cut=offset)
events = 0
for seed in range(64):
    rom, inputs = program(seed)
    try:
        m = run(rom, 256, inputs=inputs)
    except Exception as error:
        raise RuntimeError(f'program seed {seed}') from error
    events += len(m.out)
assert branches == {(op, taken) for op in ('JZ','JC','JNZ') for taken in (True, False)}
print(f'64 seeded programs, {events} input/output pairs, 6 branch outcomes')
assert seen == set(range(16))
f.close()
with open('build/pins.txt') as pins:
    Path('build/length.txt').write_text(str(sum(1 for _ in pins)) + '\n')
print(f'{count} completed instructions, all opcodes, seed 813')
