"""Drawing helpers shared by the v2 sheets. Grid units of 2.54 mm, y down (see schgen.py)."""
from schgen import BIG, C0402, C0603, C0805, C1206, R0402, R0603, Sheet

DATE = "2026-12-24"
C1210 = "Capacitor_SMD:C_1210_3225Metric"
SHEETS = {}
RAIL = {"+3V3": "power:+3V3", "+5V": "power:+5V"}   # every other rail uses the plain VCC arrow with its own name

# value: note drawn beside the part. Voltages and currents are from the makers' data sheets
CLAMPS = {
    "SMBJ17CA": "Clamps at 27.6 V (21.7 A)",
    "TVS2200DRVR": "Clamps at 28 V (40 A)",
    "TPD4E05U06DQAR": "Clamps at 10 V (1 A)",
    "ESD2CANFD24DBZRQ1": "Clamps at 37 V (3.5 A)",
    "PESD5V0S2BT": "Clamps at 14 V (12 A)",
    "B340A-13-F": "Clamps at -0.5 V (3 A)",
    "BAT54W": "Clamps at 5.5 V (30 mA)",
}


def sheet(name, title, paper="A3"):
    def deco(f):
        def make():
            s = Sheet(name, title, DATE, paper=paper)
            s.clamped = set()
            s.text(5, 4, title, 2, True)
            f(s)
            shift(s, [0] * 6, 0, 2)   # clear of the page border
            return s
        SHEETS[name] = make
        return make
    return deco


def pwr(s, net, x, y):
    """supply arrow; joins every sheet by name"""
    o = s.sym(RAIL.get(net, "power:VCC"), "#PWR", net, x, y, hide_ref=True, rp=(x, y - 2.4, None), vp=(x, y - 1.7, None))
    s.pin(net, o, 1)


def chip(s, libid, value, x, y, below, dx=0.6, **k):
    """IC with its reference and value under the body, right of the ground pin"""
    return s.sym(libid, "U", value, x, y, rp=(x + dx, y + below, "left"), vp=(x + dx, y + below + 0.8, "left"), mpn=k.pop("mpn", value), **k)


def pins(s, u, **nets):
    for net, p in nets.items():
        s.pin(NAMES.get(net, net), u, *(p if isinstance(p, tuple) else (p,)))


NAMES = dict(P3V3="+3V3", P5V="+5V", P3V3A="+3V3A", HPP="+4V5", HPN="-4V5")


def across(s, kind, value, x, y, a, b, **k):
    """horizontal two-pin part centred on x: left pin on net a, right pin on net b"""
    if kind in "RC":
        k.setdefault("fp", ({"R": R0603, "C": C0603} if s.name in BIG else {"R": R0402, "C": C0402})[kind])
    up = 2.1 if kind == "C" else 1.8
    o = s.sym({"R": "Device:R", "C": "Device:C", "F": "Device:Fuse"}[kind], kind, value, x, y, rot=90, rp=(x, y - up, None), vp=(x, y - up + 0.7, None), **k)
    left = min(("1", "2"), key=lambda p: o.p(p)[0])
    s.pin(a, o, left)
    s.pin(b, o, "2" if left == "1" else "1")
    return o


def clamp(s, o, x, y, value=None):
    """the note that every clamping part must have"""
    s.text(x, y, CLAMPS[value or o.value])
    s.clamped.add(o.ref)


def polar(s, value, x, ytop, net, fp, mpn, note):
    o = s.sym("Device:C_Polarized", "C", value, x, ytop + 1.5, fp=fp, mpn=mpn, note=note, rp=(x + 1.2, ytop + 1.1, "left"), vp=(x + 1.2, ytop + 1.9, "left"))
    s.pin(net, o, 1)
    s.pin("GND", o, 2)
    s.gnd(x, ytop + 3)
    return o


def shift(s, first, dx, dy):
    """move everything drawn since `first` = mark(s)"""
    a, b, c_, d, e, f = first
    for o in s.parts[a:]:
        o.x, o.y, o.rp, o.vp = o.x + dx, o.y + dy, (o.rp[0] + dx, o.rp[1] + dy, o.rp[2]), (o.vp[0] + dx, o.vp[1] + dy, o.vp[2])
    s.wires[b:] = [tuple((x + dx, y + dy) for x, y in w) for w in s.wires[b:]]
    s.labels[c_:] = [(l[0], l[1] + dx, l[2] + dy, *l[3:]) for l in s.labels[c_:]]
    s.tags[d:] = [(t[0], t[1] + dx, t[2] + dy, t[3]) for t in s.tags[d:]]
    s.ncs[e:] = [(x + dx, y + dy) for x, y in s.ncs[e:]]
    s.texts[f:] = [(t[0] + dx, t[1] + dy, *t[2:]) for t in s.texts[f:]]


def mark(s):
    return [len(l) for l in (s.parts, s.wires, s.labels, s.tags, s.ncs, s.texts)]
