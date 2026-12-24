// USB sound card: USB Audio 1.0, so no driver on any system. 48 kHz, 24 bit, stereo, with the computer's volume and mute.
// The computer sets the pace and the audio PLL follows it (adaptive endpoint)
#include "app.h"
#include "board.h"
#include "hal.h"
#include "tusb.h"

enum { ITF_CONTROL, ITF_STREAM, ITF_COUNT };
enum { ID_IN = 1, ID_FEATURE = 2, ID_OUT = 3, EP_AUDIO = 0x01 };
enum { VOL_LOW = -60 * 256, VOL_STEP = 256 };

static int16_t vol[3];
static bool mute[3], started, primed;
static volatile uint32_t last_packet;
static volatile bool streaming;

// ---- descriptors. TEST numbers: 0x1209/0x0001 is pid.codes' number for private tests. It must not be used in anything sold or given away ----
static const tusb_desc_device_t device = { .bLength = sizeof(tusb_desc_device_t), .bDescriptorType = TUSB_DESC_DEVICE, .bcdUSB = 0x0200, .bDeviceClass = TUSB_CLASS_MISC,
    .bDeviceSubClass = MISC_SUBCLASS_COMMON, .bDeviceProtocol = MISC_PROTOCOL_IAD, .bMaxPacketSize0 = 64, .idVendor = 0x1209, .idProduct = 0x0001, .bcdDevice = 0x0001,
    .iManufacturer = 1, .iProduct = 2, .iSerialNumber = 0, .bNumConfigurations = 1 };

#define AC_LEN (TUD_AUDIO10_DESC_INPUT_TERM_LEN + TUD_AUDIO10_DESC_FEATURE_UNIT_LEN(2) + TUD_AUDIO10_DESC_OUTPUT_TERM_LEN)
#define TOTAL  (TUD_CONFIG_DESC_LEN + 8 + TUD_AUDIO10_DESC_STD_AC_LEN + TUD_AUDIO10_DESC_CS_AC_LEN(1) + AC_LEN + 2 * TUD_AUDIO10_DESC_STD_AS_LEN + TUD_AUDIO10_DESC_CS_AS_INT_LEN + \
                TUD_AUDIO10_DESC_TYPE_I_FORMAT_LEN(1) + TUD_AUDIO10_DESC_STD_AS_ISO_EP_LEN + TUD_AUDIO10_DESC_CS_AS_ISO_EP_LEN)
static const uint8_t config[] = {
    // it says 500 mA from the bus. The charger's own limit is about that until a USB-C source has agreed to more
    TUD_CONFIG_DESCRIPTOR(1, ITF_COUNT, 0, TOTAL, TUSB_DESC_CONFIG_ATT_SELF_POWERED, 500),
    8, TUSB_DESC_INTERFACE_ASSOCIATION, ITF_CONTROL, ITF_COUNT, TUSB_CLASS_AUDIO, AUDIO_SUBCLASS_UNDEFINED, AUDIO_FUNC_PROTOCOL_CODE_UNDEF, 0,
    TUD_AUDIO10_DESC_STD_AC(ITF_CONTROL, 0, 0),
    TUD_AUDIO10_DESC_CS_AC(0x0100, AC_LEN, ITF_STREAM),
    TUD_AUDIO10_DESC_INPUT_TERM(ID_IN, AUDIO_TERM_TYPE_USB_STREAMING, 0, 2, 0x0003, 0, 0),
    TUD_AUDIO10_DESC_FEATURE_UNIT(ID_FEATURE, ID_IN, 0, 0x0001, 0x0002, 0x0002),       // mute for all, volume per channel
    TUD_AUDIO10_DESC_OUTPUT_TERM(ID_OUT, AUDIO_TERM_TYPE_OUT_GENERIC_SPEAKER, 0, ID_FEATURE, 0),
    TUD_AUDIO10_DESC_STD_AS_INT(ITF_STREAM, 0, 0, 0),
    TUD_AUDIO10_DESC_STD_AS_INT(ITF_STREAM, 1, 1, 0),
    TUD_AUDIO10_DESC_CS_AS_INT(ID_IN, 1, AUDIO10_DATA_FORMAT_TYPE_I_PCM),
    TUD_AUDIO10_DESC_TYPE_I_FORMAT(2, 3, 24, 48000),
    TUD_AUDIO10_DESC_STD_AS_ISO_EP(EP_AUDIO, 0x09, CFG_TUD_AUDIO_FUNC_1_EP_OUT_SZ_MAX, 1, 0),
    TUD_AUDIO10_DESC_CS_AS_ISO_EP(0, AUDIO10_CS_AS_ISO_DATA_EP_LOCK_DELAY_UNIT_UNDEFINED, 0),
};
_Static_assert(sizeof config == TOTAL, "descriptor length");
const uint8_t *tud_descriptor_device_cb(void) { return (const uint8_t *)&device; }
const uint8_t *tud_descriptor_configuration_cb(uint8_t i) { (void)i; return config; }
const uint16_t *tud_descriptor_string_cb(uint8_t i, uint16_t lang) {
    (void)lang;
    static uint16_t s[32];
    static const char *const name[] = { 0, "Desk speaker", "Desk speaker" };
    int n = 0;
    if (i == 0) s[++n] = 0x0409;
    else if (i < 3) while (name[i][n]) { s[n + 1] = (uint16_t)name[i][n]; n++; }
    else return 0;
    s[0] = (uint16_t)(TUSB_DESC_STRING << 8 | (2 * n + 2));
    return s;
}

// ---- volume and mute ----
static void tell(void) { app_usb_volume((vol[1] < vol[2] ? vol[1] : vol[2]) / 256.0f, mute[0]); }
bool tud_audio_get_req_entity_cb(uint8_t port, tusb_control_request_t const *r) {
    uint8_t ch = TU_U16_LOW(r->wValue), sel = TU_U16_HIGH(r->wValue), id = TU_U16_HIGH(r->wIndex);
    if (id != ID_FEATURE || ch > 2) return false;
    if (sel == AUDIO10_FU_CTRL_MUTE && r->bRequest == AUDIO10_CS_REQ_GET_CUR) return tud_audio_buffer_and_schedule_control_xfer(port, r, &mute[ch], 1);
    if (sel != AUDIO10_FU_CTRL_VOLUME) return false;
    int16_t v;
    switch (r->bRequest) {
        case AUDIO10_CS_REQ_GET_CUR: v = vol[ch]; break;
        case AUDIO10_CS_REQ_GET_MIN: v = VOL_LOW; break;
        case AUDIO10_CS_REQ_GET_MAX: v = 0; break;
        case AUDIO10_CS_REQ_GET_RES: v = VOL_STEP; break;
        default: return false;
    }
    return tud_audio_buffer_and_schedule_control_xfer(port, r, &v, 2);
}
bool tud_audio_set_req_entity_cb(uint8_t port, tusb_control_request_t const *r, uint8_t *d) {
    (void)port;
    uint8_t ch = TU_U16_LOW(r->wValue), sel = TU_U16_HIGH(r->wValue), id = TU_U16_HIGH(r->wIndex);
    if (id != ID_FEATURE || ch > 2 || r->bRequest != AUDIO10_CS_REQ_SET_CUR) return false;
    if (sel == AUDIO10_FU_CTRL_MUTE && r->wLength == 1) mute[ch] = d[0];
    else if (sel == AUDIO10_FU_CTRL_VOLUME && r->wLength == 2) { int16_t v = (int16_t)(d[0] | d[1] << 8); vol[ch] = v > 0 ? 0 : v < VOL_LOW ? VOL_LOW : v; }
    else return false;
    tell();
    return true;
}
bool tud_audio_set_itf_cb(uint8_t port, tusb_control_request_t const *r) { (void)port; streaming = TU_U16_LOW(r->wValue) == 1; return true; }
bool tud_audio_set_itf_close_ep_cb(uint8_t port, tusb_control_request_t const *r) { (void)port; (void)r; streaming = false; return true; }
bool tud_audio_rx_done_isr(uint8_t a, uint16_t n, uint8_t b, uint8_t c, uint8_t d) { (void)a; (void)b; (void)c; (void)d; if (n) last_packet = now_ms(); return true; }

// ---- data, from the audio interrupt ----
int usb_level(void) { return tud_audio_available() / 6; }
bool usb_playing(void) { return started && streaming && now_ms() - last_packet < 100; }
int usb_take(int32_t *out, int frames) {
    static uint8_t raw[6 * 48];
    int got = 0;
    if (!usb_playing()) primed = false;
    else {
        int n = usb_level();
        while (n >= 2 * USB_TARGET && tud_audio_read(raw, sizeof raw)) n = usb_level();      // it filled up while nobody listened
        if (n >= USB_TARGET) primed = true;
        else if (n < frames) primed = false;                   // ran dry: collect some again
        if (primed && tud_audio_read(raw, (uint16_t)(6 * frames)) == 6 * frames) got = frames;
    }
    for (int i = 0; i < 2 * frames; i++) out[i] = got ? (int32_t)((uint32_t)raw[3 * i] << 8 | (uint32_t)raw[3 * i + 1] << 16 | (uint32_t)raw[3 * i + 2] << 24) : 0;
    return got;
}

// ---- start, plug ----
uint32_t tusb_time_millis_api(void) { return now_ms(); }
void USB_DRD_FS_IRQHandler(void) { tusb_int_handler(0, true); }
void usb_start(void) {
    if (!clocks_ok()) return;
    MODIFY_REG(RCC->CCIPR4, RCC_CCIPR4_USBSEL, 1u << RCC_CCIPR4_USBSEL_Pos);
    RCC->APB2ENR |= RCC_APB2ENR_USBEN;
    (void)RCC->APB2ENR;
    pin_af(GPIOA, 11, 10, false); pin_af(GPIOA, 12, 10, false);
    static const tusb_rhport_init_t init = { .role = TUSB_ROLE_DEVICE, .speed = TUSB_SPEED_FULL };
    NVIC_SetPriority(USB_DRD_FS_IRQn, 1);                      // above the audio interrupt: a packet must not wait 0.3 ms
    started = tusb_init(0, &init);
    tud_disconnect();
}
void usb_attach(bool on) {
    if (!started) return;
    if (on) tud_connect();
    else { tud_disconnect(); streaming = false; }
}
void usb_poll(void) { if (started) tud_task(); }
