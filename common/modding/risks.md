# What can brick each radio, and how each failure is recovered

These radios are hard to brick by accident and easy to brick on purpose. Icom's updater writes
the new main image into the slot that is *not* running and moves the slot marker only after the
write is complete, so a power cut during an ordinary update leaves a radio that still boots. The
damage comes from four places. The first is the 64 KiB **bootstrap**, which exists once and is
rewritten whenever a new file's copy differs from the one in flash: a power cut then leaves the
radio dark. The second is a **committed image that crashes**, which the stock loader will boot
every time. The third is the images of the **other processors** (DSP, FPGA, sub CPU), which have
no second slot. The fourth is the **EEPROM**, which holds this radio's settings and its factory
calibration, and which can be erased by a CI-V command or by moving to an older firmware. This
page lists each failure for each radio and how it is recovered, and gives a safe order of work.
The IC-7300 is the best placed, because its JTAG socket allows a full flash dump and restore
with the chip in place. That route has been rehearsed in the emulator and never on a radio. The
IC-9700 and IC-705 need the flash chip desoldered. Too little is known of the IC-7610 to say
more than that it is probably the same.

See also: [../firmware/update-mechanism.md](../firmware/update-mechanism.md), "What an
interruption does" (the step-by-step power-loss table, not repeated here);
[../hardware/debug-access.md](../hardware/debug-access.md) (JTAG headers, pin-outs);
[../hardware/flash-eeprom.md](../hardware/flash-eeprom.md) (flash parts, reading a chip off the
board); [../firmware/boot-chain.md](../firmware/boot-chain.md);
[../civ/undocumented.md](../civ/undocumented.md) (the destructive `1A` service commands);
[patch-pipeline.md](patch-pipeline.md), [sq6emm.md](sq6emm.md).

## The failures, radio by radio

| Failure | IC-7300 | IC-9700 | IC-705 | IC-7610 |
|---|---|---|---|---|
| Power lost while the inactive slot is written | survives: old slot boots (and the MD5 is checked before any write) | survives | survives | survives (and the MD5 is checked before any write) |
| Power lost while the bootstrap is rewritten | **dark.** JTAG through J491 rewrites it in place (rehearsed in the emulator only), or desolder IC391 | **dark.** Desolder IC181 and reprogram it; JTAG J101 exists but is untried | **dark.** Desolder IC704 and reprogram it | **dark** (inferred). Desolder IC4201; no JTAG socket identified |
| Power lost during the DSP/FPGA (other-processor) stage | bootstrap unchanged: the marker has not moved, the old main image boots. Bootstrap changed: the marker is already committed, so the new main image boots with the old DSP/FPGA images and shows "wrong version" until the update is run again (emulator) | not traced | not traced | not traced |
| When the bootstrap is rewritten | only when it differs: from or to v1.11, or a patch that changes it | only when it differs: SQ6EMM's install and the return to stock | only when it differs: each install of SQ6EMM's build over stock, and each return to stock; never from one of his builds to another (emulator) | only when it differs (not traced) |
| New image committed but crashes at run time | stock loader boots it every time. If the menus are reachable, reinstall; otherwise JTAG | stock: programmer. With SQ6EMM's loader: unplug DC, then hold POWER while reconnecting it, about 3 s (no flash); or automatic fallback if the slot is structurally broken | stock: programmer. With SQ6EMM's loader: with USB and DC unplugged, hold POWER at power-on until the LED flashes | stock: programmer (inferred) |
| DSP or FPGA image damaged | the DSP writes its own flash IC902 from pages the main CPU sends; recovery from a partial write not traced | IC331 (FPGA, DV DSP) is a single copy, written only when a version changes | IC553 (FPGA, IF DSP) is a single copy | single copies (inferred) |
| Settings wiped | CI-V `1A D0`; a downgrade across an EEPROM format change | CI-V `1A D0`; a downgrade across one of the 7 settings layouts | CI-V `1A D0` (SQ6EMM wiped his own radio by blind probing) | CI-V `1A D0` |
| Calibration damaged | CI-V `1A E0`/`E5` alignment writes; possibly a downgrade (disputed, below) | `1A E0`, then `E5` or `E6` (both write the 206-byte record at `0x3fd00`); not by a reset, a conversion or a downgrade (static) | `1A E0`/`E5`, `1A D7` (second adjustment) | `1A E0`/`E5` |
| Back up the boot flash beforehand | **yes**, over JTAG, chip in place | only by desoldering | only by desoldering | only by desoldering (inferred) |
| Back up the EEPROM beforehand | Save Setting to SD (settings only, calibration unknown); desolder IC351; a JTAG I2C read is not built | Save Setting (settings and all memories, about 89 % of the EEPROM, confirmed in the emulator; **never** the calibration, destination or MAC: stock firmware has no route that copies them); desolder IC191/IC192; on SQ6EMM's v14, the EEBACKUP app (emulator only so far) | Save Setting; desolder IC705/IC706 | Save Setting, which also carries the REF and DPD adjustments (Load Setting offers "REF IN, REF Adjust" and "DPD Adjust" as separate options); a settings file, not an EEPROM image |

The calibration EEPROMs are separate chips on every radio. No flash write, bootstrap or slot,
touches them, and neither JTAG recovery nor a desoldered flash write does either.

## Why each is dangerous

**The bootstrap.** The first 64 KiB of the boot flash is the code the RZ/A1H runs from reset. It
has one copy and no checksum, and nothing in the radio can rewrite it once it is gone: the SD
updater is part of the main firmware it would have loaded. Icom's updaters compare each 64 KiB
block with flash and skip unchanged ones. Because the bootstrap has been identical in every
release held since IC-7300 v1.12 (and in every release held of the other three), ordinary Icom
updates never write it. The writes that do happen are deliberate ones: installing a custom loader
(SQ6EMM's), going back to stock from one, or crossing the IC-7300's v1.11 boundary. See
[../firmware/boot-chain.md](../firmware/boot-chain.md), "Stability of the bootstrap across
releases".

**The IC-7300's order of writes.** A file that fails its MD5 is refused before anything is
written: the updater checks every MD5 at "Checking the file." first (emulator; IC-7300 session
test results, 23 Nov 2026, H1). The risk is in a *valid* file whose bootstrap differs from the
one in flash. Then the updater erases and rewrites sector 0 first, and commits the slot marker
as soon as the new slot is written, before its in-write MD5 compare and before the DSP/FPGA
stage. With an unchanged bootstrap the marker comes last. So, for a changed bootstrap:

- a power cut during the sector-0 write leaves the radio dark (JTAG or desoldering);
- a power cut, or a DSP/FPGA failure, after the marker leaves a radio that boots the **new main
  image with the old DSP and FPGA images**. It shows "DSP/FPGA firmware is wrong version" at every
  boot, because the boot check compares fresh answers from the DSP (static), and only running
  the update again clears it. The update menu is still reachable in that state (emulator,
  claim 7).

Both were shown in the emulator with a re-sealed 1.42 differing from stock in one bootstrap
padding byte (IC-7300 session test results, 23 Nov 2026, H2). No Icom update between 1.12 and
1.42 takes this path, because their bootstraps are identical. A patched or custom image does,
if it changes the bootstrap: a custom loader in the style of SQ6EMM's (which exists for the
IC-9700 and IC-705, not the IC-7300), and the return to stock from one. An image that also
changes a header version field, so that the DSP/FPGA stage runs in the same update, has the
longest window. Patches that leave the bootstrap alone avoid all of it
([patch-pipeline.md](patch-pipeline.md), "The bootstrap rule";
[../firmware/update-mechanism.md](../firmware/update-mechanism.md), "The order problem").

**No fallback in the stock loader.** The stock loader on all four radios reads the marker and
boots that slot. It never checks the slot, so a committed image that crashes before the menu
appears locks out the updater too. SQ6EMM's loader adds a manual switch and a structural check
([sq6emm.md](sq6emm.md)). jeskko's homebrew loader for the IC-7300 does not add one.

**The other processors.** A/B slots protect only the main CPU's image. The IC-9700's FPGA
bitstream and DV-DSP image (IC331), the IC-705's FPGA and IF-DSP image (IC553) and the IC-7300's
DSP flash (IC902) each have a single copy, and nothing in this project modifies them. Any future
project that does has no safety net.

**The EEPROM.** It holds this radio's factory alignment, which cannot be rebuilt from anything
Icom ships. Three things write it outside normal use. The first is CI-V `1A D0`, a factory reset
that needs no password. The second is the alignment commands `1A E0` (password-protected) and
`1A E5`. The third is a downgrade: an older release that finds a newer EEPROM format resets the
settings to its own defaults (IC-7300 and IC-9700 cross-version reports).

## Recovering a dark radio

### IC-7300: JTAG through J491

The IC-7300's main-CPU JTAG is live from power-on with no strap or unlock. icom-emu
`tools/recovery/jtag_flash.py` loads a small flasher into the CPU's RAM through OpenOCD and
reads or rewrites the 8 MiB boot flash (IC391, EN25Q64) in place. The full procedure, parts
list and OpenOCD configuration are in icom-emu `docs/RECOVERY-IC7300.md`; this is the outline
with the risk and recovery for each step.

1. **Identify the connector's pin 1 and check the pin-out** before connecting a probe. Pin 1 is
   the end marked with a triangle on the main unit's top-view layout, the end towards IC351
   (IC-7300 Service Manual, S-15218XZ-C1, PDF page 53). With the radio powered, breakout pin 1
   to pin 10 should read about 3.3 V. With it unplugged, the continuity check to pin 10
   (ground) should read about 10 kΩ on pins 4 and 5 and about 100 kΩ on pin 8 (R491, R493,
   R492), and pins 3, 6 and 7 should read about 10 kΩ to pin 1 instead (R491); pin 2 is held up
   through the reset generator's 10 kΩ (R371). These are the IC-7300's own values (PDF pages 23
   and 64). *Risk:* the pin-out is now confirmed from the IC-7300's schematic, but it has never
   been metered on a radio, and a cable or breakout can reverse the numbering. *Recovery:* if a
   check fails, stop; nothing has been driven yet. See
   [../hardware/debug-access.md](../hardware/debug-access.md).
2. **Connect a 3.3 V probe** (Olimex ARM-USB-TINY-H first choice; J-Link EDU Mini; a bare
   FT2232H with VCCIO at 3.3 V), with **nSRST open-drain**: J491 pin 2, `RESET`, is pulled up
   by R371 and shorted to ground by the reset switch S371 (PDF page 64), so the probe must only
   pull it low. The Olimex and J-Link configurations already do; a bare FT2232H needs icom-emu's
   `ftdi layout_signal nSRST -oe 0x0020` with `ftdi layout_init 0x0018 0x001b`
   (`docs/RECOVERY-IC7300.md`, commit `2a8516b`). *Risk:* a probe driving 5 V, or one that powers
   the radio from its VREF pin, can damage the CPU; a push-pull nSRST fights R371 and is shorted
   whenever S371 is pressed. *Recovery:* none for a damaged CPU; check the probe's I/O voltage
   with a meter first, and use VREF as a sense line only.
3. **`jtag_flash.py id`, then `dump` twice and compare.** *Risk:* none to the flash; reads only.
   *Recovery:* not needed. A wrong IDCODE (all zeros or ones) means wiring or orientation.
4. **Decide what to write.** Best case, a dump from before the failure. Otherwise, take only the
   damaged part (usually the bootstrap, `0x0`–`0xffff`) from Icom's release for the same version
   and keep the rest of this radio's dump. The tool refuses an image whose first 64 KiB does not
   look like a bootstrap. *Risk:* writing the wrong image. *Recovery:* the radio is no worse than
   it was, because you can write again.
5. **`write --dry-run`, then `write`, then `verify`.** Only sectors that differ are rewritten,
   and each block is verified as it goes. *Risk:* power lost between "erasing" and "verify ok".
   *Recovery:* leave the power on and run `write` again; it picks up whatever still differs.
6. **Fallback: desolder IC391** and use a 3.3 V CH341A with flashrom (it knows the EN25Q64).
   *Risk:* heat damage and solder bridges; the common black CH341A drives 5 V unless modified.
   *Recovery:* inspect for bridges before power-up; read twice and compare before writing.

`tools/recovery/rehearse.sh` runs steps 3–5 on the emulated radio every night: it boots, dumps,
erases the bootstrap (the LCD stays dark), writes back and verifies (the main screen returns),
then repeats with a corrupted slot A. Untested on a real radio: OpenOCD's reset-halt on the
RZ/A1H, the byte order of 32-bit reads from the SPI controller (the script checks it before any
write), the SPIBSC module-clock bit, and real JTAG speeds.

### IC-9700 and IC-705: desolder the boot flash

There is no software, USB or service-port recovery. SQ6EMM's documented method:

1. **Desolder the boot flash** (IC-9700: IC181, S25FL127S, SOIC-8 208 mil, next to the CPU;
   IC-705: IC704, IS25LP128F). *Risk:* hot-air damage to neighbouring parts on a dense board.
   *Recovery:* none in software; this is bench work.
2. **Read it twice in a socket with a 3.3 V CH341A and flashrom**, and require identical dumps
   and the right JEDEC ID (`01 20 18` or `9d 60 18`). *Risk:* a 5 V CH341A exceeds both parts'
   I/O rating. In-circuit clip reads fail: on the IC-705 the RDID reads `0x00`. *Recovery:*
   check the programmer's voltage with a meter; on a bad read, re-seat and read again.
3. **Write the repaired image and solder the chip back.** *Risk:* bridges. *Recovery:* inspect
   before power-up.

The IC-9700's J101 JTAG socket ([../hardware/debug-access.md](../hardware/debug-access.md)) could
in principle carry an in-place flasher like the IC-7300's. Nobody has tried it, and the IC-7300
flasher is written for a different flash part. On the IC-705 the JTAG nets exist, but which of
six 10-way sockets carries them is not traced.

### IC-7610

Its boot flash is IC4201 (EN25QH64A, 8 MiB) on the main CPU; a second RZ/A1H drives the display
from IC6211. IC6211 holds the identity-matched ("match") fonts and icons the display CPU reads at
run time. An earlier version of this section said those resources are in no update file, so a chip
dump was their only backup and a damaged resource area could not be restored from Icom's
downloads. That is **wrong** (corrected 24 Nov 2026): an independent static analysis,
24 Nov 2026 verification, folded as the 7610 session's Advance 66 (icom-emu `feature/7610-fw`
`8c1689d`), recovered a **fallback** resource package (OEM logo, menu tiles; `0x18010000`/
`0x180f4648`, 4,770,804 B, sha `4dfac9d1…`) and two fallback faces (`0x18320004`/`0x18370004`) from
the domain-2 slot of the update. So a working fallback set of fonts, icons and logo can be restored
from Icom's download and needs no chip dump; a dump is still the way to recover whatever IC6211
holds (including the match set, if it lives there — its provenance is open)
([../../ic7610/backup-and-recovery.md](../../ic7610/backup-and-recovery.md)). The JTAG and trace
nets reach both CPUs, but no matching socket appears in the main unit's parts list. Desoldering is
the only route anyone can describe. No IC-7610 recovery has been attempted or rehearsed.

## A safe order of work

For anyone about to install a modified image:

1. **Prove the image in the emulator first** (IC-7300, IC-9700, IC-705): it boots, the
   main-screen hash matches stock where nothing visible changed, and on the IC-7300 the stock
   updater installs it from an emulated card ([patch-pipeline.md](patch-pipeline.md)).
   *Risk:* none to a radio. *Limitation:* the emulator does not run the DSP or FPGA code, and
   does not reproduce real flash timing.
2. **Save settings to SD** (SET > SD Card > Save Setting). *Risk:* none. *Limitation:* on the
   IC-9700 the file holds the settings and all the memories but not the calibration, the
   destination or the MAC address (**confirmed (emulator, E1.50)**, icom-emu
   `machines/ic9700/notes/eeprom-backup.md` at `1cdb4dc`); on the others it is not known to hold
   calibration. Treat it as a settings-and-memories backup only.
3. **Back up the boot flash** where it can be done without desoldering (IC-7300 JTAG, twice).
   Elsewhere, decide before starting whether a desolder-level recovery is acceptable.
4. **Use a stable supply**, ideally battery-backed, and leave the radio alone for the whole
   update. Icom's own manual warns against power loss during an update (IC-705 Advanced Manual,
   p. 17-3).
5. **Prefer patches that leave the bootstrap unchanged.** They never perform the one dangerous
   write.
6. **On SQ6EMM's firmware, practise the slot switch once** while everything works. On the
   IC-705, do it with USB and DC unplugged; on the IC-9700, from DC unplugged, holding POWER as
   DC is reconnected (below).
7. **Never probe the `1A` service block blindly** over CI-V. `1A D0` erases all settings without
   a password; see [../civ/undocumented.md](../civ/undocumented.md) and the IC-9700 map below.
8. **Do not downgrade across an EEPROM format change** without a settings backup.
9. **First transmissions into a dummy load**, especially with apps that can transmit
   unattended, and transmit only where your licence allows. SQ6EMM's IC-705 releases extend the
   TX ranges beyond the amateur bands.

## The IC-9700's service commands: a safety map

The 9700 Emulator session read every handler of the undocumented `1A D0`–`E7` block in E1.50
(icom-emu `machines/ic9700/notes/eeprom-backup.md`, commits `c261fab`, `ac48470`;
`machines/ic9700/notes/firmware/04-civ.md` §8, commit `97d124a`; **confirmed (static)**, the
reads also in the emulator). For anyone with a program that sends CI-V to an IC-9700:

- **`1A D0` resets the radio with no password.** It is the All Reset: every setting to its
  default, the memory channels, repeater list, call-sign and GPS memories cleared. Calibration,
  MAC and destination survive. One mistyped frame does it, so a tool that lets a user type raw
  CI-V should refuse `1A D0` outright.
- **`1A E5` and `1A E6` write the calibration** (`E5` an item's value, `E6` raw bytes of the
  record), and **`1A E2` and `1A E3` change the service state** and run adjust items, some of which
  transmit (inferred). All four work only in adjust mode, which `1A E0` opens with a password that
  has been public since SQ6EMM's notes, so they are one step away, not out of reach.
- **`1A D5` and `1A D6` are the only reads that need no key**, and they return a region record
  and one ADC reading, not EEPROM contents.
- **Stock firmware cannot back up the calibration.** Save Setting is a good backup of settings
  and memories but stops below it, and no key-free command reads it (`1A E6` reads and writes it,
  but only in adjust mode). A radio whose alignment is overwritten can be put right only by
  realignment with test equipment, unless an EEPROM image exists from desoldering or from SQ6EMM's
  v14 with the EEBACKUP app (emulator only so far). See
  [../../ic9700/eeprom.md](../../ic9700/eeprom.md).

No password is repeated here; icom-emu's backup note keeps the service-command passwords out of
its text, and this page follows it.

## Transmit safeguards in the IC-7300 tools

Two of the IC-7300's modification tools can make the radio transmit where, or when, a stock radio
would not. Each guards it:

- **fwmod's general-coverage transmit recipe** (`gc-tx`) widens transmit to 0.1–74.8 MHz, the
  firmware equivalent of removing the band-plan diode. It is marked restricted, is off by default,
  is built only when the caller states that an operator gate was passed (Desk uses its
  Restrictions PIN), and carries a fixed warning that transmitting outside one's licence is
  illegal and the operator's responsibility. Every recipe's warnings must be shown before
  building (icom-emu `docs/FWMOD-SPEC.md` §1, §10.2, commit `33eb65d`). The band-plan recipes
  carry the same warning. These pages give no bytes for it.
- **fwmod's menu-label recipe refuses to rename transmit-related items** (any label containing
  TX, RF POWER, TUNER, VOX, PTT, BAND EDGE, INHIBIT, KEYING, TRANSMIT and similar words) unless the
  caller explicitly allows it, so a relabelled radio cannot disguise what a transmit control does
  (`FWMOD-SPEC.md` §10.4).
- **Homebrew apps transmit only through six interlocks in the loader**: the operator's consent on
  the radio's own popup each app session, limits on duration with a watchdog, a power limit, a
  frequency check, abort on any key or touch, and no transmission at boot or load time. They
  guard against bugs, not against an app written to defeat them, because the loader's memory is
  not protected from an app (icom-emu `sdk/api/tx.md`, "Interlocks", commit `d161e3c`;
  **confirmed (emulator)** by the tx-tone example's tests).

Details: [patch-pipeline.md](patch-pipeline.md) (recipes) and [homebrew-sdk.md](homebrew-sdk.md)
(the transmit API).

## SQ6EMM's IC-705 firmware: points for anyone running it on a radio

These came out of testing users' reports from his forum thread in the emulator (IC-705 session
test results (forum claims), 22 Nov 2026; mikrofale.cafe thread 1296). None was tried on a
radio. The full list is in [sq6emm.md](sq6emm.md), "Field reports".

- **The bootstrap write happens only on crossing between stock and custom.** Sector 0 is erased
  and rewritten on every install of his build over stock and on every return to stock, and a
  power cut then needs the desolder recovery above. Going from one of his builds to another
  never touches it (claim 3). So each round trip to stock and back costs two dangerous writes;
  upgrading between his releases costs none.
- **Unplug USB and DC before a slot switch.** Users found the switch did nothing until both
  were unplugged (#71, #72). This page used to explain that with USB in, a switched-off radio
  restarts by watchdog every few seconds, and his loader skips its POWER check on a watchdog
  boot. **That explanation is withdrawn:** the restart loop was two board inputs missing from
  the emulator (the MAX14656 charger-detect and PWRK's IRQ5 path), and with them modelled a
  charger-attached radio charges while off and a held POWER takes the switch (gap F11 in
  [../../ic705/open-questions.md](../../ic705/open-questions.md)). Why the users' attempts on
  USB failed is **unknown**; battery only remains the safe way (claim 1).
- **Releasing too early does nothing visible.** POWER must be held until the LED starts
  flashing, about 3 s on a real radio. Released before that, the radio boots the same slot as
  usual, with no sign that the switch was missed (claim 2).
- **Logging and control software can be wrong in transverter mode.** `03` answers in RF terms
  but in 6 bytes (the IC-905 form, which an IC-705 profile does not expect) and truncated to
  100 Hz; the radio's unsolicited broadcasts stay in IF terms; `05` in RF terms is refused. A
  logger can record the IF frequency, or the RF one to the nearest 100 Hz (claims 5 and 6).
- **The transverter frequency on the screen can be wrong.** A 100 Hz or larger step across a kHz
  boundary leaves stale lower digits (2400.041.90 shown for 2400.041.00); digits were wrong at
  10 and 24 GHz; from 100 GHz up the first digit is always lost. Check the RF frequency on CI-V
  `03` before trusting the screen for a sked or a spot (claims 4 and 7).

## SQ6EMM's IC-9700 firmware: points for anyone running it on a radio

These came out of the same kind of emulator testing (IC-9700 session test results (forum
claims), 22 Nov 2026, claims 18–22; mikrofale.cafe thread 1296). None was tried on a radio.

- **Rolling back needs DC unplugged.** Switched off on DC, the IC-9700 is in software standby:
  the CPU's regulators are not switched and stay up, so a POWER press wakes the running firmware
  without a reset, and SQ6EMM's loader never gets to look at the key. It runs only after a real
  power-on reset, and not after a watchdog reset such as the end of an update. So: switch off,
  unplug DC (users waited 30 s), hold POWER, reconnect DC and keep holding for about 3 s, then
  release; press POWER if the radio stays off. The loader reads the key directly on the CPU, and
  nothing flashes to show that it has switched; releasing early boots the same slot (claim 18).
- **Installing v14 writes the bootstrap, and so does going back.** The stock updater rewrites
  sector 0 whenever it differs, which is how his loader gets in and how Icom's comes back. Both
  are the single dangerous write described above (icom-emu `machines/ic9700/notes/bring-up.md`,
  gate 21, commit `5357e8a`).
- **The band plan is chosen by one byte of the radio's identity.** The IC-9700 firmware holds
  several regional band plans, and a destination byte in the EEPROM (`0x3fc81`) selects which
  one the transmit gate uses. In the emulator, with that byte changed, an E radio keyed on
  frequencies its own plan refuses (claim 21). Changing it changes what the radio believes it
  is; this project did it only in the emulator, and these pages give no procedure for doing it
  on a real radio. Transmitting outside the bands your licence allows is illegal. It also adds
  no bands: every plan covers the same three, and the receive gaps are hardware.

## Disagreements and open points

- **Does a downgrade reset calibration?** The IC-7300 cross-version report says an older release
  "rewrites the EEPROM in its own (older) format with its own defaults — i.e. settings and
  calibration are reset". That was observed in the emulator, whose EEPROM starts with a zero
  meter-calibration block, so it cannot show whether a real radio's alignment values survive.
  For the IC-9700 the firmware study has since found the record (`0x3fd00`) and read every path
  that writes it: only the adjust mode and a first boot on a blank EEPROM do, and a downgrade's
  reset keeps it (**confirmed (static)**, icom-emu `machines/ic9700/notes/firmware/05-settings-eeprom-cal.md`
  §7, §11; not run with a seeded alignment). For the IC-7300, until an emulator write log of the
  reset path settles it, treat a downgrade as a possible loss of calibration and keep an EEPROM
  dump if you can make one.
- **"Rewritten by every update" (resolved for the IC-7300, 23 Nov 2026).** icom-emu
  `docs/RECOVERY-IC7300.md`'s flash table, and `docs/PATCH-LOGO-IC7300.md`'s risk section, say
  ordinary updates rewrite the IC-7300 bootstrap. The cross-version hashes show it unchanged
  from v1.12 to v1.42, and the writer skips unchanged blocks. VK3TR's HB-7300 (`docs/recovery.md`)
  repeats the "every update" reading and builds its brick-window account on it. The emulator has
  now settled it: a stock 1.41 → 1.42 update erased nothing in sector 0 and wrote the marker
  last, so the claim is refuted for stock updates; the early sector-0 write and early marker
  happen only when the bootstrap differs (IC-7300 session test results, 23 Nov 2026, H2;
  [../firmware/update-mechanism.md](../firmware/update-mechanism.md), "Disagreements").
- **"A bad checksum can still be committed" (corrected, 23 Nov 2026).** Earlier versions of this
  page said that when the bootstrap changes, a file failing its MD5 could still leave the marker
  pointing at its slot. The pre-write MD5 check refuses such a file with nothing written (H1);
  the early commit applies to valid files only, as above.
- **The first modified IC-7300 on a real radio.** This project has not installed one, but
  zarthur reports that an owner did: a 1.42 image with one menu label changed, re-sealed and
  installed through Icom's updater, which restarted and ran normally (zarthur
  `research/first-custom-boot.md`, 29 Sep 2026). **Reported (zarthur, via HB-7300
  related-work.md).** It touched no bootstrap and tested no recovery, so it changes nothing
  above: the failures in the table are as likely as before, and the JTAG route is still
  untried on a radio.
- **In-circuit reads of the IC-7300's flash.** HB-7300 (`docs/flash-backup-restore.md`) suggests
  a clip on IC391 with the CPU held in reset through J491 pin 2, as a first route before JTAG or
  desoldering. **Reported (HB-7300), not yet tested**, there or here; the emulator cannot
  decide it (IC-7300 session test results, 23 Nov 2026, H5). What the schematic says makes the
  reset half safe: pin 2 is `RESET`, held up by IC371's open-drain output and R371 (10 kΩ) and
  shorted to ground by S371, so grounding it to pin 10 does what S371 does. It does not remove
  the reason clips fail on the IC-705, the programmer feeding the rest of the 3.3 V rail. A
  bench procedure on a spare main unit is test 7300-T3-01 in
  [../tools/real-radio-tests.md](../tools/real-radio-tests.md). The chip is an Eon EN25Q64
  (flashrom's `EN25Q64`, JEDEC `1C 70 17`), not the Winbond part HB-7300 names.
- **IC-9700 recovery routes.** The SQ6EMM safety review says there is no service port. The JTAG
  socket J101 is populated (see above). Neither statement has been tested on a radio.
- **IC-7300 DSP flash recovery.** What the IF DSP does with a partially written IC902 is not
  traced, and the DSP components lie outside the MD5 that guards the main CPU's write.
- **SQ6EMM's clip claim.** His patcher page says the loader can be recovered with the chip
  "desoldered or clipped"; his own flash-layout note says in-circuit reads fail.

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| Interrupted-update behaviour | [../firmware/update-mechanism.md](../firmware/update-mechanism.md), "What an interruption does" | confirmed (as cited there) |
| Bootstrap stability and skip-unchanged writes | [../firmware/boot-chain.md](../firmware/boot-chain.md) C5; icom-emu `machines/ic7300/notes/firmware-versions-diff.md` §2; `machines/ic9700/notes/firmware-versions-diff.md` | confirmed |
| IC-7300 JTAG procedure, checks, rehearsal, untested points | icom-emu `docs/RECOVERY-IC7300.md`; commit 16abd6f (pull direction only) | confirmed (emulator); untested on a radio |
| IC-7300 nSRST must be open-drain (R371 pull-up, S371 to ground); bare FT2232H config `-oe 0x0020`, init `0x0018 0x001b`; Olimex and J-Link configs unchanged | icom-emu `docs/RECOVERY-IC7300.md`, "OpenOCD" (commit `2a8516b`); IC-7300 Service Manual (S-15218XZ-C1), PDF page 64 | confirmed (schematic); not tried on a radio |
| Nightly recovery rehearsal | icom-emu `tools/nightly.sh` (`run_remote`); nightly summary 22 Nov 2026 (`recovery-rehearsal` PASS) | confirmed |
| J491/J101 pin-out, 100 kΩ TRST pull-down, J491 pin 1 | [../hardware/debug-access.md](../hardware/debug-access.md); IC-7300 Service Manual (S-15218XZ-C1), PDF pages 23, 53, 64 | confirmed (IC-9700, IC-705 and IC-7300 sheets); not metered on a radio |
| IC-9700/IC-705 desolder procedure, in-circuit reads fail | SQ6EMM `IC705_FLASH_LAYOUT.md`, `IC9700_FLASH_LAYOUT.md`; internal reverse-engineering notes | confirmed (SQ6EMM); not tested here |
| SQ6EMM loader fallback and slot switch | [sq6emm.md](sq6emm.md) | confirmed (disassembly, emulator) |
| IC-705: bootstrap written only stock↔custom; slot switch skipped on watchdog boots (the USB restart loop behind it was an emulator fault, F11); release before the flashing boots the same slot | IC-705 session test results (forum claims), 22 Nov 2026, claims 1–3; icom-emu `machines/ic705/notes/forum-claims.md`, commit `d7ab8c8` | confirmed (emulator, disassembly); USB part superseded by F11; real radio on USB or DC unknown |
| IC-9700: "off" is software standby with rails up on DC; loader runs only after a power-on reset, reads POWER on P1_5 for about 3 s, no flash, skipped after a watchdog reset | IC-9700 session test results (forum claims), 22 Nov 2026, claim 18; mikrofale.cafe thread 1296, #67, #71 | confirmed (disassembly, emulator); timing on a radio and the 30 s wait inferred |
| IC-9700 bootstrap rewritten going to v14 and back | icom-emu `machines/ic9700/notes/bring-up.md`, gate 21, commit `5357e8a` | confirmed (emulator erase logs) |
| IC-9700 band plan selected by the EEPROM destination byte; three bands in every plan | IC-9700 session test results (forum claims), 22 Nov 2026, claim 21 | confirmed (static, emulator); receive gaps from hardware inferred |
| IC-705 transverter-mode CI-V and display faults | IC-705 session test results (forum claims), 22 Nov 2026, claims 4–7; mikrofale.cafe thread 1296, #67, #70, #85, #98 | confirmed (emulator, v14 E) |
| Other-processor images single-copy | internal reverse-engineering notes; [../links/multi-cpu-images.md](../links/multi-cpu-images.md) | confirmed (IC-9700), inferred (others) |
| `1A D0` factory reset without a password; SQ6EMM's wiped radio | [../civ/undocumented.md](../civ/undocumented.md); IC-705 session handover, 22 Nov 2026, §4 | confirmed (handler tables; SQ6EMM's report) |
| Downgrade resets settings (IC-7300) | icom-emu `machines/ic7300/notes/firmware-versions-diff.md` (Downgrade/upgrade behaviour) | confirmed (emulator); calibration part disputed |
| Downgrade across a layout change resets settings (IC-9700) | icom-emu `machines/ic9700/notes/firmware-versions-diff.md` (settings signature) | inferred (disassembly) |
| IC-9700 service block: `D0` unprotected All Reset; `E5`/`E6` write calibration; `E2`/`E3` service state; `D5`/`D6` the only key-free reads; adjust-only gate | icom-emu `machines/ic9700/notes/eeprom-backup.md` (`c261fab`, `ac48470`); `firmware/04-civ.md` §8 (`97d124a`) | confirmed (static; reads also emulator) |
| IC-9700 calibration at `0x3fd00`, written only by adjust mode and on a blank EEPROM; no stock backup route | `firmware/05-settings-eeprom-cal.md` §7, §11; `eeprom-backup.md` | confirmed (static) |
| IC-9700 EEBACKUP on v14 | `machines/ic9700/apps/eebackup/README.md` (`beefd06`, `c152025`) | confirmed (emulator only) |
| fwmod `gc-tx` restricted, off by default, gated, fixed warning; label recipe refuses transmit-related renames | icom-emu `docs/FWMOD-SPEC.md` §1, §10.2, §10.4 (`33eb65d`) | confirmed (specification) |
| Six homebrew transmit interlocks, in the loader, not proof against a hostile app | icom-emu `sdk/api/tx.md` (`d161e3c`) | confirmed (emulator) |
| IC-7610 Save Setting carries the REF and DPD adjustments | Icom, *IC-7610 Advanced Manual* A7380-2EX-6a, §6, pp. 64–65 | confirmed |
| IC-7610 flash and JTAG | [../hardware/flash-eeprom.md](../hardware/flash-eeprom.md); [../hardware/debug-access.md](../hardware/debug-access.md) | confirmed (parts list); recovery route inferred |
| IC-7610 a fallback fonts/icons/logo package is carried in the domain-2 slot (`0x18010000`/`0x180f4648`, 4,770,804 B, sha `4dfac9d1…`; faces `0x18320004`/`0x18370004`); no chip dump needed — supersedes the "in no update" reading of Advances 57, 63 | an independent static analysis, 24 Nov 2026 verification, folded as the 7610 session's Advance 66 (icom-emu `feature/7610-fw` `8c1689d`) | confirmed (static, independent analysis); bank-selection policy confirmed by the display updater replay |
| IC-7610 upper display resource bank receives the same domain-2 body as the lower bank | [Display flash and resource trace](../../ic7610/firmware.md#display-resource-banks) | confirmed (stock instructions and synthetic flash replay) |
| Icom's power-loss warning | IC-705 Advanced Manual (English), p. 17-3 | confirmed |
| A display-only modified IC-7300 1.42 installed and run on a real radio | zarthur `research/first-custom-boot.md`; HB-7300 `docs/related-work.md` | reported (zarthur, via HB-7300 related-work.md) |
| IC-7300 in-circuit clip with the CPU held in reset | HB-7300 `docs/flash-backup-restore.md`, Route A | reported (HB-7300), not yet tested |
| IC-7300 bootstrap rewritten by every update | HB-7300 `docs/recovery.md` | refuted for stock updates (IC-7300 session test results, 23 Nov 2026, H2) |
| IC-7300 MD5 checked before any write; a bad file refused with no flash command | IC-7300 session test results, 23 Nov 2026, H1 | confirmed (emulator) |
| IC-7300 changed bootstrap: sector 0 first, marker before the in-write MD5 compare and the DSP/FPGA stage; new main with old DSP/FPGA after a power cycle | IC-7300 session test results, 23 Nov 2026, H2 | confirmed (emulator) |
| IC-7300 wrong-version check runs every boot on fresh DSP/FPGA answers | IC-7300 session test results, 23 Nov 2026, H4 (static, `0x2002a3c0`) | confirmed (static) |

Credits: the IC-7300 JTAG route rests on jeskko's debug-access analysis (icom-emu `notes/`, MIT);
the flasher, recovery guide and rehearsal are the IC-7300 Emulator session's. The desolder
procedure and the loader's fallback are SQ6EMM's (MIT). The service-block risks come from
SQ6EMM's CI-V research and this documentation's own reading of the command tables. The IC-7300
real-radio report is zarthur's (`ic-7300_firmware`, MIT); the in-circuit route and the
brick-window comparison are from VK3TR's HB-7300 (no licence; paraphrased only), and the tests
that settled the brick windows are the 7300 Emulator session's, as are fwmod and the homebrew
transmit interlocks. The IC-9700 service-block map and calibration findings are the 9700 Emulator
session's. See [../../SOURCES.md](../../SOURCES.md).
