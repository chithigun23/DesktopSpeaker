"""Board file from the schematic netlist. KiCad's Python: board.py parts | board.py make
parts: writes parts.json (sizes and pads) for the optimiser. make: writes the board from placement.json"""
import json, subprocess, sys, tempfile
from pathlib import Path
import pcbnew as P
HERE = Path(__file__).resolve().parent; V2 = HERE.parents[1]
sys.path[:0] = [str(HERE), str(HERE.parent)]
from schgen import parse
import spec
KI = Path("C:/Program Files/KiCad/10.0"); STOCK = KI / "share/kicad/footprints"
mm = P.FromMM; OX, OY = 50.0, 50.0     # board corner on the page
g = lambda x, k: next((i[1].strip('"') for i in x if isinstance(i, list) and i[0] == k), "")


# JLC04161H-7628: 0.21 mm from the top to the ground layer
_c = lambda n, t: f'\t\t\t(layer "{n}" (type "copper") (thickness {t}))\n'
_d = lambda n, k, t, m, e: f'\t\t\t(layer "dielectric {n}" (type "{k}") (thickness {t}) (material "{m}") (epsilon_r {e}) (loss_tangent 0.02))\n'
_m = lambda s: f'\t\t\t(layer "{s}.SilkS" (type "{"Top" if s == "F" else "Bottom"} Silk Screen"))\n', lambda s: f'\t\t\t(layer "{s}.Mask" (type "{"Top" if s == "F" else "Bottom"} Solder Mask") (thickness 0.01))\n'
STACK = ("\t\t(stackup\n" + _m[0]("F") + '\t\t\t(layer "F.Paste" (type "Top Solder Paste"))\n' + _m[1]("F") + _c("F.Cu", .035) + _d(1, "prepreg", .2104, "7628", 4.4) + _c("In1.Cu", .0152) + _d(2, "core", 1.065, "FR4", 4.6)
         + _c("In2.Cu", .0152) + _d(3, "prepreg", .2104, "7628", 4.4) + _c("B.Cu", .035) + _m[1]("B") + '\t\t\t(layer "B.Paste" (type "Bottom Solder Paste"))\n' + _m[0]("B") + '\t\t\t(copper_finish "ENIG")\n\t\t\t(dielectric_constraints no)\n\t\t)\n')


def netlist():
    with tempfile.TemporaryDirectory() as t:
        f = Path(t) / "n.net"
        subprocess.run([str(KI / "bin/kicad-cli.exe"), "sch", "export", "netlist", "-o", str(f), str(V2 / "DesktopSpeaker-v2.kicad_sch")], check=True, capture_output=True)
        t = parse(f.read_text(encoding="utf-8"))
    comps, nets = {}, {}
    for x in t:
        if isinstance(x, list) and x[0] == "components":
            for c in x[1:]:
                sp = next(i for i in c if isinstance(i, list) and i[0] == "sheetpath")
                props = {}
                for i in c:
                    if isinstance(i, list) and i[0] == "property":
                        props[g(i, "name")] = g(i, "value")
                fl = next((i for i in c if isinstance(i, list) and i[0] == "fields"), [])
                comps[g(c, "ref")] = dict(value=g(c, "value"), fp=g(c, "footprint"), sheet=g(sp, "tstamps"), sheetname=g(sp, "names"), ts=g(c, "tstamps"), dnp="dnp" in props, desc=g(c, "description") or "", sheet_ds=g(c, "datasheet").replace("~", "") if g(c, "datasheet") == "~" else g(c, "datasheet"),
                                          fields={i[1][1].strip('"'): i[2].strip('"') for i in fl[1:] if len(i) > 2})
        if isinstance(x, list) and x[0] == "nets":
            for n in x[1:]:
                for i in n:
                    if isinstance(i, list) and i[0] == "node":
                        nets[g(i, "ref"), g(i, "pin")] = g(n, "name")
    return comps, nets


def load(fpid):
    l, n = fpid.split(":")
    f = P.FootprintLoad(str(V2 / "lib/DS2.pretty" if l == "DS2" else STOCK / f"{l}.pretty"), n)
    assert f, fpid
    f.SetFPID(P.LIB_ID(l, n))
    return f


def court(f):
    b = f.GetCourtyard(P.F_CrtYd).BBox()
    r = [b.GetLeft() / 1e6, b.GetTop() / 1e6, b.GetRight() / 1e6, b.GetBottom() / 1e6]
    name = str(f.GetFPID().GetLibItemName())
    if "ESP32" in name:
        r = [-9.75, -6.5, 9.75, 13.5]     # the module on the board, not the antenna's zone
    if "NRJ6HF" in name:
        r[2] = 17.0
    return r


def outline(ps):
    return [[[round(ps.Outline(i).CPoint(k).x / 1e6, 4), round(ps.Outline(i).CPoint(k).y / 1e6, 4)] for k in range(ps.Outline(i).PointCount())] for i in range(ps.OutlineCount())]


def parts():
    comps, nets = netlist(); out = {}
    for r, c in comps.items():
        f = load(c["fp"]); geo = []
        for p in f.Pads():
            fc, bc = p.IsOnLayer(P.F_Cu), p.IsOnLayer(P.B_Cu); d = p.GetDrillSize(); npth = p.GetAttribute() == P.PAD_ATTRIB_NPTH
            if not (fc or bc or d.x):
                continue
            ps = P.SHAPE_POLY_SET(); p.TransformShapeToPolygon(ps, P.F_Cu if fc or not bc else P.B_Cu, 0, P.FromMM(.005), P.ERROR_OUTSIDE)
            geo.append(dict(n=p.GetNumber(), x=p.GetPosition().x / 1e6, y=p.GetPosition().y / 1e6, net=nets.get((r, p.GetNumber()), ""), l=("F" if fc else "") + ("B" if bc else ""), poly=outline(ps), d=[d.x / 1e6, d.y / 1e6], npth=npth))
        keep = [dict(poly=outline(z.Outline()), l=("F" if z.IsOnLayer(P.F_Cu) else "") + ("I" if z.IsOnLayer(P.In1_Cu) else "") + ("B" if z.IsOnLayer(P.B_Cu) else ""), tracks=z.GetDoNotAllowTracks(), vias=z.GetDoNotAllowVias(), pour=z.GetDoNotAllowZoneFills()) for z in f.Zones() if z.GetIsRuleArea()]
        out[r] = dict(box=court(f), pads=[[p.GetNumber(), p.GetPosition().x / 1e6, p.GetPosition().y / 1e6, nets.get((r, p.GetNumber()), "")] for p in f.Pads() if p.GetNumber()], geo=geo, keep=keep, dnp=c["dnp"], value=c["value"])
    json.dump(out, open(HERE / "parts.json", "w"))
    print(len(out), "parts", {r: v["keep"] for r, v in out.items() if v["keep"] and r in ("U601", "SW702", "J901")})


def make(name="DesktopSpeaker-v2"):
    comps, nets = netlist(); place = json.load(open(HERE / "placement.json")); cu = json.load(open(HERE / "copper.json")) if (HERE / "copper.json").exists() else {}
    path = V2 / f"{name}.kicad_pcb"; models = json.load(open(V2 / "lib/3d/models.json"))
    if path.exists():
        path.unlink()
    b = P.NewBoard(str(path)); b.SetCopperLayerCount(4)
    v = lambda x, y: P.VECTOR2I(mm(OX + x), mm(OY + y))
    ds = b.GetDesignSettings()
    ds.m_TrackMinWidth = mm(.15); ds.m_MinClearance = mm(.13); ds.m_ViasMinSize = mm(.4); ds.m_MinThroughDrill = mm(.2); ds.m_ViasMinAnnularWidth = mm(.075)
    ds.m_CopperEdgeClearance = mm(.3); ds.m_HoleClearance = mm(.2); ds.m_HoleToHoleMin = mm(.25); ds.m_SolderMaskMinWidth = 0; ds.SetBoardThickness(mm(1.6)); ds.m_MinResolvedSpokes = 1
    nc = ds.m_NetSettings.GetDefaultNetclass(); nc.SetClearance(mm(.13)); nc.SetTrackWidth(mm(.2)); nc.SetViaDiameter(mm(.45)); nc.SetViaDrill(mm(.3))
    tb = b.GetTitleBlock(); tb.SetTitle("Desktop Speaker v2"); tb.SetRevision("1.0"); tb.SetDate("2026-12-24"); b.SetTitleBlock(tb)
    ni = {}
    for n in sorted(set(nets.values())):
        ni[n] = P.NETINFO_ITEM(b, n); b.Add(ni[n])
    W, H, R = spec.W, spec.H, 2.0
    def edge(shape, *pts):
        s = P.PCB_SHAPE(b, shape); s.SetLayer(P.Edge_Cuts); s.SetWidth(mm(.1))
        if shape == P.SHAPE_T_ARC:
            s.SetArcGeometry(v(*pts[0]), v(*pts[1]), v(*pts[2]))
        else:
            s.SetStart(v(*pts[0])); s.SetEnd(v(*pts[1]))
        b.Add(s)
    k = R * (1 - .5 ** .5)
    for a, c in (((R, 0), (W - R, 0)), ((W, R), (W, H - R)), ((W - R, H), (R, H)), ((0, H - R), (0, R))):
        edge(P.SHAPE_T_SEGMENT, a, c)
    for a, m, c in (((0, R), (k, k), (R, 0)), ((W - R, 0), (W - k, k), (W, R)), ((W, H - R), (W - k, H - k), (W - R, H)), ((R, H), (k, H - k), (0, H - R))):
        edge(P.SHAPE_T_ARC, a, m, c)
    for r, c in comps.items():
        f = load(c["fp"]); f.SetReference(r); f.SetValue(c["value"]); x, y, a = place[r]
        f.SetPath(P.KIID_PATH(c["sheet"] + c["ts"].split()[0])); f.SetSheetname(c["sheetname"]); f.SetSheetfile(c["sheetname"].strip("/") + ".kicad_sch")
        f.SetDNP(c["dnp"]); f.SetExcludedFromBOM(False)
        for p in f.Pads():
            if (r, p.GetNumber()) in nets:
                p.SetNet(ni[nets[r, p.GetNumber()]])
        n = c["fp"].split(":")[1]
        if n in models:
            m = models[n]; f.Models().clear(); q = P.FP_3DMODEL(); q.m_Filename = "${KIPRJMOD}/lib/3d/" + m["file"]
            q.m_Offset = P.VECTOR3D(*m["offset"]); q.m_Rotation = P.VECTOR3D(*m["rotate"]); f.Models().push_back(q)
        for k, t in c["fields"].items():
            if k not in ("Reference", "Value", "Footprint", "Datasheet", "Description") and t:
                f.SetField(k, t)
        for fl in f.GetFields():
            if fl.GetName() == "Datasheet":
                fl.SetText(c["sheet_ds"])
            if fl.GetName() == "Description":
                fl.SetText(c["desc"])
            if not (fl.IsReference() or fl.IsValue()):
                fl.SetVisible(False)
        f.SetPosition(v(x, y)); f.SetOrientationDegrees(a); b.Add(f)
    for i, (x, y) in enumerate(spec.HOLES):
        f = load("MountingHole:MountingHole_3.2mm_M3"); f.SetReference(f"H{i + 1}"); f.SetPosition(v(x, y)); f.SetBoardOnly(True); f.SetExcludedFromBOM(True); f.SetExcludedFromPosFiles(True)
        f.Reference().SetVisible(False); b.Add(f)
    for i, (x, y) in enumerate(spec.FID):
        f = load("Fiducial:Fiducial_1mm_Mask2mm"); f.SetReference(f"FID{i + 1}"); f.SetPosition(v(x, y)); f.SetBoardOnly(True); f.SetExcludedFromBOM(True); f.SetExcludedFromPosFiles(True); f.Reference().SetVisible(False); b.Add(f)
    LAY = dict(F=P.F_Cu, I1=P.In1_Cu, I2=P.In2_Cu, B=P.B_Cu)
    for z in cu.get("zones", []):
        o = P.ZONE(b); o.SetLayer(LAY[z["l"]]); o.SetNet(ni[z["net"]]); o.SetZoneName(z.get("name", ""))
        c = P.SHAPE_LINE_CHAIN(); [c.Append(v(*q)) for q in z["poly"]]; c.SetClosed(True); o.Outline().AddOutline(c)
        o.SetAssignedPriority(z["prio"]); o.SetLocalClearance(mm(z.get("clr", .2))); o.SetMinThickness(mm(z.get("min", .25)))
        o.SetPadConnection(P.ZONE_CONNECTION_FULL if z.get("solid") else P.ZONE_CONNECTION_THERMAL); o.SetThermalReliefGap(mm(.25)); o.SetThermalReliefSpokeWidth(mm(.4))
        o.SetIslandRemovalMode(P.ISLAND_REMOVAL_MODE_ALWAYS); b.Add(o)
    for z in cu.get("keeps", []) + [dict(name="foot of the debug cable", **k) for k in spec.KEEPOUT]:
        for l in z["l"]:
            o = P.ZONE(b); o.SetLayer(LAY[l]); o.SetIsRuleArea(True); o.SetZoneName(z["name"]); o.SetDoNotAllowTracks(z.get("tracks", False)); o.SetDoNotAllowVias(z.get("vias", False)); o.SetDoNotAllowZoneFills(z.get("pour", True)); o.SetDoNotAllowPads(False); o.SetDoNotAllowFootprints(False)
            c = P.SHAPE_LINE_CHAIN(); [c.Append(v(*q)) for q in z["poly"]]; c.SetClosed(True); o.Outline().AddOutline(c); b.Add(o)
    rt = json.load(open(HERE / "routes.json")) if (HERE / "routes.json").exists() else dict(tracks=[], vias=[])
    for t in rt["tracks"]:
        s = P.PCB_TRACK(b); s.SetLayer(LAY[t["l"]]); s.SetNet(ni[t["net"]]); s.SetWidth(mm(t["w"])); s.SetStart(v(*t["a"])); s.SetEnd(v(*t["b"])); b.Add(s)
    for t in rt["vias"] + cu.get("vias", []):
        s = P.PCB_VIA(b); s.SetNet(ni[t["net"]]); s.SetWidth(mm(t["d"])); s.SetDrill(mm(t["h"])); s.SetPosition(v(*t["c"])); b.Add(s)
    if (HERE / "finish.py").exists():
        import finish
        finish.run(P, b, v, mm, place, comps)
    P.SaveBoard(str(path), b)
    t = path.read_text(encoding="utf-8"); assert t.count("\t(setup\n") == 1; path.write_text(t.replace("\t(setup\n", "\t(setup\n" + STACK, 1), encoding="utf-8", newline="\n")
    pro = path.with_suffix(".kicad_pro"); j = json.load(open(pro, encoding="utf-8")); s = j["board"]["design_settings"].setdefault("rule_severities", {})
    s["silk_edge_clearance"] = "ignore"        # the edge plugs' outlines reach past the board edge; the factory cuts them off
    json.dump(j, open(pro, "w", encoding="utf-8", newline="\n"), indent=2)
    print("board saved", len(b.GetFootprints()), "footprints", len(b.GetTracks()), "tracks and vias")


def dump(out, name="DesktopSpeaker-v2"):
    """copper of the finished board, for current.py and islands.py"""
    b = P.LoadBoard(str(V2 / f"{name}.kicad_pcb")); LAY = {P.F_Cu: "F", P.In1_Cu: "I1", P.In2_Cu: "I2", P.B_Cu: "B"}; o = dict(zones=[], tracks=[], vias=[], pads=[])
    u = lambda p: [round(p.x / 1e6 - OX, 4), round(p.y / 1e6 - OY, 4)]
    for z in b.Zones():
        if not z.GetIsRuleArea():
            for l, n in LAY.items():
                if z.IsOnLayer(l):
                    s = z.GetFilledPolysList(l)
                    for i in range(s.OutlineCount()):
                        r = lambda c: [u(c.CPoint(k)) for k in range(c.PointCount())]
                        o["zones"].append(dict(l=n, net=z.GetNetname(), name=z.GetZoneName(), poly=r(s.Outline(i)), holes=[r(s.Hole(i, h)) for h in range(s.HoleCount(i))]))
    for t in b.GetTracks():
        if t.GetClass() == "PCB_VIA":
            o["vias"].append(dict(net=t.GetNetname(), c=u(t.GetPosition()), d=t.GetWidth(P.F_Cu) / 1e6, h=t.GetDrill() / 1e6))
        else:
            o["tracks"].append(dict(net=t.GetNetname(), l=LAY[t.GetLayer()], w=t.GetWidth() / 1e6, a=u(t.GetStart()), b=u(t.GetEnd())))
    json.dump(o, open(out, "w")); print({k: len(v) for k, v in o.items()})


if __name__ == "__main__":
    dict(parts=parts, make=make, dump=dump)[sys.argv[1]](*sys.argv[2:])
