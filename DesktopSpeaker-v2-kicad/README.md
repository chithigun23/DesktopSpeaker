# Desktop Speaker v2 (schematic)

Started 2026-12-24 after the project review (`../ai-files/reports/project-review-v2-2026-12-24.md`). The old design in `../DesktopSpeaker-kicad/` is untouched. There is no PCB layout yet, on purpose.

Open `DesktopSpeaker-v2.kicad_pro` in KiCad 10, or read `../ai-files/DesktopSpeaker-v2-preview.pdf`. Why each part and value was chosen: `../ai-files/reports/v2-design-basis-2026-12-24.md`.

**The sheets are drawn by the Python files in `generator/`.** A change made in KiCad is lost at the next build, so change the generator, or tell Claude what you changed in KiCad so it can be carried over.

- `python generator/build.py` draws all sheets.
- `python generator/check.py` compares KiCad's own netlist with the intended connections, and runs the electrical rules, footprint, clamp-note and tidiness checks.
- `python generator/render.py [folder]` updates the preview PDF, and saves page images if a folder is given.
- `python generator/make_lib.py` rebuilds `lib/DS2.kicad_symdir`. Only needed when a symbol changes; it reads the old project, `Documents/electronics-blocks` and `Documents/kicad-library`.

`generator/schgen.py` is a copy from the electronics-blocks repo (648c04b), adapted.
