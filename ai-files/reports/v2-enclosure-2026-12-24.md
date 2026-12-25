# v2 enclosure (CAD v17), 2026-12-24

First full version, to look at. **Do not print it before the woofer has been measured.**

Everything fits the target size of 163 x 156 x 82 mm. The script finds 0 unintended overlaps, every part can be put in along its real path, and every screw can be reached.

**Checked again on 2026-12-25** with the remade board: new cable plugs, new 4.4 mm socket, and the rocker, expansion and microphone plugs that stand upright. Only the side plate changed, because the 4.4 mm socket moved 0.7 mm.

**Checked once more the same day with the optional microphone board** (`mic-board-2026-12-25.md`). Only the shell changed: two screw posts, a gasket pad, a rest rib and a sound hole that stops 0.6 mm below the surface. Print it as it is, also without the microphone.

- Model: `ai-files/cad/v17/`. Rebuild everything with `python ai-files/cad/v17/build.py` (6 to 12 minutes).
- Files: `step/` (assembly and every printed part), `stl/` (turned the way they print), `renders/` (11 pictures), `out/` (all check results).
- The assembly STEP leaves out the smallest board parts to save space. The checks use all of them.

![Outside](../cad/v17/renders/1_front_left.png)
![Exploded](../cad/v17/renders/6_exploded.png)

## Size

| | mm |
|---|---|
| Body, W x D x H | 163 x 156 x 82 |
| Height with feet | 94 |
| Height with feet and knob | 103 |
| Sticking out: rocker / rear and side plates | 7 / 1.5 |

## How it is built

1. **Base:** floor, woofer chamber and battery bay in one print.
2. **Roof** over the woofer chamber, on foam. The board stands on it. Three of the four board screws also hold the roof.
3. **Shell** comes down over everything. 5 screws from below, one 2 mm foam cord as the only gasket line.
4. **Two connector plates** (left side and rear) go in from outside after the shell.
5. **Front drivers go in last, from the front.** This differs from the review's idea that the shell carries them: their motors would hit the speaker cable plugs on the way down.

**Left and right:** the board drawing has its front edge at the top, so its right edge becomes the speaker's **left** side seen from the front. Headphones are on the left. Battery plug, rocker and radio are on the right.

## Volumes

| Space | Net | Target |
|---|---|---|
| Woofer chamber | 0.41 L | 0.40 to 0.55 L, met near the low end |
| Front chamber (both drivers, board) | about 0.65 L | older CAD target 0.8 L, **not met** |
| Battery bay | 0.21 L, 0.065 L free | none |

The smaller front chamber costs little: calculated from the driver's data sheet, 0.6 dB at 100 Hz against 0.8 L, and 0.9 dB against the 0.9 L the review hoped for. More volume would need a taller body.

## Battery and gas vent

The pack is 4S1P, 2 x 2 cells, drawn as 43.5 x 80 x 43.5 mm. The 80 is 75 for cells and links plus 5 for the protection board (assumed). Cells in such a pack alternate direction, so safety vents face both ends.

| Gas room | mm |
|---|---|
| Front end, all four cells | 3.6 |
| Rear end, to the wall | 9.7 |
| Rear end, nearest thing behind a cell's vent area (screw boss, screw column) | 3.57 and 4.34 |

- To make this room, the bay's front wall moved 3.1 mm forward, the hatch screws moved to the rear wall, and the two rear shell screw columns moved 1.5 mm towards the corners. The lead opening stayed.
- One upright rib at each end stops the pack. It touches the middle of the end face, between the cells, and covers no vent. Put 0.4 mm of foam tape on it.
- The bay is closed off from both speaker chambers. The lead goes up through a printed soft gland.
- **Free vent path: about 4.8 cm2**, the space round the pack on the way to the slots. The slots themselves are 13.2 cm2, now with one opening straight below each end gap.
- Need: a study of 5 Ah 21700 cells reports 8.3 L of gas from one full cell. I have that only from a search summary, not from the paper itself. Assuming it gets out in 2 seconds and expands 3 times with heat, 1 to 2.3 cm2 is enough.
- **This is an estimate, not a proof.** I found no figure for how fast the gas comes out. Ask the pack maker.

**Largest pack:** 45.5 x 45.5 x 80 mm goes in, with 0.37 mm to the bay. It needs rounded long edges (10 mm radius, as four round cells give). A bigger pack costs vent path and antenna distance:

| Pack | Vent path | Antenna to pack (15 wanted) |
|---|---|---|
| 43.5 x 43.5 x 80 | 4.8 cm2 | 15.8 mm |
| 44 x 44 x 80 | 4.4 cm2 | 15.2 mm |
| 45 x 45 x 80 | 3.5 cm2 | 14.2 mm |
| 45.5 x 45.5 x 80 | 3.0 cm2 | 13.7 mm |

So ask for 44 x 44 x 80 or less, and never accept more than 45.5 x 45.5 x 80, wrap and board included.

**Taking the battery out:** hatch off (2 screws), but its plug is on the board, so the shell must come off too: 15 screws in total. The woofer stays in.

## Screws: 29, inserts: 23 (31 and 25 with the microphone)

| Screw | Number | For |
|---|---|---|
| M3 x 16 | 3 | board and roof |
| M3 x 6 nylon | 1 | board, next to the antenna |
| M3 x 10 | 1 | roof |
| M3 x 10 nylon | 1 | roof, next to the antenna |
| M3 x 12 | 5 | shell |
| M3 x 8 | 10 | 8 front drivers, 2 hatch |
| M3 x 8 countersunk | 4 | connector plates |
| M5 x 30 wood screw | 4 | woofer, from below into its frame |
| M2 x 4 | 2 | microphone board, only if fitted |

The two nylon screws cut their own thread in the plastic. Metal ones there would sit about 10 mm from the antenna.

## Assembly order

1. Press in the inserts. Stick the foam on the base, the roof and the two plates.
2. Woofer down into the base, 4 screws from below. Lead through the grommet in the roof.
3. Pack up from below, plug first through the opening. Close the gland round the wires.
4. Hatch: tongues in at an angle, swing shut, 2 screws.
5. Roof down, 2 screws.
6. Board down, 4 screws. Plug in the woofer, battery and speaker cables. If used, plug in the expansion and microphone cables from above. The debug connector is open from above.
7. Only with the microphone: drill its sound hole through with a 2 mm drill, stick on the dust mesh and the gasket, screw the board under the shell's top, and plug its cable into J13 together with the rocker's.
   Fit the rocker and the light pipe in the shell. Plug the rocker cable into the board. Shell down, 5 screws from below.
8. Side plate, then rear plate with the button pusher, 2 screws each.
9. Connect the front drivers and fit them from the front, 8 screws.
10. Grille, knob, feet.

The script moves the parts in steps of 0.5 to 1.5 mm. As a test of the test, the shell moved 1.5 mm sideways does collide.

## Hardware to buy, for one speaker

| Item | Number | Note |
|---|---|---|
| Heat-set insert M3 x 5.7, for a 4.0 mm hole | 23 | drawn as Ruthex RX-M3x5.7 |
| M3 x 16 button head | 3 | |
| M3 x 12 button head | 5 | |
| M3 x 10 button head | 1 | |
| M3 x 8 button head | 10 | |
| M3 x 8 countersunk | 4 | |
| M3 x 10 nylon | 1 | |
| M3 x 6 nylon | 1 | |
| M5 x 30 cap head wood screw | 4 | check on the real woofer |
| Closed-cell foam cord, 2 mm | 0.7 m | shell to base; buy 1 m |
| Closed-cell foam sheet, 2 mm, sticky | 110 x 130 mm | woofer chamber roof |
| Closed-cell foam sheet, 1 to 1.5 mm, sticky | about 150 x 100 mm | plates, sockets, driver seats |
| Foam strip for the pack | about 0.3 m | sides, top and the 2 stop ribs |
| Snap grommet, 6.35 mm hole, 1.6 mm wall | 1 | woofer lead, flange up to 11 mm |
| Light pipe, 3 mm round | 16 mm long | cut to length |
| Knob, 6 mm D shaft, 22 mm at most | 1 | or print the one in `stl/` |
| Double-sided foam tape (VHB type) | 4 pieces, 18 x 12 mm | feet |
| Sealing putty or silicone | a little | driver terminals, roof screws |
| Rocker NKK JWMW21RA1A | 1 | |
| Microphone, optional: M2 x 4 screws and M2 x 3 heat-set inserts (3.2 mm hole) | 2 each | plus 1 mm soft foam and dust mesh |
| Grille screws | 0 | the grille pushes in on two pegs |

Buy a few spare screws and inserts. The feet and the cable gland are printed in soft TPU.

## Fit

| Item | Clearance, mm | Result |
|---|---|---|
| Board and parts to shell (encoder bushing in its hole) | 0.51 | pass |
| Pins under the board to roof | 0.89 | pass |
| Sockets to side plate | 0.30 | pass, tight |
| Sockets to rear plate | 0.39 | pass, tight |
| Button to pusher | 0.20 | pass |
| Light to light pipe | 0.75 | pass |
| Speaker plug J7 to front driver | 3.55 | pass |
| Speaker plug J6 to front driver | 7.02 | pass |
| Woofer plug J8 to shell | 9.80 | pass |
| Battery plug J2 to shell | 9.80 | pass |
| Upright plugs (rocker J3, expansion J12, microphone J13) to the shell above | 3.80 | pass |
| Wires of the upright plugs, bent flat, to the shell | 0.80 | pass, tight. See "Assumed" |
| Microphone board and its plug to the parts below (woofer plug J8) | 1.14 | pass |
| Microphone cable plug to the shell | 0.70 | pass |
| Microphone wires, bent, to a plug on the expansion connector J12 | 0.15 | pass, tight, only if both are used |
| Rocker terminals to front driver | 5.05 | pass |
| Front driver to woofer box | 0.90 | pass |
| Woofer magnet to roof | 5.25 | pass |
| Woofer frame to box wall | 1.03 | pass |
| Pack to stop ribs | 0.40 | pass |
| Largest pack (45.5) to bay | 0.37 | pass |
| Pack to hatch | 1.00 | pass |
| Knob to shell | 0.60 | pass |
| Woofer screw heads to desk | 7.00 | pass |
| Antenna to pack | 15.76 | pass (15 wanted) |
| Antenna to cable plugs and wires | 19.6 | pass |
| Antenna to metal screws and inserts | 20.1 | pass |

The 0.3 to 0.5 mm gaps are smaller than a careless print. Print the two plates first and try them on the board.

## Limits you will notice

- **Headphone plugs:** the 6.35 mm socket is the longest, so the 4.4 and 3.5 mm sockets sit about 10.5 mm deep in a shared recess. Straight plugs with a barrel up to 13 mm (4.4) and 11.5 mm (3.5) fit. Right-angle plugs do not.
- **Knob:** 22 mm at most, because the light is 14.6 mm from the shaft.
- **Under the base:** the woofer blows out through a 12 mm gap. That is 68 cm2, against a cone of 29 cm2.

## Needs the real woofer

Its frame, holes, depth and gasket come from photos, a shop table and Parts Express's own box files. All values are named `WF_...` in `params.py`.

| Measure | Used now | If it is 1.5 mm more |
|---|---|---|
| Frame width | 82.55 | 0.28 mm left to the wall, still fits |
| Depth | 44.45 | 2.75 mm left to the roof, also with 1 mm less gasket squeeze |
| Hole square | 68.0 (photo 68.25) | the base's holes must move |
| Opening | 73.0 (the shop table says 76.2) | the opening and guard change |
| Frame thickness | 13.3 | not critical, the 30 mm screw passes through |
| Gasket | 3.3, squeezed to 2.3 | woofer height changes |

Also check the size of the holes in the frame: M5 wood screws are what the Parts Express kit uses. These follow from the woofer: the base's opening, guard and 4 holes, the chamber's width and height, the roof height, and so the board and body height.

## Second-choice woofer

The W3-2052SC is a clearance item at Parts Express. If it runs out, use the **Tang Band W3-2345S** (Parts Express 264-821, USD 60.10, 32 in stock on 24 December 2026). Its maker publishes a drawing (`../datasheets/TangBand_W3-2345S_drawing.jpg`), so its sizes are known.

| | W3-2052SC (used now) | W3-2345S | Fits the current base? |
|---|---|---|---|
| Frame | 82.55 square | 83 +/-0.5 square | Yes, about 0.5 mm left to the wall at worst |
| Hole square | 68.0 | 67.9 | Yes |
| Holes in the frame | M5 wood screws | 4.2 mm through, 7.8 recess | No, M4 screws with nuts |
| Magnet, above the frame front | 44.45 | 45.2 | Yes, 4.5 mm left to the roof with the same gasket |
| Cone in front of the frame | behind the frame front | stands 5.0 out, moves 7.7 more | **No.** The guard is in the way, and the feet must be taller |
| Opening | 73 | cone edge about 73 to 76 | No, needs about 77 |

So it needs a new opening, guard, feet and screws in the base. The rest of the enclosure can stay. By the shop's figures it is about 5 dB quieter for the same power (73 against 78.3 dB), but moves about 45% more air at full travel. In 0.41 L its resonance comes out near 71 Hz against 92 Hz. The sound target and the amplifier's limits were not recalculated for it.

The W3-1876S does not fit: it is 93 mm round with six holes.

## Assumed

- Pack length 80 mm, and that its 9-way plug passes through the 16 x 12 mm opening.
- Cable plugs 7.7 mm past the board edge. Loose wires are not modelled.
- **Upright plugs:** they reach 3 mm above their sockets, and their wires bend flat within another 3 mm. I could not get Molex's figure for the height with the plug in. Check it with a real plug before printing the shell.
- Knob, 3 mm light pipe, foam thicknesses, soft feet on double-sided tape, 4.0 mm holes for the inserts, a snap grommet for the woofer lead.
- The front chamber's volume is partly estimated.
- The ribs hold the pack front to back. Sideways and up it needs foam strips. Keep them off the end faces.

## Not proven

- **Airtightness.** The foam pads round the sockets are drawn, but the sockets themselves may leak through their insides. The driver flange covers the terminal notch by only about 2 mm, so add sealing putty there. The roof screws also need a dab of sealant.
- Strength, rattles, heat, and the gas release above.
- Printing: sizes fit the MK4S bed. The shell needs supports in the two driver pockets when printed top down. Not sliced.

## Changes needed on the board

None now. The enclosure relies on these staying where they are (board drawing, mm):

- The 4 mounting holes, the encoder shaft (87.57, 14.7) and the light (79.25, 2.75).
- Right edge, socket axes at y 35.2 (4.4 mm), 50.43 and 63.9. Nothing more than 8.85 past the edge.
- Rear edge, nothing more than 3.65 past it.
- Parts at most 14.5 high, 10.5 within 14 of the encoder shaft. Pins at most 2.4 below the board.

The checks used the remade board of 2026-12-25. `build.py` stops with an error if the board is ever incomplete.

## Sources

- Rocker: `ai-files/datasheets/NKK_JW_rocker_series.pdf` (cut-out 25.0 x 15.4 mm)
- 4.4 mm socket: G-Switch PJ-4R001A-5NGD01, data sheet in `ai-files/datasheets/`
- Woofer: [Parts Express box files](https://www.parts-express.com/pedocs/tech-docs/3D%20Files/TB_4-Pack_Enclosure_3D_Files.zip), [kit manual](https://www.parts-express.com/pedocs/manuals/300-7368_tb-4-pack-subwoofer-kit-assembly-manual.pdf)
- Front driver: Dayton's STEP and data sheet in `ai-files/cad/parts/`
