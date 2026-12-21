"""This module exposes a high-level interface to the PinGoblin LM5176 power board.

[`PowerBoard`][pingoblin_lm5176.board.PowerBoard] is the class most programs use. It sets
the output voltage through the MCP4725 DAC, switches the output channel with the enable pin, and brings
the output channel back at its last voltage when your program restarts.

The output channel is a general-purpose 6–30 V, 5 A supply. Set the voltage your load needs,
switch the output channel on, and call
[`poll()`][pingoblin_lm5176.board.PowerBoard.poll] about once a second.

## How the setpoint works

The LM5176 regulates its feedback pin (FB) to 0.8 V. The DAC injects a current into FB
through R15, so a higher DAC voltage gives a lower output voltage:

$$
V_{OUT} = V_{REF} + R_{UP}\\left(\\frac{V_{REF}}{R_{DOWN}} + \\frac{V_{REF} - V_{DAC}}{R_{INJ}}\\right),
\\qquad V_{DAC} = \\frac{code}{4096}\\,V_{LOGIC}
$$

| Symbol | Part | Value |
|---|---|---|
| \\(V_{REF}\\) | LM5176 reference | 0.800 V (0.788–0.812 V) |
| \\(R_{UP}\\) | R12, output to FB | 100 kΩ |
| \\(R_{DOWN}\\) | R13 + R14, FB to GND | 3.3 kΩ + 150 Ω |
| \\(R_{INJ}\\) | R15, DAC to FB | 12 kΩ |
| \\(V_{LOGIC}\\) | Host 3.3 V on J3 pin 2 | 3.3 V |

DAC code 0 gives about 30.7 V and code 4095 about 3.2 V; each code step is about 6.7 mV.
The library accepts setpoints from 6.0 V to 30.0 V.
"""

import json

from .bus import ConfigError, DACNotFoundError, DACStateError, open_bus
from .mcp4725 import ADDRESS, CODE_MAX, MCP4725
from .display import BRIGHTNESS_MA, Display, address_for
from .calibration import Calibration, CalibrationError, screen
from .pins import OutputPin
from ._compat import MICROPYTHON, clamp, now_s, warn as _warn

VREF = 0.800
"""LM5176 feedback reference (V), nominal. Datasheet range 0.788–0.812 V."""
R_UP = 100000.0
"""R12, the output to FB (Ω)."""
R_DOWN = 3450.0
"""R13 + R14, FB to GND (Ω): 3.3 kΩ + 150 Ω (H48). The top of the range, DAC code 0, is
30.66 V nominal so that almost every board (99.8 %) reaches 30.0 V."""
R_INJ = 12000.0
"""R15, DAC output to FB (Ω)."""

V_MIN = 6.0
"""Lowest output setpoint the library accepts (V)."""
V_MAX = 30.0
"""Highest output setpoint the library accepts (V), nominal. With worst-case part
tolerances the output can be up to 31.7 V if the DAC fails or loses power (see the output accuracy page)."""
VLOGIC_RANGE = (3.0, 3.6)
"""Accepted `vlogic` (V). This library runs on Raspberry Pi, Pico and ESP32, whose GPIO are 3.3 V
only, so a higher setting is a wiring mistake. The board itself accepts 3.0–5.5 V: 5 V Arduino
boards use the Arduino library, see [Arduino notes](../guide/arduino.md)."""
EEPROM_INTERVAL_S = 600
"""Shortest time between two EEPROM writes (s). At 1 million write cycles this gives more
than 19 years with the setpoint changing all the time."""
CURRENT_LIMIT = (5.32, 7.20)
"""Output current limit (A), worst-case minimum and maximum. Rated 5 A continuous."""

FAULT_CODES = {"DAC_NOT_FOUND": "E1", "DAC_STATE": "E2", "EEPROM_WRITE": "A1", "SETPOINT_LIMITED": "A2"}
"""Two-character code of each fault, as listed in the user manual. Codes starting with E switch
the output channel off; codes starting with A leave it running and are shown on the display, alternating
with the setpoint."""
DISPLAY_FRAME_S = 1.0
"""How long the display shows each item when it alternates a fault code and the setpoint (s)."""

_TOL = 1e-6
_OFF_FAULTS = ("DAC_NOT_FOUND", "DAC_STATE")


def voltage_for_code(code, vlogic=3.3):
    """Output voltage that a DAC code gives, with nominal part values.

    Args:
        code: DAC code, 0 to 4095.
        vlogic: The DAC supply, which is the host's VLOGIC (V).

    Returns:
        Output voltage (V). Codes near 4095 give less than 6 V, below the range the
        library will set.

    Example:
        ```python
        from pingoblin_lm5176 import voltage_for_code

        print(round(voltage_for_code(98), 2))         # 30.0
        ```
    """
    vdac = code * vlogic / 4096.0
    return VREF + R_UP * (VREF / R_DOWN + (VREF - vdac) / R_INJ)


def code_for_voltage(volts, vlogic=3.3):
    """DAC code for an output voltage, with nominal part values.

    The code is rounded to the nearest step (about 6.7 mV), moving one step inwards at
    the ends so that it never gives a nominal voltage outside 6.0–30.0 V.

    Args:
        volts: Output voltage (V), 6.0 to 30.0.
        vlogic: The DAC supply, which is the host's VLOGIC (V).

    Returns:
        DAC code, 0 to 4095.

    Raises:
        ConfigError: `volts` is outside 6.0–30.0 V.

    Example:
        ```python
        from pingoblin_lm5176 import code_for_voltage

        print(code_for_voltage(12.0))                 # 2779
        ```
    """
    volts = float(volts)
    if not (V_MIN - _TOL <= volts <= V_MAX + _TOL):
        raise ConfigError("Output setpoint %.2f V is outside %.1f-%.1f V" % (volts, V_MIN, V_MAX))
    vdac = VREF - R_INJ * ((volts - VREF) / R_UP - VREF / R_DOWN)
    code = int(clamp(round(vdac * 4096.0 / vlogic), 0, CODE_MAX))
    while code < CODE_MAX and voltage_for_code(code, vlogic) > V_MAX + _TOL:
        code += 1
    while code > 0 and voltage_for_code(code, vlogic) < V_MIN - _TOL:
        code -= 1
    return code


def default_state_file(address=ADDRESS):
    """Where the library stores whether the output channel was on, so it can restore it at start-up.

    Each board address has its own file, so two boards on one host keep separate states.

    Args:
        address: The board's DAC address, 0x60 or 0x61.

    Returns:
        On Linux, `$XDG_STATE_HOME/pingoblin-lm5176/state.json` (normally
        `~/.local/state/pingoblin-lm5176/state.json`) for 0x60, and `state-0x61.json` in the
        same folder for 0x61. On MicroPython, `/pingoblin_lm5176.json` in flash for 0x60 and
        `/pingoblin_lm5176-0x61.json` for 0x61.

    Example:
        ```python
        from pingoblin_lm5176 import default_state_file

        print(default_state_file())    # e.g. /home/pi/.local/state/pingoblin-lm5176/state.json
        ```
    """
    suffix = "" if address == ADDRESS else "-0x%02x" % address
    if MICROPYTHON:
        return "/pingoblin_lm5176%s.json" % suffix
    import os
    base = os.environ.get("XDG_STATE_HOME") or os.path.join(os.path.expanduser("~"), ".local", "state")
    return os.path.join(base, "pingoblin-lm5176", "state%s.json" % suffix)


def _read_state(path):
    try:
        with open(path) as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _write_state(path, data):
    text = json.dumps(data)
    if MICROPYTHON:
        with open(path, "w") as f:
            f.write(text)
        return
    import os
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        f.write(text)
    os.replace(tmp, path)


class Status:
    """The board's state, as returned by [`PowerBoard.poll()`][pingoblin_lm5176.board.PowerBoard.poll].

    Attributes:
        time (float): Monotonic seconds.
        dac_ok (bool): The DAC answered and holds the setpoint at the last check.
        fault (str | None): The active fault, otherwise `None`. `"DAC_NOT_FOUND"` and
            `"DAC_STATE"` hold the output channel off; `"EEPROM_WRITE"` (the setpoint could not be
            stored for the next power-up) and `"SETPOINT_LIMITED"` (a calibrated board set
            above its highest voltage) leave it running.
        enabled (bool): The output channel has been switched on with
            [`enable()`][pingoblin_lm5176.board.PowerBoard.enable].
        output_on (bool): The enable pin is high now. `False` while a fault holds the output channel off,
            even when `enabled` is `True`.
        setpoint (float): Output setpoint (V), nominal.
        saved_setpoint (float): Setpoint stored in the DAC EEPROM (V): the output channel's
            voltage after the next power-up.
        eeprom_pending (bool): The setpoint has changed since the last EEPROM write. It
            is written when the 10-minute limit allows, or by
            [`save()`][pingoblin_lm5176.board.PowerBoard.save] or
            [`close()`][pingoblin_lm5176.board.PowerBoard.close].
        fault_code (str | None): The fault's two-character code (see
            [`FAULT_CODES`][pingoblin_lm5176.board.FAULT_CODES]), otherwise `None`.
        display_ok (bool | None): The setpoint display answered at its last update. `None`
            until the output channel has been switched on once, or if the board has no display.

    Example:
        ```python
        s = board.poll()
        print(s.output_on, "%.2f V" % s.setpoint, s.fault)    # True 12.00 V None
        ```
    """

    def __init__(self, time, dac_ok, fault, enabled, output_on, setpoint, saved_setpoint, eeprom_pending,
                 display_ok=None, fault_code=None):
        self.time = time
        self.dac_ok = dac_ok
        self.fault = fault
        self.enabled = enabled
        self.output_on = output_on
        self.setpoint = setpoint
        self.saved_setpoint = saved_setpoint
        self.eeprom_pending = eeprom_pending
        self.display_ok = display_ok
        self.fault_code = fault_code

    def to_dict(self):
        """Convert to a JSON-serialisable dictionary.

        Returns:
            The status attributes.

        Example:
            ```python
            print(board.poll().to_dict())
            # e.g. {'time': 68.478, 'dac_ok': True, 'fault': None, 'enabled': True, 'output_on': True,
            #       'setpoint': 11.99723554970562,
            #       'saved_setpoint': 11.99723554970562, 'eeprom_pending': False,
            #       'display_ok': True, 'fault_code': None}
            ```
        """
        return {"time": self.time, "dac_ok": self.dac_ok, "fault": self.fault, "enabled": self.enabled,
                "output_on": self.output_on, "setpoint": self.setpoint,
                "saved_setpoint": self.saved_setpoint, "eeprom_pending": self.eeprom_pending,
                "display_ok": self.display_ok, "fault_code": self.fault_code}

    def __repr__(self):
        return "Status(output_on=%s, setpoint=%.2f V, fault=%s)" % (self.output_on, self.setpoint, self.fault)


class PowerBoard:
    """The output channel of the PinGoblin LM5176 power board: a 6–30 V, 5 A supply set by the host.

    Creating the object checks that the DAC answers. With `restore=True`, if the output channel was
    on when your program last stopped, it is switched back on at its last voltage. Call
    [`poll()`][pingoblin_lm5176.board.PowerBoard.poll] about once a second: it checks the DAC,
    recovers from faults and writes the EEPROM when due.

    A fixed 5 V output, on boards that have one, has no control: it is on whenever the supply is connected.

    The board's two-digit display shows the output setpoint, rounded to the nearest volt,
    while the output channel is on, and is dark while it is off. While a fault that leaves the output channel
    running is active, the display alternates the fault code and the setpoint, one second
    each; call `poll()` about once a second for this. The library finds the display the first
    time the output channel is switched on and updates it on every change; nothing else is needed. A
    board without a display works the same way.

    The object is not thread-safe: use it from one thread.

    Args:
        i2c: Object with `writeto()` and `readfrom()`. Defaults to `/dev/i2c-<bus>` on
            Linux; required on MicroPython.
        en_pin: The host GPIO wired to the board's enable pin (J3 pin 5): a GPIO number or a pin object
            (see [Enable pin](pins.md)). Without it the output channel cannot be switched on.
        vlogic: The host's logic supply wired to VLOGIC (J3 pin 2), in volts. It powers the
            DAC, so it scales the setpoint. Must be 3.0–3.6 V: this library's hosts are 3.3 V.
        address: DAC I²C address: 0x60 with the ADDR jumper open (as supplied), 0x61 with it
            bridged for a second board on the same bus.
        state_file: File that records whether the output channel is on. `"auto"` uses
            [`default_state_file()`][pingoblin_lm5176.board.default_state_file]; `None`
            disables it, and with it the restore at start-up.
        restore: Switch the output channel back on at start-up if it was on when the program last
            stopped.
        eeprom_interval_s: Shortest time between EEPROM writes (s).
        bus: I²C bus number when `i2c` is not given (Linux only).
        display_brightness: Display segment current (mA), 0.5 to 5.0.
        calibration: `"auto"` uses the calibration saved in the state file, if any; a list
            of `(setting, reading)` pairs applies that calibration (see
            [`calibrate()`][pingoblin_lm5176.board.PowerBoard.calibrate]); `None` uses none.

    Raises:
        ConfigError: `vlogic` is outside 3.0–3.6 V, `en_pin` is invalid, or
            `display_brightness` is out of range.
        DACNotFoundError: The DAC did not answer. The output channel stays off.
        OSError: `i2c` was not given and `/dev/i2c-<bus>` cannot be opened.

    Attributes:
        dac (MCP4725): The low-level DAC driver.
        display (Display): The low-level display driver.
        vlogic (float): The `vlogic` setting.
        state_file (str | None): The state file in use.
        restored (bool): The output channel was switched back on at start-up.
        repaired (bool): The DAC was found in a power-down mode at start-up and was reset to
            normal mode. This should never happen; if it does, contact PinGoblin support.

    Example:
        ```python
        from pingoblin_lm5176 import PowerBoard

        board = PowerBoard(en_pin=17)       # Raspberry Pi: I2C bus 1, enable pin on GPIO17
        board.enable(12.0)                   # Output channel on at 12 V
        board.set_voltage(18.5)
        board.close()                        # Output channel off; on again at 18.5 V next start
        ```
    """

    def __init__(self, i2c=None, en_pin=None, vlogic=3.3, address=ADDRESS, state_file="auto",
                 restore=True, eeprom_interval_s=EEPROM_INTERVAL_S, bus=1, display_brightness=BRIGHTNESS_MA,
                 calibration="auto"):
        vlogic = float(vlogic)
        if not (VLOGIC_RANGE[0] <= vlogic <= VLOGIC_RANGE[1]):
            raise ConfigError("vlogic=%.2f V: connect VLOGIC (J3 pin 2) to the host's 3.3 V pin and use vlogic=3.3. "
                              "Raspberry Pi, Pico and ESP32 GPIO are 3.3 V only. For a 5 V Arduino, use the Arduino library"
                              % vlogic)
        self.vlogic = vlogic
        self.eeprom_interval_s = eeprom_interval_s
        self.state_file = default_state_file(address) if state_file == "auto" else state_file
        self.restored = False
        self.repaired = False
        self._own_bus = i2c is None
        self._closed = False
        self._en = OutputPin(en_pin) if en_pin is not None else None
        self._display_found = None
        self._display_ok = False
        self._frame = 0
        self._frame_t = 0.0
        self._cal = None
        self._limited = False
        self._state = _read_state(self.state_file) if self.state_file else {}
        try:
            if calibration == "auto":
                if self._state.get("calibration"):
                    try:
                        self._cal = Calibration(self._state["calibration"])
                    except (ConfigError, TypeError, ValueError):
                        _warn("The saved output channel calibration in %s is damaged and is not used: "
                              "calibrate again" % self.state_file)
            elif calibration is not None:
                self._cal = Calibration((voltage_for_code(code_for_voltage(x, vlogic), vlogic), y)
                                        for x, y in calibration)
            if i2c is None:
                i2c = open_bus(bus)
            self._i2c = i2c
            self.dac = MCP4725(i2c, address)
            self.display = Display(i2c, address_for(address), display_brightness)
            self._want_on = False
            self._fault = None
            self._last_save = None
            s = self.dac.read()
            if s.powered_down:
                safe = s.eeprom_code if self._code_ok(s.eeprom_code) else CODE_MAX
                s = self.dac.write_dac_eeprom(safe)
                self._last_save = now_s()
                self.repaired = True
                if s.powered_down or s.code != safe:
                    raise DACStateError("MCP4725 is stuck in a power-down mode: contact PinGoblin support")
            self._code = s.code
            self._saved_code = s.eeprom_code
            if restore and self._en is not None and self.state_file and self._state.get("enabled"):
                if self._code_ok(s.code):
                    self._switch(True)
                    self._want_on = True
                    self.restored = True
                else:
                    self._store_enabled(False)
        except BaseException:
            self._release()
            raise
        self._register_atexit()

    # ------------------------------------------------------------------ properties
    @property
    def setpoint(self):
        """Output setpoint (V), as last written to the DAC. Reads no I²C.

        With a calibration, this is the calibrated voltage of the DAC code in use; without
        one, the nominal voltage.

        Below 6 V only before the first [`set_voltage()`][pingoblin_lm5176.board.PowerBoard.set_voltage]
        on a new board, whose DAC is shipped at its lowest output.

        Example:
            ```python
            print("%.2f V" % board.setpoint)               # 12.00 V
            ```
        """
        return self._volts(self._code)

    @property
    def saved_setpoint(self):
        """Setpoint stored in the DAC EEPROM (V), nominal: the output channel's voltage after the next power-up.

        Example:
            ```python
            print("%.2f V" % board.saved_setpoint)         # 12.00 V
            ```
        """
        return self._volts(self._saved_code)

    @property
    def calibration(self):
        """The [`Calibration`][pingoblin_lm5176.calibration.Calibration] in use, or `None`.

        Example:
            ```python
            print(board.calibration)                   # None
            ```
        """
        return self._cal

    @property
    def v_max(self):
        """Highest output voltage this board can reach (V): 30.0, or lower on a calibrated
        board whose output tops out below 30 V.

        Example:
            ```python
            print("%.2f V" % board.v_max)              # 30.00 V
            ```
        """
        if self._cal is None:
            return V_MAX
        return min(V_MAX, self._cal.measured(voltage_for_code(0, self.vlogic)))

    @property
    def enabled(self):
        """`True` once [`enable()`][pingoblin_lm5176.board.PowerBoard.enable] has been called
        (or the output channel was restored at start-up), until
        [`disable()`][pingoblin_lm5176.board.PowerBoard.disable].

        Example:
            ```python
            print(board.enabled)                       # True
            ```
        """
        return self._want_on

    @property
    def output_on(self):
        """`True` while the enable pin is high. A fault holds it low even while `enabled` is `True`.

        Example:
            ```python
            print(board.output_on)                     # True
            ```
        """
        return bool(self._en is not None and self._en.level)

    @property
    def display_ok(self):
        """`True` if the setpoint display answered at its last update, `False` if it did not,
        `None` until the output channel has been switched on once or if the board has no display.

        A display that stops answering is retried by
        [`poll()`][pingoblin_lm5176.board.PowerBoard.poll]; the output channel is not affected.

        Example:
            ```python
            print(board.display_ok)                    # True
            ```
        """
        return self._display_ok if self._display_found else None

    @property
    def fault_code(self):
        """The active fault's two-character code, or `None`.

        | Code | Fault | Output channel | Display |
        |---|---|---|---|
        | `E1` | `"DAC_NOT_FOUND"` | Off | Dark |
        | `E2` | `"DAC_STATE"` | Off | Dark |
        | `A1` | `"EEPROM_WRITE"` | Keeps running | `A1` and the setpoint, alternately |
        | `A2` | `"SETPOINT_LIMITED"` | Runs at its highest voltage | `A2` and the setpoint, alternately |

        Example:
            ```python
            print(board.fault_code)                  # None
            ```
        """
        return FAULT_CODES.get(self.fault)

    @property
    def fault(self):
        """The active fault, or `None`.

        | Fault | Cause | Output channel |
        |---|---|---|
        | `"DAC_NOT_FOUND"` | The DAC does not answer: VLOGIC or I²C not connected | Held off |
        | `"DAC_STATE"` | The DAC does not hold the setpoint and rewriting it failed | Held off |
        | `"EEPROM_WRITE"` | The setpoint could not be stored for the next power-up | Keeps running |
        | `"SETPOINT_LIMITED"` | A calibrated board was set above its highest voltage, [`v_max`][pingoblin_lm5176.board.PowerBoard.v_max] | Runs at `v_max` until a lower voltage is set |

        Faults clear by themselves in [`poll()`][pingoblin_lm5176.board.PowerBoard.poll]
        once the cause has gone.

        Example:
            ```python
            print(board.fault)                       # None
            ```
        """
        return self._fault or ("SETPOINT_LIMITED" if self._limited else None)

    # ------------------------------------------------------------------ commands
    def set_voltage(self, volts, save=None):
        """Set the output voltage.

        Works whether the output channel is on or off. The DAC is read back after every write.
        The new value is stored in the DAC EEPROM straight away if the last EEPROM write
        was more than `eeprom_interval_s` ago; otherwise it is stored later by
        [`poll()`][pingoblin_lm5176.board.PowerBoard.poll],
        [`save()`][pingoblin_lm5176.board.PowerBoard.save] or
        [`close()`][pingoblin_lm5176.board.PowerBoard.close].

        Args:
            volts: Output voltage (V), 6.0 to 30.0.
            save: `True` to write the EEPROM now regardless of the interval, `False` to
                leave it for later, `None` for the interval rule.

        Returns:
            The voltage set (V): the nearest DAC step to `volts`, within 7 mV. On a
            calibrated board whose output tops out below `volts`, the output channel runs at its
            highest voltage, [`v_max`][pingoblin_lm5176.board.PowerBoard.v_max], and fault
            A2 is reported (warning, display) until a lower voltage is set.

        Raises:
            ConfigError: `volts` is outside 6.0–30.0 V.
            DACNotFoundError: The DAC did not answer. The output channel is switched off.
            DACStateError: The read-back did not match. The output channel is switched off.

        Example:
            ```python
            print("%.3f V" % board.set_voltage(24.0))    # 24.002 V
            ```
        """
        code, limited = self._code_for(volts)
        self._write_code(code)
        newly_limited = limited and not self._limited
        if limited != self._limited:
            self._limited = limited
            self._frame, self._frame_t = 0, now_s()
        self._refresh_display()
        if save is True:
            self.save()
        elif save is None:
            self._maybe_save()
        if newly_limited:
            _warn("A2: the output channel is set to %.2f V, but this board reaches %.2f V at most (calibrated): it runs "
                  "at %.2f V. Set %.2f V or less to clear this" % (float(volts), self.v_max, self.v_max, self.v_max))
        return self._volts(code)

    def calibrate(self, readings, check=True):
        """Apply and save a calibration from meter readings of the output channel.

        Take the readings at J2, with no load, after
        [`clear_calibration()`][pingoblin_lm5176.board.PowerBoard.clear_calibration], at the
        settings in [`SEQUENCE`][pingoblin_lm5176.calibration.SEQUENCE]: 8 and 29 V, then 20 and
        13 V for higher accuracy. The interactive [`calibration.run()`][pingoblin_lm5176.calibration.run]
        does all of this and asks again for any reading that is flagged.

        The readings are screened first (see [`screen()`][pingoblin_lm5176.calibration.screen]):
        a reading outside 120 % of the expected range, or a clear outlier in the leave-one-out
        test, is flagged. A flagged reading is not used: if the other readings still span at least 10 V and pass,
        the calibration is made from them and a warning names the reading left out; otherwise
        nothing changes and `CalibrationError` is raised. The present setting is re-applied
        with the new calibration.

        Args:
            readings: 2 to 6 pairs `(setting, reading)` in volts.
            check: `False` to skip the screening (for readings already screened and confirmed).

        Returns:
            The [`Calibration`][pingoblin_lm5176.calibration.Calibration].

        Raises:
            CalibrationError: The readings were rejected; the previous calibration stays in
                use. Its `flags` say which readings and why.

        Example:
            ```python
            board.clear_calibration()
            # ... set 8 V and 29 V in turn and read a meter on J2 ...
            board.calibrate([(8.0, 7.82), (29.0, 28.61)])
            ```
        """
        pts = [(voltage_for_code(code_for_voltage(x, self.vlogic), self.vlogic), float(y)) for x, y in readings]
        if check:
            flags = screen(pts, self.vlogic)
            if flags:
                left_out = set(round(f.setting, 3) for f in flags)
                rest = [p for p in pts if round(p[0], 3) not in left_out]
                ok = len(rest) >= 2 and rest[-1][0] - rest[0][0] >= 10.0 - _TOL if rest else False
                if ok:
                    rest.sort()
                    ok = rest[-1][0] - rest[0][0] >= 10.0 - _TOL and not screen(rest, self.vlogic)
                if not ok:
                    raise CalibrationError("calibration rejected, nothing changed: %s. Check that no load is "
                                           "connected and the meter is on DC volts at J2, then repeat"
                                           % "; ".join("%.2f V reading %.3f V %s" % (f.setting, f.reading, f.reason)
                                                       for f in flags), flags)
                _warn("Calibration readings not used: %s. Calibrated from the other %d"
                      % ("; ".join("%.2f V reading %.3f V %s" % (f.setting, f.reading, f.reason) for f in flags),
                         len(rest)))
                pts = rest
        cal = Calibration(pts)
        target = self.setpoint
        self._cal = cal
        self._save_state(calibration=cal.to_list())
        if V_MIN - _TOL <= target <= V_MAX + _TOL:
            self.set_voltage(target)
        return cal

    def clear_calibration(self):
        """Remove the calibration (and its saved copy): the output channel uses nominal part values again.

        The DAC code is not changed, so the output voltage does not change.

        Example:
            ```python
            board.clear_calibration()
            print(board.calibration)                   # None
            ```
        """
        self._cal = None
        self._limited = False
        self._save_state(calibration=None)

    def enable(self, volts=None):
        """Switch the output channel on, optionally setting its voltage first.

        The DAC is checked before the enable pin goes high: the output channel is never switched on with the
        DAC missing, in a power-down mode or below 6 V. The on state is recorded in the
        state file so that it is restored when your program starts again.

        Args:
            volts: Output voltage (V), 6.0 to 30.0. `None` keeps the present setpoint.

        Raises:
            ConfigError: No enable pin was given, `volts` is out of range, or no setpoint
                has been set on a new board (call
                [`set_voltage()`][pingoblin_lm5176.board.PowerBoard.set_voltage] or pass `volts`).
            DACNotFoundError: The DAC did not answer. The output channel stays off.
            DACStateError: The DAC does not hold the setpoint. The output channel stays off.

        Example:
            ```python
            board.enable(12.0)
            print(board.output_on)                     # True
            ```
        """
        if self._en is None:
            raise ConfigError("The output channel cannot be switched on: pass en_pin= the GPIO wired to J3 pin 5 (enable)")
        if volts is not None:
            self.set_voltage(volts)
        s = self._verify()
        if not self._code_ok(s.code):
            raise ConfigError("No output voltage has been set on this board: call set_voltage() first, "
                              "or enable(volts)")
        self._switch(True)
        self._want_on = True
        self._fault = None
        self._store_enabled(True)

    def disable(self):
        """Switch the output channel off and record that it is off, so it stays off at the next start.

        Example:
            ```python
            board.disable()
            print(board.output_on)                     # False
            ```
        """
        self._want_on = False
        self._switch(False)
        self._store_enabled(False)

    def poll(self):
        """Check the DAC, recover from faults, update the display and write the EEPROM when due.
        Call about once a second.

        If the DAC stops answering (for example VLOGIC is disconnected) or no longer holds
        the setpoint, the output channel is switched off at once and the fault is raised **once**.
        A single failed read is retried before it counts.
        Later calls return the status with `fault` set and do not raise again. When the
        cause has gone, the setpoint is rewritten and, if the output channel was enabled, it is
        switched back on. No action is required from the program.

        Returns:
            A [`Status`][pingoblin_lm5176.board.Status].

        Raises:
            DACNotFoundError: The DAC has just stopped answering.
            DACStateError: The DAC has just been found not holding the setpoint and
                rewriting it failed, or an EEPROM write has just failed (the output channel keeps
                running in that case).

        Example:
            ```python
            s = board.poll()
            print(s.output_on, "%.2f V" % s.setpoint)     # True 12.00 V
            ```
        """
        prev = self._fault
        try:
            s = self._read_retry()
            if s.code != self._code or s.pd != 0:
                self._write_code(self._code)
                s = self.dac.read()
        except DACNotFoundError as e:
            self._hold_off("DAC_NOT_FOUND")
            if prev != "DAC_NOT_FOUND":
                raise DACNotFoundError("E1: %s. The output channel is switched off and restarts automatically when the DAC "
                                       "responds again" % e)
            return self.status()
        except DACStateError as e:
            self._hold_off("DAC_STATE")
            if prev != "DAC_STATE":
                raise DACStateError("E2: %s. Check for another I2C device at the board's address and keep the I2C "
                                    "wires short and away from the output leads (see Troubleshooting). The output channel "
                                    "restarts automatically when the DAC holds the setpoint again" % e)
            return self.status()
        if self._want_on and self._en is not None and not self._en.level:
            self._switch(True)
        elif self.output_on and self._display_found and not self._display_ok:
            self._start_display()
        self._saved_code = s.eeprom_code
        self._fault = "EEPROM_WRITE" if prev == "EEPROM_WRITE" and self._code != self._saved_code else None
        try:
            if self._maybe_save():
                self._fault = None
        except (DACNotFoundError, DACStateError) as e:
            self._last_save = now_s()           # retry after the interval, not on every poll
            self._fault = "EEPROM_WRITE"
            if prev != "EEPROM_WRITE":
                raise DACStateError("A1: %s. The output channel keeps running at the setpoint, but may start at an older "
                                    "voltage after the next power-up; the write is retried in %d s"
                                    % (e, self.eeprom_interval_s))
        finally:
            self._tick_display(prev)
        return self.status()

    def status(self):
        """The board's state without any I²C traffic.

        Returns:
            A [`Status`][pingoblin_lm5176.board.Status] built from the library's own record.

        Example:
            ```python
            print(board.status().to_dict())
            # e.g. {'time': 68.635, 'dac_ok': True, 'fault': None, 'enabled': True, 'output_on': True,
            #       'setpoint': 11.99723554970562,
            #       'saved_setpoint': 11.99723554970562, 'eeprom_pending': False,
            #       'display_ok': True, 'fault_code': None}
            ```
        """
        return Status(now_s(), self._fault not in _OFF_FAULTS, self.fault, self._want_on, self.output_on,
                      self.setpoint, self.saved_setpoint, self._code != self._saved_code, self.display_ok,
                      self.fault_code)

    def read_dac(self):
        """Read the DAC directly.

        Returns:
            A [`DacStatus`][pingoblin_lm5176.mcp4725.DacStatus].

        Raises:
            DACNotFoundError: The DAC did not answer.

        Example:
            ```python
            print(board.read_dac())
            # DacStatus(code=2779, eeprom_code=2779, pd=0, eeprom_pd=0, ready=True, por=True)
            ```
        """
        return self.dac.read()

    def save(self):
        """Write the setpoint to the DAC EEPROM now, if it has changed.

        Called by [`close()`][pingoblin_lm5176.board.PowerBoard.close] and at program exit.
        Each call that writes uses one of the EEPROM's 1 million write cycles.

        Returns:
            `True` if the EEPROM was written, `False` if it already held the setpoint.

        Raises:
            DACNotFoundError: The DAC did not answer. The output channel is switched off.
            DACStateError: The EEPROM write did not finish or did not read back.

        Example:
            ```python
            board.set_voltage(15.0, save=False)
            print(board.save())                        # True
            ```
        """
        if self._code == self._saved_code:
            return False
        try:
            s = self.dac.write_dac_eeprom(self._code)
        except DACNotFoundError:
            self._hold_off("DAC_NOT_FOUND")
            raise
        self._last_save = now_s()
        self._saved_code = s.eeprom_code
        if s.eeprom_code != self._code or s.eeprom_pd != 0:
            raise DACStateError("MCP4725 EEPROM read back %d, expected %d" % (s.eeprom_code, self._code))
        return True

    def close(self):
        """Store the setpoint, switch the output channel off and release the enable pin and the bus.

        The output channel's on state is kept in the state file, so it is restored at its last
        voltage the next time a program creates a `PowerBoard`. Use
        [`disable()`][pingoblin_lm5176.board.PowerBoard.disable] first to keep it off. Safe
        to call more than once; called automatically at program exit on a Raspberry Pi.

        Raises:
            DACNotFoundError: The setpoint could not be stored. The enable pin and the bus are still
                released.

        Example:
            ```python
            board.close()
            ```
        """
        if self._closed:
            return
        self._closed = True
        self._unregister_atexit()
        try:
            if self._fault not in _OFF_FAULTS:
                self.save()
        finally:
            self._release()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    def __repr__(self):
        return "PowerBoard(setpoint=%.2f V, output_on=%s, fault=%s)" % (self.setpoint, self.output_on, self.fault)

    # ------------------------------------------------------------------ internals
    def _switch(self, on):
        if self._en is None:
            return
        was_on = self._en.level
        self._en.set(on)
        if not on:
            self._display_ok = False            # a low enable pin holds the display driver in reset
        elif not was_on:
            self._start_display()

    def _active_faults(self):
        return ([self._fault] if self._fault else []) + (["SETPOINT_LIMITED"] if self._limited else [])

    def _display_frames(self):
        """What the display cycles through: fault codes (str) and the setpoint (None).

        Fatal faults (output channel off) are shown on their own, in turn. Otherwise each non-fatal
        code is followed by the setpoint: A1, setpoint, A2, setpoint, ...
        """
        faults = self._active_faults()
        fatal = [FAULT_CODES[f] for f in faults if f in _OFF_FAULTS]
        if fatal:
            return fatal
        frames = []
        for f in faults:
            frames += [FAULT_CODES[f], None]
        return frames or [None]

    def _refresh_display(self):
        if not (self.output_on and self._display_found):
            return
        frames = self._display_frames()
        item = frames[self._frame % len(frames)]
        self._display_ok = self.display.show(self.setpoint) if item is None else self.display.show_code(item)

    def _tick_display(self, prev_fault):
        """Called by poll(): restart the cycle when the fault changes, otherwise advance it once a second."""
        t = now_s()
        if self._fault != prev_fault:
            self._frame, self._frame_t = 0, t
        elif len(self._display_frames()) > 1 and t - self._frame_t >= DISPLAY_FRAME_S * 0.95:
            self._frame, self._frame_t = self._frame + 1, t
        else:
            return
        self._refresh_display()

    def _start_display(self):
        """Set the display up after the enable pin rises (the driver leaves reset) and show the first item."""
        self._frame, self._frame_t = 0, now_s()
        ok = self.display.start()
        if ok:
            self._display_found = True
            self._refresh_display()
            ok = self._display_ok
        if not ok and self._display_found is None:
            self._display_found = False         # no display on this board: checked again at the next switch-on
        self._display_ok = ok

    def _store_enabled(self, on):
        self._save_state(enabled=bool(on))

    def _save_state(self, **kw):
        for k, v in kw.items():
            if v is None:
                self._state.pop(k, None)
            else:
                self._state[k] = v
        if self.state_file:
            _write_state(self.state_file, self._state)

    def _code_ok(self, code):
        """True if a DAC code gives an output voltage within 6-30 V (calibrated if there is a calibration)."""
        return V_MIN - 0.01 <= self._volts(code) <= V_MAX + 0.01

    def _volts(self, code):
        """Output voltage of a DAC code: calibrated if there is a calibration."""
        v = voltage_for_code(code, self.vlogic)
        return self._cal.measured(v) if self._cal is not None else v

    def _code_for(self, volts):
        """DAC code for a setting, and whether it was limited by the board's calibrated maximum."""
        if self._cal is None:
            return code_for_voltage(volts, self.vlogic), False
        volts = float(volts)
        if not (V_MIN - _TOL <= volts <= V_MAX + _TOL):
            raise ConfigError("Output setpoint %.2f V is outside %.1f-%.1f V" % (volts, V_MIN, V_MAX))
        top = self._volts(0)
        if volts > top + 0.005:
            return 0, True
        lo, hi = 0, CODE_MAX                    # calibrated voltage falls as the code rises
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if self._volts(mid) >= volts:
                lo = mid
            else:
                hi = mid
        code = lo if abs(self._volts(lo) - volts) <= abs(self._volts(hi) - volts) else hi
        return code, False

    def _read_retry(self):
        try:
            return self.dac.read()
        except DACNotFoundError:
            return self.dac.read()          # one retry: ignore a single disturbed transfer

    def _verify(self):
        try:
            s = self._read_retry()
        except DACNotFoundError as e:
            self._hold_off("DAC_NOT_FOUND")
            raise DACNotFoundError("E1: %s" % e)
        if s.powered_down or s.code != self._code:
            self._hold_off("DAC_STATE")
            raise DACStateError("E2: MCP4725 holds code %d (power-down %d), expected %d: output channel switched off"
                                % (s.code, s.pd, self._code))
        return s

    def _write_code(self, code):
        try:
            self.dac.write_dac(code)
            s = self.dac.read()
        except DACNotFoundError as e:
            self._hold_off("DAC_NOT_FOUND")
            raise DACNotFoundError("E1: %s" % e)
        if s.code != code or s.pd != 0:
            self._hold_off("DAC_STATE")
            raise DACStateError("E2: MCP4725 read back code %d (power-down %d) after writing %d: output channel switched off"
                                % (s.code, s.pd, code))
        self._code = code
        self._saved_code = s.eeprom_code

    def _maybe_save(self):
        if self._code == self._saved_code:
            return False
        if self._last_save is None or now_s() - self._last_save >= self.eeprom_interval_s:
            return self.save()
        return False

    def _hold_off(self, fault):
        """Drive the enable pin low and record the fault. The output channel is restored in poll() once the cause is removed."""
        self._switch(False)
        self._fault = fault

    def _release(self):
        if self._en is not None:
            self._en.close()
        if self._own_bus and getattr(self, "_i2c", None) is not None and hasattr(self._i2c, "close"):
            self._i2c.close()

    def _register_atexit(self):
        if MICROPYTHON:
            return
        import atexit
        atexit.register(self.close)

    def _unregister_atexit(self):
        if MICROPYTHON:
            return
        import atexit
        atexit.unregister(self.close)
