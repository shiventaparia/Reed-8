"""Export only the five project-specific files for the IHP template."""
from pathlib import Path
import ast
import shutil
import subprocess
import sys
import zipfile

root = Path(__file__).resolve().parents[1]
src = root/'tiny'
out = root/'build/ttihp27a'
parts = [root/'rtl/reed8.v',root/'rtl/reed8_chip.v',src/'wrapper.v']
out.mkdir(parents=True, exist_ok=True)
for sub in ('src','docs','test'):
    (out/sub).mkdir(exist_ok=True)

program = subprocess.check_output([sys.executable, 'reed.py', 'examples/sum.asm'],
                                  cwd=root, text=True)
module = ast.parse((src/'test.py').read_text())
rom, = [ast.literal_eval(n.value) for n in module.body if isinstance(n,ast.Assign)
        and n.targets[0].id == 'ROM']
if rom != [int(word,16) for word in program.split()]:
    raise ValueError('Tiny Tapeout example and assembler disagree')
relative = ['src/project.v','info.yaml','docs/info.md','test/test.py','test/tb.v']
(out/relative[0]).write_bytes(b'\n'.join(p.read_bytes() for p in parts))
for name in relative[1:]:
    shutil.copyfile(src/Path(name).name, out/name)
bench = (root/'tests/pins_tb.v').read_text()
if bench.count('reed8_chip dut') != 1:
    raise ValueError('Pin testbench adapter target changed')
(root/'build/tile_pins.v').write_text(bench.replace('reed8_chip dut','reed8_tile_adapter dut'))
with zipfile.ZipFile(root/'Reed-8-TTIHP27a-overlay.zip','w',zipfile.ZIP_DEFLATED) as z:
    for name in relative:
        z.write(out/name, name)
print('Template overlay only. Set the author and check the license and template before publishing.')
