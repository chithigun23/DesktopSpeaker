"""Courtyards that touch in placement.json, and the tightest gaps"""
from geom import *
B = {r: box(r) for r in parts}; L = []
R = list(B)
for i, a in enumerate(R):
    for b in R[i + 1:]:
        A, C_ = B[a], B[b]; dx = max(A[0], C_[0]) - min(A[2], C_[2]); dy = max(A[1], C_[1]) - min(A[3], C_[3]); d = max(dx, dy)
        if d < .1:
            L.append((round(d, 2), a, b))
print("overlap:", [x for x in sorted(L) if x[0] < -.001]); print("gap under 0.1:", len(L))
for r, b in B.items():
    if (b[0] < .5 or b[1] < .5 or b[2] > spec.W - .5 or b[3] > spec.H - .5) and r not in spec.FIXED:
        print("edge", r, b)
