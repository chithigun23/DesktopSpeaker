# Speaker firmware for the STM32H503

First version, 0.1. It charges the battery, switches the speaker on and off, and plays sound from USB and the aux input through the loudspeakers or headphones. **It has never run on a board**, because none has been made yet. The logic and the sound path are tested on the PC, against pretend chips.

First power-up: [first-power-up-v1.0.md](../../ai-files/reports/first-power-up-v1.0.md).

## How it behaves

| | |
|---|---|
| Power button | on or off |
| Knob | volume, 1 dB a click. Separate for loudspeakers and headphones. Press: mute |
| Sound source | USB when the computer plays, else the aux input when something is plugged in |
| Headphone plug in | loudspeakers off, headphones on. 3.5 mm is 4 dB quieter at most than 6.35 mm |
| Off and unplugged | asleep after 5 s |
| On battery, silent for 15 minutes | off |

| Light | Meaning |
|---|---|
| green | on, or charged |
| blue | on, headphones |
| green, blinking | muted |
| orange | charging |
| blue, blinking | plugged in, but the battery switch is off |
| red for a few seconds | not enough battery |
| red, blinking | fault: charger, crystal or amplifier |

## Limits that protect hardware

All numbers are in `src/config.h`, with the reason beside each.

- **USB input:** 0.5 A until the source has agreed to more, then 95 % of what it agreed, 3 A at most. Back to 0.5 A the moment it is unplugged.
- **Battery:** charges at 2 A to 16.4 V (4.10 V per cell). The first charge and one in 21 go to 16.64 V, so the pack can balance its cells. Off at 12.0 V for 5 s, or 11.2 V at once.
- **Battery current:** the charger chip carries 6 A RMS. The sound path keeps average power below 5.2 A, and turns down further if the measured current passes 5.5 A.
- **Woofer amplifier:** never leaves deep sleep unless its parallel mode reads back right.
- **Loudspeakers:** voltage, cone travel and average power each have a limiter.

## Saving battery

- **Off and unplugged:** Standby, the chip's deepest sleep, with the watchdog stopped. About 4 uA for the chip and 65 uA for the whole board, calculated.
- **Unused pins:** analog, without a pull, so a floating pin draws nothing. The list is `unused` in `src/pins.c`. A pin that gets a job must leave the list; `pins_test` checks that. ST's data sheet says most pins start that way, but B3 and B4 start as debug pins, B4 with its pull-up on. This helps while the speaker is on. In Standby the pins are off anyway.
- **On:** the core sleeps between jobs, and unused parts of the chip have no clock.

Left out until a board can be measured. The numbers are from ST's data sheet at 240 MHz, on the 3.3 V supply:

| Idea | Saves at most | When it helps | Why not yet |
|---|---|---|---|
| Core at 150 MHz instead of 240 | 13 mA | speaker on | the sound calculation needs its time measured first |
| Flash clock off while the core sleeps | 1.9 mA | speaker on | could disturb waking up |
| USB clock off while unplugged | 0.6 mA | speaker on, on battery | could disturb plugging in again |
| Second audio clock (PLL2) off without sound | under 1 mA | off but plugged in | no battery saved |
| Sound buses and DMA clocks off without sound | 0.9 mA | off but plugged in | no battery saved |

All of these together are about 0.06 W. The amplifiers and the 5 V supply probably use far more, so measure those first. Shortening the 15 minutes of silence before switching off may well save the most.

## Build

GNU Arm compiler (ST's 14.3 works), CMake and Ninja. Set the compiler's folder once:

```powershell
$env:ARM_GCC = (Resolve-Path 'C:\ST\STM32CubeIDE_*\STM32CubeIDE\plugins\*gnu-tools-for-stm32.14*win32_*\tools\bin').Path
```

```powershell
cmake -S firmware/stm32 -B firmware/stm32/build -G Ninja -DCMAKE_TOOLCHAIN_FILE=arm.cmake
```

```powershell
cmake --build firmware/stm32/build
```

For the first power-up add `-DBENCH_CHARGE=0` (no charging) and `-DBENCH_AMPS=0` (no amplifiers; 1 front only, 2 woofer only, 3 both) to the second line. The normal version is `-DBENCH_CHARGE=1 -DBENCH_AMPS=3`. CMake remembers the last choice.

## Load, and see the log

With an ST-LINK/V2 on the TC2050 pads (wiring: first power-up list):

```powershell
probe-rs run --chip STM32H503RB --connect-under-reset firmware/stm32/build/speaker.elf
```

The status is printed every 5 s while the debugger is connected. The speaker does not go to sleep until the battery switch has been off once after debugging.

## Tests on the PC

```powershell
cmake -S firmware/stm32/tests -B firmware/stm32/build-tests -G Ninja -DCMAKE_C_COMPILER=gcc
```

```powershell
cmake --build firmware/stm32/build-tests
```

```powershell
firmware/stm32/build-tests/speaker_tests.exe
```

```powershell
firmware/stm32/build-tests/pins_test.exe
```

The first takes about 2 minutes. The second checks that every pin of the chip is either used or set to analog.

`tests/test.c` is a pretend board: charger, amplifiers, USB-C chip and pins. It checks the hardware rules on every simulated millisecond. It knows only what the data sheets say.

## Files

| File | What |
|---|---|
| `app.c` | what the speaker does: power, charging, outputs, protection |
| `charger.c`, `pd.c`, `amp.c` | one chip each |
| `dsp.c` | crossover, limiters, volume, audio clock trim |
| `pins.c` | what each pin does at rest, and the list of unused pins |
| `board.c`, `audio_hw.c`, `usb.c` | the rest of the MCU |
| `third_party` | ST and ARM headers (Apache-2.0), TinyUSB 0.21 (MIT), unchanged |

## Not done yet

- **Bluetooth.** The radio is held off. It needs its own firmware, and a way to load it through USB.
- **Updating over USB.** For now the debugger is needed.
- **The 4.4 mm socket** stays off until its switch has been measured (`BAL_DET_PLUGGED`). Its loudest level is 9 dB below that of the 6.35 mm socket (`HP_BAL_LIMIT_DB`), calculated for 32 ohm headphones. For 300 ohm ones alone, such as the HD 660S2, it could go up to 0.
- **USB numbers** are test numbers (0x1209/0x0001), for private use only.
- **Sound tuning.** Woofer level and equaliser need a measurement of the finished speaker.
