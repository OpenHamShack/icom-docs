# IC-7300 settings, calibration and the EEPROM

The IC-7300 keeps everything that is particular to one radio in a 16 KiB I²C EEPROM, IC351 (a
Giantec GT24C128B on RIIC2 at `0x50`, with its address pins and write-protect pin tied to ground,
so it is never write-protected; service manual, PDF page 64): the menu settings, the memories, the last operating state,
the region diode scan, and at least one block of factory alignment. The firmware does not treat it
as one structure. It is a set of fixed-offset regions, each mirrored in RAM, with a 16-byte format
signature that changes when Icom changes the layout. Five layouts have shipped. A newer firmware
converts an older layout; an older firmware that finds a newer one resets everything to its own
defaults. This page gives the map as far as it is known, the layouts and what happens across
them, when the radio writes, how the reset and service modes are entered, and what a backup has to
include. It matters because the EEPROM is the one part of the radio that Icom's files cannot
restore.

**Addresses.** Firmware code addresses on this page are release 1.42 unless the sentence or row
says E1.43. E1.43's code sits `+0x1c`, `+0x24` or `+0x20` higher, depending on the region (see
[firmware.md](firmware.md#memory-map-deltas-from-the-family-skeleton)); RAM, EEPROM and peripheral addresses are the same in both.

See also: [../common/hardware/flash-eeprom.md](../common/hardware/flash-eeprom.md) (the part, its
Identification Page), [../common/civ/undocumented.md](../common/civ/undocumented.md) (the `1A`
service commands), [../common/modding/risks.md](../common/modding/risks.md),
[firmware.md](firmware.md), [backup-and-recovery.md](backup-and-recovery.md).

## The map, as far as it is known

Offsets are EEPROM byte addresses. The firmware reads and writes through a generic
`(offset, buffer, length)` pair of routines (`nvram_read_at_offset` / `nvram_write_at_offset`,
1.42), so most of what follows was found by reading the offset passed at each call site. Only
about a quarter of the 73 read sites have been examined.

| Offset | Length | Content | Status |
|---|---|---|---|
| `0x0020` | `0x400` | operating records, mirrored from RAM `0x203dcad6` | confirmed (static, E1.43) |
| `0x0420` | `0x129c` | memory channels, mirrored from RAM `0x203dced8` | confirmed (static, E1.43) |
| `0x16c0` | `0x358` | scope settings, mirrored from RAM `0x203de174` | confirmed (static, E1.43) |
| `0x1a20`… | `0x5e0` (region 2) | Set-mode items, mirrored from RAM `0x203de4cc` | confirmed |
| `0x1a8f` | 1 | "Opening Message" on/off (item `0x70`); gates the boot splash | confirmed (emulator) |
| `0x1a90` | 10 | MY CALL (item `0x71`), ten spaces by default | confirmed (emulator) |
| `0x1a78`–`0x1a7c` | 1 each | a run of single-byte settings (skipping `0x1a7b`) | purpose not traced |
| `0x1a7d`–`0x1a81` | 1 each | the USB port's settings, RAM `+0x5d`–`+0x61`: CI-V USB Port, CI-V USB Baud Rate, CI-V USB Echo Back, USB Serial Function, RTTY Decode Baud Rate (values on [civ.md](civ.md)) | confirmed (static, 1.42) in RAM; the EEPROM offsets follow from region 2's mirror (inferred) |
| `0x2000`–`0x21ff` | 8 × 64 | the operating state (frequency and VFO), in a wear-levelled ring of eight 64-byte slots, the current one chosen by `0x3e40`; written only at power-off | confirmed (code + emulator) |
| `0x3df0` | 16 | stamped `SX3765 V0.9H-000` at every cold boot; not read back anywhere found | confirmed (code) |
| `0x3e00` | 1 | bit 7: the radio was on at the last power-down, so switch on at once at the next power-up rather than wait for POWER | confirmed |
| `0x3e40` | 1 | selects which of the eight operating-state slots at `0x2000` is current (0–7) | confirmed (static, E1.43); corrected 8 Dec 2026, previously read as a selector into a table of parameter IDs |
| `0x3e44` | 4 | the diode-matrix scan result, rewritten when it changes | confirmed |
| `0x3e80` | 16 | **settings format signature**, `SX3765 Vx.xx-000` (below) | confirmed |
| `0x3ec0` | `0xb4` | **meter adjustment block** (below); copied to RAM `0x203dee04` | confirmed |
| `0x3fc0` | 16 | a second signature, compared with `SX3765 V0.30-000` at cold boot; repaired if wrong | confirmed (code) |

The older settings loader (the one for format V3.41) reads blocks at `0x0040` (`0x129c` bytes),
`0x12e0` (`0x338`) and `0x1620` (`0x468`). These are the 1.11–1.14 layout; the current loader's
region table puts its blocks elsewhere. The live loader has four regions, each
`{RAM base, shadow base, EEPROM offset, length}`.

**The current map in brief** (added 8 Dec 2026; **confirmed (static)**, firmware study of E1.43,
layout V4.81, mapper `0x20071208`). All four regions are now placed: `0x0020` (`0x400` bytes,
operating records), `0x0420` (`0x129c`, the memory channels: 99 plus P1/P2, 32 bytes each),
`0x16c0` (`0x358`, scope settings) and `0x1a20` (`0x5e0`, the SET block), followed by the eight
64-byte operating-state slots at `0x2000`, selected by `0x3e40`. The SD settings file carries
these four blocks, the selected slot and `0x3e44`, but not the calibration at `0x3ec0`. Field
owners inside the blocks are still largely open. The full table and the memory-record layout are
on [firmware-implementation.md](firmware-implementation.md#7-settings-eeprom-sd-and-update).

### The meter adjustment block (`0x3ec0`)

The block is where the adjust mode stores its items. The adjust mode edits a working copy in RAM
`0x203dee04` (shadow `0x20390b50`); its save routine (`0x2000790c`) compares the two and writes
only the changed span, at `0x3ec0` plus the offset. g is the band group: 0 HF, 1 50 MHz, 2 70 MHz.
The item names are those of the 1.42 adjust screen.

| Offset in block | Adjust item | Content |
|---|---|---|
| `+0x00`, `+0x02`, `+0x04` | (S0 has no item), HF S9 LEVEL, HF S9+60 LEVEL | S-meter points, u16 |
| `+0x06`–`+0x23` | POWER HF/50M/70M 1%, 10%, 50%, 100% | Po meter (FORL), u16, five points per group at `+0x06 + 10g` (the 0-W point has no item) |
| `+0x24`–`+0x32` | the same items | RF POWER level per point, one byte, at `+0x24 + 5g` |
| `+0x33`–`+0x35` | POWER HF/50M/70M TUNE | tune power, one byte per group |
| `+0x36` | POWER DOWN | one byte |
| `+0x38`–`+0x49` | ALC HF/50M/70M | u16 low and high at `+0x38 + 4g`, mid at `+0x44 + 2g` |
| `+0x4a`–`+0x61` | POWER … 100% (matched load), SWR2(HF/50M/70M) (2:1 load) | SWR meter FORL and REFL, u16, at `+0x4a + 8g` and `+0x4e + 8g` |
| `+0x62`–`+0x8b` | DRIVE HF/50M/70M; TX Total HF/50M/70M Gain | 14 three-byte segment rows; the gain is byte 2 of a row |
| `+0x8c`, `+0x8d` | Total Gain PRE OFF set, Total Gain PRE1 set | one byte each |
| `+0x8e`–`+0x90` | DSP TX TotalGain HF/50M/70M | one byte per group; **disputed**: the receive builder feeds `+0x8e + g` into byte 0 of DSP word `27` (receive levels), g chosen by band profile; both readings are kept and the law is unknown (see "Disagreements") |
| `+0x91` | REF OSC | reference-oscillator trim |
| `+0x92`–`+0x96` | FINAL ID REF, DRIVER ID REF; FINAL1 IDV, FINAL2 IDV, DRIVER IDV | idling-current targets (value × 100) and bias steps |
| `+0x97`–`+0x9b` | ID APC REF HF/50M/70M; VD APC START, VD APC 75% | one byte each |
| `+0x9c`, `+0x9e` | VDL IDL SET | two u16 readings |
| `+0xa0`–`+0xa2` | POWER AM Ratio HF/50M/70M | |
| `+0xa3`–`+0xae` | Tune IREFV HF 50M, Tune IREFV 70M | 11 bytes (slot chosen by the step table at `0x20189204`), then one byte |
| `+0xaf`–`+0xb3` | **spare** (**inferred**, read + emulator): nothing reads these bytes except the whole-block copy routines; the tuner IREFV bytes end at `+0xae` | 5 bytes |

The tabs of the adjust screen are FRONT, Preset, TX/ID, TUNER/REF and RX. Some items store
nothing: Total Gain PRE OFF/PRE1 ref, ID-APC, TX POWER SET, POWER 50M/70M SET, FINAL/DRIVER ID SET
and the four checks (KEY, VR, LED, TW Calibration) are DSP measurements, checks or headers. The
mapping is static, from the item table at `0x20188ec8` and the setter and procedure routines it
indexes, with the S9 LEVEL value checked on the emulator's adjust screen (IC-7300 session test
results, 22 Nov 2026, claim 2).

The S-meter reading itself comes from the DSP (bits 25..16 of its receive status word) and is
scaled through these points. The other meters come from the CPU's analogue inputs
([hardware.md](hardware.md)). In the emulator's EEPROM this block is zero, which is why its S-meter
sat at S9 until the live-receiver bridge filled the S-meter points; the build script seeds the
transmit values in `tx_adjust()`. That seed leaves TUNE power at 0 in all three groups and nothing
in the IDV, DRIVE, REF OSC or IREFV entries.

So the gain, idling-current and reference-oscillator adjustments that the service procedure sets
are in this block too, not only the meters. The DSP's own CPU-writable
store at `0x028000`–`0x04ffff` of IC902 is reachable by command words `0xA0`–`0xAF`
([../common/links/dsp-protocol.md](../common/links/dsp-protocol.md)) but written by no release from
1.11 to 1.43, and never read back over the link (**confirmed (static + emulator)**); its purpose is
still "settings or calibration, probably", and what a real board holds there is unknown.

**Against the service manual.** The adjustment procedure (*IC-7300 Service Manual*,
S-15218XZ-C1, §4, PDF pages 16–21) walks through these items, in this order: under RX, Total Gain
PRE OFF ref and set, Total Gain PRE1 ref and set, HF S9 Level and HF S9+60 Level; under TX/ID, the
idling currents (VDL IDL Set, FINAL ID SET, FINAL1 IDV, FINAL2 IDV, DRIVER ID SET, DRIVER IDV),
then the power points (TX POWER SET, then per band TX Total Gain, POWER 1 %, 10 %, TUNE, 50 % and
100 %, POWER AM Ratio, and POWER 50M SET and 70M SET between the bands), then ALC, DRIVE and SWR2
per band and ID-APC; under TUNER/REF, Tune IREFV HF 50M, Tune IREFV HF 70M (versions #03, #05 and #06
only) and REF OSC, set to 50.100000 MHz ±1.2 Hz on a counter. Every one of these is in 1.42's item
table, with small differences of spelling and case (1.42 has "Tune IREFV 70M"). 1.42 also has
items the manual's procedure never uses: POWER DOWN, FINAL ID REF and DRIVER ID REF, ID APC REF
per band, VD APC START and 75 %, DSP TX TotalGain per band, and the KEY, VR, LED and TW Calibration
checks. "FIL2" appears in the manual only inside screen illustrations; it is the normal screen's
filter label, visible behind the adjust panel, not an item. This settles claim 2
([open-questions.md](open-questions.md)): the unofficial extract's names were the manual's.

## Settings layouts across releases

| Releases | Signature at `0x3e80` |
|---|---|
| 1.11–1.14 | `SX3765 V3.41-000` |
| 1.20, 1.21 | `SX3765 V4.41-000` |
| 1.30 | `SX3765 V4.61-000` |
| 1.40 | `SX3765 V4.71-000` |
| 1.41, 1.42 | `SX3765 V4.81-000` |

The layout and the main image are versioned separately: 1.11 to 1.14 share one layout, and 1.20 and
1.21 another, although each changed the main image. 1.14's `V4.32` is its build tag, a different
string that changes every release; an earlier icom-emu table grouped 1.14 with 1.20 under `V4.41`,
and is corrected on main (commit `4afa906`).

**Upgrading.** At cold boot the firmware compares the signature with the current one (`V4.81` in
1.42). If it differs, a converter looks it up in a four-entry table of older signatures (V3.41,
V4.41, V4.61, V4.71), each with its own loader function, and brings the settings forward. So any
supported upgrade keeps settings and memories. This is now confirmed in the emulator: 1.14 → 1.42
(V3.41 → V4.81), 1.30 → 1.42 and 1.40 → 1.42 each kept MY CALL, bass, beep, TX delay, a memory
channel (frequency, mode, name) and the VFO frequency and mode, with the `0x3ec0` calibration
block unchanged. The converters form a chain of one-step stages (matcher at `0x20024738`,
signature table at `0x2018d1c0`, chain at `0x200244f8`, all in 1.42). The commit order is: blank
the signature at `0x3e80`, copy, then write V4.81. So an interrupted conversion leaves a blank
signature, which the next boot treats as unformatted, rather than a half-converted layout. The
same chain loads older settings files from the SD card. V4.71 and V4.81 share a layout; only the
signature digit differs.

**Downgrading.** An older release that finds a signature it does not know (a newer one) clears bit 7
of `0x3e00`, waits for POWER, then rewrites the EEPROM in its own layout with its own defaults.
Writing an old signature over newer contents does not work: the old release reads the bytes as its
own layout and the screen comes up garbled. The meter block at `0x3ec0` **survives** a downgrade
reset (**confirmed (emulator)**): with a distinctive pattern written into `0x3ec0`–`0x3f73`, 1.42
switched on and off, then an older release switched on and off on the same file, 1.42 → 1.14
rewrote 3,422 bytes (signature now V3.41) and 1.42 → 1.30 rewrote 3,429 bytes (V4.61), and the
block was byte-identical both times (icom-emu `machines/ic7300/tools/eeprom_downgrade_check.py`,
run 22 Nov 2026; commit `33a526e`). That is the emulator's EEPROM and two releases; it has not been
tried on a radio, nor checked whether the older release reads the block as the newer one wrote it.
Icom's
own 1.41 page warns that reverting to 1.41 from a later release may reset settings and memories. To carry settings down, save them first with
SET > SD Card > Save Form set to the older format (Full Manual, pp. 8-4, 12-13).

## When the radio writes the EEPROM

| What | When | Mechanism |
|---|---|---|
| Menu settings and memories | as they change | a write-back pump compares each region in RAM with a shadow copy and sends 32 bytes a tick |
| Operating state (frequency, VFO) | at power-off only | written into the next slot of the `0x2000` ring |
| `0x3e00` "was on" bit | at power-off, and when a downgrade is detected | |
| Diode scan (`0x3e44`) | at cold boot, if the scan differs | |
| `0x3df0` stamp | twice at every cold boot | |
| Format signature, reset defaults | after a reset or a layout change | |

The practical consequence: pulling the DC lead on a running radio loses the last frequency but not
the menus. An emulator that keeps its EEPROM in a file must power the radio off before quitting,
for the same reason.

## Resets

| Reset | How (Icom) | What it keeps |
|---|---|---|
| Partial | SET > Others > Reset > Partial reset | memories, MY CALL, memory keyer, RTTY memory, User Band Edge, REF Adjust, fixed edges, PRESET (Full Manual, p. 14-4) |
| All | SET > Others > Reset > All reset; or hold CLEAR and V/M while pressing POWER, when the Set mode cannot be reached | nothing: factory defaults (p. 14-4) |
| CI-V `1A D0` | undocumented, no password | factory reset; see [../common/civ/undocumented.md](../common/civ/undocumented.md) |
| Downgrade | installing a release with an older layout | nothing (above) |

In the firmware both menu resets run one routine over a 326-entry table of item defaults, with six
items given region-specific defaults from the diode matrix. Running each reset through the touch
screen and diffing the EEPROM before and after — with a value planted in every item first — settles
two points that earlier readings had wrong, and confirms the manual's keep-list (p. 14-4) for every
item tested (**confirmed (emulator)**, 1.42; Partial rewrote 26 bytes, All 91):

- **The reset-type labels were read the wrong way round.** All Reset is request 3 = `reset_type` 0
  and clears everything; Partial Reset is request 5 = `reset_type` 1 and **keeps** the REF Adjust,
  the Fixed Edges, the User Band Edges, the memory channels, the memory keyer and MY CALL while
  resetting the VFO and the menu settings. The dispatcher (`0x2003dcc0`) skips item `0x71` (MY CALL)
  and items `0x8f`–`0xf6` when the type is not 0 — that is Partial — which is why MY CALL survives
  it; type 0 (All) also calls `0x2003d5e4`, `0x2004bf24` and `0x2001f400`. The earlier reading had
  All keeping MY CALL and Partial resetting it, which is backwards.
- **Partial Reset does not wipe the User Band Edges; the manual is right.** The routine `0x20045800`
  runs on both resets, but it is not the User Band Edge list: it sets the first u32 of eleven
  eight-byte slots at `0x203ddcbc` (EEPROM `0x1204`) to `0xffffffff` — most likely the memo pad
  (**inferred**; its writer de-duplicates a new entry against the slots with an eight-byte compare,
  which is memo-pad behaviour, and the manual does not list memo pads among the kept items). The
  User Band Edges live at `0x203de24c` (EEPROM `0x1798`) and Partial leaves them untouched. The
  earlier belief that both resets wipe the User Band Edges was wrong.

RTTY memory and PRESET memory were not tested (no CI-V route to plant them). The emulator's factory
EEPROM was captured after an All reset and then a Partial reset, so that MY CALL holds ten spaces
and can be typed into.

Neither reset is meant to touch the alignment.

## Service and adjust modes

The IC-7300 has a factory alignment mode named "SX-3765 Adjust". Two ways into it are known, and
both are **confirmed** to reach the same state (IC-7300 session test results, 22 Nov 2026, claim 1):

1. **CI-V `1A E0`** with the password `SX-3765 Adjust`. This is in the 1.42 command table; the
   radio restarts without replying and comes up in ADJUST MODE. `1A E1`–`E5` then select steps and
   write values. Found by SQ6EMM on the later radios and present in the IC-7300's table
   ([../common/civ/undocumented.md](../common/civ/undocumented.md), [civ-commands.md](civ-commands.md)).
   Without the password the radio answers `FA`.
2. **A shorted plug in [REMOTE] and MENU + FUNCTION held at power-on.** This is the service
   manual's own method: connect the "shunt plug" (a 3.5 mm mono plug with its tip shorted to its
   sleeve) to [REMOTE], hold [MENU] and [FUNCTION], and switch on; to leave, remove the plug and
   switch off and on again (*IC-7300 Service Manual*, S-15218XZ-C1, §4-1, PDF pages 16–17). The key check
   (`0x2002ae18` in 1.42) runs when the radio is switched on with POWER, not on the first pass
   after DC is applied. It needs MENU and FUNCTION (register `0x0d`, bits 3 and 4 of the
   front-panel report) held **and** P6_10 low. P6_10 is CRXD, SCIF0's receive pin, which is the
   CI-V line of the [REMOTE] jack, read as a raw pin; the shorted plug holds it low. With all three
   it sets the power-on mode byte (`0x203902de`) to 1. The CI-V route reaches the same byte
   through the restart path, so both draw the same ADJUST MODE screen. Nothing is stored: remove
   the plug and power-cycle, and the radio starts normally.

In the emulator, the plug and keys gave the ADJUST MODE screen (tabs FRONT, Preset, TX/ID,
TUNER/REF and RX, the same tabs as the manual's illustration, PDF page 17); the keys without the plug gave the normal screen; and `1A E0` gave a
pixel-identical ADJUST MODE screen. The adjust items are tabulated with the block they write,
above. The neighbouring power-on checks are MENU + EXIT (mode 5, touch-screen calibration: Icom's
own recovery for a touch screen too far out to reach the menu, Full Manual, p. 14-3) and
CLEAR + V/M (all reset).

**Everything in adjust mode writes calibration.** Do not enter it on a radio without an EEPROM
backup, and preferably not at all. See [../common/modding/risks.md](../common/modding/risks.md).

Also present: a factory **FRONT CHECK** sequencer (key and display tests, reached through
SCIF1, the USB port's own CI-V UART, which the factory service mode also uses) and an SD-card path string `C:\IC-7300\IC-7300_factory`. The notes once
gave that path a loader of its own, which checked a header against the DSP's identity records and
three MD5s, and read it as a factory calibration restore. Those two routines (`0x200253f4` and
`0x20025650`) turn out to be the firmware update's own checks: they open the file chosen in the
SD browser, refuse a bad header or MD5 with "Illegal Data.", and use the identity comparison only
to choose which DSP-side components to reflash (emulator; IC-7300 session test results, 23 Nov
2026, H1; icom-emu `notes/kernel-rtos.md` and `notes/multi-cpu-images.md`, commit `2af59fd`;
[../common/firmware/update-mechanism.md](../common/firmware/update-mechanism.md)). They are not a
calibration path. What the `IC-7300_factory` string itself is used for is still open: an older
note links it to a third routine (`0x20025300`) that was never fully traced.

## Backing up the EEPROM

| Method | Gets | Notes |
|---|---|---|
| SET > SD Card > Save Setting | settings, memories, CI-V address, REF Adjust | a settings export (8,224 bytes in the emulator), not an EEPROM image; calibration is almost certainly not in it |
| Desolder IC351 and read it (3.3 V, 24C-mode programmer) | the whole 16 KiB array | the firmware never uses the Identification Page at `0x58`, but reading it too costs nothing ([open-questions.md](open-questions.md), claim 9) |
| An I²C read through JTAG | the whole array, radio in place | not built; see [backup-and-recovery.md](backup-and-recovery.md) |
| Clip on the board | — | jeskko's attempt to tap the EEPROM's bus lifted a pad; the SOIC-8 and its pull-ups are too small for clips. Use fine soldered wires or desolder |

The procedure, with the risk at each step, is in [backup-and-recovery.md](backup-and-recovery.md).

## Disagreements and open points

- **The "factory file" loader (corrected, 23 Nov 2026).** Earlier versions of this page said the
  `IC-7300_factory` path had a loader checking a header and three MD5s, and left open whether it
  was a calibration restore. The two routines are the firmware update's file checks (H1; above);
  the path string's own use is open.
- **The reset-type labels** — settled (above). The code's labels were read reversed: All = request
  3 = `reset_type` 0, Partial = request 5 = `reset_type` 1, and the manual's keep-list holds.
- **User Band Edge on a Partial reset** — settled (above). Partial keeps it, as the manual says; the
  routine (`0x20045800`) once thought to wipe it clears eleven eight-byte slots that are most likely
  the memo pad, not the band edges.
- **Where the rest of the calibration is.** Every stored adjust item is in the `0x3ec0` block (claim 2);
  `+0xaf`–`+0xb3` of it is **spare** — nothing reads it but the whole-block copy, the tuner IREFV
  bytes ending at `+0xae` (**inferred**, read + emulator). Whether the DSP-flash store holds
  anything more is unconfirmed.
- **`0x3fc0` and `0x3df0`.** Both hold signature-like strings older than any shipped layout
  (`V0.30`, `V0.9H`). Their purpose, beyond being checked and repaired at cold boot, is not known.
  The IC-7610 also keeps markers at `0x3e00` and `0x3fc0`.
- **MENU + EXIT at power-on** (audit, 23 Nov 2026). This page called it "mode 5, probably the
  FRONT CHECK screen; not run", following the claim-1 test notes. The Full Manual (p. 14-3) gives
  MENU + EXIT with POWER as the way to the touch-screen calibration screen, which is also what
  icom-emu `notes/front-panel-report.md` §4 and [front-panel.md](front-panel.md) say. Corrected to
  touch calibration; the emulator has not drawn that screen.
- **Regions 0, 1 and 3 (placed, 8 Dec 2026).** This page said they were not decoded. They are
  `0x0020` (operating records), `0x0420` (memories) and `0x16c0` (scope settings); see "The
  current map in brief". Their field-by-field contents are still largely open.
- **`0x3e40` (corrected, 8 Dec 2026).** This page called it a selector into an 8-entry table of
  further parameter IDs. It selects which of the eight operating-state slots at `0x2000` is
  current ([firmware-implementation.md](firmware-implementation.md#7-settings-eeprom-sd-and-update)).
- **`+0x8e`–`+0x90` of the adjustment block (open, 8 Dec 2026).** The adjust screen's item table
  labels these bytes "DSP TX TotalGain" per band group. The firmware study of E1.43 finds the
  receive builder loading `+0x8e + g` (g by band profile) into byte 0 of DSP word `27`, the
  receive levels, beside `+0x8c`/`+0x8d` in byte 1. Both readings are kept; which consumers the
  bytes really have, and the law, are unknown.
- **`0x3e44` (reconciled).** This page called it the diode-matrix scan result and
  [firmware-implementation.md](firmware-implementation.md#7-settings-eeprom-sd-and-update) a
  destination cache. They are one reading in two words: the scan result is what the firmware
  derives the destination (version) code from at cold boot
  ([hardware.md](hardware.md#the-region-diode-matrix)), so the stored copy is that code's cache.
- **The Identification Page** of the GT24C128B. The 1.42 main firmware never addresses it: every
  RIIC2 access uses the device bytes `0xa0`/`0xa1`, never `0xb0`/`0xb1` (IC-7300 session test
  results, 22 Nov 2026, claim 9). Whether the factory wrote anything there is unknown; a read of
  7-bit address `0x58` on a radio (harmless) would show it.

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| Part, bus, address; WP grounded | [../common/hardware/flash-eeprom.md](../common/hardware/flash-eeprom.md); IC-7300 Service Manual (S-15218XZ-C1), PDF pages 22 and 64 | confirmed |
| Parameter offsets `0x3df0`, `0x3e00`, `0x3e40`, `0x3e44`, `0x3e80`, `0x3fc0`, legacy blocks | icom-emu `notes/eeprom-catalogue.md`; `notes/kernel-rtos.md`, "`cold_boot_hw_init`'s own call-by-call sweep" | confirmed (static) |
| Region 2, MY CALL `0x1a90`, Opening Message `0x1a8f` | icom-emu `notes/ui-menu.md` (MY CALL and Opening Message entries) | confirmed (emulator) |
| USB settings at RAM `0x203de4cc` `+0x5d`–`+0x61` (zarthur's labels one field late) | icom-emu `notes/kernel-rtos.md:617-626` (commit `128e004`); [civ.md](civ.md) | confirmed (static, 1.42); EEPROM offsets inferred |
| Blocks `0x0020`, `0x0420`, `0x16c0`, `0x1a20`; `0x3e40` selects the `0x2000` slot; `+0x8e + g` into DSP word `27` byte 0 | firmware study of E1.43, mapper `0x20071208` | confirmed (static) |
| Wear-levelled ring at `0x2000`; write-back pump | `notes/kernel-rtos.md`, same sweep | confirmed (static) |
| Operating state written only at power-off; menus on change; `0x3e00` bit 7 | IC-7300 session handover, 22 Nov 2026, §1; `notes/ic7300-signal-chain.md`, "Power-off and wake" | confirmed (emulator) |
| Meter block layout and RAM copy | IC-7300 session handover, 22 Nov 2026, §1 | confirmed (emulator) |
| Upgrades 1.14/1.30/1.40 → 1.42 keep settings; converter chain addresses; commit order | IC-7300 session test results, 22 Nov 2026 (icom-emu commit `cc65813`, `machines/ic7300/tools/eeprom_upgrade_check.py`) | confirmed (emulator, static) |
| Signatures per release; converter table; downgrade behaviour | icom-emu `machines/ic7300/notes/firmware-versions-diff.md` §4 (1.14 = V3.41 since commit `4afa906`); `notes/eeprom-catalogue.md` | confirmed (static + emulator) |
| `0x3ec0` block byte-identical after 1.42 → 1.14 and 1.42 → 1.30 | icom-emu `machines/ic7300/tools/eeprom_downgrade_check.py`; `machines/ic7300/notes/firmware-versions-diff.md` §4 and `notes/firmware-versions.md` (commit `33a526e`) | confirmed (emulator) |
| Reset scopes; CLEAR + V/M | Icom, *IC-7300 Full Manual*, A7292-4EX-11, pp. 12-14, 14-4 | confirmed |
| Reset routine, item table, band-edge wipe, `0x71`/`0x8f`–`0xf6` | icom-emu `notes/diode-matrix.md`, "Trigger chain" and following | confirmed (static); labelling disputed |
| Save Setting, Save Form, Load Setting contents | Full Manual, pp. 8-4, 8-6, 12-13 | confirmed |
| `1A E0` password | [../common/civ/undocumented.md](../common/civ/undocumented.md) (SQ6EMM's finding; the IC-7300 table read here) | confirmed (static) |
| MENU + FUNCTION, MENU + EXIT, CLEAR + V/M boot checks | icom-emu `notes/front-panel-report.md`, §4; MENU + EXIT as touch calibration: Full Manual, p. 14-3 | confirmed (static + manual) |
| Adjust mode by shorted [REMOTE] plug (P6_10 low) and MENU + FUNCTION; same state as `1A E0` | IC-7300 Service Manual (S-15218XZ-C1), §4-1, PDF pages 16–17; IC-7300 session test results, 22 Nov 2026, claim 1; first reported in `notes/kernel-rtos-history.md` (jeskko's user) | confirmed (manual + static + emulator) |
| Adjust item names and their offsets in the `0x3ec0` block | IC-7300 session test results, 22 Nov 2026, claim 2 | confirmed (static) |
| The manual's adjustment items, REF OSC 50.100000 MHz ±1.2 Hz | IC-7300 Service Manual (S-15218XZ-C1), §4-2 to §4-6, PDF pages 17–21 | confirmed |
| FRONT CHECK, `IC-7300_factory` path string | `notes/front-panel-report.md`, §4; `notes/kernel-rtos-history.md`; `notes/kernel-rtos.md` (SD-menu dispatch) | confirmed (static); purpose unknown |
| `0x200253f4`/`0x20025650` are the update file's header and MD5 checks, not a factory-file loader | IC-7300 session test results, 23 Nov 2026, H1; icom-emu `notes/kernel-rtos.md`, `notes/multi-cpu-images.md` (commit `2af59fd`) | confirmed (static, emulator) |
| Identification Page never addressed by 1.42 | IC-7300 session test results, 22 Nov 2026, claim 9 | confirmed (static) |
| Pad damage when clipping onto the EEPROM bus | `notes/ic7300-hardware.md`, IC351 row | confirmed (jeskko's account) |

Credits: the EEPROM catalogue, the settings-integrity subsystem and the reset analysis are jeskko's
(icom-emu `notes/`, MIT). The power-off behaviour, the meter block and the cross-version layout
table, and the USB settings bytes, are the 7300 Emulator session's. The `1A` service commands were first described by SQ6EMM
(MIT). Reset behaviour is summarised from Icom's Full Manual.
