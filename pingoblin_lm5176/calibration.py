"""This module corrects the Channel B voltage from meter readings, for higher accuracy.

Without calibration the output is within about ±0.8 V of the setting (see Channel B
accuracy in the user guide). Calibration measures Channel B at two to four settings and fits
a curve through the readings; the library then uses the curve to choose the DAC code for
each setting.

| Points | Settings (V) | Fit | Worst error over 6–30 V, average board | Worst error over 6–30 V, 99.7 % of boards |
|---|---|---|---|---|
| 2 | 9, 28 | Straight line | ±0.04 V | ±0.08 V |
| 3 | 7, 20, 29 | Quadratic | ±0.03 V | ±0.06 V |
| 4 | 6, 14, 24, 30 | Cubic | ±0.03 V | ±0.05 V |

The errors are for a meter accurate to ±(0.1 % + 2 digits) on a 0.01 V scale. The result can be
no more accurate than the meter: with a ±(0.5 % + 2 digit) meter the error is about ±0.17 V
whichever routine is used.

Most programs use [`PowerBoard.calibrate()`][pingoblin_lm5176.board.PowerBoard.calibrate]
or the interactive [`run()`][pingoblin_lm5176.calibration.run]:

```
python3 -m pingoblin_lm5176.calibration          # Raspberry Pi: 3 points
```
"""

import time

from .bus import ConfigError

ROUTINES = {2: (9.0, 28.0), 3: (7.0, 20.0, 29.0), 4: (6.0, 14.0, 24.0, 30.0)}
"""Calibration settings (V) for 2, 3 and 4 points, chosen for the lowest worst-case error."""

MAX_CORRECTION = 2.0
"""Largest difference between a reading and its setting (V) accepted by
[`Calibration`][pingoblin_lm5176.calibration.Calibration] itself. The screening in
[`screen()`][pingoblin_lm5176.calibration.screen] is tighter."""

MIN_SPAN = 10.0
"""Smallest accepted span between the lowest and highest calibration settings (V)."""

MIN_GAP = 3.0
"""Smallest accepted gap between two calibration settings (V)."""

METER_GAIN = 0.005
"""Meter gain error allowed for in the screening limits: ±0.5 %, a typical handheld meter."""

METER_COUNTS = 0.03
"""Meter count and rounding error allowed for in the screening limits (V): 2 digits of 0.01 V
plus rounding."""

FLAG_RESIDUAL = 0.10
"""Departure from a straight line through the other readings (V, at 3.3 V logic) above which a
reading is flagged and asked for again. Above the 99.99th percentile of real boards
(tools/calibration_study.py), so almost every flag is a misreading. Scaled up with VLOGIC,
because the DAC's non-linearity is fixed in steps and a step is larger at 5 V."""

PREVIOUS_TOLERANCE = 0.15
"""Largest difference (V), after allowing for a different meter's gain, between a new reading and
the calibration it replaces, before the reading is flagged."""

CONFIRM_TOLERANCE = 0.03
"""Two readings of the same setting agree if they differ by no more than this plus 0.1 % (V)."""

_DATASHEET = {          # worst-case limits, as in tools/gen_accuracy_md.py
    "vref": 0.012, "r_up": 0.01, "r_down": 0.01, "r_inj": 0.01,
    "gain": 0.02, "offset": 0.0075, "inl": 14.5,
}


class CalibrationError(ConfigError):
    """Calibration readings were rejected; the calibration in use is unchanged.

    Attributes:
        flags (list): The [`Flag`][pingoblin_lm5176.calibration.Flag]s that caused it.
    """

    def __init__(self, message, flags=()):
        ConfigError.__init__(self, message)
        self.flags = list(flags)


class Flag:
    """A calibration reading that was flagged as anomalous.

    Attributes:
        setting (float): The calibration setting (V).
        reading (float): The reading (V).
        reason (str): Why it was flagged, in words.
        impossible (bool): `True` if no board can produce the reading (outside the worst-case
            datasheet limits): it is never used, even when read again. `False` if it is only
            unlikely: a reading confirmed by reading it again is used.
    """

    def __init__(self, setting, reading, reason, impossible):
        self.setting, self.reading, self.reason, self.impossible = setting, reading, reason, impossible

    def __repr__(self):
        return "Flag(%.2f V: %.3f V, %s)" % (self.setting, self.reading, self.reason)


def _corners(nominals, vlogic):
    """Channel B voltage at each nominal setting, for every combination of the datasheet limits."""
    from .board import VREF, R_UP, R_DOWN, R_INJ, code_for_voltage
    codes = [code_for_voltage(min(max(x, 6.0), 30.0), vlogic) for x in nominals]
    names = list(_DATASHEET)
    out = []
    for k in range(1 << len(names)):
        p = {}
        for i, n in enumerate(names):
            p[n] = _DATASHEET[n] if (k >> i) & 1 else -_DATASHEET[n]
        vref = VREF + p["vref"]
        ru, rd, ri = R_UP * (1 + p["r_up"]), R_DOWN * (1 + p["r_down"]), R_INJ * (1 + p["r_inj"])
        row = []
        for c in codes:
            vdac = max(0.0, (c * (1 + p["gain"]) + p["inl"]) * vlogic / 4096.0 + p["offset"] * vlogic)
            row.append(vref + ru * (vref / rd + (vref - vdac) / ri))
        out.append(row)
    return out


def _inl_volts(vlogic):
    """Worst-case DAC non-linearity as a Channel B voltage (V)."""
    from .board import R_UP, R_INJ
    return _DATASHEET["inl"] * vlogic / 4096.0 * R_UP / R_INJ


def _line(xs, ys):
    """Least-squares line through the points: (residuals, the residual-maker matrix I - H)."""
    n = len(xs)
    mx = sum(xs) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    m = [[(1.0 if i == j else 0.0) - (1.0 / n + (xs[i] - mx) * (xs[j] - mx) / sxx) for j in range(n)]
         for i in range(n)]
    res = [sum(m[i][j] * ys[j] for j in range(n)) for i in range(n)]
    return res, m


def screen(points, vlogic=3.3, previous=None, confirmed=()):
    """Check calibration readings for anomalies before they are used.

    Four checks, each against limits worked out from the board's worst-case datasheet values:

    1. **Plausible:** each reading is inside the range any board can produce at its setting,
       widened for the meter. Outside it the reading is impossible.
    2. **Gain:** the slope through the readings is one a board can have.
    3. **Consistent:** with 3 or 4 readings, each must lie close to a straight line through
       the others (real boards are straight to within the DAC's non-linearity). With 4
       readings a single misreading is identified; with 3 the set is flagged as a whole.
    4. **Previous calibration:** each reading must agree with the calibration it replaces,
       after allowing for a meter with a different gain. A single misreading is identified
       with 3 or 4 readings.

    Readings in `confirmed` (read twice with the same result) are only flagged if impossible.

    Args:
        points: 2 to 4 pairs `(setting, reading)` in volts; `setting` is the nominal setting.
        vlogic: The host's logic voltage (V).
        previous: The [`Calibration`][pingoblin_lm5176.calibration.Calibration] being
            replaced, or `None`.
        confirmed: Settings whose readings have been confirmed.

    Returns:
        A list of [`Flag`][pingoblin_lm5176.calibration.Flag]s, empty if every reading passed.

    Example:
        ```python
        from pingoblin_lm5176.calibration import screen

        print(screen([(7.0, 7.03), (20.0, 20.40), (29.0, 29.05)]))
        # [Flag(7.00 V: 7.030 V, the readings do not fit together: ...), ...]  all three
        ```
    """
    pts = sorted((float(x), float(y)) for x, y in points)
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    n = len(pts)
    conf = set(round(float(c), 2) for c in confirmed)
    flags = []
    corners = _corners(xs, vlogic)
    inl = _inl_volts(vlogic)
    scale = 0.4 + 0.6 * vlogic / 3.3                 # non-linearity part of FLAG_RESIDUAL grows with VLOGIC

    def flag(i, reason, impossible):
        if impossible or round(xs[i], 2) not in conf:
            flags.append(Flag(xs[i], ys[i], reason, impossible))

    # 1. plausible
    bad = set()
    for i in range(n):
        lo = min(c[i] for c in corners) * (1 - METER_GAIN) - METER_COUNTS
        hi = max(c[i] for c in corners) * (1 + METER_GAIN) + METER_COUNTS
        if not lo <= ys[i] <= hi:
            flag(i, "outside %.2f-%.2f V, the range any board can produce at this setting" % (lo, hi), True)
            bad.add(i)
    if bad or n < 2:
        return flags
    # 2. gain, between the end readings
    span = xs[-1] - xs[0]
    slopes = [(c[-1] - c[0]) / span for c in corners]
    margin = (2 * inl + 2 * METER_COUNTS) / span + METER_GAIN
    slope = (ys[-1] - ys[0]) / span
    if not min(slopes) - margin <= slope <= max(slopes) + margin:
        for i in range(n):
            flag(i, "the readings rise %.3f V per volt; a board rises %.3f-%.3f" %
                 (slope, min(slopes) - margin, max(slopes) + margin), True)
        return flags
    # 3. consistent
    if n >= 3:
        res, m = _line(xs, ys)
        limit = FLAG_RESIDUAL * scale
        if max(abs(r) for r in res) > limit:
            hard = [abs(res[i]) > inl * sum(abs(v) for v in m[i]) + 2 * METER_COUNTS for i in range(n)]
            culprits = []
            if n == 4:
                for i in range(n):
                    rest = [j for j in range(n) if j != i]
                    r3, _ = _line([xs[j] for j in rest], [ys[j] for j in rest])
                    if max(abs(r) for r in r3) <= limit / 2:
                        culprits.append(i)
            if len(culprits) == 1:
                flag(culprits[0], "does not fit the other readings", hard[culprits[0]])
            else:
                for i in range(n):
                    flag(i, "the readings do not fit together: one of them is probably wrong", any(hard))
            return flags
    # 4. previous calibration
    if previous is not None:
        d = [ys[i] - previous.measured(xs[i]) for i in range(n)]
        ratios = sorted(d[i] / xs[i] for i in range(n))
        g = (ratios[(n - 1) // 2] + ratios[n // 2]) / 2         # median: a different meter's gain
        off = [abs(d[i] - g * xs[i]) > PREVIOUS_TOLERANCE * scale for i in range(n)]
        if any(off):
            many = sum(off) > 1 or n == 2
            for i in range(n):
                if off[i] or (many and n == 2):
                    flag(i, "differs by %+.2f V from the previous calibration" % (d[i] - g * xs[i])
                         if not many or n > 2 else "differs from the previous calibration", False)
    return flags


class Calibration:
    """A fitted correction: the measured Channel B voltage as a function of the nominal one.

    The curve passes through every point: a straight line for 2 points, a quadratic for 3,
    a cubic for 4.

    Args:
        points: 2 to 4 pairs `(nominal, measured)` in volts. `nominal` is the uncalibrated
            setting that was active when `measured` was read at J2.

    Raises:
        ConfigError: Fewer than 2 or more than 4 points, settings closer than 3 V or
            spanning less than 10 V, a reading more than 2 V from its setting, or readings
            that do not rise with the setting.

    Example:
        ```python
        from pingoblin_lm5176.calibration import Calibration

        cal = Calibration([(8.0, 7.82), (28.0, 27.61)])
        print("%.2f" % cal.measured(18.0))             # 17.72
        ```
    """

    def __init__(self, points):
        pts = sorted((float(x), float(y)) for x, y in points)
        if not 2 <= len(pts) <= 4:
            raise ConfigError("calibration needs 2 to 4 readings, got %d" % len(pts))
        for x, y in pts:
            if abs(y - x) > MAX_CORRECTION:
                raise ConfigError("calibration reading %.2f V at the %.2f V setting differs by more than %.1f V: "
                                  "check the meter (DC volts, at J2) and repeat" % (y, x, MAX_CORRECTION))
        for (x0, _), (x1, _) in zip(pts, pts[1:]):
            if x1 - x0 < MIN_GAP:
                raise ConfigError("calibration settings %.1f V and %.1f V are closer than %.0f V" % (x0, x1, MIN_GAP))
        if pts[-1][0] - pts[0][0] < MIN_SPAN:
            raise ConfigError("calibration settings must span at least %.0f V" % MIN_SPAN)
        self.points = pts
        # the curve must rise with the setting over the whole range, or it cannot be inverted
        prev = None
        x = 3.0
        while x <= 31.0:
            y = self.measured(x)
            if prev is not None and y <= prev:
                raise ConfigError("calibration readings are not consistent (the output would not rise with the "
                                  "setting): check the meter and repeat")
            prev = y
            x += 0.25

    def measured(self, nominal):
        """The Channel B voltage expected at a nominal (uncalibrated) setting (V)."""
        total = 0.0
        for i, (xi, yi) in enumerate(self.points):
            term = yi
            for j, (xj, _) in enumerate(self.points):
                if j != i:
                    term *= (nominal - xj) / (xi - xj)
            total += term
        return total

    def to_list(self):
        """The points as a list of `[nominal, measured]` pairs, for saving."""
        return [[x, y] for x, y in self.points]

    def __repr__(self):
        return "Calibration(%r)" % ([(round(x, 3), round(y, 3)) for x, y in self.points],)


def run(board, points=3, read=None, write=print, settle_s=2.0):
    """Calibrate Channel B interactively, with a meter on J2.

    Switches Channel B on at each calibration setting in turn and asks for the meter reading,
    twice: a reading is used once two entries in a row agree (within 0.03 V + 0.1 %), which
    catches typing mistakes of any size. The readings are then screened (see [`screen()`][pingoblin_lm5176.calibration.screen]):
    each flagged reading is set again and asked for again. A reading that comes back the same
    is confirmed and used; one that comes back different replaces the first and is screened
    again. Readings no board can produce are never used. Channel B is left at its previous
    setting and on/off state.

    Args:
        board: A [`PowerBoard`][pingoblin_lm5176.board.PowerBoard].
        points: 2, 3 (recommended) or 4.
        read: Function that shows a prompt and returns the typed text (default `input`).
        write: Function that prints a line (default `print`).
        settle_s: Wait after each change before asking for the reading (s).

    Returns:
        The new [`Calibration`][pingoblin_lm5176.calibration.Calibration].

    Raises:
        CalibrationError: The readings were rejected; the previous calibration is kept.
        ConfigError: `points` is not 2, 3 or 4.

    Example:
        ```python
        from pingoblin_lm5176.calibration import run

        run(board)          # asks for three meter readings
        ```
    """
    if points not in ROUTINES:
        raise ConfigError("points must be 2, 3 or 4")
    if read is None:
        read = input
    old_cal = board.calibration
    old_v, was_on = board.setpoint, board.enabled
    write("Channel B calibration, %d points. Disconnect the load from J2 and connect a meter (DC volts)." % points)
    write("Channel B will switch on at %s V." % ", ".join("%g" % v for v in ROUTINES[points]))

    def number(v, prompt):
        while True:
            text = read(prompt % v).strip().replace(",", ".")
            try:
                return float(text)
            except ValueError:
                write("Type the reading as a number, for example %.2f" % v)

    def ask(v, prompt):
        """Each reading is typed twice; it is used once two entries in a row agree."""
        board.enable(v)
        time.sleep(settle_s)
        first = number(v, prompt)
        while True:
            again = number(v, "Check the meter and type the %g V reading again: ")
            if abs(again - first) <= CONFIRM_TOLERANCE + 0.001 * abs(again):
                return again
            write("The two readings differ (%.3f V and %.3f V)." % (first, again))
            first = again

    board.clear_calibration()
    try:
        readings = {}
        nominal = {}
        for v in ROUTINES[points]:
            readings[v] = ask(v, "Set to %g V. Meter reading (V): ")
            nominal[v] = board.setpoint
        confirmed = set()
        for _ in range(3):
            pairs = [(nominal[v], readings[v]) for v in ROUTINES[points]]
            flags = screen(pairs, board.vlogic, old_cal, [nominal[v] for v in confirmed])
            if not flags:
                break
            if all(f.impossible and f.setting in [nominal[v] for v in confirmed] for f in flags):
                break                           # confirmed and still impossible: asking again cannot help
            for f in flags:
                v = min(ROUTINES[points], key=lambda s: abs(nominal[s] - f.setting))
                write("Check: the %g V reading, %.3f V, %s." % (v, readings[v], f.reason))
                again = ask(v, "Set to %g V again. Meter reading (V): ")
                if abs(again - readings[v]) <= CONFIRM_TOLERANCE + 0.001 * abs(again):
                    confirmed.add(v)
                else:
                    readings[v] = again
                    confirmed.discard(v)
        pairs = [(nominal[v], readings[v]) for v in ROUTINES[points]]
        flags = screen(pairs, board.vlogic, old_cal, [nominal[v] for v in confirmed])
        if flags:
            raise CalibrationError("calibration rejected: %s. Check that no load is connected and the meter is on "
                                   "DC volts at J2, then repeat" % "; ".join(
                                       "%.2f V reading %.3f V %s" % (f.setting, f.reading, f.reason) for f in flags),
                                   flags)
        cal = board.calibrate(pairs, check=False)
    except BaseException:
        if old_cal is not None:
            board.calibrate(old_cal.points, check=False)
        raise
    finally:
        if old_v >= 6.0:
            board.set_voltage(min(old_v, board.v_max))
        if not was_on:
            board.disable()
    if confirmed:
        write("Readings at %s V were checked twice and are used." % ", ".join("%g" % v for v in sorted(confirmed)))
    write("Calibration saved: %s" % ", ".join("%.2f V -> %.3f V" % (x, y) for x, y in cal.points))
    if board.state_file:
        write("Stored in %s and used by every program that uses this file." % board.state_file)
    else:
        write("No state file is in use: pass calibration=%r to PowerBoard to use it again." % (cal.to_list(),))
    return cal


def _main():
    import argparse
    from .board import PowerBoard
    ap = argparse.ArgumentParser(description="Calibrate PinGoblin LM5176 Channel B with a meter on J2.")
    ap.add_argument("--points", type=int, default=3, choices=(2, 3, 4), help="number of readings (default 3)")
    ap.add_argument("--en-pin", type=int, default=17, help="GPIO wired to EN_B (default 17)")
    ap.add_argument("--address", type=lambda s: int(s, 0), default=0x60, help="DAC address, 0x60 or 0x61")
    ap.add_argument("--clear", action="store_true", help="remove the saved calibration and exit")
    args = ap.parse_args()
    with PowerBoard(en_pin=args.en_pin, address=args.address) as board:
        if args.clear:
            board.clear_calibration()
            print("Calibration removed.")
        else:
            run(board, args.points)


if __name__ == "__main__":
    _main()
