#!/usr/bin/env python3
"""Self-test of the template on a temporary copy (no jobs, no OpenFOAM, about 20 s):  python3 tests/run_tests.py [-v]

1 baseline dictionaries = validated case T03 (tests/reference_T03)   2 independence of the original folder
3 examples A and B change only what they should                     4 invalid configurations are refused
5 existing names are protected                                      6 clean: boundaries, in PREVIEW mode only
The clean command is never called with --yes here, so this test deletes no case.
"""
from pathlib import Path
import json, os, re, shutil, subprocess, sys, tempfile

SRC = Path(__file__).resolve().parent.parent
V = '-v' in sys.argv
res = []


def ok(name, cond, detail=''):
    res.append(bool(cond)); print('%s  %s' % ('PASS' if cond else 'FAIL', name))
    if detail and (V or not cond): print('      ' + str(detail).strip().replace('\n', '\n      '))


def strip(t):   # comments and blank space do not matter to OpenFOAM
    return ' '.join(re.sub(r'/\*.*?\*/', '', re.sub(r'//[^\n]*', '', t), flags=re.S).split())


def main(tmp):
    T = tmp/'copy'
    shutil.copytree(SRC, T, ignore=shutil.ignore_patterns('runs', '__pycache__'))
    env = {k: v for k, v in os.environ.items() if k != 'THREEBOX_RUNS'}
    # a stand-in for squeue, so that the test does not depend on the real queue
    (tmp/'bin').mkdir(); (tmp/'bin/squeue').write_text('#!/bin/sh\ntest -f "%s/queue" && cat "%s/queue"\nexit 0\n' % (tmp, tmp)); (tmp/'bin/squeue').chmod(0o755)
    env['PATH'] = '%s:%s' % (tmp/'bin', env['PATH'])

    def run(*a):
        r = subprocess.run([str(T/'threebox'), *a], cwd=T, env=env, capture_output=True, text=True)
        return r.returncode, r.stdout+r.stderr

    # ------------------------------------------------ 1
    rc, out = run('generate', 'baseline'); C = T/'runs/baseline'; ok('baseline generates', rc == 0, out)
    REF = T/'tests/reference_T03'; same = 0
    for f in sorted(p.relative_to(REF).as_posix() for p in REF.rglob('*') if p.is_file()):
        if f in ('MyVar.txt', 'generation.json', 'runMesh.sh', 'runCase.sh', 'b1/constant/waveProperties') or f.startswith('b1/waveGaugesNProbes'):
            continue   # compared below, or written later by the waves2Foam tools
        a, b = (REF/f).read_text(), (C/f).read_text()
        if f == 'b1/system/decomposeParDict':   # runCase.sh had already written the 384-rank split into the reference
            a, b = (re.sub(r'(numberOfSubdomains )\d+|(n +)\([^)]*\)', 'X', strip(x)) for x in (a, b))
        if a == b: same += 1
        else: ok('identical to T03: '+f, False)
    ok('%d dictionaries and reports identical to validated case T03' % same, same >= 35)
    sys.path.insert(0, str(T/'scripts')); sys.dont_write_bytecode = True
    from foam_dict import entries
    ref, new = ({k: v[2] for k, v in entries((p/'MyVar.txt').read_text()).items() if not k.startswith('LC_')} for p in (REF, C))
    val = lambda x: re.sub(r'\s+', ' ', x)
    diff = {k: (ref.get(k), new.get(k)) for k in set(ref) | set(new) if val(ref.get(k, '-')) != val(new.get(k, '-'))}
    other = {k: v for k, v in diff.items() if v[0] is not None and k != 'loadCase'}
    ok('all %d validated parameter values kept' % (len(ref)-1), not other, other)
    if V: print('      keys added by the template: ' + ', '.join(sorted(k for k, v in diff.items() if v[0] is None)))
    for s in ('runMesh.sh', 'runCase.sh'):
        code = lambda t: [l for l in t.splitlines() if l.strip() and not re.match(r'\s*#(?!SBATCH)', l)]
        a, b = code((REF/s).read_text()), code((C/s).read_text())
        if V: print('      %s removed: %s\n      %s added:   %s' % (s, [l for l in a if l not in b], s, [l for l in b if l not in a]))
        cmds = lambda t: [l for l in t if re.match(r'\s*(srun|blockMesh|snappy|decompose|reconstruct|merge|checkMesh|topoSet|setFields|wave|setWave)', l)]
        ok('%s: same OpenFOAM commands in the same order' % s, cmds(a) == cmds(b), (cmds(a), cmds(b)))
    # ------------------------------------------------ 2
    bad = []
    for p in T.rglob('*'):
        if p.is_file() and not p.is_relative_to(T/'tests') and p.suffix != '.md':
            t = p.read_text(errors='replace')
            if str(SRC) in t: bad.append('%s mentions %s' % (p.relative_to(T), SRC))
            if p.suffix in ('.sh', '.env') or 'inputs' in p.parts:
                bad += ['%s: %s' % (p.relative_to(T), l.strip()[:120]) for l in t.splitlines() if re.search(r'exp_validation|three_box/(test|baseline)|\.\./test/', l)]
    ok('no reference to the original project in the copied template', not bad, '\n'.join(bad))
    ok('no symbolic links in the template', not [p for p in T.rglob('*') if p.is_symlink()])
    # ------------------------------------------------ 3
    def changed(case):
        fs = {p.relative_to(q).as_posix() for q in (C, case) for p in q.rglob('*') if p.is_file()}
        return {f for f in fs if (C/f).read_text() != (case/f).read_text()} - {'generation.json', 'resolved.json', 'overrides.cfg', 'history.log', 'runMesh.sh', 'runCase.sh', 'MyVar.txt', 'mesh_report.json'}
    rc, out = run('new', 'A_T2.0', '--from', 'config/examples/A_period.cfg'); rc2, out2 = run('generate', 'A_T2.0'); A = T/'runs/A_T2.0'
    ok('example A generates', rc == rc2 == 0, out+out2)
    want = {'b1/constant/probeDefinitions', 'b1/constant/waveProperties.input', 'b1/system/blockMeshDict', 'b1/system/snappyHexMeshDict', 'b1/system/decompRatio'}
    ok('A changes the wave, the flume mesh and the gauges only', changed(A) == want, changed(A) ^ want)
    r = json.loads((A/'resolved.json').read_text()); b = json.loads((C/'resolved.json').read_text())
    ok('A: one input changed, springs unchanged', list(r['changed_from_baseline']) == ['wavePeriod'] and r['derived']['springs'] == b['derived']['springs'])
    rc, out = run('new', 'B_gap0.25', '--from', 'config/examples/B_spacing.cfg'); rc2, out2 = run('generate', 'B_gap0.25'); B = T/'runs/B_gap0.25'
    ok('example B generates', rc == rc2 == 0, out+out2)
    want = {'b1/constant/dynamicMeshDict', 'f1/system/blockMeshDict', 'f3/system/blockMeshDict', 'mooring_report.json'}
    ok('B changes modules B1/B3 and the springs only', changed(B) == want, changed(B) ^ want)
    s = json.loads((B/'resolved.json').read_text())['derived']['springs']; s0 = b['derived']['springs']
    ok('B: pretension and stiffness kept, connectors 0.05 m longer', all(abs(s[k]['T0_N']-s0[k]['T0_N']) < 1e-9 and s[k]['k_N_per_m'] == s0[k]['k_N_per_m'] and
       abs(s[k]['L_m']-s0[k]['L_m']-(0.05 if k[0] == 'C' else 0)) < 1e-9 for k in s))
    (T/'config/cases/perbody.cfg').write_text('bodyOverrides { B2 { mass 30; draft 0.12; CoGz -0.055; } }\nspringOverrides { C4 { stiffness 60000; } }\n')
    rc, out = run('generate', 'perbody'); d = (T/'runs/perbody/b1/constant/dynamicMeshDict').read_text() if rc == 0 else ''
    ok('per-module and per-spring overrides reach dynamicMeshDict', d.count('mass            $moduleMass;') == 2 and 'mass            30;' in d and '(0 0 -0.055)' in d and 'stiffness          60000;' in d, out)
    # ------------------------------------------------ 4
    for text, expect in (
            ('waveheight 0.04;', 'did you mean waveHeight'), ('wavePeriod two;', 'not a number'), ('wavePeriod -1;', 'allowed range'),
            ('wavePeriod 2.0', 'does not end with ;'), ('wavePeriod 2.0\nwaveHeight 0.04;', 'missing'), ('wavePeriod 2; wavePeriod 3;', 'more than once'),
            ('moduleCentresX (0.45 0 -0.45);', 'intersect'), ('moduleCentresX (0.6 0 -0.6);', 'meshes overlap'), ('moduleCentresX (1.2 0 -1.2);', 'outside bodyRegionHalfLength'),
            ('moduleCentresX (-0.7 0 0.7);', 'weather-side'), ('moduleMass 30;', 'does not balance'), ('moduleDraft 0.25;', 'draft'),
            ('moduleCoGz 0.09; moduleSize (0.2 0.5 0.2); moduleMass 10;', 'unstable'), ('waveHeight 0.7;', 'breaking limit'), ('waveHeight 0.12;', 'dampingZMin'),
            ('runMaxDeltaT 3e-3;', 'unstable'), ('nAlphaSubCycles 2;', 'CrankNicolson'), ('bodyAccelerationRelaxation 0.8;', 'diverged'),
            ('moduleInertia (0.6 0 0 0.6 0);', 'needs 6 numbers'), ('solverApp overInterDyMFoam;', 'allowed values'),
            ('bodyOverrides { B4 { mass 25; } }', 'B1|B2|B3'), ('springOverrides { C1 { length 0.3; } }', 'follows from the module positions'),
            ('runWallTime 40h;', 'HH:MM:SS'), ('smokeRanks 96;', 'at most 48'), ('#include "/etc/passwd"', 'not allowed'), ('turbulenceSimulationType RAS;', 'allowed values')):
        (T/'config/cases/bad.cfg').write_text(text+'\n'); rc, out = run('generate', 'bad')
        ok('refused: %s' % text.replace('\n', ' ')[:60], rc != 0 and expect in out and 'Traceback' not in out and not (T/'runs/bad').exists(), out)
    # ------------------------------------------------ 5
    before = (A/'MyVar.txt').read_bytes()
    rc, out = run('generate', 'A_T2.0'); ok('existing case is not overwritten', rc != 0 and 'exists already' in out and (A/'MyVar.txt').read_bytes() == before, out)
    rc, out = run('new', 'A_T2.0'); ok('existing configuration is not overwritten', rc != 0 and 'exists already' in out, out)
    for n in ('../x', '/tmp/x', '..', 'a b', '-x', 'config'):
        rc, out = run('new', '--', n); ok('invalid name refused: "%s"' % n, rc != 0 and 'Traceback' not in out, out)
    # ------------------------------------------------ 6 (preview only)
    count = lambda p: sum(1 for _ in p.rglob('*'))
    n0 = count(A); rc, out = run('clean', 'A_T2.0')
    ok('clean previews by default and lists only the named case', rc == 0 and 'PREVIEW' in out and re.findall(r'would delete (\S+):', out) == [str(A.resolve())] and count(A) == n0, out)
    for n in ('..', '../config', 'config', 'nothing_here'):
        rc, out = run('clean', '--', n); ok('clean preview refuses "%s"' % n, rc != 0 and 'would delete' not in out, out)
    ext = tmp/'external'; ext.mkdir(); (T/'runs/link').symlink_to(ext)
    rc, out = run('clean', 'link'); ok('clean preview refuses a linked case', rc != 0 and 'symbolic link' in out, out)
    (T/'runs/foreign').mkdir(); rc, out = run('clean', 'foreign'); ok('clean preview refuses folders not made by the template', rc != 0 and 'not generated' in out, out)
    (tmp/'queue').write_text('123|RUNNING|x|%s\n' % (B/'smoke')); rc, out = run('clean', 'B_gap0.25'); ok('clean preview refuses while a job is active', rc != 0 and '123' in out, out); (tmp/'queue').write_text('')
    (A/'MyVar.txt').write_bytes(before+b'\n'); r = subprocess.run([sys.executable, 'check_config.py'], cwd=A, capture_output=True, text=True); ok('edited snapshot is detected', r.returncode != 0 and 'changed' in r.stderr)
    rc, out = run('submit', 'baseline'); ok('submit refuses a case without mesh', rc != 0 and 'mesh' in out, out)
    rc, out = run('restart', 'baseline'); ok('restart refuses a case that never ran', rc != 0 and 'never started' in out, out)


with tempfile.TemporaryDirectory(prefix='threebox_test_') as t:
    main(Path(t))
print('\nSELF-TEST: %s (%d of %d)' % ('PASS' if all(res) else 'FAIL', sum(res), len(res)))
sys.exit(not all(res))
