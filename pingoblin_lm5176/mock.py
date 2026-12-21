"""This module provides a simulated board for testing and dry runs without hardware.

[`MockI2C`][pingoblin_lm5176.mock.MockI2C] holds a simulated MCP4725 that behaves like the
real chip at the I²C level: DAC register, EEPROM, power-on loading, the busy period after
an EEPROM write (when writes are ignored), and power-down bits.
[`MockPin`][pingoblin_lm5176.mock.MockPin] stands in for the enable GPIO. Both run on CPython
and MicroPython.

Example:
    ```python
    from pingoblin_lm5176 import PowerBoard
    from pingoblin_lm5176.mock import MockI2C, MockPin

    i2c, en = MockI2C(), MockPin()
    board = PowerBoard(i2c, en_pin=en, state_file=None)
    board.enable(12.0)
    print("%.2f V" % i2c.output_voltage(en))            # 12.00 V
    ```
"""

from .display import DIGITS, LETTERS
from .board import voltage_for_code


class MockMCP4725:
    """A simulated MCP4725 DAC.

    A new chip starts as the board leaves the factory: EEPROM programmed to 4095 (lowest
    the output channel output) and the DAC register loaded from it.

    Args:
        eeprom_code: Code stored in EEPROM.
        eeprom_pd: Power-down bits stored in EEPROM.

    Attributes:
        code (int): DAC register.
        pd (int): Power-down bits of the DAC register.
        eeprom_code (int): EEPROM code.
        eeprom_pd (int): EEPROM power-down bits.
        present (bool): The chip answers on the bus. Set `False` to simulate VLOGIC or
            I²C disconnected.
        fail_reads (int): Number of following reads that fail (simulates bus noise).
        eeprom_writes (int): EEPROM writes so far.
        busy_reads (int): Reads still to report busy after an EEPROM write.
        writes (list): Every write received, as bytes.

    Example:
        ```python
        from pingoblin_lm5176.mock import MockMCP4725

        chip = MockMCP4725()
        print(chip.code, chip.eeprom_code)                # 4095 4095
        ```
    """

    def __init__(self, eeprom_code=4095, eeprom_pd=0):
        self.eeprom_code = eeprom_code
        self.eeprom_pd = eeprom_pd
        self.present = True
        self.fail_reads = 0
        self.eeprom_writes = 0
        self.busy_reads = 0
        self.writes = []
        self.power_on()

    def power_on(self):
        """Simulate power-up: the DAC register is loaded from EEPROM.

        Example:
            ```python
            chip.power_on()
            ```
        """
        self.code = self.eeprom_code
        self.pd = self.eeprom_pd
        self.busy_reads = 0

    def disconnect(self):
        """Simulate VLOGIC unplugged: the chip stops answering.

        Example:
            ```python
            chip.disconnect()
            ```
        """
        self.present = False

    def reconnect(self):
        """Simulate VLOGIC plugged back in: the chip powers up from EEPROM and answers again.

        Example:
            ```python
            chip.reconnect()
            ```
        """
        self.present = True
        self.power_on()

    def write(self, buf):
        """Handle an I²C write (called by [`MockI2C`][pingoblin_lm5176.mock.MockI2C]).

        Args:
            buf: The bytes written.

        Raises:
            OSError: The chip is not present.
        """
        if not self.present:
            raise OSError(19, "ENODEV")
        buf = bytes(buf)
        self.writes.append(buf)
        if self.busy_reads > 0:
            return                              # ignored during an EEPROM write (datasheet)
        if len(buf) >= 2 and buf[0] & 0xC0 == 0:  # fast mode
            self.pd = (buf[0] >> 4) & 0x03
            self.code = ((buf[0] & 0x0F) << 8) | buf[1]
            return
        if len(buf) < 3:
            return
        cmd = buf[0] >> 5
        pd = (buf[0] >> 1) & 0x03
        code = (buf[1] << 4) | (buf[2] >> 4)
        if cmd in (2, 3):
            self.code, self.pd = code, pd
        if cmd == 3:
            self.eeprom_code, self.eeprom_pd = code, pd
            self.eeprom_writes += 1
            self.busy_reads = 2

    def read(self, n):
        """Handle an I²C read (called by [`MockI2C`][pingoblin_lm5176.mock.MockI2C]).

        Args:
            n: Number of bytes asked for.

        Returns:
            Up to 5 bytes in the MCP4725 read format.

        Raises:
            OSError: The chip is not present, or `fail_reads` is set.
        """
        if not self.present:
            raise OSError(19, "ENODEV")
        if self.fail_reads > 0:
            self.fail_reads -= 1
            raise OSError(5, "EIO")
        ready = 0x80
        if self.busy_reads > 0:
            self.busy_reads -= 1
            ready = 0
        data = bytes((ready | 0x40 | (self.pd << 1),
                      (self.code >> 4) & 0xFF,
                      (self.code << 4) & 0xF0,
                      (self.eeprom_pd << 5) | ((self.eeprom_code >> 8) & 0x0F),
                      self.eeprom_code & 0xFF))
        return data[:n]

    def vout(self, vdd=3.3):
        """DAC output voltage.

        Args:
            vdd: DAC supply (V).

        Returns:
            The output (V): 0 V in a power-down mode or when not present.

        Example:
            ```python
            from pingoblin_lm5176.mock import MockMCP4725

            print(round(MockMCP4725().vout(), 3))          # 3.299
            ```
        """
        if not self.present or self.pd:
            return 0.0
        return self.code * vdd / 4096.0


class MockAW9523:
    """A simulated AW9523B display driver, as fitted to the board's setpoint display.

    It answers only while its reset line (the enable pin) is high, and starts from its reset state
    each time the line rises, as the real chip does.

    Args:
        rst: The [`MockPin`][pingoblin_lm5176.mock.MockPin] used as the enable pin, or `None` for
            a driver that is never in reset.

    Attributes:
        regs (dict): Register contents.

    Example:
        ```python
        from pingoblin_lm5176.mock import MockI2C, MockAW9523, MockPin

        en = MockPin()
        i2c = MockI2C()
        i2c.devices[0x5A] = MockAW9523(rst=en)
        ```
    """

    _TENS = (0x20, 0x21, 0x22, 0x23, 0x2C, 0x2D, 0x2E)
    _UNITS = (0x24, 0x25, 0x26, 0x27, 0x28, 0x29, 0x2A)
    _GLYPHS = dict([(p, str(i)) for i, p in enumerate(DIGITS)] + [(p, ch) for ch, p in LETTERS.items()]
                   + [(0x40, "-"), (0x00, " ")])

    def __init__(self, rst=None):
        self.rst = rst
        self._was_on = None
        self.regs = {}
        self._ptr = 0
        self._reset()

    def _reset(self):
        self.regs = {0x02: 0xF0, 0x03: 0x00, 0x04: 0x00, 0x05: 0x00, 0x10: 0x23, 0x11: 0x00, 0x12: 0xFF, 0x13: 0xFF}
        for r in range(0x20, 0x30):
            self.regs[r] = 0

    @property
    def present(self):
        """`True` while the reset line is high (the chip answers)."""
        on = True if self.rst is None else bool(self.rst.level)
        if on and self._was_on is False:
            self._reset()
        self._was_on = on
        return on

    def write(self, buf):
        """Handle a write: register pointer, then data bytes."""
        if not self.present:
            raise OSError(19, "ENODEV")
        buf = bytes(buf)
        self._ptr = buf[0]
        for i, b in enumerate(buf[1:]):
            self.regs[self._ptr + i] = b

    def read(self, n):
        """Return `n` bytes from the register pointer."""
        if not self.present:
            raise OSError(19, "ENODEV")
        return bytes(self.regs.get(self._ptr + i, 0) for i in range(n))

    @property
    def powered(self):
        """`True` if the display's power switch (P0_7, GPIO mode, driven low) is on."""
        return bool(self.present and self.regs[0x12] & 0x80 and not self.regs[0x02] & 0x80)

    def text(self):
        """What the display shows, as two characters (`"  "` when dark).

        Example:
            ```python
            print(repr(i2c.devices[0x5A].text()))          # '12'
            ```
        """
        if not self.powered:
            return "  "
        out = ""
        for regs, mode_reg in ((self._TENS, 0x13), (self._UNITS, 0x12)):
            pattern = 0
            for i, r in enumerate(regs):
                if self.regs[r] and not (self.regs[mode_reg] >> i) & 1:
                    pattern |= 1 << i
            out += self._GLYPHS.get(pattern, "?")
        return out

    def current_ma(self):
        """Segment current (mA) of the lit segments, from the current range and dimming step."""
        steps = [v for r, v in self.regs.items() if 0x20 <= r <= 0x2F and v]
        if not steps:
            return 0.0
        scale = (1.0, 0.75, 0.5, 0.25)[self.regs[0x11] & 0x03]
        return max(steps) / 255.0 * 37.0 * scale


class MockI2C:
    """A simulated I²C bus with the board's DAC on it, compatible with `machine.I2C`.

    Args:
        dac: Put a [`MockMCP4725`][pingoblin_lm5176.mock.MockMCP4725] at 0x60. Pass a
            `MockMCP4725` to use your own, or `False` for an empty bus.
        error: Function from the nominal output voltage to the simulated actual one, to
            imitate part tolerances (for calibration). `None` for a board exactly at nominal.

    Attributes:
        devices (dict): Simulated chips by address.

    Example:
        ```python
        from pingoblin_lm5176.mock import MockI2C

        i2c = MockI2C()
        print([hex(a) for a in i2c.scan()])              # ['0x60']
        ```
    """

    def __init__(self, dac=True, error=None):
        self.devices = {}
        self.error = error
        if dac is True:
            self.devices[0x60] = MockMCP4725()
        elif dac:
            self.devices[0x60] = dac

    @property
    def dac(self):
        """The simulated DAC at 0x60, or `None`.

        Example:
            ```python
            from pingoblin_lm5176.mock import MockI2C

            print(MockI2C().dac.code)                    # 4095
            ```
        """
        return self.devices.get(0x60)

    def _dev(self, addr):
        d = self.devices.get(addr)
        if d is None:
            raise OSError(19, "ENODEV")
        return d

    def writeto(self, addr, buf):
        """Write to a simulated chip.

        Args:
            addr: 7-bit address.
            buf: Bytes to write.

        Returns:
            The number of bytes written.

        Raises:
            OSError: No chip answers at `addr`.
        """
        self._dev(addr).write(buf)
        return len(buf)

    def readfrom(self, addr, nbytes):
        """Read from a simulated chip.

        Args:
            addr: 7-bit address.
            nbytes: Number of bytes.

        Returns:
            The bytes read.

        Raises:
            OSError: No chip answers at `addr`.
        """
        return self._dev(addr).read(nbytes)

    def scan(self):
        """List the simulated chips that answer.

        Returns:
            7-bit addresses.
        """
        return sorted(a for a, d in self.devices.items() if getattr(d, "present", True))

    def close(self):
        """Do nothing (for compatibility with [`LinuxI2C`][pingoblin_lm5176.bus.LinuxI2C])."""

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    def output_voltage(self, en_pin, vlogic=3.3):
        """Simulated output voltage: nominal, or as changed by `error`.

        Args:
            en_pin: The [`MockPin`][pingoblin_lm5176.mock.MockPin] used as the enable pin.
            vlogic: VLOGIC (V).

        Returns:
            0 V when the enable pin is low; otherwise the voltage the DAC sets. A missing or
            powered-down DAC gives about 30.7 V, as on the real board.

        Example:
            ```python
            print("%.2f V" % i2c.output_voltage(en))          # 12.00 V
            ```
        """
        if not en_pin.level:
            return 0.0
        d = self.dac
        vdac = d.vout(vlogic) if d is not None else 0.0
        v = voltage_for_code(vdac * 4096.0 / vlogic, vlogic)
        return self.error(v) if self.error is not None else v

    channel_b = output_voltage     # earlier name, kept so that existing tests keep working


class MockPin:
    """A simulated GPIO output with the `machine.Pin` and gpiozero `on()` / `off()` methods.

    Attributes:
        level (bool): The level driven.
        history (list): Every level driven, in order.
        closed (bool): `close()` has been called.

    Example:
        ```python
        from pingoblin_lm5176.mock import MockPin

        en = MockPin()
        en.on()
        print(en.value(), en.history)                    # 1 [True]
        ```
    """

    def __init__(self):
        self.level = False
        self.history = []
        self.closed = False

    def on(self):
        """Drive high."""
        self.value(1)

    def off(self):
        """Drive low."""
        self.value(0)

    def value(self, v=None):
        """Read or drive the level, as `machine.Pin.value()`.

        Args:
            v: `None` to read; otherwise the level to drive.

        Returns:
            The level (0 or 1) when reading.
        """
        if v is None:
            return 1 if self.level else 0
        self.level = bool(v)
        self.history.append(self.level)
        return None

    def close(self):
        """Mark the pin released."""
        self.closed = True
        self.level = False
