"""Makes the microphone board from the schematic's netlist: parts, tracks, ground, print. Positions are typed in here, in mm from the board's top left corner, parts side up.
"C:/Program Files/KiCad/10.0/bin/python.exe" generator/board.py"""
import json, os, re, subprocess, sys, tempfile
from pathlib import Path
import pcbnew as P
HERE = Path(__file__).resolve().parent; MIC = HERE.parent; NAME = "DesktopSpeaker-mic"; KI = Path("C:/Program Files/KiCad/10.0")
sys.path.insert(0, str(MIC.parent / "DesktopSpeaker-v2-kicad/generator"))
from schgen import parse
A, Z, H, R, T = -.4, 20.4, 17.75, 1.0, 1.0      # left and right side of the board, depth, corner radius, thickness. 20.8 mm wide, so the bare border fits beside the plug's side tabs
OX, OY = 50.0 - A, 50.0; mm = P.FromMM; v = lambda x, y: P.VECTOR2I(mm(OX + x), mm(OY + y))
HOLES = [(2.2, 2.2), (17.8, 2.2)]; PORT = (9.0, 3.1); PLUG_Y = H - 7.65     # the plug sits at the edge exactly as the side plugs of the speaker board do
PLACE = {"U1": (10, 3.1, 270), "J1": (10, PLUG_Y, 0), "R1": (4.9125, 5.8, None), "C1": (7.0, 2.6, 270), "C2": (5.4, 2.6, 270), "R2": (14.2, 4.4, None), "R3": (16.9, 5.5, None), "R4": (8.6, 6.6, None), "R5": (11.6, 6.6, None)}
FIRST = {"R1": ("+3V3", "left"), "R2": ("SD_MIC", "up"), "R3": ("SD", "left"), "R4": ("SCK", "left"), "R5": ("WS", "right")}     # which net's pad points where
REF = {"U1": (13.75, 1.65), "J1": (1.7, PLUG_Y - 2.1), "R1": (2.4, 5.8), "C1": (6.95, 4.45), "C2": (5.3, 4.45), "R2": (12.95, 5.15), "R3": (17.6, 4.3), "R4": (8.0, 5.5), "R5": (13.75, 6.7)}
Y = PLUG_Y - 1.25
TRACKS = [   # net, layer, width, points
    ("+3V3", "F", .4, (4, 5.8), (4, Y)),
    ("VDD", "F", .25, (5.825, 5.8), (6.2, 5.425), (6.2, 2.1), (5.925, 1.825), (5.4, 1.825)), ("VDD", "F", .25, (6.2, 2.1), (6.475, 1.825), (10.08, 1.825), (10.28, 2.025)),
    ("SCK", "F", .2, (10.93, 4.175), (10.93, 5.2), (10.51, 5.62), (8.225, 5.62), (7.825, 6.02), (7.825, 6.6)), ("SCK", "F", .2, (7.825, 6.6), (7.825, 7.4), (8, 7.575), (8, Y)),
    ("WS", "F", .2, (10.28, 4.175), (10.28, 5.0)), ("WS", "B", .2, (10.28, 5.0), (11.0, 5.72), (12, 5.72)), ("WS", "F", .2, (12, 5.72), (12.375, 6.095), (12.375, 6.6)), ("WS", "F", .2, (12.375, 6.6), (12.375, 7.3), (12, 7.675), (12, Y)),
    ("SD_MIC", "F", .2, (11.58, 4.175), (13.65, 4.175), (14.2, 3.625)),
    ("SD", "F", .2, (14.2, 5.175), (14, 5.375), (14, Y)), ("SD", "F", .2, (14.2, 5.175), (15.3, 5.175), (15.625, 5.5), (16.125, 5.5)),
    ("GND", "F", .25, (10.93, 2.025), (12.6, 2.025)), ("GND", "F", .3, (9, 3.8), (9, 4.9)), ("GND", "F", .25, (1.6, PLUG_Y + 2.9), (.55, PLUG_Y + 1.85), (.55, PLUG_Y - .6), (1.2, PLUG_Y - 1.25)), ("GND", "F", .25, (18.4, PLUG_Y + 2.9), (19.45, PLUG_Y + 1.85), (19.45, PLUG_Y - .6), (18.8, PLUG_Y - 1.25)),
]
VIAS = [("WS", 10.28, 5.0), ("WS", 12, 5.72)] + [("GND", x, y) for x, y in ((12.6, 2.025), (1.2, PLUG_Y - 1.25), (18.8, PLUG_Y - 1.25), (7, PLUG_Y - 1.5), (9, PLUG_Y - 1.5), (11, PLUG_Y - 1.5), (13, PLUG_Y - 1.5), (15, PLUG_Y - 1.5), (17, PLUG_Y - 1.5), (10.1, 7.3), (7.0, 5.5), (3.9, 4.35), (15.2, 2.0), (17.7, 6.5), (8.0, 1.15), (12.7, 1.15), (1.25, 6.4), (18.75, 6.4), (9, 4.9))]


def netlist():
    with tempfile.TemporaryDirectory() as t:
        f = Path(t) / "n.net"; subprocess.run([str(KI / "bin/kicad-cli.exe"), "sch", "export", "netlist", "-o", str(f), str(MIC / f"{NAME}.kicad_sch")], check=True, capture_output=True, timeout=300); t = parse(f.read_text(encoding="utf-8"))
    g = lambda x, k: next((i[1].strip('"') for i in x if isinstance(i, list) and i[0] == k), ""); comps, nets = {}, {}
    for x in t:
        if isinstance(x, list) and x[0] == "components":
            for c in x[1:]:
                fl = next((i for i in c if isinstance(i, list) and i[0] == "fields"), [])
                comps[g(c, "ref")] = dict(value=g(c, "value"), fp=g(c, "footprint"), ts=g(c, "tstamps"), desc=g(c, "description"), ds=g(c, "datasheet"), fields={i[1][1].strip('"'): i[2].strip('"') for i in fl[1:] if len(i) > 2})
        if isinstance(x, list) and x[0] == "nets":
            for n in x[1:]:
                for i in n:
                    if isinstance(i, list) and i[0] == "node":
                        nets[g(i, "ref"), g(i, "pin")] = g(n, "name")
    return comps, nets


def load(fpid, lib=None):
    l, n = fpid.split(":"); f = P.FootprintLoad(lib or str(MIC / "lib/MIC.pretty" if l == "MIC" else KI / f"share/kicad/footprints/{l}.pretty"), n); assert f, fpid
    f.SetFPID(P.LIB_ID(l, n)); return f


comps, nets = netlist(); short = {n.lstrip("/"): n for n in nets.values()}
path = MIC / f"{NAME}.kicad_pcb"; path.unlink(missing_ok=True); b = P.NewBoard(str(path)); b.SetCopperLayerCount(2); LAY = dict(F=P.F_Cu, B=P.B_Cu)
ds = b.GetDesignSettings(); ds.SetBoardThickness(mm(T)); ds.m_TrackMinWidth = mm(.2); ds.m_MinClearance = mm(.2); ds.m_ViasMinSize = mm(.5); ds.m_MinThroughDrill = mm(.3); ds.m_ViasMinAnnularWidth = mm(.1); ds.m_CopperEdgeClearance = mm(.3); ds.m_HoleClearance = mm(.2); ds.m_HoleToHoleMin = mm(.25)
nc = ds.m_NetSettings.GetDefaultNetclass(); nc.SetClearance(mm(.2)); nc.SetTrackWidth(mm(.2)); nc.SetViaDiameter(mm(.5)); nc.SetViaDrill(mm(.3))
tb = b.GetTitleBlock(); tb.SetTitle("Desktop Speaker: microphone board"); tb.SetRevision("1.0"); tb.SetDate("2026-12-25"); b.SetTitleBlock(tb)
ni = {}
for n in sorted(set(nets.values())):
    ni[n] = P.NETINFO_ITEM(b, n); b.Add(ni[n])


def shape(kind, *pts, layer=P.Edge_Cuts, w=.1):
    s = P.PCB_SHAPE(b, kind); s.SetLayer(layer); s.SetWidth(mm(w))
    s.SetArcGeometry(*(v(*p) for p in pts)) if kind == P.SHAPE_T_ARC else (s.SetStart(v(*pts[0])), s.SetEnd(v(*pts[1]))); b.Add(s); return s


k = R * (1 - .5 ** .5)
for a, c in (((A + R, 0), (Z - R, 0)), ((Z, R), (Z, H - R)), ((Z - R, H), (A + R, H)), ((A, H - R), (A, R))):
    shape(P.SHAPE_T_SEGMENT, a, c)
for a, m, c in (((A, R), (A + k, k), (A + R, 0)), ((Z - R, 0), (Z - k, k), (Z, R)), ((Z, H - R), (Z - k, H - k), (Z - R, H)), ((A + R, H), (A + k, H - k), (A, H - R))):
    shape(P.SHAPE_T_ARC, a, m, c)


# bare ground border, 0.5 mm wide, 0.32 mm from the edge, all the way round both sides, like the other boards. The solder mask has one 0.3 mm break on each side, because
# JLC reads a closed ring of mask opening as the board edge: in front it is hidden under the plug, at the back it is halfway down one side
D = .57; E = D + (R - D) * (1 - .5 ** .5); a_, z_, r_ = A + D, Z - D, H - D
for side, cu, mask in (("front", P.F_Cu, P.F_Mask), ("back", P.B_Cu, P.B_Mask)):
    turns = [("a", (a_, R), (A + E, E), (A + R, D)), ("a", (Z - R, D), (Z - E, E), (z_, R)), ("a", (z_, H - R), (Z - E, H - E), (Z - R, r_)), ("a", (A + R, r_), (A + E, H - E), (a_, H - R))]
    sides = [("l", (A + R, D), (Z - R, D)), ("l", (z_, R), (z_, H - R)), ("l", (Z - R, r_), (A + R, r_)), ("l", (a_, H - R), (a_, R))]
    n = 2 if side == "front" else 3; (_, p, q) = sides[n]; g_ = (3.4, r_) if side == "front" else (a_, H / 2); u = (.4, 0) if side == "front" else (0, .4)      # .4 + .4 less two round ends of .25 = .3
    broken = sides[:n] + sides[n + 1:] + [("l", p, (g_[0] + u[0], g_[1] + u[1])), ("l", (g_[0] - u[0], g_[1] - u[1]), q)]
    for lay, parts in ((cu, turns + sides), (mask, turns + broken)):
        for k_, *pts in parts:
            s = shape(P.SHAPE_T_ARC if k_ == "a" else P.SHAPE_T_SEGMENT, *pts, layer=lay, w=.5)
            if lay == cu:
                s.SetNet(ni[short["GND"]])


def text(s, x, y, h=.8, back=False, just=None):
    t = P.PCB_TEXT(b); t.SetText(s); t.SetLayer(P.B_SilkS if back else P.F_SilkS); t.SetMirrored(back); t.SetTextSize(P.VECTOR2I(mm(h), mm(h))); t.SetTextThickness(mm(max(.12, h * .15))); t.SetPosition(v(x, y)); b.Add(t)


assert set(PLACE) == set(comps)
for r, c in comps.items():
    f = load(c["fp"]); f.SetReference(r); f.SetValue(c["value"]); x, y, a = PLACE[r]; f.SetPath(P.KIID_PATH("/" + c["ts"].split()[0])); f.SetSheetname("/"); f.SetSheetfile(f"{NAME}.kicad_sch")
    for p in f.Pads():
        if (r, p.GetNumber()) in nets:
            p.SetNet(ni[nets[r, p.GetNumber()]])
    for k_, t in c["fields"].items():
        if k_ not in ("Reference", "Value", "Footprint", "Datasheet", "Description") and t:
            f.SetField(k_, t)
    for fl in f.GetFields():
        if fl.GetName() == "Datasheet":
            fl.SetText("" if c["ds"] == "~" else c["ds"])
        if fl.GetName() == "Description":
            fl.SetText(c["desc"])
        if not (fl.IsReference() or fl.IsValue()):
            fl.SetVisible(False)
    f.SetPosition(v(x, y)); b.Add(f)
    if a is None:      # turn the part until the named net's pad points the right way
        net, way = FIRST[r]
        for a in (0, 90, 180, 270):
            f.SetOrientationDegrees(a); p = next(p for p in f.Pads() if p.GetNetname() == short[net]).GetPosition() - f.GetPosition()
            if dict(left=p.x < -1000 and abs(p.y) < 1000, right=p.x > 1000 and abs(p.y) < 1000, up=p.y < -1000 and abs(p.x) < 1000, down=p.y > 1000 and abs(p.x) < 1000)[way]:
                break
        else:
            raise SystemExit(r)
    else:
        f.SetOrientationDegrees(a)
    t = f.Reference(); t.SetLayer(P.F_SilkS); t.SetVisible(True); t.SetKeepUpright(True); t.SetTextAngleDegrees(0); t.SetTextSize(P.VECTOR2I(mm(.8), mm(.8))); t.SetTextThickness(mm(.13)); t.SetPosition(v(*REF[r]))
for i, (x, y) in enumerate(HOLES):
    f = load("MountingHole:MountingHole_2.2mm_M2"); f.SetReference(f"H{i + 1}"); f.SetPosition(v(x, y)); f.SetBoardOnly(True); f.SetExcludedFromBOM(True); f.SetExcludedFromPosFiles(True); f.Reference().SetVisible(False); b.Add(f)
# ---- copper
for net, l, w, *pts in TRACKS:
    for p, q in zip(pts, pts[1:]):
        s = P.PCB_TRACK(b); s.SetLayer(LAY[l]); s.SetNet(ni[short[net]]); s.SetWidth(mm(w)); s.SetStart(v(*p)); s.SetEnd(v(*q)); b.Add(s)
for net, x, y in VIAS:
    s = P.PCB_VIA(b); s.SetNet(ni[short[net]]); s.SetWidth(mm(.5)); s.SetDrill(mm(.3)); s.SetPosition(v(x, y)); b.Add(s)


def zone(layer, pts, net=None):
    o = P.ZONE(b); o.SetLayer(layer); c = P.SHAPE_LINE_CHAIN(); [c.Append(v(*q)) for q in pts]; c.SetClosed(True); o.Outline().AddOutline(c)
    if net:
        o.SetNet(ni[net]); o.SetLocalClearance(mm(.2)); o.SetMinThickness(mm(.2)); o.SetPadConnection(P.ZONE_CONNECTION_THERMAL); o.SetThermalReliefGap(mm(.25)); o.SetThermalReliefSpokeWidth(mm(.3)); o.SetIslandRemovalMode(P.ISLAND_REMOVAL_MODE_ALWAYS)
    else:
        o.SetIsRuleArea(True); o.SetDoNotAllowZoneFills(True); o.SetDoNotAllowTracks(False); o.SetDoNotAllowVias(False); o.SetDoNotAllowPads(False); o.SetDoNotAllowFootprints(False)
    b.Add(o); return o


import math
circle = lambda x, y, r: [(x + r * math.cos(math.radians(a)), y + r * math.sin(math.radians(a))) for a in range(0, 360, 15)]
for l in LAY.values():
    zone(l, [(A + .3, .3), (Z - .3, .3), (Z - .3, H - .3), (A + .3, H - .3)], short["GND"])
    for x, y in HOLES:
        zone(l, circle(x, y, 2.3)).SetZoneName("screw head")
zone(P.F_Cu, circle(*PORT, .6)).SetZoneName("no copper inside the solder ring")
# ---- print
f = load("CG_Logo:CG_Logo_Small", os.path.expanduser("~/Documents/kicad-library/footprints/CG_Logo.pretty")); f.SetReference("LOGO1"); f.SetPosition(v(5.75, 13.4)); f.Reference().SetVisible(False); b.Add(f); f.Flip(f.GetPosition(), P.FLIP_DIRECTION_LEFT_RIGHT)
for s, x, y in (("SPEAKER MIC", 13.6, 11.2), ("1 3V3   2 GND", 13.6, 12.6), ("3 SCK   4 GND", 13.6, 13.8), ("5 WS   6 SD", 13.6, 15.0), ("7 GND", 13.6, 16.2)):
    text(s, x, y, .9, True)
P.SaveBoard(str(path), b)
# the project file holds the limits KiCad's design rule check uses: start from the speaker board's and tighten them to what this board needs
main = json.load(open(MIC.parent / "DesktopSpeaker-v2-kicad/DesktopSpeaker-v2.kicad_pro", encoding="utf-8")); pro = path.with_suffix(".kicad_pro")
j = {k: main[k] for k in ("board", "net_settings")}; j["meta"] = dict(filename=pro.name, version=3); d = j["board"]["design_settings"]
d["rules"].update(min_clearance=.2, min_track_width=.2, min_via_diameter=.5, min_through_hole_diameter=.3, min_via_annular_width=.1, min_copper_edge_clearance=.3, min_hole_clearance=.2, min_hole_to_hole=.25)
d["rule_severities"]["silk_edge_clearance"] = "ignore"       # the plug's outline reaches the board edge
j["net_settings"]["classes"] = [c | dict(clearance=.2, track_width=.2, via_diameter=.5, via_drill=.3) for c in j["net_settings"]["classes"] if c["name"] == "Default"]
for q in ("netclass_assignments", "netclass_patterns"):
    j["net_settings"].pop(q, None)
json.dump(j, open(pro, "w", encoding="utf-8", newline="\n"), indent=2)
# layers and finish: leaded HASL, green, so KiCad's pictures show the border in silver
m = lambda s, n: f'(layer "{s}.Mask" (type "{n} Solder Mask") (color "Green") (thickness 0.01))'
c = lambda s: f'(layer "{s}.Cu" (type "copper") (thickness 0.035))'
st = '(stackup (layer "F.SilkS" (type "Top Silk Screen") (color "White")) (layer "F.Paste" (type "Top Solder Paste"))' + m("F", "Top") + c("F") + f'(layer "dielectric 1" (type "core") (thickness {T - .09:.2f}) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))' + c("B") + m("B", "Bottom") + '(layer "B.Paste" (type "Bottom Solder Paste")) (layer "B.SilkS" (type "Bottom Silk Screen") (color "White")) (copper_finish "HAL SnPb") (dielectric_constraints no))'
s = path.read_text(encoding="utf-8"); assert s.count("(setup") == 1; path.write_text(s.replace("(setup", "(setup " + st, 1), encoding="utf-8", newline="\n")
b = P.LoadBoard(str(path)); P.ZONE_FILLER(b).Fill(b.Zones()); P.SaveBoard(str(path), b)      # loaded again, so the ground areas are poured with the project's own limits
print("board saved:", len(b.GetFootprints()), "footprints", len(b.GetTracks()), "tracks and vias")
