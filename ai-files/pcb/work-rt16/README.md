# RT-16 work folder (2026-12-11/12, Windows, KiCad 10.0.6)

Start: `gui-finish/DesktopSpeaker-RT15H.kicad_pcb` (DRC 0 violations, 9 unconnected). Result: `RT-16.kicad_pcb`
(DRC 0 violations, same 9 unconnected). Rules file and project are copies of RT-15H's (`RT-16.kicad_dru` is identical to
`work-route15/RT-15.kicad_dru`). Open `RT-16.kicad_pro` here; `fp-lib-table` points to the project library by a relative path.

## Changes made (audio PCB review of 2026-12-11)

| Review item | Change | Check |
|---|---|---|
| C2: PVDD bulk only 2 x 22 uF 0805 per amp; C275 is 57 mm from U6 and 35 mm from U7 | **C317** (U6 side, centre 116.76, 149.80, 22 mm from U6) and **C318** (U7 side, centre 207.04, 150.30, 26 mm from U7): 100 uF 25 V Panasonic EEHZA1E101XP, LCSC C264047, the same part, footprint and fields as C275. Added to the schematic (Amplifiers sheet, on the PVDD_AMP rail beside C275) and to the board with the schematic link. Each pad has a 1.6 mm stub to three 0.6/0.3 vias: PVDD side onto the main In2 PVDD plane (the 2509 mm2 island that also feeds U6, U7 and C275), GND side onto In1/B GND. | ERC: no new item. DRC 0. Sites found by `scripts/place16.py` (free courtyard, all four copper layers clear by 0.35 mm, PVDD via over the PVDD fill); nothing closer is free. |
| C3: U10 (TPA6132) exposed pad had no via | One 0.5/0.2 GND via at the pad centre (196.295, 65.278). 0.5 mm because the board minimum annular ring is 0.15 mm. Paste re-windowed by `fab/draft-rt14/paste_fix.py` on the board and in `kicad-library/footprint/TPA6132A2RTER.kicad_mod`: 4 panes, 60 % coverage, 0.10 mm from the drill. | Only U10's paste changed (pcbnew aperture comparison). DRC 0. |
| Silkscreen | Texts the caps covered moved to the nearest free spot (`scripts/silk16.py`): "J9 Front Left" (+0.7, +2.1), "J11 Woofer" (+1.0, +2.6), "PVDD_AMP" (-3.9, -2.3, still by TP10), "AMP_FAULT_N" (-7.2, +6.2). C317, C318 and L205 references centred on their parts (C317/C318 0.8 mm, turned 90 degrees, between the pads). | DRC 0 (silk included). |

No part was moved. No reference designator changed.

## Not done: the 9 open connections

Searches with the project router (`scripts/hrfast.py` = `hr15.py` with its A* loop in C, `scripts/hr_astar.c`; same
rules) fail for all nine, also with the halo off and B.Cu allowed anywhere. The USB-audio links (rows 6/7) also
fail with every rule-11 slow net removed from the board; the same probe for rows 4/5 was stopped before it finished
(more than 7 minutes building its search grid). Findings beyond `reports/routing-rt15.md` section 6:

- **Row 1 (U7 BCK), recipe does not work as written.** Moving AMP_FAULT_N to the diagonal x - y = 82.2 crosses
  AMP_PDN (F diagonal x - y = 81.9, (179.4, 97.5)-(186.4, 104.5)); BCK on F at y 94.55 runs into the H1 pad
  (centre about (153.4, 97.0), top edge about y 93.9). Pin order forces BCK to come in north of the SDATA
  horizontal (y 93.70) or to cross SDATA on B like LRCK does at (180.3-182.1, 102.4-103.2). The free space west of
  SDATA (between AUD_SCL x - y = 73.8 and SDATA 78.4) is taken by AMP_PDN (x - y = 77.15, vertical x 185.85) and GND
  vias at x - y = 77.05 / 77.45. A workable plan needs AMP_PDN moved (it is a rule-11 net, In2 is allowed), SDATA
  moved to about x - y = 77.2 with its GND guard vias, then BCK at x - y = 78.45 with a B crossing over In2 GND.
  Verticals at the pins: AUD_SDA 190.95, SDATA 191.795, BCK 192.55, LRCK 193.345 (gaps 0.55-0.58 mm), jogs inside
  NECK_U7 (y > 124.76).
- **Rows 6/7 (USB_AUDIO_R/L)** stay boxed at the capacitors even with all slow nets removed: the BT_AUDIO_R T-branch
  ((162.63, 70.87)-(165.53, 73.77)-(165.53, 77.47)-(162.70, 80.30)), GND via (163.75, 77.6) and the AUD_SCL via
  (163.6, 76.73) close the exits. The T-branch must be re-routed first (RT-15 row 7).
- Rows 2-5, 9 and 10: as RT-15 section 6.

Teardrops, `regen_final.sh`, adoption into `DesktopSpeaker-kicad/` and the metrics wait for these routes.

## Files

- `RT-16.kicad_pcb/.kicad_pro/.kicad_dru`, `fp-lib-table`.
- `scripts/add16.py` (caps + U10 via, KiCad python), `silk16.py` (labels), `place16.py` (site search),
  `hrfast.py` + `hr_astar.c` (build: `gcc -O2 -shared -o hr_astar.dll hr_astar.c`), `render16.py` (region plots,
  `RSC` env = scale), `cycle16.sh` (edit -> refill -> DRC -> export on Windows). The rest are copies from work-route15.
- `ev/`: region plots of RT-15H (`base-*`) and RT-16 (`b-*`).

Rebuild: `add16.py RT-15H -> raw`, `helpers/route_oct_refill.py raw -> a`, `silk16.py a -> b`, `paste_fix.py b -> RT-16`.
