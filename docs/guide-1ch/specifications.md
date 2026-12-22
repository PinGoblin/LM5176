# Specifications

PinGoblin 1 Channel DC to DC Converter.

| Parameter | Value |
|---|---|
| Input voltage | 11.4–30 V DC: 12 V or 24 V regulated supply, or 24 V battery pack |
| Recommended supply | 24 V 10 A (240 W) for full performance: see [Powering the board](power.md) |
| Input current at full load | Up to 8 A |
| Input connector | 5.08 mm screw terminal, 10 A, 16–12 AWG wire |
| Output voltage | 6.0–30.0 V, set by the host |
| Output current | 5 A continuous at any setting (150 W at 30 V) with an input of 23 V or above. At lower input voltages see [Powering the board](power.md#choosing-a-supply) |
| Setpoint step | About 6.7 mV with 3.3 V logic, 10 mV with 5 V logic |
| Setpoint accuracy | ±0.8 V at 6 V, ±0.6 V at 24 V (expected range, no load); ±0.06 V after [calibration](calibration.md) with 3 readings with a ±(0.1 % + 2 digit) meter. See [Output accuracy](accuracy.md) |
| Current limit | 5.3–7.2 A |
| Short-circuit protection | Automatic restart once the short is removed |
| Switching frequency | 212 kHz nominal |
| Default state | Off. On only while the host drives EN_A high |
| Standby input current | About 0.6 mA at 24 V (output off) |
| Input protection | Reverse polarity protection (ideal diode), SMBJ30CA surge suppressor, 15 A very-fast fuse (not user-serviceable) |
| Output protection | Reverse polarity protection, ideal diode (back-feed prevention), SMBJ30CA surge suppressor |
| Output connector | 5.08 mm screw terminal, 18–12 AWG wire |
| Host interface | I²C and one GPIO (EN_A, active high), on a 2.54 mm 5-pin header |
| I²C addresses | Setpoint DAC 0x60 and display 0x5A; 0x61 and 0x5B with the ADDR jumper bridged. The display answers only while the output is on |
| Display | Two digits, 0.28 in, red: the voltage setting rounded to 1 V while the output is on. 0.5–5.0 mA per segment, set by the library (default 1.5 mA) |
| Boards per I²C bus | 2 |
| Logic supply (VLOGIC) | Equal to the host's logic voltage: 3.3 V (Raspberry Pi, Pico, ESP32) or 5 V (5 V Arduino). Range 3.0–5.5 V. Current up to 25 mA with the output on (display at the default brightness) |
| Compatible hosts | Raspberry Pi, Raspberry Pi Pico, ESP32, Arduino (5 V and 3.3 V), and other hosts with I²C |
| Board size | 69 × 65.5 mm, 1.6 mm thick, 4-layer |
| Height | 14.1 mm above the board (screw terminals); through-hole leads up to 2 mm below; 17.7 mm overall |
| Mounting | 4 × 2.7 mm holes for M2.5 screws, on a 62.0 × 58.5 mm rectangle, centres 3.5 mm from each edge. See [Mounting and enclosures](mounting.md) |
| Cooling | Free air. Allow airflow for extended running at maximum output |
