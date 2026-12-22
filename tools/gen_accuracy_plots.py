"""Draw the output accuracy graphs for both user manuals (accuracy-3v3.png and accuracy-5v.png in
docs/images/ for the 2 Channel board and docs/images/1ch/ for the 1 Channel board): measured voltage against setpoint, uncalibrated and calibrated.

    python3 tools/gen_accuracy_plots.py

Needs numpy and matplotlib. Uses the board and meter model of tools/calibration_study.py
(Monte Carlo, each datasheet limit taken as 3 sigma): for each setting, the line is the average
of all simulated boards and the shaded band holds 99.7 % of them (0.15th to 99.85th
percentile). Calibrated: 3 readings (8, 29 and 20 V, a quadratic) with a meter accurate
to +/-(0.1 % + 2 digits). Settings above a board's highest voltage are left out.
"""
import os
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import calibration_study as cs  # noqa: E402

OUT = os.path.join(ROOT, "docs", "images")
N = 4000
SERIES = {"uncal": "#f47230", "cal": "#257de0"}      # fixed categorical slots 2 and 1
TEXT, TEXT2, GRID = "#191919", "#666666", "#e6e6e6"


def simulate(vlogic):
    cs.VL = vlogic
    cs.LSB = vlogic / 4096.0
    cs.RNG = np.random.default_rng(20261208)
    b = cs.boards(N)
    _, e_uncal = cs.uncal(b)
    _, e_cal = cs.evaluate(b, [8, 20, 29], "quad", "good (0.1 % + 2 x 10 mV)")
    reach = cs.true_v(b, np.zeros((N, 1)))[:, 0]
    e_cal = np.where(cs.GRID[None, :] > reach[:, None], np.nan, e_cal)
    out = {}
    for name, e in (("uncal", e_uncal), ("cal", e_cal)):
        m = cs.GRID[None, :] + e
        out[name] = (np.nanmean(m, 0), np.nanpercentile(m, 0.15, 0), np.nanpercentile(m, 99.85, 0))
    return out


def draw(vlogic, data, path, title):
    fig, ax = plt.subplots(figsize=(7.2, 5.0), dpi=150)
    x = cs.GRID
    labels = {"uncal": "Uncalibrated", "cal": "Calibrated (3 readings)"}
    styles = {"uncal": "--", "cal": "-"}
    for name in ("uncal", "cal"):
        mean, lo, hi = data[name]
        width = float(np.max(np.maximum(mean - lo, hi - mean)))
        ax.fill_between(x, lo, hi, color=SERIES[name], alpha=0.18, linewidth=0)
        ax.plot(x, mean, styles[name], color=SERIES[name], linewidth=2,
                label="%s: average, band = 99.7 %% of boards (±%.2f V)" % (labels[name], width))
    ax.set_xlim(6, 30)
    ax.set_ylim(4.5, 31.5)
    ax.set_xticks(range(6, 31, 3))
    ax.set_yticks(range(6, 31, 3))
    ax.set_xlabel("Voltage setpoint (V)", color=TEXT)
    ax.set_ylabel("Measured voltage at J2 (V)", color=TEXT)
    ax.set_title("%s accuracy, VLOGIC = %s V, no load" % (title, "3.3" if vlogic < 4 else "5.0"),
                 color=TEXT, fontsize=12, loc="left")
    ax.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(TEXT2)
    ax.tick_params(colors=TEXT2)
    leg = ax.legend(loc="upper left", frameon=False, fontsize=8.5)
    for t in leg.get_texts():
        t.set_color(TEXT)
    # inset: the same data as the difference from the setpoint, where the bands are visible
    ins = ax.inset_axes([0.56, 0.08, 0.41, 0.36])
    for name in ("uncal", "cal"):
        mean, lo, hi = data[name]
        ins.fill_between(x, lo - x, hi - x, color=SERIES[name], alpha=0.18, linewidth=0)
        ins.plot(x, mean - x, styles[name], color=SERIES[name], linewidth=1.5)
    ins.axhline(0, color=TEXT2, linewidth=0.6, zorder=0)
    ins.set_facecolor("white")
    ins.set_xlim(6, 30)
    ins.set_title("Measured minus setpoint (V)", fontsize=7.5, color=TEXT)
    ins.tick_params(labelsize=7, colors=TEXT2)
    ins.grid(True, color=GRID, linewidth=0.6)
    for s in ("top", "right"):
        ins.spines[s].set_visible(False)
    fig.text(0.01, 0.005, "Simulated from the worst-case datasheet tolerances of every part (Monte Carlo, %d boards). "
             "Calibrated with a ±(0.1 %% + 2 digit) meter." % N, fontsize=6.5, color=TEXT2)
    fig.tight_layout(rect=(0, 0.02, 1, 1))
    fig.savefig(path)
    plt.close(fig)


def main():
    for vl, name in ((3.3, "accuracy-3v3.png"), (5.0, "accuracy-5v.png")):
        data = simulate(vl)
        draw(vl, data, os.path.join(OUT, name), "Channel B")
        draw(vl, data, os.path.join(OUT, "1ch", name), "Output")
        for k in ("uncal", "cal"):
            mean, lo, hi = data[k]
            print("%s V %s: worst band ±%.3f V, average at 6/18/30 V: %s" % (
                vl, k, np.max(np.maximum(mean - lo, hi - mean)),
                ", ".join("%.3f" % mean[np.argmin(abs(cs.GRID - v))] for v in (6, 18, 30))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
