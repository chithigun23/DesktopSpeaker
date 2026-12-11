# Audio PCB viability review, board RT-15H (2026-12-11)

Board reviewed: `ai-files/pcb/gui-finish/DesktopSpeaker-RT15H.kicad_pcb` (latest candidate; the project board in `DesktopSpeaker-kicad/` is still R6q). Repo at commit 27c87fc. Method: KiCad 10.0.6 Python API and `kicad-cli pcb drc`, scripts kept outside the repo. This review checks audio-specific layout practice; routing-geometry rules (0/45/90, spacing, stitching distance) were already covered in `routing-rt15.md` and are not repeated.

## Verdict

**Not orderable yet, but sound as an audio layout.** The fundamentals that decide audio performance (one unbroken ground plane, noisy/quiet partitioning, referenced analog routing, tight decoupling) are done well. What stops an order is unfinished work, not a design flaw:

1. 9 connections are still open (DRC confirmed), and they are functional, not cosmetic. With the board as it is the woofer amplifier U7 gets no bit clock (U7-13 I2S_BCK) and no I2C (U7-15 AUD_SDA), so it never leaves shutdown. The ADC U24 has no I2C (U24-23 AUD_SDA), so the input source cannot be selected. Four analog signal links are open: USB_AUDIO_L/R to C200/C201, and C204/C205 to R204/R205. HP_SEL_B and AUX_DET are open too.
2. Teardrops, `regen_final.sh` (non-draft) and the fab outputs have not been produced for RT-15H, and the board has not been adopted into `DesktopSpeaker-kicad/`.
3. **Windows blocker for finishing in the GUI:** `ai-files/pcb/gui-finish/kicad-library` is a git symlink and was checked out on this PC as a 43-byte text file. KiCad therefore cannot find the footprint library from that folder: `kicad-cli pcb drc` reports 199 `lib_footprint_issues`, all from this. Replace the file with a directory junction before routing. From `ai-files\pcb\gui-finish` in cmd: `del kicad-library` then `mklink /J kicad-library ..\..\..\DesktopSpeaker-kicad\kicad-library`. Alternatively enable `core.symlinks` in git.

Once those are closed, the board is viable as a first prototype. Two residual risks are worth a bench test (sections C1 and C2).

## What passes (audio best practice)

| Practice | Finding |
|---|---|
| Stackup | 4 layers: F signal, In1 GND, In2 power and GND, B signal and GND. Every F.Cu signal sits 0.21 mm over a solid plane. |
| Single unbroken ground, no AGND/DGND split | In1 GND covers 16,544 of 17,536 mm² (94 %). It is one polygon with **no hole larger than 3 mm²** anywhere, so nothing crosses a slot or split. This is the right approach for a mixed-signal audio board. |
| Partitioning | Switching parts sit in the lower half: charger U4/L1, boost U25/L200, class-D U6/U7 with L201-L206, buck-boosts U14/U15. The quiet parts sit in the upper half: ADC U24, muxes U8/U9, headphone amp U10, jacks J2/J3, USB codec U2. ADC to the nearest inductor (L1): 24.6 mm. Headphone amp, muxes and jacks are at least 43 mm from every switcher. |
| Analog routing | All 47 AUDIO-class nets run on F.Cu over In1 GND, or on B.Cu over In2 GND. The only unreferenced lengths are 0.5-4 mm at via antipads. The nearest switching copper to any analog trace is 12.3 mm (BT_AUDIO_L to the U15 buck-boost). The ADC inputs (VINx) are 2.7-9.9 mm long, F.Cu only, with no vias. |
| Aggressor coupling | No analog net runs within 0.75 mm of a switching, clock or I2S net. Close neighbours are only static control lines: HP_SEL_A beside BT_AUDIO_L/R for 10-13 mm, HP_G1 for 8 mm, HP_EN beside USB_AUDIO_L for 4.5 mm. |
| Decoupling | TAS5825M: PVDD 100 nF at 2.0-3.3 mm; GVDD, AVDD and VR_DIG 1 µF at 1.9-2.7 mm. PCM1862: AVDD 100 nF at 1.7 mm, LDO at 2.2 mm, DVDD at 1.9-2.4 mm. TPA6132: HPVDD/HPVSS at 1.2-1.6 mm. TPS61088: output 100 nF at 1.3 mm, input at 2.1 mm. |
| Amp grounding and thermal | The U6 and U7 exposed pads each have 16 vias (0.3 mm drill) into the In1 and B GND planes. The U25 boost pad has 8. Output power is capped at about 15-18 W total by the boost current limit, so this is ample. |
| Speaker outputs | The post-filter tracks (C302-C307 nets) are 1.0-3.0 mm wide with no vias, running a short way to J9/J10/J11 on the bottom edge beside the amps. |
| Headphone ground | TPA6132 SGND goes to the J2 sleeve, which is the correct ground-sense connection. |
| Clocks | Y200 (24.576 MHz) sits beside U24 with 5.6/8.4 mm traces. Y170 sits beside U2. The I2S nets have source series resistors and are referenced to GND along their whole length (the accepted exceptions in HANDOVER still apply). |
| Bluetooth RF | The BM83 antenna end overhangs the board edge by about 8 mm. There is no copper on any layer within about 2 mm of the edge there, and solid GND lies under the module body. This matches the module datasheet guidance. |
| USB power pads | The release-review R8 defect (comb-shaped mask/paste on the U11 merged pads) is fixed in RT-15H: the openings are solid 0.55 x 1.1 and 0.6 x 0.55 mm. |

## Concerns (non-blocking, ranked)

**C1. Class-D switch nodes are long (EMI risk more than audio quality).** The 22 µH inductors sit 15-16 mm (centre to centre) from their amplifier. As a result each OUT net carries the 12 V PWM edge over 10-19 mm of copper plus an 11-17 mm² pour (U7 OUT_B+ is 19.1 mm). TI's layout guidance is to place the output inductors as close to the OUT pins as possible. The large MWSA1265S bodies around a 5 x 5 mm QFN limit how close they can go. Rather than re-place, plan a near-field probe scan on the prototype before any compliance work. Options if it is marginal: the amplifier's spread-spectrum PWM setting (check the TAS5825M register map), or smaller inductors placed closer on a later spin.

**C2. Thin local PVDD bulk.** Each amp has only 2 x 22 µF 25 V **0805 X5R** (CL21A226MAQNNNE) locally. The repackage report estimates 8-10 µF effective each at 12 V; 0805 X5R parts of this value can derate further, so check Samsung's DC-bias curve. The only electrolytic, C275 (100 µF), is at the boost output: 57 mm from U6 and 35 mm from U7. The In2 PVDD pour (2,761 mm²) gives a low-inductance path, but bass transients on the PBTL woofer will draw from the boost loop. Recommendation: add a 100-220 µF electrolytic or polymer footprint within about 10 mm of each amp's PVDD pins (fit it as DNP if unsure). Also measure PVDD ripple at full bass output on the bench (already a qualification item in HANDOVER).

**C3. TPA6132 exposed pad has no vias.** U10.17 is GND (stacked with PGND/INL+/INR+), and there is only 1 GND via within 3 mm of the part. Heat is not the issue (headphone power). The issue is that the charge-pump return (PGND, HPVSS cap) reaches In1 through a single via, right beside the headphone outputs. Add 2-4 GND vias in or next to the pad when the 9 connections are finished, then re-run `paste_fix.py` for U10.

**C4. Long single-ended line-level runs.** BT_AUDIO_L/R run 120/108 mm from the BM83 (top left) across the MCU area to the mux. They are referenced and their only close neighbours are static GPIOs, so the risk is low. If hum or MCU noise shows up on Bluetooth playback, this is the first place to look.

**C5. Shared 3V3_AUDIO rail.** The TAS5825M DVDD pins (digital, both amps), the PCM1862 DVDD/IOVDD, the TPA6132 VDD and the mux V+ share one net that thins to 0.2 mm in places. The ADC AVDD is separately filtered (FB200), which is the important one. The headphone amp has 2.2 µF locally and good PSRR. Low risk, but it is section 14.5 of the project's own rules.

## Checks run

- `kicad-cli pcb drc` (KiCad 10.0.6) on RT-15H: 9 unconnected (matches the GUI README list) and 199 `lib_footprint_issues` from the broken library link (blocker 3). No other violations.
- Pour coverage per layer and net, In1 GND hole scan, analog/I2S/USB reference-plane sampling every 0.5 mm, nearest switching copper per analog net, same-layer aggressor coupling within 0.75 mm, nearest decoupling capacitor per supply pin, vias inside exposed pads, output and power track widths, and distances between analog and switching parts.
- Not checked here: signal integrity simulation, impedance (USB FS tolerates ±20 %), thermal simulation, and anything that needs hardware.

## Changes applied (board RT-16, 2026-12-12)

Work folder `pcb/work-rt16/` (README there has the details and rebuild steps). `RT-16.kicad_pcb`: DRC 0 violations, 9 unconnected (unchanged).

- **Blocker 3 (library link): fixed.** `pcb/gui-finish/fp-lib-table` now points to the project library by a relative path (`${KIPRJMOD}/../../../DesktopSpeaker-kicad/kicad-library/footprint`) and the git symlink is removed, so the folder opens on Windows, macOS and Linux. `kicad-cli` DRC: 0 `lib_footprint_issues`.
- **C2: partly done.** C317 and C318 (100 uF 25 V EEHZA1E101XP, same part as C275) added to the schematic and board, onto the main In2 PVDD plane: C317 22 mm from U6 (was 57 mm to C275), C318 26 mm from U7 (was 35 mm). The 10 mm target is not reachable without moving parts: a search of every site within 36 mm (`place16.py`) found nothing closer with a free courtyard and clear copper. BOM files updated. Check the 7.7 mm height against the enclosure in CAD v16 before ordering.
- **C3: done.** One 0.5/0.2 GND via at the centre of the U10 exposed pad; paste re-windowed (4 panes, 60 %) on the board and in the library footprint.
- **Blocker 1 (9 open connections): not done.** All nine still fail in the router, also with relaxed rules (rows 6/7 also with the slow control nets removed). Two of the RT-15 recipes conflict with copper that is on the board (row 1: AMP_PDN and the H1 pad; rows 6/7: the BT_AUDIO_R T-branch must go first). Corrected notes are in the work-folder README. Blocker 2 (teardrops, regen, adoption) waits for these.
