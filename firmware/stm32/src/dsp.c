#include "dsp.h"
#include "config.h"
#include <math.h>
#include <string.h>

#define PI_F 3.14159265f
typedef struct { float b0, b1, b2, a1, a2; } coef_t;
typedef struct { float z1, z2; } mem_t;

static inline float biquad(const coef_t *c, mem_t *m, float x) {
    float y = c->b0 * x + m->z1;
    m->z1 = c->b1 * x - c->a1 * y + m->z2;
    m->z2 = c->b2 * x - c->a2 * y;
    return y;
}
static coef_t pass(float hz, float q, bool high) {       // Robert Bristow-Johnson's cookbook
    float w = 2 * PI_F * hz / FS, c = cosf(w), al = sinf(w) / (2 * q), a0 = 1 + al, k = high ? (1 + c) / 2 : (1 - c) / 2;
    return (coef_t){ k / a0, (high ? -2 * k : 2 * k) / a0, k / a0, -2 * c / a0, (1 - al) / a0 };
}
static float db(float x) { return powf(10, x / 20); }

// One limiter. It works a block late, so it knows the next block's need and the gain is already down when a peak plays
typedef struct { float gain, need_now; } limit_t;
static void limit_step(limit_t *l, float need_next, float *from, float *to) {
    *from = l->gain;
    float up = l->gain * 1.0012f + 1e-4f;                // 10 dB a second or so
    float g = l->need_now < need_next ? l->need_now : need_next;
    *to = l->gain = g < up ? g : up;
    l->need_now = need_next;
}

static struct {
    coef_t hp, lp, sub, travel;
    mem_t hpm[2][2], lpm[2], subm, travelm[2];
    float front[2][BLOCK], woof[BLOCK];                  // the block that plays next, in volts
    limit_t lf, lw;
    float pf, pw, pb, heat_f, heat_w, budget;            // average watts, and the slow gains from them
    float vol, hp_vol, fade;
    sound_t now;
    uint32_t quiet;
} s;
static volatile float want_vol, want_hp, hp_limit = 1, supply_v = 14, supply_w = 30;
static volatile sound_t want_out;

static void clear(void) {
    float v = s.vol, h = s.hp_vol, f = s.fade; sound_t n = s.now; uint32_t q = s.quiet;
    float pf = s.pf, pw = s.pw;                          // the coils stay warm
    memset(&s, 0, sizeof s);
    s.vol = v; s.hp_vol = h; s.fade = f; s.now = n; s.quiet = q; s.pf = pf; s.pw = pw;
    s.hp = pass(CROSSOVER_HZ, 0.70710678f, true); s.lp = pass(CROSSOVER_HZ, 0.70710678f, false);
    s.sub = pass(SUBSONIC_HZ, 0.70710678f, true); s.travel = pass(FRONT_TRAVEL_HZ, FRONT_TRAVEL_Q, false);
    s.lf = s.lw = (limit_t){ 0.1f, 1 };
    s.heat_f = s.heat_w = s.budget = 1;
    if (s.pf > FRONT_MAX_W) s.heat_f = sqrtf(FRONT_MAX_W / s.pf);
    if (s.pw > WOOFER_MAX_W) s.heat_w = sqrtf(WOOFER_MAX_W / s.pw);
}
void dsp_init(void) { memset(&s, 0, sizeof s); want_out = SOUND_OFF; clear(); }
void dsp_output(sound_t to) { want_out = to; }
void dsp_volume(float spk, float hp, bool mute) { want_vol = mute ? 0 : db(spk > 0 ? 0 : spk); want_hp = mute ? 0 : db(hp > 0 ? 0 : hp); }
void dsp_headphone_limit(float d) { hp_limit = db(d > 0 ? 0 : d); }
void dsp_supply(float v, float w) { supply_v = v; supply_w = w < 0 ? 0 : w; }
float dsp_watts(void) { return s.pb; }
uint32_t dsp_quiet_ms(void) { return s.quiet; }

static inline int32_t out24(float x) {                   // full scale is 1. 24 bits, at the top of the 32-bit word
    x = x > 0.9999999f ? 0.9999999f : x < -1 ? -1 : x;
    return (int32_t)(x * 8388608.0f) * 256;
}
static inline float hold(float x, float lim) { return x > lim ? lim : x < -lim ? -lim : x; }
static float slow_gain(float avg, float max) { return avg > max ? sqrtf(max / avg) : 1; }

void dsp_run(const int32_t *in, float in_gain, int32_t *front, int32_t *woofer, int32_t *phones) {
    memset(front, 0, 8 * BLOCK); memset(woofer, 0, 8 * BLOCK); memset(phones, 0, 8 * BLOCK);
    // fade to zero, change over, fade back up. 20 ms each way
    float f0 = s.fade, f1;
    if (s.now != want_out) {
        f1 = f0 - 0.05f;
        if (f1 <= 0) { f1 = 0; if (f0 <= 0) { s.now = want_out; clear(); } }
    } else f1 = s.now == SOUND_OFF ? 0 : f0 + 0.05f > 1 ? 1 : f0 + 0.05f;
    s.fade = f1;
    float v0 = s.vol, h0 = s.hp_vol;
    s.vol += (want_vol - s.vol) * 0.03f; s.hp_vol += (want_hp - s.hp_vol) * 0.03f;

    int32_t top = 0;
    for (int i = 0; i < 2 * BLOCK; i++) { int32_t a = in[i] < 0 ? -(in[i] + 1) : in[i]; if (a > top) top = a; }
    s.quiet = top > 107374 ? 0 : s.quiet < 0x7FFFFFFF ? s.quiet + 1 : s.quiet;      // -86 dBFS
    if (s.now == SOUND_OFF) return;

    const float k = in_gain / 2147483648.0f, step = 1.0f / BLOCK;
    if (s.now == SOUND_HEADPHONES) {
        float lim = hp_limit;
        for (int i = 0; i < BLOCK; i++) {
            float t = i * step, g = (h0 + (s.hp_vol - h0) * t) * lim * (f0 + (f1 - f0) * t);
            // inverted, because the output buffer inverts
            for (int c = 0; c < 2; c++) phones[2 * i + c] = out24(-hold(in[2 * i + c] * k * g, lim));
        }
        return;
    }

    // ---- filters, into the block that plays next ----
    float nf[2][BLOCK], nw[BLOCK], peak = 0, trav = 0, wpeak = 0;
    const float wg = db(WOOFER_GAIN_DB);
    for (int i = 0; i < BLOCK; i++) {
        float t = i * step, g = (v0 + (s.vol - v0) * t) * (f0 + (f1 - f0) * t) * FRONT_FULL_V, mono = 0;
        for (int c = 0; c < 2; c++) {
            float x = in[2 * i + c] * k * g;
            mono += 0.5f * x;
            x = biquad(&s.hp, &s.hpm[c][1], biquad(&s.hp, &s.hpm[c][0], x));
            float a = fabsf(x), d = fabsf(biquad(&s.travel, &s.travelm[c], x)) * FRONT_TRAVEL_MM_V;
            if (a > peak) peak = a;
            if (d > trav) trav = d;
            nf[c][i] = x;
        }
        float w = biquad(&s.sub, &s.subm, biquad(&s.lp, &s.lpm[1], biquad(&s.lp, &s.lpm[0], mono * wg)));
        if (fabsf(w) > wpeak) wpeak = fabsf(w);
        nw[i] = w;
    }
    if (!(peak < 1e4f && wpeak < 1e4f && trav < 1e4f)) { clear(); return; }     // also catches "not a number"

    // ---- limiters ----
    float sup = supply_v * SUPPLY_USE;
    float fmax = FRONT_MAX_V < sup ? FRONT_MAX_V : sup, wmax = WOOFER_MAX_V < sup ? WOOFER_MAX_V : sup;
    float need = peak > fmax ? fmax / peak : 1, need2 = trav > FRONT_TRAVEL_MM ? FRONT_TRAVEL_MM / trav : 1;
    float a0, a1, b0, b1;
    limit_step(&s.lf, need < need2 ? need : need2, &a0, &a1);
    limit_step(&s.lw, wpeak > wmax ? wmax / wpeak : 1, &b0, &b1);

    // power after the peak limiters, then slow gains from its averages. They only ever turn down
    float ef = 0, ew = 0;
    float o_f = s.heat_f * s.budget, o_w = s.heat_w * s.budget;
    float pf = 0, pw = 0;
    for (int i = 0; i < BLOCK; i++) {
        float t = i * step, gf = a0 + (a1 - a0) * t, gw = b0 + (b1 - b0) * t;
        float l = s.front[0][i] * gf, r = s.front[1][i] * gf, w = s.woof[i] * gw;
        pf += l * l > r * r ? l * l : r * r; ef += l * l + r * r; ew += w * w; pw += w * w;
        front[2 * i] = out24(hold(l * o_f, fmax) / AMP_FULL_V);
        front[2 * i + 1] = out24(hold(r * o_f, fmax) / AMP_FULL_V);
        woofer[2 * i] = woofer[2 * i + 1] = out24(hold(w * o_w, wmax) / AMP_FULL_V);
    }
    const float slow = 1.0f / 10000, fast = 1.0f / 250;
    s.pf += (pf * step / FRONT_OHM - s.pf) * slow; s.pw += (pw * step / WOOFER_OHM - s.pw) * slow;
    s.heat_f = slow_gain(s.pf, FRONT_MAX_W); s.heat_w = slow_gain(s.pw, WOOFER_MAX_W);
    float all = (ef / FRONT_OHM * s.heat_f * s.heat_f + ew / WOOFER_OHM * s.heat_w * s.heat_w) * step;
    s.pb += (all - s.pb) * fast;
    s.budget = slow_gain(s.pb, supply_w);
    memcpy(s.front, nf, sizeof nf); memcpy(s.woof, nw, sizeof nw);
}

float trim_run(trim_t *t, float level, float target) {
    float e = level - target;
    t->avg += (e - t->avg) * 0.02f;                      // the level steps by a packet: average it
    t->sum += t->avg * 0.0012f;
    if (t->sum > 400) t->sum = 400;
    if (t->sum < -400) t->sum = -400;
    float p = t->sum + 10 * t->avg;
    return p > 500 ? 500 : p < -500 ? -500 : p;          // buffer filling up: play a little faster
}
