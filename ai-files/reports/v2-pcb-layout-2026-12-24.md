# v2 PCB layout (2026-12-24)

Board: `DesktopSpeaker-v2-kicad/DesktopSpeaker-v2.kicad_pcb`, revision 1.0. The board itself is **v1.0**: it is the first one to be made, and the number only goes up for a change needed after testing a made board. "v2" in folder names means the second design. Pictures and the assembly drawing with every part number: `ai-files/pcb/v2/`. Nothing is built or measured.

100 x 90 mm, 4 layers, 1.6 mm, parts on one side only (299, all fitted). v1 was 127.6 x 137.7 mm: the area is 49 % smaller.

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
| 3D models | All 298 parts to model have one that loads (J501 is bare pads). The four Micro-Fit plugs and the 4.4 mm socket are built from their makers' drawings |
| Copper against current | Solved on the real copper, table below. Away from chip pins the areas meet IPC-2221 at 10 C rise, or are close and only millimetres long. Next to the pins the copper is narrower than the rule, because the pins are 0.2 mm wide |
| Size | Set by the plugs along all four edges and by one-sided assembly. It also stays inside 100 x 100 mm, the cheapest size step at JLC (five boards are about A$41 in green, the chosen colour) |
| Mounting holes | M3. Three are 4 mm in from the corners. The fourth is at (16.5, 86), so that it is 15 mm from the antenna. Checked against the v2 enclosure model (`v2-enclosure-2026-12-24.md`) |
| Ground | The inner ground layer is one piece, 1006 vias in all. 12 slivers on top, 1 mm2 or less, have no via of their own but join the ground copper. One I2S line crosses the SYS area, for 0.4 mm |
| Finish | Logo and v1.0 at the right edge. Every chip, plug, coil and transistor has its number on the board. About 130 small resistors and capacitors have no room for one: use the assembly drawing |

## Current
Solved with `generator/pcb/current.py` on the filled board, worst-case current.

| Path | A | Voltage drop | Loss |
|---|---|---|---|
| Pack to fuse, fuse to rocker | 6 | 2.4 and 2.7 mV | 0.03 W |
| Rocker to transistors, between them | 6 | 7.2 and 1.5 mV | 0.05 W |
| Transistors to charger | 6 | 30 mV | 0.18 W |
| Charger to coil, two sides | 5 | 12 and 15 mV | 0.14 W |
| Charger to left/right amplifier | 3 | 40 mV | 0.12 W |
| Charger to woofer amplifier | 3 | 25 mV | 0.07 W |
| Charger to both amplifiers together | 6 | 48 mV | 0.29 W |
| USB socket to PD chip, PD chip to charger | 3 | 14 and 22 mV | 0.11 W |
| Amplifiers to coils to speakers | 3 to 4 | under 9 mV each | under 0.03 W each |
| 3.3 V to the radio | 0.5 | 57 mV | 0.03 W |

The busiest vias carry 0.98 A (SYS, both amplifiers at 3 A), 0.80 A (USB) and 0.67 A (charger ground pin). An earlier version of this report gave 0.80 A as the highest, which was wrong: it left out the ground pins. The radio's 3.3 V passes through single vias at 0.5 A.

## Rule exceptions
In `DesktopSpeaker-v2.kicad_dru`, each limited to one part's own pads:
- USB-C socket: shell slots are drawn as two overlapping holes, and its locating holes sit 0.15 mm from its own pads (maker's land pattern).

Outlines of plugs that reach past the board edge are ignored. Pads of the side button were trimmed by up to 0.13 mm to keep 0.2 mm from its peg holes.

## Known compromises
- **Audio data lines** run closer than the 0.6 mm rule in places, 3 to 15 mm per pair. They are slow (about 3 MHz bit clock) and have ground under them. The lines the MCU drives have a series resistor; the two data lines back to it (`I2S1_SDI`, `I2S2_SDI`) have none. The longest, the radio and woofer lines, are about 90 mm with 7 to 10 vias. Look at them with a scope on the first board, and set the MCU pins to low or medium speed.
- **Aux converter:** the word clock `I2S2_WS` passes near the converter, with a strip of ground between it and the two analogue input pins. Still listen for a tone on a silent aux input.
- **Charger setting pins** (PROG, ILIM, battery sense) pass 0.15 to 1.0 mm from switching copper, nearest at the pins themselves, against the 1 mm rule. The pins are neighbours on the chip.
- **Headphone clamp** sits after the relay contact, about 6 mm from the socket. The clamp for the USB CC lines (D102) is on short branches.
- **C201** (100 nF at the charger input) is not the nearest capacitor to its pin.
- **Power button** ends level with the board edge, so the enclosure needs a pusher.

## Independent review (2026-12-24)
Three reviewers checked the layout against the data sheets: power, audio/logic/radio, and footprints/manufacturing. They found no wrong pins, reversed parts or shorts. Each finding was measured on the board before it was changed, and measured again after. A fourth reviewer then checked the changes, see "Second check".

| Found | Now |
|---|---|
| Charger's power ground pin left through one via (1.78 A) | Ground area with 4 vias under the chip, busiest 0.67 A at 2.5 A |
| Single ground vias on C204 and C210 | Two or more each |
| Charger's REGN capacitor 4.4 mm away, on the other side of two vias | 1.0 mm, no via |
| Amplifier supply capacitors away from their pins | 0.6 mm (3.3 V) and 1.0 mm (VR_DIG) on both amplifiers |
| Long bootstrap and input loops at the 5 V converter | 0.65 and 0.5 mm |
| Headphone supply (U1002) capacitors connected through vias | 1.2 mm, on the top layer |
| Solder paste over open via holes under the amplifiers | Paste cut out round 13 vias each |
| Reset track between the debug pads (0.14 mm) | No track or via between them; other nets at least 0.5 mm away |
| Crystal line with two vias, fast lines beside it | No vias, ground below it. The reset line passes 0.27 mm from one end |
| One USB D- contact joined after the clamp | Joined on inner layer 2, before the clamp |
| MCU drove 1 uF directly on the radio's reset pin | 10k in series (R602), capacitor 0.7 mm from the pin |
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
The owner asked for one debug cable for every board. J501 is now KiCad's `Tag-Connect_TC2050-IDC-NL` footprint (10 pins, no legs), in the place of the 6-pin one. No other part moved, and the board is the same size. Pin list and reasons: `v2-design-basis-2026-12-24.md`. The four big holes for the old cable's legs are gone.

| Checked | Result |
|---|---|
| Design rules, schematic | 0 violations, 0 unconnected, 0 differences. 0 ERC messages |
| Tag-Connect's drawing (TC2050-IDC-NL) | No track, via or copper between the two pad rows. Other tracks and vias are 0.5 mm or more from every pad; only the ground area comes closer, under the solder mask. No solder paste on the pads |
| Room for the plug | The plug gets 12.4 mm wide 6.35 mm above the board, and there reaches 0.4 mm over C303. C303 is 6.1 mm high at most (Panasonic: 5.8 +/- 0.3), so it fits under. **Don't replace C303 with a taller capacitor** |
| Current | High-current paths the same within 0.5 mV. The radio's 3.3 V now drops 57 mV instead of 42 mV at 0.5 A, which is fine |
| Audio data lines | Bus 2 word clock 82 mm instead of 114 mm. Others about the same |
| Parts, stencil, positions | Unchanged |

This change was checked with the tools above and by eye, not by an independent reviewer.

## Changes to the schematic during layout
- The two audio buses swapped amplifiers: woofer amplifier now on I2S1 with the radio, left/right amplifier on I2S2 with the aux converter. Shorter lines, same function.
- The two headphone-detect inputs swapped MCU pins.
- Battery, rocker and speaker plugs are Molex Micro-Fit 3.0 instead of Micro-Lock Plus. Reason: Micro-Lock Plus crimps are rated 3.0 A at most (Molex 5055700002-PS), and these carry up to 6 A over two or three contacts.
- From the review: a 10k resistor in the radio's reset line (R602), 10 ohm in the aux converter's 5 V supply (R805), a 3-way woofer plug, one pin order for all speaker plugs, and a 4.4 mm balanced socket with its circuit fitted.
- The second rocker pole switches two small transistors, so it carries only signal current.

## Before ordering
1. Try the real plugs on the full-size print: `ai-files/pcb/v2/plug-fit-print-A4.pdf`.
2. The owner approved the board on 2026-12-24 (v1.0, green), then asked for the TC2050 debug pads. The order files, in `Desktop/JLC order - on hold/desktopSpeaker`, have them since 2026-12-25. On hold: don't order.

## How it is made
`generator/pcb/`: `spec.py` (outline and fixed parts), `placement.json` (all positions), `copper.py` (power areas), `route.py` (router), `all.sh OUTFOLDER` (stitch, build, design rules). `audit.py` and `current.py` check what KiCad does not. A change made by hand in KiCad is lost at the next build.
