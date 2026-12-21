"""The diagnostic report: address conflicts, a board at the wrong address, no board, a noisy bus,
the read-only test, and that it never changes the DAC."""

import unittest

import helpers  # noqa: F401  (sets sys.path)
from pingoblin_lm5176.diagnose import run
from pingoblin_lm5176.mock import MockI2C, MockMCP4725


class Foreign:
    """Another chip on the bus, for example an Si5351 clock generator."""
    present = True

    def write(self, buf):
        pass

    def read(self, n):
        return bytes([0x11] * n)


class Noisy(MockI2C):
    """A bus that corrupts every `every`-th read of the DAC."""

    def __init__(self, every, **kw):
        MockI2C.__init__(self, **kw)
        self.every = every
        self.n = 0

    def readfrom(self, addr, nbytes):
        data = bytearray(MockI2C.readfrom(self, addr, nbytes))
        self.n += 1
        if self.every and self.n % self.every == 0:
            data[1] ^= 0x40
        return bytes(data)


def quick(i2c, **kw):
    lines = []
    kw.setdefault("unplug", False)
    rep = run(i2c, write=lines.append, duration_s=0.2, sleep=lambda s: None, host_checks=False, **kw)
    return rep, "\n".join(lines)


class DiagnoseTests(unittest.TestCase):
    def test_healthy_board(self):
        i2c = MockI2C()
        i2c.dac.code = 1234
        rep, text = quick(i2c)
        self.assertTrue(rep.ok)
        self.assertIn("No problem found", text)
        self.assertIn("0 wrong read-backs, 0 failed transfers", text)
        self.assertEqual(rep.text().count("\n"), len(rep.lines))
        self.assertEqual(i2c.dac.code, 1234)                     # unchanged
        self.assertEqual(i2c.dac.eeprom_code, 4095)              # EEPROM never written

    def test_address_conflict_found_by_unplugging(self):
        i2c = MockI2C()
        board = i2c.dac

        def read(prompt):
            if prompt.startswith("Unplug"):
                i2c.devices[0x60] = Foreign()                   # board unplugged: another chip still answers
            else:
                i2c.devices[0x60] = board
            return ""
        rep, text = quick(i2c, unplug=True, read=read)
        self.assertFalse(rep.ok)
        self.assertIn("Another device answers at 0x60", rep.findings[0][0])
        self.assertIn("Board unplugged:    0x60", text)

    def test_unplug_shows_board_addresses(self):
        i2c = MockI2C()
        i2c.devices[0x3C] = Foreign()                            # an OLED elsewhere on the bus
        board = i2c.dac

        def read(prompt):
            if prompt.startswith("Unplug"):
                del i2c.devices[0x60]
            else:
                i2c.devices[0x60] = board
            return ""
        rep, text = quick(i2c, unplug=True, read=read)
        self.assertTrue(rep.ok)
        self.assertIn("Board's addresses:  0x60", text)

    def test_unplug_can_be_skipped(self):
        rep, text = quick(MockI2C(), unplug=True, read=lambda p: "s")
        self.assertTrue(rep.ok)
        self.assertNotIn("Board unplugged", text)

    def test_wrong_address(self):
        i2c = MockI2C(dac=False)
        i2c.devices[0x61] = MockMCP4725()
        rep, _ = quick(i2c)
        self.assertIn("answers at 0x61, not 0x60", rep.findings[0][0])

    def test_nothing_answers(self):
        rep, text = quick(MockI2C(dac=False))
        self.assertIn("Nothing answers at 0x60", rep.findings[0][0])
        self.assertIn("Skipped", text)

    def test_noisy_bus(self):
        rep, text = quick(Noisy(10))
        self.assertFalse(rep.ok)
        self.assertIn("read back wrong", rep.findings[0][0])
        self.assertIn("twist", rep.findings[0][1])

    def test_read_only_counts_glitches_not_setpoint_changes(self):
        i2c = Noisy(0)
        reads = [0]

        def read5(addr, n):
            reads[0] += 1
            if reads[0] == 50:
                i2c.dac.code = 2000                             # the other program sets a new voltage
            return MockI2C.readfrom(i2c, addr, n)
        i2c.readfrom = read5
        rep, text = quick(i2c, read_only=True, unplug=True)     # unplug is ignored in read-only mode
        self.assertTrue(rep.ok, text)
        self.assertIn("0 glitches, 1 setpoint changes", text)
        self.assertNotIn("Unplug", text)

        noisy = Noisy(7)
        writes = []
        noisy.writeto = lambda a, b: writes.append(b)
        rep, text = quick(noisy, read_only=True)
        self.assertFalse(rep.ok)
        self.assertIn("while the output channel was running", rep.findings[0][0])
        self.assertEqual(writes, [])                            # nothing written


if __name__ == "__main__":
    unittest.main()
