# v2 parts list

The board itself is **v1.0**: it is the first one to be made, and the number only goes up for a change needed after testing a made board. "v2" in folder names means the second design.

Prices in AUD, 25 December 2026, for the remade board, probably without GST. LCSC and Parts Express prices are converted at USD 1 = AUD 1.5393 (23 December). **Nothing has been ordered.** One board's worth, with spares where the shop's smallest amount gives them.

`parts-list.csv` has every line for the board: shop, order number, price, stock, how many, where used. `lcsc.csv`, `mouser.csv` and `digikey.csv` are the same lines per shop. Remake them with `python DesktopSpeaker-v2-kicad/generator/bom.py`.

| Shop | Lines | AUD |
|---|---|---|
| LCSC | 83 | 115 |
| Mouser | 25 | 103 |
| Digi-Key | 1 | 2 |
| **Parts for one board, cables and rocker** | **109** | **220** |

All 109 lines are in stock for this quantity. Low ones: **TAS5825MRHBR 58** (it was 273 the day before), LM27762DSSR 120, TPS25730DREFR 326, NKK rocker 442, 4.4 mm socket 550.

C1 is now Murata's GRM31CR71H475MA12L from Mouser. The Samsung CL31B475KBHNNNE used before is at 0 at LCSC and Mouser; Digi-Key was not checked.

**Changed later on 25 December:** C14663 (100nF, 23 used) went to 0 at LCSC. Mouser has the same part, 603-CC603KRX7R9BB104, and LCSC has C282519 with the same values.

The microphone board, its plug J13 and its cable have their own list: `../mic/parts-list.csv`, A$22.40.

## Not on the board
| Part | Quantity | Shop and order number | AUD | Stock |
|---|---|---|---|---|
| Dayton Audio ND65-4, front drivers | 2 | Parts Express 290-204 (USA), USD 23.98 each | 74 | 395 |
| Tang Band W3-2052SC, woofer | 1 | Parts Express 299-572 (USA), USD 29.98 | 46 | In stock 24 December, but marked "BUYOUT", so it may not come back. Second choice below |
| 4S battery pack | 1 | Made to order, see `../../reports/battery-pack-rfq.md` | no quote yet | |
| Tag-Connect TC2050-IDC-NL cable, legless | 1 | Shared with the other boards, on their list | 0 | |
| ST-LINK/V2, as the debugger | 1 | Already owned | 0 | |
| Ready-crimped Micro-Lock Plus leads, 22 AWG, 300 mm, a tin contact on both ends (instead of a crimp tool) | 14 | Mouser 538-217500-1124, Molex 217500-1124 | 26 | 1,217 |
| Wire, 22 AWG, at most 1.5 mm outside | about 2 m | Any | open | |
| Screws, inserts, foam, knob, light pipe, feet | | Quantities in `../../reports/v2-enclosure-2026-12-24.md` | open | |

Check first what is already in the drawers: solder paste, flux, wire, M3 screws and inserts.

## Shops checked
- **LCSC:** live stock and prices.
- **Mouser:** live stock and prices on 25 December.
- **Digi-Key:** read on its website on 24 December, for four parts only. TVS2200DRVR 699 in stock at 2.11, so TI's part is back in the list. TC2030-IDC, CL31B106KBHNNNE and BAT54W,115: 0 (the last two read by the MASTR PROJ session). The saved keys only give example data, so the other lines were not compared there.

## Second-choice woofer
**Tang Band W3-2345S**, Parts Express 264-821, USD 60.10 (A$93), 32 in stock on 24 December. The base needs small changes for it: see "Second-choice woofer" in the enclosure report.
