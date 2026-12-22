# PinGoblin DC to DC Converters

Adjustable 6–30 V, 5 A power supplies for motors, motor driver boards, LED lighting, pumps, solenoids
and other DC loads. A Raspberry Pi, Raspberry Pi Pico, ESP32 or Arduino sets the voltage over I²C and
switches the output on and off.

Choose your board. The name is printed on the back.

<div class="grid cards" markdown>

-   **[1 Channel DC to DC Converter](guide-1ch/index.md)**

    ---

    [![PinGoblin 1 Channel DC to DC Converter](images/1ch/board.png)](guide-1ch/index.md)

    One 6–30 V output. Screw terminals for the input and the output.

    [User manual](guide-1ch/index.md)

-   **[2 Channel DC to DC Converter](guide/index.md)**

    ---

    [![PinGoblin 2 Channel DC to DC Converter](images/board.png)](guide/index.md)

    One 6–30 V output and one 5 V output for the host. DC jack input.

    [User manual](guide/index.md)

</div>

| | 1 Channel | 2 Channel |
|---|---|---|
| Input | 12–30 V: 12 V or 24 V supply, or 24 V battery pack | 12 V or 24 V DC adapter |
| Input connector | Screw terminal | 5.5 × 2.1 mm DC jack |
| Adjustable output | 6–30 V, 5 A continuous | 6–30 V, 5 A continuous (Channel B) |
| 5 V output for the host | — | 5.1 V, 2 A continuous (Channel A) |
| Reverse polarity protection | Input and output | Input |
| Display, calibration and libraries | ✓ | ✓ |

Both boards use the same Python, MicroPython and Arduino libraries: see the [API](api/index.md).
