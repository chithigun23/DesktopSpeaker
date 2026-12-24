"""Finds sharp copper spikes the way KiCad's sliver test does (it gives no position). sliver.py dump.json [layer]"""
import json, math, sys
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
import geom
D = json.load(open(sys.argv[1])); L = sys.argv[2] if len(sys.argv) > 2 else "F"
nets = {z["net"] for z in D["zones"] if z["l"] == L}
for net in sorted(nets):
    G = [Polygon(z["poly"], z["holes"]).buffer(0) for z in D["zones"] if z["l"] == L and z["net"] == net]
    G += [LineString([t["a"], t["b"]]).buffer(t["w"] / 2) for t in D["tracks"] if t["l"] == L and t["net"] == net] + [Point(v["c"]).buffer(v["d"] / 2) for v in D["vias"] if v["net"] == net]
    G += [Polygon(p["poly"][0]).buffer(0) for p in geom.pads() if p["net"] == net and (p["l"] == L or p["d"][0]) and p["poly"]]
    U = unary_union(G)
    for g in getattr(U, "geoms", [U]):
        for r in [g.exterior, *g.interiors]:
            q = [p for i, p in enumerate(r.coords[:-1]) if math.dist(p, r.coords[i - 1 if i else -2]) > .0005]
            for i, b in enumerate(q):
                a, c = q[i - 1], q[(i + 1) % len(q)]; u, v = (a[0] - b[0], a[1] - b[1]), (c[0] - b[0], c[1] - b[1]); m, n = math.hypot(*u), math.hypot(*v)
                if min(m, n) > .15 and (an := math.degrees(math.acos(max(-1, min(1, (u[0] * v[0] + u[1] * v[1]) / m / n))))) < 25:
                    print(net, [round(x, 3) for x in b], f"{an:.1f} deg, sides {m:.2f} {n:.2f}", "spike" if g.buffer(1e-4).contains(Point(b[0] + (u[0] / m + v[0] / n) * .02, b[1] + (u[1] / m + v[1] / n) * .02)) else "notch")
