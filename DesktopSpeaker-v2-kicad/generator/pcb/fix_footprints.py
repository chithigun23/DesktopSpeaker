"""Changes to footprints in lib/DS2.pretty after the layout review, 2026-12-24. Safe to run again.
- TAS5825M: thermal pad paste cut out round the 13 vias that copper.py puts there (EPVIAS)
- TPS25730D: pads 20 and 23 are 1.1 instead of 1.2 mm long, so 0.225 mm apart (JLC wants 0.15)
- TPS25730D: drain pad (40) paste in four strips, clear of its three open vias
- ESP32-WROOM-32E: the vias under it are covered on both sides, so no solder runs into them, and the mask has no closed rings (JLC reads those as a board edge)
- Micro-Lock Plus: paste 0.15 mm past the pads all round. Molex asks for a 0.15 mm stencil, ours is 0.10 for the small chips
- 505575-0771 (microphone, not fitted): no paste
- PJ-307: 1.0 mm holes for its 0.8 mm pegs
- PJ-4R001A-5NGD01: the 4.4 mm socket, from G-Switch's drawing PJ-4R001A-5NGD01 A0, 2025-07-18 (nose to +x, origin on the axis at the front face of the body)"""
import sys
from pathlib import Path
from shapely.geometry import Point, box
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent))
from schgen import dump, parse
L = HERE.parents[1] / "lib/DS2.pretty"
EPVIAS = [(0, 0), (0, .62), (0, -.62), (0, 1.3), (0, -1.3), (.62, 0), (-.62, 0), (1.3, 0), (-1.3, 0)] + [(a, b) for a in (-1.42, 1.42) for b in (-1.42, 1.42)]
get = lambda p, k: next((i for i in p if isinstance(i, list) and i[0] == k), None)
isp = lambda i: isinstance(i, list) and i[0] == "pad"


def edit(name, fn):
    t = parse((L / f"{name}.kicad_mod").read_text(encoding="utf-8"))
    t = t if t[0] == "footprint" else t[0]
    (L / f"{name}.kicad_mod").write_text(dump(fn(t), 0) + "\n", encoding="utf-8", newline="\n")


def tas(t):
    t = [i for i in t if not (isp(i) and i[1] == '""')]; area = 0
    for sx in (-1, 1):
        for sy in (-1, 1):
            a = box(.08, .08, 1.67, 1.67)
            for x, y in EPVIAS:
                a = a.difference(Point(x * sx, y * sy).buffer(.25, 4))
            a = max(getattr(a, "geoms", [a]), key=lambda g: g.area); area += a.area; c = .87
            pts = [["xy", f"{sx * (x - c):.3f}", f"{sy * (y - c):.3f}"] for x, y in a.exterior.coords[:-1]]
            t.append(["pad", '""', "smd", "custom", ["at", str(sx * c), str(sy * c)], ["size", ".3", ".3"], ["layers", '"F.Paste"'], ["options", ["clearance", "outline"], ["anchor", "circle"]],
                      ["primitives", ["gr_poly", ["pts", *pts], ["width", "0"], ["fill", "yes"]]]])
    print(f"paste {area / 3.45 ** 2:.0%} of the pad"); return t


def pd(t):
    for p in t:
        if isp(p) and p[1] in ('"20"', '"23"'):
            get(p, "size")[2] = "1.1"; a = get(p, "at"); a[2] = "0.7125" if float(a[2]) > 0 else "-0.7125"
    return t


def drain(t):
    n = [p for p in t if isp(p) and p[1] == '""' and float(get(p, "at")[1]) > 1]; t = [p for p in t if not any(p is q for q in n)]
    for x in (1.07, 2.05):
        for y in (-.65, .65):
            t.append(["pad", '""', "smd", "roundrect", ["at", str(x), str(y)], ["size", ".48", "1.1"], ["layers", '"F.Paste"'], ["roundrect_rratio", "0.2"]])
    return t


def radio(t):
    for p in t:
        if isp(p) and p[2] == "thru_hole":
            get(p, "layers")[1:] = ['"*.Cu"']
    return t


def plug(t):
    for p in t:
        if isp(p):
            q = get(p, "solder_paste_margin")
            if q: p.remove(q)
            p.append(["solder_paste_margin", "0.15"])
    return t


def bare(t):
    for p in t:
        if isp(p):
            get(p, "layers")[1:] = ['"F.Cu"', '"F.Mask"']
    return t


def jack(t):
    for p in t:
        if isp(p) and p[2] == "np_thru_hole":
            get(p, "size")[1:] = ["1", "1"]; get(p, "drill")[1:] = ["1"]
    return t


def jack44():
    """top view of the drawing, nose to the right. Slots 1.5 x 0.6 in pads 2.0 x 1.1, as the drawing asks. The pins are 2.1 mm long, so they come out under the board"""
    n = "Jack_4.4mm_G-Switch_PJ-4R001A-5NGD01"
    P = [(i + 1, x, 3.45, 0) for i, x in enumerate((1.6, 4.3, 7, 9.7))] + [(i + 5, x, -3.45, 0) for i, x in enumerate((1.6, 4.3, 7, 9.7))] + [(9, 13.75, 4.25, 0), (10, 13.75, -4.25, 0), (11, 17.5, -2.4, 1), (12, 17.5, 2.4, 1)]
    o = [f'(footprint "{n}"', '(version 20260206)', '(generator "fix_footprints")', '(layer "F.Cu")', '(descr "4.4 mm 5-pole headphone socket, G-Switch PJ-4R001A-5NGD01, right angle, through hole")', '(attr through_hole)']
    for k, v, y, l in (("Reference", "REF**", -5.6, "F.SilkS"), ("Value", n, 5.6, "F.Fab")):
        o.append(f'(property "{k}" "{v}" (at -8.5 {y} 0) (layer "{l}") (effects (font (size 1 1) (thickness 0.15))))')
    rect = lambda x0, y0, x1, y1, l, w: o.append(f'(fp_rect (start {x0} {y0}) (end {x1} {y1}) (stroke (width {w}) (type solid)) (fill no) (layer "{l}"))')
    rect(-18.7, -4.15, 0, 4.15, "F.Fab", .1); rect(-16.2, -4.95, -11.2, 4.95, "F.Fab", .1); rect(0, -3.25, 3.5, 3.25, "F.Fab", .1); rect(-19, -5.2, 3.75, 5.2, "F.CrtYd", .05)
    for y in (-4.3, 4.3):
        for a, b in ((-11, -.35), (-18.8, -16.4)):
            o.append(f'(fp_line (start {a} {y}) (end {b} {y}) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))')
    for k, x, y, up in P:
        s = ("1.1 2", "0.6 1.5") if up else ("2 1.1", "1.5 0.6")
        o.append(f'(pad "{k}" thru_hole oval (at {-x} {y}) (size {s[0]}) (drill oval {s[1]}) (layers "*.Cu" "*.Mask"))')
    (L / f"{n}.kicad_mod").write_text("\n\t".join(o) + "\n)\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    edit("TAS5825MRHBR", tas); edit("Texas_REF0038A_WQFN-38-2EP_6x4mm_P0.4_Drill0.3", lambda t: drain(pd(t))); edit("PJ-307", jack); jack44(); edit("ESP32-WROOM-32E_Drill0.3", radio)
    for f in L.glob("Molex_Micro-Lock_Plus_*"):
        edit(f.stem, bare if "505575-0771" in f.stem else plug)
