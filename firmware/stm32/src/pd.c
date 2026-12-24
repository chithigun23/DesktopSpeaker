#include "pd.h"
#include "hal.h"

// Only a fixed supply counts. Anything else, or numbers that make no sense, is "no agreement"
supply_t pd_decode(uint32_t pdo, uint32_t rdo) {
    supply_t none = { 0, 0 }, s;
    if (!pdo || !rdo || pdo >> 30) return none;
    s.mv = (uint16_t)((pdo >> 10 & 0x3FF) * 50);
    uint32_t offer = (pdo & 0x3FF) * 10, asked = (rdo >> 10 & 0x3FF) * 10;
    s.ma = (uint16_t)(asked && asked < offer ? asked : offer);
    if (s.mv < 4500 || s.mv > 21000 || !s.ma || s.ma > 5000) return none;
    return s;
}

bool pd_read(supply_t *s) {
    uint8_t p[7], r[5];
    *s = (supply_t){ 0, 0 };
    // every register starts with its length
    if (!i2c_read(BUS_PD, 0x20, 0x34, p, 7) || !i2c_read(BUS_PD, 0x20, 0x35, r, 5)) return false;
    if (p[0] < 4 || r[0] < 4) return false;
    #define LE(b) ((uint32_t)(b)[1] | (uint32_t)(b)[2] << 8 | (uint32_t)(b)[3] << 16 | (uint32_t)(b)[4] << 24)
    *s = pd_decode(LE(p), LE(r));
    return true;
}
