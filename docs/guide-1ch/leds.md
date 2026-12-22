# LEDs and display

| LED | Colour | On | Off |
|---|---|---|---|
| D2, power (marked PWR) | Green | Input power is present | No input power, "+" and "−" reversed at J1, or the fuse has opened |
| D3, output (marked OUT) | Green | The output has voltage on it. Brighter at higher voltages | The output is off, or "+" and "−" are reversed at J2 |

D3 is lit by the output voltage itself, so it is dim at 6 V and bright at 30 V. If D3 flashes repeatedly
with a load connected, the output is restarting after a short circuit or overload: see
[Troubleshooting](troubleshooting.md).

## Setpoint display

The two-digit display, marked SET VOLTAGE, shows the voltage the output is set to,
rounded to the nearest volt: for example `24` for 23.7 V, or ` 6` for 6.0 V.

| Display | Meaning |
|---|---|
| Shows a number | The output is switched on at that setting |
| Dark | The output is off |

The display shows the setting, and D3 shows that the voltage is present. A number with D3 off
means the output is switched on but has no voltage: see [Troubleshooting](troubleshooting.md).

## Fault codes

Faults have a two-character code: a letter followed by a digit. The libraries report the code with
each fault message, and the display shows it.

| Code | Fault | Output | Display | What to do |
|---|---|---|---|---|
| E1 | The setpoint DAC is not answering | Switched off | Dark | Check VLOGIC (J3 pin 2) and SDA/SCL (J3 pins 3 and 4). The output switches back on by itself once the DAC answers |
| E2 | The setpoint DAC does not hold the setting | Switched off | Dark | The output switches back on by itself once the DAC holds the setting. If the fault persists, see [Troubleshooting](troubleshooting.md), then contact PinGoblin support |
| A1 | The setting could not be stored for the next power-up | Keeps running | `A1` and the setting, alternately | None needed: the library retries every 10 minutes. Until it succeeds, the output may start at an older setting after a power cut |
| A2 | The setting is above this board's highest voltage (calibrated boards only) | Runs at its highest voltage, just below 30 V | `A2` and the setting, alternately | Set a lower voltage, for example 29.5 V. See [Calibrating the output](calibration.md) |

- **Codes starting with E** switch the output off. The display is switched off with the output, so it
  is dark; D3 is also off. The code is in the library's fault message.
- **Codes starting with A** leave the output running. The display shows the code for one second,
  then the setting for one second, and repeats. If more than one A fault is active, each code is
  shown in turn, followed by the setting.
- Every fault clears by itself once the cause has gone, and the display returns to the setting.

The display is controlled by the libraries; it needs no code in your program. To change its
brightness, pass `display_brightness` (Python, MicroPython) or call `setDisplayBrightness()`
(Arduino), from 0.5 to 5.0 mA per segment. The default is 1.5 mA.
