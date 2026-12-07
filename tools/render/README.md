# Board images for the manual

`docs/images/board.png` and `docs/images/pinout-headers.png` are rendered from the board's KiCad PCB file.

```
python3 scene.py DC_to_DC.kicad_pcb    # writes scene.json (front-side geometry)
python3 render.py hero                 # board_3d.png: 3/4 view, display showing 24
python3 render.py pinout               # pinout_headers.png: J3/J4 top view with pin labels
```

`scene.json` here was extracted from PCB rev G (2026-12-07). Re-run `scene.py` after a layout change,
then copy the two PNG files to `docs/images/` (board.png and pinout-headers.png).
Needs Python 3 with numpy and Pillow; nothing else.
