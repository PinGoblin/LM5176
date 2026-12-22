"""Generate the supply tables in both manuals' power.md (between the adapter-table markers).

    python3 tools/gen_adapter_table.py          update the pages
    python3 tools/gen_adapter_table.py --check  exit 1 if a page is out of date

Maximum continuous output current for common supplies, the lowest of:
  1. the 5 A rating (current limit 5.32 A minimum);
  2. the adapter's power: (Vad * Iad - Channel A input) * efficiency = Vout * Iout,
     with the host drawing 1 A from Channel A at 85 % efficiency (2 Channel board only);
  3. in boost (Vout above the adapter voltage), the LM5176 peak current limit:
     100 mV minimum across R25 (9 mOhm + 1 %) = 11.0 A, L1 6.8 uH - 20 %, fSW 186 kHz minimum.
Adapter voltage is taken 5 % low; battery rows use the voltage stated. Converter efficiency is an estimate (93 % buck, 90 % boost)
until bench testing.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATHS = (("2ch", os.path.join(ROOT, "docs", "guide", "power.md")),
         ("1ch", os.path.join(ROOT, "docs", "guide-1ch", "power.md")))
START, END = "<!-- adapter-table start -->", "<!-- adapter-table end -->"

IPK = 0.100 / (9e-3 * 1.01)
L = 6.8e-6 * 0.8
F = 186e3
P_A_IN = 5.1 * 1.0 / 0.85
ADAPTERS = ((12, 2), (12, 5), (12, 8.33), (24, 2.5), (24, 5), (24, 10))
ADAPTERS_1CH = ((12, 2), (12, 5), (12, 10), (24, 2.5), (24, 5), (24, 10))
BATTERY_1CH = (21, 23)     # 24 V battery voltages; the battery supplies up to 10 A
VOUTS = (6, 12, 24, 30)


def max_current(vin, iad, vout, p_other=P_A_IN):
    """Return (amps, limited_by_board_peak_limit)."""
    boost = vout > vin
    eff = 0.90 if boost else 0.93
    lim = min(5.0, max((vin * iad - p_other) * eff, 0) / vout)
    peak = False
    if boost:
        di = vin * (1 - vin * eff / vout) / (L * F)
        lim_pk = (IPK - di / 2) * vin * eff / vout
        if lim_pk < lim:
            lim, peak = lim_pk, True
    return lim, peak


def row(name, vin, iad, p_other):
    cells = []
    for vo in VOUTS:
        a, peak = max_current(vin, iad, vo, p_other)
        cells.append(("**5.0 A**" if a >= 5.0 - 1e-9 else "%.1f A" % a) + ("\\*" if peak else ""))
    return "| %s | %s |" % (name, " | ".join(cells))


def render(board="2ch"):
    one = board == "1ch"
    lines = [START, "", "| Supply | Output at 6 V | 12 V | 24 V | 30 V |" if one
             else "| Adapter | Channel B at 6 V | 12 V | 24 V | 30 V |", "|---|---|---|---|---|"]
    for v, i in (ADAPTERS_1CH if one else ADAPTERS):
        lines.append(row("%g V %g A (%d W)" % (v, i, round(v * i)), v * 0.95, i, 0 if one else P_A_IN))
    if one:
        lines += [row("24 V battery, %d V%s" % (v, " or above" if v == BATTERY_1CH[-1] else ""), v, 10, 0)
                  for v in BATTERY_1CH]
    lines += ["", END]
    return "\n".join(lines)


def updated(text, board):
    a, b = text.index(START), text.index(END) + len(END)
    return text[:a] + render(board) + text[b:]


def main():
    stale = 0
    for board, path in PATHS:
        name = os.path.relpath(path, ROOT)
        with open(path, encoding="utf-8") as f:
            text = f.read()
        new = updated(text, board)
        if "--check" in sys.argv:
            print("%s table is %s" % (name, "up to date" if new == text
                                      else "out of date: run python3 tools/gen_adapter_table.py"))
            stale |= new != text
        elif new != text:
            with open(path, "w", encoding="utf-8") as f:
                f.write(new)
    return int(stale)


if __name__ == "__main__":
    sys.exit(main())
