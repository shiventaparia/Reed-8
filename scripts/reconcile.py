"""Build a second SG13G2 LVS reference from PNL, SPICE and independent CDL.

The hard-metal check and explicit pad tap checks are mandatory. Only then
can the device comparison use Magic's ideal common-substrate convention.
The original layout, extract, PNL, PDK and baseline results are read-only.
"""
from collections import Counter
import csv
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import gzip

root = Path(__file__).resolve().parents[1]
die = root/'builds/die'
out = Path('evidence')
audit = Path('io-audit')
bond = 'bondpad_70x70_novias'
pads = {'sg13g2_IOPad'+suffix for suffix in ('In','Out16mA','Vdd','Vss','IOVdd','IOVss')}
ports = 'clk diag_capture diag_in diag_out diag_shift halted reset rx tx VSS VDD IOVSS IOVDD phase[0] phase[1] phase[2]'.split()
gds_hash = '7d8744e15be242cf7ff7ed76126ead254c5dc2a03df1417bef8045b5f30e1156'
ext_hash = 'f852075b7606e760be4c78666844f5bcad54c85d94bdf8980b7487e3a82705e1'
pnl_hash = 'e3ab5315f413c350a32e256fc7dba82f26a3951199e4926b05746fc0b09fef99'


def check(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def circuits(s):
    return {m[1]: m[0] for m in re.finditer(
        r'(?ims)^\.subckt +(\S+)[^\n]*\n.*?^\.ends[^\n]*', s)}


def metal():
    geo = json.loads((audit/'gds.json').read_text())
    pins = json.loads((audit/'metal.json').read_text())
    check(geo['sha256'] == digest(Path('reed8_die.gds')) == gds_hash, 'wrong stream')
    check(pins['input_hashes']['reed8_die.pnl.v'] == pnl_hash, 'wrong netlist')
    check(geo['pad_continuity'] and geo['centers_match_def'] and geo['bond_layer_area_nm2']
          and geo['direct_instances'][bond] == 20, 'bond geometry')
    check([pins[k] for k in ('instances','view_count','nets','pin_samples')] ==
          [127264,127264,377,255865], 'incomplete coverage')
    check(not any(pins[k] for k in ('no_metal','merged','split','placement_mismatch')), 'wiring')
    groups = {n:k for k,v in geo['metal_groups'].items() for n in v}
    check(set(groups) == set(ports) and len(set(groups.values())) == 16, 'pad short/open')
    expected = {}
    for row in csv.DictReader((audit/'bonds.csv').read_text().splitlines()):
        inst,net = row['pad_instance'],row['net']
        expected['IO_BOND_'+inst] = net
        pin = net.lower() if row['direction']=='supply' else 'pad'
        check(pins['terminals'][inst+'.'+pin] == [net,groups[net]], inst)
        for power in ('VDD','VSS','IOVDD','IOVSS'):
            check(pins['terminals'][inst+'.'+power.lower()] == [power,groups[power]], inst)
    return expected, pins['classes']


def verify_taps(cdl):
    evidence = {}
    for name in sorted(pads):
        path = Path(name)
        ext = (path/(name+'.ext')).read_text()
        check('style ngspice(lvs)' in ext and not re.search(
            r'equiv "(io)?vss" "(io)?vss"', ext), name)
        raw = (path/'taps.spice').read_text()
        cell = circuits(raw)[name]
        check({'vss','iovss'} <= set(cell.splitlines()[0].split()[2:]), name)
        actual = re.findall(r'(?m)^X\S+ (vss|iovss) sub ptap1 ', cell)
        reference = re.findall(r'(?m)^X\S+ (vss|iovss) sub! / ptap1 ', cdl[name])
        check(set(actual) == set(reference) == {'vss','iovss'}, name+' taps')
        evidence[name] = dict(magic=actual, cdl=reference,
                              spice_sha256=sha256(raw.encode()).hexdigest())
        (out/(name+'.spice')).write_text(raw)
        (out/(name+'.log')).write_bytes((path/'magic.log').read_bytes())
    return evidence


def device_models(models, cdl):
    changes = {}
    for cell in ('Clamp_N43N43D4R','Clamp_N8N8D','Clamp_P8N8D'):
        name = 'sg13g2_'+cell
        # The foundry CDL for each specific clamp is the dimension source.
        # Never infer dimensions from the extracted device being tested.
        (kind,w,l), = re.findall(r'(?m)^D\S+ \S+ \S+ (dp?antenna) m=1 w=([\d.]+)n l=([\d.]+)n ', cdl[name])
        before = kind+' l=0.64um w=0.48um'
        after = f'{kind} l={float(l)/1000:g}um w={float(w)/1000:g}um'
        check(models[name].count(before)==1 and 'XDGATE ' in models[name], name)
        models[name] = models[name].replace(before, after)
        changes[name] = dict(spice=before, cdl=after)
    # The two resistor models refer to sub! without exporting it as a pin.
    # Thread their substrate connection through the containing I/O circuit.
    for cell, parents in [('sg13g2_RCClampResistor',('sg13g2_IOPadVdd','sg13g2_IOPadIOVdd')),
                          ('sg13g2_SecondaryProtection',('sg13g2_LevelDown',))]:
        check(' sub! rppd ' in models[cell], cell)
        models[cell] = models[cell].replace('\n',' sub!\n',1)
        for c in parents:
            body = models[c]
            new,n = re.subn(r'(?m)^(X\S+ .*) '+cell+r'$', r'\1 iovss '+cell,body)
            check(n == 1 and 'iovss' in body.splitlines()[0].split(), c)
            models[c] = new
    return changes


def source(models, bonds, classes, common_substrate=True):
    path = die/'netlist/reed8_die.pnl.v'
    check(digest(path)==pnl_hash,'PNL changed')
    pnl = path.read_text()
    seen,used,refs = set(),Counter(),[]
    pattern = r' (sg13g2_\w+|bondpad_\w+) (\S+) \(([^;]*)\);'
    for n,(name,inst,body) in enumerate(re.findall(pattern,pnl)):
        pairs = re.findall(r'\.(\w+)\(([^)]+)\)',body)
        p = {k:v.strip().lstrip('\\') for k,v in pairs}
        check(inst not in seen and len(p)==len(pairs)==body.count('('),inst)
        seen.add(inst)
        if name==bond:
            check(p=={'pad':bonds.pop(inst)},inst)
            continue
        used[name] += 1
        pins = models[name].splitlines()[0].split()[2:]
        missing = {'Y'} if re.fullmatch(r'clkload[0-5]',inst) and name=='sg13g2_inv_1' else set()
        check(set(p)==set(pins)-missing,(inst,p,pins))
        # Each pad has both taps in CDL and on the die. Magic ngspice()
        # contracts these to one substrate node. The independent hard-metal
        # test above must still find two different ground conductors.
        nets = [p.get(k,'nc'+str(n)) for k in pins]
        if common_substrate:
            nets = ['VSS' if v=='IOVSS' else v for v in nets]
        refs.append(f'X{n} ' + ' '.join(nets)+' '+name)
    check(used==classes and not bonds and len(seen)==127284,'instances')
    required = set(used)
    while True:
        old = required.copy()
        for cell in old:
            required.update(set(re.findall(r'\bsg13g2_\w+',models[cell])) & models.keys())
        if required==old:
            break
    exported = [k for k in ports if k!='IOVSS' or not common_substrate]
    title = '* Reed-8 ideal substrate' if common_substrate else '* Reed-8'
    return '\n'.join([title,*(models[k] for k in sorted(required)),
                     '.subckt reed8_die '+' '.join(exported),*refs,'.ends reed8_die',''])


def compare(ref, tag, setup):
    Path('source.spice').write_text(ref)
    with open(tag+'.stdout','w') as stream:
        subprocess.run(['netgen','-batch','source',str(root/'scripts/device_lvs.tcl')],
                       check=True,stdout=stream,stderr=subprocess.STDOUT,
                       env=dict(os.environ, SETUP=str(setup), REPORT=tag+'.log'))
    report = Path(tag+'.log').read_text()
    data = json.loads(Path(tag+'.json').read_text())
    check(data[-1]['name']==['reed8_die']*2,tag)
    return report,data


def verify_netgen(report, data):
    check('Final result: Circuits match uniquely.' in report and
          not re.search('mismatch|property errors|do not match|no matching pin',report,re.I),
          'LVS result')
    for row in data:
        check(row['pins'][0]==row['pins'][1], 'pin mismatch')
        if 'name' in row:
            check(row['name'][0]==row['name'][1] and row['nets'][0]==row['nets'][1]
                  and not row['badnets'] and not row['badelements'] and not row.get('properties')
                  and dict(row['devices'][0])==dict(row['devices'][1]),row['name'])
    top = data[-1]
    check(set(top['pins'][0])==set(ports)-{'IOVSS'} and len(top['pins'][0])==15,'ports')
    return dict(devices=[sum(dict(side).values()) for side in top['devices']],
                nets=top['nets'], pins=top['pins'][0], circuits=sum('name' in r for r in data))


def main():
    pdk = Path(os.environ['PDK_DIR'])
    lib = pdk/'libs.ref'
    setup = pdk/'libs.tech/netgen/ihp-sg13g2_setup.tcl'
    out.mkdir()
    bonds,classes = metal()
    files = [lib/'sg13g2_stdcell/spice/sg13g2_stdcell.spice', lib/'sg13g2_io/spice/sg13g2_io.spi',
             lib/'sg13g2_io/cdl/sg13g2_io.cdl',setup,pdk/'libs.tech/magic/ihp-sg13g2-extract.tech']
    models = circuits(files[0].read_text()+'\n'+files[1].read_text())
    cdl = circuits(files[2].read_text())
    Path('original.cir').write_text(source(models,bonds.copy(),classes,False))
    taps = verify_taps(cdl)
    changes = device_models(models,cdl)
    ref = source(models,bonds,classes)
    ext = gzip.decompress((die/'physical/gds-lvs/reed8_die.spice.gz').read_bytes())
    check(sha256(ext).hexdigest()==ext_hash, 'different extraction')
    Path('layout.spice').write_bytes(ext)
    report,data = compare(ref,'devices',setup)
    counts = verify_netgen(report,data)
    for name in ('devices.log','devices.json'):
        (out/name).write_bytes(Path(name).read_bytes())
    # Inject faults in temporary copies only. A passing mutant fails the run.
    broken = ref.replace(' c_clk clk sg13g2_IOPadIn',' c_clk reset sg13g2_IOPadIn')
    check(broken!=ref,'clock mutation')
    wrong,debug = compare(broken,'miswire',setup)
    check('Final result: Netlists do not match.' in wrong and debug[-1]['badnets'],'missed wiring fault')
    altered = ref.replace('XDGATE gate iovdd dpantenna l=0.48um','XDGATE gate iovdd dpantenna l=0.64um')
    check(altered!=ref,'diode mutation')
    props,_ = compare(altered,'property',setup)
    check('Property errors were found' in props and 'dpantenna' in props,'missed diode fault')
    for name in ('miswire.log','property.log'):
        (out/name).write_bytes(Path(name).read_bytes())
    for name in ('metal.json','gds.json'):
        (out/name).write_bytes((audit/name).read_bytes())
    summary = dict(gds_sha256=gds_hash, magic_spice_sha256=ext_hash, pnl_sha256=pnl_hash,
                   reference_sha256=sha256(ref.encode()).hexdigest(),
                   pdk_files={f.name:digest(f) for f in files}, diode_models=changes, taps=taps,
                   comparison=counts, hard_metal_ports=16, bond_checks=20,
                   controls={'clock_to_reset':'rejected','wrong_diode_length':'rejected'},
                   scope='Magic ngspice() common substrate plus separate metal and pad checks',
                   result='unique match', signoff_ready=False)
    (out/'comparison.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(counts, summary['controls'])


if __name__=='__main__':
    main()
