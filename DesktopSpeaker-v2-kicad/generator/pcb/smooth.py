"""Cleans up the router's tracks: straighter runs, long 45 degree corners, no short jogs, then wider tracks wherever there is room.
Reads and writes routes.json. The router's in.txt gives the obstacles. smooth.py [passes]"""
import json, math, re, sys, tempfile
from collections import defaultdict
from pathlib import Path
import shapely
from shapely import STRtree
from shapely.geometry import LineString, Polygon
import spec
from geom import HERE, pads
CLR, G = .132, .05
P = pads(); real = lambda n: bool(n) and "unconnected-" not in n
nets = sorted({p["net"] for p in P if real(p["net"])}); nid = {n: i for i, n in enumerate(nets)}
SRC = (HERE / "route.py").read_text(encoding="utf-8"); ns = {}
exec("\n".join(l for l in SRC.splitlines() if re.match(r"CLOCK =|W3 =|W1 =", l)), ns)
CLOCK, ANA, W3, W2, W1 = (ns[k] for k in ("CLOCK", "ANA", "W3", "W2", "W1"))
st = {0: [], 1: []}; zs = {0: [], 1: []}; nob = []
for l in (Path(tempfile.gettempdir()) / "ds2route/in.txt").read_text().splitlines():
    q = l.split()
    if q[0] not in "IZN":
        continue
    a = q[4:] if q[0] == "I" else q[4:] if q[0] == "Z" else q[2:]
    n = int(a[0]); pts = [(float(a[1 + 2 * i]), float(a[2 + 2 * i])) for i in range(n)]
    if q[0] == "I":
        for y in (0, 1):
            if int(q[2]) & (1 << y):
                st[y].append((int(q[1]), float(q[3]), Polygon(pts)))
    elif q[0] == "Z":
        for y in (0, 1):
            if int(q[1]) & (1 << y):
                zs[y].append((int(q[2]), float(q[3]), Polygon(pts)))
    elif q[1] == "0":
        nob.append(Polygon(pts))
tree = {y: STRtree([s[2] for s in st[y]]) for y in st}
D = json.load(open(HERE / "routes.json"))
V = [(nid[v["net"]], *v["c"], v["d"] / 2) for v in D["vias"]]
key = lambda p: (round(p[0] / G), round(p[1] / G)); xy = lambda k: (round(k[0] * G, 3), round(k[1] * G, 3))


def segdist(a, b, c, d):
    """distance between two segments"""
    def pd(p, a, b):
        dx, dy = b[0] - a[0], b[1] - a[1]; L = dx * dx + dy * dy; t = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L)) if L else 0
        return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)
    o = lambda p, q, r: (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    if o(a, b, c) * o(a, b, d) < 0 and o(c, d, a) * o(c, d, b) < 0:
        return 0
    return min(pd(a, c, d), pd(b, c, d), pd(c, a, b), pd(d, a, b))


class Hash:
    """moving copper: tracks and vias in 1.5 mm squares"""
    S = 1.5

    def __init__(s):
        s.b = defaultdict(set); s.o = {}; s.n = 0

    def cells(s, a, b, r):
        x0, x1 = sorted((a[0], b[0])); y0, y1 = sorted((a[1], b[1]))
        return [(i, j) for i in range(int((x0 - r) // s.S), int((x1 + r) // s.S) + 1) for j in range(int((y0 - r) // s.S), int((y1 + r) // s.S) + 1)]

    def add(s, net, a, b, r):
        s.n += 1; s.o[s.n] = (net, a, b, r)
        for c in s.cells(a, b, r):
            s.b[c].add(s.n)
        return s.n

    def rm(s, i):
        net, a, b, r = s.o.pop(i)
        for c in s.cells(a, b, r):
            s.b[c].discard(i)

    def clear(s, net, a, b, r, clr):
        seen = set()
        for c in s.cells(a, b, r + clr + .02):
            for i in s.b[c]:
                if i not in seen:
                    seen.add(i); n, p, q, w = s.o[i]
                    if n != net and segdist(a, b, p, q) < r + w + clr - 1e-6:
                        return False
        return True


hs = {0: Hash(), 1: Hash()}
for n, x, y, r in V:
    for l in hs:
        hs[l].add(n, (x, y), (x, y), r)


def clear(l, net, a, b, w, clr=CLR):
    r = w / 2; e = r + .35
    if min(a[0], b[0], a[1], b[1]) < e or max(a[0], b[0]) > spec.W - e or max(a[1], b[1]) > spec.H - e:
        return False
    if not hs[l].clear(net, a, b, r, clr):
        return False
    g = LineString([a, b]) if a != b else shapely.Point(a)
    for i in tree[l].query(g, "dwithin", r + clr + .52):
        n, ex, poly = st[l][i]
        if n != net and g.distance(poly) < r + clr + ex - 1e-6:
            return False
    return True


# ---- chains: runs between pads, vias and branches
seg = defaultdict(list)
for t in D["tracks"]:
    if t["a"] != t["b"]:
        seg[nid[t["net"]], "FB".index(t["l"])].append((key(t["a"]), key(t["b"]), t["w"]))
own = {y: defaultdict(list) for y in (0, 1)}
for p in P:
    for o in p["poly"]:
        for y in (0, 1):
            if "FB"[y] in p["l"] and real(p["net"]):
                own[y][nid[p["net"]]].append((Polygon(o), min(p["d"]) if p["d"][0] else None))
vk = defaultdict(set)
for n, x, y, r in V:
    vk[n].add(key((x, y)))
sg = lambda v: (v > 0) - (v < 0)
CH = []
for (n, l), S in seg.items():
    ends = {e for s in S for e in s[:2]} | vk[n]; T = {}
    for a, b, w in S:            # cut at branches in the middle of a run
        d = (sg(b[0] - a[0]), sg(b[1] - a[1])); m = max(abs(b[0] - a[0]), abs(b[1] - a[1]))
        on = sorted({0, m} | {k for e in ends for k in (max(abs(e[0] - a[0]), abs(e[1] - a[1])),) if 0 < k < m and (a[0] + d[0] * k, a[1] + d[1] * k) == e}) if d[0] == 0 or d[1] == 0 or abs(b[0] - a[0]) == abs(b[1] - a[1]) else [0, m]
        q = [(a[0] + d[0] * k, a[1] + d[1] * k) for k in on]; q[-1] = b
        for u, v in zip(q, q[1:]):
            k = (min(u, v), max(u, v)); T[k] = max(T.get(k, 0), w)
    adj = defaultdict(list)
    for (a, b), w in T.items():
        adj[a].append((b, w)); adj[b].append((a, w))
    inpad = lambda k: any(g.intersects(shapely.Point(xy(k))) for g, _ in own[l][n])
    fix = {k for k, v in adj.items() if len(v) != 2 or k in vk[n] or inpad(k)}
    used = set()
    for s in list(fix) + list(adj):
        for b, w in adj[s]:
            if (min(s, b), max(s, b)) in used:
                continue
            pt, ws, a = [s, b], [w], s; used.add((min(s, b), max(s, b)))
            while b not in fix and b != s:
                nx = [(c, w) for c, w in adj[b] if c != a]
                if not nx or (min(b, nx[0][0]), max(b, nx[0][0])) in used:
                    break
                a, (b, w) = b, nx[0]; pt.append(b); ws.append(w); used.add((min(a, b), max(a, b)))
            CH.append(dict(n=n, l=l, p=pt, w=ws))
ang = lambda a, b: round(math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) / 45) % 8
for c in CH:
    c["h"] = [hs[c["l"]].add(c["n"], xy(a), xy(b), w / 2) for a, b, w in zip(c["p"], c["p"][1:], c["w"])]
name = {i: n for n, i in nid.items()}; cls = {i: 1 if re.search(CLOCK, n) else 2 if re.search(ANA, n) else 0 for n, i in nid.items()}
at = defaultdict(list)            # directions of the runs that meet at a fixed point


def heads():
    at.clear()
    for i, c in enumerate(CH):
        at[c["n"], c["l"], c["p"][0]].append((i, ang(c["p"][0], c["p"][1]))); at[c["n"], c["l"], c["p"][-1]].append((i, ang(c["p"][-1], c["p"][-2])))


def cost(c, i, p):
    """millimetres, plus a price for corners, short middle pieces, square joins and running through other power copper"""
    L = [math.hypot(b[0] - a[0], b[1] - a[1]) * G for a, b in zip(p, p[1:])]; d = [ang(a, b) for a, b in zip(p, p[1:])]; v = sum(L); run = [[d[0], L[0]]]
    for x, y in zip(d[1:], L[1:]):
        if x == run[-1][0]:
            run[-1][1] += y
        else:
            t = abs(x - run[-1][0]); t = min(t, 8 - t); v += .3 if t == 1 else 6; run.append([x, y])
    for k in range(1, len(run) - 1):
        same = (run[k + 1][0] - run[k - 1][0]) % 8 == 0
        v += max(0, 1.2 - run[k][1]) * 1.2 if same else max(0, 1.1 - run[k][1]) * 4      # a short middle piece makes the corner look square
    for e, q in ((p[0], d[0]), (p[-1], (d[-1] + 4) % 8)):
        o = [x for j, x in at[c["n"], c["l"], e] if j != i]
        if e not in vk[c["n"]]:
            for x in o:
                t = abs(x - q); t = min(t, 8 - t); v += {0: 5, 1: 4, 2: 2.5}.get(t, 0)
    if run[0][1] < .3 and len(run) > 1:
        v += .15
    ln = None
    for n, z, g in zs[c["l"]]:
        if n != c["n"]:
            ln = ln or LineString([xy(k) for k in p])
            if g.intersects(ln):
                v += g.intersection(ln).length * z
    if c["l"] == 1 and cls[c["n"]]:
        ln = ln or LineString([xy(k) for k in p]); v += sum(g.intersection(ln).length for g in nob) * 6
    return v


def link(a, b):
    """ways from a to b with 45 degree steps only"""
    dx, dy = b[0] - a[0], b[1] - a[1]; m = min(abs(dx), abs(dy)); M = max(abs(dx), abs(dy)); s, t = sg(dx), sg(dy); r = M - m
    sx, sy = (s, 0) if abs(dx) > abs(dy) else (0, t)
    if m == 0 or r == 0:
        return [[a, b]]
    o = [[a, (a[0] + s * m, a[1] + t * m), b], [a, (a[0] + sx * r, a[1] + sy * r), b]]
    for f in (.25, .5, .75):
        k = round(r * f)
        if 0 < k < r:
            q = (a[0] + sx * k, a[1] + sy * k); o.append([a, q, (q[0] + s * m, q[1] + t * m), b])
    k = m // 2
    if 0 < k < m:
        q = (a[0] + s * k, a[1] + t * k); o.append([a, q, (q[0] + sx * r, q[1] + sy * r), b])
    return o


def dense(c):
    """extra points along long pieces, so corners can move"""
    p, w = [c["p"][0]], []
    for a, b, k in zip(c["p"], c["p"][1:], c["w"]):
        d = (sg(b[0] - a[0]), sg(b[1] - a[1])); m = max(abs(b[0] - a[0]), abs(b[1] - a[1]))
        if m == abs(b[0] - a[0]) * abs(d[0]) or m == abs(b[1] - a[1]) * abs(d[1]):
            if d[0] == 0 or d[1] == 0 or abs(b[0] - a[0]) == abs(b[1] - a[1]):
                for x in sorted({x for q in (8, 16, 30, 60) for x in (q, m - q) if 0 < x < m}):
                    p.append((a[0] + d[0] * x, a[1] + d[1] * x)); w.append(k)
        p.append(b); w.append(k)
    return p, w


def merge(p, w):
    q, u = [p[0]], []
    for i in range(1, len(p)):
        if p[i] == q[-1]:
            continue
        if u and abs(u[-1] - w[i - 1]) < 1e-9 and ang(q[-2], q[-1]) == ang(q[-1], p[i]):
            q[-1] = p[i]
        else:
            q.append(p[i]); u.append(w[i - 1])
    return q, u


def improve(i):
    c = CH[i]; H = hs[c["l"]]; n = 0
    for _ in range(12):
        p, w = dense(c); base = cost(c, i, p); o = []
        for a in range(len(p) - 1):
            for b in range(a + 1, min(len(p), a + 16)):
                for q in link(p[a], p[b]):
                    N = p[:a] + q + p[b + 1:]
                    if len(set(N)) < len(N):
                        continue
                    v = cost(c, i, N)
                    if v < base - .05:
                        o.append((v, a, b, q))
        o.sort(key=lambda x: x[0]); ok = False
        for v, a, b, q in o[:60]:
            k = min(w[a:b])
            if all(clear(c["l"], c["n"], xy(x), xy(y), k) for x, y in zip(q, q[1:])):
                np, nw = merge(p[:a] + q + p[b + 1:], w[:a] + [k] * (len(q) - 1) + w[b:])
                for h in c["h"]:
                    H.rm(h)
                c["p"], c["w"] = np, nw; c["h"] = [H.add(c["n"], xy(x), xy(y), z / 2) for x, y, z in zip(np, np[1:], nw)]; ok = True; n += 1
                break
        if not ok:
            break
    return n


def widen():
    """as wide as there is room for, in 1 mm pieces"""
    grew = 0
    for c in sorted(CH, key=lambda c: 0 if re.search(W3, name[c["n"]]) else 1 if re.search(W2 + "|" + W1, name[c["n"]]) else 2):
        n = name[c["n"]]; H = hs[c["l"]]
        t = .25 if "USB_D" in n else .2 if cls[c["n"]] == 1 else .8 if re.search(W3, n) or n == "GND" else .6 if re.search(W2, n) else .5 if re.search(W1, n) else .25
        p, w = [c["p"][0]], []
        for a, b, k in zip(c["p"], c["p"][1:], c["w"]):
            d = (sg(b[0] - a[0]), sg(b[1] - a[1])); m = max(abs(b[0] - a[0]), abs(b[1] - a[1])); j = max(1, round(m / 16))
            for x in range(1, j):
                y = round(m * x / j); p.append((a[0] + d[0] * y, a[1] + d[1] * y)); w.append(k)
            p.append(b); w.append(k)
        for h in c["h"]:
            H.rm(h)
        u = []
        for a, b, k in zip(p, p[1:], w):
            g = LineString([xy(a), xy(b)]); lim = min([t] + [min(math.sqrt(q.minimum_rotated_rectangle.area), *[math.dist(*e) for e in zip(q.minimum_rotated_rectangle.exterior.coords[:2], q.minimum_rotated_rectangle.exterior.coords[1:3])]) for q, _ in own[c["l"]][c["n"]] if q.intersects(g)])
            u.append(next((z for z in (.8, .7, .6, .5, .4, .3, .25, .2) if k < z <= lim + .02 and clear(c["l"], c["n"], xy(a), xy(b), z, .15)), k))
        ln = [math.dist(xy(a), xy(b)) for a, b in zip(p, p[1:])]
        while True:           # no short wide pieces
            i, ch = 0, False
            while i < len(u):
                j = i
                while j < len(u) and u[j] == u[i]:
                    j += 1
                nb = [u[z] for z in (i - 1, j) if 0 <= z < len(u) and u[z] < u[i]]
                if nb and sum(ln[i:j]) < 1.2:
                    f = max(nb); o = u[i:j]; u[i:j] = [max(f, w[z]) for z in range(i, j)]; ch |= o != u[i:j]
                i = j
            if not ch:
                break
        grew += sum(l for l, a, b in zip(ln, u, w) if a > b); c["p"], c["w"] = merge(p, u)
        c["h"] = [H.add(c["n"], xy(x), xy(y), z / 2) for x, y, z in zip(c["p"], c["p"][1:], c["w"])]
    return grew


def tees():
    """a branch that leaves a run at a right angle gets a 45 degree corner. Also where a pad or via is not the reason"""
    DV = [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)]; done = 0
    for i, c in enumerate(CH):
        for end in (0, -1):
            heads(); n, l = c["n"], c["l"]; P0 = c["p"][end]; P1 = c["p"][1 if end == 0 else -2]; o = [(j, d) for j, d in at[n, l, P0] if j != i]; q = ang(P0, P1)
            if P0 in vk[n] or any(g.intersects(shapely.Point(xy(P0))) for g, _ in own[l][n]):
                continue
            dirs = {d for _, d in o}; side = [(j, d) for j, d in o if min(abs(d - q), 8 - abs(d - q)) == 2 and (d + 4) % 8 in dirs]      # only onto a run that goes straight on
            if not side or any(min(abs(d - q), 8 - abs(d - q)) < 2 for _, d in o):
                continue
            w = c["w"][end]; H = hs[l]; have = max(abs(P1[0] - P0[0]), abs(P1[1] - P0[1])); best = None
            for j, d in side:
                t = CH[j]; a, b = (t["p"][0], t["p"][1]) if t["p"][0] == P0 else (t["p"][-1], t["p"][-2]); run = max(abs(b[0] - a[0]), abs(b[1] - a[1]))
                if q % 2 or d % 2:           # both runs diagonal: the new piece is straight and spans two steps
                    ks = [k for k in range(min(have, run, 14), 2, -1)]
                else:
                    ks = [k for k in range(min(have, run, 20), 3, -1)]
                for k in ks:
                    A = (P0[0] + DV[q][0] * k, P0[1] + DV[q][1] * k); B = (P0[0] + DV[d][0] * k, P0[1] + DV[d][1] * k)
                    if clear(l, n, xy(A), xy(B), w) and (best is None or k > best[0]):
                        best = (k, A, B); break
            if best:
                k, A, B = best
                for h in c["h"]:
                    H.rm(h)
                p, u = c["p"][:], c["w"][:]
                if end:
                    p, u = p[::-1], u[::-1]
                p, u = ([B, A] + p[1:], [w] + u) if A != P1 else ([B] + p[1:], u); u[0] = min(u[0], w)
                c["p"], c["w"] = (p[::-1], u[::-1]) if end else (p, u)
                c["h"] = [H.add(n, xy(x), xy(y), z / 2) for x, y, z in zip(c["p"], c["p"][1:], c["w"])]; done += 1
    return done


if __name__ == "__main__":
    tot = lambda: (round(sum(math.dist(xy(a), xy(b)) for c in CH for a, b in zip(c["p"], c["p"][1:]))), sum(len(c["p"]) - 2 for c in CH))
    print(len(CH), "runs, mm and corners:", tot())
    for k in range(int(sys.argv[1]) if len(sys.argv) > 1 else 3):
        heads(); m = 0
        for i in sorted(range(len(CH)), key=lambda i: -len(CH[i]["p"])):
            m += improve(i)
            if m % 25 == 0:
                heads()
        print("pass", k + 1, m, "changes", tot())
        if not m:
            break
    print(round(widen()), "mm made wider"); print(tees(), "square joins cut to 45 degrees")
    T = [dict(net=name[c["n"]], l="FB"[c["l"]], w=w, a=list(xy(a)), b=list(xy(b))) for c in CH for a, b, w in zip(c["p"], c["p"][1:], c["w"])]
    json.dump(dict(tracks=T, vias=D["vias"]), open(HERE / "routes.json", "w")); print(len(T), "tracks")
