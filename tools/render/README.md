# Board images for the manual

Every board image in the two manuals is rendered from the board's KiCad PCB file. The commands below
make the 2 Channel DC to DC Converter's images. Add `1ch` to a `render.py`, `diagrams.py` or
`mechanical.py` command for the 1 Channel DC to DC Converter: it reads `scene-1ch.json`, writes files
starting `1ch_`, and they go in `docs/images/1ch/` under the same names.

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

`scene.json` here was extracted from PCB rev H with H49, H52 and H53 (2026-12-17 upload). Re-run `scene.py` after any layout change.

`scene-1ch.json` was extracted from PCB Rev A (2026-12-22) with `python3 scene.py <PCB file> scene-1ch.json`. Its front labels were then set to the final wording: `12-30V` at the input, and `1 Channel`, `DC to DC`, `Converter` on three lines (y = 130.3, 132.7 and 135.1 mm). Once the PCB file has these labels, a new extraction needs no edit.

`mechanical.py` reads the outline, the mounting holes and the connector positions from `scene.json`. The component heights in its `HEIGHTS` table are nominal body heights from the part data; update them if a part changes.

Needs Python 3 with numpy and Pillow; nothing else.
