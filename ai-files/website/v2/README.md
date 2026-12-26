# Speaker page on the internal website

Source of `/desktopSpeaker/`, the page of the second design. The first design's page is in `../desktopSpeaker-site/` and on the site under `/desktopSpeaker/v1/`.

- `page.html` holds the text. **Change it here, not on the website.** `build.py` adds the diagram, parts list, files and reports.
- `model.py` makes the 3D model from `ai-files/cad/v17`. Run it again after a change to the box or board.

Build into an empty folder, look at it, then copy that folder over `desktopSpeaker` on the website share. Leave the `v1` folder there alone.

1. Board pictures, with KiCad's `kicad-cli`, into one folder: `pcb render --use-board-stackup-colors --background transparent -w 2200 -h 2000 --zoom 0.9 --side top` as `board-top.png`, the same with `--side bottom` as `board-bottom.png`, and `--side top --rotate "-35,0,25" -h 1500` as `board-view.png`.
2. `python model.py speaker.bin`
3. `python build.py OUTFOLDER speaker.bin PICTUREFOLDER`

Prices that aren't in the parts list (boards, stencil, delivery, leads, drivers) are typed into `page.html` and in the total in `build.py`.
