"""Order files from the finished board: gerber zip, drills, position file, assembly drawing, parts lists. order.py OUTFOLDER"""
import collections
import csv
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
import pymupdf
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; BOARD = ROOT / "DesktopSpeaker-v2.kicad_pcb"; OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
CLI = "C:/Program Files/KiCad/10.0/bin/kicad-cli.exe"; NAME = "DesktopSpeaker"
VER = re.search(r'\(rev "([^"]+)"\)', BOARD.read_text(encoding="utf-8")[:4000]).group(1)
LAYERS = {"F.Cu": ("L1_Parts", "gtl"), "In1.Cu": ("L2_GND", "g1"), "In2.Cu": ("L3_GND_SYS", "g2"), "B.Cu": ("L4_Signals", "gbl"), "F.Mask": ("F_Mask", "gts"), "B.Mask": ("B_Mask", "gbs"),
          "F.Paste": ("F_Paste", "gtp"), "F.Silkscreen": ("F_Silkscreen", "gto"), "B.Silkscreen": ("B_Silkscreen", "gbo"), "Edge.Cuts": ("Edge_Cuts", "gm1")}


def run(*a):
    subprocess.run([CLI, "pcb", "export", *map(str, a), str(BOARD)], check=True, capture_output=True, text=True)


tmp = Path(tempfile.mkdtemp())
run("gerbers", "--subtract-soldermask", "-l", ",".join(LAYERS), "-o", tmp)
run("drill", "--format", "excellon", "--excellon-separate-th", "--excellon-units", "mm", "--excellon-oval-format", "alternate", "-o", str(tmp) + "/")
run("pos", "--format", "csv", "--units", "mm", "--side", "front", "--exclude-dnp", "-o", OUT / "positions.csv")
run("pdf", "--mode-single", "-l", "F.Fab,Edge.Cuts", "--exclude-value", "--crossout-DNP-footprints-on-fab-layers", "--scale", "1.8", "-o", tmp / "asm.pdf")
d = pymupdf.open(tmp / "asm.pdf"); d[0].insert_text((40, 30), f"Desktop speaker board v{VER}: assembly drawing, parts side", fontsize=12); d.save(OUT / "assembly.pdf"); d.close(); (tmp / "asm.pdf").unlink()
z = OUT / f"{NAME}_v{VER}_gerbers.zip"; z.unlink(missing_ok=True); got = []
with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as f:
    for p in sorted(tmp.iterdir()):
        if p.suffix == ".gbrjob":
            continue
        n = next((f"{NAME}-{a}.{e}" for l, (a, e) in LAYERS.items() if p.stem.endswith("-" + l.replace(".", "_")) and p.suffix == "." + e), None) or (f"{NAME}-NPTH.drl" if "NPTH" in p.name else f"{NAME}-PTH.drl" if p.suffix == ".drl" else None)
        assert n, p.name
        f.write(p, n); got.append(n)
assert len(got) == len(LAYERS) + 2 == len(set(got)), got
for k in ("PTH", "NPTH"):
    t = next(p for p in tmp.iterdir() if p.name.endswith("-" + k + ".drl")).read_text(); tool = {}; n = collections.Counter(); slots = collections.Counter(); cur = None
    for l in t.splitlines():
        if m := re.match(r"T(\d+)C([\d.]+)", l):
            tool[m[1]] = m[2]
        elif m := re.match(r"T(\d+)$", l):
            cur = m[1]
        elif "G85" in l:
            slots[tool[cur]] += 1
        elif l.startswith("X"):
            n[tool[cur]] += 1
    print(k, "round", dict(n), "slots", dict(slots))
B = ROOT.parent / "ai-files/bom/v2"
for s in ("lcsc", "mouser", "digikey"):
    rows = list(csv.DictReader(open(B / f"{s}.csv", encoding="utf-8-sig"))); keep = ["Order number", "Part number", "Quantity", "Needed", "Used at", "AUD each", "AUD total", "Stock"]
    with open(OUT / f"{s}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, keep, extrasaction="ignore"); w.writeheader(); w.writerows(rows)
    print(s, len(rows), round(sum(float(r["AUD total"]) for r in rows), 2))
shutil.rmtree(tmp); print(z, len(got), "files")
