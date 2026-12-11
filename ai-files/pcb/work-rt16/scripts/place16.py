#!/usr/bin/env python3
"""place16.py GEO : search free sites for a CP_Elec_6.3x7.7 bulk cap (pads +-2.7, 3.5x1.6; courtyard 9.49x7.19) with
three 0.6/0.3 vias beyond each pad (PVDD side over the In2 PVDD fill), near U6 and U7. Prints the best sites."""
import json, sys, math
import numpy as np
from shapely.geometry import Polygon, MultiPolygon, box, Point, LineString
from shapely.ops import unary_union
from shapely import affinity, STRtree
D = json.load(open(sys.argv[1]))
PV = '/Amplifiers/PVDD_AMP'
def mp(rings): return unary_union([Polygon(r[0], r[1:]) for r in rings])
outline = unary_union([Polygon(r) if not isinstance(r[0][0], list) else Polygon(r[0], r[1:]) for r in D['outline']]).buffer(-1.0)
cy = [mp(v['poly']['F']) for k, v in D['courtyard'].items() if 'F' in v['poly']]
cyT = STRtree(cy)
def items(layer):
    out = []
    for p in D['pads']:
        if layer in p['poly']: out.append((p['net'], mp(p['poly'][layer])))
    for t in D['tracks']:
        if t['layer'] == layer and not t['arc']: out.append((t['net'], LineString([(t['x1'], t['y1']), (t['x2'], t['y2'])]).buffer(t['w'] / 2)))
    for v in D['vias']: out.append((v['net'], Point(v['x'], v['y']).buffer(v['d'] / 2)))
    return out
CU = {}
for L in ('F.Cu', 'In1.Cu', 'In2.Cu', 'B.Cu'):
    it = items(L); CU[L] = (it, STRtree([g for _, g in it]))
pvfill = unary_union([mp(z['fills']['In2.Cu']) for z in D['zones'] if z['net'] == PV and 'In2.Cu' in z.get('fills', {})])
noVia = unary_union([mp(a['outline']) for a in D['areas'] if a['no_vias'] or a['name'].startswith('BKO_')] or [Point(0, 0).buffer(0)])
CLR = 0.35
def clash(L, geom, net):
    it, T = CU[L]
    for i in T.query(geom.buffer(CLR)):
        n, g = it[i]
        if n != net and g.distance(geom) < CLR: return True
    return False
def site(cx, cy_, rot):
    pads = [(PV, box(-4.45, -0.8, -0.95, 0.8)), ('GND', box(0.95, -0.8, 4.45, 0.8))]
    stubs = [(PV, box(-5.15, -0.8, -4.45, 0.8)), ('GND', box(4.45, -0.8, 5.15, 0.8))]
    vias = [(PV, Point(-5.15, d)) for d in (-0.75, 0, 0.75)] + [('GND', Point(5.15, d)) for d in (-0.75, 0, 0.75)]
    T = lambda g: affinity.translate(affinity.rotate(g, rot, origin=(0, 0)), cx, cy_)
    crt = T(box(-4.745, -3.595, 4.745, 3.595))
    if not outline.contains(crt): return None
    if any(cy[i].intersects(crt) for i in cyT.query(crt)): return None
    for n, g in pads + stubs:
        if clash('F.Cu', T(g), n): return None
    for n, p in vias:
        c = T(p); vg = c.buffer(0.3)
        if noVia.intersects(vg) or not outline.contains(vg): return None
        for L in ('F.Cu', 'In1.Cu', 'In2.Cu', 'B.Cu'):
            if clash(L, vg, n): return None
        if n == PV and not pvfill.contains(c.buffer(0.5)): return None
    return crt
R = 36
for amp, (ax, ay) in (('U6', (109.755, 128.805)), ('U7', (192.545, 128.805))):
    res = []
    for cx in np.arange(ax - R, ax + R + .01, 0.5):
        for cy_ in np.arange(ay - R, ay + R + .01, 0.5):
            d = math.hypot(cx - ax, cy_ - ay)
            if d > R or d < 4: continue
            for rot in (0, 90, 180, 270):
                if site(cx, cy_, rot) is not None: res.append((round(d, 2), round(cx, 2), round(cy_, 2), rot))
    res.sort()
    print(amp, len(res)); seen=[]
    for r in res:
        if all(abs(r[1]-s[1])+abs(r[2]-s[2])>6 for s in seen): seen.append(r)
    print(' ', [(r[0], float(r[1]), float(r[2]), r[3]) for r in seen[:12]])
