"""Builds lib/DS2.kicad_symdir: every non-stock symbol v2 uses, one file per part.

Copied symbols come from the v1 project, electronics-blocks and the personal KiCad library; the copies are
committed, so this only needs to run again when a symbol changes. Needs those three folders on the PC."""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from schgen import dump, n, parse, q

V2 = HERE.parent
V1 = V2.parent / "DesktopSpeaker-kicad/kicad-library/schematic"
DOCS = Path.home() / "Documents"
G = 2.54


def take(path, name, fp=None):
    for s in parse(path.read_text(encoding="utf-8")):
        if isinstance(s, list) and s[0] == "symbol" and s[1].strip('"') == name:
            for x in s:
                if fp and isinstance(x, list) and x[:2] == ["property", '"Footprint"']:
                    x[2] = q(fp)
            return "\t" + dump(s, 1)
    raise SystemExit(f"{name} not in {path}")


def box(name, w, h, left=(), right=(), top=(), bottom=(), fp="", descr=""):
    """rectangular symbol, half width w and half height h in grid units. Pins: (number, name, type, offset)"""
    o = [f'\t(symbol "{name}" (pin_names (offset 0.762)) (exclude_from_sim no) (in_bom yes) (on_board yes)']
    for k, v, y in (("Reference", "U", h + 1), ("Value", name, h + 2), ("Footprint", fp, 0), ("Datasheet", "", 0), ("Description", descr, 0)):
        o.append(f'\t\t(property "{k}" {q(v)} (at 0 {n(y*G)} 0){"" if y else " (hide yes)"} (effects (font (size 1.27 1.27))))')
    o.append(f'\t\t(symbol "{name}_0_1" (rectangle (start {n(-w*G)} {n(h*G)}) (end {n(w*G)} {n(-h*G)}) (stroke (width 0.254) (type default)) (fill (type background))))')
    o.append(f'\t\t(symbol "{name}_1_1"')
    L = 2
    for pins, f in ((left, lambda t: (-w - L, t, 0)), (right, lambda t: (w + L, t, 180)), (top, lambda t: (t, h + L, 270)), (bottom, lambda t: (t, -h - L, 90))):
        for num, nm, kind, t in pins:
            x, y, a = f(t)
            o.append(f'\t\t\t(pin {kind} line (at {n(x*G)} {n(y*G)} {a}) (length {n(L*G)}) (name {q(nm)} (effects (font (size 1.27 1.27)))) (number "{num}" (effects (font (size 1.27 1.27)))))')
    return "\n".join(o) + "\n\t\t)\n\t)"


I, O, P, PI, B = "input", "output", "passive", "power_in", "bidirectional"
syms = [
    take(V1 / "TAS5825MRHBR.kicad_sym", "TAS5825MRHBR", "DS2:TAS5825MRHBR"),
    take(V1 / "PJ-307.kicad_sym", "PJ-307", "DS2:PJ-307"),
    take(V1 / "EC11E_Encoder.kicad_sym", "EC11E_Encoder", "DS2:RotaryEncoder_Alps_EC11E-Switch_Vertical_H20mm_MountingHoles"),
    take(DOCS / "electronics-blocks/lib/EBlocks.kicad_sym", "TPS25730D_Sink"),
    take(DOCS / "electronics-blocks/lib/EBlocks.kicad_sym", "ESD2CANFD24"),
    take(Path("C:/Program Files/KiCad/10.0/share/kicad/symbols/Relay.kicad_sym"), "Relay_DPDT"),
    # TI SLES177, pin table
    box("PCM1808", 5, 6, fp="Package_SO:TSSOP-14_4.4x5mm_P0.65mm", descr="24-bit 96 kHz stereo ADC",
        left=((13, "VINL", I, 4), (14, "VINR", I, 2), (1, "VREF", P, -1), (10, "MD0", I, -3), (11, "MD1", I, -4), (12, "FMT", I, -5)),
        right=((9, "DOUT", O, 4), (8, "BCK", B, 2), (7, "LRCK", B, 1), (6, "SCKI", I, -1)),
        top=((3, "VCC", PI, -2), (4, "VDD", PI, 2)), bottom=((2, "AGND", PI, -2), (5, "DGND", PI, 2))),
    # TI SBOS724, SOIC-8
    box("OPA1688", 4, 5, fp="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", descr="Dual op-amp, 36 V, low distortion",
        left=((3, "+INA", I, 3), (2, "-INA", I, 1), (5, "+INB", I, -1), (6, "-INB", I, -3)),
        right=((1, "OUTA", O, 2), (7, "OUTB", O, -2)), top=((8, "V+", PI, 0),), bottom=((4, "V-", PI, 0),)),
    # G-Switch drawing PJ-4R001A-5NGD01 A0. 9 and 10 are a switch of their own, not joined to the plug
    box("PJ-4R001A-5NGD01", 5, 7, fp="DS2:Jack_4.4mm_G-Switch_PJ-4R001A-5NGD01", descr="4.4 mm balanced headphone socket, 5 poles",
        left=((11, "L+", P, 6), (12, "L+", P, 5), (4, "L-", P, 3), (8, "L-", P, 2), (3, "R+", P, 0), (7, "R+", P, -1), (2, "R-", P, -3), (6, "R-", P, -4), (10, "DETECT", P, -6)),
        right=((9, "SWITCH", P, 5), (1, "GND", P, 0), (5, "GND", P, -1))),
]
syms += [take(DOCS / "kicad-library/symbols/Molex.kicad_sym", n, None).replace('"Molex:', '"DS2:') for n in ("505578-0471", "505578-0571", "505578-0971", "505575-0671", "505575-0771", "505575-0871")]


def upside_down(s, n):
    """pin n at the top instead of pin 1, so the speaker wires do not cross in the drawing"""
    at = {k: re.search(r'\(pin passive line\s+\(at ([-\d.]+ [-\d.]+ \d+)\)(?:(?!\(pin ).)*?\(number "%d"' % k, s, re.S) for k in range(1, n + 1)}
    assert all(at.values())
    for k, m in sorted(at.items(), key=lambda i: -i[1].start()):
        s = s[:m.start(1)] + at[n + 1 - k][1] + s[m.end(1):]
    return s


syms = [upside_down(s, 4) if '(symbol "505578-0471"' in s else upside_down(s, 5) if '(symbol "505578-0571"' in s else s for s in syms]
out = V2 / "lib/DS2.kicad_symdir"
out.mkdir(exist_ok=True)
for s in syms:
    f = out / (re.search(r'\(symbol "([^"]+)"', s)[1] + ".kicad_sym")
    f.write_text('(kicad_symbol_lib\n\t(version 20241209)\n\t(generator "ds2_make_lib")\n\t(generator_version "1")\n' + s + "\n)\n", encoding="utf-8", newline="\n")
print(len(syms), "symbols")
