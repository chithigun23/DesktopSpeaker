# Desktop Speaker v2 (schematic and PCB)

The board itself is **v1.0**: it is the first one to be made, and the number only goes up for a change needed after testing a made board. "v2" in folder names means the second design.

Started 2026-12-24 after the project review (`../ai-files/reports/project-review-v2-2026-12-24.md`). The old design in `../DesktopSpeaker-kicad/` is untouched. The PCB is laid out (100 x 90 mm, 4 layers), not ordered or built: `../ai-files/reports/v2-pcb-layout-2026-12-24.md`.

Open `DesktopSpeaker-v2.kicad_pro` in KiCad 10, or read `../ai-files/DesktopSpeaker-v2-preview.pdf`. Why each part and value was chosen: `../ai-files/reports/v2-design-basis-2026-12-24.md`.

**The sheets are drawn by the Python files in `generator/`.** A change made in KiCad is lost at the next build, so change the generator, or tell Claude what you changed in KiCad so it can be carried over.

- `python generator/build.py` draws all sheets.
- `python generator/check.py` compares KiCad's own netlist with the intended connections, and runs the electrical rules, footprint, clamp-note and tidiness checks.
- `python generator/render.py [folder]` updates the preview PDF, and saves page images if a folder is given.
- `python generator/make_lib.py` rebuilds `lib/DS2.kicad_symdir`. Only needed when a symbol changes; it reads the old project, `Documents/electronics-blocks` and `Documents/kicad-library`.

**The PCB is drawn the same way**, by `generator/pcb/` (run from that folder):

- `board.py parts` with KiCad's Python, after every schematic change.
- `placement.json` holds all part positions, `copper.py` the power areas.
- `route.py 400 60 2 warm` routes, going on from the last result; leave out `warm` to start fresh. Repeat until it reports no problem. Needs g++, numpy and shapely. Then `smooth.py 5` straightens the lines and widens them where there is room.
- `all.sh OUTFOLDER` stitches the ground, builds the board and runs the design rules (about 4 minutes, let it finish: the copper is filled in the last step). Then `audit.py`, `current.py` and `sliver.py` on `OUTFOLDER/dump.json`.
- `order.py OUTFOLDER` makes the gerbers, drills, position file and shop lists. `../bom.py` prices the parts (shops and order numbers: `shops.json`), `../plug_print.py out.pdf` makes the full-size hole print.

`generator/schgen.py` is a copy from the electronics-blocks repo (648c04b), adapted.
