"""Replay the pin test on the full IHP routed netlist, including pad paths."""
from pathlib import Path
import json
import os
import re
import sys
import tempfile
import tomllib
from chipflow.signoff import sim
from chipflow.runner.execution import sha256_file

root = Path(__file__).resolve().parents[1]
run = Path(sys.argv[1]).resolve()
flow = run/'runs/die'
tc = tomllib.loads(Path(os.environ['CHIPFLOW_TOOLCHAIN']).read_text())
libs = Path(tc['pdk']['root'])/'ihp-sg13g2/libs.ref'
out = Path(tempfile.mkdtemp(prefix='simulation-', dir=run))
print(out, flush=True)
nl, = flow.glob('*-openroad-fillinsertion/reed8_die.nl.v')
record = {'netlist_sha256': sha256_file(nl), 'cases': []}
record['standard_cells'] = sim.icarus_cell_models(
    libs/'sg13g2_stdcell/verilog/sg13g2_stdcell.v', out/'cells.v')
files = [out/'cells.v', libs/'sg13g2_io/verilog/sg13g2_io.v',
         run/'bondpad/vh/bondpad_70x70_novias.v', nl,
         root/'ihp/test_adapter.v', root/'tests/pins_tb.v']
record['inputs'] = {f.name:sha256_file(f) for f in files}
errors = []
for kind, speed in [('plain',None),('min','fast'),('typ','typ'),('max','slow')]:
    sdf = None
    if speed:
        original, = flow.glob(f'*-openroad-stapostpnr/nom_{speed}*/*.sdf')
        copy = out/f'{kind}.sdf'
        record[kind] = sim.icarus_sdf(original,copy)
        # Icarus cannot annotate inout-to-inout interconnects at the die
        # boundary. Drop only literal zero-delay pad links from this copy.
        # Pad IOPATH arcs and all nonzero net delays are kept.
        lines = copy.read_text().splitlines(keepends=True)
        omitted = [line for line in lines if '.pad ' in line and re.fullmatch(
            r'\s*\(INTERCONNECT \S+ \S+ \(0\.000:0\.000:0\.000\)\)\s*', line)]
        if len(omitted) != 30:
            raise ValueError('unexpected pad interconnect inventory')
        copy.write_text(''.join(line for line in lines if line not in omitted))
        record[kind]['omitted_zero_delay_pad_links'] = omitted
        record[kind]['simulated_sha256'] = sha256_file(copy)
        sdf = sim.SdfRun(kind,copy)
    helper = sim.helper_module('pins_tb.dut',sdf,'clk',('tx','phase','halted','diag_out'),
                               sdf_scope='pins_tb.dut.die')
    case = sim.run_case(out,kind,Path(tc['simulator']['iverilog']),Path(tc['simulator']['vvp']),
                        files,['pins_tb'],helper,sdf_kind=kind if speed else None)
    stderr = out/kind/'sim.stderr.log'
    if stderr.exists() and 'error' in stderr.read_text().lower():
        case['error'] = 'see simulator stderr'
    record['cases'].append(case)
    print(kind, str(case)[:550], flush=True)
    if (case.get('error') or case['passes'] != 7 or case['fails'] or
            case['sdf_errors'] or case['sdf_unmatched'] or not case['probe'] or
            not case['probe'][0] or (case['probe'][1] <= 0 if speed else case['probe'][1] != 0)):
        errors.append(kind)
record['failed'] = errors
(out/'result.json').write_text(json.dumps(record,default=str,indent=2)+'\n')
if errors:
    sys.exit(f'Failed runs: {errors}')
