"""Changes to footprints in lib/DS2.pretty after the layout review, 2026-12-24. Safe to run again.
- TAS5825M: thermal pad paste cut out round the 13 vias that copper.py puts there (EPVIAS)
- TPS25730D: pads 20 and 23 are 1.1 instead of 1.2 mm long, so 0.225 mm apart (JLC wants 0.15)
- PJ-307: 1.0 mm holes for its 0.8 mm pegs
- GT-3321667P-01: the 4.4 mm socket, from G-Switch's drawing C-GT03321667P-01 A0 (nose to +x, origin on the axis at the front face of the body)"""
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


def jack(t):
    for p in t:
        if isp(p) and p[2] == "np_thru_hole":
            get(p, "size")[1:] = ["1", "1"]; get(p, "drill")[1:] = ["1"]
    return t


def jack44():
    """top view of the drawing turned by 180 degrees. Slots 1.4 x 0.5 in pads 1.9 x 1.0, pegs 1.2.
    The pins are 0.8 mm long, half the board: so there is paste on top, and more solder goes into the slots from below"""
    n = "Jack_4.4mm_G-Switch_GT-3321667P-01"
    P = [(1, 2.6, 3.25), (3, 5.3, 3.25), (5, 8, 3.25), (2, 3.1, -3.25), (4, 5.8, -3.25), (6, 8.5, -3.25), (11, 11.75, 4.05), (11, 11.75, -4.05), (7, 16.5, 3.45), (10, 16.5, 1.95), (9, 16.5, -1.6), (8, 16.5, -3.45)]
    o = [f'(footprint "{n}"', '(version 20260206)', '(generator "fix_footprints")', '(layer "F.Cu")', '(descr "4.4 mm 5-pole headphone socket, G-Switch GT-3321667P-01, right angle, through hole")', '(attr through_hole)']
    for k, v, y, l in (("Reference", "REF**", -5.6, "F.SilkS"), ("Value", n, 5.6, "F.Fab")):
        o.append(f'(property "{k}" "{v}" (at -8.5 {y} 0) (layer "{l}") (effects (font (size 1 1) (thickness 0.15))))')
    rect = lambda x0, y0, x1, y1, l, w: o.append(f'(fp_rect (start {x0} {y0}) (end {x1} {y1}) (stroke (width {w}) (type solid)) (fill no) (layer "{l}"))')
    rect(-17, -4.15, 0, 4.15, "F.Fab", .1); rect(0, -3.25, 3.5, 3.25, "F.Fab", .1); rect(-17.7, -4.6, 3.75, 4.6, "F.CrtYd", .05)
    for y in (-4.3, 4.3):
        for a, b in ((-10.4, -.35), (-15.3, -13.1)):
            o.append(f'(fp_line (start {a} {y}) (end {b} {y}) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))')
    for k, x, y in P:
        o.append(f'(pad "{k}" thru_hole oval (at {-x} {y}) (size 1.9 1) (drill oval 1.4 0.5) (layers "*.Cu" "*.Mask" "F.Paste"))')
    for x, y in ((6, 0), (13.5, 1.65)):
        o.append(f'(pad "" np_thru_hole circle (at {-x} {y}) (size 1.2 1.2) (drill 1.2) (layers "*.Cu" "*.Mask"))')
    (L / f"{n}.kicad_mod").write_text("\n\t".join(o) + "\n)\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    edit("TAS5825MRHBR", tas); edit("Texas_REF0038A_WQFN-38-2EP_6x4mm_P0.4_Drill0.3", pd); edit("PJ-307", jack); jack44()
