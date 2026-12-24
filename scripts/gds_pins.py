"""Used by gds_audit.py when PDK_DIR points to the matching SG13G2 PDK."""
from collections import Counter, defaultdict
import hashlib
from pathlib import Path
import json
import re
import pya


def audit_pins(root, pdk, top, extractor, layers, clusters, all_cells=False):
    macros = {}
    layer_idx = {'Metal1':0, 'Metal2':2, 'Metal3':4, 'Metal4':6,
                 'Metal5':8, 'TopMetal1':10, 'TopMetal2':12,
                 'Via1':1, 'Via2':3, 'Via3':5, 'Via4':7, 'TopVia1':9, 'TopVia2':11}
    hashes = {}
    for lib in ['sg13g2_stdcell', 'sg13g2_io']:
        file = Path(pdk)/'libs.ref'/lib/'lef'/(lib+'.lef')
        hashes[file.name] = hashlib.sha256(file.read_bytes()).hexdigest()
        macro = pin = None
        for line in file.read_text().splitlines():
            t = line.split()
            if not t:
                continue
            if t[0] == 'MACRO':
                macro = t[1]
                pin = None
                macros[macro] = {}
            elif macro and t[0] == 'SIZE':
                macros[macro]['size'] = (round(float(t[1])*1000),round(float(t[3])*1000))
            elif t[0] == 'PIN':
                pin = t[1]
                macros[macro][pin] = []
            elif t[0] == 'END' and len(t)>1:
                pin = None
            elif pin and t[0]=='LAYER':
                layer = layer_idx[t[1]]
            elif pin and t[0]=='RECT':
                x,y,r,u = [float(v)*1000 for v in t[1:5]]
                macros[macro][pin].append((layer,round((x+r)/2),round((y+u)/2)))

    files = root/'netlist'
    df = (files/'reed8_die.def').read_text()
    pnl = (files/'reed8_die.pnl.v').read_text()
    for file in (files/'reed8_die.def',files/'reed8_die.pnl.v'):
        hashes[file.name] = hashlib.sha256(file.read_bytes()).hexdigest()
    pos = {}
    orient = dict(N=0,W=1,S=2,E=3,FS=4,FW=5,FN=6,FE=7)
    for i,c,x,y,o in re.findall(r' - (\S+) (sg13g2_\w+) .*?\+ (?:PLACED|FIXED) \( (\d+) (\d+) \) (\w+) ;', df):
        if not all_cells and i.startswith('FILLER_'):
            continue
        w,h = macros[c]['size']
        tr = pya.Trans(orient[o] % 4, orient[o]>=4, 0, 0)
        low = (tr*pya.Box(0,0,w,h)).p1
        pos[i] = (c,pya.Trans(int(x)-low.x,int(y)-low.y)*tr)

    actual = {(i.cell.name,str(t)) for i in top.each_inst()
              if i.cell.name.startswith('sg13g2_') and
              (all_cells or not i.cell.name.startswith(('sg13g2_decap_', 'sg13g2_fill_')))
              for t in i.cell_inst.each_trans()}
    groups = defaultdict(set)
    for cluster, names in clusters.items():
        for name in names:
            groups[name].add(cluster)
    missing,placement = [], []
    checked = Counter()
    terminals = {}
    for c,i,conns in re.findall(r' (sg13g2_\w+) (\S+) \(([^;]*)\);',pnl):
        if not all_cells and i.startswith('FILLER_'):
            continue
        cell, tr = pos[i]
        if cell != c or (c,str(tr)) not in actual:
            placement.append(i)
        else:
            actual.remove((c,str(tr)))
        checked[c] += 1
        for pin, name in re.findall(r'\.(\w+)\(([^)]+)\)',conns):
            name = name.strip().lstrip('\\')
            target = i+'.'+pin
            # One sample inside a LEF port per connected terminal.
            for level,x,y in macros[c][pin]:
                n = extractor.probe_net(layers[level],tr*pya.Point(x,y))
                if n is not None:
                    key = str(n.circuit().name)+'/'+str(n.cluster_id)
                    terminals[target] = [name, key]
                    groups[name].add(key)
                    break
            else:
                missing.append([target,name])
    reverse = defaultdict(set)
    for name, nets in groups.items():
        for key in nets:
            reverse[key].add(name)
    view_count = len(actual) + sum(checked.values()) - len(placement)
    summary = dict(input_hashes=hashes,instances=sum(checked.values()),view_count=view_count,
                   pin_samples=len(terminals),nets=len(groups),placement_mismatch=placement,
                   classes=checked,no_metal=missing,
                   split={k:sorted(v) for k,v in groups.items() if len(v)!=1},
                   merged={k:sorted(v) for k,v in reverse.items() if len(v)!=1})
    print('Pin audit',[(k,str(v)[:210]) for k,v in summary.items()
                       if k not in ('input_hashes','classes')])
    if all_cells:
        terminals = {k:v for k,v in terminals.items() if not k.startswith('FILLER_')}
    (root/'io-audit/metal.json').write_text(json.dumps(dict(summary,terminals=terminals),indent=2)+'\n')
    if (actual or len(pos)!=view_count or not terminals or
            placement or missing or summary['split'] or summary['merged']):
        raise RuntimeError('review pin-level GDS connectivity')
    if all_cells:
        return {key:next(iter(names)) for key,names in reverse.items()}


def trace_obstructions(root, extractor, layers, nets):
    """Locate the DEF/LEF feedback centers in the independent GDS extraction."""
    feedback = root/'feedback.txt'
    text = feedback.read_text()
    levels = {'metal7':12, 'via6':11, 'metal6':10, 'via3':5, 'metal3':4}
    rows = re.findall(r'box (\d+) (\d+) (\d+) (\d+)\nfeedback add "Illegal overlap between '
                      r'(obsm\d+) and (\w+) \(',text)
    if len(rows) != text.count('Illegal overlap') or len(rows) != 14676:
        raise ValueError('unexpected marker count')
    counts = defaultdict(Counter)
    distances = defaultdict(list)
    for x,y,x2,y2,obs,layer in rows:
        # Magic feedback coordinates are 5 nm per unit for this DEF import.
        a,b,c,d = [int(t)*5 for t in (x,y,x2,y2)]
        point = pya.Point((a+c)//2,(b+d)//2)
        n = extractor.probe_net(layers[levels[layer]],point)
        net = 'no_shape' if n is None else nets.get(str(n.circuit().name)+'/'+str(n.cluster_id),'unnamed')
        key = obs+' and '+layer
        counts[key][net] += 1
        distances[key].append(min(a,b,2000000-c,2000000-d))
    report = dict(feedback_sha256=hashlib.sha256(feedback.read_bytes()).hexdigest(),
                  marker_count=len(rows), center_samples=counts,
                  distance_to_edge_nm={k:[min(v),max(v)] for k,v in distances.items()})
    (root/'io-audit/obstructions.json').write_text(json.dumps(report,indent=2)+'\n')
