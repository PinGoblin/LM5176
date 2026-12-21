"""PowerBoard: setpoint conversion, enable / disable, EEPROM rate limit, restore and faults."""

import json
import os
import unittest
from unittest import mock

import helpers
from helpers import BoardTestCase
from pingoblin_lm5176 import (PowerBoard, ConfigError, DACNotFoundError, DACStateError, code_for_voltage,
                              voltage_for_code, default_state_file, V_MIN, V_MAX)
from pingoblin_lm5176 import board as board_mod
from pingoblin_lm5176.mock import MockI2C, MockMCP4725, MockPin


class ConversionTests(unittest.TestCase):
    def test_endpoints_match_the_design_calculation(self):
        # Hand calculation (H48, R14 150 ohm): 30.66 V at DAC 0 V, 3.16 V at 3.3 V.
        self.assertAlmostEqual(voltage_for_code(0), 0.8 + 100e3 * (0.8 / 3.45e3 + 0.8 / 12e3), places=6)
        self.assertAlmostEqual(voltage_for_code(0), 30.6551, places=3)
        self.assertAlmostEqual(voltage_for_code(4096), 3.1551, places=3)

    def test_round_trip_within_one_step(self):
        step = 100e3 / 12e3 * 3.3 / 4096
        v = V_MIN
        while v <= V_MAX:
            got = voltage_for_code(code_for_voltage(v))
            self.assertLessEqual(abs(got - v), step + 1e-9, v)
            self.assertGreaterEqual(got, V_MIN - 1e-6)
            self.assertLessEqual(got, V_MAX + 1e-6)
            v += 0.137

    def test_limits_never_exceeded(self):
        for vl in (3.0, 3.3, 3.6):
            self.assertLessEqual(voltage_for_code(code_for_voltage(V_MAX, vl), vl), V_MAX + 1e-6)
            self.assertGreaterEqual(voltage_for_code(code_for_voltage(V_MIN, vl), vl), V_MIN - 1e-6)

    def test_out_of_range_raises(self):
        for v in (5.99, 30.01, -1, 100):
            with self.subTest(v=v), self.assertRaises(ConfigError):
                code_for_voltage(v)

    def test_higher_code_gives_lower_voltage(self):
        self.assertGreater(code_for_voltage(6.0), code_for_voltage(30.0))

    def test_vlogic_scales_code(self):
        self.assertGreater(code_for_voltage(12.0, 3.0), code_for_voltage(12.0, 3.6))


class ConstructionTests(BoardTestCase):
    def test_new_board_starts_off_at_lowest_output(self):
        b, i2c, en = self.make()
        self.assertFalse(b.output_on)
        self.assertFalse(b.enabled)
        self.assertFalse(b.restored)
        self.assertLess(b.setpoint, V_MIN)
        self.assertEqual(en.history, [False])
        self.assertEqual(i2c.output_voltage(en), 0.0)

    def test_vlogic_guard(self):
        for v in (2.9, 5.0):
            with self.subTest(v=v), self.assertRaises(ConfigError) as cm:
                PowerBoard(MockI2C(), en_pin=MockPin(), vlogic=v, state_file=None)
            self.assertIn("3.3", str(cm.exception))

    def test_missing_dac_raises_and_leaves_pin_low(self):
        en = MockPin()
        with self.assertRaises(DACNotFoundError) as cm:
            PowerBoard(MockI2C(dac=False), en_pin=en, state_file=None)
        self.assertIn("VLOGIC", str(cm.exception))
        self.assertFalse(en.level)

    def test_bad_pin_type(self):
        with self.assertRaises(ConfigError):
            PowerBoard(MockI2C(), en_pin="GPIO17", state_file=None)

    def test_power_down_found_at_start_is_repaired(self):
        chip = MockMCP4725(eeprom_code=code_for_voltage(12.0), eeprom_pd=1)
        b, i2c, en = self.make(MockI2C(chip))
        self.assertTrue(b.repaired)
        self.assertEqual((chip.pd, chip.eeprom_pd), (0, 0))
        self.assertEqual(chip.code, code_for_voltage(12.0))

    def test_power_down_with_invalid_code_repairs_to_lowest_output(self):
        chip = MockMCP4725(eeprom_code=0, eeprom_pd=2)
        b, i2c, en = self.make(MockI2C(chip))
        self.assertEqual(chip.eeprom_code, 4095)
        self.assertFalse(b.output_on)

    def test_power_down_that_will_not_clear(self):
        chip = MockMCP4725(eeprom_pd=3)
        chip.write = lambda buf: None          # ignores every write
        with self.assertRaises(DACStateError):
            PowerBoard(MockI2C(chip), en_pin=MockPin(), state_file=None)

    def test_opens_linux_bus_when_no_i2c_given(self):
        fake = MockI2C()
        with mock.patch.object(board_mod, "open_bus", return_value=fake) as ob:
            b = PowerBoard(en_pin=MockPin(), state_file=None, bus=3)
            self.boards.append(b)
        ob.assert_called_once_with(3)

    def test_default_state_file(self):
        with mock.patch.dict(os.environ, {"XDG_STATE_HOME": "/x"}):
            self.assertEqual(default_state_file(), os.path.join("/x", "pingoblin-lm5176", "state.json"))
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertTrue(default_state_file().endswith(os.path.join(".local", "state", "pingoblin-lm5176",
                                                                        "state.json")))

    def test_auto_state_file(self):
        with mock.patch.object(board_mod, "default_state_file", return_value=self.state):
            b, _, _ = self.make(state_file="auto")
        self.assertEqual(b.state_file, self.state)


class EnableTests(BoardTestCase):
    def test_enable_with_voltage(self):
        b, i2c, en = self.make()
        b.enable(12.0)
        self.assertTrue(b.output_on and b.enabled)
        self.assertAlmostEqual(i2c.output_voltage(en), 12.0, delta=0.004)
        with open(self.state) as f:
            self.assertEqual(json.load(f), {"enabled": True})

    def test_enable_without_setpoint_on_new_board(self):
        b, i2c, en = self.make()
        with self.assertRaises(ConfigError):
            b.enable()
        self.assertFalse(en.level)

    def test_enable_without_pin(self):
        b, i2c, en = self.make(en=None)
        b.set_voltage(12.0)
        with self.assertRaises(ConfigError):
            b.enable()
        self.assertFalse(b.output_on)
        b.disable()                              # no pin: nothing to do, no error

    def test_disable_records_off(self):
        b, i2c, en = self.make()
        b.enable(24.0)
        b.disable()
        self.assertFalse(en.level)
        self.assertEqual(i2c.output_voltage(en), 0.0)
        with open(self.state) as f:
            self.assertEqual(json.load(f), {"enabled": False})

    def test_enable_refuses_when_dac_missing(self):
        b, i2c, en = self.make()
        b.set_voltage(12.0)
        i2c.dac.disconnect()
        with self.assertRaises(DACNotFoundError):
            b.enable()
        self.assertFalse(en.level)

    def test_enable_refuses_when_dac_lost_setpoint(self):
        b, i2c, en = self.make()
        b.set_voltage(12.0)
        i2c.dac.code = 0                         # something else changed it
        with self.assertRaises(DACStateError):
            b.enable()
        self.assertFalse(en.level)
        self.assertEqual(b.fault, "DAC_STATE")

    def test_enable_refuses_in_power_down(self):
        b, i2c, en = self.make()
        b.set_voltage(12.0)
        i2c.dac.pd = 1
        with self.assertRaises(DACStateError):
            b.enable()
        self.assertFalse(en.level)

    def test_single_read_glitch_is_retried(self):
        b, i2c, en = self.make()
        b.set_voltage(12.0)
        i2c.dac.fail_reads = 1
        b.enable()
        self.assertTrue(en.level)

    def test_set_voltage_while_on(self):
        b, i2c, en = self.make()
        b.enable(12.0)
        got = b.set_voltage(29.0)
        self.assertAlmostEqual(got, 29.0, delta=0.004)
        self.assertAlmostEqual(i2c.output_voltage(en), got, places=6)
        self.assertTrue(en.level)

    def test_set_voltage_out_of_range_changes_nothing(self):
        b, i2c, en = self.make()
        b.enable(12.0)
        code = i2c.dac.code
        with self.assertRaises(ConfigError):
            b.set_voltage(31.0)
        self.assertEqual(i2c.dac.code, code)
        self.assertTrue(en.level)

    def test_set_voltage_with_dac_missing_switches_off(self):
        b, i2c, en = self.make()
        b.enable(12.0)
        i2c.dac.disconnect()
        with self.assertRaises(DACNotFoundError):
            b.set_voltage(20.0)
        self.assertFalse(en.level)
        self.assertEqual(b.fault, "DAC_NOT_FOUND")

    def test_set_voltage_readback_mismatch_switches_off(self):
        b, i2c, en = self.make()
        b.enable(12.0)
        i2c.dac.busy_reads = 5                   # chip busy: write ignored, read-back differs
        with self.assertRaises(DACStateError):
            b.set_voltage(20.0)
        self.assertFalse(en.level)


class EepromTests(BoardTestCase):
    def test_first_change_saved_at_once_then_rate_limited(self):
        b, i2c, en = self.make()
        b.set_voltage(12.0)
        self.assertEqual(i2c.dac.eeprom_writes, 1)
        for v in (13, 14, 15, 16):
            self.clock.advance(60)
            b.set_voltage(v)
        self.assertEqual(i2c.dac.eeprom_writes, 1)
        self.assertTrue(b.status().eeprom_pending)
        self.clock.advance(600)
        b.poll()
        self.assertEqual(i2c.dac.eeprom_writes, 2)
        self.assertAlmostEqual(b.saved_setpoint, 16.0, delta=0.004)
        self.assertFalse(b.status().eeprom_pending)

    def test_save_flags(self):
        b, i2c, en = self.make()
        b.set_voltage(12.0, save=False)
        self.assertEqual(i2c.dac.eeprom_writes, 0)
        b.set_voltage(13.0, save=True)
        self.assertEqual(i2c.dac.eeprom_writes, 1)
        b.set_voltage(14.0, save=True)          # explicit save ignores the interval
        self.assertEqual(i2c.dac.eeprom_writes, 2)
        self.assertFalse(b.save())               # nothing changed

    def test_close_saves_pending_setpoint(self):
        b, i2c, en = self.make()
        b.set_voltage(12.0)
        self.clock.advance(10)
        b.set_voltage(20.0)
        b.close()
        self.assertEqual(i2c.dac.eeprom_code, code_for_voltage(20.0))
        b.close()                                # second close does nothing

    def test_endurance_budget(self):
        # One write per interval for 19 years stays inside 1 million cycles.
        writes = 19 * 365.25 * 24 * 3600 / board_mod.EEPROM_INTERVAL_S
        self.assertLess(writes, 1000000)

    def test_eeprom_write_that_never_finishes(self):
        b, i2c, en = self.make()
        i2c.dac.write = _make_stuck_busy(i2c.dac)
        with mock.patch("pingoblin_lm5176.mcp4725.sleep_ms"):
            with self.assertRaises(DACStateError):
                b.set_voltage(12.0, save=True)

    def test_eeprom_readback_mismatch(self):
        b, i2c, en = self.make()
        chip = i2c.dac
        real = chip.write

        def bad_eeprom(buf):
            real(buf)
            if buf[0] >> 5 == 3:
                chip.eeprom_code ^= 1
        chip.write = bad_eeprom
        with self.assertRaises(DACStateError):
            b.set_voltage(12.0, save=True)

    def test_eeprom_failure_in_poll_keeps_channel_on_and_reports_once(self):
        b, i2c, en = self.make()
        b.enable(12.0)
        self.clock.advance(5)
        b.set_voltage(14.0)                      # pending
        chip = i2c.dac
        real = chip.write

        def bad_eeprom(buf):
            real(buf)
            if buf[0] >> 5 == 3:
                chip.eeprom_code ^= 1
        chip.write = bad_eeprom
        self.clock.advance(600)
        with self.assertRaises(DACStateError):
            b.poll()
        self.assertTrue(en.level)
        self.assertEqual(b.fault, "EEPROM_WRITE")
        self.assertTrue(b.status().dac_ok)
        self.clock.advance(600)
        s = b.poll()                             # retried and failed again: not raised again
        self.assertEqual(s.fault, "EEPROM_WRITE")
        self.assertTrue(s.output_on)
        chip.write = real
        self.clock.advance(600)
        s = b.poll()
        self.assertIsNone(s.fault)
        self.assertEqual(chip.eeprom_code, code_for_voltage(14.0))

    def test_save_when_dac_missing(self):
        b, i2c, en = self.make()
        b.enable(12.0)
        self.clock.advance(5)
        b.set_voltage(13.0)
        i2c.dac.disconnect()
        with self.assertRaises(DACNotFoundError):
            b.save()
        self.assertFalse(en.level)


def _make_stuck_busy(chip):
    real = chip.write

    def write(buf):
        real(buf)
        chip.busy_reads = 10 ** 6
    return write


class RestoreTests(BoardTestCase):
    def test_restart_restores_last_voltage(self):
        b, i2c, en = self.make()
        b.enable(18.5)
        b.close()                                # program exits
        self.assertFalse(en.level)
        b2, _, en2 = self.make(i2c)
        self.assertTrue(b2.restored and b2.enabled and en2.level)
        self.assertAlmostEqual(i2c.output_voltage(en2), 18.5, delta=0.004)

    def test_power_cycle_restores_from_eeprom(self):
        b, i2c, en = self.make()
        b.enable(18.5)
        b.close()
        i2c.dac.power_on()                       # board power cycled
        b2, _, en2 = self.make(i2c)
        self.assertTrue(en2.level)
        self.assertAlmostEqual(i2c.output_voltage(en2), 18.5, delta=0.004)

    def test_disabled_stays_off(self):
        b, i2c, en = self.make()
        b.enable(18.5)
        b.disable()
        b.close()
        b2, _, en2 = self.make(i2c)
        self.assertFalse(b2.restored or en2.level)

    def test_restore_false(self):
        b, i2c, en = self.make()
        b.enable(18.5)
        b.close()
        b2, _, en2 = self.make(i2c, restore=False)
        self.assertFalse(en2.level)

    def test_no_state_file_means_no_restore(self):
        b, i2c, en = self.make(state_file=None)
        b.enable(18.5)
        b.close()
        b2, _, en2 = self.make(i2c, state_file=None)
        self.assertFalse(en2.level)

    def test_restore_skipped_if_setpoint_invalid(self):
        b, i2c, en = self.make()
        b.enable(18.5)
        b.close()
        i2c.dac.code = i2c.dac.eeprom_code = 4095
        b2, _, en2 = self.make(i2c)
        self.assertFalse(en2.level)
        with open(self.state) as f:
            self.assertEqual(json.load(f), {"enabled": False})

    def test_corrupt_state_file_is_ignored(self):
        os.makedirs(os.path.dirname(self.state))
        with open(self.state, "w") as f:
            f.write("not json")
        b, i2c, en = self.make()
        self.assertFalse(en.level)
        with open(self.state, "w") as f:
            f.write("[1, 2]")
        b2, _, en2 = self.make(i2c)
        self.assertFalse(en2.level)

    def test_state_file_in_current_directory(self):
        cwd = os.getcwd()
        os.chdir(self.tmp)
        try:
            b, i2c, en = self.make(state_file="here.json")
            b.enable(12.0)
            self.assertTrue(os.path.exists(os.path.join(self.tmp, "here.json")))
        finally:
            os.chdir(cwd)

    def test_close_releases_owned_bus(self):
        i2c = MockI2C()
        i2c.close = mock.Mock()
        with mock.patch.object(board_mod, "open_bus", return_value=i2c):
            b = PowerBoard(en_pin=MockPin(), state_file=None)
        b.close()
        i2c.close.assert_called_once_with()

    def test_context_manager(self):
        i2c, en = MockI2C(), MockPin()
        with PowerBoard(i2c, en_pin=en, state_file=self.state) as b:
            b.enable(12.0)
            self.assertIn("12.00 V", repr(b))
        self.assertFalse(en.level)


class PollTests(BoardTestCase):
    def test_poll_status(self):
        b, i2c, en = self.make()
        b.enable(12.0)
        s = b.poll()
        self.assertTrue(s.dac_ok and s.enabled and s.output_on)
        self.assertIsNone(s.fault)
        self.assertAlmostEqual(s.setpoint, 12.0, delta=0.004)
        d = s.to_dict()
        self.assertEqual(set(d), {"time", "dac_ok", "fault", "enabled", "output_on", "setpoint",
                                  "saved_setpoint", "eeprom_pending", "display_ok", "fault_code"})
        self.assertIn("output_on=True", repr(s))

    def test_vlogic_lost_switches_off_raises_once_and_recovers(self):
        b, i2c, en = self.make()
        b.enable(12.0)
        self.clock.advance(5)
        b.set_voltage(20.0)                      # newer than the EEPROM
        i2c.dac.disconnect()
        with self.assertRaises(DACNotFoundError) as cm:
            b.poll()
        self.assertIn("restarts automatically", str(cm.exception))
        self.assertFalse(en.level)
        for _ in range(3):
            s = b.poll()                         # no further exceptions
            self.assertEqual(s.fault, "DAC_NOT_FOUND")
            self.assertFalse(s.output_on)
            self.assertTrue(s.enabled)
        i2c.dac.reconnect()                      # powers up at the EEPROM value (12 V)
        s = b.poll()
        self.assertIsNone(s.fault)
        self.assertTrue(en.level)
        self.assertAlmostEqual(i2c.output_voltage(en), 20.0, delta=0.004)

    def test_recovery_does_not_switch_on_a_disabled_channel(self):
        b, i2c, en = self.make()
        b.set_voltage(12.0)
        i2c.dac.disconnect()
        with self.assertRaises(DACNotFoundError):
            b.poll()
        i2c.dac.reconnect()
        b.poll()
        self.assertFalse(en.level)

    def test_dac_changed_by_someone_else_is_rewritten(self):
        b, i2c, en = self.make()
        b.enable(12.0)
        i2c.dac.code = 100
        s = b.poll()
        self.assertIsNone(s.fault)
        self.assertEqual(i2c.dac.code, code_for_voltage(12.0))
        self.assertTrue(en.level)

    def test_dac_that_cannot_be_rewritten(self):
        b, i2c, en = self.make()
        b.enable(12.0)
        i2c.dac.code = 100
        i2c.dac.busy_reads = 10 ** 6             # ignores writes
        with self.assertRaises(DACStateError):
            b.poll()
        self.assertFalse(en.level)
        s = b.poll()                             # reported once
        self.assertEqual(s.fault, "DAC_STATE")
        self.assertFalse(s.dac_ok)
        i2c.dac.busy_reads = 0
        s = b.poll()
        self.assertIsNone(s.fault)
        self.assertTrue(en.level)

    def test_close_with_dac_missing_skips_save_and_releases(self):
        b, i2c, en = self.make()
        b.enable(12.0)
        i2c.dac.disconnect()
        with self.assertRaises(DACNotFoundError):
            b.poll()
        b.close()
        self.assertFalse(en.level)

    def test_read_dac(self):
        b, i2c, en = self.make()
        b.set_voltage(12.0)
        self.assertEqual(b.read_dac().code, code_for_voltage(12.0))


class MissingDacAtStart(BoardTestCase):
    def test_restore_never_raises_en_when_dac_missing(self):
        b, i2c, en = self.make()
        b.enable(12.0)
        b.close()
        i2c.dac.disconnect()
        en2 = MockPin()
        with self.assertRaises(DACNotFoundError):
            PowerBoard(i2c, en_pin=en2, state_file=self.state)
        self.assertNotIn(True, en2.history)


if __name__ == "__main__":
    unittest.main()
