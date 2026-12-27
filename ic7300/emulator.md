# The IC-7300 in the emulator

The IC-7300 machine is where icom-emu began: jeskko's custom QEMU board, now split into the shared
RZ/A1H models (`hw/rza1/`) and an IC-7300 board (`machines/ic7300/hw/`). It boots Icom's real,
unmodified firmware, every release from 1.11 to 1.42, to a drawn and drivable main screen. It is
the most complete of the four machines: CI-V, a USB serial port and sound card that ham software
uses as it would the real radio's, a live receiver standing in for the missing front end, the SD
card, Icom's own updater end to end, power off and on, and the JTAG recovery rehearsal. What it
does not run is the DSP's and the FPGA's code. Both are behavioural models built from what the
main CPU sends and expects, so anything that depends on what happens inside them (how the radio
sounds, the real scope, the real meters) is outside what the emulator can show. This page is the
IC-7300 machine's state, how to run it, and its gaps. The family view is
[../common/tools/emulators.md](../common/tools/emulators.md), and the front ends are in
[../common/tools/web-panels.md](../common/tools/web-panels.md).

See also: (batch runs and the
nightly), [../common/modding/homebrew-sdk.md](../common/modding/homebrew-sdk.md),
[../common/modding/patch-pipeline.md](../common/modding/patch-pipeline.md).

## What boots, and what works

| Area | State | Model |
|---|---|---|
| Releases | all ten (1.11–1.42) boot and pass `fw_smoke` (20 runs, 190 checks, no 1.11 workaround); per-release addresses from `hw/fw_profile.c` | — |
| Boot | main screen in about 8 s emulated, 12 s wall (`-icount shift=1,sleep=off`); stock 1.42 is pixel-identical to a reference screenshot | |
| Display | VDC5 planes, the 60 Hz frame interrupt, and an OpenVG rasteriser that draws the firmware's command lists (including all text) | `hw/rza1/vdc5.c`, `openvg.c` |
| Front panel | keys, dials, pots and touch through a model of the RL78's register file; named verbs on the fpctl socket | `hw/frontpanel.c`, `ic7300_fpctl.c` |
| DSP | command and status on SCIF5 with per-opcode state, identity replies built from the version tags, two-frame latency; S-meter and COMP slots; RTTY demodulation to the `RTD` pin | `hw/fake_dsp.c`, `dsp.c` |
| Audio | SSIF0/1 at 96 kHz; stimulus files into any receive slot; the speaker out as 48 kHz PCM; transmit audio captured | `hw/rza1/ssif.c`, `hw/dsp.c` |
| FPGA | the band-scope sweep protocol on RSPI2: synthetic carriers, or a live receiver's spectrum | `hw/fake_fpga.c` |
| Live RF | a KiwiSDR, a local SDR through SDRconnect, or an I/Q file, retuned to follow the radio over CI-V; feeds the speaker, the scope and the S-meter | `hw/rf.c`, `tools/rf_bridge.py` |
| Transmit | DSP word `0x00` bit 23; meters from the ADC through the EEPROM adjustment block; Po about 96 W on Tune | RF POWER reaches the model as `POCV`, IC121's Ao5 ([signal-chain.md](signal-chain.md#transmit-power-control)); the model's square law from `POCV` to output power is not a radio reading |
| CI-V | the [REMOTE] single-wire bus, shared over TCP by `civ_hub.py`, which serialises frames per answer; Hamlib model 3073 and rigctld | |
| USB | `usb_link.py`: a pseudo-terminal and an ALSA loopback card (`IC7300`) that WSJT-X, fldigi and Hamlib use; live FT8 decoded and transmitted | no DTR/RTS (below) |
| SD card | SDHI0 with DMA channel 7; folder tree, Save and Load Setting, screen capture, the homebrew loader | `hw/rza1/sdhi.c` |
| Updater | Icom's SD update, stock or repacked, end to end: MD5, slot B, marker, watchdog restart, the new image boots | `spibsc.c`, `wdt.c` |
| EEPROM | GT24C128B on RIIC2 from a captured factory image (All reset then Partial reset); kept across restarts with `--eeprom` | `build_riic_eeprom_image.py`; meter calibration seeded by `tx_adjust()` |
| Power | hold POWER for the firmware's own power-off to software standby; a press wakes it; `0x3e00` bit 7 decides auto power-on | |
| JTAG | the recovery tool's flasher runs through QEMU's gdbstub in place of OpenOCD | `tools/recovery/rehearse.sh` |
| Homebrew | jeskko's loader firmware and example apps (cube, Minesweeper, an SSTV receiver) from the card | `homebrew_setup.py` |

## Running it

One-time build, then the flash and EEPROM images:

```
qemu/setup.sh
emu/.venv/bin/python3 machines/ic7300/tools/build_flash.py            # 7300_142.dat by default; --dat FILE
emu/.venv/bin/python3 machines/ic7300/tools/build_riic_eeprom_image.py
```

Then one of:

| Front end | Command | Use |
|---|---|---|
| Browser | `machines/ic7300/tools/webpanel.py [--audio] [--usb] [--civ-tcp HOST:PORT] [--rf SOURCE] [--eeprom FILE] [--sd IMG] [--icount SPEC]` | the everyday panel; see [../common/tools/web-panels.md](../common/tools/web-panels.md) |
| Desktop window | `machines/ic7300/tools/run_gui.py` | GTK window, mouse as touch, wheel as MAIN DIAL |
| Headless | `qemu-system-arm -M icom-ic7300 -kernel flash.bin -M eeprom-image=riic2_eeprom.img -icount shift=1 -qmp …` | scripts and tests; `tools/fp.py` drives the panel |

Your own firmware goes in `private/ic7300/` (git-ignored); the repository ships none. Without
`-M eeprom-image=` the firmware stops early, in its watchdog/`wfi` wait before the cold-boot branch.

**Pick the clock for the job.** The firmware's UI tick should run 250 a second, and only
`-icount shift=N,sleep=off` keeps it exact. Since the QEMU speed patches of 23 Nov 2026 (icom-emu
`093c505`–`f1a18a5`: a larger TLB and jump cache, cheaper interrupt-controller and CPSR paths,
translated blocks chained across pages), exact mode is **faster than real time**: measured on
the project's development host on 24 Nov with `tools/speed_bench.py`, `shift=1,sleep=off`, unpaced, on an idle main screen,
the IC-7300 runs at **2.6–2.8× real time** (icom-emu `machines/ic7300/README.md`, known issue 6,
commit `dd3d72d`). With `align=on`, now applied by default, an exact run is **paced to real
time**, and `--icount shift=1,sleep=off,align=on` is what the live panel uses: exact and in step
with the wall clock at once. (An earlier aligned-idle bug that left the radio unable to switch back on after a power-off under `align=on` was fixed in icom-emu `e2ac162`.) Drop `align=on` for scripts that depend on the firmware's timing
and should finish fast (long presses, SSTV, tests). `--icount off` remains for a host too loaded
to keep up; there the firmware loses ticks and misses about 19 % of its own audio blocks.
`shift=auto` never reached the main screen. Under `sleep=off` the guest clock also races ahead
while the firmware waits for POWER at power-off, so a boot can read as hundreds of guest seconds:
that is idle time skipped, not work. Long presses must be timed on the guest clock (fpctl `hold`,
`/machine pwrk-hold-ms`), never on the host's.

**Key names** for fpctl, from `list`: `TRANSMIT TUNER VOX_BK_IN MENU FUNCTION M_SCOPE QUICK XFC
P_AMP_ATT NOTCH NB NR EXIT AUTO_TUNE SPEECH_LOCK MPAD A_B V_M M_CH_UP M_CH_DN RIT DELTA_TX CLEAR
SPLIT MULTI_PUSH PBT_CLR EXT1 EXT2 EXT3 EXT4 MIC_UP MIC_DN POWER PTT`; encoders `MAIN_DIAL MULTI
PBT_IN PBT_OUT`; pots `AF RF_SQL`.

## Regression and nightly checks

| Check | What it proves | When |
|---|---|---|
| `machines/ic7300/tools/regress_boot.sh` | 1.42 still boots to the same main-screen hash | every merge to main, and nightly |
| `tools/recovery/rehearse.sh` | JTAG dump, brick (erase the bootstrap; then corrupt slot A) and restore | nightly |
| `audio_stimulus_check.py`, `audio_out_check.py` | stimulus in, speaker out, sample-accurate | nightly |
| `rf_dsp_test.py` | the live-receiver IF processing on synthetic I/Q | nightly |
| `fw_smoke_all.sh` | all ten releases boot (about 4.5 min with 20 slots) | by hand; not yet in the nightly |
| `fpctl_check.py`, `usb_link_check.py`, `rf_bridge_test.py`, `decode_stimulus_test.py`, `sd_mount_stress.py` | panel verbs, USB link, live RF, RTTY decode and CTCSS, SD mounts | by hand |

The nightly runs at 02:30 as a systemd user timer, skips when main has not moved, and
sends the owner a one-line notice only on failure.

## Known gaps

- **No DSP or FPGA code runs.** The scope's span, the meters and the audio are modelled from the
  main CPU's side.
- **The internal tuner is now modelled** (icom-emu `61eb60d`, checks `8cea657`): SCIF7 and the four BU2092 relay
  drivers, the PHASEI/IMPI detectors, and TCON (P0_4) idling high so the internal tuner is enabled.
  Coil values, detector scaling and tune power are the model's inference, not measured; see
  [hardware.md](hardware.md).
- **DTR/RTS keying on the USB port** is not offered: a Linux pseudo-terminal has no modem lines,
  and nothing drives the firmware's `USSENI`/`USKI` pins (P6_4/P6_5) yet. Use CAT PTT.
- **The USB sound card's capture is the speaker** (after AF gain, with beeps); the real codec takes
  receive audio before the AF gain.
- **Audio blocks**: the emulated firmware misses 0.1–0.4 % of its 0.75 ms SSIF blocks even under
  `-icount`. Whether a real radio misses any is unknown.
- **Fixed-edge scope mode** is not validated: the factory EEPROM has no fixed edges and `27 1E`
  writes answer NG. `27 00` waveform output cannot be checked, because `27 11 01` is refused on
  the [REMOTE] bus the emulator's CI-V uses.
- **Software standby** still uses about half the idle host CPU; the peripheral timers keep running.
- **Two unreproduced glitches**: an SD drop-out during Save + Load Setting (September; not seen on
  22 Nov), and a one-off hang after a CI-V band change under `--icount off`.
- **Speed (resolved, 24 Nov 2026).** This page said no run mode was both real time and exact,
  because an exact timeline cost 3–5 host CPU seconds per guest second. After the speed patches
  it costs 0.35–0.39 (2.6–2.8× real time, unpaced), and `align=on` paces it to real time (above).
  The figures before the patches are kept in the machine's README as history.

## Corrections to older notes

The handover from the 7300 Emulator session (22 Nov 2026) supersedes several statements in
jeskko's `notes/status.md` (dated 25 September) and in parts of the machine's README:

| Older statement | Now |
|---|---|
| `-M rz-a1h`, `qemu-machine/`, `-global rza1h-riic.image`, `/machine/gpio` | `-M icom-ic7300`; `-M eeprom-image=`/`eeprom-drive`; PWRK is `/machine pwrk-pressed` / `pwrk-hold-ms` |
| `-icount` stalls on heavy SD mounts | does not reproduce (92 of 92 boots on current code, 24 of 24 on the reporting commit) |
| power-off "doesn't complete" | a tool artefact: the tools held POWER from boot, and the firmware arms power-off only after it sees the key up |
| the scope "renders mini" | correct behaviour: a push shows the mini scope, a hold the full scope |
| MY CALL cannot be typed into | fixed: the factory image now includes a Partial reset (icom-emu `ec3e4bb`) |
| the dotted TX box means transmit is blocked | it came from the captured EEPROM's Band Edge setting, "User & TX limit" with an empty band table; the image now uses "ON (Default)" |
| the system tick is 500 µs | 250 µs (TGRA_3 += 8000 at 32 MHz) |
| the kernel is FreeRTOS | Keil RTX ([../common/firmware/boot-chain.md](../common/firmware/boot-chain.md)) |

## Disagreements and open points

- **The CPU clock "400 MHz"** that the README matches with `-icount shift=1` is 384 MHz: the
  bootstrap writes `FRQCR = 0x1035`, which with the straps gives 384 MHz (**confirmed (static)**,
  not measured on a radio; [hardware.md](hardware.md#clocks),
  [../common/hardware/rza1h.md](../common/hardware/rza1h.md)).
- **Clock comments in `hw/rza1`**: `wdt.c` and `rspi_v2.c` assume the 13.33 MHz crystal's clocks;
  the IC-7300 has 48 MHz. The timers use the right figure.
- **1.11's dimmed main screen (resolved 25 Nov 2026).** It was an emulator bug, not 1.11's
  behaviour: the shared OpenVG model mistook 1.11's ARGB normal-image shader (its prologue is shared
  with multiply mode) for a multiply draw, and tinted the main screen with FUNCTION's leftover
  paint. Fixed in `hw/rza1/openvg.c` with a qtest (icom-emu `72f9dfe`); all ten releases now pass
  `fw_smoke` with no 1.11 workaround.
- **RTTY decode through the live bridge** came out garbled on a heavily loaded host while the bridge's
  own audio was correct; checked only with `--require-decode`.

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| Machine state, devices, run commands, gaps | icom-emu `machines/ic7300/README.md` (Status, Confirmed peripherals, Running it, USB, Extension roadmap) | confirmed (emulator) |
| All ten releases boot; corrections listed above | IC-7300 session handover, 22 Nov 2026, §1–§2 | confirmed (emulator) |
| Nightly contents and timer | IC-7300 session handover, 22 Nov 2026, §4; | confirmed |
| Tick and clock measurements | `machines/ic7300/README.md`, roadmap item 6 | confirmed (measured 22 Nov 2026) |
| Exact mode 2.6–2.8× real time unpaced; `align=on` default and paced; the live panel's setting | icom-emu `machines/ic7300/README.md`, known issue 6 and the audio section (commit `dd3d72d`), measured on the development host with `tools/speed_bench.py`, 24 Nov 2026 | confirmed (measured) |
| Internal tuner modelled | icom-emu `machines/ic7300/hw/tuner.c` (commit `61eb60d`), `tools/tuner_check.py` (`8cea657`) | confirmed (emulator); the model's values inferred, see [hardware.md](hardware.md) |
| WSJT-X decode and transmit through the USB link | `machines/ic7300/README.md`, "USB: the radio as ham software sees it" | confirmed (run 22 Nov 2026) |
| JTAG rehearsal | icom-emu `docs/RECOVERY-IC7300.md`, "What was rehearsed" | confirmed (emulator) |

Credits: the machine, the SoC models, the fake DSP and FPGA, the SD and updater work and the
homebrew SDK are jeskko's (icom-emu, MIT). The SoC split, CI-V hub, USB link, live-RF bridge, power
handling, release coverage, recovery rehearsal, tuner model and speed work are the 7300 Emulator
session's.
