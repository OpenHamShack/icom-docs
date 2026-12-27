# IC-7300 firmware

An IC-7300 firmware release is one `.dat` file of about 3.9 MB, `7300_1XX.dat`. It is the
family's first-generation container: no scrambling, plain LZSS, fixed offsets, and an unkeyed MD5
for each part. Everything after its 44-byte header is laid out exactly as it sits in the boot flash,
followed by three components the main CPU never stores itself: the DSP Program, the DSP Data and
the FPGA bitstream, which it hands to the DSP. Eleven official releases are held, 1.11 to E1.43;
the release-by-release analysis here covers the ten from 1.11 to 1.42, and E1.43 has been compared
with 1.42 (below). Two facts shape everything else about updating and modifying
this radio. The 64 KiB bootstrap has been byte-identical in every release from 1.12 on, so an
ordinary update never rewrites the one part of flash with a single copy. And the DSP and FPGA
images stopped changing at 1.13 and 1.14, so for eight years Icom's updates have been changes to
the main CPU's program alone.

The format, the boot chain and the updater are described once for the family in `common/`, with
the IC-7300 as the worked case. This page gives the IC-7300's numbers and its release history.

The [1.42 byte map and signal-processing audit](firmware-audit.md) verifies the 1.42 download,
accounts for the complete file and lists the DSP load addresses and mode boundaries. The latest
release is E1.43, whose DSP-side components are byte-identical to 1.42's; the control contracts,
at E1.43 addresses, are on [firmware-implementation.md](firmware-implementation.md).

**Addresses.** Firmware code addresses on this page are release 1.42 unless the sentence or row
says E1.43. E1.43's code sits `+0x1c`, `+0x24` or `+0x20` higher, depending on the region (see
"Memory-map deltas" below); RAM, EEPROM and peripheral addresses are the same in both.

See also: [../common/firmware/container-format.md](../common/firmware/container-format.md)
("Generation 1: the IC-7300"), [../common/firmware/boot-chain.md](../common/firmware/boot-chain.md),
[../common/firmware/update-mechanism.md](../common/firmware/update-mechanism.md) ("IC-7300: the
traced updater"), [../common/firmware/memory-map.md](../common/firmware/memory-map.md),
[../common/links/multi-cpu-images.md](../common/links/multi-cpu-images.md),
[../common/firmware/ui-and-graphics.md](../common/firmware/ui-and-graphics.md) (fonts, logo, menus),
[../common/firmware/sd-card.md](../common/firmware/sd-card.md), [eeprom.md](eeprom.md), [civ-commands.md](civ-commands.md).

## What is in a release

| Part | Where it goes | Size (1.42) | Changes |
|---|---|---|---|
| Header (`0x2c` bytes: magic `3wfU`, three unit versions, seven sizes) | nowhere; read by the updater | 44 B | the unit versions froze at 1.14 |
| Bootstrap | boot flash `0x000000`, 64 KiB, single copy | 64 KiB | once, between 1.11 and 1.12 |
| Main image (LZSS) | the inactive slot, `+0x0` | 3,738,392 B decompressed | every release |
| Font 1 (TrueType, raw) | slot `+0x200000` | 176,700 B | at 1.20 and 1.40 |
| Font 2 (TrueType, raw) | slot `+0x230000` | 25,636 B | never |
| Splash masks (ring, "ICOM", "IC-7300") | slot `+0x240000` | 11,244 B | never |
| DSP Program (TI AIS script for the C6745) | DSP flash IC902 `0x000000`, written by the DSP | 163,592 B | at 1.12 and 1.13 |
| DSP Data (the voice announcer's ADPCM clips) | IC902 `0x050000` | 720,648 B | never |
| FPGA bitstream (Altera-compressed, inside the LZSS) | IC902 `0x100000` | 859,412 B | at 1.12, 1.13 and 1.14 |
| Trailer `37 65` | nowhere | 2 B | — |

The byte layout, field by field, is in
[../common/firmware/container-format.md](../common/firmware/container-format.md). The DSP's flash map
and how the DSP loads the FPGA from it are in
[../common/links/dsp-protocol.md](../common/links/dsp-protocol.md).

There is no image for the front-panel MCU (RL78, IC501) in any release. See
[front-panel.md](front-panel.md).

## Flash layout and slots

| Boot flash (IC391, 8 MiB) | Content |
|---|---|
| `0x000000`–`0x00ffff` | bootstrap (single copy) |
| `0x010000`–`0x3fffff` | slot A: main image, then font 1, font 2 and the splash masks at fixed offsets |
| `0x400000`–`0x7effff` | slot B: the same layout |
| `0x7f0000` | 16-byte slot marker: `SX3765 V1.00-003` selects slot B; anything else, including erased flash, selects slot A |

The running firmware reads fonts and splash masks directly from the active slot by XIP address. It
finds the slot by reading the same marker the bootstrap reads (`FUN_20062c64` in 1.42). That is
why these resources are at fixed offsets with generous padding, and why font 2's unused padding is a
safe place for a patched logo ([../common/modding/patch-pipeline.md](../common/modding/patch-pipeline.md)).

The IC-7300's marker string has a different form from the other three radios' (`V1.00-003`
against `V0.10-000`); why is not known. The IC-7610 copies the IC-7300's slot addresses exactly.

## Boot, in one paragraph

The RZ/A1H boots in mode 3 from IC391. The bootstrap builds a flat MMU table, reconfigures the SPI
controller, compares the marker, decompresses the chosen slot's main image to `0x20005000`, turns
the MMU and caches off again and jumps to it. It touches neither the EEPROM nor the diode matrix.
The main image builds its own MMU tables, starts Keil RTX (Icom's manual carries the RTX licence
notice), switches on the operating supply (`PWRS`, P6_14), releases the front-panel MCU from
reset (P1_0), then drives `DRESH` (P2_7) low to enable the latch outputs **before** it releases the
DSP with `DRESD` (P2_6) high (`0x2002afe4`, `0x2002b08c` in E1.43; **confirmed (static)**), queries the
DSP's three version records, and checks them against the versions it was built for. Then it reads
the EEPROM's format signature and decides between a normal start, a settings conversion or a reset
([eeprom.md](eeprom.md)). The full chain is in
[../common/firmware/boot-chain.md](../common/firmware/boot-chain.md).

## Memory-map deltas from the family skeleton

What is particular to the IC-7300, against
[../common/firmware/memory-map.md](../common/firmware/memory-map.md):

| Feature | IC-7300 |
|---|---|
| External bus | none used: no SDRAM, no FPGA or CPLD window. CS0–CS5 read as zero in the emulator, and one voice-recorder routine writes through a null pointer on card insertion, which a real CS0 must tolerate |
| SPIBSC1 | unused |
| Main image | `0x20005000`–`0x20395b17` (1.42), entry `0x20005050` |
| Free RAM | `0x205dd000`–`0x2080afff`, never written by the firmware (measured by RAM markers across a feature tour), and its `0x20800000` end keeps its contents across a watchdog reset (**confirmed (emulator)**); jeskko's SDK loads apps at `0x20600000` and above |
| Frame buffer | GR2 plane at `0x20974fe0`, uncached, single-buffered; **disputed**: tracing of E1.43 saw two frames and a changing GR2 base address, so follow the base register (see "Disagreements") |
| Notable live data | DSP and identity state around `0x203def00`; meter adjustment block at `0x203dee04`; RF POWER level `0x203902e0` (the raw setting, sent to the radio as `POCV`; [signal-chain.md](signal-chain.md#transmit-power-control)); UI tick `0x203fc60f` (all 1.42) |
| RIIC0 | no driver found |
| 1.42 → E1.43 addresses | E1.43 code moves by `+0x1c` (scope, DSP-link and SSIF drivers), `+0x24` (front link, early boot) and `+0x20` (constant tables above `0x20184f38`); RAM and peripheral addresses do not move ([firmware-implementation.md](firmware-implementation.md), "Addressing conventions"). [firmware-implementation.md](firmware-implementation.md) and [hardware-reference.md](hardware-reference.md) are at E1.43; the other IC-7300 pages at 1.42 |

On every boot, including after a watchdog reset, the bootstrap decodes the main image afresh from
the container to its declared length (the u32 at container offset `0x1002c`), so the decoded region
always starts from the flash image while the free RAM above it persists (**confirmed (emulator)**).

**Every address above moves between releases.** The emulator's `machines/ic7300/hw/fw_profile.c`,
generated by `fw_profile.py`, holds the handful of addresses the models need for each of the ten
releases. 1.30's value for one of 1.42's DSP pointers lands in the middle of an unrelated function,
which is the failure a version-blind patch would meet.

## What the running firmware writes

The IC-7300 keeps the main CPU out of the signal path: it configures the DSP, the FPGA
and the hardware latches and then reads audio and meters back. The run-time control
contracts — exactly what the firmware writes for each setting, with addresses — are on
[firmware-implementation.md](firmware-implementation.md) (at E1.43), the hardware wiring on
[hardware-reference.md](hardware-reference.md), and the path itself on
[signal-chain.md](signal-chain.md). What lives where:

- **Receive controls — what stock writes.** The `MSTB1`/`MSTB2`/`DSTB`/`PSTB` latch bus
  driven by DMAC 0, the 35-record band-profile table at `0x2019ba08` (band filter, PA
  filter, RX mask and the `BANV` byte), the per-band preamp/ATT byte, the 27-bit frequency
  latch and the filter-passband DSP words, and the AGC/RF-gain/NB/NR/notch command words
  are in [firmware-implementation.md](firmware-implementation.md#3-receive-chain-control),
  with the write ordering and the change-only latch rule.
- **How stock decides squelch.** The S-meter knot interpolation, the three SQL-level bands
  (below 42 always open; 42–84 an FM-only noise squelch; 85 and up the S-meter squelch,
  needing threshold + 364 to open from shut) and the FM per-filter noise limit are in the
  same section, under "Squelch" and "S-meter".
- **Mode words.** The VFO-byte → DSP `0x22` mapping and the reverse predicate are under
  "Modes"; the full DSP opcode set and answer classes are in
  [../common/links/dsp-protocol.md](../common/links/dsp-protocol.md).
- **Transmit sequence and protection.** Modulation-source routing, the transmit gates
  (band edge, CI-V `16 66` TX inhibit, Transmitter Lockout), the ALC/APC loop through
  `POCV`, and the internal-tuner sequence are in
  [firmware-implementation.md](firmware-implementation.md#4-transmit-sequence-gates-and-protection)
  and [signal-chain.md](signal-chain.md#transmit).

## Identifying a release, and what can be changed in each

A tool that patches a release must first be sure which release it has. The container's own
version field is no help: it stopped changing after 1.14. fwmod, the IC-7300 recipe engine
([../common/modding/patch-pipeline.md](../common/modding/patch-pipeline.md), "fwmod"), therefore
identifies a release by the version digits after the body's `IC-7300 Ver` string together with
the **MD5 of the whole stock file**, and matches recipes on the MD5 alone. For 1.42
(`7300_142.dat`) that MD5 is `ea3684aab258ad2fe72318f71e0a1977`, the same file for everyone, so
an owner can also use it to check a download (FWMOD-SPEC §11). The decompressed body is
3,738,392 bytes and ends at `0x20395b18`.

A release's **profile** lists the only places a recipe may add bytes. In 1.42 there are four:
372 bytes after the settings registry, the 39,896 zero bytes after font 2, and two 64 KiB blocks
of RAM the firmware never uses, `0x205f0000` (for relocated text) and `0x20600000` (the homebrew
loader). The evidence for each is on the pipeline page.

What can be changed depends on how far each kind of change has been found in each release
(FWMOD-SPEC §12):

| Change | Releases | Why that range |
|---|---|---|
| Band plan (region) | 1.11–1.42 | the diode-matrix scan has the same instruction signature in all ten |
| General-coverage transmit (restricted, off by default) | 1.11–1.42 | the transmit-table selector's signature is found in all ten, and its code is byte-identical in the five compared ([hardware.md](hardware.md)) |
| Menu labels | 1.40–1.42 | the menu tables are found from anchors; 1.30 and earlier lay MENU out differently (no PRESET tile, another tile command number), and in 1.11–1.14 the SD CARD anchor already fails |
| Start-up logo | 1.42 | the logo header's addresses are 1.42's |
| Homebrew loader | 1.42 | the loader is built for 1.42 alone |

Only 1.42 has been verified in the emulator for every recipe; the wider ranges are where the
signatures are found, not where builds have been booted.

## Versions: three numbering schemes

| What | Example (1.42) | Where it is shown |
|---|---|---|
| Public release | 1.42 | Icom's downloads; the opening screen; SET > Others > Information > Version (Full Manual, p. 15-2) |
| Main image's internal tag | `SX3765 V4.96-000` | inside the main image only |
| Unit versions, internal | DSP Program 3.11, DSP Data 2.00, FPGA 3.16 | the container header; what the main CPU checks against the DSP's answers |
| Unit versions, public | DSP Program 1.07, DSP Data 1.00, FPGA 1.13 | Icom's release notes and service bulletins |

Each DSP-side image ends in an 8-digit tag holding both numbers: DSP Data's `20001000` is internal
2.00 and public 1.00. So the header never matches Icom's notes, which quote the public numbers. The
format of the tag is in [../common/links/dsp-protocol.md](../common/links/dsp-protocol.md), "Version
tags".

## The releases

| Release | Icom's stated changes (summarised) | Main image | Font 1 | DSP Program (int. / public) | FPGA (int. / public) | EEPROM format | CI-V entries |
|---|---|---|---|---|---|---|---|
| 1.11 | first release held; its bootstrap differs from all later ones | 3,738,328 B | a | 3.09 / 1.05 (inferred) | 3.13 / 1.10 (inferred) | V3.41 | 137 |
| 1.12 | SSB TX audio processing; "minor graphic update" | 3,738,328 B | a | 3.10 / 1.06 | 3.14 / 1.11 | V3.41 | 137 |
| 1.13 | FM TX audio S/N | 3,738,328 B | a | 3.11 / 1.07 | 3.15 / 1.12 (inferred) | V3.41 | 137 |
| 1.14 | Fixed-mode scope spurious signal and flicker; CI-V USB→REMOTE transceive address fix; spurious OVF at end of TX | 3,738,328 B | a | 3.11 / 1.07 | 3.16 / 1.13 | V3.41 | 137 |
| 1.20 | MIC+USB modulation input; Full Keyboard in English, German, French; 70 MHz band edges | 3,738,340 B | b | — | — | V4.41 | 140 |
| 1.21 | production process only; "no changes in user operations" | 3,738,340 B | b | — | — | V4.41 | 140 |
| 1.30 | SSB data passband 100–2900 Hz; USB SEND/Keying screen and inhibit timer | 3,738,340 B | b | — | — | V4.61 | 140 |
| 1.40 | scope Scroll mode, 4 fixed edges, per-band reference level; PRESET menu; key customisation; band stacking; CI-V USB Port default **Unlink**; a settings-backup prompt before updating | 3,738,388 B | c | — | — | V4.71 | 141 |
| 1.41 | PTT Port Function (`1A 05 0217`); scope REF level in Centre mode during TX | 3,738,388 B | c | — | — | V4.81 | 141 |
| 1.42 | IC-PW2 linked manual tuning; Transmitter Lockout; CI-V `16 66` TX inhibit | 3,738,392 B | c | — | — | V4.81 | 143 |
| E1.43 | not summarised here | 3,738,392 B | not compared | — | — | V4.81 | not counted |

"—" means unchanged from the row above. E1.43's DSP Program (3.11 / 1.07), DSP Data (2.00 / 1.00)
and FPGA (3.16 / 1.13) are byte-identical to 1.42's, and its decoded main image is the same length
and loads at the same `0x20005000`–`0x20395b18`; its code moves against 1.42 by `+0x1c`, `+0x24`
or `+0x20` depending on the region, while RAM and peripheral addresses do not move
(**confirmed (static)**, firmware study of E1.43; added 8 Dec 2026). The 1.42 addresses on this
page are not E1.43's. The main image's content differs in every release, even
where its length does not. Font 1 has three versions (a, b, c), changing with the keyboard languages
at 1.20 and the customisation screens at 1.40. The EEPROM format is the signature string
`SX3765 Vx.xx-000` at EEPROM `0x3e80`; see [eeprom.md](eeprom.md). The CI-V counts are the
firmware's command-table entries; [civ-commands.md](civ-commands.md) has which commands arrived when.

The public DSP and FPGA numbers for 1.12 and 1.13–1.42 are Icom's (service bulletin ZSM00291;
Icom America's 1.41 page). Those for 1.11, and the FPGA's 1.12 at release 1.13, follow from the
one-to-one step between internal and public numbers and are **inferred**.

Two release-note items line up with component changes. The 1.13 FM audio fix arrived with
changes to the main program, DSP Program and FPGA. The 1.14 scope-spur fix arrived with the
last FPGA change and a new main program. The package comparison does not localise either fix
inside a particular image. See the [verified component comparison](firmware-audit.md#complete-dat-partition).

**Release 1.11** once appeared to behave differently in the emulator — the main screen staying dim
after FUNCTION — but that was an emulator OpenVG-model bug, not 1.11 firmware: the shared model
mistook 1.11's ARGB normal-image shader (prologue shared with multiply mode) for a multiply draw
and tinted the screen with FUNCTION's leftover paint. It is fixed (icom-emu `72f9dfe`,
`hw/rza1/openvg.c`), and all ten releases pass `fw_smoke` with no 1.11 special case.

**Version checks against the DSP.** Releases 1.11 to 1.13 expect DSP 3.09 and FPGA 3.13; a
current DSP answers 3.11 and 3.16, and an old main image paired with it complains. A reported
message for that mismatch is **confirmed**: "DSP/FPGA firmware is wrong version. Retry updating
the firmware." (message record 38 of the table at `0x2032c91c` in 1.42). In the emulator, 1.42 with
1.11's DSP/FPGA identity shows it after boot, and once it is closed the SD card's Firmware Update
item can still be selected (IC-7300 session test results, 22 Nov 2026, claim 7;
[open-questions.md](open-questions.md)).

The check behind the message has been read (IC-7300 session test results, 23 Nov 2026, H4;
**confirmed (static)**). It is `0x2002a3c0`, called from `0x2002abd8` on every boot. It compares
the DSP Program, FPGA and DSP Data versions the DSP has just reported (`0x203def00` `+0`, `+0x1a`,
`+0xd`) with the versions the main image was built for (`3.11`, `3.16`, `2.00` in 1.42). A blank
reply raises one alert and any other mismatch the other, through `0x20017358`. Because the
versions are queried afresh at every boot, a power cycle can clear the message only if what the
DSP and FPGA *report* changes between boots (no answer, or a garbled reply, for example). A DSP
that really holds other versions cannot pass. HB-7300 places the check at `0x200a94c8`; that is
the VERSION screen's comparison, not a boot check. Whether the message ever clears by itself on a
real radio, as a forum report has it, is test 7300-T2-02 in
[../common/tools/real-radio-tests.md](../common/tools/real-radio-tests.md).

The update's own file check compares the same reported versions with the `.dat` header, but
only to choose which components to send: a header that names other versions is accepted
(H1; [../common/firmware/container-format.md](../common/firmware/container-format.md),
"Checked by the updater"). A radio reaches the mismatched state when an update that changes the
bootstrap is interrupted during its DSP/FPGA stage, because the marker has already been
committed by then (H2; [backup-and-recovery.md](backup-and-recovery.md)).

## Downgrades

Icom's updater does not refuse an older file; no downgrade guard has been found. What it does to the
settings is decided by the main image after the restart:

- an older release that finds a **newer** EEPROM format clears the "was on" bit, waits for POWER,
  and then **rewrites the EEPROM in its own format with its own defaults**. Settings and memories
  are lost. The factory meter calibration at `0x3ec0` survives byte-for-byte in the emulator
  (1.42 → 1.14 and 1.42 → 1.30; see [eeprom.md](eeprom.md)), not yet tried on a radio;
- moving between releases with the same EEPROM format (1.41 and 1.42, 1.20 and 1.21, or 1.11 to 1.14) keeps
  everything;
- the Save Setting file has a "Save Form" option that writes an older format, so settings can be
  carried down by hand (Full Manual, pp. 8-4, 12-13).

Icom America's 1.41 page warns that "if the firmware is reverted to 1.41 from a later version
(after 1.41), the settings and memories may be reset", which is this behaviour seen from outside,
although 1.42 → 1.41 keeps the V4.81 format and should, by the code, keep everything. Moving to or from 1.11 also rewrites the bootstrap; see
[backup-and-recovery.md](backup-and-recovery.md).

## Integrity

The updater checks four unkeyed MD5s (the flashed region and each component), takes the expected
digests from the same file, and checks no signature. It checks them twice. The first pass,
"Checking the file." after YES, runs before any flash write, and a wrong digest gives "Illegal
Data." with nothing written. The second is folded into the block writer and compared after the
inactive slot has been written. Before either, touching the file checks the magic, the trailer
and the header's version fields, which lie outside every MD5 (emulator; IC-7300 session test
results, 23 Nov 2026, H1). The one weakness left in the order is for a file whose bootstrap
differs from the flash: the marker is then committed right after the slot write, before the
second compare and before the DSP/FPGA stage, where an unchanged bootstrap has it written last
(H2). No Icom release from 1.12 to 1.42 takes that path. Details:
[../common/firmware/update-mechanism.md](../common/firmware/update-mechanism.md).

## Disagreements and open points

- **The frame buffer (open, 8 Dec 2026; 1.42 side confirmed 26 Dec 2026).** This page gives one
  uncached GR2 buffer at `0x20974fe0` (1.42), and a 1.42 emulator run has since confirmed stock
  scanning a single 480 × 272 RGB565 frame there through the GR2 base register `+0x0c`, with no
  second buffer (**confirmed (emulator)**). Tracing of E1.43 still saw two frames and a changing GR2
  base address, which does not fit "single-buffered", so the difference is most likely between
  releases. Both readings are kept; anything that reads or replaces the display should follow VDC5's
  GR2 base register (`+0x0c`) and wait for VLINE before reusing a buffer, not assume the constant
  (see [firmware-implementation.md](firmware-implementation.md#9-front-controls-and-display)).
- **Latest release (added 8 Dec 2026).** This page stopped at 1.42; E1.43 is now the latest, with
  byte-identical DSP Program, DSP Data and FPGA components (above).
- **Bootstrap 1.11 → 1.12 (resolved, 29 Nov 2026).** Only the initial stack pointer changes,
  from `0x206ef000` to `0x2080d000`. The stock bootstrap copies the second stage into RAM and
  jumps to `0x200045d0`. The [instruction and file offsets](firmware-audit.md#main-cpu-loader-and-application)
  explain both findings. Icom's notes do not state why the stack moved.
- **The 1.11–1.13 FPGA and DSP public numbers** are inferred (above).
- **Icom's 1.41 downgrade warning** (audit, 23 Nov 2026). This page said the 1.41 page "warns that
  going back from 1.41 may lose data". The page's wording is about going back *to* 1.41 from a later
  release. Corrected. Icom's "may" covers 1.42 → 1.41 too, where both use V4.81 and the code
  analysis here predicts no reset; that has not been tried in the emulator.
- **`27 1C`** is in the 2021 manual and in 1.42's command table, but an emulator CI-V sweep recorded
  it as "not an IC-7300 command" (machines/ic7300/notes/firmware-versions-diff.md §5).
- **Function-level diffs between releases** have not been made; the matches to Icom's notes are by
  component and by name only.
- **The MD5 order (corrected, 23 Nov 2026).** This page said the main MD5 is compared only after
  the slot is written, and that the marker moves first whenever the bootstrap differs. A
  pre-write MD5 pass had been missed; the early marker applies only to a valid file with a
  changed bootstrap (H1, H2; [../common/firmware/update-mechanism.md](../common/firmware/update-mechanism.md),
  "Disagreements").
- **Where the wrong-version check is (resolved, 23 Nov 2026).** HB-7300 puts it at
  `0x200a94c8`; that is the VERSION screen's compare. The boot check is `0x2002a3c0` (H4, above).
- **`notes/firmware-versions.md`** says DSP Data "froze after 1.14"; it is identical in all ten
  releases. And `notes/firmware-update.md` says `size1` changes every release; it is constant.
- **When the main image's length changed (resolved).** The header survey in
  `notes/firmware-versions.md` gave the decompressed length one row late (3,738,340 B at 1.14,
  3,738,388 B at 1.30), and the prose of `firmware-versions-diff.md` §1 said "+12 B at 1.14, +48 B
  at 1.20, +4 B at 1.40". Reading the length word at file offset `0x1002c` of each release gives
  the table above: +12 B at 1.20, +48 B at 1.40, +4 B at 1.42 (checked 22 Nov 2026). Both notes
  now say the same (icom-emu commit `747bada`).
- **The EEPROM format at 1.14 (resolved).** `firmware-versions-diff.md` §4 grouped 1.14 with 1.20
  and 1.21 under `V4.41`. 1.14's own signature is `V3.41` (its `V4.32` is the build tag), and the
  emulator's 1.14 writes `V3.41`; the note is corrected on main (commit `4afa906`).

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| E1.43: DSP-side components byte-identical to 1.42; main image length and load range; code moves; power-on order (`DRESH` low before `DRESD` high) | firmware study of E1.43, `0x2002afe4`, `0x2002b08c` | confirmed (static) |
| GR2 two frames and a changing base | firmware study of E1.43 | confirmed (static); conflicts with "single-buffered" |
| Main-image lengths per release | the length word at file offset `0x1002c` of each of the ten files, read 22 Nov 2026 for this page | confirmed |
| Per-release sizes, which parts changed, bootstrap 1.11 vs 1.12–1.42, all MD5s valid | icom-emu `machines/ic7300/notes/firmware-versions-diff.md` §1–§2 (unpack of all ten releases, 22 Nov 2026); [../common/firmware/boot-chain.md](../common/firmware/boot-chain.md), check C5 | confirmed |
| Header unit versions per release | icom-emu `notes/firmware-versions.md` (header survey) | confirmed |
| Icom's stated changes per release | Icom release pages (Icom America firmware_driver 2389–2394, 3248, 3339; Icom Japan 3616), as summarised in `firmware-versions-diff.md` §3; Icom, *IC-7300 Firmware Update Information* (V1.42, V1.40/1.41, V1.30 sheets; A7292-13EX, A7292-10EX-2, A7292-9EX-1), 2024 | confirmed |
| 1.12 component versions | Icom Service Bulletin ZSM00291, 14 April 2016 | confirmed |
| 1.41 component versions; downgrade warning | Icom America, IC-7300 firmware 1.41 page (firmware_driver/3339) | confirmed |
| EEPROM format signatures per release; downgrade rewrites settings | `firmware-versions-diff.md` §4 (1.14 corrected to V3.41, commit `4afa906`); IC-7300 session relay, 22 Nov 2026 | confirmed (emulator) |
| `0x3ec0` survives a downgrade | `machines/ic7300/tools/eeprom_downgrade_check.py` (commit `33a526e`) | confirmed (emulator) |
| CI-V entries per release | [civ-commands.md](civ-commands.md), "Where the tables are" | confirmed (static) |
| Slot addresses, marker, resource offsets, `FUN_20062c64` | [../common/firmware/boot-chain.md](../common/firmware/boot-chain.md); [../common/firmware/memory-map.md](../common/firmware/memory-map.md) | confirmed |
| Free RAM region | icom-emu `machines/ic7300/tools/ram_marker_sweep.py` result in `machines/ic7300/README.md` | confirmed (emulator) |
| Addresses move per release | icom-emu `machines/ic7300/hw/fw_profile.c`; `firmware-versions-diff.md` §6 | confirmed |
| 1.11 "dim screen after FUNCTION" was an emulator OpenVG-model bug (ARGB shader read as multiply), now fixed | `firmware-versions-diff.md` §7; icom-emu `hw/rza1/openvg.c` (`72f9dfe`) | confirmed (emulator); not 1.11 firmware behaviour |
| RTX licence notice | Icom, *IC-7300 Full Manual*, A7292-4EX-11, "Features" page | confirmed |
| Save Form, older settings formats | Full Manual, pp. 8-4, 12-13 | confirmed |
| Version screen | Full Manual, p. 15-2 | confirmed |
| Boot check `0x2002a3c0` compares freshly queried DSP/FPGA versions with the built-in ones, every boot; `0x200a94c8` is the VERSION screen | IC-7300 session test results, 23 Nov 2026, H4; icom-emu `notes/front-panel-firmware.md:51` | confirmed (static) |
| Release identity by body version string and whole-file MD5; 1.42's MD5; body end `0x20395b18`; profile regions | icom-emu `docs/FWMOD-SPEC.md` §3, §11 (commit `d70bbe6`) | confirmed (static) |
| Releases each fwmod change supports; 1.42 verified | FWMOD-SPEC §12; icom-emu `sdk/docs/ADDING-TO-MENUS.md`, "Finding the addresses in another release" (commit `6ffbf39`) | confirmed (static for the range; emulator for 1.42) |
| MD5s checked before any write; header and trailer checked on touching the file; changed bootstrap commits the marker early | IC-7300 session test results, 23 Nov 2026, H1, H2 (details on [../common/firmware/update-mechanism.md](../common/firmware/update-mechanism.md)) | confirmed (emulator, static) |

Credits: the container, LZSS and updater analysis and the component identification are jeskko's
(icom-emu `notes/` and `tools/icom_fw`, MIT). The cross-version report is the 7300 Emulator
session's, as are fwmod and its specification and the tests of HB-7300's update and boot-check claims (VK3TR's HB-7300, no
licence; paraphrased). Release-note content is summarised from Icom's own pages.
