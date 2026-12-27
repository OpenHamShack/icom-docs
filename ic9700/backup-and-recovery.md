# IC-9700 backup, safe updating and recovery

The IC-9700 is hard to back up and easy to update. Icom's SD updater writes the new firmware
into the slot that is not running and commits it with one marker write once the slot, the sub
CPU and IC331 are done (before the front unit), so a power cut during an ordinary update leaves
the old firmware running; the 9700 Emulator session has cut power at each step of the slot write
and the radio booted its old slot every time. What it cannot survive is
damage to the 64 KiB bootstrap, which exists once and which an official-to-official update never
writes, and a committed image that crashes, because the stock loader has no fallback. With stock
firmware neither the boot flash nor the EEPROMs can be read without taking the chip off the
board, as far as anyone has shown; JTAG is present (J101) but untried. SQ6EMM's modified firmware
can run an app that copies both to the SD card, so far only in the emulator (below). This page gives the procedures in order,
with the risk of each step beside it. The family analysis is in
[../common/modding/risks.md](../common/modding/risks.md) and the updater's behaviour in
[../common/firmware/update-mechanism.md](../common/firmware/update-mechanism.md); read both
before modifying anything.

> **Warning.** Nothing on this page has been done to a real IC-9700 by this project. The
> desoldering method is SQ6EMM's, from his own radios; the slot behaviour is from the emulator
> and the code. Icom's manual says a power failure during an update "damages" the firmware and
> needs an out-of-warranty repair; the emulator says otherwise for the slot write, but a reset
> while the flash is mid-erase can still stop the CPU booting (see the update page).

## What can be backed up, and how

> **Save Setting is a good settings-and-memories backup; stock firmware cannot back up the
> calibration.** Save Setting writes logical EEPROM `0x00000`–`0x391ff` to the card, about 89 %
> of it: all the memories (channels, satellite, repeater list, call-sign and GPS memories) and the
> five settings blocks. Load Setting restores it to any IC-9700: it checks the model, with no
> serial-number or region lock (**confirmed (emulator, E1.50)**; icom-emu
> `machines/ic9700/notes/eeprom-backup.md` at `1cdb4dc`). What it lacks is the radio's alignment
> and identity: the 206-byte alignment record at EEPROM `0x3fd00`, the destination record, the MAC
> address and the settings signature all lie above `0x39200`, and need another route. No
> documented CI-V command reads the alignment, and the only undocumented ones that read without a
> key (`1A D5`, `1A D6`) return a region code and one ADC value. If the EEPROMs are lost, the
> alignment is lost with them unless an image was taken another way. Details and evidence:
> [eeprom.md](eeprom.md), "What a stock backup covers".

| What | Holds | Method | Risk of the method | Status |
|---|---|---|---|---|
| Settings and memories | logical `0x00000`–`0x391ff`: all memories and lists and the five settings blocks, as a `.icf` file | MENU > SET > SD Card > Save Setting (Basic Manual p. 6-2); Load Setting restores it to any IC-9700 | none | Icom's procedure; coverage **confirmed (emulator, E1.50)**. **Not a calibration or identity backup** ([eeprom.md](eeprom.md)) |
| Boot flash IC181 | bootstrap, both slots, marker | desolder, read twice in a socket with a **3.3 V** CH341A and flashrom (`-c "S25FL127S-64kB"`), require identical dumps and JEDEC ID `01 20 18` | hot-air damage to a dense board; a 5 V programmer exceeds the part's rating | SQ6EMM's method. In-circuit clip reads return `00 00 00`: the unpowered CPU and rail load the bus |
| EEPROMs IC191, IC192 | everything, including the alignment record at `0x3fd00` | desolder and read with an I²C programmer | as above, two more parts | nobody has done it on an IC-9700. An in-circuit read with the CPU held in reset might work on an I²C bus where it fails on SPI, but is untried |
| EEPROMs and boot flash, in place | all 256 KiB of EEPROM (as stored and in logical order), the 16 MiB boot flash, an identity file, a manifest with SHA-256 sums | the 9700 Emulator session's EEBACKUP app for SQ6EMM's v14 firmware: install v14, run the app, copy `IC-9700\Backup\` off the card | installing v14 rewrites the bootstrap once (below); the app itself only reads, through the firmware's own EEPROM request and the flash's read window, and checks 14 firmware routines before it starts | **emulator only**: verified byte for byte against the emulated chips, 23 Nov 2026; never run on a radio (icom-emu `machines/ic9700/apps/eebackup/README.md`, commits `beefd06`, `c152025`) |
| Configuration flash IC331 | DV-DSP images, FPGA bitstream | desolder | as above | not needed for stock radios: the official file carries the same images |
| Front MCU (RL78) | panel firmware, its data flash | cannot be read over `TOOL0` (Renesas's flash protocol has no read) | – | the image is in every update file anyway |
| Any of the above over JTAG | | J101, the RZ/A1H's JTAG: halt the CPU and drive SPIBSC0 or RIIC0 | untried; a wrong pin-out could damage the CPU | the IC-7300's JTAG flasher is written for a different flash part; see [../common/hardware/debug-access.md](../common/hardware/debug-access.md) |

So for most owners the practical backup is the settings file plus a decision, made in advance,
about whether a desolder-level repair is acceptable.

## Updating safely with Icom's updater

| Step | What to do | Risk at this step | If it goes wrong |
|---|---|---|---|
| 1 | Use an official file of your radio's region (E or J). | A J file on an E radio, or the reverse, is refused by a region check in the updater (read from code, not tried). | Nothing is written. |
| 2 | Note the settings signature of your release and the target's ([eeprom.md](eeprom.md)). If they differ, Save Setting in a form the target reads ("Save Form"). | Crossing a signature resets all settings on first boot: any crossing into 1.30 or earlier, and a downgrade. An upgrade to 1.31 or later converts them (emulator). | Load Setting after the update. |
| 3 | Copy the `.dat` to `IC-9700\` on the card (not the root). | None. | |
| 4 | Use a stable supply; do not touch the radio during the update. | A power cut while the inactive slot or the marker is written: the old firmware boots (emulator, all three cut points). A reset while the flash is mid-erase: may not boot at all (Renesas's warning, not tested on a 9700). | Power cycle; if dark, see "Recovery". |
| 5 | MENU > SET > SD Card > Firmware Update; agree; [YES] writes a settings backup; pick the file; hold [YES] for 1 s (Advanced Manual May 2026, §14, pp. 14-2–14-4). | – | |
| 6 | Wait for "Firmware updating has completed"; the radio restarts and powers itself on. | If the DV DSP's version differs, IC331's DSP part (below `0x40000`) is rewritten; if the FPGA's does, the speech data and bitstream above it. Each has one copy. | A unit-version dialog at the next boot (see [firmware.md](firmware.md)) suggests running the same update again (inferred). |

**Downgrades are allowed.** There is no version guard in any release. The cost is the settings
reset on crossing a layout signature. That reset is the All Reset, which keeps the alignment
record, the MAC and the destination, and no reset or conversion path writes the record at all
(icom-emu `machines/ic9700/notes/firmware/05-settings-eeprom-cal.md` §7, §11; **confirmed
(static)**, not run with a seeded alignment).

**Which slot an update leaves you on.** The updater always writes the slot it is not running,
erases and programs only the image's 64 KiB sectors that differ (for E1.50 slot B that is up to
43 sectors, `0x800000`–~`0xAB0000`; the sectors above the image are left alone), then rewrites
the marker to select the slot it wrote, on every update. Installing the same release twice
therefore costs one marker erase and no slot writes, and moves the radio to the other slot, which
already holds that release. Three official updates watched on a real IC-9700 (E1.50), 2 Dec 2026
confirm this on hardware: the landing slot follows the parity of the update count (**confirmed
(radio)**). The same holds after a real upgrade: a second install of the new release overwrites
the slot that still held the old one, so the previous firmware is gone from the flash. This is
the IC-705's rule as well ([../common/firmware/update-mechanism.md](../common/firmware/update-mechanism.md)).

**What an ordinary update never does:** rewrite the bootstrap. All 31 files in the original test corpus carry the
same bootstrap and the updater erases sector 0 only when it differs, so the one unrecoverable
write happens only when installing or removing a custom loader.

## Recovery, in increasing order of difficulty

1. **The radio runs but misbehaves** (wrong language, odd settings, a menu you cannot reach).
   Partial Reset or All Reset from SET > Others > Reset; if the menus cannot be reached, hold PBT
   and V/M and press POWER, or hold them while connecting DC (Basic Manual p. 10-2). Then Load
   Setting. *Risk:* All Reset loses memories that were not saved. *Does not touch* the firmware
   or, as far as the code shows, the alignment.
2. **A unit-version dialog at power-on** ("FPGA/DV DSP/sub CPU firmware version is different",
   "SUB CPU is not working"). The main image and a unit disagree, for example after an
   interrupted IC331 write. Run the SD update again with the same file: the header's versions
   differ from what the unit reports, and the updater rewrites a unit on **any** difference
   (**confirmed (static)**, study 11; the IC331 and sub-CPU write paths have not been exercised).
   A J file cannot repair the sub CPU: J files carry no sub-CPU image. *Risk:* the same
   single-copy write again.
3. **The front panel is dead or shows "Updating FRONT CPU firmware" every time.** The main CPU
   reflashes the RL78 at boot, from the running slot's copy, when its version is wrong
   (`front_cpu_boot_update`, E1.50 `0x2005d658`); if the MCU does not answer at all,
   its `TOOL0` programming line on the display unit is the remaining route. *Risk:* low for the
   automatic path; `TOOL0` needs Renesas's tools and the image from the update file.
4. **A committed image crashes before the menus, with SQ6EMM's loader installed.** Boot the
   other slot with his POWER gesture (below); his loader also falls back by itself when the
   selected slot fails its structural check. The other slot holds the previous firmware only
   until the next update, which writes it. Practise this once while the radio works: users found
   the timing fiddly. *Risk:* none to the hardware. See
   [../common/modding/sq6emm.md](../common/modding/sq6emm.md).

   **The rollback procedure:**

   1. Switch the radio off.
   2. Unplug the DC supply. Users waited 30 s before going on (mikrofale.cafe thread 1296, #67,
      #71).
   3. Press and hold POWER, reconnect DC, and keep holding for more than 3 s (SQ6EMM's README
      says about 5 s, which gives a margin).
   4. Release. If the radio stays off, press POWER to switch it on.

   **Why each condition is there.** "Off" on DC is software standby, not off: the CPU's rails
   stay up while DC is present ([hardware.md](hardware.md), "Power"), so pressing POWER wakes
   the running firmware without a reset and the loader never runs. This is confirmed on a real
   IC-9700 (E1.50), 2 Dec 2026: a POWER off/on keeps the main CPU running and resumes without a
   reset, and only a DC cycle or the watchdog resets it. His loader runs only after a
   real power-on reset, and skips the check after a watchdog reset (the end of an update). It
   reads POWER directly on P1_5, so the key must already be down when DC returns, and held for
   300 samples, about 3 s on a real radio (computed, not timed). A release during that window
   boots the same slot. Nothing flashes or appears on the screen to confirm the switch; check the
   opening screen afterwards (a v14 slot shows "customized by Dawid SQ6EMM"). In the emulator,
   released at 1 s it stayed on slot A; at 3, 5 or 8 s it booted slot B; held for 8 s from
   standby it stayed on A. The emulated check lasts 1.17 s rather than about 3 s, so those
   release times do not carry over to a radio. Why 30 s is enough, and whether less would do, is not settled: the
   emulator does not model the supply dropping out or the supercapacitor (IC-9700 session test
   results (forum claims), 22 Nov 2026, claim 18).
5. **A committed image crashes, stock loader.** The stock loader boots whatever the marker selects
   and never checks it. The fix is the marker: erasing the 16 bytes at `0xff0000` boots slot A,
   writing `SX3913 V0.10-000` boots slot B. That needs the flash off the board (step 6) or JTAG.
   *Risk:* as step 6.
6. **The radio is dark: the bootstrap is damaged** (power lost during a custom-loader install or
   the return to stock). Desolder IC181 (S25FL127S, SOIC-8 208 mil, beside the CPU), read it,
   rewrite sector 0 from the official file's decoded first 64 KiB (or write a whole flash image
   built from the file), check, and solder it back. The emulator's `build_flash.py` builds such an
   image from any official file. *Risks:* board damage from hot air; solder bridges (inspect
   before power-up); a 5 V programmer. The EEPROMs are separate chips and untouched by any of this.
7. **JTAG through J101.** The RZ/A1H's JTAG is live without an unlock on the IC-7300 and almost
   certainly here; a debugger could halt the CPU and rewrite IC181 in place, as the IC-7300's
   rehearsed recovery does. *Status:* untried on an IC-9700; the 10-way pin-out is from this
   radio's own schematic, but no flasher for the S25FL127S on this board exists yet.
8. **Boot mode 4 (eSD).** Untested and unlikely: it needs two strap resistors moved and a loader
   format Renesas do not publish. See [../common/hardware/debug-access.md](../common/hardware/debug-access.md).

## Custom firmware: going on and coming back

Installing SQ6EMM's firmware is an ordinary SD update whose bootstrap differs, so the updater
rewrites sector 0 once: the single moment of real risk. That write is what installs his A/B
loader; nothing else puts it there. Going from E1.50 to v14 in the emulator erased sector 0 and
wrote his loader, and v14 back to E1.50 erased it again and wrote Icom's (icom-emu
`machines/ic9700/notes/bring-up.md`, gate 21, commit `5357e8a`). Going back to stock is the same: any of
the 31 files in the original test corpus restores the stock bootstrap, and that write is again a single-copy sector
0 write. In the emulator, E1.50 → v14 and v14 → E1.50 were both byte-exact, and an E1.50 → E1.50
update wrote no slot sector but still rewrote the marker and switched slots. SQ6EMM's patches change only the main image and the
bootstrap; the sub-CPU, DV-DSP and FPGA images pass through untouched, so they never put IC331 at
risk. See [../common/modding/sq6emm.md](../common/modding/sq6emm.md) and
[../common/modding/patch-pipeline.md](../common/modding/patch-pipeline.md).

## Disagreements and open points

- **"Damaged firmware" after a power cut.** Icom's manual (Advanced Manual May 2026, §14) says a
  power failure during an update damages the firmware. The emulator's cuts during the slot erase,
  the slot write and the marker rewrite all booted the old slot (claim 21). Icom's warning is
  still right for the bootstrap write, for an IC331 write, and for a reset during an erase; it is
  too strong for the slot write.
- **A reset during a flash erase (resolved from the schematic).** IC181, the boot flash, is an
  8-pin S25FL127S (`S25FL127SABMFI10`) with **no RESET# pin**, and its `VCC` (pin 8) is the
  **unswitched `H3R3V` rail** (CPU sheet 10-1, PDF page 74) — the rail that
  [hardware-reference.md](hardware-reference.md) notes stays powered while the CPU is held in
  reset. So a reset neither resets nor power-cycles the flash: an erase already in progress is left
  unfinished in whatever sector it had reached. That is why the warning above is right for an
  erase, and it means Renesas's suggested mitigation — a flash with its own reset line, or cutting
  the flash's power when the CPU resets — is **not** implemented here.
- **"Desoldered or clipped."** SQ6EMM's patcher page says the loader can be recovered with the
  chip "desoldered or clipped"; his own flash note says clip reads fail. Desoldering is followed.
- **No service port.** The SQ6EMM safety review says there is none; J101 is a populated JTAG
  socket. Neither statement has been tested on a radio.
- **"The bootstrap sector is never touched."** icom-emu's IC-9700 note said so for the stock
  updater, which held only because every official release carries the same bootstrap. It was
  corrected in commit `5357e8a`: the updater compares sector 0 like any other and rewrites it
  when it differs, so installing v14 installs his loader and returning to stock rewrites Icom's.
  This page has always said the latter; the source now agrees.
- **SQ6EMM's "about 5 s"** for the slot switch against the loader's roughly 3 s: longer does no
  harm. His README does not say that DC must be unplugged first; without that the gesture cannot
  work (claim 18).
- **The IC331 update path and its recovery** have not been run.
- **Whether a settings file or a downgrade preserves the alignment (resolved statically).** The
  file does not carry it and neither path writes it; see [eeprom.md](eeprom.md). Not run.
- **"One marker write at the end" (corrected).** This page said the updater commits with one
  marker write at the end. In the code the marker follows the sub CPU and IC331 stages and comes
  before the front unit, and when the bootstrap changes it is written straight after the slot,
  before the MD5 check ([firmware.md](firmware.md), "The order of writes"). The emulator's power
  cuts covered the slot erase, slot write and marker rewrite; a cut during the sub-CPU or IC331
  stage, which would leave the old main image with a half-written unit, has not been run.
- **What can be backed up in place.** The page's opening said nobody had shown a way to read the
  boot flash or EEPROMs in place. With stock firmware that still holds; on SQ6EMM's v14, EEBACKUP
  does it in the emulator. Until it has run on a radio, desoldering remains the only route shown
  on hardware, and only SQ6EMM's flash reads at that.

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| Slot write, marker last, power cut at each point boots slot A | IC-9700 session test results, 22 Nov 2026, claim 21; [../common/firmware/update-mechanism.md](../common/firmware/update-mechanism.md) | confirmed (emulator) |
| Writes the slot not running, skips identical sectors, switches slots on every update; same release twice = marker only | IC-9700 session test results, 22 Nov 2026, follow-up on inactive-slot rewrite; [../common/firmware/update-mechanism.md](../common/firmware/update-mechanism.md) | confirmed (emulator) |
| Switch on every update confirmed on hardware; install touches only the image's sectors (E1.50 slot B 43 × 64 KiB, `0x800000`–~`0xAB0000`), not the whole slot | three official updates on a real IC-9700 (E1.50), 2 Dec 2026 | confirmed (radio) |
| Upgrade to 1.31 or later converts settings | IC-9700 session test results, 22 Nov 2026, follow-up on 1.30 → 1.31 settings | confirmed (emulator) |
| Bootstrap identical in 31 releases; sector 0 written only when it differs | icom-emu `machines/ic9700/notes/firmware-versions-diff.md` §2 | confirmed (hashes, erase logs) |
| No downgrade guard; region lock | `firmware-versions-diff.md` §8 | inferred (disassembly) |
| Update procedure, 1 s YES, backup on [YES], power-loss warning | Icom, *IC-9700 Advanced Manual* A7508-2EX-3 (May 2026), §14, pp. 14-2–14-4 | confirmed |
| YES hold = 125 ticks; that this is 1 s | IC-9700 session test results, 22 Nov 2026, claim 20 | confirmed (125 ticks); 1 s inferred: the tick rate has not been measured, and the same constant is 0.5 s on the IC-7300 |
| Save Setting; resets; key combinations | Icom, *IC-9700 Basic Manual* A7508H-1EX-7 (January 2026), pp. 6-2, 8-23, 10-2 | confirmed |
| IC181 part, package, 3.3 V, JEDEC ID, desolder, clip reads fail, flashrom chip name | SQ6EMM, `IC9700_FLASH_LAYOUT.md` (Flash device; Reading), ic705-ic9700-ic905-bring-your-own-firmware a91231f | confirmed (SQ6EMM) |
| Marker values and manual slot switch | SQ6EMM `IC9700_FLASH_LAYOUT.md` (On-flash layout); `machines/ic9700/notes/bring-up.md` gate 21 | confirmed |
| SQ6EMM loader: POWER while connecting DC, structural fallback | internal reverse-engineering notes (the loader disassembly) and §5 (recovery); [../common/firmware/boot-chain.md](../common/firmware/boot-chain.md) | confirmed (disassembly in the review) |
| Rollback needs DC unplugged; "off" is software standby with rails up; loader reads POWER on P1_5 for 300 samples, only after a power-on reset, not after a watchdog reset; no flash; emulated release times | IC-9700 session test results (forum claims), 22 Nov 2026, claim 18; mikrofale.cafe thread 1296, #63, #66, #67, #71; POWER off/on keeps the CPU running and resumes without a reset, a real IC-9700 (E1.50), 2 Dec 2026 | confirmed (disassembly, emulator); the software-standby/no-reset point also confirmed (radio); about 3 s on a radio and the 30 s wait inferred |
| Installing v14 writes his loader into sector 0; returning to stock writes Icom's back | icom-emu `machines/ic9700/notes/bring-up.md`, gate 21, commit `5357e8a` | confirmed (emulator erase logs) |
| Round trip byte-exact; erase counts | IC-9700 session handover, 22 Nov 2026, §2 | confirmed (emulator) |
| J101 pin-out, JTAG live | [../common/hardware/debug-access.md](../common/hardware/debug-access.md) | confirmed (schematic); usability untested |
| RL78 flash protocol has no read | [../common/links/front-panel.md](../common/links/front-panel.md) | confirmed |
| Unit dialogs fixed by re-running the update | the checks in [firmware.md](firmware.md); any difference flags a unit, J files carry no sub-CPU image (icom-emu `machines/ic9700/notes/firmware/11-storage-update.md` §3, §6) | confirmed (static); not run |
| Stock firmware has no calibration backup; Save Setting excludes `0x3fd00`; `1A D5`/`D6` the only key-free reads | icom-emu `machines/ic9700/notes/eeprom-backup.md` (commits `c261fab`, `beefd06`, `ac48470`); `firmware/05-settings-eeprom-cal.md`; `firmware/11-storage-update.md` §9 | confirmed (static; reads also emulator) |
| Save Setting covers `0x00000`–`0x391ff` (all memories and the settings blocks, about 89 %); calibration, destination, signature and MAC outside; Load Setting model-checked, no serial or region lock | icom-emu `machines/ic9700/notes/eeprom-backup.md` (commit `1cdb4dc`) | confirmed (emulator, E1.50) |
| Resets and conversions never write calibration | `firmware/05-settings-eeprom-cal.md` §7, §11 | confirmed (static) |
| Marker after sub CPU and IC331, before the front unit; early when the bootstrap changes | `firmware/11-storage-update.md` §4 | confirmed (static) |
| Front unit reflashed at boot from the running slot | the same, §6.3 | confirmed (static); the dialog confirmed (emulator, gate 10) |
| EEBACKUP | icom-emu `machines/ic9700/apps/eebackup/README.md` (commits `beefd06`, `c152025`) | confirmed (emulator only) |

Credits: the flash-reading method, the slot layout and the custom loader are SQ6EMM's (MIT; cited,
not copied). The power-cut tests, the round trip, the cross-version hashes, the firmware study, the
backup study and EEBACKUP are the 9700 Emulator session's (icom-emu, MIT). The JTAG recovery the last steps refer to was built and
rehearsed by the IC-7300 Emulator session on jeskko's emulator.
