# Microphone board for the desktop speaker

v1.0, 20.8 x 17.75 mm, 2 layers, 1.0 mm. Plugs into J13 of the speaker board. Why and how: `../ai-files/reports/mic-board-2026-12-25.md`. Not ordered or built.

The schematic and the board are drawn by `generator/`, so a change made in KiCad is lost at the next build:

1. `python generator/make_lib.py`: symbols, footprints and 3D models. Only when a part changes.
2. `python generator/build.py`: schematic, with its checks and the PDF.
3. `"C:/Program Files/KiCad/10.0/bin/python.exe" generator/board.py`: the board.
4. `bash generator/check.sh FOLDER`: design rules, 3D models, pictures.
5. `python generator/order.py FOLDER`: files for the board maker.
