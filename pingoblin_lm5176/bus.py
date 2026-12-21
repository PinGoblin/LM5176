"""This module provides I²C access and the library's exception classes.

The MCP4725 DAC has no registers, so the library only needs MicroPython's plain
`machine.I2C` transfer methods. Any object with these two methods can carry the bus:

```python
writeto(addr, buf)
readfrom(addr, nbytes) -> bytes
```

On a Raspberry Pi (CPython), [`LinuxI2C`][pingoblin_lm5176.bus.LinuxI2C] talks to
`/dev/i2c-N` directly and needs no extra packages. On MicroPython, pass a `machine.I2C`.
"""


class LM5176Error(Exception):
    """Base class for every error raised by this library.

    Example:
        ```python
        from pingoblin_lm5176 import LM5176Error

        try:
            board.set_voltage(12.0)
        except LM5176Error as e:
            print(e)          # only on a fault, e.g. E1: MCP4725 setpoint DAC (0x60) did not answer ...
        ```
    """


class ConfigError(LM5176Error):
    """An argument is invalid: a voltage outside 6–30 V, a missing enable pin, or a VLOGIC
    setting the host cannot use.

    Example:
        ```python
        from pingoblin_lm5176 import ConfigError

        try:
            board.set_voltage(36.0)
        except ConfigError as e:
            print(e)          # Output setpoint 36.00 V is outside 6.0-30.0 V
        ```
    """


class BusError(LM5176Error):
    """An I²C transfer failed.

    Example:
        ```python
        from pingoblin_lm5176 import BusError

        try:
            print(board.read_dac())
            # DacStatus(code=2779, eeprom_code=2779, pd=0, eeprom_pd=0, ready=True, por=True)
        except BusError as e:
            print(e)          # only on a fault, e.g. MCP4725 setpoint DAC (0x60) did not answer ...
        ```
    """


class DACNotFoundError(BusError):
    """The MCP4725 setpoint DAC did not answer on the I²C bus.

    The usual cause is VLOGIC (J3 pin 2) not connected to the host's 3.3 V, or SDA / SCL
    (J3 pins 3 and 4) not wired. The output channel is switched off (enable pin low) whenever the library
    sees this error: without VLOGIC the DAC output is 0 V, which sets the output channel to its
    highest voltage (about 30–31 V).

    Example:
        ```python
        from pingoblin_lm5176 import DACNotFoundError

        try:
            board.enable()
        except DACNotFoundError as e:
            print(e)
            # only on a fault, e.g. E1: MCP4725 setpoint DAC (0x60) did not answer during a read
            # ([Errno 19] ENODEV): check that VLOGIC (J3 pin 2) is connected to the host's 3.3 V
            # and that SDA and SCL (J3 pins 3 and 4) are wired
        ```
    """


class DACStateError(LM5176Error):
    """The DAC answered, but its contents are not what the library wrote.

    Raised when a read-back after a write does not match, or when an EEPROM write does
    not finish within 100 ms. The output channel is switched off when this is raised.

    Example:
        ```python
        from pingoblin_lm5176 import DACStateError

        try:
            board.set_voltage(12.0)
        except DACStateError as e:
            print(e)          # only on a fault, e.g. E2: MCP4725 read back code 4095 (power-down 0) ...
        ```
    """


class NotSupported(LM5176Error):
    """The operation is not possible in this environment.

    Raised, for example, by [`open_bus()`][pingoblin_lm5176.bus.open_bus] on MicroPython,
    where you must create `machine.I2C` yourself.

    Example:
        ```python
        from pingoblin_lm5176 import NotSupported, open_bus

        try:
            i2c = open_bus(1)
        except NotSupported as e:
            print(e)          # e.g. on MicroPython: PowerBoard() cannot open the I2C bus on MicroPython ...
        ```
    """


class LinuxI2C:
    """`machine.I2C`-compatible wrapper for Linux `/dev/i2c-N`.

    Uses plain `read()` / `write()` on the character device, so it needs no third-party
    package. The Raspberry Pi header I²C (pins 3 and 5) is bus 1.

    Can be used as a context manager, which closes the device on exit.

    Args:
        bus: I²C bus number.

    Raises:
        OSError: The device file does not exist or cannot be opened (I²C disabled, or no
            permission: run as root or join the `i2c` group).

    Example:
        ```python
        from pingoblin_lm5176 import LinuxI2C

        with LinuxI2C(1) as i2c:
            # 0x5a is the setpoint display, which answers only while the output channel is on
            print([hex(a) for a in i2c.scan()])     # ['0x5a', '0x60']
        ```
    """

    I2C_SLAVE = 0x0703

    def __init__(self, bus=1):
        import os
        import fcntl
        self._os = os
        self._fcntl = fcntl
        path = "/dev/i2c-%d" % bus
        try:
            self._fd = os.open(path, os.O_RDWR)
        except OSError as e:
            if e.errno == 2:
                hint = "enable I2C with sudo raspi-config (Interface Options, I2C) and reboot"
            elif e.errno == 13:
                hint = "run as root, or add your user to the i2c group and log in again"
            else:
                hint = "check that I2C is enabled"
            raise OSError(e.errno, "cannot open %s: %s" % (path, hint), path)
        self._addr = None
        self.bus = bus

    def _select(self, addr):
        if addr != self._addr:
            self._fcntl.ioctl(self._fd, self.I2C_SLAVE, addr)
            self._addr = addr

    def writeto(self, addr, buf):
        """Write bytes to a device in one transfer.

        Args:
            addr: 7-bit device address.
            buf: Bytes to write.

        Returns:
            The number of bytes written.

        Raises:
            OSError: The device did not acknowledge, or the transfer failed.

        Example:
            ```python
            i2c.writeto(0x60, bytes([0x40, 0x80, 0x00]))   # DAC register = mid-scale
            ```
        """
        self._select(addr)
        return self._os.write(self._fd, bytes(buf))

    def readfrom(self, addr, nbytes):
        """Read bytes from a device in one transfer.

        Args:
            addr: 7-bit device address.
            nbytes: Number of bytes to read.

        Returns:
            The bytes read.

        Raises:
            OSError: The device did not acknowledge, or returned fewer bytes than asked for.

        Example:
            ```python
            print(i2c.readfrom(0x60, 5))               # b'\\xc0\\xad\\xb0\\n\\xdb'
            ```
        """
        self._select(addr)
        data = self._os.read(self._fd, nbytes)
        if len(data) != nbytes:
            raise OSError(5, "short read")
        return data

    def scan(self):
        """List the devices that answer on the bus.

        Returns:
            7-bit addresses (0x08 to 0x77) that acknowledged a one-byte read.

        Example:
            ```python
            # 0x5a is the setpoint display, which answers only while the output channel is on
            print([hex(a) for a in i2c.scan()])       # ['0x5a', '0x60']
            ```
        """
        found = []
        for addr in range(0x08, 0x78):
            try:
                self.readfrom(addr, 1)
                found.append(addr)
            except OSError:
                pass
        return found

    def close(self):
        """Close the device file. Safe to call more than once.

        Example:
            ```python
            i2c.close()
            ```
        """
        if self._fd is not None:
            self._os.close(self._fd)
            self._fd = None

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


def open_bus(bus=1):
    """Return an I²C object for the current platform.

    On Linux this is a [`LinuxI2C`][pingoblin_lm5176.bus.LinuxI2C] on `/dev/i2c-<bus>`.
    On MicroPython, create `machine.I2C` yourself (pins differ between boards) and pass it
    to [`PowerBoard`][pingoblin_lm5176.board.PowerBoard].

    Args:
        bus: I²C bus number (Linux only).

    Returns:
        An object with `writeto()` and `readfrom()`.

    Raises:
        NotSupported: Called on MicroPython.
        OSError: The Linux device file cannot be opened.

    Example:
        ```python
        from pingoblin_lm5176 import open_bus

        i2c = open_bus(1)
        ```
    """
    import sys
    if sys.implementation.name == "micropython":
        raise NotSupported("PowerBoard() cannot open the I2C bus on MicroPython: pass a machine.I2C object, "
                           "for example PowerBoard(machine.I2C(0, sda=Pin(4), scl=Pin(5)), en_pin=6)")
    return LinuxI2C(bus)
