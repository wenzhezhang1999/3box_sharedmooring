#!/usr/bin/env python3
"""Check the results of a smoke test (run by runSmoke.sh inside runs/NAME/smoke). Writes smoke_report.txt."""
from pathlib import Path
import json, math, re, sys

R = Path(__file__).resolve().parent
PP = R/'b1/postProcessing'
half, end = float(sys.argv[1]), float(sys.argv[2])
gen = json.loads((R/'generation.json').read_text()); moor = json.loads((R/'mooring_report.json').read_text())['springs']
results = []


def check(name, ok, detail=''):
    results.append((bool(ok), name, detail))


def rows(folder, name):
    out = []
    d = PP/folder
    for t in sorted((x for x in d.iterdir() if x.is_dir()), key=lambda x: float(x.name)) if d.is_dir() else []:
        if (t/name).is_file():
            for l in (t/name).read_text().splitlines():
                try:
                    out.append([float(x) for x in l.split()])
                except ValueError:
                    pass
    return [r for r in out if r and r[0] >= 0]


logs = sorted((R/'b1').glob('log.waveDyMFoam_from_*'), key=lambda p: float(p.name.split('_')[2]))
check('two solver runs', len(logs) == 2, ', '.join(l.name for l in logs))
last = 0.0
for k, l in enumerate(logs):
    t = l.read_text(errors='replace')
    exe = re.search(r'^Exec\s+: (\S+)', t, re.M); n = re.search(r'^nProcs : (\d+)', t, re.M)
    times = [float(x) for x in re.findall(r'^Time = ([0-9.e+-]+)', t, re.M)]
    check('run %d executable is waveDyMFoam' % (k+1), exe and exe.group(1).endswith('/waveDyMFoam'), '%s, %s ranks' % (exe and exe.group(1), n and n.group(1)))
    check('run %d ended normally' % (k+1), re.search(r'^End\s*$', t, re.M) and 'FOAM FATAL' not in t)
    check('run %d time advances' % (k+1), len(times) > 1 and all(b > a for a, b in zip(times, times[1:])) and times[0] > last-1e-12,
          '%d steps, t = %g ... %g s' % (len(times), times[0], times[-1]) if times else 'no time steps')
    last = times[-1] if times else last
check('restart continues from t = %g' % half, len(logs) == 2 and abs(float(logs[1].name.split('_')[2])-half) < 1e-9)
check('end time %g s reached' % end, abs(last-end) < 1e-9)
for i, b in enumerate(gen['bodies'], 1):
    m = rows('rigidBodyMotionMotion', 'B%dMotion.dat' % i)
    ok = len(m) > 1 and m[-1][0] > half and all(math.isfinite(v) for r in m for v in r)
    top = max((abs(r[j]) for r in m for j in (2, 4, 6)), default=9)
    check('B%d motion recorded, small at rest' % i, ok and top < 1e-3, '%d rows, max |surge, heave, pitch| %.1e' % (len(m), top))
    f = rows('rigidBodyMotionDynamics', 'B%dDynamics.dat' % i)
    fz = f[-1][7] if f else 0
    check('B%d fluid load close to the weight' % i, f and abs(fz-9.81*b['mass']) < 0.1*9.81*b['mass'], 'Fz %.2f N, weight %.2f N' % (fz, 9.81*b['mass']))
for s in moor:
    q = rows('sharedLinearSpringDynamics', s['name']+'Dynamics.dat')
    T = math.sqrt(sum(v*v for v in q[-1][4:7])) if q else 0
    check('%s tension recorded' % s['name'], len(q) > 1 and abs(T-s['T0']) < max(0.05*s['T0'], 0.5), '%.3f N (static %.3f N)' % (T, s['T0']))
for g in ('gaugesCentre', 'gaugesSide'):
    q = rows(g, 'surfaceElevation.dat')
    check('%s recorded in both runs' % g, len(q) >= 2 and q[-1][0] > half and any(r[0] <= half+1e-9 for r in q), '%d rows, %d gauges, last t = %g s' % (len(q), len(q[0])-1 if q else 0, q[-1][0] if q else 0))
new = max((l.stat().st_mtime for l in logs), default=0)
for f in ('motions_B1.csv', 'motions_B2.csv', 'motions_B3.csv', 'loads_B1.csv', 'tensions.csv', 'wave_gaugesCentre.csv', 'wave_gaugesSide.csv', 'summary.json'):
    p = R/'postprocess'/f
    check('postprocess/%s is new' % f, p.is_file() and p.stat().st_size > 50 and p.stat().st_mtime >= new-1)
bad = [r for r in results if not r[0]]
text = '\n'.join('%s  %s%s' % ('PASS' if ok else 'FAIL', n, '   [%s]' % d if d else '') for ok, n, d in results)
text += '\nSMOKE TEST: %s (%d of %d checks)\n' % ('FAIL' if bad else 'PASS', len(results)-len(bad), len(results))
(R/'smoke_report.txt').write_text(text); print(text)
sys.exit(1 if bad else 0)
