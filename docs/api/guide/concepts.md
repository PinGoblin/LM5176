# Programming concepts

Both libraries work the same way. The examples show Python first and Arduino second; MicroPython
uses the Python code with an I²C object (see [MicroPython notes](micropython.md)).

| Task | Python and MicroPython | Arduino |
|---|---|---|
| Create | `board = PowerBoard(en_pin=17)` | `LM5176PowerBoard board(7, 5.0);` then `board.begin();` |
| Set the voltage | `board.set_voltage(24.0)` | `board.setVoltage(24.0);` |
| Switch on | `board.enable()` or `board.enable(24.0)` | `board.enable();` or `board.enable(24.0);` |
| Switch off | `board.disable()` | `board.disable();` |
| Check and recover | `board.poll()` | `board.poll();` |
| Store the voltage now | `board.save()` | `board.save();` |
| Read the setpoint | `board.setpoint` | `board.setpoint()` |
| Active fault | `board.fault` | `board.fault()` |
| Fault code (`E1`, `A1` …) | `board.fault_code` | `board.faultCode()` |
| Calibrate | `python3 -m pingoblin_lm5176.calibration`, or `board.calibrate([(8, r1), (29, r2), (20, r3)])` | Calibrate example, then `board.setCalibration(settings, readings, n);` |
| Display brightness | `PowerBoard(..., display_brightness=1.5)` | `board.setDisplayBrightness(1.5);` |
| Display answering | `board.display_ok` | `board.displayOk()` |
| Release at exit | `board.close()` | Not needed |

## Setpoint

The output voltage is set by the MCP4725 DAC, which injects a current into the LM5176's feedback
pin. The library converts volts to a DAC code using the nominal component values, writes it and
reads it back. It accepts 6.0 V to 30.0 V; anything else is refused and changes nothing. Each DAC
step is about 6.7 mV with 3.3 V logic and 10 mV with 5 V logic.

The DAC is powered from VLOGIC, so the setpoint scales with it: tell the library the voltage on
VLOGIC (`vlogic`, default 3.3 V in Python; the second constructor argument in Arduino). The setpoint
is nominal: the real voltage also depends on part tolerances. See output accuracy ([1 Channel](../../guide-1ch/accuracy.md), [2 Channel](../../guide/accuracy.md)).

Set the output channel to the voltage your load needs. It can be changed at any time, with the output channel on or off.

=== "Python"

    ```python
    board.set_voltage(24.0)          # returns the nominal voltage set, 24.002 V
    ```

=== "Arduino"

    ```cpp
    if (!board.setVoltage(24.0)) Serial.println(board.lastErrorMessage());
    ```

## Calibration

Calibration replaces the nominal conversion with one fitted to meter readings of this board's
output: a straight line through 2 readings, a least-squares quadratic through 3 to 6. The
library then chooses the DAC code whose calibrated voltage is nearest the setting, and `setpoint`
reports that calibrated voltage. The customer procedure is
Calibrating the output channel ([1 Channel](../../guide-1ch/calibration.md), [2 Channel](../../guide/calibration.md)).

| | Python and MicroPython | Arduino |
|---|---|---|
| Take the readings | `calibration.run(board)` (interactive), or set each voltage with the calibration cleared and read a meter on J2 | The Calibrate example |
| Apply | `board.calibrate(readings)`: a list of `(setting, reading)` pairs | `board.setCalibration(settings, readings, n);` after `begin()` |
| Stored | In the state file, per DAC address; used automatically by `PowerBoard()` | In the sketch |
| Remove | `board.clear_calibration()` | `board.clearCalibration();` |
| Highest voltage | `board.v_max` | `board.maxVoltage()` |

Readings are taken in the order 8, 29, 20 and 13 V
([`SEQUENCE`][pingoblin_lm5176.calibration.SEQUENCE]): the first two always, the others as the
customer chooses to add them (up to 6 readings, at any settings at least 3 V apart). A straight
line is fitted through 2 readings and a least-squares quadratic through 3 or more, so extra
readings average out meter error rather than chasing it.

A reading is asked for again only if [`screen()`][pingoblin_lm5176.calibration.screen] (Arduino:
`screenCalibration()`) flags it:

| Check | Flags a reading when | With |
|---|---|---|
| a. Expected range | It is outside 120 % of the expected range at its setting ([`expected_range()`][pingoblin_lm5176.calibration.expected_range]; Arduino: `expectedRange()`), the range in the accuracy table ([1 Channel](../../guide-1ch/accuracy.md), [2 Channel](../../guide/accuracy.md)) | Any number of readings |
| b. Leave one out | With each reading dropped in turn and a line fitted through the others ([`leave_one_out()`][pingoblin_lm5176.calibration.leave_one_out]): its % error from the line exceeds the limit, and the others fit together (slope within the range a board can have, % slope error from the uncalibrated 1.000 V/V reported, R² no lower than a real board's) clearly better than without any other reading | 3 or more readings |

The leave-one-out limit is 0.5 × (the DAC's non-linearity limit, 14.5 steps, plus 0.03 V of meter
counts) × (1 + the sum of the line's weights at the dropped setting): above every one of 8,000
simulated boards. When the test cannot tell which reading is wrong (usually with 3), every reading
over the limit is flagged.

A flagged reading is not used. The interactive routine and the Arduino Calibrate example set each
flagged voltage again and ask for the reading again: a repeat that matches the first (within
0.03 V + 0.1 %) confirms it, and a confirmed reading is used. `calibrate()` (Arduino:
`setCalibration()`) leaves out flagged readings and calibrates from the rest if they still span
10 V, with a warning; otherwise it raises `CalibrationError` (Arduino: returns `false`) and
nothing changes.

Simulated on 2,000 boards with a ±(0.1 % + 2 digits) meter, a good
reading was asked for again in 0.1 % of calibrations or fewer. One wrong reading is flagged as
follows (in brackets: identified on its own):

| Wrong by | 2 readings | 3 readings | 4 readings | 5 readings |
|---|---|---|---|---|
| 0.2 V | 0 % | 47 % | 70 % (64 %) | 84 % (82 %) |
| 0.3 V | 1 % | 82 % | 96 % (91 %) | 100 % (98 %) |
| 0.5 V | 7 % | 100 % | 100 % (99 %) | 100 % (100 %) |
| 1.0 V | 79 % | 100 % (87 %) | 100 % (100 %) | 100 % (100 %) |

With 2 readings only the expected-range check applies, because there is nothing to compare a
reading with: smaller errors cannot be told apart from the board's own tolerance.

## Switching the output channel

`enable()` drives the enable pin high after checking that the DAC answers and holds a setpoint between 6 V
and 30 V. `disable()` drives it low. The voltage can be changed while the output channel is on.

A new board has no stored setpoint: pass a voltage to the first `enable()`, or call `set_voltage()`
(`setVoltage()`) first.

## Setpoint display

The libraries keep the board's two-digit display showing the setpoint, rounded to the nearest volt,
whenever the output channel is on; your program needs no display code. The display driver is held in reset
while the enable pin is low, so the display is dark whenever the output channel is off, including when the program
stops. Each time the output channel is switched on, the library sets the driver up again and shows the
setpoint, and it updates the display on every change of setpoint.

A display that stops answering never affects the output channel: `display_ok` (`displayOk()`) becomes
false, and `poll()` sets the display up again when it answers. A board without a display works
the same way.

Brightness is 0.5–5.0 mA per segment (default 1.5 mA). The display draws its current from VLOGIC:
up to 22 mA at the default with `88` shown.

## Polling

Call `poll()` about once a second. It:

1. reads the DAC and rewrites the setpoint if the DAC has lost it;
2. switches the output channel off if the DAC stops responding, and back on when it responds again;
3. updates the display: alternates a non-fatal fault code with the setpoint, one second each, and
   sets the display up again if it stopped answering;
4. writes the setpoint to the DAC EEPROM when due.

Python returns a [`Status`][pingoblin_lm5176.board.Status]; Arduino returns the active fault.

## Start-up

The DAC loads its stored setpoint from EEPROM at power-up, so the output channel always comes back at its
last stored voltage. Whether it comes back **on** depends on the host:

| Host | At start-up |
|---|---|
| Raspberry Pi, MicroPython | Creating a [`PowerBoard`][pingoblin_lm5176.board.PowerBoard] switches the output channel back on if it was on when the previous program stopped. The on/off state is kept in a file, one per board address: `~/.local/state/pingoblin-lm5176/state.json` on Linux (`/root/...` when run as root; `state-0x61.json` for a board at 0x61), `/pingoblin_lm5176.json` on MicroPython (`/pingoblin_lm5176-0x61.json` for 0x61). Pass `state_file=None` or `restore=False` to turn this off. `disable()` records "off" |
| Arduino | The sketch runs from `setup()` after every power-up and reset, so it calls `enable()` itself |

The output channel is off while no program is running, because the enable pin is only driven by a running program and
has a pull-down on the board.

## EEPROM writes

The DAC EEPROM lasts about 1 million writes. The libraries write it the first time the setpoint
changes after start-up, then at most once every 10 minutes, and when `save()` is called (and, in
Python, at `close()` and program exit). At this rate, continuous setpoint changes use fewer than
1 million writes in 19 years.

## Faults

Each fault is reported once, stating the cause and the corrective action: Python raises an
exception, and Arduino prints the message to the stream set with `setErrorStream()`. The fault
clears automatically in `poll()` once the cause is removed, so the program continues to work
without recovery code.

| Code | Fault | Python exception | Arduino value | Cause | Output channel |
|---|---|---|---|---|---|
| `E1` | `DAC_NOT_FOUND` | [`DACNotFoundError`][pingoblin_lm5176.bus.DACNotFoundError] | `LM5176_DAC_NOT_FOUND` | VLOGIC, SDA or SCL not connected | Switched off; restored automatically when the DAC responds |
| `E2` | `DAC_STATE` | [`DACStateError`][pingoblin_lm5176.bus.DACStateError] | `LM5176_DAC_STATE` | The DAC does not hold the setpoint and could not be rewritten | Switched off; restored automatically once the DAC holds the setpoint |
| `A1` | `EEPROM_WRITE` | [`DACStateError`][pingoblin_lm5176.bus.DACStateError] | `LM5176_EEPROM_WRITE` | The setpoint could not be stored for the next power-up | Keeps running; retried every 10 minutes |
| `A2` | `SETPOINT_LIMITED` | Warning (`RuntimeWarning`; printed on MicroPython) | `LM5176_SETPOINT_LIMITED` | A calibrated board was set above its highest voltage | Runs at its highest voltage; clears when a lower voltage is set |
| — | Configuration | [`ConfigError`][pingoblin_lm5176.bus.ConfigError] | `LM5176_CONFIG` | A setpoint outside 6–30 V, a `vlogic` outside its range, a display brightness outside 0.5–5.0 mA, no enable pin, no setpoint on a new board, or calibration readings that were rejected | Unchanged |

Codes are a letter and a digit. Codes starting with **E** switch the output channel off; the display is then
dark, because it is switched off with the output channel. Codes starting with **A** leave the output channel running,
and the display alternates the code with the setpoint, one second each. Several **A** faults are
shown in turn, each followed by the setpoint. See Fault codes ([1 Channel](../../guide-1ch/leds.md#fault-codes), [2 Channel](../../guide/leds.md#fault-codes)) in
the user guide.

The output channel is switched off when the DAC is lost because, without VLOGIC, the DAC output is 0 V,
which sets the output channel to its highest voltage, about 30–31 V.
