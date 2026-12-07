# Channel B accuracy

The library converts the voltage you set into a code for the board's DAC, using the nominal
values of the parts that set Channel B. Each part has a small tolerance, so the voltage measured
at J2 differs slightly from the setting. The table shows the voltage for each setting with
3.3 V logic and no load.

| Setting (V) | Expected average (V) | Expected range (V) | Expected difference (V) | Limit range (V) | Shift per 1 % VLOGIC error (V) |
|---|---|---|---|---|---|
| 6 | 6.03 | 5.26–6.79 | ±0.79 | 4.32–7.72 | 0.24 |
| 9 | 9.02 | 8.30–9.74 | ±0.74 | 7.37–10.65 | 0.21 |
| 12 | 12.01 | 11.33–12.70 | ±0.70 | 10.43–13.60 | 0.18 |
| 15 | 15.01 | 14.36–15.67 | ±0.67 | 13.49–16.54 | 0.15 |
| 18 | 18.00 | 17.37–18.64 | ±0.64 | 16.55–19.47 | 0.12 |
| 21 | 21.00 | 20.38–21.62 | ±0.62 | 19.61–22.41 | 0.09 |
| 24 | 24.00 | 23.38–24.62 | ±0.62 | 22.67–25.37 | 0.06 |
| 27 | 27.00 | 26.38–27.62 | ±0.62 | 25.67–28.37 | 0.03 |
| 30 | 29.99 | 29.36–30.62 | ±0.64 | 28.67–31.36 | 0.00 |

- **Expected average** is the voltage of a board whose parts are all at their typical values.
- **Expected range** covers almost every board. It combines the typical value of each part with
  its tolerance, calculated statistically.
- **Limit range** assumes every part is at the edge of its tolerance in the direction that adds
  up. It is the outer bound, not what a board normally shows.
- **Load.** At 5 A the voltage at J2 is up to 0.05 V lower than in the table, because of the
  output's reverse-current protection. The voltage at the load is lower again by the drop in the
  load's wires.
- **VLOGIC.** The DAC uses VLOGIC as its reference, so an error in the `vlogic` setting moves the
  output by the amount in the last column. It has most effect at low settings. If you have
  measured your host's 3.3 V pin, pass the measured value as `vlogic`. 5 V hosts: see
  [Arduino notes](../api/guide/arduino.md).

## After calibration

[Calibrating Channel B](calibration.md) measures the output with a meter at 8 V and 29 V, and
optionally at more settings, and corrects every later setting. The table shows the result with
a meter accurate to ±(0.1 % + 2 digits) on a 0.01 V scale, with no load.

| Setting (V) | Expected average (V) | 2 readings: difference (V) | 3 readings: difference (V) | 4 readings: difference (V) |
|---|---|---|---|---|
| 6 | 6.00 | ±0.05 | ±0.06 | ±0.06 |
| 9 | 9.00 | ±0.04 | ±0.03 | ±0.03 |
| 12 | 12.00 | ±0.06 | ±0.04 | ±0.03 |
| 15 | 15.00 | ±0.08 | ±0.05 | ±0.04 |
| 18 | 18.00 | ±0.09 | ±0.04 | ±0.04 |
| 21 | 21.00 | ±0.09 | ±0.04 | ±0.05 |
| 24 | 24.00 | ±0.08 | ±0.05 | ±0.06 |
| 27 | 27.00 | ±0.07 | ±0.05 | ±0.05 |
| 30 | 30.00 | ±0.06 | ±0.06 | ±0.06 |

| Readings | Settings (V), in order | Time | Largest difference over 6–30 V, average board (V) | Largest difference over 6–30 V, almost every board (V) |
|---|---|---|---|---|
| 2 | 8, 29 | about 1 min | ±0.04 | ±0.09 |
| 3 | 8, 29, then 20 | about 1.5 min | ±0.03 | ±0.06 |
| 4 | 8, 29, 20, then 13 | about 2 min | ±0.03 | ±0.07 |

- A third reading improves the accuracy. A fourth adds little accuracy, but lets a reading that
  does not fit be identified and left out.
- The result can be no more accurate than the meter. With a meter accurate to ±(0.5 % + 2 digits)
  the difference after calibration is up to about ±0.17 V, whichever calibration is used.
- A board whose highest output is below 30 V runs at its highest voltage when set above it, and
  the display alternates **A2** with the setpoint (see [LEDs and display](leds.md)).

## Graphs

Each graph shows the voltage measured at J2 against the setting, before and after a
calibration with 3 readings. The line is the average board; the shaded band holds almost every board
(99.7 %). The small graph shows the same results as the difference from the setting, where the
two bands can be told apart. VLOGIC is the host's logic voltage: 3.3 V for a Raspberry Pi, Pico
or ESP32, 5 V for an Arduino Uno, Nano or Mega.

![Channel B measured voltage against setpoint, uncalibrated and calibrated, VLOGIC 3.3 V](../images/accuracy-3v3.png)

![Channel B measured voltage against setpoint, uncalibrated and calibrated, VLOGIC 5 V](../images/accuracy-5v.png)

To get an exact voltage at the load itself, measure Channel B at the load and adjust the setting
until the meter shows the voltage you need. If your load needs at least 6 V and the board is not
calibrated, set Channel B to 8 V or more.
