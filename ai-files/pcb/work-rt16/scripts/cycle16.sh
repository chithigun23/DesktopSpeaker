#!/bin/sh
# cycle16.sh IN_STEM PLAN OUT_STEM : text edit (edit.py) -> refill (KiCad python, pristine pro + RT-16.kicad_dru beside)
#   -> kicad-cli DRC -> geo export. Windows port of work-route15 cycleA.sh (RT-16, 2026-12-11).
set -e
W=$(cd "$(dirname "$0")/.." && pwd); cd "$W"
H=../../helpers
KPY="/c/Program Files/KiCad/10.0/bin/python.exe"; KCLI="/c/Program Files/KiCad/10.0/bin/kicad-cli.exe"
VPY=${VPY:?set VPY to a python with numpy and shapely}
IN=$1; PLAN=$2; OUT=$3
"$VPY" scripts/edit.py $IN.kicad_pcb $PLAN $OUT-raw.kicad_pcb t/$OUT.edit.json
cp -f base.kicad_pro $OUT-raw.kicad_pro; cp -f RT-16.kicad_dru $OUT-raw.kicad_dru
"$KPY" -I $H/route_oct_refill.py $OUT-raw.kicad_pcb $OUT.kicad_pcb | tail -1
cp -f base.kicad_pro $OUT.kicad_pro; cp -f RT-16.kicad_dru $OUT.kicad_dru
rm -f $OUT-raw.kicad_pro $OUT-raw.kicad_dru $OUT-raw.kicad_prl $OUT.kicad_prl $OUT-raw.kicad_pcb
"$KCLI" pcb drc --severity-all --format json --all-track-errors -o $OUT.drc.json $OUT.kicad_pcb | tail -1
"$KPY" -I $H/route_oct_export.py $OUT.kicad_pcb $OUT.geo.json | tail -1
rm -f $OUT.kicad_prl
"$VPY" scripts/drcsum.py $OUT.drc.json
"$VPY" scripts/uncdiff.py $IN.drc.json $OUT.drc.json | head -3
