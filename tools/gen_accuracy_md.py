"""Generate the accuracy pages of both manuals: output voltage against the setpoint.

    docs/guide/accuracy.md       2 Channel DC to DC Converter
    docs/guide-1ch/accuracy.md   1 Channel DC to DC Converter (same part values)

    python3 tools/gen_accuracy_md.py          write the pages
    python3 tools/gen_accuracy_md.py --check  exit 1 if a page is out of date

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
Expected average: every part at its typical value.

After calibration: figures from tools/calibration_study.py (Monte Carlo, same part limits, a
+/-(0.1 % + 2 x 10 mV) meter), copied into CALIBRATED below. Re-run the study and update them if
the board model or calibration routines change.
"""
import itertools
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from pingoblin_lm5176.board import (VREF, R_UP, R_DOWN, R_INJ, code_for_voltage,  # noqa: E402
                                    voltage_for_code)

PATHS = (("2ch", os.path.join(ROOT, "docs", "guide", "accuracy.md")),
         ("1ch", os.path.join(ROOT, "docs", "guide-1ch", "accuracy.md")))
# The 1 Channel board has one output, and a protection transistor in the output's return as well.
TEXT_1CH = (
    ("# Channel B accuracy", "# Output accuracy"),
    ("values of the parts that set Channel B.", "values of the parts that set the output."),
    ("up to 0.05 V lower than in the table, because of the\n  output's reverse-current protection.",
     "up to 0.15 V lower than in the table, because of the\n  output's protection circuits."),
    ("[Calibrating Channel B]", "[Calibrating the output]"),
    ("![Channel B measured voltage", "![Measured output voltage"),
    ("(../images/accuracy-", "(../images/1ch/accuracy-"),
    ("measure Channel B at the load", "measure the voltage at the load"),
    ("set Channel B to 8 V", "set the output to 8 V"),
)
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


# routine: (points, settings, worst error over 6-30 V on the average board, on 99.7 % of boards,
#           largest difference at each setting in SETPOINTS (99.7 % of boards))
CALIBRATED = [
    (2, "8, 29", 0.04, 0.09, (0.05, 0.04, 0.06, 0.08, 0.08, 0.08, 0.08, 0.07, 0.06)),
    (3, "8, 29, then 20", 0.03, 0.06, (0.06, 0.03, 0.04, 0.05, 0.04, 0.04, 0.05, 0.05, 0.06)),
    (4, "8, 29, 20, then 13", 0.03, 0.07, (0.06, 0.03, 0.03, 0.04, 0.04, 0.05, 0.05, 0.06, 0.07)),
]
MINUTES = {2: 1, 3: 1.5, 4: 2}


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


def average(code, vlogic=VLOGIC):
    return output(code, vlogic, {n: PARAMS[n][0] for n in PARAMS})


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


def render(board="2ch"):
    lines = [
        "# Channel B accuracy",
        "",
        "The library converts the voltage you set into a code for the board's DAC, using the nominal",
        "values of the parts that set Channel B. Each part has a small tolerance, so the voltage measured",
        "at J2 differs slightly from the setting. The table shows the voltage for each setting with",
        "3.3 V logic and no load.",
        "",
        "| Setting (V) | Expected average (V) | Expected range (V) | Expected difference (V) | Limit range (V) "
        "| Shift per 1 % VLOGIC error (V) |",
        "|---|---|---|---|---|---|",
    ]
    for v in SETPOINTS:
        code = code_for_voltage(v, VLOGIC)
        elo, ehi = expected(code)
        wlo, whi = worst(code)
        diff = max(v - elo, ehi - v)
        shift = abs(voltage_for_code(code, VLOGIC * 1.01) - voltage_for_code(code, VLOGIC))
        lines.append("| %.0f | %.2f | %.2f–%.2f | ±%.2f | %.2f–%.2f | %.2f |"
                     % (v, average(code), elo, ehi, diff, wlo, whi, shift))
    lines += [
        "",
        "- **Expected average** is the voltage of a board whose parts are all at their typical values.",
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
        "## After calibration",
        "",
        "[Calibrating Channel B](calibration.md) measures the output with a meter at 8 V and 29 V, and",
        "optionally at more settings, and corrects every later setting. The table shows the result with",
        "a meter accurate to ±(0.1 % + 2 digits) on a 0.01 V scale, with no load.",
        "",
        "| Setting (V) | Expected average (V) | "
        + " | ".join("%d readings: difference (V)" % n for n, _, _, _, _ in CALIBRATED) + " |",
        "|---|---|" + "---|" * len(CALIBRATED),
    ]
    for i, v in enumerate(SETPOINTS):
        lines.append("| %.0f | %.2f | " % (v, v) + " | ".join("±%.2f" % row[4][i] for row in CALIBRATED) + " |")
    lines += [
        "",
        "| Readings | Settings (V), in order | Time | Largest difference over 6–30 V, average board (V) "
        "| Largest difference over 6–30 V, almost every board (V) |",
        "|---|---|---|---|---|",
    ]
    for n, pts, avg, top, _ in CALIBRATED:
        lines.append("| %d | %s | about %g min | ±%.2f | ±%.2f |" % (n, pts, MINUTES[n], avg, top))
    lines += [
        "",
        "- A third reading improves the accuracy. A fourth adds little accuracy, but lets a reading that",
        "  does not fit be identified and left out.",
        "- The result can be no more accurate than the meter. With a meter accurate to ±(0.5 % + 2 digits)",
        "  the difference after calibration is up to about ±0.17 V, whichever calibration is used.",
        "- A board whose highest output is below 30 V runs at its highest voltage when set above it, and",
        "  the display alternates **A2** with the setpoint (see [LEDs and display](leds.md)).",
        "",
        "## Graphs",
        "",
        "Each graph shows the voltage measured at J2 against the setting, before and after a",
        "calibration with 3 readings. The line is the average board; the shaded band holds almost every board",
        "(99.7 %). The small graph shows the same results as the difference from the setting, where the",
        "two bands can be told apart. VLOGIC is the host's logic voltage: 3.3 V for a Raspberry Pi, Pico",
        "or ESP32, 5 V for an Arduino Uno, Nano or Mega.",
        "",
        "![Channel B measured voltage against setpoint, uncalibrated and calibrated, VLOGIC 3.3 V]"
        "(../images/accuracy-3v3.png)",
        "",
        "![Channel B measured voltage against setpoint, uncalibrated and calibrated, VLOGIC 5 V]"
        "(../images/accuracy-5v.png)",
        "",
        "To get an exact voltage at the load itself, measure Channel B at the load and adjust the setting",
        "until the meter shows the voltage you need. If your load needs at least 6 V and the board is not",
        "calibrated, set Channel B to 8 V or more.",
    ]
    text = "\n".join(lines) + "\n"
    if board == "1ch":
        for old, new in TEXT_1CH:
            assert old in text, old
            text = text.replace(old, new)
    return text


def main():
    stale = 0
    for board, path in PATHS:
        text, name = render(board), os.path.relpath(path, ROOT)
        if "--check" in sys.argv:
            with open(path, encoding="utf-8") as f:
                if f.read() == text:
                    print("%s is up to date" % name)
                else:
                    print("%s is out of date: run python3 tools/gen_accuracy_md.py" % name)
                    stale = 1
        else:
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
    return stale


if __name__ == "__main__":
    sys.exit(main())
