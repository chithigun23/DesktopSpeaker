# First power-up of the v1.0 speaker board

For the board made from `DesktopSpeaker_v1.0_gerbers.zip`, with the firmware in `firmware/stm32`. The old `bench-bringup-plan.md` is for the v1 design: don't use it.

Do the steps in order. Write down each reading. **If a reading is outside its limits, switch off and stop there.** Nothing here has been tried on a real board yet, so the limits are calculated.

## What you need

- Bench supply, 0 to 20 V, with a current limit. Multimeter. Oscilloscope if you have one.
- ST-LINK/V2 and the TC2050-IDC-NL cable. The cable has no legs: use Tag-Connect's clip, or hold it on by hand. Either Tag-Connect's TC2050-ARM2010 adapter, or six jumper wires:

| TC2050 cable, J4 | Signal | ST-LINK/V2, 20-pin plug |
|---|---|---|
| 1 | +3V3 | 1 (it only measures the voltage) |
| 2 | SWDIO | 7 |
| 3 | ground | 8 |
| 4 | SWCLK | 9 |
| 6 | SWO | 13 |
| 10 | NRST | 15 |

  - With the adapter: bridge its pin 5 to **GND**, never to +5V (pin 5 is ground on this board), and leave TRST open.
  - **Small USB-stick copies of the ST-LINK/V2 have a 10-pin plug with another order.** Never push the cable straight on. Go by the names printed on it: SWDIO, SWCLK, GND and RST. **Leave its 3.3 V and 5 V pins open**, because they put power out.
  - Update the ST-LINK with STM32CubeProgrammer first. One has worked with this chip's sister (STM32H523) before.
- Three 4 to 8 ohm, 25 W resistors as dummy loudspeakers. Real loudspeakers come last.
- The battery cable (9-way) with bare ends, a 10 k resistor joined between its pins 8 and 9, and the rocker with its cable.
- A plain 5 V USB charger, a USB-C charger of 45 W or more, a computer.

| Plug | Pins |
|---|---|
| J2 battery | plus: 1, 2, 3. Pin 4 empty. Minus: 5, 6, 7. Thermistor: 8 and 9 |
| J3 rocker | pole 1: 1, 2, 3 to 4, 5, 6. Pole 2: 7 to 8 |
| J6 left, J7 right | minus 1 and 2, plus 3 and 4 |
| J8 woofer | minus 1 and 2, pin 3 empty, plus 4 and 5 |
| J12 expansion | 1 data, 2 +3.3 V, 3 ground, 4 clock, 5 interrupt, 6 +5 V (only while the speaker is on). Leave it empty for these tests |

**Never plug in USB while a bench supply stands in for the battery**, until step 5 says how. The charger pushes current into the "battery", and a bench supply can't take it.

## 1. Before any power

1. Look at every fine-pitch part under magnification: U1, U3, U7, U10, U11, U13. Look for bridges, and check pin 1 on every chip, diode and electrolytic capacitor.
2. Resistance to ground, red probe on the net. None may be a short (below about 20 ohm, once the capacitors have charged):

| Net | Where | Reading |
|---|---|---|
| SYS | large capacitors at L1, U10, U11 | |
| Battery input | J2 pin 1 | |
| +3V3 | J4 pin 1 | |
| +5V | L3, the side away from U5 | |
| +3V3A | U6 pin 5 | |
| USB power | J1 | |

3. Each loudspeaker output: J6 1 to 3, J7 1 to 3, J8 1 to 4. No short, and no short to ground or SYS.

## 2. Battery side, no firmware

Loudspeakers off, USB unplugged. Bench supply to J2 (plus and minus as above): **15.0 V, limit 0.2 A**. Rocker off.

1. Supply on, rocker off: less than 1 mA. SYS stays near 0 V.
2. Rocker on. The supply may sit at its limit for a moment, then fall below 20 mA.
3. SYS: within 0.2 V of the supply. +3V3: 3.23 to 3.37 V. +5V: below 0.3 V, because nothing switches it on yet.
4. Rocker off, wait 2 s, on again: the same.
5. Rocker off. Swap the supply's wires, **limit 0.05 A**, USB unplugged and SYS at 0 V. Rocker on: almost no current, SYS stays at 0 V. This is the reversed-battery test. Swap the wires back.

## 3. Load the firmware, charging and amplifiers held off

Build the bench version (commands in `firmware/stm32/README.md`): `-DBENCH_CHARGE=0 -DBENCH_AMPS=0`. In this version the light blinks red when the speaker is on, because the amplifiers are off.

1. Supply 15.0 V, limit 0.3 A. Rocker on. Clip the TC2050 cable on, then load. The log starts with `speaker firmware`, and must say `crystal 1`.
2. A status report comes every 5 s while the debugger is connected. Compare:

| Line | Should be |
|---|---|
| battery | within 0.1 V of the supply |
| charger | ok, faults 00 00 |
| chip temperature | near room temperature |

3. Press the power button. The log says `on`. +5V: 4.9 to 5.2 V. +3V3A: 3.23 to 3.37 V. Current stays below 0.15 A.
4. Turn the knob: one step of 1 dB for each click. Two or none per click: change `KNOB_EDGES_PER_CLICK`. Wrong way round: swap the encoder's channels in `board.c`.
5. Sockets: put a plug in 3.5 mm, 6.35 mm and aux in turn. The `pins` line must change from 0 to 1 for that socket, after half a second.
6. **4.4 mm socket:** read `4.4` without a plug, then with one. If it is 1 with a plug, set `BAL_DET_PLUGGED` to 1 in `config.h`. If it is 0 with a plug, set it to 0. Until then the firmware ignores this socket.
7. Power button again: `off`, and +5V falls. Unclip the debugger, rocker off, 5 s, rocker on, wait 10 s. The board is now asleep: **below 0.15 mA** from the supply.
8. The button wakes it. So does nothing else yet.

## 4. USB power, no battery

Bench supply disconnected, rocker off. Same bench firmware.

1. Plain 5 V charger: the light comes on or blinks blue (battery switched off). Log: `plugged in`, and no `source` line. Status: input about 5000 mV.
2. USB-C charger of 45 W or more: `source: 20000 mV` or the highest it has, and its current. Input voltage agrees within 5 %.
3. Unplug: the log can't say much, because the board loses its power. That is right.

## 5. Charging, with the real battery

Do this only when the pack has arrived and its plug has been checked with a meter: pins 1, 2, 3 plus, pins 5, 6, 7 minus, nothing from 8 or 9 to any of them, and 9 to 11 k between 8 and 9 at 25 C.

Don't leave it alone for the first full charge. Keep it on a surface that can't burn, with a way to pull the plug.

1. USB unplugged, rocker off. Connect the pack. Rocker on. The status must show the pack's voltage within 0.1 V of the meter.
2. Build with `-DBENCH_CHARGE=1 -DBENCH_AMPS=0` and load it.
3. Plain 5 V charger first. Orange light. The thermistor reads 55 to 65 % at room temperature (it only works while something is plugged in). The battery current is positive and small, the input stays **at or below 500 mA**, and may settle as low as 430.
4. USB-C charger. `source: 20000 mV ...`. Battery current climbs to about **2000 mA**, never above 2200. Check with the meter that the pack's voltage agrees within 1 %.
5. Unplug and plug in again five times. Each time the log must show `plugged in` first and `source:` after it, and the charging current must climb again.
6. Rocker off while charging: charging stops within a second and the light blinks blue. Rocker on: it carries on.
7. After 15 minutes at 2 A: U3 and L1 below 80 C. The pack below 40 C.
8. The first charge goes to **16.64 V**, later ones to 16.40 V. It must stop by itself and go green. **If the pack passes 16.75 V, unplug.**

## 6. Amplifiers, into resistors

Pack unplugged. Keep charging off for these steps: `-DBENCH_CHARGE=0`. Power from the bench supply again (15.0 V, **limit 1 A**), USB unplugged. Dummy loads on all three outputs.

1. **Only the front amplifier first:** `-DBENCH_AMPS=1` is the front pair alone, `2` the woofer alone, `3` both. Start with 1.
2. Button on. After about a second: `output: speakers`, and no `amp` line. Each output: less than 30 mV DC across the resistor.
3. Now `2`. **This is the step that can destroy U11.** The firmware reads the parallel mode back before it lets the chip start. If the log says `amp 1: output mode did not hold`, stop. Watch the supply: more than 0.3 A without sound means off, at once.
4. Then `3`. Play a 1 kHz tone from a phone into the aux input, at the start-up volume. The front outputs carry it, the woofer output almost nothing. At 60 Hz it is the other way round.
5. Turn up slowly with the supply limit at 4 A. Limits with a sine wave: front no more than **7.2 V RMS**, woofer no more than **8 V RMS**, at any volume and frequency.
6. After 5 minutes loud: U10, U11 and the six coils below 90 C.
7. Lower the supply slowly from 15 V. Below 13.2 V the loudest level falls. Below 12.0 V for 5 s, or 11.2 V at once, the speaker goes off.

## 7. Headphones

1. With nothing in the headphone sockets, the relays stay off.
2. Plug in a 6.35 mm plug with 300 ohm resistors, not headphones. The loudspeakers go quiet, about half a second later the relay clicks. DC on the sleeve-to-tip and sleeve-to-ring: below 5 mV.
3. Power button off and on with an oscilloscope on the socket: no jump above 50 mV.
4. Full volume, full-scale 1 kHz: about 2 V RMS at 6.35 mm. At 3.5 mm 4 dB less, about 1.3 V.
5. Then real headphones, starting with cheap ones.

## 8. USB sound, then loudspeakers

Load the normal version now: `-DBENCH_CHARGE=1 -DBENCH_AMPS=3`. Connect the pack, not the bench supply.

1. Plug into a computer. It finds "Desk speaker" without a driver. Play for 30 minutes and listen for clicks. The computer's volume and mute work.
2. Status line `sound calculation`: below 60 %.
3. Connect the front pair, then the woofer. Start-up volume. Listen for buzz or scraping in the woofer at 45 to 100 Hz.
4. Play music for an hour from the battery. `battery ... mA` must stay above -5500.
5. The same with a plain 5 V charger plugged in, playing loud. See whether `battery ... mA` goes negative. The data sheet suggests that it does not, so the firmware can't see an overload of the battery in that case, only its voltage. Check the real current with a clamp meter: below 6 A.

## Readings to send back

Sleep current, input current at 5 V, charge current and stop voltage, 4.4 mm socket's level, knob steps, front and woofer level for the same input (to set `WOOFER_GAIN_DB`), highest temperatures, `sound calculation`.

## Loading over USB, without any debugger

ST's own loader is built into the MCU and works on its USB pins (AN2606, section 57). It loads a program, but shows no log, so this list can't be followed with it alone. Use it to update a tested board, or to rescue one whose firmware hangs.

1. Battery and bench supply disconnected, everything unplugged, no debugger on the cable.
2. TC2050 cable on J4. At its free end, join pin 7 (BOOT0) to pin 1 (+3V3) with a jumper wire. Pins 3 and 5 between them are ground: don't touch them.
3. Plug USB into the computer. It should find a new ST DFU device. Load `speaker.elf` with STM32CubeProgrammer, connection USB.
4. Unplug, take the jumper off, plug in again.

The radio (ESP32) has no plug of its own. The MCU can hold it in its loader and pass the data through, but that part of the firmware isn't written yet.
