"""Validate and package the frozen Reed-8 development snapshot. No upload."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
import tarfile
import zipfile

root = Path(__file__).resolve().parents[1]
die = root/'builds/die'
macro = root/'builds/ihp'
archive = root/'Reed-8-development.zip'


def require(ok, what):
    if not ok:
        raise ValueError(f"Snapshot mismatch in {what}")


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def data(p):
    return json.loads(p.read_bytes())


def check():
    profile = data(root/'build/profile/profile.json')
    for name,h in profile['source_sha256'].items():
        require(h == digest(root/name),name)
    require(Counter(row['status'] for row in profile['checks']) ==
            {'PASS':24,'WARN':1} and profile['ideal_pad_cases']==7, 'SCL profile')
    for row in data(macro/'input-manifest.json'):
        p = root/row['snapshot'].removeprefix('inputs/project/')
        require(digest(p)==row['sha256'],p)
    result = data(macro/'result.json')
    require(result['exit_code']==0 and result['automated_verification']=='PASS'
            and result['complete'] and not result['signoff_ready'],'macro result')
    checks = {i['id']:i['status'] for s in result['stages'] for i in s['checks']}
    require(len(result['required_checks'])==24 and
            all(checks[k]=='PASS' for k in result['required_checks']),'macro checks')
    with tarfile.open(macro/'full-run.tar.gz') as stream:
        prefix = stream.getnames()[0]+'/'
        require(stream.extractfile(prefix+'result.json').read()==(macro/'result.json').read_bytes(),
                'macro result archive')
        for s in result['stages']:
            require(s['status']=='succeeded',s['id'])
            for item in s['artifacts']:
                path,h = item['path'],item['sha256']
                require(sha256(stream.extractfile(prefix+path).read()).hexdigest()==h,path)
                if path.startswith('artifacts/') or path=='input-manifest.json':
                    require(digest(macro/path)==h,path)
    for row in (die/'inputs.sha256').read_text().splitlines():
        h,name = row.split(None,1)
        if not name.startswith('bondpad/'):
            p = (root if name.startswith('rtl/') else root/'ihp')/name
            require(h==digest(p),p)
    audit = data(die/'io-audit/audit.json')
    geometry = data(die/'io-audit/gds.json')
    pins = data(die/'io-audit/metal.json')
    require(geometry['sha256']==digest(die/'reed8_die.gds') and geometry['pad_continuity']
            and geometry['centers_match_def'] and geometry['bounds_um']==[0,0,2000,2000]
            and geometry['direct_instances']['sealring']==1 and audit['pad_count']==20,'GDS')
    for name in ('reed8_die.def','reed8_die.pnl.v'):
        require(digest(die/'netlist'/name)==pins['input_hashes'][name],name)
    require(not any(pins[k] for k in ['placement_mismatch','no_metal','split','merged']) and
            [pins[k] for k in ['instances','pin_samples','nets']]==[481,2299,377],'metal connectivity')
    require(audit['def_sha256']==digest(die/'netlist/reed8_die.def') and
            audit['timing_view_sha256']==digest(die/'io-audit/directional.v'),'DEF or timing view')
    sim = data(die/'simulation/result.json')
    require(sim['netlist_sha256']==audit['netlist_sha256']==digest(die/'netlist/reed8_die.nl.v'),
            'routed netlist')
    for path in [root/'tests/pins_tb.v',root/'ihp/test_adapter.v']:
        require(sim['inputs'][path.name]==digest(path),path)
    require(not sim['failed'] and [c['label'] for c in sim['cases']]==['plain','min','typ','max'],
            'simulation inventory')
    for i,c in enumerate(sim['cases']):
        require(c['passes']==7 and c['fails']==0 and not c['sdf_unmatched'] and
                not c['sdf_errors'] and c['probe'][1]==[0,1437,2250,4018][i],c['label'])
        if i:
            record = sim[c['label']]
            sdf, = (die/'sta').glob('*/'+Path(record['source']).name)
            require(digest(sdf)==record['source_sha256'],sdf)
            corner = sdf.parent.name.removeprefix('nom_')
            timing = (die/'io-audit'/(corner+'.log')).read_text(encoding='utf-8')
            require(timing.count('slack (MET)')==22 and 'VIOLATED' not in timing,corner)
    metrics = data(die/'physical/drc-state.json')['metrics']
    for k in ('route__drc_errors','klayout__antenna_error__count','klayout__density_error__count',
              'klayout__drc_error__count','design__xor_difference__count'):
        require(metrics[k]==0,k)
    lvs = data(die/'physical/lvs-state.json')['metrics']
    require(lvs['design__lvs_error__count']==0 and lvs['magic__illegal_overlap__count']==14676,
            'DEF extraction results, including unresolved overlaps')
    require((die/'physical/feedback.txt').read_bytes().count(b'Illegal overlap')==14676,'feedback')
    direct = data(die/'physical/gds-lvs/state.json')['metrics']
    require(direct['design__lvs_error__count']==60 and direct['magic__illegal_overlap__count']==0,
            'original unmodified LibreLane comparison')
    if __package__:
        from .verify_physical import verify
    else:
        from verify_physical import verify
    verify()
    require(b'equiv "iovss" "vss"' in
            (die/'physical/gds-lvs/isolated/sg13g2_IOPadIn.ext').read_bytes(),'ground reproducer')
    history = root/'build/edge'
    with zipfile.ZipFile(history/'edgeweave-build15.zip') as hw:
        require(hw.testzip() is None and
                json.loads(hw.read('tt_submission/commit_id.json'))['commit']==
                '79fbef546788a34598612b1a79b68fc13a7677db','EdgeWeave build 15')
        for ext,h in [('gds','83a0132fad202db3020e6f1b8fbfc7f5e1af61c2caaa067475c2406b1f546327'),
                      ('v','1abd33783a193b759b895684529f6368c5910fb83bd1214094112aa42b3c89cf')]:
            require(sha256(hw.read('tt_submission/tt_um_edgeweave.'+ext)).hexdigest()==h,ext)
        for f in ('edgeweave.v','tt_um_edgeweave.v'):
            prefix = b'`define EDGEWEAVE_IHP\n' if f=='edgeweave.v' else b''
            require(hw.read('src/'+f)==prefix+(root/'EdgeWeave/rtl'/f).read_bytes(),f)
    with zipfile.ZipFile(history/'precheck-build15.zip') as pre:
        require(pre.testzip() is None and pre.read('results.md').count('✅'.encode())==10,
                'original precheck')
    for log in ('regression.log','routed-final.log'):
        require(b'256 replies, 32 prefix faults and clean restart' in (history/log).read_bytes(),log)
    for log, count in [('bridge.log',256),('bridge-routed.log',6)]:
        require(f'{count} inputs, phase and HALT faults, clean retry'.encode() in
                (history/log).read_bytes(),log)
    require((root/'build/formal.log').read_bytes().count(b'no model found: SUCCESS!')==2,'SAT')
    require((root/'build/regression.log').read_bytes().count(b'PASS 540027 clock edges')==2,'logic')
    require((root/'build/tile.log').read_bytes().count(b'PASS:')==14 and
            b'TESTS=1 PASS=1 FAIL=0' in (root/'build/cocotb.log').read_bytes(),'tile')
    with zipfile.ZipFile(root/'Reed-8-TTIHP27a-overlay.zip') as tile:
        require(len(tile.namelist())==5 and tile.testzip() is None,'tile archive')
        sources = [root/'rtl/reed8.v',root/'rtl/reed8_chip.v',root/'tiny/wrapper.v']
        require(tile.read('src/project.v')==b'\n'.join(p.read_bytes() for p in sources),'tile source')
        for name in ['info.yaml','docs/info.md','test/test.py','test/tb.v']:
            require(tile.read(name)==(root/'tiny'/Path(name).name).read_bytes(),name)
    print('Verified snapshot hashes, scope, passing results and recorded exceptions. No signoff.')


def selected():
    files = set()
    for name in ('README.md SCL.md BUILD.md BRINGUP.md SUBMIT.md RESULTS.md LVS.md .gitignore .gitattributes Makefile '
                 'synth.ys chip.toml ihp.toml pads.toml reed.py run_reed8.py Reed-8-TTIHP27a-overlay.zip '
                 'EdgeWeave-competition.zip EdgeWeave-parallel.patch build/tile-lint.log '
                 'build/sum.hex build/demo.vcd build/versions.txt build/regression.log build/formal.log '
                 'build/model.log build/synth.log build/host_synth.log build/chip_synth.log build/structure.json '
                 'build/ihp-structure.json build/ihp-doctor.json build/tile.log build/cocotb.log build/tt_synth.log '
                 'builds/ihp/input-manifest.json builds/ihp/result.json builds/ihp/full-run.tar.gz '
                 'builds/ihp/resolved-project.json builds/ihp/resolved-toolchain.json').split():
        files.add(root/name)
    for folder in ('.github/workflows','scripts','docs','examples','formal','host','ihp','rtl','tests','bridge',
                   'tiny','build/profile','build/stress','builds/ihp/artifacts','builds/die'):
        for p in (root/folder).rglob('*'):
            if (p.is_file() and not p.is_symlink() and '__pycache__' not in p.parts and
                p.name not in ('preseal.gds','sim') and not p.name.startswith('_env_') and
                not any(part.startswith('reed8.') and len(part)==14 for part in p.parts)):
                files.add(p)
    with zipfile.ZipFile(root/'EdgeWeave-competition.zip') as src:
        for name in src.namelist():
            p = root/'EdgeWeave'/name
            require(p.resolve().is_relative_to((root/'EdgeWeave').resolve()) and
                    src.read(name)==p.read_bytes().replace(b'\r\n',b'\n'),name)
            files.add(p)
    for f in ('edgeweave-build15.zip precheck-build15.zip regression.log routed-final.log '
              'timing.vcd parallel.log parallel.ew load.txt bridge.log bridge-routed.log boot.ew').split():
        files.add(root/'build/edge'/f)
    return sorted(files)


def package():
    rows = []
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for p in selected():
            rel = p.relative_to(root).as_posix()
            z.write(p,rel)
            rows.append(digest(p)+'  '+rel+'\n')
        z.writestr('SHA256SUMS',''.join(rows))
    with zipfile.ZipFile(archive) as z:
        require(z.testzip() is None,'CRC')
        for row in z.read('SHA256SUMS').decode().splitlines():
            h,path = row.split('  ',1)
            require(sha256(z.read(path)).hexdigest()==h,path)
    print(len(rows),'verified files',archive.stat().st_size,'bytes',digest(archive))


if __name__=='__main__':
    check()
    if '--zip' in sys.argv:
        package()
