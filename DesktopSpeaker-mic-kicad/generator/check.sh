#!/bin/bash
# Design rule check, part models and pictures, side by side. bash generator/check.sh OUTFOLDER
cd "$(dirname "$0")/.."; O=$1; mkdir -p "$O"; K="C:/Program Files/KiCad/10.0/bin"; B=DesktopSpeaker-mic.kicad_pcb
"$K/kicad-cli.exe" pcb drc --schematic-parity --severity-all --format json -o "$O/drc.json" $B > "$O/drc.txt" 2>&1 &
"$K/python.exe" C:/Users/chith/claude-library/tools/check_3d.py $B > "$O/3d.txt" 2>&1 &
for s in top bottom; do "$K/kicad-cli.exe" pcb render --use-board-stackup-colors --side $s --zoom 0.9 -w 1100 -h 950 -o "$O/$s.png" $B > /dev/null 2>&1 & done
wait
python ../DesktopSpeaker-v2-kicad/generator/pcb/drc.py "$O/drc.json"; tail -3 "$O/drc.txt"; cat "$O/3d.txt"
