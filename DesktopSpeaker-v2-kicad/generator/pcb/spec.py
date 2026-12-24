"""Where things go on the v2 board. mm, origin top left, x right, y down. Front of the speaker is up, rear is down.
FIXED: placed by hand (x, y, rotation). REGION: the optimiser (place.cpp) finds the spot inside this box.
NEAR: pad pairs that must sit close, with a weight. All other nets are only kept short."""
W, H = 100.0, 90.0
HOLES = [(4, 4), (96, 4), (16.5, 86), (96, 86)]   # M3
HOLE_KEEP = 3.3
FID = [(4, 86), (96.25, 80), (20, 5)]     # 1 mm marks for the assembly machine
# areas closed to other copper: layers, what is kept out, corners
KEEPOUT = [dict(l="B", tracks=True, vias=True, pour=False, poly=[(x - .8, y), (x + .8, y), (x + .8, y + 1.25), (x - .8, y + 1.25)]) for x in (39.37, 42.54) for y in (35.8, 44.45)]      # the feet of the debug cable

FIXED = {}
REGION = {}
NEAR = []


def fix(ref, x, y, r=0):
    FIXED[ref] = (round(x, 3), round(y, 3), r % 360)


def near(w, *pairs):
    for p in pairs:
        a, b = p.split("-")
        NEAR.append((a, b, w))


def region(x0, y0, x1, y1, refs):
    for r in refs.split():
        REGION[r] = (x0, y0, x1, y1)


# ---- panel and cable connectors
fix("J901", 52, 8.98, 0); fix("J902", 67, 8.98, 0); fix("J903", 28, 8.98, 0)          # speakers, front
fix("J301", 9, 22.2, 90); fix("J302", 9, 36.7, 90)                                       # battery, rocker, left
fix("J101", 31, H - 6.2, 0); fix("J801", 85.6, H - 5.4, 90); fix("SW702", 51, H - 3, 180)   # rear: USB-C, aux, power button. The jacks' 6 mm noses are lower than the board, so their bodies end 0.35 mm outside it: a board cut 0.2 mm too big still lets them sit flat
fix("J1001", W - 16.95, 43.2, 0); fix("J1002", W - 5.4, 63.9, 180); fix("J1003", W, 35.9, 0)   # right: headphones
fix("U601", 6.5, 69, 90)       # antenna hangs over the left edge
fix("SW701", 80, 12.2, 0)      # volume knob, goes up through the top


# ---- amplifiers: outputs up, straight into the coils, filter capacitors, plug
def amp(cx, cy, u, c, stereo):
    fix(u, cx, cy, 0)
    n = lambda k: f"C{c + k}"
    fix(n(0), cx - 3.75, cy, 270); fix(n(2), cx + 3.75, cy, 270)          # 100 nF at the PVDD pins
    fix(n(1), cx - 6.05, cy + 1, 270); fix(n(3), cx + 6.05, cy + 1, 270)  # 22 uF
    fix(n(4), cx - 9.05, cy + 7.1, 0); fix(n(5), cx + 9.05, cy + 7.1, 180)
    for k in (6, 7, 8, 9, 10):
        REGION[n(k)] = (cx - 4.3, cy + 0.6, cx + 4.3, cy + 9)
    b = c + (11 if stereo else 11)
    fix(f"C{b}", cx - 3.75, cy - 2.25, 270); fix(f"C{b + 1}", cx - 0.98, cy - 3.75, 0)
    fix(f"C{b + 2}", cx + 3.75, cy - 2.25, 270); fix(f"C{b + 3}", cx + 0.98, cy - 3.75, 180)
    near(8, f"{n(6)}.1-{u}.6", f"{n(6)}.2-{u}.5"); near(14, f"{n(7)}.1-{u}.6"); near(12, f"{n(8)}.1-{u}.7", f"{n(9)}.1-{u}.18", f"{n(10)}.1-{u}.19")
    ro = "R901" if stereo else "R902"
    REGION[ro] = (cx - 4.3, cy + 0.6, cx + 4.3, cy + 9)
    near(4, f"{ro}.1-{u}.8")


amp(61, 24.4, "U901", 901, True)
amp(31, 24.4, "U902", 920, False)
for k, x in (("L902", -3.6), ("L904", 3.6)):
    fix(k, 61 + x, 24.4 - 8, 90)
fix("L901", 61 - 11.1, 24.4 - 5.5, 90); fix("L903", 61 + 11.1, 24.4 - 5.5, 90)
fix("L905", 31 - 3.6, 24.4 - 8, 90); fix("L906", 31 + 3.6, 24.4 - 8, 90)
fix("C917", 61 - 2.6, 24.4 - 12.85, 0); fix("C919", 61 + 2.6, 24.4 - 12.85, 180)
fix("C916", 61 - 11.1, 24.4 - 10.3, 180); fix("C918", 61 + 11.1, 24.4 - 10.3, 0)
fix("C935", 31 - 4.3, 24.4 - 12.85, 180); fix("C936", 31 + 4.3, 24.4 - 12.85, 0)

fix("C925", 42.3, 20.4, 90)      # away from J501: its cable is released with two fingers

# ---- battery path, left edge
fix("F301", 15.25, 26.4, 270); fix("Q301", 16.1, 39.3, 0); fix("Q302", 21.1, 39.3, 180)
region(8, 32.3, 26, 52, "D301 R301 C301 C302 R302 R303"); region(0.6, 41, 20, 59, "Q303 Q304 R304 R305 C304")
region(24, 36, 42, 47, "C303")
near(4, "D301.1-Q301.1", "Q304.3-R302.1", "C304.1-Q303.1"); near(5, "R301.1-Q301.4", "C301.1-Q301.4", "C302.1-Q301.4", "C302.2-Q301.5", "C301.2-Q301.3", "R303.1-Q302.4", "R302.2-Q301.4")
near(4, "C303.1-C216.1")

# ---- charger, turned so VBUS faces the USB socket, BAT the battery and the control pins the MCU
ux, uy = 31.0, 57.0
ch = lambda ref, x, y, r: fix(ref, ux + y, uy - x, r + 90)
ch("U201", 0, 0, 0); ch("L201", 0, -7.5, 0)
fix("C209", 31.95, 53.4, 180); fix("C219", 29.02, 53.55, 90)      # leave the BAT and SYS columns free
ch("C204", -2.4, -3.0, 180); ch("C210", 2.4, -3.0, 0)
for i, r in enumerate(("C205", "C206", "C207")):
    ch(r, -5.5 - 2.5 * i, -4, 90)
ch("C211", 5.6, -4, 90); ch("C212", 8.1, -4, 90)
for i, r in enumerate(("C213", "C214", "C215")):
    ch(r, 5.6 + 2.5 * i, -8.9, 90)
fix("C216", 32.15, 48.27, 0); fix("C217", 32.15, 50.72, 0)      # BAT pads in one straight column under C303
region(22, 48, 42, 72, "C201 C202 C203 C208 C209 C218 C219 C220 R201 R202 R203 R204 R205 R206 R207")
near(20, "C201.1-U201.9"); near(8, "C202.1-U201.8", "C203.1-U201.8"); near(14, "C220.1-U201.5")
near(12, "C208.1-U201.4", "C209.2-U201.19"); near(5, "C208.2-U201.28", "C209.1-U201.26")
near(8, "C219.1-U201.24", "C218.1-U201.18", "R202.1-U201.20", "R205.1-U201.17", "R207.1-U201.16"); near(3, "R203.1-C216.1")

# ---- USB-C and PD chip
fix("U101", 32.5, 73.2, 180)
region(20, 63, 44, H - 0.6, "C101 C102 C103 C104 C105 C106 C107 C108 C109 C110 D101 D102 D103 U102 R101 R102 R103 R104 R105 R106 R107 R108 R109 R110 R111 R112")
near(10, "D101.4-J101.A4", "U102.1-J101.A6", "U102.2-J101.A7", "D102.1-J101.A5", "D102.2-J101.B5"); near(5, "D103.1-J101.B9", "C102.1-U101.23", "C101.1-U101.23", "R101.1-J101.SH")
near(8, "C108.1-U101.1", "C109.1-U101.4", "C110.1-U101.38", "C103.1-U101.28", "C104.1-U101.29"); near(6, "C105.1-U101.20", "C106.1-U101.20", "C107.1-U101.20")


# ---- 3.3 V and 5 V converters
def buck(box, u, l, cin, cinhf, boot, ss, rt, rb, cout):
    region(*box, " ".join([u, l, *cin, cinhf, boot, ss, rt, rb, *cout]))
    near(30, f"{cinhf}.1-{u}.3", f"{cinhf}.2-{u}.4"); near(14, f"{l}.1-{u}.5"); near(12, f"{boot}.1-{u}.6"); near(6, f"{boot}.2-{u}.5")
    for c in cin:
        near(10, f"{c}.1-{u}.3", f"{c}.2-{u}.4")
    for c in cout:
        near(6, f"{c}.1-{l}.2"); near(2, f"{c}.2-{u}.4")
    near(10, f"{rt}.2-{u}.8", f"{rb}.1-{u}.8", f"{ss}.1-{u}.7"); near(2, f"{rt}.1-{cout[0]}.1")


buck((38, 60, 55, 84), "U401", "L401", ["C401", "C402"], "C403", "C405", "C404", "R401", "R402", ["C406", "C407", "C408"])
buck((38, 60, 55, 84), "U402", "L402", ["C409", "C410"], "C411", "C413", "C412", "R403", "R404", ["C414", "C415"])
region(56, 58, 76, 84, "U403 C416 C417"); near(10, "C416.1-U403.1", "C417.1-U403.5")

# ---- MCU
region(39, 37, 62, 60, "U501")
region(34, 36, 64, 66, "Y501 C501 C502 C503 C504 C505 C506 C507 C508 C509 C510 C511 C512 C513 R501 R502 R503 R504 R505 R506 R507 R508 R509 R510 R511 R512 R513 R514 R515 R516 R517 R518 R519 R520 R521")
region(36, 36, 66, 72, "J501")
near(14, "C501.1-U501.19", "C502.1-U501.32", "C503.1-U501.48", "C504.1-U501.64", "C507.1-U501.13", "C508.1-U501.1"); near(8, "C505.1-U501.13"); near(4, "C506.1-U501.19")
near(14, "C512.1-U501.30", "C513.1-U501.62"); near(12, "Y501.1-U501.5", "Y501.3-U501.6"); near(6, "C509.1-Y501.1", "C510.1-Y501.3", "C511.1-U501.7")
near(6, "R502.1-U501.8", "R503.1-U501.9", "R504.1-U501.11", "R505.1-U501.34", "R506.1-U501.33", "R507.1-U501.36", "R508.1-U501.37", "R509.1-U501.51", "R510.1-U501.54", "R511.1-U501.53")

near(5, *(f"R{r}.1-U501.{p}" for r, p in ()))
# ---- radio, controls
region(0.6, 79, 22, H - 0.6, "C601 C602 C603 R602"); region(20, 52, 40, 86, "R601"); near(8, "C602.1-U601.2"); near(5, "C601.1-U601.2"); near(8, "C603.1-U601.3", "R602.2-U601.3")
region(76.5, 0.7, 92.5, 7, "D701"); region(76.5, 0.7, 92.5, 7, "R706 R707 R708")
region(72, 7, 99.5, 24, "R701 R702 R703 C701 C702 C703"); region(42, 74, 62, H - 0.6, "R704 R705 C704")

# ---- aux input
region(56, 66, 80, H - 0.6, "U801 C801 C802 C803 C804 C805 C806 C807 C808 C809 C810 C811 R801 R802 R803 R804 R805 R806 R807 D801"); near(6, "R805.2-C806.1")
near(10, "C805.1-U801.3", "C807.1-U801.4", "C809.1-U801.1"); near(5, "C806.1-U801.3", "C808.1-U801.4", "C810.1-U801.1", "C802.2-U801.13", "C804.2-U801.14"); near(6, "D801.1-J801.5", "D801.2-J801.2")

# ---- headphones
region(59.5, 36, 88, 76, "U1001 U1002 U1003 C1001 C1002 C1003 C1004 C1005 C1006 C1007 C1008 C1009 C1010 C1011 C1012 C1013 C1014 C1015 C1016 C1017 C1018 C1019 C1020 C1021 C1022 R1001 R1002 R1003 R1004 R1005 R1006 R1007 R1008 R1009 R1010 R1011")
region(60, 36, 90, 76, "K1001 Q1001 D1001 R1012 R1013"); region(66, 38, 99.4, 76, "D1002 R1014 R1015 R1016 R1017 R1018 R1019 C1023 C1024")
near(12, "C1001.1-U1001.1", "C1002.1-U1001.8", "C1003.1-U1001.20", "C1006.1-U1001.2", "C1006.2-U1001.4", "C1009.1-U1001.5", "C1007.1-U1001.18"); near(5, "C1004.1-U1001.8", "C1005.1-U1001.1", "C1008.1-U1001.18")
near(12, "C1010.1-U1002.3", "C1011.1-U1002.10", "C1011.2-U1002.9", "C1014.1-U1002.5", "C1012.1-U1002.11", "C1015.1-U1002.6"); near(5, "R1002.2-U1002.2", "R1003.1-U1002.2", "R1004.2-U1002.7", "R1005.1-U1002.7")
near(10, "C1021.1-U1003.8", "C1022.1-U1003.4"); near(6, "R1008.1-U1003.2", "R1011.1-U1003.6", "C1018.1-U1003.2", "C1020.1-U1003.6", "D1002.1-J1002.5", "D1002.2-J1002.2")
near(14, "C1013.1-U1003.8", "C1016.1-U1003.4", "C805.1-U801.3"); near(10, "R1011.1-U1003.6", "R1008.1-U1003.2", "D801.1-J801.5", "D801.2-J801.2", "D1002.1-J1002.5", "D1002.2-J1002.2"); near(4, "D1001.1-K1001.A2")
region(56, 20, 90, 41, "U1004 K1002 Q1002 D1003 D1004 C1025 C1026 C1027 C1028 R1020 R1021 R1022 R1023 R1024 R1025 R1026 R1027 R1028")
near(8, "C1027.1-U1004.8", "C1028.1-U1004.4"); near(4, "D1003.1-J1003.6", "D1003.2-J1003.2", "D1004.1-K1002.A2")
# ---- frozen placement: spots found by the optimiser, then moved by hand to keep the high-current paths clear
ROW = {"R102": 29.1, "R103": 30.14, "C103": 31.17, "C104": 32.19, "R104": 33.22, "C110": 34.7}   # under U101, in the order of its pins
MOVED = {"C202": (1.0, .15, 0), "C929": (.27, 0, 0), "C930": (.27, 0, 0), "C910": (.35, 0, 0), "C911": (.35, 0, 0), "R518": (.95, 0, 0), "C208": (.5, 0, 0), "C411": (0, 0, 180)}
RAILS = {"GND", "+3V3", "+3V3A", "+5V", "SYS", "/PD_OUT", "+4V5", "-4V5", "/BAT"}
KEEP = []          # boxes with no parts
GAP = {"J501": .3} # extra room round a part
NETW = {"/Headphones/FIN_L": 4, "/Headphones/FIN_R": 4, "/USB_DP": 3, "/USB_DM": 3, "Net-(D103-K)": 3, "/MCU/HSE_IN": 3, "/MCU/HSE_OUT": 3, "Net-(Q301-D)": 4, "Net-(D301-A1)": 3}
