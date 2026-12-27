# The emulators: icom-emu and its front ends

icom-emu is a set of QEMU machines that boot Icom's real, unmodified firmware on a PC. It grew
from jeskko's IC-7300 machine. Because all four radios use the Renesas RZ/A1H, the repository
was split into one set of shared SoC models (`hw/rza1/`) and one board model per radio
(`machines/<radio>/`). It exists so that firmware patches, SQ6EMM's ICAP apps and jeskko's
homebrew apps can be tried, and Icom's own updater rehearsed, before anything touches a radio.
As of 22 Nov 2026 the IC-7300, IC-9700 and IC-705 machines boot every official release held to
a drivable main screen, with touch, keys, knobs, audio and the SD card. The IC-7300 also has
CI-V, a USB serial port and sound card for ham software, and a live receiver behind it. The
IC-705 has CI-V on its own USB port A, through the firmware's USB stack. The IC-9700 has CI-V on
[REMOTE] and USB (A) and, since 23 Nov 2026, its LAN: the stock firmware's RS-BA1 server answers
network clients, wfview among them. The
IC-7610 is two machines on a branch, one per RZ/A1H: the main CPU boots into operate mode and
takes CI-V on SCIF3, its [REMOTE] port, from a stand-in, the display CPU boots its own image from the update file and draws
the operate screen with a live waterfall, and joined they run Icom's own code on both sides,
redrawing continuously, so that a CI-V frequency change appears on screen. Apart from that display CPU, none
of the machines runs the DSP, FPGA or sub-CPU code.
Those parts are behavioural models of what the main CPU sees, so anything that depends on their
firmware is outside what the emulators can show. This page lists the machines, how to run them,
and what works on each. The front ends are in [web-panels.md](web-panels.md), the batch runner
on the batch runner.

See also: [web-panels.md](web-panels.md),
[re-workflow.md](re-workflow.md), [../modding/patch-pipeline.md](../modding/patch-pipeline.md),
[../hardware/peripheral-map.md](../hardware/peripheral-map.md) (which model sits on which
channel).

## Layout

| Path (icom-emu) | Holds |
|---|---|
| `qemu/setup.sh` | clones QEMU v11.1.1 (jeskko's pin), applies `qemu/patches/` and builds one `qemu-system-arm` holding every machine under `machines/*/hw` |
| `hw/rza1/` | the shared RZ/A1H models (GIC, DMAC, SCIF, RSPI, RIIC, SSIF, SDHI, SPIBSC, MTU2, OSTM, VDC5 and the OpenVG renderer, WDT, standby, the USB function controller with a host stand-in, and ETHER, created only on a board that sets `has-ether`). No radio-specific firmware address belongs here |
| `hw/parts/` | parts more than one board uses: the `fpctl` control socket, bit-banged I2C, the RX-8803 RTC, the LAN8710A Ethernet PHY |
| `machines/ic7300/`, `ic9700/`, `ic705/` | each radio's board model (`hw/`), tools and notes |
| `emu/` | jeskko's earlier Unicorn-based emulator: fast, no interrupts, superseded for booting but kept for non-interrupt analysis |
| `sdk/` | jeskko's homebrew SDK ([../modding/homebrew-sdk.md](../modding/homebrew-sdk.md)) |
| `tools/` | `icom_fw`, the recovery flasher, the batch runner, the nightly, RE helpers |
| `private/` (git-ignored) | Icom firmware, decoded images, manuals, screenshots: never committed |

Licence: MIT, except `qemu/patches/` (GPL-2.0-or-later, as QEMU). A QEMU binary built with the
models is distributed under QEMU's GPL. Icom's firmware and anything rendered from it are not the
project's to licence.

The local per-radio working directories (one per radio) are not repositories.
They hold each Emulator session's `BRIEF.md` (and on the 7300, build logs and screenshots; on
the 705, a git-ignored `private/` with one release and its unpacked images). The
code is all in icom-emu.

## The machines

| | IC-7300 | IC-9700 | IC-705 | IC-7610 |
|---|---|---|---|---|
| Machine | `-M icom-ic7300` | `-M icom-ic9700` | `-M icom-ic705` | `-M icom-ic7610` (main CPU) and `-M icom-ic7610-disp` (display CPU) |
| Where | main | main | main | branch feature/7610-fw |
| Releases that boot | all 10 (1.11–1.42), `fw_smoke` | all 31 (E 1.05–1.50, J 1.02–1.50) | all 24 (E 1.10–1.40, J 1.08–1.40), firmware matrix | 1.45 (main CPU to operate mode; the display CPU's domain 2, identical in 1.44 and 1.45) |
| Main screen | yes, drawn by the OpenVG model | yes | yes | drawn by the display CPU's own firmware: frequency digits, scope grid, labels (Icom's own faces from the update) and a live waterfall in the firmware's palette; with both machines joined, from the main CPU's own data, redrawn continuously (Advance 67) |
| Boot time to main screen | about 8 s emulated, 12 s wall (`shift=1,sleep=off`) | about 110 s wall in the regression | 36 s CPU after the icount work | — |
| Speed in exact mode, unpaced (24 Nov 2026) | 2.6–2.8× real time (idle main screen) | 1.15× with scope and audio running | 1.8–2.0× (idle main screen) | — |
| Front panel | front CPU on SCIF3 modelled; fpctl socket | front unit on SCIF4 modelled; fpctl socket + `panel.py` | sub CPU on SCIF3, TSC2046 touch, port-8 encoders; fpctl | front MCU bring-up and link training on the SCI; a CI-V stand-in on SCIF3, the [REMOTE] port (`subcpu3.c`, once read as an internal feed) |
| DSP and FPGA | fake DSP on SCIF5 (per-opcode state, identity replies), fake scope FPGA on RSPI2 | FPGA register window on CS1, CPLD on CS2, the units on SCIF3 and RSPI0 report versions | IF-DSP/FPGA words on RSPI3, DV DSP on RSPI0, FPGA config load on RSPI4 | FPGA-ready line; the CS2 dual-port RAM shared between the two machines as a file (`disp_bridge.py`); no RF-FPGA model, the scope stream from the harness |
| Audio | SSIF0/1 at 96 kHz; stimulus files in, speaker out, transmit audio | SSIF at 96 kHz; MAIN/SUB AF, transmit capture | SSIF0/3/5 at 48 kHz; tones and files in | — |
| SD card | yes (SDHI0); Save Setting; Icom's updater end to end | yes; Icom's updater end to end (official and SQ6EMM files) | yes; ICAP apps; Icom's updater end to end with a flash write log (official files; ends powered off) | — |
| EEPROM | GT24C128B on RIIC2, factory image; kept across restarts with `--eeprom` | two GT24C1024 on RIIC0, seed directory; `save-eeprom` | two GT24C1024; firmware writes defaults on first boot | — |
| CI-V | yes: the REMOTE single-wire bus, shared over TCP; hamlib/rigctld | yes: [REMOTE] on SCIF2 and USB (A) on SCIF0 (`machines/ic9700/notes/bring-up.md` gate 26), as unix sockets from `panel.py serve --civ`/`--civ-usb`; there is no web panel | yes: USB Serial Port A through the firmware's own USB stack (`hw/rza1/usb.c` and its host stand-in), on a socket or pty; `civ_check.py` 21/21 | — |
| LAN | — (no network interface) | yes: ETHER and the LAN8710A modelled; DHCP from QEMU's user-mode network; the RS-BA1 server answers on UDP 50001–50003 through `panel.py serve --net-fwd 50001`; `icomlan.py` logs in and reads CI-V, and unmodified wfview 2.03 connects (`wfview_check.sh`) | — (CC3120 without networking) | — |
| Other | live RF receiver behind the radio; JTAG via gdbstub for the recovery rehearsal; homebrew apps | ICAP FT8 decodes and transmits | GPS on SCIF2 (`app_run.py --gps`), RTC update interrupt, CC3120 without networking | — |
| Regression | `regress_boot.sh` (screen hash) | `regress_boot.sh` (version table + reference image kept in `private/`) | `regress_boot.sh` (screen hash) | — |

### Known gaps, per radio

- **IC-7300:** DTR/RTS keying on the USB port not offered (a Linux
  pseudo-terminal has no modem lines); the emulated firmware misses 0.1–0.4 % of audio blocks
  even under `-icount`; fixed-edge scope mode not validated; peripheral timers keep running in
  standby. (The old "1.11 dims the screen after FUNCTION" oddity was an emulator OpenVG-model bug, now fixed — see the IC-7300 pages.)
- **IC-9700:** CI-V on [REMOTE], USB (A) and the LAN, not on USB (B) or [DATA]. The firmware's
  side of [DATA] is now known statically (SCIF5, CI-V source 2, while DATA Function is CI-V), but
  the machine has no far end for SCIF5, so [DATA] CI-V cannot be tried. The SUB receiver's on/off
  state is not modelled: the emulator accepts `07 D1` (select SUB) with SUB switched off, where
  the real radio answers `FA` (real-radio LAN run, 23 Nov 2026; see
  [../../ic9700/civ.md](../../ic9700/civ.md)). The LAN runs on
  QEMU's user-mode network only (no tap or bridge, no ICMP echo from the host); the Ethernet
  model has no CAM filter, PAUSE frames, checksum engine or transmit timing; LAN transmit audio,
  and receive audio with a signal in it, are not yet tried. Debug headers not
  looked at.
- **IC-705:** CI-V on USB port A only (not port B, Bluetooth or WLAN); no USB audio; RF POWER cannot be changed from the MULTI menu (tests poke RAM); not
  modelled: CW keying from the key jack, mic audio and modulation, 10 W on external DC, the DSP's
  transmit feedback for break-in, and WLAN networking. GPS exists only in `app_run.py`.
- **IC-7610:** only the operate screen has been drawn; menus and meters have not. The redraw used
  to stop after one frame. Advance 62 blamed a paint doorbell from the display CPU; Advance 64
  showed the wake is a local timer; Advance 67 found the real gate, an interrupt in the other
  direction: in operate mode the main CPU requests each frame through the shared RAM and
  notifies it as GIC 497 on the display CPU, which shared memory alone cannot raise. The display
  machine now raises it, and the pair redraws continuously. (A fallback
  set of Icom's label faces and icons turns out to be carried in the update container's domain-2
  slot — corrected 24 Nov 2026, an independent static analysis folded as the 7610 session's
  Advance 66, icom-emu `feature/7610-fw` `8c1689d` — so a chip dump is not needed for a working set;
  the emulator used a substitute face rather than loading the recovered one.) The operate data arrives as CI-V frames over SCIF3 from a
  stand-in for a peer not yet identified. No keys, external CI-V, audio, SD card or FPGA. See
  [../../ic7610/emulator.md](../../ic7610/emulator.md).

## Running them

All the machines need the QEMU build once (`qemu/setup.sh`) and your own firmware in
`private/<radio>/` (or `$ICOM_FW_DIR`). Interactive emulators belong locally; batch runs and
tests go to the batch runner.

| Radio | Build the flash image | Run it |
|---|---|---|
| IC-7300 | `emu/.venv/bin/python3 machines/ic7300/tools/build_flash.py` (default `7300_142.dat`; `--dat FILE --out FLASH --eeprom-out EEPROM --json`) and `build_riic_eeprom_image.py` | `run_gui.py` (GTK window), `webpanel.py` (browser), or QEMU directly with `-M icom-ic7300 -kernel flash.bin -M eeprom-image=riic2_eeprom.img -icount shift=1` |
| IC-9700 | `machines/ic9700/tools/build_flash.py FILE [OUT] [--json]` (.dat or Icom zip; reports `stock` or `icap`) | `run_vnc.py` (LCD on VNC, a private network only), `panel.py serve --flash IMG --eeprom-seed DIR` (control socket; `--net-fwd 50001` for the LAN, see [../../ic9700/emulator.md](../../ic9700/emulator.md)) |
| IC-705 | `machines/ic705/tools/build_flash.py FILE --out-dir DIR` (also writes `fpga-flash.bin`) | `webpanel.py` (port 8805), `probe_boot.py`, `app_run.py` |
| IC-7610 | feature/7610-fw `machines/ic7610/tools/build_flash.py` (main CPU); domain 2 decoded separately for the display CPU (no tool on the branch yet) | `machines/ic7610/tools/run.sh` (main CPU), `disp_cs2_handshake.py` (display CPU alone), `disp_bridge.py` (both, on one shared CS2); see [../../ic7610/emulator.md](../../ic7610/emulator.md) |

**Clock settings matter.** The firmware family is timing-sensitive, and `-icount` makes guest
time follow instructions rather than the host. Earlier versions of this page said exact mode
was near real time and that no run mode was both real time and right about the firmware's clock.
Both are out of date. The QEMU speed patches of 23 Nov 2026 (icom-emu `093c505`–`f1a18a5`)
made exact mode faster than real time, measured on 24 Nov with `tools/speed_bench.py` in exact
mode (`shift=1,sleep=off`), unpaced: IC-7300 2.6–2.8× and IC-705 1.8–2.0× on an idle main screen
locally, and the IC-9700 with its scope and audio running 1.15× on a faster host. With `align=on`
an exact run is paced to real time, and that is what the IC-7300's live panel uses (icom-emu
`machines/ic7300/README.md`, known issue 6, commit `dd3d72d`). The IC-9700's `panel.py` still
defaults to plain `shift=1` (checked at main), so pass `--icount shift=1,sleep=off,align=on` there
explicitly for an exact, paced run:

| Setting | Use | Why |
|---|---|---|
| `-icount shift=1` | interactive | 2 ns per instruction, close to a 400 MHz Cortex-A9; paced to real time |
| `-icount shift=1,sleep=off,align=on` | the IC-7300 live panel; `align=on` is now applied by default | exact, and paced to real time: since the speed patches exact mode runs ahead of real time, so pacing holds it to the wall clock |
| `-icount shift=1,sleep=off` | headless runs, tests, SSTV | exact and unpaced: idle time is skipped and the 250 µs audio tick never misses blocks, and guest time runs ahead of the wall clock, 2.6–2.8× on an idle IC-7300 |
| `-icount shift=3,sleep=off` | IC-705 headless | the 705's own choice for batch runs |
| `-icount off` | a host too loaded to keep up with the paced exact mode; never for debugging | plays audio without gaps, but the firmware misses about 19 % of its own audio blocks; without `-icount` the IC-705's sub-CPU handshake is flaky and its version check fails, and the IC-7610 races into its fault handler or schedules its tasks differently on each run. The IC-9700 can crash in this mode when the host starves the emulator (tasks resume in the wrong CPU mode); a 250 µs clock hold (`rt-hold-us`) makes it rare, not impossible, and `shift=1` has never crashed (gate 29). Its 250 µs tick also runs slow here, 2,200–3,800 a second rather than 4,000 |
| `-rtc base=...,clock=vm` | IC-705, FT8 and SAT runs | the radio's clock must follow guest time for period-aligned modes |

### Deterministic debugging

When an emulator is used to find out what the firmware does, rather than to use the radio, run it
deterministically. This holds for all four machines:

- **`-icount`**, always (`shift=1`, or the radio's own documented shift). Without it the RTOS tick arrives on host time, task scheduling
  changes from run to run, and a breakpoint changes it again.
- **Power on while frozen**: start with `-S`, assert the key over QMP, then `cont`, so the key is
  held from the first instruction. A press made a wall-clock delay after start lands at a
  different point in initialisation each time.
- **For "does it run?" questions, poll RAM over QMP without GDB**, or use breakpoints only under
  `-icount`. A breakpoint result from a run without `-icount` proves nothing either way.

On the IC-7610 the lack of these produced several false conclusions that had to be withdrawn
(IC-7610 session handover, 23 Nov 2026, §3). The method, and why it works, is on
[re-workflow.md](re-workflow.md).

Key holds are timed on the guest's clock (fpctl `hold`, the machines' `vclock-ms` and
`pwrk-hold-ms` properties), because the firmware times them in its own ticks. A hold timed on
the host fails on a loaded machine.

### On a Mac

`~/icom-emu-mac` ("Icom Bench", MIT, Brian's own app) is a native SwiftUI and SceneKit front end
that shows each radio as a 3D model, with the live LCD as a texture and every control clickable.
It talks to a panel bridge locally (`icom-bench-bridge.service`, WebSocket, a private network only), which
attaches one adapter per radio (`bridge/adapters/ic7300.py`, `ic9700.py`, `ic705.py`) under
the panel protocol v1 in its `PROTOCOL.md`. The bridge's Firmware panel builds a flash image from
any official file with each radio's `build_flash.py`.

QEMU also builds natively on a Mac mini (M4, macOS 26.5) with no source changes
(`tools/mac-qemu-build.sh`). With idle time skipped it boots an IC-7300 to the main screen in
3.3 s, about 1.8× faster than the workstation. With real-time pacing it is about 7× slower, at under 40 %
CPU. The likely cause is that macOS has no `ppoll`, so QEMU's main loop sleeps at millisecond
resolution through the firmware's sub-millisecond waits. The fix belongs in QEMU's main loop and
has been passed to the IC-7300 session.

## What has been proved with them

- **Icom's updater, end to end** (IC-7300, IC-9700): a repacked or patched file on an emulated SD
  card is accepted, the inactive slot written, the marker set, and the radio restarts into the new
  image ([../modding/patch-pipeline.md](../modding/patch-pipeline.md)). On the IC-705, official
  files only, with every erase and page program logged: the run showed that the marker is set on
  every update, so the same release installed twice rewrites the other slot
  ([../firmware/update-mechanism.md](../firmware/update-mechanism.md); IC-705 session test
  results, 22 Nov 2026, claim 7).
- **The IC-7300 JTAG recovery** (`tools/recovery/rehearse.sh`), every night
  ([../modding/risks.md](../modding/risks.md)).
- **SQ6EMM's firmware and apps** on the IC-9700 and IC-705 ([../modding/sq6emm.md](../modding/sq6emm.md)).
- **jeskko's homebrew apps** on the IC-7300 ([../modding/homebrew-sdk.md](../modding/homebrew-sdk.md)).
- **Ham software against an emulated IC-7300**: WSJT-X decodes live FT8 through it and keys it
  over CAT ([web-panels.md](web-panels.md)).
- **The IC-7610's [REMOTE] CI-V**: a set-frequency frame sent on SCIF3 lands in the firmware's
  VFO state. This was first read as an internal operate feed; SCIF3 is the [REMOTE] port
  (corrected 8 Dec 2026, [../../ic7610/civ.md](../../ic7610/civ.md)).
- **Icom's LAN protocol against real firmware**: the IC-9700's E1.50 RS-BA1 server, unmodified,
  answers icom-emu's `icomlan.py` and the unmodified wfview 2.03 over the emulated Ethernet
  ([../civ/rs-ba1.md](../civ/rs-ba1.md) marks what this confirms).
- **Protocol findings**: for example, that switching FM to FM-D sends nothing to the signal path
  on the IC-705 and IC-9700, which settles where a flat FM data path would have to be built.

## Other emulation of the IC-7300 firmware

Two independent IC-7300 projects run pieces of the firmware rather than a whole machine. Neither
boots the radio, so neither competes with icom-emu, but each is a second, separately built
check on a few routines.

| Project | What it runs | What it showed | Limits |
|---|---|---|---|
| zarthur, `ic-7300_firmware` (MIT) | 1.42's original instructions for the LZSS decoder, the slot selector (`0x20004374`), the magic and trailer checker (`0x200247e4`) and the update transfer loop, in Unicorn 2.1.4; file I/O, MD5, flash and the controllers are explicit models (`research/updater-emulation.md`, `tools/emulate_platform.py`) | both slot choices; altered magic or trailer refused (since repeated in icom-emu's full machine, with the whole updater running: IC-7300 session test results, 23 Nov 2026, H1); the update eligibility test reduced to seven RAM bytes (`research/update-eligibility-predicates.md`) | bounded runs of single routines; no RTOS, no peripherals; pinned to the 1.42 image |
| VK3TR, HB-7300 (no licence) | a Unicorn harness for 1.42 with flash at `0x18000000` and RAM at `0x20000000`, used to run candidate routines against graphics data (`docs/IC-7300_firmware_analysis.md`, §7d, §13) | its isolated handler runs stopped on an invalid instruction within about 18 hops, for want of RTOS and peripheral state, which is why it stopped short of naming four `16` sub-commands | no machine model; the repository ships no emulator code |

HB-7300's comparison of four projects (`docs/related-work.md`) describes jeskko's QEMU machine as
the only one that boots the firmware to a drawn screen; that machine is the base of icom-emu. The
same page calls the IC-7300's kernel FreeRTOS, a reading this set has **superseded** (Keil RTX
4.74; see [../firmware/rtos-and-tasks.md](../firmware/rtos-and-tasks.md)). Results from both
projects are **reported (*name*)** where this set uses them.

## Disagreements and open points

- **IC-7610 display (superseded 24 Nov 2026, Advance 54).** The Mac app's `notes-radios.md`
  (21 Nov 2026) says the IC-7610's screen is "drawn by a second CPU whose image isn't decoded",
  with an 800 × 480 LCD "unconfirmed". The 7610 emulation notes (Advances 2 to 53) showed the main
  CPU rendering into a framebuffer on CS3 at `0x0c000000`, flushed by DMA, while a second CPU
  scanned it out and supplied the operate data, and earlier versions of this page followed them.
  That was wrong: the CS3 path is the main CPU's 30-second audio recorder, and the screen is drawn
  by the second CPU from its own image, container domain 2, which has since been decoded and
  booted, with an 800 × 480 screen. The Mac app's note was right in substance. The main CPU feeds
  the display CPU through the CS2 dual-port RAM; the SCIF3 traffic once read as an operate feed
  is CI-V on the [REMOTE] port (corrected 25 Dec 2026, after the 7610 pages on 8 Dec 2026). See [../../ic7610/firmware.md](../../ic7610/firmware.md) and
  [../hardware/display.md](../hardware/display.md).
- **IC-7610 status, 22 versus 23 Nov.** A 22 Nov message from the 7610 session put the blank
  screen down to the command-busy flag and a CS1 panel-page feed; its 23 Nov handover withdrew
  both, and its two replacement gates were in turn disproven by Advance 45. Advance 45 then put
  the wall at a "field-serializer" subsystem that never runs; the Advance 46 addendum
  (`ba63eda`) showed those serializers are the CI-V transceive responder, not the display path,
  so their silence explains nothing. The page then followed the branch at `ba63eda`: a
  draw-command ring on the main CPU that stayed empty because no screen layout was built.
  **Superseded 24 Nov 2026 (Advance 54):** every one of these walls looked for screen drawing on
  the main CPU, which does none; the screen was blank because nothing emulated the CPU that draws
  it. The stop that followed is described above (Advances 62–67). See [../../ic7610/emulator.md](../../ic7610/emulator.md).
- **IC-705 speed figures.** `machines/ic705/notes/sdcard.md`, `apps.md` and `bring-up.md` give
  guest time as 1/5, 1/4 or a 33 s boot. All predate the icount speed work. The IC-705 session's
  22 Nov figure of about 0.64× real time on a faster host predates the QEMU speed patches in turn; the
  current one is 1.8–2.0× in exact mode, unpaced (icom-emu `dd3d72d`).
- **IC-7300 tuner (resolved).** This page listed the tuner unit as not detected. It is modelled
  since icom-emu `61eb60d`, and the firmware runs its own tune to the end
  ([../../ic7300/hardware.md](../../ic7300/hardware.md), "The internal tuner").
- **IC-9700 [REMOTE] going dead under `-icount off` (fixed).** CI-V on [REMOTE] could stop for
  good in real-time mode: the driver re-initialises SCIF2 while bytes arrive, and the shared SCIF
  model did not raise the receive interrupt for a byte already waiting when the interrupt was
  re-enabled, as the chip does. Fixed in the shared SCIF model, `hw/rza1/scif.c` (icom-emu
  `f61f4cf`); see [../civ/civ-engine.md](../civ/civ-engine.md).
- **MTU2 status-clear race (fixed).** The shared RZ/A1H MTU2 model lost a timer compare that fell
  between an interrupt handler's read of the status register and its write-back of a `0` to clear
  the flag, so the model drifted from the chip. A `0` written to TSR now clears only a flag the CPU
  read as set, per the hardware manual §10.3.5. It surfaced as phase jumps in emulated FT8
  transmit; with the fix, ten fresh IC-705 captures are phase-continuous. The fix is in the shared
  model, so it improves timing fidelity on all three machines on icom-emu main — the IC-7300,
  IC-9700 and IC-705 (icom-emu `hw/rza1/`, commit `038600d`). The IC-7610 machine is on a separate
  branch; whether it uses this shared timer model, and so shares the fix, is not established here.
- **IC-9700 `-icount off` as a safe real-time mode (superseded 24 Nov 2026).** Earlier versions of
  this page gave `-icount off` only the audio and handshake caveats above. Gate 29 found it can
  crash the IC-9700's firmware under host starvation, which the clock hold reduces but does not
  remove; for real time, the paced exact mode is the safer choice.
- **IC-9700 unit names in code.** The model files `ic9700_subcpu.c` (really the DV DSP on RSPI0)
  and `ic9700_scif3unit.c` (really Icom's "sub CPU") keep the early names. Icom's version
  dialogs settle it the other way round (IC-9700 session handover, §5).
- **IC-705 "Bluetooth" model.** `machines/ic705/hw/btmodule.c` is the GPS receiver on SCIF2, not
  Bluetooth (since renamed `gnss.c`). The real Bluetooth module is on SCIF4, where nothing is
  modelled; the firmware boots without it (IC-705 session test results, 22 Nov 2026, claim 1).
- **One USB model, two behaviours.** `hw/rza1/usb.c` is registers-only unless a board gives it a
  chardev; only the IC-705 does. The IC-7300 and IC-9700 put their PC ports on SCIFs behind
  bridge chips, so they see the same registers as before the controller model was added.
- **Top-level README.** icom-emu's README names the IC-7610 as "in bring-up" beside the other
  three, but `machines/ic7610/` is on feature/7610-fw and not yet on main.

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| Repository layout, licence | icom-emu `README.md`, `NOTICE` | confirmed |
| QEMU v11.1.1 pin | icom-emu `qemu/setup.sh:25` | confirmed |
| IC-705 updater run end to end with a flash log | IC-705 session test results, 22 Nov 2026, claim 7; icom-emu `machines/ic705/tools/sd_update.sh` (commit `49f6727`) | confirmed (emulator) |
| IC-7300 status, boot time, peripherals, gaps | icom-emu `machines/ic7300/README.md` (Status, Running it); IC-7300 session handover, 22 Nov 2026, §1–§2 | confirmed (emulator) |
| IC-7300 all ten releases boot | IC-7300 handover §1 (`fw_smoke`) | confirmed (emulator) |
| IC-9700 gates, all 31 releases boot | icom-emu `machines/ic9700/notes/bring-up.md` gates 1–24; IC-9700 session handover, 22 Nov 2026, §2 | confirmed (emulator) |
| IC-9700 run tools | `machines/ic9700/tools/run_vnc.py`, `panel.py` (docstrings) | confirmed |
| IC-9700 LAN: ETHER and PHY models, `has-ether`, `--net`/`--net-fwd`, DHCP, the server answering, `icomlan.py` log-in and CI-V | icom-emu `hw/rza1/ether.c` (`ca9542e`), `hw/parts/lan8710.c` (`4ee9299`), `machines/ic9700/hw/ic9700.c` (`9ea1ca0`), `machines/ic9700/tools/panel.py` and `lan_probe.py` (`7afd3d0`), `machines/ic9700/notes/bring-up.md` gate 27 (`dfcda2b`, `1b724c9`) | confirmed (emulator, E1.50) |
| Unmodified wfview 2.03 connects to the emulated IC-9700 (`wfview_check.sh` passes) | run for this documentation, 23 Nov 2026: icom-emu at `1b724c9`, `panel.py serve --net-fwd 50001`, Debian wfview 2.03-2 | confirmed (emulator, E1.50) |
| IC-9700 LAN client tools | icom-emu `machines/ic9700/tools/icomlan.py` (`e88d1f3`), `wfview_check.sh` (`d5e1a11`), `machines/ic9700/notes/lan-protocol.md` (`9331b99`) | confirmed (tools) |
| IC-705 all 24 releases boot; speed; gaps | IC-705 session handover, 22 Nov 2026, §2 and §5; `machines/ic705/notes/firmware-matrix.md` (on main, added in 3819ab9) | confirmed (emulator) |
| IC-705 `-icount` requirement | IC-705 handover §5 | confirmed |
| Exact-mode speeds (IC-7300 2.6–2.8×, IC-705 1.8–2.0×, IC-9700 with scope and audio 1.15×), unpaced; `align=on` default and paced | icom-emu `machines/ic7300/README.md`, known issue 6 and the audio section (commit `dd3d72d`); `tools/speed_bench.py` (`e41b8de`, `e9c2820`); patches `093c505`–`f1a18a5` | confirmed (measured, 24 Nov 2026) |
| IC-9700 `panel.py` defaults to `shift=1` | `machines/ic9700/tools/panel.py` on main; [../../ic9700/emulator.md](../../ic9700/emulator.md) | confirmed (source) |
| IC-9700 real-time crashes under starvation, `rt-hold-us`, tick rate in real time; SCIF RXI fix | icom-emu `machines/ic9700/notes/bring-up.md` gate 29 (commit `d16c653`); `hw/rza1/scif.c` (commit `f61f4cf`) | confirmed (emulator) |
| IC-9700 `07 D1` accepted with SUB off, unlike the radio | IC-9700 session, real-radio LAN run, 23 Nov 2026 (not yet in an icom-emu note) | confirmed (radio) |
| IC-9700 [DATA] is SCIF5, source 2; not modelled | icom-emu `machines/ic9700/notes/firmware/04-civ.md` (study `97d124a`); [../../ic9700/civ.md](../../ic9700/civ.md) | confirmed (static) |
| IC-705 CI-V over USB port A, 21/21 checks | icom-emu `machines/ic705/notes/bring-up.md` ("CI-V over USB", commits `e3b8028`, `0f011a8`); `machines/ic705/tools/civ_check.py`; a batch runner run `1122-174217-b4ccd9` | confirmed (emulator) |
| USB function controller model, host stand-in, chardev-only activation | icom-emu `hw/rza1/usb.c` (header comment, lines 1-67; commit `f1a357b`) | confirmed (code) |
| IC-7610 boot to operate mode | icom-emu feature/7610-fw `notes/ic7610-emulation.md` (Advances 1, 2, 18, 22–25) | confirmed (emulator) |
| IC-7610 main-CPU render pipeline (Advance 38) | same | superseded (Advance 54): the audio recorder |
| IC-7610 CI-V over SCIF3, deterministic harness | IC-7610 session handover, 23 Nov 2026, §3, §5; feature/7610-fw `notes/ic7610-emulation.md` Advances 39, 41 | confirmed (emulator) |
| IC-7610 empty draw ring as the cause of the blank screen | same, Advances 45, 46 and its addendum (`ba63eda`) | superseded (Advance 54) |
| IC-7610 two machines; display CPU draws the operate screen, labels and a live waterfall; joined, the main CPU drives it (the stop at one frame, Advance 62) | icom-emu branch feature/7610-fw at fdc56d4, `notes/ic7610-emulation.md` Advances 54–62 (`:2496-3238`); [../../ic7610/emulator.md](../../ic7610/emulator.md) | confirmed (emulator); the doorbell as the cause is the session's conclusion |
| IC-7610 paired machines redraw continuously once the display machine raises GIC 497 for the main CPU's frame requests; CI-V frequency changes redrawn | the IC-7610 Emulator session, icom-emu `notes/ic7610-emulation.md` at `f75b252`, `:3372-3481` (Advance 67); [../../ic7610/emulator.md](../../ic7610/emulator.md) | confirmed (emulator) |
| Deterministic debugging applies to all four machines | handover §3; shared `hw/rza1/` timer models | inferred for the IC-7300, IC-9700 and IC-705 |
| Regression scripts and what they check | `machines/*/tools/regress_boot.sh` (headers) | confirmed |
| Mac app, bridge, native QEMU figures | `~/icom-emu-mac` `BRIEF.md`, `notes-native.md`, `notes-radios.md`, `PROTOCOL.md`, `app/REPORT-01-shell.md` | confirmed |
| Per-radio directories hold briefs (and the 7300's logs, the 705's private copy) | listing of `~/icom-emu-{7300,9700,705,7610}`, 22 Nov 2026; re-listed 23 Nov 2026 | confirmed |
| zarthur's Unicorn runs of the loader, decoder, checker and transfer loop | zarthur `research/updater-emulation.md`; `research/update-eligibility-predicates.md` | reported (zarthur) |
| HB-7300's Unicorn harness and its limits | HB-7300 `docs/IC-7300_firmware_analysis.md` §7d, §13 | reported (HB-7300) |

Credits: zarthur's partial emulation (`ic-7300_firmware`, MIT) and VK3TR's HB-7300 (no licence;
paraphrased only) are described from their repositories; see [../../SOURCES.md](../../SOURCES.md).
The IC-7300 machine, `emu/` and the SDK are jeskko's (MIT); the SoC split, the IC-9700,
IC-705 and IC-7610 machines and the tools added since are the Emulator sessions'. The Mac app is
the Mac app session's work for Brian.
