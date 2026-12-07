# LEDs and display

| LED | Colour | On | Off |
|---|---|---|---|
| D2 (5V) | Green | 5 V is present on J4 pin 2: normally Channel A, with the adapter connected. It also lights if the host's own supply feeds J4 pin 2 | No adapter (and no host supply on J4 pin 2), centre-negative adapter, or the fuse has opened |
| D3 (CH B) | Green | Channel B has voltage on it. Brighter at higher voltages | Channel B is off |

D3 is lit by the output voltage itself, so it is dim at 6 V and bright at 30 V. If D3 flashes repeatedly
with a load connected, Channel B is restarting after a short circuit or overload: see
[Troubleshooting](troubleshooting.md).

## Setpoint display

The two-digit display, marked "ChB Voltage Setpoint", shows the voltage Channel B is set to,
rounded to the nearest volt: for example `24` for 23.7 V, or ` 6` for 6.0 V.

| Display | Meaning |
|---|---|
| Shows a number | Channel B is switched on at that setting |
| Dark | Channel B is off |

The display shows the setting, and D3 shows that the voltage is present. If the display shows a
number but D3 is off, Channel B is switched on but has no output: check the adapter and the load
(see [Troubleshooting](troubleshooting.md)).

## Fault codes

Faults have a two-character code: a letter followed by a digit. The libraries report the code with
each fault message, and the display shows it.

| Code | Fault | Channel B | Display | What to do |
|---|---|---|---|---|
| E1 | The setpoint DAC is not answering | Switched off | Dark | Check VLOGIC (J3 pin 2) and SDA/SCL (J3 pins 3 and 4). Channel B switches back on by itself once the DAC answers |
| E2 | The setpoint DAC does not hold the setting | Switched off | Dark | Channel B switches back on by itself once the DAC holds the setting. If the fault persists, see [Troubleshooting](troubleshooting.md), then contact PinGoblin support |
| A1 | The setting could not be stored for the next power-up | Keeps running | `A1` and the setting, alternately | None needed: the library retries every 10 minutes. Until it succeeds, Channel B may start at an older setting after a power cut |
| A2 | The setting is above this board's highest voltage (calibrated boards only) | Runs at its highest voltage, just below 30 V | `A2` and the setting, alternately | Set a lower voltage, for example 29.5 V. See [Calibrating Channel B](calibration.md) |

- **Codes starting with E** switch Channel B off. The display is switched off with Channel B, so it
  is dark; D3 is also off. The code is in the library's fault message.
- **Codes starting with A** leave Channel B running. The display shows the code for one second,
  then the setting for one second, and repeats. If more than one A fault is active, each code is
  shown in turn, followed by the setting.
- Every fault clears by itself once the cause has gone, and the display returns to the setting.

The display is controlled by the libraries; it needs no code in your program. To change its
brightness, pass `display_brightness` (Python, MicroPython) or call `setDisplayBrightness()`
(Arduino), from 0.5 to 5.0 mA per segment. The default is 1.5 mA.
