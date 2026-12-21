"""Output channel calibration: the fit, input checks, the board using it, saving and restoring it,
the A2 limit, and the interactive routine."""

import json
import unittest
import warnings

import helpers  # noqa: F401  (sets sys.path)
from helpers import BoardTestCase
from pingoblin_lm5176 import ConfigError, FAULT_CODES
from pingoblin_lm5176.board import voltage_for_code
from pingoblin_lm5176.calibration import (Calibration, CalibrationError, SEQUENCE, expected_range, leave_one_out,
                                         next_setting, run, screen)
from pingoblin_lm5176.mock import MockI2C


def yes(read):
    """A reader that confirms the J2 question, then answers as `read`."""
    def r(prompt):
        return "y" if prompt.startswith("Only the meter") else read(prompt)
    return r


def bowed(v):
    """A board 1.2 % high with 60 mV of bow: well inside the tolerance band."""
    return 1.012 * v - 0.15 + 0.06 * (1 - ((v - 18.0) / 12.0) ** 2)


class FitTests(unittest.TestCase):
    def test_line_through_two_points(self):
        cal = Calibration([(8.0, 7.9), (28.0, 28.3)])
        self.assertAlmostEqual(cal.measured(8.0), 7.9)
        self.assertAlmostEqual(cal.measured(18.0), 18.1)

    def test_quadratic_through_three_points(self):
        pts = [(x, bowed(x)) for x in SEQUENCE[:3]]
        cal = Calibration(pts)
        for x, y in pts:
            self.assertAlmostEqual(cal.measured(x), y, places=9)

    def test_least_squares_with_more_points(self):
        pts = [(x, bowed(x)) for x in SEQUENCE] + [(24.0, bowed(24.0))]
        cal = Calibration(pts)                                       # bowed is quadratic: exact
        for v in (6.0, 10.0, 18.0, 25.0, 30.0):
            self.assertAlmostEqual(cal.measured(v), bowed(v), places=6)
        noisy = [(x, y + (0.02 if i % 2 else -0.02)) for i, (x, y) in enumerate(pts)]
        cal = Calibration(noisy)                                     # averages the noise
        for v in (8.0, 20.0, 29.0):
            self.assertAlmostEqual(cal.measured(v), bowed(v), delta=0.02)

    def test_rejects(self):
        for pts in ([(8.0, 8.0)],                                  # one point
                    [(6, 6), (10, 10), (14, 14), (18, 18), (22, 22), (26, 26), (30, 30)],  # seven
                    [(8.0, 8.0), (28.0, 25.5)],                    # 2.5 V out
                    [(8.0, 8.0), (10.0, 10.0), (28.0, 28.0)],      # 2 V gap
                    [(8.0, 8.0), (16.0, 16.0)],                    # span under 10 V
                    [(6.0, 7.9), (9.0, 7.2), (20.0, 20.0)]):       # falls: not monotonic
            with self.subTest(pts=pts), self.assertRaises(ConfigError):
                Calibration(pts)

    def test_next_setting(self):
        self.assertEqual(next_setting([]), 8.0)
        self.assertEqual(next_setting([8.0]), 29.0)
        self.assertEqual(next_setting([8.0, 29.0]), 20.0)
        self.assertEqual(next_setting([8.0, 29.0, 20.0]), 13.0)
        self.assertEqual(next_setting([8.0, 29.0, 19.0]), 13.0)
        self.assertEqual(next_setting([8.0, 13.0, 20.0, 29.0]), 25.0)   # middle of the widest gap


class BoardCalibrationTests(BoardTestCase):
    def calibrated(self, routine=3, error=bowed, **kw):
        b, i2c, pin = self.make(MockI2C(error=error), **kw)
        b.clear_calibration()
        readings = []
        for v in SEQUENCE[:routine]:
            b.enable(v)
            readings.append((v, i2c.output_voltage(pin)))
        b.calibrate(readings)
        return b, i2c, pin

    def test_accuracy_after_calibration(self):
        for routine in (2, 3, 4):
            b, i2c, pin = self.calibrated(routine)
            worst = 0.0
            v = 6.0
            while v <= 30.0:
                b.set_voltage(v)
                worst = max(worst, abs(i2c.output_voltage(pin) - v))
                v += 0.5
            with self.subTest(routine=routine):
                self.assertLess(worst, 0.1 if routine == 2 else 0.01)

    def test_setpoint_is_calibrated(self):
        b, i2c, pin = self.calibrated()
        got = b.set_voltage(12.0)
        self.assertAlmostEqual(got, 12.0, delta=0.007)
        self.assertAlmostEqual(b.setpoint, i2c.output_voltage(pin), delta=0.003)

    def test_saved_and_restored(self):
        b, _, _ = self.calibrated()
        pts = b.calibration.points
        b.close()
        with open(self.state) as f:
            self.assertEqual(len(json.load(f)["calibration"]), 3)
        b2, _, _ = self.make()
        self.assertEqual(b2.calibration.points, pts)
        b3, _, _ = self.make(calibration=None)
        self.assertIsNone(b3.calibration)

    def test_on_state_kept_with_calibration(self):
        b, _, _ = self.calibrated()
        with open(self.state) as f:
            data = json.load(f)
        self.assertTrue(data["enabled"])
        b.disable()
        with open(self.state) as f:
            data = json.load(f)
        self.assertFalse(data["enabled"])
        self.assertIn("calibration", data)

    def test_clear(self):
        b, i2c, pin = self.calibrated()
        before = i2c.output_voltage(pin)
        b.clear_calibration()
        self.assertIsNone(b.calibration)
        self.assertAlmostEqual(i2c.output_voltage(pin), before)          # output unchanged
        with open(self.state) as f:
            self.assertNotIn("calibration", json.load(f))

    def test_rejected_readings_keep_old_calibration(self):
        b, _, _ = self.calibrated()
        old = b.calibration
        with self.assertRaises(ConfigError):
            b.calibrate([(8.0, 18.0), (28.0, 28.0)])
        self.assertIs(b.calibration, old)

    def test_damaged_file_is_ignored_with_warning(self):
        with open(self._state_path(), "w") as f:
            json.dump({"calibration": [[8, 30], [9, 1]]}, f)
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            b, _, _ = self.make()
        self.assertIsNone(b.calibration)
        self.assertTrue(any("damaged" in str(x.message) for x in w))

    def _state_path(self):
        import os
        os.makedirs(os.path.dirname(self.state), exist_ok=True)
        return self.state

    def test_low_board_limited_to_reach_a2(self):
        low = lambda v: 0.985 * v - 0.25                            # noqa: E731  tops out at 29.94 V
        b, i2c, pin = self.calibrated(error=low)
        self.assertLess(b.v_max, 30.0)
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            got = b.set_voltage(30.0)
            b.set_voltage(30.0)
        self.assertEqual(len(w), 1)                                  # warned once
        self.assertIn("A2", str(w[0].message))
        self.assertAlmostEqual(got, b.v_max, delta=0.01)
        self.assertEqual(b.fault, "SETPOINT_LIMITED")
        self.assertEqual(b.fault_code, FAULT_CODES["SETPOINT_LIMITED"])
        self.assertTrue(b.output_on)                                # still running
        b.set_voltage(29.0)
        self.assertIsNone(b.fault)

    def test_high_board_can_still_reach_6v(self):
        high = lambda v: 1.012 * v + 0.2                            # noqa: E731
        b, i2c, pin = self.calibrated(error=high)
        b.set_voltage(6.0)
        self.assertLess(voltage_for_code(b._code), 6.0)              # nominal below 6 V is allowed
        self.assertAlmostEqual(i2c.output_voltage(pin), 6.0, delta=0.01)
        b.disable()
        b.enable()                                                   # and switches on again
        self.assertTrue(b.output_on)

    def test_explicit_calibration_argument(self):
        pts = [(7.0, bowed(7.0)), (18.0, bowed(18.0)), (29.0, bowed(29.0))]
        b, i2c, pin = self.make(MockI2C(error=bowed), calibration=pts)
        b.enable(24.0)
        self.assertAlmostEqual(i2c.output_voltage(pin), 24.0, delta=0.01)


def bow_board(gain, offset, bow_lsb, vlogic=3.3):
    """A board with gain and offset errors plus a DAC bow of bow_lsb steps (positive in the
    middle of the range)."""
    from pingoblin_lm5176.board import code_for_voltage, R_UP, R_INJ
    step = vlogic / 4096.0 * R_UP / R_INJ

    def f(v):
        c = code_for_voltage(min(max(v, 6.0), 30.0), vlogic)
        x = c / 2047.5 - 1.0
        return v * (1 + gain) + offset - bow_lsb * step * (1 - x * x)
    return f


class ScreenTests(unittest.TestCase):
    def readings(self, f, n=3):
        return [(x, f(x)) for x in (SEQUENCE + (24.0, 17.0))[:n]]

    def test_expected_range_matches_accuracy_table(self):
        avg, lo, hi = expected_range(6.0)
        self.assertEqual(("%.2f" % avg, "%.2f" % lo, "%.2f" % hi), ("6.02", "5.25", "6.79"))

    def test_real_boards_pass(self):
        for vl in (3.3, 5.0):
            for gain in (-0.015, 0.0, 0.015):
                for offset in (-0.2, 0.2):
                    for bow in (-6.0, 6.0):                          # beyond 99.99 % of boards
                        f = bow_board(gain, offset, bow, vl)
                        for n in (2, 3, 4, 5, 6):
                            with self.subTest(vl=vl, gain=gain, offset=offset, bow=bow, n=n):
                                self.assertEqual(screen(self.readings(f, n), vl), [])

    def test_outside_expected_range(self):
        pts = self.readings(bowed, 2)
        avg, lo, hi = expected_range(29.0)
        just_in = avg + 1.19 * (hi - avg)
        self.assertEqual(screen([pts[0], (29.0, just_in)]), [])
        flags = screen([pts[0], (29.0, avg + 1.21 * (hi - avg))])
        self.assertEqual([(f.setting, f.check) for f in flags], [(29.0, "range")])
        self.assertIn("120 %", flags[0].reason)

    def test_leave_one_out_figures(self):
        pts = self.readings(bowed, 4)
        res = leave_one_out(pts)
        self.assertEqual([r.setting for r in res], [8.0, 13.0, 20.0, 29.0])
        for r in res:
            self.assertLess(abs(r.error_pct), r.limit_pct)
            self.assertGreater(r.r_squared, 0.9999)
            self.assertAlmostEqual(r.slope_error_pct, (r.slope - 1.0) * 100.0)
        with self.assertRaises(ConfigError):
            leave_one_out(pts[:2])

    def test_outlier_in_four_or_more_is_identified(self):
        for n in (4, 5):
            for i in range(n):
                pts = self.readings(bowed, n)
                pts[i] = (pts[i][0], pts[i][1] + 0.5)
                flags = screen(pts)
                with self.subTest(n=n, i=i):
                    self.assertEqual([(f.setting, f.check) for f in flags], [(pts[i][0], "outlier")])
                    self.assertIn("clear outlier", flags[0].reason)

    def test_outlier_in_three_flags_those_over_the_limit(self):
        pts = self.readings(bowed, 3)
        pts[2] = (20.0, pts[2][1] + 0.5)
        flags = screen(pts)
        self.assertIn(20.0, [f.setting for f in flags])
        self.assertTrue(all(f.check in ("inconsistent", "outlier") for f in flags))

    def test_small_difference_not_flagged(self):
        pts = self.readings(bowed, 4)
        pts[3] = (13.0, pts[3][1] + 0.05)                            # within real-board scatter
        self.assertEqual(screen(pts), [])

    def test_confirmed_never_flagged(self):
        pts = self.readings(bowed, 4)
        pts[3] = (13.0, pts[3][1] + 0.5)
        self.assertEqual(screen(pts, confirmed=[13.0]), [])
        pts = self.readings(bowed, 2)
        pts[1] = (29.0, 31.0)
        self.assertEqual(screen(pts, confirmed=[29.0]), [])


class ScreenedCalibrateTests(BoardTestCase):
    def test_outlier_left_out(self):
        b, i2c, pin = self.make(MockI2C(error=bowed))
        pts = [(x, bowed(x)) for x in SEQUENCE]
        pts[3] = (13.0, pts[3][1] + 0.5)
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            cal = b.calibrate(pts)
        self.assertEqual(len(cal.points), 3)
        self.assertNotIn(13.0, [round(x) for x, _ in cal.points])
        self.assertIn("not used", str(w[0].message))

    def test_out_of_range_left_out(self):
        b, _, _ = self.make(MockI2C(error=bowed))
        pts = [(x, bowed(x)) for x in SEQUENCE[:3]]
        pts[2] = (20.0, 21.5)
        with warnings.catch_warnings(record=True):
            warnings.simplefilter("always")
            cal = b.calibrate(pts)
        self.assertEqual(len(cal.points), 2)

    def test_unidentified_rejected(self):
        b, _, _ = self.make(MockI2C(error=bowed))
        pts = [(x, bowed(x)) for x in SEQUENCE[:2]]
        pts[1] = (29.0, 31.5)                                        # leaves one reading
        with self.assertRaises(CalibrationError) as cm:
            b.calibrate(pts)
        self.assertEqual(len(cm.exception.flags), 1)
        self.assertIsNone(b.calibration)


def meter(i2c, pin, adds=0, wrong=None):
    """A reader for run(): reads the simulated output; answers Enter to the first `adds`
    'add a reading' questions and D after. `wrong` maps a setting to a wrong reading given
    the first time only."""
    state = {"adds": adds, "given": set(), "prompts": []}

    def read(prompt):
        state["prompts"].append(prompt)
        if "Add a reading" in prompt:
            if state["adds"] > 0:
                state["adds"] -= 1
                return ""
            return "d"
        v = i2c.output_voltage(pin)
        for s, value in (wrong or {}).items():
            if "Set to %g V." % s in prompt and s not in state["given"]:
                state["given"].add(s)
                return "%.3f" % value
        return "%.3f" % v
    read.state = state
    return read


class InteractiveTests(BoardTestCase):
    def test_starts_with_two_then_adds(self):
        b, i2c, pin = self.make(MockI2C(error=bowed))
        b.set_voltage(12.0)
        out = []
        read = meter(i2c, pin, adds=2)
        cal = run(b, read=yes(read), write=out.append, settle_s=0)
        sets = [p for p in read.state["prompts"] if p.startswith("Set to")]
        self.assertEqual([p.split()[2] for p in sets], ["8", "29", "20", "13"])
        self.assertEqual(len(cal.points), 4)
        self.assertEqual(sum("Saved, " in line for line in out), 3)   # saved after 2, 3 and 4
        self.assertFalse(b.output_on)                               # was off: left off
        self.assertAlmostEqual(b.setpoint, 12.0, delta=0.01)
        b.enable()
        self.assertAlmostEqual(i2c.output_voltage(pin), 12.0, delta=0.01)

    def test_two_only(self):
        b, i2c, pin = self.make(MockI2C(error=bowed))
        cal = run(b, read=yes(meter(i2c, pin)), write=lambda s: None, settle_s=0)
        self.assertEqual(len(cal.points), 2)

    def test_fixed_count_does_not_ask(self):
        b, i2c, pin = self.make(MockI2C(error=bowed))
        read = meter(i2c, pin)
        cal = run(b, 3, read=yes(read), write=lambda s: None, settle_s=0)
        self.assertEqual(len(cal.points), 3)
        self.assertFalse(any("Add a reading" in p for p in read.state["prompts"]))

    def test_own_voltage(self):
        b, i2c, pin = self.make(MockI2C(error=bowed))
        answers = iter(["24", "d"])
        v = {}

        def read(prompt):
            if "Add a reading" in prompt:
                return next(answers)
            return "%.3f" % i2c.output_voltage(pin)
        cal = run(b, read=yes(read), write=lambda s: None, settle_s=0)
        self.assertEqual([round(x) for x, _ in cal.points], [8, 24, 29])

    def test_add_to_saved_calibration(self):
        b, i2c, pin = self.make(MockI2C(error=bowed))
        run(b, read=yes(meter(i2c, pin)), write=lambda s: None, settle_s=0)
        read = meter(i2c, pin, adds=1)
        cal = run(b, add=True, read=yes(read), write=lambda s: None, settle_s=0)
        sets = [p for p in read.state["prompts"] if p.startswith("Set to")]
        self.assertEqual(len(sets), 1)                              # only the new reading
        self.assertEqual(len(cal.points), 3)

    def test_only_flagged_readings_repeated(self):
        b, i2c, pin = self.make(MockI2C(error=bowed))
        out = []
        read = meter(i2c, pin, adds=2, wrong={13: bowed(13.0) + 0.6})   # a typo at 13 V
        run(b, read=yes(read), write=out.append, settle_s=0)
        again = [p for p in read.state["prompts"] if "again" in p]
        self.assertEqual(len(again), 1)
        self.assertIn("13 V", again[0])
        self.assertTrue(any("clear outlier" in line for line in out))
        b.enable(13.0)
        self.assertAlmostEqual(i2c.output_voltage(pin), 13.0, delta=0.01)

    def test_good_readings_not_repeated(self):
        b, i2c, pin = self.make(MockI2C(error=bow_board(0.012, 0.15, 5.0)))
        read = meter(i2c, pin, adds=3)
        run(b, read=yes(read), write=lambda s: None, settle_s=0)
        self.assertFalse(any("again" in p for p in read.state["prompts"]))

    def test_confirmed_reading_used(self):
        f = bow_board(0.0, 0.0, 0.0)
        b, i2c, pin = self.make(MockI2C(error=lambda v: f(v) + (0.8 if abs(v - 29.0) < 0.1 else 0.0)))
        out = []
        cal = run(b, read=yes(meter(i2c, pin)), write=out.append, settle_s=0)  # 29.8 V at 29 V, twice
        self.assertTrue(any("Check" in line for line in out))
        self.assertEqual(len(cal.points), 2)

    def test_retries_bad_text_and_keeps_old_on_rejection(self):
        b, i2c, pin = self.make(MockI2C(error=bowed))
        b.enable(12.0)
        answers = iter(["abc", "8", "35", "31", "33", "32", "34"])    # 29 V keeps changing
        out = []
        with self.assertRaises(CalibrationError):
            run(b, 2, read=yes(lambda p: next(answers)), write=out.append, settle_s=0)
        self.assertTrue(any("number" in line for line in out))
        self.assertIsNone(b.calibration)
        self.assertTrue(b.output_on)

    def test_not_confirmed_changes_nothing(self):
        b, i2c, pin = self.make(MockI2C(error=bowed))
        b.set_voltage(12.0)
        asked = []
        with self.assertRaises(CalibrationError):
            run(b, read=lambda p: asked.append(p) or "n", write=lambda s: None, settle_s=0)
        self.assertEqual(len(asked), 1)
        self.assertIn("29 V", asked[0])
        self.assertFalse(b.output_on)                               # never switched on
        self.assertIsNone(b.calibration)

    def test_points_checked(self):
        b, _, _ = self.make()
        with self.assertRaises(ConfigError):
            run(b, 7, read=yes(lambda p: "0"), write=lambda s: None, settle_s=0)


if __name__ == "__main__":
    unittest.main()
