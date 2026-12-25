"""Layout checks DRC does not make. audit.py dump.json"""
import json, math, re, sys
from collections import defaultdict
from shapely import STRtree
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
from geom import pads
D = json.load(open(sys.argv[1])); P = pads()
seg = lambda t: LineString([t["a"], t["b"]])
T = [t for t in D["tracks"] if t["a"] != t["b"]]
bad = [t for t in T if min(abs(math.degrees(math.atan2(t["b"][1] - t["a"][1], t["b"][0] - t["a"][0])) % 45), 45 - abs(math.degrees(math.atan2(t["b"][1] - t["a"][1], t["b"][0] - t["a"][0])) % 45)) > .5]
print("tracks not at 0/45/90 degrees:", len(bad))
# ---- ground islands and slivers
for l in ("F", "I1", "I2", "B"):
    n = []; v = [Point(q["c"]) for q in D["vias"] if q["net"] == "GND"] + [Point(p["x"], p["y"]) for p in P if p["net"] == "GND" and p["d"][0]]; tr = STRtree(v); thin = 0
    for z in D["zones"]:
        if z["net"] == "GND" and z["l"] == l:
            g = Polygon(z["poly"], z["holes"]).buffer(0); k = len(tr.query(g, "intersects")); n.append((k, round(g.area, 2), [round(c, 1) for c in g.representative_point().coords[0]]))
    print(f"ground on {l}: {len(n)} areas, {sum(a for _, a, _ in n):.0f} mm2; without a via: {[x for x in n if not x[0]]}; one via only: {sum(x[0] == 1 for x in n)}")
# ---- fast and quiet lines on the bottom above the SYS area of the third layer (their return path)
sys_ = unary_union([Polygon(z["poly"], z["holes"]).buffer(0) for z in D["zones"] if z["l"] == "I2" and z["net"] != "GND"]); gi2 = unary_union([Polygon(z["poly"], z["holes"]).buffer(0) for z in D["zones"] if z["l"] == "I2" and z["net"] == "GND"]); gi1 = unary_union([Polygon(z["poly"], z["holes"]).buffer(0) for z in D["zones"] if z["l"] == "I1"])
FAST = r"I2S|USB_D|HSE_"; ANA = r"USB_D|I2S|/Headphones/(BUF|FIN|BIN|BB|DAC|HP_|HPN|FBN)|/Aux_in|C7[24]-Pad1|ILIM|PROG|NTC|BATP|U[45]-FB"
over, nog = defaultdict(float), defaultdict(float)
for t in T:
    if re.search(FAST + "|" + ANA, t["net"]):
        if t["l"] == "B":
            over[t["net"]] += seg(t).intersection(sys_).length
        nog[t["net"]] += seg(t).difference((gi1 if t["l"] == "F" else gi2.union(sys_)).buffer(.02)).length
print("bottom length over SYS, mm:", {k: round(v, 1) for k, v in over.items() if v > .05})
print("no plane right under it, mm (via and hole gaps):", {k: round(v, 1) for k, v in nog.items() if v > .6})
# ---- distance of quiet nets to switching copper
sw = [(z["net"], z["l"], Polygon(z["poly"], z["holes"])) for z in D["zones"] if re.search(r"SW|OUT_", z["net"]) and "SWITCHED" not in z["net"]] + [(t["net"], t["l"], seg(t).buffer(t["w"] / 2)) for t in T if re.search(r"SW[12]?\)|BTST|BST|OUT_", t["net"])]
res = {}
for t in T:
    if re.search(ANA + "|HSE_", t["net"]):
        for n, l, g in sw:
            if l == t["l"]:
                d = g.distance(seg(t)) - t["w"] / 2
                if d < res.get((t["net"], n), (9,))[0]:
                    res[t["net"], n] = (round(d, 2), l, [round(c, 1) for c in t["a"]])
print("quiet lines under 1 mm from switching copper on the same layer:"); [print("  ", *k, v) for k, v in sorted(res.items(), key=lambda x: x[1][0]) if v[0] < 1]
# ---- clock lines side by side closer than 0.6 mm
par = defaultdict(float); C = [t for t in T if re.search(FAST, t["net"])]
for i, a in enumerate(C):
    for b in C[i + 1:]:
        if a["net"] != b["net"] and a["l"] == b["l"]:
            c = seg(a).intersection(seg(b).buffer(.6 + (a["w"] + b["w"]) / 2 - .02, cap_style=2)).length
            if c > .05:
                par[tuple(sorted((a["net"], b["net"])))] += c
print("clock/data lines under 0.6 mm apart, total mm:", {" ".join(k): round(v, 1) for k, v in sorted(par.items(), key=lambda x: -x[1]) if v > 3})
ln = defaultdict(float); vn = defaultdict(int)
for t in T:
    ln[t["net"]] += seg(t).length
for q in D["vias"]:
    vn[q["net"]] += 1
print("lengths mm / vias:", {k: (round(v), vn[k]) for k, v in ln.items() if re.search(FAST, k)})
