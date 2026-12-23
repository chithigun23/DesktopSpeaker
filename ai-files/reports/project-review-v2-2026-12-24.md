# Project review and v2 proposal (2026-12-24)

Reviewed: repo `main` at 5e66909, board `ai-files/pcb/work-rt16/RT-16.kicad_pcb`, schematic, BOMs, CAD v16 reports, firmware spec, November mechanical review, pack request and hardware list.
Paper review only: nothing was built or bench tested. The bass figures in section 10 come from a simple calculated model. No design file was changed.
Prices are AUD, one-off, read 2026-12-24 with `parts.py` (LCSC converted at 1.5396 AUD/USD, 2026-12-22) unless marked "Oct" (starter BOM, same rate). Digi-Key could not be checked (sandbox API keys).

## 1. Verdict

1. Do not finish RT-16. Lay the board out again from an empty outline.
2. Change the circuit first. Much of the routing difficulty comes from the 1-cell power path and from passing all audio as analogue signals.
3. Recommended v2: 4S1P battery, digital audio through a USB-capable MCU, a real headphone amplifier, board target 100 x 100 mm.
4. Redesign the enclosure around the smaller board. The original size (163 x 156 x 82 mm body) then looks possible, at a calculated cost of under 1 dB of bass.
5. One owner decision conflicts with this: the requirements say a 1S pack (1S4P, 2026-11-03). See section 11.

## 2. RT-16 measured

| Item | Value |
|---|---|
| Size | 127.6 x 137.7 mm, 4 layers |
| Component courtyards | 5,654 of 17,571 mm2 (32 %) |
| Footprints | 362, of which 27 test points and 11 mounting holes |
| Track | 7.0 m, 997 vias, 83.7 % of length on 45-degree steps |
| DRC / ERC (KiCad 10.0.9) | 0 violations, 9 unconnected / 1 warning |
| Longest signals | U4 QON 199 mm, AUD_SCL 191 mm, AMP_FAULT_N 162 mm, AMP_PDN 160 mm, I2S_LRCK 134 mm, BT_AUDIO_L 120 mm |

Layout faults:
- Parts sit in labelled boxes, not next to what they connect to. Mounting holes sit inside both amplifier output filters.
- Speaker filter inductors are 15 to 16 mm from the amplifiers, so the switching nodes are 10 to 19 mm long.
- In2 is meant to be a reference plane but carries many diagonal power strips; 5V_LOGIC, 3V3_AUDIO and 5V_CODEC cross most of the board.
- PVDD bulk capacitors C317/C318 are 22 and 26 mm from the amplifiers (target 10 mm).
- Battery path, solved as a resistor mesh at 1 A: J5 to SW101 0.96 mohm, SW101 to Q103 5.3 mohm. Most of the second part is on In2, which is only 0.0152 mm copper. The busiest spots there behave like a 6.4 mm wide strip. IPC-2221 (inner, 10 C rise) allows about 2.5 A for that; the project's own peak figure is 8 to 9 A. IPC-2221 is conservative beside solid planes, but it is the project rule.

## 3. Circuit findings

| # | Finding | Effect |
|---|---|---|
| 1 | All sources are analogue: Bluetooth and USB are converted to analogue, routed across the board, then converted back by the PCM1862 | Extra conversions, long sensitive tracks, about 80 parts. BM83 already has an I2S port (pins 1 to 5), unused |
| 2 | 1S pack feeding an 11.9 V boost | 8 to 9 A battery peaks, a 10 A switch, big copper, and total speaker power capped at about 15 to 18 W |
| 3 | No fuse or reverse-polarity protection on the board's battery input. The library page said a TPS26600 is fitted: it is not in the netlist | Only the pack's own protection (not yet bought) stands between 72 Wh and the board |
| 4 | Headphone path stops at about 1.1 Vrms, and the knob cannot set its volume: only four gain steps | Weak for 300 ohm headphones; poor to use |
| 5 | BM83 is marked "not recommended for new designs" at Mouser | Still buyable (1,422 at Mouser, 17.69) but a poor basis for a new board |
| 6 | PCM2902C is 16-bit, 48 kHz at most | Costs 18.44 to 28.65 for basic USB audio |
| 7 | No LED or other indicator | User cannot see power, source, pairing, battery or faults |
| 8 | U7 needs an (L+R)/2 mix that the firmware spec could not verify in the amplifier | Woofer may play the left channel only. In v2 the MCU makes the mix and sends it on its own I2S data line |
| 9 | No firmware exists | Nothing plays or charges without it, in either version |

## 4. HD 660S2

300 ohm, 104 dB SPL at 1 Vrms (1 kHz). Supplied with a 6.35 mm cable, a 4.4 mm balanced cable and a 6.35 to 3.5 mm adapter, according to most retailers.

| Output | Level into 300 ohm | Loudness (sine) | Power |
|---|---|---|---|
| Today, 3.5 mm | about 1.1 Vrms | 104.8 dB | 4 mW |
| v2, 6.35 mm | 2.1 Vrms | 110.4 dB | 15 mW |
| v2, 4.4 mm balanced | 4.2 Vrms | 116.5 dB | 59 mW |

Proposed circuit: PCM5102A DAC (2.1 Vrms, ground-centred, no output capacitors), two OPA1688 dual op-amps, LM27762 for about +/-4.5 V. TI rates the OPA1688 at 16 mW into 600 ohm on +/-5 V (3.1 Vrms), which covers this; 300 ohm itself is not in its table, so measure it. Volume is digital in the MCU, so the knob works for every source.
Firmware must start at low volume and limit the maximum: 116 dB damages hearing.
6.35 mm jack: Neutrik NRJ6HF-1-AU, 3.32, 3,649 at Mouser. **4.4 mm PCB jack: no normal distributor source found yet; hobby shops ask about US$35 to 38.** LCSC was not searched (no keyword search in the script).
**The 3.5 mm headphone output stays, because it is an original requirement.** Wire it in parallel with the 6.35 mm jack, both with switch contacts so that plugging in mutes the speakers.
Put the headphone jacks on the side or front, not the rear.

## 5. v2 architecture

    USB-C -> TPS25730D -> BQ25792 (4S) <-> fused 4S1P pack
                             |
                          12 to 16.8 V -> 2 x TAS5825M -> speakers
                             +-> TPS62933 5 V -> LM27762, radio
                             +-> TPS62933 3.3 V -> logic
    USB audio + Bluetooth/Wi-Fi (I2S) + aux ADC (I2S) -> MCU -> I2S -> amplifiers
                                                             -> DAC -> headphone amplifier

- **Battery 4S1P.** Same four 21700 cells, same 72 Wh, same box space. For 18 W of sound the pack gives about 1.4 A instead of about 6 A. BQ25792 supports it (PROG 27.0 k for 750 kHz). TAS5825M runs to 26.4 V, so TPS61088, L200 and its capacitors go. Above 12 V the amplifier needs at least 10 uH per output, so the six 22 uH, 12 mm inductors can shrink; 10 uH idles higher (29.5 against 20.5 mA at 13.5 V).
- Speakers are then limited by the drivers (15 W each), not the supply.
- Costs of 4S: the pack needs balancing and a 4S protection board; MAX17048 only reads one cell, so charge level comes from the BQ25792's own ADC (less accurate).
- Charging: a 5 V / 2 A adapter gives about 10 W with either pack, so a full charge takes 8 hours or more. With PD, the charger's 5 A limit caps a 1S pack at about 18 W; 4S at 2.5 A takes about 36 W.
- **eFuse rule:** a reverse-blocking eFuse cannot sit in a lead that also charges. Use a board fuse plus a reverse-polarity MOSFET. USB-C input: the TPS25730D sink switch.
- **MCU:** STM32H503RBT6 (7.34, 130 at Mouser) replaces STM32G071 and PCM2902C. Check pins and its small RAM before committing; H523/H563 are out of stock at Mouser until early 2027. Gains USB firmware updates.
- **Radio:** ESP32-WROOM-32E-N4 (8.12, 14,821 at Mouser) in place of BM83. Adds Wi-Fi playback and over-the-air updates; loses AAC (SBC only) and Microchip's ready-made firmware. ESP32-S31 is the likely successor but was not at distributors in October.
- **To prove early:** sample-rate handling between phone, USB host and the MCU clock.
- Reuse from electronics-blocks: PD sink, BQ25798 charger (close relative), 5 V and 3.3 V bucks. None is bench tested.

## 6. Cost, main parts for one board

| Removed | AUD | Added | AUD |
|---|---|---|---|
| BM83 | 17.69 | ESP32-WROOM-32E-N4 | 8.12 |
| PCM2902C | 18.44 | STM32H503RBT6 | 7.34 |
| STM32G071 | 5.60 | PCM5102A DAC | 5.52 |
| 2 x XFL4015 0.47 uH | 17.72 | PCM1808 ADC (aux) | 2.97 |
| XAL7070 2.2 uH | 13.20 | 2 x OPA1688 | 5.98 |
| TPS61088 | 2.22 | LM27762 | 3.05 |
| PCM1862 | 8.06 | 2 x TPS62933 | 5.30 |
| TPA6132A2 | 6.69 | 2 buck inductors (estimate) | 3.00 |
| 2 x TPS63802 | 2.98 | 6.35 mm jack | 3.32 |
| MAX17048 | 2.97 | | |
| TPS7B8450 | 4.61 | | |
| Muxes, switches, supervisor (Oct) | 4.77 | | |
| 2 x 100 uF polymer (Oct) | 2.49 | | |
| **Total** | **107.44** | **Total** | **44.60** |

Saving about 63 per board, before small passives, the pack and any 4.4 mm jack. Keeping BM83 reduces it to about 53. Keeping the 1S pack (and so the boost converter) reduces it to about 30. The existing 3.5 mm jacks stay in both versions and are not counted.

Other savings on the 733 hardware list (excludes pack, PCB and electronics):
- Tag-Connect cable and ST-LINK, about 105: skip if already owned, or use a Pico 2 as debugger.
- PD tester 58: optional.
- Security screws' special bits and extension, 46: use ordinary hex screws.
- FR4 grilles, about 38: print them.
- Machined knob 27: print it.
- 11 PCB screws and standoffs become 4.

## 7. Features, in order

1. Knob volume on every output; 6.35 mm headphone output; status LED ring or RGB LED.
2. Headphone EQ, crossfeed and speaker EQ, stored per output. Low-volume loudness.
3. Wi-Fi playback (with ESP32).
4. Firmware update over USB.
5. 4.4 mm balanced output, once a sensible jack is found.
6. Phone charging from the pack: needs a two-way PD chip such as TPS25751 (0 at Mouser until 2028). Not for v2.

## 8. Layout plan

1. Freeze the schematic, then place by signal flow: USB-C, charger, pack plug and amplifiers together; radio at an edge; headphone section in the opposite corner.
2. Outline 100 x 100 mm, 4 holes near edges, no holes inside power sections. Confirm in placement: this is a target, not a result.
3. In1 solid ground. In2 ground with a few planned power areas, no strips.
4. Inductors directly at the amplifier pins; PVDD bulk within 10 mm.
5. Review the placement picture before routing. Route power, amplifiers, USB and I2S first.
6. Carry over section 14 of `pcb-layout-best-practices.md`, but judge by pictures, current and length, not by a clean DRC alone.
7. Micro-Lock Plus plugs for pack and speakers after checking Molex's current table; TC2030 kept; logo and version added.
8. Update the enclosure afterwards. Do not print v16: 4 overlaps, and the holes will move.

## 9. Enclosure and assembly (CAD v16)

| # | Finding | Change for v2 |
|---|---|---|
| 1 | Body is 163 x 100 x 206.6 mm (W x H x D), against about 163 x 82 x 156 asked for: 18 mm taller and 51 mm deeper, plus 15 mm feet. The 138 mm deep board is a main cause | Board of about 100 x 95 mm above the woofer |
| 2 | v16 has 4 unintended overlaps; the largest is shell to woofer insert, 305 mm3. The November review found that v15 could not be assembled; v16's fixes have not been checked by an insertion test | Do not print v16. Add a scripted assembly check to v17 |
| 3 | 42 screws, 11 standoffs, 4 foot studs and 46 heat-set inserts. Service order is lid, board, woofer, insert, then battery | Aim for about 26 to 30 screws, and battery access without removing the woofer |
| 4 | The sealed box has only 0.5 mm air holes, and no project document covers gas release from the 72 Wh pack | Give the pack its own compartment with a weak panel or vent to the outside, sealed from both speaker chambers. Ask the pack vendor for guidance |
| 5 | Woofer hole pattern, depth and gasket are photo estimates (+/-1.5 mm) | Buy and measure the woofer before any printing |
| 6 | Headphone jack is at the rear | Side or front |
| 7 | About 214 mm2 of leaks around the rear connectors (v15); v16 depends on hand-cut foam | Fewer openings, connectors in one small sealed panel |

Suggested construction, a concept that is not yet in CAD:
- The shell lowers onto a base plate, with one gasket line. The base carries the woofer, its chamber, the pack and the board; the shell carries the two front drivers.
- The knob shaft then goes up through the top as the shell comes down, so the separate knob cup and its 4 screws go.
- The board sits on 4 posts on the woofer chamber roof.

Paper packing for the original size (inside about 157 x 148 x 76 mm): drivers across the front 50 mm, woofer chamber and a 2 x 2 cell pack side by side behind them, board on top. That gives roughly 0.44 L for the woofer and 0.9 L for the front drivers. The 2 x 2 pack is about 43.5 x 43.5 x 75 mm, a different shape from the flat brick in the pack request. Height is tight: about 24 mm is left for the board, its posts and its parts. It needs a CAD check. Feet add to the 82 mm.

## 10. Sound (calculated)

Model: sealed boxes, published driver data, on a desk (half space), 1 m, limited by travel and by 8 Vrms on the woofer and 7.2 Vrms on the front drivers. The woofer's coil resistance is the firmware spec's 4.3 ohm (not measured; 3.2 ohm adds about 1.3 dB). The model gives 77.7 dB at 2.83 V against 78.3 dB published.

| Loudest clean level, dB | 60 Hz | 80 Hz | 100 Hz | 120 Hz |
|---|---|---|---|---|
| Woofer alone, 0.52 L (today) | 79.7 | 83.3 | 85.2 | 86.1 |
| Two front drivers alone | 80.4 | 85.4 | 89.3 | 92.4 |
| System, 150 Hz crossover (today) | 79.9 | 84.0 | 86.8 | 89.1 |
| System, 100 Hz crossover | 80.8 | 86.3 | 91.2 | 95.9 |

- **The woofer is the weak part above about 60 Hz.** It is 5 dB less sensitive than one front driver and runs out of power, not travel.
- **Free improvement:** a crossover near 100 Hz allows about 2 dB more at 80 Hz, 4 dB at 100 Hz and 7 dB at 120 Hz. It needs a limiter that protects the front drivers' 3.5 mm travel. The firmware spec's 120 Hz lower limit relied on the filter alone.
- **Box size matters little.** Doubling the woofer chamber to 1.0 L gains 0.9 dB at 60 Hz. The original-size box is within about 0.5 dB of today at every frequency checked, using both sets of drivers together.
- **More bass, if wanted:** two passive radiators with a 1 L woofer chamber add about 6 dB at 60 to 70 Hz, but need the larger box and lose output below 50 Hz.
- Keep the present drivers. They have been researched, fit the original size on paper and cost about 120 for all three before shipping.

## 11. Check against the original requirements

| Requirement (`plan.md`) | Today | v2 |
|---|---|---|
| Two front drivers, one downward woofer, front on the long side | Met | Met |
| About two S22 Ultras (163 x 156 mm), half a phone high (82 mm) | Not met: 51 mm deeper, 18 mm taller | Possible on paper, before feet |
| USB-C audio and power, Bluetooth, 3.5 mm aux in | In the design | In the design |
| Switched 3.5 mm headphone output | In the design, weak for 300 ohm | Kept, plus 6.35 mm |
| Runs from battery or directly from external power | In the design | In the design |
| 5/9/15/20 V PD and 5 V / 2 A adapters | In the design | In the design; about 10 W on 5 V, so loud playback draws on the battery |
| Automatic USB source detection, cautious fallback | In the design | Must be carried over: the data lines now also go to the new MCU |
| Low standby and storage current | 57.5 uA typical when off (calculated) | Not calculated yet. Limit to set: 100 uA from 4S, about 5 years on 72 Wh before self-discharge. The radio supply must switch fully off |
| Physical battery switch as well as electronic off (later owner choice, HANDOVER) | In the design | Kept; the switch carries about a quarter of the current |
| Long battery life when usually plugged in | Charge limit planned in firmware | Same, plus cell balancing |
| **Protected 1S pack, about 10 Ah (later 1S4P, 20 Ah)** | Met | **Conflict: 4S1P.** Same cells and energy, about 5 Ah at 14.4 V |
| Custom board, weight not a concern | Met | Met |

**If the pack must stay 1S:** still re-lay the board, go digital and add the headphone amplifier. The boost converter, high battery current and wide copper stay, the saving falls to about 30, and speaker power stays near 15 to 18 W.

## 12. Order of work

1. Decide 1S or 4S. Everything else depends on it.
2. Buy one woofer and one front driver, and measure them.
3. Draw the v2 schematic, with a standby current budget.
4. Do a rough board placement and a rough enclosure together, before routing or detailing either.
5. Route the board, then finish the enclosure with the assembly check.
6. Send the pack request only after steps 1 and 4, because the cell arrangement and shape change.

## Sources

HD 660S2: [SoundGuys](https://www.soundguys.com/sennheiser-hd-660s2-review-86588), [Moon Audio](https://www.moon-audio.com/sennheiser-hd-660s2-headphones.html). OPA1688: [TI data sheet](https://www.ti.com/document-viewer/opa1688/datasheet). ESP32-S31: [Espressif](https://www.espressif.com/en/news/ESP32_S31_Mass_Production), [availability in October](https://nexteverything.io/guides/esp32-s31-vs-esp32-s3-price-availability/). 4.4 mm jacks: [Pentaconn](https://pentaconnglobal.com/?p=144), [Moon Audio](https://www.moon-audio.com/products/moon-audio-4-4mm-female-connector). BM83, BQ25792, TAS5825M, TPA6132A2, PCM2902C: `ai-files/datasheets/`.
