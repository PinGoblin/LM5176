"""Generate docs/api/guide/accuracy.md: worst-case Channel B voltage at each setpoint.

    python3 tools/gen_accuracy_md.py          write the page
    python3 tools/gen_accuracy_md.py --check  exit 1 if the page is out of date

Every combination of the LM5176 reference limits (0.788-0.812 V) and the four 1 %
resistors (R12, R13 + R14, R15) is evaluated at the DAC code the library writes.
VLOGIC is taken as exactly 3.3 V; a separate column shows the shift for a 1 % VLOGIC error.
"""
import itertools
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from pingoblin_lm5176.board import (VREF, R_UP, R_DOWN, R_INJ, code_for_voltage,  # noqa: E402
                                    voltage_for_code)

PATH = os.path.join(ROOT, "docs", "api", "guide", "accuracy.md")
SETPOINTS = (6.0, 9.0, 12.0, 15.0, 18.0, 24.0, 27.0, 30.0)
VREF_LIMITS = (0.788, 0.812)       # LM5176 datasheet, FB reference over temperature
R_TOL = 0.01
VLOGIC = 3.3


def vb(vref, rup, rdown, rinj, vdac):
    return vref + rup * (vref / rdown + (vref - vdac) / rinj)


def worst(code, vlogic=VLOGIC):
    vdac = code * vlogic / 4096.0
    vals = []
    for vref, a, b, c in itertools.product(VREF_LIMITS, (-1, 1), (-1, 1), (-1, 1)):
        vals.append(vb(vref, R_UP * (1 + a * R_TOL), R_DOWN * (1 + b * R_TOL), R_INJ * (1 + c * R_TOL), vdac))
    return min(vals), max(vals)


def render():
    lines = [
        "# Setpoint accuracy",
        "",
        "The library converts volts to a DAC code with nominal part values. The real Channel B voltage",
        "differs because of the LM5176 reference (0.788–0.812 V) and the 1 % feedback resistors. The table",
        "shows the lowest and highest output across every combination of those tolerances.",
        "",
        "| Setpoint (V) | DAC code | Nominal (V) | Lowest (V) | Highest (V) | Shift per 1 % VLOGIC error (V) |",
        "|---|---|---|---|---|---|",
    ]
    for v in SETPOINTS:
        code = code_for_voltage(v, VLOGIC)
        lo, hi = worst(code)
        shift = abs(voltage_for_code(code, VLOGIC * 1.01) - voltage_for_code(code, VLOGIC))
        lines.append("| %.1f | %d | %.3f | %.2f | %.2f | %.2f |" % (v, code, voltage_for_code(code, VLOGIC), lo, hi, shift))
    lines += [
        "",
        "Not included:",
        "",
        "- **VLOGIC.** The DAC runs from the host's 3.3 V, so its accuracy scales the DAC voltage. The last",
        "  column shows the effect of a 1 % error; it is largest at low setpoints. If you have measured your",
        "  host's 3.3 V pin, pass it as `PowerBoard(vlogic=...)`. The shift depends only on the DAC voltage,",
        "  so the column applies to 5 V hosts too: see [Arduino](arduino.md) for USB and J4 supply ranges.",
        "- **The MCP4725 DAC's own offset and gain error.**",
        "- **The output ideal diode** (U5), which drops a further few tens of millivolts at full load.",
        "",
        "If your load needs at least 6 V, set Channel B to 7 V or more.",
    ]
    return "\n".join(lines) + "\n"


def main():
    text = render()
    if "--check" in sys.argv:
        with open(PATH) as f:
            if f.read() != text:
                print("docs/api/guide/accuracy.md is out of date: run python3 tools/gen_accuracy_md.py")
                return 1
        print("docs/api/guide/accuracy.md is up to date")
        return 0
    with open(PATH, "w") as f:
        f.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
