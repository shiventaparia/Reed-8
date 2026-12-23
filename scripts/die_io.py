"""Cross-check die and package-facing connections. No dependence on a board."""
import csv
import hashlib
import json
from pathlib import Path
import re
import sys

def sha(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def inspect(run):
    flow = run/'runs/die'
    nl, = flow.glob('*-openroad-fillinsertion/reed8_die.nl.v')
    df = nl.with_name('reed8_die.def')
    text = nl.read_text()
    layout = df.read_text()
    if ('UNITS DISTANCE MICRONS 1000 ;' not in layout or
            'DIEAREA ( 0 0 ) ( 2000000 2000000 ) ;' not in layout):
        raise ValueError('unexpected die geometry')
    # Verify every direction from the connected cell, before making a
    # directional *timing view* of the top-level inout declarations.
    signals = {}
    for typ, inst, net in re.findall(
            r'sg13g2_IOPad(In|Out16mA) (\w+) \([^;]*?\.pad\(([^)]+)\)\);', text):
        signals[inst] = (net, 'input' if typ=='In' else 'output')
    expected = {'clk','diag_capture','diag_shift','diag_in','reset','rx'}
    outputs = {'tx','phase[0]','phase[1]','phase[2]','halted','diag_out'}
    if (len(signals) != 12 or {s for s,d in signals.values() if d=='input'} != expected
            or {s for s,d in signals.values() if d=='output'} != outputs):
        raise ValueError('incorrect pad directions or coverage')
    bonds = dict(re.findall(r'bondpad_70x70_novias IO_BOND_(\w+) \(\.pad\(([^)]+)\)\);', text))
    if len(bonds)!=20:
        raise ValueError('bond count')
    for typ, name in re.findall(r'sg13g2_IOPad(IOVss|IOVdd|Vdd|Vss) (\w+) \(\);',text):
        signals[name]=(typ.upper(),'supply')
    if len(signals)!=20 or {i:n for i,(n,d) in signals.items()} != bonds:
        raise ValueError('bond and pad net mismatch')
    for net in ('VDD','VSS','IOVDD','IOVSS'):
        if list(bonds.values()).count(net)!=2:
            raise ValueError(net)
    coords = re.findall(r'- IO_BOND_(\w+) bondpad_70x70_novias \+ FIXED \( (\d+) (\d+) \) (\w+) ;',layout)
    if len(coords)!=20 or set(bonds)!={r[0] for r in coords}:
        raise ValueError('physical bond count')
    out=run/'io-audit'
    out.mkdir(exist_ok=True)
    rows=[]
    for instance, x, y, orient in coords:
        # Each bond cell is 70 um square. DEF gives the lower left.
        x,y = int(x)/1000+35, int(y)/1000+35
        side = {'FS':'north','N':'south','FW':'west','W':'east'}[orient]
        net, direction=signals[instance]
        rows.append((side,x,y,net,direction,instance))
    if len({(x,y) for _,x,y,*_ in rows}) != 20:
        raise ValueError('duplicate coordinates')
    with (out/'bonds.csv').open('w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['side','x_um','y_um','net','direction','pad_instance'])
        w.writerows(sorted(rows))
    header,body=text.split(' wire ',1)
    for name in sorted(expected | {'tx','phase','halted','diag_out'}):
        prefix = '[2:0] ' if name == 'phase' else ''
        target=prefix+name+';'
        if header.count('inout '+target)!=1:
            raise ValueError(target)
        header=header.replace('inout '+target, ('input ' if name in expected else 'output ')+target)
    view=out/'directional.v'
    view.write_text(header+' wire '+body)
    (out/'audit.json').write_text(json.dumps(dict(netlist_sha256=sha(nl),def_sha256=sha(df),
        timing_view_sha256=sha(view),size_um=[2000,2000],pad_count=len(bonds),
        inputs=sorted(expected),outputs=sorted(outputs)),indent=2)+'\n')
    print('Verified 20 separate bond locations, cell directions and net assignments')


if __name__ == '__main__':
    inspect(Path(sys.argv[1]))
