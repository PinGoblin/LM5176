# Mounting and enclosures

## Mechanical drawing

![Mechanical drawing: board outline, mounting holes, connector positions and heights](../images/mechanical.png){ width="760" }

All dimensions are in millimetres, viewed from the top with the DC jack (J1) at the top.

| Dimension | Value |
|---|---|
| Board | 69.0 × 65.5 mm, 1.6 mm thick, corners R3.0 |
| Mounting holes | 4 × Ø2.7 mm for M2.5 screws |
| Hole spacing | 62.0 mm (along the 69.0 mm side) × 58.5 mm (along the 65.5 mm side) |
| Hole position | Centres 3.5 mm from each edge |
| J1 DC jack | Plug enters from the top edge; jack centre 36.5 mm from the left edge |
| J2 screw terminal | Wires enter from the right-hand edge; terminal centre 52.8 mm from the top edge (12.7 mm from the bottom edge) |
| Height above the board | 14.1 mm (J2 screw terminal); 11.0 mm (DC jack); 10.5 mm (capacitors C2 and C29); 8.5 mm (header pins) |
| Below the board | No parts. Through-hole leads up to 2.0 mm |
| Overall depth | 17.7 mm |

## Mounting

- Use M2.5 screws with standoffs of at least 4 mm, so that the through-hole leads on the underside
  clear the surface below.
- The mounting holes are connected to the board's ground (GND).
- Keep the underside away from metal surfaces and loose wires.
- Leave room to plug and unplug the DC jack at the top edge and for the Channel B wires at the right-hand edge.

## Cooling

The board is cooled by free air; it has no fan or heatsink. At maximum output the hottest parts
(the converter ICs, inductors and transistors) can reach about 90 °C.

- If the board will run at maximum output for extended periods, give it free airflow: leave space
  around the board, and in an enclosure provide ventilation openings above and beside the centre of
  the board.
- Do not cover the board or pack it against other heat sources.

## Enclosures

A metal enclosure, or a plastic one with ventilation, is suitable.

In a plastic enclosure, and particularly a 3D-printed one, use a material that withstands at least
20 °C more than the board's maximum temperature at maximum output: that is, **at least 110 °C**.

| 3D-printing material | Suitable |
|---|---|
| PLA | No: softens at about 55–60 °C |
| PETG | No: softens at about 70–80 °C |
| ABS, ASA | No, unless the grade is rated for 110 °C or more: standard grades soften at about 90–100 °C |
| Polycarbonate (PC) | Yes |
| Nylon (PA) | Yes, for grades rated for 110 °C or more |

Check the heat-deflection temperature in your filament's data sheet, since blends vary.
