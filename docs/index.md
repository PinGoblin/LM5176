# PinGoblin LM5176

![PinGoblin LM5176 power board, with the display showing a Channel B setting of 24 V](images/board.png){ width="760" }

The PinGoblin LM5176 power board runs from a 12 V or 24 V DC adapter (24 V 10 A for full performance) and provides two outputs:

| Output | Voltage | Current | Connector | Control |
|---|---|---|---|---|
| Channel A | 5.1 V | 2 A continuous | J4 pin 2 | Always on while the supply is connected. Can power the host |
| Channel B | 6–30 V, set by the host | 5 A continuous | Screw terminal (J2) | Voltage set over I²C, switched on and off with EN_B |

Channel B is a general-purpose adjustable supply for motors, motor driver boards such as the
PinGoblin DRV8874, LED lighting, pumps, solenoids and other DC loads. This site is the board's manual. The User Guide takes you from unpacking and installing the
software to troubleshooting. The API section covers programming Channel B from Python,
MicroPython and Arduino.

<div class="grid cards" markdown>

-   **[User Guide](guide/index.md)**

    ---

    Safety, connections, installing the software, a quick start, a worked example and troubleshooting.

-   **[API](api/index.md)**

    ---

    Programming concepts, host notes and the full reference for the Python, MicroPython and Arduino libraries.

</div>
