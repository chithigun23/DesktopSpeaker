"""Runs the placement optimiser with several seeds, keeps the best. place.py [seconds] [keep]  (keep: start from placement.json, small moves only)"""
import json, re, subprocess, sys, tempfile
from pathlib import Path
import spec
HERE = Path(__file__).resolve().parent
secs, keep = sys.argv[1] if len(sys.argv) > 1 else "40", "keep" in sys.argv
p = json.load(open(HERE / "parts.json")); tmp = Path(tempfile.gettempdir()) / "ds2place"; tmp.mkdir(exist_ok=True)
exe = tmp / "place.exe"
if not exe.exists() or exe.stat().st_mtime < (HERE / "place.cpp").stat().st_mtime:
    subprocess.run(["g++", "-O3", "-march=native", "-static", "-o", str(exe), str(HERE / "place.cpp")], check=True)
only = next((a[5:] for a in sys.argv if a.startswith("only=")), "")      # only=REGEX: place just these parts, the rest stay
old = json.load(open(HERE / "placement.json")) if keep or only else {}
nets = sorted({t[3] for v in p.values() for t in v["pads"] if t[3]}); nid = {n: i for i, n in enumerate(nets)}
L = [f"B {spec.W} {spec.H}"] + [f"K {x-spec.HOLE_KEEP} {y-spec.HOLE_KEEP} {x+spec.HOLE_KEEP} {y+spec.HOLE_KEEP}" for x, y in spec.HOLES] + [f"K {' '.join(map(str, k))}" for k in spec.KEEP]
for n, i in nid.items():
    L.append(f"W {i} {0 if n in spec.RAILS else spec.NETW.get(n, 1)}")
idx, first = {}, {}
for i, (r, v) in enumerate(p.items()):
    idx[r] = i
    fx = spec.FIXED.get(r) or (old.get(r) if only and not re.fullmatch(only, r) else None); x, y, a = fx or ((keep or not only) and old.get(r)) or (-999, -999, 0)
    R = (-50, -50, 200, 200) if fx else spec.REGION[r]
    gap = spec.GAP.get(r, spec.SMALL if len(v["pads"]) <= 2 else .5)
    L.append(f"P {r} {int(bool(fx))} {x} {y} {int(a) // 90} {gap} {' '.join(map(str, v['box']))} {' '.join(map(str, R))} {len(v['pads'])} " + " ".join(f"{t[1]} {t[2]} {nid.get(t[3], -1)}" for t in v["pads"]))
    for j, t in enumerate(v["pads"]):
        first.setdefault((r, t[0]), j)
for a, b, w in spec.NEAR:
    (ra, pa), (rb, pb) = a.split("."), b.split(".")
    L.append(f"N {idx[ra]} {first[ra, pa]} {idx[rb]} {first[rb, pb]} {w}")
(tmp / "in.txt").write_text("\n".join(L))
runs = [subprocess.Popen([str(exe), str(tmp / "in.txt"), str(s), secs, next((a[2:] for a in sys.argv if a.startswith("t=")), "6" if keep else "40")], stdout=subprocess.PIPE, text=True) for s in range(1, 7)]
best = None
for q in runs:
    o = q.communicate()[0].splitlines(); s = o[0].split(); print(" ".join(s[:5]), s[5:][:14])
    c = float(s[1]) * 60 + float(s[2]) + float(s[3])
    if best is None or c < best[0]:
        best = (c, o[1:], s)
json.dump({l.split()[0]: [float(l.split()[1]), float(l.split()[2]), int(l.split()[3])] for l in best[1]}, open(HERE / "placement.json", "w"), indent=0)
print("kept", best[2][:4])
