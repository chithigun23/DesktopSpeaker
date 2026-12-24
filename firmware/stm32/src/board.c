// STM32H503RB: clocks, pins, I2C, sleep, watchdog, log over the debugger (SEGGER RTT layout, read by probe-rs)
#include <stdarg.h>
#include <stdio.h>
#include <string.h>
#include "board.h"
#include "hal.h"

static volatile uint32_t ms;
static bool crystal;
void SysTick_Handler(void) { ms++; }
uint32_t now_ms(void) { return ms; }

// ---- pins ----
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
static void pin_mode(GPIO_TypeDef *g, int n, uint32_t mode, bool od, uint32_t af, uint32_t speed) {
    MODIFY_REG(g->AFR[n >> 3], 0xFu << (n & 7) * 4, af << (n & 7) * 4);
    MODIFY_REG(g->OTYPER, 1u << n, (uint32_t)od << n);
    MODIFY_REG(g->OSPEEDR, 3u << 2 * n, speed << 2 * n);
    MODIFY_REG(g->PUPDR, 3u << 2 * n, 0);
    MODIFY_REG(g->MODER, 3u << 2 * n, mode << 2 * n);
}
void pin_af(GPIO_TypeDef *g, int n, int af, bool od) { pin_mode(g, n, 2, od, (uint32_t)af, 1); }
void pin_float(GPIO_TypeDef *g, int n) { pin_mode(g, n, 3, false, 0, 0); }

// ---- clocks: 24 MHz crystal. PLL1 240 MHz core and 48 MHz USB, PLL2 49.152 MHz audio ----
static bool wait_for(volatile uint32_t *r, uint32_t mask) { for (uint32_t n = 0; n < 400000; n++) if (*r & mask) return true; return false; }
static bool clocks(void) {
    RCC->CR |= RCC_CR_HSEON;
    if (!wait_for(&RCC->CR, RCC_CR_HSERDY)) { RCC->CR &= ~RCC_CR_HSEON; return false; }
    MODIFY_REG(PWR->VOSCR, PWR_VOSCR_VOS, PWR_VOSCR_VOS);            // scale 0, for 240 MHz
    if (!wait_for(&PWR->VOSSR, PWR_VOSSR_VOSRDY)) return false;
    MODIFY_REG(FLASH->ACR, FLASH_ACR_LATENCY | FLASH_ACR_WRHIGHFREQ, 5u << FLASH_ACR_LATENCY_Pos | 2u << FLASH_ACR_WRHIGHFREQ_Pos | FLASH_ACR_PRFTEN);
    while ((FLASH->ACR & FLASH_ACR_LATENCY) != 5) { }

    // both: input 24 / 3 = 8 MHz
    RCC->PLL1CFGR = 3u << RCC_PLL1CFGR_PLL1SRC_Pos | 3u << RCC_PLL1CFGR_PLL1RGE_Pos | 3u << RCC_PLL1CFGR_PLL1M_Pos | RCC_PLL1CFGR_PLL1PEN | RCC_PLL1CFGR_PLL1QEN;
    RCC->PLL1DIVR = (60 - 1) | (2u - 1) << RCC_PLL1DIVR_PLL1P_Pos | (10u - 1) << RCC_PLL1DIVR_PLL1Q_Pos | (2u - 1) << RCC_PLL1DIVR_PLL1R_Pos;
    RCC->PLL2FRACR = PLL2_FRAC << RCC_PLL2FRACR_PLL2FRACN_Pos;
    RCC->PLL2CFGR = 3u << RCC_PLL2CFGR_PLL2SRC_Pos | 3u << RCC_PLL2CFGR_PLL2RGE_Pos | 3u << RCC_PLL2CFGR_PLL2M_Pos | RCC_PLL2CFGR_PLL2PEN | RCC_PLL2CFGR_PLL2FRACEN;
    RCC->PLL2DIVR = (49 - 1) | (8u - 1) << RCC_PLL2DIVR_PLL2P_Pos | (2u - 1) << RCC_PLL2DIVR_PLL2Q_Pos | (2u - 1) << RCC_PLL2DIVR_PLL2R_Pos;
    RCC->CR |= RCC_CR_PLL1ON | RCC_CR_PLL2ON;
    if (!wait_for(&RCC->CR, RCC_CR_PLL1RDY) || !wait_for(&RCC->CR, RCC_CR_PLL2RDY)) return false;
    MODIFY_REG(RCC->CFGR1, RCC_CFGR1_SW, 3u);
    while ((RCC->CFGR1 & RCC_CFGR1_SWS) != RCC_CFGR1_SWS) { }
    SystemCoreClock = 240000000;
    RCC->CR |= RCC_CR_HSECSSON;                                       // if the crystal stops later: NMI, and that resets
    return true;
}
bool clocks_ok(void) { return crystal; }
void NMI_Handler(void) { NVIC_SystemReset(); }

// ---- I2C, 100 kHz from the 32 MHz internal clock, so it works without the crystal ----
static I2C_TypeDef *const bus[] = { I2C1, I2C2 };
static void i2c_pins(int b, bool on) {
    void (*const f)(GPIO_TypeDef *, int, int, bool) = pin_af;
    if (b == BUS_MAIN) { if (on) { f(GPIOB, 6, 4, true); f(GPIOB, 7, 4, true); } else { pin_float(GPIOB, 6); pin_float(GPIOB, 7); } }
    else               { if (on) { f(GPIOB, 5, 8, true); f(GPIOC, 11, 8, true); } else { pin_float(GPIOB, 5); pin_float(GPIOC, 11); } }
}
static void i2c_start(int b) {
    bus[b]->CR1 = 0;
    (void)bus[b]->CR1; (void)bus[b]->CR1; (void)bus[b]->CR1;
    bus[b]->TIMINGR = 7u << 28 | 4u << 20 | 2u << 16 | 15u << 8 | 19u;
    bus[b]->CR1 = I2C_CR1_PE;
    i2c_pins(b, true);
}
static void us(uint32_t n) { uint32_t t = DWT->CYCCNT; while (DWT->CYCCNT - t < n * (SystemCoreClock / 1000000)) { } }
static void i2c_rescue(int b) {                          // a chip holds the data line low: clock it free
    GPIO_TypeDef *cg = GPIOB, *dg = b == BUS_MAIN ? GPIOB : GPIOC;
    int cn = b == BUS_MAIN ? 6 : 5, dn = b == BUS_MAIN ? 7 : 11;
    bus[b]->CR1 = 0;
    cg->BSRR = 1u << cn; dg->BSRR = 1u << dn;
    pin_mode(cg, cn, 1, true, 0, 0); pin_mode(dg, dn, 1, true, 0, 0);
    for (int i = 0; i < 9 && !(dg->IDR >> dn & 1); i++) { cg->BSRR = 1u << (cn + 16); us(5); cg->BSRR = 1u << cn; us(5); }
    dg->BSRR = 1u << (dn + 16); us(5); dg->BSRR = 1u << dn; us(5);      // stop
    i2c_start(b);
}
static bool i2c_go(int b, uint8_t addr, uint8_t reg, uint8_t *rd, const uint8_t *wr, uint8_t n) {
    I2C_TypeDef *i = bus[b];
    uint32_t t = ms;
    #define UNTIL(f) while (!(i->ISR & (f))) { if (i->ISR & I2C_ISR_NACKF) goto nack; if (ms - t > 10 || i->ISR & (I2C_ISR_BERR | I2C_ISR_ARLO)) goto bad; }
    if (i->ISR & I2C_ISR_BUSY) goto bad;
    i->ICR = 0x3F38;
    i->CR2 = (uint32_t)addr << 1 | (uint32_t)(rd ? 1 : n + 1) << I2C_CR2_NBYTES_Pos | (rd ? 0 : I2C_CR2_AUTOEND) | I2C_CR2_START;
    UNTIL(I2C_ISR_TXIS) i->TXDR = reg;
    if (!rd) for (int k = 0; k < n; k++) { UNTIL(I2C_ISR_TXIS) i->TXDR = wr[k]; }
    else {
        UNTIL(I2C_ISR_TC)
        i->CR2 = (uint32_t)addr << 1 | (uint32_t)n << I2C_CR2_NBYTES_Pos | I2C_CR2_RD_WRN | I2C_CR2_AUTOEND | I2C_CR2_START;
        for (int k = 0; k < n; k++) { UNTIL(I2C_ISR_RXNE) rd[k] = (uint8_t)i->RXDR; }
    }
    UNTIL(I2C_ISR_STOPF)
    if (i->ISR & I2C_ISR_NACKF) goto nack;
    i->ICR = I2C_ICR_STOPCF;
    return true;
nack:
    t = ms;
    while (!(i->ISR & I2C_ISR_STOPF)) if (ms - t > 5) goto bad;
    i->ICR = I2C_ICR_STOPCF | I2C_ICR_NACKCF;
    i->ISR = I2C_ISR_TXE;                                // drop a byte that was not sent
    return false;
bad:
    i2c_rescue(b);
    return false;
}
bool i2c_write(bus_t b, uint8_t a, uint8_t r, const uint8_t *d, uint8_t n) { return i2c_go(b, a, r, 0, d, n) || i2c_go(b, a, r, 0, d, n); }
bool i2c_read(bus_t b, uint8_t a, uint8_t r, uint8_t *d, uint8_t n) { return i2c_go(b, a, r, d, 0, n) || i2c_go(b, a, r, d, 0, n); }

// ---- knob: TIM3 counts every edge ----
int knob_edges(void) { static uint16_t last; uint16_t n = (uint16_t)TIM3->CNT; int d = (int16_t)(n - last); last = n; return d; }

// ---- sleep ----
static uint32_t woke;
bool woke_by_button(void) { return woke & 1u << 3; }
bool debugger_here(void) { return CoreDebug->DHCSR & CoreDebug_DHCSR_C_DEBUGEN_Msk; }
uint32_t keep_get(int i) { return (&TAMP->BKP0R)[i]; }
void keep_set(int i, uint32_t v) { if ((&TAMP->BKP0R)[i] != v) (&TAMP->BKP0R)[i] = v; }
// The watchdog would run on in standby and reset the chip every 2 s. Only a reset stops it, so: reset, then sleep before it starts
#define SLEEP_FLAG 0x51EE9000u
void deep_sleep(void) {
    keep_set(7, SLEEP_FLAG);
    __DSB();
    NVIC_SystemReset();
}
static void sleep_if_asked(void) {                       // first thing after a reset: no clocks, no watchdog, pins at rest
    if (keep_get(7) != SLEEP_FLAG) return;
    keep_set(7, 0);
    // wake: pin 2 high (plugged in) or pin 4 low (power button). No pulls: both have their own resistors
    PWR->WUCR = 1u << PWR_WUCR_WUPP4_Pos;
    PWR->WUCR |= 1u << PWR_WUCR_WUPEN2_Pos | 1u << PWR_WUCR_WUPEN4_Pos;
    PWR->WUSCR = PWR_WUSCR_CWUF;
    if (!pin_get(BTN_POWER_N)) woke = 1u << 3;           // it came while we were getting ready
    if (woke || pin_get(PLUG_EVENT)) return;
    PWR->PMCR |= PWR_PMCR_CSSF;
    PWR->PMCR |= PWR_PMCR_LPMS;
    SCB->SCR |= SCB_SCR_SLEEPDEEP_Msk;
    __DSB();
    for (;;) __WFI();                                    // the wake-up is a reset
}

// ---- log ----
static char up[1024];
static struct { char id[16]; int32_t nup, ndown; struct { const char *name; char *buf; uint32_t size; volatile uint32_t wr, rd; uint32_t flags; } ch[1]; } _SEGGER_RTT __attribute__((used));
static void rtt_init(void) {
    _SEGGER_RTT.nup = 1;
    _SEGGER_RTT.ch[0].name = "log"; _SEGGER_RTT.ch[0].buf = up; _SEGGER_RTT.ch[0].size = sizeof up;
    static const char id[] = "TTR REGGES";               // written last and backwards, so only a finished block is ever found
    for (int i = 0; i < 10; i++) ((volatile char *)_SEGGER_RTT.id)[i] = id[9 - i];
}
void say(const char *fmt, ...) {                         // main program only, not from interrupts
    char s[224];
    int n = snprintf(s, sizeof s, "%7lu ", (unsigned long)ms);
    va_list v; va_start(v, fmt); n += vsnprintf(s + n, sizeof s - (size_t)n - 1, fmt, v); va_end(v);
    if (n > (int)sizeof s - 2) n = sizeof s - 2;
    s[n++] = '\n';
    uint32_t w = _SEGGER_RTT.ch[0].wr;
    for (int i = 0; i < n; i++) {
        uint32_t nx = (w + 1) % sizeof up;
        if (nx == _SEGGER_RTT.ch[0].rd) break;           // nobody reads, or it is full: drop the rest
        up[w] = s[i]; w = nx;
    }
    __DMB();
    _SEGGER_RTT.ch[0].wr = w;
}

void SystemInit(void) { SCB->CPACR |= 0xFu << 20; __DSB(); __ISB(); }     // floating point on
uint32_t SystemCoreClock = 32000000;

void watchdog_feed(void) { IWDG->KR = 0xAAAA; }
void board_init(void) {
    uint32_t why = RCC->RSR;
    RCC->RSR |= RCC_RSR_RMVF;
    RCC->AHB2ENR |= RCC_AHB2ENR_GPIOAEN | RCC_AHB2ENR_GPIOBEN | RCC_AHB2ENR_GPIOCEN | RCC_AHB2ENR_GPIODEN;
    RCC->AHB1ENR |= RCC_AHB1ENR_GPDMA1EN;
    RCC->APB1LENR |= RCC_APB1LENR_TIM3EN | RCC_APB1LENR_I2C1EN | RCC_APB1LENR_I2C2EN;
    RCC->APB3ENR |= RCC_APB3ENR_RTCAPBEN;
    MODIFY_REG(RCC->CCIPR4, RCC_CCIPR4_I2C1SEL | RCC_CCIPR4_I2C2SEL, 2u << RCC_CCIPR4_I2C1SEL_Pos | 2u << RCC_CCIPR4_I2C2SEL_Pos);
    (void)RCC->APB3ENR;
    for (int p = 0; p < PIN_COUNT; p++) {                // level first, then direction
        pin_set((pin_t)p, def[p].start);
        pin_mode(def[p].port, def[p].n, def[p].dir == IN ? 0 : 1, def[p].dir == OD, 0, 0);
    }
    PWR->DBPCR |= PWR_DBPCR_DBP;
    if (PWR->PMSR & PWR_PMSR_SBF) woke = PWR->WUSR;
    sleep_if_asked();
    PWR->WUCR = 0; PWR->WUSCR = PWR_WUSCR_CWUF; PWR->PMCR |= PWR_PMCR_CSSF;

    // watchdog: 32 kHz / 64, 2 s
    IWDG->KR = 0xCCCC; IWDG->KR = 0x5555; IWDG->PR = 4; IWDG->RLR = 1000; watchdog_feed();
    DBGMCU->APB1FZR1 |= DBGMCU_APB1FZR1_DBG_IWDG_STOP;

    ICACHE->CR |= ICACHE_CR_EN;
    crystal = clocks();
    CoreDebug->DEMCR |= CoreDebug_DEMCR_TRCENA_Msk; DWT->CTRL |= 1;
    SysTick_Config(SystemCoreClock / 1000);
    NVIC_SetPriority(SysTick_IRQn, 0);
    rtt_init();
    i2c_start(BUS_MAIN); i2c_start(BUS_PD);
    pin_af(GPIOA, 6, 2, false); pin_af(GPIOA, 7, 2, false);
    TIM3->SMCR = 3; TIM3->CCMR1 = 1u | 1u << 8 | 3u << 4 | 3u << 12; TIM3->ARR = 0xFFFF; TIM3->CR1 = TIM_CR1_CEN;
    say("speaker firmware " VERSION ", reset cause %08lx, wake %lx, crystal %d", (unsigned long)why, (unsigned long)woke, crystal);
}
