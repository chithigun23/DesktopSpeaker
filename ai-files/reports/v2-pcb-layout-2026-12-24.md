# v2 PCB layout (remade 2026-12-25)

**The board was placed and routed again on 2026-12-25**, for the owner's requests: Micro-Lock Plus plugs, cleaner routing, short part numbers, easier hand assembly, a cheaper 4.4 mm socket, and plugs for expansion and a microphone. What changed and what it gave: "Remade board" below. The reviews of 2026-12-24 further down were of the board before it, and use its old part numbers.

Board: `DesktopSpeaker-v2-kicad/DesktopSpeaker-v2.kicad_pcb`, revision 1.0. The board itself is **v1.0**: it is the first one to be made, and the number only goes up for a change needed after testing a made board. "v2" in folder names means the second design. Pictures and the assembly drawing with every part number: `ai-files/pcb/v2/`. Nothing is built or measured.

100 x 90 mm, 4 layers, 1.6 mm, parts on one side only (306, of which 305 are fitted: the microphone plug J13 is left off). v1 was 127.6 x 137.7 mm: the area is 49 % smaller.

| Layer | Use |
|---|---|
| Top, 1 oz | parts, power areas, signals |
| Inner 1, 0.5 oz | ground, one unbroken area |
| Inner 2, 0.5 oz | ground, with one SYS area for the amplifiers and converters |
| Bottom, 1 oz | signals, ground |

## Review list
| Point | Result |
|---|---|
| Design rules | 0 violations, 0 unconnected, 0 differences from the schematic. See "Rule exceptions" |
| 3D models | All 306 parts have one that loads. The Micro-Lock Plus plugs and the 4.4 mm socket are built from their makers' drawings |
| Copper against current | Solved on the real copper, table below. Away from chip pins the areas meet IPC-2221 at 10 C rise, or are close and only millimetres long. Next to the pins the copper is narrower than the rule, because the pins are 0.2 mm wide |
| Size | Set by the plugs along all four edges and by one-sided assembly. It also stays inside 100 x 100 mm, the cheapest size step at JLC (five boards are about A$41 in green, the chosen colour) |
| Mounting holes | M3. Three are 4 mm in from the corners. The fourth is at (16.5, 86), so that it is 15 mm from the antenna. Checked against the v2 enclosure model (`v2-enclosure-2026-12-24.md`) |
| Ground | The inner ground layer is one piece, 1,131 vias in all. 12 small pieces on top have no via of their own but join the ground copper. The largest is 6.7 mm2, under the USB power chip, held by the chip's own ground pads. One I2S line crosses the SYS area, for 0.3 mm. Extra ground vias stand where sound, USB and debug lines change layer |
| Finish | Logo and v1.0 at the right edge. Every chip, plug and transistor has its number on the board. 133 small parts have no room for one: use the assembly drawing |

## Remade board (2026-12-25)

### What changed
| Request | Done |
|---|---|
| Micro-Lock Plus 2.0 mm plugs | Battery 9-way, rocker 8-way, left and right 4-way, woofer 5-way. The current is shared over two or three contacts, 2.0 A each at most. Table: `v2-design-basis-2026-12-24.md` |
| Expansion plug | J12, 6-way: I2C, 3.3 V, ground, one interrupt line, 5 V. Add-ons must run their I2C side on 3.3 V, see the design basis |
| Microphone plug | J13, 7-way, wired to the radio chip. Not fitted, solder it on if you want it |
| Shorter part numbers | R1 to R100 and so on, no more than three digits. More of them now fit on the board |
| Nicer 4.4 mm socket | G-Switch PJ-4R001A-5NGD01, A$2.80 instead of A$11.25, with pins that go through the board |
| Easier to build by hand | `v2-hand-assembly-2026-12-25.md` |

**Rocker plug:** it first sat at the left edge, where its cable came about 9 mm from the radio's antenna. Espressif asks for 15 mm. It now stands upright further in, more than 15 mm away.

### Routing, before and after
Counted the same way on both boards, away from pads and vias.

| | Before | Now |
|---|---|---|
| True 90 degree corners | 0 | 0 |
| Corners that look square (two 45 degree bends less than 0.5 mm apart) | 24 | 20 |
| Same, 0.5 to 1 mm apart | 61 | 23 |
| Small zigzags | 138 | 62 |
| Branches that leave at a right angle | 13 | 8, and 13 more now leave at 45 degrees |
| Tracks not at 0, 45 or 90 degrees | 0 | 0 |
| Sound data lines, longest | 76 to 94 mm, 6 to 10 vias | 50 to 71 mm, 4 to 8 vias |

What is left has no room to change, and makes no difference at these speeds (3 MHz sound data, 12 Mbit/s USB). Two 45 degree bends are the normal way to turn a corner.

## Current
Solved with `generator/pcb/current.py` on the filled board, worst-case current.

| Path | A | Voltage drop | Loss |
|---|---|---|---|
| Pack to fuse, fuse to rocker | 6 | 7.6 and 17.3 mV | 0.15 W |
| Rocker to transistors, between them | 6 | 3.2 and 1.7 mV | 0.03 W |
| Transistors to charger | 6 | 34 mV | 0.21 W |
| Charger to coil, two sides | 5 | 12 and 15 mV | 0.14 W |
| Charger to left/right amplifier | 3 | 39 mV | 0.12 W |
| Charger to woofer amplifier | 3 | 22 mV | 0.07 W |
| Charger to both amplifiers together | 6 | 43 mV | 0.26 W |
| USB socket to PD chip, PD chip to charger | 3 | 14 and 23 mV | 0.11 W |
| Amplifiers to coils to speakers | 3 to 4 | under 12 mV each | under 0.04 W each |
| 3.3 V to the radio | 0.5 | 47 mV | 0.02 W |

The busiest vias carry 1.0 A (battery at the second transistor, and SYS with both amplifiers at 3 A), 0.80 A (right speaker) and 0.79 A (USB). The radio's 3.3 V passes through single vias at 0.5 A.

## Rule exceptions
In `DesktopSpeaker-v2.kicad_dru`, each limited to one part's own pads:
- USB-C socket: shell slots are drawn as two overlapping holes, and its locating holes sit 0.15 mm from its own pads (maker's land pattern).

Outlines of plugs that reach past the board edge are ignored. Pads of the side button were trimmed by up to 0.13 mm to keep 0.2 mm from its peg holes.

## Known compromises
- **Audio data lines** run closer than the 0.6 mm rule in places, 3 to 24 mm per pair. They are slow (about 3 MHz bit clock) and have ground under them. The lines the MCU drives have a series resistor; the two data lines back to it (`I2S1_SDI`, `I2S2_SDI`) have none. The longest, the clock to the radio and woofer amplifier, is 71 mm with 8 vias. Look at them with a scope on the first board, and set the MCU pins to low or medium speed.
- **Aux converter:** the word clock `I2S2_WS` passes near the converter, with a strip of ground between it and the two analogue input pins. Still listen for a tone on a silent aux input.
- **Charger setting pins** (PROG, ILIM, battery sense) pass 0.15 to 1.0 mm from switching copper, nearest at the pins themselves, against the 1 mm rule. The pins are neighbours on the chip.
- **Headphone clamp** (D8) sits 7 to 9 mm from the 3.5 mm socket, but 19 to 21 mm from the 6.35 mm one and 23 to 29 mm from the 4.4 mm one, along the lines. The clamp for the USB CC lines (D2) is on short branches.
- **C11** (100 nF at the charger input) is not the nearest capacitor to its pin.
- **Power button** ends level with the board edge, so the enclosure needs a pusher.

## Review of the remade board (2026-12-25)
Two fresh reviewers, one for power, plugs and manufacture, one for sound, logic and radio. No wrong pins, reversed parts or shorts. What they found, and what was done:

| Found | Now |
|---|---|
| The amplifiers' supply narrowed to 3.3 mm on the thin inner layer at 6 A | Fewer vias cut it, and it is doubled on the bottom: 43 mV instead of 53 |
| Rocker to transistors only 1.25 mm wide at one spot | 2.3 mm |
| One processor supply pin had its capacitor 5 mm away | 1.9 mm. The processor and its small parts moved a little |
| Expansion plug: a 5 V add-on could harm the amplifiers, and data lay beside clock | New pin order, 100 ohm in both lines (R99, R100), and a 3.3 V rule |
| USB, sound clock and I2C lines 0.15 mm from switching copper | USB and I2C now 1 mm or more, the sound clock 0.41 mm |
| Sound lines changed layer far from a ground via | Ground vias added beside them |
| Molex asks for a 0.15 mm stencil at the plugs, ours is 0.10 for the small chips | Openings 0.15 mm larger all round, and the plugs' pins get touched up with an iron |
| Open via holes under paste at the USB power chip and the radio | Paste cut away there, vias under the radio covered |
| Paste on the microphone plug's pads, though it is not fitted | None |
| 24 AWG wire has no margin at 2.0 A | 22 AWG only, for battery, rocker and speakers |
| Firmware: volume limit for the 4.4 mm output, and its plug switch could chatter | Both corrected, tested on the PC |

Left as they are: the USB pair is not side by side everywhere and differs by 11 mm, which is fine at 12 Mbit/s. C18 at the charger has a long way back to ground: look at it with a scope. Vias closer than 0.35 mm to a pad may only be covered, not filled, by JLC's plugging.

These corrections were checked with the tools above and by eye, not by a new reviewer.

## Independent review (2026-12-24)
Three reviewers checked the layout against the data sheets: power, audio/logic/radio, and footprints/manufacturing. They found no wrong pins, reversed parts or shorts. Each finding was measured on the board before it was changed, and measured again after. A fourth reviewer then checked the changes, see "Second check".

| Found | Now |
|---|---|
| Charger's power ground pin left through one via (1.78 A) | Ground area with 4 vias under the chip, busiest 0.67 A at 2.5 A |
| Single ground vias on C14 and C20 | Two or more each |
| Charger's REGN capacitor 4.4 mm away, on the other side of two vias | 1.0 mm, no via |
| Amplifier supply capacitors away from their pins | 0.6 mm (3.3 V) and 1.0 mm (VR_DIG) on both amplifiers |
| Long bootstrap and input loops at the 5 V converter | 0.65 and 0.5 mm |
| Headphone supply (U13) capacitors connected through vias | 1.2 mm, on the top layer |
| Solder paste over open via holes under the amplifiers | Paste cut out round 13 vias each |
| Reset track between the debug pads (0.14 mm) | No track or via between them; other nets at least 0.5 mm away |
| Crystal line with two vias, fast lines beside it | No vias, ground below it. The reset line passes 0.27 mm from one end |
| One USB D- contact joined after the clamp | Joined on inner layer 2, before the clamp |
| MCU drove 1 uF directly on the radio's reset pin | 10k in series (R51), capacitor 0.7 mm from the pin |
| Left and right speaker plugs had opposite pin order | Plus is pin 1 on every speaker plug |
| Woofer cable fitted a small speaker's plug | Woofer plug is now 3-way |
| No polarity marks at the battery plug | +, - and T (thermistor) printed for all 8 pins |
| 3.5 mm sockets sat too far in for a 3 mm panel | Moved out, the noses stick out 3.3 mm |
| Balanced plug (not fitted then) faced a panel | Replaced by a 4.4 mm socket on the board edge |
| Mounting hole close to the antenna | Moved, at least 15 mm away |
| No marks for the assembly machine | Three 1 mm fiducials |
| USB power chip pads 0.125 mm apart | 0.325 mm, rule exception removed |
| LED pads and socket peg holes not as in the maker's drawing | Corrected |
| No layer stack in the board file | JLC04161H-7628 entered |

## Second check (2026-12-24)
A fresh reviewer checked the corrected board. No wrong pins or shorts, but some of the corrections were not right:

| Found | Now |
|---|---|
| The new USB D- link on the bottom was cut by the CC1 line, so it was joined only through a long way round | Moved to inner layer 2, measured as connected before the clamp |
| The light's pads had been moved to the wrong place | Back to KiCad's own footprint, which matches Wuerth's drawing |
| 3.5 mm sockets 0.25 mm too close to the edge | Moved out |
| Battery sense, charger limit and converter feedback lines close to switching copper | More room, see "Known compromises" |
| Woofer and battery marks not in line with the pins | Moved |

Left as they are: a 0.14 mm neck in the woofer amplifier's two boot capacitor lines (it carries a few milliwatts).

The crystal and Micro-Fit footprints have now been compared with the makers' own drawings and match. The fuse is now 10 A, because a 7 A one has too little margin when warm.

## Debug connector changed to TC2050 (2026-12-25)
The owner asked for one debug cable for every board. J4 is now KiCad's `Tag-Connect_TC2050-IDC-NL` footprint (10 pins, no legs), in the place of the 6-pin one. No other part moved, and the board is the same size. Pin list and reasons: `v2-design-basis-2026-12-24.md`. The four big holes for the old cable's legs are gone.

| Checked | Result |
|---|---|
| Design rules, schematic | 0 violations, 0 unconnected, 0 differences. 0 ERC messages |
| Tag-Connect's drawing (TC2050-IDC-NL) | No track, via or copper between the two pad rows. Other tracks and vias are 0.5 mm or more from every pad; only the ground area comes closer, under the solder mask. No solder paste on the pads |
| Room for the plug | The plug gets 12.4 mm wide 6.35 mm above the board, and there reaches 0.4 mm over C33. C33 is 6.1 mm high at most (Panasonic: 5.8 +/- 0.3), so it fits under. **Don't replace C33 with a taller capacitor** |
| Current | High-current paths the same within 0.5 mV. The radio's 3.3 V now drops 57 mV instead of 42 mV at 0.5 A, which is fine |
| Audio data lines | Bus 2 word clock 82 mm instead of 114 mm. Others about the same |
| Parts, stencil, positions | Unchanged |

This change was checked with the tools above and by eye, not by an independent reviewer.

## Changes to the schematic during layout
- The two audio buses swapped amplifiers: woofer amplifier now on I2S1 with the radio, left/right amplifier on I2S2 with the aux converter. Shorter lines, same function.
- The two headphone-detect inputs swapped MCU pins.
- Battery, rocker and speaker plugs were Molex Micro-Fit 3.0 on the first layout. Since 2026-12-25 they are Micro-Lock Plus, with enough contacts in parallel for 2.0 A each (rated 3.0 A at most).
- From the review: a 10k resistor in the radio's reset line (R51), 10 ohm in the aux converter's 5 V supply (R64), a 3-way woofer plug, one pin order for all speaker plugs, and a 4.4 mm balanced socket with its circuit fitted.
- The second rocker pole switches two small transistors, so it carries only signal current.

## Before ordering
1. Try the real plugs on the full-size print: `ai-files/pcb/v2/plug-fit-print-A4.pdf`.
2. The owner approved the board on 2026-12-24 (v1.0, green), then asked for the TC2050 debug pads. The order files, in `Desktop/JLC order - on hold/desktopSpeaker`, are of the remade board since 2026-12-25. The owner approved that board on 2026-12-25. On hold: don't order.

## How it is made
`generator/pcb/`: `spec.py` (outline and fixed parts), `placement.json` (all positions), `copper.py` (power areas), `route.py` (router), `all.sh OUTFOLDER` (stitch, build, design rules). `audit.py` and `current.py` check what KiCad does not. A change made by hand in KiCad is lost at the next build.
