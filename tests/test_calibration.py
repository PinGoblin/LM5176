"""Channel B calibration: the fit, input checks, the board using it, saving and restoring it,
the A2 limit, and the interactive routine."""

import json
import unittest
import warnings

import helpers  # noqa: F401  (sets sys.path)
from helpers import BoardTestCase
from pingoblin_lm5176 import ConfigError, FAULT_CODES
from pingoblin_lm5176.board import voltage_for_code
from pingoblin_lm5176.calibration import Calibration, ROUTINES, run
from pingoblin_lm5176.mock import MockI2C


def bowed(v):
    """A board 1.2 % high with 60 mV of bow: well inside the tolerance band."""
    return 1.012 * v - 0.15 + 0.06 * (1 - ((v - 18.0) / 12.0) ** 2)


class FitTests(unittest.TestCase):
    def test_line_through_two_points(self):
        cal = Calibration([(8.0, 7.9), (28.0, 28.3)])
        self.assertAlmostEqual(cal.measured(8.0), 7.9)
        self.assertAlmostEqual(cal.measured(18.0), 18.1)

    def test_curves_pass_through_every_point(self):
        for n, settings in ROUTINES.items():
            pts = [(x, bowed(x)) for x in settings]
            cal = Calibration(pts)
            for x, y in pts:
                self.assertAlmostEqual(cal.measured(x), y, places=9)

    def test_cubic_follows_bow(self):
        cal = Calibration([(x, bowed(x)) for x in ROUTINES[4]])
        for v in (6.0, 10.0, 18.0, 25.0, 30.0):
            self.assertAlmostEqual(cal.measured(v), bowed(v), delta=0.002)

    def test_rejects(self):
        for pts in ([(8.0, 8.0)],                                  # one point
                    [(6, 6), (12, 12), (18, 18), (24, 24), (30, 30)],  # five
                    [(8.0, 8.0), (28.0, 25.5)],                    # 2.5 V out
                    [(8.0, 8.0), (10.0, 10.0), (28.0, 28.0)],      # 2 V gap
                    [(8.0, 8.0), (16.0, 16.0)],                    # span under 10 V
                    [(6.0, 7.9), (9.0, 7.2), (20.0, 20.0), (30.0, 30.0)]):  # falls: not monotonic
            with self.subTest(pts=pts), self.assertRaises(ConfigError):
                Calibration(pts)


class BoardCalibrationTests(BoardTestCase):
    def calibrated(self, routine=3, error=bowed, **kw):
        b, i2c, pin = self.make(MockI2C(error=error), **kw)
        b.clear_calibration()
        readings = []
        for v in ROUTINES[routine]:
            b.enable(v)
            readings.append((v, i2c.channel_b(pin)))
        b.calibrate(readings)
        return b, i2c, pin

    def test_accuracy_after_calibration(self):
        for routine in (2, 3, 4):
            b, i2c, pin = self.calibrated(routine)
            worst = 0.0
            v = 6.0
            while v <= 30.0:
                b.set_voltage(v)
                worst = max(worst, abs(i2c.channel_b(pin) - v))
                v += 0.5
            with self.subTest(routine=routine):
                self.assertLess(worst, 0.1 if routine == 2 else 0.01)

    def test_setpoint_is_calibrated(self):
        b, i2c, pin = self.calibrated()
        got = b.set_voltage(12.0)
        self.assertAlmostEqual(got, 12.0, delta=0.007)
        self.assertAlmostEqual(b.setpoint, i2c.channel_b(pin), delta=0.003)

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
        before = i2c.channel_b(pin)
        b.clear_calibration()
        self.assertIsNone(b.calibration)
        self.assertAlmostEqual(i2c.channel_b(pin), before)          # output unchanged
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
        low = lambda v: 0.985 * v                                   # noqa: E731  tops out at 29.87 V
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
        high = lambda v: 1.02 * v + 0.3                             # noqa: E731
        b, i2c, pin = self.calibrated(error=high)
        b.set_voltage(6.0)
        self.assertLess(voltage_for_code(b._code), 6.0)              # nominal below 6 V is allowed
        self.assertAlmostEqual(i2c.channel_b(pin), 6.0, delta=0.01)
        b.disable()
        b.enable()                                                   # and switches on again
        self.assertTrue(b.output_on)

    def test_explicit_calibration_argument(self):
        pts = [(7.0, bowed(7.0)), (18.0, bowed(18.0)), (29.0, bowed(29.0))]
        b, i2c, pin = self.make(MockI2C(error=bowed), calibration=pts)
        b.enable(24.0)
        self.assertAlmostEqual(i2c.channel_b(pin), 24.0, delta=0.01)


class InteractiveTests(BoardTestCase):
    def test_run_three_points(self):
        b, i2c, pin = self.make(MockI2C(error=bowed))
        b.set_voltage(12.0)
        asked, out = [], []

        def read(prompt):
            asked.append(prompt)
            return "%.3f" % i2c.channel_b(pin)

        cal = run(b, 3, read=read, write=out.append, settle_s=0)
        self.assertEqual(len(asked), 3)
        self.assertIn("7 V", asked[0])
        self.assertIs(b.calibration, cal)
        self.assertFalse(b.output_on)                               # was off: left off
        self.assertAlmostEqual(b.setpoint, 12.0, delta=0.01)
        b.enable()
        self.assertAlmostEqual(i2c.channel_b(pin), 12.0, delta=0.01)

    def test_run_retries_bad_text_and_keeps_old_on_rejection(self):
        b, i2c, pin = self.make(MockI2C(error=bowed))
        b.enable(12.0)
        answers = iter(["abc", "7,0", "18", "35"])                   # last one is 6 V out
        out = []
        with self.assertRaises(ConfigError):
            run(b, 3, read=lambda p: next(answers), write=out.append, settle_s=0)
        self.assertTrue(any("number" in line for line in out))
        self.assertIsNone(b.calibration)
        self.assertTrue(b.output_on)

    def test_points_checked(self):
        b, _, _ = self.make()
        with self.assertRaises(ConfigError):
            run(b, 5, read=lambda p: "0", write=lambda s: None, settle_s=0)


if __name__ == "__main__":
    unittest.main()
