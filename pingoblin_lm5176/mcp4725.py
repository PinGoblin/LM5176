"""This module drives the MCP4725 12-bit DAC that sets the output voltage.

Most programs use [`PowerBoard`][pingoblin_lm5176.board.PowerBoard] instead, which converts
volts to DAC codes, checks every write and limits EEPROM wear. Use this class directly
only for low-level checks.

The MCP4725 (Microchip DS22039) has a DAC register, which sets the output now, and an
EEPROM, which the DAC loads into the register at power-up. The library uses three of its
commands:

| Command | Bytes sent | Effect |
|---|---|---|
| Write DAC register | `0x40`, D11–D4, D3–D0 << 4 | Output changes at once. Nothing is stored |
| Write DAC register and EEPROM | `0x60`, D11–D4, D3–D0 << 4 | Output changes, and the code is stored for the next power-up. Takes up to 50 ms; the chip ignores writes until it finishes |
| Read | (5 bytes returned) | Status, DAC register and EEPROM contents |

The chip's power-down modes connect its output to ground through 1 kΩ, 100 kΩ or 500 kΩ.
On this board a grounded DAC output sets the output channel to its *highest* voltage, so the
library never uses them: every write sends power-down bits `00`, and
[`DacStatus.powered_down`][pingoblin_lm5176.mcp4725.DacStatus.powered_down] flags a chip
found in a power-down mode. The library also never sends I²C general-call commands,
which would reset or wake every chip on the bus.
"""

from .bus import BusError, DACNotFoundError, DACStateError
from ._compat import sleep_ms

ADDRESS = 0x60
"""I²C address of the MCP4725A0 with the board's ADDR jumper open (as supplied)."""

ADDRESS_ALT = 0x61
"""I²C address with the ADDR jumper bridged, for a second board on the same bus."""

CODE_MAX = 4095
"""Highest 12-bit DAC code."""

CMD_WRITE_DAC = 0x40
"""Command byte: write the DAC register only (power-down bits 00)."""

CMD_WRITE_DAC_EEPROM = 0x60
"""Command byte: write the DAC register and the EEPROM (power-down bits 00)."""

EEPROM_WRITE_MS = 50
"""Longest EEPROM write time (ms), datasheet TWRITE maximum."""

EEPROM_ENDURANCE = 1000000
"""EEPROM write endurance (cycles) from the datasheet."""

PD_NAMES = ("normal", "1k to GND", "100k to GND", "500k to GND")
"""Power-down modes by their 2-bit code."""


class DacStatus:
    """The five bytes returned by an MCP4725 read, decoded.

    Args:
        data: The 5 bytes read from the chip.

    Attributes:
        ready (bool): `False` while an EEPROM write is in progress.
        por (bool): The chip's power-on-reset bit: `True` once its supply is above the
            reset threshold. Reads `False` only while VDD is too low.
        code (int): DAC register, 0 to 4095: the code the output is set to now.
        pd (int): Power-down bits of the DAC register, 0 = normal.
        eeprom_code (int): Code stored in EEPROM, loaded at power-up.
        eeprom_pd (int): Power-down bits stored in EEPROM.
        raw (bytes): The bytes as read.

    Example:
        ```python
        from pingoblin_lm5176 import MCP4725

        status = MCP4725(i2c).read()
        print(status.code, status.eeprom_code, status.ready)    # 2779 2779 True
        ```
    """

    def __init__(self, data):
        if len(data) != 5:
            raise BusError("MCP4725: expected 5 bytes, got %d" % len(data))
        b = bytes(data)
        self.raw = b
        self.ready = bool(b[0] & 0x80)
        self.por = bool(b[0] & 0x40)
        self.pd = (b[0] >> 1) & 0x03
        self.code = (b[1] << 4) | (b[2] >> 4)
        self.eeprom_pd = (b[3] >> 5) & 0x03
        self.eeprom_code = ((b[3] & 0x0F) << 8) | b[4]

    @property
    def powered_down(self):
        """`True` if the DAC register or the EEPROM holds a power-down mode.

        A powered-down output is pulled to ground, which sets the output channel to its highest
        voltage, so [`PowerBoard`][pingoblin_lm5176.board.PowerBoard] never enables
        the output channel in this state.

        Example:
            ```python
            from pingoblin_lm5176 import MCP4725

            print(MCP4725(i2c).read().powered_down)      # False
            ```
        """
        return self.pd != 0 or self.eeprom_pd != 0

    def __repr__(self):
        return "DacStatus(code=%d, eeprom_code=%d, pd=%d, eeprom_pd=%d, ready=%s, por=%s)" % (
            self.code, self.eeprom_code, self.pd, self.eeprom_pd, self.ready, self.por)


def encode(command, code):
    """Build the 3-byte write command for a DAC code.

    Args:
        command: [`CMD_WRITE_DAC`][pingoblin_lm5176.mcp4725.CMD_WRITE_DAC] or
            [`CMD_WRITE_DAC_EEPROM`][pingoblin_lm5176.mcp4725.CMD_WRITE_DAC_EEPROM].
        code: DAC code, 0 to 4095.

    Returns:
        The bytes to send. The power-down bits are always `00`.

    Raises:
        ValueError: `code` is outside 0–4095, or `command` is not one of the two above.

    Example:
        ```python
        from pingoblin_lm5176.mcp4725 import encode, CMD_WRITE_DAC

        print(encode(CMD_WRITE_DAC, 0x800).hex())        # 408000
        ```
    """
    if command not in (CMD_WRITE_DAC, CMD_WRITE_DAC_EEPROM):
        raise ValueError("unknown MCP4725 command 0x%02X" % command)
    code = int(code)
    if code < 0 or code > CODE_MAX:
        raise ValueError("DAC code %d is outside 0-%d" % (code, CODE_MAX))
    return bytes((command, (code >> 4) & 0xFF, (code << 4) & 0xF0))


class MCP4725:
    """Low-level access to the MCP4725 DAC.

    Every method raises [`DACNotFoundError`][pingoblin_lm5176.bus.DACNotFoundError] when the
    chip does not answer.

    Args:
        i2c: Bus object with `writeto()` and `readfrom()`.
        address: 7-bit address: 0x60 with the ADDR jumper open, 0x61 with it bridged.

    Example:
        ```python
        from pingoblin_lm5176 import MCP4725

        dac = MCP4725(i2c)
        print(dac.read())
        # DacStatus(code=2779, eeprom_code=2779, pd=0, eeprom_pd=0, ready=True, por=True)
        ```
    """

    def __init__(self, i2c, address=ADDRESS):
        self.i2c = i2c
        self.address = address

    def _other_answers(self):
        """True if a DAC answers at this board's other address (0x60 or 0x61)."""
        if self.address not in (ADDRESS, ADDRESS_ALT):
            return False
        try:
            self.i2c.readfrom(self.address ^ 1, 5)
            return True
        except OSError:
            return False

    def _fail(self, what, e):
        if self._other_answers():
            raise DACNotFoundError(
                "MCP4725 setpoint DAC did not answer at 0x%02X during %s, but a DAC answers at 0x%02X: the "
                "board's ADDR jumper does not match the address in the program. Leave the ADDR jumper (JP1, on the "
                "front of the board) open for 0x60 or bridge it for 0x61, or pass address=0x%02X"
                % (self.address, what, self.address ^ 1, self.address ^ 1))
        raise DACNotFoundError(
            "MCP4725 setpoint DAC (0x%02X) did not answer during %s (%s): check that VLOGIC (J3 pin 2) is "
            "connected to the host's 3.3 V and that SDA and SCL (J3 pins 3 and 4) are wired"
            % (self.address, what, e))

    def read(self):
        """Read the status, DAC register and EEPROM.

        Returns:
            A [`DacStatus`][pingoblin_lm5176.mcp4725.DacStatus].

        Raises:
            DACNotFoundError: The chip did not answer.

        Example:
            ```python
            s = dac.read()
            print(s.code, s.eeprom_code)                   # 2779 2779
            ```
        """
        try:
            data = self.i2c.readfrom(self.address, 5)
        except OSError as e:
            self._fail("a read", e)
        return DacStatus(data)

    def present(self):
        """Check that the chip answers.

        Returns:
            `True` if a read succeeds.

        Example:
            ```python
            print(dac.present())                           # True
            ```
        """
        try:
            self.i2c.readfrom(self.address, 5)
            return True
        except OSError:
            return False

    def write_dac(self, code):
        """Set the DAC register. The output changes at once; the EEPROM is not touched.

        Args:
            code: DAC code, 0 to 4095.

        Raises:
            DACNotFoundError: The chip did not answer.
            ValueError: `code` is out of range.

        Example:
            ```python
            dac.write_dac(3000)
            ```
        """
        buf = encode(CMD_WRITE_DAC, code)
        try:
            self.i2c.writeto(self.address, buf)
        except OSError as e:
            self._fail("a DAC write", e)

    def write_dac_eeprom(self, code, wait=True):
        """Set the DAC register and store the code in EEPROM for the next power-up.

        The chip ignores further writes until the EEPROM write finishes (up to 50 ms).
        EEPROM endurance is 1 million writes, so do not call this in a fast loop:
        [`PowerBoard`][pingoblin_lm5176.board.PowerBoard] limits it to once every 10 minutes.

        Args:
            code: DAC code, 0 to 4095.
            wait: Wait until the write has finished (see
                [`wait_ready()`][pingoblin_lm5176.mcp4725.MCP4725.wait_ready]).

        Raises:
            DACNotFoundError: The chip did not answer.
            DACStateError: `wait` is set and the write did not finish within 100 ms.
            ValueError: `code` is out of range.

        Example:
            ```python
            dac.write_dac_eeprom(3000)
            print(dac.read().eeprom_code)                  # 3000
            ```
        """
        buf = encode(CMD_WRITE_DAC_EEPROM, code)
        try:
            self.i2c.writeto(self.address, buf)
        except OSError as e:
            self._fail("an EEPROM write", e)
        if wait:
            return self.wait_ready()
        return None

    def wait_ready(self, timeout_ms=100):
        """Wait for an EEPROM write to finish.

        Args:
            timeout_ms: Longest wait (ms). The datasheet maximum is 50 ms.

        Returns:
            The [`DacStatus`][pingoblin_lm5176.mcp4725.DacStatus] read once the chip is ready.

        Raises:
            DACNotFoundError: The chip stopped answering.
            DACStateError: Still busy after `timeout_ms`.

        Example:
            ```python
            print(dac.wait_ready().ready)                  # True
            ```
        """
        waited = 0
        while True:
            s = self.read()
            if s.ready:
                return s
            if waited >= timeout_ms:
                raise DACStateError("MCP4725 EEPROM write did not finish within %d ms" % timeout_ms)
            sleep_ms(5)
            waited += 5
