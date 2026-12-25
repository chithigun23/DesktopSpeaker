"""Amplifier and headphone sheets."""
from common import *
from sheets_logic import detect

COIL = dict(fp="Inductor_SMD:L_Bourns_SRP6060FA", mpn="SRP6060FA-100M", note="10 uH, 7 A. TI asks for 10 uH or more above 12 V. SRP5030TA-100M is cheaper, due at Mouser 2027-01-12")


def amp(s, x, y, tag, i2s, mono):
    """TAS5825M. tag keeps this chip's net names apart. mono: both halves in parallel for the woofer"""
    N = lambda n: f"{tag}_{n}"
    u = s.sym("DS2:TAS5825MRHBR", "U", "TAS5825MRHBR", x, y, mpn="TAS5825MRHBR", rp=(x, y + 12.9, None), vp=(x, y + 13.7, None))
    ap, am, bp, bm = [N(k) for k in (("OP", "OP", "ON", "ON") if mono else ("AP", "AM", "BP", "BM"))]
    pins(s, u, SYS="[3,4,21,22]", GND="[5,20,25,26,31,32,33]", P3V3=6, AMP_PDN_N=17, AMP_FAULT_N=9, I2C_SCL=16, I2C_SDA=15,
         **{i2s + "_CK": 13, i2s + "_WS": 12, i2s + "_SDO": 14, N("ADR"): 8, N("VR"): 7, N("GVDD"): 18, N("AVDD"): 19,
            N("BAP"): 1, N("BAM"): 29, N("BBP"): 24, N("BBM"): 28})
    for net, p in ((ap, 2), (am, 30), (bp, 23), (bm, 27)):
        s.pin(net, u, p)
    s.nc(u, 10, 11); s.gnd(x + 8, y + 14)
    # supplies above
    s.w((x + 3, y - 13), (x + 3, y - 22), (x + 38, y - 22)); pwr(s, "SYS", x + 3, y - 22)
    caps = [("100nF 50V", C0402), ("22uF 25V", C1206), ("100nF 50V", C0402), ("22uF 25V", C1206)]
    for i, (v, f) in enumerate(caps):
        s.v("C", v, x + 8 + 6 * i, y - 22, "SYS", "GND", gnd=True, fp=f, note=("X7R" if f == C0402 else "X5R") + ". One of each at pins 3-4 and one of each at pins 21-22")
    polar(s, "100uF 35V", x + 32, y - 22, "SYS", "Capacitor_SMD:CP_Elec_6.3x5.8", "EEE-FT1V101AP", "Bulk"); polar(s, "100uF 35V", x + 38, y - 22, "SYS", "Capacitor_SMD:CP_Elec_6.3x5.8", "EEE-FT1V101AP", "Bulk")
    s.w((x - 3, y - 13), (x - 3, y - 20), (x - 17, y - 20)); pwr(s, "+3V3", x - 17, y - 20)
    s.v("C", "4.7uF 10V", x - 17, y - 20, "+3V3", "GND", gnd=True, fp=C0603, note="X5R"); s.v("C", "100nF 16V", x - 10, y - 20, "+3V3", "GND", gnd=True, note="X7R, at pin 6")
    # left side
    for n, p, k in ((i2s + "_CK", 13, "input"), (i2s + "_WS", 12, "input"), (i2s + "_SDO", 14, "input"), ("I2C_SDA", 15, "bidirectional"), ("I2C_SCL", 16, "input"), ("AMP_PDN_N", 17, "input"), ("AMP_FAULT_N", 9, "output")):
        px, py = u.p(p); s.w((px, py), (px - 3, py))
        if n.startswith("I2S"):
            s.port(n, px - 3, py, "l", k)
        else:
            s.tag(n, px - 8, py, px - 3)
    px, py = u.p(8); s.w((px, py), (x - 26, py)); s.v("R", "1.00k" if mono else "0R", x - 26, py, N("ADR"), "GND", gnd=True, note="Sets I2C address " + ("0x4D" if mono else "0x4C"))
    # internal supplies below
    s.w((x - 7, y + 14), (x - 7, y + 16), (x - 13, y + 16)); s.v("C", "1uF 16V", x - 13, y + 16, N("VR"), "GND", gnd=True, fp=C0603, note="X7R, at pin 7")
    s.w((x - 4, y + 14), (x - 4, y + 16)); s.v("C", "1uF 16V", x - 4, y + 16, N("GVDD"), "GND", gnd=True, fp=C0603, note="X7R, at pin 18")
    s.w((x + 4, y + 14), (x + 4, y + 16)); s.v("C", "1uF 16V", x + 4, y + 16, N("AVDD"), "GND", gnd=True, fp=C0603, note="X7R, at pin 19")
    # bootstrap capacitors between each BST and OUT pin
    for top, a, b in ((y - 11, N("BAP"), ap), (y - 6, am, N("BAM")), (y - 1, N("BBP"), bp), (y + 4, bm, N("BBM"))):
        s.w((x + 9, top), (x + 13, top)); s.w((x + 9, top + 3), (x + 13, top + 3)); s.v("C", "470nF 16V", x + 13, top, a, b, note="X7R")

    def leg(net, out, y0, yl):
        """output filter: coil, capacitor. y0: pin row, yl: filter row"""
        s.w((x + 13, y0), (x + 20, y0), (x + 20, yl), (x + 23.5, yl)); s.coil("10uH", x + 25, yl, net, out, **COIL)
        s.w((x + 26.5, yl), (x + 38, yl)); s.v("C", "680nF 50V", x + 31, yl, out, "GND", gnd=True, fp=C0805, note="X7R")

    def plug(name, a, b, ya, yb, yc, n=4):
        """a: speaker plus, always the last two pins. b: minus, pins 1 and 2. n: 5 for the woofer, so its cable does not fit a small speaker's plug"""
        j = s.sym(f"DS2:505578-0{n}71", "J", name, x + 43, yc, mpn=f"505578-0{n}71", fp=f"DS2:Molex_Micro-Lock_Plus_505578-0{n}71_1x0{n}-1MP_P2.00mm_Horizontal", note=f"Micro-Lock Plus 2.0 mm, 3.0 A at most per contact. Two contacts per wire: {'2.0' if n == 5 else '1.5'} A each at worst. Housing 505570-0{n}01, crimps 505572-1000, 22 AWG, not thinner" + (". 5-way so it cannot be swapped with a small speaker" if n == 5 else ""), rp=(x + 44.5, yc - 0.3, "left"), vp=(x + 44.5, yc + 0.5, "left"))
        pins(s, j, **{a: (n - 1, n), b: (1, 2)}); s.pin("GND", j, "MP"); s.gnd(*j.p("MP"))
        if n == 5:
            s.nc(j, 3)
        for y0, group in ((ya, (n, n - 1)), (yb, (1, 2))):      # the symbol has its last pin at the top
            s.w((x + 38, y0), (x + 38, j.p(group[1])[1]))
            for k in group:
                s.w((x + 38, j.p(k)[1]), j.p(k))

    if mono:
        s.w((x + 20, y - 8), (x + 20, y - 6)); s.w((x + 13, y - 8), (x + 20, y - 8)); s.w((x + 20, y + 2), (x + 20, y + 4)); s.w((x + 13, y + 2), (x + 20, y + 2))
        leg(N("OP"), "SPK_W_P", y - 6, y - 6); leg(N("ON"), "SPK_W_N", y + 4, y + 4)
        plug("WOOFER", "SPK_W_P", "SPK_W_N", y - 6, y + 4, y - 2, 5)
    else:
        leg(ap, "SPK_L_P", y - 8, y - 13); leg(am, "SPK_L_N", y - 6, y - 6); plug("LEFT", "SPK_L_P", "SPK_L_N", y - 13, y - 6, y - 11)
        leg(bp, "SPK_R_P", y + 2, y + 2); leg(bm, "SPK_R_N", y + 4, y + 9); plug("RIGHT", "SPK_R_P", "SPK_R_N", y + 2, y + 9, y + 6)


@sheet("Amplifiers", "Speaker amplifiers: left and right, and woofer")
def _(s):
    s.text(5, 6, "Both chips run straight from SYS, 12 to about 17 V. TAS5825M works up to 26.4 V.\n"
                 "The crossover and EQ run in the MCU, and each chip checks its own clocks, temperature and current.")
    s.text(60, 10.6, "Left and right: stereo, one bridge per speaker", 1.6, True)
    amp(s, 62, 36, "F", "I2S2", False)
    s.text(110, 60.6, "Speaker plugs: minus is pins 1 and 2 and plus the last two pins on all three, so LEFT and RIGHT cables are the same.\nTwo contacts share each wire's current. The woofer plug has 5 ways, so its cable cannot go into a small speaker's plug.")
    s.text(8, 98, "WARNING for the firmware: the woofer chip starts in stereo mode, which would short its two halves together.\nSet PBTL (register 0x02, bit 2) and read it back before it leaves deep sleep, and again after every\nPDN or supply reset.")
    s.text(60, 60.6, "Woofer: both halves in parallel (PBTL)", 1.6, True)
    amp(s, 62, 87, "W", "I2S1", True)
    s.text(8, 30, "Shared control lines", 1.6, True)
    for i, (n, k) in enumerate((("I2C_SCL", "input"), ("I2C_SDA", "bidirectional"), ("AMP_PDN_N", "input"), ("AMP_FAULT_N", "output"))):
        s.port(n, 18, 34 + 2 * i, "l", k); s.tag(n, 26, 34 + 2 * i, 18)


@sheet("Headphones", "Headphone output: DAC, buffers and sockets")
def _(s):
    s.text(5, 6, "2 V RMS into the HD 660S2 (300 ohm), and enough current for 32 ohm headphones. Output impedance is about 5 ohm. The relay connects the sockets only after the supplies have settled,\n"
                 "so there is no switch-on thump. The 4.4 mm socket is balanced: 4 V RMS. Use one socket at a time.")
    # DAC
    s.text(8, 11.4, "DAC", 1.6, True)
    u = s.sym("Audio:PCM5102A", "U", "PCM5102APWR", 30, 30, mpn="PCM5102APWR", rp=(32, 36.6, "left"), vp=(32, 37.4, "left"))
    pins(s, u, P3V3A=(1, 8, 20), GND=(3, 9, 10, 11, 12, 16, 19), I2S3_WS=15, I2S3_SDO=14, I2S3_CK=13, DAC_UNMUTE=17, CAPP=2, CAPM=4, VNEG=5, LDOO=18, DAC_L=6, DAC_R=7)
    for n, p in (("I2S3_WS", 15), ("I2S3_SDO", 14), ("I2S3_CK", 13), ("DAC_UNMUTE", 17)):
        px, py = u.p(p); s.w((px, py), (20, py)); s.port(n, 20, py, "l", "input")
    s.w((25, 29), (24, 29)); s.gnd_side(24, 29); s.w((25, 31), (24, 31), (24, 32), (25, 32)); s.gnd_side(24, 32)
    s.w((25, 34), (23, 34), (23, 38)); s.gnd(23, 38)
    s.w((29, 37), (31, 37)); s.gnd(30, 37)
    s.w((29, 24), (31, 24)); s.w((30, 24), (30, 16), (60, 16)); pwr(s, "+3V3A", 30, 16)
    for i, (v, f) in enumerate([("100nF 16V", C0603)] * 3 + [("10uF 10V", C0603)] * 2):
        s.v("C", v, 36 + 6 * i, 16, "+3V3A", "GND", gnd=True, fp=f, note="X7R, one at each supply pin" if i < 3 else "X5R")
    s.tag("DAC_L", 40, 26, 35); s.tag("DAC_R", 40, 27, 35)
    s.w((35, 29), (38, 29)); s.w((35, 32), (38, 32)); s.v("C", "2.2uF 10V", 38, 29, "CAPP", "CAPM", fp=C0603, note="X7R")
    s.w((35, 34), (47, 34)); s.w((47, 34), (55, 34)); s.v("C", "100nF 16V", 47, 34, "LDOO", "GND", gnd=True, note="X7R, at pin 18"); s.v("C", "10uF 10V", 55, 34, "LDOO", "GND", gnd=True, fp=C0603)
    s.w((35, 35), (38, 35)); s.v("C", "2.2uF 10V", 38, 35, "VNEG", "GND", gnd=True, fp=C0603, note="X7R")

    # split supply
    s.text(76, 11.4, "+4.5 V and -4.5 V", 1.6, True)
    q_ = s.sym("Regulator_SwitchedCapacitor:LM27762", "U", "LM27762DSSR", 96, 24, mpn="LM27762DSSR", rp=(97.6, 32.2, "left"), vp=(97.6, 33, "left"))
    pins(s, q_, P5V=3, PGOOD=1, GND=(4, 13), HP_EN=(8, 12), CP1=10, CM1=9, FBP=2, HPP=11, FBN=7, HPN=6, CPO=5)
    pwr(s, "+5V", 80, 22); s.w((80, 22), (92, 22)); s.v("C", "4.7uF 16V", 80, 22, "+5V", "GND", gnd=True, fp=C0805, note="X7R")
    s.tag("PGOOD", 87, 24, 92); s.tag("PGOOD", 66, 22, 71); s.v("R", "10k", 71, 22, "PGOOD", "GND", gnd=True, note="Power-good output is not used; TI says ground it")
    s.w((92, 25), (90, 25), (90, 26), (92, 26)); s.w((90, 26), (87, 26)); s.w((87, 26), (87, 29.5), (76, 29.5)); s.port("HP_EN", 76, 29.5, "l", "input")
    s.w((92, 28), (89, 28)); s.w((89, 31), (91, 31), (91, 30), (92, 30)); s.v("C", "1uF 16V", 89, 28, "CP1", "CM1", fp=C0603, rp=(85, 32, "left"), vp=(85, 32.8, "left"), note="X7R")
    s.w((96, 32), (97, 32)); s.gnd(96, 32)
    s.w((101, 22), (122, 22)); pwr(s, "+4V5", 122, 22); s.w((101, 24), (104, 24), (104, 25), (107, 25))
    s.v("R", "150k", 107, 22, "+4V5", "FBP", note="1%"); s.v("R", "54.9k", 107, 25, "FBP", "GND", gnd=True, note="1%. 1.2 V x (1 + 150/54.9) = 4.48 V")
    s.v("C", "2.2uF 10V", 114, 22, "+4V5", "GND", gnd=True, fp=C0603, note="X7R, at pin 11"); s.v("C", "4.7uF 16V", 122, 22, "+4V5", "GND", gnd=True, fp=C0805, note="X7R, at the buffer")
    s.tag("FBN", 104, 26, 101); s.w((101, 28), (105, 28), (105, 31), (112, 31)); pwr(s, "-4V5", 112, 31)
    s.w((101, 30), (103, 30), (103, 33)); s.v("C", "4.7uF 16V", 103, 33, "CPO", "GND", gnd=True, fp=C0805, note="X7R, at pin 5")
    s.w((133, 22), (149, 22)); pwr(s, "-4V5", 149, 22)
    s.v("R", "150k", 133, 22, "-4V5", "FBN", note="1%"); s.v("R", "56k", 133, 25, "FBN", "GND", gnd=True, note="1%. 1.22 V x (1 + 150/56) = 4.49 V"); s.tag("FBN", 129, 25, 133)
    s.v("C", "2.2uF 10V", 141, 22, "-4V5", "GND", gnd=True, fp=C0603, note="X7R, at pin 6"); s.v("C", "4.7uF 16V", 149, 22, "-4V5", "GND", gnd=True, fp=C0805, note="X7R, at the buffer")

    relay_stage(s, 48, ("L", "R"), "HP", "DAC filter, buffer and mute relay (normal output)", False)
    # sockets
    s.text(112, 41.4, "Sockets, joined in parallel", 1.6, True)
    j = s.sym("Connector_Audio:NRJ6HF-1-AU", "J", "6.35 mm", 118, 51, fp="Connector_Audio:Jack_6.35mm_Neutrik_NRJ6HF-1-AU_Horizontal", mpn="NRJ6HF-1-AU", note="For the HD 660S2's 6.35 mm plug", rp=(114, 46, "left"), vp=(114, 46.8, "left"))
    pins(s, j, GND=("S", "G"), HP_R="R", HP_L="T", SW635="TN"); s.nc(j, "RN")
    x, y = j.p("S"); s.w((x, y), (128, y), (128, y + 1)); s.gnd(128, y + 1); s.gnd(*j.p("G"))
    for n, p in (("HP_R", "R"), ("HP_L", "T"), ("SW635", "TN")):
        x, y = j.p(p); s.tag(n, x + 4, y, x)
    k = s.sym("DS2:PJ-307", "J", "3.5 mm", 138, 51.5, mpn="PJ-307", note="Same socket as v1", rp=(135.6, 47, "left"), vp=(135.6, 47.8, "left"))
    pins(s, k, GND=1, HP_R=2, SW35=4, HP_L=5); s.nc(k, 3)
    x, y = k.p(1); s.w((x, y), (149, y), (149, y + 1)); s.gnd(149, y + 1)
    for n, p in (("HP_R", 2), ("SW35", 4), ("HP_L", 5)):
        x, y = k.p(p); s.tag(n, x + 4, y, x)
    e = s.sym("Device:D_TVS_Dual_AAC", "D", "PESD5V0S2BT", 122, 63, fp="Package_TO_SOT_SMD:SOT-23", mpn="PESD5V0S2BT,215", note="Works both ways, so it does not clip the signal (3 V peak). 0 at Mouser, 18,030 at LCSC (C49338)", rp=(122, 60.6, None), vp=(122, 61.4, None))
    pins(s, e, HP_L=1, HP_R=2, GND=3); s.gnd(122, 64.5); s.tag("HP_L", 114.5, 63, 118.5); s.tag("HP_R", 129.5, 63, 125.5); clamp(s, e, 117.5, 67)
    for n, x in (("HP_L", 138), ("HP_R", 147)):
        s.tag(n, x - 4, 62, x); s.v("R", "10k", x, 62, n, "GND", gnd=True, note="Holds the line at 0 V while the relay is open")
    detect(s, 112, 76, "SW635", "HP635_DET"); detect(s, 112, 88, "SW35", "HP35_DET")

    s.text(8, 74.6, "The buffer inverts, and the firmware inverts the headphone data to match. Firmware limit for 32 ohm headphones: about 4 dB below full scale, where the buffer runs out of current.")
    # balanced socket
    g = s.sym("Device:D_TVS_Dual_AAC", "D", "PESD5V0S2BT", 111, 93, fp="Package_TO_SOT_SMD:SOT-23", mpn="PESD5V0S2BT,215", rp=(111, 90.6, None), vp=(111, 91.4, None))
    pins(s, g, HPN_LN=1, HPN_RN=2, GND=3); s.gnd(111, 94.5); s.tag("HPN_LN", 103, 93, 107.5); s.tag("HPN_RN", 119, 93, 114.5); clamp(s, g, 106.5, 97)
    for n, x in (("HPN_LN", 94), ("HPN_RN", 103)):
        s.tag(n, x - 5, 101, x); s.v("R", "10k", x, 101, n, "GND", gnd=True, note="Holds the line at 0 V while the relay is open")
    relay_stage(s, 80, ("LN", "RN"), "HPN", "Balanced output: inverted copies", True)
    b = s.sym("DS2:PJ-4R001A-5NGD01", "J", "4.4 mm BALANCED", 149, 79, mpn="PJ-4R001A-5NGD01", note="For the HD 660S2's 4.4 mm plug. LCSC C56143704. Pins 9 and 10 are a switch of their own: firmware learns whether it opens or closes with a plug. Its pins are 2.1 mm long and come out under the board, so it is soldered from below with an iron", rp=(144, 70.4, "left"), vp=(144, 71.2, "left"))
    pins(s, b, HP_L=(11, 12), HPN_LN=(4, 8), HP_R=(3, 7), HPN_RN=(2, 6), GND=(1, 5, 9), BAL_DET=10)
    for n, ps in (("HP_L", (11, 12)), ("HPN_LN", (4, 8)), ("HP_R", (3, 7)), ("HPN_RN", (2, 6)), ("BAL_DET", (10,))):
        for p in ps:
            x, y = b.p(p); s.tag(n, x - 3, y, x)
    for p in (9, 1, 5):
        x, y = b.p(p); s.gnd_side(x, y, right=True)
    s.w((141, 90), (148, 90)); s.port("BAL_DET", 148, 90, "r", "output")
    s.v("R", "100k", 141, 87, "+3V3A", "BAL_DET", note="For the socket's switch, pins 9 and 10"); pwr(s, "+3V3A", 141, 87)


def relay_stage(s, y, ch, out, title, inv):
    """dual buffer from y down, then 4.7 ohm and the relay. inv: inverts the normal outputs for the balanced output"""
    s.text(8, y - 6.6, title, 1.6, True)
    A, B = ch
    IN = lambda c: ("B" if inv else "F") + "IN_" + c
    BUF = lambda c: ("BB" if inv else "BUF_") + c
    u = s.sym("DS2:OPA1688", "U", "OPA1688IDR", 52, y + 6, mpn="OPA1688IDR", rp=(52.6, y + 12, "left"), vp=(52.6, y + 12.8, "left"))
    pins(s, u, HPP=8, HPN=4)
    pwr(s, "+4V5", 52, y - 1); s.w((52, y + 13), (52, y + 14)); s.w((52, y + 14), (48, y + 14)); pwr(s, "-4V5", 48, y + 14)
    for p, c in ((1, A), (7, B)):
        s.pin(BUF(c), u, p)
    # both stages invert, so the buffer's inputs stay at 0 V: OPA1688 inputs only work up to 2 V below its positive supply,
    # and the DAC's 3 V peaks would pass that. The firmware inverts the headphone data, so BUF is in phase again
    s.pin("GND", u, 3, 5)
    for p in (3, 7):
        s.w((46, y + p), (44, y + p)); s.gnd_side(44, y + p)
    for i, c in enumerate(ch):
        yy, neg = y + 3 + 7 * i, (2, 6)[i]
        s.pin(IN(c), u, neg); s.tag(IN(c), 40, u.p(neg)[1], 46)
        if inv:
            src = ("BUF_L", "BUF_R")[i]
            s.tag(src, 8, yy, 14.5); across(s, "R", "2.00k", 16, yy, src, IN(c), note="1%"); s.w((17.5, yy), (33, yy))
        else:
            dac = ("DAC_L", "DAC_R")[i]
            s.tag(dac, 6.5, yy, 12.5); across(s, "R", "470R", 14, yy, dac, "FLT_" + c, note="1%"); s.w((15.5, yy), (24, yy))
            s.v("C", "2.2nF 50V", 18, yy, "FLT_" + c, "GND", gnd=True, note="C0G. Removes the DAC's high-frequency noise")
            across(s, "R", "1.5k", 25.5, yy, "FLT_" + c, IN(c), note="1%. With the 470R the gain is -1.02, and the DAC sees about 2k (1k is its minimum)"); s.w((27, yy), (33, yy))
        s.tag(IN(c), 28, yy)
        across(s, "R", "2.00k", 34.5, yy, IN(c), BUF(c), note="1%"); s.tag(BUF(c), 40.5, yy, 36)
        s.w((31.5, yy), (31.5, yy + 3), (33, yy + 3)); s.w((37.5, yy), (37.5, yy + 3), (36, yy + 3))
        across(s, "C", "47pF 50V", 34.5, yy + 3, IN(c), BUF(c), note="C0G. Keeps the stage stable")
    # out through 4.7 ohm to the relay
    s.w((58, y + 4), (66.5, y + 4)); across(s, "R", "4.7R", 68, y + 4, BUF(A), out + "A", fp="Resistor_SMD:R_0603_1608Metric", note="1%. Keeps the buffer stable with long cables")
    s.w((58, y + 8), (62, y + 8), (62, y + 9), (66.5, y + 9)); across(s, "R", "4.7R", 68, y + 9, BUF(B), out + "B", fp="Resistor_SMD:R_0603_1608Metric", note="1%")
    s.tag(BUF(A), 59, y + 4); s.tag(BUF(B), 59, y + 8)
    k = s.sym("DS2:Relay_DPDT", "K", "G6K-2F-Y-DC5", 88, y + 12, mpn="G6K-2F-Y-DC5", fp="Relay_SMD:Relay_DPDT_Omron_G6K-2F-Y", note="Open at rest. 5 V, 21 mA coil", rp=(95.5, y + 11.6, "left"), vp=(95.5, y + 12.4, "left"))
    pins(s, k, P5V="A1", **{out + "COIL": "A2", out + "A": 24, out + "B": 14, f"{out}_{A}": 21, f"{out}_{B}": 11})
    s.nc(k, 12, 22)
    s.w((69.5, y + 4), (93, y + 4), (93, y + 9)); s.w((69.5, y + 9), (72, y + 9), (72, y + 6), (89, y + 6), (89, y + 9))
    s.w((88, y + 15), (88, y + 18)); s.tag(f"{out}_{B}", 99, y + 18, 88); s.w((92, y + 15), (92, y + 16)); s.tag(f"{out}_{A}", 99, y + 16, 92)
    pwr(s, "+5V", 84, y + 9)
    # coil driver
    q_ = s.sym("Transistor_FET:AO3400A", "Q", "AO3400A", 83, y + 20, mpn="AO3400A", note="Specified at 2.5 V gate drive, so 3.3 V surely switches it. LCSC C20917", rp=(85, y + 20.6, "left"), vp=(85, y + 21.4, "left"))
    s.pin("HP_RELAY", q_, 1); s.pin("GND", q_, 2); s.pin(out + "COIL", q_, 3); s.gnd(84, y + 22)
    s.w((84, y + 15), (84, y + 18)); s.w((84, y + 16), (76, y + 16))
    f = s.sym("Diode:BAT54W", "D", "BAT54W", 76, y + 14.5, rot=270, mpn="BAT54W", note="Takes the coil's kick when the relay opens", rp=(70, y + 13.6, "left"), vp=(70, y + 14.4, "left"))
    s.pin("+5V", f, 3); s.pin(out + "COIL", f, 1); s.text(63.5, y + 15.1, CLAMPS["BAT54W"]); s.clamped.add(f.ref)
    s.w(f.p(3), (76, y + 12)); pwr(s, "+5V", 76, y + 12)
    if inv:
        s.tag("HP_RELAY", 74, y + 20, 81)
    else:
        s.w((81, y + 20), (72, y + 20)); s.port("HP_RELAY", 72, y + 20, "l", "input")
    for i, (r, t) in enumerate((("+4V5", "+"), ("-4V5", "-"))):
        xx = 10 + 9 * i
        pwr(s, r, xx, y + 17); s.v("C", "100nF 16V", xx, y + 17, r, "GND", gnd=True, note="X7R, at the buffer's supply pins")
