# v2 design basis (2026-12-24)

Why the v2 schematic (`DesktopSpeaker-v2-kicad/`) is the way it is. Prices are Mouser, one piece, AUD, 2026-12-24, unless stated. LCSC prices are converted at USD 1 = AUD 1.5393 (2026-12-23). Digi-Key was read by hand for four parts only (see "Parts swapped for stock").

## Decision
Chithi chose the **4S pack on 2026-12-24**. It replaces the 1S4P decision of 2026-11-03. Same four 21700 cells, in series: 4S1P, 14.4 V nominal, 12 to 16.8 V, 5 Ah, about 72 Wh. The pack needs a 4S protection board **with cell balancing**, because the charger does not balance.

## Supplies
| Rail | Made by | On when | Feeds |
|---|---|---|---|
| SYS, 12 to about 17 V | charger BQ25798, from USB or battery | always | both amplifiers, both converters |
| +3V3 | TPS62933 buck, 12 uA | always | MCU, radio, amplifier logic |
| +5V | TPS62933 buck | MCU turns it on (`EN_5V`) | headphone supply, aux converter, relay, light |
| +3V3A | LP5907, low noise | with +5V | headphone DAC, aux converter, plug detection |
| +4V5 and -4V5 | LM27762 | `HP_EN` | headphone buffer |

The 5 V boost converters, load switches, USB data switch, fuel gauge and always-on 3.0 V supply of v1 are gone. The charger measures the battery instead of a fuel gauge.

**Charger:** BQ25798 at A$9.51 instead of BQ25792 at A$24.20: same family and pinout, both in stock. PROG = 27.0k (4 cells, 750 kHz, 2.2 uH). It charges at 1 A with no firmware running. The input is held to about 0.5 A until the MCU has read the USB source and lifts the limit by I2C.

## Protection on the power input
The rule is an eFuse plus reverse-polarity protection. What is used, and why:
- **USB side:** the PD chip has back-to-back switches (no reverse current) and overvoltage lockout, the charger limits its input current, and a TVS2200 and a Schottky hold VBUS. An eFuse would repeat all of that.
- **Battery side:** current flows both ways through one lead, so an eFuse cannot be used. Instead: a 10 A fuse for short circuits, a P-channel transistor (SI7101DN) for a reversed pack, and the pack's own board for over-current.
- **Slow start:** closing the rocker charges about 500 uF. Without a limit that is tens of amps through the charger chip, which allows 10 A peak. A second SI7101DN ramps it at about 1.1 V/ms: 0.6 A for 15 ms, about 10 W at the start (the data sheet allows about 50 W for that time). Calculated, not simulated.
- **Two-pole rocker:** the second pole switches the slow-start gate and the thermistor's return. With the rocker off the charger sees "too cold" and does not try to charge the empty capacitors when USB is plugged in. That needs no firmware. The pack's thermistor therefore needs **its own two wires**.
- **Limit 1:** the reverse-polarity transistor blocks a reversed pack only while the charger side is discharged. With USB plugged in, or just after, only the fuse acts. Connect a new pack with USB unplugged and the rocker off. The plug is keyed, so it takes a wrongly wired pack.
- **Limit 2:** the charger chip carries 6 A RMS from the battery. The 10 A fuse (Littelfuse 0451010.MRL) does not protect the range just above that, so firmware must cap amplifier power, and the pack board must trip at 8 to 12 A. A 7 A fuse was too small: a fuse should run at 75 % of its rating at most, less when warm, which leaves about 5 A. The 10 A one leaves about 7.2 A.
- **Plug-in ring:** the charger's BAT pin stands 20 V. A pack plugged in with the rocker already on, into ceramic capacitors alone, rings to about 30 V (calculated). A 100 uF electrolytic holds it to 17 to 19 V for 0.3 to 1 uH of lead. Measure it on the first board.

## Standby current (calculated, typical)
| Part | uA |
|---|---|
| Charger, battery only | 17 |
| Two amplifiers, supply pin | 16 |
| Two amplifiers, logic (about 5), and MCU in Standby (about 4) | about 9 |
| 3.3 V buck, and the 5 V buck while off | 14 |
| Gate resistors of the two battery transistors | 9 |
| **Total** | **about 65** (goal: under 100) |

Not in the total: leakage of the five 100 uF electrolytics, which is not known. Measure standby after a day under voltage.

The rocker switch disconnects the pack completely for storage. In Standby every MCU pin floats, so each enable line has its own pull-down: amplifiers, 5 V, radio, headphone supply, relay and DAC all stay off. The knob's pull-ups are on the switched supply, because a knob can rest with its contacts closed.

## Audio clocks
The MCU is the I2S master for everything, from one 24 MHz crystal. Firmware trims the audio PLL to follow USB or the radio's buffer level, so there is no sample-rate converter. The fractional divider of PLL2 can be changed while it runs (RM0492 section 10.4.5): clear FRACEN, write the value, set FRACEN.

| Bus | Out | In |
|---|---|---|
| I2S1 | woofer amplifier | radio |
| I2S2 | left and right amplifier | aux converter |
| I2S3 | headphone DAC | none |

All MCU pin functions were checked against table 10 of the STM32H503 data sheet. The full list is `MCU` in `generator/sheets_logic.py`.

**Crystal:** 8 pF load type on purpose. An 18 pF one needs about 2.8 mA/V to start; the MCU allows 1.5 mA/V. The part is Kyocera CX3225FB24000D0FZZH1: 40 ohm at most, so it needs about 0.32 mA/V. Its drawing matches the footprint (pads 1 and 3 crystal, 2 and 4 ground).

## Headphones (HD 660S2)
PCM5102A, 470 ohm and 2.2 nF filter, OPA1688 inverting buffer (gain -1.02), 4.7 ohm, relay, then a 6.35 mm socket (NRJ6HF-1-AU) and the 3.5 mm socket in parallel. 2.1 V RMS into 300 ohm. The buffer inverts so that its inputs stay at 0 V: they only work up to 2 V below the positive supply, and a normal follower would pass that near full volume. Firmware inverts the data to match. With 32 ohm headphones the buffer runs out of current about 4 dB below full scale (about 50 mW), so firmware needs a low-impedance limit. 

**Balanced 4.4 mm output (fitted since the afternoon of 2026-12-24).** A second OPA1688 (U15) inverts both channels, so the headphones see twice the voltage: about 4 V RMS into 300 ohm, or 55 mW, against 15 mW from the single-ended sockets. It has its own relay (K2) and a socket on the board: **PJ-4R001A-5NGD01**, LCSC C56143704, A$2.80. It replaced the G-Switch GT-3321667P-01 (A$11.25) on 2026-12-25: a quarter of the price, and its pins are 2.1 mm long, so they reach through the 1.6 mm board and solder normally from below. The old one's were 0.8 mm. Not checked on a real part yet: the switch contact that senses a plug. Use one headphone socket at a time.

## Plugs
All cable plugs are **Molex Micro-Lock Plus 2.0 mm** since 2026-12-25, the default for every project (before: Micro-Fit 3.0). The crimps are rated 3.0 A at most, so currents are shared over two or three contacts, 2.0 A each at most. Use **22 AWG, not thinner**, for battery, rocker and speakers: a search summary of Molex's tin specification gives 2.0 A for 24 AWG, which leaves no margin (I could not open that document). The wires that share a current must be the same length.

| Plug | Board part | Cable housing | Pins |
|---|---|---|---|
| J2 battery, 9-way | 505578-0971 | 505570-0901 | 1, 2, 3 plus; 4 empty; 5, 6, 7 minus; 8, 9 thermistor |
| J3 rocker, 8-way, upright | 505575-0871 | 505570-0801 | 1, 2, 3 to 4, 5, 6 battery current; 7 to 8 signal |
| J6, J7 small speakers, 4-way | 505578-0471 | 505570-0401 | 1, 2 minus; 3, 4 plus |
| J8 woofer, 5-way | 505578-0571 | 505570-0501 | 1, 2 minus; 3 empty; 4, 5 plus |
| J12 expansion, 6-way, upright | 505575-0671 | 505570-0601 | 1 data, 2 +3.3 V, 3 ground, 4 clock, 5 interrupt, 6 +5 V |
| J13 microphone, 7-way, upright, **not fitted** | 505575-0771 | 505570-0701 | 1 +3.3 V, 2 ground, 3 clock, 4 ground, 5 word select, 6 data, 7 ground |

Crimps: 505572-1000 for all. Every plug on the board has a different number of ways, except the two small speakers, so no cable fits the wrong one. The rocker's plug is upright and inland because at the board edge its wires came 9 mm from the radio's antenna, and Espressif asks for 15.

- **Expansion (J12):** an I2C bus with an interrupt line to the MCU (PB4), for later add-ons such as a display, a remote receiver or a light sensor. +3.3 V is always on, +5 V only while the speaker is on. It shares the bus with the charger and the amplifiers, with 100 ohm (R99, R100) in between.
  - **Data, clock and interrupt must run on 3.3 V, on a chip powered from pin 2.** Many ready-made 5 V boards pull the bus up to 5 V, which is more than the amplifiers allow. A chip powered only from pin 6 pulls the bus down while +5 V is off, and then the speaker can't start from the battery. Use +5 V only for loads such as a backlight, or add a level shifter that lets go of the bus when it is off.
  - An add-on must not use the addresses 0x4C, 0x4D and 0x6B.
  - Supply and ground lie between data and clock, as the I2C specification asks for cables over 10 cm.
- **Microphone (J13):** for hands-free calls, if wanted later. Only the plug is left off; its series resistors (R97, R98) and capacitor (C148) are on the board. It goes to the radio, which handles the calls (IO32 clock, IO33 word select, IO35 data). The microphone sits on its own small board, designed on 2026-12-25: `mic-board-2026-12-25.md`. That board has the 100k pull-down on the data line, because IO35 has no pull resistor of its own.

## Debug connectors
MCU: TC2050-IDC-NL (10-pin, legless; the owner's choice of 2026-12-25, one cable for every board, used with an ST-LINK/V2). Pin order of ARM's 10-pin plug and Tag-Connect's TC2050-ARM2010 adapter: 1 +3V3, 2 SWDIO, 3 GND, 4 SWCLK, 5 GND, 6 SWO, 7 BOOT0, 8 open, 9 GND, 10 NRST. Pin 7 is unused by SWD, so it carries BOOT0: joined to pin 1 at power-up it starts ST's USB loader. Pin 8 is open because a debugger may drive it (TDI). The radio has no connector of its own: the MCU holds it in download mode and passes USB data through.

## Parts to watch
| Part | Status, 2026-12-24 |
|---|---|
| STM32H503RBT6 | 130 at Mouser |
| LM27762DSSR | 120 at Mouser |
| TPS7A2033, TLV75733 | 0 at Mouser, due January 2027. Replaced by LP5907MFX-3.3 (A$1.26, 104,978) |
| PESD5V0S2BT | 0 at Mouser. 18,030 at LCSC (C49338, about A$0.12) |
| 1977066-1 button | 0 at Mouser. 1,679 at LCSC (C2972219, A$1.22) |
| SRP6060FA-100M (6 amplifier coils) | A$2.57 each. SRP5030TA-100M is A$1.51, due 2027-01-12 |
| G6K-2F-Y-DC5 mute relay | A$7.13, the dearest small part. Kept, because it stops switch-on thumps reaching the headphones |
| Rocker switch | Two poles (DPST). Apem MR210C2NBB has no DC rating, so not suitable. NKK JWMW21RA1A: 10 A at 30 V DC, hole 15.4 x 25.0 mm, A$22.01, 443 at Mouser. The contacts need a few mA to stay clean; R23 gives that |

## Independent review (2026-12-24)
Two separate reviewers checked the circuit against the data sheets, one for power and one for audio and logic. They found no wrong pins, straps or dividers. Changed because of them: inverting headphone buffer, slow start, two-pole rocker, the USB-PD data line moved off PB4 (its pull-up after reset would feed the unpowered PD chip), aux filter 1 nF to 330 pF (was -1.3 dB at 20 kHz), two more MCU decoupling capacitors, a relay transistor specified for 3.3 V drive (AO3400A), and protection on the balanced option. These changes were checked by the generator's own checks, but not by a second review.

## Firmware must
1. Set PBTL on the woofer amplifier (0x4D, register 0x02 bit 2) and read it back before it leaves deep sleep, and after every PDN or supply reset. It starts in stereo mode, which would short its two halves.
2. Turn on `EN_5V`, wait for +3V3A, then start I2S2 and I2S3 and set `HP_EN`, `DAC_UNMUTE`, and `HP_RELAY` last. Reverse the order before standby.
3. Keep the battery current under 6 A RMS.
4. Invert the headphone data, and limit the level for 32 ohm headphones.
5. Turn off the charger's automatic battery discharge (EN_AUTO_IBATDIS).
6. Hold `ESP_EN` low for 50 ms to reset the radio: it has 10k and 1 uF on that pin.
7. Set the I2S pins to low or medium speed.

## Parts swapped for stock (2026-12-24)
Only swapped where LCSC, Mouser and Digi-Key all have too few. TI's TVS2200DRVR was swapped for a while, but Digi-Key has 699 (296-52187-1-ND, A$2.11), so it is back. The ElecSuper ESTVS2200DRVR (LCSC C42400188) has the same pins and package and stays as the spare choice.

| Was | Now | Why |
|---|---|---|
| Samsung CL31B106KBHNNNE, 10 uF 50 V | Taiyo Yuden UMK316BBJ106ML-T | LCSC 0, Mouser 0, Digi-Key 0. X5R instead of X7R, same size and voltage |
| Nexperia BAT54W,115 | onsemi BAT54WT1G (LCSC C153738) | Mouser 0, LCSC 1, Digi-Key 0 |

## Not verified
- Nothing is built or simulated. The converters, plug-in ring and headphone stability need bench tests.
- The fuse breaks up to 400 A at 32 V DC (Littelfuse 451/453 data sheet). Check that against the short-circuit current of the pack that is ordered.
- MCU pull-ups are lost in Standby unless the IORETEN bits are set, so set them in firmware where needed (reference manual).

PCB layout: `v2-pcb-layout-2026-12-24.md`.
