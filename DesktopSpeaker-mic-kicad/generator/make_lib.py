"""Library of the microphone board: symbols, the microphone's footprint and its 3D model, all from PUI Audio's data sheet DMM-4026-B-I2S-R rev A, pages 6 and 7.
python generator/make_lib.py  (needs cadquery for the 3D model). The plug's symbol, footprint and model are copies from Chithi's own KiCad library."""
import math, re, shutil, sys, uuid
from pathlib import Path
HERE = Path(__file__).resolve().parent; MIC = HERE.parent; sys.path.insert(0, str(MIC.parent / "DesktopSpeaker-v2-kicad/generator"))
from schgen import dump, n, parse, q
DOCS = Path.home() / "Documents/kicad-library"; G = 2.54; PLUG = "Molex_Micro-Lock_Plus_505578-0771_1x07-1MP_P2.00mm_Horizontal"; NAME = "PUI_DMM-4026-B-I2S_4x3mm"
uid = lambda *k: str(uuid.uuid5(uuid.NAMESPACE_URL, "/".join(map(str, k))))
DS = "https://puiaudio.com/file/specs-DMM-4026-B-I2S-R.pdf"

# ---- symbols
FX = "(effects (font (size 1.27 1.27)))"
def symbol():
    w, h, L = 5, 5, 2
    pins = [(6, "SCK", "input", w + L, 3, 180), (5, "WS", "input", w + L, 1, 180), (7, "SD", "tri_state", w + L, -3, 180), (1, "LR", "input", -w - L, -2, 0), (2, "CONFIG", "input", -w - L, -3, 0), (3, "VDD", "power_in", 0, h + L, 270), (4, "GND", "power_in", 0, -h - L, 90)]
    o = ['\t(symbol "DMM-4026-B-I2S-R" (pin_names (offset 0.762)) (exclude_from_sim no) (in_bom yes) (on_board yes)']
    for k, v in (("Reference", "U"), ("Value", "DMM-4026-B-I2S-R"), ("Footprint", "MIC:" + NAME), ("Datasheet", DS), ("Description", "Digital (I2S) MEMS microphone, sound hole in the bottom, 1.62 to 3.63 V")):
        o.append(f'\t\t(property "{k}" {q(v)} (at 0 0 0){"" if k in ("Reference", "Value") else " (hide yes)"} {FX})')
    o.append(f'\t\t(symbol "DMM-4026-B-I2S-R_0_1" (rectangle (start {n(-w*G)} {n(h*G)}) (end {n(w*G)} {n(-h*G)}) (stroke (width 0.254) (type default)) (fill (type background))))\n\t\t(symbol "DMM-4026-B-I2S-R_1_1"')
    for num, nm, kind, x, y, a in pins:
        o.append(f'\t\t\t(pin {kind} line (at {n(x*G)} {n(y*G)} {a}) (length {n(L*G)}) (name "{nm}" {FX}) (number "{num}" {FX}))')
    return "\n".join(o) + "\n\t\t)\n\t)"
def plug():
    for s in parse((DOCS / "symbols/Molex.kicad_sym").read_text(encoding="utf-8")):
        if isinstance(s, list) and s[0] == "symbol" and s[1] == '"505578-0771"':
            return "\t" + dump(s, 1).replace('"Molex:', '"MIC:')
for name, s in (("DMM-4026-B-I2S-R", symbol()), ("505578-0771", plug())):
    (MIC / f"lib/MIC.kicad_symdir/{name}.kicad_sym").write_text('(kicad_symbol_lib\n\t(version 20241209)\n\t(generator "mic_make_lib")\n\t(generator_version "1")\n' + s + "\n)\n", encoding="utf-8", newline="\n")

# ---- plug footprint
t = (DOCS / f"footprints/Molex.pretty/{PLUG}.kicad_mod").read_text(encoding="utf-8").replace("${MY_KICAD_LIB}/3dmodels/Molex.3dshapes/", "${KIPRJMOD}/lib/3d/")
# the printed outline behind the side tabs is left out: it would cross the board's bare border, and the board edge shows the same line
t, cut = re.subn(r'\n\t\(fp_line\n(?:\t\t.*\n)+?\t\)', lambda m: "" if '"F.SilkS"' in m[0] and max(float(y) for y in re.findall(r"\((?:start|end) \S+ (\S+)\)", m[0])) > 5.5 else m[0], t); assert cut >= 10
(MIC / f"lib/MIC.pretty/{PLUG}.kicad_mod").write_text(t, encoding="utf-8", newline="\n"); shutil.copy(DOCS / f"3dmodels/Molex.3dshapes/{PLUG}.stpZ", MIC / "lib/3d")

# ---- microphone footprint, seen from the parts side: the data sheet's bottom view mirrored. Origin = middle of the body, sound hole at (0, 1)
PORT = 1.0; HOLE = .6            # hole in the board: wider than the microphone's own 0.25 mm, 0.225 mm from the inside of the solder ring
o = [f'(footprint "{NAME}"', '\t(version 20241229)', '\t(generator "mic_make_lib")', '\t(layer "F.Cu")', f'\t(descr "PUI Audio DMM-4026-B-I2S-R MEMS microphone, 4 x 3 x 1 mm, sound hole through the board; land pattern from the data sheet, page 7, {DS}")', '\t(tags "microphone MEMS I2S bottom port")', '\t(attr smd)']
def prop(k, v, x, y, layer, hide=False):
    o.append(f'\t(property "{k}" {q(v)} (at {x} {y} 0) (layer "{layer}"){" (hide yes)" if hide else ""} (uuid "{uid(k)}") (effects (font (size 1 1) (thickness 0.15))))')
prop("Reference", "REF**", 0, -3, "F.SilkS"); prop("Value", NAME, 0, 3.2, "F.Fab"); prop("Datasheet", DS, 0, 0, "F.Fab", True); prop("Description", "", 0, 0, "F.Fab", True)
def line(x0, y0, x1, y1, layer, w):
    o.append(f'\t(fp_line (start {n(x0)} {n(y0)}) (end {n(x1)} {n(y1)}) (stroke (width {w}) (type solid)) (layer "{layer}") (uuid "{uid(x0, y0, x1, y1, layer)}"))')
for i, num in enumerate((1, 2, 3)):
    y = PORT - 1.28 - .65 * (2 - i)
    for x, k in ((-1.075, num), (1.075, 8 - num)):
        o.append(f'\t(pad "{k}" smd roundrect (at {n(x)} {n(y)}) (size 0.6 0.4) (layers "F.Cu" "F.Mask" "F.Paste") (roundrect_rratio 0.15) (uuid "{uid("pad", k)}"))')
# solder ring, pin 4: copper as a custom pad; paste as four arcs, because a stencil cannot hold a full ring's middle
ri, ro = .525, .825; N = 48
def arc(a0, a1, r0, r1, k):
    A = [math.radians(a0 + (a1 - a0) * i / k) for i in range(k + 1)]
    return [(r1 * math.cos(a), r1 * math.sin(a)) for a in A] + [(r0 * math.cos(a), r0 * math.sin(a)) for a in reversed(A)]
xy = lambda P, dx=0, dy=0: " ".join(f"(xy {x + dx:.4f} {y + dy:.4f})" for x, y in P)
ax = (ri + ro) / 2; halves = " ".join(f"(gr_poly (pts {xy(arc(a, a + 182, ri, ro, N), -ax)}) (width 0) (fill yes))" for a in (0, 180))
o.append(f'\t(pad "4" smd custom (at {ax} {PORT}) (size 0.28 0.28) (layers "F.Cu") (options (clearance outline) (anchor circle)) (primitives {halves}) (uuid "{uid("ring")}"))')
# The solder mask is open over the whole disc, not only over the ring: JLC reads a closed ring of mask opening as a board edge
o.append(f'\t(fp_circle (center 0 {PORT}) (end {ro} {PORT}) (stroke (width 0) (type solid)) (fill yes) (layer "F.Mask") (uuid "{uid("mask")}"))')
for i in range(4):
    a = 90 * i
    o.append(f'\t(fp_poly (pts {xy(arc(a + 14, a + 76, ri + .03, ro - .03, 12), 0, PORT)}) (stroke (width 0) (type solid)) (fill yes) (layer "F.Paste") (uuid "{uid("paste", i)}"))')
o.append(f'\t(pad "" np_thru_hole circle (at 0 {PORT}) (size {HOLE} {HOLE}) (drill {HOLE}) (layers "*.Cu" "*.Mask") (uuid "{uid("port")}"))')
for layer, x, y, w in (("F.Fab", 1.5, 2, .1), ("F.CrtYd", 1.75, 2.25, .05)):
    for a in ((-x, -y, x, -y), (x, -y, x, y), (x, y, -x, y), (-x, y, -x, -y)):
        line(*a, layer, w)
for s in (-1, 1):                 # corners only
    line(s * 1.62, 1.4, s * 1.62, 2.12, "F.SilkS", .12); line(s * 1.62, 2.12, s * 1.0, 2.12, "F.SilkS", .12)
line(1.62, -2.12, 1.0, -2.12, "F.SilkS", .12); line(1.62, -2.12, 1.62, -1.5, "F.SilkS", .12)
o.append(f'\t(fp_circle (center -1.75 -2.1) (end -1.6 -2.1) (stroke (width 0) (type solid)) (fill yes) (layer "F.SilkS") (uuid "{uid("dot")}"))')      # pin 1
o.append(f'\t(fp_text user "${{REFERENCE}}" (at 0 0 0) (layer "F.Fab") (uuid "{uid("ref")}") (effects (font (size 0.8 0.8) (thickness 0.12))))')
o.append(f'\t(model "${{KIPRJMOD}}/lib/3d/{NAME}.step" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))\n)')
(MIC / f"lib/MIC.pretty/{NAME}.kicad_mod").write_text("\n".join(o) + "\n", encoding="utf-8", newline="\n")

# ---- 3D model, data sheet page 6: 4.00 x 3.00 x 1.00, base plate 0.25, metal lid 3.64 long
import cadquery as cq
base = cq.Workplane("XY").box(3, 4, .25, centered=(True, True, False)).cut(cq.Workplane("XY").center(0, -PORT).circle(.125).extrude(.25))
lid = cq.Workplane("XY").workplane(offset=.25).rect(2.72, 3.64).extrude(.75).edges("|Z").fillet(.3).edges(">Z").fillet(.12)
dot = cq.Workplane("XY").workplane(offset=1.0).center(-.8, -1.1).circle(.15).extrude(.005)
a = cq.Assembly(name=NAME); a.add(base, name="base", color=cq.Color(.12, .3, .15)); a.add(lid, name="lid", color=cq.Color(.78, .74, .6)); a.add(dot, name="dot", color=cq.Color(.1, .1, .1))
a.export(str(MIC / f"lib/3d/{NAME}.step"))
(MIC / "sym-lib-table").write_text('(sym_lib_table\n  (version 7)\n  (lib (name "MIC") (type "KiCad") (uri "${KIPRJMOD}/lib/MIC.kicad_symdir") (options "") (descr "Microphone board parts"))\n)\n', encoding="utf-8", newline="\n")
(MIC / "fp-lib-table").write_text('(fp_lib_table\n  (version 7)\n  (lib (name "MIC") (type "KiCad") (uri "${KIPRJMOD}/lib/MIC.pretty") (options "") (descr "Microphone board footprints"))\n)\n', encoding="utf-8", newline="\n")
print("library done")
