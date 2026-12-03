"""Shared fixtures for the unittest suite (CPython only).

`BoardTestCase` swaps the board module's clock for a simulated one, so the 10-minute
EEPROM interval can be tested quickly, and gives each test a temporary state file.
"""

import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for p in (ROOT, HERE):
    if p not in sys.path:
        sys.path.insert(0, p)

from pingoblin_lm5176 import board as board_mod  # noqa: E402
from pingoblin_lm5176 import PowerBoard  # noqa: E402
from pingoblin_lm5176.mock import MockI2C, MockPin  # noqa: E402


class FakeClock:
    """Monotonic clock under test control."""

    def __init__(self, t=1000.0):
        self.t = float(t)

    def __call__(self):
        return self.t

    def advance(self, seconds):
        self.t += seconds


class BoardTestCase(unittest.TestCase):
    """Base class: simulated clock, simulated DAC and pin, temporary state file."""

    def setUp(self):
        self.clock = FakeClock()
        self._real_now = board_mod.now_s
        board_mod.now_s = self.clock
        self.tmp = tempfile.mkdtemp(prefix="lm5176_test_")
        self.state = os.path.join(self.tmp, "state", "state.json")
        self.boards = []

    def tearDown(self):
        for b in self.boards:
            try:
                b.close()
            except Exception:
                pass
        board_mod.now_s = self._real_now
        shutil.rmtree(self.tmp, ignore_errors=True)

    def make(self, i2c=None, en=True, **kw):
        """Build a PowerBoard on a simulated bus. Returns (board, i2c, pin)."""
        i2c = i2c if i2c is not None else MockI2C()
        pin = MockPin() if en is True else en
        kw.setdefault("state_file", self.state)
        b = PowerBoard(i2c, en_pin=pin, **kw)
        self.boards.append(b)
        return b, i2c, pin
