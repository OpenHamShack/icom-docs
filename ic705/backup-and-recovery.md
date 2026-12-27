# IC-705 backup, safe updating and recovery

An IC-705 has no service port, no USB recovery mode and no known working JTAG route. Everything
that can be backed up or restored without opening the radio goes through the microSD card and
the running firmware: the Save Setting file and Icom's firmware updater. If the radio will not
start far enough to show its menus, the only proven way back is to **desolder the boot flash**
and program it on the bench. Fortunately the design makes that rarely necessary: the two
main-image slots mean a power cut during an ordinary update is survivable, and the single-copy
bootstrap has never changed in 24 official releases, so an official-to-official update never
rewrites it. The dangerous writes are the ones that change the bootstrap, which only SQ6EMM's
custom loader (going on, or coming off) does.

The family picture, with every failure for every radio, is in
[../common/modding/risks.md](../common/modding/risks.md); how the updater works in
[../common/firmware/update-mechanism.md](../common/firmware/update-mechanism.md); the flash and
EEPROM parts in [../common/hardware/flash-eeprom.md](../common/hardware/flash-eeprom.md). This
page is the IC-705's procedure, with the risk beside each step.

## What there is to back up

| Store | Part | Size | Unique to this radio? | Can it be rebuilt from Icom's files? |
|---|---|---|---|---|
| Boot flash | IC704 IS25LP128F | 16 MiB | the slot marker and the opening picture (`0xfc0000`) only | yes, for bootstrap, both slots and fonts (inferred: the stock layout is the decoded file plus a second slot copy; never tried on a radio) |
| FPGA/DSP flash | IC553 IS25LP016D | 2 MiB | no (inferred) | yes: it is the `dsp` domain of the file |
| Settings EEPROMs | IC705, IC706 GT24C1024 | 2 × 128 KiB | **yes**: settings, memories, and the factory calibration | settings and memories from a Save Setting file; **calibration: no** |
| Sub CPU flash | inside IC901 STM32L051 | 64 KiB | no (inferred) | E files carry it; J files do not |
| WLAN module flash | inside IC1101 CC3120MOD | 4 MiB | possibly (MAC address, network settings) | the service pack is in the file; the rest is not |
| Bluetooth module | IC1131 HRM1016 | — | pairing data, its own firmware (1.12 or 2.01) | **no**: no update file carries it |
| GPS module | on the DISPLAY unit | — | almanac backup | not in the file |

So the one irreplaceable thing in an IC-705 is the contents of the two EEPROMs. A dead boot flash
can in principle be rebuilt from an official file; lost calibration cannot be rebuilt without
Icom's alignment procedure and equipment.

## Backing up, step by step

| Step | How | Risk | If it goes wrong |
|---|---|---|---|
| 1. Save Setting | SET > SD Card > Save Setting > New File; keep the `.icf` (about 590 KB) off the card too | none | — |
| 2. Note the radio's state | serial-number prefix (#12 … #37, #31 J) and SET > Others > Information > Version (main, sub CPU, DSP, FPGA, DV DSP, GPS, Bluetooth, WLAN) | none | — |
| 3. Read the EEPROMs | desolder IC705 and IC706 and read each with a programmer that supports the GT24C1024; read twice, compare. An in-circuit read with the CPU held in reset has not been tried | hot-air damage; mixing up the two chips (they are not interchangeable: each carries its own version record) | re-seat and read again; label the chips before removal |
| 4. Read the boot flash | desolder IC704; read it twice in a socket with a **3.3 V** CH341A and flashrom; require identical dumps and JEDEC ID `9D 60 18` | hot-air damage to a dense board; a 5 V CH341A exceeds the part's rating; **in-circuit clip reads fail** (RDID reads `0x00`) | check the programmer's voltage with a meter first; on a bad read, re-seat |
| 5. Optionally, IC553 | as step 4, 2 MiB | as step 4 | as step 4 |

Steps 3 to 5 need soldering and are only worth doing before deliberate risk (modified firmware,
service-mode work). Step 1 is worth doing before any update; Icom's updater offers it.

## Updating safely

Icom's procedure (Advanced Manual A7560-7EX, §17, pp. 17-1 to 17-3, and each release page):

1. Format the microSD card **in the radio**, then copy the unzipped `705E1xx.dat` into the
   `IC-705` folder. *Why:* the radio creates its own folder tree on a card it formats; a file
   elsewhere is not offered.
2. Charge the battery fully, or use a stable DC supply. *Risk:* power loss during the update.
   Icom warns that it damages the firmware and needs an out-of-warranty repair (p. 17-3).
3. SET > SD Card > Firmware Update; read the precautions; accept the offer to save a backup
   file. *Why:* an update across a settings layout before 1.26 resets every setting, and a
   downgrade to an older layout most likely does (see [eeprom.md](eeprom.md)).
4. Select the file; hold [YES] for one second. Do not touch the radio until it says "Firmware
   updating has completed" and restarts by itself; a settings conversion can make the restart
   slow. No key press is needed: the firmware resets itself by watchdog and starts the new slot.
5. If the settings were reset, Load Setting > ALL from the backup, then restart.

**Check the release against Icom's rules first.** Radios #31 (J) from 31001001, #32, #33, #36 and
#37 with 1.26 or later must not go back to 1.24 or earlier: the audio will not work. The updater
does not stop you (no downgrade check exists in any release; an emulated 1.40 installed 1.24
without a warning).

**Installing the same release again is not harmless bookkeeping.** The updater always writes the
slot it is not running from and selects it. A second installation of the release already running
therefore erases and rewrites the whole other slot, the one holding the previous firmware, and
the marker sector; only a third does nothing but the marker. Each run is an ordinary update with
the ordinary (small) risks, so reinstall only when there is a reason to (emulator; IC-705 session
test results, 22 Nov 2026, claim 7).

**What a power cut does at each moment** (stock file over stock firmware):

| Moment | Result | Evidence |
|---|---|---|
| Before or while the inactive slot is erased and written | the old slot still boots | updater write order (code); BI1BIF's emulated power cuts between erase commands on J1.40 booted the old slot every time |
| While the marker sector is rewritten | either slot may boot; both are complete by then. This step comes on **every** update, even one that writes nothing else | BI1BIF's power-cut runs: in one direction erasing the marker already selected the new slot; the emulated update erases the marker sector each time |
| While the constant region (fonts) is written | the fonts are a single copy, but identical in every release, so an official update compares them and writes nothing | code, and the emulated update: the region was compared and left unwritten |
| While IC553, the sub CPU or the WLAN module is written | **unknown**: single copies. For the WLAN module the updater powers it and holds it in reset while it writes over RSPI2; what a cut does there is not known | emulator (WLAN step); IC553 and sub CPU not traced |
| The bootstrap block | not rewritten by any official update on a stock radio (identical in all 24). If it differs (SQ6EMM's loader), it is erased and rewritten **first**, before the slot | code and hashes; emulator with one bootstrap byte changed |

One ordering detail: the updater checks every domain's MD5 before writing anything, and again on
a second pass while writing; that second comparison comes **after** the slot marker has been
switched. A card read error on the second pass would therefore leave the new slot selected even
though the first check passed (consequence inferred from the code order). Use a good card.

The AH-705 tuner has its own update entry (SET > SD Card > Firmware Update (AH-705)); its file
format has not been examined.

## Modified firmware

SQ6EMM's patched files install through the same updater, and his loader adds a slot switch. Two
kinds of write are dangerous: installing his file over stock, and returning to Icom's file,
because each rewrites the single-copy bootstrap. A power cut there leaves a dark radio (step 4
above is the only way back). Every crossing counts: stock, custom, stock, custom is four
bootstrap writes. Updating from one of his builds to another never touches the bootstrap, since
all of them carry the same one; in the emulator, v8 to v14 and v14 to v14 left sector 0 alone,
while stock E1.40 to v14 and v14 back to E1.40 each rewrote it (IC-705 session test results
(forum claims), 22 Nov 2026, claim 3). His loader lets you boot the other slot, which holds the
previous firmware only until the next update: installing his file a second time copies it over
that slot too (see "Installing the same release again" above).

**Rolling back to the other slot:**

1. **Unplug the USB cable and the DC supply**, and run from the battery. Users on his forum
   found the switch did nothing until DC and USB were unplugged (mikrofale.cafe thread 1296,
   #71, #72), and that is still the safe way to do it. **The reason this page used to give is
   wrong.** It said that with USB connected a switched-off radio restarts by watchdog every few
   seconds, so every power-on is a watchdog boot, on which his loader skips its POWER check.
   That restart loop was the emulator's fault, not the radio's: it lacked two board inputs, the
   MAX14656 charger-detect and the POWER key's IRQ5 path. With both modelled, a switched-off
   radio on a charger stays off and charging, and a held POWER switches it on and takes the slot
   switch (gap F11 in [open-questions.md](open-questions.md)). His loader does still skip the
   POWER check on a genuine watchdog boot. Why the switch failed for those users on USB is
   therefore **unknown**; no real radio has been watched trying it on USB or on DC.
2. **Switch the radio off**, then **hold POWER** to switch it on.
3. **Keep holding until the LED starts flashing**: about 3 s on a real radio (the loader polls
   POWER 300 times over 2.9 s). It then flashes about five times a second for up to 9.6 s.
   Releasing at the first flash, after three or not at all all switch. **Released before the
   flashing starts, the radio boots the same slot as usual, with nothing to say so** (claim 2).
4. The loader rewrites the marker and boots the other slot. Check the opening screen: a patched
   build shows "customized by Dawid SQ6EMM", stock does not.

| Action | Effect | Risk |
|---|---|---|
| With USB and DC unplugged, hold POWER at power-on until the LED flashes (about 3 s), then release at any time or not at all | the loader switches to the other slot, rewrites the marker and boots it | the marker sector is erased and rewritten; a power cut there is survivable (both slots intact) |
| Release POWER before the LED flashes | normal boot of the selected slot (on the IC-9700, where his loader was disassembled, a structural check falls back to the other slot if the selected one is broken; the IC-705 copy is assumed to match) | none, but no switch either |
| Hold POWER with a USB cable or DC connected | **unknown** on a real radio: users reported no switch (#71, #72); the emulator, once its charger inputs were modelled, switches (F11) | none known, but do not rely on it |

Users reported on 17 November 2026 that the switch "didn't work" until SQ6EMM corrected the
procedure; practise it once while everything works. Details, and what he ships, in
[../common/modding/sq6emm.md](../common/modding/sq6emm.md). Prove any modified image in the
emulator first ([emulator.md](emulator.md)); it boots his v14 and runs his apps.

## Recovering

| Symptom | Likely cause | Route | Risk of the route |
|---|---|---|---|
| Settings gone after an update or downgrade | layout change or older signature | Load Setting from the `.icf` | none |
| Menus unreachable, touch misbehaving | corrupt settings | All Reset: hold RIT/ΔTX and XFC, push POWER (BM p. 10-2); from 1.27 also while connecting DC | clears memories and the repeater list |
| "DSP/FPGA firmware is wrong version", "sub CPU not operating normally", "WLAN firmware is wrong version" | a component did not update, or a mixed downgrade | re-run the update with a complete file of the same region | as any update |
| Boots, then crashes, stock loader | a bad main image committed | if the menus work long enough, reinstall; otherwise the programmer route | as below |
| Boots, then crashes, SQ6EMM's loader | a bad slot | POWER slot switch (above), with USB and DC unplugged | low |
| Nothing at all (dark) | bootstrap damaged (a power cut while it was rewritten) or IC704 failed | desolder IC704; write your dump, or an image rebuilt from the official file; resolder | as backup step 4, plus solder bridges; inspect before power-up |
| No receive audio after a downgrade | a later-serial radio below 1.26 | update to 1.26 or later | as any update |
| Calibration lost (service-mode writes, `1A D0`/`E1`) | — | restore the EEPROM dump (desolder); otherwise Icom | as backup step 3 |

### Routes that do not exist yet

- **JTAG.** The CPU sheet has the JTAG nets, ending at R728–R730 (R727 is NMI's pull-up), and the
  parts list has six undrawn 10-way FFC sockets; J701 is the candidate by numbering. Which pins
  carry what is not traced, and nothing has been tried. The IC-7300's JTAG recovery
  ([../common/modding/risks.md](../common/modding/risks.md)) cannot be followed on an IC-705 until
  that is done.
- **Boot mode 4 (eSD).** Not available: its pins (P4_10–P4_15) carry Bluetooth control, EKEY and
  the GPS UART. See [../common/hardware/debug-access.md](../common/hardware/debug-access.md).
- **The sub CPU.** BOOT0, SWD and a UART reach the STM32. Its ROM bootloader could in principle
  reprogram it over that UART, but the nets' accessibility is unknown and nobody has tried.
- **Programming IC704 in circuit.** Reads fail in circuit (the CPU and rail load the bus), so
  in-circuit writes are not expected to work either.

## Disagreements and open points

- **The JTAG resistors (corrected 23 Nov 2026).** This page used to say the JTAG nets end at
  R727–R730. The service manual's MAIN 6/8 (PDF page 45), rendered, shows R727 as NMI's pull-up;
  the JTAG nets end at R728–R730. See [hardware.md](hardware.md).
- **Rebuilding a boot flash from an official file.** The emulator's `build_flash.py` makes a
  bootable image from any `.dat` (both slots, fonts, empty marker), but no such image has been
  written to a real IC-705. The stock updater, run in the emulator, writes exactly that layout and
  nothing else in IC704 (claims 7 and 8 in [open-questions.md](open-questions.md)), so an image
  built this way matches what Icom's own updates leave, apart from the opening picture. Whether
  the factory put anything else there is still open, for want of a real dump.
- **Restart after an update (resolved).** Icom says the radio restarts. Earlier versions of this
  page reported that the emulated one released its "power hold" (PWRDS) and switched off instead.
  That reading is superseded: PWRDS is the POWER LED (IC-705 Service Manual Addendum
  S-15707XZ-C1, block diagram, PDF page 167), and the firmware restarts itself by watchdog, as
  the corrected emulator now shows (icom-emu commit `9865d8e`). See
  [../common/firmware/update-mechanism.md](../common/firmware/update-mechanism.md).
- **EEPROM in-circuit read.** Untried. RIIC0 carries only the EEPROMs, so holding the CPU in reset
  and clipping on might work; nobody has said so.
- **What IC553, the STM32 and the CC3120 updates do on a power cut.** Not traced.
- **Rolling back with USB or DC connected (corrected; the finding is of 24 Nov 2026).** Earlier versions of this
  page said the switch can never work with USB connected, because a switched-off radio on USB
  restarts by watchdog every few seconds and his loader skips its POWER check on a watchdog
  boot; and that a radio charging from DC might do the same. The restart loop was two board
  inputs missing from the emulator (the MAX14656 charger-detect and PWRK's IRQ5 path), not
  firmware. With them modelled, a charger-attached radio charges while off and a held POWER
  switches it on and takes the slot switch (gap F11 and claim 1 in
  [open-questions.md](open-questions.md); [emulator.md](emulator.md), "The charger-attached off
  state"). The users' reports that it failed on USB (#71, #72) are unexplained, and a real radio
  has not been tried. Unplugging USB and DC avoids the question.
- **BI1BIF's restore experiments** ran J1.40 code on emulated flash; they cover interruptions
  between erase commands, not during an erase or page program, and not real flash timing.

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| Update procedure and Icom's warning | IC-705 Advanced Manual A7560-7EX, pp. 17-1–17-3; Icom E1.40 release page (firmware_driver/4422) | confirmed |
| Serial-number downgrade rule | Icom release pages E1.26 (3343) to E1.40 (4422) | confirmed |
| No signature, CRC or downgrade check; pre-write MD5; second-pass compare after the marker | icom-emu `machines/ic705/notes/firmware-versions-diff.md` §8 | confirmed (static) |
| Write order; block writer skips unchanged blocks; bootstrap identical in all 24 | the same, §2 | confirmed (static) |
| Marker sector rewritten on every update; the same release twice rewrites the other slot; a differing bootstrap rewritten first; fonts left unwritten | IC-705 session test results, 22 Nov 2026, claim 7; icom-emu `machines/ic705/notes/firmware-versions-diff.md` §2 (commit `2dc22fc`) | confirmed (emulator) |
| WLAN module powered and held in reset while written | IC-705 session test results, 22 Nov 2026, claim 12 | confirmed (emulator); the bytes not seen |
| Downgrade accepted without a warning | IC-705 session test results, 22 Nov 2026, claim 10 | confirmed (emulator, blank EEPROMs) |
| Emulated radio switches off after the update | IC-705 session test results, 22 Nov 2026, claim 7 | superseded |
| The radio restarts itself after an update (watchdog reset, no key press) | Icom, IC-705 Advanced Manual A7560-7EX, pp. 17-1–17-3; icom-emu `machines/ic705/notes/bring-up.md` ("POWER key and power-off"), commit `9865d8e` | confirmed (emulator, E1.32 to E1.40) |
| Power cuts between erase commands; erased bootstrap leaves nothing bootable | BI1BIF `docs/SAFETY_AND_RECOVERY.md` (J1.40 power-cut and boot-sector sections) | confirmed by BI1BIF (emulated) |
| Desolder procedure, 3.3 V CH341A, JEDEC ID, in-circuit failure | SQ6EMM `IC705_FLASH_LAYOUT.md` ("Reading / writing the flash directly") | confirmed by SQ6EMM; not tested here |
| SQ6EMM's slot switch | SQ6EMM `icom-custom-firmware` README, via [../common/modding/sq6emm.md](../common/modding/sq6emm.md); emulator trace in icom-emu `machines/ic705/notes/sq6emm.md` | confirmed (emulator) |
| Slot switch skips the POWER check on a watchdog boot; DC alone worked; hold until the LED flashes; early release boots the same slot; poll and flash timings | IC-705 session test results (forum claims), 22 Nov 2026, claims 1 and 2; icom-emu `machines/ic705/notes/forum-claims.md` ("The A/B loader's POWER check"), commit `d7ab8c8` on main; mikrofale.cafe thread 1296, #71, #72 | confirmed (emulator, disassembly); real timings computed from the code; behaviour on USB or DC on a real radio unknown |
| A switched-off radio on USB is not in a watchdog restart loop; the earlier loop was the emulator's missing MAX14656 detect and PWRK IRQ5 (F11) | an independent static analysis, 24 Nov 2026, via [open-questions.md](open-questions.md) | confirmed (emulator, E1.40); supersedes the USB explanation in claim 1 |
| Bootstrap rewritten stock↔custom only, never between SQ6EMM's builds | IC-705 session test results (forum claims), 22 Nov 2026, claim 3 | confirmed (emulator) |
| Settings file does not touch the version records | BI1BIF `docs/SAFETY_AND_RECOVERY.md` (settings-backup section) | confirmed by BI1BIF |
| All Reset key combination | IC-705 Basic Manual A7560D-1EX-6, p. 10-2 | confirmed |
| Bluetooth firmware not in any file | Icom E1.40 release page; [../common/links/multi-cpu-images.md](../common/links/multi-cpu-images.md) | confirmed |
| JTAG nets, sockets, boot-mode 4 pins | IC-705 Service Manual Addendum S-15707XZ-C1, PDF pages 15, 45, 46; [../common/hardware/debug-access.md](../common/hardware/debug-access.md) | confirmed (nets); socket role inferred |
| Boot flash rebuildable from the file | icom-emu `machines/ic705/tools/build_flash.py`; [firmware.md](firmware.md) | inferred; untested on a radio |

## Credits

The desolder-and-read procedure is SQ6EMM's (MIT; cited, not copied). The power-cut and restore
experiments on J1.40 are BI1BIF's (no licence; facts used with credit). The updater analysis is the
705 Emulator session's (icom-emu, MIT). Icom's procedure is summarised from its manual.
