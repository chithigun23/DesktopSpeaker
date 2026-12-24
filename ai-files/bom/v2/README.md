# v2 parts list

The board itself is **v1.0**: it is the first one to be made, and the number only goes up for a change needed after testing a made board. "v2" in folder names means the second design.

Prices in AUD, 24 December 2026, probably without GST. LCSC and Parts Express prices are converted at USD 1 = AUD 1.5393 (23 December). **Nothing has been ordered.** One board's worth, with spares where the shop's smallest amount gives them.

`parts-list.csv` has every line for the board: shop, order number, price, stock, how many, where used. `lcsc.csv`, `mouser.csv` and `digikey.csv` are the same lines per shop. Remake them with `python DesktopSpeaker-v2-kicad/generator/bom.py`.

| Shop | Lines | AUD |
|---|---|---|
| LCSC | 86 | 138 |
| Mouser | 13 | 75 |
| Digi-Key | 1 | 2 |
| **Parts for one board, cables and rocker** | **100** | **215** |

All 100 lines are in stock for this quantity. Low ones: SMBJ17CA 110, LM27762DSSR 120, TAS5825MRHBR 273, TPS25730DREFR 427, NKK rocker 443.

## Not on the board
| Part | Quantity | Shop and order number | AUD | Stock |
|---|---|---|---|---|
| Dayton Audio ND65-4, front drivers | 2 | Parts Express 290-204 (USA), USD 23.98 each | 74 | 395 |
| Tang Band W3-2052SC, woofer | 1 | Parts Express 299-572 (USA), USD 29.98 | 46 | In stock 24 December, but marked "BUYOUT", so it may not come back. Second choice below |
| 4S battery pack | 1 | Made to order, see `../../reports/battery-pack-rfq.md` | no quote yet | |
| Tag-Connect TC2030-IDC cable, **with legs** | 1 | tag-connect.com, USD 43 | 66 | Digi-Key 0 on 24 December (69.54, 8 weeks) |
| Raspberry Pi Pico 2, as the debugger | 1 | Already in the motor controller's Mouser order: share it | 0 | |
| Ready-crimped Micro-Fit wires, 20 AWG, 300 mm (instead of a crimp tool) | 8 + 8 | Mouser, Molex 214761-2114 red and 214761-1114 black | 28 | 1,381 and 1,862 |
| Wire, 20 AWG and 24 AWG | about 2 m each | Any | open | |
| Screws, inserts, foam, knob, light pipe, feet | | Quantities in `../../reports/v2-enclosure-2026-12-24.md` | open | |

Check first what is already in the drawers: solder paste, flux, wire, M3 screws and inserts.

## Shops checked
- **LCSC:** live stock and prices.
- **Mouser:** its price service hit its daily limit, so the last prices were read on its website. LM27762DSSR's price is converted from USD.
- **Digi-Key:** read on its website for four parts only. TVS2200DRVR 699 in stock at 2.11, so TI's part is back in the list. TC2030-IDC, CL31B106KBHNNNE and BAT54W,115: 0 (the last two read by the MASTR PROJ session). The saved keys only give example data, so the other lines were not compared there.

## Second-choice woofer
**Tang Band W3-2345S**, Parts Express 264-821, USD 60.10 (A$93), 32 in stock on 24 December. The base needs small changes for it: see "Second-choice woofer" in the enclosure report.
