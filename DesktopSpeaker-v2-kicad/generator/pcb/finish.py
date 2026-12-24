"""Silkscreen: logo with version, plug markings, part references where they fit"""
import os
import marks
from geom import box
import spec
LIB = os.path.expanduser("~/Documents/kicad-library/footprints/CG_Logo.pretty")


def run(P, b, v, mm, place, comps):
    f = P.FootprintLoad(LIB, "CG_Logo_Small"); f.SetFPID(P.LIB_ID("CG_Logo", "CG_Logo_Small")); f.SetReference("LOGO1"); f.SetPosition(v(*marks.LOGO)); f.Reference().SetVisible(False); b.Add(f)
    layer = P.F_SilkS; put = []

    def text(s, x, y, h, a=0, just=None):
        t = P.PCB_TEXT(b); t.SetText(s); t.SetLayer(layer); t.SetTextSize(P.VECTOR2I(mm(h), mm(h))); t.SetTextThickness(mm(max(.12, h * .15))); t.SetPosition(v(x, y)); t.SetTextAngleDegrees(a); b.Add(t)
        put.append(t.GetBoundingBox()); return t
    for m in marks.TEXT:
        text(*m)
    # ---- part references: smallest move that keeps clear of pads, holes, other text and outlines
    pads, bodies = [], []
    for f in b.GetFootprints():
        for p in f.Pads():
            q = p.GetBoundingBox(); q.Inflate(mm(.12)); pads.append(q)
        for g in f.GraphicalItems():
            if g.GetLayer() == layer and g.GetClass() == "PCB_SHAPE":
                if g.GetShape() == P.SHAPE_T_SEGMENT:
                    q = g.GetBoundingBox(); q.Inflate(mm(.1)); bodies.append(q)
                elif f.GetReference() == "LOGO1":
                    q = g.GetBoundingBox(); bodies.append(q)
    vias = []
    for t in b.GetTracks():
        if t.GetClass() == "PCB_VIA":
            q = P.BOX2I(t.GetPosition() - P.VECTOR2I(mm(.17), mm(.17)), P.VECTOR2I(mm(.34), mm(.34))); vias.append(q)
    logo = next(f for f in b.GetFootprints() if f.GetReference() == "LOGO1").GetBoundingBox(True); bodies.append(logo)
    cell = {}; C = mm(2)

    def add(q, kind):
        for i in range(q.GetLeft() // C, q.GetRight() // C + 1):
            for j in range(q.GetTop() // C, q.GetBottom() // C + 1):
                cell.setdefault((i, j), []).append((q, kind))
    for L_, k in ((pads, 1), (bodies, 1), (vias, 0), (put, 1)):
        for q in L_:
            add(q, k)

    def hits(q, own=""):
        n = 0
        for i in range(q.GetLeft() // C, q.GetRight() // C + 1):
            for j in range(q.GetTop() // C, q.GetBottom() // C + 1):
                for o, k in cell.get((i, j), ()):
                    if k != own and o.Intersects(q):
                        if k:
                            return 99
                        n += 1
        return n
    hidden = []           # nothing under or on another part
    for f in b.GetFootprints():
        if f.GetReference() in comps:
            x0, y0, x1, y1 = box(f.GetReference())
            if min(x1 - x0, y1 - y0) > 1.6:
                o = v(x0 + .3, y0 + .3); add(P.BOX2I(o, v(x1 - .3, y1 - .3) - o), f.GetReference())
    parts = [f for f in b.GetFootprints() if f.GetReference() in comps]
    for f in b.GetFootprints():
        for g in f.GraphicalItems():
            if g.GetLayer() == layer and g.GetClass() == "PCB_TEXT" and f.GetReference() != "LOGO1":
                add(g.GetBoundingBox(), 1)

    def place_one(f, dry=False):
        t = f.Reference(); t.SetLayer(layer); t.SetVisible(True); t.SetKeepUpright(True); done = False; free = 0
        x0, y0, x1, y1 = box(f.GetReference()); o_ = v(x0, y0); cb = P.BOX2I(o_, v(x1, y1) - o_); cx, cy = cb.GetCenter().x, cb.GetCenter().y; big = f.GetReference()[0] not in "RC" or cb.GetWidth() > mm(4)
        for h in ((1.0, .8) if big else (.8,)):
            t.SetTextSize(P.VECTOR2I(mm(h), mm(h))); t.SetTextThickness(mm(.13 if h < 1 else .15)); best = None
            for a in (0, 90):
                t.SetTextAngleDegrees(a); t.SetPosition(P.VECTOR2I(cx, cy)); q = t.GetBoundingBox(); w2, h2 = q.GetWidth() / 2, q.GetHeight() / 2 * .92
                X, Y = cb.GetWidth() / 2, cb.GetHeight() / 2; g = mm(.05); S = []
                for k in range(0, 24 if f.GetReference()[0] not in "RC" else 4):
                    d = mm(.25) * k
                    S += [(0, -Y - h2 - g - d), (0, Y + h2 + g + d), (-X - w2 - g - d, 0), (X + w2 + g + d, 0)]
                S = [(dx + ox, dy + oy, abs(ox) + abs(oy)) for dx, dy in S for ox, oy in [(0, 0)] + [(s * mm(.3) * m, 0) if dx == 0 else (0, s * mm(.3) * m) for m in range(1, 13 if f.GetReference()[0] not in "RC" else 4) for s in (-1, 1)]]
                if big and min(X, Y) > mm(2):
                    S.append((0, 0, mm(8)))
                for dx, dy, e in S:
                    q = P.BOX2I(P.VECTOR2I(int(cx + dx - w2), int(cy + dy - h2)), P.VECTOR2I(int(2 * w2), int(2 * h2)))
                    if q.GetLeft() < mm(50.4) or q.GetTop() < mm(50.4) or q.GetRight() > mm(50 + spec.W - .4) or q.GetBottom() > mm(50 + spec.H - .4):
                        continue
                    n = hits(q, f.GetReference())
                    if n < 50:
                        free += 1
                        c = max(0, max(abs(dx) - X - w2, abs(dy) - Y - h2)) + e * .5 + n * mm(.4) + (mm(.1) if a else 0)
                        if best is None or c < best[0]:
                            best = (c, a, cx + dx, cy + dy, q)
            if best and not dry:
                t.SetTextAngleDegrees(best[1]); t.SetPosition(P.VECTOR2I(int(best[2]), int(best[3]))); add(best[4], 1); done = True; break
        if not done:
            t.SetVisible(False)
        return free if dry else done
    # chips, plugs and the like first, then the small parts with the fewest free spots
    order = sorted(parts, key=lambda f: (f.GetReference()[0] in "RC", place_one(f, True), f.GetReference()))
    for f in order:
        if f.GetReference() in marks.REF:
            x, y, a = marks.REF[f.GetReference()]; t = f.Reference(); t.SetLayer(layer); t.SetVisible(True); t.SetTextSize(P.VECTOR2I(mm(1), mm(1))); t.SetTextThickness(mm(.15)); t.SetTextAngleDegrees(a); t.SetPosition(v(x, y))
        elif not place_one(f):
            hidden.append(f.GetReference())
    print("references that do not fit on the silkscreen:", len(hidden), " ".join(hidden))
