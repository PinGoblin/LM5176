"""Generate docs/guide/accuracy.md: Channel B output against the setpoint.

    python3 tools/gen_accuracy_md.py          write the page
    python3 tools/gen_accuracy_md.py --check  exit 1 if the page is out of date

At each setpoint the library writes a DAC code computed from nominal part values. The real
output at J2 differs because of these tolerances (datasheet minimum/maximum):

  LM5176 FB reference        0.788-0.812 V (TI LM5176 electrical characteristics)
  R12, R13 + R14, R15        1 %
  MCP4725 gain error         -2 % to +2 % of full scale, typical -0.1 %  (Microchip DS22039)
  MCP4725 offset error       up to 0.75 % of full scale, typical 0.02 %  (taken as +/- here)
  MCP4725 INL                +/-14.5 LSB

Worst case: every combination of the limits (2^7 corners).
Expected: typical values as the centre, each limit taken as 3 sigma, combined by root-sum-square
of the linear sensitivities. This range covers about 99.7 % of boards.
VLOGIC is taken as exactly the value passed to the library; a separate column shows the shift
for a 1 % VLOGIC error. The output ideal diode (U5/Q7) is outside the regulation loop and is
listed separately.
"""
import itertools
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from pingoblin_lm5176.board import (VREF, R_UP, R_DOWN, R_INJ, code_for_voltage,  # noqa: E402
                                    voltage_for_code)

PATH = os.path.join(ROOT, "docs", "guide", "accuracy.md")
SETPOINTS = (6.0, 9.0, 12.0, 15.0, 18.0, 21.0, 24.0, 27.0, 30.0)
VLOGIC = 3.3
LSB = 1.0 / 4096.0

# name: (typical, half-range at the datasheet limit)
PARAMS = {
    "vref": (VREF, 0.012),
    "r_up": (0.0, 0.01),
    "r_down": (0.0, 0.01),
    "r_inj": (0.0, 0.01),
    "gain": (-0.001, 0.02),
    "offset": (0.0002, 0.0075),      # fraction of full scale
    "inl": (0.0, 14.5),              # LSB
}


def output(code, vlogic, p):
    vdac = code * LSB * vlogic * (1 + p["gain"]) + p["offset"] * vlogic + p["inl"] * LSB * vlogic
    vdac = max(0.0, vdac)
    ru, rd, ri = R_UP * (1 + p["r_up"]), R_DOWN * (1 + p["r_down"]), R_INJ * (1 + p["r_inj"])
    v = p["vref"]
    return v + ru * (v / rd + (v - vdac) / ri)


def worst(code, vlogic=VLOGIC):
    names = list(PARAMS)
    vals = []
    for signs in itertools.product((-1, 1), repeat=len(names)):
        p = {}
        for n, s in zip(names, signs):
            centre = VREF if n == "vref" else 0.0
            p[n] = centre + s * PARAMS[n][1]
        vals.append(output(code, vlogic, p))
    return min(vals), max(vals)


def expected(code, vlogic=VLOGIC):
    typ = {n: PARAMS[n][0] for n in PARAMS}
    centre = output(code, vlogic, typ)
    var = 0.0
    for n, (t, half) in PARAMS.items():
        step = dict(typ)
        step[n] = t + half
        sens = output(code, vlogic, step) - centre       # change for a 3-sigma shift
        var += (sens / 3.0) ** 2
    s3 = 3.0 * math.sqrt(var)
    return centre - s3, centre + s3


def render():
    lines = [
        "# Channel B accuracy",
        "",
        "The library converts the voltage you set into a code for the board's DAC, using the nominal",
        "values of the parts that set Channel B. Each part has a small tolerance, so the voltage measured",
        "at J2 differs slightly from the setting. The table shows the range for each setting with",
        "3.3 V logic and no load.",
        "",
        "| Setting (V) | Expected range (V) | Expected difference (V) | Limit range (V) | Shift per 1 % VLOGIC error (V) |",
        "|---|---|---|---|---|",
    ]
    for v in SETPOINTS:
        code = code_for_voltage(v, VLOGIC)
        elo, ehi = expected(code)
        wlo, whi = worst(code)
        diff = max(v - elo, ehi - v)
        shift = abs(voltage_for_code(code, VLOGIC * 1.01) - voltage_for_code(code, VLOGIC))
        lines.append("| %.0f | %.2f–%.2f | ±%.2f | %.2f–%.2f | %.2f |" % (v, elo, ehi, diff, wlo, whi, shift))
    lines += [
        "",
        "- **Expected range** covers almost every board. It combines the typical value of each part with",
        "  its tolerance, calculated statistically.",
        "- **Limit range** assumes every part is at the edge of its tolerance in the direction that adds",
        "  up. It is the outer bound, not what a board normally shows.",
        "- **Load.** At 5 A the voltage at J2 is up to 0.05 V lower than in the table, because of the",
        "  output's reverse-current protection. The voltage at the load is lower again by the drop in the",
        "  load's wires.",
        "- **VLOGIC.** The DAC uses VLOGIC as its reference, so an error in the `vlogic` setting moves the",
        "  output by the amount in the last column. It has most effect at low settings. If you have",
        "  measured your host's 3.3 V pin, pass the measured value as `vlogic`. 5 V hosts: see",
        "  [Arduino notes](../api/guide/arduino.md).",
        "",
        "To get an exact voltage, measure Channel B at the load and adjust the setting until the meter",
        "shows the voltage you need. If your load needs at least 6 V, set Channel B to 8 V or more.",
    ]
    return "\n".join(lines) + "\n"


def main():
    text = render()
    if "--check" in sys.argv:
        with open(PATH) as f:
            if f.read() != text:
                print("docs/guide/accuracy.md is out of date: run python3 tools/gen_accuracy_md.py")
                return 1
        print("docs/guide/accuracy.md is up to date")
        return 0
    with open(PATH, "w") as f:
        f.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
