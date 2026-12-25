"""Power sheets: USB-C with Power Delivery, 4S charger, battery input, supplies.
The first three circuits come from electronics-blocks (USBC_PD_Sink_TPS25730D, Charger_1to4S_BQ25798, Buck_*_TPS62933)."""
from common import *


@sheet("USB_PD", "USB-C input: power (up to 20 V, 3 A) and USB audio", "A4")
def _(s):
    s.text(5, 6, "The PD chip agrees a supply with the USB-C charger by itself, 5 to 20 V at up to 3 A (60 W), and then joins VBUS to PD_OUT. It blocks reverse current.\n"
                 "It has no current limit of its own: the battery charger that follows limits the input current. A plain 5 V computer port works too.")
    j = s.sym("Connector:USB_C_Receptacle_USB2.0_16P", "J", "USB4080-03-A", 14, 24, fp="DS2:USB_C_Receptacle_GCT_USB4080-03-A", mpn="USB4080-03-A",
              note="24-pin part; the 8 SuperSpeed pads are not connected", rp=(10, 15.2, "left"), vp=(10, 16, "left"))
    pins(s, j, VBUS=("A4", "A9", "B4", "B9"), GND=("A1", "A12", "B1", "B12"), CC1="A5", CC2="B5", USB_DP=("A6", "B6"), USB_DM=("A7", "B7"), SH="SH")
    s.nc(j, "A8", "B8")
    s.w((20, 18), (22, 18), (22, 12), (56, 12), (56, 19)); s.flag(48, 12, "VBUS")
    d = s.sym("Power_Protection:TVS2200DRV", "D", "TVS2200DRVR", 27, 15, mpn="TVS2200DRVR", note="Surge clamp on VBUS, right behind the connector", rp=(28.3, 14.2, "left"), vp=(28.3, 15, "left"))
    s.pin("VBUS", d, 4, 5, 6); s.pin("GND", d, 1, 2, 3, 7); s.gnd(27, 18); clamp(s, d, 28.3, 15.6)
    s.v("C", "4.7uF 50V", 38, 12, "VBUS", "GND", gnd=True, fp=C1206, note="X7R"); s.v("C", "100nF 50V", 43.5, 12, "VBUS", "GND", gnd=True, note="X7R, at pins 23 and 32")
    s.w((20, 20), (41, 20)); s.tag("CC1", 24, 20); s.v("C", "330pF 50V", 41, 20, "CC1", "GND", gnd=True, note="C0G or X7R")
    s.w((20, 21), (34, 21)); s.tag("CC2", 24, 21); s.v("C", "330pF 50V", 34, 21, "CC2", "GND", gnd=True, note="C0G or X7R")
    s.w((20, 23), (22, 23), (22, 24), (20, 24)); s.w((22, 24), (26, 24)); s.port("USB_DM", 26, 24, "r", "bidirectional")
    s.w((20, 25), (23, 25), (23, 26), (20, 26)); s.w((23, 26), (26, 26)); s.port("USB_DP", 26, 26, "r", "bidirectional")
    s.gnd(14, 33); s.v("R", "0R", 11, 33, "SH", "GND", gnd=True, note="Shield to ground")

    u = s.sym("DS2:TPS25730D_Sink", "U", "TPS25730DREFR", 66, 27, fp="DS2:Texas_REF0038A_WQFN-38-2EP_6x4mm_P0.4_Drill0.3", mpn="TPS25730DREFR", rp=(67.4, 39.2, "left"), vp=(67.4, 40, "left"))
    pins(s, u, VBUS=(23, 32), CC1=28, CC2=29, DR=(15, 30, 40), V33IN=38, PD_3V3=(1, 18), MIN_V=2, MAX_V=3, NEED_A=5, MAX_A=7, PD_OUT=20, LDO_1V5=4,
         PLUG_EVENT=37, PD_SCL=9, PD_SDA=8, RS1=26, RS2=27, RS3=36, GND=(11, 12, 14, 16, 17, 31, 34, 39))
    s.nc(u, 6, 10, 13, 19); s.gnd(66, 38)
    s.w((56, 18), (60, 18)); s.w((56, 19), (60, 19))
    for n, y in (("CC1", 21), ("CC2", 22), ("V33IN", 28), ("PD_3V3", 30), ("MIN_V", 32), ("MAX_V", 33), ("NEED_A", 34), ("MAX_A", 35)):
        s.tag(n, 56, y, 60)
    s.w((60, 24), (58, 24), (58, 26), (60, 26)); s.w((58, 25), (60, 25))
    s.w((72, 18), (75, 18), (75, 12), (103, 12)); s.port("PD_OUT", 103, 12, "r", "output")
    for x, v in ((80, "22uF 25V"), (87, "22uF 25V"), (94, "10uF 50V")):
        s.v("C", v, x, 12, "PD_OUT", "GND", gnd=True, fp=C1206, note="X5R or X7R. TI asks for 47 to 100 uF in total, with the charger's input capacitors")
    s.tag("LDO_1V5", 78, 20, 72); s.tag("PD_3V3", 78, 28, 72)
    s.w((72, 24), (76, 24)); s.port("PLUG_EVENT", 76, 24, "r", "output")
    s.w((72, 30), (94, 30)); s.port("PD_SCL", 94, 30, "r", "input"); s.w((72, 31), (94, 31)); s.port("PD_SDA", 94, 31, "r", "bidirectional")
    for n, y, x in (("RS1", 33, 88), ("RS2", 34, 82), ("RS3", 35, 76)):
        s.w((72, y), (x, y)); s.v("R", "10k", x, y, n, "GND", gnd=True)

    s.text(48, 42.6, "Settings, read at plug-in: 5 V minimum, 20 V maximum, 3 A")
    s.w((52, 47), (99, 47)); s.tag("PD_3V3", 47, 47, 52)
    for n, x in (("PD_SCL", 52), ("PD_SDA", 60), ("PLUG_EVENT", 68)):
        s.v("R", "100k" if n == "PLUG_EVENT" else "4.7k", x, 47, "PD_3V3", n, note="Pulled up to U1's own supply, so the line is low when nothing is plugged in"); s.w((x, 50), (x, 51)); s.tag(n, x, 51)
    s.v("R", "10k", 78, 47, "PD_3V3", "MAX_V", note="20 V"); s.w((78, 50), (78, 51)); s.tag("MAX_V", 78, 51)
    s.v("R", "191k", 86, 47, "PD_3V3", "MAX_A", note="1%. 3 A"); s.v("R", "9.53k", 86, 50, "MAX_A", "GND", gnd=True, note="1%"); s.tag("MAX_A", 82, 50, 86)
    s.v("C", "10uF 10V", 99, 47, "PD_3V3", "GND", gnd=True, fp=C0603, note="At pin 1")
    for n, x in (("MIN_V", 54), ("NEED_A", 63)):
        s.tag(n, x - 4, 59, x); s.v("R", "10k", x, 59, n, "GND", gnd=True, note="5 V" if n == "MIN_V" else "Lowest")
    s.tag("LDO_1V5", 71, 59, 75); s.v("C", "10uF 10V", 75, 59, "LDO_1V5", "GND", gnd=True, fp=C0603, note="At pin 4")
    s.tag("V33IN", 85, 59, 92); s.flag(89, 59, "V33IN"); s.v("C", "10uF 10V", 92, 59, "V33IN", "GND", gnd=True, fp=C0603, note="At pin 38. U1 runs from VBUS, so this pin only needs its capacitor")

    s.text(8, 42.6, "Clamps, right behind the connector")
    e = s.sym("Power_Protection:TPD4E05U06DQA", "U", "TPD4E05U06DQAR", 18, 49, mpn="TPD4E05U06DQAR", note="ESD clamp for the USB data lines", rp=(19.2, 54.2, "left"), vp=(19.2, 55, "left"))
    for net, p, thru in (("USB_DP", 1, 10), ("USB_DM", 2, 9)):
        s.pin(net, e, p, thru); (px, py), (qx, qy) = e.p(p), e.p(thru)
        s.tag(net, px - 4, py, px); s.w((px, py), (qx, qy))
    s.nc(e, 4, 5, 6, 7); s.pin("GND", e, 3, 8); s.gnd(*e.p(3)); clamp(s, e, 19.2, 55.6)
    s.text(5, 58, "Pins 9 and 10 of the ESD chip are wired on purpose: they are\nempty inside, so each trace runs straight over the chip.")
    d = s.sym("DS2:ESD2CANFD24", "D", "ESD2CANFD24DBZRQ1", 37, 48, mpn="ESD2CANFD24DBZRQ1", note="24 V part on CC, because a dirty or broken plug can put VBUS on CC", rp=(34, 44.4, "left"), vp=(34, 45.2, "left"))
    for n, p in (("CC1", 1), ("CC2", 2)):
        s.pin(n, d, p); s.tag(n, 30, d.p(p)[1], 33)
    s.pin("GND", d, 3); s.gnd(*d.p(3)); clamp(s, d, 34, 53)
    b = s.diode("Device:D_Schottky", "B340A-13-F", 50, 12, "VBUS", fp="Diode_SMD:D_SMA", mpn="B340A-13-F", rp=(50.9, 13, "left"), vp=(50.9, 13.8, "left"),
                note="At U1. Holds VBUS near ground when a loaded cable is pulled out and swings it negative (U1 stands -0.3 V)")
    s.text(45.6, 17, "Clamps at\n-0.5 V (3 A)"); s.clamped.add(b.ref)


@sheet("Charger", "4S battery charger and power path", "A4")
def _(s):
    s.text(5, 6, "R on PROG = 27.0k sets 4 cells in series (16.8 V) at 750 kHz. Charges at 1 A until the MCU asks for more. CE_N is pulled low, so an empty pack charges with no software.\n"
                 "The input is held to about 0.5 A by R on ILIM until the MCU has read what the USB source offers. I2C address 0x6B. SYS follows the battery, 12 V at the least.")
    u = s.sym("Battery_Management:BQ25798", "U", "BQ25798RQMR", 44, 32, mpn="BQ25798RQMR", rp=(45.2, 46.2, "left"), vp=(45.2, 47, "left"))
    pins(s, u, PD_OUT=(2, 3, 8, 9), GND=(10, 11, 27), I2C_SCL=14, I2C_SDA=15, CHG_INT_N=21, CHG_CE_N=13, ILIM=17, PROG=20, NTC=16, PMID=29, B1=4, SW1=28, SW2=26,
         B2=19, REGN=5, SYS=25, BAT=(22, 23), SDRV=24, BATP=18)
    s.nc(u, 1, 6, 7, 12); s.gnd(44, 45)
    s.port("PD_OUT", 9, 13, "l", "input"); s.w((9, 13), (37, 13), (37, 23), (40, 23)); s.w((37, 21), (40, 21)); s.tag("PD_OUT", 35, 26, 40)
    s.v("C", "100nF 50V", 14, 13, "PD_OUT", "GND", gnd=True, note="X7R, at the VBUS pins")
    for x in (21, 28):
        s.v("C", "10uF 50V", x, 13, "PD_OUT", "GND", gnd=True, fp=C1206, note="X5R or X7R")
    for y in (24, 27):
        s.w((40, y), (33, y)); s.gnd(33, y)
    for n, y, k_ in (("I2C_SCL", 32, "input"), ("I2C_SDA", 33, "bidirectional"), ("CHG_INT_N", 35, "output")):
        s.w((40, y), (37, y)); s.port(n, 37, y, "l", k_)
    s.w((40, 36), (22, 36)); s.port("CHG_CE_N", 22, 36, "l", "input"); s.v("R", "10k", 25, 36, "CHG_CE_N", "GND", gnd=True, note="Charging on by default")
    s.tag("ILIM", 37, 40, 40); s.tag("NTC", 37, 43, 40)
    s.w((40, 41), (30, 41)); s.v("R", "27.0k", 30, 41, "PROG", "GND", gnd=True, note="1%. 4 cells, 750 kHz")
    s.w((48, 21), (50, 21), (50, 13), (76, 13))
    for x, v, f in ((55, "100nF 50V", C0402), (62, "10uF 50V", C1206), (69, "10uF 50V", C1206), (76, "10uF 50V", C1206)):
        s.v("C", v, x, 13, "PMID", "GND", gnd=True, fp=f, note="X7R" if f == C0402 else "X5R or X7R")
    s.w((48, 23), (50, 23), (50, 22), (56, 22)); s.v("C", "47nF 50V", 56, 22, "B1", "SW1", note="X7R")
    s.w((48, 25), (64, 25), (64, 25.5)); s.w((48, 29), (64, 29), (64, 28.5))
    o = s.sym("Device:L", "L", "2.2uH", 64, 27, fp="Inductor_SMD:L_Bourns_SRN6045TA", mpn="SRN6045TA-2R2Y", note="750 kHz needs 2.2 uH")
    s.pin("SW1", o, 1); s.pin("SW2", o, 2)
    s.w((48, 31), (50, 31), (50, 32), (56, 32)); s.v("C", "47nF 50V", 56, 29, "SW2", "B2", note="X7R")
    s.tag("REGN", 53, 35, 48)
    s.w((48, 37), (101, 37)); pwr(s, "SYS", 101, 37)
    for i, v in enumerate(["100nF 50V"] + ["10uF 25V"] * 5):
        s.v("C", v, 66 + 7 * i, 37, "SYS", "GND", gnd=True, fp=C0402 if i == 0 else C1206, note="X7R")
    s.w((48, 39), (57, 39), (57, 48), (101, 48)); s.port("BAT", 101, 48, "r", "bidirectional")
    s.tag("SDRV", 52, 41, 48); s.tag("BATP", 52, 43, 48)
    for x in (62, 69):
        s.v("C", "10uF 25V", x, 48, "BAT", "GND", gnd=True, fp=C1206, note="X7R")
    s.v("R", "100R", 82, 48, "BAT", "BATP"); s.v("C", "47nF 50V", 82, 51, "BATP", "GND", gnd=True); s.tag("BATP", 78, 51, 82)
    s.tag("SDRV", 90, 51, 95); s.v("C", "1nF 50V", 95, 51, "SDRV", "GND", gnd=True, note="Needed because no ship-mode transistor is fitted: the rocker switch does that job")
    s.tag("REGN", 6, 49, 11); s.w((11, 49), (44, 49), (44, 50))
    s.v("R", "243k", 11, 49, "REGN", "ILIM", note="1%"); s.v("R", "100k", 11, 52, "ILIM", "GND", gnd=True, note="1%"); s.tag("ILIM", 7, 52, 11)
    s.v("R", "5.23k", 23, 49, "REGN", "NTC", note="1%"); s.v("R", "30.1k", 23, 52, "NTC", "GND", gnd=True, note="1%"); s.tag("NTC", 19, 52, 23)
    s.w((23, 52), (30, 52)); s.port("NTC", 30, 52, "r", "passive")
    s.v("C", "10uF 10V", 44, 50, "REGN", "GND", gnd=True, fp=C0603, note="At pin 5")
    s.text(5, 58, "NTC: the 10k thermistor (103AT) inside the pack. With no pack the charger reads 'too cold' and does not charge.\n"
                  "With the rocker switch off, the capacitors on BAT look like a tiny cell: the firmware must treat that as 'battery switched off'.")


@sheet("Battery", "4S battery input, rocker switch and reverse protection", "A4")
def _(s):
    s.text(5, 6, "4S1P lithium-ion pack, 12 to 16.8 V, with its own protection and balancing board. The pack must carry the balancer: the charger does not balance.\n"
                 "Current flows both ways here (charge and discharge), so an eFuse cannot be used. Its jobs are split up: the fuse for a short circuit, the transistor for a reversed pack, the pack's own board for over-current.")
    ML = lambda n: dict(mpn=f"505578-0{n}71", fp=f"DS2:Molex_Micro-Lock_Plus_505578-0{n}71_1x0{n}-1MP_P2.00mm_Horizontal")
    j = s.sym("DS2:505578-0971", "J", "BATTERY 4S", 14, 20, rot=180, rp=(11, 12.6, "left"), vp=(11, 13.4, "left"),
              note="Micro-Lock Plus 2.0 mm, 3.0 A at most per contact. Three contacts each for P+ and P-: 2.0 A each at 6 A. Pin 4 stays empty, so P+ is never next to another wire. The thermistor has its own two wires. Housing 505570-0901, crimps 505572-1000, 22 AWG with thin insulation, not thinner", **ML(9))
    pins(s, j, PACK=(1, 2, 3), GND=(5, 6, 7, "MP"), NTC_RET=8, NTC=9); s.nc(j, 4)
    y = {k: j.p(k)[1] for k in range(1, 10)}; jx = j.p(1)[0]
    for k in (1, 2, 3):
        s.tag("PACK", jx + 5, y[k], jx)
    for k in (5, 6, 7):
        s.gnd_side(jx, y[k], right=True)
    mx, my = j.p("MP"); s.w((mx, my), (mx - 3, my)); s.gnd(mx - 3, my)
    s.tag("NTC_RET", jx + 5, y[8], jx); s.w((jx, y[9]), (24, y[9])); s.port("NTC", 24, y[9], "r", "passive")
    yf = 12
    s.tag("PACK", 26, yf, 30.5); s.flag(28, 10, "GND"); s.w((28, 10), (30, 10)); s.gnd(30, 10)
    across(s, "F", "10A", 32, yf, "PACK", "FUSED", fp="Fuse:Fuse_Littelfuse-NANO2-451_453", mpn="0451010.MRL", note="Very fast. Littelfuse: use at most 75 % all the time, and 96 % of that at 60 C, so 7.2 A against our 6 A. Breaks 400 A at 32 V DC. The pack must trip below it (8 to 12 A)")
    k = s.sym("DS2:505575-0871", "J", "ROCKER, 2 POLES", 45, 16, rp=(46.6, 15.6, "left"), vp=(46.6, 16.4, "left"),
              note="To a two-pole panel rocker. Pole 1: pins 1 to 3 against 4 to 6, battery current, 2.0 A per contact at 6 A (3.0 A allowed). Pole 2: pin 7 against 8, signal. 8 ways, so it cannot be mixed up with the battery. Upright, so that its wires stay 15 mm or more from the radio's antenna. Housing 505570-0801, crimps 505572-1000, 22 AWG with thin insulation, not thinner",
              mpn="505575-0871", fp="DS2:Molex_Micro-Lock_Plus_505575-0871_1x08-1MP_P2.00mm_Vertical")
    pins(s, k, FUSED=(1, 2, 3, 7), SWITCHED=(4, 5, 6), ON=8, GND="MP"); s.gnd(*k.p("MP"))
    kx = k.p(1)[0]; s.tag("FUSED", 38, yf, 33.5)
    for n, net in enumerate(["FUSED"] * 3 + ["SWITCHED"] * 3 + ["FUSED", "ON"], 1):
        s.tag(net, kx - 5, k.p(n)[1], kx)
    fet = dict(mpn="SI7101DN-T1-GE3", fp="Package_SO:Vishay_PowerPAK_1212-8_Single")
    # slow start: source to the rocker
    a = s.sym("Transistor_FET:Si7617DN", "Q", "SI7101DN-T1-GE3", 60, 31, rot=270, note="Slow start. Source to the rocker. Off while the rocker is off", rp=(61.4, 25.2, "left"), vp=(61.4, 26, "left"), **fet)
    pins(s, a, SWITCHED=(1, 2, 3), MID=5, SGATE=4)
    gx, gy = a.p(4); bus = 29
    s.tag("SWITCHED", 36, 32, 42); s.w((42, 32), a.p(1)); s.w((gx, gy), (gx, bus), (48, bus)); s.w((gx, bus), (66, bus))
    s.v("R", "4.7M", 48, bus, "SGATE", "SWITCHED", note="Turns the transistor off when the rocker opens")
    s.v("C", "100nF 50V", 53, bus, "SGATE", "SWITCHED", note="X7R. Holds the transistor off at the moment of contact")
    s.v("C", "4.7nF 50V", 66, bus, "SGATE", "MID", note="C0G. Sets the ramp, about 1.1 V/ms")
    s.v("R", "2.2M", gx, bus - 3, "SLOW_ON", "SGATE"); s.tag("SLOW_ON", gx - 5, bus - 3, gx)
    # reverse polarity: drain to the battery
    b = s.sym("Transistor_FET:Si7617DN", "Q", "SI7101DN-T1-GE3", 74, 33, rot=90, rp=(75.6, 34.4, "right"), vp=(75.6, 35.2, "right"),
              note="P-channel, 30 V, 25 V gate, 7.2 mOhm. Drain to the battery: the body diode starts it, and a reversed pack leaves it off", **fet)
    pins(s, b, MID=5, BAT=(1, 2, 3), GATE=4)
    s.w(a.p(5), b.p(5))
    gx, gy = b.p(4); s.w((gx, gy), (gx, 36)); s.v("R", "2.2M", gx, 36, "GATE", "GND", gnd=True)
    s.w(b.p(1), (100, 32)); s.port("BAT", 100, 32, "r", "bidirectional")
    d = s.diode("Device:D_TVS", "SMBJ17CA", 42, 32, "SWITCHED", fp="Diode_SMD:D_SMB", mpn="SMBJ17CA", note="Both directions, so a reversed pack does not short through it. Off at 16.8 V. Protects the 30 V transistors", rp=(43, 33.1, "left"), vp=(43, 33.9, "left"))
    clamp(s, d, 38, 37.4)
    polar(s, "100uF 35V", 88, 32, "BAT", "Capacitor_SMD:CP_Elec_6.3x5.8", "EEE-FT1V101AP", "Electrolytic on purpose: its resistance damps the ring when a pack is plugged in with the rocker already on")
    # second pole: switches the slow-start gate and the thermistor through two small transistors
    s.tag("ON", 68, 16, 74); across(s, "R", "4.7k", 75.5, 16, "ON", "ON_G", note="Lets a few mA flow at the moment of contact, which keeps the switch contact clean")
    s.v("R", "4.7M", 80, 16, "ON_G", "GND", gnd=True, note="Turns both transistors off when the rocker opens")
    s.v("C", "10nF 50V", 85, 16, "ON_G", "GND", gnd=True, note="X7R")
    n1 = s.sym("Transistor_FET:2N7002", "Q", "2N7002", 93, 16, mpn="2N7002", rp=(94.8, 15.6, "left"), vp=(94.8, 16.4, "left"), note="LCSC C8545. Joins the thermistor to ground"); n2 = s.sym("Transistor_FET:2N7002", "Q", "2N7002", 106, 16, mpn="2N7002", rp=(107.8, 15.6, "left"), vp=(107.8, 16.4, "left"), note="LCSC C8545. Turns the slow start on")
    for q, dr in ((n1, "NTC_RET"), (n2, "SLOW_ON")):
        pins(s, q, ON_G=1, GND=2, **{dr: 3}); dx, dy = q.p(3); s.gnd(*q.p(2)); s.w((dx, dy), (dx, dy - 1)); s.tag(dr, dx - 6, dy - 1, dx)
    s.w((77, 16), (86, 16)); s.tag("ON_G", 86, 16, n1.p(1)[0]); s.tag("ON_G", 98, 16, n2.p(1)[0])
    s.text(5, 42, "Slow start: closing the rocker charges about 500 uF. The first transistor ramps it over about 15 ms at 0.6 A, instead of tens of amps through the charger chip.\n"
                  "After switching off, wait a second before switching on again: the transistor needs that long to turn off fully.\n\n"
                  "Second pole of the rocker (ON): with the rocker off, the slow start resets and the thermistor is cut off, so the charger sees 'too cold' and does not try to\n"
                  "charge the empty capacitors when USB is plugged in. The pack's thermistor must have its own two wires, not connected to P- inside the pack.\n\n"
                  "The charger chip stands 20 V at most on BAT, and 6 A RMS from the battery. Firmware must hold the amplifiers under 6 A RMS: the fuse does not protect that range.\n"
                  "Pack plugged in with the rocker already on: BAT peaks at 17 to 19 V (calculated for 0.3 to 1 uH of lead; measure it on the first board).\n\n"
                  "LIMIT: the second transistor blocks a reversed pack only while BAT is discharged. With USB plugged in, or just after, BAT holds it on and only the fuse acts.\n"
                  "So connect a new pack with USB unplugged and the rocker off. The plug is keyed, so this needs a pack that was wired wrongly.")


def buck(s, rt, l, mpn, vo, en, ncap, coil, tight=None):
    """TPS62933 buck from SYS. en: net that switches it, or None for always on"""
    first = mark(s)
    rtop, rbot = [dict(mpn=m, note="0.1%") for m in tight] if tight else [dict(note="1%")] * 2
    u = s.sym("Regulator_Switching:TPS62933", "U", "TPS62933DRLR", 37, 20, mpn="TPS62933DRLR", rp=(37.6, 25.2, "left"), vp=(37.6, 26, "left"))
    n = vo.strip("+")
    pins(s, u, **{"SYS": 3, "SS" + n: 7, "GND": 4, "BST" + n: 6, "SW" + n: 5, "FB" + n: 8})
    pwr(s, "SYS", 7, 17); s.w((7, 17), (34, 17))
    for x in (7, 14):
        s.v("C", "10uF 50V", x, 17, "SYS", "GND", gnd=True, fp=C1206, note="X5R or X7R")
    s.v("C", "100nF 50V", 21, 17, "SYS", "GND", gnd=True, note="X7R, right at the VIN and GND pins")
    if en:
        s.pin(en, u, 2); s.w((34, 18), (28, 18), (28, 25), (22, 25)); s.port(en, 22, 25, "l", "input")
    else:
        s.nc(u, 2)
    s.w((34, 21), (31, 21), (31, 25)); s.v("C", "33nF 50V", 31, 25, "SS" + n, "GND", gnd=True, note="Soft start")
    s.nc(u, 1); s.gnd(37, 25)
    s.w((40, 17), (43, 17)); s.v("C", "100nF 50V", 43, 17, "BST" + n, "SW" + n, note="Bootstrap, X7R")
    s.w((40, 20), (49.5, 20)); s.coil(l, 51, 20, "SW" + n, vo, fp=coil[0], mpn=mpn, note=coil[1])
    end = 65 + 7 * ncap
    s.w((52.5, 20), (end, 20)); pwr(s, vo, end, 20); s.flag(55, 20, vo)
    s.v("R", rt, 59, 20, vo, "FB" + n, **rtop); s.v("R", "10k", 59, 23, "FB" + n, "GND", gnd=True, **rbot); s.w((40, 23), (59, 23))
    for i in range(ncap):
        s.v("C", "22uF 25V", 66 + 7 * i, 20, vo, "GND", gnd=True, fp=C1206, note="X5R or X7R")
    return first


@sheet("Supplies", "Supplies: 3.3 V always on, 5 V and 3.3 V analogue switched", "A4")
def _(s):
    s.text(5, 6, "SYS is 12 to about 17 V, from the battery or the charger. EN of the 3.3 V converter is left open on purpose, which means always on (12 uA typical).", 1.27)
    s.text(5, 10.4, "3.3 V, always on: MCU, radio, amplifier logic", 1.6, True)
    first = buck(s, "31.6k", "4.7uH", "74439346047", "+3V3", None, 3, ("Inductor_SMD:L_Wuerth_XHMI-6060", "Wuerth WE-XHMI 6060"))
    shift(s, first, 0, 0)
    s.text(5, 32.4, "5 V, switched by the MCU: headphone supply, aux input, relay, light", 1.6, True)
    first = buck(s, "53.6k", "6.8uH", "SRP6060FA-6R8M", "+5V", "EN_5V", 2, ("Inductor_SMD:L_Bourns_SRP6060FA", "9 A saturation"), ("RT0402BRD0753K6L", "ERA-2AEB103X"))
    shift(s, first, 0, 22)
    s.text(5, 54.4, "3.3 V for audio converters, from the switched 5 V", 1.6, True)
    u = s.sym("Regulator_Linear:LP5907MFX-3.3", "U", "LP5907MFX-3.3", 37, 62, mpn="LP5907MFX-3.3/NOPB", rp=(37.6, 65.2, "left"), vp=(37.6, 66, "left"))
    pins(s, u, P5V=(1, 3), GND=2, P3V3A=5); s.nc(u, 4); s.gnd(37, 65)
    pwr(s, "+5V", 21, 61); s.w((21, 61), (34, 61)); s.w((32, 61), (32, 62), (34, 62))
    s.v("C", "1uF 16V", 21, 61, "+5V", "GND", gnd=True, fp=C0603, note="X7R")
    s.w((40, 61), (60, 61)); pwr(s, "+3V3A", 60, 61)
    s.v("C", "1uF 16V", 47, 61, "+3V3A", "GND", gnd=True, fp=C0603, note="X7R, at the output pin")
    s.text(66, 60, "250 mA, low noise. TPS7A2033 of v1 is out of\nstock at Mouser until January 2027.")
