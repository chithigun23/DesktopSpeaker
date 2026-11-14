# -*- coding: utf-8 -*-
"""v16 detail helpers (2026-11-03), exec'd into build_speaker_cad.py after v15_detail.py (same namespace).

Coordinator decisions (owner delegated judgement) after reports/project-review-cad-completeness-2026-11-03.md and
reports/fastener-schedule-2026-11-03.md: separate printed knob cup, removable woofer-chamber insert, SW100 plunger,
cable-tie anchors and ties, seals and openings, stop ribs and roof ribs, fasteners per the schedule, damping placeholders,
feet, labels. Every new solid carries a 'material' entry in MAT (written to work/meta.json 'materials')."""

FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
MAT = {}            # object name -> dict(material=..., density_g_cm3=..., note=...)
ANCHORS = []        # tie anchors (meta)
CUPD = {}           # knob cup (meta)
PLUNGER = {}
DAMP = {}
G_SHELL = V(0, -1, 0)     # print-down direction of the shell (baffle down: CAD +Y is up)
G_INSERT = V(0, 0, 1)     # print-down direction of the insert (roof down: CAD -Z is up)


def mat(name, material, density, note=''):
    MAT[name] = dict(material=material, density_g_cm3=density, note=note)


def sweep_solid(S, v):
    """exact swept volume of a solid translated along v: S, S + v and every face extruded along v"""
    parts = [S, tr(S, v)]
    for f in S.Faces:
        try:
            parts.append(f.extrude(v))
        except Exception:
            pass
    return fuse(parts)


def support45(S, g, nw, w0):
    """S stands on a wall {p . nw = w0} (room side p . nw > w0). Add a 45 deg support below S in the print-down direction g
    (g perpendicular to nw) so the feature prints without supports."""
    bb = S.BoundBox
    cs = [V(x, y, z) for x in (bb.XMin, bb.XMax) for y in (bb.YMin, bb.YMax) for z in (bb.ZMin, bb.ZMax)]
    H = max(c.dot(nw) for c in cs) - w0
    gface = max(c.dot(g) for c in cs)
    if H <= 0.05:
        return S
    sw = sweep_solid(S, g * (H + 0.02))
    n = (g + nw) * -1.0
    n.normalize()
    pt = g * gface + nw * (w0 + H)
    try:
        return fuse([S, sw.common(halfspace(pt, n))])
    except Exception as ex:
        skipped.append('support45: %s' % str(ex)[:60])
        return S


def csk_tool_z(x, y, z_face, sgn):
    """6.0 x 90 deg countersink in a face at z = z_face; material on the +sgn*Z side (sgn=+1: face looks down)"""
    a = cyl(3.0, 0.6 + 1.0, V(x, y, z_face - sgn * 1.0), V(0, 0, sgn))
    c = Part.makeCone(3.0, 1.7, 1.3, V(x, y, z_face + sgn * 0.6), V(0, 0, sgn))
    return a.fuse(c)


def teardrop_xy(cx, cy, r, z0, h, apex=1):
    """circle r + 45 deg point toward apex*Y (up in the baffle-down print), extruded z0 .. z0 + h"""
    k = r * math.sqrt(0.5)
    tri = Part.Face(Part.makePolygon([V(cx - k, cy + apex * k, z0), V(cx + k, cy + apex * k, z0), V(cx, cy + apex * r * math.sqrt(2), z0),
                                      V(cx - k, cy + apex * k, z0)])).extrude(V(0, 0, h))
    return cyl(r, h, V(cx, cy, z0)).fuse(tri).removeSplitter()


def text_solid(txt, size, cx, cz, y_face, depth, mirror=True, cy_dir=-1):
    """debossing tool for text on a face normal to Y at y_face (lid outer face). mirror=True: readable from +Y (behind the box)"""
    ws = Part.makeWireString(txt, FONT, size, 0)
    faces = []
    for ch in ws:
        if not ch:
            continue
        try:
            faces.append(Part.makeFace(ch, 'Part::FaceMakerBullseye'))
        except Exception:
            pass
    c = Part.makeCompound(faces)
    b = c.BoundBox
    c.translate(V(-(b.XMin + b.XMax) / 2, -(b.YMin + b.YMax) / 2, 0))
    c.rotate(V(0, 0, 0), V(1, 0, 0), 90)                 # text Y -> CAD Z
    if mirror:
        c.rotate(V(0, 0, 0), V(0, 0, 1), 180)            # read from +Y: text X -> CAD -X
        c.rotate(V(0, 0, 0), V(0, 1, 0), 0)
        # the 180 deg turn about Z also flipped text Z? (x, 0, z) -> (-x, 0, z): no
    c.translate(V(cx, y_face - cy_dir * 0.01, cz))
    return c.extrude(V(0, cy_dir * (depth + 0.01), 0))


def text_solid_z(txt, size, cx, cy, z_face, depth, rot_deg=0.0):
    """debossing tool for text on a face normal to Z at z_face (cup flange top, read from above)"""
    ws = Part.makeWireString(txt, FONT, size, 0)
    faces = []
    for ch in ws:
        if ch:
            try:
                faces.append(Part.makeFace(ch, 'Part::FaceMakerBullseye'))
            except Exception:
                pass
    c = Part.makeCompound(faces)
    b = c.BoundBox
    c.translate(V(-(b.XMin + b.XMax) / 2, -(b.YMin + b.YMax) / 2, 0))
    if rot_deg:
        c.rotate(V(0, 0, 0), V(0, 0, 1), rot_deg)
    c.translate(V(cx, cy, z_face + 0.01))
    return c.extrude(V(0, 0, -(depth + 0.01)))


# ------------------------------------------------------------------ knob cup: shell features
def cup_geom(dx, dy, shaft_top):
    ri = P['cup_d'] / 2
    ro = ri + P['cup_wall']
    rop = ro + P['cup_clr']
    zr = Hd - P['cup_flange_t'] - P['cup_gasket'][1]          # recess floor
    fl_top = Hd
    zf_top = shaft_top - P['dish_expose']
    zf_bot = zf_top - P['cup_floor_t']
    pil = (10.0 - P['cup_flange_t'] - P['cup_gasket'][1]) + 0.5
    scr = [(dx + P['cup_screw_r'] * math.cos(math.radians(a)), dy + P['cup_screw_r'] * math.sin(math.radians(a))) for a in P['cup_screw_ang']]
    return dict(ri=ri, ro=ro, rop=rop, zr=zr, top=fl_top, zf_top=zf_top, zf_bot=zf_bot, pilot=pil, screws=scr)


def cup_shell(dx, dy, shaft_top):
    G = cup_geom(dx, dy, shaft_top)
    adds, cuts = [], []
    ring = teardrop_xy(dx, dy, P['cup_ring_r'], ZT_IN - P['cup_ring_t'], P['cup_ring_t'] + 0.01)
    adds.append(support45(ring, G_SHELL, V(0, 0, -1), -ZT_IN))
    zb = G['zr'] - G['pilot'] - 0.8
    for (bx, by) in G['screws']:
        b_ = cyl(4.0, ZT_IN - zb + 0.01, V(bx, by, zb))
        adds.append(support45(b_, G_SHELL, V(0, 0, -1), -ZT_IN))
    cuts.append(teardrop_xy(dx, dy, G['rop'], ZT_IN - P['cup_ring_t'] - 1.0, Hd - ZT_IN + P['cup_ring_t'] + 2.0))
    cuts.append(teardrop_xy(dx, dy, P['cup_flange_r'] + P['cup_recess_clr'], G['zr'], Hd - G['zr'] + 1.0))
    for (bx, by) in G['screws']:
        cuts.append(cyl(P['pilot'] / 2, G['pilot'], V(bx, by, G['zr'] - G['pilot'])))
        sites.append(dict(kind='cup', name='CupScrew_%d' % (len([s_ for s_ in sites if s_['kind'] == 'cup']) + 1), p=V(bx, by, G['zr']), axis=V(0, 0, -1),
                          head_off=P['cup_flange_t'] + P['cup_gasket'][1], pilot=G['pilot'], body='shell', screw=10.0, cut_done=True))
    env = cyl(G['ro'], ZT_IN - G['zf_bot'] + 0.01, V(dx, dy, G['zf_bot']))     # cup inside the cavity (material + pocket air): outside the main chamber
    env.exportBrep(WORK + 'dish_envelope.brep')
    dish = dict(kind='separate printed knob cup (v16)', floor_top=round(G['zf_top'], 2), floor_bot=round(G['zf_bot'], 2), d=P['cup_d'], wall=P['cup_wall'],
                hole=P['cup_hole'], opening_r=round(G['rop'], 2), recess_floor=round(G['zr'], 2), ring_bottom=round(ZT_IN - P['cup_ring_t'], 2),
                boss_bottom=round(zb, 2), screws=[[round(a, 2), round(b, 2)] for a, b in G['screws']], screw_angles=list(P['cup_screw_ang']),
                envelope_cm3=round(env.Volume / 1000, 2))
    CUPD.update(dish)
    return dict(adds=adds, cuts=cuts, dish=dish, G=G)


def bushing_top(ref='SW102'):
    c = placed[ref]
    b = c.BoundBox
    best = None
    z = b.ZMax - 6.0
    while z > PCB_TOP + 2:
        sl = c.common(box(-500, 500, -500, 500, z - 0.05, z + 0.05))
        if sl.Volume > 1e-6 and sl.BoundBox.XLength > 6.6:
            best = z
            break
        z -= 0.1
    return best


def build_cup_parts():
    """printed cup, flange foam ring, encoder foam washer, knob stand-in (Kilo DDS-90-4-7)"""
    dx, dy = DISH['cx'], DISH['cy']
    G = cup_geom(dx, dy, DISH['shaft_top'])
    fz0 = Hd - P['cup_flange_t']
    body = fuse([cyl(G['ro'], fz0 - G['zf_bot'] + 0.01, V(dx, dy, G['zf_bot'])), teardrop_xy(dx, dy, P['cup_flange_r'], fz0, P['cup_flange_t'])])
    pocket = cyl(G['ri'], Hd - G['zf_top'] + 1.0, V(dx, dy, G['zf_top']))
    cham = Part.makeCone(G['ri'], G['ri'] + 1.0 + 0.02, 1.02, V(dx, dy, Hd - 1.0))           # 1 mm rim lead-in
    ctool = [pocket, cham, cyl(P['cup_hole'] / 2, P['cup_floor_t'] + 2, V(dx, dy, G['zf_bot'] - 1))]
    for (bx, by) in G['screws']:
        ctool.append(cyl(1.7, P['cup_flange_t'] + 2, V(bx, by, fz0 - 1)))
        ctool.append(csk_tool_z(bx, by, Hd, -1))
    try:
        ctool.append(text_solid_z('VOL', 3.0, dx - 9.5, dy - 25.6, Hd, 0.4))
    except Exception as ex:
        skipped.append('cup text: %s' % str(ex)[:60])
    cup = body.cut(fuse(ctool))
    # 45 deg fillet ring at the pocket floor (shortens the bridge of the inverted print from 36 to 32 mm)
    tri = Part.Face(Part.makePolygon([V(dx + G['ri'] - 2.0, dy, G['zf_top']), V(dx + G['ri'] + 0.01, dy, G['zf_top']), V(dx + G['ri'] + 0.01, dy, G['zf_top'] + 2.0),
                                      V(dx + G['ri'] - 2.0, dy, G['zf_top'])]))
    cup = cup.fuse(tri.revolve(V(dx, dy, 0), V(0, 0, 1), 360)).removeSplitter()
    add('Knob_cup_printed', 'cup', cup, (0.30, 0.32, 0.36))
    mat('Knob_cup_printed', 'PETG (printed, flange top on the bed)', 1.27)
    # flange foam ring: 1.0 mm closed-cell foam compressed to 0.5 between the flange and the recess floor
    g0, g1 = P['cup_gasket']
    ring = teardrop_xy(dx, dy, P['cup_flange_r'] - 0.3, G['zr'], g1).cut(cyl(G['rop'] + 0.2, 3, V(dx, dy, G['zr'] - 1)))
    for (bx, by) in G['screws']:
        ring = ring.cut(cyl(1.8, 3, V(bx, by, G['zr'] - 1)))
    add('Gasket_cup_flange_foam_1mm', 'hardware', ring, (0.08, 0.08, 0.08))
    mat('Gasket_cup_flange_foam_1mm', 'closed-cell PE/EPDM foam 1.0 mm (from the 1.5 mm sheet or 1 mm tape), compressed to %.1f' % g1, 0.1)
    # encoder washer on the bushing top, under the cup floor
    zb = bushing_top()
    CUPD['bushing_top'] = round(zb, 2) if zb else None
    if zb:
        wi, wo, wt = P['enc_washer']
        h_ = G['zf_bot'] - zb
        w_ = cyl(wo / 2, h_, V(dx, dy, zb)).cut(cyl(wi / 2, h_ + 2, V(dx, dy, zb - 1)))
        add('Washer_encoder_foam_3mm', 'hardware', w_, (0.08, 0.08, 0.08))
        mat('Washer_encoder_foam_3mm', 'closed-cell neoprene tape 3 x 12 mm, cut ID 7 / OD 12, compressed to %.2f' % h_, 0.15)
        CUPD['encoder_washer'] = dict(id=wi, od=wo, free=wt, compressed=round(h_, 2), compression_pct=round(100 * (1 - h_ / wt), 1))
    # knob stand-in: Kilo International DDS-90-4-7 (skirt 31.75, knurled body 23.5, height 15.88, true 6.00 bore)
    kt = Hd + P['knob_proud']
    kb = kt - P['knob_h']
    sk_d, sk_h = P['knob_skirt']
    kn = fuse([cyl(sk_d / 2, sk_h, V(dx, dy, kb)), cyl(P['knob_body_d'] / 2, P['knob_h'] - sk_h, V(dx, dy, kb + sk_h - 0.01))])
    fl = []
    for i in range(P['knob_flutes']):
        a_ = 2 * math.pi * i / P['knob_flutes']
        fl.append(cyl(0.7, P['knob_h'] - sk_h - 1.0, V(dx + (P['knob_body_d'] / 2 + 0.25) * math.cos(a_), dy + (P['knob_body_d'] / 2 + 0.25) * math.sin(a_), kb + sk_h + 0.5)))
    fl.append(cyl(3.0, 12.0, V(dx, dy, kb - 0.01)))                                       # 6.00 bore, 12 deep
    fl.append(box(dx - 0.4, dx + 0.4, dy - P['knob_body_d'] / 2 + 1.0, dy - 4.0, kt - 0.5, kt + 1))     # pointer groove toward the front
    kn = kn.cut(fuse(fl))
    add('Knob_Kilo_DDS-90-4-7_standin', 'hardware', kn, (0.62, 0.62, 0.66))
    mat('Knob_Kilo_DDS-90-4-7_standin', 'anodised aluminium (bought knob; stand-in envelope from the Digi-Key listing)', 2.7)
    CUPD.update(knob=dict(top=round(kt, 2), bottom=round(kb, 2), shaft_engagement=round(DISH['shaft_top'] - kb, 2), gap_to_floor=round(kb - G['zf_top'], 2),
                          proud_of_rim=P['knob_proud'], radial_gap_skirt=round(G['ri'] - sk_d / 2, 2), radial_gap_body=round(G['ri'] - P['knob_body_d'] / 2, 2)))
    DISH.update(knob_z=(round(kb, 2), round(kt, 2)), shaft_in_knob=round(DISH['shaft_top'] - kb, 2))
    return cup


# ------------------------------------------------------------------ SW100 plunger (printed), lid counterbore
def plunger_solid(nub):
    pl = P['plunger']
    y_out = Dd - pl['recess']
    y_fl1 = YB + P['sw100_cb'][1]                 # counterbore floor = flange front face
    y_fl0 = y_fl1 - pl['flange_t']
    rs, rf = pl['shank'] / 2, pl['flange'] / 2
    sh = cyl(rs, y_out - y_fl1 + 0.01, V(SW_X, y_fl1 - 0.01, SW_Z), V(0, 1, 0))
    # flange: flat back face (dia 7.0), 45 deg cone on its front side down to r 2.7, 0.4 mm ledge to the shank (support-free, shank face on the bed)
    fl = Part.makeCone(rf, rf - pl['flange_t'], pl['flange_t'], V(SW_X, y_fl0, SW_Z), V(0, 1, 0))
    nb = cyl(pl['nub_d'] / 2, nub + 0.01, V(SW_X, y_fl0 - nub, SW_Z), V(0, 1, 0))
    return fuse([sh, fl, nb]), dict(outer_face_y=round(y_out, 2), flange_y=(round(y_fl0, 2), round(y_fl1, 2)), nub_tip_y=round(y_fl0 - nub, 2))


# ------------------------------------------------------------------ cable-tie anchors (printed blocks + wall channel) and ties
def tie_anchor(label, C, d, nw, w0, wires, body, g, bw=3.5, prefer_s=None):
    """block beside the cable bundle on a wall {p . nw = w0}, a 3.0 x 1.2 channel in the wall under the bundle and block, and a 2.5 x 1.0
    tie loop around the bundle and the block (through the channel). Returns (block+support, channel tool, tie solid, info)."""
    d = V(d); d.normalize(); nw = V(nw); nw.normalize()
    s = d.cross(nw); s.normalize()
    if prefer_s is not None:
        if s.dot(prefer_s) < 0:
            s = s * -1.0
    elif s.dot(g) < -1e-6:
        s = s * -1.0
    sl = None
    pts = []
    slab = oriented_box(C, d, s, nw, 2.5, 14.0, 14.0)
    for wn in wires:
        ws = [o[2] for o in objs if o[0] == wn][0]
        try:
            cm = ws.common(slab)
        except Exception:
            continue
        for e in cm.Edges:
            pts += e.discretize(Number=24)
    if not pts:
        raise RuntimeError('tie anchor %s: no wire section' % label)
    ss = [(q - C).dot(s) for q in pts]; ns = [q.dot(nw) for q in pts]
    sm, sM, nm, nM = min(ss), max(ss), min(ns), max(ns)
    cn = C.dot(nw)
    def mp(a, b, c):
        return C + d * a + s * b + nw * (c - cn)
    def lbox(a0, a1, b0, b1, c0, c1):
        f = Part.Face(Part.makePolygon([mp(a0, b0, c0), mp(a1, b0, c0), mp(a1, b1, c0), mp(a0, b1, c0), mp(a0, b0, c0)]))
        sol = f.extrude(nw * (c1 - c0))
        if sol.Volume < 0:
            sol.reverse()
        return sol
    sb0 = sM + 0.3; sfar = sb0 + bw
    blk = lbox(-2.0, 2.0, sb0, sfar, w0 - 0.01, nM)
    blk_s = support45(blk, g, nw, w0) if abs(g.dot(nw)) < 1e-6 else blk
    chan = lbox(-1.5, 1.5, sm - 1.6, sfar + 1.6, w0 - 1.2, w0 + 0.02)
    outer = lbox(-1.25, 1.25, sm - 1.0, sfar + 1.0, w0 - 1.05, nM + 1.0)
    inner = lbox(-1.4, 1.4, sm, sfar, w0 - 0.05, nM)
    tie = outer.cut(inner)
    nmT = 'Tie_2.5x100_%s' % label
    info = dict(name=nmT, anchor_body=body, centre=[round(C.x, 2), round(C.y, 2), round(C.z, 2)], cable_dir=[round(d.x, 3), round(d.y, 3), round(d.z, 3)],
                wall_normal=[round(nw.x, 3), round(nw.y, 3), round(nw.z, 3)], wires=wires, bundle_mm=(round(sM - sm, 2), round(nM - nm, 2)),
                bundle_gap_to_wall=round(nm - w0, 2), block_height=round(nM - w0, 2), loop_inner_perimeter_mm=round(2 * ((sfar - sm) + (nM - w0 + 0.05)), 1))
    return blk_s, chan, tie, info


def add_anchors():
    """v16 anchors on the shell (top wall, right wall) and inside the woofer chamber (insert right wall), from the modelled wire routes"""
    global shell, INSERT
    specs = []
    wn = [o[0] for o in objs]
    J10 = [n for n in wn if n.startswith('Wire_J10_')]
    J9 = sorted([n for n in wn if n.startswith('Wire_J9_')])
    J5 = [n for n in wn if n.startswith('Wire_J5_')]
    J11 = [n for n in wn if n.startswith('Wire_J11_Woofer_adapter')]
    zr = HARNESS.get('zrun', 95.6)
    yc = sum(HARNESS['J10_yf']) / 2.0
    for k, xa in enumerate((-38.0, 0.0, 38.0)):
        specs.append(('J10_cross_%d' % (k + 1), V(xa, yc, zr), V(1, 0, 0), V(0, 0, -1), -ZT_IN, J10, 'shell', None))
    for n in J9:          # per-lead anchors over the left driver, on the straight before the drop to the tab
        w_ = [x for x in WIRING if x['name'] == n][0]
        tx = w_['tab_x']
        specs.append(('J9_tab_%s' % n.split('_')[-1], V(tx, w_['tie_y'], zr), V(0, 1, 0), V(0, 0, -1), -ZT_IN, [n], 'shell', V(-1 if tx < -40 else 1, 0, 0)))
    specs.append(('J10_tabs', V(58.0, sum(HARNESS['J10_ytop']) / 2.0, zr), V(1, 0, 0), V(0, 0, -1), -ZT_IN, J10, 'shell', None))
    j5 = HARNESS['j5_geom']
    specs.append(('J5_drop', V(j5['xdn'], j5['ymid'], 55.0), V(0, 0, 1), V(-1, 0, 0), -(Wd / 2 - t), J5, 'shell', None))
    specs.append(('J5_run', V(j5['xdn'], 100.0, j5['zmid']), V(0, 1, 0), V(-1, 0, 0), -(Wd / 2 - t), J5, 'shell', V(0, 0, 1)))
    jl = HARNESS['J11_leg']
    specs.append(('J11_side', V(jl[0], 80.0, jl[2]), V(0, 1, 0), V(-1, 0, 0), -(Wd / 2 - t), J11, 'shell', V(0, 0, 1)))
    jc = HARNESS['J11_chamber']
    specs.append(('J11_chamber', V(jc[0], jc[1], jc[2]), V(0, 1, 0), V(-1, 0, 0), -chx, J11, 'insert', None))
    sh_add, sh_cut, in_add, in_cut = [], [], [], []
    for label, C, d, nw, w0, wires, body, pref in specs:
        try:
            blk, chan, tie, info = tie_anchor(label, C, d, nw, w0, wires, body, G_SHELL if body == 'shell' else G_INSERT, prefer_s=pref)
        except Exception as ex:
            skipped.append('tie anchor %s: %s' % (label, str(ex)[:80]))
            continue
        (sh_add if body == 'shell' else in_add).append(blk)
        (sh_cut if body == 'shell' else in_cut).append(chan)
        add(info['name'], 'wiring', tie, (0.92, 0.92, 0.88))
        mat(info['name'], 'nylon 6/6 cable tie 2.5 x 100 (loop modelled, head and tail not modelled)', 1.14)
        ANCHORS.append(info)
    idx = {o[0]: i for i, o in enumerate(objs)}
    if sh_add:
        shell = shell.fuse(fuse(sh_add)).cut(fuse(sh_cut)).removeSplitter()
        o = objs[idx['Shell_Box']]; objs[idx['Shell_Box']] = (o[0], o[1], shell, o[3])
    if in_add:
        INSERT = INSERT.fuse(fuse(in_add)).cut(fuse(in_cut)).removeSplitter()
        o = objs[idx['Insert_woofer_chamber']]; objs[idx['Insert_woofer_chamber']] = (o[0], o[1], INSERT, o[3])


# ------------------------------------------------------------------ SW101 rocker leads (fastons + 18 AWG thin-wall with a service U-loop)
def build_rocker_leads():
    OD = P.get('od18_thin', 1.55)
    R = round(6 * OD + 0.01, 2)
    pads = pad_numbers('SW101')
    tabs = [55.9, 63.0, 70.1]
    zc = 80.0
    out = []
    for k, xt in enumerate(tabs):
        b_ = box(xt - 2.0, xt + 2.0, 172.0, 190.7, zc - 3.4, zc + 3.4).cut(box(xt - 0.45, xt + 0.45, 183.7, 191.0, zc - 2.45, zc + 2.45)) if k else \
             box(xt - 0.9, xt + 0.9, 183.9, 190.7, zc - 2.9, zc + 2.9).cut(box(xt - 0.45, xt + 0.45, 183.7, 191.0, zc - 2.45, zc + 2.45))
        nm = ('Crimp_SW101_faston_4.8_insulated_tab%d' % (k + 1)) if k else 'Sleeve_SW101_lamp_tab_cap'
        add(nm, 'wiring', b_, (0.85, 0.15, 0.12) if k else (0.05, 0.05, 0.05))
        mat(nm, 'insulated 4.8 mm faston receptacle (brass + PVC sleeve)' if k else 'heat-shrink cap over the unused lamp tab', 3.0 if k else 1.3)
    p1, p2 = pads.get('1', (59.75, 128.3)), pads.get('2', (59.75, 135.3))
    zp = PCB_TOP + 0.5
    rA = [(63.0, 172.0, zc), (63.0, 105.0, zc), (40.0, 105.0, zc), (40.0, p1[1], zc), (p1[0], p1[1], zc), (p1[0], p1[1], zp)]
    rB = [(70.1, 172.0, zc), (70.1, 155.0, zc), (70.1, 140.0, 88.0), (70.1, 100.0, 88.0), (36.0, 100.0, 88.0), (36.0, p2[1], 88.0), (p2[0], p2[1], 88.0), (p2[0], p2[1], zp)]
    for nm, pts, pad, col in (('Wire_SW101_A_BAT_PACK', rA, '1', 'red'), ('Wire_SW101_B_PACK_RAW', rB, '2', 'black')):
        single_wire(nm, 'SW101_rocker', '18 AWG thin-wall (ETFE class), OD %.2f' % OD, OD, col, pts, R,
                    ['SW101 tab (faston 4.8 insulated)', 'board pad SW101-%s (THT, soldered)' % pad], ['insulated faston receptacle', 'soldered in the SW101 pad'],
                    'service U-loop: the lid can move about 60 mm rearward before the fastons must come off')
    return dict(R=R, od=OD, pads={'1': p1, '2': p2})


# ------------------------------------------------------------------ damping placeholders (named solids with material meta)
def _bbi(a, b):
    try:
        A, B = a.BoundBox, b.BoundBox
        return A.isValid() and B.isValid() and A.intersect(B)
    except Exception:
        return False


def build_damping():
    """woofer chamber polyfill region (kept 8 mm off the basket and magnet) and the 10 mm main-chamber lining panels"""
    near = lambda bb_: [o for o in objs if o[1] not in ('pcb',) and o[2].BoundBox.isValid() and bb_.isValid() and o[2].BoundBox.intersect(bb_)]
    wcx_, wcy_ = P['woof_cx'], P['woof_cy']
    # ---- woofer chamber
    reg = box(-chx, chx, P['ch_y0'] + t, YB, ZB_IN, P['ch_top'])
    keep = [box(wcx_ - 43.3, wcx_ + 43.3, wcy_ - 43.3, wcy_ + 43.3, ZB_IN - 1, W_SEAT_Z + P['w_frame_t'] + P['w_gasket'] + 1.0),
            cyl(36.0 + 8.0, 20.0, V(wcx_, wcy_, 19.0)), cyl(17.75 + 8.0, P['ch_top'] - 30.0 + 1, V(wcx_, wcy_, 30.0))]
    reg = reg.cut(fuse(keep))
    bb_ = reg.BoundBox
    cut_ = [o[2] for o in near(bb_) if o[0] != 'Damping_polyfill_woofer_chamber']
    for c_ in cut_:
        try:
            if _bbi(c_, reg):
                reg = reg.cut(c_)
        except Exception:
            pass
    # wires/PH pair in the chamber: keep 3 mm off them
    for o in objs:
        if o[0].startswith(('Wire_J11', 'Wire_Woofer', 'Housing_', 'Crimp_', 'Sleeve_J11', 'Tie_2.5x100_J11_ch')) and _bbi(o[2], reg):
            b2 = o[2].BoundBox
            reg = reg.cut(box(b2.XMin - 3, b2.XMax + 3, b2.YMin - 3, b2.YMax + 3, b2.ZMin - 3, b2.ZMax + 3))
    vol_L = reg.Volume / 1e6
    add('Damping_polyfill_woofer_chamber', 'damping', reg, (0.85, 0.85, 0.80))
    mat('Damping_polyfill_woofer_chamber', 'Acousta-Stuf polyester fibre, loose; region = chamber air kept 8 mm off the basket and magnet', 0.009,
        'mass at 8-10 g/L: %.1f-%.1f g' % (8 * vol_L, 10 * vol_L))
    DAMP['woofer'] = dict(region_L=round(vol_L, 3), mass_g_at_8_10_g_per_L=(round(8 * vol_L, 1), round(10 * vol_L, 1)),
                          requested_g=(6, 8), requested_density_in_region_g_per_L=(round(6 / vol_L, 1), round(8 / vol_L, 1)))
    # ---- main chamber lining: side walls in front of the insert, top-wall panel between the drivers (not under the cable runs)
    panels = {'Damping_lining_left_wall': box(-(Wd / 2 - t), -(Wd / 2 - t) + 10.0, 12.5, 84.0, 10.0, 92.0),
              'Damping_lining_right_wall': box((Wd / 2 - t) - 10.0, Wd / 2 - t, 12.5, 70.0, 10.0, 92.0),
              'Damping_lining_top_centre': box(-14.0, 14.0, 28.0, 56.0, ZT_IN - 10.0, ZT_IN)}
    tot = 0.0
    for nm, pn in panels.items():
        for o in near(pn.BoundBox):
            if o[0].startswith('Damping_') or o[0] == 'Shell_Box' and False:
                continue
            try:
                if _bbi(o[2], pn):
                    pn = pn.cut(o[2])
            except Exception:
                pass
        for o in objs:      # 2 mm off wires and ties
            if o[0].startswith(('Wire_', 'Tie_')) and _bbi(o[2], pn):
                b2 = o[2].BoundBox
                pn = pn.cut(box(b2.XMin - 2, b2.XMax + 2, b2.YMin - 2, b2.YMax + 2, b2.ZMin - 2, b2.ZMax + 2))
        if pn.Volume < 100:
            continue
        add(nm, 'damping', pn, (0.20, 0.20, 0.22))
        mat(nm, 'open-cell acoustic foam 10 mm (PU), adhesive back; estimated part (Jaycar part not verified)', 0.03)
        tot += pn.Volume
    DAMP['lining'] = dict(bulk_L=round(tot / 1e6, 3), area_m2=round(tot / 10.0 / 1e6, 4), note='10 mm open-cell foam; not under the J9/J10 runs, not in the side pockets beside the insert, nothing near the BM83 antenna (rear left)')


# ------------------------------------------------------------------ lid-side parts: plunger, connector seal pad, vent membranes
PLUNGER_VARIANTS = {}


def lid_v16_parts(cut_info, ucx, ucz):
    pl = P['plunger']
    for nub in pl['nubs']:
        sol, info = plunger_solid(nub)
        PLUNGER_VARIANTS[nub] = sol
        if abs(nub - pl['fit']) < 1e-6:
            add('Plunger_SW100_printed_nub%.1f' % nub, 'lid_parts', sol, (0.80, 0.12, 0.10))
            mat('Plunger_SW100_printed_nub%.1f' % nub, 'PETG (printed, outer face on the bed)', 1.27)
            act_tip = SW100.get('tip_y', REAR_E)
            PLUNGER.update(info, fitted_variant=nub, variants=list(pl['nubs']), actuator_tip_y=act_tip,
                           gap_to_actuator={('%.1f' % n_): round(info['flange_y'][0] - n_ - act_tip, 2) for n_ in pl['nubs']},
                           shank=pl['shank'], bore=P['sw100_bore'], flange=pl['flange'], counterbore=P['sw100_cb'], recess_below_outer_face=pl['recess'])
    # connector seal pad: laminate of two 1.0 mm closed-cell foam layers on the lid inner face (A on the lid: holes = openings / J1 grip;
    # B behind it: J1 grip, J2/J3 holes 6.0 grip the jack noses behind the nose tips so plug bodies reach the noses)
    jk = {c['ref']: c for c in cut_info}
    x0, x1, z0, z1 = -10.4, 51.0, 62.5, 78.0
    lays = []
    for k, (ya, yb_) in enumerate(((YB - 1.0, YB), (YB - 2.0, YB - 1.0))):
        L = box(x0, x1, ya, yb_, z0, z1)
        tools = [rrect_y(ucx, ucz, 8.6, 2.9, 0.5, ya - 1, yb_ + 1)]
        for r_ in ('J2', 'J3'):
            tools.append(cyl((P['jack_bore'] + 0.2) / 2 if k == 0 else 3.0, 3, V(jk[r_]['cx'], ya - 1, jk[r_]['cz']), V(0, 1, 0)))
        L = L.cut(fuse(tools))
        lays.append(L)
    pad = fuse(lays)
    for o in objs:     # board edge and connector bodies compress the foam: modelled as cut-outs
        if o[1] in ('pcb', 'pcb_parts') and o[2].BoundBox.intersect(pad.BoundBox):
            try:
                pad = pad.cut(o[2])
            except Exception:
                pass
    add('Gasket_lid_connector_foam_2mm', 'hardware', pad, (0.08, 0.08, 0.08))
    mat('Gasket_lid_connector_foam_2mm', 'closed-cell foam 2 x 1.0 mm laminate (or the 2 mm sheet with the J2/J3 grip holes in a second 1 mm layer), adhesive to the lid', 0.1,
        'board edge 0.5 mm behind the lid compresses it locally (shown as cut-outs)')
    for k_ in ('woofer', 'main'):
        vx, vz = P['vents'][k_]
        add('Vent_membrane_%s' % k_, 'hardware', cyl(3.0, 0.2, V(vx, YB - 0.2, vz), V(0, 1, 0)), (0.9, 0.9, 0.9))
        mat('Vent_membrane_%s' % k_, 'PTFE membrane / felt dot 6 mm over the 0.5 mm vent (inside)', 0.5)


# ------------------------------------------------------------------ fasteners (fastener schedule 2026-11-03)
CUPW = dict(od=11.2, h=2.2, head_top=1.95, src='6g G304 stainless cup washer, Bolt and Nut 71CS6 (OD 11.0-11.4, ID 4.1-4.5, cup 2.1-2.3, 90 deg); '
            'modelled OD 11.2 x 2.2, 90 deg seat: the M3 countersunk head top sits 1.95 above the flange')


def cup_washer():
    """origin = bottom centre (on the ND65 flange), +z out of the material: 6g cup washer profile revolved"""
    pts = [(2.15, 0.0), (5.6, 0.0), (4.3, CUPW['h']), (3.75, CUPW['h']), (2.15, 0.6), (2.15, 0.0)]
    f = Part.Face(Part.makePolygon([V(r_, 0, z_) for r_, z_ in pts]))
    return f.revolve(V(0, 0, 0), V(0, 0, 1), 360)


BTN = dict(dk=5.7, k=1.8, src='button post-Torx T10 M3 (Hobson via boltandnut.com.au 22BPTS3xx): dk 5.11-5.70, k 1.60-1.80, modelled 5.7 x 1.8')


def button_screw(L):
    """origin = under-head bearing face, head +z, shank -z (length under the head)"""
    r_ = BTN['dk'] / 2
    head = cyl(r_, 0.6, V(0, 0, 0)).fuse(Part.makeCone(r_, 1.9, BTN['k'] - 0.6, V(0, 0, 0.6)))
    star = []
    for i in range(12):
        rr = CSK['A'] / 2 if i % 2 == 0 else CSK['B'] / 2
        a_ = math.radians(30 * i)
        star.append(V(rr * math.cos(a_), rr * math.sin(a_), BTN['k'] - 1.0))
    star.append(star[0])
    head = head.cut(Part.Face(Part.makePolygon(star)).extrude(V(0, 0, 1.5))).fuse(cyl(CSK['pin'] / 2, 1.0, V(0, 0, BTN['k'] - 1.0)))
    return head.fuse(cyl(1.5, L + 0.01, V(0, 0, -L))).removeSplitter()


def pan_screw_nylon(L):
    """PA66 pan head M3 (Wurth 97791003111 class): head 5.5 x 2.0 with a cross recess, shank 3.0"""
    head = cyl(2.75, 2.0, V(0, 0, 0)).cut(box(-1.6, 1.6, -0.3, 0.3, 1.0, 2.5)).cut(box(-0.3, 0.3, -1.6, 1.6, 1.0, 2.5))
    return head.fuse(cyl(1.5, L + 0.01, V(0, 0, -L))).removeSplitter()


def mf_standoff(p, body, stud, nylon=False):
    """M/F hex standoff: hex body from the roof top p.z up to p.z + body (female M3 minor bore 2.5 x 9 from the top), male stud down into the roof insert"""
    af = 6.0 if nylon else 5.5
    h_ = hexprism(af, body, V(p.x, p.y, p.z)).cut(cyl(1.25, 9.0 + 0.01, V(p.x, p.y, p.z + body - 9.0)))
    return h_.fuse(cyl(1.5, stud + 0.01, V(p.x, p.y, p.z - stud))).removeSplitter()


# ------------------------------------------------------------------ soft parts: gaskets, pads, washers, cloth, damping
def v16_soft_parts():
    q, qi = P['drv_gasket_sq'] / 2, P['drv_gasket_in'] / 2
    for nm_, sx in (('L', -1), ('R', 1)):
        g = rrect_y(sx * dcx, dzc, 2 * q, 2 * q, 4.0, P['pad_t'] - P['drv_gasket'], P['pad_t'])
        g = g.cut(box(sx * dcx - qi, sx * dcx + qi, P['pad_t'] - 3, P['pad_t'] + 1, dzc - qi, dzc + qi))
        g = g.cut(cyl(P['ap_drv'] / 2 + 0.01, 5, V(sx * dcx, P['pad_t'] - 3, dzc), V(0, 1, 0)))
        n_ = 'Gasket_driver_Front%s_foam_3mm' % nm_
        add(n_, 'hardware', g, (0.08, 0.08, 0.08))
        mat(n_, 'closed-cell foam 3 mm, adhesive one side, square ring 63 / 51 with the 59.5 aperture; compressed to %.1f in the pad recess' % P['drv_gasket'], 0.1)
    fg = P['floor_groove']
    gg = box(-chx - t, chx + t, P['ch_y0'], YB, ZB_IN - fg, ZB_IN - fg + P['ins_gasket'][1]).cut(box(-chx, chx, P['ch_y0'] + t, YB + 1, 0, 5))
    add('Gasket_insert_floor_foam_1.5mm', 'hardware', gg, (0.08, 0.08, 0.08))
    mat('Gasket_insert_floor_foam_1.5mm', 'closed-cell foam 1.5 mm strip under the insert wall feet in the 1.5 mm floor grooves, compressed to %.2f' % P['ins_gasket'][1], 0.1)
    for sx, nm_ in ((-1, 'L'), (1, 'R')):
        pad = box(sx * 37 - 3, sx * 37 + 3, P['ch_y0'] - P['pack_stop'][0] - P['pack_stop'][2], P['ch_y0'] - P['pack_stop'][0], ZB_IN + 1.0, bz + 8.0)
        add('Pad_pack_stop_foam_%s' % nm_, 'hardware', pad, (0.08, 0.08, 0.08))
        mat('Pad_pack_stop_foam_%s' % nm_, 'EVA / PORON 1.0 mm on the printed stop rib, 0.8 at rest (light preload on the wrap over cell %s)' % ('1' if sx < 0 else '4'), 0.2)
    for s_ in sites:
        if s_['kind'] == 'lid' and s_.get('anchor') == 'roof':
            w_ = cyl(3.75, 0.7, V(s_['p'].x, YB - 0.7, s_['p'].z), V(0, 1, 0)).cut(cyl(1.6, 3, V(s_['p'].x, YB - 2, s_['p'].z), V(0, 1, 0)))
            add('Washer_foam_' + s_['name'], 'hardware', w_, (0.08, 0.08, 0.08))
            mat('Washer_foam_' + s_['name'], 'closed-cell neoprene washer ID 3.2 / OD 7.5, 1.0 compressed to 0.7 (review S2)', 0.2)
    c_ = cyl(P['w_grille_d'] / 2, 0.3, V(P['woof_cx'], P['woof_cy'], -0.3))
    add('Cloth_woofer_grille_acoustic', 'grille', c_, (0.05, 0.05, 0.05))
    mat('Cloth_woofer_grille_acoustic', 'black acoustic grille cloth (buy-list row 4), 0.3 mm, between the floor and the woofer grille', 0.4)
    build_damping()
