# PinGoblin LM5176

The PinGoblin LM5176 power board runs from a 12 V or 24 V DC adapter (24 V 10 A for full performance) and provides two outputs:

| Output | Voltage | Current | Connector | Control |
|---|---|---|---|---|
| Channel A | 5.1 V | 2 A continuous | J4 pin 2 | Always on while the supply is connected. Can power the host |
| Channel B | 6–30 V, set by the host | 5 A continuous | XT30 (J2) | Voltage set over I²C, switched on and off with EN_B |

Channel B is the supply for the PinGoblin motor board, which drives the fans and controls their
speed itself. This site documents `pingoblin_lm5176`, the Python and MicroPython library that sets
and switches Channel B, its [Arduino library](api/guide/arduino.md), and the user guide for the board.

<div class="grid cards" markdown>

-   **[User Guide](guide/index.md)**

    ---

    Setting up and using the PinGoblin LM5176 power board.

-   **[API](api/index.md)**

    ---

    Installation, wiring, concepts and the full reference for the `pingoblin_lm5176` library and the Arduino library.

</div>
