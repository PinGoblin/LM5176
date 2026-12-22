# Mounting and enclosures

## Mechanical drawing

![Mechanical drawing: board outline, mounting holes, connector positions and heights](../images/1ch/mechanical.png){ width="760" }

All dimensions are in millimetres, viewed from the top with the DC input (J1) at the top.

| Dimension | Value |
|---|---|
| Board | 69.0 × 65.5 mm, 1.6 mm thick, corners R3.0 |
| Mounting holes | 4 × Ø2.7 mm for M2.5 screws |
| Hole spacing | 62.0 mm (along the 69.0 mm side) × 58.5 mm (along the 65.5 mm side) |
| Hole position | Centres 3.5 mm from each edge |
| J1 screw terminal | Wires enter from the top edge; terminal centre 56.7 mm from the left edge |
| J2 screw terminal | Wires enter from the bottom edge; terminal centre 56.5 mm from the left edge |
| Height above the board | 14.1 mm (J1 and J2 screw terminals); 10.5 mm (capacitors C2 and C29); 8.5 mm (header pins) |
| Below the board | No parts. Through-hole leads up to 2.0 mm |
| Overall depth | 17.7 mm |

## Mounting

- Use M2.5 screws with standoffs of at least 4 mm, so that the through-hole leads on the underside
  clear the surface below.
- The mounting holes are connected to the board's ground (GND).
- Keep the underside away from metal surfaces and loose wires.
- Leave room for the input wires at the top edge and the output wires at the bottom edge.

## Cooling

The board is cooled by free air; it has no fan or heatsink. At maximum output the hottest parts
(the converter IC, inductor and transistors) can reach about 95 °C.

- If the board will run at maximum output for extended periods, give it free airflow: leave space
  around the board, and in an enclosure provide ventilation openings above and beside the centre of
  the board.
- Do not cover the board or pack it against other heat sources.

## Enclosures

A metal enclosure, or a plastic one with ventilation, is suitable.

In a plastic enclosure, and particularly a 3D-printed one, use a material that withstands at least
20 °C more than the board's maximum temperature at maximum output: that is, **at least 115 °C**.

| 3D-printing material | Suitable |
|---|---|
| PLA | No: softens at about 55–60 °C |
| PETG | No: softens at about 70–80 °C |
| ABS, ASA | No, unless the grade is rated for 115 °C or more: standard grades soften at about 90–100 °C |
| Polycarbonate (PC) | Yes |
| Nylon (PA) | Yes, for grades rated for 115 °C or more |

Check the heat-deflection temperature in your filament's data sheet, since blends vary.
