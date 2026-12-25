"""Where things go on the v2 board. mm, origin top left, x right, y down. Front of the speaker is up, rear is down.
FIXED: placed by hand (x, y, rotation). REGION: the optimiser (place.cpp) finds the spot inside this box.
NEAR: pad pairs that must sit close, with a weight. All other nets are only kept short."""
W, H = 100.0, 90.0
HOLES = [(4, 4), (96, 4), (16.5, 86), (96, 86)]   # M3
HOLE_KEEP = 3.3
FID = [(4, 86), (98, 10.2), (20, 5)]     # 1 mm marks for the assembly machine
# areas closed to other copper: layers, what is kept out, corners
KEEPOUT = []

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
fix("J6", 53.5, 7.65, 180); fix("J7", 68.5, 7.65, 180); fix("J8", 29.2, 7.65, 180)          # speakers, front
fix("J2", 7.65, 19.1, 270); fix("J3", 12.3, 38.9, 0)          # battery at the left edge. The rocker plug is upright and inland: at the edge its wires came 9 mm from the antenna, and Espressif wants 15
fix("J1", 31, H - 6.2, 0); fix("J5", 85.6, H - 5.4, 90); fix("SW2", 51, H - 3, 180)   # rear: USB-C, aux, power button. The jacks' 6 mm noses are lower than the board, so their bodies end 0.35 mm outside it: a board cut 0.2 mm too big still lets them sit flat
fix("J9", W - 16.95, 43.2, 0); fix("J10", W - 5.4, 63.9, 180); fix("J11", W, 35.2, 0)   # right: headphones
fix("U8", 6.5, 69, 90)       # antenna hangs over the left edge
fix("SW1", 80, 12.2, 0)      # volume knob, goes up through the top


# ---- amplifiers: outputs up, straight into the coils, filter capacitors, plug
def amp(cx, cy, u, c, stereo):
    fix(u, cx, cy, 0)
    n = lambda k: f"C{c + k}"
    fix(n(0), cx - 3.75, cy, 270); fix(n(2), cx + 3.75, cy, 270)          # 100 nF at the PVDD pins
    fix(n(1), cx - 6.2, cy + 1, 270); fix(n(3), cx + 6.05, cy + 1, 270)  # 22 uF
    fix(n(4), cx - 9.05, cy + 7.1, 0); fix(n(5), cx + 9.05, cy + 7.1, 180)
    for k in (6, 7, 8, 9, 10):
        REGION[n(k)] = (cx - 4.3, cy + 0.6, cx + 4.3, cy + 9)
    b = c + (11 if stereo else 11)
    fix(f"C{b}", cx - 3.75, cy - 2.25, 270); fix(f"C{b + 1}", cx - 0.98, cy - 3.75, 0)
    fix(f"C{b + 2}", cx + 3.75, cy - 2.25, 270); fix(f"C{b + 3}", cx + 0.98, cy - 3.75, 180)
    near(8, f"{n(6)}.1-{u}.6", f"{n(6)}.2-{u}.5"); near(14, f"{n(7)}.1-{u}.6"); near(12, f"{n(8)}.1-{u}.7", f"{n(9)}.1-{u}.18", f"{n(10)}.1-{u}.19")
    ro = "R67" if stereo else "R68"
    REGION[ro] = (cx - 4.3, cy + 0.6, cx + 4.3, cy + 9)
    near(4, f"{ro}.1-{u}.8")


amp(61, 24.4, "U10", 83, True)
amp(29.5, 24.4, "U11", 102, False)
for k, x in (("L5", -3.6), ("L7", 3.6)):
    fix(k, 61 + x, 24.4 - 8, 90)
fix("L4", 61 - 11.1, 24.4 - 5.5, 90); fix("L6", 61 + 11.1, 24.4 - 5.5, 90)
fix("L8", 29.5 - 3.6, 24.4 - 8, 90); fix("L9", 29.5 + 3.6, 24.4 - 8, 90)
fix("C99", 61 - 2.6, 24.4 - 12.85, 0); fix("C101", 61 + 2.0, 24.4 - 12.85, 180)
fix("C98", 61 - 11.1, 24.4 - 10.3, 180); fix("C100", 61 + 11.1, 24.4 - 10.3, 0)
fix("C117", 29.5 - 4.3, 24.4 - 12.85, 180); fix("C118", 29.5 + 4.3, 24.4 - 12.85, 0)

fix("C107", 41.6, 22.75, 90)      # away from J4, so the debug cable goes in easily

# ---- battery path, left edge
fix("F1", 13.2, 24.6, 270); fix("Q1", 12.5, 46.6, 0); fix("Q2", 17.5, 46.6, 180); fix("D4", 9.0, 50.75, 180)
region(0.6, 43, 19.6, 59.1, "R20 C31 C32 R21 R22 Q3 Q4 R23 R24 C34")
fix("C33", 29.5, 41, 0)
near(4, "D4.1-Q1.1", "Q4.3-R21.1", "C34.1-Q3.1"); near(5, "R20.1-Q1.4", "C31.1-Q1.4", "C32.1-Q1.4", "C32.2-Q1.5", "C31.2-Q1.3", "R22.1-Q2.4", "R21.2-Q1.4")
near(4, "C33.1-C26.1")

# ---- charger, turned so VBUS faces the USB socket, BAT the battery and the control pins the MCU
ux, uy = 31.0, 57.0
ch = lambda ref, x, y, r: fix(ref, ux + y, uy - x, r + 90)
ch("U3", 0, 0, 0); ch("L1", 0, -7.5, 0)
fix("C19", 31.95, 53.4, 180); fix("C29", 29.02, 53.55, 90)      # leave the BAT and SYS columns free
ch("C14", -2.4, -3.0, 180); ch("C20", 2.4, -3.0, 0)
for i, r in enumerate(("C15", "C16", "C17")):
    ch(r, -5.5 - 2.5 * i, -4, 90)
ch("C21", 5.6, -4, 90); ch("C22", 8.1, -4, 90)
for i, r in enumerate(("C23", "C24", "C25")):
    ch(r, 5.6 + 2.5 * i, -8.9, 90)
fix("C26", 32.15, 48.27, 0); fix("C27", 32.15, 50.72, 0)      # BAT pads in one straight column under C33
region(22, 48, 42, 72, "C11 C12 C13 C18 C19 C28 C29 C30 R13 R14 R15 R16 R17 R18 R19")
near(20, "C11.1-U3.9"); near(8, "C12.1-U3.8", "C13.1-U3.8"); near(14, "C30.1-U3.5")
near(12, "C18.1-U3.4", "C19.2-U3.19"); near(5, "C18.2-U3.28", "C19.1-U3.26")
near(8, "C29.1-U3.24", "C28.1-U3.18", "R14.1-U3.20", "R17.1-U3.17", "R19.1-U3.16"); near(3, "R15.1-C26.1")

# ---- USB-C and PD chip
fix("U1", 32.5, 73.2, 180)
region(20, 63, 44, H - 0.6, "C1 C2 C3 C4 C5 C6 C7 C8 C9 C10 D1 D2 D3 U2 R1 R2 R3 R4 R5 R6 R7 R8 R9 R10 R11 R12")
near(10, "D1.4-J1.A4", "U2.1-J1.A6", "U2.2-J1.A7", "D2.1-J1.A5", "D2.2-J1.B5"); near(5, "D3.1-J1.B9", "C2.1-U1.23", "C1.1-U1.23", "R1.1-J1.SH")
near(8, "C8.1-U1.1", "C9.1-U1.4", "C10.1-U1.38", "C3.1-U1.28", "C4.1-U1.29"); near(6, "C5.1-U1.20", "C6.1-U1.20", "C7.1-U1.20")


# ---- 3.3 V and 5 V converters
def buck(box, u, l, cin, cinhf, boot, ss, rt, rb, cout):
    region(*box, " ".join([u, l, *cin, cinhf, boot, ss, rt, rb, *cout]))
    near(30, f"{cinhf}.1-{u}.3", f"{cinhf}.2-{u}.4"); near(14, f"{l}.1-{u}.5"); near(12, f"{boot}.1-{u}.6"); near(6, f"{boot}.2-{u}.5")
    for c in cin:
        near(10, f"{c}.1-{u}.3", f"{c}.2-{u}.4")
    for c in cout:
        near(6, f"{c}.1-{l}.2"); near(2, f"{c}.2-{u}.4")
    near(10, f"{rt}.2-{u}.8", f"{rb}.1-{u}.8", f"{ss}.1-{u}.7"); near(2, f"{rt}.1-{cout[0]}.1")


buck((38, 60, 55, 84), "U4", "L2", ["C35", "C36"], "C37", "C39", "C38", "R25", "R26", ["C40", "C41", "C42"])
buck((38, 60, 55, 84), "U5", "L3", ["C43", "C44"], "C45", "C47", "C46", "R27", "R28", ["C48", "C49"])
region(54, 58, 78, 86, "U6 C50 C51"); near(10, "C50.1-U6.1", "C51.1-U6.5")

# ---- MCU
region(34, 36, 66, 66, "U7")
region(32, 34, 68, 72, "Y1 C52 C53 C54 C55 C56 C57 C58 C59 C60 C61 C62 C63 C64 R29 R30 R31 R32 R33 R34 R35 R36 R37 R38 R39 R40 R41 R42 R43 R44 R45 R46 R47 R48 R49")
region(33, 30, 70, 76, "J4")
near(30, "C52.1-U7.19"); near(14, "C53.1-U7.32", "C54.1-U7.48", "C55.1-U7.64", "C58.1-U7.13", "C59.1-U7.1"); near(8, "C56.1-U7.13"); near(4, "C57.1-U7.19")
near(14, "C63.1-U7.30", "C64.1-U7.62"); near(12, "Y1.1-U7.5", "Y1.3-U7.6"); near(6, "C60.1-Y1.1", "C61.1-Y1.3", "C62.1-U7.7")
near(6, "R30.1-U7.8", "R31.1-U7.9", "R32.1-U7.11", "R33.1-U7.34", "R34.1-U7.33", "R35.1-U7.36", "R36.1-U7.37", "R37.1-U7.51", "R38.1-U7.54", "R39.1-U7.53")

near(5, *(f"R{r}.1-U7.{p}" for r, p in ()))
# ---- added plugs: anywhere with room, away from the antenna and the knob
fix("J12", 40.95, 9.2, 90); fix("C147", 47.15, 13.5, 90); region(36, 27.3, 47.3, 52, "J13"); region(20.5, 30, 52, H - 0.6, "C148 R97 R98"); fix("R99", 44.5, 30.6, 90); fix("R100", 46.05, 30.6, 90); near(6, "C147.1-J12.2", "C148.1-J13.1", "R97.1-U8.8", "R98.1-U8.9")
# ---- radio, controls
region(0.6, 79, 22, H - 0.6, "C65 C66 C67 R51"); region(20, 52, 40, 86, "R50"); near(8, "C66.1-U8.2"); near(5, "C65.1-U8.2"); near(8, "C67.1-U8.3", "R51.2-U8.3")
fix("D5", 79.25, 2.75, 0); region(76.5, 0.7, 92.5, 7, "R57 R58 R59")
region(72, 7, 99.5, 24, "R52 R53 R54 C68 C69 C70"); region(42, 74, 62, H - 0.6, "R55 R56 C71")

# ---- aux input
region(54, 62, 81, H - 0.6, "U9 C72 C73 C74 C75 C76 C77 C78 C79 C80 C81 C82 R60 R61 R62 R63 R64 R65 R66 D6"); near(6, "R64.2-C77.1")
near(10, "C76.1-U9.3", "C78.1-U9.4", "C80.1-U9.1"); near(5, "C77.1-U9.3", "C79.1-U9.4", "C81.1-U9.1", "C73.2-U9.13", "C75.2-U9.14"); near(6, "D6.1-J5.5", "D6.2-J5.2")

# ---- headphones
region(56, 32, 90, 80, "U12 U13 U14 C119 C120 C121 C122 C123 C124 C125 C126 C127 C128 C129 C130 C131 C132 C133 C134 C135 C136 C137 C138 C139 C140 R69 R70 R71 R72 R73 R74 R75 R76 R77 R78 R79")
region(60, 36, 90, 76, "K1 Q5 D7 R80 R81"); region(66, 38, 99.4, 76, "D8 R82 R83 R84 R85 R86 R87 C141 C142")
near(12, "C119.1-U12.1", "C120.1-U12.8", "C121.1-U12.20", "C124.1-U12.2", "C124.2-U12.4", "C127.1-U12.5", "C125.1-U12.18"); near(5, "C122.1-U12.8", "C123.1-U12.1", "C126.1-U12.18")
near(12, "C128.1-U13.3", "C129.1-U13.10", "C129.2-U13.9", "C132.1-U13.5", "C130.1-U13.11", "C133.1-U13.6"); near(5, "R70.2-U13.2", "R71.1-U13.2", "R72.2-U13.7", "R73.1-U13.7")
near(10, "C139.1-U14.8", "C140.1-U14.4"); near(6, "R76.1-U14.2", "R79.1-U14.6", "C136.1-U14.2", "C138.1-U14.6", "D8.1-J10.5", "D8.2-J10.2")
near(14, "C131.1-U14.8", "C134.1-U14.4", "C76.1-U9.3"); near(10, "R79.1-U14.6", "R76.1-U14.2", "D6.1-J5.5", "D6.2-J5.2", "D8.1-J10.5", "D8.2-J10.2"); near(4, "D7.1-K1.A2")
region(54, 22, 95, 46, "U15 K2 Q6 D9 D10 C143 C144 C145 C146 R88 R89 R90 R91 R92 R93 R94 R95 R96")
near(8, "C145.1-U15.8", "C146.1-U15.4"); near(4, "D9.1-J11.4", "D9.2-J11.2", "D10.1-K2.A2")
fix("K2", 60.0, 40.55, 0)      # as high as the two bulk capacitors allow
# ---- frozen placement: spots found by the optimiser, then moved by hand to keep the high-current paths clear
ROW = {"R2": 29.1, "R3": 30.14, "C3": 31.17, "C4": 32.19, "R4": 33.22, "C10": 34.7}   # under U1, in the order of its pins
MOVED = {"C12": (1.0, .15, 0), "C111": (.27, 0, 0), "C112": (.27, 0, 0), "C92": (.35, 0, 0), "C93": (.35, 0, 0), "R46": (.95, 0, 0), "C18": (.5, 0, 0), "C45": (0, 0, 180)}
RAILS = {"GND", "+3V3", "+3V3A", "+5V", "SYS", "/PD_OUT", "+4V5", "-4V5", "/BAT"}
SMALL = .08       # room between the outlines (they already keep 0.25 mm) of small parts
KEEP = [(10.6, 29, 15.8, 32.2), (4, 43.9, 16.1, 45), (4, 44, 10.4, 46.5), (8.8, 45, 10.7, 48), (18.4, 44.2, 20, 48.7), (16.5, 48.5, 20, 50.3), (68.4, 22.9, 74.9, 28), (47.3, 22.9, 53.6, 28), (15.8, 22.9, 22.2, 28), (50.5, 76.4, 54.75, 83.1)]          # boxes with no parts: battery, amplifier and 5 V copper
GAP = {"J4": .3, "J12": .3, "J13": .3, "J3": .3} # extra room round a part
NETW = {"/Headphones/FIN_L": 4, "/Headphones/FIN_R": 4, "/USB_DP": 3, "/USB_DM": 3, "Net-(D3-K)": 3, "/MCU/HSE_IN": 3, "/MCU/HSE_OUT": 3, "Net-(Q1-D)": 4, "Net-(D4-A1)": 3} | {f"/I2S{a}_{b}": 2 for a in "123" for b in ("CK", "WS")}
