#!/usr/bin/env python3
"""silk16.py IN OUT : move the silk texts that the RT-16 bulk caps cover to the nearest free spot (spiral search).
Free = text box + 0.2 mm clear of every other F.Silkscreen item box, every F.Cu pad box, every other
footprint courtyard box (no label on top of another part) and the board edge."""
import sys, math, pcbnew
IU, mm = pcbnew.FromMM, pcbnew.ToMM
b = pcbnew.LoadBoard(sys.argv[1])
MOVE_BOARD = ['J9 Front Left', 'J11 Woofer', 'PVDD_AMP', 'AMP_FAULT_N']   # search order: connector labels first
targets = []
for d in b.Drawings():
    if isinstance(d, pcbnew.PCB_TEXT) and d.GetLayer() == pcbnew.F_SilkS and d.GetText() in MOVE_BOARD:
        c = d.GetPosition()
        if (100 < mm(c.x) < 125 and 140 < mm(c.y) < 156) or (195 < mm(c.x) < 215 and 140 < mm(c.y) < 156):
            targets.append(d)
targets.sort(key=lambda d: MOVE_BOARD.index(d.GetText()))
# reference fields: centred on their own part (C317/C318 turned 90 deg and 0.8 mm high so they sit between the pads)
for r in ('C317', 'C318', 'L205'):
    f = b.FindFootprintByReference(r); fr = f.Reference()
    fr.SetPosition(f.GetPosition())
    if r != 'L205':
        fr.SetTextAngleDegrees(90); fr.SetTextSize(pcbnew.VECTOR2I(IU(0.8), IU(0.8))); fr.SetTextThickness(IU(0.12))
    print('  %-14s reference centred on the part' % r)
print('moving', [t.GetText() for t in targets])
def box(it, m=0.0):
    bb = it.GetBoundingBox(); return (mm(bb.GetLeft()) - m, mm(bb.GetTop()) - m, mm(bb.GetRight()) + m, mm(bb.GetBottom()) + m)
def obstacles(skip, own=None):
    ob = []
    for d in b.Drawings():
        if d.GetLayer() == pcbnew.F_SilkS and d not in skip: ob.append(box(d))
    for f in b.Footprints():
        for g in f.GraphicalItems():
            if g.GetLayer() == pcbnew.F_SilkS: ob.append(box(g))
        for fl in f.GetFields():
            if fl.IsVisible() and fl.GetLayer() == pcbnew.F_SilkS and fl not in skip: ob.append(box(fl))
        for p in f.Pads():
            if p.IsOnLayer(pcbnew.F_Mask) or p.IsOnLayer(pcbnew.F_Cu): ob.append(box(p))
        cy = f.GetCourtyard(pcbnew.F_CrtYd)
        if f is not own and cy.OutlineCount():
            bb = cy.BBox(); ob.append((mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom())))
    return ob
edge = b.GetBoardEdgesBoundingBox()
E = (mm(edge.GetLeft()) + 1, mm(edge.GetTop()) + 1, mm(edge.GetRight()) - 1, mm(edge.GetBottom()) - 1)
ov = lambda a, c: a[0] < c[2] and c[0] < a[2] and a[1] < c[3] and c[1] < a[3]
for t in targets:
    own = t.GetParentFootprint() if isinstance(t, pcbnew.PCB_FIELD) else None
    ob = obstacles([x for x in targets], own)
    ob = [o for o in ob]
    ob += [box(x, 0) for x in targets if x is not t and getattr(x, '_placed', False)]
    p0 = t.GetPosition(); best = None
    for r in [i * 0.25 for i in range(0, 60)]:
        for k in range(max(1, int(2 * math.pi * r / 0.25))):
            a = 2 * math.pi * k / max(1, int(2 * math.pi * r / 0.25))
            dx, dy = r * math.cos(a), r * math.sin(a)
            t.SetPosition(pcbnew.VECTOR2I(p0.x + IU(dx), p0.y + IU(dy)))
            bx = box(t, 0.2)
            if bx[0] < E[0] or bx[1] < E[1] or bx[2] > E[2] or bx[3] > E[3]: continue
            if not any(ov(bx, o) for o in ob): best = (dx, dy); break
        if best: break
    if best is None:
        t.SetPosition(p0); print('  no spot for', t.GetText()); continue
    t._placed = True
    print('  %-14s moved by (%.2f, %.2f) to (%.2f, %.2f)' % (t.GetText(), best[0], best[1], mm(t.GetPosition().x), mm(t.GetPosition().y)))
pcbnew.SaveBoard(sys.argv[2], b)
