/* hr_astar.c : C port of hr15.py Job.astar (RT-16, 2026-12-11). Same state space (i, j, layer, dir 0-7 or 8 = after via),
   same moves (straight step, 45-degree turn with a forced run of K[d] cells, via to another layer), same costs and
   the same target rule (straight approach >= 0.3 mm outside a pad target). Build:
   gcc -O2 -shared -o hr_astar.dll hr_astar.c */
#include <stdlib.h>
#include <stdint.h>
#include <math.h>
#include <string.h>

static const int DX[8] = {1, 1, 0, -1, -1, -1, 0, 1};
static const int DY[8] = {0, 1, 1, 1, 0, -1, -1, -1};

typedef struct { float f; int32_t s; } HE;
static HE *hp; static long hn, hcap;
static void hpush(float f, int32_t s) {
    if (hn >= hcap) { hcap = hcap ? hcap * 2 : 1 << 20; hp = realloc(hp, hcap * sizeof(HE)); }
    long k = hn++; while (k > 0) { long p = (k - 1) / 2; if (hp[p].f <= f) break; hp[k] = hp[p]; k = p; }
    hp[k].f = f; hp[k].s = s;
}
static HE hpop(void) {
    HE top = hp[0], last = hp[--hn]; long k = 0;
    for (;;) { long c = 2 * k + 1; if (c >= hn) break; if (c + 1 < hn && hp[c + 1].f < hp[c].f) c++; if (hp[c].f >= last.f) break; hp[k] = hp[c]; k = c; }
    hp[k] = last; return top;
}

static int NX, NY, NL;
#define IDX(i, j, l, d) ((((int32_t)(l) * NX + (i)) * NY + (j)) * 9 + (d))
#define CELL(l, i, j) (((long)(l) * NX + (i)) * NY + (j))

/* returns path length (states written to out, start first) or -1 (no path) / -2 (expansion limit) */
int hr_astar(int nx, int ny, int nl, const uint8_t *P, const float *CF, const uint8_t *TG, const uint8_t *VOK,
             int nstart, const int32_t *starts, const float *startc, const int32_t *startn,
             const int32_t *K, float G, float via_cost, float turn, const float *tcs, int ntc,
             int64_t maxexp, int pad_target, int32_t tset_mask, int32_t *out, int maxout, int64_t *nexp)
{
    NX = nx; NY = ny; NL = nl;
    long ns = (long)NX * NY * NL * 9;
    float *g = malloc(ns * sizeof(float)); int32_t *par = malloc(ns * sizeof(int32_t));
    if (!g || !par) { free(g); free(par); return -3; }
    for (long k = 0; k < ns; k++) { g[k] = INFINITY; par[k] = -1; }
    hn = 0;
    float st[8]; for (int d = 0; d < 8; d++) st[d] = (d % 2) ? (float)(1.41421356 * G) : G;
    #define H(i, j) ({ float b = 1e9f; for (int t = 0; t < ntc; t++) { float dx = fabsf((i) - tcs[2*t]), dy = fabsf((j) - tcs[2*t+1]); \
        float v = ((dx > dy ? dx : dy) + 0.41421356f * (dx < dy ? dx : dy)) * G; if (v < b) b = v; } b; })
    for (int k = 0; k < nstart; k++) {
        int i = starts[4*k], j = starts[4*k+1], l = starts[4*k+2], d = starts[4*k+3];
        int32_t s = IDX(i, j, l, d);
        if (startc[k] < g[s]) { g[s] = startc[k]; par[s] = -(startn[k] + 10); hpush(startc[k] + H(i, j), s); }
    }
    int64_t exp = 0; int32_t found = -1;
    while (hn > 0) {
        HE e = hpop(); int32_t s = e.s; float c = g[s];
        int d = s % 9; int32_t r = s / 9; int j = r % NY; r /= NY; int i = r % NX; int l = r / NX;
        if (e.f > c + H(i, j) + 1e-4f) continue;
        if (++exp > maxexp) break;
        if (d < 8 && TG[CELL(l, i, j)] && ((tset_mask >> d) & 1)) {
            /* straight run length back along d (cells), until a turn / via / start, capped at 2.0 mm (as hr15.py) */
            int total = 0; int32_t k = s;
            for (;;) {
                int32_t p = par[k];
                if (p < 0) { total += -p - 10; break; }
                if (k % 9 != d) break;
                int32_t kr = k / 9; int kj = kr % NY; kr /= NY; int ki = kr % NX;
                int32_t pr = p / 9; int pj = pr % NY; pr /= NY; int pi = pr % NX;
                int n = abs(ki - pi) > abs(kj - pj) ? abs(ki - pi) : abs(kj - pj);
                total += n; k = p;
                if (total * st[d] > 2.0f) break;
            }
            int inside = 0, ii = i, jj = j;
            while (ii >= 0 && ii < NX && jj >= 0 && jj < NY && TG[CELL(l, ii, jj)] && inside <= total) { inside++; ii -= DX[d]; jj -= DY[d]; }
            if ((total - inside + 1) * st[d] >= 0.3f - 1e-6f || !pad_target) { found = s; break; }
        }
        #define RELAX(s2, c2) do { if ((c2) < g[s2] - 1e-7f) { g[s2] = (c2); par[s2] = s; int _d = (s2) % 9; int32_t _r = (s2) / 9; int _j = _r % NY; _r /= NY; int _i = _r % NX; hpush((c2) + H(_i, _j), s2); } } while (0)
        if (d < 8) {
            int a = i + DX[d], b = j + DY[d];
            if (a >= 0 && a < NX && b >= 0 && b < NY && P[CELL(l, a, b)]) { int32_t s2 = IDX(a, b, l, d); float c2 = c + st[d] * CF[CELL(l, a, b)]; RELAX(s2, c2); }
            for (int q = 0; q < 2; q++) {
                int nd = q ? (d + 7) % 8 : (d + 1) % 8; float cc = 0; int ok = 1, a2 = i, b2 = j;
                for (int n = 1; n <= K[nd]; n++) { a2 = i + DX[nd] * n; b2 = j + DY[nd] * n;
                    if (a2 < 0 || a2 >= NX || b2 < 0 || b2 >= NY || !P[CELL(l, a2, b2)]) { ok = 0; break; } cc += st[nd] * CF[CELL(l, a2, b2)]; }
                if (ok) { int32_t s2 = IDX(a2, b2, l, nd); float c2 = c + cc + turn; RELAX(s2, c2); }
            }
            if (NL >= 2 && VOK[(long)i * NY + j])
                for (int l2 = 0; l2 < NL; l2++) if (l2 != l && P[CELL(l2, i, j)]) { int32_t s2 = IDX(i, j, l2, 8); float c2 = c + via_cost; RELAX(s2, c2); }
        } else {
            for (int nd = 0; nd < 8; nd++) {
                float cc = 0; int ok = 1, a2 = i, b2 = j;
                for (int n = 1; n <= K[nd]; n++) { a2 = i + DX[nd] * n; b2 = j + DY[nd] * n;
                    if (a2 < 0 || a2 >= NX || b2 < 0 || b2 >= NY || !P[CELL(l, a2, b2)]) { ok = 0; break; } cc += st[nd] * CF[CELL(l, a2, b2)]; }
                if (ok) { int32_t s2 = IDX(a2, b2, l, nd); float c2 = c + cc; RELAX(s2, c2); }
            }
        }
    }
    *nexp = exp;
    int n = -1;
    if (found >= 0) {
        n = 0; int32_t k = found;
        while (k >= 0 && n < maxout) { out[2*n] = k; out[2*n+1] = par[k]; n++; if (par[k] < 0) break; k = par[k]; }
    } else if (exp > maxexp) n = -2;
    free(g); free(par);
    return n;
}
