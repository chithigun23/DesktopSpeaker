"""3D model for the web page: python model.py OUTFILE. Reads the enclosure model (ai-files/cad/v17), writes one small binary file for viewer.js.
Layout: uint32 header length, JSON list of meshes, then per mesh int16 positions (1/50 mm), int8 normals, uint32 triangles, each padded to 4 bytes."""
import collections, json, struct, sys
from pathlib import Path
import numpy as np
from vtk.util.numpy_support import vtk_to_numpy
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "cad/v17")); sys.dont_write_bytecode = True
import store, render

pad = lambda b: b + b"\0" * (-len(b) % 4)
sets = collections.OrderedDict()
for name, p in store.get()[0].items():
    if name.startswith("Bend"):
        continue                                   # bend room of the wires, not a part
    small = p.group in ("board", "mic")
    m = render.poly(p.shape, .25 if small else .12, .6 if small else .3)
    if m is None or not m.GetNumberOfCells():
        continue
    v = vtk_to_numpy(m.GetPoints().GetData()); n = vtk_to_numpy(m.GetPointData().GetNormals()); t = vtk_to_numpy(m.GetPolys().GetConnectivityArray()).reshape(-1, 3)
    sets.setdefault((p.group, tuple(round(c, 3) for c in p.col), round(p.alpha, 2)), []).append((v, n, t))
head, body, at = [], b"", 0
for (g, c, a), l in sets.items():
    base = np.cumsum([0] + [len(x[0]) for x in l[:-1]]); v = np.vstack([x[0] for x in l]); n = np.vstack([x[1] for x in l]); t = np.vstack([x[2] + b for x, b in zip(l, base)])
    b = pad(np.round(v * 50).astype("<i2").tobytes()) + pad(np.round(n * 100).astype("i1").tobytes()) + t.astype("<u4").tobytes()
    head.append(dict(g=g, c=c, a=a, o=at, v=len(v), i=len(t))); body += b; at += len(b)
h = json.dumps(head, separators=(",", ":")).encode(); h += b" " * (-(len(h) + 4) % 4 + 0)
Path(sys.argv[1]).write_bytes(struct.pack("<I", len(h)) + h + body)
s = collections.Counter()
for x in head: s[x["g"]] += x["i"]
print(len(head), "meshes", round((at + len(h)) / 1e6, 1), "MB", dict(s))
