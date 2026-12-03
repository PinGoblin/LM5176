"""MCP4725 driver: command encoding, read decoding and EEPROM busy handling (DS22039)."""

import unittest
from unittest import mock

import helpers  # noqa: F401
from pingoblin_lm5176 import MCP4725, DacStatus, BusError, DACNotFoundError, DACStateError
from pingoblin_lm5176.mcp4725 import encode, CMD_WRITE_DAC, CMD_WRITE_DAC_EEPROM, ADDRESS
from pingoblin_lm5176.mock import MockI2C, MockMCP4725


class EncodeTests(unittest.TestCase):
    def test_write_dac_register_layout(self):
        # Figure 6-2: C2 C1 C0 = 010, PD1 PD0 = 00; D11-D4; D3-D0 then four don't-care bits.
        self.assertEqual(encode(CMD_WRITE_DAC, 0xABC), bytes((0x40, 0xAB, 0xC0)))
        self.assertEqual(encode(CMD_WRITE_DAC_EEPROM, 0x001), bytes((0x60, 0x00, 0x10)))

    def test_power_down_bits_always_zero(self):
        for code in (0, 1, 0x800, 4095):
            self.assertEqual(encode(CMD_WRITE_DAC, code)[0] & 0x06, 0)

    def test_range_and_command_checks(self):
        for bad in (-1, 4096):
            with self.assertRaises(ValueError):
                encode(CMD_WRITE_DAC, bad)
        with self.assertRaises(ValueError):
            encode(0x00, 5)                      # fast mode with PD bits is not allowed

    def test_address(self):
        self.assertEqual(ADDRESS, 0x60)          # MCP4725A0 with A0 tied to GND


class DecodeTests(unittest.TestCase):
    def test_read_format(self):
        # Figure 6-3: status byte, DAC D11-D4, D3-D0 << 4, EEPROM PD + D11-D8, D7-D0.
        s = DacStatus(bytes((0xC0 | 0x04, 0xAB, 0xC0, 0x40 | 0x0F, 0xFF)))
        self.assertTrue(s.ready and s.por)
        self.assertEqual((s.pd, s.code), (2, 0xABC))
        self.assertEqual((s.eeprom_pd, s.eeprom_code), (2, 0xFFF))
        self.assertTrue(s.powered_down)
        self.assertIn("code=2748", repr(s))

    def test_busy(self):
        s = DacStatus(bytes((0x40, 0, 0, 0, 0)))
        self.assertFalse(s.ready)
        self.assertFalse(s.powered_down)

    def test_wrong_length(self):
        with self.assertRaises(BusError):
            DacStatus(b"\x00\x00")


class DriverTests(unittest.TestCase):
    def setUp(self):
        self.i2c = MockI2C()
        self.dac = MCP4725(self.i2c)

    def test_write_and_read(self):
        self.dac.write_dac(1234)
        s = self.dac.read()
        self.assertEqual((s.code, s.eeprom_code), (1234, 4095))
        self.assertEqual(self.i2c.dac.eeprom_writes, 0)

    def test_eeprom_write_waits_for_ready(self):
        with mock.patch("pingoblin_lm5176.mcp4725.sleep_ms") as sl:
            s = self.dac.write_dac_eeprom(777)
        self.assertTrue(s.ready)
        self.assertEqual(s.eeprom_code, 777)
        self.assertEqual(sl.call_count, 2)       # two busy reads in the simulator

    def test_eeprom_write_no_wait(self):
        self.assertIsNone(self.dac.write_dac_eeprom(5, wait=False))
        self.assertFalse(self.dac.read().ready)

    def test_wait_timeout(self):
        self.i2c.dac.busy_reads = 10 ** 6
        with mock.patch("pingoblin_lm5176.mcp4725.sleep_ms"):
            with self.assertRaises(DACStateError):
                self.dac.wait_ready(timeout_ms=20)

    def test_missing_chip(self):
        dac = MCP4725(MockI2C(dac=False))
        self.assertFalse(dac.present())
        for call in (dac.read, lambda: dac.write_dac(1), lambda: dac.write_dac_eeprom(1)):
            with self.assertRaises(DACNotFoundError) as cm:
                call()
            self.assertIn("J3 pin 3", str(cm.exception))
        self.assertTrue(MCP4725(MockI2C()).present())

    def test_writes_ignored_while_busy(self):
        self.dac.write_dac_eeprom(100, wait=False)
        self.dac.write_dac(200)                  # ignored by the chip (datasheet note)
        self.assertEqual(self.i2c.dac.code, 100)


class MockChipTests(unittest.TestCase):
    def test_fast_mode_and_short_writes(self):
        chip = MockMCP4725()
        chip.write(bytes((0x1A, 0xBC)))         # fast mode, PD 01, code 0xABC
        self.assertEqual((chip.pd, chip.code), (1, 0xABC))
        chip.write(b"\x40")                      # too short: ignored
        self.assertEqual(chip.code, 0xABC)
        self.assertEqual(chip.vout(), 0.0)       # powered down

    def test_scan_and_close(self):
        i2c = MockI2C()
        self.assertEqual(i2c.scan(), [0x60])
        i2c.dac.disconnect()
        self.assertEqual(i2c.scan(), [])
        i2c.close()
        with self.assertRaises(OSError):
            i2c.readfrom(0x61, 1)

    def test_custom_chip(self):
        chip = MockMCP4725(eeprom_code=10)
        self.assertIs(MockI2C(chip).dac, chip)
        self.assertEqual(chip.code, 10)


if __name__ == "__main__":
    unittest.main()
