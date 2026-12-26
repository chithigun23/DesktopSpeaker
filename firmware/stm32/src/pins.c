// STM32H503RB pins: what each one is at rest. I2C, I2S and USB take their own pins later, with pin_af()
#include "board.h"
#include "hal.h"

typedef struct { GPIO_TypeDef *port; uint8_t n; enum { IN, OUT, OD } dir; bool start; } def_t;
#define A_ GPIOA
#define B_ GPIOB
#define C_ GPIOC
static const def_t def[PIN_COUNT] = {
    [AMP_PDN_N] = { C_, 4, OUT, 0 }, [AMP_FAULT_N] = { C_, 5, IN }, [ESP_EN] = { C_, 7, OUT, 0 }, [CHG_CE_N] = { C_, 14, OUT, 0 },
    [BTN_POWER_N] = { C_, 13, IN }, [LED_R_N] = { A_, 0, OD, 1 }, [LED_G_N] = { A_, 1, OD, 1 }, [LED_B_N] = { B_, 10, OD, 1 },
    [PLUG_EVENT] = { A_, 2, IN }, [AUX_DET] = { A_, 3, IN }, [DAC_UNMUTE] = { A_, 4, OUT, 0 }, [HP_EN] = { A_, 5, OUT, 0 },
    [ENC_A] = { A_, 6, IN }, [ENC_B] = { A_, 7, IN }, [EN_5V] = { A_, 8, OUT, 0 }, [BAL_DET] = { A_, 15, IN }, [BTN_ENC_N] = { B_, 0, IN },
    [HP35_DET] = { B_, 1, IN }, [HP635_DET] = { B_, 2, IN }, [HP_RELAY] = { B_, 8, OUT, 0 },
};
void pin_set(pin_t p, bool high) { def[p].port->BSRR = 1u << (def[p].n + (high ? 0 : 16)); }
bool pin_get(pin_t p) { return def[p].port->IDR >> def[p].n & 1; }
void pin_mode(GPIO_TypeDef *g, int n, uint32_t mode, bool od, uint32_t af, uint32_t speed) {
    MODIFY_REG(g->AFR[n >> 3], 0xFu << (n & 7) * 4, af << (n & 7) * 4);
    MODIFY_REG(g->OTYPER, 1u << n, (uint32_t)od << n);
    MODIFY_REG(g->OSPEEDR, 3u << 2 * n, speed << 2 * n);
    MODIFY_REG(g->PUPDR, 3u << 2 * n, 0);
    MODIFY_REG(g->MODER, 3u << 2 * n, mode << 2 * n);
}
void pin_af(GPIO_TypeDef *g, int n, int af, bool od) { pin_mode(g, n, 2, od, (uint32_t)af, 1); }
void pin_float(GPIO_TypeDef *g, int n) { pin_mode(g, n, 3, false, 0, 0); }

// Pins this firmware does not use: analog, no pull. That switches the input circuit off, so a floating pin draws nothing (ST AN4899, 7.1).
// Most are analog after a reset anyway, but B3 and B4 start as debug pins, B4 with its pull-up on. A pin that gets a job must leave this
// list: tests/pins_test.c checks it. Not in it: A13 and A14 (debugger), H0 and H1 (crystal)
static const struct { GPIO_TypeDef *port; uint8_t n; } unused[] = {
    { A_, 9 }, { A_, 10 }, { C_, 2 }, { C_, 8 },         // radio: serial, sound, boot pin. It is held off
    { B_, 3 }, { B_, 4 },                                // SWO, expansion interrupt
    { C_, 9 }, { C_, 15 },                               // charger interrupt (it is polled), not connected
};
void pins_init(void) {
    for (int p = 0; p < PIN_COUNT; p++) {                // level first, then direction
        pin_set((pin_t)p, def[p].start);
        pin_mode(def[p].port, def[p].n, def[p].dir == IN ? 0 : 1, def[p].dir == OD, 0, 0);
    }
    for (unsigned i = 0; i < sizeof unused / sizeof unused[0]; i++) pin_float(unused[i].port, unused[i].n);
}
