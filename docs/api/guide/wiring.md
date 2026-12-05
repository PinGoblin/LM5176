# Wiring

The host connects to the 5-pin header J3. Channel A (5.1 V, 2 A) is on the separate 2-pin header J4. On both
headers, pin 1 (square pad) is the pin nearest the bottom edge of the board.

| J3 pin | Signal | Required | Connect to |
|---|---|---|---|
| 1 | GND | Required | Host ground |
| 2 | VLOGIC | Required | The host's **3.3 V** pin. Powers the DAC and the I²C pull-ups |
| 3 | SDA | Required | Host I²C data |
| 4 | SCL | Required | Host I²C clock |
| 5 | EN_B | Required for Channel B | A host GPIO. High switches Channel B on |

| J4 pin | Signal | Required | Connect to |
|---|---|---|---|
| 1 | GND | Optional | Host ground, as the return for J4 pin 2 |
| 2 | 5V | Optional | The host's 5 V input, to power the host from Channel A |

| Host | SDA | SCL | VLOGIC | EN_B (suggested) |
|---|---|---|---|---|
| Raspberry Pi | GPIO2 (pin 3) | GPIO3 (pin 5) | 3V3 (pin 1) | GPIO17 (pin 11) |
| Raspberry Pi Pico | GP4 (pin 6) | GP5 (pin 7) | 3V3(OUT) (pin 36) | GP6 (pin 9) |
| ESP32 DevKitC | GPIO21 | GPIO22 | 3V3 | GPIO25 |

!!! warning "VLOGIC must be 3.3 V for this library"
    Raspberry Pi, Pico and ESP32 GPIO are 3.3 V only. Connect VLOGIC to the host's 3.3 V pin, never
    to 5 V. The Python library refuses a `vlogic` setting outside 3.0–3.6 V. The board itself also
    works with 5 V logic: for a 5 V Arduino, see [Arduino](arduino.md).

!!! note "EN_B"
    EN_B has a 10 kΩ pull-down on the board, so Channel B is off until your program drives it high,
    and goes off when your program exits or the host loses power.

## Powering the host from Channel A

J4 provides 5.1 V (5.02–5.19 V worst case) at up to 2 A. To power a Raspberry Pi from it,
connect J4 pin 2 to the Pi's 5V pin (pin 2 or 4) and J4 pin 1 to a Pi GND pin, with short wires of
22 AWG or thicker: thin or long jumper wires drop enough voltage at 2 A to trigger the Pi's under-voltage warning.
