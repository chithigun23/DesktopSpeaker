"""Pads on the board: geometry from parts.json turned to their place in placement.json. python geom.py out.png x0 y0 x1 y1 : map with net names"""
import json, math, sys
from pathlib import Path
import spec
HERE = Path(__file__).resolve().parent
parts = json.load(open(HERE / "parts.json")); place = json.load(open(HERE / "placement.json"))
C, S = (1, 0, -1, 0), (0, 1, 0, -1)


def tf(ref):
    x, y, a = place[ref]; c, s = C[int(a) // 90 % 4], S[int(a) // 90 % 4]
    return lambda u, v: (round(x + u * c + v * s, 4), round(y - u * s + v * c, 4))


def box(ref):
    f = tf(ref); b = parts[ref]["box"]; p, q = f(b[0], b[1]), f(b[2], b[3])
    return min(p[0], q[0]), min(p[1], q[1]), max(p[0], q[0]), max(p[1], q[1])


def pads():
    """every pad and hole: ref, number, net, layers, centre, polygons, drill"""
    out = []
    for r, v in parts.items():
        f = tf(r)
        for g in v["geo"]:
            x, y = f(g["x"], g["y"])
            d = g["d"] if int(place[r][2]) % 180 == 0 else g["d"][::-1]
            out.append(dict(ref=r, n=g["n"], net=g["net"], l=g["l"], x=x, y=y, poly=[[f(*q) for q in o] for o in g["poly"]], d=d, npth=g["npth"]))
    for i, (x, y) in enumerate(spec.FID):
        out.append(dict(ref=f"FID{i + 1}", n="1", net="", l="F", x=x, y=y, poly=[[(x + 1.05 * math.cos(k * math.pi / 8), y + 1.05 * math.sin(k * math.pi / 8)) for k in range(16)]], d=[0, 0], npth=False))
    return out


def keeps():
    return [dict(ref=r, l=k["l"], tracks=k["tracks"], vias=k["vias"], pour=k["pour"], poly=[tf(r)(*q) for q in o]) for r, v in parts.items() for k in v["keep"] for o in k["poly"]] + [dict(ref="", **k) for k in spec.KEEPOUT]


if __name__ == "__main__":
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Polygon, Rectangle
    x0, y0, x1, y1 = map(float, sys.argv[2:6]); k = 15 / max(x1 - x0, y1 - y0)
    fig, ax = plt.subplots(figsize=((x1 - x0) * k, (y1 - y0) * k), dpi=100)
    names = sorted({p["net"] for p in pads()}); col = {n: plt.cm.tab20(i * 7 % 20) for i, n in enumerate(names)}
    if (HERE / "copper.json").exists():
        for z in json.load(open(HERE / "copper.json"))["zones"]:
            if z["l"] == "F" and z["net"] != "GND":
                ax.add_patch(Polygon(z["poly"], fc=col[z["net"]], alpha=.3, ec="k", lw=.5))
    for r in parts:
        b = box(r)
        if b[2] > x0 and b[0] < x1 and b[3] > y0 and b[1] < y1:
            ax.add_patch(Rectangle(b[:2], b[2] - b[0], b[3] - b[1], fc="none", ec="#999", lw=.6)); ax.text((b[0] + b[2]) / 2, (b[1] + b[3]) / 2, r, fontsize=8, color="#888", ha="center", va="center", clip_on=True)
    for p in pads():
        for o in p["poly"]:
            ax.add_patch(Polygon(o, fc="#ddd" if p["net"] == "GND" else col[p["net"]], ec="k", lw=.3))
        if x0 < p["x"] < x1 and y0 < p["y"] < y1 and p["net"] != "GND":
            ax.text(p["x"], p["y"], p["net"].split("/")[-1].replace("Net-", "")[:12], fontsize=6, ha="center", va="center", clip_on=True)
    ax.set_xlim(x0, x1); ax.set_ylim(y1, y0); ax.set_aspect("equal"); ax.grid(alpha=.3); ax.set_xticks(range(int(x0), int(x1) + 1, 2)); ax.set_yticks(range(int(y0), int(y1) + 1, 2)); fig.tight_layout(); fig.savefig(sys.argv[1])
