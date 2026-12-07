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

The display is controlled by the libraries; it needs no code in your program. To change its
brightness, pass `display_brightness` (Python, MicroPython) or call `setDisplayBrightness()`
(Arduino), from 0.5 to 5.0 mA per segment. The default is 1.5 mA.
