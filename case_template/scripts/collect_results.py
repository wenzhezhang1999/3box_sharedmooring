#!/usr/bin/env python3
"""Collect the results of every post-processed case into one table (any wave condition, no experiment needed).

  ./threebox collect        (after ./threebox post NAME for each case)
  python3 scripts/collect_results.py --root ../runs [--pattern '*'] [--out results_collected]

For each case: wave period T, target height H, incident height beside B1, and per module (B1 weather side, B2 middle,
B3 lee side) the first-harmonic amplitudes over the analysis window of postprocess/summary.json:
  surge at z = motionRefZ of the case, surge at the CoG, heave, pitch,
  and the RAOs  surge/A, heave/A [m/m], pitch/(k A) [-], with A = H/2 and k the wave number.
Line and connector tensions M1-M6, C1-C4: mean, first-harmonic amplitude, min, max.
Writes <out>.csv and <out>_RAO.png (RAO against period, one point per case).
"""
from pathlib import Path
import argparse, json, math, re
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument('--root', default=str(Path(__file__).resolve().parent.parent))
ap.add_argument('--pattern', default='*')
ap.add_argument('--out', default='results_collected')
a = ap.parse_args()
ROOT = Path(a.root)


def csv(path):
    with open(path) as f:
        head = f.readline().strip().split(',')
    arr = np.atleast_2d(np.genfromtxt(path, delimiter=',', skip_header=1))
    return {k: arr[:, i] for i, k in enumerate(head)}


def fit1(t, y, T):
    w = 2*math.pi/T
    A = np.column_stack([np.ones_like(t), np.cos(w*t), np.sin(w*t)])
    c = np.linalg.lstsq(A, y, rcond=None)[0]
    return float(np.hypot(c[1], c[2]))


def wavenumber(T, d, g=9.81):
    w = 2*math.pi/T; k = w*w/g
    for _ in range(200):
        k = w*w/(g*math.tanh(k*d))
    return k


rows = []
for case in sorted(p for p in ROOT.glob(a.pattern) if (p/'postprocess'/'summary.json').is_file()):
    S = json.loads((case/'postprocess'/'summary.json').read_text())
    var = (case/'MyVar.txt').read_text()
    num = lambda k: float(re.search(r'^%s\s+([-0-9.eE+]+)' % k, var, re.M).group(1))
    T, H = S['period_s'], S['target_height_m']; t0, t1 = S['window']
    d = num('waterDepth'); k = wavenumber(T, d, num('gravityAcc')); A = H/2
    r = {'case': case.name, 'T_s': T, 'H_target_m': H, 'wavelength_m': 2*math.pi/k,
         'window_start_s': t0, 'window_end_s': t1, 'fairleadZ_m': num('fairleadZ'), 'surge_ref_z_m': S['surge_ref_z_m']}
    if not (case/'postprocess'/'wave_gaugesSide.csv').is_file():
        continue   # wave-only slice
    x1 = float(re.search(r'^moduleCentresX\s+\(\s*([-0-9.eE+]+)', var, re.M).group(1))
    side = csv(case/'postprocess'/'wave_gaugesSide.csv')
    g = min((n for n in side if n.startswith('eta_')), key=lambda n: abs(float(n.split('_x')[1].split('_y')[0])-x1))
    m = (side['t_s'] >= t0) & (side['t_s'] <= t1)
    r['H_incident_B1_m'] = 2*fit1(side['t_s'][m], side[g][m], T)
    for b in ('B1', 'B2', 'B3'):
        p = case/'postprocess'/('motions_%s.csv' % b)
        if not p.is_file():
            continue
        c = csv(p); m = (c['t_s'] >= t0) & (c['t_s'] <= t1); t = c['t_s'][m]
        xm = c['x_ref_m'][m]
        r[b+'_surge_ref_m'] = fit1(t, xm, T)
        r[b+'_surge_cog_m'] = fit1(t, c['x_cog_m'][m], T)
        r[b+'_heave_m'] = fit1(t, c['z_cog_m'][m], T)
        r[b+'_pitch_deg'] = fit1(t, c['Ry_deg'][m], T)
        r[b+'_RAO_surge'] = r[b+'_surge_ref_m']/A
        r[b+'_RAO_heave'] = r[b+'_heave_m']/A
        r[b+'_RAO_pitch'] = math.radians(r[b+'_pitch_deg'])/(k*A)
    for n, v in S['tensions'].items():
        r[n+'_mean_N'] = v['mean_N']; r[n+'_amp1_N'] = v['amp1_N']; r[n+'_min_N'] = v['min_N']; r[n+'_max_N'] = v['max_N']
    rows.append(r)

if not rows:
    raise SystemExit('no post-processed cases matching %s in %s (run ./threebox post NAME first)' % (a.pattern, ROOT))
keys = list(dict.fromkeys(k for r in rows for k in r))
out = ROOT/(a.out+'.csv')
with open(out, 'w') as f:
    f.write(','.join(keys)+'\n')
    for r in rows:
        f.write(','.join(('%.6g' % r[k]) if isinstance(r.get(k), float) else str(r.get(k, '')) for k in keys)+'\n')
print('written', out, '(%d cases)' % len(rows))
for r in rows:
    print('%-22s T=%.3f H=%.3f  B1 surge %.1f mm heave %.1f mm pitch %.2f deg  M2 %.2f N  C4 %.2f N' % (
        r['case'], r['T_s'], r['H_target_m'], 1e3*r.get('B1_surge_ref_m', np.nan), 1e3*r.get('B1_heave_m', np.nan),
        r.get('B1_pitch_deg', np.nan), r.get('M2_amp1_N', np.nan), r.get('C4_amp1_N', np.nan)))

try:
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
except ImportError:
    raise SystemExit('matplotlib not loaded: table written, no figure')
fig, ax = plt.subplots(1, 4, figsize=(18, 4))
for i, (q, lab) in enumerate([('RAO_surge', 'surge / A (z = motionRefZ)'), ('RAO_heave', 'heave / A'), ('RAO_pitch', 'pitch / (kA)')]):
    for b, mk in (('B1', 'o'), ('B2', 's'), ('B3', '^')):
        x = [r['T_s'] for r in rows if b+'_'+q in r]; y = [r[b+'_'+q] for r in rows if b+'_'+q in r]
        ax[i].plot(x, y, mk, label=b)
    ax[i].set_title(lab); ax[i].set_xlabel('T [s]'); ax[i].grid(alpha=.3)
for n, mk in (('M2', 'o'), ('M3', 's'), ('C4', '^')):
    ax[3].plot([r['T_s'] for r in rows], [r[n+'_amp1_N']/r['H_target_m']*0.03 for r in rows], mk, label=n)
ax[3].set_title('tension amplitude, scaled to H = 0.03 m [N]'); ax[3].set_xlabel('T [s]'); ax[3].grid(alpha=.3)
for x in ax:
    x.legend(fontsize=8)
fig.tight_layout(); fig.savefig(ROOT/(a.out+'_RAO.png'), dpi=100)
print('written', ROOT/(a.out+'_RAO.png'))
