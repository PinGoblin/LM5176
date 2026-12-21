"""This module drives the board's two-digit display, which shows the output setpoint.

Most programs never use this module directly:
[`PowerBoard`][pingoblin_lm5176.board.PowerBoard] finds the display and keeps it showing
the setpoint, rounded to the nearest volt, whenever the output channel is on. While a fault that
leaves the output channel running is active, the display alternates its two-character fault code
(a letter then a digit, for example `A1`) with the setpoint, one second each.

The display is driven by an AW9523B LED driver (Awinic). Each segment has its own
constant-current output, so there is no multiplexing and no flicker. The driver is held
in reset while the enable pin is low, so the display is dark whenever the output channel is off, including
when the program stops. Each time the output channel is switched on the driver starts from its
reset state and the library sets it up again.

| Item | Value |
|---|---|
| I²C address | 0x5A with the ADDR jumper open, 0x5B with it bridged |
| Tens digit (left) | Segments a–g on outputs P1_0–P1_6 |
| Units digit (right) | Segments a–g on outputs P0_0–P0_6 |
| Display power switch | Output P0_7 (low = on) |
| Segment current | 1.5 mA by default, 0.5–5.0 mA |
"""

from .bus import ConfigError

ADDRESS = 0x5A
"""I²C address of the display driver with the ADDR jumper open (as supplied)."""

ADDRESS_ALT = 0x5B
"""I²C address with the ADDR jumper bridged, for a second board on the same bus."""

CHIP_ID = 0x23
"""Value of the AW9523B ID register (0x10)."""

BRIGHTNESS_MA = 1.5
"""Default segment current (mA)."""

BRIGHTNESS_RANGE = (0.5, 5.0)
"""Accepted segment current (mA)."""

FULL_SCALE_MA = 37.0 / 4.0
"""Segment current at dimming step 255 with the current range set to a quarter (mA)."""

REG_OUTPUT_P0 = 0x02
REG_ID = 0x10
REG_GCR = 0x11
REG_MODE_P0 = 0x12
REG_MODE_P1 = 0x13

# Dimming register of each output: P1_0-P1_3 = 0x20-0x23, P0_0-P0_7 = 0x24-0x2B, P1_4-P1_7 = 0x2C-0x2F.
_TENS = (0x20, 0x21, 0x22, 0x23, 0x2C, 0x2D, 0x2E)     # segments a-g, outputs P1_0-P1_6
_UNITS = (0x24, 0x25, 0x26, 0x27, 0x28, 0x29, 0x2A)    # segments a-g, outputs P0_0-P0_6

DIGITS = (0x3F, 0x06, 0x5B, 0x4F, 0x66, 0x6D, 0x7D, 0x07, 0x7F, 0x6F)
"""Segments lit for 0–9: bit 0 = a … bit 6 = g."""

LETTERS = {"A": 0x77, "B": 0x7C, "C": 0x39, "D": 0x5E, "E": 0x79, "F": 0x71, "G": 0x3D, "H": 0x76,
           "J": 0x1E, "L": 0x38, "N": 0x54, "O": 0x5C, "P": 0x73, "R": 0x50, "T": 0x78, "U": 0x3E,
           "Y": 0x6E}
"""Segments lit for the letters a 7-segment digit can show (as A b C d E F G H J L n o P r t U y).
I, K, M, Q, S, V, W, X and Z cannot be told apart from digits or are not shown."""


def segments_for_code(code):
    """The segment patterns for a two-character fault code: a letter then a digit.

    Args:
        code: For example `"A1"`.

    Returns:
        `(first, second)`, each a 7-bit pattern (bit 0 = segment a).

    Raises:
        ConfigError: `code` is not a showable letter followed by a digit.

    Example:
        ```python
        from pingoblin_lm5176.display import segments_for_code

        print(segments_for_code("A1"))               # (119, 6)
        ```
    """
    code = str(code).upper()
    if len(code) != 2 or code[0] not in LETTERS or not code[1].isdigit():
        raise ConfigError("fault code %r must be a letter (%s) followed by a digit"
                          % (code, " ".join(sorted(LETTERS))))
    return LETTERS[code[0]], DIGITS[int(code[1])]


def address_for(dac_address):
    """The display driver's address on the board whose DAC is at `dac_address`.

    Args:
        dac_address: 0x60 or 0x61.

    Returns:
        0x5A or 0x5B.

    Example:
        ```python
        from pingoblin_lm5176.display import address_for

        print(hex(address_for(0x61)))                # 0x5b
        ```
    """
    return ADDRESS + (dac_address & 1)


def segments_for(volts):
    """The segment patterns that show a voltage rounded to the nearest volt.

    Args:
        volts: The voltage, or `None` for a blank display.

    Returns:
        `(tens, units)`, each a 7-bit pattern (bit 0 = segment a). The tens digit is blank
        below 10 V. Values outside 0–99 V show `--`.

    Example:
        ```python
        from pingoblin_lm5176.display import segments_for

        print(segments_for(23.6))                    # (91, 102): "24"
        ```
    """
    if volts is None:
        return 0, 0
    n = int(volts + 0.5)
    if not 0 <= n <= 99:
        return 0x40, 0x40
    return (DIGITS[n // 10] if n >= 10 else 0), DIGITS[n % 10]


class Display:
    """The board's two-digit setpoint display.

    Args:
        i2c: Bus object with `writeto()` and `readfrom()`.
        address: 0x5A or 0x5B.
        brightness: Segment current (mA), 0.5 to 5.0.

    Raises:
        ConfigError: `brightness` is out of range.

    Attributes:
        address (int): I²C address.
        brightness (float): Segment current (mA).

    Example:
        ```python
        from pingoblin_lm5176.display import Display

        d = Display(i2c)
        if d.start():                                 # The output channel must be on
            d.show(12.0)
        ```
    """

    def __init__(self, i2c, address=ADDRESS, brightness=BRIGHTNESS_MA):
        self.i2c = i2c
        self.address = address
        self.brightness = brightness
        self._step = 0
        self.set_brightness(brightness)

    def set_brightness(self, ma):
        """Set the segment current used by the next [`show()`][pingoblin_lm5176.display.Display.show].

        Args:
            ma: Segment current (mA), 0.5 to 5.0.

        Raises:
            ConfigError: `ma` is out of range.
        """
        ma = float(ma)
        if not BRIGHTNESS_RANGE[0] <= ma <= BRIGHTNESS_RANGE[1]:
            raise ConfigError("display brightness %.2f mA is outside %.1f-%.1f mA" % (ma, BRIGHTNESS_RANGE[0],
                                                                                     BRIGHTNESS_RANGE[1]))
        self.brightness = ma
        self._step = max(1, min(255, int(ma / FULL_SCALE_MA * 255 + 0.5)))

    def _write(self, reg, *values):
        self.i2c.writeto(self.address, bytes((reg,) + values))

    def present(self):
        """Check that the display driver answers with the right ID.

        The driver answers only while the output channel is on (the enable pin high).

        Returns:
            `True` if it answers.
        """
        try:
            self.i2c.writeto(self.address, bytes((REG_ID,)))
            return bytes(self.i2c.readfrom(self.address, 1))[0] == CHIP_ID
        except OSError:
            return False

    def start(self):
        """Set the driver up after it leaves reset, with every segment off.

        Puts the 14 segment outputs in constant-current mode at zero current, sets the
        current range, then switches the display's power on. Called by
        [`PowerBoard`][pingoblin_lm5176.board.PowerBoard] each time the output channel is switched on.

        Returns:
            `True` if the driver answered; `False` if there is no display or the output channel is off.
        """
        if not self.present():
            return False
        try:
            self._write(REG_MODE_P0, 0x80)            # P0_0-P0_6 LED mode, P0_7 GPIO
            self._write(REG_MODE_P1, 0x00)            # P1_0-P1_7 LED mode
            self._write(REG_GCR, 0x03)                # current range IMAX/4, P0 open-drain
            for reg in _TENS + _UNITS + (0x2F,):
                self._write(reg, 0)
            self._write(REG_OUTPUT_P0, 0x00)          # P0_7 low: display power on
            return True
        except OSError:
            return False

    def show(self, volts):
        """Show a voltage rounded to the nearest volt.

        Args:
            volts: The voltage, or `None` to blank the display.

        Returns:
            `True` if the driver answered.
        """
        return self._show(*segments_for(volts))

    def show_code(self, code):
        """Show a two-character fault code, for example `"A1"`.

        Args:
            code: A letter followed by a digit.

        Returns:
            `True` if the driver answered.

        Raises:
            ConfigError: `code` cannot be shown.
        """
        return self._show(*segments_for_code(code))

    def _show(self, tens, units):
        try:
            for i in range(7):
                self._write(_TENS[i], self._step if tens & (1 << i) else 0)
                self._write(_UNITS[i], self._step if units & (1 << i) else 0)
            return True
        except OSError:
            return False
