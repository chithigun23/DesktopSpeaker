"""Geometry of the v17 enclosure. parts() returns a dict name -> Part(shape, group, colour)."""
import os
from collections import OrderedDict
import cadquery as cq
import params as P
import boardstep

V = cq.Vector
CADP = os.path.join(P.REPO, 'ai-files', 'cad')

class Part:
    def __init__(s, shape, group, col, alpha=1.0):
        s.shape, s.group, s.col, s.alpha = shape, group, col, alpha

def val(w):
    if isinstance(w, cq.Shape):
        return w
    v = w.combine().vals() if len(w.vals()) > 1 else w.vals()
    return v[0] if len(v) == 1 else cq.Compound.makeCompound(v)

def box(x0, x1, y0, y1, z0, z1, r=0):
    b = cq.Workplane('XY').box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))
    return b.edges('|Z').fillet(r) if r else b

def cyl(r, x, y, z0, z1):
    return cq.Workplane('XY').circle(r).extrude(z1 - z0).translate((x, y, z0))

def cyly(r, x, z, y0, y1):        # axis along Y
    return cq.Workplane(cq.Plane((x, y0, z), (1, 0, 0), (0, 1, 0))).circle(r).extrude(y1 - y0)

def cylx(r, y, z, x0, x1):        # axis along X
    return cq.Workplane(cq.Plane((x0, y, z), (0, 1, 0), (1, 0, 0))).circle(r).extrude(x1 - x0)

def cone(r0, r1, x, y, z0, z1):
    return cq.Workplane(obj=cq.Solid.makeCone(r0, r1, z1 - z0, V(x, y, z0)))

def post(r, x, y, zc, z0, z1):
    """column with a 45 degree cone below, one turned body"""
    return cq.Workplane('XZ').polyline([(0, zc), (.6, zc), (r, z0), (r, z1), (0, z1)]).close().revolve(360, (0, 0, 0), (0, 1, 0)).translate((x, y, 0))

def slot(l, w, x, y, z0, z1):
    return cq.Workplane('XY').slot2D(l, w).extrude(z1 - z0).translate((x, y, z0))

def cav(d, z0, z1):
    """Inside of the shell moved in by d, without the five screw columns."""
    hx, r = P.W / 2 - P.T - d, max(P.R_OUT - P.T - d, .4)
    c = box(-hx, hx, P.FRONT_IN + d, P.D - P.T - d, z0, z1, r)
    R = P.COL_R + d
    for s in (-1, 1):
        x = s * P.COL_X; far = s * 90
        lo = lambda a, b: (min(a, b), max(a, b))
        # rear corners: round column joined to both walls
        c = c.cut(cyl(R, x, P.COL_Y, z0, z1)).cut(box(*lo(x - s * R, far), P.COL_Y, 170, z0, z1)).cut(box(*lo(x, far), P.COL_Y - R, 170, z0, z1))
        # front corners: column joined to the side wall
        x = s * P.COL_FX
        c = c.cut(cyl(R, x, P.COL_FY, z0, z1)).cut(box(*lo(x, far), P.COL_FY - R, P.COL_FY + R, z0, z1))
    # front middle: column joined to the front wall
    return c.cut(cyl(R, 0, P.COL_FY, z0, z1)).cut(box(-R, R, 0, P.COL_FY, z0, z1))

# ------------------------------------------------------------------ places used by more than one part
COLS = [(s * P.COL_X, P.COL_Y) for s in (-1, 1)] + [(s * P.COL_FX, P.COL_FY) for s in (-1, 1)] + [(0, P.COL_FY)]
POSTS = [(P.bx(x), P.by(y)) for i, (x, y) in enumerate(P.HOLES) if i != 2]      # board screws that also hold the roof
H3 = (P.bx(P.HOLES[2][0]), P.by(P.HOLES[2][1]))                                  # board screw that ends in the roof
ROOFS = [(0.0, 35.2, 4.0), (23.6, 147.0, 3.9)]                                    # screws that hold only the roof
GROM = (9.0, 42.0)                                                                # woofer lead through the roof
HATCH_SCR = [(34.0, 148.0), (48.0, 148.0)]
OPEN = (29.7, 75.9, 57.7, 141.9)                                                  # hatch opening
PCX = P.PACK_X0 + P.PACK[0] / 2                                                   # middle of the pack
ENDS = (52.5, 11.0, 61.1), (38.0, 44.0, 143.8, 148.8)                             # vent notch under the front end gap; vent slot behind the rear end
FEET = [(-60, 9.5), (60, 9.5), (-61.5, 149.2), (61.5, 149.2)]
WFH = [(P.WF_X + a * P.WF_HOLE_SQ / 2, P.WF_Y + b * P.WF_HOLE_SQ / 2) for a in (-1, 1) for b in (-1, 1)]
TONGUES = [65.0, 40.0]
SHAFT = (P.bx(P.SHAFT[0]), P.by(P.SHAFT[1])); LED = (P.bx(P.LED[0]), P.by(P.LED[1]))
XE, YE = P.bx(P.BW), P.by(P.BD)                                                   # board edges with the sockets (left, rear)
Y44, Y635, Y35 = P.by(P.HP44_Y), P.by(P.HP635_Y), P.by(P.HP35_Y)
Z635, ZPJ, ZUSB, ZBTN, Z44 = (P.BZ + z for z in (P.Z_635, P.Z_PJ, P.Z_USB, P.Z_BTN, P.Z_44))
XU, XB, XA = P.bx(P.USB_X), P.bx(P.BTN_X), P.bx(P.AUX_X)
MIC_SCR = [(P.MIC_X0 + x, P.MIC_Y0 + y) for x, y in P.MIC_HOLES]; MIC_PORT = (P.MIC_X0 + P.MIC_PORT[0], P.MIC_Y0 + P.MIC_PORT[1])
# connector plates: block (through the wall) and flange
SB = (86.7, 129.7, 59.35, 79.0); SF = (77.0, 139.4, 57.4, 80.6); S_SCR = [(81.9, 69.0), (134.5, 69.0)]         # y0 y1 z0 z1
TRENCH = (Y44 - 6.7, Y35 + 5.95, 60.15, 77.85)            # shared recess for the three headphone plugs, y0 y1 z0 z1
RB = (-62.0, 8.9, 59.4, 73.3); RF = (-72.0, 20.0, 57.4, 78.0); R_SCR = [(-66.5, 72.0), (14.5, 72.0)]           # x0 x1 z0 z1
OUT_S = -(P.W / 2 - P.PL_REB + P.PL_FOAM + P.PL_FL)      # outer face of the side plate
OUT_R = P.D - P.PL_REB + P.PL_FOAM + P.PL_FL
RKX = P.W / 2                                            # rocker panel face (right side)

# ------------------------------------------------------------------ printed parts
def base():
    b = box(-P.W / 2, P.W / 2, 0, P.D, 0, P.BASE_T, P.R_OUT)
    b = b.union(cav(P.GAP, P.BASE_T, 6.2).cut(cav(P.GAP + 2.0, P.BASE_T, 6.2)))                    # low rib the gasket cord lies against
    foot = lambda z0, z1: box(-90, 90, P.BOX_Y0, 170, z0, z1).union(box(P.BAY_X0 - P.WALL, 90, P.BAY_Y0 - P.BAY_FWALL, 60, z0, z1)).union(box(-P.NOSE_X, P.NOSE_X, P.NOSE_Y0, 60, z0, z1))
    body = cav(P.GAP, P.BASE_T, P.RIM_Z).intersect(foot(P.BASE_T, P.RIM_Z))
    din = P.GAP + P.WALL
    inner = cav(din, P.BASE_T, P.RIM_Z + 1)
    cham = inner.intersect(box(-90, P.BAY_X0 - P.WALL, P.BOX_Y0 + P.WALL, 170, P.BASE_T, 60).union(
        box(-P.NOSE_X + P.WALL, P.NOSE_X - P.WALL, P.NOSE_Y0 + P.WALL, 70, P.BASE_T, 60)))
    bay = cav(P.GAP + P.BAY_WALL, P.BASE_T, P.BAY_ZTOP).intersect(box(P.BAY_X0, 90, P.BAY_Y0, 170, P.BASE_T, P.BAY_ZTOP))
    body = body.cut(cham).cut(bay)
    # wider land for the roof gasket: outward at the front and the nose, inward at the side and rear, always with a 45 degree underside
    o = P.LAND - P.WALL; z2, z1 = P.RIM_Z, P.RIM_Z - 2.6
    tri = lambda a, s: [(a - s * .5, z2), (a + s * o, z2), (a + s * o, z1), (a, z1 - o), (a - s * .5, z1 - o)]
    def ribx(y, s, x0, x1):       # runs along X
        return cq.Workplane(cq.Plane((x0, 0, 0), (0, 1, 0), (1, 0, 0))).polyline(tri(y, s)).close().extrude(x1 - x0)
    def riby(x, s, y0, y1):       # runs along Y
        return cq.Workplane(cq.Plane((0, y0, 0), (-1, 0, 0), (0, 1, 0))).polyline([(-a, z) for a, z in tri(x, s)]).close().extrude(y1 - y0)
    wx = P.W / 2 - P.T - P.GAP
    adds = [ribx(P.BOX_Y0, -1, -wx, -P.NOSE_X), ribx(P.BOX_Y0, -1, P.NOSE_X, P.BAY_X0 + 3), ribx(P.NOSE_Y0, -1, -P.NOSE_X - o, P.NOSE_X + o),
            riby(-P.NOSE_X, -1, P.NOSE_Y0 - o, P.BOX_Y0), riby(P.NOSE_X, 1, P.NOSE_Y0 - o, P.BOX_Y0),
            riby(-wx + P.WALL, 1, P.BOX_Y0 + 1, 142.5), ribx(P.D - P.T - P.GAP - P.WALL, -1, -68, 28)]
    adds += [post(3.7, x, y, 40.9, 44, P.ROOF_Z0) for x, y in POSTS]                                  # posts for the roof, on 45 degree cones
    adds += [post(r, x, y, 40.9, 44.2, P.ROOF_Z0) for x, y, r in ROOFS]
    adds += [cyl(3.6, x, y, 1, 11) for x, y in HATCH_SCR]
    adds += [box(x - 7, x + 7, OPEN[2] - 7.2, P.BAY_Y0 - P.BAY_FWALL + .5, 1, 7.2) for x in TONGUES]
    # two upright ribs stop the pack in Y. They touch the middle of its end faces, between the cells, so no cell vent is covered
    yf, yr = P.PACK_Y0 - P.STOP, P.PACK_Y0 + P.PACK[1] + P.STOP; yw = P.D - P.T - P.GAP - P.BAY_WALL
    adds += [cq.Workplane('YZ').polyline([(P.BAY_Y0 - .5, 6.0), (P.BAY_Y0, 6.0), (yf, 6.0 + yf - P.BAY_Y0), (yf, 44), (P.BAY_Y0 - .5, 44)]).close().extrude(3).translate((PCX - 1.5, 0, 0)),
             box(PCX - 1.5, PCX + 1.5, yr + .6, yw + .5, 3.5, 44).union(box(PCX - 1.5, PCX + 1.5, yr, yr + .7, 5, 44))]
    b = b.union(body)
    for i, a in enumerate(adds):
        v0 = val(b).Volume(); c = b.union(a, tol=1e-3); v1 = val(c).Volume()
        if v1 < v0 - .5 or not val(c).isValid():
            raise RuntimeError('base: adding piece %d failed (%.0f to %.0f mm3)' % (i, v0, v1))
        b = c
    # cuts
    b = b.cut(box(P.BAY_X0 + .7, 40, 58.5, 70, 40, P.BAY_ZTOP))                                     # the roof post at the bay's corner must not touch a larger pack
    for x, y in POSTS + [ROOFS[0][:2]]:
        b = b.cut(cyl(P.PILOT, x, y, P.ROOF_Z0 - 9.5, P.ROOF_Z0 + 1))
    b = b.cut(cyl(1.3, *ROOFS[1][:2], P.ROOF_Z0 - 9.5, P.ROOF_Z0 + 1))                              # nylon screw, no insert: 10 mm from the antenna
    for x, y in HATCH_SCR:
        b = b.cut(cyl(P.PILOT, x, y, 2.0, 9.6))
    for x, y in COLS:
        b = b.cut(cyl(P.CLR, x, y, -1, 9))
    for x, y in WFH:
        b = b.cut(cyl(P.WF_SCREW_CLR / 2, x, y, -1, 5))
    x0, x1, y0, y1 = OPEN
    b = b.cut(box(x0, x1, y0, y1, -1, P.BASE_T + .01)).cut(box(x0 - 1.8, x1 + 1.8, y0, y1 + 1.2, -1, 2.0)).cut(box(29.6, 52.2, y1 - 1, 151.6, -1, 2.0)).cut(box(*ENDS[1], 1, P.BASE_T + .01))
    for x in TONGUES:
        b = b.cut(box(x - 5.3, x + 5.3, y0 - 5.2, y0 + .1, 1.8, 5.6))
    b = b.cut(box(*P.GLAND, P.BAY_ZTOP - 1, P.RIM_Z + 1))
    # woofer opening with a guard grid in the lowest 2 mm
    b = b.cut(cyl(P.WF_CUTOUT / 2, P.WF_X, P.WF_Y, -1, P.BASE_T + 1))
    g = cyl(P.WF_CUTOUT / 2 + .5, P.WF_X, P.WF_Y, 0, 2.0)
    keep = cyl(7, P.WF_X, P.WF_Y, 0, 2.0).union(cyl(23.2, P.WF_X, P.WF_Y, 0, 2.0).cut(cyl(20.8, P.WF_X, P.WF_Y, 0, 2.0)))
    for a in range(0, 180, 45):
        keep = keep.union(box(-40, 40, -1.2, 1.2, 0, 2.0).rotate((0, 0, 0), (0, 0, 1), a).translate((P.WF_X, P.WF_Y, 0)))
    return val(b.union(g.intersect(keep)).clean())

def _roof_outline(z0, z1, grow=0):
    o = P.LAND - P.WALL
    a = box(-90, P.BAY_X0 + 2.5, P.BOX_Y0 - o, 170, z0, z1).union(box(-P.NOSE_X - o, P.NOSE_X + o, P.NOSE_Y0 - o, 60, z0, z1))
    return cav(P.GAP, z0, z1).intersect(a)

def roof():
    z0, z1 = P.ROOF_Z0, P.ROOF_Z0 + P.ROOF_T
    r = _roof_outline(z0, z1)
    for x, y in POSTS + [H3]:
        r = r.union(cyl(3.6, x, y, z1 - .1, P.BZ))
    for x, y in POSTS + [(a, c) for a, c, _ in ROOFS]:
        r = r.cut(cyl(P.CLR, x, y, z0 - 1, P.BZ + 1))
    r = r.cut(cyl(1.3, *H3, P.BZ - 4.6, P.BZ + 1))                                                   # blind: nylon screw next to the antenna, no insert
    r = r.cut(box(P.bx(97.2), P.bx(81.6), P.by(41.7), P.by(56.4), z1 - 1, z1 + 1))                 # room for the 6.35 mm socket's pins
    r = r.cut(cyl(3.175, *GROM, z0 - 1, z1 + 1)).cut(cyl(5.5, *GROM, z0 + 1.6, z1 + 1))             # snap grommet, 1.6 mm web
    return val(r.clean())

def hatch():
    x0, x1, y0, y1 = OPEN; g = .3
    h = box(x0 - 1.8 + g, x1 + 1.8 - g, y0 + .8, y1 + 1.2 - g, 0, 2.0).union(box(29.6 + g, 52.2 - g, y1 - 2, 151.6 - g, 0, 2.0))
    h = h.union(box(x0 + g, x1 - g, y0 + 1.2, y1 - g, 1.9, 3.6))
    for x in TONGUES:
        h = h.union(box(x - 5, x + 5, y0 - 4.8, y0 + 3, 2.0, 3.6))
    for x, y in HATCH_SCR:
        h = h.cut(cyl(P.CLR, x, y, -1, 5))
    for i in range(12):                                                                              # vent slots
        h = h.cut(slot(17, 3.2, 41.8, 68 + 6 * i, -1, 5).union(slot(17, 3.2, 63.2, 68 + 6 * i, -1, 5)))
    h = h.cut(box(ENDS[0][0] - ENDS[0][1] / 2, ENDS[0][0] + ENDS[0][1] / 2, y0 - 1, ENDS[0][2], -1, 5)).cut(box(*ENDS[1], -1, 5))
    return val(h.clean())
VENT_AREA = 24 * (13.8 * 3.2 + 3.14159 * 1.6 ** 2) + ENDS[0][1] * (ENDS[0][2] - OPEN[2]) + (ENDS[1][1] - ENDS[1][0]) * (ENDS[1][3] - ENDS[1][2])

def shell():
    zb = P.BASE_T
    s = box(-P.W / 2, P.W / 2, 0, P.D, zb, P.H, P.R_OUT).edges('>Z').chamfer(1.0)
    c = cav(0, zb, P.ZTOP_IN)
    s = s.cut(c)
    for sx in (-1, 1):                                                                               # pocket walls round the drivers, tied to the top
        x = sx * P.DR_X
        s = s.union(box(x - 35.4, x + 35.4, 2.5, P.DR_SEAT + P.BAFFLE_T, P.DR_Z - 35.4, P.ZTOP_IN + .5))
    # knob well and light pipe tube
    s = s.union(cyl(P.DISH_R + 1.6, *SHAFT, P.DISH_Z - 2.5, P.H - 1)).union(cyl(3.2, *LED, 71, P.H - 1))
    # bosses for the connector plates
    for y, z in S_SCR:
        s = s.union(cylx(4.2, y, z, -P.W / 2 + 1.5, -P.W / 2 + P.T + 4.9))
    for x, z in R_SCR:
        s = s.union(cyly(4.2, x, z, P.D - P.T - 4.9, P.D - 1.5))
    for sx in (-1, 1):
        x = sx * P.DR_X
        for a in (-1, 1):
            for b in (-1, 1):
                s = s.union(cyly(4.2, x + a * P.DR_HOLES, P.DR_Z + b * P.DR_HOLES, P.DR_SEAT + 1, P.DR_SEAT + 8.0))
    # microphone board: two screw posts, a pad for the gasket round the sound hole, and a rib under the board's rear edge
    for x, y in MIC_SCR:
        s = s.union(cyl(3.0, x, y, P.MIC_Z, P.ZTOP_IN + .5))
    s = s.union(cyl(P.MIC_GASKET[0], *MIC_PORT, P.MIC_Z + P.MIC_GASKET[2], P.ZTOP_IN + .5)).union(box(P.MIC_X0 + 4.4, P.MIC_X0 + 16.4, P.MIC_Y0 + P.MIC_D - .85, P.MIC_Y0 + P.MIC_D + .15, P.MIC_Z, P.ZTOP_IN + .5))
    # ---- cuts
    for x, y in MIC_SCR:
        s = s.cut(cyl(P.M2_R, x, y, P.MIC_Z - 1, P.MIC_Z + P.M2_L + .7))
    s = s.cut(cyl(P.MIC_HOLE_R, *MIC_PORT, P.MIC_Z, P.H - P.MIC_SKIN))
    s = s.cut(box(-75.2, 75.2, -1, P.GRILLE_T + .2, 8.0, 76.9))
    for sx in (-1, 1):
        x = sx * P.DR_X; q = P.DR_POCKET
        s = s.cut(box(x - q, x + q, -1, P.DR_SEAT, P.DR_Z - q, P.DR_Z + q))
        s = s.cut(cyly(P.DR_HOLE, x, P.DR_Z, 0, 40).intersect(box(-90, 90, 0, P.DR_SEAT + P.BAFFLE_T + .1, 0, 90)))
        s = s.cut(box(x - 16.1, x + 16.1, 0, P.DR_SEAT + P.BAFFLE_T + .1, P.DR_Z - 27.5, P.DR_Z))      # terminals, below; the flange covers it by 2 mm
        for a in (-1, 1):
            for b in (-1, 1):
                s = s.cut(cyly(P.PILOT, x + a * P.DR_HOLES, P.DR_Z + b * P.DR_HOLES, P.DR_SEAT - 1, P.DR_SEAT + 7.0))
    for z in (20, 64):
        s = s.cut(cyly(2.05, 0, z, 0, 9))                                                            # grille pegs
    s = s.cut(cyl(P.DISH_R, *SHAFT, P.DISH_Z, P.H + 1)).cut(cyl(4.0, *SHAFT, 70, P.H + 1)).cut(cyl(P.PIPE_R + .05, *LED, 60, P.H + 1))
    for x, y in COLS:
        s = s.cut(cyl(P.PILOT, x, y, zb, 13.5))
    # rocker, right side
    s = s.cut(box(70, 90, P.RK_Y - P.RK_CUT[0] / 2, P.RK_Y + P.RK_CUT[0] / 2, P.RK_Z - P.RK_CUT[1] / 2, P.RK_Z + P.RK_CUT[1] / 2))
    # windows for the connector plates
    e = .3
    s = s.cut(box(-90, -P.W / 2 + P.PL_REB, SF[0] - e, SF[1] + e, SF[2] - e, SF[3] + e)).cut(box(-90, -70, SB[0] - e, SB[1] + e, SB[2] - e, SB[3] + .1))
    s = s.cut(box(RF[0] - e, RF[1] + e, P.D - P.PL_REB, 170, RF[2] - e, RF[3] + e)).cut(box(RB[0] - e, RB[1] + e, 145, 170, RB[2] - e, RB[3] + e))
    for y, z in S_SCR:
        s = s.cut(cylx(P.PILOT, y, z, -90, -P.W / 2 + P.T + 3.9))
    for x, z in R_SCR:
        s = s.cut(cyly(P.PILOT, x, z, P.D - P.T - 3.9, 170))
    s = val(s.clean())
    # corner for the gasket cord, all round the inside bottom edge
    f = max((w for w in s.Faces() if abs(w.normalAt().z) > .99 and abs(w.BoundingBox().zmin - zb) < .01 and abs(w.BoundingBox().zmax - zb) < .01), key=lambda w: w.Area())
    iw = max(f.innerWires(), key=lambda w: w.Length())
    return s.chamfer(1.8, None, iw.Edges())

def _csk(x, z, face, axis):
    """countersunk hole for M3, seen from outside; face = outer plane"""
    if axis == 'x':
        return cq.Workplane(obj=cq.Solid.makeCone(3.2, 1.7, 1.6, V(face, x, z), V(1, 0, 0))).union(cylx(1.7, x, z, face, face + 12))
    return cq.Workplane(obj=cq.Solid.makeCone(3.2, 1.7, 1.6, V(x, face, z), V(0, -1, 0))).union(cyly(1.7, x, z, face - 12, face))

def plate_side():
    """left side: 4.4, 6.35 and 3.5 mm headphone sockets"""
    x_in = XE - .95; f = OUT_S + P.PL_FL
    p = cq.Workplane('YZ').rect(SF[1] - SF[0], SF[3] - SF[2]).extrude(P.PL_FL).edges('|X').fillet(3).translate((OUT_S, (SF[0] + SF[1]) / 2, (SF[2] + SF[3]) / 2))
    p = p.faces('<X').edges().chamfer(.6)
    p = p.union(box(f - .01, x_in, SB[0], SB[1], SB[2], SB[3]))
    p = p.cut(box(XE - 1.9, 0, P.by(40.6), P.by(57.8), 0, 90))                     # the 6.35 mm socket's body stands 1.05 past the board edge
    p = p.cut(box(XE - 1.5, 0, Y35 - 6.7, Y35 + 6.7, 0, P.BZ + 7.7))
    y0, y1, z0, z1 = TRENCH
    p = p.cut(box(-90, XE - P.NOSE_635, y0, y1, z0, z1).edges('|X').fillet(5.5))
    p = p.cut(cylx(5.9, Y635, Z635, -90, 0))
    p = p.cut(cylx(3.35, Y35, ZPJ, -90, 0)).cut(cylx(5.95, Y35, ZPJ, -90, XE - P.NOSE_35))
    p = p.cut(cylx(3.6, Y44, Z44, -90, 0)).cut(cylx(6.7, Y44, Z44, -90, XE - P.NOSE_44))
    for y, z in S_SCR:
        p = p.cut(_csk(y, z, OUT_S, 'x'))
    return val(p.clean())

def plate_rear():
    """rear: USB-C, power button, aux"""
    y_in = YE + .95; f = OUT_R - P.PL_FL
    p = cq.Workplane('XZ').rect(RF[1] - RF[0], RF[3] - RF[2]).extrude(-P.PL_FL).edges('|Y').fillet(3).translate(((RF[0] + RF[1]) / 2, f, (RF[2] + RF[3]) / 2))
    p = p.faces('>Y').edges().chamfer(.6)
    p = p.union(box(RB[0], RB[1], y_in, f + .01, RB[2], RB[3]))
    usb = lambda w, h, y0, y1: cq.Workplane('XZ').rect(w, h).extrude(-(y1 - y0)).edges('|Y').fillet(h / 2 - .05).translate((XU, y0, ZUSB))
    p = p.cut(usb(13.0, 7.2, YE + 1.3, 170)).cut(usb(10.2, 4.9, 140, 170))
    p = p.cut(cyly(3.4, XA, ZPJ, 140, 170)).cut(cyly(5.9, XA, ZPJ, YE + P.NOSE_AUX, 170))
    p = p.cut(cyly(2.25, XB, ZBTN, 140, 170)).cut(cyly(3.8, XB, ZBTN, 140, YE + 3.6)).cut(box(XA - 6.7, XA + 6.7, 140, YE + 1.5, 0, P.BZ + 7.7))
    for x, z in R_SCR:
        p = p.cut(_csk(x, z, OUT_R, 'y'))
    return val(p.clean())

def pusher():
    """the thin nose passes over the board edge and touches the switch; the collar stops it falling out"""
    return val(cyly(1.2, XB, ZBTN + .3, YE + .15, YE + 1.3).union(cyly(3.4, XB, ZBTN, YE + 1.2, YE + 2.4)).union(cyly(2.0, XB, ZBTN, YE + 2.3, OUT_R + .8)).faces('>Y').edges().chamfer(.4))

def grille():
    g = box(-74.9, 74.9, .1, .1 + P.GRILLE_T, 8.3, 76.6)
    n = 21
    for sx in (-1, 1):
        c = cyly(29.0, sx * P.DR_X, P.DR_Z, -1, 4)
        bars = None
        for i in range(n):
            z = P.DR_Z + (i - (n - 1) / 2) * 2.8
            b = box(-90, 90, -1, 4, z - .9, z + .9)
            bars = b if bars is None else bars.union(b)
        mid = box(sx * P.DR_X - .8, sx * P.DR_X + .8, -1, 4, 0, 90)
        g = g.cut(c.intersect(bars).cut(mid))
    for z in (20, 64):
        g = g.union(cyly(2.0, 0, z, 2.0, 8.5))
    return val(g.clean())

def gland():
    x0, x1, y0, y1 = P.GLAND
    g = box(x0 + .1, x1 - .1, y0 + .1, y1 - .1, P.BAY_ZTOP, P.RIM_Z + .1).union(box(x0 - 2, x1 + 2, y0 - 2, y1 + 2, P.RIM_Z, P.RIM_Z + 1.5))
    for i in range(8):                                                                               # 6 power and 2 thermistor wires, two rows
        g = g.cut(cyl(.75 if i > 5 else 1.0, x0 + 3.2 + 3.2 * (i % 4), (y0 + y1) / 2 + (2 if i > 3 else -2), 40, 70))
    return val(g)

def knob():
    k = cyl(P.KNOB_R, *SHAFT, P.DISH_Z + .6, P.DISH_Z + .6 + P.KNOB_H).edges('>Z').chamfer(1)
    return val(k.cut(cyl(3.05, *SHAFT, 70, 88.6)))

# ------------------------------------------------------------------ bought parts
def woofer():
    w = cq.importers.importStep(os.path.join(CADP, 'models-v13', '3d', 'TangBand_W3-2052SC.step'))
    w = cq.Compound.makeCompound(w.solids().vals()).rotate(V(), V(1, 0, 0), 180).translate(V(P.WF_X, P.WF_Y, P.BASE_T - P.WF_GASKET_COMP))
    return val(cq.Workplane(obj=w).cut(box(-90, 90, 0, 170, 0, P.BASE_T)))      # the squeezed part of the gasket

def driver(sx):
    # maker's front is -z, so turn it to face the front with the terminal side down
    d = cq.importers.importStep(os.path.join(CADP, 'parts', 'ND65_3D', 'ND65-4 and 8.step')).val().rotate(V(), V(1, 0, 0), -90)
    if d.BoundingBox().ymin > -25.9:
        raise RuntimeError('driver is the wrong way round')
    d = d.rotate(V(), V(0, 1, 0), 180)
    return d.translate(V(sx * P.DR_X, P.DR_FRONT + 26.0, P.DR_Z))

def rocker():
    y, z = P.RK_Y, P.RK_Z; f = RKX
    a, b, t = P.RK_BEZEL
    r = box(f, f + t, y - a / 2, y + a / 2, z - b / 2, z + b / 2)
    r = r.union(box(f + t - 1, f + 5.5, y - 9.8, y + 9.8, z - 6.8, z + 6.8))
    r = r.union(box(f - P.RK_BODY[2], f + .1, y - P.RK_BODY[0] / 2, y + P.RK_BODY[0] / 2, z - 7.5, z + 7.5))
    for dy in (-7.7, 0, 7.7):
        for dz in (-3.1, 3.1):
            r = r.union(box(f - P.RK_BODY[2] - P.RK_TERM, f - P.RK_BODY[2] + .1, y + dy - .25, y + dy + .25, z + dz - 1.4, z + dz + 1.4))
    return val(r)

def pack(size=None):
    x, y, z = size or P.PACK
    return val(box(PCX - x / 2, PCX + x / 2, P.PACK_Y0, P.PACK_Y0 + y, P.PACK_Z0, P.PACK_Z0 + z).edges('|Y').fillet(10))

def plugs():
    """cable plugs on the board and the room their wires need to bend (keep-out)"""
    z0 = P.BZ + P.BT; out = OrderedDict()
    for n, a, b, h in (('J8_woofer', 22.2, 36.2, 5.6), ('J6_speaker', 47.5, 59.5, 5.6), ('J7_speaker', 62.5, 74.5, 5.6)):
        out['Plug_' + n] = val(box(P.bx(b), P.bx(a), P.BY0 - 7.7, P.BY0 - .02, z0 - .3, z0 + h))
        out['Bend_' + n] = val(box(P.bx(b), P.bx(a), P.BY0 - 17.7, P.BY0 - 7.71, z0, z0 + h))
    for n, a, b, h in (('J2_battery', 8.1, 30.1, 5.6),):
        out['Plug_' + n] = val(box(P.BX0 + .02, P.BX0 + 7.7, P.by(a), P.by(b), z0 - .3, z0 + h))
        out['Bend_' + n] = val(box(P.BX0 + 7.71, P.BX0 + 17.7, P.by(a), P.by(b), z0, z0 + h))
    # upright plugs: 3 mm more than the header, then 3 mm for the wires (assumed). Expansion and microphone only when something is connected
    for n, x0, x1, y0, y1 in (('J3_rocker', 2.3, 22.3, 36.4, 41.4), ('J12_expansion', 38.2, 43.2, 1.2, 17.2), ('J13_microphone', 37.1, 42.1, 29.0, 47.0)):
        out['Plug_' + n] = val(box(P.bx(x1), P.bx(x0), P.by(y0), P.by(y1), z0 + 8.7, z0 + 11.6))
        out['Bend_' + n] = val(box(P.bx(x1), P.bx(x0), P.by(y0), P.by(y1), z0 + 11.61, z0 + 14.6))
    return out

def mic():
    """the microphone board under the shell's top, its gasket, cable plug and wires"""
    out = OrderedDict()
    for i, s in enumerate(boardstep.mic_load()):
        b = s.BoundingBox(); out['Mic_PCB' if b.xlen > 19 and b.ylen > 16 and b.zlen < 1.2 else 'Mic_part_%d' % i] = s.rotate(V(), V(1, 0, 0), 180).translate(V(P.MIC_X0, P.MIC_Y0, P.MIC_Z))
    a, b, t = P.MIC_GASKET; out['Seal_mic'] = val(cyl(a, *MIC_PORT, P.MIC_Z, P.MIC_Z + t).cut(cyl(b, *MIC_PORT, P.MIC_Z - 1, P.MIC_Z + 2)))
    z, y = P.MIC_Z - P.MIC_T, P.MIC_Y0 + P.MIC_D
    out['Plug_mic_board'] = val(box(P.MIC_X0 + 1.4, P.MIC_X0 + 19.4, y + .02, y + 7.7, z - 5.6, z + .3)); out['Bend_mic_board'] = val(box(P.MIC_X0 + 1.4, P.MIC_X0 + 19.4, y + 7.71, y + 17.7, z - 5.6, z))
    return out

def cord():
    """2 mm foam cord in the corner between shell and base, drawn squeezed"""
    c = cav(.35, P.BASE_T, P.BASE_T + 1.2).cut(cav(P.GAP, P.BASE_T, P.BASE_T + 1.2))
    return val(c)

def roof_foam():
    o = P.LAND
    c = _roof_outline(P.RIM_Z, P.ROOF_Z0)
    inner = cav(P.GAP + 4.0, P.RIM_Z, P.ROOF_Z0).intersect(box(-90, 28.0, P.BOX_Y0 + 1.4, 170, 50, 60).union(box(-P.NOSE_X + 1.4, P.NOSE_X - 1.4, P.NOSE_Y0 + 1.4, 64, 50, 60)))
    c = c.cut(inner)
    for x, y in POSTS + [(a, b) for a, b, _ in ROOFS] + []:
        c = c.cut(cyl(4.1, x, y, 50, 60))
    return val(c)

def socket_seals():
    """soft closed-cell foam stuck to the inside of the two plates; each hole is punched slightly small and grips the socket's nose"""
    zb = P.BZ + P.BT + .1; o = OrderedDict()
    o['Seal_6.35mm'] = val(box(XE - 1.9, XE - 1.1, P.by(41.4), P.by(56.6), zb, P.BZ + 14.2).cut(cylx(5.65, Y635, Z635, -90, 0)))
    o['Seal_4.4mm'] = val(box(XE - .95, XE - .05, P.by(P.HP44_Y - 4), P.by(P.HP44_Y + 4), zb, P.BZ + 8.0).cut(cylx(3.3, Y44, Z44, -90, 0)))
    o['Seal_3.5mm'] = val(box(XE - 1.5, XE - .9, Y35 - 6.0, Y35 + 6.0, zb, P.BZ + 7.0).cut(cylx(3.05, Y35, ZPJ, -90, 0)))
    o['Seal_aux'] = val(box(XA - 6.0, XA + 6.0, YE + .9, YE + 1.5, zb, P.BZ + 7.0).cut(cyly(3.05, XA, ZPJ, 140, 170)))
    o['Seal_usb_button'] = val(box(XB - 5.0, XU + 7.5, YE + .1, YE + .95, P.BZ, P.BZ + 7.5).cut(box(XU - 4.6, XU + 4.6, 140, 170, P.BZ + 1.0, P.BZ + 4.95)).cut(cyly(1.25, XB, ZBTN + .3, 140, 170)))
    return o

def insert(x, y, z, d):
    """heat-set insert, drawn at the 4.0 mm hole size; (x,y,z) = open end, d = direction into the part"""
    s = cq.Solid.makeCylinder(P.PILOT, P.INS_L, V(x, y, z), V(*d)).cut(cq.Solid.makeCylinder(1.5, P.INS_L, V(x, y, z), V(*d)))
    return s

def screw(x, y, z, d, L, kind='button'):
    """(x,y,z) = under the head (top of the head for countersunk), d = drive direction"""
    dv = V(*d)
    if kind == 'm2':
        return cq.Solid.makeCylinder(1.0, L, V(x, y, z), dv).fuse(cq.Solid.makeCylinder(2.0, 1.6, V(x, y, z) - dv * 1.6, dv)).clean()
    s = cq.Solid.makeCylinder(1.5, L, V(x, y, z), dv)
    if kind == 'csk':
        return s.fuse(cq.Solid.makeCone(2.95, 1.5, 1.45, V(x, y, z), dv)).clean()
    if kind == 'm5':
        s = cq.Solid.makeCylinder(2.5, L, V(x, y, z), dv)
        return s.fuse(cq.Solid.makeCylinder(4.25, 5.0, V(x, y, z) - dv * 5.0, dv)).clean()
    return s.fuse(cq.Solid.makeCylinder(2.85, 1.8, V(x, y, z) - dv * 1.8, dv)).clean()

SCREWS = []      # name, point, direction, length, kind, stage

def fasteners():
    out = OrderedDict(); SCREWS.clear()
    def add(n, p, d, L, kind, ins, stage):
        SCREWS.append((n, p, d, L, kind, stage))
        out['Screw_' + n] = screw(*p, d, L, kind)
        if ins:
            out['Insert_' + n] = insert(*ins, d)
    dn, up = (0, 0, -1), (0, 0, 1)
    zt = P.BZ + P.BT
    for i, (x, y) in enumerate(POSTS):
        add('board_roof_%d' % (i + 1), (x, y, zt), dn, 16, 'button', (x, y, P.ROOF_Z0), 'board')
    add('board_4', (*H3, zt), dn, 6, 'nylon', None, 'board')
    for i, (x, y, _) in enumerate(ROOFS):
        add('roof_%d' % (i + 1), (x, y, P.ROOF_Z0 + P.ROOF_T), dn, 10, 'nylon' if i else 'button', None if i else (x, y, P.ROOF_Z0), 'roof')
    for i, (x, y) in enumerate(COLS):
        add('shell_%d' % (i + 1), (x, y, 0), up, 12, 'button', (x, y, 6.0), 'shell')
    for i, (x, y) in enumerate(HATCH_SCR):
        add('hatch_%d' % (i + 1), (x, y, 0), up, 8, 'button', (x, y, 2.3), 'hatch')
    for i, (x, y) in enumerate(WFH):
        add('woofer_M5_%d' % (i + 1), (x, y, 0), up, P.WF_SCREW_L, 'm5', None, 'woofer')
    k = 0
    for sx in (-1, 1):
        for a in (-1, 1):
            for b in (-1, 1):
                k += 1; x, z = sx * P.DR_X + a * P.DR_HOLES, P.DR_Z + b * P.DR_HOLES
                add('driver_%d' % k, (x, P.DR_FLANGE, z), (0, 1, 0), 8, 'button', (x, P.DR_SEAT, z), 'drivers')
    for i, (y, z) in enumerate(S_SCR):
        add('side_plate_%d' % (i + 1), (OUT_S, y, z), (1, 0, 0), 8, 'csk', (-P.W / 2 + P.PL_REB, y, z), 'plates')
    for i, (x, z) in enumerate(R_SCR):
        add('rear_plate_%d' % (i + 1), (x, OUT_R, z), (0, -1, 0), 8, 'csk', (x, P.D - P.PL_REB, z), 'plates')
    for i, (x, y) in enumerate(MIC_SCR):
        add('mic_%d' % (i + 1), (x, y, P.MIC_Z - P.MIC_T), up, 4, 'm2', None, 'mic')
        out['Insert_mic_%d' % (i + 1)] = cq.Solid.makeCylinder(P.M2_R, P.M2_L, V(x, y, P.MIC_Z), V(0, 0, 1)).cut(cq.Solid.makeCylinder(1.0, P.M2_L, V(x, y, P.MIC_Z), V(0, 0, 1)))
    return out

def feet():
    return [val(slot(18, 12.6, x, y, -P.FOOT_H, 0)) for x, y in FEET]

def board():
    """[(name, shape)] in the speaker frame"""
    out = []
    names = {}
    for n, x0, x1, y0, y1, z0, z1, sh in boardstep.load():
        s = sh.rotate(V(), V(0, 0, 1), 180).translate(V(P.BX0, P.BY0, P.BZ))
        if n.endswith('_PCB') or 'PCB' in n:
            nm = 'PCB'
        else:
            nm = 'BP_%s_x%.0f_y%.0f' % (n.split('|')[-1][:18].replace(' ', '_') or 'part', (x0 + x1) / 2, (y0 + y1) / 2)
        k = nm; i = 2
        while k in names:
            k = '%s_%d' % (nm, i); i += 1
        names[k] = 1
        out.append((k, s, (x1 - x0) * (y1 - y0) * (z1 - z0), z1))
    return out

def parts(with_board=True):
    p = OrderedDict()
    dark, mid, foam, brass, steel = (.16, .17, .19), (.30, .32, .36), (.55, .75, .95), (.85, .65, .25), (.72, .73, .76)
    p['Base'] = Part(base(), 'base', mid)
    p['Roof'] = Part(roof(), 'roof', (.38, .45, .55))
    p['Shell'] = Part(shell(), 'shell', dark)
    p['Hatch'] = Part(hatch(), 'hatch', (.55, .33, .18))
    p['Plate_side'] = Part(plate_side(), 'plate_side', (.45, .47, .50))
    p['Plate_rear'] = Part(plate_rear(), 'plate_rear', (.45, .47, .50))
    p['Button_pusher'] = Part(pusher(), 'plate_rear', (.8, .3, .2))
    p['Grille'] = Part(grille(), 'grille', (.25, .26, .28))
    p['Pack_gland_TPU'] = Part(gland(), 'gland', (.2, .5, .45))
    p['Knob'] = Part(knob(), 'knob', (.75, .75, .78))
    for i, f in enumerate(feet()):
        p['Foot_%d_TPU' % (i + 1)] = Part(f, 'feet', (.1, .1, .1))
    p['Woofer_W3-2052SC'] = Part(woofer(), 'woofer', (.12, .12, .14))
    p['Driver_ND65_L'] = Part(driver(-1), 'drivers', (.62, .63, .66))
    p['Driver_ND65_R'] = Part(driver(1), 'drivers', (.62, .63, .66))
    p['Pack_4S1P'] = Part(pack(), 'pack', (.2, .45, .75))
    p['Rocker_JWMW21RA1A'] = Part(rocker(), 'shell', (.08, .08, .08))
    p['Light_pipe'] = Part(val(cyl(P.PIPE_R, *LED, P.BZ + 4.4, P.H + .2)), 'shell', (.8, .95, .9))
    p['Seal_cord'] = Part(cord(), 'base', foam)
    p['Seal_roof'] = Part(roof_foam(), 'roof', foam)
    for n, s in socket_seals().items():
        p[n] = Part(s, 'plate_rear' if n in ('Seal_aux', 'Seal_usb_button') else 'plate_side', foam)
    for n, s in plugs().items():
        p[n] = Part(s, 'cables', (.85, .85, .3) if n.startswith('Plug') else (.9, .5, .2), 1 if n.startswith('Plug') else .4)
    for n, s in mic().items():
        p[n] = Part(s, 'shell', foam if n.startswith('Seal') else (.85, .85, .3) if n.startswith('Plug') else (.9, .5, .2) if n.startswith('Bend') else (.05, .35, .2) if n == 'Mic_PCB' else (.2, .2, .22), .4 if n.startswith('Bend') else 1)
    for n, s in fasteners().items():
        st = [q for q in SCREWS if n.endswith(q[0])][0][5]
        g = {'board': 'board_screws', 'roof': 'roof_screws', 'shell': 'shell_screws', 'hatch': 'hatch_screws', 'woofer': 'woofer_screws', 'drivers': 'driver_screws', 'plates': 'plate_screws', 'mic': 'shell'}[st]
        if n.startswith('Insert'):
            g = {'board': 'base', 'roof': 'base', 'shell': 'shell', 'hatch': 'base', 'drivers': 'shell', 'plates': 'shell', 'mic': 'shell'}[st]
        p[n] = Part(s, g, brass if n.startswith('Insert') else steel)
    if with_board:
        for n, s, v, z in board():
            c = (.05, .35, .2) if n == 'PCB' else (.2, .2, .22) if v > 60 else (.6, .55, .45)
            p[n] = Part(s, 'board', c)
    return p
PRINTED = ['Shell', 'Base', 'Roof', 'Hatch', 'Plate_side', 'Plate_rear', 'Button_pusher', 'Grille', 'Pack_gland_TPU', 'Foot_1_TPU', 'Knob']
