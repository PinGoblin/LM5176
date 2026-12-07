# Board overview

The board is 83 × 60.5 mm. With the DC jack at the top:

![The board with the DC jack at the top](../images/board.png){ width="680" }

| Item | Position | Description |
|---|---|---|
| J1 | Top edge, right | 5.5 × 2.1 mm DC jack: 12 V or 24 V adapter input |
| J2 | Right side, lower | XT30 socket: Channel B output to your load |
| J3 | Left edge | 5-pin header to the host: I²C, EN_B and logic supply |
| J4 | Left edge, below J3 | 2-pin header: Channel A 5.1 V output to power the host |
| D2 | Right side, upper | Green LED: Channel A (5 V) is on |
| D3 | Right side, below D2 | Green LED: Channel B has voltage |
| DS1, DS2 | Bottom edge, left of centre, marked "ChB Voltage Setpoint" | Two-digit display: the Channel B setting while Channel B is on |
| F1 | Near J1 | 15 A input fuse (soldered, not user-serviceable) |
| H1–H4 | Corners | 2.7 mm mounting holes for M2.5 screws |
| ADDR | Front, beside the J3 header, marked JP1 | Solder jumper: I²C addresses 0x60 and 0x5A (open) or 0x61 and 0x5B (bridged) |

The large inductor at the centre of the board and the four power transistors beside it form
Channel B's converter. They become warm at full load; allow clearance around them for airflow.

See [Connectors](connectors.md) for the pinout of each connector.
