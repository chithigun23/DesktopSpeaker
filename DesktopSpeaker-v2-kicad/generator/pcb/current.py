"""Current check: solves the real copper (areas, tracks, pads, vias) of each power net for its worst-case current.
current.py dump.json : prints drop, loss, busiest via and the tightest place, with the IPC-2221 rise there."""
import json, math, sys
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve
from shapely import contains_xy
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
from geom import pads
D = json.load(open(sys.argv[1])); P = pads(); RHO = 1.72e-5 * 1.16   # ohm mm at about 60 C
TH = dict(F=.035, I2=.0152, B=.035, I1=.0152); RV = RHO * 1.6 / (math.pi * .3 * .02)   # 0.3 mm via, 20 um plating
# net: amps, from pads, to pads (share)
C = [("/Battery/PACK", 6, "J301.1 J301.2 J301.5", "F301.1"), ("/Battery/FUSED", 6, "F301.2", "J302.3 J302.6"), ("/Battery/SWITCHED", 6, "J302.2 J302.5", "Q301.1 Q301.2 Q301.3"),
     ("Net-(Q301-D)", 6, "Q301.5", "Q302.5"), ("/BAT", 6, "Q302.1 Q302.2 Q302.3", "U201.22 U201.23"), ("SYS", 3, "U201.25", "U901.3 U901.4 U901.21 U901.22"), ("SYS", 3, "U201.25", "U902.3 U902.4 U902.21 U902.22"),
     ("SYS", 6, "U201.25", "U901.3 U901.4 U901.21 U901.22 U902.3 U902.4 U902.21 U902.22"), ("SYS", 1, "U201.25", "U401.3"), ("Net-(U201-SW1)", 5, "U201", "L201"), ("Net-(U201-SW2)", 5, "U201", "L201"), ("Net-(U201-PMID)", 3, "U201", "C205 C206 C207"),
     ("/PD_OUT", 3, "U101", "U201"), ("Net-(D103-K)", 3, "J101", "U101"), ("+3V3", 1.5, "L401", "C406 C407 C408"), ("+3V3", .5, "L401", "U601"), ("+5V", 1, "L402", "C414 C415"), ("+5V", .3, "L402", "U403")]
C += [(f"Net-(U901-OUT_{s})", 3, "U901", f"L90{i}") for s, i in (("A+", 1), ("A-", 2), ("B+", 3), ("B-", 4))] + [("Net-(U902-OUT_A+)", 4, "U902", "L905"), ("Net-(U902-OUT_B+)", 4, "U902", "L906")]
C += [("Net-(J901-Pin_1)", 3, "L901", "J901"), ("Net-(J901-Pin_2)", 3, "L902", "J901"), ("Net-(J902-Pin_1)", 3, "L903", "J902"), ("Net-(J902-Pin_2)", 3, "L904", "J902"), ("Net-(J903-Pin_1)", 4, "L905", "J903"), ("Net-(J903-Pin_3)", 4, "L906", "J903")]
only = sys.argv[2:]


def pick(net, s):
    w = s.split(); return [p for p in P if p["net"] == net and (p["ref"] in w or f"{p['ref']}.{p['n']}" in w)]


for net, amps, a, b in C:
    if only and not any(o in net for o in only):
        continue
    A, B = pick(net, a), pick(net, b)
    if not A or not B:
        print("??", net, a, b, len(A), len(B)); continue
    layers = {}
    for l in TH:
        g = [Polygon(z["poly"], z["holes"]).buffer(0) for z in D["zones"] if z["net"] == net and z["l"] == l] + [LineString([t["a"], t["b"]]).buffer(t["w"] / 2) for t in D["tracks"] if t["net"] == net and t["l"] == l and t["a"] != t["b"]]
        g += [Polygon(o) for p in P if p["net"] == net and l in p["l"] + ("I1I2" if p["d"][0] else "") for o in p["poly"]] + [Point(v["c"]).buffer(v["d"] / 2) for v in D["vias"] if v["net"] == net]
        if g:
            layers[l] = unary_union(g)
    bx = unary_union(list(layers.values())).bounds; h = .05 if (bx[2] - bx[0]) * (bx[3] - bx[1]) < 500 else .1
    nx, ny = int((bx[2] - bx[0]) / h) + 2, int((bx[3] - bx[1]) / h) + 2; X, Y = np.meshgrid(bx[0] + h * (np.arange(nx) + .5), bx[1] + h * (np.arange(ny) + .5)); idx = {}; n = 0; I, J, G = [], [], []
    for l, g in layers.items():
        m = contains_xy(g, X, Y); q = -np.ones(m.shape, int); q[m] = np.arange(n, n + m.sum()); n += m.sum(); idx[l] = q; s = TH[l] / RHO
        for u, w in ((q[:, :-1], q[:, 1:]), (q[:-1], q[1:])):
            k = (u >= 0) & (w >= 0); I.append(u[k]); J.append(w[k]); G.append(np.full(k.sum(), s))
    at = lambda x, y: (min(ny - 1, max(0, int((y - bx[1]) / h))), min(nx - 1, max(0, int((x - bx[0]) / h)))); LL = [l for l in ("F", "I1", "I2", "B") if l in idx]; vv = []
    for v in [dict(c=v["c"], r=RV) for v in D["vias"] if v["net"] == net] + [dict(c=[p["x"], p["y"]], r=1e-5) for p in P if p["net"] == net and p["d"][0]]:
        c = at(*v["c"]); nd = [idx[l][c] for l in LL if idx[l][c] >= 0]
        for u, w in zip(nd, nd[1:]):
            I.append([u]); J.append([w]); G.append([1 / v["r"]]); vv.append((u, w, 1 / v["r"], v["c"], v["r"] == RV))
    I, J, G = map(np.concatenate, (I, J, G))
    s_nodes = np.array(sorted({k for p in A for l in LL if l in p["l"] for o in p["poly"] for k in idx[l][contains_xy(Polygon(o), X, Y)] if k >= 0})); t_nodes = np.array(sorted({k for p in B for l in LL if l in p["l"] for o in p["poly"] for k in idx[l][contains_xy(Polygon(o), X, Y)] if k >= 0}))
    big = 1e5; I = np.concatenate([I, np.full(len(s_nodes), n), np.full(len(t_nodes), n + 1)]); J = np.concatenate([J, s_nodes, t_nodes]); G = np.concatenate([G, np.full(len(s_nodes) + len(t_nodes), big)]); N = n + 2
    diag = np.full(N, 1e-9); np.add.at(diag, I, G); np.add.at(diag, J, G); diag[n + 1] += 1e9; M = coo_matrix((np.concatenate([-G, -G, diag]), (np.concatenate([I, J, np.arange(N)]), np.concatenate([J, I, np.arange(N)]))), shape=(N, N)).tocsc()
    rhs = np.zeros(N); rhs[n] = amps; V = spsolve(M, rhs); drop = V[n] - V[n + 1]
    if drop > 5:
        print(f"{net:24s} {a} to {b}: NOT CONNECTED"); continue
    # current density in A/mm, averaged over about 0.5 mm, away from the pads themselves
    worst = (0,); pb = unary_union([Polygon(o) for p in A + B for o in p["poly"]]).buffer(.3)
    for l, q in idx.items():
        E = np.where(q >= 0, V[np.maximum(q, 0)], np.nan); s = TH[l] / RHO; jx = np.nan_to_num((E[:, :-1] - E[:, 1:]) * s / h); jy = np.nan_to_num((E[:-1] - E[1:]) * s / h); j = np.zeros(q.shape); j[:, :-1] += jx ** 2; j[:-1] += jy ** 2; j = np.sqrt(j); j[(q < 0) | contains_xy(pb, X, Y)] = 0
        c = np.unravel_index(np.argmax(j), j.shape)
        if j[c] / TH[l] > worst[0]:
            worst = (j[c] / TH[l], l, X[c], Y[c], j[c])
    iv = max(((abs(V[u] - V[w]) * g, c) for u, w, g, c, r in vv if r), default=(0, None))
    print(f"{net:24s} {amps:>4} A  {a[:16]:16s} > {b[:18]:18s} {drop / amps * 1000:6.2f} mohm {drop * 1000:6.1f} mV {drop * amps:5.2f} W | peak {worst[4] if len(worst) > 1 else 0:5.2f} A/mm on {worst[1] if len(worst) > 1 else '-'} at {worst[2] if len(worst) > 1 else 0:.1f},{worst[3] if len(worst) > 1 else 0:.1f} | busiest via {iv[0]:.2f} A {iv[1]}")
