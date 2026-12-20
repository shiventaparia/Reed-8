"""Reed-8 assembler and byte-level instruction oracle."""
from pathlib import Path
import sys

OPS = 'LDI ADD ADC SUB ANDI XORI LD ST JMP JZ JC HALT ADDM ORI JNZ NOP'.split()


def assemble(source):
    labels, rows = {}, []
    for n, line in enumerate(source.splitlines(), 1):
        line = line.partition(';')[0].strip()
        if ':' in line:
            name, line = line.split(':', 1)
            if not name.isidentifier() or name in labels:
                raise ValueError(f'line {n}: invalid or repeated label')
            labels[name] = len(rows)
        if line.strip():
            rows.append((n, line.split()))
    if not 1 <= len(rows) <= 256:
        raise ValueError('expected 1..256 instructions')
    words = []
    for n, (op, *args) in rows:
        if op not in OPS or len(args) != (op not in ('NOP', 'HALT')):
            raise ValueError(f'line {n}: bad instruction')
        s = args[0] if args else '0'
        b = labels[s] if s in labels else int(s, 0)
        if not 0 <= b <= 255:
            raise ValueError(f'line {n}: operand out of range')
        words.append((OPS.index(op) << 8) | b)
    return words


class Machine:
    def __init__(self, port=0):
        self.a = self.pc = self.c = 0
        self.z = 1
        self.mem = bytearray(256)
        self.mem[255] = port
        self.out = []
        self.stopped = False

    def step(self, word):
        op, b = OPS[word >> 8], word & 255
        self.pc = (self.pc + 1) % 256
        if op in ('JMP', 'JZ', 'JNZ', 'JC'):
            if dict(JMP=True, JZ=self.z, JNZ=not self.z, JC=self.c)[op]:
                self.pc = b
        elif op == 'ST':
            if b == 255:
                self.out.append(self.a)
            else:
                self.mem[b] = self.a
        elif op == 'HALT':
            self.stopped = True
        elif op != 'NOP':
            if op in ('LD', 'ADDM'):
                b = self.mem[b]
            if op in ('ADD', 'ADC', 'ADDM'):
                value = self.a + b + (self.c if op == 'ADC' else 0)
                self.c = int(value > 255)
            elif op == 'SUB':
                self.c = int(self.a >= b)
                value = self.a - b
            elif op == 'ANDI':
                value = self.a & b
            elif op == 'XORI':
                value = self.a ^ b
            elif op == 'ORI':
                value = self.a | b
            else:
                value = b
            self.a = value % 256
            self.z = int(self.a == 0)


if __name__ == '__main__':
    rom = assemble(Path(sys.argv[1]).read_text())
    print(*(f'{word:03x}' for word in rom), sep='\n')
