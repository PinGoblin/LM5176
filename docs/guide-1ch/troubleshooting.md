# Troubleshooting

For each symptom, start with the item in the Check first column. Fault codes (E1, A1 …) are
explained in [Fault codes](leds.md#fault-codes).

Library messages say "output channel" for the output and "enable pin" for EN_A.

| Symptom | Check first | Likely cause | Fix |
|---|---|---|---|
| PWR LED (D2) off | The voltage and polarity at J1, with a meter | No supply, "+" and "−" reversed at J1, a loose terminal screw, or the fuse has opened | Correct the wiring. If J1 has 12–30 V the right way round and D2 stays off, the fuse has opened: return the board for repair |
| `i2cdetect -y 1` does not show 60 (5a also appears while the output is on) | J3 pin 2 (VLOGIC) at the host's logic voltage (3.3 V, or 5 V on a 5 V Arduino) | VLOGIC not connected, I²C disabled, or SDA/SCL swapped | Connect VLOGIC to the host's logic supply pin, enable I²C, check J3 pins 3 and 4 |
| Fault E1: library raises `DACNotFoundError`, or the Arduino prints "E1: setpoint DAC (0x60) not answering" | Same as above | The DAC is not answering | As above. The output restarts automatically once the wiring is corrected |
| Fault E2: library raises `DACStateError`, or the Arduino prints "LM5176 E2: the DAC does not hold the setpoint" | 1. With the board's J3 lead unplugged, scan the I²C bus (`i2cdetect -y 1` on a Raspberry Pi): nothing should appear at 60 or 61. 2. The I²C wires to J3. 3. VLOGIC (J3 pin 2) while the load starts | Another device on the bus uses the board's address; long or noisy I²C wires; or VLOGIC dips when the load starts | Bridge ADDR (JP1) to move the board to 0x61, or move the other device. Keep the I²C wires under 30 cm, twisted with GND, and away from the load's wires. Power VLOGIC from the host's 3.3 V pin. The output restarts automatically. If E2 persists, run the [diagnostic report](#diagnostic-report) and email it to PinGoblin support |
| The library reports that a DAC answers at the other address (0x60/0x61) | The ADDR jumper (JP1, at the top edge above the display) | The jumper does not match the address in the program | Leave ADDR open for 0x60 or bridge it for 0x61, or change the address in the program. See [Using two boards](two-boards.md) |
| With two boards, changing one board's voltage also changes the other's | Both ADDR jumpers | Both boards have the same address | Bridge ADDR on one board only |
| Display shows the setting, OUT LED (D3) is off | 1. The PWR LED (D2). 2. "+" and "−" at J2. 3. J2 for a short circuit | The output is switched on but has no voltage: the input supply is off or overloaded, the load is wired to J2 the wrong way round, or the load is shorted | Check the supply, correct the wiring at J2, and check the load. The output restarts automatically |
| Display alternates A1 and the setting | — | The setting could not be stored for the next power-up (fault A1) | None needed: the output keeps running and the library retries every 10 minutes. If it persists for more than an hour, contact PinGoblin support by email |
| Display alternates A2 and the setting | — | The board is calibrated and the setting is above its highest voltage (fault A2) | The output runs at its highest voltage, just below 30 V. Set a lower voltage to clear the code |
| OUT LED (D3) on, display dark | That the program switches the output with the PinGoblin library | The program drives EN_A directly, or uses an old library version | Switch the output with the library's `enable()`, and install the current library (see [Installing the software](installation.md)) |
| Library runs, OUT LED (D3) and display stay off | J3 pin 5 (EN_A) with a meter: the host's logic voltage while the program runs | EN_A not wired, or the wrong pin number in the program | Wire EN_A and pass its pin number to the library (`en_pin` in Python, the first argument of `LM5176PowerBoard` on an Arduino) |
| Library raises `ConfigError: No output voltage has been set` | — | A new board has no stored voltage | Pass a voltage to `enable()`, for example `board.enable(24.0)`, or call `set_voltage()` first |
| The output goes off when the program ends | — | Normal: EN_A is only driven while a program runs | Run the program as a service: see [Running as a service](../api/guide/service.md) |
| The output voltage differs from the setting by less than 1 V | Measure at J2 with no load | Normal part tolerance | Calibrate the board: see [Calibrating the output](calibration.md) and [Output accuracy](accuracy.md) |
| Calibration asks for a reading again | The meter display | The reading was outside 120 % of the expected range, or did not fit the other readings: usually a mistyped value or a probe that slipped | Type what the meter shows. A reading that comes back the same is used |
| Calibration readings rejected | The meter: DC volts, probes on J2, no load | A load on J2, or the meter on the wrong range or function, so that the readings kept changing | Disconnect the load, check the meter and repeat. The previous calibration stays in use until new readings are accepted |
| The output differs from the setting after calibration | Measure at J2 with no load | The load was connected during calibration, or the readings were taken at the load's wires | Disconnect the load and calibrate again with the meter on J2 |
| OUT LED (D3) flashes and the load restarts repeatedly | Measure the output current | Short circuit, or a load above 5.3–7.2 A | Remove the short or reduce the load. The output restarts automatically |
| The supply shuts down, or the board restarts, when the load starts | The supply's rating against the table in [Powering the board](power.md), and the voltage at J1 with the load running | Supply too small for the load, a discharged battery, or thin input wires | Use a larger supply, or a 24 V 10 A supply for full performance. Charge the battery. Use 16 AWG or thicker wire for J1 |
| The output stays off after the Pi reboots | The service's log (`journalctl -u lm5176-supply`) | Service not enabled, or `disable()` was called last | Enable the service. After `disable()`, call `enable()` once to switch it back on |

## Diagnostic report

If a fault persists, the diagnostic report checks the board's I²C connection and prints a short
report to email to PinGoblin support. It never switches the output on or changes its voltage.
Stop any program that is using the board first. The report asks you to unplug the lead from J3
and plug it back in, to find other devices at the board's address. It then tests the connection
for 30 seconds.

=== "Raspberry Pi"

    ```
    python3 -m pingoblin_lm5176.diagnose
    ```

    Add `--address 0x61` if the board's ADDR jumper is bridged. The report is also saved as
    `pingoblin-report.txt`.

    If a fault appears only while your load is running, start your program with the load
    running, then in a second window run:

    ```
    python3 -m pingoblin_lm5176.diagnose --read-only
    ```

    This only reads the board, so it does not disturb your program.

=== "MicroPython (Pico)"

    In the REPL (for example in Thonny):

    ```python
    from machine import I2C, Pin
    from pingoblin_lm5176.diagnose import run

    run(I2C(0, sda=Pin(4), scl=Pin(5), freq=400000))
    ```

=== "Arduino"

    Open **File → Examples → PinGoblin_LM5176 → Diagnose**, set `ADDRESS` if the ADDR jumper is
    bridged, and upload it. Open the Serial Monitor at 115200 baud with **Newline** line endings
    and follow the prompts.

Send the report to PinGoblin support by email, with a photo of the wiring to J3. The report
also lists the likely cause and what to do, so it is worth reading first.
