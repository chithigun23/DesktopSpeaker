"""MCU, radio, controls and aux input sheets."""
from common import *

# port name, MCU pin number, direction seen from the MCU. The one list of what every MCU pin does
MCU = {
    # left side of the symbol
    8: ("I2S1_CK_R", "tag"), 9: ("I2S1_WS_R", "tag"), 10: ("I2S1_SDI", "input"), 11: ("I2S1_SDO_R", "tag"),
    24: ("AMP_PDN_N", "output"), 25: ("AMP_FAULT_N", "input"), 37: ("I2S2_MCK_R", "tag"), 38: ("ESP_EN", "output"), 39: ("ESP_IO0", "output"),
    40: ("CHG_INT_N", "input"), 51: ("I2S3_CK_R", "tag"), 52: ("PD_SDA", "bidirectional"), 53: ("I2S3_SDO_R", "tag"), 2: ("BTN_POWER_N", "input"), 3: ("CHG_CE_N", "output"),
    54: ("I2S3_WS_R", "tag"),
    # right side
    14: ("LED_R_N", "output"), 15: ("LED_G_N", "output"), 16: ("PLUG_EVENT", "input"), 17: ("AUX_DET", "input"), 20: ("DAC_UNMUTE", "output"),
    21: ("HP_EN", "output"), 22: ("ENC_A", "input"), 23: ("ENC_B", "input"), 41: ("EN_5V", "output"), 42: ("ESP_RX", "output"), 43: ("ESP_TX", "input"), 44: ("USB_DM", "bidirectional"), 45: ("USB_DP", "bidirectional"),
    46: ("SWDIO", "tag"), 49: ("SWCLK", "tag"), 50: ("BAL_DET", "input"), 26: ("BTN_ENC_N", "input"), 27: ("HP35_DET", "input"), 28: ("HP635_DET", "input"),
    55: ("SWO", "tag"), 57: ("PD_SCL", "output"), 58: ("I2C_SCL", "output"), 59: ("I2C_SDA", "bidirectional"), 61: ("HP_RELAY", "output"),
    29: ("LED_B_N", "output"), 33: ("I2S2_WS_R", "tag"), 34: ("I2S2_CK_R", "tag"), 35: ("I2S2_SDI", "input"), 36: ("I2S2_SDO_R", "tag"),
}
SERIES = ["I2S1_CK", "I2S1_WS", "I2S1_SDO", "I2S2_CK", "I2S2_WS", "I2S2_SDO", "I2S2_MCK", "I2S3_CK", "I2S3_WS", "I2S3_SDO"]


@sheet("MCU", "Main controller: USB audio, crossover and EQ, all audio clocks")
def _(s):
    s.text(5, 6, "The MCU is the I2S clock master for everything. Its audio PLL is trimmed by firmware to follow USB or the radio, so no sample-rate converter is needed.\n"
                 "I2S1: to the woofer amplifier, and from the radio. I2S2: to the left and right amplifier, and from the aux input. I2S3: to the headphone DAC.")
    u = s.sym("MCU_ST_STM32H5:STM32H503RBTx", "U", "STM32H503RBT6", 78, 52, fp="Package_QFP:LQFP-64_10x10mm_P0.5mm", mpn="STM32H503RBT6", rp=(79.6, 70.6, "left"), vp=(79.6, 71.4, "left"))
    pins(s, u, P3V3=(1, 13, 19, 32, 48, 64), GND=(12, 18, 31, 47, 63), NRST=7, BOOT0=60, HSE_IN=5, HSE_OUT=6, VCAP1=30, VCAP2=62)
    for p, (net, kind) in MCU.items():
        s.pin(net, u, p)
        x, y = u.p(p); side = -1 if x < 78 else 1
        if kind == "tag":
            s.tag(net, x + 14 * side, y, x)
        else:
            s.w((x, y), (x + 3 * side, y)); s.port(net, x + 3 * side, y, "l" if side < 0 else "r", kind)
    s.nc(u, 4)
    s.pin("EXP_INT_N", u, 56); x, y = u.p(56); s.tag("EXP_INT_N", x + 14 * (-1 if x < 78 else 1), y, x)   # PB4 has a pull-up from reset, so it may only go to a line that idles high
    for n, p in (("NRST", 7), ("BOOT0", 60), ("HSE_IN", 5), ("HSE_OUT", 6), ("VCAP1", 30), ("VCAP2", 62)):
        x, y = u.p(p); s.tag(n, x - 7, y, x)
    # supply pins along the top, grounds along the bottom
    s.w((76, 34), (76, 32), (142, 32)); s.w((76, 32), (74, 32)); pwr(s, "+3V3", 74, 32)
    for x in (77, 78, 79, 80, 81):
        s.w((x, 34), (x, 32))
    for i, (v, f) in enumerate([("100nF 16V", C0603)] * 4 + [("1uF 16V", C0603), ("10uF 10V", C0603)] + [("100nF 16V", C0603)] * 2):
        s.v("C", v, 100 + 6 * i, 32, "+3V3", "GND", gnd=True, fp=f, note="X7R, one 100 nF at each VDD pin" if i < 4 else "1 uF at VDDA" if i == 4 else "Bulk" if i == 5 else "X7R, at VDDA" if i == 6 else "X7R, at VBAT")
    s.w((78, 70), (79, 70)); s.gnd(78, 70)

    # start-up parts
    s.text(8, 13.4, "Clock, reset and core supply", 1.6, True)
    c = s.sym("Device:Crystal_GND24", "Y", "24MHz 8pF", 16, 20, fp="Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm", mpn="CX3225FB24000D0FZZH1", rp=(16, 17.4, None), vp=(16, 18.1, None),
              note="8 pF load on purpose. At 40 ohm (Kyocera's limit) it needs about 0.32 mA/V to start; the MCU allows 1.5 mA/V at most. An 18 pF one needs too much")
    pins(s, c, HSE_IN=1, HSE_OUT=3, GND=(2, 4)); s.gnd(16, 22)
    s.tag("HSE_IN", 6, 20, 10); s.w((10, 20), (14.5, 20)); s.w((17.5, 20), (22, 20)); s.tag("HSE_OUT", 29, 20, 22)
    s.v("C", "10pF 50V", 10, 20, "HSE_IN", "GND", gnd=True, note="C0G"); s.v("C", "10pF 50V", 22, 20, "HSE_OUT", "GND", gnd=True, note="C0G")
    s.tag("NRST", 6, 30, 10); s.v("C", "100nF 16V", 10, 30, "NRST", "GND", gnd=True)
    s.tag("BOOT0", 18, 30, 22); s.v("R", "10k", 22, 30, "BOOT0", "GND", gnd=True, note="Start from flash")
    s.tag("VCAP1", 6, 39, 10); s.v("C", "2.2uF 10V", 10, 39, "VCAP1", "GND", gnd=True, fp=C0603, note="X7R, at pin 30. Core supply, 2 x 2.2 uF as the data sheet asks")
    s.tag("VCAP2", 18, 39, 22); s.v("C", "2.2uF 10V", 22, 39, "VCAP2", "GND", gnd=True, fp=C0603, note="X7R, at pin 62")

    s.text(8, 47.4, "Programming and debug", 1.6, True)
    j = s.sym("Connector:TC2050", "J", "TC2050-IDC-NL", 18, 55, fp="Connector:Tag-Connect_TC2050-IDC-NL_2x05_P1.27mm_Vertical", mpn="none (pads only)",
              note="Chithi's choice: one cable for every board. Legless, so it needs the cable's clip or a hand. Pin order of ARM's 10-pin plug and of Tag-Connect's TC2050-ARM2010 adapter, so a 20-pin ST-LINK/V2 fits through that adapter",
              rp=(15.6, 59.9, "left"), vp=(15.6, 60.7, "left"))
    pins(s, j, P3V3=1, SWDIO=2, GND=(3, 5, 9), SWCLK=4, SWO=6, BOOT0=7, NRST=10)
    s.nc(j, 8)   # TDI in that order: a debugger may drive it, and SWD does not use it
    x, y = j.p(1); s.w((x, y), (x - 2, y)); pwr(s, "+3V3", x - 2, y)
    for p, r in ((3, False), (5, False), (9, True)):
        s.gnd_side(*j.p(p), right=r)
    for n, p, d in (("SWDIO", 2, -5), ("SWCLK", 4, -5), ("SWO", 6, 5), ("BOOT0", 7, 5), ("NRST", 10, 5)):
        x, y = j.p(p); s.tag(n, x + d, y, x)
    s.text(8, 63, "Loading over USB: join pins 1 and 7 of the cable while plugging in USB. The MCU then starts ST's own USB loader.\n"
                  "Pin 1 only tells the debugger the supply voltage. Leave it open if the debugger puts out 3.3 V there.")

    s.text(116, 47.4, "Series resistors, at the MCU", 1.6, True)
    for i, n in enumerate(SERIES):
        y = 52 + 3 * i
        s.w((123, y), (126.5, y)); s.tag(n + "_R", 119, y, 123); across(s, "R", "33R", 128, y, n + "_R", n)
        s.w((129.5, y), (133, y)); s.port(n, 133, y, "r", "output")

    s.text(8, 77.4, "Pull-ups, and safe states while the MCU sleeps or starts", 1.6, True)
    ups = [("I2C_SCL", "4.7k"), ("I2C_SDA", "4.7k"), ("AMP_FAULT_N", "10k"), ("CHG_INT_N", "100k")]
    pwr(s, "+3V3", 10, 82); s.w((10, 82), (10 + 9 * 3, 82))
    for i, (n, v) in enumerate(ups):
        x = 10 + 9 * i
        s.v("R", v, x, 82, "+3V3", n); s.w((x, 85), (x, 86)); s.tag(n, x, 86)
    dn = [("AMP_PDN_N", "Amplifiers off"), ("EN_5V", "5 V off"), ("ESP_EN", "Radio off"), ("HP_EN", "Headphone supply off"), ("HP_RELAY", "Headphones disconnected"), ("DAC_UNMUTE", "DAC muted")]
    for i, (n, why) in enumerate(dn):
        x = 52 + 11 * i
        s.tag(n, x - 6.5, 83, x); s.v("R", "100k", x, 83, n, "GND", gnd=True, note=why)
    s.text(116, 82.4, "Expansion plug: screen, sensor or anything else on I2C", 1.6, True)
    j = s.sym("DS2:505575-0671", "J", "EXPANSION", 130, 90, mpn="505575-0671", fp="DS2:Molex_Micro-Lock_Plus_505575-0671_1x06-1MP_P2.00mm_Vertical", rp=(131.6, 89.2, "left"), vp=(131.6, 90, "left"),
              note="Micro-Lock Plus 2.0 mm, upright. Pin 1 SDA, 2 +3.3 V (always on), 3 GND, 4 SCL, 5 interrupt, active low (MCU pin PB4), 6 +5 V (only while the speaker is on). SDA and SCL are kept apart by the supply, as the I2C specification asks for a cable over 10 cm. The addresses 0x4C, 0x4D and 0x6B are taken. Up to 300 mA from each supply. Housing 505570-0601, crimps 505572-1000. 6 ways: no other plug in the speaker has 6")
    pins(s, j, P3V3=2, GND=(3, "MP"), EXP_SCL=4, EXP_SDA=1, EXP_INT_N=5, P5V=6); s.gnd(*j.p("MP"))
    x, y = j.p(2); s.w((x, y), (x - 9, y)); pwr(s, "+3V3", x - 9, y); s.gnd_side(*j.p(3), right=False)
    for n, p in (("EXP_SDA", 1), ("EXP_SCL", 4), ("EXP_INT_N", 5)):
        x, y = j.p(p); s.tag(n, x - 6, y, x)
    x, y = j.p(6); s.w((x, y), (x - 9, y)); pwr(s, "+5V", x - 9, y)
    pwr(s, "+3V3", 140, 87); s.v("C", "10uF 10V", 140, 87, "+3V3", "GND", gnd=True, fp=C0603, note="At the expansion plug").late = True; j.late = True
    for n, y in (("SDA", 90), ("SCL", 93)):
        s.tag("I2C_" + n, 104, y, 108.5); across(s, "R", "100R", 110, y, "I2C_" + n, "EXP_" + n, fp=R0603, note="Protects the speaker's own bus from what is plugged in").late = 2; s.tag("EXP_" + n, 116, y, 111.5)
    s.text(95, 97.2, "Add-ons: the I2C side must run on 3.3 V from pin 2.\nUse +5 V only for loads such as a backlight.")
    s.text(8, 97, "Order for the firmware: EN_5V on, wait for +3V3A, then start I2S2 and I2S3 and set HP_EN, DAC_UNMUTE, and HP_RELAY last. Reverse the order before standby.\n"
                  "The aux converter, the DAC and the headphone supply chip must not be driven while +5V and +3V3A are off.")
    s.text(8, 92, "The radio is programmed through this MCU: it holds ESP_IO0 low, pulses ESP_EN and passes USB data to the radio's serial port.\n"
                  "So one USB-C socket updates both chips, and the radio needs no programming connector of its own.")


@sheet("Radio", "Bluetooth and Wi-Fi radio (ESP32)", "A4")
def _(s):
    s.text(5, 6, "The radio receives Bluetooth audio (A2DP) and sends it to the MCU over I2S. It is an I2S slave, so the MCU sets the clock and the radio reports its buffer level by serial.\n"
                 "ESP_EN low switches it off completely. Keep copper and metal away from the antenna end of the module.")
    u = s.sym("RF_Module:ESP32-WROOM-32E", "U", "ESP32-WROOM-32E-N4", 56, 38, fp="DS2:ESP32-WROOM-32E_Drill0.3", mpn="ESP32-WROOM-32E-N4", rp=(57.4, 53, "left"), vp=(57.4, 53.8, "left"))
    pins(s, u, P3V3=2, GND="[1,15,38,39]", EN_RC=3, ESP_IO0=25, ESP_TX=35, ESP_RX=34, I2S1_WS=10, I2S1_CK=11, I2S1_SDI=36)
    s.nc(u, 4, 5, 6, 12, 13, 14, 16, 23, 24, 26, 27, 28, 29, 30, 31, 33, 37)
    s.gnd(56, 52)
    pwr(s, "+3V3", 34, 18); s.w((34, 18), (56, 18), (56, 24))
    s.v("C", "22uF 10V", 34, 18, "+3V3", "GND", gnd=True, fp=C0805, note="X5R. Radio bursts reach about 500 mA"); s.v("C", "100nF 16V", 43, 18, "+3V3", "GND", gnd=True, note="X7R, at pin 2")
    x, y = u.p(3); s.w((x, y), (36.5, y)); s.w((33.5, y), (30, y)); s.port("ESP_EN", 30, y, "l", "input")
    s.v("C", "1uF 10V", 43, y, "EN_RC", "GND", gnd=True, fp=C0603, note="With the 10k: Espressif's start-up delay. Hold ESP_EN low for 50 ms to reset")
    x, y = u.p(25); s.w((x, y), (80, y)); s.port("ESP_IO0", 80, y, "r", "input")
    s.v("R", "10k", 74, y - 3, "+3V3", "ESP_IO0", note="Normal start"); pwr(s, "+3V3", 74, y - 3)
    across(s, "R", "10k", 35, u.p(3)[1], "ESP_EN", "EN_RC", note="The MCU pin must not charge 1 uF directly")
    for n, p, k in (("ESP_TX", 35, "output"), ("ESP_RX", 34, "input"), ("I2S1_SDI", 36, "output"), ("I2S1_WS", 10, "input"), ("I2S1_CK", 11, "input")):
        x, y = u.p(p); s.w((x, y), (66, y)); s.port(n, 66, y, "r", k)
    s.text(86, 24.4, "Microphone plug, not fitted for now", 1.6, True)
    for n, p in (("MIC_SD", 7), ("MIC_CK_R", 8), ("MIC_WS_R", 9)):
        s.pin(n, u, p); x, y = u.p(p); s.tag(n, x + 6, y, x)
    late = []
    for n, y in (("MIC_CK", 28), ("MIC_WS", 31)):
        s.tag(n + "_R", 86, y, 90.5); late.append(across(s, "R", "33R", 92, y, n + "_R", n, note="At the radio module")); s.tag(n, 98, y, 93.5)
    j = s.sym("DS2:505575-0771", "J", "MICROPHONE", 101, 40, mpn="505575-0771", fp="DS2:Molex_Micro-Lock_Plus_505575-0771_1x07-1MP_P2.00mm_Vertical", dnp=True, rp=(102.6, 39.2, "left"), vp=(102.6, 40, "left"),
              note="Not fitted: solder it on when a microphone is wanted. For a digital I2S microphone, for calls. Pin 1 +3.3 V, 2 GND, 3 bit clock, 4 GND, 5 word clock, 6 data, 7 GND. The radio drives it with its second I2S port: IO32, IO33, IO35. Housing 505570-0701, crimps 505572-1000. 7 ways: no other plug in the speaker has 7")
    pins(s, j, P3V3=1, GND=(2, 4, 7, "MP"), MIC_CK=3, MIC_WS=5, MIC_SD=6); s.gnd(*j.p("MP"))
    x, y = j.p(1); s.w((x, y), (x - 3, y)); pwr(s, "+3V3", x - 3, y)
    late.append(j)
    for p in (2, 4, 7):
        s.gnd_side(*j.p(p), right=False)
    for n, p in (("MIC_CK", 3), ("MIC_WS", 5), ("MIC_SD", 6)):
        x, y = j.p(p); s.tag(n, x - 6, y, x)
    pwr(s, "+3V3", 84, 37); late.append(s.v("C", "100nF 16V", 84, 37, "+3V3", "GND", gnd=True, note="X7R, at the microphone plug"))
    for o in late:
        o.late = True
    s.text(8, 62, "IO2, IO5, IO12 and IO15 set the start-up mode. They are left open, so the module's own pulls choose the normal one.")


@sheet("Controls", "Volume knob, power button and status light", "A4")
def _(s):
    s.text(5, 6, "The power button wakes the MCU from standby, so its pull-up is on the always-on 3.3 V and is weak. The knob's pull-ups are on the switched supply:\n"
                 "a knob can rest with its contacts closed, and that must not drain the battery.")
    e = s.sym("DS2:EC11E_Encoder", "SW", "EC11E15244G1", 60, 24, mpn="EC11E15244G1", note="Fallback at LCSC: EC11E18244AU (v1)", rp=(60, 20.6, None), vp=(60, 21.4, None))
    pins(s, e, ENC_A="A", ENC_B="B", GND=("C", "MP", "S2"), BTN_ENC_N="S1")
    s.w((57, 24), (54, 24), (54, 29)); s.gnd(54, 29); s.gnd(60, 27)
    s.w((57, 23), (24, 23)); s.w((57, 25), (56, 25), (56, 33), (24, 33))
    for n, y in (("ENC_A", 23), ("ENC_B", 33)):
        s.v("R", "10k", 44, y - 3, "+3V3A", n); pwr(s, "+3V3A", 44, y - 3)
        s.v("C", "10nF 50V", 32, y, n, "GND", gnd=True, note="Removes contact bounce")
    s.port("ENC_A", 24, 23, "l", "output"); s.port("ENC_B", 24, 33, "l", "output")
    s.w((63, 25), (66, 25), (66, 29)); s.gnd(66, 29)
    s.w((63, 23), (92, 23)); s.port("BTN_ENC_N", 92, 23, "r", "output")
    s.v("R", "10k", 74, 20, "+3V3A", "BTN_ENC_N"); pwr(s, "+3V3A", 74, 20); s.v("C", "100nF 16V", 82, 23, "BTN_ENC_N", "GND", gnd=True)

    s.text(8, 41.4, "Power button", 1.6, True)
    b = s.sym("Switch:SW_Push", "SW", "1977066-1", 20, 48, mpn="1977066-1", fp="DS2:TE_1977066-1_Tact_RA_SMD", note="0 at Mouser, 1,679 at LCSC (C2972219), 2026-12-24", rp=(20, 45.8, None), vp=(20, 49.4, None))
    pins(s, b, GND=1, KEY=2); s.w((18, 48), (14, 48), (14, 50)); s.gnd(14, 50)
    s.w((22, 48), (30.5, 48)); across(s, "R", "1k", 32, 48, "KEY", "BTN_POWER_N"); s.w((33.5, 48), (52, 48)); s.port("BTN_POWER_N", 52, 48, "r", "output")
    s.v("R", "100k", 38, 45, "+3V3", "BTN_POWER_N", note="33 uA only while pressed"); pwr(s, "+3V3", 38, 45); s.v("C", "100nF 16V", 45, 48, "BTN_POWER_N", "GND", gnd=True)

    s.text(68, 41.4, "Status light", 1.6, True)
    d = s.sym("Device:LED_ABRG", "D", "150141M173100", 84, 50, mpn="150141M173100", fp="LED_SMD:LED_RGB_Wuerth-PLCC4_3.2x2.8mm_150141M173100",
              rp=(84, 53.6, None), vp=(84, 54.4, None), note="Pin 1 is the common anode, 2 blue, 3 red, 4 green (Wuerth drawing rev 2.9)")
    pins(s, d, P5V=1, K_R=3, K_G=4, K_B=2)
    s.w((86, 50), (91, 50)); pwr(s, "+5V", 91, 50)
    for n, k, p, v, y in (("LED_R_N", "K_R", 3, "680R", 46), ("LED_G_N", "K_G", 4, "390R", 50), ("LED_B_N", "K_B", 2, "390R", 54)):
        px, py = d.p(p); s.w((px, py), (80 if y != 50 else px, py), (80 if y != 50 else px, y), (76.5, y)); across(s, "R", v, 75, y, n, k)
        s.w((73.5, y), (70, y)); s.port(n, 70, y, "l", "input")
    s.text(66, 58, "The MCU pins pull low only (open drain). They stand 5 V.")


@sheet("Aux_in", "Aux input: 3.5 mm socket and audio converter", "A4")
def _(s):
    s.text(5, 6, "Line input up to 2 V RMS. The divider halves it, because the converter's full scale is 3 V peak to peak (1.06 V RMS). The converter is an I2S slave of the MCU.")
    j = s.sym("DS2:PJ-307", "J", "AUX IN", 12, 26.5, mpn="PJ-307", note="Same socket as v1, LCSC C2939173", rp=(9.6, 22, "left"), vp=(9.6, 22.8, "left"))
    pins(s, j, GND=1, JACK_R=2, AUX_SW=4, JACK_L=5); s.nc(j, 3)
    y = {p: j.p(p)[1] for p in (1, 2, 4, 5)}
    s.w((15, y[1]), (17, y[1]), (17, 23.5), (22, 23.5), (22, 24)); s.gnd(22, 24)
    s.tag("JACK_R", 19, y[2], 15); s.tag("AUX_SW", 19, y[4], 15); s.tag("JACK_L", 19, y[5], 15)
    e = s.sym("Device:D_TVS_Dual_AAC", "D", "PESD5V0S2BT", 14, 38, fp="Package_TO_SOT_SMD:SOT-23", mpn="PESD5V0S2BT,215", note="Works both ways, so it does not clip the signal. 0 at Mouser, 18,030 at LCSC (C49338)", rp=(14, 35.8, None), vp=(14, 36.6, None))
    pins(s, e, JACK_L=1, JACK_R=2, GND=3); s.gnd(14, 39.5); s.tag("JACK_L", 6.5, 38, 10.5); s.tag("JACK_R", 21.5, 38, 17.5); clamp(s, e, 9.5, 42)

    for ch, y0 in (("L", 20), ("R", 30)):
        s.tag("JACK_" + ch, 28, y0, 32.5); across(s, "R", "10k", 34, y0, "JACK_" + ch, "DIV_" + ch, note="1%")
        s.w((35.5, y0), (50.5, y0)); s.v("R", "10k", 39, y0, "DIV_" + ch, "GND", gnd=True, note="1%"); s.v("C", "330pF 50V", 45, y0, "DIV_" + ch, "GND", gnd=True, note="C0G. Keeps radio noise out")
        across(s, "C", "2.2uF 16V", 52, y0, "DIV_" + ch, "ADC_" + ch, fp=C0805, note="X7R")
    u = s.sym("DS2:PCM1808", "U", "PCM1808PWR", 72, 28, mpn="PCM1808PWR", rp=(75.4, 34.8, "left"), vp=(75.4, 35.6, "left"))
    pins(s, u, ADC_L=13, ADC_R=14, VREF=1, GND=(2, 5, 10, 11, 12), ADC_5V=3, P3V3A=4, I2S2_SDI=9, I2S2_CK=8, I2S2_WS=7, I2S2_MCK=6)
    s.w((53.5, 20), (60, 20), (60, 24), (65, 24)); s.w((53.5, 30), (57, 30), (57, 26), (65, 26))
    s.tag("VREF", 61, 29, 65)
    s.w((65, 31), (63, 31), (63, 33), (65, 33)); s.w((63, 32), (65, 32)); s.w((63, 33), (63, 36)); s.gnd(63, 36)
    s.gnd(70, 36) ; s.gnd(74, 36)
    for n, p, k in (("I2S2_SDI", 9, "output"), ("I2S2_CK", 8, "input"), ("I2S2_WS", 7, "input"), ("I2S2_MCK", 6, "input")):
        x, y1 = u.p(p); s.w((x, y1), (84, y1)); s.port(n, 84, y1, "r", k)
    s.w((70, 20), (70, 18)); s.tag("ADC_5V", 64, 18, 70); pwr(s, "+3V3A", 74, 20)
    s.text(8, 46.4, "Converter supplies", 1.6, True)
    pwr(s, "+5V", 6, 51); s.w((6, 51), (6.5, 51)); across(s, "R", "10R", 8, 51, "+5V", "ADC_5V", note="Keeps the 5 V converter's ripple out. 0.1 V drop"); s.w((9.5, 51), (12, 51)); s.tag("ADC_5V", 26, 51, 20); s.flag(16, 51, "ADC_5V")
    for net, x in (("ADC_5V", 12), ("+3V3A", 32)):
        if net[0] == "+":
            pwr(s, net, x, 51)
        s.w((x, 51), (x + 8, 51)); s.v("C", "100nF 16V", x, 51, net, "GND", gnd=True, note="X7R, at the pin"); s.v("C", "10uF 10V", x + 8, 51, net, "GND", gnd=True, fp=C0603)
    s.tag("VREF", 48, 51, 52); s.w((52, 51), (60, 51)); s.v("C", "100nF 16V", 52, 51, "VREF", "GND", gnd=True, note="X7R, at pin 1"); s.v("C", "10uF 10V", 60, 51, "VREF", "GND", gnd=True, fp=C0603)
    detect(s, 74, 48, "AUX_SW", "AUX_DET")


def detect(s, x, y, switch, out, dnp=False):
    """plug detect: the socket's switch is closed with no plug, so the line sits at the signal's 0 V. A plug opens it"""
    s.tag(switch, x, y, x + 4.5); across(s, "R", "47k", x + 6, y, switch, out, dnp=dnp)
    s.w((x + 7.5, y), (x + 21, y)); s.port(out, x + 21, y, "r", "output")
    s.v("R", "470k", x + 11, y - 3, "+3V3A", out, dnp=dnp, note="High = plug in"); pwr(s, "+3V3A", x + 11, y - 3)
    s.v("C", "1uF 16V", x + 16, y, out, "GND", gnd=True, fp=C0603, dnp=dnp, note="Averages the audio on the line to 0 V")
