// The three I2S buses, all masters on one audio PLL at 48 kHz, 32-bit slots. I2S1: woofer amplifier. I2S2: front amplifier and the
// aux converter. I2S3: headphone DAC. Four DMA channels run in circles over two 1 ms blocks each
#include <string.h>
#include "app.h"
#include "board.h"
#include "dsp.h"
#include "hal.h"

enum { WORDS = 4 * BLOCK };
static int32_t woof[WORDS], front[WORDS], phones[WORDS], aux[WORDS];
static volatile bool running;
static uint32_t cpu_max;

typedef struct { DMA_Channel_TypeDef *ch; SPI_TypeDef *spi; int32_t *buf; uint8_t req; bool rx; } line_t;
#define CH_WOOF GPDMA1_Channel0
#define CH_PHONES GPDMA1_Channel1
#define CH_FRONT GPDMA1_Channel2
#define CH_AUX GPDMA1_Channel3
static const line_t line[4] = { { CH_WOOF, SPI1, woof, 7, false }, { CH_PHONES, SPI3, phones, 11, false }, { CH_FRONT, SPI2, front, 9, false }, { CH_AUX, SPI2, aux, 8, true } };
static uint32_t node[4][4] __attribute__((aligned(64)));      // one linked-list item per channel, pointing at itself: block size, address, link

static void dma_start(int i) {
    const line_t *l = &line[i];
    DMA_Channel_TypeDef *c = l->ch;
    c->CCR = DMA_CCR_RESET;
    c->CFCR = 0x7F00;
    c->CTR1 = 2u << DMA_CTR1_SDW_LOG2_Pos | 2u << DMA_CTR1_DDW_LOG2_Pos | (l->rx ? DMA_CTR1_DINC : DMA_CTR1_SINC);
    c->CTR2 = (uint32_t)l->req << DMA_CTR2_REQSEL_Pos | (l->rx ? 0 : DMA_CTR2_DREQ);
    c->CBR1 = sizeof woof;
    c->CSAR = l->rx ? (uint32_t)&l->spi->RXDR : (uint32_t)l->buf;
    c->CDAR = l->rx ? (uint32_t)l->buf : (uint32_t)&l->spi->TXDR;
    uint32_t link = DMA_CLLR_UB1 | (l->rx ? DMA_CLLR_UDA : DMA_CLLR_USA) | DMA_CLLR_ULL | ((uint32_t)node[i] & 0xFFFCu);
    node[i][0] = sizeof woof; node[i][1] = (uint32_t)l->buf; node[i][2] = link;
    c->CLBAR = (uint32_t)node[i] & 0xFFFF0000u;
    c->CLLR = link;
    c->CCR = (i == 3 ? DMA_CCR_HTIE | DMA_CCR_TCIE : 0) | 2u << DMA_CCR_PRIO_Pos;
}

static void i2s_setup(SPI_TypeDef *s, bool rx, bool mck, uint32_t div) {
    s->CR1 = 0; s->CR2 = 0; s->IFCR = 0x0FF8;
    s->I2SCFGR = SPI_I2SCFGR_I2SMOD | (rx ? 5u : 2u) << SPI_I2SCFGR_I2SCFG_Pos | 2u << SPI_I2SCFGR_DATLEN_Pos | SPI_I2SCFGR_CHLEN | div << SPI_I2SCFGR_I2SDIV_Pos |
                 (mck ? SPI_I2SCFGR_MCKOE : 0);
    s->CFG2 = SPI_CFG2_AFCNTR;                                 // hold the lines still while the bus is off
    s->CFG1 = 31u << SPI_CFG1_DSIZE_Pos | SPI_CFG1_TXDMAEN | (rx ? SPI_CFG1_RXDMAEN : 0);
}
static void pins(bool on) {
    static const struct { GPIO_TypeDef *g; uint8_t n, af; } p[] = { { GPIOC, 0, 5 }, { GPIOC, 1, 4 }, { GPIOC, 3, 4 }, { GPIOC, 6, 5 }, { GPIOB, 12, 5 }, { GPIOB, 13, 5 },
        { GPIOB, 14, 5 }, { GPIOB, 15, 5 }, { GPIOC, 10, 6 }, { GPIOD, 2, 6 }, { GPIOC, 12, 6 } };
    for (unsigned i = 0; i < sizeof p / sizeof p[0]; i++) if (on) pin_af(p[i].g, p[i].n, p[i].af, false); else pin_float(p[i].g, p[i].n);
}

void audio_start(void) {
    if (running || !clocks_ok()) return;
    memset(woof, 0, sizeof woof); memset(front, 0, sizeof front); memset(phones, 0, sizeof phones); memset(aux, 0, sizeof aux);
    MODIFY_REG(RCC->CCIPR3, RCC_CCIPR3_SPI1SEL | RCC_CCIPR3_SPI2SEL | RCC_CCIPR3_SPI3SEL, 1u << RCC_CCIPR3_SPI1SEL_Pos | 1u << RCC_CCIPR3_SPI2SEL_Pos | 1u << RCC_CCIPR3_SPI3SEL_Pos);
    RCC->APB2ENR |= RCC_APB2ENR_SPI1EN; RCC->APB1LENR |= RCC_APB1LENR_SPI2EN | RCC_APB1LENR_SPI3EN;
    (void)RCC->APB1LENR;
    i2s_setup(SPI1, false, false, 8);
    i2s_setup(SPI3, false, false, 8);
    i2s_setup(SPI2, true, true, 2);
    pins(true);
    for (int i = 0; i < 4; i++) dma_start(i);
    NVIC_SetPriority(GPDMA1_Channel3_IRQn, 2);
    NVIC_EnableIRQ(GPDMA1_Channel3_IRQn);
    for (int i = 0; i < 4; i++) line[i].ch->CCR |= DMA_CCR_EN;
    // the front bus last: its receive side is the last to finish a block, and that is what starts the sound calculation
    SPI1->CR1 = SPI_CR1_SPE; SPI3->CR1 = SPI_CR1_SPE; SPI2->CR1 = SPI_CR1_SPE;
    __disable_irq();
    SPI1->CR1 |= SPI_CR1_CSTART; SPI3->CR1 |= SPI_CR1_CSTART; SPI2->CR1 |= SPI_CR1_CSTART;
    __enable_irq();
    running = true;
}

void audio_stop(void) {
    running = false;
    NVIC_DisableIRQ(GPDMA1_Channel3_IRQn);
    pins(false);
    for (int i = 0; i < 4; i++) line[i].ch->CCR = DMA_CCR_SUSP;
    for (int i = 0; i < 4; i++) { for (int n = 0; n < 10000 && !(line[i].ch->CSR & (DMA_CSR_SUSPF | DMA_CSR_IDLEF)); n++) { } line[i].ch->CCR = DMA_CCR_RESET; }
    RCC->APB2RSTR |= RCC_APB2RSTR_SPI1RST; RCC->APB2RSTR &= ~RCC_APB2RSTR_SPI1RST;
    RCC->APB1LRSTR |= RCC_APB1LRSTR_SPI2RST | RCC_APB1LRSTR_SPI3RST; RCC->APB1LRSTR &= ~(RCC_APB1LRSTR_SPI2RST | RCC_APB1LRSTR_SPI3RST);
}

void GPDMA1_Channel3_IRQHandler(void) {
    static int32_t usb[2 * BLOCK];
    static trim_t trim;
    uint32_t t = DWT->CYCCNT, f = CH_AUX->CSR;
    CH_AUX->CFCR = 0x7F00;
    if (!(f & (DMA_CSR_HTF | DMA_CSR_TCF))) return;
    int h = f & DMA_CSR_TCF ? 2 * BLOCK : 0;                   // the half that has just played, and can be filled again
    bool u = usb_take(usb, BLOCK) || usb_playing();
    if (u) {
        int ppm = (int)trim_run(&trim, usb_level(), USB_TARGET);
        uint32_t n = (uint32_t)((int)PLL2_FRAC + (ppm * 100) / 248);
        if (RCC->PLL2FRACR >> RCC_PLL2FRACR_PLL2FRACN_Pos != n) {
            RCC->PLL2CFGR &= ~RCC_PLL2CFGR_PLL2FRACEN;
            RCC->PLL2FRACR = n << RCC_PLL2FRACR_PLL2FRACN_Pos;
            RCC->PLL2CFGR |= RCC_PLL2CFGR_PLL2FRACEN;
        }
    }
    app_audio_source(u ? usb : 0, aux + h, front + h, woof + h, phones + h);
    t = DWT->CYCCNT - t;
    if (t > cpu_max) cpu_max = t;
}
uint32_t audio_load_pct(void) { uint32_t m = cpu_max; cpu_max = 0; return m / (SystemCoreClock / 1000 / 100); }
