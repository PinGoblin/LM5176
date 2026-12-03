"""OutputPin: GPIO numbers on a Pi (gpiozero) and MicroPython, pin objects, release."""

import sys
import types
import unittest
from unittest import mock

import helpers  # noqa: F401
from pingoblin_lm5176 import OutputPin, ConfigError
from pingoblin_lm5176 import pins as pins_mod
from pingoblin_lm5176.mock import MockPin


class FakeDevice:
    def __init__(self, pin, initial_value=False):
        self.pin = pin
        self.initial = initial_value
        self.calls = []

    def on(self):
        self.calls.append("on")

    def off(self):
        self.calls.append("off")

    def close(self):
        self.calls.append("close")


class OutputPinTests(unittest.TestCase):
    def test_pin_object(self):
        p = MockPin()
        out = OutputPin(p)
        self.assertEqual(p.history, [False])     # driven low at once
        out.set(True)
        self.assertTrue(p.level and out.level)
        out.close()
        self.assertFalse(p.level)
        self.assertFalse(p.closed)               # not ours: not closed
        out.close()                              # safe twice

    def test_gpio_number_uses_gpiozero(self):
        fake = types.ModuleType("gpiozero")
        fake.DigitalOutputDevice = FakeDevice
        with mock.patch.dict(sys.modules, {"gpiozero": fake}):
            out = OutputPin(17)
        dev = out._dev
        self.assertEqual((dev.pin, dev.initial), (17, False))
        out.set(True)
        out.close()
        self.assertEqual(dev.calls, ["off", "on", "off", "close"])

    def test_gpio_number_without_gpiozero(self):
        with mock.patch.dict(sys.modules, {"gpiozero": None}):
            with self.assertRaises(ConfigError) as cm:
                OutputPin(17)
        self.assertIn("gpiozero", str(cm.exception))

    def test_gpio_number_on_micropython(self):
        machine = types.ModuleType("machine")

        class Pin:
            OUT = 1

            def __init__(self, n, mode, value=0):
                self.n, self.mode, self.v = n, mode, value

            def on(self):
                self.v = 1

            def off(self):
                self.v = 0
        machine.Pin = Pin
        with mock.patch.dict(sys.modules, {"machine": machine}), mock.patch.object(pins_mod, "MICROPYTHON", True):
            out = OutputPin(6)
        self.assertEqual((out._dev.n, out._dev.v), (6, 0))
        out.set(True)
        self.assertEqual(out._dev.v, 1)
        out.close()

    def test_invalid(self):
        for bad in ("GPIO17", True, 1.5, object()):
            with self.subTest(bad=bad), self.assertRaises(ConfigError):
                OutputPin(bad)


if __name__ == "__main__":
    unittest.main()
