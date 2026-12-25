"""All dimensions of the v17 enclosure, mm.
Frame: X = width (0 = middle, + = right seen from the front), Y = depth (0 = front face, + = rear), Z = up (0 = underside of the base).
The board is drawn from above with its front edge at the top of the drawing. Its drawn RIGHT edge (headphones) is therefore the
speaker's LEFT side seen from the front, and its drawn left edge (battery, rocker, radio) is the speaker's right side: X = BX0 - x.
Source tags: [D] maker drawing or model, [M] measured on the exported board, [R] retailer's own 3D file, [P] photo estimate, [A] assumed, [C] chosen here."""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, '..', '..', '..'))

# ---- outside [C]
W, D, H = 163.0, 156.0, 82.0
R_OUT = 8.0
T = 3.0                       # shell walls and top
BASE_T = 4.0                  # base plate
FRONT_IN = 5.0                # inside face of the front wall
GAP = 0.6                     # shell to base box, all round
COL_R, COL_X, COL_Y = 4.8, 75.8, 150.3     # shell screw columns, rear corners (far out, so the pack's rear end stays free)
COL_FX = 74.3                 # the same, front row
COL_FY = 19.5                 # shell screw columns, front row
ZTOP_IN = H - T

# ---- woofer Tang Band W3-2052SC. EVERYTHING HERE MUST BE CHECKED ON A REAL ONE
WF_SQ = 82.55                 # square frame, listed as 3.25 in [P: shape from photo]
WF_CORNER_R = 4.0             # [P]
WF_HOLE_SQ = 68.0             # hole square: 68.0 in Parts Express's own enclosure for this woofer [R]; photo gave 68.25
WF_CUTOUT = 73.0              # opening in the same retailer file [R]; the shop table says 76.2
WF_FRAME_T = 13.3             # frame block thickness [P, +/-1.5]
WF_GASKET = 3.3               # factory foam gasket, free [P]
WF_GASKET_COMP = 1.0          # how far it is squeezed [A]
WF_DEPTH = 44.45              # frame front to magnet back [shop table, 1.75 in]
WF_TOL = 1.5                  # uncertainty used for the worst case
WF_X, WF_Y = -18.9, 102.7
WF_SCREW_L = 30.0             # M5 x 30 cap head wood screw, as the retailer's kit uses [R]
WF_SCREW_CLR = 5.4

# ---- front drivers Dayton ND65-4 [D: maker STEP]
DR_X, DR_Z = 41.0, 42.0
DR_FRONT = 6.5                # surround front at rest; 4.5 behind the grille (3.5 travel + 1)
DR_FLANGE = DR_FRONT + 3.25   # flange front
DR_SEAT = 11.3                # baffle face the 0.8 mm (squeezed) gasket lies on
DR_POCKET = 33.0              # half pocket width, flange is 32.0 x 32.5
DR_HOLE = 26.75
DR_HOLES = 23.4               # half hole pitch
BAFFLE_T = 4.0
GRILLE_T = 2.0

# ---- pack 4S1P, 2 x 2, cells along Y
PACK = (43.5, 80.0, 43.5)     # with wrap; 75 cells and links + 5 for the protection board [A]
PACK_MAX = (45.5, 80.0, 45.5) # largest pack that still goes in, checked by the scripts
PACK_X0, PACK_Y0, PACK_Z0 = 31.05, 60.9, 4.6
BAY_X0 = 29.5                 # inner face of the bay toward the woofer chamber
BAY_ZTOP = 52.6
BAY_Y0, BAY_FWALL = 57.3, 1.8 # inner face and thickness of the bay's front wall; it stands 2.5 further forward than the woofer chamber's
STOP = 0.4                    # pack to the two stop ribs (foam tape goes here)
GLAND = (44.0, 60.0, 72.0, 84.0)   # opening for the pack lead, x0 x1 y0 y1

# ---- woofer chamber
BAY_WALL = 1.8                # bay walls next to the shell
WALL = 2.4                    # base box walls
BOX_Y0 = 58.0                 # front face of the box
NOSE_X, NOSE_Y0 = 19.0, 29.2  # part of the chamber that reaches forward between the drivers
RIM_Z = 55.0                  # top of the walls
ROOF_Z0, ROOF_T = 56.0, 3.0   # 2 mm foam squeezed to 1 mm
LAND = 5.0                    # width of the foam land

# ---- board [M]
BX0, BY0 = 31.15, 58.55       # board corner (0,0) in the speaker frame
BZ = 62.0                     # underside of the board
BW, BD, BT = 100.0, 90.0, 1.6
HOLES = [(4, 4), (96, 4), (16.5, 86), (96, 86)]
SHAFT = (87.57, 14.7)         # encoder shaft
LED = (79.25, 2.75)
USB_X, BTN_X, AUX_X = 31.0, 51.0, 85.6
HP44_Y, HP635_Y, HP35_Y = 35.2, 50.43, 63.9     # socket axes; 6.35 mm = J9 y 43.2 + 7.23 measured on the model
Z_USB, Z_BTN, Z_PJ, Z_635, Z_44 = 2.98, 3.1, 4.1, 8.1, 4.85     # centres above the underside of the board
NOSE_635, NOSE_35, NOSE_44, NOSE_AUX = 8.85, 3.65, 3.5, 3.65     # how far the sockets stand past the board edge
bx = lambda x: BX0 - x
by = lambda y: BY0 + y

# ---- screws and inserts
PILOT = 2.0                   # radius of the hole for an M3 heat-set insert (4.0 mm)
INS_L = 5.7                   # Ruthex RX-M3x5.7
CLR = 1.7                     # M3 clearance radius

# ---- rocker NKK JWMW21RA1A [D: NKK series JW sheet, page B44/B45]
RK_Y, RK_Z = 40.0, 67.5
RK_CUT = (25.0, 15.4)         # panel hole; panel 1 to 4 mm
RK_BEZEL = (29.6, 21.0, 3.0)
RK_BODY = (22.6, 15.0, 18.5)  # behind the panel face
RK_TERM = 7.5

# ---- knob and light
DISH_R, DISH_Z = 11.7, 77.0   # knob well
KNOB_R, KNOB_H = 11.0, 13.0   # [A] 22 mm knob for a 6 mm D shaft
PIPE_R = 1.5                  # [A] 3 mm light pipe

# ---- connector plates
PL_FL, PL_FOAM, PL_REB = 2.0, 0.5, 1.0     # flange, foam squeezed, how deep the wall is cut back
FOOT_H = 12.0                 # [C] printed TPU foot

# ---- microphone board (optional), hangs under the shell's top, parts side down, plug to the rear. Seen from above its drawing is mirrored: X = MIC_X0 + x, Y = MIC_Y0 + y
MIC_X0, MIC_Y0, MIC_Z = -8.3, 24.5, 76.5  # board corner (0,0); Z of its bare side
MIC_W, MIC_D, MIC_T = 20.8, 17.75, 1.0     # as in DesktopSpeaker-mic-kicad/generator/board.py
MIC_HOLES = [(2.6, 2.2), (18.2, 2.2)]
MIC_PORT = (9.4, 3.1)
MIC_GASKET = (3.6, 1.5, 1.0)               # outer and inner radius, squeezed thickness
MIC_HOLE_R, MIC_SKIN = 1.0, 0.6            # sound hole, stopped short of the outside: drill the last bit open only when the microphone is fitted
M2_R, M2_L = 1.6, 3.0                      # [A] M2 heat-set insert, 3 mm long, for a 3.2 mm hole
