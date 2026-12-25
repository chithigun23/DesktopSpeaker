"""Routes the board: builds the job list for route.cpp, runs several seeds side by side, writes routes.json. route.py [iterations] [seconds] [seeds]"""
import json, math, re, shutil, subprocess, sys, tempfile
from pathlib import Path
from shapely.geometry import Point, Polygon
import spec
from geom import HERE, keeps, pads
warm = "warm" in sys.argv; drop = next((a[5:] for a in sys.argv if a.startswith("drop=")), ""); sys.argv = [a for a in sys.argv if a != "warm" and not a.startswith("drop=")]   # warm: go on from the last result. drop=REGEX: route these nets anew
it, secs, seeds = (sys.argv[1:] + ["60", "50", "1"][len(sys.argv) - 1:])[:3]
cu = json.load(open(HERE / "copper.json")); P = pads(); tmp = Path(tempfile.gettempdir()) / "ds2route"; tmp.mkdir(exist_ok=True)
exe = tmp / "route.exe"; G = .05; WD = [.15, .2, .3, .5, .8]; VD, VH = .45, .3
if not exe.exists() or exe.stat().st_mtime < (HERE / "route.cpp").stat().st_mtime:
    subprocess.run(["g++", "-O3", "-march=native", "-static", "-o", str(exe), str(HERE / "route.cpp")], check=True)
circ = lambda x, y, r, n=16: [(x + r * math.cos(2 * math.pi * i / n) / math.cos(math.pi / n), y + r * math.sin(2 * math.pi * i / n) / math.cos(math.pi / n)) for i in range(n)]
poly = lambda q: f"{len(q)} " + " ".join(f"{x:.4f} {y:.4f}" for x, y in q)
real = lambda n: bool(n) and "unconnected-" not in n
nets = sorted({p["net"] for p in P if real(p["net"])}); nid = {n: i for i, n in enumerate(nets)}
lay = lambda l: (1 if "F" in l else 0) | (2 if "B" in l else 0)
L = [f"B {spec.W} {spec.H}"]


def wide(p):
    """extra room round a pad, on top of the normal spacing: debug contacts 0.5 mm (Tag-Connect), crystal and converter inputs"""
    return .37 if p["ref"] == "J4" else .3 if re.search(r"HSE_", p["net"]) and p["ref"] != "U7" else .35 if re.search(r"U9-VIN|ADC_[LR]$", p["net"]) and p["ref"] != "U9" else .15 if p["ref"] == "U9" and p["n"] in ("13", "14") else .2 if "ILIM" in p["net"] and p["ref"] != "U3" else 0


for p in P:
    if p["npth"]:
        L.append(f"I -2 3 {.18 if p['ref'] == 'SW1' else .075} {poly(circ(p['x'], p['y'], max(p['d']) / 2))}")
    for o in p["poly"]:
        if not p["npth"]:
            L.append(f"I {nid.get(p['net'], -2)} {lay(p['l'])} {wide(p)} {poly(o)}")
            if not p["d"][0]:
                L.append(f"S {poly(o)}")
    if p["d"][0]:
        L.append(f"O {p['x']} {p['y']} {max(p['d']) / 2 + (.2 if p['ref'] == 'J4' else 0)}")
for x, y in spec.HOLES:
    L.append(f"I -2 3 0 {poly(circ(x, y, 3.2))}")
for k in keeps():
    if k["tracks"] and lay(k["l"]):
        L.append(f"I -2 {lay(k['l'])} 0 {poly(k['poly'])}")
for k in keeps():
    if k["vias"] and not k["tracks"]:
        L.append(f"S {poly(k['poly'])}")
for k in cu.get("necks", []):
    L.append(f"I {nid[k['net']]} {lay(k['l'])} 0 {poly(k['poly'])}")
for v in cu["vias"]:
    L += [f"I {nid[v['net']]} 3 0 {poly(circ(*v['c'], v['d'] / 2))}", f"O {v['c'][0]} {v['c'][1]} {v['h'] / 2}"]
for z in cu["zones"]:
    if z["net"] != "GND" and z["l"] in "FB":
        L.append(f"Z {lay(z['l'])} {nid[z['net']]} {25 if 'SW' in z['net'] and 'SWITCHED' not in z['net'] or 'OUT' in z['net'] else 14 if z['l'] == 'F' or z['net'] == 'SYS' else 8} {poly(z['poly'])}")
    if z["l"] == "I2" and z["net"] == "SYS":
        L.append(f"N 0 {poly(list(Polygon(z['poly']).buffer(.3).exterior.coords)[:-1])}")
for z in cu["zones"]:
    if z["l"] == "I2" and z["net"] not in ("GND", "SYS"):
        L.append(f"S {poly(z['poly'])}")      # hand-drawn links on the inner layer: no vias in them
for x0, y0, x1, y1 in ((20, 13, 76, 33), (20, 52, 30, 62), (42.4, 63.2, 53, 72), (44, 76.5, 50, 84.5)):
    L.append(f"N 1 {poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])}")

# ---- pads joined by areas count as one
X = [dict(net=p["net"], l=lay(p["l"]), g=Polygon(o), o=o, sm=not p["d"][0], ref=f"{p['ref']}.{p['n']}") for p in P if real(p["net"]) and not p["npth"] for o in p["poly"]]
X += [dict(net=v["net"], l=3, g=Polygon(circ(*v["c"], v["d"] / 2)), o=circ(*v["c"], v["d"] / 2), sm=False, ref="via") for v in cu["vias"]]
par = list(range(len(X)))


def root(i):
    while par[i] != i:
        i = par[i]
    return i


by = {}
for i, x in enumerate(X):
    by.setdefault(x["net"], []).append(i)
for n, v in by.items():
    for a in v:
        for b in v:
            if a < b and X[a]["l"] & X[b]["l"] and X[a]["g"].intersects(X[b]["g"]):
                par[root(a)] = root(b)
    for z in cu["zones"]:
        if z["net"] == n and n != "GND":
            q = Polygon(z["poly"]); h = [i for i in v if (X[i]["l"] & lay(z["l"]) if z["l"] in "FB" else X[i]["l"] == 3) and q.contains(X[i]["g"].centroid)]
            for i in h[1:]:
                par[root(i)] = root(h[0])

CLOCK = r"/(MCU/)?I2S|/USB_D|HSE_"; ANA = r"/Headphones/(BUF|FIN|BIN|BB|DAC|HP_|HPN|FBN)|C13[57]-Pad1|/Aux_in/(VREF|JACK)|C7[24]-Pad1|U9-VIN|U4-FB|U5-FB|K[12]-Pad|ILIM|U3-PROG|/NTC|BATP"
W3 = r"^\+3V3$|^\+5V$"; W2 = r"^\+3V3A$|^[+-]4V5$|D3-K|/HP_[LR]$"
W1 = r"ADC_5V|/BAT$|REGN|SW[12]?\)|OUT_|BST|BTST|GVDD|AVDD|VR_DIG|VCAP|PD_3V3|LDO|V33IN|U13-C|CAP[PM]|VNEG|D(7|10)-A|K[12]-Pad|HPN|SHIELD|FUSED|SWITCHED|SDRV|DRAIN|Q1-D|PD_OUT"
jobs = []; J = []
for n, v in by.items():
    if n == "GND":
        good = {root(i) for i in v if not X[i]["sm"]}
        for i in v:
            if root(i) in good:
                L.append(f"G {poly(X[i]['o'])}")
            else:
                for k in range(2 if X[i]["g"].area > 1.2 or X[i]["ref"].split(".")[0] in ("C14", "C20", "C11", "C30", "C45", "C37", "C128", "C130") else 1):
                    J.append(n); jobs.append(f"J GND:{X[i]['ref']}#{k} {nid[n]} 3 3 1 0 1 1 1 1 {X[i]['l']} {poly(X[i]['o'])}")
        continue
    g = {}
    for i in v:
        g.setdefault(root(i), []).append(i)
    if len(g) < 2:
        continue
    w = 3 if re.search(W3, n) else 3 if re.search(W2, n) else 2 if re.search(W1, n) else 1
    c = 1 if re.search(CLOCK, n) else 2 if re.search(ANA, n) else 0
    pr = 1 if "HSE" in n else 2 if re.search(r"BST|BTST|U[45]-|VCAP|U3-|GVDD|AVDD|VR_DIG|SDRV", n) else 5 if c == 1 else 6 if c == 2 else 8 if w >= 3 else 10
    J.append(n); jobs.append(f"J {n.replace(' ', '_')} {nid[n]} {pr} {w} 0 {c} 0 {1.3 if c == 2 else 1.08} {len(g)} " + " ".join(f"{len(q)} " + " ".join(f"{X[i]['l']} {poly(X[i]['o'])}" for i in q) for q in g.values()))
seen = {}
for i, j in enumerate(jobs):                                        # some pads share a number: give every job its own name, or a warm start mixes them up
    q = j.split(" ", 2); k = seen[q[1]] = seen.get(q[1], 0) + 1
    if k > 1:
        jobs[i] = f"J {q[1]}~{k} {q[2]}"
(tmp / "in.txt").write_text("\n".join(L + jobs)); print(len(jobs), "jobs", sum(j.startswith("J GND") for j in jobs), "of them ground vias")
if warm and drop:
    W_, on = [], True
    for l in (tmp / "warm.txt").read_text().splitlines():
        on = not re.search(drop, l[2:]) if l[0] == "N" else on
        W_ += [l] if on else []
    (tmp / "warm.txt").write_text("\n".join(W_))
runs = [subprocess.Popen([str(exe), str(tmp / "in.txt"), it, str(s), secs, str(max(2, 7 // int(seeds)))] + ([str(tmp / "warm.txt")] if warm else []), stdout=open(tmp / f"o{s}.txt", "w"), stderr=open(tmp / f"e{s}.txt", "w")) for s in range(1, int(seeds) + 1)]
best = None
for s, r in enumerate(runs, 1):
    r.wait(); e = (tmp / f"e{s}.txt").read_text().splitlines(); sc = int(e[-1].split()[-1]); o = (tmp / f"o{s}.txt").read_text().splitlines()
    ln = sum(int(l.split(" ", 4)[3]) for l in o if l[0] == "T") * G; nv = sum(l[0] == "V" for l in o); print("seed", s, "|", " / ".join(e[:-1]), "|", e[-1], f"| {ln:.0f} mm {nv} vias")
    if best is None or (sc, ln + nv) < best[0]:
        best = ((sc, ln + nv), o, s)
(tmp / "warm.txt").write_text("\n".join(l if l[0] in "NX" else " ".join(l.split()[:1] + l.split()[2:]) for l in best[1] if l[0] != "X"))
shutil.copy(tmp / f"in.txt.s{best[2]}.hist", tmp / "warm.txt.hist")
T, V = [], []
for l in best[1]:
    q = l.split()
    if q[0] == "N":
        continue
    if q[0] == "X":
        print("problem:", " ".join(q[1:]))
    elif q[0] == "V":
        V.append(dict(net=J[int(q[1])], c=[round(int(q[2]) * G, 3), round(int(q[3]) * G, 3)], d=VD, h=VH))
    else:
        a = list(map(int, q[4:])); pt = [(a[i], a[i + 1]) for i in range(0, len(a), 3)]; k = a[2::3]
        if len(pt) < 2:
            continue
        w = [min(k[i], k[i + 1]) for i in range(len(pt) - 1)]          # width of every step
        while True:                                                     # no short wide pieces
            i, ch = 0, False
            while i < len(w):
                j = i
                while j < len(w) and w[j] == w[i]:
                    j += 1
                nb = [w[t] for t in (i - 1, j) if 0 <= t < len(w)]
                if (j - i) * G < .8 and nb and min(nb) < w[i] and w[i] > 0:
                    w[i:j] = [max([x for x in nb if x < w[i]])] * (j - i); ch = True
                i = j
            if not ch:
                break
        i = 0
        while i < len(w):
            d = (pt[i + 1][0] - pt[i][0], pt[i + 1][1] - pt[i][1]); j = i
            while j < len(w) and w[j] == w[i] and (pt[j + 1][0] - pt[j][0], pt[j + 1][1] - pt[j][1]) == d:
                j += 1
            T.append(dict(net=J[int(q[1])], l="FB"[int(q[2])], w=WD[w[i]], a=[round(c * G, 3) for c in pt[i]], b=[round(c * G, 3) for c in pt[j]])); i = j
json.dump(dict(tracks=T, vias=V), open(HERE / "routes.json", "w")); print(len(T), "tracks", len(V), "vias")
