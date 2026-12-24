"""Offline consistency checks on the checked-in engineering evidence."""
import gzip
from hashlib import sha256
import json
from xml.etree import ElementTree as ET

if __package__:
    from . import reconcile as lvs
else:
    import reconcile as lvs


def verify():
    root = lvs.die/'physical'
    reports = root/'reconciled'
    check = lvs.check

    def data(name):
        return json.loads((reports/name).read_text())

    summary = data('comparison.json')
    check(summary['result']=='unique match' and summary['signoff_ready'] is False, 'scope')
    check(lvs.digest(lvs.die/'reed8_die.gds') == data('gds.json')['sha256'] ==
          summary['gds_sha256'] == lvs.gds_hash, 'GDS')
    check(lvs.digest(lvs.die/'netlist/reed8_die.pnl.v') == summary['pnl_sha256'] ==
          lvs.pnl_hash, 'reference netlist')
    check(sha256(gzip.decompress((root/'gds-lvs/reed8_die.spice.gz').read_bytes())).hexdigest()
          == summary['magic_spice_sha256'] == lvs.ext_hash,'Magic SPICE')
    result = lvs.verify_netgen((reports/'devices.log').read_text(),data('devices.json'))
    check(result==summary['comparison'] and result['devices']==[575]*2 and
          result['nets']==[450]*2 and result['circuits']==30,'device counts')
    check('Final result: Netlists do not match.' in (reports/'miswire.log').read_text()
          and 'Property errors were found' in (reports/'property.log').read_text(),
          'negative controls')
    check(set(summary['taps'])==lvs.pads,'pad coverage')
    for name,info in summary['taps'].items():
        path = reports/(name+'.spice')
        check(info['spice_sha256']==lvs.digest(path) and
              set(info['magic'])==set(info['cdl'])=={'vss','iovss'},name)
        cell = lvs.circuits(path.read_text())[name]
        for rail in ('iovss','vss'):
            check(' '+rail+' sub ptap1 ' in cell,name)
    geo,pins = data('gds.json'),data('metal.json')
    check(geo['pad_continuity'] and geo['centers_match_def'] and
          len(geo['metal_groups'])==summary['hard_metal_ports']==16 and
          len(geo['bond_centers_um'])==summary['bond_checks']==20 and
          geo['bond_layer_area_nm2']['9/0']==65800**2,'bond check')
    check(pins['instances']==pins['view_count']==127264 and pins['pin_samples']==255865 and
          pins['nets']==377 and pins['input_hashes']['reed8_die.pnl.v']==lvs.pnl_hash and
          not any(pins[k] for k in ('no_metal','merged','split','placement_mismatch')),'pins')
    obs = data('obstructions.json')
    check(obs['feedback_sha256']==lvs.digest(root/'feedback.txt') and
          sum(sum(v.values()) for v in obs['center_samples'].values())==obs['marker_count']==14676
          and all(not {'no_shape','unnamed'}.intersection(v)
                  for v in obs['center_samples'].values()),'abstract marker samples')
    r = ET.parse(reports/'antenna.lyrdb').getroot()
    check(r.findtext('top-cell')=='reed8_die' and r.find('items') is not None and
          not r.findall('.//item') and len(r.findall('.//category'))==31,'post-fill antenna')
    diagnostic = reports/'klayout'
    log = (diagnostic/'stock.log').read_text()
    check("Netlists don't match" in log and 'polyres_drw has 0 polygons' in log,
          'archive of stock KLayout failure')
    raw = gzip.decompress((diagnostic/'stock.cir.gz').read_bytes()).decode()
    check('rppd' not in raw and set(lvs.circuits(raw.replace('\n+ ', ' '))['reed8_die']
          .splitlines()[0].split()[2:])==set(lvs.ports),'stock extract')
    probes = data('klayout/resistors.json')
    for cell,n,length in [('sg13g2_RCClampResistor',26,20),('sg13g2_SecondaryProtection',1,2)]:
        before = (diagnostic/(cell+'-original.cir')).read_text()
        after = (diagnostic/(cell+'-diagnostic.cir')).read_text()
        check(probes[cell]['polygon_xor_differences']==0 and probes[cell]['expected_segments']==n
              and 'rppd' not in before and after.count(f'rppd w=1u l={length}u')==n,cell)
    print('Verified archived GDS comparison, pad models, wiring, controls and antenna report.')


if __name__ == '__main__':
    verify()
