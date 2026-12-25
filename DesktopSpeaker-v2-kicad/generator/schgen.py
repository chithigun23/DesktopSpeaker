"""Small KiCad schematic writer. Copied from electronics-blocks/tools/schgen.py (2026-12-24) and adapted for this project. Coordinates are in grid units of 2.54 mm, y down.

Internal nodes are drawn as wires, not labels, so a block has no net names that could clash.
Each block also states which pins belong together (nets()), and check.py compares that with the
netlist KiCad itself extracts. Derived from kigen.py in the camera project.
"""
import copy, re, uuid
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
STOCK = Path("C:/Program Files/KiCad/10.0/share/kicad/symbols")
if not STOCK.is_dir():
    STOCK = Path("/usr/share/kicad/symbols")
OWN = {"DS2": REPO / "lib" / "DS2.kicad_symdir"}
G = 2.54
NS = uuid.UUID("0f6b1f0e-7a52-4d0b-9a53-2f7f2f2a9c10")


def uid(*k):
    return str(uuid.uuid5(NS, "/".join(map(str, k))))


def q(s):
    return '"' + str(s).replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'


def n(v):
    return f"{v:.4f}".rstrip("0").rstrip(".") if abs(v) > 1e-9 else "0"


def parse(t):
    st = [[]]
    for k in re.findall(r'"(?:\\.|[^"\\])*"|[()]|[^\s()]+', t):
        if k == "(":
            st.append([])
        elif k == ")":
            x = st.pop()
            st[-1].append(x)
        else:
            st[-1].append(k)
    return st[0][0]


def dump(x, ind=0):
    if not isinstance(x, list):
        return x
    if all(not isinstance(i, list) for i in x):
        return "(" + " ".join(x) + ")"
    s = "(" + x[0]
    for i in x[1:]:
        s += (" " + i) if not isinstance(i, list) else "\n" + "\t" * (ind + 1) + dump(i, ind + 1)
    return s + "\n" + "\t" * ind + ")"


_libs = {}


def lib(name):
    if name not in _libs:
        p = OWN.get(name) or STOCK / f"{name}.kicad_sym"
        files = sorted(p.glob("*.kicad_sym")) if p.is_dir() else [p]   # one file per part, or one library file
        _libs[name] = {s[1].strip('"'): s for f in files for s in parse(f.read_text(encoding="utf-8"))
                       if isinstance(s, list) and s[0] == "symbol"}
    return _libs[name]


class SymDef:
    def __init__(self, libid):
        l, name = libid.split(":")
        s = copy.deepcopy(lib(l)[name])
        ext = [x[1].strip('"') for x in s if isinstance(x, list) and x[0] == "extends"]
        if ext:
            props = {x[1]: x for x in s if isinstance(x, list) and x[0] == "property"}
            out = []
            for x in copy.deepcopy(lib(l)[ext[0]]):
                if isinstance(x, list) and x[0] == "property" and x[1] in props:
                    x = props.pop(x[1])
                if isinstance(x, list) and x[0] == "symbol":
                    x[1] = q(name + x[1].strip('"')[len(ext[0]):])
                out.append(x)
            k = max(i for i, x in enumerate(out) if isinstance(x, list) and x[0] == "property")
            out[k + 1:k + 1] = list(props.values())
            s = out
        s[1] = q(libid)
        self.sx, self.pins = s, {}
        for u in s:
            if isinstance(u, list) and u[0] == "symbol":
                for p in u:
                    if isinstance(p, list) and p[0] == "pin":
                        d = {x[0]: x for x in p if isinstance(x, list)}
                        self.pins[d["number"][1].strip('"')] = (d["name"][1].strip('"'), p[1], [float(v) for v in d["at"][1:]])
        self.fp = next((x[2].strip('"') for x in s if isinstance(x, list) and x[:2] == ["property", '"Footprint"']), "")


class Part:
    late = False     # numbered after all others, so adding it does not change their numbers. 2: after those
    def __init__(self, d, ref, x, y, rot):
        self.d, self.ref, self.x, self.y, self.rot = d, ref, x, y, rot

    def p(self, pin):
        px, py, _ = self.d.pins[str(pin)][2]
        c, s = {0: (1, 0), 90: (0, 1), 180: (-1, 0), 270: (0, -1)}[self.rot]
        return round(self.x + (px * c - py * s) / G, 3), round(self.y - (px * s + py * c) / G, 3)


R0402, C0402, C0603 = "Resistor_SMD:R_0402_1005Metric", "Capacitor_SMD:C_0402_1005Metric", "Capacitor_SMD:C_0603_1608Metric"
R0603 = "Resistor_SMD:R_0603_1608Metric"
BIG = {"Battery", "MCU", "Radio", "Controls", "Aux_in", "Headphones"}     # 0603 parts on these sheets, easier to place by hand. The rest keep 0402: they must sit tight against a power chip
C0805, C1206 = "Capacitor_SMD:C_0805_2012Metric", "Capacitor_SMD:C_1206_3216Metric"


class Sheet:
    """One schematic page. sheets: optional child sheet symbols (used by the example project)."""

    def __init__(self, name, title, date, notes=(), paper="A4"):
        self.name, self.title, self.date, self.notes, self.paper = name, title, date, notes, paper
        self.uuid = uid(name)
        self.parts, self.wires, self.labels, self.texts, self.ncs, self.children, self.tags = [], [], [], [], [], [], []
        self.used, self.cnt, self.expect = {}, {}, {}
        self.npwr = 0

    # placing
    def sym(self, libid, pre, value, x, y, rot=0, fp=None, mpn=None, note=None, rp=None, vp=None, dnp=False, hide_ref=False):
        d = self.used.setdefault(libid, SymDef(libid))
        if pre.startswith("#"):
            self.npwr += 1
            ref = f"{pre}{self.npwr:02d}"
        else:
            self.cnt[pre] = self.cnt.get(pre, 0) + 1
            ref = f"{pre}{self.cnt[pre]}"
        o = Part(d, ref, x, y, rot)
        o.libid, o.value, o.fp, o.mpn, o.note, o.dnp, o.hide_ref = libid, value, d.fp if fp is None else fp, mpn, note, dnp, hide_ref
        o.rp = rp or (x + 0.75, y - 0.4, "left")
        o.vp = vp or (x + 0.75, y + 0.4, "left")
        self.parts.append(o)
        return o

    def ic(self, libid, value, x, y, top, left, **k):
        return self.sym(libid, "U", value, x, y, rp=(x + left, y - top - 1.3, "left"), vp=(x + left, y - top - 0.6, "left"), **k)

    def gnd(self, x, y):
        o = self.sym("power:GND", "#PWR", "GND", x, y, hide_ref=True, rp=(x, y + 2, None), vp=(x, y + 1.6, None))
        self.pin("GND", o, 1)

    def gnd_side(self, x, y, right=False):
        """ground symbol lying on its side, for a row of connector pins"""
        d = 1 if right else -1
        o = self.sym("power:GND", "#PWR", "GND", x, y, rot=90 if right else 270, hide_ref=True, rp=(x + 2 * d, y, None), vp=(x + 1.3 * d, y, "right"))   # KiCad mirrors the text of the right-hand one
        self.pin("GND", o, 1)

    def flag(self, x, y, net):
        o = self.sym("power:PWR_FLAG", "#FLG", "PWR_FLAG", x, y, hide_ref=True, rp=(x, y - 1, None), vp=(x, y - 1.5, None))
        self.pin(net, o, 1)

    def pin(self, net, o, *pins):
        for p in pins:
            self.expect.setdefault(net, set()).add((o.ref, str(p)))

    def v(self, kind, value, x, ytop, a, b, gnd=False, **k):
        """vertical two-pin part, top pin at x,ytop on net a, bottom on net b"""
        libid = {"R": "Device:R", "C": "Device:C"}[kind]
        k.setdefault("fp", ({"R": R0603, "C": C0603} if self.name in BIG else {"R": R0402, "C": C0402})[kind])
        if kind == "C":   # the capacitor symbol is wider than the resistor
            k.setdefault("rp", (x + 1.1, ytop + 1.1, "left"))
            k.setdefault("vp", (x + 1.1, ytop + 1.9, "left"))
        o = self.sym(libid, kind, value, x, ytop + 1.5, **k)
        self.pin(a, o, 1)
        self.pin(b, o, 2)
        if gnd:
            self.gnd(x, ytop + 3)
        return o

    def diode(self, libid, value, x, ytop, a, b="GND", **k):
        o = self.sym(libid, "D", value, x, ytop + 1.5, rot=270, **k)
        top = min(("1", "2"), key=lambda p: o.p(p)[1])
        self.pin(a, o, top)
        self.pin(b, o, "2" if top == "1" else "1")
        self.gnd(x, ytop + 3)
        return o

    def coil(self, value, x, y, a, b, **k):
        o = self.sym("Device:L", "L", value, x, y, rot=90, rp=(x, y - 1.5, None), vp=(x, y - 0.8, None), **k)
        self.pin(a, o, 1)
        self.pin(b, o, 2)
        return o

    # wiring
    def w(self, *pts):
        for a, b in zip(pts, pts[1:]):
            assert a[0] == b[0] or a[1] == b[1], (self.name, a, b)
            if a != b:
                self.wires.append((tuple(map(float, a)), tuple(map(float, b))))

    def stretch(self, x0, dx):
        """make room: move everything right of x0 by dx, wires that cross x0 get longer"""
        m = lambda x: x + dx if x > x0 else x
        for o in self.parts:
            d = m(o.x) - o.x
            o.x, o.rp, o.vp = o.x + d, (o.rp[0] + d, *o.rp[1:]), (o.vp[0] + d, *o.vp[1:])
        self.wires = [((m(a[0]), a[1]), (m(b[0]), b[1])) for a, b in self.wires]
        self.labels = [(l[0], m(l[1]), *l[2:]) for l in self.labels]
        self.texts = [(m(t[0]), *t[1:]) for t in self.texts]
        self.tags = [(t[0], m(t[1]), *t[2:]) for t in self.tags]
        self.ncs = [(m(p[0]), p[1]) for p in self.ncs]

    def port(self, name, x, y, side, shape):
        """hierarchical label; becomes a sheet pin"""
        self.labels.append((name, x, y, 180 if side == "l" else 0, "right" if side == "l" else "left", shape))

    def tag(self, name, x, y, x2=None):
        """net label on a wire, so far-apart pins join by name instead of a long wire. x2: also draw the wire from x to x2 (x is its free end)"""
        if x2 is not None:
            self.w((x, y), (x2, y))
        self.tags.append((name, x, y, x2 is not None and x2 < x))

    def nc(self, o, *pins):
        for p in pins:
            self.ncs.append(o.p(p))

    def text(self, x, y, t, size=1.27, bold=False, red=False):
        self.texts.append((x, y, t, size, bold, red))

    # output
    def _split(self):
        """cut wires where something ends on them, and find junctions"""
        pts = {}
        for a, b in self.wires:
            for p in (a, b):
                pts[p] = pts.get(p, 0) + 1
        pinpts = {}
        for o in self.parts:
            for p in {o.p(k) for k in o.d.pins}:
                pinpts[p] = pinpts.get(p, 0) + 1
        ends = set(pts) | set(pinpts) | {(float(l[1]), float(l[2])) for l in self.labels}
        ends |= {p for c in self.children for p in c["pts"].values()}
        segs = set()
        for a, b in self.wires:
            on = sorted(p for p in ends if (a[0] == b[0] == p[0] and min(a[1], b[1]) <= p[1] <= max(a[1], b[1]))
                        or (a[1] == b[1] == p[1] and min(a[0], b[0]) <= p[0] <= max(a[0], b[0])))
            segs |= {(p, r) for p, r in zip(on, on[1:]) if p != r}
        deg = {}
        for a, b in segs:
            deg[a] = deg.get(a, 0) + 1
            deg[b] = deg.get(b, 0) + 1
        return sorted(segs), sorted(p for p, c in deg.items() if c + pinpts.get(p, 0) >= 3)

    def untidy(self):
        """things that make a drawing hard to read: wires crossing, text on text, text on wires; and wire ends off the grid"""
        segs, _ = self._split()
        hor, ver = [s for s in segs if s[0][1] == s[1][1]], [s for s in segs if s[0][0] == s[1][0]]
        out = [f"wires cross at ({v[0][0]:g}, {h[0][1]:g})" for h in hor for v in ver
               if h[0][0] < v[0][0] < h[1][0] and v[0][1] < h[0][1] < v[1][1]]
        out += [f"wire end off the grid at {p}" for p in sorted({p for s in segs for p in s}) if p[0] * 2 % 1 or p[1] * 2 % 1]
        box = []

        def add(t, x, y, just, size=1.27, up=0.0):
            w, h = len(t) * 0.36 * size, 0.42 * size
            x0 = x if just == "left" else x - w if just == "right" else x - w / 2
            box.append((t, x0, y - h / 2 - up, x0 + w, y + h / 2 - up))
        flip = lambda o, j: {"left": "right", "right": "left"}.get(j) if o.rot in (90, 180) else j   # KiCad mirrors these
        for o in self.parts:
            if not o.hide_ref:
                add(o.ref, *o.rp[:2], flip(o, o.rp[2]))
            add(o.value, *o.vp[:2], flip(o, o.vp[2]))
        for x, y, t, size, *_ in self.texts:
            for i, l in enumerate(t.split("\n")):
                add(l, x, y + 0.3 * size + i * 0.8 * size / 1.27, "left", size)
        for t, x, y, back in self.tags:
            add(t, x, y, "right" if back else "left", up=0.4)
        for l in self.labels:
            add(l[0], l[1] + (0.7 if l[4] == "left" else -0.7), l[2], l[4])
        for i, a in enumerate(box):
            out += [f"text {a[0]!r} on text {b[0]!r}" for b in box[i + 1:] if a[1] < b[3] and b[1] < a[3] and a[2] < b[4] and b[2] < a[4]]
            out += [f"text {a[0]!r} on the wire at {p}" for p, q_ in segs
                    if a[1] < max(p[0], q_[0]) and min(p[0], q_[0]) < a[3] and a[2] < max(p[1], q_[1]) and min(p[1], q_[1]) < a[4]
                    or p[1] == q_[1] and a[2] < p[1] < a[4] and p[0] < a[3] and a[1] < q_[0] or p[0] == q_[0] and a[1] < p[0] < a[3] and p[1] < a[4] and a[2] < q_[1]]
        return sorted(set(out))

    @staticmethod
    def eff(size=1.27, just=None, bold=False):
        return (f"(effects (font (size {size} {size}){' (thickness 0.3) (bold yes)' if bold else ''})"
                + (f" (justify {just})" if just else "") + ")")

    def render(self, path, project=None, path_prefix=None, refs=None):
        proj, U = project or self.name, self.uuid
        ipath = path_prefix or "/" + U
        o = ["(kicad_sch", "\t(version 20250114)", '\t(generator "desktop_speaker_v2")', '\t(generator_version "1")',
             f'\t(uuid "{U}")', f'\t(paper "{self.paper}")',
             f"\t(title_block (title {q(self.title)}) (date {q(self.date)}) (rev \"1.0\") (company \"Desktop Speaker v2\"))", "\t(lib_symbols"]
        o += ["\t\t" + dump(self.used[k].sx, 2) for k in sorted(self.used)] + ["\t)"]
        for x, y, t, size, bold, red in self.texts:
            fx = self.eff(size, "left top", bold)
            if red:
                size_ = fx[fx.index("(size"):fx.index(")") + 1]
                fx = fx.replace(size_, size_ + (" (bold yes)" if "(bold yes)" not in fx else "") + " (color 204 0 0 1)", 1)
            o.append(f'\t(text {q(t)} (exclude_from_sim no) (at {n(x*G)} {n(y*G)} 0) {fx} (uuid "{uid(U, "T", x, y)}"))')
        for x, y in self.ncs:
            o.append(f'\t(no_connect (at {n(x*G)} {n(y*G)}) (uuid "{uid(U, "X", x, y)}"))')
        segs, junc = self._split()
        for x, y in junc:
            o.append(f'\t(junction (at {n(x*G)} {n(y*G)}) (diameter 0) (color 0 0 0 0) (uuid "{uid(U, "J", x, y)}"))')
        for a, b in segs:
            o.append(f'\t(wire (pts (xy {n(a[0]*G)} {n(a[1]*G)}) (xy {n(b[0]*G)} {n(b[1]*G)})) (stroke (width 0) (type default)) (uuid "{uid(U, "W", a, b)}"))')
        for name, x, y, ang, just, shape in self.labels:
            o.append(f'\t(hierarchical_label {q(name)} (shape {shape}) (at {n(x*G)} {n(y*G)} {ang}) {self.eff(just=just)} (uuid "{uid(U, "H", name)}"))')
        for name, x, y, back in self.tags:
            o.append(f'\t(label {q(name)} (at {n(x*G)} {n(y*G)} {180 if back else 0}) {self.eff(just="right bottom" if back else "left bottom")} (uuid "{uid(U, "L", name, x, y)}"))')
        for s in self.parts:
            u = uid(U, s.ref)
            pw = s.ref.startswith("#")
            o.append(f'\t(symbol (lib_id {q(s.libid)}) (at {n(s.x*G)} {n(s.y*G)} {s.rot}) (unit 1) (exclude_from_sim no) '
                     f'(in_bom yes) (on_board yes) (dnp {"yes" if s.dnp else "no"}) (uuid "{u}")')

            def prop(k, v, pos, hide=False):
                ang = 90 if s.rot in (90, 270) else 0
                o.append(f'\t\t(property {q(k)} {q(v)} (at {n(pos[0]*G)} {n(pos[1]*G)} {ang}){" (hide yes)" if hide else ""} {self.eff(1.27, pos[2])})')
            prop("Reference", s.ref, s.rp, s.hide_ref)
            prop("Value", s.value, s.vp)
            prop("Footprint", s.fp, (s.x, s.y, None), True)
            if not pw:
                if s.mpn:
                    prop("MPN", s.mpn, (s.x, s.y, None), True)
                if s.note:
                    prop("Note", s.note, (s.x, s.y, None), True)
            o += [f'\t\t(pin {q(p)} (uuid "{uid(u, p)}"))' for p in s.d.pins]
            r = (refs or {}).get(s.ref, s.ref)
            o.append(f'\t\t(instances (project {q(proj)} (path "{ipath}" (reference {q(r)}) (unit 1))))\n\t)')
        for i, c in enumerate(self.children):
            x, y, wd, ht = c["box"]
            o.append(f'\t(sheet (at {n(x*G)} {n(y*G)}) (size {n(wd*G)} {n(ht*G)}) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) '
                     f'(stroke (width 0.2) (type solid)) (fill (color 235 242 250 1)) (uuid "{c["uuid"]}")\n'
                     f'\t\t(property "Sheetname" {q(c["name"])} (at {n(x*G)} {n(y*G-0.7)} 0) {self.eff(1.27, "left bottom", True)})\n'
                     f'\t\t(property "Sheetfile" {q(c["file"])} (at {n(x*G)} {n((y+ht)*G+0.6)} 0) {self.eff(0.9, "left top")})')
            for name, (px, py) in c["pts"].items():
                left = px == x
                o.append(f'\t\t(pin {q(name)} {c["shape"][name]} (at {n(px*G)} {n(py*G)} {180 if left else 0}) '
                         f'{self.eff(just="left" if left else "right")} (uuid "{uid(c["uuid"], name)}"))')
            o.append(f'\t\t(instances (project {q(proj)} (path "/{U}" (page "{i+2}"))))\n\t)')
        o.append('\t(sheet_instances (path "/" (page "1")))\n\t(embedded_fonts no)\n)')
        Path(path).write_text("\n".join(o) + "\n", encoding="utf-8", newline="\n")
