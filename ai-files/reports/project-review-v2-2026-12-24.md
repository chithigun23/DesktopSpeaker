# Project review and v2 proposal (2026-12-24)

Reviewed: repo `main` at 5e66909, board `ai-files/pcb/work-rt16/RT-16.kicad_pcb`, schematic, BOMs, CAD v16 reports, firmware spec.
Paper review only: nothing was built, simulated or bench tested. No design file was changed.
Prices are AUD, one-off, read 2026-12-24 with `parts.py` (LCSC converted at 1.5396 AUD/USD, 2026-12-22) unless marked "Oct" (starter BOM, same rate). Digi-Key could not be checked (sandbox API keys).

## 1. Verdict

1. Do not finish RT-16. Lay the board out again from an empty outline.
2. Change the circuit first. Much of the routing difficulty comes from the 1-cell power path and from passing all audio as analogue signals.
3. Recommended v2: 4S1P battery, digital audio through a USB-capable MCU, a real headphone amplifier, board target 100 x 100 mm.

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
Both jacks belong on the side or front, not the rear.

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
- Costs of 4S: the pack needs balancing and a 4S protection board; MAX17048 only reads one cell, so charge level comes from the BQ25792's own ADC; 5 V chargers charge slowly.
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

Saving about 63 per board, before small passives, the pack and any 4.4 mm jack. Keeping BM83 reduces it to about 53.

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

## Sources

HD 660S2: [SoundGuys](https://www.soundguys.com/sennheiser-hd-660s2-review-86588), [Moon Audio](https://www.moon-audio.com/sennheiser-hd-660s2-headphones.html). OPA1688: [TI data sheet](https://www.ti.com/document-viewer/opa1688/datasheet). ESP32-S31: [Espressif](https://www.espressif.com/en/news/ESP32_S31_Mass_Production), [availability in October](https://nexteverything.io/guides/esp32-s31-vs-esp32-s3-price-availability/). 4.4 mm jacks: [Pentaconn](https://pentaconnglobal.com/?p=144), [Moon Audio](https://www.moon-audio.com/products/moon-audio-4-4mm-female-connector). BM83, BQ25792, TAS5825M, TPA6132A2, PCM2902C: `ai-files/datasheets/`.
