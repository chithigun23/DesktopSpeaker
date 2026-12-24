# v2 PCB layout (2026-12-24)

Board: `DesktopSpeaker-v2-kicad/DesktopSpeaker-v2.kicad_pcb`, revision 2.0 (second version of this board). Pictures and the assembly drawing with every part number: `ai-files/pcb/v2/`. Nothing is built or measured.

100 x 90 mm, 4 layers, 1.6 mm, parts on one side only (297, of which the balanced 4.4 mm output is marked not fitted). v1 was 127.6 x 137.7 mm: the area is 49 % smaller.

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
| 3D models | All 296 parts to model have one that loads. The three Micro-Fit plug models are built from KiCad outlines and an older profile, not from Molex data |
| Copper against current | Solved on the real copper, table below. Away from chip pins the areas meet IPC-2221 at 10 C rise, or are close and only millimetres long. Next to the pins the copper is narrower than the rule, because the pins are 0.2 mm wide |
| Size | Set by the plugs along all four edges and by one-sided assembly. It also stays inside 100 x 100 mm, the cheapest size step at JLC (prices not checked today) |
| Mounting holes | M3, 4 mm in from each corner, beside the plugs. **Not checked against an enclosure: there is no v2 enclosure model yet** |
| Ground | Every ground area is tied down by at least one via. About 600 ground vias in total. The I2S lines cross the SYS area for 0.6 mm in total |
| Finish | Logo and v2.0 at the right edge. Every chip, plug, coil and transistor has its number on the board. About 140 small resistors and capacitors have no room for one: use the assembly drawing |

## Current
Solved with `generator/pcb/current.py` on the filled board, worst-case current.

| Path | A | Voltage drop | Loss |
|---|---|---|---|
| Pack to fuse, fuse to rocker | 6 | 2.4 and 2.7 mV | 0.03 W |
| Rocker to transistors, between them | 6 | 7.2 and 1.5 mV | 0.05 W |
| Transistors to charger | 6 | 28 mV | 0.17 W |
| Charger to coil, two sides | 5 | 12 and 15 mV | 0.14 W |
| Charger to left/right amplifier | 3 | 41 mV | 0.12 W |
| Charger to woofer amplifier | 3 | 25 mV | 0.07 W |
| USB socket to PD chip, PD chip to charger | 3 | 14 mV each | 0.08 W |
| Amplifiers to coils to speakers | 3 to 4 | under 9 mV each | under 0.03 W each |
| 3.3 V to the radio | 0.5 | 57 mV | 0.03 W |

The busiest via that carries steady power has 0.80 A (USB). The radio's 3.3 V passes through single vias at 0.5 A.

## Rule exceptions
In `DesktopSpeaker-v2.kicad_dru`, each limited to one part's own pads:
- USB-C socket: shell slots are drawn as two overlapping holes, and its locating holes sit 0.15 mm from its own pads (maker's land pattern).
- USB power chip: pads 20 and 23 are 0.125 mm apart in TI's land pattern.

Outlines of plugs that reach past the board edge are ignored. Pads of the side button were trimmed by up to 0.13 mm to keep 0.2 mm from its peg holes.

## Known compromises
- **Audio data lines** run closer than the 0.6 mm rule in places, 4 to 14 mm per pair. They are slow (about 3 MHz bit clock), series-terminated and have ground under them. The longest, the radio and woofer clock, is about 110 mm with 10 vias. Look at it with a scope on the first board.
- **Charger setting pins** (PROG, ILIM, battery sense) pass 0.2 to 0.9 mm from switching copper, against the 1 mm rule. The pins are neighbours on the chip. The thermistor line keeps its distance.
- **Crystal:** one of its two lines uses two vias.

## Changes to the schematic during layout
- The two audio buses swapped amplifiers: woofer amplifier now on I2S1 with the radio, left/right amplifier on I2S2 with the aux converter. Shorter lines, same function.
- The two headphone-detect inputs swapped MCU pins.
- Battery, rocker and speaker plugs are Molex Micro-Fit 3.0 instead of Micro-Lock Plus. Reason: Micro-Lock Plus crimps are rated 3.0 A at most (Molex 5055700002-PS), and these carry up to 6 A over two or three contacts.
- The second rocker pole switches two small transistors, so it carries only signal current.

## Before ordering
1. A v2 enclosure model, then check holes, plugs, knob, antenna and the height of the Micro-Fit plugs (7.4 mm, 8.6 mm with latch, assumed).
2. Compare the Micro-Fit footprints with a real plug.
3. A second person or session reviews the layout against the data sheets.
4. Order files (gerbers, drills, position files, parts list) are not made yet.

## How it is made
`generator/pcb/`: `spec.py` (outline and fixed parts), `placement.json` (all positions), `copper.py` (power areas), `route.py` (router), `all.sh OUTFOLDER` (stitch, build, design rules). `audit.py` and `current.py` check what KiCad does not. A change made by hand in KiCad is lost at the next build.
