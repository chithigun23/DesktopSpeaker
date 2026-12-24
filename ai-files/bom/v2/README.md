# v2 parts list

Prices in AUD, 24 December 2026, probably without GST. LCSC and Parts Express prices are converted at USD 1 = AUD 1.5393 (23 December). **Nothing has been ordered.** One board's worth, with spares where the shop's smallest amount gives them.

`parts-list.csv` has every line for the board: shop, order number, price, stock, how many, where used. `lcsc.csv` and `mouser.csv` are the same lines per shop. Remake them with `python DesktopSpeaker-v2-kicad/generator/bom.py`.

| Shop | Lines | AUD |
|---|---|---|
| LCSC | 87 | 139 |
| Mouser | 13 | 75 |
| **Parts for one board, cables and rocker** | **100** | **214** |

All 100 lines are in stock for this quantity. Low ones: SMBJ17CA 110, LM27762DSSR 120, TAS5825MRHBR 273, TPS25730DREFR 427, NKK rocker 443.

## Not on the board
| Part | Quantity | Shop and order number | AUD | Stock |
|---|---|---|---|---|
| Dayton Audio ND65-4, front drivers | 2 | Parts Express 290-204 (USA), USD 23.98 each | 74 | 395 |
| Tang Band W3-2052SC, woofer | 1 | Parts Express 299-572 (USA), USD 29.98 | 46 | In stock in October, not checked again |
| 4S battery pack | 1 | Made to order, see `../../reports/battery-pack-rfq.md` | no quote yet | |
| Tag-Connect TC2030-IDC cable, **with legs** | 1 | tag-connect.com, USD 43. Digi-Key also has it | 66 | 1,443 at Digi-Key, from a search result |
| Raspberry Pi Pico 2, as the debugger | 1 | Already in the motor controller's Mouser order: share it | 0 | |
| Crimp tool for Micro-Fit crimps (43030-0007) | 1 | IWISS SN-2549 is a candidate, not checked or priced | open | |
| Wire, 20 AWG and 24 AWG | about 2 m each | Any | open | |
| Screws, inserts, foam, knob, light pipe, feet | | Quantities in `../../reports/v2-enclosure-2026-12-24.md` | open | |

Check first what is already in the drawers: solder paste, flux, wire, M3 screws and inserts.

## Shops checked
- **LCSC:** live stock and prices.
- **Mouser:** its price service hit its daily limit, so the last prices were read on its website. LM27762DSSR's price is converted from USD.
- **Digi-Key: could not be checked.** Its website asked for a robot check, and the saved keys only give example data. So the three parts swapped for stock may still exist there: TVS2200DRVR, CL31B106KBHNNNE and BAT54W,115 (see the design basis).
