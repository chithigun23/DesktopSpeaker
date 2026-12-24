#!/bin/sh
# From placement.json and routes.json to a stitched and checked board. all.sh OUTFOLDER
O=$1; K="/c/Program Files/KiCad/10.0/bin"; B=../../DesktopSpeaker-v2.kicad_pcb
drc() { "$K/kicad-cli.exe" pcb drc --refill-zones --save-board --schematic-parity --severity-all --format json -o "$O/drc.json" $B | grep Found; }
python overlap.py && python copper.py | tail -1 && python hot.py | tail -4 && python stitch.py || exit 1
"$K/python.exe" board.py make >/dev/null && drc >/dev/null && "$K/python.exe" board.py dump "$O/dump.json" >/dev/null && python stitch.py "$O/dump.json" || exit 1
"$K/python.exe" board.py make || exit 1
drc; python drc.py "$O/drc.json" all 8 | cut -c1-300
"$K/python.exe" board.py dump "$O/dump.json"
