# The IC-7610 in icom-emu

The IC-7610 is now emulated as **two machines**, one per RZ/A1H, because the radio has two. The
main-CPU machine (`-M icom-ic7610`) boots Icom's real, unmodified 1.45 main image, powers on from
an emulated POWER key, reaches operate mode and takes a frequency over CI-V on SCIF3, its [REMOTE] port (once read as an
internal feed; note below).
The display-CPU machine (`-M icom-ic7610-disp`) boots the image from container domain 2, the
second RZ/A1H that draws the screen, and has drawn a recognisable operate screen with it:
the firmware's own frequency digits and spectrum-scope grid, every on-screen label (first with a
substitute typeface, now with Icom's own faces from the update's domain-2 slot), and a live
waterfall coloured through the firmware's own palette. Run together, the two machines share one
block of memory that stands in for the dual-port RAM between the CPUs, and the main CPU's own
firmware then drives the display CPU with no hand-fed data. **The paired machines now redraw
continuously** (Advance 67): a CI-V frequency change on the main CPU shows on the display CPU's
screen. The redraw had stopped after one screen because, in operate mode, the main CPU asks for
each frame and notifies the request through an interrupt (GIC 497 on the display CPU) that
shared memory alone cannot raise; the wake itself is a local periodic timer (GIC 154), as
Advance 64 found. See "The operate-loop gate". Both machines live on
the icom-emu branch `feature/7610-fw`, not on main. The FPGAs, the front MCU and the CI-V controller
on SCIF3 (the [REMOTE] port) are stubs that give the CPUs just enough answers to keep going.

**Note (8 Dec 2026).** Firmware study of Main 1.45 shows that SCIF3 (`0xe8008800`) is the
[REMOTE] jack's CI-V port, owned by the main CPU, not an internal link from another CPU; USB CI-V
is on SCIF6. What earlier versions of this page called the "internal CI-V feed" and "the SCIF3 peer" is therefore a
stand-in for a CI-V controller on [REMOTE]: the frequency it delivers arrives the way any external
CI-V command would. Likewise the SCI "link training" is the front controller's firmware updater
(`FE 00 02 FD` is its enter-loader request), P2_0 is the supply-present line `PDV` rather than an
"FPGA ready" line, and P0_4 is the start-up handshake `HSK1`. The page's history is left as it was
written; see [civ.md](civ.md), [front-panel.md](front-panel.md) and "Disagreements and open
points".

An earlier version of this page described the main CPU drawing the screen itself, into a back
buffer copied to a CS3 frame buffer. That model, built up over Advances 38 to 53, was **wrong**
and is retracted: the CS3 traffic is the main CPU's 30-second audio recorder, and the screen is
drawn by the other CPU. The retracted readings are listed under "Disagreements and open points"
so that anyone who read the old page can see what changed.

This page says what boots on each machine, how the display CPU was brought to draw, how the two
are joined, where it stops, and how to run them so that what they show can be trusted. The
mailbox between the CPUs is mapped on [firmware.md](firmware.md); the family view is on
[../common/tools/emulators.md](../common/tools/emulators.md).

See also: [../common/tools/emulators.md](../common/tools/emulators.md),
[../common/tools/re-workflow.md](../common/tools/re-workflow.md),
[firmware.md](firmware.md), [front-panel.md](front-panel.md), [civ.md](civ.md),
[eeprom.md](eeprom.md), [../common/hardware/display.md](../common/hardware/display.md).

## Where it is

| | |
|---|---|
| Branch | `feature/7610-fw`, at `275d714` (Advance 63) on 24 Nov 2026; 91 commits not on main, and 408 commits behind it. Later work folded onto the same branch, Advance 66 among it, is cited on [firmware.md](firmware.md); the counts here are of 24 Nov 2026. A separate branch, `feature/7610-fw-diff`, carries only the cross-version note |
| Main-CPU machine | `machines/ic7610/hw/ic7610.c` with `subcpu3.c` (a CI-V stand-in on SCIF3, the [REMOTE] port), `subcpu_sci.c` (the SCI at `0xe800b800`), `cs2_fpga.c` (CS2 stub, and the `RZA1H_DEBUG=cs2mb` write log), `cmd_fifo.c`, `fontfix.c`, and `cs1_subcpu.c` (a CS1 mailbox stub, off the path) |
| Display-CPU machine | `machines/ic7610/hw/ic7610_disp.c`; shared-CS2 helper `cs2_shm.h`, used by both machines |
| Tools, container | `machines/ic7610/tools/extract_container.py` (decodes all three domains of a `.dat`, including `domain2_slot.bin` and the fallback graphics and font files) |
| Tools, main CPU | `machines/ic7610/tools/build_flash.py`, `run.sh`, `verify_wake.py`, `container_map.py`, `domain_diff.py`, `lzss_inflate.py`; `cs3_screenshot.py` (renders CS3, which is now known to hold audio, not a screen) |
| Tools, display CPU | `disp_screenshot.py` (dump and render the frame buffers, decode the layer table), `disp_cs2_handshake.py` (plays the main CPU over the mailbox: handshake, event blocks, operate packet, soft-key records), `build_subst_resflash.py` (substitute-font resource image), `extract_resflash.py` (offline decoder for a real resource-flash dump; Advance 63), `disp_waterfall.py` (scope stream and paint, `--mode synthetic`, `live` or `replay`), `capture_kiwi_frames.py` (records real receiver rows for replay), `render_wf.py` (renders the waterfall planes) |
| Tools, both CPUs | `disp_bridge.py` (boots both machines on one shared CS2 file and samples both over QMP), `operate_loop_probe.py` (reports the main CPU's operate-loop state under the bridge) |
| Screenshots | `machines/ic7610/screenshots/`: seven PNGs from Advances 56 to 62 (screen output only, no firmware bytes) |
| Notes | `notes/ic7610-emulation.md` (Advances 1–63); `ic7610-hardware.md` (corrected for Advance 54), `ic7610-container.md` and `ic7610-updater.md` (flagged in Advance 54 for revision, not yet revised); two handover notes |
| Firmware | your own `7610_145.dat` from Icom, kept outside the repository (icom-emu's git-ignored private directory); the display machine needs domain 2 decoded from it, which `extract_container.py` does |

## How to run the main-CPU machine

```
# once: the QEMU build (qemu/setup.sh) and SQ6EMM's decoder checkout
export ICOM_RZA1_DECODE_DIR=/path/to/sq6emm-decoder/ic7610-bring-your-own-firmware
cd /path/to/icom-emu
python3 machines/ic7610/tools/build_flash.py /path/to/7610_145.dat machines/ic7610/flash.bin
machines/ic7610/tools/run.sh 20           # boots, prints the PC each second over QMP
machines/ic7610/tools/verify_wake.py 10   # deterministic power-on; exit 0 if the app task woke
```

`run.sh` looks for QEMU at `qemu/qemu-src/build/` inside the same tree, so a fresh worktree needs
its own `qemu/setup.sh` build first. `build_flash.py` imports SQ6EMM's decoder (it is not copied)
and lays the decoded domain 1 at flash offset 0.

Two settings are not optional, for the reasons in the next section:

- **`-icount shift=1`.** `run.sh` passes it. Without it the firmware can race into its fault
  handler (`0x200abaa0`), and nothing measured is repeatable.
- **Power on while frozen.** Start QEMU with `-S`, assert the key over QMP
  (`qom-set /machine pwrk-pressed true`), then `cont`, so the key is held from the first
  instruction. `verify_wake.py` does exactly this.

Environment variables switch on documented stand-ins; the default build is unchanged without
them:

| Variable | Effect |
|---|---|
| `RZA1H_SUBCPU3_CIV` | sends a CI-V set-frequency frame (14.074 MHz) over SCIF3 |
| `RZA1H_SUBCPU3_SCR` | seeds an operate code so a screen opens. Under the bridge it is a dead end: it lands on the blank home screen and makes the export blank (Advance 62) |
| `RZA1H_SUBCPU3_PAINTACK` | clears a pending paint flag (CS2 `+0xa20`) once the frequency is set, standing in for the display CPU's acknowledgement (Advance 61); `disp_bridge.py --paintack` |
| `RZA1H_DEBUG=cs2mb` | logs every main-CPU write to the CS2 window |

## How to run the display-CPU machine and the bridge

All of these take the decoded domain 2 image from icom-emu's private directory by default
(`--kernel PATH` to point elsewhere) and leave their raw dumps there; only the rendered PNGs are
fit to share. Make that image first, from your own update file; the tool writes into the
git-ignored private directory and prints only addresses and SHA-256 sums.

```
# once: decode the three domains of your own 7610_145.dat
machines/ic7610/tools/extract_container.py PATH/7610_145.dat

# the display CPU alone, the harness playing the main CPU
machines/ic7610/tools/disp_cs2_handshake.py --dump-dir DIR      # boot, handshake, operate packet, paint
machines/ic7610/tools/disp_screenshot.py --dump DIR/d2_fb0.bin  # render the frame buffer
machines/ic7610/tools/disp_cs2_handshake.py --soft-keys --resource-flash PRIVATE_IMAGE --dump-dir DIR
                                          # labels, with an image made by build_subst_resflash.py
machines/ic7610/tools/disp_waterfall.py --mode synthetic --frames 48 --shot-at 40 --out DIR

# both CPUs on one shared CS2 file
machines/ic7610/tools/disp_bridge.py --secs 150 --dump-dir DIR [--paintack]
machines/ic7610/tools/operate_loop_probe.py --secs 60 --paintack
```

Two cautions from the notes. Run the display harness **without** `--render-bp`: breakpoints
stop the draw thread before a frame finishes, and the frame buffer stays empty (Advance 56).
And the resource image from `build_subst_resflash.py` holds a free typeface, not Icom's, and must
stay private only because it is a built artefact; no font bytes are in the repository (Advance 58).
The bridge runs both machines under `-icount shift=1` and reads them over QMP without
breakpoints.

Run interactive sessions locally and batch work on a faster host.

## Deterministic debugging: the harness lesson

The most important method finding of the 22–23 Nov work is unchanged by the reframe, and
Advance 54 lists it among what stands. This firmware is only deterministic in QEMU under
`-icount shift=1` **and** with the power key asserted while the machine is frozen at `-S`.
Without `-icount`, the RTOS tick (OSTM0, GIC 134) arrives at a ratio of wall time to emulated
execution that changes from run to run, so the order in which tasks sleep and are woken changes
too. A GDB breakpoint stretches wall time further and shifts the race again. Under those
conditions several readings were recorded as fact and later withdrawn (Advances 35–40):

| Withdrawn reading | What was really happening | Corrected in |
|---|---|---|
| "The main app task sleeps at start-up and never wakes", and the slp_tsk patch built to work round it | the firmware wakes its own app task on every run once the harness is deterministic | Advance 41 |
| "The CI-V pipeline is a GDB artefact" | under `-icount` the CI-V path delivers the frequency on every run | Advances 41, 44 |
| "The command-busy handshake is stuck" | it cycles | Advance 42 addendum |

Do not trust a liveness result ("does X ever run?") from a run without `-icount`. The same
advice is on [../common/tools/re-workflow.md](../common/tools/re-workflow.md), because the
mechanism is in the shared RZ/A1H models rather than in this machine.

The reframe adds a second, harder lesson: a long, internally consistent chain of findings can
all be about the wrong thing. Advances 38 to 53 mapped a real DMA path in detail; every step was
measured correctly, but the path was the audio recorder, and the display was on another CPU the
whole time. What exposed it was an independent static trace and two probes that asked a
different question (where is an 800 × 480 frame in this image? there is none), not more
measurement along the same path (Advance 54).

## The main-CPU machine, step by step

| Stage | What the machine provides | Status |
|---|---|---|
| Boot ROM → bootstrap → LZSS unpack to `0x20005000` | XIP flash on SPIBSC0 | works; RAM matches the decoded image byte for byte |
| FPGA-ready wait | P2_0 held high | works (P2_0 is in fact `PDV`, the supply-present detector; note above) |
| Timed init, Ethernet MDIO bit-bang | free-running timer; MDIO reads 0 | works (PHY unmodelled) |
| Settings EEPROM | AT24C model on every RIIC bus at `0x50` and `0x58`, seeded at `0x3d80`, `0x3e00` and `0x3fc0` | works: the seeds satisfy the application's config-valid checks |
| Software standby, power-on | CPG standby, WDT settle; P1_6 low and IRQ6 raised by `pwrk-pressed`; the firmware's 90 ms debounce | works, deterministically when asserted at `-S` |
| Front-MCU bring-up and link training on the SCI | `subcpu_sci.c`: `F0`/`F1`, a placeholder identity, fixed training replies | works; training completes (Advance 38). The "training" is the front controller's updater (note above) |
| Peer readiness, CS2 `+0x54` | `cs2_fpga.c` reads 2; under the bridge the display CPU writes it | works. It was first taken for "FPGA ready"; it is the display CPU's readiness (Advance 60) |
| Operate mode | the seeded EEPROM, P0_4 held high | works |
| Debug-console banner | `fontfix.c` supplies font widths, because CS2 `0x08001bc0` reads 0 | works (stub) |
| Application task | the firmware's own `wup_tsk` wakes it | works (Advance 41) |
| Command-busy handshake | `subcpu3.c` keeps SCIF0 and SCIF1 stocked with a 4-byte reply (the SUB and MAIN receivers' reply channels) | cycles; the firmware arms MTU2 channel 4 for each read as the static trace predicts |
| Front-panel input | report bytes injected on the SCI | works on the operate screen: keys and touch reach their handlers through `0x202c34c4`, and eight key codes act on the operate screen (17 MULTI menu, 18 SPLIT, 19 DUAL-W, 24 RIT, 25 ∂TX, 26 and 27 in the RIT area, 28 MAIN/SUB VFO swap; 25 Dec 2026); the main dial tunes the VFO, 10 Hz a detent at step index 1 |
| CI-V on [REMOTE] | `subcpu3.c` on SCIF3 | works: the frequency lands in VFO-A. Earlier versions called this the internal CI-V feed; SCIF3 is the [REMOTE] port, so it is external CI-V from a stand-in (note above) |
| CS3 `0x0c000000` | plain RAM | needed to boot; it backs the 30-second audio recorder, not a screen (Advance 54) |
| Display export | the mailbox writes to CS2 `0x08000000`; under the bridge the display CPU reads them, and the display machine raises its own GIC 497 for each frame request | works continuously (Advance 67); see "The operate-loop gate" |

**The boot waits for the first CI-V input (emulator behaviour only).** In the emulator the main
CPU parks at about 2 s of virtual time, with its operate flag already set, and goes no further
until the stand-in on SCIF3 sends its first CI-V input; it then reaches operate at about 9 s
(**confirmed (emulator)**, 25 Dec 2026). This describes the machine, not the radio: whether a
real IC-7610 needs that input is **unknown**, and the wait may be an artefact of something the
machine does not model.

## The display-CPU machine

### Booting it (Advance 55)

`icom-ic7610-disp` loads the decoded domain 2 image at `0x20005000` (entry `0x20005040`) on the
same shared RZ/A1H model, with none of the main board's devices. Three machine-local facts were
needed, none of them a change to the shared SoC:

- **Reset.** The SoC model starts at the flash XIP base `0x18000000`; an 8-byte trampoline there
  jumps to `0x20005040`.
- **Vector base.** The image clears SCTLR.V (vectors at VBAR) but never writes VBAR anywhere; the
  main image does. On the radio something before it sets VBAR, so the display CPU behaves as a
  slave whose boot environment is prepared for it (inferred). The machine sets VBAR to
  `0x20005000`, the image's own vector page.
- **The top on-chip page, `0xffff0000`.** The display CPU keeps its stack and task frames at the
  top of it; with no RAM there, the first context switch branched to zero.

It also maps the CS2 window at `0x08000000` (64 KiB RAM, the mailbox) and CS3 at `0x0c000000`
(8 MiB RAM): the C library's start-up zeroes about 4 MB at `0x0c400000`–`0x0c7fffff`, so the
display CPU uses CS3 as external working memory (libpng input buffer at `0x0c4e0000`). With that,
the RTOS runs and the boot handshake on CS2 `+0x48` is accepted.

### First pixels and the operate screen (Advances 56–57)

The display CPU drew nothing until a harness, playing the main CPU, delivered three "event
block" messages that its worker start-up busy-waits on: a word at CS2 `+0x8c`, a halfword at
`+0x9c`, then `+0x8c` again, each cleared by the firmware when taken. With those, a paint
request (`+0xa24` = 2 for operate, `+0xa20` = 1 then 2) produced the first firmware-drawn frame:
a structured skeleton of four colours in the 800 × 480 RGB565 scan-out buffer `0x205b8000`
(Advance 56). Every pixel was the firmware's; the harness wrote only mailbox bytes.

Seeding a coherent operate packet then produced a recognisable operate screen (Advance 57):
both VFO readouts as legible digits from the frequency character fields (`+0xbe6` for VFO-A,
`+0xcaa` for VFO-B), and with the secondary pane set to the scope (`+0xa25` = 3) a full
spectrum-scope grid with its span and numeric axis. **The large VFO digit font and the small
scope-label font are inside the domain 2 image.** The two panels for the mode and filter icons
stayed in the transparent key colour (`0xf81f`): they are images from the resource flash.

### Labels and resources in the complete domain-2 slot

The early display runs in Advances 57–58 mapped a blank resource window. The
mode and filter panels stayed transparent. Loading a substitute typeface at
the fallback addresses made the firmware's own FreeType draw the soft keys,
bottom row, VFO tags and scope title. Loading domain 3 into that window gave
invalid resource lengths. This isolated the resource loader and font renderer.

Advance 66 ran the display CPU loader over the **complete domain-2 slot**
from the official update, including bytes outside the compressed ARM program.
The extractor recovered the 4,770,804-byte OEM package with the Icom logo and
menu-tile graphics, plus both length-prefixed SFNT faces. The official 1.45
archive checked on 29 November reproduced all three resource SHA-256 values.
The complete slot is the input needed by the firmware for these assets. See
[exact offsets and loader](firmware.md#the-display-cpus-image-domain-2).

To repeat the extraction with your own copy of 1.45, run the branch's current
container extractor:

```sh
python3 machines/ic7610/tools/extract_container.py /path/to/7610_145.dat \
    private/ic7610/out_145/components --verify-v145
```

The selector checks `SX3864 V1.00-000` at `0x187f0000`. The fallback path
reads the package at `0x18010000` and the faces at
`0x18320000`/`0x18370000`. The identity-matched path reads from
`0x18400000` and `0x18710000`/`0x18760000`. These latter addresses are
outside the lower mapping. The stock updater relocates the official domain-2 body
there when the saved selector chooses the upper bank. This has been replayed at the
instruction level. [Display flash and resource trace](firmware.md#display-resource-banks)

### A live waterfall (Advance 59)

The scope pane takes 689 magnitude bytes per frame at CS2 `+0xba` (legal range 0–200) with a
ready byte at `+0xb8` and a receiver selector at `+0xb9`, and two blocks of metadata: two 8-byte
per-receiver records at `+0x36b` and `+0x373` (byte 0 enables the receiver; byte 2 is HOLD) and
an 8-byte block of shared settings and speed selectors at `+0x37b`. That is the reading of
8 Dec 2026 on [firmware.md](firmware.md); this run was made with the earlier one, which called
`+0xb9` "valid", took levels to 0–255, read byte 2 as an out-of-range flag that must be 0 and
byte 1 of the shared block as the scrolling enable. With the receiver
enabled, the firmware maps each magnitude through its display tables into a history ring and
colours it through the selected palette (ten RGB565 tables at `0x20195b80`, chosen by CS2
`+0x187d`) into waterfall planes in CS3. The red "Scope Out of Range" text that had covered
earlier attempts is drawn while CS2 `+0x1882` is non-zero: one configuration byte that an
earlier guess had labelled and set wrongly, not a fault in the firmware. No firmware code is
patched.

Fed with real 20 m and 49 m signals recorded from the public KiwiSDR M9PSY (Dalgety Bay),
replayed by `disp_waterfall.py --mode replay`, the screen shows the firmware's own spectrum
trace and a scrolling, colour-mapped waterfall of them. The span stays at the internal ±2.5 kHz
preset, because the span and centre fields have not been driven.

## The two CPUs joined (Advances 60–61)

**The link between the CPUs is a shared dual-port RAM on CS2 at `0x08000000`.** With the
`RZA1H_DEBUG=cs2mb` log on, an ordinary boot of the main machine writes, by itself, exactly the
fields the display CPU reads: the `+0x48` handshake, the `+0x4a`/`+0x4b` start command, the
`+0x8c`/`+0x9c` event blocks the harness had been supplying by hand, the screen and pane bytes,
the VFO-A digits at `+0xbe6` (the real CI-V frequency, formatted by the firmware), the scope
stream bytes and the `+0xa20` paint flag. The stand-alone machine's CS2 stub had been discarding
them. Every field is polled as well (Advance 60). Advance 60 also took an interrupt, GIC 41, for a
"doorbell" alongside; it is DMA channel 0's transfer end, the latch-bus waveform, and plays no part
in the mailbox (corrected 25 Dec 2026, [firmware.md](firmware.md#the-cs2-mailbox-between-the-two-cpus)).

The bridge backs CS2 on **both** machines with one host file mapped shared (`-M
icom-ic7610,cs2-shm=F` and `-M icom-ic7610-disp,cs2-shm=F`, driven by `disp_bridge.py`). The two
firmwares then interlock with nothing seeded: the main CPU's event blocks release the display
CPU, the handshake and readiness exchange complete, and the display CPU draws the operate screen
(soft-key column, both VFO readouts in its own digit font, the icon panels in the key colour).
Both then settle into their idle loops. This is the first time the real main-CPU firmware has
driven the real display-CPU firmware anywhere outside a radio.

The frequency made it as far as the right record. The main CPU's CI-V setter puts 14.074 MHz into
the operating-frequency word `0x20869bc4` and into the display-VFO record `0x208693dc` (frequency
at `+4`, `0x208693e0`), so no "sync" step is missing (Advance 61, correcting Advance 60). The
operate builder `0x2005a92c` exports that record into the mailbox digits, and in the stand-alone
machine, whose stub never sets the paint flag, it re-exports "1407400" about 186 times in 40 s.

## The redraw wake (Advance 62, corrected by Advance 64)

Under the bridge the exported digits freeze at whatever the builder saw last, 0 if it ran
before the CI-V frame arrived and 14.074 if after. The cause is an RTOS park, not a data gate:

1. The main CPU's operate routine (`0x200747fc`, the operate call at `0x200749f0`) waits at the
   head of every frame, setting a "parked" flag at `0x20200524` and sleeping until woken.
2. Its only waker, `0x2008e1c4`, is called only from the periodic display service `0x20005c0c`,
   which has no static caller: it is run from an interrupt.
3. Live under the bridge, the parked flag toggles during boot and then stays at 1, so the task is
   never woken, the dispatcher `0x2005b0a0` never runs again, and the builder never re-exports.

(The entry addresses above are corrected from Advance 62's `0x20074800`, `0x2008e1c8` and
`0x2005b0a4`, which an independent static analysis, 24 Nov 2026, identified as
interior/return addresses; the entries are `0x200747fc`, `0x2008e1c4` and `0x2005b0a0`.)

Advance 62 read the interrupt that runs the periodic display service as a cross-CPU "paint
doorbell": the display CPU would acknowledge a paint at `0x20009aec` by clearing `+0xa20` and the
main CPU would be interrupted, so the bridge — which cannot raise an interrupt in the other QEMU
process — could never restart the loop. **That reading is superseded.** The wake is a **local
periodic timer**, not a cross-CPU doorbell. The 7610 session corrected it in Advance 64, and two
independent static analyses, 24 Nov 2026 — one of the main image, one a separate pass of
the wake path — converge on the same mechanism:

- The periodic service that calls the waker is driven by a **local** interrupt, GIC 154. Its
  handler is `0x20005c0c` (installed at `0x20005cc8`); it acknowledges the timer, advances the
  compare register by 8,000, and calls `0x2000b4d4`, which increments a local counter and signals
  processing.
- The `+0xa20` paint request is **polled** from the shared CS2 mailbox: the display loop reads the
  paint flag and yields while waiting (`0x20008da0`). Because the handshake is read from shared
  memory rather than delivered by an interrupt, **no cross-instance interrupt is needed** to carry
  the paint request between the two QEMU processes.

So the bridge does not stall for want of a doorbell it cannot deliver. `RZA1H_SUBCPU3_PAINTACK`
models the acknowledgement's memory half and opens the dispatcher's gate (`+0xa20` = 0 and bit 6
of `0x202014b8`). What was still to settle was the **operate-loop poll/ack gate**: the sequence by
which the local timer tick, the parked flag and the polled `+0xa20` handshake keep the loop
running frame after frame under the bridge, so that a CI-V frequency change shows on screen.
That is settled in the next section, and the successful run there needs no
`RZA1H_SUBCPU3_PAINTACK` at all.

## The operate-loop gate (Advance 67)

The wake was never the problem. Traced live under the bridge with instruction checkpoints (no
breakpoints, no patched code), the main CPU's local waker ran 36,438 times while only one operate
frame was admitted, and the busy test that holds admission back (`0x20074888`) read `+0x8a` = 2
on the shared side. The request for the next frame was present; nobody had told the display CPU
about it.

- **At operate entry the main CPU sets `+0x4e` = 1** (`0x20074814` → `0x200a4ad8`), which turns
  off the display CPU's own automatic frame service.
- **From then on it requests each frame explicitly** (`0x2008e22c` → `0x200a4ac4`): command 1
  into the halfword at `+0x4c`, 1 into `+0x4d`, then bit 14 of `+0x2002`. It lowers the bit at
  frame admission (`0x2008e1f8`).
- **The display CPU consumes the request in an interrupt**, GIC 497, handler `0x2000b504`: it
  snapshots `+0x4c`, clears `+0x4d` and, for command 1, posts its control signal 2
  (`0x2000b4f4`). With only the shared RAM, GIC 497 never fired, and `+0x4d` stayed pending.

This is a board-command notification, distinct from the GIC 154 wake and from GIC 41 (once
called a doorbell; it is the latch-bus DMA's end). Advance 64's account of the wake stands; its broader inference, that polled shared
memory needs no notification at all, was incomplete. How bit 14 reaches the display CPU's
GIC 497 input on the radio (presumably through IC5001) is **inferred**; no schematic net or
logic-analyser capture shows it.

The display machine now polls the `+0x4d` latch every 1 ms of its virtual time and pulses its
own GIC 497 once per assertion. It watches the firmware's own clear of `+0x4d` as it happens,
because a poll that only remembered the last value missed a request the main CPU reasserted in
under 1 ms. The model writes no main-CPU RAM, request bit, paint acknowledgement or digit field,
and nothing in the shared RZ/A1H models changed; the display CPU's own code clears the paint flag
(at `0x20009bb0`), and the main CPU's own invalidations regenerate the request bit.

**What a 100-second paired run showed.** 9,979 admitted operate frames, 258 full rebuilds and 261
firmware paint completions, with the CI-V input stepped from 14.074 MHz to 14.200 MHz at 45 s and
18.100 MHz at 70 s; each time the main firmware updated its frequency word, formatted `+0xbe8`,
and the display CPU drew the new digits (`14.074.00`, `14.200.00`, `18.100.00`, the firmware's
seven-digit format). The screenshot run loaded the complete domain-2 slot, so the faces and art
are Icom's own. Full rebuilds stay **driven by invalidation** (bit 6), not one per frame, and
nothing forces bit 6. Some graphics still show as placeholders, and the last hertz digit is
absent in the format the firmware chose; neither is retouched.

## CI-V on SCIF3, the [REMOTE] port

**Corrected 8 Dec 2026.** Earlier versions of this section called this "the internal CI-V feed":
the frequency, mode and "operate codes" reaching the main CPU from another processor as CI-V
frames over SCIF3. SCIF3 (`0xe8008800`) is the [REMOTE] jack's CI-V port, owned by the main CPU,
and USB CI-V is on SCIF6 (see the note at the top of this page and [civ.md](civ.md)). In the
emulator, `subcpu3.c` stands in for a controller on [REMOTE] and sends CI-V command frames; the
addresses below are the [REMOTE] receive path.

| Stage | Address (1.45) | What it does |
|---|---|---|
| SCIF3 driver | `0x20016620` | main CPU clocks, echo-verified; clock-synchronous vs asynchronous **disputed, under verification** (init `SCSMR=0` reads asynchronous; see [firmware.md](firmware.md)/front-panel) |
| De-framer | `0x2001698c` | `FE <addr> … FD`; accepts a single or double leading `FE`, rejects an `FC`-interrupted frame (`FC` is a reception reset/collision, not an escape; count zeroed `0x20016a24`); keeps frames for the node address `0x98` |
| Per-frame pull | `0x2000ec3c` | copies the first ready receive buffer to a CI-V frame at `0x202030a3` |
| CI-V router | `0x2000e924` | command table `0x20115f00` → handler-descriptor table `0x20116058` |
| Set frequency, command `0x00` | worker `0x2000fefc` | VFO-A `0x20869bc4`; 14.074 MHz lands on every run |
| Mode and filter, command `0x01` | worker `0x2000ffe0` | → `0x20869bc8` |

The SCIF0/SCIF1 handshake is separate and works (Advances 28–30); it is the RF-FPGA link:
command words for both receivers leave on SCIF1, and the four-byte replies come back on SCIF1
for MAIN and SCIF0 for SUB (corrected 25 Dec 2026 from "receivers B and A";
[firmware-implementation.md](firmware-implementation.md#rf-command-words-over-scif1)). The far end of SCIF3 is the [REMOTE] jack, not another chip on the
board ([civ.md](civ.md)).

## Known gaps

- **The frame-request wiring**: the paired machines redraw continuously (Advance 67), but the
  route from the main CPU's `+0x2002` bit 14 to the display CPU's GIC 497 is the model's
  inference, not a traced net.
- **The identity-matched resource bank.** The verified domain-2 fallback set supplies the
  OEM fonts and icons. The upper-bank identity, data source and use on real units remain open.
- **Menus.** Besides the operate screen, the MENU screen and the firmware-update pages have
  been drawn (MENU > SET > SD Card > Firmware Update, the precautions, the file list and the
  final confirmation; **confirmed (emulator)**, 25 Dec 2026). The S-meter needle has been driven
  through the meter and indicator packet (flag `+0x9cc` = 2 to publish, position at `+0x9d8`;
  **confirmed (emulator)**, 25 Dec 2026; the full set of writes and why they favour records at
  `+0x9d4` and `+0x9f8` are on [firmware.md](firmware.md#the-cs2-mailbox-between-the-two-cpus)).
  The other meters and the filter graphics have not been driven.
- **The [REMOTE] controller on SCIF3** is a stand-in that sends the frames the firmware needs.
- **Front panel.** Dial, touch and key bytes can be injected and land in the report at
  `0x208675ea` (raw 55 gave key code 1). Keys and touch reach their handlers: codes 17, 18,
  19, 24, 25, 26, 27 and 28 act on the operate screen, and a touch arrives with its zone id; the
  other codes changed nothing visible (25 Dec 2026), except that code 8 (MENU) opened the MENU
  screen in a later run (**confirmed (emulator)**, 25 Dec 2026). There a single 120 ms tap of it opens MENU (**confirmed (emulator)**, 25 Dec 2026), the same press length as the earlier run, so press length is not the difference. The likely cause is screen state (**inferred**): in the run that opened MENU the operate screen was fully composed, a frequency having been set over CI-V, while the earlier runs had not finished operate. Timing is less likely. The main dial tunes: count changes of +2,
  +2, +20 and −6 moved 14.074000 MHz to .074010, .074020, .074120 and .074090
  (**confirmed (emulator)**). Corrected 25 Dec 2026: earlier versions listed "the main dial does
  not move the VFO digits" here. The CI-V stand-in on [REMOTE] was re-sending "set frequency"
  with every panel frame and undoing each step; the firmware was not at fault
  ([firmware-implementation.md](firmware-implementation.md#10-front-controls-and-display)).
  Written directly into the report, register 13 bit 7 (TRANSMIT) keys the radio and a second
  press unkeys it (**confirmed (emulator)**, 25 Dec 2026); an earlier configuration in which it
  did nothing is explained on
  [firmware-implementation.md](firmware-implementation.md#10-front-controls-and-display) only by
  likely reasons. Still open: what the rest of the key codes are, and what a real front unit
  reports in register 14 (the model writes `0x01`; one configuration read `0x81` at idle, which
  makes 14.0 and 14.7 read as held).
- **Watchdog reset.** A watchdog reset restarts only the main-CPU machine; the display-CPU
  machine keeps running on the old CS2 contents. Stock on the main CPU then idles with its
  operate flag at `0x10` and WOVF still set, and reaches operate (clearing WOVF itself) only once
  the display CPU is reset and CS2 cleared with it (**confirmed (emulator)**, 25 Dec 2026).
  Whether the real board resets the display CPU on a main-CPU watchdog reset is **unknown**
  ([open-questions.md](open-questions.md#hardware)), so the machine does not yet model either
  answer.
- **The SUB VFO** shows 0.000.00; why is **unknown**.
- **S-meter knots.** The synthetic EEPROM record has no usable S-meter knots, so `15 02` reads
  `0000` until the record is fixed (**confirmed (emulator)**). The firmware's path is not the
  cause: at idle MAIN passes every gate of the publisher `0x20066cbc`, and the scale was checked
  at three points with test knots
  ([firmware-implementation.md](firmware-implementation.md#3-receive-chain-control-dual-receiver)).
  A second study, 25 Dec 2026, with knots in the record ran the chain from the RF FPGA's level
  reply to `15 02` and the needle end to end (**confirmed (emulator)**); the knots any emulator
  uses are invented, so its readings are not a radio's.
- **The magenta area** in the screenshots is not a scope failure. It is the colour key of the
  primary RGB565 plane, and the firmware's composite shows the analogue meter artwork there
  (**confirmed (emulator)**; corrected 25 Dec 2026 from "the scope pane is a magenta block").
  The scope pane itself draws (see "A live waterfall"), so it is not a gap of its own; its
  remaining limit is the scope stream's source, under **FPGA** below.
- **FPGA.** No receiver or audio; the scope stream comes from the harness or the bridge, not
  from an RF-FPGA model.
- **Updater and SD card.** The update menus enumerate the card and list its `C:\IC-7610\*.dat`
  files, and Icom's updater runs once the final YES is held: a 0.15 s press never started an
  update, and 2.5 s and 5 s holds started it every time, about 1.7 s after the touch by the
  host's clock (**confirmed (emulator)**, stock Main 1.45 and the stock 1.45 file, 26 Dec 2026).
  The YES arms a 200-tick pending start that a release cancels (**confirmed (static)**). Corrected
  26 Dec 2026: earlier versions said the final YES does nothing here, explained first as the
  screens leaving state `0x2b` and then as an update-file count `0x202004c8` left at 0; both
  were readings of a 0.15 s tap, and `0x202004c8` belongs to another route to `0x2b` that the SD
  path does not use ([../common/firmware/update-mechanism.md](../common/firmware/update-mechanism.md#ic-7610)).
  Corrected 25 Dec 2026 from "No SDHI model, so Icom's updater cannot run".
- **The front-CPU update stage.** With a front version other than `3.01-000` reported, an SD
  update also tries the front CPU, and here that stage fails with "Failed to update FRONT CPU
  firmware", after Main's slot and marker are written (**confirmed (emulator)**, 26 Dec 2026).
  The front model is the likely cause (**inferred**); the real loader protocol is not modelled
  ([front-panel.md](front-panel.md)).
- **The restart after an update.** The updater runs to "Firmware updating has completed. The
  IC-7610 will automatically restart." (after about 100 to 170 s of "Updating MAIN CPU
  firmware", host clock), but the machine does not then restart by itself; the new firmware runs
  only after a power cycle (**confirmed (emulator)**, 26 Dec 2026). What the radio does to restart itself is not
  modelled, and is **unknown** on the IC-7610.
- **External CI-V, USB, LAN, audio.** Not modelled.
- **Flash part.** The main machine models a 16 MiB flash with an ISSI ID (`9d 60 18`); the radio
  has an 8 MiB Eon EN25QH64A. A known correctness bug.
- **EEPROM.** 32 KiB modelled, 16 KiB fitted; the model seeds only the three fields needed to reach
  operate mode, though the main spans are now mapped ([eeprom.md](eeprom.md)). An emulator run
  that also wrote the firmware's All Reset defaults through its four block records kept all 417
  settings and drew the UTC clock line (25 Dec 2026, [eeprom.md](eeprom.md#what-is-mapped-in-ic4211)).
- **Transmit calibration.** The transmit runs used an invented calibration record, so the power
  codes and meter values they produced are not a radio's; only the laws were checked. Times are
  at the emulator's P0φ of 32 MHz.
- **The PMU cycle counter runs fast.** The emulated core's PMU cycle counter counts at about
  1 GHz of virtual time against the RZ/A1H's 400 MHz, so it runs about 2.5× fast
  (**confirmed (emulator)**, 25 Dec 2026). Anything timed with it under emulation, a busy-wait
  or a profile, is out by that factor; the times on this page are taken from the 32 MHz P0φ
  timers instead.
- **Releases.** Only 1.45 has been booted (domain 2 is identical in 1.44 and 1.45).
- **Not on main** (as of 24 Nov 2026). The top-level README then still listed three machines.

## What has been proved with it

- The bootstrap and loader unpack the main image exactly as the real radio does.
- The power-on mechanism: P1_6 low wakes standby on IRQ6, and the handler powers on only if the
  key is still held after 90 ms. The schematic agrees on the pin.
- The operate state and the config-valid check come from the EEPROM, not from code.
- The main kernel is ITRON/RTX-style; the app task is woken by the firmware's own `wup_tsk`.
- CI-V on SCIF3, the [REMOTE] port, reaches the dispatcher and sets VFO-A (first read as an
  internal operate feed; corrected 8 Dec 2026).
- **The screen is drawn by the second RZ/A1H**, from domain 2, with VDC5, OpenVG and FreeType;
  the main CPU feeds it through a dual-port RAM at CS2 `0x08000000`.
- The display ARM image includes the VFO and scope-label fonts. Its enclosing domain-2 slot
  also supplies the fallback label faces, OEM logo and menu-tile graphics.
- The firmware's own palette colours a live waterfall, from real signals, with no code patched.
- The real main-CPU firmware drives the real display-CPU firmware through the modelled link,
  continuously: a CI-V frequency change is redrawn on screen (Advance 67).
- RZ/A1H firmware under QEMU must be debugged under `-icount` with a fixed power-on.
- **The transmit chain, with nothing transmitted** (25 Dec 2026, stock Main 1.45, settings
  seeded from All Reset): the T/R sequence on the wire with its timings, CW with break-in off,
  semi and full, the power and drive laws and every transmit meter law, the thermal inhibit and
  reduction, no trip at SWR 2.0 or infinity, the internal tuner and an external tune cycle
  ([firmware-implementation.md](firmware-implementation.md#4-transmit-sequence-gates-and-protection)).
  The output stage needs `REFULK` held high and the ladder key lines released, or it drops the
  transmit bits.
- **The panel TRANSMIT key keys the radio** (25 Dec 2026, both CPUs running together). Pressing
  13.7 set the request word `0x20200568` to `0xbe03` and the sequencer flags to `0xbe`, and wrote
  `0x80` to `CS2+0x98`. A second press unkeyed it: request `0x4000`, flags `0x40`, `CS2+0x98` =
  `0xc9`. Two idle values have to be right first:
  - The thermal input `CS2+0x70` must read cool. On the radio, channel 4 carries both the
    thermal sensor (mux phase 0) and a ladder key line (phase 1), behind an external multiplexer
    that the display CPU switches from port 10 every eight scans
    ([hardware-reference.md](hardware-reference.md#4-the-rf-path-in-hardware-terms)). A model that does not follow that switch
    gives the thermal slot the ladder's `0x3ff`, which is hot. Every press is then refused and
    unkeyed by the thermal routine
    ([firmware-implementation.md](firmware-implementation.md#10-front-controls-and-display)).
    The keyed run above held `CS2+0x70` at `0x100` directly, not through a modelled
    multiplexer; a model of the switch is still to be written.
  - The ladder lines must idle at `0x3ff`, or the stuck-key indication blocks transmit (above).
- **Stock LAN runs** (25 Dec 2026). The PHY and Ethernet controller are modelled well enough for
  stock 1.45 to bring the link up, take DHCP, accept a remote login and stream receive audio. A
  1 kHz tone on MAIN arrived at the client at 1 kHz (**confirmed (emulator)**;
  [firmware-implementation.md](firmware-implementation.md#6-lan)).
- **Icom's SD updater runs** (26 Dec 2026, the stock 1.45 file). Held YES starts it; it writes
  the inactive slot and switches the marker last, a power cut part-way through the slot write
  leaves the old slot booting, and stock installed over a different main image gives a stock
  slot that boots after a power cycle
  ([../common/firmware/update-mechanism.md](../common/firmware/update-mechanism.md#ic-7610)).
- **Screen captures must read the shown buffer** (25 Dec 2026). The display CPU double-buffers
  the operate plane between `0x205b8000` and `0x2072f000`, and `GR2_FLM2` (`0xfcff770c`) names
  the one on the panel. Reading a fixed address gave an apparent "RF Power (HF) 0%" page at
  idle and a screen that seemed to stop repainting after the first key-up. Both were the back
  buffer; the firmware repainted within 80 ms of each change (**confirmed (emulator)**).

## Disagreements and open points

- **The audio engine runs; receive audio reaches the LAN stream only with a faked session** (25 Dec 2026). With a
  modelled `FRM` clock at 96 kHz and the SSIF DMA streams, `0x20200500` goes to 1 at 1.09 s.
  SSIF0 TX then runs at 192 k words/s, all zero at idle. A 1 kHz tone on MAIN and 700 Hz on SUB
  land in words 0 and 1 of the SSIF0 receive buffer, with words 2 and 3 zero (**confirmed
  (emulator)**). The per-receiver LAN gate `0x2020019b` stays closed because no LAN remote
  session is open: there is no Ethernet model and no client. With the session byte set by hand,
  the MAIN tone passes the pump (**confirmed (emulator)**)
  ([firmware-implementation.md](firmware-implementation.md#7-usb-and-audio)). Before this model
  `0x20200500` stayed 0, because nothing gave the word-select edges that the start routine
  waits for.
- **The "paint doorbell" (superseded 24 Nov 2026, Advance 64).** Advance 62 concluded that the
  operate redraw is clocked by a cross-CPU paint-doorbell interrupt from the display CPU, which the
  shared-memory bridge cannot deliver. That is superseded: the redraw wake is a local periodic
  timer (GIC 154), and the `+0xa20` paint request is polled from the shared CS2 mailbox, so no
  cross-instance interrupt is needed. The 7610 session corrected Advance 62 in Advance 64, and two
  independent static analyses, 24 Nov 2026, converge on the same mechanism (addresses
  `0x20005c0c`, `0x2000b4d4`, `0x20008da0`; see "The redraw wake"). Advance 67 then found that
  the bridge *was* missing an interrupt, only a different one in the other direction: the main
  CPU's frame-request notify, GIC 497 on the display CPU (see "The operate-loop gate"). Advance 62
  was right that an undeliverable interrupt stopped the loop and wrong about which.
- **The Advance 38–53 display model (retracted 24 Nov 2026, Advance 54).** Earlier versions of
  this page said the main CPU renders the user interface into a RAM back buffer at `0x202ccc80`
  and copies changed lines by DMA channel 6 (push `0x20093ab4`) into an 800 × 480 frame buffer on
  CS3 at `0x0c000000`, which the display CPU then scans out; that "OpenVG is never driven"; and
  that `cs3_screenshot.py` shows the screen. **Superseded.** That chain is the main CPU's
  30-second audio recorder: SSIF1 receive, decimated into 48-byte records, captured to CS3 and
  played back to SSIF2, capped at 39,990 records (30 × 1,333). The main image contains no 800 ×
  480 frame size and no VDC5 or OpenVG access; the display CPU (domain 2) drives VDC5 and OpenVG
  itself. Found by an independent static trace of the main image and two in-house probes,
  which agree (`notes/ic7610-emulation.md`, Advance 54), and reconfirmed by an independent static
  analysis, 24 Nov 2026, which traced the ring writer `0x200932ec`, DMA channel 6
  (`0x20093ab4`) and the ~30.5 s capacity from the main image alone. The DMA mechanics themselves
  were measured correctly; only their purpose was wrong.
- **The blank-screen walls (retracted, Advance 54).** Earlier versions explained the blank
  screen in turn as a data gate (sub-CPU panel state at `0x208686c4`, bit 5 of `0x20200569`
  and the array at `0x20866d74` never written), as empty "static shapes" for seven draw-command
  producers (Advance 47), as an uncommitted VFO screen, and as a missing navigation event
  (Advances 52–53). All of these searched for screen drawing on the main CPU, which does none,
  and are withdrawn as explanations of the blank screen. The screen was blank because nothing
  emulated the CPU that draws it. The finding that the slot-14 thread waiting on a semaphore is
  the TCP thread "FmUpdTSv", not a panel consumer, is unaffected (despite its name it is a
  status and handshake service, not an update path; see
  [../common/firmware/update-mechanism.md](../common/firmware/update-mechanism.md)).
- **The "geometry buffers" `0x202c9180`–`0x202cac80`.** Advance 47 read them as UI shapes;
  Advance 49 as SSIF audio ping-pong buffers feeding a scope plotter. With Advance 54 they belong
  to the main CPU's audio path; nothing on the main CPU plots the scope on screen.
- **The 22 Nov reading** (a display task waiting on the command-busy flag, a CS1 panel-page
  feed) and **the handover's two gates (§6)** are superseded as before (Advances 38, 42, 45).
- **The display CPU's name (settled 24 Nov 2026).** The display CPU is the **Sub CPU**, IC6001;
  the Front CPU is IC101, the panel MCU, as Icom's service manual labels them. Agreed with the
  7610 session, Advance 63 (`275d714`); only its verbal update of 24 Nov used "Front CPU". See
  [firmware.md](firmware.md).
- **Domain 2 extraction not on the branch (closed 24 Nov 2026, Advance 63).** Earlier versions
  of this page listed it as a gap: the decoded display image came from scripts in the session's
  scratch area, so the display machine could not be rebuilt from a fresh checkout.
  `extract_container.py` is now committed and the session verified it byte-exact against the
  images it had used.
- **`0x08001bc0`.** `fontfix.c` stands in for font widths the main CPU reads there, and the
  updater writes domain pages there. It is inside the dual-port RAM window, so the widths most
  likely come from the display CPU, and the updater's pages may be going to the display CPU too
  (inferred; see [open-questions.md](open-questions.md)).
- **`0xe800e000` (reconciled 24 Nov 2026).** `cmd_fifo.c` models it as a sub-CPU command FIFO
  (Advance 27); it is in fact RSPI3's base, the scope read port, which
  [../common/hardware/peripheral-map.md](../common/hardware/peripheral-map.md) reads as the scope
  SPI (see [signal-chain.md](signal-chain.md)). An independent static analysis, 24 Nov
  2026, reads the SPI interrupt GIC 162 as the MTU2 compare-D read-completion scheduled on the
  scope path (a local compare of `0xfcff022a` at `0x200a89d4`), not a source-data FIFO-endpoint
  IRQ.
- **SCI peer.** `subcpu_sci.c` is named after the early reading that the SCI's peer is the
  display CPU; the schematic points at the front MCU.
- **Power key IRQ5 or IRQ6.** Settled: P1_6/IRQ6, which the schematic confirms.
- **The internal CI-V feed on SCIF3 (corrected 8 Dec 2026).** Earlier versions of this page
  described SCIF3 as an internal operate feed from a "sub CPU". Firmware study of Main 1.45 shows SCIF3 is the [REMOTE]
  jack's CI-V UART (init `0x20016cc4`), with USB CI-V on SCIF6; `subcpu3.c` therefore stands in
  for an external CI-V controller. The SCIF0/SCIF1 "completion handshake" is the RF-FPGA
  link (commands on SCIF1 for both receivers; replies on SCIF1 for MAIN, SCIF0 for SUB). The SCI "link training" is the front controller's updater, P2_0 is
  `PDV` and P0_4 is `HSK1`. The recorder's playback leaves on SSIF3 transmit, not SSIF2, which is
  never initialised. The SCIF3 passages above now say so; the other points stand as notes.
- **Priority:** Brian asked the 7610 session to get the display working as its priority (22 Nov
  2026). It now draws; the session's next milestone is the running redraw loop.

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| Branch, files, tools, screenshots, ahead/behind counts | `git -C ~/icom-emu log`/`ls-tree feature/7610-fw` at `275d714`, 24 Nov 2026 | confirmed |
| Container extractor; display machine rebuildable from a fresh checkout; resource-flash decoder | icom-emu branch feature/7610-fw at 275d714, `machines/ic7610/tools/extract_container.py`, `machines/ic7610/tools/extract_resflash.py`; `notes/ic7610-emulation.md:3263-3273` (Advance 63) | confirmed (the session's byte-exact check of the three SHA-256 sums); the resource decoder checked against a synthetic package only |
| Boot stages and stubs (main CPU) | icom-emu branch feature/7610-fw at fdc56d4, `notes/ic7610-emulation.md` (Advances 1–25); `machines/ic7610/hw/ic7610.c`, `cs2_fpga.c`, `fontfix.c` | confirmed (emulator) |
| Run commands, `-S` power-on | `machines/ic7610/tools/run.sh`, `verify_wake.py`, `build_flash.py` headers | confirmed |
| Display-machine and bridge commands | usage headers of `disp_cs2_handshake.py`, `disp_screenshot.py`, `disp_waterfall.py`, `disp_bridge.py`, `operate_loop_probe.py`, `build_subst_resflash.py` (same branch) | confirmed |
| Deterministic harness; withdrawn readings | IC-7610 session handover, 23 Nov 2026, §3; `notes/ic7610-emulation.md` Advance 41 | confirmed (emulator) |
| CS3 path is the audio recorder; no frame buffer, VDC5 or OpenVG in the main image | `notes/ic7610-emulation.md:2496-2556` (Advance 54); `notes/ic7610-hardware.md:46-63` | confirmed (static, three independent analyses) |
| Display machine boot facts (trampoline, VBAR, `0xffff0000`, CS2, CS3) | `notes/ic7610-emulation.md:2566-2630` (Advance 55) | confirmed (emulator) |
| Event-block gate; first pixels | same, `:2642-2700` (Advance 56) | confirmed (emulator) |
| Operate screen; internal VFO and scope fonts; domain 3 is not the resource flash | same, `:2731-2805` (Advance 57) | confirmed (emulator) |
| Resource-loader addresses and identity | same, `:2702-2712`, `:2784`; `:2843-2848` (Advance 58) | confirmed (emulator) |
| Resource loader uses the two SFNT faces to draw labels | same, `:2815-2895` (Advance 58), first tested with substitute faces | confirmed (emulator) |
| Official update yields the OEM fallback package and both faces | `machines/ic7610/tools/extract_container.py --verify-v145`; Advance 66 and fresh 1.45 verification | confirmed (loader replay, bytes) |
| Waterfall: stream layout, gates, palette, `+0x1882`, live RF | same, `:2906-3002` (Advance 59) | confirmed (emulator) |
| Main CPU writes the display fields itself; bridge; interlock | same, `:3010-3091` (Advance 60) | confirmed (emulator) |
| Display-VFO record synced; builder; stand-alone re-export | same, `:3102-3161` (Advance 61) | confirmed (emulator) |
| Operate task parks; waker; periodic service | same, `:3163-3238` (Advance 62) | confirmed (emulator) for the park and the waker |
| The redraw wake is a local periodic timer (GIC 154, handler `0x20005c0c`/`0x20005cc8`, signal `0x2000b4d4`), paint request polled from CS2 (`0x20008da0`); not a cross-CPU doorbell | the 7610 session's Advance 64, and two independent static analyses, 24 Nov 2026 (A4 REFUTED, converging) | confirmed (static, two independent analyses); supersedes the Advance 62 paint-doorbell reading |
| Operate-loop gate: `+0x4e` = 1 at operate entry, frame requests via `+0x4c`/`+0x4d` and `+0x2002` bit 14, display-CPU GIC 497 handler `0x2000b504`; 100 s paired run, live frequency changes redrawn | the IC-7610 Emulator session, icom-emu `notes/ic7610-emulation.md` at `f75b252`, `:3372-3481` (Advance 67) | confirmed (emulator); the bit-14-to-GIC-497 wiring inferred |
| CI-V over SCIF3, router, tables | handover §5; Advances 39, 44; `machines/ic7610/hw/subcpu3.c` (header comment) | confirmed (emulator); "internal" withdrawn 8 Dec 2026: SCIF3 is the [REMOTE] port (firmware study of Main 1.45) |
| Advance 38–53 display readings | `notes/ic7610-emulation.md` Advances 38–53 | superseded (Advance 54) |
| Sub CPU = IC6001, Front CPU = IC101 | *IC-7610 Service Manual* S-15418XZ-C1, MAIN unit inside view (PDF page 7), block diagram (PDF pages 77–78); agreed in icom-emu branch feature/7610-fw at 275d714, `notes/ic7610-emulation.md:3245-3254` (Advance 63) | confirmed (Icom's labels) |
| Key codes 17, 18, 19, 24, 25, 28 act on the operate screen (26 and 27 added, and 28 read as the MAIN/SUB VFO swap rather than a focus swap, 25 Dec 2026); touch through `0x202c34c4` with a zone id; dial count reaches the report without moving the VFO (withdrawn 25 Dec 2026: the CI-V stand-in undid each step); SUB VFO 0.000.00; scope pane magenta (withdrawn 25 Dec 2026: the magenta is the primary plane's colour key, over the meter artwork); descriptor-seeded EEPROM keeps 417 settings and adds the UTC line | an emulator run, 25 Dec 2026 | confirmed (emulator); the SUB VFO cause unknown |
| Key code 8 is MENU and opens the MENU screen | an emulator run, 25 Dec 2026, stock Main 1.45 | confirmed (emulator) |
| A single 120 ms tap of code 8 opens MENU, the same press length as the earlier run in which it showed nothing; the difference is likely screen state (operate fully composed after a CI-V frequency set), timing less likely | an emulator run, 25 Dec 2026, stock Main 1.45 | confirmed (emulator) for the tap; the cause inferred |
| A guest watchdog reset restarts only the main-CPU machine; stock idles at operate flag `0x10` with WOVF set until the display CPU is reset and CS2 cleared, then reaches operate and clears WOVF | an emulator run, 25 Dec 2026, stock Main and display images 1.45 | confirmed (emulator); the board's behaviour unknown |
| MENU and firmware-update pages drawn; the file list shows `C:\IC-7610\*.dat`; the final YES does nothing because `0x202014f7` (and `0x20201505`) read 0 at operate; the start gate is static | an emulator run, 25 Dec 2026, stock Main 1.45; a static reading of Main 1.45 for the gate | confirmed (emulator); confirmed (static) for the gate; the incomplete power-on sequence superseded (next row) |
| After the final YES `0x202004bc` reads 0, so the update screens leave state `0x2b` before the operate loop runs `0x200465e8`; the gate is set inside operate, not at power-on | an emulator run, 25 Dec 2026, stock Main 1.45; a static reading of Main 1.45 | confirmed (emulator); confirmed (static) for the call path; "leave state `0x2b`" superseded (next row) |
| The menu enumerates the card and lists the file; YES reaches `0x2008749c`, which posts `0x2b` only if the count `0x202004c8` > 0; the count is 0, so `0x2b` is never posted and `0x202004bc`, `0x202004c8`, `0x202014f7` stay 0 | an emulator run, 25 Dec 2026, stock Main 1.45; a static reading of Main 1.45 for the chain | confirmed (emulator) for a 0.15 s tap; the count as the cause superseded (next row) |
| The final YES must be held: a 0.15 s press never starts an update; 2.5 s and 5 s holds start it every time, about 1.7 s after the touch (host clock), with `0x202004c8` at 0; YES arms a 200-tick pending start (`0x2004b430`) that a release cancels; the earlier dead-YES run was a 0.15 s tap | an emulator run, 26 Dec 2026, stock Main 1.45 and the stock 1.45 file; a static reading of Main 1.45, 26 Dec 2026 | confirmed (emulator); confirmed (static) for the countdown |
| An update shows "Updating MAIN CPU firmware" for about 100–170 s (host clock), then "Firmware updating has completed. The IC-7610 will automatically restart."; the machine does not restart (a model gap) | an emulator run, 26 Dec 2026, stock Main 1.45 and the stock 1.45 file | confirmed (emulator) |
| The update writes the inactive slot and switches the marker at `0x187f0000` last; a power cut after 8 of the Main slot's 64 KiB blocks left the marker untouched and the old slot booted; stock 1.45 over a different main image gives a slot byte-identical to a stock build's, reaching operate after a power cycle | an emulator run, 26 Dec 2026, the stock 1.45 file | confirmed (emulator) |
| With another front version reported, the update's front stage fails ("Failed to update FRONT CPU firmware") after Main's slot and marker are written | an emulator run, 26 Dec 2026, the stock 1.45 file | confirmed (emulator); the front model as the cause inferred |
| The main dial tunes (+2, +2, +20, −6 counts → 14.074010, .074020, .074120, .074090 MHz); the magenta area is the primary RGB565 plane's colour key, with the meter artwork in the composite; `0x20200569` reads `0x40` idle with nothing injected once `KEYI_`, `TRVI` and the ladder lines read as released | an emulator run, 25 Dec 2026, stock Main 1.45 | confirmed (emulator) |
| Transmit chain: T/R sequence and timings, CW break-in, power, drive and meter laws, thermal stages, no SWR trip, internal and external tune | an emulator run, 25 Dec 2026, stock Main 1.45, nothing transmitted, a synthetic calibration record | confirmed (emulator) for the sequence and the laws; no value is a radio's |
| The panel TRANSMIT key keys and unkeys with both CPUs running; `CS2+0x70` must read cool (held at `0x100` in that run), or the thermal routine refuses transmit | an emulator run, 25 Dec 2026, stock Main 1.45, nothing transmitted | confirmed (emulator) |
| The S-meter needle drawn through the CS2 meter packet (`+0x9cc` = 2, position `+0x9d8`); position `min(v·360/16384, 380)` matched stock Main's needle at five levels | an emulator study, 25 Dec 2026, stock Main and display images 1.45 | confirmed (emulator) |
| The emulated PMU cycle counter runs about 2.5× fast (about 1 GHz virtual against the radio's 400 MHz core clock) | an emulator study, 25 Dec 2026 | confirmed (emulator); a property of the emulator, not the radio |
| Flash modelled as 16 MiB, ID `9d6018`; radio has EN25QH64A | `machines/ic7610/hw/ic7610.c`; SM parts list (PDF page 19) | confirmed |
| `0xe800e000` is RSPI3's base, the scope read port; GIC 162 is the MTU2 compare-D read-completion (local compare `0xfcff022a` at `0x200a89d4`), not a FIFO-endpoint IRQ | an independent static analysis, 24 Nov 2026 (scope S01/S02); `machines/ic7610/hw/cmd_fifo.c` (the older FIFO model), Advance 27 | confirmed (static); supersedes the "command FIFO" role |

Credits: both machines, their stubs, the bridge and every finding on this page are the 7610
Emulator session's work on icom-emu (MIT), built on the shared RZ/A1H models that jeskko began for
the IC-7300 and the 7300 session factored into `hw/rza1/`. The independent static trace that
exposed the audio recorder is credited in the session's notes to an independent static analysis. The decoder
`build_flash.py` imports is SQ6EMM's (MIT). The waterfall's test signals were received on the
public KiwiSDR M9PSY.
