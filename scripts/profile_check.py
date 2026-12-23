"""PDK-free chipflow profile checks. Never fabricates a toolchain or a layout."""
from dataclasses import asdict
import csv
from hashlib import sha256
import json
from pathlib import Path
import subprocess

import chipflow
from chipflow.config.pads import load_pad_map, validate_pads, build_pad_plan
from chipflow.config.project import load_project
from chipflow.stages.design_model import load_design, check_design
from chipflow.targets.scl_c1d.profile import load_profile
from chipflow.targets.scl_c1d.stages.constraints import build_constraints
from chipflow.targets.scl_c1d.stages.simulation import pad_shell
from chipflow.targets.scl_c1d.stages.wrapper import generate_wrapper


def run(*args):
    return subprocess.run(args, check=True, text=True, stdout=subprocess.PIPE).stdout


def main():
    p = load_project('chip.toml')
    profile = load_profile()
    pads = load_pad_map(p.pads)
    if (profile.profile, profile.frame, profile.profile_version, profile.die_um) != (
            p.technology, p.frame, p.profile_version, 2000.0):
        raise ValueError('wrong target')
    out = Path('build/profile')
    out.mkdir(parents=True, exist_ok=True)
    if p.defines or p.parameters or p.include_dirs or p.extra_files:
        raise ValueError('this check only supports the plain Reed-8 sources')
    sources = [s.relative_to(p.directory).as_posix() for s in p.sources]
    script = ('read_verilog ' + ' '.join(sources) + f'; hierarchy -check -top {p.top}; '
              'proc; flatten; memory; opt_clean; check -assert; write_json build/profile/elab.json')
    (out / 'yosys.log').write_text(run('yosys', '-p', script))
    netlist = json.loads((out / 'elab.json').read_text())
    # Newer Yosys versions retain non-electrical hierarchy metadata. The
    # chipflow reader expects binary parameters on every cell it sees.
    cells = netlist['modules'][p.top]['cells']
    for name, cell in list(cells.items()):
        if cell['type'] == '$scopeinfo' and not cell['connections']:
            del cells[name]
    design = load_design(netlist, p.top)
    rows = list(check_design(design, p.clock, p.reset)) + list(validate_pads(pads, profile, design))
    if any(row.status.value != 'PASS' for row in rows):
        raise ValueError([asdict(r) for r in rows if r.status.value != 'PASS'])
    plan = build_pad_plan(pads, profile)
    ports = {name: asdict(port) for name, port in design.ports.items()}
    constraints = build_constraints(p, profile, plan, ports)
    if constraints.failed:
        raise ValueError(constraints.rows)
    rows.extend(constraints.rows)
    (out / 'preview.sdc').write_text(constraints.text)
    (out / 'pads.json').write_text(json.dumps(plan, indent=2) + '\n')

    # Logic-only exercise of the two inversions. Driver pin aliases are
    # simulation names. The physical flow reads actual names from Liberty.
    wrapper = generate_wrapper(p.top, ports, plan, profile, {'INVR04': ('sim_in','sim_out')})
    model_pads = []
    with (out / 'pad-map.csv').open('w', newline='') as f:
        table = csv.writer(f)
        table.writerow(('slot','side','port_or_net','direction','cell','driver'))
        for pad in plan['pads']:
            table.writerow((pad['slot'], pad['side'], pad.get('port',pad.get('net')),
                            pad.get('direction','power'), pad['cell'], pad.get('driver','')))
            if pad['kind'] == 'power':
                continue
            port = pad['port']
            is_out = pad['direction'] == 'output'
            core = port.replace('[','_b[') if '[' in port else port + '_b'
            model_pads.append(dict(port=port, core_port=core if is_out else port,
                                   dir='out' if is_out else 'in', cell=pad['cell']))
    shell = pad_shell('reed8_pad_test', wrapper.top, model_pads, profile)
    model = ('// Logic only. No library models, timing, loads or physical cells.\n'
             'module INVR04(input wire sim_in, output wire sim_out); assign sim_out = ~sim_in; endmodule\n'
             + wrapper.text + shell)
    (out / 'ideal_pads.v').write_text(model)
    test = p.verification.rtl_tests[0]
    tb = test.path.read_text()
    if tb.count('reed8_chip dut') != 1:
        raise ValueError('testbench DUT changed')
    (out / 'tb.v').write_text(tb.replace('reed8_chip dut', 'reed8_pad_test dut'))
    run('iverilog', '-g2012', '-s', 'pins_tb', '-o', str(out/'sim'), *sources,
        str(out/'ideal_pads.v'), str(out/'tb.v'))
    log = run('vvp', str(out/'sim'))
    if log.count('PASS:') != test.expected_passes or 'FAIL:' in log:
        raise RuntimeError(log)
    (out / 'simulation.log').write_text(log)

    fg = profile.frame_geometry
    pitch = profile.technology_geometry.site_width_um
    sites = round((fg.block_hi_um - fg.block_lo_um) / pitch)
    report = dict(scope='public SCL C1D profile and ideal logic only',
                  chipflow=chipflow.__version__, profile_sha256=profile.sha256,
                  yosys=run('yosys','-V').strip(), die_um=profile.die_um,
                  rows=fg.row_count, sites_per_row=sites,
                  raw_site_area_um2=round(sites * fg.row_count * pitch * fg.row_height_um, 2),
                  source_sha256={s.relative_to(p.directory).as_posix(): sha256(s.read_bytes()).hexdigest()
                                 for s in p.dependencies},
                  checks=[asdict(r) for r in rows], ideal_pad_cases=test.expected_passes,
                  signoff_ready=False, physical_implementation='NOT RUN',
                  limitations=['No SCL PDK, pad timing, mapping, routing or signoff.',
                               'Site capacity excludes routing and occupancy margins.',
                               'SCL-C1D-RCX-001 requires extraction correlation.'])
    (out/'profile.json').write_text(json.dumps(report, indent=2) + '\n')
    for item in report['checks']:
        print(item['id'], getattr(item['status'], 'value', item['status']), item['message'])
    print(log, end='')


if __name__ == '__main__':
    main()
