"""Monte Carlo study of Channel B calibration routines (2, 3 and 4 points).

    python3 tools/calibration_study.py            prints the tables used in the design note

Board model (same limits as tools/gen_accuracy_md.py, each limit taken as 3 sigma):
  LM5176 VREF 0.800 V +/-1.5 %; R12, R13+R14, R15 1 %;
  MCP4725 gain error typ -0.1 %, max +/-2 % FS; offset typ 0.02 %, max 0.75 % FS;
  INL: smooth bow (Legendre P2-P4 terms) with 3 sigma = 14.5 LSB at its peak, plus DNL noise
  sigma 0.15 LSB per code.
Meter: one meter per simulated user, gain error uniform within its limit and the same for every
  reading, count error uniform per reading, readings rounded to the resolution: ideal;
  precise +/-(0.05 % + 2 x 1 mV); good +/-(0.1 % + 2 x 10 mV); typical +/-(0.5 % + 2 x 10 mV).
Calibration: the library sets the nominal code for each calibration voltage, the user enters
the meter reading; the library fits measured voltage against nominal voltage through every point
(line, quadratic, cubic; 'pwl' = piecewise-linear for comparison) and inverts the fit when setting.
Score: for each simulated board, the worst error over 6-30 V (0.25 V steps); the tables give the
mean and the 99.7th percentile across boards. Settings above a board's reach (code 0) are left
out of the score; the library runs those boards at their highest voltage and reports A2.

    python3 tools/calibration_study.py --search   also scans alternative calibration voltages
    python3 tools/calibration_study.py --screen   tests the library's anomaly screening: false flags on
                                                  real boards, and detection of one wrong reading
"""
import numpy as np

RNG = np.random.default_rng(20261208)
N = 20000
VREF, RU, RD, RI, VL = 0.800, 100e3, 3450.0, 12e3, 3.3    # RD: 3.3 k + 150 (H48)
LSB = VL / 4096


def nominal_v(code):
    return VREF + RU * (VREF / RD + (VREF - code * LSB) / RI)


def nominal_code(v):
    return np.clip(np.round((VREF - RI * ((v - VREF) / RU - VREF / RD)) / LSB), 0, 4095)


def boards(n):
    s = lambda: RNG.standard_normal(n)
    b = dict(vref=0.8 + 0.004 * s(), ru=RU * (1 + 0.01 / 3 * s()), rd=RD * (1 + 0.01 / 3 * s()),
             ri=RI * (1 + 0.01 / 3 * s()), gain=-0.001 + 0.02 / 3 * s(), off=0.0002 + 0.0075 / 3 * s())
    # smooth INL bow: coefficients so that the 3-sigma peak is about 14.5 LSB
    b['c2'], b['c3'], b['c4'] = (14.5 / 3 / 1.25) * s(), (14.5 / 3 / 2.0) * s(), (14.5 / 3 / 2.5) * s()
    return b


def true_v(b, code, dnl_noise=None):
    x = code / 2047.5 - 1.0
    p2 = 0.5 * (3 * x * x - 1); p3 = 0.5 * (5 * x ** 3 - 3 * x); p4 = (35 * x ** 4 - 30 * x * x + 3) / 8
    inl = b['c2'][:, None] * p2 + b['c3'][:, None] * p3 + b['c4'][:, None] * p4
    if dnl_noise is not None:
        inl = inl + dnl_noise
    vdac = np.clip(code * LSB * (1 + b['gain'][:, None]) + b['off'][:, None] * VL + inl * LSB, 0, None)
    v = b['vref'][:, None]
    return v + b['ru'][:, None] * (v / b['rd'][:, None] + (v - vdac) / b['ri'][:, None])


METERS = {
    # name: (gain error limit, count limit in V, resolution in V)
    'ideal': (0.0, 0.0, 0.0),
    'precise (0.05 % + 2 x 1 mV)': (0.0005, 0.002, 0.001),
    'good (0.1 % + 2 x 10 mV)': (0.001, 0.02, 0.01),
    'typical (0.5 % + 2 x 10 mV)': (0.005, 0.02, 0.01),
}


def meter(v, kind):
    """Each simulated user has one meter: its gain error is the same for every reading
    (systematic); the count error varies per reading; readings are rounded to the resolution."""
    g, c, res = METERS[kind]
    n = v.shape[0]
    gain = RNG.uniform(-g, g, (n, 1))
    out = v * (1 + gain) + RNG.uniform(-c, c, v.shape)
    return np.round(out / res) * res if res else out


GRID = np.arange(6.0, 30.0001, 0.25)


def evaluate(b, cal_v, method, meter_kind):
    """Worst |error| per board over GRID after calibrating at cal_v."""
    cal_v = np.array(cal_v)
    cal_code = nominal_code(cal_v)
    x_cal = nominal_v(cal_code)                       # nominal voltage of the code used
    y_cal = meter(true_v(b, cal_code[None, :].repeat(len(b['vref']), 0)), meter_kind)
    # candidate nominal voltages: every code (fine grid) to invert the fit
    codes = np.arange(0, 4096)
    xn = nominal_v(codes)
    order = np.argsort(xn); xn_s = xn[order]; codes_s = codes[order]
    errs = np.zeros((len(b['vref']), len(GRID)))
    tv_all = true_v(b, codes_s[None, :].repeat(len(b['vref']), 0))
    for i in range(len(b['vref'])):
        xi, yi = x_cal, y_cal[i]
        if method == 'linear' or len(cal_v) == 2:
            k, c = np.polyfit(xi, yi, 1)
            pred = k * xn_s + c
        elif method == 'pwl':
            # piecewise linear, end segments extrapolated
            pred = np.interp(xn_s, xi, yi)
            lo, hi = xn_s < xi[0], xn_s > xi[-1]
            pred[lo] = yi[0] + (xn_s[lo] - xi[0]) * (yi[1] - yi[0]) / (xi[1] - xi[0])
            pred[hi] = yi[-1] + (xn_s[hi] - xi[-1]) * (yi[-1] - yi[-2]) / (xi[-1] - xi[-2])
        elif method == 'quad':
            pred = np.polyval(np.polyfit(xi, yi, 2), xn_s)
        elif method == 'cubic':
            pred = np.polyval(np.polyfit(xi, yi, min(3, len(xi) - 1)), xn_s)
        # for each target, choose the code whose predicted voltage is closest
        idx = np.clip(np.searchsorted(pred, GRID), 1, len(pred) - 1)
        left_better = np.abs(pred[idx - 1] - GRID) < np.abs(pred[idx] - GRID)
        idx = idx - left_better
        errs[i] = tv_all[i, idx] - GRID
        errs[i][GRID > tv_all[i].max()] = 0.0     # above this board's reach: reported separately
    worst = np.abs(errs).max(axis=1)
    return worst, errs


def uncal(b):
    codes = nominal_code(GRID)
    tv = true_v(b, codes[None, :].repeat(len(b['vref']), 0))
    errs = tv - GRID
    return np.abs(errs).max(axis=1), errs


def summary(w):
    return '%.3f / %.3f' % (w.mean(), np.percentile(w, 99.7))


ROWS = [
    ('2 pt 6, 30', [6, 30], 'linear'),
    ('2 pt 9, 28', [9, 28], 'linear'),
    ('2 pt 8, 29 (chosen: first two)', [8, 29], 'linear'),
    ('3 pt 6, 18, 30 quadratic', [6, 18, 30], 'quad'),
    ('3 pt 7, 20, 29 quadratic', [7, 20, 29], 'quad'),
    ('3 pt 8, 20, 29 quadratic (chosen: + 20)', [8, 20, 29], 'quad'),
    ('4 pt 6, 12, 24, 30 cubic', [6, 12, 24, 30], 'cubic'),
    ('4 pt 6, 14, 24, 30 cubic', [6, 14, 24, 30], 'cubic'),
    ('4 pt 8, 13, 20, 29 cubic', [8, 13, 20, 29], 'cubic'),
    ('4 pt 8, 13, 20, 29 least-squares quadratic (chosen: + 13)', [8, 13, 20, 29], 'quad'),
]
# The library takes readings in order 8, 29, 20, 13 V and fits a line through 2, a least-squares
# quadratic through 3 or more; each step must be at least as good as the last.
CHOSEN = [([8, 29], 'linear'), ([8, 20, 29], 'quad'), ([8, 13, 20, 29], 'quad')]
SETTINGS = (6, 9, 12, 15, 18, 21, 24, 27, 30)


def search(sub, meter_kind):
    """Scan alternative calibration voltages; prints the five best of each size by 99.7 % worst error."""
    import itertools
    sets = {2: [[a, b] for a in (6, 7, 8, 9, 10) for b in (26, 27, 28, 29, 30)],
            3: [[a, m, c] for a in (6, 7, 8) for m in (16, 17, 18, 19, 20, 21) for c in (28, 29, 30)],
            4: [[a, p, q, d] for a, p, q, d in itertools.product((6, 7), (11, 12, 13, 14, 15),
                                                                   (21, 22, 23, 24, 25), (29, 30))]}
    for n, cands in sets.items():
        scored = []
        for pts in cands:
            w, _ = evaluate(sub, pts, ('linear', 'quad', 'cubic')[n - 2], meter_kind)
            scored.append((np.percentile(w, 99.7), w.mean(), pts))
        print('  %d points, best five:' % n)
        for p, m, pts in sorted(scored)[:5]:
            print('    %-18s %.3f / %.3f V' % (pts, m, p))

def screen_study(n_boards=3000, n_errors=600):
    """False flags on real boards, and how often one wrong reading of each size is flagged and
    identified by pingoblin_lm5176.calibration.screen(), for 2 to 5 readings taken in the
    library's order (8, 29, 20, 13, then 24 V)."""
    import os
    import sys
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from pingoblin_lm5176.calibration import screen
    rng = np.random.default_rng(1)
    b = boards(n_boards)
    order = [8, 29, 20, 13, 24]
    for mk in ('good (0.1 % + 2 x 10 mV)', 'typical (0.5 % + 2 x 10 mV)'):
        print('Screening, meter', mk)
        for n in (2, 3, 4, 5):
            codes = nominal_code(np.array(order[:n], float))
            x = nominal_v(codes)
            y = meter(true_v(b, codes[None, :].repeat(n_boards, 0)), mk)
            false = sum(1 for k in range(n_boards) if screen(list(zip(x, y[k])), VL))
            line = '  %d readings: false flags %.2f %%;' % (n, 100.0 * false / n_boards)
            for e in (0.1, 0.2, 0.3, 0.5, 1.0):
                det = ident = wrong = 0
                for k in range(n_errors):
                    i = rng.integers(n)
                    yy = y[k].copy()
                    yy[i] += e * rng.choice([-1, 1])
                    f = screen(list(zip(x, yy)), VL)
                    hit = [g for g in f if abs(g.setting - x[i]) < 1e-6]
                    det += bool(hit)
                    if len(f) == 1:
                        ident += bool(hit)
                        wrong += not hit
                    elif f and not hit:
                        wrong += 1
                line += ' %.1f V: flagged %d %%, alone %d %%, wrong %d %%;' % (
                    e, 100 * det // n_errors, 100 * ident // n_errors, 100 * wrong // n_errors)
            print(line)


if __name__ == '__main__':
    b = boards(N)
    w, e = uncal(b)
    print('Uncalibrated: worst error over 6-30 V per board, mean / 99.7 %%: %s V' % summary(w))
    # top of range reachable at code 0
    vmax = true_v(b, np.zeros((N, 1)))[:, 0]
    print('Highest reachable output (DAC code 0): mean %.2f V, 0.15th pct %.2f V; boards below 30.0 V: %.1f %%'
          % (vmax.mean(), np.percentile(vmax, 0.15), 100 * (vmax < 30.0).mean()))
    sub = {k: v[:2500] for k, v in b.items()}
    print()
    for mk in METERS:
        print('Meter:', mk)
        rows = ROWS
        for name, pts, m in rows:
            # code 0 can't be exceeded: targets above a board's reach are excluded from the score
            w, e = evaluate(sub, pts, m, mk)
            print('  %-32s %s V' % (name, summary(w)))
        print()
    print('Per setting, meter "good": average output and largest difference (99.7 % of boards)')
    w, e = uncal(b)
    for v in SETTINGS:
        i = np.argmin(abs(GRID - v))
        print('  uncalibrated %2d V: average %.3f V' % (v, v + e[:, i].mean()))
    for pts, m in CHOSEN:
        w, e = evaluate(sub, pts, m, 'good (0.1 % + 2 x 10 mV)')
        for v in SETTINGS:
            i = np.argmin(abs(GRID - v))
            x = e[:, i]
            print('  %-14s %2d V: average %.3f V, +/-%.3f V' % (pts, v, v + x.mean(),
                  max(-np.percentile(x, 0.15), np.percentile(x, 99.85))))
    import sys
    if '--screen' in sys.argv:
        screen_study()
    if '--search' in sys.argv:
        print('Search, meter "good" (slow)')
        search({k: v[:600] for k, v in b.items()}, 'good (0.1 % + 2 x 10 mV)')
