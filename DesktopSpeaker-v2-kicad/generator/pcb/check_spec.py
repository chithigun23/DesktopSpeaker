"""Finds fixed parts that overlap, parts without a place, and NEAR pairs that are not on the same net"""
import json
import spec
p = json.load(open("parts.json"))
print("no home:", [r for r in p if r not in spec.FIXED and r not in spec.REGION], "unknown:", [r for r in [*spec.FIXED, *spec.REGION] if r not in p])


def box(r):
    x, y, a = spec.FIXED[r]; b = p[r]["box"]; c, s = [(1, 0), (0, 1), (-1, 0), (0, -1)][int(a // 90)]
    q = [(u * c + v * s, -u * s + v * c) for u in (b[0], b[2]) for v in (b[1], b[3])]
    return x + min(t[0] for t in q), y + min(t[1] for t in q), x + max(t[0] for t in q), y + max(t[1] for t in q)


F = list(spec.FIXED); B = {r: box(r) for r in F}
for i, a in enumerate(F):
    for b in F[i + 1:]:
        A, C = B[a], B[b]; dx = min(A[2], C[2]) - max(A[0], C[0]); dy = min(A[3], C[3]) - max(A[1], C[1])
        if dx > .01 and dy > .01:
            print("overlap", a, b, round(dx, 2), round(dy, 2))
print("area used %.2f" % (sum((v["box"][2] - v["box"][0]) * (v["box"][3] - v["box"][1]) for v in p.values()) / spec.W / spec.H))
net = {(r, t[0]): t[3] for r, v in p.items() for t in v["pads"]}
for a, b, w in spec.NEAR:
    na, nb = net[tuple(a.split("."))], net[tuple(b.split("."))]
    if na != nb:
        print("different nets", a, na, b, nb)
