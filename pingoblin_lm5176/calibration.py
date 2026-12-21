"""This module corrects the output voltage from meter readings, for higher accuracy.

Without calibration the output is within about ±0.8 V of the setting (see output
accuracy in the user guide). Calibration starts with two meter readings, at 8 V and 29 V,
and fits a straight line through them. More readings can be added, one at a time, to improve
the accuracy: the library then fits a curve (a least-squares quadratic) through all of them
and uses it to choose the DAC code for each setting.

| Readings | Settings (V) | Fit | Worst error over 6–30 V, average board | Worst error over 6–30 V, 99.7 % of boards |
|---|---|---|---|---|
| 2 | 8, 29 | Straight line | ±0.04 V | ±0.09 V |
| 3 | 8, 29, then 20 | Quadratic | ±0.03 V | ±0.06 V |
| 4 or more | 8, 29, 20, then 13 | Least-squares quadratic | ±0.03 V | ±0.07 V |

The errors are for a meter accurate to ±(0.1 % + 2 digits) on a 0.01 V scale. The result can be
no more accurate than the meter: with a ±(0.5 % + 2 digit) meter the error is about ±0.17 V
however many readings are taken. A fourth reading adds little accuracy, but lets an
anomalous reading be identified and left out.

Each reading is checked by [`screen()`][pingoblin_lm5176.calibration.screen] and asked for
again only if it is outside 120 % of the expected range, or if, with three or more readings,
the leave-one-out test finds it is a clear outlier.

Most programs use the interactive [`run()`][pingoblin_lm5176.calibration.run]:

```
python3 -m pingoblin_lm5176.calibration          # Raspberry Pi
```
"""

import time

from .bus import ConfigError

SEQUENCE = (8.0, 29.0, 20.0, 13.0)
"""Calibration settings (V), in the order they are taken: the first two always, then each
added reading. Chosen for the lowest worst-case error at every step
(tools/calibration_study.py)."""

MAX_POINTS = 6
"""Most calibration readings."""

MAX_CORRECTION = 2.0
"""Largest difference between a reading and its setting (V) that
[`Calibration`][pingoblin_lm5176.calibration.Calibration] accepts at all."""

MIN_SPAN = 10.0
"""Smallest span between the lowest and highest calibration settings (V)."""

MIN_GAP = 3.0
"""Smallest gap between two calibration settings (V)."""

RANGE_FACTOR = 1.2
"""A reading is asked for again if it is outside this multiple of the expected range at its
setting (the range in the output accuracy table, about its expected average)."""

LOO_FACTOR = 0.5
"""Leave-one-out limit: a dropped reading is an outlier candidate when it departs from the line
through the others by more than this multiple of the DAC's non-linearity limit (14.5 steps)
plus the meter's counts (0.03 V), scaled by how far the line reaches (1 + the sum of the
line's weights). The largest value among 8000 simulated boards, with 3 to 5 readings, 3.3 V
and 5 V logic and 0.1 % and 0.5 % meters, was 0.47 (tools/calibration_study.py)."""

METER_COUNTS = 0.03
"""Meter count and rounding error allowed for (V): 2 digits of 0.01 V plus rounding."""

METER_GAIN = 0.005
"""Meter gain error allowed for in the slope check: ±0.5 %, a typical handheld meter."""

CONFIRM_PROMPT = ("Only the meter may be connected to J2: calibration switches it on at up to 29 V. "
                  "Type Y when only the meter is connected: ")
"""The question asked before the output channel is switched on."""

CONFIRM_TOLERANCE = 0.03
"""A repeated reading confirms the first if they differ by no more than this plus 0.1 % (V)."""

# name: (typical, change at the datasheet limit); the same model as the accuracy table
_PARTS = {
    "vref": (0.0, 0.012), "r_up": (0.0, 0.01), "r_down": (0.0, 0.01), "r_inj": (0.0, 0.01),
    "gain": (-0.001, 0.02), "offset": (0.0002, 0.0075), "inl": (0.0, 14.5),
}


def _output(code, vlogic, p):
    from .board import VREF, R_UP, R_DOWN, R_INJ
    vdac = max(0.0, (code * (1 + p["gain"]) + p["inl"]) * vlogic / 4096.0 + p["offset"] * vlogic)
    vref = VREF + p["vref"]
    ru, rd, ri = R_UP * (1 + p["r_up"]), R_DOWN * (1 + p["r_down"]), R_INJ * (1 + p["r_inj"])
    return vref + ru * (vref / rd + (vref - vdac) / ri)


def expected_range(setting, vlogic=3.3):
    """Expected output voltage at a setting on an uncalibrated board, with no load.

    Every part at its typical value gives the average; each part's datasheet limit is taken
    as 3 standard deviations and combined by root-sum-square for the range, which holds
    almost every board (99.7 %). These are the figures in the output accuracy table.

    Args:
        setting: The setting (V), 6.0 to 30.0.
        vlogic: The host's logic voltage (V).

    Returns:
        `(average, low, high)` in volts.

    Example:
        ```python
        from pingoblin_lm5176.calibration import expected_range

        print("%.2f %.2f %.2f" % expected_range(6.0))    # 6.02 5.25 6.79
        ```
    """
    from .board import code_for_voltage
    code = code_for_voltage(min(max(float(setting), 6.0), 30.0), vlogic)
    typ = dict((n, t) for n, (t, _) in _PARTS.items())
    centre = _output(code, vlogic, typ)
    var = 0.0
    for n, (t, half) in _PARTS.items():
        step = dict(typ)
        step[n] = t + half
        var += ((_output(code, vlogic, step) - centre) / 3.0) ** 2
    s3 = 3.0 * var ** 0.5
    return centre, centre - s3, centre + s3


class CalibrationError(ConfigError):
    """Calibration readings were rejected; the calibration in use is unchanged.

    Attributes:
        flags (list): The [`Flag`][pingoblin_lm5176.calibration.Flag]s that caused it.
    """

    def __init__(self, message, flags=()):
        ConfigError.__init__(self, message)
        self.flags = list(flags)


class Flag:
    """A calibration reading that should be taken again.

    Attributes:
        setting (float): The calibration setting (V).
        reading (float): The reading (V).
        reason (str): Why, in words.
        check (str): `"range"` (outside 120 % of the expected range), `"outlier"` (a clear
            outlier in the leave-one-out test) or `"inconsistent"` (the readings do not fit
            together, but the test cannot tell which one is wrong).
    """

    def __init__(self, setting, reading, reason, check):
        self.setting, self.reading, self.reason, self.check = setting, reading, reason, check

    def __repr__(self):
        return "Flag(%.2f V: %.3f V, %s)" % (self.setting, self.reading, self.reason)


class LeaveOneOut:
    """The leave-one-out result for one reading: the line through the other readings.

    Attributes:
        setting (float): The dropped reading's setting (V).
        reading (float): The dropped reading (V).
        predicted (float): The line's value at the setting (V).
        error_pct (float): `(reading - predicted) / predicted`, in %.
        limit_pct (float): The largest `error_pct` a real board can give here, in %.
        r_squared (float): R² of the line through the other readings (1.0 for two).
        slope (float): The line's slope (V/V).
        slope_error_pct (float): Difference between `slope` and the uncalibrated slope
            (1.000 V/V: the measured voltage equals the setting), in %.
        slope_limit_pct (tuple): The range of `slope_error_pct` a real board can give, in %.
    """

    def __init__(self, **kw):
        for k, v in kw.items():                  # MicroPython has no __dict__.update
            setattr(self, k, v)

    def __repr__(self):
        return ("LeaveOneOut(%.2f V: error %+.3f %% (limit %.3f %%), R² %.6f, slope %.4f (%+.2f %%))"
                % (self.setting, self.error_pct, self.limit_pct, self.r_squared, self.slope, self.slope_error_pct))


def _line(xs, ys):
    """Least-squares line: (slope, intercept, r_squared)."""
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    k = sxy / sxx
    c = my - k * mx
    ss_tot = sum((y - my) ** 2 for y in ys)
    ss_res = sum((y - (k * x + c)) ** 2 for x, y in zip(xs, ys))
    return k, c, (1.0 - ss_res / ss_tot) if ss_tot > 0 else 1.0


def _weights(xs, x0):
    """Weights w with sum(w * y) = the least-squares line's value at x0."""
    n = len(xs)
    mx = sum(xs) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    return [1.0 / n + (x0 - mx) * (x - mx) / sxx for x in xs]


def _base(vlogic):
    """Largest departure from a straight line one reading can have on its own (V): the DAC's
    non-linearity limit plus the meter's counts."""
    from .board import R_UP, R_INJ
    return 14.5 * vlogic / 4096.0 * R_UP / R_INJ + METER_COUNTS


def _slope_limits(vlogic):
    """Range of the slope (measured / setting) a real board can have, in % from 1.000."""
    a6, l6, h6 = expected_range(6.0, vlogic)
    a30, l30, h30 = expected_range(30.0, vlogic)
    k = RANGE_FACTOR
    lo = ((a30 - k * (a30 - l30)) - (a6 + k * (h6 - a6))) / 24.0
    hi = ((a30 + k * (h30 - a30)) - (a6 - k * (a6 - l6))) / 24.0
    return (lo - 1.0 - METER_GAIN) * 100.0, (hi - 1.0 + METER_GAIN) * 100.0


def leave_one_out(points, vlogic=3.3):
    """Drop each reading in turn and fit a straight line through the others.

    Needs 3 or more readings.

    Args:
        points: Pairs `(setting, reading)` in volts.
        vlogic: The host's logic voltage (V).

    Returns:
        A list of [`LeaveOneOut`][pingoblin_lm5176.calibration.LeaveOneOut], one per reading,
        in order of setting.

    Example:
        ```python
        from pingoblin_lm5176.calibration import leave_one_out

        for r in leave_one_out([(8.0, 8.05), (20.0, 20.45), (29.0, 29.10)]):
            print(r)
        # LeaveOneOut(8.00 V: error -9.720 % (limit 3.333 %), R² 1.000000, slope 0.9611 (-3.89 %))
        # LeaveOneOut(20.00 V: error +1.850 % (limit 0.634 %), R² 1.000000, slope 1.0024 (+0.24 %))
        # LeaveOneOut(29.00 V: error -2.185 % (limit 0.749 %), R² 1.000000, slope 1.0333 (+3.33 %))
        ```
    """
    pts = sorted((float(x), float(y)) for x, y in points)
    if len(pts) < 3:
        raise ConfigError("the leave-one-out test needs 3 or more readings")
    base = _base(vlogic)
    s_lo, s_hi = _slope_limits(vlogic)
    out = []
    for i, (x, y) in enumerate(pts):
        rest = pts[:i] + pts[i + 1:]
        rx, ry = [p[0] for p in rest], [p[1] for p in rest]
        k, c, r2 = _line(rx, ry)
        pred = k * x + c
        w = _weights(rx, x)
        limit = LOO_FACTOR * base * (1.0 + sum(abs(v) for v in w))
        out.append(LeaveOneOut(setting=x, reading=y, predicted=pred, error_pct=(y - pred) / pred * 100.0,
                               limit_pct=limit / pred * 100.0, r_squared=r2, slope=k,
                               slope_error_pct=(k - 1.0) * 100.0, slope_limit_pct=(s_lo, s_hi),
                               _rest=rest))
    return out


def _rest_fit(r):
    """Sum of squared residuals of the line through the readings left after dropping one."""
    xs, ys = [p[0] for p in r._rest], [p[1] for p in r._rest]
    k, c, _ = _line(xs, ys)
    return sum((y - (k * x + c)) ** 2 for x, y in zip(xs, ys))


def _clear_outlier(over, vlogic):
    """The one reading in `over` that is a clear outlier, or None.

    A reading is a clear outlier when the readings left without it fit together (their slope
    is one a board can have and, with 3 or more left, their R² is within what real boards
    give) and, with 3 or more left, they fit at least 4 times better (sum of squared
    residuals) than the readings left without any other candidate."""
    ok = []
    for r in over:
        lo, hi = r.slope_limit_pct
        if not lo <= r.slope_error_pct <= hi:
            continue
        ss = _rest_fit(r)
        if len(r._rest) >= 3:
            ys = [p[1] for p in r._rest]
            my = sum(ys) / len(ys)
            ss_tot = sum((v - my) ** 2 for v in ys)
            r2_min = 1.0 - len(r._rest) * (LOO_FACTOR * _base(vlogic)) ** 2 / ss_tot
            if r.r_squared < r2_min:
                continue
        ok.append((ss, r))
    if len(ok) == 1:
        return ok[0][1]
    if len(ok) > 1 and len(ok[0][1]._rest) >= 3:
        ok.sort(key=lambda t: t[0])
        if ok[1][0] >= 4.0 * ok[0][0]:
            return ok[0][1]
    return None


def screen(points, vlogic=3.3, confirmed=()):
    """Find calibration readings that should be taken again.

    A reading is flagged only if:

    a. it is outside 120 % of the expected range at its setting (see
       [`expected_range()`][pingoblin_lm5176.calibration.expected_range]), or
    b. with 3 or more readings, the leave-one-out test (see
       [`leave_one_out()`][pingoblin_lm5176.calibration.leave_one_out]) finds it is a clear
       outlier: its error from the line through the others is above the limit, and the others
       fit together (their slope is within the range a board can have and their R² is
       normal) clearly better than without any other reading. If the test cannot tell which
       reading is wrong, each reading over the limit is flagged as `"inconsistent"`.

    Readings in `confirmed` (read a second time with the same result) are never flagged.

    Args:
        points: 2 to 6 pairs `(setting, reading)` in volts; `setting` is the nominal setting.
        vlogic: The host's logic voltage (V).
        confirmed: Settings whose readings have been confirmed.

    Returns:
        A list of [`Flag`][pingoblin_lm5176.calibration.Flag]s, empty if every reading passed.

    Example:
        ```python
        from pingoblin_lm5176.calibration import screen

        print(screen([(8.0, 8.05), (13.0, 13.40), (20.0, 20.07), (29.0, 29.10)]))
        # [Flag(13.00 V: 13.400 V, clear outlier: +2.61 % from the line through the others ...)]
        ```
    """
    pts = sorted((float(x), float(y)) for x, y in points)
    conf = set(round(float(c), 2) for c in confirmed)
    flags = []
    # a. expected range
    for x, y in pts:
        avg, lo, hi = expected_range(x, vlogic)
        a, b = avg - RANGE_FACTOR * (avg - lo), avg + RANGE_FACTOR * (hi - avg)
        if not a <= y <= b and round(x, 2) not in conf:
            flags.append(Flag(x, y, "outside 120 %% of the expected range (%.2f-%.2f V)" % (a, b), "range"))
    if flags or len(pts) < 3:
        return flags
    # b. leave one out
    results = leave_one_out(pts, vlogic)
    over = [r for r in results if abs(r.error_pct) > r.limit_pct]
    if not over:
        return flags
    r = _clear_outlier(over, vlogic)
    if r is not None:
        if round(r.setting, 2) not in conf:
            flags.append(Flag(r.setting, r.reading, "clear outlier: %+.2f %% from the line through the others "
                              "(limit %.2f %%); without it R² %.6f, slope %+.2f %% from uncalibrated"
                              % (r.error_pct, r.limit_pct, r.r_squared, r.slope_error_pct), "outlier"))
        return flags
    for r in over:
        if round(r.setting, 2) not in conf:
            flags.append(Flag(r.setting, r.reading, "the readings do not fit together (%+.2f %% from the line "
                              "through the others): this one or another is wrong" % r.error_pct, "inconsistent"))
    return flags


class Calibration:
    """A fitted correction: the measured output voltage as a function of the nominal one.

    A straight line through 2 readings; a least-squares quadratic through 3 to 6.

    Args:
        points: 2 to 6 pairs `(nominal, measured)` in volts. `nominal` is the uncalibrated
            setting that was active when `measured` was read at J2.

    Raises:
        ConfigError: Fewer than 2 or more than 6 points, settings closer than 3 V or
            spanning less than 10 V, a reading more than 2 V from its setting, or readings
            that do not rise with the setting.

    Example:
        ```python
        from pingoblin_lm5176.calibration import Calibration

        cal = Calibration([(8.0, 7.82), (29.0, 28.61)])
        print("%.2f" % cal.measured(18.0))             # 17.72
        ```
    """

    def __init__(self, points):
        pts = sorted((float(x), float(y)) for x, y in points)
        if not 2 <= len(pts) <= MAX_POINTS:
            raise ConfigError("calibration needs 2 to %d readings, got %d" % (MAX_POINTS, len(pts)))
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
        self._coef = _fit(pts)
        prev = None
        x = 3.0
        while x <= 31.0:                         # must rise with the setting, or it cannot be inverted
            y = self.measured(x)
            if prev is not None and y <= prev:
                raise ConfigError("calibration readings are not consistent (the output would not rise with the "
                                  "setting): check the meter and repeat")
            prev = y
            x += 0.25

    def measured(self, nominal):
        """The output voltage expected at a nominal (uncalibrated) setting (V)."""
        t = (nominal - 18.0) / 12.0
        a, b, c = self._coef
        return a + t * (b + t * c)

    def to_list(self):
        """The points as a list of `[nominal, measured]` pairs, for saving."""
        return [[x, y] for x, y in self.points]

    def __repr__(self):
        return "Calibration(%r)" % ([(round(x, 3), round(y, 3)) for x, y in self.points],)


def _fit(pts):
    """Coefficients (a, b, c) of a + b t + c t², t = (x - 18) / 12: a line through 2 points,
    a least-squares quadratic through 3 or more."""
    ts = [(x - 18.0) / 12.0 for x, _ in pts]
    ys = [y for _, y in pts]
    if len(pts) == 2:
        b = (ys[1] - ys[0]) / (ts[1] - ts[0])
        return ys[0] - b * ts[0], b, 0.0
    # normal equations, 3 x 3, solved by Gaussian elimination
    s = [sum(t ** k for t in ts) for k in range(5)]
    m = [[s[0], s[1], s[2], sum(ys)],
         [s[1], s[2], s[3], sum(t * y for t, y in zip(ts, ys))],
         [s[2], s[3], s[4], sum(t * t * y for t, y in zip(ts, ys))]]
    for i in range(3):
        p = max(range(i, 3), key=lambda r: abs(m[r][i]))
        m[i], m[p] = m[p], m[i]
        for r in range(i + 1, 3):
            f = m[r][i] / m[i][i]
            for c in range(i, 4):
                m[r][c] -= f * m[i][c]
    x = [0.0, 0.0, 0.0]
    for i in (2, 1, 0):
        x[i] = (m[i][3] - sum(m[i][c] * x[c] for c in range(i + 1, 3))) / m[i][i]
    return x[0], x[1], x[2]


def next_setting(settings):
    """The suggested setting (V) for the next reading, given those already taken: the next in
    [`SEQUENCE`][pingoblin_lm5176.calibration.SEQUENCE] at least 3 V from every reading,
    then the middle of the widest gap."""
    taken = sorted(float(s) for s in settings)
    for v in SEQUENCE:
        if all(abs(v - s) >= MIN_GAP for s in taken):
            return v
    edges = [6.0] + taken + [30.0]
    gaps = [(b - a, (a + b) / 2.0) for a, b in zip(edges, edges[1:])]
    return float(int(max(gaps)[1] + 0.5))


def run(board, points=None, add=False, read=None, write=print, settle_s=2.0):
    """Calibrate the output channel interactively, with a meter on J2.

    First asks for confirmation (`Y`) that only the meter is connected to J2, and stops,
    changing nothing, if it is not given. Then takes readings at 8 V and 29 V and saves a calibration, then offers to add readings (20 V,
    then 13 V, or any other setting) to improve the accuracy, saving after each one. A reading
    is asked for again only if it is flagged by [`screen()`][pingoblin_lm5176.calibration.screen]:
    if the repeat matches the first reading it is confirmed and used; otherwise the repeat
    replaces it and is checked again. A reading still flagged after three tries is left out.
    The output channel is left at its previous setting and on/off state.

    Args:
        board: A [`PowerBoard`][pingoblin_lm5176.board.PowerBoard].
        points: Number of readings to take without asking (2 to 6), or `None` to start with
            2 and ask after each whether to add another.
        add: `True` to keep the saved calibration's readings and add to them.
        read: Function that shows a prompt and returns the typed text (default `input`).
        write: Function that prints a line (default `print`).
        settle_s: Wait after each change before asking for the reading (s).

    Returns:
        The new [`Calibration`][pingoblin_lm5176.calibration.Calibration].

    Raises:
        CalibrationError: The readings were rejected; the previous calibration is kept.
        ConfigError: `points` is not 2 to 6.

    Example:
        ```python
        from pingoblin_lm5176.calibration import run

        run(board)          # 8 V and 29 V, then asks whether to add a reading
        ```
    """
    if points is not None and not 2 <= points <= MAX_POINTS:
        raise ConfigError("points must be 2 to %d" % MAX_POINTS)
    if read is None:
        read = input
    old_cal = board.calibration
    old_v, was_on = board.setpoint, board.enabled
    readings = {}                                  # nominal setting -> reading
    confirmed = set()
    if add and old_cal is not None:
        for x, y in old_cal.points:
            readings[x] = y
            confirmed.add(round(x, 2))
    write("Output channel calibration. Disconnect the load from J2 and connect a meter (DC volts) to J2.")
    if read(CONFIRM_PROMPT).strip().lower() not in ("y", "yes"):
        raise CalibrationError("calibration not started: disconnect everything except the meter from J2, then "
                               "run it again. Nothing was changed")

    def number(prompt):
        while True:
            text = read(prompt).strip().replace(",", ".")
            try:
                return float(text)
            except ValueError:
                write("Type the reading as a number, for example 20.04")

    def measure(v, again=False):
        cal_now, board._cal = board._cal, None       # readings are taken at nominal settings
        try:
            board.enable(v)
            x = board.setpoint
        finally:
            board._cal = cal_now
        time.sleep(settle_s)
        return x, number(("Set to %g V again. Check the meter and type the reading (V): " if again
                                       else "Set to %g V. Meter reading (V): ") % round(v, 1))

    def settle_flags():
        """Ask again for flagged readings, up to three times each; leave out any still flagged."""
        for _ in range(3):
            flags = screen(readings.items(), board.vlogic, confirmed)
            if not flags:
                return
            for f in flags:
                write("Check: the %.0f V reading, %.3f V, %s." % (f.setting, f.reading, f.reason))
                x, again = measure(f.setting, again=True)
                if abs(again - readings[f.setting]) <= CONFIRM_TOLERANCE + 0.001 * abs(again):
                    confirmed.add(round(f.setting, 2))
                else:
                    readings[f.setting] = again
        for f in screen(readings.items(), board.vlogic, confirmed):
            write("The %.0f V reading is left out." % f.setting)
            del readings[f.setting]
        if len(readings) < 2 or max(readings) - min(readings) < MIN_SPAN:
            raise CalibrationError("calibration rejected: the readings kept changing. Check that no load is "
                                   "connected and the meter is on DC volts at J2, then repeat")

    board.clear_calibration()
    cal = None
    taken = [0]
    try:
        while True:
            taken[0] += 1
            if taken[0] > 4 * MAX_POINTS:
                raise CalibrationError("calibration stopped: the readings keep changing. Check that no load is "
                                       "connected and the meter is on DC volts at J2, then repeat")
            n = len(readings)
            if n >= 2:
                if points is not None and n >= points or n >= MAX_POINTS:
                    break
                if points is None:
                    v = next_setting(readings)
                    text = read("Add a reading to improve accuracy? Enter for %g V, another voltage, or D when "
                                "done: " % v).strip().lower()
                    if text in ("d", "done", "q", "n", "no"):
                        break
                    if text:
                        try:
                            v = float(text.replace(",", "."))
                        except ValueError:
                            write("Type Enter, a voltage from 6 to 30, or D")
                            continue
                        if not 6.0 <= v <= 30.0 or any(abs(v - s) < MIN_GAP for s in readings):
                            write("Choose a voltage from 6 to 30 V, at least %g V from the readings taken" % MIN_GAP)
                            continue
                else:
                    v = next_setting(readings)
            else:
                v = next_setting(readings)
            x, y = measure(v)
            readings[x] = y
            if len(readings) >= 2:
                settle_flags()
                if len(readings) >= 2 and max(readings) - min(readings) >= MIN_SPAN:
                    cal = board.calibrate(sorted(readings.items()), check=False)
                    write("Saved, %d readings: the output is within about ±%.2f V." % (
                        len(readings), 0.09 if len(readings) == 2 else 0.06))
        if cal is None:
            raise CalibrationError("calibration rejected: too few readings could be used. Check that no load is "
                                   "connected and the meter is on DC volts at J2, then repeat")
    except BaseException:
        if old_cal is not None:
            board.calibrate(old_cal.points, check=False)
        else:
            board.clear_calibration()
        raise
    finally:
        if old_v >= 6.0:
            board.set_voltage(min(old_v, board.v_max))
        if not was_on:
            board.disable()
    write("Calibration saved: %s" % ", ".join("%.2f V -> %.3f V" % (x, y) for x, y in cal.points))
    if board.state_file:
        write("Stored in %s and used by every program that uses this file." % board.state_file)
    else:
        write("No state file is in use: pass calibration=%r to PowerBoard to use it again." % (cal.to_list(),))
    return cal


def _main():
    import argparse
    from .board import PowerBoard
    ap = argparse.ArgumentParser(description="Calibrate the PinGoblin LM5176 output channel with a meter on J2.")
    ap.add_argument("--points", type=int, choices=range(2, MAX_POINTS + 1),
                    help="number of readings to take without asking (default: 2, then ask)")
    ap.add_argument("--add", action="store_true", help="add readings to the saved calibration")
    ap.add_argument("--en-pin", type=int, default=17, help="GPIO wired to the board's enable pin (default 17)")
    ap.add_argument("--address", type=lambda s: int(s, 0), default=0x60, help="DAC address, 0x60 or 0x61")
    ap.add_argument("--clear", action="store_true", help="remove the saved calibration and exit")
    args = ap.parse_args()
    with PowerBoard(en_pin=args.en_pin, address=args.address) as board:
        if args.clear:
            board.clear_calibration()
            print("Calibration removed.")
        else:
            run(board, args.points, add=args.add)


if __name__ == "__main__":
    _main()
