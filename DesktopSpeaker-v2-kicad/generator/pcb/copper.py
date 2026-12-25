"""Power copper: areas and vias drawn by hand. Writes copper.json for the router and the board file.
F, B outer layers (1 oz), I1 ground, I2 ground with a SYS area (0.5 oz)."""
import json
from shapely.geometry import LineString
import spec
from fix_footprints import EPVIAS
from geom import HERE, pads
W, H = spec.W, spec.H
Z, V, K = [], [], []
VB = "Net-(D3-K)"       # VBUS from the USB socket


def zone(l, net, *p, prio=10, clr=.2, name="", solid=True, thin=.15):
    Z.append(dict(l=l, net=net, poly=[list(q) for q in p], prio=prio, clr=clr, min=thin, name=name or f"{net} {l}", solid=solid))


def via(net, *p, d=.6, h=.3):
    for x, y in p:
        V.append(dict(net=net, c=[round(x, 3), round(y, 3)], d=d, h=h))


def line(l, net, w, *p, **k):
    """a hand-drawn track, as a narrow area"""
    zone(l, net, *list(LineString(p).buffer(w / 2, cap_style=2, join_style=2).exterior.coords)[:-1], **k)


grid = lambda x0, y0, nx, ny, dx, dy: [(x0 + i * dx, y0 + j * dy) for i in range(nx) for j in range(ny)]
m = lambda c, *p: [(2 * c - x, y) for x, y in p]

# ---- battery path: 6 A, so 3.5 mm wide where it can be, and doubled on the bottom where it can not
PK, FU, SWD = "/Battery/PACK", "/Battery/FUSED", "/Battery/SWITCHED"
zone("F", PK, (7.7, 10.5), (10.4, 10.5), (15.0, 14.0), (15.0, 23.25), (11.5, 23.25), (11.5, 17.6), (10.4, 15.8), (7.7, 15.7))
zone("F", FU, (10.9, 25.95), (15.6, 25.95), (15.6, 32.0), (10.9, 32.0)); zone("F", FU, (4.5, 40.9), (10.15, 40.9), (10.15, 44.0), (9.25, 44.2), (9.25, 46.2), (4.1, 46.2), (4.1, 44.0), (4.5, 43.6), name="rocker plug")
# the rocker plug allows no copper under itself on top, so its feed passes on the bottom
zone("B", FU, (10.8, 28.9), (15.7, 28.9), (15.7, 32.2), (10.4, 37.5), (10.4, 46.3), (4.0, 46.3), (4.0, 37.0), (10.8, 30.7)); via(FU, *grid(11.35, 29.5, 5, 3, .95, .95), *grid(4.55, 44.5, 6, 2, .87, 1.0))
zone("F", SWD, (10.55, 40.9), (16.0, 40.9), (16.0, 44.2), (15.5, 44.7), (12.4, 44.7), (11.8, 45.2), (11.8, 47.2), (10.2, 47.25), (10.2, 51.9), (8.95, 51.9), (8.95, 46.6), (9.5, 46.4), (9.5, 44.5), (10.55, 44.2))
zone("F", "GND", (7.7, 18.5), (11.2, 17.9), (11.2, 24.3), (7.7, 23.7), prio=13, name="GND battery plug"); via("GND", *grid(10.8, 18.3, 1, 8, 0, .8))
zone("F", "Net-(Q1-D)", (12.15, 45.2), (17.9, 45.2), (17.9, 47.9), (12.15, 47.9))
zone("F", "/BAT", (18.35, 46.0), (19.9, 46.0), (19.9, 50.3), (16.6, 50.3), (16.6, 48.6), (18.35, 48.4), name="/BAT at Q2")
zone("F", "/BAT", (24.3, 41.6), (25.0, 40.1), (28.6, 40.1), (28.9, 42.05), (31.0, 42.1), (32.1, 42.6), (32.1, 47), (31.5, 47.2), (31.5, 52), (30.95, 52.6), (30.95, 54), (30.4, 54.5), (30.4, 55.4), (29.6, 55.4), (29.55, 47.2), (28.6, 44.9), (24.3, 44.8))
# past the charger's SYS capacitors on the bottom
zone("B", "/BAT", (24.4, 42.0), (30.8, 42.0), (32.3, 44), (32.3, 47.2), (31.4, 52), (31.2, 54.2), (29.85, 54.2), (29.4, 47.6), (27.6, 46.5), (20.2, 50.4), (16.6, 50.4), (16.6, 48.6), (18.6, 48.4), (18.6, 46.0), (20.2, 46.0))
via("/BAT", *grid(27.0, 42.4, 3, 3, .85, .9), *grid(30.15, 45.0, 3, 2, .8, .9), (30.3, 52.35), (30.3, 53.05), (30.3, 53.75), *grid(17.0, 49.0, 4, 2, .82, .85), (19.5, 48.15), (18.7, 48.15))

# ---- charger
zone("F", "SYS", (22.85, 45), (28.4, 45.2), (29.3, 47.3), (29.3, 52.45), (28.4, 52.6), (28.4, 55.1), (28.6, 55.3), (28.6, 55.9), (29.85, 55.95), (29.85, 56.22), (28.6, 56.22), (27.9, 55.95), (26.35, 55.95), (26.35, 47.7), (24.9, 47.7), (24.9, 52.5), (22.85, 52.5), name="SYS charger", prio=12)
via("SYS", *grid(25.1, 45.75, 5, 2, .8, .9)); via("SYS", (26.85, 51.6), (26.85, 52.4), (26.85, 53.2), (26.85, 54.0), (26.85, 54.8), (26.85, 55.6))
zone("F", "Net-(U3-SW2)", (20.7, 53.5), (26.15, 53.5), (26.15, 56.15), (27.85, 56.15), (28.55, 56.42), (29.85, 56.42), (29.85, 56.68), (28.65, 56.68), (28.6, 56.9), (20.7, 56.9))
zone("F", "Net-(U3-SW1)", (20.7, 57.1), (28.6, 57.1), (28.65, 57.32), (29.85, 57.32), (29.85, 57.58), (28.3, 57.62), (27.4, 58.2), (27.4, 60.5), (20.7, 60.5))
zone("F", "Net-(U3-PMID)", (27.6, 58.2), (28.4, 57.78), (29.8, 57.78), (29.8, 58.02), (29.55, 58.6), (29.55, 59.2), (29.05, 59.4), (29.05, 61.4), (29.25, 61.6), (29.25, 68.6), (27.7, 68.6), (27.7, 60.6), (28.5, 60.2), (28.5, 59.4), (27.6, 59.3), prio=11)
zone("F", "/PD_OUT", (29.6, 58.4), (30.4, 58.4), (30.4, 59.3), (30.22, 59.5), (30.22, 61.5), (31.4, 61.5), (31.6, 61.3), (36, 61.3), (36, 62.75), (33.7, 62.85), (33.7, 66.5), (29.7, 66.5), (29.7, 66.15), (32.3, 66.1), (32.3, 63.3), (30, 63.3), (29.3, 61.6), (29.3, 59.4), (29.6, 59.2), name="PD_OUT charger")
zone("F", "/PD_OUT", (32.0, 58.2), (33.3, 58.2), (34.9, 57.7), (34.9, 58.5), (33.4, 59.3), (32.0, 59.3), name="PD_OUT sense")
zone("F", "GND", (28.8, 56.9), (30.4, 56.9), (30.4, 56.4), (31.25, 56.4), (31.25, 57.6), (30.4, 57.6), (30.4, 57.1), (28.8, 57.1), prio=13, name="GND under the charger")      # the chip's only power ground pin
via("GND", (30.4, 56.7), (30.4, 57.3), (31.0, 56.7), (31.0, 57.3), d=.5)
via("/PD_OUT", *grid(32.95, 62.4, 1, 5, 0, .85))
zone("F", "/PD_OUT", (21.2, 70.2), (26.7, 69.4), (30, 69.2), (30, 71.8), (29.95, 73.15), (27.1, 73.15), (27.0, 74.3), (25.4, 74.3), (25.4, 71.6), (24, 71.6), (21.2, 71.7), name="PD_OUT chip")
via("/PD_OUT", *grid(28.55, 69.5, 2, 3, .8, .85))
zone("B", "/PD_OUT", (27.9, 68.6), (31.4, 61.7), (34.2, 61.7), (34.2, 66.6), (31.6, 72.2), (27.9, 72.2))

# ---- USB-C power
zone("F", VB, (26.9, 74.9), (28.0, 73.3), (29.95, 73.3), (29.95, 74.5), (28.7, 74.9), (28.7, 77.05), (26.9, 77.05), name="VBUS chip")
via(VB, (28.6, 74.95), (28.6, 75.6), (28.42, 76.17))
zone("F", VB, (32.3, 74.8), (33.1, 74.8), (33.1, 75.5), (32.3, 75.5), name="VBUS chip 2")
zone("F", VB, (29.3, 78.75), (30.5, 78.75), (30.5, 82.0), (30.0, 82.4), (30.0, 83.7), (29.75, 85.1), (29.2, 85.1), (29.2, 82), (29.3, 81.2), name="VBUS socket")
via(VB, *grid(30.2, 79.0, 1, 4, 0, .8))
zone("F", VB, (32.05, 81.75), (33.35, 81.75), (33.35, 82.45), (32.65, 82.6), (32.65, 83.7), (32.4, 85.1), (31.85, 85.1), (32.05, 83.7), name="VBUS socket 2"); via(VB, (32.35, 82.1), (33.0, 82.05))
zone("F", VB, (21.8, 83.1), (24.7, 83.1), (24.7, 85.9), (21.8, 85.9), name="VBUS TVS"); via(VB, *grid(25.1, 83.4, 1, 3, 0, .8))
Z[-1]["poly"] = [[21.8, 83.1], [25.5, 83.1], [25.5, 85.4], [24.7, 85.9], [21.8, 85.9]]
zone("B", VB, (24.7, 82.7), (27.9, 78.7), (27.9, 74.4), (30.4, 74.4), (30.9, 77), (31.4, 80.4), (33.4, 80.4), (33.4, 82.5), (32.05, 82.5), (32.05, 81.55), (30.7, 81.55), (30.7, 82.4), (27.9, 82.3), (25.9, 85.6), (24.7, 85.6), prio=11)
line("F", "/USB_DM", .25, (31.4, 83.2), (31.4, 82.35), (31.6, 82.0), (31.6, 81.1), prio=14, name="USB D- top"); via("/USB_DM", (31.6, 82.0), (30.65, 85.5), d=.45); line("F", "/USB_DM", .25, (30.65, 84.4), (30.65, 85.6), prio=14, name="USB D- lower contact"); line("I2", "/USB_DM", .25, (31.6, 81.85), (31.6, 84.55), (30.54, 85.61), prio=14, name="USB D- link")      # on the bottom the CC1 track would cut it

via("Net-(U3-SW2)", (32.2, 52.6), d=.45); line("F", "Net-(U3-SW2)", .3, (32.2, 52.45), (32.2, 52.8), (32.35, 53.0), (32.35, 53.5), prio=14, name="SW2 at the boost capacitor")      # away from the battery sense line

# ---- 3.3 V and 5 V converters
zone("F", "Net-(U4-SW)", (44.8, 65.8), (50.65, 65.8), (50.65, 67.6), (46.3, 67.6), (46.25, 70.5), (45.8, 70.5), (45.8, 69.3), (45.45, 69.3), (45.45, 67.6), (44.8, 67.6))
zone("F", "SYS", (44, 72.4), (45.3, 71.8), (45.3, 71.3), (45.7, 71.3), (45.75, 73.5), (45.5, 76), (44, 76), name="SYS 3V3 in"); via("SYS", (44.4, 72.6), (44.4, 73.4))
zone("F", "SYS", (46.75, 69), (49.6, 69), (49.6, 70.5), (46.75, 70.5), name="SYS 3V3 in 2"); via("SYS", (47.1, 69.35), (47.1, 70.15))
zone("F", "+3V3", (42.2, 63), (44.8, 61.8), (50.7, 61.8), (53.9, 63), (53.9, 64.5), (51.7, 64.5), (51.7, 71.3), (50.05, 71.3), (50.05, 69.2), (50.85, 69), (50.85, 63.9), (44.8, 63.9), (43.8, 66.1), (42.2, 66.1), name="3V3 out")
zone("F", "Net-(U5-SW)", (44.65, 77.6), (46.6, 77.6), (48.1, 79.03), (49.1, 79.03), (49.1, 79.47), (47.2, 79.6), (46.8, 79.9), (46.8, 80.95), (47.76, 80.95), (47.76, 81.62), (46.6, 81.8), (46.6, 83.5), (44.65, 83.5))
zone("F", "SYS", (50.6, 76.5), (53.75, 76.5), (53.75, 78), (50.6, 78), name="SYS 5V in"); via("SYS", (53.3, 76.85), (53.3, 77.65))
zone("F", "SYS", (49.65, 79.6), (51.8, 79.6), (51.8, 81.4), (54.65, 81.4), (54.65, 83), (51.7, 83), (50.85, 82), (50.85, 80), (49.65, 79.92), name="SYS 5V in 2"); via("SYS", (54.25, 81.75), (54.25, 82.6))
zone("F", "+5V", (38.8, 74.4), (40.65, 74.4), (40.65, 77.4), (42.5, 77.4), (42.5, 83.5), (40.5, 83.5), (40.2, 81.8), (37.7, 81.8), (37.7, 80.2), (40, 80), (40, 77.2), (38.8, 76.6), name="5V out")

# ---- amplifiers
for c, stereo, n in ((61, True, "U10"), (29.5, False, "U11")):
    o = (lambda s: f"Net-({n}-OUT_{s})") if stereo else (lambda s: f"Net-(U11-OUT_{s[0]}+)")
    sysl = [(c - 13.7, 28.4), (c - 8.4, 23.35), (c - 2.0, 23.5), (c - 2.0, 24.32), (c - 4.6, 24.45), (c - 7.0, 25.2), (c - 9.6, 29.4), (c - 9.6, 32.5), (c - 13.7, 32.5)]
    vl = [(c - 12.6 + .95 * i, 29.2 - .95 * i + .85 * j) for i in range(4) for j in range(2)] + [(c - 8.1, 25.6), (c - 7.4, 24.9)]
    for flip in (False, True):
        q = (lambda p: m(c, *p)) if flip else (lambda p: p)
        if flip and not stereo:
            q_ = [(43.2, 23.4), (43.2, 27.5), (37.4, 27.5), (36.7, 25.2), (34.1, 24.45), (31.5, 24.32), (31.5, 23.5), (37.9, 23.35)]
        zone("F", "SYS", *(q_ if flip and not stereo else q(sysl)), name=f"SYS {n} {'R' if flip else 'L'}"); via("SYS", *(grid(37.55, 24.25, 4, 3, .85, .95) if flip and not stereo else q(vl)))
        s = "B" if flip else "A"
        if stereo:
            zone("F", o(s + "-"), *q([(c - 6.55, 17.5), (c - .1, 17.5), (c - .1, 19.9), (c - .53, 21.3), (c - .53, 22.4), (c - .97, 22.4), (c - 1.05, 21.2), (c - 2.7, 21), (c - 3.2, 20.1), (c - 6.55, 19.7)]))
            zone("F", o(s + "+"), *q([(c - 14.1, 20), (c - 4.7, 20.1), (c - 4.5, 21.9), (c - 3.2, 22.15), (c - 2.05, 23.02), (c - 2.05, 23.28), (c - 7, 23.12), (c - 14.1, 21.9)]))
        else:
            zone("F", o(s), *q([(c - 6.6, 17.5), (c - .1, 17.5), (c - .1, 20), (c - .53, 21.3), (c - .53, 22.4), (c - .97, 22.4), (c - 1.05, 21.3), (c - 2.05, 21.5), (c - 2.05, 23.28), (c - 4.9, 23.15), (c - 4.9, 20.3), (c - 6.6, 19.7)]))
    via("GND", *[(c + x, 24.4 + y) for x, y in EPVIAS], d=.5)

# ---- speaker plugs
LP, LN, RP, RN, WP, WN = "Net-(J6-Pin_3)", "Net-(J6-Pin_1)", "Net-(J7-Pin_3)", "Net-(J7-Pin_1)", "Net-(J8-Pin_4)", "Net-(J8-Pin_1)"
zone("F", WP, (24.55, 7.7), (28.2, 7.7), (28.2, 12.6), (29.0, 13.3), (29.0, 15.35), (22.9, 15.35), (22.9, 13.4), (24.95, 12.6))
zone("F", WN, (30.55, 7.7), (34.0, 7.7), (34.0, 12.6), (36.1, 13.4), (36.1, 15.35), (30.0, 15.35), (30.0, 13.3), (30.8, 12.6))
zone("F", LP, (49.7, 7.7), (53.4, 7.7), (53.4, 15.6), (53.1, 17.85), (46.9, 17.85), (46.9, 15.9), (49.7, 15.0))
zone("F", LN, (53.8, 7.7), (57.2, 7.7), (57.2, 10.5), (58.15, 10.7), (58.15, 13.1), (60.35, 13.4), (60.35, 15.35), (54.05, 15.35), (53.8, 13))
# right: plus and minus change places, minus goes under plus
zone("F", RP, (69.1, 17.85), (75.1, 17.85), (75.1, 15.9), (72.2, 15.1), (72.2, 11.4), (68.6, 11.4), (68.3, 11.1), (68.3, 7.7), (64.9, 7.7), (64.9, 12.9), (67.7, 13.2), (68.0, 13.6), (68.5, 16.0))
zone("F", RN, (61.65, 16.25), (61.65, 13.2), (63.0, 12.8), (63.0, 10.7), (64.55, 10.7), (64.55, 13.2), (67.45, 13.5), (67.45, 16.25)); via(RN, *grid(62.4, 15.85, 6, 1, .85, 0))
zone("F", RN, (68.9, 7.7), (72.2, 7.7), (72.2, 11.02), (68.9, 11.02), name="RN plug"); via(RN, *grid(69.25, 10.66, 4, 1, .85, 0))
zone("B", RN, (61.9, 15.2), (66.0, 14.6), (68.4, 10.3), (72.3, 10.3), (72.3, 11.3), (70.6, 13.2), (69.2, 16.4), (61.9, 16.4))

# ---- inner SYS area, then ground everywhere
zone("I2", "SYS", (16.4, 22.6), (74.4, 22.6), (74.4, 31.4), (30, 31.4), (30, 48), (30, 58.4), (55.3, 58.4), (55.3, 84), (43.4, 84), (43.4, 62), (25.6, 62), (22.4, 58), (22.4, 49), (20.8, 47.4), (16.4, 47.4), prio=5, clr=.25)
# the way from the charger to the amplifiers carries 6 A, so it is doubled on the bottom
zone("B", "SYS", (16.4, 28.7), (19.3, 25.8), (21, 25.8), (29.7, 32.2), (29.7, 41.5), (24.0, 41.5), (24.0, 44.0), (20.2, 44.0), (16.4, 40.2)); via("SYS", *grid(20.35, 42.8, 4, 2, .77, .85))
e = .5; full = [(e, e), (W - e, e), (W - e, H - e), (e, H - e)]
for l in ("F", "I1", "I2", "B"):
    zone(l, "GND", *full, prio=0, clr=.2 if l in "FB" else .16, name=f"GND {l}", solid=False, thin=.2 if l in "FB" else .16)

if __name__ == "__main__":
    from shapely.geometry import Point, Polygon, box
    P = pads(); bad = 0
    for z in Z:
        p = Polygon(z["poly"])
        if not p.is_valid:
            print("bad outline", z["name"])
    for v in V:
        c = Point(v["c"])
        for p in P:
            for o in p["poly"]:
                g = Polygon(o); d = g.distance(c)
                if p["net"] == v["net"]:
                    if p["ref"] not in ("U10", "U11") and d < v["d"] / 2 + .04 and not p["d"][0]:
                        print("via in pad", v["net"], v["c"], p["ref"], round(d, 2)); bad += 1
                elif d < v["d"] / 2 + .17:
                    print("via near pad", v["net"], v["c"], p["ref"], p["n"], p["net"], round(d, 2)); bad += 1
        if not any(z["net"] == v["net"] and z["l"] in "FB" and Polygon(z["poly"]).contains(c) for z in Z):
            print("via outside its copper", v["net"], v["c"])
    for i, a in enumerate(V):
        for b in V[i + 1:]:
            d = ((a["c"][0] - b["c"][0]) ** 2 + (a["c"][1] - b["c"][1]) ** 2) ** .5
            if d < (.56 if a["net"] == b["net"] else .78):
                print("vias close", a, b)
    # pads of copper nets that lie outside every area of their net
    zn = {z["net"] for z in Z} - {"GND"}
    for p in P:
        if p["net"] in zn and not any(z["net"] == p["net"] and z["l"] in p["l"] and Polygon(z["poly"]).contains(Point(p["x"], p["y"])) for z in Z):
            print("not on an area:", p["net"], p["ref"], p["n"])
    # areas of different nets that run over each other's pads
    for z in Z:
        if z["net"] != "GND" and z["l"] != "I2":
            q = Polygon(z["poly"]); n = {p["ref"] + "." + p["n"] for p in P if p["net"] not in (z["net"], "GND") and z["l"] in p["l"] and any(q.intersection(Polygon(o)).area > .02 for o in p["poly"])}
            if n:
                print("runs over", z["name"], sorted(n))
    # narrow places at chip pins where nothing else may cut in: net, layer, box, extra room
    N = []
    for net, l, bx, ex in (("SYS", "F", (26.3, 55, 30, 56.3), .07), ("Net-(U3-SW2)", "F", (26.3, 56.3, 30, 57), .05), ("Net-(U3-SW1)", "F", (27, 57, 30, 57.7), .05), ("Net-(U3-PMID)", "F", (28, 57.7, 29.9, 58.1), .05),
                           (VB, "B", (28.0, 76.3, 30.8, 79.0), 0), ("/BAT", "F", (29.4, 52.2, 31, 55.5), -.06), ("/PD_OUT", "F", (29.5, 58.3, 33.3, 60.3), -.06)):
        for z in Z:
            if z["net"] == net and z["l"] == l:
                q = Polygon(z["poly"]).intersection(box(*bx))
                if q.area > .05:
                    N.append(dict(net=net, l=l, poly=[list(c) for c in q.buffer(ex, join_style=2).exterior.coords][:-1] if ex else [list(c) for c in q.exterior.coords][:-1]))
    for net, bx in (("Net-(U3-SW2)", (20, 53, 26.2, 57)), ("Net-(U3-SW1)", (20, 57, 27, 61)), ("Net-(U10-OUT_B+)", (66.5, 19, 76, 24)), ("Net-(U10-OUT_A+)", (46, 19, 55.5, 24)), ("Net-(U4-SW)", (44, 65, 51, 67.3)), ("Net-(U5-SW)", (44, 77, 46.5, 84)), ("Net-(U11-OUT_A+)", (22.5, 17, 24.5, 23)), ("Net-(U11-OUT_B+)", (34.5, 17, 36.5, 23))):
        for z in Z:
            if z["net"] == net and z["l"] == "F":      # no other line within 0.45 mm of big switching areas
                N.append(dict(net=net, l="F", poly=[list(c) for c in Polygon(z["poly"]).intersection(box(*bx)).buffer(.3, join_style=2).exterior.coords][:-1]))
    N += [dict(net="GND", l="F", poly=z["poly"]) for z in Z if z["name"] == "GND under the charger"]
    import geom
    x, y, _ = geom.place["Y1"]; N.append(dict(net="GND", l="B", poly=[[x - 2.2, y - 2.5], [x + 2.2, y - 2.5], [x + 2.2, y + 2.5], [x - 2.2, y + 2.5]]))        # nothing under the crystal
    x, y, a = geom.place["U9"]; assert a == 270
    N.append(dict(net="GND", l="F", poly=[[x + .9, y + 1.58], [x + 2.3, y + 1.58], [x + 2.3, y + 1.95], [x + .9, y + 1.95]]))        # clocks stay away from the aux converter's inputs
    K.append(dict(l="F", name="under L2", poly=[[44.9, 63.95], [50.6, 63.95], [50.6, 65.75], [44.9, 65.75]]))
    N.append(dict(net="Net-(U3-SW2)", l="FB", poly=[[32.2, 52.75], [33.15, 52.75], [33.15, 53.9], [32.2, 53.9]]))      # keeps the thermistor line off the boost capacitor
    json.dump(dict(zones=Z, vias=V, keeps=K, necks=N), open(HERE / "copper.json", "w")); print(len(Z), "areas", len(V), "vias", bad, "problems")
