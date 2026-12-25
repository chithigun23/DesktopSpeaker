# Building the board by hand (2026-12-25)

**Yes, one person can build it at home, but not with a soldering iron alone.** It needs a paste stencil and a hot plate or small oven, then a fine iron for the plugs and sockets. Nothing here has been tried yet.

All 305 fitted parts are on the top side, so one heating does nearly everything. A stencil is cheap when ordered together with the boards.

## What makes it hard

| Part | Why | How |
|---|---|---|
| U1 (USB power), U3 (charger) | 0.4 mm between pins, pads underneath | Stencil. Check for bridges under a microscope, then fix with flux and wick |
| U10, U11 (amplifiers), U13 (headphone supply) | 0.5 mm between pins, heat pad underneath | Stencil. The paste on the big pad must be split into small squares, or the chip floats |
| Q1, Q2, D1, U2 | Pads underneath | Stencil. Can be redone with hot air |
| U4, U5 (converters) | 0.5 mm between pins, very small | Pins can be seen, so an iron can fix them |
| 55 parts of size 0402 (1 x 0.5 mm) | Small. They sit where a chip needs its part very close | Fine tweezers and a magnifier. There were 158 before |
| L1 to L9, big capacitors | They soak up heat | Preheat from below, or the paste under them stays grey |

Everything else is size 0603 or larger, or has pins you can see.

## Changes made for this

- About 100 of the 158 smallest parts are now size 0603, wherever a chip does not need the smaller one.
- The 4.4 mm socket now has pins that reach through the board, so it solders normally from below. The old one's pins were shorter than the board is thick.
- Shorter part numbers (R1, C12, U3), so more of them fit on the board in readable letters. The ones that don't fit are on the assembly drawing.
- The rocker, expansion and microphone plugs stand upright, so their cables push in from above.
- The capacitor next to the debug pads moved away, so the Tag-Connect cable goes in easily.

## Order of work

1. Paste through the stencil. Place the small parts first, then the chips, then the coils and large capacitors.
2. Heat once. Leave off SW1, J9, J11 and the microphone plug J13.
3. Go over the pins and side tabs of all Micro-Lock Plus plugs with an iron and a little solder. The stencil is thinner than Molex wants there, and three of these plugs carry up to 6 A.
4. Look at every chip under magnification before power, with the list in `first-power-up-v1.0.md`.
5. Solder the parts with through pins by iron from below: volume knob SW1, sockets J9 and J11, and the shell tabs of the USB socket J1.
6. Clean the flux off, above all round the headphone parts and U9.

## Watch the direction of

D1 to D10, the five round capacitors, every chip (pin 1 dot), Q1 and Q2, and the light D5. The assembly drawing `ai-files/pcb/v2/assembly.pdf` shows them all.

## Tools

Stencil 0.1 to 0.12 mm thick, solder paste, hot plate or oven with a temperature curve, hot air, a microscope or strong magnifier, flux and wick. For the cables: the crimp tool Molex names for 505572-1000, or ready-crimped leads.
