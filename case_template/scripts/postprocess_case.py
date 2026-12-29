#!/usr/bin/env python3
"""Post-process a three_box case (run inside the case directory; standard library only).

  python3 postprocess_case.py [--periods 4] [--t0 <start of analysis window>]      (or: ./threebox post NAME)

Reads (all restarts merged, later files win):
  b1/postProcessing/gaugesCentre|gaugesSide/<t>/surfaceElevation.dat   wave gauges
  b1/postProcessing/rigidBodyMotionMotion/<t>/B?Motion.dat             joint q: x1..x6 = Rx Ry Rz Px Py Pz (CoG)
  b1/postProcessing/sharedLinearSpringDynamics/<t>/<name>Dynamics.dat  spring force on the body end
  b1/postProcessing/rigidBodyMotionDynamics/<t>/B?Dynamics.dat         fluid load: moment (1-3) and force (4-6), global
                                                                       axes, moment about the instantaneous CoG
Writes postprocess/ : wave_gaugesCentre.csv, wave_gaugesSide.csv, motions_B?.csv, loads_B?.csv, tensions.csv and
summary.json (first-harmonic amplitudes, phases and means over the last --periods wave periods).
x_centre_m = surge at z = 0 (SWL), x_ref_m = surge at z = motionRefZ:  x = x_CoG + (z - zG) sin(pitch).
"""
from pathlib import Path
import argparse, json, math, re

CASE = Path(__file__).resolve().parent
PP = CASE/'b1'/'postProcessing'


def raw_entries(text):
    out = {}
    for m in re.finditer(r'^\s*([A-Za-z_][A-Za-z0-9_]*)\s+([^;{}]+);', re.sub(r'//[^\n]*', '', text), re.M):
        out[m.group(1)] = m.group(2).strip()
    return out


def merged(folder, name):
    """Rows of all <folder>/<time>/<name> files, merged in start-time order (restart overlap removed)."""
    if not folder.is_dir():
        return None, []
    starts = sorted((d for d in folder.iterdir() if d.is_dir() and (d/name).is_file()), key=lambda d: float(d.name))
    head, rows = None, []
    for d in starts:
        t0 = float(d.name)
        rows = [r for r in rows if r[0] < t0 - 1e-12]
        for line in (d/name).read_text().splitlines():
            parts = line.split()
            if not parts:
                continue
            try:
                vals = [float(x) for x in parts]
            except ValueError:
                head = parts
                continue
            rows.append(vals)
    return head, rows


def harmonic(t, y, T, n=1):
    w = 2*math.pi*n/T
    S = [[0.0]*3 for _ in range(3)]; r = [0.0]*3
    for tt, yy in zip(t, y):
        fv = (1.0, math.cos(w*tt), math.sin(w*tt))
        for i in range(3):
            r[i] += fv[i]*yy
            for j in range(3):
                S[i][j] += fv[i]*fv[j]
    A = [S[i]+[r[i]] for i in range(3)]
    for i in range(3):
        p = max(range(i, 3), key=lambda k: abs(A[k][i])); A[i], A[p] = A[p], A[i]
        if abs(A[i][i]) < 1e-300:
            return float('nan'), float('nan'), float('nan')
        for k in range(i+1, 3):
            fct = A[k][i]/A[i][i]
            A[k] = [a-fct*b for a, b in zip(A[k], A[i])]
    c = [0.0]*3
    for i in (2, 1, 0):
        c[i] = (A[i][3]-sum(A[i][j]*c[j] for j in range(i+1, 3)))/A[i][i]
    return c[0], math.hypot(c[1], c[2]), math.atan2(-c[2], c[1])


def wavenumber(T, h, g=9.81):
    w = 2*math.pi/T; k = w*w/g
    for _ in range(100):
        k = w*w/(g*math.tanh(k*h))
    return k


def incident_reflected(res, T, h, direction, g=9.81):
    """Least-squares split of the first-harmonic gauge amplitudes along x into incident and reflected
    waves: A(x) = a_inc exp(i s k x) + a_ref exp(-i s k x), s = -direction (eta = Re[A exp(i w t)])."""
    pts = [(r['x_m'], complex(math.cos(r['phase1_rad']), math.sin(r['phase1_rad']))*r['H1_m']/2) for r in res
           if not math.isnan(r['H1_m'])]
    if len(pts) < 3:
        return None
    k = wavenumber(T, h, g); s = -direction
    e1 = [complex(math.cos(s*k*x), math.sin(s*k*x)) for x, _ in pts]
    e2 = [1/v for v in e1]
    s11 = sum(abs(v)**2 for v in e1); s22 = sum(abs(v)**2 for v in e2)
    s12 = sum(a.conjugate()*b for a, b in zip(e1, e2))
    r1 = sum(a.conjugate()*A for a, (_, A) in zip(e1, pts)); r2 = sum(b.conjugate()*A for b, (_, A) in zip(e2, pts))
    det = s11*s22 - s12*s12.conjugate()
    if abs(det) < 1e-12:
        return None
    ai = (r1*s22 - s12*r2)/det; ar = (s11*r2 - s12.conjugate()*r1)/det
    return {'H_incident_m': 2*abs(ai), 'H_reflected_m': 2*abs(ar), 'Kr': abs(ar)/abs(ai) if abs(ai) else float('nan'),
            'k_rad_per_m': k, 'n_gauges': len(pts)}


def window(t, cols, t0):
    idx = [i for i, tt in enumerate(t) if tt >= t0]
    return [t[i] for i in idx], [[c[i] for i in idx] for c in cols]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--periods', type=float, default=4, help='analysis window = last N wave periods')
    ap.add_argument('--t0', type=float, help='explicit start of the analysis window [s]')
    a = ap.parse_args()
    var = raw_entries((CASE/'MyVar.txt').read_text())
    gen = json.loads((CASE/'generation.json').read_text())
    T, H = float(var['wavePeriod']), float(var['waveHeight'])
    zGs = {int(b['name'][1:]): float(b['CoGz']) for b in gen['bodies']}
    zref = float(var['motionRefZ'])
    out = CASE/'postprocess'; out.mkdir(exist_ok=True)
    summary = {'case': CASE.name, 'period_s': T, 'target_height_m': H, 'surge_ref_z_m': zref,
               'window': None, 'gauges': {}, 'modules': {}, 'loads': {}, 'tensions': {}}
    tend = 0.0
    # ---------------- motions
    motions = {}
    for i in (1, 2, 3):
        _, rows = merged(PP/'rigidBodyMotionMotion', 'B%dMotion.dat' % i)
        if rows:
            motions[i] = rows; tend = max(tend, rows[-1][0])
    # ---------------- gauges
    gauges = {}
    for name in ('gaugesCentre', 'gaugesSide'):
        folder = PP/name
        if not folder.is_dir():
            continue
        starts = sorted((d for d in folder.iterdir() if d.is_dir()), key=lambda d: float(d.name))
        if not starts:
            continue
        lines = (starts[0]/'surfaceElevation.dat').read_text().splitlines()
        xs = [float(v) for v in lines[1].split()[1:]]
        ys = [float(v) for v in lines[2].split()[1:]]
        _, rows = merged(folder, 'surfaceElevation.dat')
        rows = [r for r in rows if r[0] >= 0]
        if rows:
            gauges[name] = (xs, ys, rows); tend = max(tend, rows[-1][0])
    if tend == 0:
        print('No output yet'); return
    t0 = a.t0 if a.t0 is not None else max(0.0, tend - a.periods*T)
    summary['window'] = [t0, tend]
    for name, (xs, ys, rows) in gauges.items():
        t = [r[0] for r in rows]
        res = []
        with (out/('wave_%s.csv' % name)).open('w') as fo:
            fo.write('t_s,' + ','.join('eta_x%.3f_y%.2f' % (x, y) for x, y in zip(xs, ys)) + '\n')
            for r in rows:
                fo.write(','.join('%.6g' % v for v in r) + '\n')
        for j, (x, y) in enumerate(zip(xs, ys)):
            tw, (eta,) = window(t, [[r[j+1] for r in rows]], t0)
            if len(tw) < 10 or max(abs(v) for v in eta) > 10:   # not found (-1e15): on a face / inside a module
                continue
            m, a1, ph = harmonic(tw, eta, T)
            _, a2, _ = harmonic(tw, eta, T, 2)
            res.append({'x_m': x, 'y_m': y, 'H1_m': 2*a1, 'H1_over_target': 2*a1/H, 'amp2_m': a2, 'mean_m': m,
                        'max_m': max(eta), 'min_m': min(eta), 'phase1_rad': ph})
        summary['gauges'][name] = res
        sep = incident_reflected(res, T, float(var['waterDepth']), float(var['waveDirection']), float(var['gravityAcc']))
        if sep:
            summary['gauges'][name+'_separation'] = sep
    for i, rows in motions.items():
        t = [r[0] for r in rows]
        Ry = [r[2] for r in rows]; Px = [r[4] for r in rows]; Pz = [r[6] for r in rows]
        zG = zGs[i]
        xgc = [px + (-zG)*math.sin(th) for px, th in zip(Px, Ry)]   # geometric centre (SWL) surge
        xrf = [px + (zref-zG)*math.sin(th) for px, th in zip(Px, Ry)]
        with (out/('motions_B%d.csv' % i)).open('w') as fo:
            fo.write('t_s,x_cog_m,z_cog_m,Ry_deg,x_centre_m,x_ref_m\n')
            for r, xg, xr in zip(rows, xgc, xrf):
                fo.write('%.6g,%.6g,%.6g,%.6g,%.6g,%.6g\n' % (r[0], r[4], r[6], math.degrees(r[2]), xg, xr))
        tw, (px, pz, ry, xg, xr) = window(t, [Px, Pz, Ry, xgc, xrf], t0)
        d = {}
        for key, y, sc in (('surge_cog', px, 1), ('surge_centre', xg, 1), ('surge_ref', xr, 1), ('heave', pz, 1), ('pitch_deg', ry, 180/math.pi)):
            m, a1, ph = harmonic(tw, y, T)
            d[key+'_amp1'] = a1*sc; d[key+'_mean'] = m*sc; d[key+'_phase_rad'] = ph
        summary['modules']['B%d' % i] = d
    for i in motions:
        _, rows = merged(PP/'rigidBodyMotionDynamics', 'B%dDynamics.dat' % i)
        if not rows:
            continue
        with (out/('loads_B%d.csv' % i)).open('w') as fo:
            fo.write('t_s,wetted_area_m2,Mx_Nm,My_Nm,Mz_Nm,Fx_N,Fy_N,Fz_N\n')
            for r in rows:
                fo.write(','.join('%.6g' % v for v in r[:8]) + '\n')
        d = {}
        for key, j in (('Fx_N', 5), ('Fz_N', 7), ('My_Nm', 3)):
            tw, (y,) = window([r[0] for r in rows], [[r[j] for r in rows]], t0)
            m, a1, ph = harmonic(tw, y, T)
            d[key] = {'mean': m, 'amp1': a1, 'phase_rad': ph, 'max': max(y), 'min': min(y)}
        summary['loads']['B%d' % i] = d
    tens = {}
    for name in ('M1', 'M2', 'M3', 'M4', 'M5', 'M6', 'C1', 'C2', 'C3', 'C4'):
        _, rows = merged(PP/'sharedLinearSpringDynamics', name+'Dynamics.dat')
        if not rows:
            continue
        t = [r[0] for r in rows]; Tn = [math.sqrt(r[4]**2+r[5]**2+r[6]**2) for r in rows]
        tens[name] = (t, Tn)
        tw, (y,) = window(t, [Tn], t0)
        m, a1, _ = harmonic(tw, y, T)
        summary['tensions'][name] = {'amp1_N': a1, 'mean_N': m, 'max_N': max(y), 'min_N': min(y)}
    if tens:
        names = list(tens)
        with (out/'tensions.csv').open('w') as fo:
            fo.write('t_s,' + ','.join(n+'_N' for n in names) + '\n')
            for k, tt in enumerate(tens[names[0]][0]):
                fo.write('%.6g,' % tt + ','.join('%.6g' % tens[n][1][k] if k < len(tens[n][1]) else '' for n in names) + '\n')
    (out/'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    print('Window %.2f-%.2f s (%.1f periods of %.4f s)' % (t0, tend, (tend-t0)/T, T))
    for name, res in summary['gauges'].items():
        if name.endswith('_separation'):
            print('%s: H_incident %.4f m (%.3f of target)  Kr %.3f' % (name, res['H_incident_m'], res['H_incident_m']/H, res['Kr']))
        elif res:
            print('%s: H1/H_target from %.3f to %.3f over x %.2f..%.2f m' % (name, min(r['H1_over_target'] for r in res),
                  max(r['H1_over_target'] for r in res), res[0]['x_m'], res[-1]['x_m']))
    for b, v in summary['modules'].items():
        print('%s: surge(z=%g m) %.2f mm  heave %.2f mm  pitch %.3f deg' % (b, zref, 1e3*v['surge_ref_amp1'], 1e3*v['heave_amp1'], v['pitch_deg_amp1']))
    if summary['tensions']:
        print('tension amplitude [N]: ' + '  '.join('%s %.2f' % (n, v['amp1_N']) for n, v in summary['tensions'].items()))
    if (tend-t0)/T < 3.99:
        print('NOTE: the window is shorter than 4 periods: amplitudes are not meaningful yet')


if __name__ == '__main__':
    main()
