#include "app.h"
#include "board.h"
#include "hal.h"

static void idle(void) { watchdog_feed(); usb_poll(); __WFI(); }
void wait_ms(uint32_t t) { uint32_t s = now_ms(); while (now_ms() - s <= t) idle(); }

int main(void) {
    board_init();
    usb_start();
    app_init();
    for (;;) {
        idle();
        app_tick();
        static uint32_t last;
        if (debugger_here() && now_ms() - last > 5000) { last = now_ms(); app_status(); say("sound calculation: %lu %% of the time at worst", (unsigned long)audio_load_pct()); }
    }
}
