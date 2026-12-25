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
C = [("/Battery/PACK", 6, "J2.1 J2.2 J2.3", "F1.1"), ("/Battery/FUSED", 6, "F1.2", "J3.1 J3.2 J3.3"), ("/Battery/SWITCHED", 6, "J3.4 J3.5 J3.6", "Q1.1 Q1.2 Q1.3"),
     ("Net-(Q1-D)", 6, "Q1.5", "Q2.5"), ("/BAT", 6, "Q2.1 Q2.2 Q2.3", "U3.22 U3.23"), ("SYS", 3, "U3.25", "U10.3 U10.4 U10.21 U10.22"), ("SYS", 3, "U3.25", "U11.3 U11.4 U11.21 U11.22"),
     ("SYS", 6, "U3.25", "U10.3 U10.4 U10.21 U10.22 U11.3 U11.4 U11.21 U11.22"), ("SYS", 1, "U3.25", "U4.3"), ("Net-(U3-SW1)", 5, "U3", "L1"), ("Net-(U3-SW2)", 5, "U3", "L1"), ("Net-(U3-PMID)", 3, "U3", "C15 C16 C17"),
     ("/PD_OUT", 3, "U1", "U3"), ("Net-(D3-K)", 3, "J1", "U1"), ("+3V3", 1.5, "L2", "C40 C41 C42"), ("+3V3", .5, "L2", "U8"), ("+5V", 1, "L3", "C48 C49"), ("+5V", .3, "L3", "U6")]
C += [(f"Net-(U10-OUT_{s})", 3, "U10", f"L{i + 3}") for s, i in (("A+", 1), ("A-", 2), ("B+", 3), ("B-", 4))] + [("Net-(U11-OUT_A+)", 4, "U11", "L8"), ("Net-(U11-OUT_B+)", 4, "U11", "L9")]
C += [("Net-(J6-Pin_3)", 3, "L4", "J6"), ("Net-(J6-Pin_1)", 3, "L5", "J6"), ("Net-(J7-Pin_3)", 3, "L6", "J7"), ("Net-(J7-Pin_1)", 3, "L7", "J7"), ("Net-(J8-Pin_4)", 4, "L8", "J8"), ("Net-(J8-Pin_1)", 4, "L9", "J8")]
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
    worst = (0,); far = (0, '-', 0, 0, 0); pf = unary_union([Polygon(o) for p in A + B for o in p["poly"]]).buffer(3); pb = unary_union([Polygon(o) for p in A + B for o in p["poly"]]).buffer(.3)
    for l, q in idx.items():
        E = np.where(q >= 0, V[np.maximum(q, 0)], np.nan); s = TH[l] / RHO; jx = np.nan_to_num((E[:, :-1] - E[:, 1:]) * s / h); jy = np.nan_to_num((E[:-1] - E[1:]) * s / h); j = np.zeros(q.shape); j[:, :-1] += jx ** 2; j[:-1] += jy ** 2; j = np.sqrt(j); j[(q < 0) | contains_xy(pb, X, Y)] = 0
        c = np.unravel_index(np.argmax(j), j.shape)
        if j[c] / TH[l] > worst[0]:
            worst = (j[c] / TH[l], l, X[c], Y[c], j[c])
        j[contains_xy(pf, X, Y)] = 0; c = np.unravel_index(np.argmax(j), j.shape)          # and 3 mm or more from the pins
        if j[c] / TH[l] > far[0]:
            far = (j[c] / TH[l], l, X[c], Y[c], j[c])
    iv = max(((abs(V[u] - V[w]) * g, c) for u, w, g, c, r in vv if r), default=(0, None))
    print(f"{net:24s} {amps:>4} A  {a[:16]:16s} > {b[:18]:18s} {drop / amps * 1000:6.2f} mohm {drop * 1000:6.1f} mV {drop * amps:5.2f} W | peak {worst[4] if len(worst) > 1 else 0:5.2f} A/mm on {worst[1] if len(worst) > 1 else '-'} at {worst[2] if len(worst) > 1 else 0:.1f},{worst[3] if len(worst) > 1 else 0:.1f} | away from pins {far[4]:.2f} on {far[1]} at {far[2]:.1f},{far[3]:.1f} | busiest via {iv[0]:.2f} A {iv[1]}")
