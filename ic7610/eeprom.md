# IC-7610 settings, calibration and the adjust mode

The IC-7610 keeps its settings and its factory alignment in a 16 KiB I²C EEPROM on the main unit
(IC4211, a GT24C128B on the main CPU's RIIC0). At first very little of its layout was known: an
operate-state value and two version markers, found because the emulator would not power on
without them. Firmware study of Main 1.45 has since mapped its main spans, including where the
two calibration blocks live (below; full map in
[firmware-implementation.md](firmware-implementation.md#8-settings-eeprom-sd-and-update); updated
8 Dec 2026). Two more EEPROMs sit on the Digi-Sel preselector units, and a third small one on the
main unit is the USB 3 bridge's configuration store. This page gathers what is known for this radio: the parts, the few mapped
offsets, how the layout is versioned and what a downgrade does, what Icom's settings file carries,
and how the factory adjust mode is entered. The family picture is in
[../common/firmware/settings-eeprom.md](../common/firmware/settings-eeprom.md) and is not
repeated.

See also: [../common/firmware/settings-eeprom.md](../common/firmware/settings-eeprom.md),
[../common/hardware/flash-eeprom.md](../common/hardware/flash-eeprom.md),
[backup-and-recovery.md](backup-and-recovery.md), [emulator.md](emulator.md).

## The parts

| Ref | Part | Size | Bus | Contents |
|---|---|---|---|---|
| IC4211 | GT24C128B-2ZLI-TR | 16 KiB | main CPU RIIC0, `0x50` only (see `0x58` below) | settings, memories, operate state, version markers and the two calibration blocks |
| IC1 on DIGISEL-A, IC1 on DIGISEL-B | CAT24C256XI-T2 | 32 KiB each | on each preselector unit | most likely the Digi-Sel's LC table: Icom say each unit stores the setting for about 380 frequency points in "the memory of the Digi-Sel unit" |
| IC9481 | BR24L16FV-WE2 | 2 KiB | the FT601Q's own bus | the FT601Q's configuration EEPROM (**confirmed (manual)**, service manual sheet 10-14); contents unknown |

The Digi-Sel reading rests on Icom's Technical Report Vol. 3 (Section 01), which says the LC
values for each receive frequency are "stored in the memory of the Digi-Sel unit", and on there
being exactly one EEPROM on each such unit. It is **inferred**; nothing has read one. If true,
those two parts hold per-unit alignment that no firmware file and no settings file can restore.

## What is mapped in IC4211

| Offset | Content | How it was found |
|---|---|---|
| `0x3d80` | the operate/power-state value: **two mutable bytes** loaded into RAM from `0x202014f0` (1.45). A comparator at `0x20043e08` tests two bytes against the shadow at `0x202014f2`, copies a halfword and writes length 2 back; the restore path is `0x20046148`. So the bytes are written — the earlier "a single operate-request byte that no code sets" reading is superseded (see "Disagreements") | write-watchpoint in the emulator on `0x202014f0` led to the RIIC read handler `0x20032da0`; the two-byte reading is an independent static analysis, 24 Nov 2026 |
| `0x3e00` | the **user-settings layout marker**, compared with the template `SX3864 V4.40-000` | the boot's config-valid check (`r7`); role confirmed (static), firmware study of Main 1.45. Boot (`0x20045d64`) runs All Reset only when it mismatches (compare `0x20043268`); confirmed (static), the IC-7610 Emulator session, icom-emu `notes/ic7610-rx.md` at `a825b46`, §5 |
| `0x3fc0` | the **boot-family marker**, compared with `SX3864 V0.9D-000` | same |

A third template, `Partial4.71`, is compared in the same check; where it lives in the EEPROM was
not recorded. With a blank EEPROM nothing matches and the radio stays "off" for ever; seeding just
these three fields was enough for the emulated radio to reach operate mode. When this was first
written, everything else in the 16 KiB, including where the settings, memories and alignment
values sit, was unknown. **Mapped since (8 Dec 2026)** (**confirmed (static)**, firmware study of
Main 1.45):

| Span | Content |
|---|---|
| `0x0040`–`0x10ef` | memories and messages (101 records of 20 bytes from `0x40`) |
| `0x1100`–`0x1757` | receiver settings (including the user DPD tables from `0x13fa`, valid bits at `0x1564`) |
| `0x1760`–`0x1e1f` | global settings |
| `0x1e20`–`0x201f` | eight 64-byte operating slots |
| `0x3480`–`0x3541` | **calibration block 2** (includes the tuner adjustment; read whole as the DPD factory fallback) |
| `0x36c0`–`0x3d0f` | further user state, holding the internal tuner's per-antenna linked preset lists (**confirmed (static)**); not in the settings file |
| `0x3d80`–`0x3d81` | power/operate flags (above); power-on clears bit 4 and sets bit 7 of the first byte (an independent static analysis, 25 Dec 2026) |
| `0x3dc0` | operating-slot selector 0–7 |
| `0x3dc4`–`0x3dc7` | hardware/region profile |
| `0x3e00`–`0x3e0f` | user-settings layout marker |
| `0x3ec0`–`0x3f57` | **calibration block 1** (S-meter knots, power, supply, reference), `0x98` bytes, copied at boot by `0x200072d8` to RAM `0x202015f0` and from there to `0x20869a64` (the record C below, C+*n* = `0x20869a64` + *n*); S-meter knots `x0`/`x9`/`x60` as LE16, MAIN at `+0x00`/`+0x02`/`+0x04`, SUB at `+0x06`/`+0x08`/`+0x0a`; Po knots (**inferred** as Po) as five u16 x-values per bank at `+0x0c`…`+0x14` (HF) and `+0x16`…`+0x1e` (50 MHz) with byte y-values at `+0x20`…`+0x24` and `+0x25`…`+0x29`. The restore copies `+0x0c` over `+0x16` every time, so the second bank's first x equals the first bank's |
| `0x3fc0`–`0x3fcf` | boot-family marker |

The four user blocks (memories, receiver settings, global settings and the further user state) are
the four records of the firmware's block table at `0x20117b7c`, each a live RAM block, its shadow
and a length/base word; the bases and lengths in that table give exactly the four spans above
(**confirmed (static)**; table on
[firmware-implementation.md](firmware-implementation.md#8-settings-eeprom-sd-and-update)). In the
emulator, an EEPROM built by writing the All Reset defaults from the descriptor table
(`0x2011e248`) through those records was accepted as it stood: none of its 417 scalar-width settings (410 of
the 419 descriptors in the blocks, and 7 volatile ones; the other 9 in the blocks are wider, and the whole count of 434 is broken
down on [firmware-implementation.md](firmware-implementation.md#8-settings-eeprom-sd-and-update))
differed after boot, and the operate screen gained its UTC clock line (**confirmed (emulator)**,
25 Dec 2026).

Calibration is per unit; only its locations are given here, never values. Unlisted spans must be
preserved. The transmit laws read their calibration at fixed offsets in one record, C, which is
block 1 (`0x3ec0`) as restored to `0x20869a64` (**confirmed (static)**, 25 Dec 2026; earlier
versions left which block held it untraced): the Po knots at C+0x0c…0x14 and C+0x16…0x1e (two
banks of five u16 x-values, HF and 50 MHz) with byte y-values at C+0x20…0x24 and C+0x25…0x29,
paired by the calibration-item descriptors around `0x20124d2c`…`0x20124fa0`; knot 0 of each bank
has no adjust item (that these are the Po knots is **inferred**, from the transmit-side
reading); the drive knots at C+0x23 + 5·bank and C+0x24 + 5·bank, the ALC knots at C+0x2e/+0x30
(+4 per bank) and the four SWR constants at C+0x3a and C+0x42 (two banks). The SWR gain is derived
from those constants once, at start-up and after a service adjustment, so a changed record takes
effect only then; with an all-zero record SWR reads 0 and ALC full scale (**confirmed (static)**;
**confirmed (emulator)** against a synthetic record;
[firmware-implementation.md](firmware-implementation.md#power-supply-and-drive)). The S-meter restore (`0x200072d8`) reads both calibration blocks at boot. Field-level
detail is on [firmware-implementation.md](firmware-implementation.md#8-settings-eeprom-sd-and-update).

**The `0x58` address.** The firmware's settings driver addresses only device `0x50`, so a `0x50`
dump is taken as complete for IC4211 (firmware study of Main 1.45, 8 Dec 2026). An earlier
version of this page read the driver as also using the GT24C128B's 64-byte Identification Page
at `0x58` (see [../common/hardware/flash-eeprom.md](../common/hardware/flash-eeprom.md)); that
rested only on the emulator attaching its image at both addresses and is not supported.

## Layout versions and downgrades

| What | Evidence |
|---|---|
| The EEPROM carries an `SX3864 Vx.xx` layout signature, as the IC-7300 (`0x3e80`) and IC-9700 do; a mismatch sends the boot to its reset path | the `r7` check above; family pattern in [../common/firmware/settings-eeprom.md](../common/firmware/settings-eeprom.md) |
| The 1.45 image accepts `V4.40` at `0x3e00`, though its own trailer stamp is `V4.91` | emulator seed; container trailer |
| From 1.30, settings are kept across an update but not across a downgrade | Icom's 1.30 release page |
| From 1.10, Save Setting can write the file in the current form or an older one ("Save Form": Now Ver / Old Ver (x.xx – x.xx)); a current-form file cannot be loaded by older firmware | *Firmware Update Information*, V1.10 sheet |
| No visible change in how `0x3d80`, `0x3e00`, `0x3fc0` are used between 1.30 and 1.45 | literal counts in the cross-version note (weak evidence) |

That the 1.45 boot accepts a `V4.40` marker suggests the signature names the **layout** version,
which last changed at a 4.40 build, rather than the running build; and that a newer firmware
converts older layouts it recognises while an older firmware resets on meeting a newer one, as on
the IC-9700. Both are **inferred**; the conversion path has not been traced on the IC-7610. In
practice: treat any downgrade as losing all settings, and assume it may lose alignment too until
shown otherwise (see [../common/modding/risks.md](../common/modding/risks.md)).

## What the settings file carries

Save Setting (SET > SD Card or USB Flash Drive > Save Setting) writes a `.dat` file to the
`IC-7610\Setting` folder. Load Setting offers ALL or Select; in Select, "REF IN, REF Adjust" and
"DPD Adjust" are separate options with a confirmation, and Set mode settings and memories always
load. So the file carries at least two adjustment blocks, the reference-oscillator adjustment
and the DPD values, alongside the settings. It is not an EEPROM image, and nothing says it carries
the receive or transmit alignment of the adjust mode. Firmware study of Main 1.45 confirms this:
the file (7,708 bytes) carries the memories, receiver and global blocks byte for byte, the
operating state and the source profile, and excludes both calibration blocks, though it carries
182 bytes of tuner-adjustment data and reference state (**confirmed (static)**, save `0x200383f8`,
load `0x2003aa54`; noted 8 Dec 2026).

**DPD (from 1.41).** Each band has a "single" DPD adjustment, plus values linked to the IC-PW2
at 100 V and 200 V; they can be cleared per band, and radios shipped with 1.41 or later are
DPD-adjusted at the factory. This is a calibration block that firmware introduced after the
radio shipped. **Where it is stored (found 25 Dec 2026, confirmed (static)):** in IC4211. The
user tables are in the receiver settings block from `0x13fa`, with a valid bitmap at `0x1564`,
and the firmware falls back to a factory copy at `0x3480` (194 bytes, the calibration block 2
span) where a user value is not valid. The field layout inside them is not documented here, and
no values are reproduced. The user tables lying inside the block Save Setting copies is
consistent with the file's "DPD Adjust" option (inferred). The adjust itself is a firmware
transmit sequence; see [firmware-implementation.md](firmware-implementation.md#power-supply-and-drive).

## The adjust mode

| | |
|---|---|
| Entry | switch off; put a shorted 3.5 mm mono plug in [REMOTE]; hold [MENU] + [M.SCOPE] while switching on |
| Main menu | FRONT, Preset, TX/ID, TUNER/REF, RX A, RX B, DSEL ALL |
| TX/ID | ID (idling current), Power, ALC, DRIVE, SWR, IdAPC |
| TUNER/REF | tuner reference voltage, REF (reference frequency), ULKch (PLL unlock) |
| RX A, RX B | Gain, S Meter, DSEL BAND, per receiver |
| DSEL ALL | an automatic calibration of both Digi-Sel units |
| Keys | touch arrows to move between items, [DIAL] to change a value, [SET] to store it, [EXIT] to go back |

Source: *IC-7610 Service Manual*, Section 4, PDF pages 12–18 (printed 4-1 to 4-7). The plug
holds the CI-V line at a fixed level, so the firmware must sample [REMOTE] early in boot; that
check has not been traced. Every value stored here is alignment. The menu names map the radio's
calibration areas (bias, power, ALC, drive, SWR, reference, S-meters and gains per receiver,
Digi-Sel), which is a guide to what an EEPROM map should eventually find; the DSEL ALL step is
also why the Digi-Sel EEPROMs are read here as alignment stores.

The CI-V service commands `1A E0` (`SX-3864 Adjust`) and its neighbours open the same state
over CI-V and can write alignment; see [../common/civ/undocumented.md](../common/civ/undocumented.md).

## Resets

All Reset and Partial Reset are in the menu (SET > Others > Reset). The forced reset is
[MAIN/SUB] + [CHANGE] held at power-on; from 1.41 it also works when the radio powers up on
connecting an external supply. Which EEPROM areas a Partial Reset keeps was not traced when this
was first written. **Traced since (8 Dec 2026):** All Reset (`0x20044e44`) invalidates the
layout marker, initialises the settings, flushes the user blocks and operating slot and
republishes the marker; Partial Reset (`0x20044e24`) runs the same path with argument 1 and
preserves descriptor IDs 140–172, 187 and 223–318 (network, scope edges and others) and the
reference adjust. Neither touches the calibration blocks (**confirmed (static)**, firmware study
of Main 1.45).

## Disagreements and open points

- **EEPROM path through the sub CPU?** The cross-version note says configuration and EEPROM
  access "ride on" the CS1 mailbox. The emulator shows the main CPU reading IC4211 directly on
  RIIC0, and the schematic puts IC4211 on the main CPU's bus. The direct path is followed here.
- **Which marker is the layout signature** (`0x3e00` or `0x3fc0`): not recorded; by the IC-7300's
  pattern, the lower one (inferred). **Resolved 8 Dec 2026:** `0x3e00` is the user-settings layout
  marker and `0x3fc0` the boot-family marker (firmware study of Main 1.45).
- **EEPROM size in the emulator**: 32 KiB modelled, 16 KiB fitted; harmless while all known
  offsets are below `0x4000`.
- **`0x58`** as the Identification Page: inferred from the emulator's driver reading. **Not
  supported (8 Dec 2026):** only device `0x50` appears in firmware study of Main 1.45.
- **Partial Reset** (resolved 8 Dec 2026): traced; see "Resets".
- **The `0x3d80` power state (corrected 24 Nov 2026).** An earlier version of this page read
  `0x3d80` as a single "operate/power-state byte" whose bit `0x10` was an operate request "that no
  code sets". An independent static analysis, 24 Nov 2026, reads it as **two mutable
  bytes** that are written: the comparator `0x20043e08` tests two bytes against the shadow
  `0x202014f2`, copies a halfword and writes length 2, with a restore at `0x20046148`. The load
  target `0x202014f0` and the shadow `0x202014f2` are two bytes apart, so the live value is most
  likely a 2-byte span at `0x202014f0` whose second byte the comparison reads at `0x202014f2`.
- **Digi-Sel EEPROM contents**: inferred.

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| IC4211, DIGISEL IC1s, IC9481 parts | *IC-7610 Service Manual* S-15418XZ-C1, parts list (PDF pages 19, 37–39) | confirmed |
| Block table `0x20117b7c`: four records (live, shadow, length/base) matching the four user spans; an EEPROM seeded from the All Reset descriptors through them keeps all 417 settings and shows the UTC clock | Main 1.45; an emulator run, 25 Dec 2026 | confirmed (static); confirmed (emulator) |
| Transmit calibration offsets C+0x0c…0x14/C+0x16…0x1e with C+0x20…0x24/C+0x25…0x29 (Po), C+0x23/+0x24 + 5·bank (drive), C+0x2e/+0x30 + 4·bank (ALC), C+0x3a/+0x42 (SWR constants); SWR gain derived at start-up and after adjustment | Main 1.45 (`0x20035e60`, `0x20068a2c`, `0x200072d8`; calibration-item descriptors around `0x20124d2c`…`0x20124fa0`); an emulator run with a synthetic calibration record, 25 Dec 2026 | confirmed (static); confirmed (emulator) for the laws; that the C+0x0c…0x29 knots are Po inferred |
| IC4211 on the main CPU's RIIC0 at `0x50` | SM MAIN 5/11 (PDF page 88); icom-emu `feature/7610-fw:notes/ic7610-emulation.md:78-85` | confirmed |
| `0x3d80` operate byte, `0x3e00`/`0x3fc0` markers, templates, blank EEPROM keeps it off | `feature/7610-fw:notes/ic7610-emulation.md:457-517`; `feature/7610-fw:machines/ic7610/hw/ic7610.c` (EEPROM seed comment) | confirmed (emulator) |
| `0x3d80` is two mutable bytes that are written: comparator `0x20043e08` vs shadow `0x202014f2`, writes length 2, restore `0x20046148` — supersedes "one byte, never written" | an independent static analysis, 24 Nov 2026 (settings E05) | confirmed (static) |
| Settings driver reads `0x50` and `0x58` | `feature/7610-fw:machines/ic7610/hw/ic7610.c` (comment citing `0x20032d48`, `0x20032ec0`) | not supported (8 Dec 2026): only `0x50` appears in firmware study of Main 1.45 |
| EEPROM span map; `0x3e00` user-settings layout marker, `0x3fc0` boot-family marker; calibration at `0x3480`–`0x3541` and `0x3ec0`–`0x3f57`; settings-file contents; All and Partial Reset preservation | firmware study of Main 1.45 (`0x200072d8`, `0x200383f8`, `0x20044e44`, `0x20044e24`); [firmware-implementation.md](firmware-implementation.md) | confirmed (static) |
| IC9481 is the FT601Q's configuration EEPROM | service manual, sheet 10-14 | confirmed (manual) |
| `0x58` is the GT24C128B Identification Page | Giantec GT24C128B datasheet Rev. C4; [../common/hardware/flash-eeprom.md](../common/hardware/flash-eeprom.md) | confirmed (chip) |
| Digi-Sel stores LC settings for about 380 points in the unit | Icom, *IC-7610 Technical Report* Vol. 3, Section 01, PDF page 4 | confirmed (Icom); EEPROM role inferred |
| Settings kept on update, not on downgrade | Icom Japan 1.30 release page (3298) | confirmed (official web page) |
| Save Form | *IC-7610 Firmware Update Information*, V1.10 sheet A7380-9EX-1, PDF page 10 | confirmed |
| Save/Load Setting, REF and DPD load options | *IC-7610 Advanced Manual* A7380-2EX-6a, §6, pp. 64–65 | confirmed |
| DPD per band, IC-PW2 values, factory-adjusted from 1.41 | *Firmware Update Information*, V1.41 sheet A7380-12EX, pp. 1–4; Advanced Manual p. 39 | confirmed |
| DPD user tables at `0x13fa` (valid bits `0x1564`), factory fallback at `0x3480` | the IC-7610 Emulator session, icom-emu `machines/ic7610/notes/ic7610-tx.md` at `c6b0245`, §4 (`:201-212`) | confirmed (static) |
| Adjust-mode entry and menus | SM Section 4, PDF pages 13–14 | confirmed |
| Forced reset keys, extended at 1.41 | Icom Japan 1.41 release page (4101) | confirmed (official web page) |
| No change at the known offsets 1.30–1.45 | `feature/7610-fw-diff:machines/ic7610/notes/firmware-versions-diff.md` §4 | inferred (literal counts) |

Credits: the EEPROM offsets and templates are the 7610 Emulator session's (icom-emu
`feature/7610-fw`, MIT). The adjust-mode and settings-file facts are Icom's, summarised.
