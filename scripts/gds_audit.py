"""Run with KLayout -b -r scripts/gds_audit.py -rd folder=builds/die."""
from pathlib import Path
from collections import Counter, defaultdict
import csv
import hashlib
import json
import pya
import os
import sys

root = Path(folder)
gds = root / 'reed8_die.gds'
layout = pya.Layout()
layout.read(str(gds))
top, = layout.top_cells()
dbu = layout.dbu
box = top.dbbox()
counts = Counter()
bonds = []
for inst in top.each_inst():
    name = inst.cell.name
    counts[name] += inst.cell_inst.size()
    if name == 'bondpad_70x70_novias':
        center = inst.dbbox().center()
        bonds.append((round(center.x, 3), round(center.y, 3)))

with (root/'io-audit/bonds.csv').open() as f:
    pins = list(csv.DictReader(f))
expected = [(float(p['x_um']), float(p['y_um'])) for p in pins]
report = dict(sha256=hashlib.sha256(gds.read_bytes()).hexdigest(),
              top=top.name, cells=layout.cells(), dbu_um=dbu,
              bounds_um=[box.left,box.bottom,box.right,box.top],
              direct_instances=counts, bond_centers_um=sorted(bonds),
              centers_match_def=sorted(bonds)==sorted(expected))
full = os.environ.get('REED8_ALL_CELLS') == '1'
if full:
    if not os.environ.get('PDK_DIR') or dbu != 0.001:
        raise RuntimeError('need PDK_DIR and 1 nm database units')
    pad = layout.cell('bondpad_70x70_novias')
    geometry = {}
    for k in layout.layer_indexes():
        region = pya.Region(pad.begin_shapes_rec(k))
        if not region.is_empty():
            geometry[str(layout.get_info(k))] = region.area()
    report['bond_layer_area_nm2'] = geometry
    if (set(geometry) != {f'{n}/0' for n in (9,10,29,30,41,49,50,66,67,125,126,133,134)}
            or geometry['134/0'] != 70000**2 or geometry['9/0'] != 65800**2):
        raise RuntimeError('unexpected bond geometry')
    for name in counts:
        if name.startswith('sg13g2_IOPad'):
            layout.cell(name).write(str(root/(name+'.gds')))
print('Geometry', report['bounds_um'], top.name, 'bonds', len(bonds),
      report['centers_match_def'], 'seal and fill', [c for c in counts
      if 'seal' in c.lower() or 'fill' in c.lower()][:25], flush=True)
# Extract physical connectivity from drawing polygons only. No labels,
# black-box pin equivalence, text merges or global-net declarations.
extractor = pya.LayoutToNetlist(pya.RecursiveShapeIterator(layout, top, []))
layers = []
for level in [8,19,10,29,30,49,50,66,67,125,126,133,134]:
    layer = extractor.make_polygon_layer(layout.layer(level, 0), 'draw'+str(level))
    extractor.connect(layer)
    if layers:
        extractor.connect(layers[-1], layer)
    layers.append(layer)
extractor.extract_netlist()
clusters = defaultdict(list)
missing = []
for pin, (x,y) in zip(pins,expected):
    net = extractor.probe_net(layers[-1],pya.Point(round(x/dbu),round(y/dbu)))
    if net is None:
        missing.append(pin['pad_instance'])
    else:
        clusters[str(net.circuit().name)+'/'+str(net.cluster_id)].append(pin['net'])
report.update(missing=missing, metal_groups=clusters)
wanted = Counter(p['net'] for p in pins)
report['pad_continuity'] = (len(pins)==20 and len(wanted)==16 and not missing and
    sorted(sorted(v) for v in clusters.values()) == sorted([k]*v for k,v in wanted.items()))
print('Connected via GDS metal',dict(clusters),'missing',missing,flush=True)
(root/'io-audit/gds.json').write_text(json.dumps(report, indent=2)+'\n')
if not (top.name=='reed8_die' and report['centers_match_def'] and report['pad_continuity']
        and abs(box.width()-2000)<0.001 and abs(box.height()-2000)<0.001):
    raise RuntimeError('check GDS geometry or pad connectivity')
if os.environ.get('PDK_DIR'):
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    from gds_pins import audit_pins, trace_obstructions
    nets = audit_pins(root,os.environ['PDK_DIR'],top,extractor,layers,clusters,full)
    if full:
        trace_obstructions(root,extractor,layers,nets)
