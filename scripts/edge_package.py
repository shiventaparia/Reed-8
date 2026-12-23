"""Produce a reviewable patch and a clean EdgeWeave source ZIP against the given archive."""
import difflib
from pathlib import Path
import sys
from zipfile import ZipFile, ZIP_DEFLATED

root = Path(__file__).resolve().parents[1]
source = root/'EdgeWeave'
with ZipFile(sys.argv[1]) as z:
    old = {p:z.read(p).replace(b'\r\n',b'\n') for p in z.namelist() if not p.endswith('/')}
files = sorted(set(old) | {'PARALLEL.md','parallel_bus.py','sim/tb_parallel.v','test_parallel.py'})
changes = []
with ZipFile(root/'EdgeWeave-competition.zip','w',ZIP_DEFLATED) as out:
    for name in files:
        binary = (source/name).read_bytes().replace(b'\r\n',b'\n')
        out.writestr(name, binary)
        if old.get(name)==binary:
            continue
        if name.startswith(('rtl/','asic/','fpga/','.github/')):
            raise ValueError('unexpected hardware or workflow edit')
        changes.append(f'diff --git a/{name} b/{name}\n')
        if name not in old:
            changes.append('new file mode 100644\n')
        before = old.get(name,b'').decode('utf-8').splitlines(keepends=True)
        now = binary.decode('utf-8').splitlines(keepends=True)
        delta = difflib.unified_diff(before,now,'a/'+name if name in old else '/dev/null','b/'+name)
        for line in delta:
            changes.append(line if line.endswith('\n') else line+'\n\\ No newline at end of file\n')
        print(name)
(root/'EdgeWeave-parallel.patch').write_bytes(''.join(changes).encode('utf-8'))
with ZipFile(root/'EdgeWeave-competition.zip') as z:
    if z.testzip() is not None or len(z.namelist())!=len(files):
        raise ValueError('damaged zip')
