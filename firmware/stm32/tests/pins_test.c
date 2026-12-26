// Every pin of the 64-pin chip is either used by the firmware or in the list of unused pins, never both and never neither.
// Used means: in the pin table, or named in src/*.c as "GPIOx, n". The setup itself runs on pretend ports in their reset state
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "../src/pins.c"

GPIO_TypeDef port[4];
static const uint16_t bonded[4] = { 0xFFFF, 0xF5FF, 0xFFFF, 0x0004 };      // LQFP64: no B9 or B11, of port D only D2 (DS14053, table 10)
static int failed;
static void check(int ok, const char *what, int p, int n) { if (!ok) { printf("FAILED: %c%d %s\n", 'A' + p, n, what); failed++; } }

static void named_in(const char *file, uint16_t *used) {
    char path[600], s[1000]; int found = 0;
    snprintf(path, sizeof path, SRC_DIR "/%s", file);
    FILE *f = fopen(path, "r");
    if (!f) { printf("FAILED: cannot read %s\n", path); failed++; return; }
    while (fgets(s, sizeof s, f)) for (char *c = s; (c = strstr(c, "GPIO")); c += 4) {
        char p; int n;
        if (sscanf(c, "GPIO%c, %d", &p, &n) == 2 && p >= 'A' && p <= 'D' && n >= 0 && n < 16) { used[p - 'A'] |= (uint16_t)(1u << n); found++; }
    }
    fclose(f);
    if (!found) { printf("FAILED: no pins found in %s\n", file); failed++; }
}

int main(void) {
    uint16_t used[4] = { 1u << 13 | 1u << 14 }, list[4] = { 0 };           // the debugger's two
    for (int i = 0; i < PIN_COUNT; i++) used[def[i].port - port] |= (uint16_t)(1u << def[i].n);
    named_in("board.c", used); named_in("audio_hw.c", used); named_in("usb.c", used);
    for (unsigned i = 0; i < sizeof unused / sizeof unused[0]; i++) list[unused[i].port - port] |= (uint16_t)(1u << unused[i].n);

    // after a reset: analog, except the debug pins A13, A14, A15, B3, B4, with pulls on all of those but B3 (DS14053, table 10, note 3)
    for (int p = 0; p < 4; p++) port[p].MODER = 0xFFFFFFFF;
    port[0].MODER = 0xABFFFFFF; port[0].PUPDR = 0x64000000; port[1].MODER = 0xFFFFFEBF; port[1].PUPDR = 0x00000100;
    pins_init();

    int n_used = 0, n_list = 0;
    for (int p = 0; p < 4; p++) for (int n = 0; n < 16; n++) {
        int u = used[p] >> n & 1, l = list[p] >> n & 1, b = bonded[p] >> n & 1, mode = port[p].MODER >> 2 * n & 3, pull = port[p].PUPDR >> 2 * n & 3;
        n_used += u; n_list += l;
        check(b || !(u || l), "is not on this chip", p, n);
        check(!(u && l), "is used, but in the list of unused pins", p, n);
        check(!b || u || l, "is not used, and missing from the list of unused pins", p, n);
        if (l) check(mode == 3 && pull == 0, "is unused, but not analog without a pull", p, n);
        if (p == 0 && (n == 13 || n == 14)) check(mode == 2 && pull, "belongs to the debugger and was changed", p, n);
    }
    for (int i = 0; i < PIN_COUNT; i++) check((port[def[i].port - port].MODER >> 2 * def[i].n & 3) == (def[i].dir == IN ? 0u : 1u), "has the wrong direction", (int)(def[i].port - port), def[i].n);
    if (failed) return 1;
    printf("PINS PASSED: %d used, %d unused and analog\n", n_used, n_list);
    return 0;
}
