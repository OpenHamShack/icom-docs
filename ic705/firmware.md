# IC-705 firmware: container, flash layout, memory map and releases

An IC-705 update file (`705E140.dat`, `705J140.dat` and so on) is the family's second-generation
container: an autokey-scrambled, LZSS-compressed set of domains, each sealed with a plain MD5 and
nothing else. It carries the main CPU's bootstrap and image, the fonts and graphics, the STM32
sub CPU's image (export files only), a 2 MiB image for the FPGA/DSP flash, and a TI service pack
for the WLAN module. The Bluetooth and GPS modules' firmware is not in it. The main CPU's flash
holds two copies of the main image (slots A and B), one copy of the fonts, and a single
bootstrap that has not changed in any of the 24 releases. Icom has published 24 releases between
April 2020 (J1.08) and August 2025 (1.40), and the IC-705 has kept its CI-V table, its update
checks and its bootloader stable across all of them; what moved was the settings layout, the
DSP program and, in 1.40, the font engine.

The format itself is described for all three generation-2 radios in
[../common/firmware/container-format.md](../common/firmware/container-format.md), the boot chain
in [../common/firmware/boot-chain.md](../common/firmware/boot-chain.md), the updater in
[../common/firmware/update-mechanism.md](../common/firmware/update-mechanism.md) and the address
space in [../common/firmware/memory-map.md](../common/firmware/memory-map.md). This page gives the
IC-705's values and what the release-by-release analysis added. No firmware bytes are given
here; addresses are E1.40 main-image addresses (load `0x20005000`) unless stated.

## The container's parts

| Domain | Size decoded (E1.40) | Destination | What is in it | Confidence |
|---|---|---|---|---|
| main | `0x9c0000` | boot flash IC704 | bootstrap and loader (64 KiB), the slot image (main LZSS stream, an embedded copy of the sub-CPU images, graphics), the constant region (fonts) | confirmed |
| aux 1 | 896 B | sub CPU IC901 | Thumb code linked for the STM32's RAM (`0x20000008`): a programming stub | inferred |
| aux 2 | 65,536 B | sub CPU IC901 | the STM32L051R8's full 64 KiB flash, Cortex-M vectors at `0x0800xxxx` | confirmed (role), from size and vectors |
| dsp | 2,097,152 B | FPGA/DSP flash IC553 | DV-DSP boot and program, IF-DSP program, FPGA bitstream, "DSP Data" | confirmed (map below) |
| wlan | 4,188,200 B | CC3120MOD IC1101 | a TI SimpleLink "ProgrammingImage" service pack | confirmed |

**Japanese files have no aux domain** and keep a zero placeholder where its digest would be. A J
radio still checks its sub CPU's version (expecting a `-J00` string), so the sub CPU is
programmed some other way, presumably at the factory, and never by a J update file. Why Icom
does this is not known (it is the same on the IC-9700).

The [firmware architecture audit](firmware-architecture.md) gives complete E140
and J140 DAT ranges, recipient processors and the evidence for the DSP and
FPGA load paths.

### The FPGA/DSP domain, mapped

The 2 MiB "dsp" domain is the whole of IC553. Split by the version stamps inside it, and by
watching what the boot code reads:

| Offset in IC553 | Content | How it is identified | Confidence |
|---|---|---|---|
| `0x000000` | C55x boot table | TI boot-table signature; changes exactly when the DV-DSP version in the header changes | confirmed (hashes); "DV DSP" inferred from the correlation |
| `0x010000` | C55x boot table: the DV-DSP program | as above | as above |
| `0x040000` | IF-DSP (SHARC) program, identity record 0 ("3.06" in 1.40) | slave boot begins its flash read at `0x040008`, after the tag; Open705 finds the program 144,348 bytes long (to `0x0633E4`) | confirmed |
| `0x080000` | DSP Data voice-announcement tag, 776-entry index and 324 populated clips ending at `0x14d046` exclusive | exact directory walk, 279 byte-identical same-slot matches with the IC-7300, and erased fill from the end of the clips; its tag `30001000` is what the SHARC reports as identity records 4/5 (Open705, on a radio) | confirmed (Open705 calls it "SHARC data", inferred; see "Disagreements") |
| `0x180000` | FPGA configuration record | RSPI4 flash read at `0x180008`, for `0x7fff8` bytes; Open705's splitter finds a 348,812-byte bitstream, and its radio raised CONF_DONE after 348,928 bytes | confirmed |

The stock E1.40 caller at `0x2011d1d4` supplies `0x180008` to the RSPI4 READ helper
while configuring the FPGA. The SHARC boot caller at `0x2011d3e0` supplies
`0x040008` to the same helper. [IC553 records and replay](firmware-architecture.md#ic553-boot-records-and-the-fpga-source-address).

### The header's version fields

The header (bytes 4–`0x2b`) carries seven fixed-width version strings, then the WLAN module's
three version numbers as bytes (`0x2c`–`0x37`), then the domain lengths. In E1.40:

| Field | Value | Names | Checked at boot? |
|---|---|---|---|
| 0 | `4.52-E00` | the main image's own build tag (`SX4075 V4.52-E00` inside the image) | no |
| 1 | `1.00-000` | the tag in the last 16 bytes of the main domain, `SX4075 V1.00-000`: the constant region (fonts) | no |
| 2 | `1.20-E00` | sub CPU (aux 2) | yes: the sub CPU must report it (`-J00` on J) |
| 3 | `1.41` | DV DSP | yes |
| 4 | `3.06` | IF DSP/FPGA identity record 0 (IF-DSP program) | yes |
| 5 | `3.00` | identity record 2 | yes |
| 6 | `3.00` | identity record 1 | yes |

The records are stored 0, 2, 1, not 0, 1, 2; only J1.08 and J1.09, whose records 1 and 2 differ,
show it. Their equal 1.40 values do not establish a mapping between these two
identities and the public FPGA/DSP Data names. The boot check (E1.40 around `0x200799f0`; J1.08 `0x20074a80`) compares the sub CPU's,
DV DSP's and IF DSP's replies with these strings and the WLAN module's version with a 12-byte
table elsewhere in the image; a mismatch brings up "DSP/FPGA firmware is wrong version", "sub CPU
not operating normally" or "WLAN firmware is wrong version".

## The boot flash (IC704, 16 MiB)

Offsets from `0x18000000`. "Domain" is the offset inside the decoded main domain.

| Flash | Domain | Content | Confidence |
|---|---|---|---|
| `0x000000`–`0x003fff` | same | bootstrap, run in place by the boot ROM | confirmed |
| `0x004000`–`0x00ffff` | same | the loader, copied to `0x20004000` (length `0x9bc`, entry `0x20004840`) | confirmed |
| `0x010000` | same | slot A: compressed and decompressed lengths (u32 each), then the LZSS main image | confirmed |
| `0x262000` | same | an embedded copy of aux 1 and aux 2 (empty in J) | confirmed |
| `0x26b000`–`0x5effff` | same | graphics | confirmed |
| `0x600000`–`0xbeffff` | (copy of `0x10000`–`0x5fffff`) | slot B, the same layout `0x5f0000` higher | confirmed (updater call sites and an emulated update); used on a real radio: inferred |
| `0xbf0000` | — | 16-byte slot marker: the tag selects slot B, erased means slot A; rewritten on every update | confirmed (code and emulator) |
| `0xbf0010`–`0xbfffff` | — | erased; never written | confirmed (emulator) |
| `0xc00000`–`0xfbffff` | `0x600000`–`0x9bffff` | the constant region, one copy: TrueType fonts at `0xc00000` and `0xfa2588`, tag `SX4075 V1.00-000` in its last 16 bytes | confirmed |
| `0xfc0000` | — | the user's opening picture, copied from `\IC-705\OpeningPicture` on the SD card by the firmware | confirmed (code), from 1.09 |
| above | — | not mapped | unknown |

The E1.40 slot header reads compressed `0x1f9da8`, decompressed `0x364ddc` (3,558,876 bytes):
the image runs from `0x20005000` to `0x20369ddc`, entry `0x20005060`.

The updater writes, in order: the bootstrap block (compared like any other, so never rewritten
between official releases), the **inactive** slot, the constant region, and then the marker
(see [backup-and-recovery.md](backup-and-recovery.md)). The fonts have a single copy because
they never change between releases; an update rewrites them only if they differ. All of this has
now been watched in the emulator (IC-705 session test results, 22 Nov 2026, claims 7 and 8): an
E1.32 to E1.40 update set the flash's status register to `0x42`, erased 81 blocks of slot B and
the marker sector, made 20,633 page programs in slot B, and wrote nothing below `0x600000` or in
the constant region. Two things the code reading had wrong or left open:

- **The marker is set on every update**, to the slot just written. So the release a radio already
  runs, installed again, rewrites the *other* slot in full, replacing the older firmware there;
  only a third installation writes nothing but the marker. See
  [../common/firmware/update-mechanism.md](../common/firmware/update-mechanism.md).
- **A bootstrap that differs from the file's is erased and rewritten first**, before the slot.
  That is the case for a radio carrying SQ6EMM's loader, never for a stock one.

On an update whose WLAN service pack differs (E1.12 to E1.40, 3.11.1.0 to 3.17.0.4) the screen
then shows "Updating WLAN firmware.": the firmware powers the CC3120 (P2_0) and holds it in reset
(P2_4) while it drives RSPI2, the module's own flash port, which only the updater uses. What it
sends was not seen, so whether the `wlan` part goes in as SimpleLink flash-filesystem files is
still open (claim 12). With the same WLAN version the step appears to be skipped.

## Memory-map fragments (E1.40)

The skeleton (translation table at `0x20000000`, loader at `0x20004000`, image from `0x20005000`)
is common; [../common/firmware/memory-map.md](../common/firmware/memory-map.md) has the audio
rings, the DSP reply table and the sub-CPU mirror. Further addresses the IC-705 work has
established:

| Address | What | Source |
|---|---|---|
| `0x2001b648` | CI-V dispatcher entry (the earlier reading `0x2001b688` is an instruction inside it, [civ.md](civ.md)); command table `0x202daa00`, handler rows `0x202dab48` | `firmware-versions-diff.md` §5–6 |
| `0x2005bb18`, `0x2005bc8c`, `0x2005d0d0`, `0x2005d698` | EEPROM driver: RIIC0 transfers and the bit-banged start, receive, send | `bring-up.md` (S-meter section) |
| `0x20068d68` | boot-time settings converter (from 1.26) | `firmware-versions-diff.md` §4 |
| `0x20069af0` | updater's 64 KiB block writer | §2 |
| `0x2006cd38` | updater's pre-write MD5 check | §8 |
| `0x200799f0` | boot version check | `firmware-matrix.md` |
| `0x2007a1b0` | All Reset | §4 |
| `0x20109f58` | transmit state machine | `bring-up.md` ("Transmit") |
| `0x20115e00`–`0x20117100` | WLAN manager; SimpleLink host driver at `0x2024e000`–`0x2025a000`, mailbox `0x206ba8e4` | `bring-up.md` ("WLAN module") |
| `0x20118e00`–`0x2011d5a0` | IF DSP/FPGA link, FPGA configuration (`0x2011d1d4`), IF-DSP boot (`0x2011d3e0`) | `bring-up.md` (gates 16–20) |
| `0x20120960`, `0x20120cac` | sub-CPU frame builder and parser | `bring-up.md` (gate 15) |
| `0x20123714` | GPS command state machine | `bring-up.md` ("GPS module on SCIF2") |
| `0x2025xxxx`–`0x202bxxxx` | FreeType font engine (rebuilt in 1.40) | §3 |
| `0x202de924` | settings table: five {RAM, shadow, EEPROM, size} blocks | §4 |
| `0x20380268` | microphone-gain working byte (0–255; copied to the DSP's `58` word at `0x20060fdc`) | `bring-up.md` |
| `0x203e1e55` | RF POWER requested value (the MULTI/menu setting, read out by CI-V `14 0A`) | `bring-up.md` |
| `0x20380709` | RF POWER supply-limited working value (battery caps it near 128 ≈ 50 %) | `bring-up.md` |
| `0x20380460` | touch position (u16 x, y; 9999 = untouched) | `bring-up.md` ("Touch") |
| `0x20380653` | RTC copy (yy mm dd wday hh mm ss) | `apps.md` |
| `0x203806f4`.. | radio state; bit 7 of `0x203806f4` is the published transmit state | `bring-up.md` ("The TX indicator") |
| `0x203e1dcc`.. | sub-CPU readings unpacked (ALC, Vd, the unknown sensor, DC sense) | `bring-up.md` |

All are in icom-emu `machines/ic705/notes/`. Only start-up code below about `0x2000f04c` keeps
its address across releases; everything else drifts, by up to `0x174c8` near `0x20100000` between
J1.08 and E1.40. An address on this page is valid for E1.40 only.

**RTOS.** CMSIS-RTOS RTX, named in the software licence printed in Icom's manual (BM p. i). The
E1.40 task list, all 56 thread entries with priorities, stacks and roles (30 of them sharing an
IC-9700 thread's code), is on
[../common/firmware/rtos-and-tasks.md](../common/firmware/rtos-and-tasks.md#ic-705-e140-56-threads-56-slots).
SQ6EMM's SYSINFO app, running on his patched 1.40, reports 25 tasks in use of 56 and about 98 %
idle. The Japanese manual's licence list also names FreeType, zlib,
libpng and the Independent JPEG Group's library (per BI1BIF).

## Releases

All 24 are held privately; each boots in the emulator (see [emulator.md](emulator.md)). Dates are
Icom's. "Public" versions are those Icom prints on each release page and the radio shows under
SET > Others > Information > Version; "internal" are the strings in the file's header and the
chips' replies. The sub CPU (public 1.01, internal `1.20-E00`), FPGA (public 1.01), DSP Data (public 1.00),
GPS (13196) and fonts never changed. The FPGA bitstream and DSP Data are byte-identical in all 24
apart from their version stamps, which read 0.10 and 1.01 in J1.08 and J1.09 and 3.00 from 1.10.

| Release | Date | DSP Program public / internal | DV DSP public / internal | WLAN service pack | Settings signature | CI-V entries | Main changes (Icom's notes, abridged) |
|---|---|---|---|---|---|---|---|
| J1.08 | 2020-04-03 | 1.05 / 1.11 | 1.02 / 1.30 | 3.11.1.0 | V1.94 | 185 | first release |
| J1.09 | 2020-07-17 | 1.07 / 1.15 | 1.02 / 1.30 | 3.11.1.0 | V1.94 | 185 | RS-BA1 v2, opening picture, SWR plot, better WLAN audio |
| 1.10 (J: 2020-09-29) | 2020-07-31 | 1.08 (J page; E page gives none) / 3.00 | 1.02 / 1.30 | 3.11.1.0 | V1.94 | 185 | first export release; J: USB charging with some chargers |
| 1.11 | 2020-08-28 | 1.09 / 3.01 | 1.02 / 1.30 | 3.11.1.0 | V1.94 | 185 | battery gauge accuracy, freeze at power-off |
| 1.12 | 2020-09-18 | 1.09 / 3.01 | 1.02 / 1.30 | 3.11.1.0 | V1.94 | 185 | BP-307 battery selection |
| 1.20 | 2021-01-22 | 1.10 / 3.02 | 1.02 / 1.30 | **3.17.0.4** | **V3.39** | **188** | scroll scope, FIX EDGE, presets, AH-705 tuner update, WLAN AP mode, key customisation; settings reset |
| 1.24 | 2021-03-05 | 1.10 / 3.02 | 1.02 / 1.30 | 3.17.0.4 | V3.39 | **189** | RS-BA1 scope, 64-hex WPA key |
| 1.26 | 2021-07-09 | **1.11 / 3.03** | 1.02 / 1.30 | 3.17.0.4 | **V4.01** | 189 | scope REF in TX; settings converted, not reset; **no downgrade below 1.26 on later serials** |
| 1.27 | 2022-05-20 | 1.11 / 3.03 | 1.02 / 1.30 | 3.17.0.4 | V4.01 | 189 | All Reset with RIT+XFC held while connecting DC |
| 1.30 | 2022-10-13 | **1.12 / 3.06** | **1.10 / 1.32** | 3.17.0.4 | **V4.21** | **190** | route icons, AP-list delete, CI-V `1F 01` with UR only |
| 1.31 | 2022-10-25 | 1.12 / 3.06 | 1.10 / 1.32 | 3.17.0.4 | V4.21 | 190 | DV receive pop-up |
| 1.32 | 2022-12-22 | 1.12 / 3.06 | **1.11 / 1.41** | 3.17.0.4 | V4.41 | 190 | DV Repeater Monitor (DPlus) on E, gateway callsign 7th character |
| 1.40 | 2025-08-21 | 1.12 / 3.06 | 1.11 / 1.41 | 3.17.0.4 | V4.51 | 190 | repeater-list import, near-repeater dial, Share Pictures progress, microSDXC to 256 GB |

The J build of each version from 1.10 carries the same parts and the same CI-V table as the E
build; only the main image differs, by a few hundred bytes. The J and E builds are separate
compilations (different main-image hashes in every version), and each image holds a 16-character
region code that 1.40 compares with a second fixed code (`0x2002f318`); whether the updater
refuses the other region's file has not been traced.

### What the code says changed

A function-by-function comparison of all 24 main images (the IC-9700 session's method; E against
J of one version sets the noise floor at about 30 substantive changes):

- **The large releases** are 1.20 (+369 functions, the scope rework, three new `1A Dx` service
  codes, the AH-705 stages in the updater), 1.30 and 1.32 (DV), and 1.40, which rebuilt the
  FreeType font engine smaller (about 1,080 functions and 353 KB out, 945 and 271 KB in) and
  shrank the image by 78 KB.
- **E 1.30 already contained the DV Repeater Monitor**, `1A 0C` included, two releases before
  Icom's export notes announce it at 1.32.
- **Power and battery code** was retuned three times (J1.10, 1.11, 1.12), all in one cluster of
  functions at `0x2000b698`–`0x2000e5c0`. 1.11 fixed a freeze at power-off, and 1.27 added an All
  Reset that needs no POWER key: field radios wedged unable to switch on or off are the likely
  reason.
- **1.26's audio rule** coincides with the IF-DSP program going 3.02 → 3.03. The codec hangs off
  the DSP and exists in two parts (see [hardware.md](hardware.md)), so a later board most likely
  needs the 3.03 program, and an older file would overwrite it (**inferred**). The main CPU never
  addresses either codec (`0x12` AK4951, `0x18` TLV320AIC3105) in a 40 s emulated boot; it
  speaks only to the EEPROMs on RIIC0 and to `0x32`, `0x35` and `0x6b` on RIIC1, which fits the
  codec being the DSP's business (IC-705 session test results, 22 Nov 2026, claim 10).
- **1.40 and Bluetooth.** No Bluetooth image is in any file, yet 1.40's notes give the module's
  version as 1.12 or 2.01 by shipping date. The main code must support both modules.

CI-V growth (`1A D3`/`D7`/`D8` at 1.20, `27 20` at 1.24, `1A 0C` at 1.30) is tabulated in
[civ-commands.md](civ-commands.md); settings layouts in [eeprom.md](eeprom.md).

### Downgrades

Any official file installs over any other of the same region: there is no signature, CRC or
rollback check in any release. In the emulator, E1.40 took 705E124.dat without a word: the same
writes as an upgrade (20,241 slot-B page programs), no warning screen. The emulated radio has
blank EEPROMs, so a serial-number gate would not fire there, but none is visible in the code: no
downgrade or serial message is among the update strings (IC-705 session test results,
22 Nov 2026, claim 10). Icom's rules are the limits that matter, and nothing enforces them:

- Radios **#31 (J) from 31001001, #32 from 32001001, #33 from 33001001, #36 (IC-705-T) from
  36001001 and #37 from 37001001**, once on 1.26 or later, cannot go back to 1.24 or earlier: the
  audio will not be output correctly (Icom's release pages from 1.26 to 1.40).
- Going back across a settings signature most likely resets all settings (see
  [eeprom.md](eeprom.md)).

## Modified firmware

BI1BIF v1.6.1 adds receive-only digital voice modes (outside this
documentation's scope) in an ARM software module that uses the stock FM PCM
path. The E140 and J140 patches leave all IC553 firmware unchanged. See
[BI1BIF firmware audit](bi1bif-firmware.md) for both image comparisons and
the APRS transmit audio evidence.

SQ6EMM's patches change only the bootstrap (his A/B loader) and the main image, and pass every
other domain through untouched. On 1.40 his v14 patch makes 882 edits and appends about 90 KB of
code at `0x20369ddc`–`0x2037fc00`; it is built for E1.40 and J1.40 only, because **no patch site
keeps its address in any other release** (only start-up code is stable). Function matching maps
120 of his 127 E1.40 code sites to exactly the addresses his own J1.40 port uses. See
[../common/modding/sq6emm.md](../common/modding/sq6emm.md) and
[../common/modding/patch-pipeline.md](../common/modding/patch-pipeline.md).

**Open705** (va3bpf, MIT; commit 4fc97be, 13 Dec 2026) is not a patch to the main image but a
replacement firmware. Its installer re-seals an official E1.40 package with only the bootstrap
changed (three small edits and a hook in the bootstrap's erased space from `0x5000`; offsets on
[firmware-implementation.md](firmware-implementation.md#1-boot-and-hand-over)); every other domain,
the main slots and the marker are left as Icom's. On a POWER switch-on with a valid
`\IC-705\BOOT.BIN` on the card, the hook loads that program into RAM instead of decompressing the
stock slot; holding POWER for 0.5 s, or having no valid card, starts stock unchanged. Its
programs (`BOOT.BIN`, `APP.BIN`, its own SHARC program `DSPPROG.BIN`, and `FPGA.BIN` cut by the
user from the official package's IC553 image) live only on the card; installing any official
package removes the hook. It has run on a real E 1.40 radio (**confirmed (radio)**, measured on a
radio by the Open705 project; source: Open705 (MIT), va3bpf, `docs/install.md`,
`hook/README.md`, `tools/dsp_split.py`, commit 4fc97be).

SQ6EMM's notes also tabulate five transmit band plans in the IC-705 firmware, selected by the
radio's destination, two of them with 4 m (70 MHz) and all with factory calibration for 70 MHz.
That is his reading (`FREQUENCY_RANGES.md`), not re-checked here.

## Disagreements and open points

- **SQ6EMM's `output_size` for E1.40.** His `IC705_FLASH_LAYOUT.md` gives the slot header as
  compressed `0x1f9da8`, decompressed `0x376000`. The compressed length agrees, but the header of a
  flash image built from the official 705E140.dat reads `0x364ddc`, which is also the decoded
  length his `IC705_DAT_FORMAT.md` gives (3,558,876). `0x376000` is wrong, or comes from another
  build.
- **Flash beyond `0x600000`.** SQ6EMM says the region holds the DSP, WLAN and aux images "at
  different offsets"; BI1BIF that it holds only the shared tail (fonts and resources). Both are
  wrong as far as the updater goes. The emulated update writes slot B from `0x600000`, the marker
  at `0xbf0000`, nothing between `0xbf0010` and `0xc00000`, and leaves the tail at `0xc00000`
  alone because it never changes; a separate routine writes the opening picture at `0xfc0000`.
  The DSP, WLAN and aux parts go to IC553, the CC3120 and the sub CPU. BI1BIF's font address
  (the first font at `0x18c00004`) is right (IC-705 session test results, 22 Nov 2026, claims 7
  and 8; claim 8 refuted). No dump of a real radio above `0x600000` is available, so anything the
  factory left there is unknown.
- **"The marker only if a block changed."** icom-emu's
  `machines/ic705/notes/firmware-versions-diff.md` §2 first read the update routine so; the
  emulated update showed the marker written every time, and the note was corrected in commit
  `2dc22fc`.
- **IC553 `0x080000` (Open705, recorded 13 Dec 2026).** Open705's notes call this region "SHARC
  data (filter tables etc.)", marked [inferred] in its own notes; the directory walk above maps it
  as the voice-announcement clips. Both agree that the SHARC returns its tag `30001000` as
  identity records 4 and 5. This page's mapping stands.
- **The decoded E1.40 length in Open705's copy of SQ6EMM's layout notes.** Open705's `decoder/`
  carries SQ6EMM's `0x376000`, the figure disputed in the first item above.
- **"Five layouts".** The summary of `firmware-versions-diff.md` speaks of five settings layouts;
  its own table shows six signatures and four distinct block layouts (1.32 and 1.40 changed the
  signature only). This page follows the table.
- **Boot-check address.** `firmware-matrix.md` and `bring-up.md` give `0x200799f0`, the anchor
  table in `firmware-versions-diff.md` `0x200799d8`. Probably the function's entry against the
  comparison inside it; both are E1.40. `0x200799d8` is the **sub-CPU version checker**: it reads
  the status mirror after a command and, on a second version string of `0.00-000`, treats the sub
  CPU as not working — clearing the driver-enabled byte `0x203e1da0`, after which no further sends
  start (705E140, a QEMU trace; see [front-panel.md](front-panel.md)).
- **Header field 1 and the constant region.** That field 1 names the constant region rests on
  the matching tag string; nothing checks it.
- **The DV-DSP images' load path.** That the C55x boot tables at `0x0` and `0x10000` are the DV
  DSP's rests on their changing exactly with its version; how the C5517 loads them is not
  traced.
- **Correction: `0x20380268` is microphone gain, not RF POWER (24 Nov 2026).** This page and
  the emulator notes first called `0x20380268` the "live RF POWER byte", because poking it
  changed the DSP's `58` word before a transmit. An independent static analysis,
  24 Nov 2026, confirmed in the emulator (icom-emu),
  traced it instead to microphone gain: `0x20060fdc` copies it to the DSP `58` drive word, so
  poking it changed drive, not power selection. The RF POWER *requested* value is `0x203e1e55`
  (what the MULTI menu sets, read by CI-V `14 0A`); the supply-limited working value is
  `0x20380709`, which the battery caps near 128 (about 50 %). RF POWER reaches the PA not over
  RSPI3 but through the first serial DAC (channel 1: APC on DMAC ch10, `P6_0`/`P6_1`/`P6_3`).

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| Domains, sizes, header offsets | SQ6EMM, `ic705-ic9700-ic905-bring-your-own-firmware/IC705_DAT_FORMAT.md` (`a91231f`); [../common/firmware/container-format.md](../common/firmware/container-format.md) | confirmed |
| FPGA/DSP domain map by record | icom-emu `machines/ic705/notes/firmware-versions-diff.md` §1 (`fc8e190`), superseded for the FPGA flash offset by [the E1.40 calls and replay](firmware-architecture.md#ic553-boot-records-and-the-fpga-source-address) | confirmed for the SHARC and FPGA reads and C55x table layout. DSP Data assignment inferred |
| Header field 0 = build tag; field 1 = constant-region tag | the same, §1 | confirmed (strings) |
| Record order 0, 2, 1; boot check; WLAN table | icom-emu `machines/ic705/notes/firmware-matrix.md` ("How the releases differ") | confirmed |
| Flash layout to `0x600000`; loader length and entry | SQ6EMM `IC705_FLASH_LAYOUT.md` (against a real dump); icom-emu `machines/ic705/tools/build_flash.py` | confirmed |
| Slot B, marker, constant region, update write order | `firmware-versions-diff.md` §2; `build_flash.py` docstring (from BI1BIF's J1.40 trace) | confirmed (code); slot B on hardware inferred |
| Emulated update: status register `0x42`, erase and program counts, nothing written below `0x600000` or in the tail, marker on every update, bootstrap rewritten only when it differs | IC-705 session test results, 22 Nov 2026, claims 7 and 8; icom-emu `machines/ic705/notes/firmware-versions-diff.md` §2 (commit `2dc22fc`) | confirmed (emulator) |
| WLAN step: CC3120 powered and held in reset, RSPI2 used only by the updater | IC-705 session test results, 22 Nov 2026, claim 12 | confirmed (static and emulator); the bytes not seen |
| Downgrade E1.40 to E1.24 accepted; codec addresses never used by the main CPU | IC-705 session test results, 22 Nov 2026, claim 10 | confirmed (emulator, blank EEPROMs) |
| Opening picture at `0xfc0000` | `firmware-versions-diff.md` §3 (J1.08 → J1.09 row) | confirmed (code) |
| E1.40 slot header `0x1f9da8` / `0x364ddc` | header words of a flash image built from the official 705E140.dat (Icom Docs session, 22 Nov 2026); SQ6EMM `IC705_DAT_FORMAT.md` (decoded length) | confirmed |
| Addresses in the memory table | icom-emu `machines/ic705/notes/bring-up.md`, `apps.md`, `firmware-versions-diff.md` | confirmed (emulator or static) |
| Address drift | `firmware-versions-diff.md` §6 | confirmed |
| RTX | IC-705 Basic Manual A7560D-1EX-6, p. i | confirmed |
| SYSINFO task count | icom-emu `machines/ic705/notes/sdcard.md` ("ICAP apps") | confirmed (on SQ6EMM's v14) |
| FreeType, zlib, libpng, IJG in the licences | BI1BIF `docs/HARDWARE.md`, citing Icom's Japanese manual A7577D-1J-8 | confirmed by BI1BIF; manual not held |
| Release dates and public versions | Icom's release pages, E: Icom Japan firmware_driver/3058 (1.10) to 4422 (1.40); J: icom.co.jp drivers/5072 (1.08), 5429 (1.09) and later | confirmed |
| Internal versions, WLAN, CI-V counts per release | `firmware-matrix.md`; `firmware-versions-diff.md` §1, §5 | confirmed |
| Settings signatures per release | `firmware-versions-diff.md` §4 | confirmed |
| Function-level changes | `firmware-versions-diff.md` §3, §7 | confirmed (diff); ties to notes partly inferred |
| No signature, CRC or rollback check; region code | `firmware-versions-diff.md` §8 | confirmed (static); refusal of the other region not traced |
| Serial-number downgrade rule | Icom Japan IC-705 release pages from E1.26 (firmware_driver/3343) to E1.40 (4422) | confirmed |
| Bluetooth 1.12 or 2.01 | Icom Japan E1.40 release page (4422) | confirmed |
| SQ6EMM patch size and portability | icom-emu `machines/ic705/notes/sq6emm.md`; `firmware-versions-diff.md` §6 | confirmed |
| Five band plans, 4 m | SQ6EMM `FREQUENCY_RANGES.md` | SQ6EMM's reading |
| Open705: bootstrap-only install, programs on the card, SHARC program and FPGA bitstream lengths, the `0x080000` reading | Open705 (MIT), va3bpf, `docs/install.md`, `hook/README.md`, `tools/dsp_split.py`, `docs/ic705/DSP.md`, commit 4fc97be | install and CONF_DONE count confirmed (radio), measured on a radio by the Open705 project; the rest Open705's claim; not independently checked |
| `0x20380268` is microphone gain; RF POWER requested at `0x203e1e55`, worked value at `0x20380709`, reaching the PA via serial DAC channel 1 | an independent static analysis, 24 Nov 2026 (icom-emu) | confirmed (emulator) |

## Credits

The container format, the decoder, the flash layout below `0x600000` and the custom firmware are
Dawid SQ6EMM's (MIT; cited, not copied). The slot-B and font addresses came from BI1BIF's J1.40
traces (no licence; facts used with credit). The firmware matrix and the 24-release comparison are
the 705 Emulator session's (icom-emu, MIT), using the IC-9700 session's function-matching method.
Release notes are Icom's, summarised.
