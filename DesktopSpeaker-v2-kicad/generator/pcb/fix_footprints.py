"""Changes to footprints in lib/DS2.pretty after the layout review, 2026-12-24. Safe to run again.
- TAS5825M: thermal pad paste cut out round the 13 vias that copper.py puts there (EPVIAS)
- TPS25730D: pads 20 and 23 are 1.1 instead of 1.2 mm long, so 0.225 mm apart (JLC wants 0.15)
- PJ-307: 1.0 mm holes for its 0.8 mm pegs. 150141M173100 light: pad rows as in the maker's drawing"""
import sys
from pathlib import Path
from shapely.geometry import Point, box
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent))
from schgen import dump, parse
L = HERE.parents[1] / "lib/DS2.pretty"; STOCK = Path("C:/Program Files/KiCad/10.0/share/kicad/footprints")
EPVIAS = [(0, 0), (0, .62), (0, -.62), (0, 1.3), (0, -1.3), (.62, 0), (-.62, 0), (1.3, 0), (-1.3, 0)] + [(a, b) for a in (-1.42, 1.42) for b in (-1.42, 1.42)]
get = lambda p, k: next((i for i in p if isinstance(i, list) and i[0] == k), None)
isp = lambda i: isinstance(i, list) and i[0] == "pad"


def edit(name, fn, src=None):
    t = parse((src or L / f"{name}.kicad_mod").read_text(encoding="utf-8"))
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


def led(t):
    for p in t:
        if isp(p):
            a = get(p, "at"); print("light pad", p[1], a[1:], get(p, "size")[1:]); a[2] = "0.85" if float(a[2]) > 0 else "-0.85"
    return t


if __name__ == "__main__":
    n = "LED_RGB_Wuerth-PLCC4_3.2x2.8mm_150141M173100"
    edit("TAS5825MRHBR", tas); edit("Texas_REF0038A_WQFN-38-2EP_6x4mm_P0.4_Drill0.3", pd); edit("PJ-307", jack); edit(n, led, STOCK / f"LED_SMD.pretty/{n}.kicad_mod")
