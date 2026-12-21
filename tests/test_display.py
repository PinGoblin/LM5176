"""Setpoint display (AW9523B): set-up after each the enable pin rise, digits, brightness, two boards,
boards without a display, and a display that stops answering."""

import unittest

import helpers  # noqa: F401  (sets sys.path)
from helpers import BoardTestCase
from pingoblin_lm5176 import ConfigError, DACStateError, FAULT_CODES
from pingoblin_lm5176.display import (Display, address_for, segments_for, segments_for_code, DIGITS, LETTERS,
                                      ADDRESS, ADDRESS_ALT, BRIGHTNESS_MA)
from pingoblin_lm5176.mcp4725 import ADDRESS_ALT as DAC_ALT
from pingoblin_lm5176.mock import MockAW9523, MockI2C, MockMCP4725, MockPin


class SegmentTests(unittest.TestCase):
    def test_digits(self):
        for v, text in ((6.0, " 6"), (6.49, " 6"), (6.5, " 7"), (9.6, "10"), (12.0, "12"), (23.6, "24"),
                        (30.0, "30"), (30.4, "30")):
            tens, units = segments_for(v)
            glyphs = {p: str(i) for i, p in enumerate(DIGITS)}
            glyphs[0] = " "
            self.assertEqual(glyphs[tens] + glyphs[units], text, v)

    def test_blank_and_out_of_range(self):
        self.assertEqual(segments_for(None), (0, 0))
        self.assertEqual(segments_for(120.0), (0x40, 0x40))

    def test_codes(self):
        self.assertEqual(segments_for_code("A1"), (LETTERS["A"], DIGITS[1]))
        self.assertEqual(segments_for_code("e9"), (LETTERS["E"], DIGITS[9]))
        for bad in ("1A", "A", "A12", "S1", "AB"):
            with self.assertRaises(ConfigError):
                segments_for_code(bad)
        for code in FAULT_CODES.values():
            segments_for_code(code)                      # every library code can be shown

    def test_addresses(self):
        self.assertEqual(address_for(0x60), ADDRESS)
        self.assertEqual(address_for(0x61), ADDRESS_ALT)

    def test_brightness_range(self):
        i2c = MockI2C()
        with self.assertRaises(ConfigError):
            Display(i2c, brightness=0.2)
        with self.assertRaises(ConfigError):
            Display(i2c, brightness=6.0)


class DisplayChipTests(unittest.TestCase):
    def test_dark_until_started(self):
        i2c = MockI2C()
        chip = MockAW9523()
        i2c.devices[ADDRESS] = chip
        self.assertFalse(chip.powered)                  # reset state: power switch off
        d = Display(i2c)
        self.assertTrue(d.start())
        self.assertTrue(chip.powered)
        self.assertEqual(chip.text(), "  ")
        d.show(18.2)
        self.assertEqual(chip.text(), "18")
        self.assertAlmostEqual(chip.current_ma(), BRIGHTNESS_MA, delta=0.05)

    def test_absent(self):
        d = Display(MockI2C())
        self.assertFalse(d.present())
        self.assertFalse(d.start())
        self.assertFalse(d.show(12.0))


class BoardDisplayTests(BoardTestCase):
    def board_with_display(self, **kw):
        i2c = MockI2C()
        pin = MockPin()
        chip = MockAW9523(rst=pin)
        i2c.devices[ADDRESS] = chip
        b, _, _ = self.make(i2c=i2c, en=pin, **kw)
        return b, chip, pin

    def test_follows_output(self):
        b, chip, _ = self.board_with_display()
        self.assertEqual(chip.text(), "  ")
        self.assertIsNone(b.display_ok)
        b.enable(12.0)
        self.assertEqual(chip.text(), "12")
        self.assertTrue(b.display_ok)
        b.set_voltage(23.7)
        self.assertEqual(chip.text(), "24")
        b.disable()
        self.assertEqual(chip.text(), "  ")             # reset by the enable pin
        b.set_voltage(8.0)                               # off: nothing written
        self.assertEqual(chip.text(), "  ")
        b.enable()
        self.assertEqual(chip.text(), " 8")
        self.assertTrue(b.poll().display_ok)

    def test_brightness(self):
        b, chip, _ = self.board_with_display(display_brightness=4.0)
        b.enable(12.0)
        self.assertAlmostEqual(chip.current_ma(), 4.0, delta=0.05)

    def test_dark_after_fault_and_back_after_recovery(self):
        b, chip, _ = self.board_with_display()
        b.enable(15.0)
        b._i2c.dac.disconnect()
        with self.assertRaises(Exception):
            b.poll()
        self.assertEqual(chip.text(), "  ")
        b._i2c.dac.reconnect()
        b.poll()
        self.assertEqual(chip.text(), "15")

    def test_restore_at_start_shows_setpoint(self):
        b, chip, pin = self.board_with_display()
        b.enable(20.0)
        i2c = b._i2c
        b.close()
        self.assertEqual(chip.text(), "  ")
        b2, _, _ = self.make(i2c=i2c, en=pin)
        self.assertTrue(b2.restored)
        self.assertEqual(chip.text(), "20")

    def test_board_without_display(self):
        b, _, _ = self.make()
        b.enable(12.0)
        self.assertIsNone(b.display_ok)
        self.assertIsNone(b.poll().display_ok)
        b.set_voltage(14.0)

    def test_display_stops_answering_is_retried(self):
        b, chip, pin = self.board_with_display()
        b.enable(12.0)
        del b._i2c.devices[ADDRESS]
        b.set_voltage(13.0)                              # The output channel unaffected
        self.assertAlmostEqual(b.setpoint, 13.0, delta=0.01)
        self.assertFalse(b.display_ok)
        self.assertTrue(pin.value())
        b._i2c.devices[ADDRESS] = chip
        s = b.poll()
        self.assertTrue(s.display_ok)
        self.assertEqual(chip.text(), "13")

    def eeprom_fault(self, b):
        chip = b._i2c.dac
        real = chip.write

        def bad_eeprom(buf):
            real(buf)
            if buf[0] >> 5 == 3:
                chip.eeprom_code ^= 1
        chip.write = bad_eeprom
        return lambda: setattr(chip, "write", real)

    def test_non_fatal_fault_alternates_with_setpoint(self):
        b, chip, _ = self.board_with_display()
        b.enable(12.0)
        self.clock.advance(5)
        b.set_voltage(14.0)                              # EEPROM write pending
        repair = self.eeprom_fault(b)
        self.clock.advance(600)
        with self.assertRaises(DACStateError):
            b.poll()
        self.assertEqual(b.fault_code, "A1")
        self.assertEqual(chip.text(), "A1")              # the cycle starts with the code
        seen = []
        for _ in range(4):
            self.clock.advance(1)
            b.poll()
            seen.append(chip.text())
        self.assertEqual(seen, ["14", "A1", "14", "A1"])
        self.assertEqual(b.poll().fault_code, "A1")
        repair()
        self.clock.advance(600)
        s = b.poll()
        self.assertIsNone(s.fault_code)
        self.assertEqual(chip.text(), "14")
        self.clock.advance(1)
        b.poll()
        self.assertEqual(chip.text(), "14")              # no more alternation

    def test_setpoint_change_during_fault(self):
        b, chip, _ = self.board_with_display()
        b.enable(12.0)
        self.clock.advance(5)
        b.set_voltage(14.0)
        self.eeprom_fault(b)
        self.clock.advance(600)
        with self.assertRaises(DACStateError):
            b.poll()
        self.clock.advance(1)
        b.poll()                                         # showing the setpoint
        b.set_voltage(20.0)
        self.assertEqual(chip.text(), "20")
        self.clock.advance(1)
        b.poll()
        self.assertEqual(chip.text(), "A1")

    def test_fatal_fault_display_dark(self):
        b, chip, _ = self.board_with_display()
        b.enable(15.0)
        b._i2c.dac.disconnect()
        with self.assertRaises(Exception):
            b.poll()
        self.assertEqual(b.fault_code, "E1")
        self.assertEqual(chip.text(), "  ")              # Output channel off: driver in reset

    def test_two_boards(self):
        i2c = MockI2C()
        i2c.devices[DAC_ALT] = MockMCP4725()
        p1, p2 = MockPin(), MockPin()
        c1, c2 = MockAW9523(rst=p1), MockAW9523(rst=p2)
        i2c.devices[ADDRESS], i2c.devices[ADDRESS_ALT] = c1, c2
        b1, _, _ = self.make(i2c=i2c, en=p1, state_file=None)
        b2, _, _ = self.make(i2c=i2c, en=p2, address=DAC_ALT, state_file=None)
        b1.enable(24.0)
        b2.enable(9.0)
        self.assertEqual((c1.text(), c2.text()), ("24", " 9"))


if __name__ == "__main__":
    unittest.main()
