"""Quick picture of a placement: show.py out.png"""
import json, sys
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle
import spec
p = json.load(open("parts.json")); q = json.load(open("placement.json"))
f, a = plt.subplots(figsize=(20, 18.2)); a.add_patch(Rectangle((0, 0), spec.W, spec.H, fill=False, lw=2))
for x, y in spec.HOLES:
    a.add_patch(Circle((x, y), 1.6, color="k")); a.add_patch(Circle((x, y), spec.HOLE_KEEP, fill=False))
col = {"R": "#ffd27f", "C": "#9fd0ff", "L": "#c0a0ff", "U": "#90e090", "Q": "#ff9f9f", "D": "#ff9f9f", "J": "#dddddd"}
for r, (x, y, d) in q.items():
    b = p[r]["box"]; c, s = [(1, 0), (0, 1), (-1, 0), (0, -1)][int(d // 90)]
    t = lambda u, v: (x + u * c + v * s, y - u * s + v * c)
    (x0, y0), (x1, y1) = t(b[0], b[1]), t(b[2], b[3]); X, Y, w, h = min(x0, x1), min(y0, y1), abs(x1 - x0), abs(y1 - y0)
    a.add_patch(Rectangle((X, Y), w, h, fc=col.get(r[0], "#eeeeee"), ec="k", lw=.5, alpha=.8)); a.text(X + w / 2, Y + h / 2, r, ha="center", va="center", fontsize=6.5 if w * h < 8 else 10, rotation=90 if h > w * 1.3 else 0)
    for n, u, v, _ in p[r]["pads"]:
        a.plot(*t(u, v), "r." if n != "1" else "b.", ms=2.5)
a.set_xlim(-8, spec.W + 10); a.set_ylim(spec.H + 3, -3); a.set_aspect("equal"); f.tight_layout(); f.savefig(sys.argv[1], dpi=78)
