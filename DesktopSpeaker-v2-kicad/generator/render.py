"""Exports the drawings to ai-files/DesktopSpeaker-v2-preview.pdf, and page images to a folder given as argument"""
import sys
from build import PROJECT, V2
from check import kicad
pdf = V2.parent / "ai-files/DesktopSpeaker-v2-preview.pdf"
kicad("sch", "export", "pdf", "-o", pdf, V2 / f"{PROJECT}.kicad_sch")
if len(sys.argv) > 1:
    import pymupdf
    for i, p in enumerate(pymupdf.open(pdf)):
        p.get_pixmap(dpi=125).save(f"{sys.argv[1]}/p{i}.png")
