"""Draws the microphone board's schematic and checks it with KiCad. python generator/build.py [picture.png]
The drawing helpers are the main board's (DesktopSpeaker-v2-kicad/generator)."""
import json, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
HERE = Path(__file__).resolve().parent; MIC = HERE.parent; REPO = MIC.parent; NAME = "DesktopSpeaker-mic"
sys.path.insert(0, str(REPO / "DesktopSpeaker-v2-kicad/generator"))
import schgen
schgen.OWN["MIC"] = MIC / "lib/MIC.kicad_symdir"
from schgen import C0603, R0603, Sheet, parse
from common import across, pins, pwr
CLI = "C:/Program Files/KiCad/10.0/bin/kicad-cli.exe"
PLUG = "Molex_Micro-Lock_Plus_505578-0771_1x07-1MP_P2.00mm_Horizontal"


def draw():
    s = Sheet(NAME, "Desktop Speaker: microphone board", "2026-12-25")
    s.text(6, 6, "Microphone board for hands-free calls", 2, True)
    s.text(6, 8.4, "Plugs into J13 of the speaker board with a straight 7-way cable: pin 1 to pin 1, and so on. The sound comes in through a hole in this board,\n"
                   "so the side without parts lies against the inside of the enclosure, on a soft gasket.")
    u = s.sym("MIC:DMM-4026-B-I2S-R", "U", "DMM-4026-B-I2S-R", 38, 38, mpn="DMM-4026-B-I2S-R", fp="MIC:PUI_DMM-4026-B-I2S_4x3mm", rp=(38.6, 44, "left"), vp=(38.6, 44.8, "left"),
              note="PUI Audio, 1.62 to 3.63 V, 1 mA at most, 5 uA with the clock stopped. Same pins and size as TDK's ICS-43432")
    j = s.sym("MIC:505578-0771", "J", "TO SPEAKER J13", 78, 36, mpn="505578-0771", fp="MIC:" + PLUG, rp=(79.6, 35.2, "left"), vp=(79.6, 36, "left"),
              note="Micro-Lock Plus 2.0 mm, side entry. Housing 505570-0701, crimps 505572-1000")
    pins(s, j, P3V3=1, GND=(2, 4, 7, "MP"), SCK=3, WS=5, SD=6); pins(s, u, VDD=3, GND=(1, 2, 4), SCK=6, WS=5, SD_MIC=7)
    # supply
    x1, y1 = j.p(1); s.w((x1, y1), (68, y1), (68, 27), (60, 27)); pwr(s, "+3V3", 64, 27); s.flag(68, 27, "+3V3")
    r = across(s, "R", "100R", 58.5, 27, "VDD", "+3V3", fp="Resistor_SMD:R_0805_2012Metric", mpn="RC0805FR-07100RL", note="A short on this board then takes 33 mA (0.11 W, rated 0.125 W) and cannot pull down the speaker's 3.3 V. Also keeps the radio's supply noise out")
    vx, vy = u.p(3); s.w((57, 27), (vx, 27), (vx, vy)); s.flag(vx, 27, "VDD")
    s.v("C", "100nF 16V", 44, 27, "VDD", "GND", gnd=True, fp=C0603, note="X7R, at the microphone"); s.v("C", "1uF 10V", 52, 27, "VDD", "GND", gnd=True, fp=C0603, note="X5R or X7R")
    # signals
    for n, a, b in (("SCK", 6, 3), ("WS", 5, 5)):
        s.w(u.p(a), j.p(b)) if u.p(a)[1] == j.p(b)[1] else 1 / 0
    sx, sy = u.p(7); jx, jy = j.p(6)
    s.w((sx, sy), (56, sy)); across(s, "R", "33R", 57.5, sy, "SD_MIC", "SD", fp=R0603, note="At the microphone, as its data sheet shows. Softens the edges on the cable"); s.w((59, sy), (72, sy), (72, jy), (jx, jy))
    s.v("R", "100k", 65, sy, "SD", "GND", gnd=True, fp=R0603, note="Asked for by the data sheet: holds the data line low in the half of the frame when nobody drives it")
    # both clocks held low while the radio is off, so no input floats and the microphone really sleeps
    s.text(6, 24.4, "Clocks low while the radio is off", 1.6, True)
    for n, x in (("SCK", 9), ("WS", 18)):
        s.tag(n, x - 3, 28, x); s.v("R", "100k", x, 28, n, "GND", gnd=True, fp=R0603, note="Nothing drives this line while the radio is off. The microphone sleeps only when the clock rests")
    for p in (2, 4, 7):
        s.gnd_side(*j.p(p), right=False)
    s.gnd(*j.p("MP")); s.w(j.p("MP"), (j.p("MP")[0] + 3, j.p("MP")[1])); s.flag(j.p("MP")[0] + 3, j.p("MP")[1], "GND"); s.gnd(*u.p(4))
    (ax, ay), (bx, by) = u.p(1), u.p(2); s.w((ax, ay), (ax - 2, ay), (ax - 2, by), (bx, by)); s.w((ax - 2, by), (ax - 2, by + 1)); s.gnd(ax - 2, by + 1)
    for n, p in (("SCK", 3), ("WS", 5), ("SD", 6)):
        x, y = j.p(p); s.tags.append((n, 73 if n == "SD" else 64, y, False))
    s.tags.append(("VDD", 39, 27, False)); s.tags.append(("SD_MIC", 47, sy, False))
    s.text(6, 54, "How to drive it", 1.6, True)
    s.text(6, 56, "I2S, left channel (LR is low), 24-bit data with 18 good bits, 64 clocks per frame. The clock must be 2.048 to 4.096 MHz: use 3.072 MHz, which is 48 kHz,\n"
                  "and let the radio's program bring it down to the 8 or 16 kHz a phone call uses. The microphone sleeps when the clock stops.")
    s.text(6, 60, "Protection, and why there is no eFuse here", 1.6, True)
    s.text(6, 62, "The board takes 1 mA at most from the speaker's own 3.3 V, which is already protected. The plug fits one way round only, and R1 limits a short to 33 mA.")
    return s


def kicad(*a):
    for limit in (90, 300):   # kicad-cli sometimes hangs at start-up, or is slow when the PC is busy
        try:
            return subprocess.run([CLI, *map(str, a)], capture_output=True, text=True, timeout=limit)
        except subprocess.TimeoutExpired:
            print("kicad-cli was slow, trying again")
    raise SystemExit("kicad-cli hung twice")


def netlist(sch):
    with tempfile.TemporaryDirectory() as t:
        f = Path(t) / "n.net"; r = kicad("sch", "export", "netlist", "-o", f, sch)
        assert f.exists(), r.stdout + r.stderr
        nets = {}
        for x in parse(f.read_text(encoding="utf-8")):
            if isinstance(x, list) and x[0] == "nets":
                for net in x[1:]:
                    if isinstance(net, list):
                        nets[next(i[1] for i in net if i[0] == "name").strip('"')] = {(d["ref"], d["pin"]) for d in ({e[0]: e[1].strip('"') for e in i[1:]} for i in net if i[0] == "node")}
        return nets


def erc(sch):
    with tempfile.TemporaryDirectory() as t:
        f = Path(t) / "erc.json"; kicad("sch", "erc", "--format", "json", "--severity-all", "-o", f, sch)
        return [x for q in json.loads(f.read_text(encoding="utf-8"))["sheets"] for x in q["violations"]]


def main():
    s = draw(); sch = MIC / f"{NAME}.kicad_sch"; s.render(sch, NAME)
    pro = MIC / f"{NAME}.kicad_pro"
    if not pro.exists():
        pro.write_text('{\n  "meta": {\n    "filename": "%s",\n    "version": 3\n  }\n}\n' % pro.name, encoding="utf-8", newline="\n")
    pdf = REPO / "ai-files/pcb/mic/schematic.pdf"; pdf.parent.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(3) as ex:
        got, viol = ex.submit(netlist, sch), ex.submit(erc, sch); ex.submit(kicad, "sch", "export", "pdf", "-o", pdf, sch)
    bad = s.untidy(); got = got.result(); want = {n: {p for p in v if not p[0].startswith("#")} for n, v in s.expect.items()}
    where = {p: n for n, v in got.items() for p in v}
    for n, v in want.items():
        g = {where.get(p) for p in v}
        if len(g) != 1 or got[next(iter(g))] != v:
            bad.append(f"net {n}: wanted {sorted(v)}, KiCad has {g}")
    pads = sum(len(o.d.pins) for o in s.parts if not o.ref.startswith("#"))
    if pads != sum(map(len, got.values())):
        bad.append(f"{pads} pins drawn, {sum(map(len, got.values()))} in the netlist")
    v = viol.result()
    bad += [f"ERC {x['type']}: {x['description']} {[i['description'] for i in x['items']]}" for x in v]
    print(len(want), "nets,", pads, "pins,", len(v), "ERC messages:", "ALL OK" if not bad else "FAILED"); [print("  ", b) for b in bad]
    if len(sys.argv) > 1:
        import pymupdf
        d = pymupdf.open(pdf); d[0].get_pixmap(dpi=130).save(sys.argv[1])
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main())
