"""Command-line entry points and the less common paths of the calibration and diagnostic tools."""

import io
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest import mock

import helpers  # noqa: F401  (sets sys.path)
from helpers import BoardTestCase
from pingoblin_lm5176 import calibration, diagnose
from pingoblin_lm5176.calibration import (Calibration, CalibrationError, Flag, leave_one_out, run, SEQUENCE)
from pingoblin_lm5176.mock import MockI2C, MockMCP4725


def yes(read):
    """A reader that confirms the J2 question, then answers as `read`."""
    def r(prompt):
        return "y" if prompt.startswith("Only the meter") else read(prompt)
    return r


def bowed(v):
    return 1.012 * v - 0.15 + 0.06 * (1 - ((v - 18.0) / 12.0) ** 2)


class ReprTests(unittest.TestCase):
    def test_reprs(self):
        self.assertIn("8.00 V", repr(Flag(8.0, 8.1, "why", "range")))
        self.assertIn("error", repr(leave_one_out([(x, bowed(x)) for x in SEQUENCE[:3]])[0]))
        self.assertIn("Calibration([(8.0", repr(Calibration([(8.0, 8.0), (29.0, 29.0)])))


class CalibrationRunPaths(BoardTestCase):
    def reader(self, i2c, pin, answers):
        answers = iter(answers)

        def read(prompt):
            if "Add a reading" in prompt:
                return next(answers)
            return "%.3f" % i2c.output_voltage(pin)
        return read

    def test_add_prompt_rejects_bad_answers(self):
        b, i2c, pin = self.make(MockI2C(error=bowed))
        out = []
        cal = run(b, read=yes(self.reader(i2c, pin, ["abc", "40", "9", "d"])), write=out.append, settle_s=0)
        self.assertEqual(len(cal.points), 2)
        self.assertTrue(any("Type Enter" in line for line in out))
        self.assertEqual(sum("Choose a voltage" in line for line in out), 2)      # 40 V; 9 V too close to 8 V

    def test_six_readings_then_stops(self):
        b, i2c, pin = self.make(MockI2C(error=bowed))
        cal = run(b, read=yes(self.reader(i2c, pin, [""] * 10)), write=lambda s: None, settle_s=0)
        self.assertEqual(len(cal.points), calibration.MAX_POINTS)

    def test_old_calibration_restored_when_interrupted(self):
        b, i2c, pin = self.make(MockI2C(error=bowed))
        old = run(b, read=yes(self.reader(i2c, pin, ["d"])), write=lambda s: None, settle_s=0)

        def read(prompt):
            raise KeyboardInterrupt
        with self.assertRaises(KeyboardInterrupt):
            run(b, read=yes(read), write=lambda s: None, settle_s=0)
        self.assertEqual(b.calibration.points, old.points)

    def test_no_state_file_message(self):
        b, i2c, pin = self.make(MockI2C(error=bowed), state_file=None)
        out = []
        run(b, read=yes(self.reader(i2c, pin, ["d"])), write=out.append, settle_s=0)
        self.assertTrue(any("calibration=" in line for line in out))

    def test_readings_that_never_settle(self):
        b, i2c, pin = self.make(MockI2C(error=bowed))
        n = [0]

        def read(prompt):
            n[0] += 1
            return "%.3f" % (31.5 + n[0] * 0.1 if "29 V" in prompt else i2c.output_voltage(pin))
        with self.assertRaises(CalibrationError):
            run(b, read=yes(read), write=lambda s: None, settle_s=0)
        self.assertIsNone(b.calibration)


class CalibrationMain(unittest.TestCase):
    def test_main(self):
        board = mock.MagicMock()
        board.__enter__.return_value = board
        with mock.patch("pingoblin_lm5176.board.PowerBoard", return_value=board) as pb, \
                mock.patch.object(calibration, "run") as r:
            with mock.patch.object(sys, "argv", ["x", "--points", "3", "--address", "0x61"]):
                calibration._main()
            r.assert_called_once_with(board, 3, add=False)
            self.assertEqual(pb.call_args.kwargs["address"], 0x61)
            with mock.patch.object(sys, "argv", ["x", "--clear"]), redirect_stdout(io.StringIO()) as o:
                calibration._main()
            board.clear_calibration.assert_called_once()
            self.assertIn("removed", o.getvalue())


class Foreign:
    present = True

    def write(self, buf):
        pass

    def read(self, n):
        return bytes([0x11] * n)


def quick(i2c, **kw):
    lines = []
    kw.setdefault("unplug", False)
    kw.setdefault("host_checks", False)
    rep = diagnose.run(i2c, write=lines.append, duration_s=0.05, sleep=lambda s: None, **kw)
    return rep, "\n".join(lines)


class DiagnosePaths(unittest.TestCase):
    def test_host_checks(self):
        answers = {"vcgencmd": "throttled=0x50005", "systemctl": "active"}
        with mock.patch.object(diagnose, "_command", side_effect=lambda a: answers[a[0]]):
            rep, text = quick(MockI2C(), host_checks=True)
        causes = " ".join(c for c, _ in rep.findings)
        self.assertIn("under-voltage", causes)
        self.assertIn("service is running", causes)
        with mock.patch.object(diagnose, "_command", return_value=None):
            rep, text = quick(MockI2C(), host_checks=True)
        self.assertTrue(rep.ok)
        self.assertIn("not a Raspberry Pi", text)

    def test_command_helper(self):
        self.assertIsNone(diagnose._command(["/nonexistent/tool"]))
        self.assertEqual(diagnose._command([sys.executable, "-c", "print('hi')"]), "hi")

    def test_scan_fails(self):
        i2c = MockI2C()
        i2c.scan = mock.Mock(side_effect=OSError(5, "EIO"))
        rep, text = quick(i2c)
        self.assertIn("cannot be scanned", text)
        self.assertIn("I2C bus does not work", rep.findings[0][0])

    def test_opens_own_bus(self):
        i2c = MockI2C()
        i2c.close = mock.Mock()
        with mock.patch("pingoblin_lm5176.bus.open_bus", return_value=i2c):
            rep, _ = quick(None)
        self.assertTrue(rep.ok)
        i2c.close.assert_called_once()

    def test_other_address_in_use_note(self):
        i2c = MockI2C()
        board = i2c.dac

        def read(prompt):
            i2c.devices[0x61] = Foreign()
            if prompt.startswith("Unplug"):
                del i2c.devices[0x60]
            else:
                i2c.devices[0x60] = board
            return ""
        rep, text = quick(i2c, unplug=True, read=read)
        self.assertIn("do not bridge ADDR", text)

    def test_powered_down_and_unreadable(self):
        i2c = MockI2C()
        i2c.dac.pd = 1
        rep, text = quick(i2c)
        self.assertIn("power-down mode", text)
        i2c = MockI2C()
        real = i2c.readfrom
        calls = [0]

        def readfrom(addr, n):
            calls[0] += 1
            if n == 5 and calls[0] == 1:
                raise OSError(121, "remote I/O")
            return real(addr, n)
        i2c.readfrom = readfrom
        rep, text = quick(i2c)
        self.assertIn("No answer", text)

    def test_dac_not_holding_writes(self):
        i2c = MockI2C()
        real = i2c.readfrom
        n = [0]

        def readfrom(addr, k):
            n[0] += 1
            data = bytearray(real(addr, k))
            if n[0] > 1:
                data[1] = 0x12                                       # always the same wrong code
            return bytes(data)
        i2c.readfrom = readfrom
        rep, _ = quick(i2c)
        self.assertIn("same wrong value", rep.findings[0][0])

    def test_read_only_transfer_errors(self):
        i2c = MockI2C()
        real = i2c.readfrom
        n = [0]

        def readfrom(addr, k):
            n[0] += 1
            if n[0] > 1 and n[0] % 5 == 0:
                raise OSError(5, "EIO")
            return real(addr, k)
        i2c.readfrom = readfrom
        rep, _ = quick(i2c, read_only=True)
        self.assertFalse(rep.ok)

    def test_main(self):
        rep = diagnose.Report()
        rep.lines = ["line"]
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "r.txt")
            with mock.patch.object(diagnose, "run", return_value=rep) as r, \
                    mock.patch.object(sys, "argv", ["x", "--read-only", "--save", path]), \
                    redirect_stdout(io.StringIO()), self.assertRaises(SystemExit) as e:
                diagnose._main()
            self.assertEqual(e.exception.code, 0)
            self.assertFalse(r.call_args.kwargs["unplug"])
            with open(path) as f:
                self.assertEqual(f.read(), "line\n")
        with mock.patch.object(diagnose, "run", side_effect=OSError(2, "no bus")), \
                mock.patch.object(sys, "argv", ["x"]), redirect_stdout(io.StringIO()) as o, \
                self.assertRaises(SystemExit) as e:
            diagnose._main()
        self.assertEqual(e.exception.code, 2)
        self.assertIn("raspi-config", o.getvalue())


if __name__ == "__main__":
    unittest.main()
