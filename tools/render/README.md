# Board images for the manual

Every board image in `docs/images/` is rendered from the board's KiCad PCB file.

```
python3 scene.py DC_to_DC.kicad_pcb    # writes scene.json (front-side geometry)
python3 render.py hero                 # board_3d.png: 3/4 view, display showing 24
python3 render.py pinout               # pinout_headers.png: J3/J4 top view with pin labels
python3 diagrams.py positions          # board_positions.png: top view, connectors, LEDs, display, ADDR jumper
python3 diagrams.py power              # pinout_power.png: J1 DC input and J2 Channel B output
python3 mechanical.py                  # mechanical.png: outline, holes, connector positions, heights
```

Copy the outputs to `docs/images/` as follows:

| Output | Copy to |
|---|---|
| `board_3d.png` | `board.png` |
| `pinout_headers.png` | `pinout-headers.png` |
| `board_positions.png` | `board-positions.png` |
| `pinout_power.png` | `pinout-power.png` |
| `mechanical.png` | `mechanical.png` |

`scene.json` here was extracted from PCB rev H with H49 and H52 (2026-12-08, 20:12 upload). Re-run `scene.py` after any layout change.

`mechanical.py` reads the outline, the mounting holes and the connector positions from `scene.json`. The component heights in its `HEIGHTS` table are nominal body heights from the part data; update them if a part changes.

Needs Python 3 with numpy and Pillow; nothing else.
