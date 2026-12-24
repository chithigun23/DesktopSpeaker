"""Draws the finished board's copper from board.py dump. view.py dump.json out.png layer x0 y0 x1 y1 [x0 y0 x1 y1 ...]"""
import json, sys
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.path import Path
from matplotlib.patches import PathPatch, Circle, Polygon
from geom import pads
D = json.load(open(sys.argv[1])); L = sys.argv[3]; B = list(map(float, sys.argv[4:])); B = [B[i:i + 4] for i in range(0, len(B), 4)]
fig, ax = plt.subplots(1, len(B), figsize=(13 * len(B), 13), squeeze=False)
nets = sorted({z["net"] for z in D["zones"]} | {t["net"] for t in D["tracks"]}); col = {n: ("#cfcfcf" if n == "GND" else plt.cm.tab20(hash(n) % 20)) for n in nets}
for a, (x0, y0, x1, y1) in zip(ax[0], B):
    fs = 90 / max(x1 - x0, 8) + 3
    for z in D["zones"]:
        if z["l"] == L:
            v, c = [], []
            for r in [z["poly"]] + z["holes"]:
                v += r + [r[0]]; c += [Path.MOVETO] + [Path.LINETO] * (len(r) - 1) + [Path.CLOSEPOLY]
            a.add_patch(PathPatch(Path(v, c), fc=col[z["net"]], ec="k", lw=.3, alpha=.8))
    px = 72 * 11 / (x1 - x0)
    for t in D["tracks"]:
        if t["l"] == L:
            a.plot(*zip(t["a"], t["b"]), color=col[t["net"]], lw=t["w"] * px, solid_capstyle="round", alpha=.7)
    for p in pads():
        if (L in p["l"] or p["d"][0]) and x0 - 3 < p["x"] < x1 + 3 and y0 - 3 < p["y"] < y1 + 3:
            for g in p["poly"]:
                a.add_patch(Polygon(g, fill=False, ec="r", lw=1))
            if x0 < p["x"] < x1 and y0 < p["y"] < y1:
                a.text(p["x"], p["y"], f"{p['ref']}.{p['n']}\n{p['net'][-10:]}", fontsize=fs * .7, ha="center", va="center")
    for q in D["vias"]:
        a.add_patch(Circle(q["c"], q["d"] / 2, fc=col.get(q["net"], "w"), ec="b", lw=.6)); a.add_patch(Circle(q["c"], q["h"] / 2, fc="w", ec="b", lw=.4))
    a.set_xlim(x0, x1); a.set_ylim(y1, y0); a.set_aspect("equal")
plt.tight_layout(); plt.savefig(sys.argv[2], dpi=70)
