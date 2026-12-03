"""pingoblin_lm5176._compat: the CPython/MicroPython portability layer."""

import importlib
import time
import unittest
from unittest import mock

import helpers  # noqa: F401
from pingoblin_lm5176 import _compat


class CompatTests(unittest.TestCase):
    def test_clamp(self):
        self.assertEqual(_compat.clamp(5, 0, 10), 5)
        self.assertEqual(_compat.clamp(-1, 0, 10), 0)
        self.assertEqual(_compat.clamp(11, 0, 10), 10)

    def test_cpython_clock(self):
        self.assertFalse(_compat.MICROPYTHON)
        with mock.patch.object(time, "monotonic", return_value=12.3456):
            self.assertEqual(_compat.ticks_ms(), 12345)
            self.assertAlmostEqual(_compat.now_s(), 12.345)
        self.assertEqual(_compat.ticks_diff(1500, 1000), 500)
        with mock.patch.object(time, "sleep") as sleep:
            _compat.sleep_ms(250)
        sleep.assert_called_once_with(0.25)

    def test_micropython_clock_functions(self):
        fake = mock.Mock()
        fake.ticks_ms.return_value = 5000
        fake.ticks_diff.return_value = 7
        with mock.patch.dict("sys.modules", {"time": fake}):
            mp = importlib.reload(_compat)
            try:
                self.assertEqual(mp.ticks_ms(), 5000)
                self.assertEqual(mp.ticks_diff(9, 2), 7)
                mp.sleep_ms(3)
                fake.sleep_ms.assert_called_once_with(3)
            finally:
                pass
        importlib.reload(_compat)


if __name__ == "__main__":
    unittest.main()
