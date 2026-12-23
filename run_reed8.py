"""Run an assembled program with the supplied Reed-8 instruction model."""
from argparse import ArgumentParser
from pathlib import Path
from reed import Machine, OPS, assemble


def run(rom, value, limit=100_000, trace=False):
    cpu = Machine(value)
    elapsed = 0
    if trace:
        print('  clock   PC  word  op     A   C  Z   next PC')
    for step in range(1,limit+1):
        pc = cpu.pc
        if pc >= len(rom):
            raise ValueError(f'fetch at 0x{pc:02X} outside the supplied program')
        word = rom[pc]
        op = OPS[word >> 8]
        cpu.step(word)
        elapsed += 20 if op == 'HALT' else 36 if op in ('LD','ST','ADDM') else 28
        if trace:
            print(f'{elapsed:7}   {pc:02X}  {word:03X}   {op:5}  {cpu.a:02X}  '
                  f'{cpu.c}  {cpu.z}     {cpu.pc:02X}')
        if cpu.stopped:
            return cpu.out, step, elapsed
    raise ValueError(f'program did not halt in {limit} instructions')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('program', type=Path, nargs='?',
                        default=Path(__file__).parent/'examples/sum.asm')
    parser.add_argument('--input', type=lambda x:int(x,0), default=5, help='byte at FF')
    parser.add_argument('--trace', action='store_true', help='print registers after each instruction')
    parser.add_argument('--limit', type=int, default=100_000, help='maximum instructions')
    args = parser.parse_args()
    if not 0 <= args.input <= 255 or args.limit < 1:
        parser.error('input must be 0..255 and limit must be positive')
    try:
        output, count, clocks = run(assemble(args.program.read_text(encoding='utf-8')),
                                    args.input, args.limit, args.trace)
    except (ValueError,OSError) as exc:
        parser.error(str(exc))
    print(f'Input {args.input}  |  Output {output}  |  HALT after {count} instructions and {clocks} clocks')
