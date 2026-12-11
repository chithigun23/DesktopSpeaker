#!/usr/bin/env python3
"""add16.py IN.kicad_pcb OUT.kicad_pcb : RT-16 additions (KiCad python; no zone fill here, refill in a separate process).
 1. C317 / C318: 100 uF 25 V hybrid polymer (same part as C275), local PVDD bulk for U6 / U7 (audio review C2).
    Each pad gets a 1.6 mm stub to three 0.6/0.3 vias: PVDD vias land on the In2 PVDD plane, GND vias on In1/B GND.
 2. U10 exposed pad: one 0.5/0.2 GND via at the pad centre (audio review C3); clear of the four paste windows by > 0.1 mm.
Footprint, fields and the schematic link are copied from C275 and the new symbols in Amplifiers.kicad_sch."""
import sys, pcbnew

IU = pcbnew.FromMM
b = pcbnew.LoadBoard(sys.argv[1])
LIB = 'DesktopSpeaker-kicad/kicad-library/footprint'
src = b.FindFootprintByReference('C275')
SHEET = '/1c0e824e-98ce-4806-8137-f590f469c175/'
PV = b.FindNet('/Amplifiers/PVDD_AMP'); GND = b.FindNet('GND')
NEW = [('C317', 'cc8431ba-3493-415b-bb24-31b4a9282bbb', 116.76, 149.8, 111.61, 121.91),
       ('C318', '4d60bb8d-9b40-41d2-9204-7925d5cdbdba', 207.04, 150.3, 201.89, 212.19)]


def via(x, y, net, d=0.6, dr=0.3):
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(pcbnew.VECTOR2I(IU(x), IU(y))); v.SetWidth(IU(d)); v.SetDrill(IU(dr)); v.SetNet(net)
    v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    b.Add(v)


def seg(x1, y1, x2, y2, w, net):
    t = pcbnew.PCB_TRACK(b)
    t.SetStart(pcbnew.VECTOR2I(IU(x1), IU(y1))); t.SetEnd(pcbnew.VECTOR2I(IU(x2), IU(y2)))
    t.SetWidth(IU(w)); t.SetLayer(pcbnew.F_Cu); t.SetNet(net)
    b.Add(t)


for ref, uid, x, y, xv_pv, xv_g in NEW:
    if b.FindFootprintByReference(ref):
        sys.exit('ABORT: %s already on the board' % ref)
    fp = pcbnew.FootprintLoad(LIB, 'CP_Elec_6.3x7.7')
    fp.SetParent(b)
    fp.SetReference(ref); fp.SetValue(src.GetValue())
    for fld in src.GetFields():
        n = fld.GetName()
        if n in ('Reference', 'Value', 'Footprint'):
            continue
        fp.SetField(n, fld.GetText())
        f2 = fp.GetField(n); f2.SetVisible(fld.IsVisible()); f2.SetLayer(fld.GetLayer())
    fp.SetFPIDAsString('DesktopSpeaker:CP_Elec_6.3x7.7')
    fp.SetPath(pcbnew.KIID_PATH(SHEET + uid))
    fp.SetAttributes(src.GetAttributes())
    b.Add(fp)
    fp.SetPosition(pcbnew.VECTOR2I(IU(x), IU(y))); fp.SetOrientationDegrees(0)
    # reference/value text as on C275 (relative offsets kept by FootprintLoad defaults)
    for p in fp.Pads():
        p.SetNet(PV if p.GetNumber() == '1' else GND)
    p1 = [p for p in fp.Pads() if p.GetNumber() == '1'][0].GetPosition()
    p2 = [p for p in fp.Pads() if p.GetNumber() == '2'][0].GetPosition()
    seg(pcbnew.ToMM(p1.x), y, xv_pv, y, 1.6, PV)
    seg(pcbnew.ToMM(p2.x), y, xv_g, y, 1.6, GND)
    for dy in (-0.75, 0.0, 0.75):
        via(xv_pv, y + dy, PV)
        via(xv_g, y + dy, GND)
    print('added', ref, 'at', x, y, 'pads', [(p.GetNumber(), p.GetNetname()) for p in fp.Pads()])

u10 = b.FindFootprintByReference('U10')
ep = [p for p in u10.Pads() if p.GetNumber() == '17'][0]
via(pcbnew.ToMM(ep.GetPosition().x), pcbnew.ToMM(ep.GetPosition().y), GND, 0.5, 0.2)
print('added U10 EP via at', pcbnew.ToMM(ep.GetPosition().x), pcbnew.ToMM(ep.GetPosition().y))
pcbnew.SaveBoard(sys.argv[2], b)
print('saved', sys.argv[2])
