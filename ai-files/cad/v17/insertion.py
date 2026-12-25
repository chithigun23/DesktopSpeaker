"""Moves every part along its assembly path in small steps and looks for collisions with what is already there.
Works on fine meshes (0.03 mm) with exact solid booleans (manifold3d). Also checks that a screwdriver reaches every screw.
Foam seals are left out, they are meant to be squeezed. Loose wires are not modelled. Writes out/insertion.json"""
import json, math, os, sys, time
import numpy as np
import manifold3d as m3
import params as P, model as M, store

LIMIT = 0.5
OUT = os.path.join(P.HERE, 'out')
FALLBACK = []

def solid(name, shape):
    vs, ts = shape.tessellate(.03, .2)
    v = np.array([q.toTuple() for q in vs]); t = np.array(ts)
    _, first, inv = np.unique(np.round(v, 4), axis=0, return_index=True, return_inverse=True)
    t = inv.reshape(-1)[t]; t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]
    m = m3.Manifold(m3.Mesh(vert_properties=v[first].astype(np.float32), tri_verts=t.astype(np.uint32)))
    want = sum(s.Volume() for s in shape.Solids())
    if m.status() == m3.Error.NoError and abs(m.volume() - want) < .02 * want + .5:
        return m
    FALLBACK.append(name)                        # the closed outer hull is larger than the part, so this is on the safe side
    return m3.Manifold.hull_points(v.astype(np.float32))

def steps(a):                                    # distances from far to seated
    out = [0.0]
    while out[-1] < a:
        out.append(out[-1] + (.5 if out[-1] < 14.99 else 1.5))
    return out[::-1]

def run(label, moving, static, path):
    worst = (0.0, None); n = 0
    for tag, T in path:
        q = moving.transform(T) if T is not None else moving
        v = (q ^ static).volume(); n += 1
        if v > worst[0]:
            worst = (v, tag)
    r = dict(step=label, positions=n, worst_mm3=round(worst[0], 3), at=worst[1], ok=worst[0] <= LIMIT)
    print('  %-62s %4d positions  worst %.3f mm3 %s' % (label, n, worst[0], '' if r['ok'] else '<<< COLLISION at %s' % worst[1]), flush=True)
    return r

def shift(d, a):
    return [('%.1f mm out' % s, np.array([[1, 0, 0, d[0] * s], [0, 1, 0, d[1] * s], [0, 0, 1, d[2] * s]], float)) for s in steps(a)]

def hatch_path():
    """tongues in first at an angle, then swing up"""
    out = []; y0, z0 = M.OPEN[2], 1.9                  # turns on the edge of the slots
    def T(ang, back):
        c, s = math.cos(ang), math.sin(ang)       # rear end down
        dy, dz = back * c, -back * s
        return np.array([[1, 0, 0, 0], [0, c, s, y0 - c * y0 - s * z0 + dy], [0, -s, c, z0 + s * y0 - c * z0 + dz]], float)
    a = math.radians(14)
    for b in np.arange(10, -.01, -.5):
        out.append(('14 deg, %.1f mm back' % b, T(a, b)))
    for g in np.arange(14, -.01, -.5):
        out.append(('%.1f deg' % g, T(math.radians(g), 0)))
    return out

if __name__ == '__main__':
    t = time.time(); p, screws = store.get()
    if 'hatch' in sys.argv:                       # quick look at the hatch alone
        a, b, c = (solid(n, p[n].shape) for n in ('Hatch', 'Base', 'Foot_4_TPU')); f = m3.Manifold.batch_boolean([b, c, solid('Foot_2_TPU', p['Foot_2_TPU'].shape), solid('Pack', p['Pack_4S1P'].shape)], m3.OpType.Add)
        for tag, T in hatch_path():
            v = (a.transform(T) ^ f).volume(); print(tag, round(v, 2)) if v > .01 else None
        sys.exit()
    mesh = {n: solid(n, q.shape) for n, q in p.items() if not n.startswith('Seal')}
    print('meshes', round(time.time() - t, 1), 's, hull used for', FALLBACK, flush=True)
    U = lambda f: m3.Manifold.batch_boolean([mesh[n] for n in mesh if f(n)], m3.OpType.Add)
    G = lambda *g: (lambda n: p[n].group in g)
    res = []
    base = ('base',)
    res.append(run('1 woofer down into the base', U(G('woofer')), U(G(*base)), shift((0, 0, 1), 65)))
    s = ('base', 'woofer', 'woofer_screws')
    res.append(run('2 pack up into its bay from below', U(G('pack')), U(G(*s)), shift((0, 0, -1), 60)))
    s += ('pack',)
    res.append(run('3 hatch: tongues in at 14 degrees, then swing shut', U(G('hatch')), U(G(*s)), hatch_path()))
    s += ('hatch', 'hatch_screws')
    res.append(run('4 roof down onto the woofer chamber', U(G('roof')), U(G(*s)), shift((0, 0, 1), 60)))
    s += ('roof', 'roof_screws', 'gland')
    res.append(run('5 board down onto the roof', U(G('board')), U(G(*s)), shift((0, 0, 1), 60)))
    s += ('board', 'board_screws')
    front = lambda n: n.startswith(('Plug_J6', 'Plug_J7', 'Plug_J8')); side = lambda n: n.startswith('Plug_J2'); top = lambda n: n.startswith(('Plug_J3', 'Plug_J12', 'Plug_J13')); bends = lambda n: n.startswith('Bend')
    nob = lambda n: G(*s)(n)
    res.append(run('6a speaker cable plugs pushed in from the front', U(front), U(nob), shift((0, -1, 0), 15)))
    res.append(run('6b battery plug pushed in from the side', U(side), U(nob), shift((1, 0, 0), 15)))
    res.append(run('6c rocker, expansion and microphone plugs pushed in from above', U(top), U(nob), shift((0, 0, 1), 15)))
    s += ('cables',)
    res.append(run('7 shell down over everything (with rocker, light pipe)', U(G('shell')), U(G(*s)), shift((0, 0, 1), 90)))
    s += ('shell', 'shell_screws')
    res.append(run('8a side connector plate from the left', U(G('plate_side')), U(G(*s)), shift((-1, 0, 0), 25)))
    res.append(run('8b rear connector plate with button pusher from behind', U(G('plate_rear')), U(G(*s)), shift((0, 1, 0), 25)))
    s += ('plate_side', 'plate_rear', 'plate_screws')
    res.append(run('9 front drivers from the front', U(G('drivers')), U(G(*s)), shift((0, -1, 0), 60)))
    s += ('drivers', 'driver_screws')
    res.append(run('10a grille from the front', U(G('grille')), U(G(*s)), shift((0, -1, 0), 15)))
    res.append(run('10b knob from above', U(G('knob')), U(lambda n: G(*s)(n) and not (n.startswith('BP_Open') and '_x87_y15' in n)), shift((0, 0, 1), 20)))
    s += ('grille', 'knob', 'feet')
    res.append(run('Service: hatch off the finished speaker', U(G('hatch')), U(lambda n: G(*s)(n) and p[n].group not in ('hatch', 'hatch_screws')), hatch_path()))
    res.append(run('Service: pack out of the finished speaker (lead unplugged)', U(G('pack')), U(lambda n: G(*s)(n) and p[n].group not in ('pack', 'hatch', 'hatch_screws')), shift((0, 0, -1), 60)))
    big = solid('largest pack', M.pack(P.PACK_MAX))
    res.append(run('Largest pack, 45.5 x 80 x 45.5, up into the bay', big, U(G('base', 'woofer', 'woofer_screws', 'gland')), shift((0, 0, -1), 60)))
    # the test itself must be able to fail: shell pushed 1.5 mm sideways hits the 6.35 mm socket
    ctrl = run('Control (must collide): shell 1.5 mm too far left to right', U(G('shell')).translate((1.5, 0, 0)), U(lambda n: G('base', 'board', 'roof')(n)), shift((0, 0, 1), 60))
    # screwdriver access
    print('screwdriver access', flush=True)
    order = ['woofer', 'pack', 'hatch', 'roof', 'gland', 'board', 'cables', 'shell', 'plates', 'drivers', 'grille']
    has = dict(mic=('shell',), woofer=('base', 'woofer', 'feet'), hatch=('base', 'woofer', 'pack', 'hatch', 'feet'), roof=('base', 'woofer', 'pack', 'hatch', 'roof'), board=('base', 'woofer', 'pack', 'hatch', 'roof', 'gland', 'board'),
               shell=('base', 'woofer', 'woofer_screws', 'hatch', 'hatch_screws', 'shell', 'feet'), plates=('base', 'shell', 'board', 'plate_side', 'plate_rear', 'cables'), drivers=('base', 'shell', 'board', 'plate_side', 'plate_rear', 'cables', 'drivers'))
    acc = []; cache = {}
    for n, q, d, L, kind, stage in screws:
        if stage not in cache:
            cache[stage] = U(G(*has[stage]))
        r = 4.5 if kind == 'm5' else 3.0; h = 5.0 if kind == 'm5' else 0.0 if kind == 'csk' else 1.8
        c = m3.Manifold.cylinder(90, r, r, 48); dv = -np.array(d, float); z = np.array([0, 0, 1.0]); 
        if abs(dv[2]) > .9: R = np.eye(3) if dv[2] > 0 else np.diag([1, -1, -1.0])
        elif abs(dv[1]) > .9: R = np.array([[1, 0, 0], [0, 0, np.sign(dv[1])], [0, -np.sign(dv[1]), 0]], float)
        else: R = np.array([[0, 0, np.sign(dv[0])], [0, 1, 0], [-np.sign(dv[0]), 0, 0]], float)
        o = np.array(q, float) + dv * (h + .05)
        v = (c.transform(np.hstack([R, o.reshape(3, 1)])) ^ cache[stage]).volume(); acc.append(dict(screw=n, mm3=round(v, 2), ok=v <= LIMIT))
    bad = [a for a in acc if not a['ok']]; print('  %d of %d screws reachable with a straight 6 mm driver (9 mm for M5)' % (len(acc) - len(bad), len(acc)), bad)
    json.dump(dict(moves=res, control=ctrl, hull_used=FALLBACK, access=acc), open(os.path.join(OUT, 'insertion.json'), 'w'), indent=1); print('time', round(time.time() - t, 1))
