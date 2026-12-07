# Channel B accuracy

The library converts the voltage you set into a code for the board's DAC, using the nominal
values of the parts that set Channel B. Each part has a small tolerance, so the voltage measured
at J2 differs slightly from the setting. The table shows the range for each setting with
3.3 V logic and no load.

| Setting (V) | Expected range (V) | Expected difference (V) | Limit range (V) | Shift per 1 % VLOGIC error (V) |
|---|---|---|---|---|
| 6 | 5.26–6.79 | ±0.79 | 4.32–7.72 | 0.24 |
| 9 | 8.30–9.74 | ±0.74 | 7.37–10.65 | 0.21 |
| 12 | 11.33–12.70 | ±0.70 | 10.43–13.60 | 0.18 |
| 15 | 14.36–15.67 | ±0.67 | 13.49–16.54 | 0.15 |
| 18 | 17.37–18.64 | ±0.64 | 16.55–19.47 | 0.12 |
| 21 | 20.38–21.62 | ±0.62 | 19.61–22.41 | 0.09 |
| 24 | 23.38–24.62 | ±0.62 | 22.67–25.37 | 0.06 |
| 27 | 26.38–27.62 | ±0.62 | 25.67–28.37 | 0.03 |
| 30 | 29.36–30.62 | ±0.64 | 28.67–31.36 | 0.00 |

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

To get an exact voltage, measure Channel B at the load and adjust the setting until the meter
shows the voltage you need. If your load needs at least 6 V, set Channel B to 8 V or more.
