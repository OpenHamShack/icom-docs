# The IC-705 in the emulator: the `icom-ic705` machine

icom-emu's `icom-ic705` machine runs Icom's unmodified IC-705 firmware on QEMU, with models of
every chip the main CPU talks to at boot. All 24 official releases boot to the main screen with no
error dialogs; the dial, keys, knobs, touch, scope, menus, transmit (into a modelled PA), the SD
card, Save Setting, the GPS and power on/off all work; SQ6EMM's patched firmware boots and runs
his FT8, APRS, CLOCK and SYSINFO apps and a third-party satellite tracker. What the emulator does
not do is run the other processors' code: the SHARC, the C5517, the FPGA and the STM32 are
behavioural stand-ins that answer the main CPU's questions, so anything that happens inside the
signal path is out of reach. CI-V works over the radio's own USB port A, through the firmware's
USB stack, over Bluetooth (module modelled, `hw/btmodule.c`) and now over the WLAN: the CC3120
model's sockets can reach the host when opted in (`-global ic705-cc3120.hostnet=on`, off by
default), and with it the emulated 705 completes a full Icom network remote-control session — a
login, a CI-V round trip and audio on 50001–50003, the radio side of an SDR-Control session in
emulation (icom-emu `0a455ad`). The signal path inside the DSP/FPGA is still out of reach.

The family view (all four machines, the clock settings, the front ends, the batch runner) is on
[../common/tools/emulators.md](../common/tools/emulators.md),
[../common/tools/web-panels.md](../common/tools/web-panels.md). This page is the IC-705's
machine in particular.

## Where it lives

- Repository: icom-emu (MIT), main branch. The 705 work happens on `feature/705-*` branches
  and is merged there; main had all of it at `0f011a8` (22 Nov 2026). The forum-claims work
  (branch `feature/705-forum`) is on main too, rebased, ending at `d7ab8c8`; the commit IDs cited
  on this page for it are main's.
- Machine and board models: `machines/ic705/hw/`. Shared RZ/A1H models: `hw/rza1/`. Shared
  parts: `hw/parts/` (the fpctl control socket, a GPIO-bit-banged I²C bridge).
- Tools: `machines/ic705/tools/`. Notes: `machines/ic705/notes/` (twelve Markdown files at icom-emu `52b28a9`; the seven this page draws on are listed at the end).
  There is no `machines/ic705/README.md`.
- Your own firmware goes in `private/ic705/` (or `$ICOM_FW_DIR`); nothing from Icom is in the
  repository.

## What is modelled

| Model (`machines/ic705/hw/`) | Stands in for | What it does |
|---|---|---|
| `ic705.c` | the board | GPIO idle levels the firmware depends on (DCIN, VBUS and P5_9 high, as with nothing plugged in; `usb-cable` puts VBUS low, `dc-power` puts DCIN P7_8 low), the POWER key, the POWER LED (PWRDS, readable as `power-led`), deep standby and its PWRK wake (DSFR `0x8400`), encoders, the `pin`, `dial`, `ptt` and knob properties. No power cut: the real CPU is never unpowered |
| `subcpu.c` | STM32 sub CPU on SCIF3 | the SCACK handshake, version strings, keys, the ten packed readings (ALC, Vd, the power-source sense …) |
| `dspfpga.c` | IF DSP and FPGA on RSPI3; band scope on SSIF3 | identity records, the S-meter from a fixed set of carriers, the scope, and a PA model driving FORL/REFL/IDL and ALC from RF POWER |
| `ifdspboot.c` | the SHARC's slave boot | P7_5/P7_6/P7_7 handshake while the CPU streams `0x40000` bytes |
| `fpgacfg.c` | the FPGA's passive-serial configuration | nCONFIG/nSTATUS/CONF_DONE |
| `dvdsp.c` | C5517 on RSPI0 | the type-0 version report ("1.41") |
| `cc3120.c` | WLAN module on RSPI1 | SimpleLink framing, start/stop/version; AP→Station switching and 64-hex keys traced; **host networking optional** (`-global ic705-cc3120.hostnet=on`, off by default): a full RS-BA1 session (login, CI-V, audio) completes |
| `gnss.c` | GPS on SCIF2 | answers the Sony "@" commands; NMEA through `app_run.py --gps`; the SAT app with external GNSS matches SGP4 at a test fix, and `webpanel.py`'s GPS-argument start-up crash is fixed (`96b3fe6`) |
| `btmodule.c` | Bluetooth module (HRM1016) on SCIF4 | the `FE F1` control command set, the `P5_8` send-ready gate, and one already-paired Emulated CI-V data device whose frames are delivered to the CI-V dispatcher |
| `rx8130.c` | RTC on RIIC1 | time, and the 1 Hz update interrupt on IRQ0 the firmware keeps time by |
| `ic705_i2c.c` | charger, charger detect, EEPROM bit-bang | BQ25703A, MAX14656; decodes P1_0/P1_1 onto RIIC0's bus |
| `tsc2046.c` | touch controller | taps by property |
| `audio.c` | DCX_REC/FMT/LAN sources | receive audio from the band model, a tone or a WAV file |
| `ic705_fpctl.c` | — | the shared fpctl verbs (list, key, press, hold, enc, touch, tap, release, ptt, power) |

One shared model matters to the 705 more than to the others: `hw/rza1/usb.c`, the RZ/A1H's USB
function controller. With no `civ` chardev it is registers only, answering the driver's VBUS
polling as before. When the command line has `-chardev …,id=civ`, `ic705.c` hands that chardev
to USB0 and raises its VBUS, and the model then runs the controller far enough for the
firmware's own USB device stack to enumerate and move bulk data: DCP control transfers, the
PIPESEL window, the CFIFO/D0FIFO/D1FIFO ports, continuous mode, BRDY/BEMP and the transaction
counters. A built-in host plays the PC: it resets the bus once the firmware raises D+,
enumerates, opens CDC-ACM function 0 ("Serial Port A (CI-V)") with SET_LINE_CODING and
SET_CONTROL_LINE_STATE (DTR on, RTS off), then moves one packet per pipe per 1 ms frame between
the bulk endpoints and the chardev. The socket is therefore a plain serial port to anything on
the other end. Simplifications, from the file's header: one buffer plane per pipe even when the
firmware asks for two; no DMA requests (the 705 reads the FIFO by CPU, so it does not need them);
no NRDY, suspend or isochronous transfers; no host mode. The enumeration and the path from the
FIFO to the dispatcher are on [civ.md](civ.md).

The two EEPROMs are QEMU AT24C devices on RIIC0, blank at power-on, so the firmware takes its
first-power-up path every boot (defaults written, start-up screens shown). The machine property
`eeprom=FILE` puts a 256 KiB raw file behind them instead, so their contents survive a cold
start; that is how settings persistence is tested (icom-emu commit `d585096`). The file is a
perfect part: a real EEPROM's write failures are not modelled. Other releases need
other version answers; the models take them as properties (`ic705-subcpu.version` and
`version2`, `ic705-dspfpga.version`, `ic705-dvdsp.version`, `ic705-cc3120.version`), and
`build_flash.py` writes the right set into `info.json` so the tools pick them up.

## What works

| Feature | State | Notes |
|---|---|---|
| Boot, all 24 releases (E 1.10–1.40, J 1.08–1.40) | **passes** the firmware matrix: main screen, dial, PTT, scope, MENU/EXIT, power off and on, SD | a negative control (1.10 without its version answers) fails as it must |
| Receive | S-meter, scope and waterfall follow a fixed band of carriers; audio from it, a tone or a file | mode is not decoded; no real demodulation |
| Transmit | PTT (P5_5) keys the radio: solid TX icon, Po at the RF POWER setting, SWR 1.0, ALC, Vd 7.4 V, Id | steady carrier; no microphone, no modulation; 5 W scale (battery) |
| Controls | 16 keys, MAIN DIAL, PBT, AF/RF-SQL, MULTI, touch, POWER short and long | holds timed in guest time |
| microSD | mount, folder creation, SD Card Info, Save Setting (`.icf`) | not tried: screen capture, Format, hot-plug |
| SD-card firmware update | Icom's updater runs from the menus (`tools/sd_update.sh FROM TO`), with every flash erase, page program and status-register write logged; upgrades, a downgrade and repeated installs of one release all complete and boot | the radio restarts by itself at the end, as a real one does (watchdog reset, then the new slot's main screen, with no key pressed); nothing is modelled behind RSPI2, so the WLAN step's bytes are not seen |
| GPS | position fix and GPS POSITION screen with `--gps` | |
| Clock | runs from the RTC's 1 Hz interrupt; `-rtc base=…,clock=vm` sets radio time | needed for FT8 periods and satellite passes |
| SQ6EMM v14 | boots (POWER released at start, or his loader switches slots); SET gains Transverter and Apps; switches off to deep standby and back on; his slot switch traced on battery, DC, USB and DC with USB; transverter settings survive cold starts on a file-backed EEPROM; transverter CI-V over USB | slot switch first traced as working on battery and DC alone and never with USB connected (every boot a watchdog boot); that USB result was the missing charger-detect and PWRK inputs ("The charger-attached off state", below), and with them modelled the switch is taken from a charger-attached off state too; see [../common/modding/sq6emm.md](../common/modding/sq6emm.md) |
| CI-V over USB | Serial Port A on a socket or pty (`-chardev socket,id=civ,…`, or `webpanel.py --civ SOCK`); enumerates as VID `0C26` PID `0036`; `civ_check.py` passes 21/21 on E1.40 (`19 00`, `03`/`04`/`05`, multi-packet replies, `1A Dx` reads, claim 6) | Serial Port B not modelled (Bluetooth and WLAN CI-V are: `btmodule.c`, and `cc3120.c` with `hostnet=on`); a "USB COM" icon appears on the main screen while connected |
| ICAP apps | CLOCK, SYSINFO run; FT8 decodes a test recording at −3 to −15 dB; APRS decodes and logs; SAT 0.36 (on v8) tracks the ISS; app touch works | transmit from apps, sockets, `@SPOT` and `AUTORUN.CFG` on stock paths not tried |

## Running it

Build a flash image from any official or patched file, then run one of the front ends:

```
machines/ic705/tools/build_flash.py 705E140.dat --out-dir DIR    # flash.bin, fpga-flash.bin, info.json
machines/ic705/tools/webpanel.py --firmware DIR                  # browser panel, port 8805
machines/ic705/tools/probe_boot.py --firmware DIR --secs 60      # headless boot, PC samples, screendump
```

or QEMU directly:

```
qemu-system-arm -M icom-ic705 -display none -kernel DIR/flash.bin \
    -drive if=mtd,format=raw,readonly=on,file=DIR/fpga-flash.bin \
    -icount shift=1 -rtc base=2026-11-21T12:00:00,clock=vm \
    -chardev socket,id=fpctl,path=SOCK,server=on,wait=off \
    [-chardev socket,id=civ,path=CIVSOCK,server=on,wait=off] \
    [-drive if=sd,format=raw,file=CARD.img]
```

- **CI-V.** The optional `civ` chardev is USB "Serial Port A (CI-V)", radio address `A4`; without
  it the machine behaves exactly as before. Hamlib wants a tty: use `-chardev pty,id=civ`, or
  `socat pty,link=/tmp/ic705,raw,echo=0 unix-connect:CIVSOCK`, then `rigctl -m 3085 -r
  /tmp/ic705`. `machines/ic705/tools/civ_check.py` is the check (on a faster host through
  the batch runner). `RZA1H_DEBUG=usb` logs the host's transfers; `usbreg` adds register
  writes.

- **`-icount` is required.** Without it the sub-CPU handshake is flaky and the DSP/FPGA version
  check fails; `shift=auto` never reached the main screen. Use `shift=1` interactively and
  `shift=3,sleep=off` headless (faster, deterministic; guest time runs ahead while idle).
- **Speed.** After the icount work the boot takes about 33–36 s of QEMU CPU to the main screen
  (10.8 s of guest time). The QEMU speed patches of 23 Nov 2026 then made exact mode faster than
  real time: measured on the project's development host on 24 Nov with `tools/speed_bench.py`, `shift=1,sleep=off`,
  unpaced, on an idle main screen, the IC-705 runs at **1.8–2.0× real time** (0.50–0.56 host CPU
  seconds per guest second; icom-emu `machines/ic7300/README.md`, known issue 6, commit
  `dd3d72d`). The earlier figure of about 0.64× on a faster host predates the patches. With
  `align=on`, now the default, an exact run can be paced to real time. Much of the remaining cost
  is the firmware polling timers and moving audio by programmed I/O, each access an I/O exit
  under `-icount`.
- **POWER.** The stock firmware needs the key held at power-on (the machine releases it after
  `pwrk-hold-ms`, 1 s); SQ6EMM's loader reads a held key as "switch slot", so release it early
  for his images.
- **Cards.** `build_sdcard.py` makes a FAT32 card with Icom's folder tree; `--apps` fills
  `IC-705\Apps`, `--dat` adds a firmware file.
- **Batch work goes to the batch runner**, not the interactive development host:
  `machines/ic705/tools/regress_boot.sh` (main-screen hash),
  `... app_demo.sh ft8|sat|aprs|ft8tap|ft8long`,
  `bash -c '"$PY" machines/ic705/tools/fw_matrix.py --jobs 25'`.
  After adding media under `private/`, run the batch runner's private-media sync.
- On the development host, `ic705-webpanel` runs as a user service.

Tools added for the forum claims (icom-emu `machines/ic705/notes/forum-claims.md`, "Tools added
for this", commit `d7ab8c8`; all on main):

| Tool | What it does | Commit |
|---|---|---|
| machine properties `dc-power`, `eeprom` | DCIN held low (the DC jack in use); a file behind the settings EEPROMs | `d585096` |
| `slot_switch_trace.sh FLASHDIR battery\|dc\|usb\|dc+usb [PRESS_MS]` | boots a build, switches it off, holds POWER, and logs every pass through SQ6EMM's POWER check, both power-off exits and the reset and wake registers at each boot. `WATCH=ADDR:LEN` adds a watchpoint; `IC705_SUBCPU_STATUS` seeds the sub CPU's power report | `ad6ed3b` |
| `trv_persist.sh FLASHDIR [OFF_MS] [SETTLE_MS]` | sets TRV1 in RAM, switches off or kills the emulator, cold-starts on the same EEPROM file and reports which EEPROM ranges changed | `8eab99c` |
| `app_scripts/trv_civ.txt`, `trv_civ2.txt` | the Transverter menu by touch, the dial, `05`/`03`/`00` in transverter mode, RF values up to 122 GHz, with screendumps | `8eab99c` |
| `app_run.py` steps `civ` and `poke` | send a CI-V frame and record the reply; write guest memory; a build's own chip versions and FPGA flash | `16ec8fb`, `f82dcb1` |
| `app_demo.sh ft8long` | FT8 on a looped recording for hours of guest time, a screendump every 10 minutes. Slow: with the decoder busy guest time runs slower than real time, so a 3-hour run takes several hours of batch runner time | `366e1b9` |
| `trace_breaks.py --flash`, `--until-vms`; `sd_update.sh` with patched builds | trace any built flash image; stop at a guest time; updates to and from SQ6EMM's builds | `f82dcb1` |

Other tools: `trace_breaks.py` (breakpoints with registers and memory, `--at-vms` actions and
`poke`), `bench_boot.py` (boot timing against a reference screen), `fw_diff.py` (the 24-release
comparison), `audio_path_probe.py`, `make_ft8_wav.py`, `make_aprs_wav.py`, `subcpu_sim.py`, and
`byof/`, a vendored copy of SQ6EMM's MIT decoder.

## Known gaps

- **CI-V over USB port A and Bluetooth.** Serial Port B is not bridged (`usb.c`'s `cdc-function`
  picks one function per controller). Bluetooth CI-V is modelled behind SCIF4 (`btmodule.c`); WLAN
  CI-V now works too with the CC3120 host bridge (`hostnet=on`, above). The TUSB2046 hub and the
  PCM2901E USB audio codec are not modelled.
- **WLAN networking is opt-in.** By default the CC3120 model starts, reports its version and
  stops; with `hostnet=on` its sockets reach the host and a full RS-BA1 session completes (the
  `cc3120.c` row above). Earlier versions of this page said there was no WLAN networking at all.
- **The DSPs, FPGA and STM32 do not run their own code.** No demodulation, no DV, no real
  scope processing, no SHARC-side behaviour (which is where issue #6's flat FM path would live).
- **Transmit**: no microphone or modulation, no 10 W external-DC case. (RF POWER *can* be changed
  from the MULTI menu: press MULTI, tap RF POWER, turn MULTI. The earlier belief that it could not
  was the 50 % battery display ceiling plus poking `0x20380268`, which is microphone gain, not RF
  POWER — see the correction below and in [firmware.md](firmware.md).)
- **No transmit once USB CI-V has enumerated (disputed).** The earlier result was that with the
  `civ` chardev attached and the port enumerated, PTT left the TX state machine (`0x203809a0`) in
  state 1 and the radio never keyed, even with VBUS dropped afterwards, while without the chardev
  the same build keyed at once. It was seen on stock E and J 1.40 and on v14, and a real radio on
  USB power alone also refuses to transmit, so the firmware might be taking USB as its power source.
  An independent static analysis, 24 Nov 2026 (icom-emu),
  **could not reproduce it** on stock E140: TX reached state 3 both with CI-V alone and with a USB
  cable, and the state-1/`80` signature traced instead to low battery (ADC H = 600), independent of
  USB. That pass used FIFO chardev backends, not the original socket backend, so the exact failing
  socket path was not retested; the stall stays open (X5).
- **Charger state (now modelled).** The BQ25703A, the MAX14656 charger-detect and the
  charger-attached off state are now modelled (`ic705_i2c.c`; an independent static analysis, 24 Nov 2026, icom-emu): `usb-cable` or `dc-power`
  feed AC_STAT and the ADC (ICHG at `0x28`/`0x29`, 64 mA/LSB; VBAT/VSYS at `0x2c`/`0x2d`), the
  firmware starts one-shot conversions, and the CHARGE LED (BATTDS `P10_5`, driven by `0x200613c0`)
  lights while a charger is recognized. It remains a fixed-input model: no battery depletion,
  charge accumulation or eventual termination.
- **Regions**: both E and J builds start in English with blank EEPROMs; band plans and J-specific
  behaviour are untested.
- **Release features** that changed between versions (scroll scope, presets, DV Repeater Monitor,
  SDXC) are not exercised by the matrix.

## The notes, and what each covers

| File | Covers |
|---|---|
| `notes/bring-up.md` | the board map, every boot gate, boot speed, the band and S-meter, the EEPROM bus, transmit, touch, encoders, POWER and power-off, WLAN, GPS, CI-V over USB, launching |
| `notes/firmware-matrix.md` | where all 24 releases come from, how their version fields differ, the matrix check and its results |
| `notes/firmware-versions-diff.md` | the 24-release static comparison: container parts, bootloader, functions against release notes, settings layouts, CI-V table, stable and moving code, updater checks |
| `notes/sdcard.md` | SDHI0, the card's life cycle, Save Setting, the card layout, ICAP app loading |
| `notes/apps.md` | the RTC fix, the app driver, SAT, FT8 and APRS runs, app touch |
| `notes/sq6emm.md` | his patch and loader in the emulator, issue #6 (flat FM data) |
| `notes/forum-claims.md` | the mikrofale.cafe forum claims about his firmware, as tested: the loader's POWER check under each power source, the transverter EEPROM record and its persistence, transverter mode over CI-V and on the screen, band tables, no transmit after USB enumeration, and the tools added |

## Disagreements and open points

- **Stale speed figures** in `sdcard.md` (guest time 1/5 of host), `apps.md` (1/4) and the older
  parts of `bring-up.md` predate the icount work; the figures above are the current ones.
- **Stale wording.** `bring-up.md`'s board map still says the RTC is "not yet seen" and the
  Bluetooth UART "not yet identified" (both since settled); `hw/subcpu.c` still calls the key
  bytes "being decoded". The GPS model was renamed from `btmodule.c` to `gnss.c` (`de217ba`), but
  its QOM child is still called `bt`.
- **SQ6EMM's loader and switching off (resolved).** Earlier versions of this page said his loader
  had not been combined with the machine's power-hold model, and then that v14 had not been
  switched off and on under the deep-standby model. It since has: on battery it goes to deep
  standby, a POWER press wakes it and the slot switch works (IC-705 session test results (forum
  claims), 22 Nov 2026, claim 1).
- **Loader timing in guest time.** QEMU's cycle counter runs at 1 GHz of guest time, the radio's
  CPU at 400 MHz, so SQ6EMM's loader delays are 2.5 times shorter in the emulator (its POWER
  poll lasts 1.15 s, not 2.9 s). Real timings are computed from the code. In one trace the LED
  loop ended after 65 toggles on a "released" reading about 3.7 s into an 8 s press; this
  detail of the emulator's key timing is unexplained and did not change the result (claim 2).
- **The end of an update (resolved).** Earlier versions of this page said the emulated radio
  switched off after an update, where Icom says it restarts, and that the real board probably
  had another hold path. Both rested on the IC-705 session handover's reading of PWRDS as a power
  hold, which is superseded: PWRDS drives the POWER LED (IC-705 Service Manual Addendum
  S-15707XZ-C1, block diagram, PDF page 167), and the CPU's regulators are always enabled (MAIN
  UNIT (1/8), PDF page 40). The firmware restarts itself by watchdog after pulsing SCRES, and the
  corrected machine does the same: on a faster host an E1.32 to E1.40 update reset at 83.2 s and
  reached E1.40's main screen with no key pressed (icom-emu commit `9865d8e`).
- **The charger-attached off state (resolved).** Earlier versions of this page said that with
  `usb-cable` on, a switched-off radio cycled every 4.1 s and POWER did not switch it on, and that
  whatever the firmware serviced in that state was not modelled. It since has been, and the cycle
  was two missing board inputs, not firmware (an independent static analysis, 24 Nov 2026,
  icom-emu): the MAX14656 charger-detect at `0x2001a344` (a
  settled DCP result → charger class 3 keeps the off-state charge monitor rather than the watchdog
  branch), and PWRK (`P8_7`) also being IRQ5 — off-state code at `0x20079674` installs a handler
  (`0x200795f4`) on GIC 37 that polls for a held press to leave the charge-only state. A
  switched-off radio now charges with a black LCD and the CHARGE LED on, no resets, and a held
  POWER returns it to the same main screen. This settles gap F11.
- **P5_9's name.** `bring-up.md` calls the third wake source USB_INT (P5_9); the service manual's
  CPU sheet labels P5_9 BTDET and P5_10 USB_INT (see [hardware.md](hardware.md)).
- **Correction: `0x20380268` is microphone gain, not RF POWER (resolved).** Earlier versions of
  this page said RF POWER could not be changed from the MULTI menu and that tests poked
  `0x20380268` as the live RF POWER byte. An independent static analysis, 24 Nov 2026
  (icom-emu), confirmed in the emulator, found `0x20380268`
  to be the microphone-gain working byte (`0x20060fdc` copies it to the DSP `58` drive word): poking
  it changed drive, not power. RF POWER is requested at `0x203e1e55` (CI-V `14 0A`), its
  supply-limited working value is `0x20380709` (battery caps it near 128, about 50 %), and it
  reaches the PA through the first serial DAC (channel 1, APC on DMAC ch10, `P6_0`/`P6_1`/`P6_3`),
  not RSPI3. The MULTI menu does change it — press MULTI, tap RF POWER, turn MULTI (X1 settled).

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| All 24 releases pass | icom-emu `machines/ic705/notes/firmware-matrix.md` ("Results") | confirmed |
| Models and their behaviour | `machines/ic705/hw/*.c` (headers); `bring-up.md` | confirmed |
| Version properties and `info.json` | `firmware-matrix.md` ("What the emulator needed") | confirmed |
| Transmit and meters | `bring-up.md` ("Transmit (22 Nov 2026)") | confirmed (emulator) |
| SD and Save Setting | `sdcard.md` | confirmed (emulator) |
| Apps, RTC interrupt, GPS | `apps.md`; `sdcard.md` ("ICAP apps") | confirmed (emulator) |
| App touch | `apps.md` ("App touch"), commit `7b6f52e`; QEMU fix `b057b9e` | confirmed |
| SD-card firmware update, flash log | IC-705 session test results, 22 Nov 2026, claims 7, 10 and 12; icom-emu `machines/ic705/tools/sd_update.sh`, `flash_update_summary.py` (commit `49f6727`); `hw/rza1/spibsc.c` logging (commit `fb6078b`); `machines/ic705/notes/firmware-versions-diff.md` §2 (commit `2dc22fc`) | confirmed |
| Emulated radio powers off at the end of an update | IC-705 session test results, 22 Nov 2026, claim 7 | superseded |
| POWER LED model, deep standby, restart after an update with no key press, idle levels, `usb-cable` | icom-emu commit `8807980` (`machines/ic705/hw/ic705.c`); `machines/ic705/notes/bring-up.md` ("POWER key and power-off"), commit `9865d8e`; `machines/ic705/tools/sd_update.sh` without a POWER press (commit `1bc364c`) | confirmed |
| PWRDS is the POWER LED; CPU regulators always enabled | IC-705 Service Manual Addendum S-15707XZ-C1, block diagram (PDF page 167), MAIN UNIT (1/8) (PDF page 40) | confirmed |
| `-icount` requirement and boot cost | `bring-up.md` ("Boot speed"); IC-705 session handover, 22 Nov 2026, §5 | confirmed |
| Exact mode 1.8–2.0× real time, unpaced | icom-emu `machines/ic7300/README.md`, known issue 6 (commit `dd3d72d`), measured on the development host with `tools/speed_bench.py`, 24 Nov 2026 | confirmed (measured) |
| Launch command and tools | `bring-up.md` ("Firmware builds and launching"); `tools/*.py` docstrings | confirmed |
| CI-V over USB: the `civ` chardev, enumeration, 21/21 checks | `bring-up.md` ("CI-V over USB", commits `e3b8028`, `0f011a8`); `tools/civ_check.py` | confirmed (emulator) |
| USB controller model, host stand-in, simplifications | icom-emu `hw/rza1/usb.c` (header comment, lines 1-71; commit `f1a357b`); `machines/ic705/hw/ic705.c:664-666` at commit `9cec3d0` (wiring; lines 721-723 on main at the time of audit) | confirmed (code) |
| `webpanel.py --civ` | `machines/ic705/tools/webpanel.py` (docstring; commit `7bbaed3`) | confirmed |
| Gaps | `bring-up.md` ("Not done"); [../common/tools/emulators.md](../common/tools/emulators.md) | confirmed |
| `dc-power` and `eeprom` properties; the forum-claims tools | icom-emu commits `d585096`, `ad6ed3b`, `8eab99c`, `16ec8fb`, `f82dcb1`, `366e1b9` on main; `machines/ic705/notes/forum-claims.md` ("Tools added for this"), commit `d7ab8c8` | confirmed (`git log main`, `machines/ic705/hw/ic705.c` property descriptions) |
| v14 slot switch under each power source; transverter persistence and CI-V; no transmit after USB enumeration | IC-705 session test results (forum claims), 22 Nov 2026, claims 1, 2, 5–8, 11, 14; `machines/ic705/notes/forum-claims.md`, commit `d7ab8c8` | confirmed (emulator) |
| `ft8long` too slow to finish | IC-705 session test results (forum claims), 22 Nov 2026, claim 16 | confirmed |
| No README in the machine directory | `git ls-tree` of main and `feature/705-soc`, 22 Nov 2026 | confirmed |
| Charger-attached off state; MAX14656 detect (`0x2001a344`), PWRK IRQ5 (`0x20079674`/`0x200795f4`, GIC 37), BQ25703A ADC, CHARGE LED (`0x200613c0`); gap F11 settled | an independent static analysis, 24 Nov 2026 (icom-emu) | confirmed (emulator) |
| `0x20380268` is microphone gain, not RF POWER; RF POWER requested at `0x203e1e55`, worked at `0x20380709`, PA via serial DAC channel 1; MULTI menu does change it (X1) | an independent static analysis, 24 Nov 2026 (icom-emu) | confirmed (emulator) |
| Bluetooth module modelled (`btmodule.c`): the `FE F1` control set on SCIF4 and client CI-V to the dispatcher | an independent static analysis, 24 Nov 2026 (icom-emu) | confirmed (emulator) |
| USB-TX stall not reproduced on stock E140; state-1 signature traced to low battery; socket path not retested (X5 open) | an independent static analysis, 24 Nov 2026 (icom-emu) | not reproduced (emulator, FIFO backends) |

## Credits

The `icom-ic705` machine, its models, tools and notes are the 705 Emulator session's work in
icom-emu (MIT), built on jeskko's RZ/A1H models and IC-7300 machine (MIT). The ATS fix that made app
touch work came from the IC-9700 session. SQ6EMM's decoder (MIT) is vendored for the flash builder;
his patched firmware and apps (MIT) and Podly27's SAT.app (MIT) are run, not redistributed.
BI1BIF's J1.40 traces (no licence; facts used with credit) guided the bring-up.
