"""Full-size paper print of the board's holes, to try real plugs, sockets and spacers before ordering. plug_print.py out.pdf"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent / "pcb"))
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from shapely.geometry import Polygon
import geom, spec
c = canvas.Canvas(sys.argv[1], pagesize=A4); PW, PH = A4[0] / mm, A4[1] / mm; X0, Y0 = (PW - spec.W) / 2, 62
NAMES = dict(J2="J2 battery\n505578-0971", J3="J3 rocker\n505575-0871", J6="J6 left\n505578-0471", J7="J7 right\n505578-0471", J8="J8 woofer\n505578-0571", J12="J12 expansion", J13="J13 microphone", J9="J9 6.35 mm", J10="J10 3.5 mm", J11="J11 4.4 mm", J5="J5 aux in", J1="J1 USB-C", J4="J4 debug", SW1="SW1 volume", SW2="SW2 power")
P = geom.pads()


def T(x, y, s, size=7, a=0, mid=True):
    c.saveState(); c.translate(x * mm, (PH - y) * mm); c.rotate(a); c.setFont("Helvetica", size); (c.drawCentredString if mid else c.drawString)(0, -size * .35, s); c.restoreState()


def rect(x0, y0, x1, y1, w=.15, dash=()):
    c.setLineWidth(w * mm); c.setDash(*dash); c.rect(x0 * mm, (PH - y1) * mm, (x1 - x0) * mm, (y1 - y0) * mm); c.setDash()


def hole(x, y, d):
    c.setLineWidth(.1 * mm); w, h = d
    c.roundRect((x - w / 2) * mm, (PH - y - h / 2) * mm, w * mm, h * mm, min(w, h) / 2 * mm)
    for dx, dy in ((.35, 0), (0, .35)):
        c.line((x - dx) * mm, (PH - y - dy) * mm, (x + dx) * mm, (PH - y + dy) * mm)


def draw(refs, ox, oy, names=True):
    for r in refs:
        b = geom.box(r); c.setStrokeColorRGB(.6, .6, .6); rect(ox + b[0], oy + b[1], ox + b[2], oy + b[3], .1, ((1, 1),)); c.setStrokeColorRGB(0, 0, 0)
        for p in P:
            if p["ref"] == r:
                if p["d"][0]:
                    hole(ox + p["x"], oy + p["y"], p["d"])
                else:
                    q = Polygon(p["poly"][0]).bounds; rect(ox + q[0], oy + q[1], ox + q[2], oy + q[3], .1)
        if names:          # beside the part, towards the middle of the board
            s = NAMES[r].split("\n"); mx, my = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
            side = "l" if b[0] < 2 else "r" if b[2] > 99 else "t" if my < 45 else "b"
            for i, q in enumerate(s):
                if side in "lr":
                    w = c.stringWidth(q, "Helvetica", 6) / mm; T(ox + (b[2] + 1 if side == "l" else b[0] - 1 - w), oy + my + 2.8 * i, q, 6, mid=False)
                else:
                    T(ox + mx, oy + (b[3] + 2 + 2.8 * i if side == "t" else b[1] - 2 - 2.8 * (len(s) - 1 - i)), q, 6)


def ruler():
    y = PH - 14; c.setLineWidth(.15 * mm); c.line(X0 * mm, 14 * mm, (X0 + 100) * mm, 14 * mm)
    for i in range(101):
        c.line((X0 + i) * mm, 14 * mm, (X0 + i) * mm, (14 + (4 if i % 10 == 0 else 2)) * mm)
    T(PW / 2, y + 5, "Check line: measure it. It must be 100.0 mm long. If not, print again at 100 % (not 'fit to page').", 8)


T(PW / 2, 14, "Desktop speaker board v1.0: hole pattern at full size, seen from the top", 13)
for i, s in enumerate(("1. Print at 100 % on A4 and measure the check line at the bottom.", "2. Stick the page on foam or thick card and push the real plugs' pins and pegs through the marked holes.",
                       "3. Every pin must sit in the middle of its hole. The dashed boxes are the room kept free for each part.", "4. The mating plug, with its wires, must still go in and out by hand between its neighbours.")):
    T(X0 - 30, 24 + 5 * i, s, 8.5, mid=False)
c.setLineWidth(.25 * mm); c.roundRect(X0 * mm, (PH - Y0 - spec.H) * mm, spec.W * mm, spec.H * mm, 2 * mm)
draw(NAMES, X0, Y0)
for x, y in spec.HOLES:
    hole(X0 + x, Y0 + y, (3.2, 3.2)); T(X0 + x, Y0 + y - 2.6, "M3", 5)
T(PW / 2, Y0 - 6, "front of the speaker", 8); T(PW / 2, Y0 + spec.H + 8, "rear", 8)
T(PW / 2, Y0 + spec.H + 18, "Molex plugs: soldered on top, no holes. Lay the real plugs on their pads. Sizes are from Molex's drawings, not checked against a real plug.", 8)
ruler(); c.showPage(); c.save(); print("saved", sys.argv[1])
