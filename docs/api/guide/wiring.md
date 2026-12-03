# Wiring

The host connects to the 6-pin header J3.

| J3 pin | Signal | Required | Connect to |
|---|---|---|---|
| 1 | 5V | Optional | The host's 5 V input, to power the host from Channel A (5.1 V, 2 A) |
| 2 | GND | Required | Host ground |
| 3 | VLOGIC | Required | The host's **3.3 V** pin. Powers the DAC and the I²C pull-ups |
| 4 | SDA | Required | Host I²C data |
| 5 | SCL | Required | Host I²C clock |
| 6 | EN_B | Required for Channel B | A host GPIO. High switches Channel B on |

| Host | SDA | SCL | VLOGIC | EN_B (suggested) |
|---|---|---|---|---|
| Raspberry Pi | GPIO2 (pin 3) | GPIO3 (pin 5) | 3V3 (pin 1) | GPIO17 (pin 11) |
| Raspberry Pi Pico | GP4 (pin 6) | GP5 (pin 7) | 3V3(OUT) (pin 36) | GP6 (pin 9) |
| ESP32 DevKitC | GPIO21 | GPIO22 | 3V3 | GPIO25 |

!!! warning "VLOGIC must be 3.3 V"
    Raspberry Pi, Pico and ESP32 GPIO are 3.3 V only. Connect VLOGIC to the host's 3.3 V pin, never
    to 5 V. The library refuses a `vlogic` setting outside 3.0–3.6 V.

!!! note "EN_B"
    EN_B has a 10 kΩ pull-down on the board, so Channel B is off until your program drives it high,
    and goes off when your program exits or the host loses power.

## Powering the host from Channel A

J3 pin 1 provides 5.1 V (5.02–5.19 V worst case) at up to 2 A. To power a Raspberry Pi from it,
connect it to the Pi's 5V pin (pin 2 or 4) with short wires of 22 AWG or thicker: thin or long jumper
wires drop enough voltage at 2 A to trigger the Pi's under-voltage warning.
