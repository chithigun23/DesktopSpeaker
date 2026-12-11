#!/usr/bin/env python3
"""hrfast.py JOBS.json : hr15.py with its A* inner loop replaced by the C port in hr_astar.dll (RT-16, 2026-12-11).
Grid, rules, costs, emit and stitching are hr15.py's own; only Job.astar changes."""
import sys, os, math, ctypes
import numpy as np
import shapely
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hr15 as H

LIB = ctypes.CDLL(os.path.join(HERE, 'hr_astar.dll'))
VP = ctypes.c_void_p
LIB.hr_astar.restype = ctypes.c_int
LIB.hr_astar.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_int, VP, VP, VP, VP, ctypes.c_int, VP, VP, VP, VP,
                         ctypes.c_float, ctypes.c_float, ctypes.c_float, VP, ctypes.c_int, ctypes.c_int64, ctypes.c_int,
                         ctypes.c_int32, VP, ctypes.c_int, VP]
ptr = lambda a: a.ctypes.data_as(VP)


def astar(self, S, Ts, Lix, run_mm, J):
    NX, NY = self.NX, self.NY
    G = H.G
    P = np.ascontiguousarray(np.stack([self.P[L] for L in self.layers]).astype(np.uint8))
    CF = np.ascontiguousarray(np.stack([self.CF[L] for L in self.layers]).astype(np.float32))
    TG = np.ascontiguousarray(np.stack([self.TG[L] for L in self.layers]).astype(np.uint8))
    VOK = np.ascontiguousarray(self.VOK.astype(np.uint8))
    via_cost = J.get('via_cost', 1.5); turn = J.get('turn', 0.3)
    K = [max(1, int(math.ceil(run_mm / (G * (1.41421356 if d % 2 else 1.0)) - 1e-9))) for d in range(8)]
    st = [math.sqrt(2) * G if d % 2 else G for d in range(8)]
    ci0, cj0 = -self.i0, -self.j0
    tcs = np.array([((t['c'][0] - self.X[0, 0]) / G, (t['c'][1] - self.Y[0, 0]) / G) for t in Ts], dtype=np.float32).ravel()

    def inb(i, j): return 0 <= i < NX and 0 <= j < NY
    dirs_from = J.get('dirs_from', '*')
    dlist = range(8) if dirs_from == '*' else [H.DNAME[x] for x in dirs_from.split(',')]
    starts, sc, sn = [], [], []
    for l, L in enumerate(self.layers):
        if L not in S['reg']: continue
        reg = S['reg'][L]
        for d in dlist:
            dx, dy = H.DIRS[d]; i, j = ci0, cj0; n = 0; okp = True
            while True:
                i += dx; j += dy; n += 1
                if not inb(i, j) or not P[l, i, j]: okp = False; break
                if not shapely.intersects_xy(reg, self.X[i, j], self.Y[i, j]) or n > 200: break
            if not okp: continue
            extra = (int(math.ceil(0.3 / st[d] - 1e-9)) if S['key'] else K[d] - 1)
            for _ in range(extra):
                i += dx; j += dy; n += 1
                if not inb(i, j) or not P[l, i, j]: okp = False; break
            if not okp: continue
            starts += [i, j, l, d]; sc.append(n * st[d]); sn.append(n)
    self.exp = 0
    if not sn: return None
    starts = np.array(starts, np.int32); sc = np.array(sc, np.float32); sn = np.array(sn, np.int32)
    tend = J.get('dirs_to', '*')
    mask = 0xFF if tend == '*' else sum(1 << H.DNAME[x] for x in tend.split(','))
    pad_target = 1 if any(T['key'] for T in Ts) else 0
    MO = 400000
    out = np.zeros(2 * MO, np.int32); nexp = np.zeros(1, np.int64)
    n = LIB.hr_astar(NX, NY, len(self.layers), ptr(P), ptr(CF), ptr(TG), ptr(VOK), len(sn), ptr(starts), ptr(sc), ptr(sn),
                     ptr(np.array(K, np.int32)), G, via_cost, turn, ptr(tcs), len(Ts), int(J.get('max_exp', 3e6)), pad_target, mask,
                     ptr(out), MO, ptr(nexp))
    self.exp = int(nexp[0])
    if n <= 0:
        if n == -3: print('   C A*: out of memory', flush=True)
        return None

    def dec(s):
        d = s % 9; r = s // 9; j = r % NY; r //= NY; i = r % NX; l = r // NX
        return (i, j, l, d)
    path = []
    for k in range(n):
        s, p = int(out[2 * k]), int(out[2 * k + 1])
        t = dec(s)
        if p < 0:
            path.append((t, 'start', t[3], -p - 10))
        else:
            q = dec(p)
            nn = max(abs(t[0] - q[0]), abs(t[1] - q[1]))
            path.append((t, 'via' if t[3] == 8 else 'step', t[3], nn))
    return list(reversed(path))


H.Job.astar = astar

if __name__ == '__main__':
    H.main()
