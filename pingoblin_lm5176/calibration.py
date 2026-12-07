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
"""Largest accepted difference between a reading and its setting (V): a larger one is a
misreading or a wiring fault, not part tolerance."""

MIN_SPAN = 10.0
"""Smallest accepted span between the lowest and highest calibration settings (V)."""

MIN_GAP = 3.0
"""Smallest accepted gap between two calibration settings (V)."""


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

    Clears any existing calibration, switches Channel B on at each calibration setting in
    turn and asks for the meter reading, then saves the new calibration. Channel B is left
    at its previous setting and on/off state.

    Args:
        board: A [`PowerBoard`][pingoblin_lm5176.board.PowerBoard].
        points: 2, 3 (recommended) or 4.
        read: Function that shows a prompt and returns the typed text (default `input`).
        write: Function that prints a line (default `print`).
        settle_s: Wait after each change before asking for the reading (s).

    Returns:
        The new [`Calibration`][pingoblin_lm5176.calibration.Calibration].

    Raises:
        ConfigError: `points` is not 2, 3 or 4, or the readings were rejected (nothing is
            changed).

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
    board.clear_calibration()
    pairs = []
    try:
        for v in ROUTINES[points]:
            board.enable(v)
            time.sleep(settle_s)
            while True:
                text = read("Set to %g V. Meter reading (V): " % v).strip().replace(",", ".")
                try:
                    pairs.append((board.setpoint, float(text)))
                    break
                except ValueError:
                    write("Type the reading as a number, for example %.2f" % v)
        cal = board.calibrate(pairs)
    except BaseException:
        if old_cal is not None:
            board.calibrate(old_cal.points)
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
