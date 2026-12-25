"""Order files of the microphone board: gerber zip, positions, assembly drawing, and the parts list copied from ai-files/bom/mic. python generator/order.py OUTFOLDER"""
import collections, re, shutil, subprocess, sys, tempfile, zipfile
from pathlib import Path
import pymupdf
ROOT = Path(__file__).resolve().parents[1]; BOARD = ROOT / "DesktopSpeaker-mic.kicad_pcb"; OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
CLI = "C:/Program Files/KiCad/10.0/bin/kicad-cli.exe"; NAME = "DesktopSpeaker-mic"
VER = re.search(r'\(rev "([^"]+)"\)', BOARD.read_text(encoding="utf-8")[:4000]).group(1)
LAYERS = {"F.Cu": ("L1_Parts", "gtl"), "B.Cu": ("L2_GND", "gbl"), "F.Mask": ("F_Mask", "gts"), "B.Mask": ("B_Mask", "gbs"), "F.Paste": ("F_Paste", "gtp"), "F.Silkscreen": ("F_Silkscreen", "gto"), "B.Silkscreen": ("B_Silkscreen", "gbo"), "Edge.Cuts": ("Edge_Cuts", "gm1")}


def start(*a):
    return subprocess.Popen([CLI, "pcb", "export", *map(str, a), str(BOARD)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)


tmp = Path(tempfile.mkdtemp())
jobs = [start("gerbers", "--subtract-soldermask", "-l", ",".join(LAYERS), "-o", tmp),
        start("drill", "--format", "excellon", "--excellon-separate-th", "--excellon-units", "mm", "--excellon-oval-format", "alternate", "-o", str(tmp) + "/"),
        start("pos", "--format", "csv", "--units", "mm", "--side", "front", "--exclude-dnp", "-o", OUT / "positions.csv"),
        start("pdf", "--mode-single", "-l", "F.Fab,Edge.Cuts", "--exclude-value", "--scale", "6", "-o", tmp / "asm.pdf")]
for p in jobs:
    o = p.communicate(timeout=300)[0]; assert p.returncode == 0, o
d = pymupdf.open(tmp / "asm.pdf"); d[0].insert_text((40, 30), f"Desktop speaker microphone board v{VER}: assembly drawing, parts side", fontsize=12); d.save(OUT / "assembly.pdf"); d.close(); (tmp / "asm.pdf").unlink()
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
    t = next(p for p in tmp.iterdir() if p.name.endswith("-" + k + ".drl")).read_text(); tool = {}; n = collections.Counter(); cur = None
    for l in t.splitlines():
        if m := re.match(r"T(\d+)C([\d.]+)", l):
            tool[m[1]] = m[2]
        elif m := re.match(r"T(\d+)$", l):
            cur = m[1]
        elif l.startswith("X"):
            n[tool[cur]] += 1
    print(k, dict(n))
shutil.copy(ROOT.parent / "ai-files/bom/mic/parts-list.csv", OUT / "parts-list.csv"); shutil.rmtree(tmp); print(z, len(got), "files")
