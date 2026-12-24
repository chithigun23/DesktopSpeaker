"""Where different nets still share copper in routes.json. hot.py [out.png x0 y0 x1 y1]"""
import json, sys
from collections import Counter
from shapely import STRtree
from shapely.geometry import LineString, Point, Polygon
from geom import HERE, pads
rt = json.load(open(HERE / "routes.json")); cu = json.load(open(HERE / "copper.json")); X = []
for t in rt["tracks"]:
    X.append((t["net"], t["l"], LineString([t["a"], t["b"]]).buffer(t["w"] / 2)))
for v in rt["vias"] + cu["vias"]:
    X += [(v["net"], l, Point(v["c"]).buffer(v["d"] / 2)) for l in "FB"]
for p in pads():
    X += [(p["net"] or p["ref"] + p["n"], l, Polygon(o)) for o in p["poly"] for l in p["l"]]
T = STRtree([x[2] for x in X]); C = Counter(); S = []
a, b = T.query([x[2] for x in X], "dwithin", .128)
for i, j in zip(a, b):
    if i < j and X[i][1] == X[j][1] and X[i][0] != X[j][0]:
        c = X[i][2].centroid if X[i][2].area < X[j][2].area else X[j][2].centroid; q = X[i][2].buffer(.08).intersection(X[j][2].buffer(.08)).centroid; c = q if not q.is_empty else c
        S.append((round(c.x, 1), round(c.y, 1), X[i][1], *sorted((X[i][0], X[j][0])))); C[(int(c.x // 4 * 4), int(c.y // 4 * 4))] += 1
for s in sorted(set(S))[:120]:
    print(*s)
print("clashes", len(S), "by 4 mm square:", C.most_common(12))
if len(sys.argv) > 2:
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Polygon as MP
    x0, y0, x1, y1 = map(float, sys.argv[2:6]); k = 15 / max(x1 - x0, y1 - y0); fig, ax = plt.subplots(figsize=((x1 - x0) * k, (y1 - y0) * k), dpi=100)
    for z in cu["zones"]:
        if z["net"] != "GND" and z["l"] in "FB":
            ax.add_patch(MP(z["poly"], fc="#f9c" if z["l"] == "F" else "#acf", alpha=.35, ec="none"))
    for p in pads():
        for o in p["poly"]:
            ax.add_patch(MP(o, fc="#bbb", ec="k", lw=.3))
    for n, l, g in X[:len(rt["tracks"])]:
        ax.add_patch(MP(list(g.exterior.coords), fc="#c22" if l == "F" else "#25c", alpha=.6, ec="none"))
    for v in rt["vias"] + cu["vias"]:
        ax.add_patch(plt.Circle(v["c"], v["d"] / 2, fc="#3a3" if v["net"] == "GND" else "#fa0", ec="k", lw=.3))
    for p in pads():
        if x0 < p["x"] < x1 and y0 < p["y"] < y1:
            ax.text(p["x"], p["y"], p["net"].split("/")[-1].replace("Net-", "")[:9], fontsize=6, ha="center", va="center")
    for s in S:
        ax.plot(s[0], s[1], "yx", ms=9, mew=2)
    ax.set_xlim(x0, x1); ax.set_ylim(y1, y0); ax.set_aspect("equal"); fig.tight_layout(); fig.savefig(sys.argv[1])
