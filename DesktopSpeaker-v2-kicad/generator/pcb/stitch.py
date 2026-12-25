"""Extra ground vias wherever there is room, so the ground areas on all layers are tied together. Adds them to routes.json"""
import json, re, sys
from shapely import STRtree
from shapely.geometry import LineString, Point, Polygon, box
import spec
from geom import HERE, keeps, pads
PITCH = 4.0; dump = json.load(open(sys.argv[1])) if len(sys.argv) > 1 else None       # stitch.py dump.json: second pass, ties down single areas of the filled board
cu = json.load(open(HERE / "copper.json")); rt = json.load(open(HERE / "routes.json")); D, HO = .5, .3
other, smd, holes, have = [], [], [], []
for p in pads():
    for o in p["poly"]:
        g = Polygon(o)
        if p["net"] != "GND" or p["npth"]:
            other.append(g)
        elif not p["d"][0]:
            smd.append(g)
    if p["d"][0]:
        holes.append(Point(p["x"], p["y"]).buffer(max(p["d"]) / 2))
        if p["net"] == "GND":
            have.append((p["x"], p["y"]))
other += [Polygon(z["poly"]) for z in cu["zones"] if z["net"] != "GND" and z["l"] in "FB"]
other += [LineString([t["a"], t["b"]]).buffer(t["w"] / 2) for t in rt["tracks"] if t["net"] != "GND"]
if not dump:
    rt["vias"] = [v for v in rt["vias"] if not v.get("stitch")]
for v in rt["vias"] + cu["vias"]:
    c = Point(v["c"]); holes.append(c.buffer(v["h"] / 2))
    if v["net"] == "GND":
        have.append(tuple(v["c"]))
    else:
        other.append(c.buffer(v["d"] / 2))
ko = [Polygon(k["poly"]) for k in keeps() if k["vias"] or k["tracks"]] + [Point(h).buffer(3.4) for h in spec.HOLES] + [Polygon(o).buffer(.35) for p in pads() if p["ref"] == "J4" for o in p["poly"]]      # Tag-Connect: 0.51 mm round the contacts
TO, TS, TH, TK = STRtree(other), STRtree(smd), STRtree(holes), STRtree(ko)
near = lambda t, c, r: len(t.query(c, "dwithin", r)) > 0
if dump:
    new = []; r = .225
    for z in dump["zones"]:
        if z["net"] != "GND" or z["l"] not in "FB":
            continue
        g = Polygon(z["poly"], z["holes"]).buffer(0); k = [q for q in have if g.contains(Point(q))]
        if g.area < .5 or len(k) > (0 if g.area < 6 else 1):
            continue
        x0, y0, x1, y1 = g.bounds; best = None
        for i in range(int((x1 - x0) / .1) + 1):
            for j in range(int((y1 - y0) / .1) + 1):
                q = (round(x0 + i * .1, 2), round(y0 + j * .1, 2)); c = Point(q)
                if g.contains(c.buffer(r - .02)) and not near(TO, c, r + .14) and not near(TS, c, r + .03) and not near(TH, c, r + .22) and not near(TK, c, r + .1) and all((q[0] - a) ** 2 + (q[1] - b) ** 2 > .36 for a, b in new):
                    s = min([((q[0] - a) ** 2 + (q[1] - b) ** 2) ** .5 for a, b in k] or [0]) if k else -g.centroid.distance(c)
                    if best is None or s > best[0]:
                        best = (s, q)
        if best:
            new.append(best[1]); have.append(best[1])
        elif g.area > 1:
            print("no room for a via:", z["l"], round(g.area, 1), [round(c, 1) for c in g.centroid.coords[0]], "has", len(k))
    rt["vias"] += [dict(net="GND", c=list(q), d=.45, h=HO, stitch=2) for q in new]
    json.dump(rt, open(HERE / "routes.json", "w")); print(len(new), "more vias"); sys.exit()
new = []; st = .2; pts = [(round(1 + i * st, 2), round(1 + j * st, 2)) for i in range(int((spec.W - 2) / st) + 1) for j in range(int((spec.H - 2) / st) + 1)]
ok = [q for q in pts if not near(TO, Point(q), D / 2 + .2) and not near(TS, Point(q), D / 2 + .03) and not near(TH, Point(q), HO / 2 + .27) and not near(TK, Point(q), D / 2 + .1)]
# where a fast line changes layer, its return current needs a way through close by
for v in rt["vias"]:
    if re.search(r"I2S|USB_D|MIC_|SW(CLK|DIO|O)$", v["net"]):
        d = lambda q: ((q[0] - v["c"][0]) ** 2 + (q[1] - v["c"][1]) ** 2) ** .5
        if min(map(d, have)) > 1.2:
            q = min((q for q in ok if all((q[0] - a) ** 2 + (q[1] - b) ** 2 > .36 for a, b in new)), key=d)
            if d(q) < min(map(d, have)) - .4:
                have.append(q); new.append(q)
for need in (PITCH,):
    for q in ok:
        if all((q[0] - a) ** 2 + (q[1] - b) ** 2 >= need ** 2 for a, b in have):
            have.append(q); new.append(q)
rt["vias"] += [dict(net="GND", c=list(q), d=D, h=HO, stitch=1) for q in new]
json.dump(rt, open(HERE / "routes.json", "w")); print(len(new), "stitching vias,", len(ok), "possible spots")
