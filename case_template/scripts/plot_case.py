#!/usr/bin/env python3
"""Plot the CSV files in runs/NAME/postprocess (needs numpy and matplotlib; run by ./threebox plot NAME)."""
from pathlib import Path
import json, sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

P = Path(sys.argv[1]).resolve()/'postprocess'
S = json.loads((P/'summary.json').read_text()); w = S['window']
COL = {'B1': '#1f5fbf', 'B2': '#2a9d8f', 'B3': '#d0462b'}


def csv(name):
    with open(P/name) as f:
        h = f.readline().strip().split(',')
    a = np.atleast_2d(np.genfromtxt(P/name, delimiter=',', skip_header=1))
    return {k: a[:, i] for i, k in enumerate(h)}


def finish(fig, ax, name, title):
    for x in np.ravel(ax):
        x.axvspan(w[0], w[1], color='0.92', zorder=0); x.grid(alpha=.3); x.legend(fontsize=8, loc='upper left', ncol=4); x.set_xlabel('t [s]')
    fig.suptitle('%s: %s (T = %g s, H = %g m; grey: analysis window)' % (S['case'], title, S['period_s'], S['target_height_m']))
    fig.tight_layout(); fig.savefig(P/name, dpi=110); plt.close(fig); print('written', P/name)


B = [b for b in ('B1', 'B2', 'B3') if (P/('motions_%s.csv' % b)).is_file()]
if B:
    m = {b: csv('motions_%s.csv' % b) for b in B}; l = {b: csv('loads_%s.csv' % b) for b in B}
    fig, ax = plt.subplots(3, 1, figsize=(11, 8))
    for x, (k, s, lab) in zip(ax, (('x_ref_m', 1e3, 'surge at z = %g m [mm]' % S['surge_ref_z_m']), ('z_cog_m', 1e3, 'heave [mm]'), ('Ry_deg', 1, 'pitch [deg]'))):
        for b in B:
            x.plot(m[b]['t_s'], s*m[b][k], color=COL[b], lw=1, label=b)
        x.set_ylabel(lab)
    finish(fig, ax, 'motions.png', 'module motions')
    fig, ax = plt.subplots(3, 1, figsize=(11, 8))
    for x, k in zip(ax, ('Fx_N', 'Fz_N', 'My_Nm')):
        for b in B:
            x.plot(l[b]['t_s'], l[b][k], color=COL[b], lw=1, label=b)
        x.set_ylabel(k.replace('_', ' [')+']')
    finish(fig, ax, 'loads.png', 'fluid loads about each CoG')
    t = csv('tensions.csv')
    fig, ax = plt.subplots(2, 1, figsize=(11, 7))
    for k in t:
        if k != 't_s':
            ax[int(k[0] == 'C')].plot(t['t_s'], t[k], lw=1, label=k[:-2])
    ax[0].set_ylabel('mooring lines [N]'); ax[1].set_ylabel('connectors [N]')
    finish(fig, ax, 'tensions.png', 'spring tensions')
files = [f for f in ('wave_gaugesCentre.csv', 'wave_gaugesSide.csv') if (P/f).is_file()]
if not files:
    print('no gauge output yet: waves.png not written'); raise SystemExit
fig, ax = plt.subplots(len(files), 1, figsize=(11, 3.5*len(files)), squeeze=False)
for x, f in zip(ax[:, 0], files):
    g = csv(f); names = [k for k in g if k != 't_s' and np.nanmax(np.abs(g[k])) < 10]
    names = [k for k in names if np.ptp(g[k]) > 1e-6] or names   # a gauge inside a module stays at 0
    for k in names[::max(1, len(names)//4)][:5]:
        x.plot(g['t_s'], 1e3*g[k], lw=1, label=k[4:])
    x.set_ylabel(f[5:-4]+' eta [mm]')
finish(fig, ax, 'waves.png', 'wave elevation')
