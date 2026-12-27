# The firmware update container (`.dat`)

Every firmware release Icom publishes for these radios is a single `.dat` file, usually shipped
inside a `.zip`. That one file carries the main CPU's program and the images for the
radio's other processors (DSP, FPGA, sub CPU, WLAN module). It also carries the checksums the
radio's own updater checks before it trusts the file. Knowing the layout is the starting point
for everything else in this section. It is how the main image is extracted for analysis, how
the boot chain and memory map were worked out, and how a modified image can be rebuilt into a
file the radio will accept. Two generations exist. The IC-7300's container is plain
LZSS with fixed slots. The IC-9700, IC-705 and IC-7610 share a later design: the same LZSS
under a reversible byte-scrambling layer, with one MD5 per "domain". None of the four is
signed, so a rebuilt container can be re-sealed by anyone. That is the main contrast with the
IC-905, which is RSA-signed.

See also: [boot-chain.md](boot-chain.md) (what the flash holds and how it boots),
[update-mechanism.md](update-mechanism.md) (how the radio consumes the file),
[memory-map.md](memory-map.md) (where each piece ends up).

## At a glance

| | IC-7300 | IC-9700 | IC-705 | IC-7610 |
|---|---|---|---|---|
| File name | `7300_1XX.dat` (e.g. `7300_142`) | `9700E150.dat`, `9700J150.dat` (region letter) | `705E140.dat`, `705J140.dat` | `7610_145.dat` |
| Size (latest held) | 3,954,089 B (v1.42) | 15,629,913 B (E1.50) | 12,279,020 B (E1.40) | 14,020,668 B (v1.45) |
| Generation | 1 | 2 | 2 | 2 |
| Header length | `0x2c` | `0x38` | `0x64` | `0x34` |
| First 4 bytes (magic) | `33 77 66 55` ("3wfU") | `33 99 11 33` | `44 00 77 55` | `33 88 66 45` |
| Header carries | magic, three unit versions, 7 size fields | magic, four unit versions, domain sizes | magic, seven unit versions, flags, domain sizes | magic, four unit versions, domain sizes |
| Scrambling | none | autokey, KEY `0x2b` | autokey, KEY `0x19` | autokey (all three domains; domain 3 uses seed `0xcc`, counter `0x40` — see below) |
| Compression | Okumura LZSS | Okumura LZSS | Okumura LZSS | Okumura LZSS (all three domains) |
| Integrity | 4 × MD5 (body region + 3 components) | 3 × MD5 (main, aux group, big) | 4 × MD5 (main, aux group, DSP, WLAN) | 3 × MD5 (one per domain) |
| Signature | none | none | none | none |
| Trailer | 2 bytes: model `37 65` | 18 bytes: version text ending in model `39 13` | 2 bytes: model `40 75` | 10 bytes: version text ending in model `38 64` |
| Icom project code | SX-3765 | SX-3913 | SX-4075 | SX-3864 |
| Main image's internal version (latest) | `SX3765 V4.96-000` (= public 1.42) | `AVSX3913 V5.43-E00` (= 1.50) | `AVSX4075 V4.52-E00` (= 1.40) | `SX3864 V4.91-000` (= 1.45) |
| Releases examined | 10 (1.11–1.42) | 31 (E 1.05–1.31 and 1.50; J 1.02–1.50) | 24 (E 1.10–1.40; J 1.08–1.40) | 3 (1.30, 1.44, 1.45) |

The model code at the end of each file is the radio's internal project number (SX-nnnn) written
as two packed decimal bytes: `37 65` is 3765, `39 13` is 3913, and so on. The same project
number appears in the main image's own version tag, in the slot marker (see
[boot-chain.md](boot-chain.md)), and on the IC-7300 in the name of its adjustment mode
("SX-3765 Adjust"). The public version (1.42, 1.50 …) and the main image's internal version
(V4.96, V5.43 …) are different numbering schemes; only the public one is shown to the user.

## Generation 1: the IC-7300

The IC-7300 container is close to a flash image with a header in front. Everything after the
`0x2c`-byte header is laid out exactly as it will sit in the radio's flash. The header itself is
not flashed, which is why file offsets and flash offsets differ by `0x2c` (flash address =
`0x18000000 + file offset − 0x2c`).

```
file offset   flash offset   content
0x000000      -              header: magic "3wfU", 3 unit versions, size1..size7
0x00002c      0x000000       bootstrap / base loader (64 KiB)          -+
0x01002c      0x010000       main body: u32 length, then LZSS stream   |  one MD5 covers
0x21002c      0x210000       chunk1: u32 size + TrueType font (raw)    |  [0x2c, size1+0x2c)
0x24002c      0x240000       chunk2: u32 size + TrueType font (raw)    |
0x25002c      0x250000       chunk3: u32 size + splash-logo masks     -+
size1+0x2c    -              MD5 of the region above (16 B)
size1+0x3c    -              component 0 (LZSS) + its MD5  -> DSP Program
  +size2+0x10 -              component 1 (LZSS) + its MD5  -> DSP Data
  +size4+0x10 -              component 2 (LZSS) + its MD5  -> FPGA
EOF-2         -              model "37 65"
```

### Header

| Offset | Size | Field | Notes |
|---|---|---|---|
| `0x00` | 4 | magic `33 77 66 55` | Reads as ASCII "3wfU". |
| `0x04` | 12 | three 4-character versions | v1.42: `3.11`, `2.00`, `3.16`. The older notes treat bytes `0x00–0x0f` as one "version string" (`3wfU3.112.003.16`); see "Disagreements" below. The updater requires each to be digits and dots only, and compares them with the versions the DSP and FPGA report, to decide which components to send ("Checked by the updater", below). |
| `0x10` | 4 × 7 | `size1` … `size7`, little-endian | See next table. |

| Field | Meaning | Behaviour across releases |
|---|---|---|
| `size1` | Length of the flashed region (bootstrap + main body + three chunks), as a fixed, over-provisioned budget. It also sets where the components start: `component0 = size1 + 0x3c`. | Constant, 2,436,080, in all 10 releases. |
| `size2` / `size3` | Component 0 compressed / decompressed length | `size2` changed up to v1.13, then frozen |
| `size4` / `size5` | Component 1 compressed / decompressed length | Constant |
| `size6` / `size7` | Component 2 compressed / decompressed length | Changed up to v1.14, then frozen |

The three versions in the header are the components' internal versions, in component order.
The first (3.09 → 3.10 → 3.11, frozen from v1.13) changes exactly when the DSP Program
component does. The third (3.13 → 3.16, frozen from v1.14) changes exactly when the FPGA
component does. The middle `2.00` never changes, because it is DSP Data's: DSP Data ends in the
tag `20001000`, whose first three digits are the internal version the main CPU checks and whose
next three are the public "1.00" Icom quotes. That is why the header never matches Icom's
release notes, which give the public numbers (see [../links/dsp-protocol.md](../links/dsp-protocol.md),
"Version tags"). The main body's own decompressed length is at file offset `0x1002c` and changes
in almost every release.

**Identifying an IC-7300 release.** Because the header's versions are the components', they
stop changing once the components do: the first 16 bytes are identical in every release from
1.14 to 1.42 (checked for this page against the ten held files, 1.11 to 1.42). The header
therefore cannot say which release a file is. icom-emu's firmware-modification tool identifies
one by the main body's own version, the digits after the literal `IC-7300 Ver` and a zero byte
in the decompressed body, together with the MD5 of the whole stock file, and matches recipes on
that MD5 (icom-emu `docs/FWMOD-SPEC.md` §3, commit `d70bbe6`). Anything that has to tell
releases apart, or tell a stock file from a modified one, should do the same.

### Checked by the updater

The header and the 2-byte trailer lie outside every MD5, so the updater checks them separately,
and the emulator has now shown what it requires (IC-7300 session test results, 23 Nov 2026, H1;
**confirmed (emulator)** and **(static)**; details in
[update-mechanism.md](update-mechanism.md), "The checks before any write"):

| Part | Requirement | If it fails |
|---|---|---|
| Magic `0x00` | equal to `3wfU` | "Illegal Data." when the file is touched, before the YES page; nothing written |
| Header fields `0x04`, `0x08`, `0x0c` | digits and dots only | the same |
| Trailer (last 2 bytes) | equal to `37 65` ("7e") | the same |
| Header fields against the DSP/FPGA's reported versions | none: a field that differs (still digits) is accepted, and marks that component to be sent to the DSP | — |
| The four MD5s | each equal to its payload's digest, checked after YES ("Checking the file.") and before any flash write | "Illegal Data."; nothing written |

So the header's versions are not a compatibility check. A file whose fields name other versions
installs, and they decide which of DSP Program, DSP Data and FPGA the update reflashes. A
re-sealed file must keep the magic, the trailer and digit-only fields; nothing else in the
header needs to match the radio.

### The fixed slots

The body, chunk1 and chunk2 sit at fixed offsets with generous padding: about 2 MiB for the
body, 192 KiB for chunk1 and 64 KiB for chunk2, each zero-padded after its content. They are fixed
because the running firmware reads the fonts and the logo directly from flash by absolute
address. Moving them would break those references, which is why the old extractor's hard-coded
offsets were right. Chunk3 is the start-up splash: three 8-bit alpha masks (the red ring,
"ICOM", "IC-7300"), reached only through XIP pointers in image headers inside the body. Font 2's
unused padding is flashed and covered by the MD5 but never read. The GM4BRI logo patch puts its
mask there.

### The three components

| Component | Compressed / decompressed (v1.42) | Identity | How it is identified |
|---|---|---|---|
| 0 | 97,862 / 163,592 B | **DSP Program** for the TMS320C6745 (IC901). A TI AIS boot script ("TIPA" magic) ending in a tag matching DSP version 3.11. | Its change points match Icom's published "DSP Program" version on every release transition |
| 1 | 721,836 / 720,648 B | **DSP Data**: not code, but the voice announcer's speech, a 776-entry directory of IMA-ADPCM clips at 8 kHz that the DSP reads on demand. It ends in the tag `20001000` (internal version 2.00). | Byte-identical in every release held, as Icom's "DSP Data 1.00" is |
| 2 | 698,201 / 859,412 B | **FPGA** bitstream for the Cyclone IV E (IC1351), compressed by Altera's own scheme inside the LZSS | Its change points match Icom's "FPGA" version |

None of the three is flashed by the main CPU. They are sent to the DSP over SCIF5, and the DSP
reprograms its own flash (IC902). At boot the DSP boots itself from that flash and then
configures the FPGA from it. See [update-mechanism.md](update-mechanism.md) and
[../links/dsp-protocol.md](../links/dsp-protocol.md) (the DSP's flash map).

The front-panel MCU (RL78, IC501) has no image in the container. Where its firmware comes from,
if it is ever updated, is not known; see [../links/front-panel.md](../links/front-panel.md).

### No scrambling, and no signature

The IC-7300's container has no byte-scrambling layer. The generation-2 radios wrap each domain
in the autokey transform described below (every domain, including the IC-7610's domain 3, which an
earlier reading had taken for raw LZSS — corrected 24 Nov 2026, see "Disagreements"); the IC-7300
does not, in any of the ten releases held.
The evidence is direct: icom-emu's `tools/icom_fw` decodes the main body by running plain LZSS
from file offset `0x10030`, with no descrambling step, and round-trips all ten releases; the
bootstrap at file `0x2c` is plain ARM code that the emulator boots as it stands; and the MD5s
match the bytes as stored (check C1). Two independent projects found the same: HB-7300
(`README.md`, "Related work"; `docs/related-work.md`) and zarthur's `ic-7300_firmware`
(`research/container.md`) both decode the body with plain LZSS. HB-7300 explains the absence by
age, the IC-7300 having appeared before the radios that use the autokey; that it is a matter of
generation rather than of date is shown by 1.42 (2023) still lacking it. **Confirmed (bytes).**

Nothing in the file is a signature, and beyond the fixed header and trailer checks above the
updater checks only the MD5s (see
[update-mechanism.md](update-mechanism.md), "Integrity"). That finding was static and
emulator-only until a real radio took a modified file: zarthur reports that an owner installed
a 1.42 image changed only in one menu label (to "Informaiton", same length), re-sealed with a
recomputed MD5, through Icom's own SD updater; the radio restarted by itself, showed the changed
label, reported unchanged component versions and received normally for about ten minutes. A
return to stock and recovery from a failed boot were not tried (zarthur
`research/first-custom-boot.md`, 29 Sep 2026; summarised in HB-7300 `docs/related-work.md`).
**Reported (zarthur, via HB-7300 related-work.md)**; this project has not seen the radio, the
photograph or the file. It is field evidence for what the code says: no signature check stands
between a re-sealed image and the flash.

## Generation 2: IC-9700, IC-705, IC-7610

The later radios use one shared design, found and published by SQ6EMM. The parts are a literal
header, then one or more **domains**. Each domain is followed by a literal 16-byte MD5 of its
*stored* bytes, and every domain is scrambled independently by an autokey byte transform (the
IC-7610's domain 3, once read as the one exception, is autokey too — seed `0xcc`, counter `0x40`
— corrected 24 Nov 2026; see below). A short
literal trailer comes last. The first domain is the flash image: a 64 KiB bootstrap and then
slot A's contents. As on the IC-7300, the header is not flashed. The updater writes the
*descrambled* domain to flash, so the scrambling exists only in the file. On the IC-7610 the
same KEY serves both scrambled domains, but each starts from its own feedback value (137 for
domain 1, 136 for domain 2), so a decoder that assumes one value for the whole file reads every
domain after the first as noise.

```mermaid
flowchart LR
  H[header<br/>literal] --> D1[domain 1<br/>bootstrap + slot image<br/>autokey + LZSS] --> M1[MD5]
  M1 --> D2[domain 2 ...<br/>other processors] --> M2[MD5] --> Dn[...] --> Mn[MD5] --> T[trailer<br/>literal]
```

### The autokey transform

For each domain, each stored byte is XORed with a running value built from the previous
*plaintext* byte and the byte's position:

```
plain[i] = stored[i] XOR ((plain[i-1] + absolute_file_offset(i) - KEY) & 0xff)
```

The counter restarts at each domain boundary, and the MD5 fields are not scrambled. The KEY is
different for each model (IC-9700 `0x2b`, IC-705 `0x19`, IC-7610 `0xf4`). It is easy to
recover, because erased flash is `0xff`. A run of `0xff` padding in the plaintext turns into a
falling byte ramp in the stored file, from which both the KEY and the starting feedback value
can be read. The first LZSS flag byte of a tail domain is also `0xff` and serves the same
purpose. This is protection against casual inspection, not encryption: it uses no secret beyond
a per-model constant.

On the IC-9700 the KEY is the fixed constant `0x2b`. What is derived from a version string is
each domain's initial feedback byte, the byte sum of a version string: the trailer's main version
for the main domain, the sub-CPU string for aux 1+2, and the FPGA version for aux 3. That rule
reproduces the recovered starting value in all 31 IC-9700 files, and the updater's code applies
it (**confirmed**; see [../links/multi-cpu-images.md](../links/multi-cpu-images.md)). SQ6EMM's
tools do not need it; they read both values off the padding.

### LZSS

All four radios use the same Okumura-style LZSS, and the same decoder code appears in every
bootstrap:

- a 4096-byte ring buffer, zero-filled (not space-filled as in Okumura's original);
- write cursor starts at `0xfee`;
- flag bytes read least significant bit first: `1` = one literal byte, `0` = a two-byte match;
- match: `length = (b2 & 0x0f) + 3` (3–18), `index = b1 | ((b2 & 0xf0) << 4)`, an absolute ring
  index, not a distance; overlapping copies are allowed;
- no end marker: decoding stops after an output length given in a header.

The decoder on the radio may read a few bytes past the last one it needs. Main streams can
therefore end with a few `0xff` bytes that a strict decoder never consumes. Two independent
re-encoders exist, jeskko's for the IC-7300 and SQ6EMM's for the later radios. Both produce
smaller output than Icom's, about 13% and 2% smaller respectively. Only correctness matters,
though: any valid stream decodes to the same image.

### IC-9700

| Offset (E1.50) | Content |
|---|---|
| `0x00` | magic `33 99 11 33` |
| `0x04` | unit versions the radio compares before updating: front CPU `2.00-000`, sub CPU `2.10-E00` (J files leave this blank), DV DSP `3.62`, FPGA `3.27` |
| `0x1c` | main domain size `0x800000` |
| `0x20` / `0x24` | aux 1 stored / decoded size (`0x3986` / `0x8000`) |
| `0x28` / `0x2c` | aux 2 stored / decoded size (`0x4d3` / `0x508`) |
| `0x30` / `0x34` | "big" domain stored / decoded size (`0x6e3f86` / `0x8d455c`) |
| `0x38` | **domain 1**: bootstrap (64 KiB) + slot image (`0x7f0000`) |
| `0x800038` | MD5 of domain 1 |
| `0x800048` | **domain 2**: aux 1 + aux 2 (one MD5 covers both) |
| `0x803ea1` | MD5 |
| `0x803eb1` | **domain 3**: the big image (~7.2 MB stored) |
| `0xee7e37` | MD5 |
| `0xee7e47` | trailer: `5.43-E00` `1.00-0009` and the final model byte |

Inside the slot image there is a header `csz` (LZSS length, padded to a multiple of 4) and
`osz` (decoded length), and the main LZSS stream starts at slot `+8`. A second LZSS stream, the
**graphics pack**, follows directly behind it at `slot + csz + 8`. The main application finds
it there, *relative to `csz`*, so a recompressed main image that changes size has to move the
pack too. Fixed blobs sit behind it at fixed slot offsets: the front-panel MCU's firmware (two
LZSS streams at `+0x3e0000` and `+0x3e4000`), a TrueType font at `+0x3f0000`, a small font at
`+0x7e0000` and a bitmap at `+0x7ec000`. The front-CPU attribution is **inferred** from the
streams' strings (`ICOM3913F`, `2.00-000`) and their 32 KiB size; see
[../links/multi-cpu-images.md](../links/multi-cpu-images.md). See also
[memory-map.md](memory-map.md).

What the other domains are:

| Domain | Destination | Confidence |
|---|---|---|
| aux (32 KiB + 1.3 KiB decoded) | Icom's **sub CPU**, the unit on SCIF3 (probably IC311, STM32F030): aux 1 is a Cortex-M flash image, aux 2 a small Thumb RAM stub. The 32 KiB size suits an STM32F030. | inferred |
| big (~8.8 MB decoded) | IC331, the second S25FL127S on SPIBSC1: the DV DSP's C55x boot image at `0`, the DV-DSP program at `0x10000`, the "FPGA Data 1.00" block (`ICOM2000…`, about 692 KB) at `0x3fffc`, the FPGA's 8-byte version tag at `0xffff8` and the FPGA bitstream from `0x100564` | access confirmed; regions confirmed by decode; their purposes inferred |

**Naming caution.** Icom's "sub CPU" on the IC-9700 is the unit on SCIF3, and the unit on RSPI0
is Icom's "DV DSP". The early notes and the emulator's model files have these the other way
round (`ic9700_subcpu.c` models the DV DSP, `ic9700_scif3unit.c` the sub CPU).

### IC-705

| Offset (E1.40) | Content |
|---|---|
| `0x00` | magic `44 00 77 55` |
| `0x04` | seven version fields, all identified: 0 `4.52-E00` the main image's own build tag; 1 `1.00-000` the tag in the last 16 bytes of the constant (font) region; 2 `1.20-E00` sub CPU; 3 `1.41` DV DSP; 4 `3.06` IF-DSP program (identity record 0); 5 `3.00` identity record 2; 6 `3.00` identity record 1. Fields 2–6 are checked at boot, 0 and 1 are not |
| `0x2c`–`0x37` | the WLAN module's firmware, PHY and NWP versions, as bytes |
| `0x38` | main domain size `0x9c0000` |
| `0x3c` | `0xc00000`, the flash offset of the constant region |
| `0x40` | constant-region span `0x3c0000` |
| `0x44` / `0x48` | aux 1 stored / decoded (939 / 896) |
| `0x4c` / `0x50` | aux 2 stored / decoded (18,995 / 65,536) |
| `0x54` / `0x58` | DSP stored / decoded (decodes to 2,097,152) |
| `0x5c` / `0x60` | WLAN stored / decoded (decodes to 4,188,200) |
| `0x64` | **domain 1**: bootstrap + slot image (`0x5f0000`) + constant region (`0x3c0000`) |
| `0x9c0064` | MD5 |
| `0x9c0074` | **domain 2**: aux 1 + aux 2 |
| `0x9c4e52` | MD5 |
| `0x9c4e62` | **domain 3**: DSP |
| `0xb27768` | MD5 |
| `0xb27778` | **domain 4**: WLAN |
| `0xbb5cda` | MD5 |
| `0xbb5cea` | trailer: model `40 75` |

Japanese (J) files omit the aux domain and keep a zero placeholder where its digest would be.

| Domain | Destination | Confidence |
|---|---|---|
| main | Boot flash IC704 (IS25LP128). Slot image header at `+0x10000` is `compressed_size`, `output_size`, then LZSS. Fonts and resources in the constant region. | confirmed (SQ6EMM, against a real flash dump) |
| aux 1 (896 B, Thumb, runs at `0x20000008`) | Sub CPU IC901 (STM32L051). Probably a programming stub in the STM32's own RAM, since `0x20000000` is STM32 SRAM, not the RZ/A1H's. | inferred |
| aux 2 (64 KiB, Cortex-M, reset vector in `0x0800xxxx`) | Sub CPU IC901's own flash, which is 64 KiB on an STM32L051R8 | inferred (size, vectors) |
| DSP (2 MiB) | FPGA/DSP configuration flash IC553 (IS25LP016D). C55x boot tables at `0x0` and `0x10000`, IF-DSP (SHARC) program at `0x040000` (record 0, `3.06`), tagged data at `0x080000` and FPGA configuration at `0x180000`. The SHARC and FPGA payloads begin eight bytes into their records | confirmed for the SHARC and FPGA reads and C55x layout. The tagged data's role is inferred |
| WLAN (4 MB) | CC3120 module (IC1101), a TI "ProgrammingImage" package | confirmed (package paths inside) |

A copy of aux 1 and aux 2 is also embedded inside the main domain, at `0x262064` in the file.
That is a hint that the main CPU feeds the sub CPU from its own copy.

### IC-7610

| Offset (v1.45) | Content |
|---|---|
| `0x00` | magic `33 88 66 45` |
| `0x04` | four unit versions (`3.01-000`, `3.91-000`, `2.00`, `3.38`). `3.91-000` is domain 2's: the display CPU's image calls itself `SX3864 V3.91` (confirmed, static). Which unit each of the others names is not known (on the IC-7300, `2.00` is DSP Data's version, but nothing yet ties the IC-7610's to the same image). Icom name four updatable units, Main CPU, Sub CPU, Front CPU and FPGA, so these are most likely those four (inferred) |
| `0x1c` | domain 1 size `0x400000` |
| `0x20` | domain 2 size `0x400000` |
| `0x24`, `0x28` | zero |
| `0x2c` | domain 3 size `0x55efce` (grew from `0x4e8e2a` in v1.30) |
| `0x30` | `0x7a8690` = 8,029,840 bytes, domain 3's decoded size (confirmed by the 24 Nov 2026 autokey+LZSS re-decode) |
| `0x34` | **domain 1**: bootstrap + slot image (`0x3f0000`) |
| `0x400034` | MD5 |
| `0x400044` | **domain 2**: 4 MiB, the display CPU's image |
| `0x800044` | MD5 |
| `0x800054` | **domain 3**: FPGA/DDC data |
| `0xd5f022` | MD5 |
| `0xd5f032` | trailer: `4.91-0008` and the model, ending `38 64` |

The main slot image begins with a single 4-byte length and the LZSS stream at `+4`, as on the
IC-7300, not with the two-word header of the IC-9700 and IC-705.

Two of the three domains are ARM images, one for each of the radio's RZ/A1H processors, coded
the same way: the same KEY, and a different initial feedback byte (137 for domain 1, 136 for
domain 2). Domain 2's first 256 stored bytes match domain 1's in 255 places, a resemblance that
the earlier reading of domain 2 as a bitstream had not checked. Domain 3 is autokey (seed `0xcc`,
counter `0x40`) then LZSS — like domains 1 and 2, corrected 24 Nov 2026 from an earlier "raw LZSS,
no autokey" reading (see "Disagreements") — and decodes to high-entropy data with no ARM vectors
or strings.

| Domain | Codec | Destination | Confidence |
|---|---|---|---|
| 1 | autokey (initial byte 137) + LZSS | Main CPU (IC4001) boot flash IC4201, EN25QH64A, 8 MiB | confirmed |
| 2 | autokey (initial byte 136) + LZSS from `+0x10008`; 1,908,076-byte display image decoded, entry `0x20005040`, VDC5, EGL/OpenVG, FreeType, libpng, `800x480`, `SX3864 V3.91`; a fallback fonts/icons/logo package is appended in the same slot (`0x18010000`/`0x180f4648`, 4,770,804 B) | The display CPU IC6001 (Icom's Sub CPU); stored in its flash IC6211 (inferred) | codec and contents confirmed (static); boots in the emulator; how it reaches IC6211 not traced |
| 3 | autokey (seed `0xcc`, counter `0x40`) then LZSS (corrected 24 Nov 2026); decodes to `0x7a8690` = 8,029,840 bytes | FPGA/DDC data for the RF-FPGA, most likely the Arria V's image in IC9651, which IC5001 loads at power-up; programmed to serial flash through RSPI3. Not the display CPU's resources or fonts (emulator) | codec and size confirmed (static, independent analysis); destination plausible |

Icom's Advanced Manual says the updater writes "the main CPU, sub CPU, front CPU, and FPGA".
Three of those are the three domains; the fourth, the front CPU (the panel MCU IC101), is inside
domain 1 — a separate programmable target at flash offset `0x3f0000`, a loader and a 64 KiB controller
program carrying `ICOM3864F` and version `3.01-000` (reset vector `0xfffff175`), reprogrammed over
a serial link by the updater at `0x2003c578`. That a fourth target ships is confirmed (static);
its RX-family identity is inferred (an independent static analysis, 24 Nov 2026; see
[../../ic7610/firmware.md](../../ic7610/firmware.md)). So the container reading now matches Icom's
four units. Icom's service manual names IC6001, the display CPU, "SUB CPU" and IC101 "FRONT CPU",
and this page follows Icom. That is agreed with the 7610 session, Advance 63 (`275d714`); only its
verbal update of 24 Nov used "Front CPU".

An independent static analysis, 24 Nov 2026, verified all nine per-domain MD5 seals of the
three held releases (1.30, 1.44 and 1.45) — the seals sit on the stored, still-encoded slots, so
this confirms the container format and the slot layout for all three domains — and reproduced
domains 1 and 2 byte for byte with its own autokey and LZSS implementations. Its first-pass
domain-3 decode read domain 3 as *raw* LZSS and was wrong; a dedicated 24 Nov 2026 verification
(folded as the 7610 session's Advance 66, icom-emu `feature/7610-fw` `8c1689d`) corrected it to
autokey (seed `0xcc`, counter `0x40`) then LZSS, decoding to `0x7a8690` = 8,029,840 bytes, with
1.44 and 1.45 identical (sha `a2784b1f…`) and 1.30 differing (7,517,044 B, sha `cc502e21…`). The
fourth target's controller package also expands in each release.

The display CPU's fonts, icons and logo **are** in the update file (corrected 24 Nov 2026). An
earlier version of this page said they are in no update and live only in a factory-programmed area
of IC6211. The Advance 66 verification re-ran the display CPU's own resource loader over the
domain-2 slot and recovered a **fallback** graphics package (prefix `0x18010000`, resource stream
`0x180f4648`, 4,770,804 bytes, sha `4dfac9d1…`) and two fallback SFNT faces (`0x18320004`/
`0x18370004`) appended after the display image; the old negative was an extraction artifact. So a
recoverable set is in the container and needs no chip dump. The marker at `0x187f0000`
selects which flash bank provides the resources. The stock update writes the same supplied
body into the selected bank. [IC-7610 display flash trace](../../ic7610/firmware.md#display-resource-banks)

## Disagreements between sources

- **What the IC-9700's version-string sum gives.** An earlier IC-9700 session handover read the
  KEY itself as a sum over the version text near the end of the file ("5.43-E00"), and this page
  followed it, noting that a plain byte sum did not give `0x2b`. The later survey of all 31 files
  and the updater's code show that the KEY is constant and the sum gives each domain's initial
  feedback byte instead. The earlier reading is wrong.

- **IC-7610: three domains, four targets (resolved 24 Nov 2026).** Icom's Advanced Manual
  (A7380-2EX-6a, §13, p. 100) says the updater writes the main CPU, sub CPU, front CPU and FPGA,
  and Icom's release pages record one front-CPU change (1.00 to 1.01 at release 1.06). The three
  domains are the main CPU, the sub (display) CPU and the FPGA; the front CPU's image is a fourth
  target inside domain 1 at flash offset `0x3f0000` (loader + 64 KiB controller program, `ICOM3864F`,
  `3.01-000`), as the IC-9700 keeps its panel MCU's image inside the main slot. Found by an
  independent static analysis, 24 Nov 2026; confirmed (static) that it ships, the
  RX-family identity inferred.

- **What the IC-7300's first 16 bytes are.** jeskko's notes call bytes `0x00–0x0f` a Shift-JIS
  version string that "stops changing after v1.14". The later radios' headers suggest a 4-byte
  magic followed by unit versions instead. The three IC-7300 numbers track the DSP Program and
  FPGA components exactly, so this page reads them as unit versions. The bytes are the same
  either way; only the reading differs. HB-7300 reads bytes `0x04`–`0x0f` once as a version
  string (`docs/container-format.md`) and once as three 4-byte model identifiers checked by the
  updater (`docs/modding-feasibility.md`); zarthur leaves their meaning open but reports that the
  updater's caller at `0x200253f4` checks them as component identifiers
  (`research/updater-emulation.md`). HB-7300 and zarthur agree that the updater looks at them.
  What it requires has now been tested (resolved, 23 Nov 2026): digits and dots only, and no
  match with anything; a different digit is accepted and chooses the components to reflash
  (IC-7300 session test results, 23 Nov 2026, H1; "Checked by the updater", above). That fits
  this page's reading of them as unit versions, and refutes "identifiers that must match".
- **Whether the IC-7300 uses the autokey.** HB-7300 says it predates it; this page agrees (see
  "No scrambling, and no signature"). There is no disagreement, but the question is asked
  often enough to record the answer here.
- **Whether `size1` changes.** `notes/firmware-update.md` says `size1` "changes on essentially
  every release". The survey in `notes/firmware-versions.md` and the checks for this page agree
  that it is constant. The first statement is wrong.
- **IC-7300 component names.** `notes/container-format.md` still calls components 1 and 2 the
  DSP's program and data. `notes/multi-cpu-images.md`, which is newer and is followed here,
  identifies them as DSP Program, DSP Data and FPGA for components 0, 1 and 2.
- **What IC-7300 DSP Data is.** `notes/multi-cpu-images.md` calls component 1 "real, executable
  C674x object code", and earlier versions of this page repeated that. The later
  `notes/dsp-protocol.md` found that reading came from disassembling the raw file at the wrong
  alignment: the DSP program never executes it, reads its version tag at boot, and plays its
  IMA-ADPCM clips for the voice announcer (opcode `0x48`), which the emulator reproduces. The
  later note is followed here; the older one is superseded.
- **The IC-7300 header's middle `2.00`.** Earlier versions of this page said what it names was not
  known. It is DSP Data's internal version, from the tag `20001000` at the end of DSP Data, which
  the DSP returns as identity record 2 (see [../links/dsp-protocol.md](../links/dsp-protocol.md)).
- **"SX3765".** The IC-7300 notes identify `SX3765` as the part marking of the front-panel MCU
  (IC501, "SX-3765C-1"). In the other three radios the same SX-number is the radio's project
  code, and on the IC-7300 it also names the main image's version tag, the adjust mode and the
  file trailer. Both may be true, if Icom marks the panel MCU with the project code. But the
  slot marker string is the main firmware's tag, not evidence about the panel MCU. HB-7300
  repeats the panel reading for `SX3765 V4.96-000`, calling it a compatibility check for the
  panel MCU (`README.md`; `docs/IC-7300_firmware_analysis.md`, §1). This page does not follow it:
  the tag changes in every release held (V4.01 to V4.96, see
  [version-history.md](version-history.md)), while the panel MCU's firmware is in no release and
  an owner's radio showed Front CPU 1.01 both before and after a 1.41 to 1.42 update
  (zarthur `research/stock-update.md`), during which the tag moved from V4.83 to V4.96. A
  number that moves when the panel's does not is the main image's own build tag.
- **The IC-9700 notes are out of date.** `notes/ic9700-container-format.md` says the format is
  "not cracked" and counts 37 releases. SQ6EMM's decoder handles every release, and Icom's
  sites offer 31. Several of its puzzles are explained by the layout above:
  - its "build-tool version `3.623.27` at `0x14`" is the DV-DSP and FPGA versions, `3.62` and
    `3.27`;
  - its "fields at `0x38`/`0x3c`" are the first scrambled bytes of domain 1;
  - its "ramp filler" is erased-flash padding seen through the autokey;
  - its fixed high-entropy "island" at `0x4038` (2,193 bytes) and the 8 bytes at `0x4f38` are
    the bootstrap's loader copy (`0x890` bytes) and its slot tag. They never change because the
    bootstrap never changes (see [boot-chain.md](boot-chain.md)).
- **IC-7610 domain 2 as an FPGA bitstream (superseded 24 Nov 2026, Advance 54).** Earlier
  versions of this page, following the 7610 branch's `ic7610-updater.md`, said domain 2 has no
  Icom coding and is a finished bitstream streamed raw to IC5001, the Arria V's by size and
  elimination, and that domain 3 might be the display CPU's image. Domain 2 decodes with the
  autokey once its initial byte (136) is tried, into the display CPU's ARM image, which boots
  in the emulator. The "no codec" reading came from never trying other initial bytes; the
  decode the updater note saw (none) belongs either to a different worker or to a hand-over of
  still-coded bytes to the display CPU, which is open. The earlier `ic7610-container.md`
  ("every domain is an autokey stream") was right for domain 2 and wrong for domain 3. The
  session flagged both notes for revision; at `275d714` they are not yet revised.
- **"The IC-7610's domain 3 is raw LZSS with no autokey" (asserted Advance 54, superseded
  24 Nov 2026).** Advance 54 read the IC-7610's domain 3 as raw LZSS without autokey, and an
  earlier version of this page qualified the Generation-2 introduction accordingly. A dedicated
  independent static analysis, 24 Nov 2026 verification, folded as the 7610 session's
  Advance 66 (icom-emu `feature/7610-fw` `8c1689d`), overturns that: the updater calls the autokey
  helper (seed `0xcc`, counter `0x40`) before the LZSS worker, so domain 3 **is** autokey then
  LZSS, like domains 1 and 2. The decoded length is `0x7a8690` = 8,029,840 bytes (the header's
  `+0x30`), with 1.44 and 1.45 identical and 1.30 differing; the old ~19.9 MB "raw inflate" figure
  was wrong. This restores the general statement that every domain of a Generation-2 file is
  autokey-scrambled (table above; see [../../ic7610/firmware.md](../../ic7610/firmware.md)); the
  introduction says so again.
- **IC-7610 FPGA.** The 7610 updater note calls the FPGA image "Cyclone-class". The service
  manual's parts list names the COMM FPGA (IC5001) as a Lattice MachXO2-1200 and the "RF-FPGA"
  of the block diagram as IC8901, an Intel Arria V GX; it is not Cyclone-class. The
  configuration pins settle the boot half: IC5001 loads the Arria V from IC9651 at power-up
  (confirmed wiring). That the FPGA's image is domain 3, and that IC5001 writes it into IC9651
  during an update, stay inferred; see [../links/fpga-link.md](../links/fpga-link.md).
- **IC-7610 updater workers.** Advance 54 says the worker-to-domain pairing in
  `ic7610-updater.md` is off by one (the raw page loop fits domain 3); nobody has re-traced it.
  See [../../ic7610/firmware.md](../../ic7610/firmware.md).
- **IC-9700 IC331 region names.** Earlier versions of this page, from the early bring-up note,
  named `0x10000` "DSP firmware", `0x3fffc` "FPGA data" and `0xffff8` "FPGA program". The
  cross-version report decodes `0x10000` as the DV DSP's program, `0x3fffc` as the `ICOM2000`
  "FPGA Data" block, and `0xffff8` as the FPGA's version tag, with the bitstream from
  `0x100564`. The two agree once read this way; the later names are used above.
- **IC-705 constant region.** SQ6EMM says the region beyond `0x600000` lands "at different
  offsets" from the `.dat`. The updater's call sites write it, one copy, to flash `0xc00000`,
  the value in the header's `0x3c` field, and the emulator, placing it there from BI1BIF's traces
  of where the firmware reads fonts, boots every release. It holds the two TrueType fonts and ends
  in the tag that header field 1 repeats. `0xc00000` is **confirmed** from the code, and the
  stock updater run in the emulator compares the region there and writes nothing else above
  `0x600000` but slot B and the marker (IC-705 session test results, 22 Nov 2026, claims 7 and
  8). No dump of a real radio above `0x600000` has been compared.
- **IC-705 header fields 0 and 1.** Earlier versions of this page knew only field 4. The
  cross-release comparison of all 24 files ties field 0 to the main image's build tag and field 1
  to the constant region's tag; nothing checks either at boot.

## Tools

| Tool | Radio | What it does |
|---|---|---|
| `tools/icom_fw/` in icom-emu (`cli.py unpack` / `pack`, `container.py`, `lzss.py`, `dsp_chunks.py`) | IC-7300 | Parses and repacks the container, recomputes the MD5, extracts the three components; round-trip-tested on all 10 releases |
| SQ6EMM `icom_rza1_decode.py` | 9700, 705, 7610, 905 | Finds KEY and domain start automatically, decodes bootstrap and main image |
| SQ6EMM `ic_rza1_repack.py` | 9700, 705, 7610 | Re-encodes a (modified) main image, moves chained blobs, re-seals the MD5 |
| SQ6EMM `ic705_decode.py` | 705 | Decodes every domain (main, aux, DSP, WLAN) with manifests |
| `machines/<radio>/tools/build_flash.py` in icom-emu | each | Builds the emulator's flash image from a `.dat` |
| `machines/ic7610/tools/extract_container.py` in icom-emu (`feature/7610-fw` at `275d714`) | 7610 | Decodes all three domains: domain 1 to the main image, domain 2 to the display (Sub CPU) image the display machine boots, domain 3 by LZSS. Note: at `275d714` the tool decodes domain 3 as *raw* LZSS; the 24 Nov 2026 verification (Advance 66) showed domain 3 is autokey (seed `0xcc`, counter `0x40`) then LZSS, decoding to `0x7a8690` bytes, so the tool's domain-3 path predates the correction |
| `machines/ic7610/tools/extract_resflash.py` in icom-emu (same) | 7610 | Decodes the resource package and typefaces from a dump of the display CPU's flash, reimplementing the display image's loader; checked only against a synthetic package so far |

## Checks made for this page

These were run on 22 Nov 2026 against the official files held privately. The methods are given
so that anyone with the same files can repeat them; no firmware bytes are reproduced here.

- **C1, domain MD5s.** For each container, MD5 was computed over each domain's stored bytes and
  compared with the 16 bytes that follow it. All matched for: IC-7300 v1.42 (`[0x2c, size1+0x2c)`
  and the three components); IC-9700 E1.50 (main, aux group `0x3986 + 0x4d3`, big); IC-7610
  v1.45 (all three). These checks fix the domain boundaries in the tables above.
- **C2, trailers and magics.** The first 4 and last 2 bytes of each container were read, giving
  the values in the "At a glance" table.
- **C3, internal versions.** Each decoded main image was searched for its `SXnnnn V…` tag, and
  the IC-7300 image for all `SX` strings, which include "SX-3765 Adjust".

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| IC-7300 header layout, `size1..size7` meanings, component offsets | icom-emu `notes/container-format.md:20-54`; `notes/multi-cpu-images.md:17-22`; `tools/icom_fw/dsp_chunks.py:20-29` | confirmed |
| IC-7300 header bytes `0x00–0x0f` identical 1.14–1.42; release identity = body version string + whole-file MD5 | the held IC-7300 files 1.11–1.42, first 16 bytes compared 24 Nov 2026; icom-emu `docs/FWMOD-SPEC.md` §2–3 (commit `d70bbe6`, on main) | confirmed |
| Header `2.00` = DSP Data's internal version (tag `20001000`) | icom-emu `notes/dsp-protocol.md:156-172` (identity record 2), `:174-201` (tag at the end of DSP Data) | confirmed (DSP code) |
| `size1` constant across 10 releases; other fields' freeze points | icom-emu `notes/firmware-versions.md:8-19`, `:55-79` | confirmed |
| `size1` "changes every release" | icom-emu `notes/firmware-update.md:319-324` | contradicted by the line above and by C1 |
| Flash = file − `0x2c` on the IC-7300 | icom-emu `notes/base-loader.md:11-25` | confirmed |
| Fixed slots for body/fonts/logo; logo is three alpha masks read through XIP pointers | icom-emu `notes/container-format.md:26-28`, `:83-103`; `docs/PATCH-LOGO-IC7300.md` | confirmed |
| Updater checks: magic, trailer and digit-only header fields before the YES page; header and trailer outside every MD5; fields compared with the DSP/FPGA identities only to choose what to reflash; MD5s checked before any write | IC-7300 session test results, 23 Nov 2026, H1; icom-emu `notes/firmware-update.md`, "Tested in the emulator" (commit `2af59fd`) | confirmed (emulator, static) |
| Header bytes `0x04–0x0f` are three identifiers the updater requires to match | HB-7300 `docs/modding-feasibility.md` | refuted (H1, above) |
| Header bytes `0x04–0x0f` are unit versions tracking DSP Program and FPGA | correlation of `notes/firmware-versions.md:10-19` with `notes/multi-cpu-images.md:54-60`; the DSP's identity records, `notes/dsp-protocol.md:156-172` | confirmed |
| Component identities (DSP Program / DSP Data / FPGA), AIS header | icom-emu `notes/multi-cpu-images.md:31-69` | confirmed |
| DSP Data is announcer ADPCM, not code | icom-emu `notes/dsp-protocol.md:174-201`, `:460-483` | confirmed (DSP code + emulator) |
| DSP Data "is C674x object code" | icom-emu `notes/multi-cpu-images.md:31-69` | superseded (mis-aligned disassembly) |
| Components go to the DSP over SCIF5, not flashed by the main CPU | icom-emu `notes/multi-cpu-images.md:79-103` | confirmed (static) |
| LZSS parameters | icom-emu `notes/decompression-lzss.md:24-56`; SQ6EMM ic705-ic9700-ic905-bring-your-own-firmware `IC705_DAT_FORMAT.md` (LZSS) | confirmed |
| Re-encoder sizes (13% / 2% smaller) | icom-emu `notes/decompression-lzss.md:88-93`; SQ6EMM `README.md` (Re-packing) | confirmed |
| Autokey transform, per-model KEY and start | SQ6EMM `README.md` (Result, Firmware family); `IC705_DAT_FORMAT.md` (Recovered byte transform); SQ6EMM ic7610-bring-your-own-firmware `README.md` | confirmed |
| IC-9700 header magic, unit versions, model check | IC-9700 session handover, 22 Nov 2026, §2 (gate 21); icom-emu `machines/ic9700/notes/bring-up.md:313-318`, `tools/build_flash.py` (DAT_MAGIC) | confirmed |
| IC-9700 KEY fixed at `0x2b`; each domain's initial feedback byte is the byte sum of a version string (main, sub-CPU, FPGA) | icom-emu `machines/ic9700/notes/firmware-versions-diff.md` §8, item 3 (all 31 files; E1.50 code at `0x2005eb4c`, `0x2005ecac`, `0x2005ed38`) | confirmed |
| IC-9700 domain boundaries and sizes | C1; SQ6EMM `README.md` (MD5 region `0x800000`) | confirmed |
| IC-9700 slot interior, graphics pack chained behind main | SQ6EMM `IC9700_FLASH_LAYOUT.md` (Inside a slot) | confirmed (SQ6EMM, real flash) |
| IC-9700 aux = sub CPU on SCIF3 | sizes (C1) + handover §1 (IC311 STM32F030 probable) | inferred |
| IC-9700 big domain = IC331 contents | icom-emu `machines/ic9700/notes/bring-up.md:88-96`; handover §1 | inferred |
| IC-9700 IC331 regions (C55x boot, DV-DSP program, `ICOM2000` block, FPGA tag, bitstream offset) | icom-emu `machines/ic9700/notes/firmware-versions-diff.md:50-60`; internal reverse-engineering notes | confirmed (decode); purposes inferred |
| IC-9700 front-CPU firmware at slot `+0x3e0000`/`+0x3e4000`; fonts and bitmap behind it | `machines/ic9700/notes/firmware-versions-diff.md:50-56` | confirmed (decode); front-CPU attribution inferred |
| IC-9700 unit naming correction | handover §5; `machines/ic9700/notes/bring-up.md:378-385` | confirmed |
| IC-705 header fields and domain offsets | SQ6EMM `IC705_DAT_FORMAT.md` (Header and integrity) | confirmed |
| IC-705 aux 1/aux 2 load addresses; aux copy inside main domain | SQ6EMM `IC705_DAT_FORMAT.md` (Main structure) | confirmed |
| IC-705 aux 2 is the sub CPU's image | icom-emu `machines/ic705/notes/bring-up.md:25` | inferred |
| IC-705 DSP domain records | icom-emu `machines/ic705/notes/firmware-versions-diff.md` §1 (24 releases). [Stock E1.40 IC553 records and load calls](../../ic705/firmware-architecture.md#ic553-boot-records-and-the-fpga-source-address) | confirmed for the SHARC and FPGA reads and C55x layout. "DSP Data" inferred |
| IC-705 header fields 0–6 identified | icom-emu `machines/ic705/notes/firmware-versions-diff.md` §1; [../../ic705/firmware.md](../../ic705/firmware.md), "The header's version fields" | confirmed (strings, all 24) |
| IC-705 constant region at flash `0xc00000` | icom-emu `machines/ic705/notes/firmware-versions-diff.md` §2 (updater call sites); `machines/ic705/tools/build_flash.py` (docstring); header `0x3c` (C2) | confirmed (code) |
| IC-7610 layout, KEY, sizes, domain 3 growth | icom-emu branch feature/7610-fw `notes/ic7610-container.md:27-43`, `:92-96`; SQ6EMM ic7610 `README.md` | confirmed |
| IC-7610 container layout independently corroborated: `0x34` header, three MD5-sealed domains, domain 1 = bootstrap (`0..0xffff`) + slot (length word at `0x10000`, Okumura-LZSS at `0x10004`) + front-CPU package at `0x3f0000`, each domain's MD5 unkeyed and stored right after it, 10-byte footer `4.91-0008d` | static read of the 1.45 container, 25 Dec 2026 | confirmed (static) |
| IC-7610 domain 3 is autokey (seed `0xcc`, counter `0x40`) then LZSS, `0x7a8690` = 8,029,840 B (1.44 == 1.45, sha `a2784b1f…`; 1.30 = 7,517,044 B, sha `cc502e21…`); programmed to serial flash via RSPI3 — supersedes the earlier "raw LZSS, no autokey" reading of `notes/ic7610-updater.md:20-56` | an independent static analysis, 24 Nov 2026 verification, folded as the 7610 session's Advance 66 (icom-emu `feature/7610-fw` `8c1689d`) | confirmed (static, independent analysis) |
| IC-7610 a fallback fonts/icons/logo package is appended in the domain-2 slot (`0x18010000`/`0x180f4648`, 4,770,804 B, sha `4dfac9d1…`; faces `0x18320004`/`0x18370004`); no chip dump needed; the stock writer also places these assets in the upper bank | same verification | confirmed (static, independent analysis); bank-selection policy confirmed by the display updater replay |
| IC-7610 domain 2 uses the CS2 page loop at `0x08001bc0` after autokey | [Display flash and resource trace](../../ic7610/firmware.md#display-resource-banks) | confirmed (stock replay, all 4,096 pages) |
| IC-7610 domain 2 = the display CPU's ARM image: initial bytes 137/136, LZSS at `+0x10008`, size, entry, contents, `SX3864 V3.91`; domain 3 non-ARM | icom-emu branch feature/7610-fw at fdc56d4, `notes/ic7610-emulation.md:2513-2533` (Advance 54); boots, Advances 55–60 | confirmed (static and emulator) |
| IC-7610 domain 2 = Arria V bitstream; domain 3 = display CPU's image | earlier readings | superseded (Advance 54) |
| IC-7610 domain 3 = FPGA/DDC data, the Arria V's image | Advance 54 (`:2530-2533`); elimination | inferred |
| IC-7610 domain 3 is not the display resources | `notes/ic7610-emulation.md:2770-2795` (Advance 57) | confirmed (emulator) |
| IC-7610 IC6001 "SUB CPU", IC101 "FRONT CPU" | IC-7610 Service Manual S-15418XZ-C1, MAIN unit inside view (PDF page 7), block diagram (PDF pages 77, 78); agreed in icom-emu branch feature/7610-fw at 275d714, `notes/ic7610-emulation.md:3245-3254` (Advance 63) | confirmed (Icom's labels) |
| IC-7610 container extractor, resource decoder; resources most likely in IC6211's upper half | icom-emu branch feature/7610-fw at 275d714, `machines/ic7610/tools/extract_container.py`, `extract_resflash.py`; `notes/ic7610-emulation.md:3256-3273` (Advance 63) | confirmed (tools on the branch; extractor verified byte-exact by the session); the resource location inferred |
| IC-7610 updater writes four targets including the front CPU | Icom, *IC-7610 Advanced Manual* A7380-2EX-6a, §13, p. 100 | confirmed |
| IC-7610 front-CPU image is the fourth target in domain 1 at flash offset `0x3f0000` (loader + 64 KiB controller, `ICOM3864F`, `3.01-000`, reset vector `0xfffff175`); updater `0x2003c578` | an independent static analysis, 24 Nov 2026 (B10); consistent with Advance 63 | confirmed (static) that it ships; RX-family identity inferred |
| IC-7610 all nine domain payloads (3 releases × 3 domains) reproduced byte for byte; all nine MD5 seals matched; domains 2/3 identical 1.44 = 1.45, domain 1 differs | an independent static analysis, 24 Nov 2026 (integrity cross-check, B9) | confirmed (static), independent of SQ6EMM and icom-emu |
| IC-7610 parts (IC4201, IC6211, IC5001 MachXO2-1200, IC8901 Arria V GX, IC9651) | IC-7610 Service Manual, parts list, MAIN unit (PDF page 19); MAIN unit inside view (PDF page 7); block diagram (PDF page 77) | confirmed |
| IC-905 is RSA-2048/SHA-256 signed | SQ6EMM `README.md` (IC-905 is RSA-signed) | confirmed (SQ6EMM) |
| Trailer = model code; internal version tags | C2, C3 | confirmed |
| IC-7300 `SX3765` = front-panel MCU marking | icom-emu `notes/container-format.md:105-116` | disputed (see above) |
| `SX3765 V4.96-000` is a panel-MCU compatibility check | HB-7300 `README.md` (Related work); `docs/IC-7300_firmware_analysis.md` §1 | reported (HB-7300); not followed |
| IC-7300 container has no scrambling layer | icom-emu `tools/icom_fw/container.py` (plain LZSS from `0x10030`), round trip on 10 releases; C1; HB-7300 `docs/related-work.md` ("The RZ/A1 family picture"); zarthur `research/container.md` | confirmed (bytes) |
| A display-only modified, MD5-resealed 1.42 installed and booted on a real IC-7300 | zarthur `research/first-custom-boot.md` (owner's report, 29 Sep 2026); HB-7300 `docs/related-work.md` | reported (zarthur, via HB-7300 related-work.md) |
| Front CPU 1.01 unchanged across a real 1.41 to 1.42 update | zarthur `research/stock-update.md` (owner's version-screen photographs, 20 Sep 2026) | reported (zarthur) |

Credits: the IC-7300 container, LZSS and component work is jeskko's (icom-emu `notes/`, MIT).
The generation-2 format (autokey transform, domain layout, IC-9700 and IC-705 flash layouts,
re-packer) is SQ6EMM's (Dawid SQ6EMM, `ic705-ic9700-ic905-bring-your-own-firmware` and
`ic7610-bring-your-own-firmware`, MIT), cited, not copied. The IC-705 board facts come via
BI1BIF's IC-705-Firmware notes, used with credit by the 705 Emulator session. The independent
IC-7300 readings and the real-radio report come from VK3TR's HB-7300 (no licence; cited and
paraphrased only) and zarthur's `ic-7300_firmware` (MIT); the test of the header checks is the
7300 Emulator session's. See [../../SOURCES.md](../../SOURCES.md).
