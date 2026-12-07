# Troubleshooting

For each symptom, start with the item in the Check first column. Fault codes (E1, A1 …) are
explained in [Fault codes](leds.md#fault-codes).

| Symptom | Check first | Likely cause | Fix |
|---|---|---|---|
| 5V LED (D2) off | The supply's own LED, and the plug fully in J1 | No supply, wrong plug, centre-negative adapter, or fuse open | Use a working 12 V or 24 V centre-positive adapter. If D2 stays off with a known-good adapter, the fuse may have opened (supply above 26 V): return the board for repair |
| `i2cdetect -y 1` does not show 60 (5a also appears while Channel B is on) | J3 pin 2 (VLOGIC) at the host's logic voltage (3.3 V, or 5 V on a 5 V Arduino) | VLOGIC not connected, I²C disabled, or SDA/SCL swapped | Connect VLOGIC to the host's logic supply pin, enable I²C, check J3 pins 3 and 4 |
| Fault E1: library raises `DACNotFoundError`, or the Arduino prints "E1: setpoint DAC (0x60) not answering" | Same as above | The DAC is not answering | As above. Channel B restarts automatically once the wiring is corrected |
| The library reports that a DAC answers at the other address (0x60/0x61) | The ADDR jumper (JP1, beside J3) | The jumper does not match the address in the program | Leave ADDR open for 0x60 or bridge it for 0x61, or change the address in the program. See [Using two boards](two-boards.md) |
| With two boards, changing one board's voltage also changes the other's | Both ADDR jumpers | Both boards have the same address | Bridge ADDR on one board only |
| Display shows the setting, CH B LED (D3) is off | The adapter, and J2 for a short circuit | Channel B is switched on but has no output: the adapter is off or overloaded, or the load is shorted | Check the adapter and the load. The display shows the setting, D3 shows that the voltage is present |
| Display alternates A1 and the setting | — | The setting could not be stored for the next power-up (fault A1) | None needed: Channel B keeps running and the library retries every 10 minutes. If it persists for more than an hour, contact PinGoblin support |
| Display alternates A2 and the setting | — | The board is calibrated and the setting is above its highest voltage (fault A2) | Channel B runs at its highest voltage, just below 30 V. Set a lower voltage to clear the code |
| CH B LED (D3) on, display dark | That the program switches Channel B with the PinGoblin library | The program drives EN_B directly, or uses an old library version | Switch Channel B with the library's `enable()`, and install the current library (see [Installing the software](installation.md)) |
| Library runs, CH B LED (D3) stays off | J3 pin 5 (EN_B) with a meter: the host's logic voltage while the program runs | EN_B not wired, or the wrong pin number in the program | Wire EN_B and pass its pin number to the library (`en_pin` in Python, the first argument of `LM5176PowerBoard` on an Arduino) |
| Library raises `ConfigError: No Channel B voltage has been set` | — | A new board has no stored voltage | Pass a voltage to `enable()`, for example `board.enable(24.0)`, or call `set_voltage()` first |
| Channel B goes off when the program ends | — | Normal: EN_B is only driven while a program runs | Run the program as a service: see [Running as a service](../api/guide/service.md) |
| Channel B voltage differs from the setting by less than 1 V | Measure at J2 with no load | Normal part tolerance | Calibrate the board: see [Calibrating Channel B](calibration.md) and [Channel B accuracy](accuracy.md) |
| Calibration asks for a reading again | The meter display | The reading was outside 120 % of the expected range, or did not fit the other readings: usually a mistyped value or a probe that slipped | Type what the meter shows. A reading that comes back the same is used |
| Calibration readings rejected | The meter: DC volts, probes on J2, no load | A load on J2, or the meter on the wrong range or function, so that the readings kept changing | Disconnect the load, check the meter and repeat. The previous calibration stays in use until new readings are accepted |
| Channel B differs from the setting after calibration | Measure at J2 with no load | The load was connected during calibration, or the readings were taken at the load's wires | Disconnect the load and calibrate again with the meter on J2 |
| CH B LED flashes and the load restarts repeatedly | Measure Channel B current | Short circuit, or a load above 5.3–7.2 A | Remove the short or reduce the load. Channel B restarts automatically |
| The adapter shuts down, or the board restarts, when the load starts | The adapter's rating against the table in [Powering the board](power.md) | Adapter too small for the load | Use a larger adapter, or a 24 V 10 A adapter for full performance |
| Raspberry Pi shows the under-voltage (lightning) icon | Voltage at the Pi's 5V pin under load | Thin or long wires from J4 pin 2 | Use short 22 AWG or thicker wires, or power the Pi from its own supply |
| Channel B stays off after the Pi reboots | The service's log (`journalctl -u lm5176-supply`) | Service not enabled, or `disable()` was called last | Enable the service. After `disable()`, call `enable()` once to switch it back on |
