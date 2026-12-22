# Arduino: LM5176PowerBoard

The Arduino library `PinGoblin_LM5176` (`#include <PinGoblin_LM5176.h>`). For how the functions fit
together, see [Programming concepts](../guide/concepts.md); for installation, see
Installing the software ([1 Channel](../../guide-1ch/installation.md), [2 Channel](../../guide/installation.md)).

## `LM5176PowerBoard(int enPin, float vlogic, TwoWire &wire = Wire, uint8_t address = 0x60)`

| Argument | Meaning |
|---|---|
| `enPin` | The host pin wired to the board's enable pin (J3 pin 5). `-1` if not wired: the output channel then cannot be switched on |
| `vlogic` | The voltage on VLOGIC (J3 pin 2), 3.0–5.5 V: `5.0` on a 5 V Arduino, `3.3` on a 3.3 V board |
| `wire` | The I²C bus. Default `Wire` |
| `address` | DAC address: `0x60` with the ADDR jumper open (as supplied), `0x61` with it bridged. The display is at `0x5A` or `0x5B` to match |

## Functions

| Function | Returns | Description |
|---|---|---|
| `begin(bool startWire = true)` | `bool` | Drives the enable pin low, starts `Wire` and checks the DAC. Pass `false` if your sketch has already started `Wire` itself, for example with custom pins on an ESP32. Called automatically on first use if the sketch does not call it |
| `setVoltage(float volts, LM5176Save save = LM5176_SAVE_AUTO)` | `bool` | Sets the output channel to 6.0–30.0 V, with the output channel on or off. `false` if the value is out of range (nothing changes) or on a fault |
| `enable()` / `enable(float volts)` | `bool` | Switches the output channel on, optionally setting the voltage first. The output channel is switched on only if the DAC answers and holds a setpoint of 6–30 V |
| `disable()` | — | Switches the output channel off |
| `poll()` | `LM5176Fault` | Checks the DAC, recovers from faults, updates the display and writes the EEPROM when due. Call about once a second |
| `save()` | `bool` | Stores the setpoint in the DAC's EEPROM now, if it has changed. `true` if a write was made |
| `readDac(LM5176DacStatus &out)` | `bool` | Reads the DAC directly |
| `setpoint()` | `float` | Setpoint (V) as last written to the DAC: the calibrated value on a calibrated board, otherwise nominal |
| `savedSetpoint()` | `float` | Setpoint stored in the EEPROM (V): the output channel's voltage after the next power-up |
| `enabled()` | `bool` | `true` after `enable()`, until `disable()` |
| `outputOn()` | `bool` | `true` while the enable pin is high. A fault holds it low even while `enabled()` is `true` |
| `eepromPending()` | `bool` | The setpoint has changed since the last EEPROM write |
| `fault()` | `LM5176Fault` | The active fault |
| `faultCode()` | text | The active fault's code (`"E1"`, `"E2"`, `"A1"`, `"A2"`), or `nullptr` when there is none. `faultCodeOf(fault)` (static) gives the code of any fault |
| `lastError()` | `LM5176Fault` | The result of the last call that failed, including `LM5176_CONFIG` |
| `lastErrorMessage()` | text | The cause and action for the last error, for `Serial.println()` |
| `setErrorStream(Print *out)` | — | Prints each new fault once, with its cause and action, to `out` (for example `&Serial`) |
| `setDisplayBrightness(float mA)` | `bool` | Display segment current, 0.5–5.0 mA (default 1.5). `false` (`LM5176_CONFIG`) if out of range |
| `displayOk()` | `bool` | The setpoint display answered at its last update. `false` while the output channel is off, before it is first switched on, or on a board without a display |
| `setCalibration(const float settings[], const float readings[], uint8_t n, uint8_t confirmed = 0)` | `bool` | Corrects the output channel from `n` (2–6) meter readings at J2: 8 and 29 V, then 20 and 13 V or any others. A line through 2 readings, a least-squares quadratic through 3 or more. Flagged readings are left out if the others still span 10 V. The Calibrate example takes the readings, asks again for any that are flagged, and prints the line to paste into `setup()`, after `begin()`. `false` (`LM5176_CONFIG`) if the readings are rejected; the previous calibration stays |
| `screenCalibration(settings, readings, n, confirmed = 0)` | `uint8_t` | Checks readings without applying them: one bit per reading to take again (bit 0 = `settings[0]`): (a) outside 120 % of the expected range, or (b) with 3 or more readings, a clear outlier in the leave-one-out test. Readings whose bit is set in `confirmed` (read again with the same result) are never flagged |
| `expectedRange(setting, &average, &low, &high)` | — | The expected output voltage at a setting on an uncalibrated board, as in the accuracy table |
| `calibrationFlags()` | `uint8_t` | The readings flagged by the last `setCalibration()`, one bit each |
| `clearCalibration()` | — | Removes the calibration. The output does not change |
| `calibrated()` | `bool` | A calibration is in use |
| `maxVoltage()` | `float` | Highest output voltage (V): 30.0, or lower on a calibrated board that tops out below 30 V |
| `codeForVoltage(volts, vlogic)` / `voltageForCode(code, vlogic)` | | Conversions between volts and DAC codes (static) |

## Save options

| Value | The new setpoint is stored in EEPROM |
|---|---|
| `LM5176_SAVE_AUTO` | Now, if the last EEPROM write was at least 10 minutes ago; otherwise later, by `poll()` |
| `LM5176_SAVE_NOW` | Now. Each write uses one of the EEPROM's 1 million write cycles |
| `LM5176_SAVE_LATER` | Later, by `poll()` or `save()` |

## Faults

| Fault | Code | Cause | Output channel |
|---|---|---|---|
| `LM5176_OK` | — | No fault | — |
| `LM5176_DAC_NOT_FOUND` | `E1` | The DAC does not answer: VLOGIC, SDA or SCL not connected | Held off; restored automatically when the DAC answers |
| `LM5176_DAC_STATE` | `E2` | The DAC does not hold the setpoint and rewriting it failed | Held off; restored automatically |
| `LM5176_EEPROM_WRITE` | `A1` | The setpoint could not be stored for the next power-up | Keeps running; the write is retried after 10 minutes. The display alternates `A1` and the setpoint |
| `LM5176_SETPOINT_LIMITED` | `A2` | A calibrated board was set above its highest voltage | Runs at its highest voltage, `maxVoltage()`. The display alternates `A2` and the setpoint. Clears when a lower voltage is set |
| `LM5176_CONFIG` | — | A value the library cannot use: a setpoint outside 6–30 V, `vlogic` outside its range, a display brightness outside 0.5–5.0 mA, no enable pin, no setpoint on a new board, or calibration readings that were rejected | Unchanged |

Each fault is printed once to the error stream. When the cause has gone, `poll()` restores the
setpoint and switches the output channel back on if it was enabled; the sketch needs no recovery code.
