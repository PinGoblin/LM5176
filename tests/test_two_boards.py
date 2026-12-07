"""Two boards on one bus: the ADDR jumper (0x60 / 0x61), separate state files, and the
message when the jumper does not match the address in the program."""

import os
import unittest
from unittest import mock

import helpers  # noqa: F401  (sets sys.path)
from helpers import BoardTestCase
from pingoblin_lm5176 import DACNotFoundError, default_state_file
from pingoblin_lm5176 import board as board_mod
from pingoblin_lm5176.mcp4725 import MCP4725, ADDRESS, ADDRESS_ALT
from pingoblin_lm5176.mock import MockI2C, MockMCP4725


def two_dac_bus():
    i2c = MockI2C()
    i2c.devices[ADDRESS_ALT] = MockMCP4725()
    return i2c


class StateFileTests(unittest.TestCase):
    def test_one_file_per_address(self):
        with mock.patch.dict(os.environ, {"XDG_STATE_HOME": "/x"}):
            self.assertEqual(default_state_file(0x60), os.path.join("/x", "pingoblin-lm5176", "state.json"))
            self.assertEqual(default_state_file(0x61), os.path.join("/x", "pingoblin-lm5176", "state-0x61.json"))
            self.assertEqual(default_state_file(), default_state_file(0x60))

    def test_micropython_names(self):
        with mock.patch.object(board_mod, "MICROPYTHON", True):
            self.assertEqual(default_state_file(0x60), "/pingoblin_lm5176.json")
            self.assertEqual(default_state_file(0x61), "/pingoblin_lm5176-0x61.json")


class TwoBoardTests(BoardTestCase):
    def test_boards_are_independent(self):
        i2c = two_dac_bus()
        s1 = os.path.join(self.tmp, "a", "state.json")
        s2 = os.path.join(self.tmp, "a", "state-0x61.json")
        b1, _, p1 = self.make(i2c=i2c, state_file=s1)
        b2, _, p2 = self.make(i2c=i2c, address=ADDRESS_ALT, state_file=s2)
        b1.enable(24.0)
        b2.enable(12.0)
        self.assertEqual(i2c.devices[ADDRESS].code, b1.dac.read().code)
        self.assertNotEqual(i2c.devices[ADDRESS].code, i2c.devices[ADDRESS_ALT].code)
        self.assertAlmostEqual(b2.setpoint, 12.0, delta=0.01)
        b2.disable()
        self.assertTrue(p1.value() and not p2.value())
        # Each board restores its own state
        b1.close()
        b2.close()
        _, _, q1 = self.make(i2c=i2c, state_file=s1)
        _, _, q2 = self.make(i2c=i2c, address=ADDRESS_ALT, state_file=s2)
        self.assertTrue(q1.value())
        self.assertFalse(q2.value())

    def test_auto_state_files_differ(self):
        with mock.patch.dict(os.environ, {"XDG_STATE_HOME": self.tmp}):
            b1, _, _ = self.make(i2c=two_dac_bus(), state_file="auto")
            b2, _, _ = self.make(i2c=two_dac_bus(), address=ADDRESS_ALT, state_file="auto")
        self.assertNotEqual(b1.state_file, b2.state_file)


class JumperMismatchTests(BoardTestCase):
    def test_jumper_open_but_program_uses_0x61(self):
        with self.assertRaises(DACNotFoundError) as cm:
            self.make(address=ADDRESS_ALT)
        msg = str(cm.exception)
        self.assertIn("answers at 0x60", msg)
        self.assertIn("ADDR jumper", msg)
        self.assertIn("address=0x60", msg)

    def test_jumper_bridged_but_program_uses_0x60(self):
        i2c = MockI2C(dac=False)
        i2c.devices[ADDRESS_ALT] = MockMCP4725()
        with self.assertRaises(DACNotFoundError) as cm:
            self.make(i2c=i2c)
        self.assertIn("answers at 0x61", str(cm.exception))

    def test_no_dac_anywhere_gives_wiring_message(self):
        with self.assertRaises(DACNotFoundError) as cm:
            self.make(i2c=MockI2C(dac=False))
        msg = str(cm.exception)
        self.assertNotIn("ADDR", msg)
        self.assertIn("VLOGIC", msg)

    def test_other_addresses_are_not_probed(self):
        i2c = MockI2C()
        dac = MCP4725(i2c, 0x62)
        self.assertFalse(dac._other_answers())


if __name__ == "__main__":
    unittest.main()
