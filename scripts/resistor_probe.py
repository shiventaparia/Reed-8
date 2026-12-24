"""KLayout only. Diagnose resistor recognition without editing the delivered GDS or PDK."""
from pathlib import Path
import json
import os
import pya

native = Path(os.environ['PDK_DIR'])/'libs.ref/sg13g2_io/gds/sg13g2_io.gds'
die = Path(folder)/'reed8_die.gds'
a, b = pya.Layout(), pya.Layout()
a.read(str(native))
b.read(str(die))
report = {}
for name, target in [('sg13g2_SecondaryProtection',1),('sg13g2_RCClampResistor',26)]:
    ac, bc = a.cell(name), b.cell(name)
    if not ac or not bc or a.dbu != 0.001 or b.dbu != 0.001:
        raise RuntimeError(name)
    for layer in set((x.layer,x.datatype) for ly in (a,b) for x in ly.layer_infos()):
        left = pya.Region(ac.begin_shapes_rec(a.layer(*layer)))
        right = pya.Region(bc.begin_shapes_rec(b.layer(*layer)))
        if not (left ^ right).is_empty():
            raise ValueError((name,layer))
    def region(k):
        return pya.Region(bc.begin_shapes_rec(b.layer(k,0))).merged()
    poly = region(5) & region(111) & region(14)
    body = (poly & region(28)).merged()
    if not region(128).is_empty() or len(body) != target:
        raise RuntimeError(name+' unexpected resistor masks')
    report[name] = dict(polygon_xor_differences=0, polyres_layer_shapes=0,
                        expected_segments=len(body), segment_area_nm2=body.area())
    bc.write(name+'-original.gds')
    # Only this scratch cell gets recognition polygons. Never write a modified die.
    scratch = pya.Layout()
    scratch.read(name+'-original.gds')
    scratch.top_cell().shapes(scratch.layer(128,0)).insert(body)
    scratch.top_cell().write(name+'-diagnostic.gds')
Path('resistors.json').write_text(json.dumps(report,indent=2)+'\n')
