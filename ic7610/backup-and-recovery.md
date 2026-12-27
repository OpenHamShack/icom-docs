# IC-7610: backing up, updating and recovering

Nothing here has been done to a real radio. A stock SD firmware update now runs end to end in an
emulator and reaches operate (**confirmed (emulator)**, 26 Dec 2026; see [Recovering stock](#recovering-stock-and-the-updaters-own-safeguards)),
so the recovery route is exercised there, but no backup, update or recovery has been tried on a
real IC-7610. What follows is therefore a plan built from the schematic, Icom's manuals, that
emulator work and what has been learned on the other three radios, with the risk of each step next
to it. The short version:
the only no-risk backups are Icom's own Save Setting file and a photograph of the adjust-mode
values; a full backup means desoldering chips, and for the alignment EEPROMs a chip dump is the
only backup there can be (the display CPU's fonts, icons and logo, once thought to need a dump too,
turn out to be recoverable from the update container — see below); and the one write that can leave the radio dark,
rewriting the 64 KiB bootstrap, has not been needed by any official release from 1.30 to 1.45.
There is no SQ6EMM loader, no slot-select key and no JTAG socket for this radio.

See also: [../common/modding/risks.md](../common/modding/risks.md),
[../common/firmware/update-mechanism.md](../common/firmware/update-mechanism.md),
[../common/hardware/flash-eeprom.md](../common/hardware/flash-eeprom.md),
[../common/hardware/debug-access.md](../common/hardware/debug-access.md),
[eeprom.md](eeprom.md), [firmware.md](firmware.md).

## What there is to lose

| Store | Part | Restored by a firmware update? | Backup route |
|---|---|---|---|
| Main boot flash | IC4201 EN25QH64A, 8 MiB | slot and bootstrap, yes | desolder and read |
| Display CPU flash: program | IC6211 EN25QH64A, 8 MiB | yes, domain 2 via the display CPU, into the selected flash bank | desolder and read |
| Display CPU flash: fonts, icons and logo | IC6211, packaged with the display CPU code in either bank | yes, the same domain-2 assets can populate either bank | extract the supplied resources or read IC6211 for its current state |
| RF-FPGA configuration | IC9651 S25FL127S, 16 MiB | yes, most likely from domain 3 (inferred) | desolder and read |
| Front MCU program | IC101 Renesas RX, internal flash | yes, from the fourth target in domain 1 at flash offset `0x3f0000` (a loader + 64 KiB controller program, reprogrammed over the serial link by the updater at `0x2003c578`; an independent static analysis, 24 Nov 2026) | over J101 (FINE), if not read-protected |
| Settings and alignment | IC4211 GT24C128B, 16 KiB | **no** | Save Setting (partial); desolder and read |
| Digi-Sel alignment | IC1 CAT24C256 on each DIGISEL unit | **no** | desolder and read (or the adjust mode's DSEL ALL, with test equipment) |
| Unknown | IC9481 BR24L16, 2 KiB | unknown | desolder and read |
| COMM FPGA | IC5001 MachXO2 internal flash | no image in any update file | its JTAG, if reachable (not identified) |

The EEPROMs are what matter most. Nothing puts back IC4211's or the Digi-Sel units' alignment
except Icom's test bench. A firmware file puts back the programs in the flashes. It also carries
a working set of the display CPU's menu and label typefaces and its mode, filter and meter icons,
and the OEM logo: this was established on 24 Nov 2026 by an independent static analysis,
24 Nov 2026 verification, folded as the 7610 session's Advance 66 (icom-emu `feature/7610-fw`
`8c1689d`), which re-ran the display CPU's own resource loader and recovered a **fallback**
graphics package (prefix word at `0x18010000`, resource stream at `0x180f4648`, 4,770,804 bytes,
sha-256 `4dfac9d1…`, loaded to D2 `0x0c000000`) and two fallback SFNT faces (`0x18320004` and
`0x18370004`) from the domain-2 slot, appended after the display image. An earlier reading had
these assets living only on IC6211 and in no update file; that was an extraction artifact (the
decoder read only the domain-2 main image and missed the package appended in the same slot).

So if IC6211's resource area were erased or overwritten, the update container still carries a
usable fallback set, and **no chip dump is required** to get working fonts, icons and logo back.
The stock updater copies the domain-2 body into the selected bank, and both placements
recover identical graphics and fonts in replay. A chip read can capture the current contents
and marker of a particular radio. The resource format is understood well
enough that such a dump could be read and checked with the session's committed decoder,
`machines/ic7610/tools/extract_resflash.py` (see [hardware.md](hardware.md)), which remains valid
for a physical dump; nobody has made one.

## Step by step, with the risk of each

1. **Note the version.** SET > Others > Information shows the release and the versions of the
   four units (Main CPU, Sub CPU, Front CPU, FPGA). *Risk:* none.
2. **Save Setting to SD and to a USB drive.** SET > SD Card (or USB Flash Drive) > Save Setting.
   The file carries the settings, memories, and at least the reference (REF IN, REF Adjust) and DPD
   adjustments, which Load Setting can restore selectively. *Risk:* none. *Limitation:* it is not
   an EEPROM image; nothing says it carries receive gain, S-meter, power or Digi-Sel alignment.
   Keep the file in the current form and, if you may downgrade, also in the older form ("Save Form").
3. **Record the adjust-mode values.** Enter the adjust mode (shorted plug in [REMOTE], hold
   [MENU]+[M.SCOPE] at power-on) and photograph each item **without touching [SET] or the dial**.
   *Risk:* low but real: every action in this mode writes alignment. Exit with [EXIT] and power off.
   This gives a paper record from which a lost alignment could be re-entered by hand.
4. **Update with official firmware only from a stable supply.** Copy `7610_*.dat` to the
   `IC-7610` folder, then SET > SD Card > Firmware Update, hold [YES] for 1 s, and leave the radio
   alone until it restarts. Respect Icom's stepping stones (1.06 before going past it upwards,
   1.11 before going below 1.20 downwards). *Risk:* low. The updater processes each domain in chunks and checks its stored data through the update
   flow. The bootstrap is unchanged across the decoded release set. The display updater compares and rewrites changed sectors in the selected bank. The
   FPGA flash has one copy of its configuration. A power cut during either write was outside
   the offline replay. For the main CPU's own slot the old image is kept: the marker moves last,
   and a power cut part-way through the slot write left the old slot booting (emulator,
   26 Dec 2026; [../common/firmware/update-mechanism.md](../common/firmware/update-mechanism.md#ic-7610)). Icom's own warning (Advanced Manual p. 99) is that
   an interrupted update needs a factory repair.
5. **Do not downgrade without step 2.** A downgrade wipes settings (Icom, from 1.30) and may
   touch alignment (unproven either way). *Risk:* settings certain, alignment possible.
6. **Never send `1A D0`, or probe `1A D0`–`E6`.** `1A D0` erases all settings without a password.
   *Risk:* high, and silent.
7. **A full backup means desoldering.** See below. *Risk:* moderate to high for anyone without
   BGA-adjacent rework experience; the flashes are 8-pin SOIC-class parts beside BGAs on a dense
   main unit.

## Reading the chips off the board

No IC-7610 has been read this way; the method is the one SQ6EMM uses on the IC-9700 and IC-705
(see [../common/hardware/flash-eeprom.md](../common/hardware/flash-eeprom.md)):

- a **3.3 V** programmer (a CH341A modified for 3.3 V, or a 3.3 V tool) and flashrom; none of
  these parts is 5 V tolerant;
- **desolder** rather than clip: in circuit the CPU and its rail load the SPI lines, and on the
  IC-705 an in-circuit ID read returns zeros;
- confirm the JEDEC ID, read twice, compare, and only then think about writing;
- for IC6211, keep the whole 8 MiB to capture both display banks and the current
  selector at flash offset `0x7f0000`;
- for IC4211, read `0x50` (the array). Earlier versions of this page said to read the 64-byte
  Identification Page at `0x58` as well, because the emulator wires one there; the firmware study
  of Main 1.45 finds the settings driver addressing only `0x50` (8 Dec 2026, see
  [eeprom.md](eeprom.md)), so a `0x50` dump is taken as complete. Reading `0x58` too costs
  nothing.

*Risk:* heat damage to the part or the board, lifted pads, and putting a part back the wrong
way round. Nothing in software can undo a damaged board.

## Recovery routes

| Route | Exists? | What it would recover | Risk |
|---|---|---|---|
| Re-run the SD updater | yes, if the radio reaches its menus; stock 1.45 installed over a non-stock main image restores a stock slot that boots (emulator, 26 Dec 2026) | slot, FPGA flash, the display program, and a fallback set of the display fonts, icons and logo (the container carries it; the selected bank receives the domain-2 resources) | low |
| Slot select at power-on | **no** for the stock loader (it has no key combination); SQ6EMM's loader that adds one exists only for the IC-9700 and IC-705 | — | — |
| SQ6EMM loader | **no**: his IC-7610 repository decodes and re-packs only; there is no IC-7610 loader | — | — |
| Main-CPU JTAG | nets MTCK/MTMS/MTDI/MTDO/MNTRST/MNSRST and a trace port exist, but no socket is in the parts list and pads have not been looked for | in principle, as on the IC-7300: rewrite IC4201 in place | unknown until pads are found |
| Display-CPU JTAG | the same, D-prefixed | IC6211 | as above |
| RF-FPGA JTAG | ATCK/ATMS/ATDI/ATDO, buffered by IC9601/IC9602 (asterisked, probably not fitted) | the FPGA's configuration, not IC9651 directly | unknown |
| Front MCU | J101 (FINE, UB, reset) on the display unit | IC101's flash | needs a Renesas FINE tool; may be read-protected |
| Desolder and reprogram the flash | yes | anything in IC4201, IC6211, IC9651, given a dump of the same radio (or, for IC6211's resources, of another IC-7610; though a fallback resource set is in the update container and needs no dump) | moderate to high |
| Boot mode 4 (eSD) | the straps are resistors (R4001–R4004); changing mode means moving one | in principle a boot from SD | untried on any radio; see [../common/hardware/debug-access.md](../common/hardware/debug-access.md) |

**A dark radio.** If the bootstrap (IC4201 `0x000000`–`0x00ffff`) is corrupted the main CPU
cannot start, and the only described route is desoldering IC4201 and writing a known-good
image (the decoded domain 1 laid out as the updater lays it: bootstrap at 0, slot A at
`0x10000`). Since the bootstrap is identical in 1.30, 1.44 and 1.45, a dump of it from any of
those releases' files fits any of those radios. *Risk:* as for any desolder; and a wrong slot
image boots into a crash rather than staying dark, which is a better place to be.

**A radio that boots but whose FPGA or display does not come up.** Most likely a damaged
IC9651 or IC6211. Re-running the updater is the first thing to try, if the menus can be reached
at all; but the display CPU draws the whole screen, so a dead IC6211 most likely leaves the radio
blind, and an updater run then has to be done without seeing the menus. If the screen comes up
with frequencies and the scope but blank soft-keys and menus, the program is intact and the
resource area is not; re-running the updater should restore a working fallback set (the container
carries one — see "What there is to lose"), and a chip dump is needed only to recover the exact
assets that chip held. The emulator cannot yet show what the main CPU does when the FPGA never
raises its ready line.

## Recovering stock, and the updater's own safeguards

A full SD firmware update from Icom's stock 1.45 file now runs end to end in the emulator. That
settles what an owner facing a bad flash most wants to know: the stock SD updater is the route
back, and it is a safe route to take. The three results below sit alongside the surviving-slot
fact already in step 4 and the [Recovery routes](#recovery-routes) table, rather than repeating
it.

**An SD update with Icom's own file restores stock.** Installing stock 1.45 from the card over a
different main image produced a slot matching a stock build's, and after a power cycle the radio
reached operate on stock 1.45 (**confirmed (emulator)**). The recovery route is therefore the
ordinary update of step 4: if the menus can be reached, copy Icom's `.dat` to the card and run
it, whatever the slot held before. This is what the "Re-run the SD updater" row means.

**A bad file is refused before anything is written.** A corrupted update file is rejected with
"Illegal Data." before a single flash block is programmed (**confirmed (emulator)**), the
behaviour behind the stored-digest check in step 4. A truncated or damaged card cannot half-write
a slot; the running image is untouched.

**The one stage without a fallback is the front CPU.** It is reprogrammed only when its reported
version differs from the string the main image expects, and by the time that stage runs the Main
slot and marker are already switched (**confirmed (emulator)** for the ordering). A failure there
leaves a booting main image whose front controller may be a version behind — put right by
re-running the update, not a dark radio.

Together with the surviving-slot result (step 4: the marker moves last, so a power cut mid-slot
left the old slot booting), these make the stock SD updater the first thing to reach for in
recovery, and a safe thing to reach for: the worst a failed run costs is the attempt.

## Disagreements and open points

- **Whether the update rewrites IC9651 and IC6211 every time (settled).** Earlier versions of
  this page said this was not traced, nor the path by which domain 2 reaches IC6211. Both writers
  compare each sector and program only those that differ, and domain 2 reaches IC6211 in
  1,024-byte pages through the CS2 mailbox at `+0x1bc0`
  ([firmware.md](firmware.md#display-resource-banks);
  [firmware-implementation.md](firmware-implementation.md#8-settings-eeprom-sd-and-update),
  **confirmed (static)**).
- **"The display fonts and icons are in no update file; only a chip dump backs them up"
  (superseded 24 Nov 2026).** Earlier versions of this page (committed yesterday) stated that the
  display CPU's fonts, icons and logo live only on IC6211 and that a desoldered chip dump was the
  sole backup. An independent static analysis, 24 Nov 2026 verification, folded as the
  7610 session's Advance 66 (icom-emu `feature/7610-fw` `8c1689d`), overturns this: the old
  reading was an extraction artifact, and re-running the display CPU's resource loader recovered a
  usable fallback graphics package and two fallback faces from the domain-2 slot (detail under
  "What there is to lose"). The firm correction is that the update container carries a recoverable
  fallback set, so no chip dump is required to restore working fonts, icons and logo. The stock updater and replay now establish how the same inputs populate the upper
  package and fonts. [Display flash and resource trace](firmware.md#display-resource-banks)
- **The display flash "probably restored by domain 3" (superseded 24 Nov 2026, Advance 54).**
  Earlier versions of this page said IC6211 is probably rewritten from domain 3 and IC9651 from
  domain 2. Domain 2 is the display CPU's program; domain 3 is FPGA data. They also said part of
  IC6211 is restored by nothing; the fallback resource set (above) withdraws that.
- **Which chip the resources are on (settled 24 Nov 2026, Advance 63).** The 7610 session's
  verbal update named "IC4201/IC6211"; the service manual puts only IC6211 on the display CPU's
  SPI pins (IC4201 is the main CPU's). Agreed with the 7610 session, Advance 63 (`275d714`): the
  resources are most likely in IC6211's upper half, still inferred until a chip is dumped (see
  [hardware.md](hardware.md)).
- **What an interrupted FPGA or display write does**: unknown.
- **JTAG pads**: the board-layout pages (PDF pages 61–74) have not been searched for them.
- **Whether Save Setting carries more alignment** than REF and DPD: unknown.
- **J101's readability**: unknown.
- **`1A D0` without a password: the strength of the evidence.** Until the 23 Nov 2026 audit the
  Evidence table marked this "confirmed (static)". On the IC-7610 only the table entry and its
  permission bits have been read; the handler that erases the settings and checks no password was
  traced on the IC-9700, and [civ-commands.md](civ-commands.md) marks the 7610 row inferred. The
  warning in step 6 stands either way.

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| Flash and EEPROM parts | *IC-7610 Service Manual* S-15418XZ-C1, parts list (PDF pages 19, 37–39) | confirmed |
| IC6211 on the display CPU's SPI pins | same, MAIN 7/11 (PDF page 90); block diagram (PDF page 77) | confirmed |
| A fallback set of display fonts, icons and logo is carried in the domain-2 slot (package `0x18010000`/`0x180f4648`, 4,770,804 B, sha `4dfac9d1…`; faces `0x18320004`/`0x18370004`); no chip dump needed for it | an independent static analysis, 24 Nov 2026 verification, folded as the 7610 session's Advance 66 (icom-emu `feature/7610-fw` `8c1689d`); supersedes the "in no update file" reading of Advances 56–58 (fdc56d4, `:2702-2854`) | confirmed (static, independent analysis); bank-selection policy confirmed by the display updater replay |
| IC-7610 upper display resource bank receives the same domain-2 body as the lower bank | [Display flash and resource trace](firmware.md#display-resource-banks) | confirmed (stock instructions and synthetic flash replay) |
| Domain 2 = display program, domain 3 = FPGA data | same, `:2513-2533` (Advance 54) | confirmed (static) for domain 2; domain 3's target inferred |
| Information screen lists four units | icom-emu branch feature/7610-fw at 275d714, `notes/ic7610-emulation.md:3245-3246` (Advance 63) | confirmed (secondary) |
| Bootstrap identical 1.30, 1.44, 1.45 | icom-emu `feature/7610-fw-diff:machines/ic7610/notes/firmware-versions-diff.md` §2 | confirmed |
| MD5 checked before writing | `feature/7610-fw:notes/ic7610-updater.md:12-17` | confirmed (static) |
| Main slot: marker moved last, old slot kept; a power cut mid-slot leaves the old slot booting; stock 1.45 over a non-stock main image restores a stock slot that boots | an emulator run, 26 Dec 2026, the stock 1.45 file | confirmed (emulator) |
| A corrupted update file is refused with "Illegal Data." before any flash block is written | an emulator run, 26 Dec 2026 | confirmed (emulator) |
| The front CPU is reprogrammed only on a version mismatch, and by that stage the Main slot and marker are already switched | an emulator run, 26 Dec 2026 | confirmed (emulator) |
| Update procedure, 1 s hold, power-loss warning | Icom, *IC-7610 Advanced Manual* A7380-2EX-6a, §13, pp. 99–100 | confirmed |
| Stepping stones | Icom Japan release pages (see [firmware.md](firmware.md)) | confirmed (official web pages) |
| Save/Load Setting with REF and DPD options; Save Form | Advanced Manual §6, pp. 64–65; *Firmware Update Information* V1.10 sheet | confirmed |
| Adjust-mode entry | SM Section 4, PDF page 13 | confirmed |
| `1A D0` unprotected | [../common/civ/undocumented.md](../common/civ/undocumented.md); [civ-commands.md](civ-commands.md) (`1A D0` row) | inferred: the entry and its normal-state permission bit are read from the IC-7610 table; that the handler erases with no password was traced on the IC-9700 only |
| No IC-7610 loader from SQ6EMM | SQ6EMM `ic7610-bring-your-own-firmware` README (f950094) | confirmed |
| JTAG and trace nets, no socket | SM MAIN 5/11 and 7/11 (PDF pages 88, 90); parts list | confirmed (nets); pads unknown |
| RF-FPGA JTAG buffers asterisked | SM MAIN 11/11 (PDF page 94) | confirmed (drawing); fitting inferred |
| J101 FINE header | SM DISPLAY UNIT 1/2 (PDF page 81) | confirmed (nets); function inferred |
| Desolder method | SQ6EMM's IC-9700 and IC-705 flash-layout notes, via [../common/hardware/flash-eeprom.md](../common/hardware/flash-eeprom.md) | confirmed elsewhere; untried here |

Credits: the off-board reading method is SQ6EMM's (MIT), credited and not copied. The updater,
bootstrap and resource-flash findings are the 7610 Emulator session's (icom-emu, MIT).
