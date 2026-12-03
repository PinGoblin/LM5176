"""Generate the adapter table in docs/guide/power.md (between the adapter-table markers).

    python3 tools/gen_adapter_table.py          update the page
    python3 tools/gen_adapter_table.py --check  exit 1 if the page is out of date

Maximum continuous Channel B current for common 5.5 x 2.1 mm adapters, the lowest of:
  1. the 5 A rating (current limit 5.32 A minimum);
  2. the adapter's power: (Vad * Iad - Channel A input) * efficiency = Vout * Iout,
     with the host drawing 1 A from Channel A at 85 % efficiency;
  3. in boost (Vout above the adapter voltage), the LM5176 peak current limit:
     100 mV minimum across R25 (9 mOhm + 1 %) = 11.0 A, L1 6.8 uH - 20 %, fSW 186 kHz minimum.
Adapter voltage is taken 5 % low. Converter efficiency is an estimate (93 % buck, 90 % boost)
until bench testing.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "docs", "guide", "power.md")
START, END = "<!-- adapter-table start -->", "<!-- adapter-table end -->"

IPK = 0.100 / (9e-3 * 1.01)
L = 6.8e-6 * 0.8
F = 186e3
P_A_IN = 5.1 * 1.0 / 0.85
ADAPTERS = ((12, 2), (12, 5), (12, 8.33), (24, 2.5), (24, 5), (24, 10))
VOUTS = (6, 12, 24, 30)


def max_current(vad, iad, vout):
    """Return (amps, limited_by_board_peak_limit)."""
    vin = vad * 0.95
    boost = vout > vin
    eff = 0.90 if boost else 0.93
    lim = min(5.0, max((vin * iad - P_A_IN) * eff, 0) / vout)
    peak = False
    if boost:
        di = vin * (1 - vin * eff / vout) / (L * F)
        lim_pk = (IPK - di / 2) * vin * eff / vout
        if lim_pk < lim:
            lim, peak = lim_pk, True
    return lim, peak


def render():
    lines = [START, "", "| Adapter | Channel B at 6 V | 12 V | 24 V | 30 V |", "|---|---|---|---|---|"]
    for v, i in ADAPTERS:
        cells = []
        for vo in VOUTS:
            a, peak = max_current(v, i, vo)
            txt = "%.1f A" % a
            if a >= 5.0 - 1e-9:
                txt = "**5.0 A**"
            cells.append(txt + ("\\*" if peak else ""))
        lines.append("| %g V %g A (%d W) | %s |" % (v, i, round(v * i), " | ".join(cells)))
    lines += ["", END]
    return "\n".join(lines)


def updated(text):
    a, b = text.index(START), text.index(END) + len(END)
    return text[:a] + render() + text[b:]


def main():
    with open(PATH) as f:
        text = f.read()
    new = updated(text)
    if "--check" in sys.argv:
        if new != text:
            print("docs/guide/power.md adapter table is out of date: run python3 tools/gen_adapter_table.py")
            return 1
        print("docs/guide/power.md adapter table is up to date")
        return 0
    with open(PATH, "w") as f:
        f.write(new)
    return 0


if __name__ == "__main__":
    sys.exit(main())
