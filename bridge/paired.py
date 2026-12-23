"""Use EdgeWeave as a fixed-transaction Reed-8 host in a two-chip simulation."""
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(ROOT/'EdgeWeave'))
from assemble import assemble as edge
from reed import assemble as cpu


def firmware(n):
    """Load the external byte, add one modulo 256, store to FF and HALT."""
    if not 0 <= n <= 255:
        raise ValueError("input must fit a byte")
    words = cpu("LD 0xff\nADD 1\nST 0xff\nHALT")
    fields = []
    for word in words:
        op = word >> 8
        fields.extend([(0,8,0),(1,4,op),(2,8,word & 255)])
        if op == 6:
            fields.extend([(4,8,0),(5,8,n)])
        elif op == 7:
            fields.extend([(4,8,0),(6,8,0)])
        elif op != 11:
            fields.append((3,8,0))
    pulses = []
    for phase, width, bits in fields:
        for bit in range(width):
            rx = (bits >> bit) & 1
            if pulses and pulses[-1][:2] == [phase,rx]:
                pulses[-1][2] += 1
            else:
                pulses.append([phase,rx,1])
    assert sum(count for _,_,count in pulses)==120
    lines = [f"# EdgeWeave as Reed-8 boot host, input {n}, open-drain mask 0",
             "drive 7,2","delay 5","drive 7,3","delay 5"]
    for i,(phase,rx,count) in enumerate(pulses):
        lines += [f"# phase {phase}, RX {rx}, {count} bit(s)"]
        if count>1:
            lines += [f"count {count}",f"b{i}:"]
        lines += [f"drive 7,{rx*4}"]
        for k in range(3):
            lines.append(f"jpin {4+k},{1-((phase>>k)&1)},bad")
        if phase==6:
            lines.append("sample 3")
        lines += [f"drive 7,{rx*4+1}",
                  f"delay {7-int(phase==6)-int(count>1)}"]
        if count>1:
            lines += [f"loop b{i}"]
    lines += ["jpin 7,0,bad","drive 7,0","delay 5","halt","bad:","halt 1"]
    source = "\n".join(lines)+"\n"
    edge(source)
    return source


def replay(netlist=None):
    with TemporaryDirectory(prefix='reed-bridge-') as tmp:
        directory = Path(tmp)
        images = [edge(firmware(n)) for n in range(256)]
        print("Words per image",min(map(len,images)),"to",max(map(len,images)),flush=True)
        with (directory/'stream.txt').open('w') as f:
            for image in images:
                print(len(image),file=f)
                for w in image:
                    print(f"{w:06x}",file=f)
        ew = [netlist.resolve()] if netlist else [ROOT/'EdgeWeave/rtl'/p for p in
                                                  ['edgeweave.v','tt_um_edgeweave.v']]
        subprocess.run(['iverilog','-g2012','-s','tb_paired','-o','sim',
                        ROOT/'bridge/tb_paired.v', ROOT/'rtl/reed8.v',
                        ROOT/'rtl/reed8_chip.v',*ew],cwd=directory,check=True)
        subprocess.run(['vvp','sim',*(['+quick'] if netlist else [])],
                       cwd=directory,check=True,timeout=480)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--firmware',type=lambda s:int(s,0))
    mode.add_argument('--netlist',type=Path,help='self-contained EdgeWeave gate netlist')
    args = parser.parse_args()
    if args.firmware is not None:
        print(firmware(args.firmware),end='')
    else:
        replay(args.netlist)
