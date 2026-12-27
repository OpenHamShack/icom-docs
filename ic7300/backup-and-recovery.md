# IC-7300: backing up, updating safely and recovering

The IC-7300 is the best-placed radio in the family for recovery, because its main CPU's JTAG port
is on a populated socket (J491) and is live from power-on. Through it, a small flasher loaded into
RAM can read and rewrite the whole 8 MiB boot flash with the chip in place. That route has been
rehearsed every night in the emulator and **never yet on a real radio**; its pin-out is now
confirmed from the IC-7300's own service manual, but has not been metered on a radio. Everything else follows from what each memory holds and who can write it: the
boot flash can be dumped and restored; the EEPROM holds the one thing nobody can recreate, the
factory alignment; the DSP's own flash and the panel MCU cannot be read from the main CPU (each has a programming
header of its own, J901 and J301, but neither route has been tried). This page is the
owner's procedure: what to back up and how, how to update without risk, and what to do for each
way the radio can fail, with the risk stated beside each step.

The family-wide account of what can brick a radio is
[../common/modding/risks.md](../common/modding/risks.md), and the step-by-step effect of a power
cut at each moment of an update is in
[../common/firmware/update-mechanism.md](../common/firmware/update-mechanism.md), "What an
interruption does". The full JTAG procedure, with probe wiring and OpenOCD configuration, is icom-emu
`docs/RECOVERY-IC7300.md`. This page does not repeat them; it puts them in order for this radio.

## What each memory holds, and whether you can back it up

| Memory | Holds | Back it up by | Restore it by | Notes |
|---|---|---|---|---|
| Boot flash IC391 (8 MiB) | bootstrap, slots A and B, marker | JTAG dump (chip in place), or desolder and read | JTAG write, or a programmer; slots also by Icom's SD update | a full dump also captures whichever slot is not running |
| EEPROM IC351 (16 KiB) | settings, memories, meter calibration, diode scan | desolder and read; Save Setting for settings only | write the chip back (desoldered); Load Setting for settings | the only per-radio data that cannot be recreated |
| DSP flash IC902 (4 MiB) | DSP program, announcer audio, FPGA bitstream, a store at `0x28000` | **no route**: only the DSP can read it, over its link | Icom's SD update re-sends the three images | if the `0x28000` store holds calibration, nothing can back it up |
| Panel MCU IC501 | panel firmware, touch calibration | **no route**: the RL78's programming protocol has no read | none known | never written by an update |
| RTC IC381 | clock | — | set the clock | |

## Before any work: the backup, in order

| Step | How | Risk | If it goes wrong |
|---|---|---|---|
| 1. Save settings to SD | SET > SD Card > Save Setting (Full Manual, p. 8-4); from 1.40 the update screen also offers it | none | — |
| 2. Note the versions | SET > Others > Information > Version (p. 15-2) | none | — |
| 3. Open the radio and fit a 0.5 mm 10-way FFC and breakout to J491 | see `docs/RECOVERY-IC7300.md`, "What to buy"; pin 1 is the end marked with a triangle on the layout, towards IC351 (service manual, PDF page 53) | handling damage; the socket is next to the CPU | stop; nothing has been driven |
| 4. Check the pin-out before connecting the probe: pin 1 to pin 10 ≈ 3.3 V powered; unpowered, to pin 10: pins 4 and 5 about 10 kΩ, pin 8 about 100 kΩ; pins 3, 6 and 7 about 10 kΩ to pin 1; pin 2 pulled up through IC371's 10 kΩ | multimeter | the pin-out is from the IC-7300 schematic (service manual, PDF pages 23, 64) but has not been metered on a radio; a reversed cable swaps the ends | if any reading disagrees, stop. Do not connect a probe to a socket that does not meter as expected |
| 5. Connect a 3.3 V probe; VREF as sense only; nSRST open-drain | Olimex ARM-USB-TINY-H, J-Link EDU Mini, or a bare FT2232H at 3.3 V. `RESET` (pin 2) is pulled up by R371 and shorted to ground by S371, so the probe must only pull nSRST low, never drive it high. The Olimex and J-Link configurations already do; a bare FT2232H needs the guide's `ftdi layout_signal nSRST -oe 0x0020` with `ftdi layout_init 0x0018 0x001b` | a 5 V probe, or one that powers the radio through VREF, can damage the CPU; a push-pull nSRST fights R371 and is shorted by S371 | none for a damaged CPU: check the probe's I/O voltage with a meter first, and do not press S371 with a push-pull probe attached |
| 6. `jtag_flash.py id`, then `dump` twice, `cmp` | icom-emu `tools/recovery/jtag_flash.py` | none to the radio; reads only | a wrong IDCODE means wiring or orientation; a mismatch between dumps means do not write anything |
| 7. Keep both dumps and their `.sha256` on two disks | | — | — |
| 8. EEPROM image (optional, bench work) | desolder IC351, read it with a 3.3 V 24C-mode programmer, also read the Identification Page at `0x58`; resolder | heat damage to a dense board; clip-on probing of this chip's bus has already lifted a pad on one radio | inspect for bridges before power; the JTAG I²C read that would avoid desoldering is **not built** |

Steps 3–7 are worth doing once, on a working radio, before any modification. A dump taken from a
working radio turns every later failure of the boot flash into a write-back.

## Updating with Icom's files

The procedure is Icom's (Full Manual, §15, pp. 15-2 to 15-6). The IC-7300-specific points:

| Point | Why |
|---|---|
| Format the card **in the radio** and put the `.dat` in the `IC-7300` folder, with no other `.dat` beside it | the file list shows every container in the folder by name, so the wrong release can be chosen. Touching the file checks its magic, its trailer (the model code `37 65`) and that its header versions are digits, and shows "Illegal Data." otherwise, before the YES page and with nothing written (emulator; IC-7300 session test results, 23 Nov 2026, H1). That refuses another model's file or a damaged one, not another IC-7300 release |
| Accept the settings-backup prompt (from 1.40) | a downgrade, or an interrupted settings conversion, wipes the settings |
| Hold [YES] for 1 second to start | Icom's instruction (p. 15-5) |
| Let "Checking the file." finish | this is the MD5 check of every part of the file, and it runs before anything is written: a file that fails it gives "Illegal Data." and the radio is untouched (emulator, H1) |
| Do not interrupt: about 15 s for the main CPU and 29 s more for the DSP/FPGA if they change | the on-screen messages; see below for what an interruption does |
| Expect "Updating DSP/FPGA firmware" only from 1.11–1.13 | the DSP and FPGA images have not changed since 1.13 and 1.14; later updates rewrite the main CPU's slot only. The stage runs for each component whose version in the file's header differs from what the DSP reports (H1) |
| Do not cross the 1.11 boundary unless you must | 1.11's bootstrap differs from every later one, so going to or from 1.11 rewrites the single-copy bootstrap |
| Going down rather than up resets everything | an older release that finds a newer settings layout writes its own defaults ([eeprom.md](eeprom.md)); use Save Form to carry settings down |

**What an interruption does on this radio**, in short:

| Moment | Result |
|---|---|
| While the new image is written to the inactive slot | the marker has not moved: the old firmware boots. Run the update again |
| While the marker is written | an erased or partial marker selects slot A; both slots are bootable at that point |
| While the DSP writes its own flash | on an ordinary update the marker has not moved, so the old main firmware boots (emulator). After an update that changed the bootstrap, the marker has already moved: the new main firmware boots with the old DSP/FPGA images and shows "DSP/FPGA firmware is wrong version" (emulator, H2). Either way the DSP's handling of a part-written flash was not traced; run the update again from the SD card |
| While the bootstrap is rewritten (1.11 crossings, modified files only) | **dark radio**: JTAG recovery |
| Any reset while the boot flash is mid-erase | may not boot until the flash finishes or is power-cycled: Renesas's warning for serial-flash boot. A full power cycle is the first thing to try |

## Modified firmware

Patched images (the GM4BRI logo is the worked example,
[../common/modding/patch-pipeline.md](../common/modding/patch-pipeline.md)) and jeskko's homebrew
loader ([../common/modding/homebrew-sdk.md](../common/modding/homebrew-sdk.md)) install through
Icom's own updater. Three rules keep that safe:

- **Leave the bootstrap byte-identical** to the release the patch is built on. Then the updater never
  writes sector 0, and the IC-7300's early marker never applies. With a changed bootstrap the
  updater writes sector 0 first and commits the marker straight after the slot, before the
  DSP/FPGA stage; an interruption then leaves either a dark radio or a new main image with old
  DSP/FPGA images (emulator, H2; [../common/modding/risks.md](../common/modding/risks.md)).
- **Dump over JTAG first** (steps 3–7 above). A patched image that commits but crashes before the
  menus appear locks out the SD updater, and the stock bootstrap has no fallback and no slot-select
  key.
- **Keep a stock `.dat` of the same release on the card** to go back.

One such install has been reported on a real radio. zarthur records that an owner installed a
1.42 image with one menu label changed and its MD5 recomputed, through Icom's updater, and that
it restarted, ran and received normally; it left the bootstrap alone, as the first rule asks.
Neither a return to stock nor recovery from a failed boot was tried (zarthur
`research/first-custom-boot.md`; HB-7300 `docs/related-work.md`). **Reported (zarthur, via
HB-7300 related-work.md)**: one radio, one owner, one file.

SQ6EMM's A/B loader, which adds a power-on slot switch, exists for the IC-9700 and IC-705, not the
IC-7300 ([../common/modding/sq6emm.md](../common/modding/sq6emm.md)). jeskko's homebrew loader adds
no fallback either.

## Recovering, by symptom

| Symptom | Most likely cause | What to do | Risk |
|---|---|---|---|
| Boots, but the new firmware misbehaves | a bad release or patch | run the SD update with a known-good `.dat`; or Load Setting after an All reset | low |
| Screen garbled or settings strange after a downgrade | an older layout reading newer data | All reset (or CLEAR + V/M at power-on), then Load Setting from a file saved in that release's format | low; resets settings |
| "DSP/FPGA firmware is wrong version. Retry updating the firmware." at boot | the main image and the DSP-side images disagree (an interrupted DSP phase, or an old main image with a newer DSP) | close the dialog: the radio runs, and MENU > SET > SD Card > Firmware Update can still be reached. Run the update again with a release from 1.13 on (message and menu **confirmed** in the emulator, 1.42 main with 1.11's DSP/FPGA identity; a full re-update from that state not yet run; claim 7). Owners have reported the message going away after a few full power cycles (**reported (HB-7300)**, `docs/recovery.md`, from a RadioReference forum thread). The code makes that unlikely: the check runs at every boot against versions the DSP and FPGA report afresh, so a power cycle clears it only if what they report changes, not if the DSP really holds other versions (**confirmed (static)**, H4). A few power cycles cost nothing, but the update is the fix; if you have the radio in this state, test 7300-T2-02 records what it does | low |
| Meters read wrong (S-meter stuck, power wrong) after a reset or downgrade | meter calibration block lost or zeroed | restore the EEPROM image; failing that, Icom service or realignment | **high** without an EEPROM backup |
| Dark screen, no splash, after an update or patch | bootstrap damaged, or the selected slot is bad | JTAG recovery, below | see below |
| Dark screen, nothing ever touched | power supply, fuse, or hardware | not a firmware problem | — |

## JTAG recovery of a dark radio

With the probe connected as in steps 3–6:

| Step | Command (icom-emu) | Risk | If it goes wrong |
|---|---|---|---|
| 1. Dump the dark radio twice | `jtag_flash.py dump …` | none; it shows what is broken and saves the slot that was not being written | — |
| 2. Decide what to write | best: your pre-failure dump. Otherwise splice: this radio's dump with only the damaged part (usually `0x0`–`0xffff`) from `build_flash.py <release>.dat` for the same release | writing the wrong image | the radio is no worse than before; write again |
| 3. If the active slot is also bad | restore slot A (`0x10000`–`0x3fffff`) from the release and set the marker at `0x7f0000` to anything but `SX3765 V1.00-003`, so slot A boots. To go back to the previous slot when slot A is still good, erasing the 4 KiB marker sector is enough: `jtag_flash.py erase --addr 0x7f0000 --len 0x1000` (confirmed in the emulator, H6) | as step 2 | as step 2. This is the IC-7300's only "slot select": there is no key for it. To undo it, write the whole sector back as it was (the 16-byte tag, then `ff`); `jtag_flash.py` writes whole 4 KiB sectors only and refuses a 16-byte write |
| 4. Preview | `jtag_flash.py write --dry-run <image> --backup <dump>` | none | — |
| 5. Write and verify | `write`, then `verify`; only differing 4 KiB sectors are erased | power lost between "erasing" and "verify ok" | **leave the power on** and run `write` again; it picks up what still differs |
| 6. Quit OpenOCD, unplug the probe, power-cycle | | — | if it is still dark, dump again and compare with what you wrote |

The tool refuses an image whose first 64 KiB does not look like a bootstrap, and refuses to write
unless `--backup` names a dump whose hash still matches. **Untested on a real radio:** OpenOCD's
reset-halt on the RZ/A1H, the byte order of 32-bit reads from the SPI controller (the tool checks it
against the XIP window before writing), the SPIBSC module-clock bit, and real JTAG speeds (expect
30 s to 3 min for a full dump).

**Fallback: desolder IC391** and use a 3.3 V CH341A with flashrom, which knows the EN25Q64. Read
twice and compare before writing. The common black CH341A drives 5 V unless modified; in-circuit
clips usually fail because they power the whole 3.3 V rail. The chip's footprint has not been
checked against a real board.

HB-7300 (`docs/flash-backup-restore.md`) offers an in-circuit clip as the first route: hold the
CPU in reset by grounding J491 pin 2 (`RESET`) to pin 10, so that it stops driving the flash
lines, then read the chip twice with a clip, flashrom and a 3.3 V programmer, and write back the
same way. The schematic makes the reset half safe. J491 pin 2 is `RESET`, driven by IC371
(NJU7704, an open-drain output pulled up by R371, 10 kΩ) and by S371, which shorts it to ground;
grounding pin 2 to pin 10 therefore does exactly what pressing S371 does. IC371 also holds
`RESET` low on its own while the 3.3 V rail is below about 2.8–3.0 V (the detector's 2.8 V,
possibly behind a divider; see [hardware.md](hardware.md), "Power"). It
does nothing about the programmer having to feed the rest of the 3.3 V rail, which is why clips
have failed on the IC-705. Whether it gives clean reads on an IC-7300 is **reported (HB-7300),
not yet tested**, by HB-7300's own account as well as here; the emulator cannot decide it. The
bench procedure, on a spare main unit only, is test 7300-T3-01 in
[../common/tools/real-radio-tests.md](../common/tools/real-radio-tests.md). Give flashrom the chip
name `EN25Q64` and expect JEDEC ID `1C 70 17`: IC391 is an Eon EN25Q64, not the Winbond W25Q64
HB-7300 names (see "Disagreements"). Its two other routes are this page's: JTAG through J491 (its
wiring list matches the pin-out in [hardware.md](hardware.md)), and desoldering.

## Routes that do not exist, or are untested

- **No SD-card recovery** once the bootstrap is gone: the updater is part of the firmware the
  bootstrap would have loaded.
- **Boot mode 4 (eSD): unlikely.** The RZ/A1H can in principle boot a loader from SD host
  channel 0 if two strap resistors are moved, but Renesas mark eSD boot "not currently supported"
  and do not publish the loader format. The slot **is** on mode 4's pins: the schematic puts it on
  SDHI0, P4_8–P4_15, which includes the P4_10–P4_15 that mode 4 reads (service manual, PDF
  page 64), correcting an earlier reading here that it was not. That a booted 1.42 leaves P4_10 out
  of its SD function says only how the firmware drives the card, not how the boot ROM would. Mode 4
  was not modelled in the emulator. Treat it as unlikely, on Renesas's word alone (claim 10). See
  [../common/hardware/debug-access.md](../common/hardware/debug-access.md), "Boot mode 4".
- **No tried recovery of the DSP flash** except by Icom's update, which needs a running main CPU.
  The main unit does carry J901, a 10-way socket on IC902's SPI bus (`SPDO`, `SPDI`, `SPCK`,
  `SPCS`, ground; service manual, PDF page 66), the same JST 10FLT-SM2-TB part as J491, which looks
  like a factory programming port. Using it would need the DSP kept off the bus by holding
  `DRESD` low, and `DRESD` also drives IC902's write-protect pin, so that same reset
  write-protects the flash: reading through J901 should work, writing would need WP released
  separately. Untested, and not part of any procedure here (**inferred**).
- **No backup of the panel MCU.**

## Disagreements and open points

- **J491's pin-out and pin 1 (settled from the manual).** The pin-out matches the IC-9700's, the
  values are R491 4 × 10 kΩ, R492 100 kΩ and R493 10 kΩ, and pin 1 is at the layout's triangle
  (claim 4, [open-questions.md](open-questions.md); [hardware.md](hardware.md), "J491 pin-out").
  Metering a real socket is still the check before connecting a probe.
- **Whether Save Setting includes any calibration**: unknown; assume not.
- **DSP-phase interruption**: which main image boots afterwards is now known (the old one on an
  ordinary update, the new one when the bootstrap changed; H1, H2), and the visible result (the
  wrong-version dialog, after which the update menu still works) is confirmed (claim 7). What the
  DSP does with a part-written flash is untraced.
- **The wrong-version message clearing after power cycles (HB-7300).** Untestable in the
  emulator. The boot check reads the DSP's answers afresh each time, so the report can be true
  only if those answers change between boots (H4, static). Open until a radio in that state is
  seen (test 7300-T2-02).
- **Whether a downgrade erases the meter calibration**: not in the emulator, where the `0x3ec0`
  block came through 1.42 → 1.14 and 1.42 → 1.30 byte-identical (see [eeprom.md](eeprom.md));
  not yet tried on a radio, and whether the older release reads the block as written is untested.
- **Phase 0**, a real-radio SD update of a repacked file, and the first real JTAG session, are both
  still to be done by this project. zarthur reports one real-radio install of a modified file
  (above); it does not cover a return to stock.
- **The boot-flash part (HB-7300).** HB-7300 calls IC391 a Winbond W25-series part and takes it to be a
  W25Q64, inferred from the marker's address and the opcodes its driver uses
  (`docs/flash-backup-restore.md`, `docs/hardware.md`). The parts list names an Eon EN25Q64-104HIP
  (service manual, PDF page 22), and zarthur reads the same from the manual
  (`research/hardware.md`). Both are 8 MiB parts with the same basic commands, so HB-7300's
  procedure works either way, but flashrom must be given the right chip name: read the JEDEC ID
  first, as HB-7300 itself advises. This page follows the parts list; the 7300 Emulator session's
  review of HB-7300's route does the same (`EN25Q64`, `1C 70 17`; H5).
- **The bootstrap window (HB-7300; resolved, 23 Nov 2026).** HB-7300's `docs/recovery.md` says
  the bootstrap is rewritten first on every update, so that every update has a dark-radio
  window. This page said only updates that change the bootstrap do. The emulator settled it: a
  stock 1.41 → 1.42 update erased nothing in sector 0 and wrote the marker last, while a file
  with a changed bootstrap had sector 0 written first and the marker committed before the
  DSP/FPGA stage (IC-7300 session test results, 23 Nov 2026, H2). HB-7300 agrees that a write
  into the inactive slot is safe, and that a broken but correctly sealed image is committed.
- **Reverting by rewriting the marker (HB-7300; confirmed, 23 Nov 2026).** HB-7300 suggests
  un-flipping a bad update by rewriting only the marker block. That is this page's JTAG step 3
  seen from the other side, and the emulator has now done it: after a 1.41 → 1.42 update into
  slot B, erasing the 4 KiB sector at `0x7f0000` with `jtag_flash.py` booted 1.41 from slot A,
  and writing the sector back booted 1.42 (IC-7300 session test results, 23 Nov 2026, H6). The tool writes whole 4 KiB sectors only, so "the marker block"
  means the whole sector (HB-7300's 64 KiB block contains it).

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| JTAG procedure, tool behaviour, rehearsal, untested points, CH341A fallback | icom-emu `docs/RECOVERY-IC7300.md`; `tools/recovery/rehearse.sh` (nightly) | rehearsed in the emulator only |
| J491 pin-out, pull values and pin 1 | IC-7300 Service Manual (S-15218XZ-C1), PDF pages 23 (R491–R493), 53 (layout), 64 (MAIN-2); icom-emu `docs/RECOVERY-IC7300.md`, "J491 pinout" (commit `2a8516b`), checked against step 4 here on 24 Nov 2026 and agreeing in every pin and pull | confirmed (manual); not metered on a radio |
| JTAG live with no unlock (BSCANP pulled down by R311, 10 kΩ) | `notes/hardware-debug-access.md` (jeskko); IC-7300 Service Manual (S-15218XZ-C1), PDF pages 23, 64 | confirmed (static + schematic) |
| J901 on IC902's SPI bus, the same part as J491; IC902 WP on `DRESD` | IC-7300 Service Manual (S-15218XZ-C1), PDF page 66; icom-emu `notes/hardware-debug-access.md`, J901 section (commit `14a7107`) | confirmed (schematic); use as a recovery route inferred |
| `RESET` pulled up by R371 and shorted by S371, so nSRST must be open-drain; bare FT2232H config `-oe 0x0020`, init `0x0018 0x001b`; Olimex and J-Link fine as shipped | icom-emu `docs/RECOVERY-IC7300.md`, "OpenOCD" (commit `2a8516b`); IC-7300 Service Manual (S-15218XZ-C1), PDF page 64 | confirmed (schematic); not tried on a radio |
| Bootstrap unchanged 1.12–1.42; updater skips unchanged blocks | `machines/ic7300/notes/firmware-versions-diff.md` §2; [../common/firmware/boot-chain.md](../common/firmware/boot-chain.md) | confirmed |
| Interruption outcomes; marker before the in-write MD5 compare when the bootstrap changes | [../common/firmware/update-mechanism.md](../common/firmware/update-mechanism.md) | confirmed (code + emulator) |
| Reset during erase may stop the boot | Renesas, *RZ/A1H Group, RZ/A1M Group User's Manual: Hardware*, R01UH0403EJ0700 Rev. 7.00, §3.6.3, p. 3-9 | confirmed (chip); not observed on a radio |
| Update procedure, card format, 1 s [YES], "never turn off" | Icom, *IC-7300 Full Manual*, A7292-4EX-11, §15, pp. 15-2 to 15-6 | confirmed |
| On-screen stages and timings | [../common/firmware/update-mechanism.md](../common/firmware/update-mechanism.md) (a video of a real radio matched to the code) | confirmed |
| Backup prompt from 1.40 | Icom, *IC-7300 Firmware Update Information*, V1.40/1.41 sheet (A7292-10EX-2), p. 6 | confirmed |
| Downgrade resets settings; Save Form | [eeprom.md](eeprom.md); Full Manual, pp. 8-4, 12-13 | confirmed |
| No read path to IC902 or IC501 | [../common/links/dsp-protocol.md](../common/links/dsp-protocol.md); [../common/links/front-panel.md](../common/links/front-panel.md) | confirmed |
| Wrong-version dialog text; update menu reachable afterwards | IC-7300 session test results, 22 Nov 2026, claim 7 | confirmed (static + emulator) |
| Mode 4 unsupported; IC-7300 SD slot on P4_8–P4_15 | Renesas R01UH0403EJ0700, §3, note 1, p. 3-1; IC-7300 Service Manual (S-15218XZ-C1), PDF page 64; IC-7300 session test results, 22 Nov 2026, claim 10 | confirmed |
| Pad damage from clipping the EEPROM bus | icom-emu `notes/ic7300-hardware.md`, IC351 row | confirmed (jeskko's account) |
| In-circuit clip read with the CPU held in reset through J491 pin 2 | HB-7300 `docs/flash-backup-restore.md`, Route A | reported (HB-7300), not yet tested |
| Wrong-version message clears after a few power cycles | HB-7300 `docs/recovery.md`, "Recovery options", citing a RadioReference IC-7300 thread | reported (HB-7300), not tested; untestable in the emulator (H4) |
| A display-only modified 1.42 installed and run on a real radio | zarthur `research/first-custom-boot.md`; HB-7300 `docs/related-work.md` | reported (zarthur, via HB-7300 related-work.md) |
| Magic and trailer checked before writing | zarthur `research/updater-emulation.md`; HB-7300 `docs/modding-feasibility.md` | reported (zarthur, HB-7300); since confirmed (next row) |
| Magic, trailer and digit-only header checked on touching the file; MD5s checked at "Checking the file." before any write; header versions choose the DSP/FPGA stage | IC-7300 session test results, 23 Nov 2026, H1 | confirmed (emulator) |
| Stock update leaves sector 0 alone and writes the marker last; a changed bootstrap commits the marker before the DSP/FPGA stage | IC-7300 session test results, 23 Nov 2026, H2 | confirmed (emulator) |
| Erasing the marker sector boots slot A; restoring it boots slot B; whole 4 KiB sectors only | IC-7300 session test results, 23 Nov 2026, H6; icom-emu `notes/firmware-update.md` (commit `cb58640`) | confirmed (emulator) |
| Boot check of the DSP/FPGA versions on fresh answers, every boot | IC-7300 session test results, 23 Nov 2026, H4 (`0x2002a3c0`) | confirmed (static) |
| IC391 EN25Q64, `1C 70 17`; J491 pin 2 `RESET` from IC371 (open-drain, R371) and S371; `RESET` low below about 2.8–3.0 V | IC-7300 session test results, 23 Nov 2026, H5; IC-7300 Service Manual (S-15218XZ-C1), PDF pages 22, 64 | confirmed (manual) for the parts and wiring; the rail threshold unknown (see [hardware.md](hardware.md)) |
| IC391 is a W25Q64 | HB-7300 `docs/flash-backup-restore.md` | contradicted by the parts list |

Credits: the JTAG analysis is jeskko's; the recovery tool and procedure are the 7300 Emulator
session's (icom-emu, MIT). The boot-mode warnings are Renesas's. The update procedure is summarised
from Icom's Full Manual. The in-circuit route, the power-cycle report and the comparison of brick
windows are from VK3TR's HB-7300 (no licence; paraphrased, not copied); the real-radio install
and the magic/trailer check are zarthur's (`ic-7300_firmware`, MIT). The tests of HB-7300's
claims (H1–H6) are the 7300 Emulator session's. See
[../SOURCES.md](../SOURCES.md).
