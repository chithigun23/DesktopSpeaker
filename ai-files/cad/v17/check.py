"""Exact checks on the solids: overlaps, clearances, volumes, printability numbers. Writes out/check.json."""
import itertools, json, math, os, sys, time
import cadquery as cq
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
import params as P, model as M, store

LIMIT = 0.5                                      # mm3
OUT = os.path.join(P.HERE, 'out')

def dist(a, b):
    return BRepExtrema_DistShapeShape(a.wrapped, b.wrapped).Value()

def gap(a, b):                                   # distance between bounding boxes
    d = [max(a.xmin - b.xmax, b.xmin - a.xmax, 0), max(a.ymin - b.ymax, b.ymin - a.ymax, 0), max(a.zmin - b.zmax, b.zmin - a.zmax, 0)]
    return math.sqrt(sum(x * x for x in d))

def common(a, b):
    try:
        return a.intersect(b).Volume()
    except Exception as e:
        return float('nan')

def intended(a, b):
    n = {a, b}
    if any(x.startswith('Screw_woofer_M5') for x in n) and 'Woofer_W3-2052SC' in n:
        return 'M5 wood screw cuts its thread in the woofer frame'
    if n in ({'Screw_roof_2', 'Base'}, {'Screw_board_4', 'Roof'}):
        return 'nylon screw cuts its thread in the plastic'
    if 'Knob' in n and any('x130' in x or 'x137' in x for x in n):
        return 'knob on shaft'
    return None

def overlaps(p):
    bb = {n: q.shape.BoundingBox() for n, q in p.items()}
    names = list(p); bad, ok, tested, wires = [], [], 0, []
    for a, b in itertools.combinations(names, 2):
        if p[a].group == 'board' and p[b].group == 'board':
            continue                             # the board itself is KiCad's job
        if a.startswith('Mic_') and b.startswith('Mic_'):
            continue
        if gap(bb[a], bb[b]) > 0:
            continue
        tested += 1; v = common(p[a].shape, p[b].shape)
        if v != v or v > LIMIT:
            w = intended(a, b); row = [a, b, round(v, 2) if v == v else None]
            if w: ok.append(row + [w])
            elif 'Bend_' in a + b: wires.append(row)
            else: bad.append(row)
    n = len(names); nb = sum(q.group == 'board' for q in p.values())
    return dict(solids=n, pairs=n * (n - 1) // 2 - nb * (nb - 1) // 2, tested=tested, unintended=bad, intended=ok, wire_room=wires)

def near(p, A, B, start=4.0):
    """smallest distance between two groups, by name filters"""
    a = [(n, p[n].shape, p[n].shape.BoundingBox()) for n in p if A(n)]; b = [(n, p[n].shape, p[n].shape.BoundingBox()) for n in p if B(n)]
    best = (1e9, None, None)
    c = sorted(((gap(x[2], y[2]), i, j) for i, x in enumerate(a) for j, y in enumerate(b)))
    for g, i, j in c:
        if g >= best[0]:
            break
        d = dist(a[i][1], b[j][1])
        if d < best[0]:
            best = (d, a[i][0], b[j][0])
    return dict(mm=round(best[0], 2), a=best[1], b=best[2])

def clearances(p):
    box_ = {n: p[n].shape.BoundingBox() for n in p}
    inner = lambda b: b.zmax < P.BZ + 4.2 and b.xmin > P.bx(97) and b.xmax < P.bx(3) and b.ymin > P.by(3) and b.ymax < P.by(87)
    is_b = lambda n: p[n].group == 'board' and (n == 'PCB' or not inner(box_[n]))                  # low parts in the middle cannot be the nearest
    pc = lambda s: (lambda n: n.startswith('BP_') and s in n)
    nose = lambda n: n.startswith('BP_housing') and '_x92_' in n
    r = {}
    eq = lambda *q: (lambda n: n in q)
    r['Board and its parts to the shell'] = near(p, is_b, eq('Shell'))
    r['Board and its parts to the roof (pins below)'] = near(p, lambda n: is_b(n) and n != 'PCB' and box_[n].zmin < P.BZ - .3, eq('Roof'))
    r['Board and its parts to the side plate'] = near(p, is_b, eq('Plate_side'))
    r['Board and its parts to the rear plate'] = near(p, is_b, eq('Plate_rear'))
    r['Power button to its pusher'] = near(p, is_b, eq('Button_pusher'))
    r['Light pipe to the light'] = near(p, is_b, eq('Light_pipe'))
    for n in p:
        if n.startswith('Plug_'):
            r[n.replace('Plug_', 'Cable plug ') + ' to shell'] = near(p, eq(n), eq('Shell'))
            r[n.replace('Plug_', 'Cable plug ') + ' to front drivers'] = near(p, eq(n), lambda m: m.startswith('Driver_'))
    r['Wire bend room to anything but its plug'] = near(p, lambda n: n.startswith('Bend_'), lambda n: not n.startswith(('Bend_', 'Plug_', 'BP_')) and n != 'PCB')
    r['Front drivers to the woofer box'] = near(p, lambda n: n.startswith('Driver_'), eq('Base', 'Roof'))
    r['Front drivers to the roof screw at the nose'] = near(p, lambda n: n.startswith('Driver_'), eq('Screw_roof_1'))
    r['Rocker to the front driver'] = near(p, eq('Rocker_JWMW21RA1A'), lambda n: n.startswith('Driver_'))
    r['Rocker to cable plugs'] = near(p, eq('Rocker_JWMW21RA1A'), lambda n: n.startswith('Plug_'))
    r['Woofer magnet to the roof'] = near(p, eq('Woofer_W3-2052SC'), eq('Roof'))
    w = p['Woofer_W3-2052SC'].shape; b = p['Base'].shape
    fr = M.val(M.box(-90, 90, 0, 170, 9, 18)); r['Woofer frame to the box walls'] = dict(mm=round(dist(w.intersect(fr), b.intersect(fr)), 2), a='Woofer', b='Base')
    r['Pack to its bay'] = near(p, eq('Pack_4S1P'), eq('Base'))
    big = M.pack(P.PACK_MAX); r['Largest pack to its bay'] = dict(mm=round(dist(big, p['Base'].shape), 2), a='Pack 45.5', b='Base'); r['Largest pack to the hatch'] = dict(mm=round(dist(big, p['Hatch'].shape), 2), a='Pack 45.5', b='Hatch')
    r['Pack to the hatch'] = near(p, eq('Pack_4S1P'), eq('Hatch'))
    mic = lambda n: n.startswith('Mic_') or n == 'Plug_mic_board'
    r['Microphone board and its plug to the parts below'] = near(p, mic, lambda n: not mic(n) and p[n].group != 'shell' and not n.startswith('Bend_') and n != 'Shell')
    r['Microphone cable bend room to other plugs and wires'] = near(p, lambda n: n == 'Bend_mic_board', lambda n: n.startswith(('Plug_', 'Bend_')) and 'mic_board' not in n)
    r['Knob to the shell'] = near(p, eq('Knob'), eq('Shell'))
    r['Shell to the base box (sides)'] = dict(mm=P.GAP, a='Shell', b='Base')
    r['Screw heads under the base to the desk'] = dict(mm=round(P.FOOT_H - 5.0, 2), a='M5 heads', b='desk')
    return r

def antenna(p):
    a = M.val(M.box(P.BX0, P.BX0 + 6.25, P.by(60), P.by(78), P.BZ + P.BT, P.BZ + 4.7))
    nylon = ('Screw_roof_2', 'Screw_board_4')
    rows = {}
    for k, f in (('pack', lambda n: n.startswith('Pack_4S1P')), ('woofer', lambda n: n.startswith('Woofer')), ('front drivers', lambda n: n.startswith('Driver')), ('rocker', lambda n: n.startswith('Rocker')),
                 ('screws and inserts', lambda n: n.startswith(('Screw', 'Insert')) and n not in nylon), ('cable plugs and wires', lambda n: n.startswith(('Plug', 'Bend')))):
        q = dict(p); q['ANT'] = M.Part(a, 'x', (0, 0, 0)); rows[k] = near(q, lambda n: n == 'ANT', f)
    return rows

def volumes(p):
    r = {}
    full = lambda z0, z1: M.cav(P.GAP + .01, z0, z1)
    # woofer chamber: everything inside the box up to the roof, minus solids; the air in front of the cone is outside air and comes out as a separate piece
    reg = M.box(-80, P.BAY_X0 - P.WALL + .5, P.NOSE_Y0 + 1, 152, P.BASE_T, P.ROOF_Z0).intersect(M.box(-90, 90, P.BOX_Y0 + 1, 170, 0, 90).union(M.box(-P.NOSE_X + 1, P.NOSE_X - 1, 0, 70, 0, 90)))
    v = M.val(reg.intersect(M.cav(P.GAP + 1, P.BASE_T, P.ROOF_Z0))).cut(p['Base'].shape)
    gross = max(v.Solids(), key=lambda s: s.Volume()).Volume()
    v2 = v.cut(p['Woofer_W3-2052SC'].shape).cut(*[p[n].shape for n in p if n.startswith('Screw_woofer')])
    s = sorted(v2.Solids(), key=lambda s: -s.Volume())
    r['woofer_gross_L'] = gross / 1e6; r['woofer_net_L'] = s[0].Volume() / 1e6; r['woofer_other_pieces_L'] = [round(x.Volume() / 1e6, 4) for x in s[1:4]]
    r['woofer_net_if_10pct_fill_gain_L'] = r['woofer_net_L'] * 1.1
    # front chamber: inside of the shell minus everything in it
    c = M.val(M.cav(0, P.BASE_T, P.ZTOP_IN)); inside = c.Volume()
    boxv = M.val(M.cav(P.GAP, P.BASE_T, P.RIM_Z).intersect(M.box(-90, 90, P.BOX_Y0, 170, 0, 90).union(M.box(-P.NOSE_X, P.NOSE_X, P.NOSE_Y0, 60, 0, 90)).union(M.box(P.BAY_X0 - P.WALL, 90, P.BAY_Y0 - P.BAY_FWALL, 60, 0, 90)))).Volume()
    sub = dict(box=boxv, roof=p['Roof'].shape.Volume() + 1764)
    front_air = 0
    for sx in (-1, 1):                           # pocket in front of the baffle, inside the cavity outline
        front_air += (2 * P.DR_POCKET) ** 2 * (P.DR_SEAT - P.FRONT_IN)
    sub['driver_pockets_open_to_front'] = front_air
    sub['shell_inside_cavity'] = max(0.0, p['Shell'].shape.intersect(c).Volume())
    sub['drivers'] = 2 * (p['Driver_ND65_L'].shape.Volume())
    sub['air_in_front_of_the_cones_behind_the_seat'] = 2 * 8000.0
    sub['board'] = sum(p[n].shape.Volume() for n in p if p[n].group == 'board')
    sub['plugs_rocker_plates'] = sum(p[n].shape.Volume() for n in p if n.startswith('Plug')) + 5500 + 4000
    r['front_inside_L'] = inside / 1e6; r['front_subtract_L'] = {k: round(x / 1e6, 4) for k, x in sub.items()}
    r['front_net_L'] = (inside - sum(sub.values())) / 1e6
    bay = M.val(M.cav(P.GAP + P.BAY_WALL, P.BASE_T, P.BAY_ZTOP).intersect(M.box(P.BAY_X0, 90, P.BAY_Y0, 170, 0, 90))).Volume()
    r['bay_L'] = bay / 1e6; r['bay_free_L'] = (bay - p['Pack_4S1P'].shape.Volume()) / 1e6
    r['vent_open_mm2'] = M.VENT_AREA
    g = 3.14159 * (P.WF_CUTOUT / 2) ** 2; keep = p['Base'].shape.intersect(M.val(M.cyl(P.WF_CUTOUT / 2, P.WF_X, P.WF_Y, .9, 1.1))).Volume() / .2
    r['woofer_guard_open_pct'] = 100 * (1 - keep / g)
    r['woofer_side_exit_mm2'] = 2 * (P.W + P.D) * P.FOOT_H - 4 * 18 * P.FOOT_H
    return r

def printed(p):
    r = {}
    for n in M.PRINTED:
        s = p[n].shape; b = s.BoundingBox()
        r[n] = dict(solids=len(s.Solids()), valid=bool(s.isValid()), size=[round(x, 1) for x in (b.xlen, b.ylen, b.zlen)], cm3=round(s.Volume() / 1000, 1), fits_bed=sorted((b.xlen, b.ylen))[0] <= 210 and sorted((b.xlen, b.ylen))[1] <= 250 and b.zlen <= 220)
    return r

def pack_vent(p):
    """gas path: free area in front of each pack end, and the free section round the pack on the way to the slots"""
    r = {}; solid = M.val(p['Base'].shape.fuse(p['Hatch'].shape)); yw = P.D - P.T - P.GAP - P.BAY_WALL
    r['front end gap'] = round(P.PACK_Y0 - P.BAY_Y0, 2); r['rear end gap to the wall'] = round(yw - P.PACK_Y0 - P.PACK[1], 2)
    y1 = P.PACK_Y0 + P.PACK[1]
    for name, size in (('normal pack', P.PACK), ('largest pack', P.PACK_MAX)):
        k = M.pack(size); s = M.val(M.box(P.BAY_X0 - .5, 78, 100, 100.1, 3.6, P.BAY_ZTOP)).cut(solid).cut(k); r['free section round the %s, mm2' % name] = round(sum(q.Volume() for q in s.Solids()) / .1)
        for e, a, b in (('front', P.BAY_Y0, P.PACK_Y0), ('rear', y1, yw)):
            c = M.val(M.box(M.PCX - size[0] / 2, M.PCX + size[0] / 2, a, b, P.PACK_Z0, P.PACK_Z0 + size[2])).cut(p['Base'].shape)
            r['%s end, %s: air in front of the cells, cm3' % (name, e)] = round(c.Volume() / 1000, 1)
    # free length straight out from each cell's end, over a 14 mm wide circle where a 21700's vent holes sit
    for i, sx in enumerate((-1, 1)):
        for sz in (-1, 1):
            x, z = M.PCX + sx * 10.875, P.PACK_Z0 + 21.75 + sz * 10.875
            for e, a, d in (('front', P.PACK_Y0, -1), ('rear', y1, 1)):
                m = M.val(M.cyly(7, x, z, min(a, a + d * 14), max(a, a + d * 14)).intersect(M.box(0, 90, 40, 170, 0, 90))).intersect(p['Base'].shape)
                bb = m.BoundingBox(); r['%s, %s %s cell: nearest wall' % (e, 'right' if sx > 0 else 'left', 'upper' if sz > 0 else 'lower')] = round((bb.ymin - a) if d > 0 else (a - bb.ymax), 2)
    r['open slots, mm2'] = round(M.VENT_AREA)
    return r

def woofer_worst(p):
    """what +/-1.5 mm on the woofer does"""
    t = P.WF_TOL; r = {}
    r['frame wider by 1.5 (each side 0.75), wall gap left'] = round(clear['Woofer frame to the box walls']['mm'] - t / 2, 2)
    r['deeper by 1.5 and gasket 1.0 less squeezed, magnet to roof'] = round(clear['Woofer magnet to the roof']['mm'] - t - 1.0, 2)
    hole = P.WF_HOLE_SQ / 2 * math.sqrt(2)
    r['screw hole edge to the opening'] = round(hole - P.WF_SCREW_CLR / 2 - P.WF_CUTOUT / 2, 2)
    r['frame land outside the opening, on the flats'] = round((P.WF_SQ - P.WF_CUTOUT) / 2, 2)
    r['M5x30 tip above the frame back'] = round(P.WF_SCREW_L - (P.BASE_T + P.WF_GASKET - P.WF_GASKET_COMP + P.WF_FRAME_T), 2)
    return r

if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True); t = time.time(); p, screws = store.get(); print('loaded', len(p), round(time.time() - t, 1), flush=True)
    f = os.path.join(OUT, 'check.json'); res = json.load(open(f)) if os.path.exists(f) else {}
    what = sys.argv[1:] or ['overlaps', 'clear', 'rest']
    if 'overlaps' in what:
        res['overlaps'] = overlaps(p); o = res['overlaps']; print('overlaps: tested %d of %d pairs, unintended %s, wire room %s, intended %d' % (o['tested'], o['pairs'], o['unintended'], o['wire_room'], len(o['intended'])), round(time.time() - t, 1), flush=True)
    if 'clear' in what:
        clear = clearances(p); res['clearances'] = clear
        for k, v in clear.items(): print('  %-50s %6.2f  %s / %s' % (k, v['mm'], v['a'], v['b']))
        print('time', round(time.time() - t, 1), flush=True)
    if 'rest' in what:
        clear = res['clearances']; res['antenna'] = antenna(p); print({k: v['mm'] for k, v in res['antenna'].items()})
        res['volumes'] = volumes(p); print(json.dumps(res['volumes'], indent=1))
        res['pack_vent'] = pack_vent(p); print(json.dumps(res['pack_vent'], indent=1))
        res['printed'] = printed(p); print(res['printed'])
        res['woofer_worst'] = woofer_worst(p); print(res['woofer_worst'])
        cnt = {}; lab = lambda L, k: {'m5': 'M5', 'm2': 'M2'}.get(k, 'M3') + 'x%d %s' % (L, k)
        for n, _, _, L, k, _ in screws: cnt[lab(L, k)] = cnt.get(lab(L, k), 0) + 1
        res['screws'] = dict(total=len(screws), kinds=cnt, inserts=sum(n.startswith('Insert') for n in p)); print(res['screws'])
    import boardstep
    res['board_key_' + '_'.join(what)] = boardstep.key(); res['board_solids'] = sum(q.group == 'board' for q in p.values())
    json.dump(res, open(f, 'w'), indent=1); print('time', round(time.time() - t, 1))
