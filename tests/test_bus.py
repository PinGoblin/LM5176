"""LinuxI2C (with the OS calls replaced), open_bus and the exception hierarchy."""

import errno
import sys
import unittest
from unittest import mock

import helpers  # noqa: F401
from pingoblin_lm5176 import (LinuxI2C, open_bus, LM5176Error, ConfigError, BusError, DACNotFoundError,
                              DACStateError, NotSupported)
from pingoblin_lm5176 import bus as bus_mod


class FakeOS:
    O_RDWR = 2

    def __init__(self, reply=b"\xc0\x00\x00\x0f\xff", open_error=None):
        self.reply = reply
        self.open_error = open_error
        self.written = []
        self.closed = []

    def open(self, path, flags):
        if self.open_error:
            raise OSError(self.open_error, "boom")
        self.path = path
        return 7

    def write(self, fd, data):
        self.written.append(bytes(data))
        return len(data)

    def read(self, fd, n):
        return self.reply[:n]

    def close(self, fd):
        self.closed.append(fd)


class FakeFcntl:
    def __init__(self, fail_addr=None):
        self.calls = []
        self.fail_addr = fail_addr

    def ioctl(self, fd, req, addr):
        self.calls.append(addr)


def make(fake_os=None, fake_fcntl=None, bus=1):
    fake_os = fake_os or FakeOS()
    fake_fcntl = fake_fcntl or FakeFcntl()
    with mock.patch.dict(sys.modules, {"os": fake_os, "fcntl": fake_fcntl}):
        dev = LinuxI2C(bus)
    return dev, fake_os, fake_fcntl


class LinuxI2CTests(unittest.TestCase):
    def test_open_path(self):
        dev, fo, _ = make(bus=3)
        self.assertEqual(fo.path, "/dev/i2c-3")
        self.assertEqual(dev.bus, 3)

    def test_open_errors_give_hints(self):
        for code, hint in ((errno.ENOENT, "raspi-config"), (errno.EACCES, "i2c group"), (errno.EIO, "enabled")):
            with self.subTest(code=code), self.assertRaises(OSError) as cm:
                make(FakeOS(open_error=code))
            self.assertIn(hint, str(cm.exception))

    def test_write_and_read_select_address_once(self):
        dev, fo, ff = make()
        self.assertEqual(dev.writeto(0x60, b"\x40\x80\x00"), 3)
        self.assertEqual(dev.readfrom(0x60, 5), fo.reply)
        self.assertEqual(ff.calls, [0x60])
        self.assertEqual(fo.written, [b"\x40\x80\x00"])

    def test_short_read(self):
        dev, fo, _ = make(FakeOS(reply=b"\x00"))
        with self.assertRaises(OSError):
            dev.readfrom(0x60, 5)

    def test_scan(self):
        dev, fo, ff = make()
        real = dev.readfrom

        def only_0x60(addr, n):
            if addr != 0x60:
                raise OSError(121, "remote I/O")
            return real(addr, n)
        dev.readfrom = only_0x60
        self.assertEqual(dev.scan(), [0x60])

    def test_close_and_context_manager(self):
        dev, fo, _ = make()
        with dev:
            pass
        dev.close()
        self.assertEqual(fo.closed, [7])


class OpenBusTests(unittest.TestCase):
    def test_linux(self):
        with mock.patch.object(bus_mod, "LinuxI2C") as cls:
            open_bus(2)
        cls.assert_called_once_with(2)

    def test_micropython_refuses(self):
        impl = mock.Mock()
        impl.name = "micropython"
        with mock.patch.object(sys, "implementation", impl):
            with self.assertRaises(NotSupported) as cm:
                open_bus()
        self.assertIn("machine.I2C", str(cm.exception))


class HierarchyTests(unittest.TestCase):
    def test_all_errors_share_a_base(self):
        for cls in (ConfigError, BusError, DACNotFoundError, DACStateError, NotSupported):
            self.assertTrue(issubclass(cls, LM5176Error))
        self.assertTrue(issubclass(DACNotFoundError, BusError))


if __name__ == "__main__":
    unittest.main()
