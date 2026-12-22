# Board overview

The PinGoblin 1 Channel DC to DC Converter is 69 × 65.5 mm. With the DC input at the top:

![Top view of the board showing the terminals, header, LEDs, display and ADDR jumper](../images/1ch/board-positions.png){ width="760" }

| Item | Position | Description |
|---|---|---|
| J1 | Top edge, right, marked DC IN 12-30V | Screw terminal: input from your supply or battery |
| J2 | Bottom edge, right, marked OUT 6-30V 5A | Screw terminal: output to your load |
| J3 | Left edge | 5-pin header to the host: I²C, EN_A and logic supply |
| D2 | Top edge, centre, marked PWR | Green LED: input power is present |
| D3 | Right edge, above J2, marked OUT | Green LED: the output has voltage |
| DS1, DS2 | Upper left, marked SET VOLTAGE | Two-digit display: the voltage setting while the output is on |
| ADDR | Top edge, left of centre, marked JP1 | Solder jumper: I²C addresses 0x60 and 0x5A (open) or 0x61 and 0x5B (bridged) |
| F1 | Right edge, below J1 | 15 A input fuse (soldered, not user-serviceable) |
| H1–H4 | Corners | 2.7 mm mounting holes for M2.5 screws |

The large inductor at the centre of the board and the four power transistors beside it form the
converter. They become warm at full load: see [Mounting and enclosures](mounting.md) for airflow and
enclosure guidance.

See [Connectors](connectors.md) for the pinout of each connector.
