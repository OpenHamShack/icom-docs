# The other processors' images: what the update file carries and how each gets there

An Icom update file is named after the main CPU, but each radio has three to six other
programmable parts: DSPs, FPGAs, a sub CPU, a front-panel MCU, a WLAN module, and on the
IC-7610 a second RZ/A1H. This page lists, for every one of them, whether its image is in the
update file, where in the file, where it ends up, who writes it there, and how the main CPU
checks that it is the right version. The container's byte layout is in
[../firmware/container-format.md](../firmware/container-format.md) and is not repeated here.
Three patterns run through the family. Images that the main CPU can reach directly are flashed
by the main CPU, or loaded at every boot from a flash it can read. Images behind another
processor are handed to that processor, which writes its own flash (the IC-7300 DSP). And
every processor reports a version string, which the main CPU compares at boot with the
versions it was built for; a mismatch brings up one of Icom's "firmware version is different"
dialogs rather than a silent fault. Several images have never changed in any release examined,
and some (the IC-7300 front panel, the IC-705's Bluetooth module) are not in the file at all.
The IC-7610 has all four of Icom's units accounted for: three domains (main CPU, display CPU and
FPGA) and a fourth programmable target, the front CPU's controller program, inside domain 1 — the
last found by an independent static analysis, 24 Nov 2026.

See also: [../firmware/container-format.md](../firmware/container-format.md),
[../firmware/update-mechanism.md](../firmware/update-mechanism.md),
[../firmware/boot-chain.md](../firmware/boot-chain.md), [dsp-protocol.md](dsp-protocol.md),
[fpga-link.md](fpga-link.md), [front-panel.md](front-panel.md),
[../hardware/flash-eeprom.md](../hardware/flash-eeprom.md).

## Every processor, every radio

| Processor | Image in the update file | Lives in | Written by | Loaded at boot by | Version check |
|---|---|---|---|---|---|
| **IC-7300** | | | | | |
| IF DSP IC901 C6745 | component 0, "DSP Program" (TI AIS script) | IC902 `0x000000` | the DSP, from pages sent over SCIF5 | the DSP's boot ROM (AIS) | identity record 0, "3.11" |
| (DSP data) | component 1, "DSP Data" (announcer ADPCM) | IC902 `0x050000` | the DSP, over SCIF5 | read on demand by the DSP | identity record 2, "2.00" |
| FPGA IC1351 Cyclone IV | component 2, "FPGA" | IC902 `0x100000` | the DSP, over SCIF5 | the DSP | identity record 1, "3.16" |
| Front MCU IC501 RL78 | **none** | its own flash | factory (assumed) | itself | "Front CPU" shown and compared on the version screen only |
| **IC-9700** | | | | | |
| Front MCU IC501 RL78 | inside the main slot, `+0x3e0000` and `+0x3e4000` (two LZSS streams) | its own flash (32 KB) | the main CPU over SCIF4, through the MCU's bootloader: at boot from the running slot on a version mismatch, or by the SD updater from the new slot if the file's front version differs (never in an official file) | itself | registers 7–12 = "2.00-000" |
| Sub CPU IC311 STM32F030 | aux 1 (32 KiB flash image, Cortex-M0 vectors at `0x08000000`) + aux 2 (1,288-byte Thumb RAM stub); E files only | its own flash | the main CPU over SCIF3, through the sub CPU's bootloader: aux 2 sent first as a RAM loader, then aux 1 in 256-byte page frames; only if the sub CPU's version differs (static; not run) | itself | "2.10-E00" / "2.10-J00" from SCIF3 |
| DV DSP IC502 C5517 (on RSPI0) | aux 3 ("big") at `0x000000` (C55x second-stage loader, `0x14b0` bytes) and `0x010000` (DV-DSP program, ~170 KB, 25 sections), both TI C55x boot tables | IC331 | the main CPU through SPIBSC1, compare-before-write per 64 KiB, only if the DV DSP's version differs (static) | not traced | RSPI0 status frame: bytes 8–15 "3.62-000" (checked); bytes 0–7 "1.10-000" (kept, not checked) |
| FPGA IC7601 Cyclone V `5CEFA9F23I7` | aux 3 at `0x0ffff8` (tag) and `0x100000` (compressed RBF, bit-reversed in every byte; image `0x100000`–`0x8d455c`, 8,209,756 B) | IC331 | the main CPU through SPIBSC1, from `0x40000` up with the FPGA data, only if the FPGA's version differs (static) | the main CPU through the CS2 CPLD | CS1 `+0x7f0`, "3.27" |
| (FPGA data) | aux 3 at `0x03fffc`, "FPGA Data 1.00" (`ICOM2000`, ~692 KB) | IC331 | as above | not traced | not checked |
| CPLD IC301 MachXO | none | its own flash | factory (assumed) | itself | none |
| **IC-705** | | | | | |
| Sub CPU IC901 STM32L051 | aux 1 (896-byte Thumb stub that runs at `0x20000008`, STM32 SRAM) + aux 2 (64 KiB flash image, reset vector in `0x0800xxxx`); E files only; a second copy inside the main domain | its own flash | not traced | itself | "1.20-E00" from SCIF3 |
| FPGA IC521 Cyclone 10 LP | "DSP" domain record at `0x180000`, payload at `0x180008` | IC553 | not traced (the main CPU over RSPI4, inferred) | the main CPU's RSPI4 flash read (passive serial) | via the IF DSP's identity records (inferred) |
| IF DSP IC202 SHARC | the "DSP" domain, a `0x40000`-byte boot record tagged "3.06" | IC553 | as above | the main CPU (slave boot over the RBT bus) | RSPI3 identity record 0, "3.06" |
| DV DSP IC602 C5517 | TI C55x boot tables in the "DSP" domain at `0x000000` and `0x010000` | IC553 | as above | physical handoff not traced | type-0 status bytes 8–11, "1.41" |
| WLAN IC1101 CC3120MOD | the "WLAN" domain (4 MB TI ProgrammingImage) | the module's own 4 MiB flash | the main CPU's updater over RSPI2, the module's own flash port, with the module powered and held in reset (emulator; the bytes not seen) | the module | not traced |
| Bluetooth IC1131 Hosiden HRM1016 (CSR8670) | none found (nor its BLE service UUID) | the module | factory; differs by shipping date (1.12 or 2.01) | the module | on SCIF4, by a vendor control protocol in `FE F1 … FD` frames |
| **IC-7610** | | | | | |
| Display CPU IC6001 RZ/A1H (Sub CPU) | domain 2, 4 MiB decoded slot | IC6211, selected bank | Main CPU autokey, through CS2 mailbox to the display CPU flash writer | reads the selected boot bank | stock write path replayed |
| Display CPU fonts and icons | domain 2, graphics package and two SFNT faces | IC6211 lower or upper bank | same supplied body in either bank | marker at `0x187f0000` selects upper when it matches | [Display flash and resource trace](../../ic7610/firmware.md#display-resource-banks) |
| RF-FPGA IC8901 Arria V GX | domain 3, most likely (autokey, seed `0xcc`, counter `0x40`, then LZSS; `0x7a8690` = 8,029,840 bytes decoded; corrected 24 Nov 2026 from "raw LZSS, no autokey") | IC9651 (wiring confirmed) | the main CPU through IC5001 (inferred) | IC5001, serially from IC9651 at power-up (wiring confirmed) | not traced |
| COMM FPGA IC5001 MachXO2 | none | its own flash | factory (assumed) | itself | |
| Front MCU IC101 RX ("Front CPU") | inside domain 1: a fourth target at flash offset `0x3f0000` (a serial loader and a 64 KiB controller program, `ICOM3864F`, version `3.01-000`, reset vector `0xfffff175`; present in all three releases) | its own flash | the main CPU over the serial link, through the controller updater at `0x2003c578` (invoked `0x2003f574`): loader handshake, loader and program expanded, addressed blocks transferred | itself | not traced |

"Not traced" means that the code path exists but nobody has followed it; "none" means the
container has been accounted for byte by byte and holds no such image.

## IC-7300: everything through the DSP

The IC-7300's three components are all for the DSP side, and none is written by the main CPU.
During an update the main CPU flashes its own image first, then switches the progress dialog
from "Updating MAIN CPU firmware" to "Updating DSP/FPGA firmware" and sends each component
that needs updating to the DSP over SCIF5, in 256-byte pages that the DSP checksums and
echoes. The DSP programs its own flash IC902. A final reload command restarts the DSP if its
program or data changed. The DSP's flash map and the paging commands are in
[dsp-protocol.md](dsp-protocol.md); the session as a whole is in
[../firmware/update-mechanism.md](../firmware/update-mechanism.md).

At boot nothing is copied. The C6745 boots itself from IC902 when the main CPU releases its
reset (P2_6, `DRESD`), and the DSP program then reads the FPGA's tag and streams the bitstream
into the FPGA. The main CPU learns all three versions by asking the DSP (`0xE0` identity
query), and the same three numbers are the three unit versions in the container's header.

The DSP Program changed in 1.12 and 1.13 and has been frozen since; the FPGA changed up to 1.14;
DSP Data has never changed. The internal versions the main CPU checks (3.11, 2.00, 3.16) and the
public ones Icom quotes (1.07, 1.00, 1.13) are both encoded in each image's 8-digit tag; see
[dsp-protocol.md](dsp-protocol.md), "Version tags". Icom's own statements agree with those
change points. Service bulletin ZSM00291 gives the 1.12 set as Main CPU 1.12, DSP Program
1.06, DSP Data 1.00 and FPGA 1.11, and Icom America's 1.41 page gives Main 1.41, DSP Program
1.07, DSP Data 1.00, FPGA 1.13. So the DSP Program moved once (1.06 to 1.07, at 1.13) and
the FPGA from 1.11 to 1.13 by 1.14, as the images show.

The RL78 front MCU has no image in the container and no update path has been found; see
[front-panel.md](front-panel.md).

## IC-9700: four units, three domains

The IC-9700's update file names four units in its header and checks each against what is
installed: front CPU `2.00-000`, sub CPU `2.10-E00` (blank in J files), DV DSP `3.62` and FPGA
`3.27` (E1.50). The results become per-unit "needs update" flags, and the MD5 of a domain is
checked only when a unit it carries is flagged: aux 1+2 for the sub CPU, aux 3 for the DV DSP
or the FPGA. Each domain's descrambling seed is the byte sum of a version string: the main
version for the main domain, the sub-CPU string for aux 1+2, and the FPGA version for aux 3.

```mermaid
flowchart LR
  subgraph dat[".dat"]
    M[main domain<br/>bootstrap + slot]
    A[aux 1 + aux 2]
    B[aux 3 'big']
  end
  M -->|slot +0x3e0000| F[front MCU IC501<br/>over SCIF4 at boot]
  A -->|SCIF3 bootloader| S[sub CPU IC311<br/>STM32F030]
  B -->|IC331 via CPLD| D[DV DSP IC502<br/>C5517]
  B -->|IC331 via CPLD| G[FPGA IC7601<br/>Cyclone V]
```

- **Front CPU.** Its firmware rides inside the main slot, as a 16-byte header at `+0x3e0000`
  (loader and image sizes), a loader stream from `+0x3e0010` and the 32 KiB image from
  `+0x3e4000`. The main CPU installs it at boot from the running slot when the front MCU reports
  a version other than `2.00-000` (`front_cpu_boot_update`, E1.50 `0x2005d658`). The SD updater
  can also send it, from the new slot, but only when the file's front version differs from the
  unit's, which no official file does. The transfer runs through the MCU's bootloader over
  SCIF4: an "enter loader" frame, the magic `ICOM3913F` resent every 3 ticks until the unit
  answers, a handshake that keys a byte scrambler from a fixed code byte, the loader, then the
  image in scrambled 256-byte page frames, each acknowledged with `FB`, ending with a 16-bit sum.
  There is no read command, so the image cannot be read back this way (**confirmed (static)**;
  not run). It is byte-identical in all 31 releases. See [front-panel.md](front-panel.md).
- **Sub CPU.** Aux 1 is a Cortex-M0 flash image whose vector table sits at `0x08000000`, the
  size of the STM32F030C6's 32 KiB flash; aux 2 is a small Thumb stub. Both are identical in
  every E release and absent from every J release, so no official file has ever changed the
  sub CPU. The main CPU programs it over SCIF3 (`sub_cpu_update`, E1.50 `0x2005dca4`), with the
  same bootloader protocol as the front MCU: the magic `ICOM3913S`, the handshake keyed from a
  code byte that the image itself names (a tag at offset `0x1ffc`; `0x1e` in E1.50), aux 2 as
  the RAM loader, then aux 1 in 256-byte page frames and a final sum. The link's GPIO handshake is
  used for every block and the normal SCIF3 interrupts are masked meanwhile. It happens only when
  the sub CPU's version differs, so never between official releases, and there is no read
  command (**confirmed (static)**; not run). The protocol is the main CPU's own, not the STM32's
  factory boot loader, although the sub-CPU sheet also carries BOOT0 and SWD nets.
- **IC331 (aux 3).** About 9 MB decoded, laid out as IC331's contents: the C55x boot image at
  `0` (TI boot signature `0x09AA`), the DV-DSP program at `0x10000`, the "FPGA Data" block at
  `0x3fffc`, and the FPGA's version tag at `0xffff8` followed by the bitstream from `0x100000`
  (the cross-version report says `0x100564`; see [fpga-link.md](fpga-link.md)). The
  main CPU reads IC331 through SPIBSC1 and the CPLD (see [fpga-link.md](fpga-link.md)), and
  writes it during an update: the part below `0x40000` only if the DV DSP's version differs, the
  part from `0x40000` (the FPGA data and bitstream) only if the FPGA's does, each compared per
  64 KiB and checked against the domain's own MD5, with the DV DSP and the FPGA held off the bus
  meanwhile (**confirmed (static)**; not run). Both are single copies. The FPGA and DV-DSP parts changed in step with
  the header's versions across releases (DV DSP 3.03 → 3.62, FPGA 3.08 → 3.27 over E 1.05 to
  1.50). The FPGA image runs `0x100000`–`0x8d455c` (8,209,756 bytes; the `0xFF` from `0x8d436c`
  is its own 495-byte tail, not free space). The region above it (`0x8e0000`–`0xffffff`,
  7,471,104 bytes) is smaller than the image, so it cannot hold a second full copy — and it is not
  free either: the system soft CPU SPI-reads (opcode `0x03`) the top four 64 KiB sectors
  (`0xFC0000`, `0xFD0000`, `0xFE0000`, `0xFF0000`) as four 1,024-byte calibration arrays, each with
  four metadata words at `+0x400`, with an 8-byte identification block at `0x040000` (OpenHamShack
  project, 30 Nov 2026 (inverter-aware netlist decode),
  internal analysis notes; confirmed (static), offsets software-requested), correcting the
  earlier "unknown content" reading. The four arrays are receive gain/AGC-response linearisation
  plus detector/meter calibration, **one per RF path** (`0xFC0000` 2 m direct, `0xFD0000` 70 cm
  direct, `0xFE0000` 23 cm IF routing-bit-clear, `0xFF0000` 23 cm IF routing-bit-set; both receivers
  install all four) (OpenHamShack project, 30 Nov 2026 (static analysis),
  internal analysis notes; per-path assignment high confidence, analogue interpretation
  moderate). The image is not encrypted and Mistral round-trips
  it byte-identically, so it is editable and re-packable, though no radio has been shown to accept
  a modified image (OpenHamShack project, 30 Nov 2026).
  - *The DV DSP's images* are TI C55x boot tables: a second-stage loader at `0` that sets the
    PLL and loads itself at byte address `0xE000`, and the main program at `0x10000` in 25
    sections. Their only strings are the version pair, default D-STAR repeater fields and the
    loader's placeholders; there is no UI text. The program contains two copies of one
    vocoder library (the AMBE codec D-STAR needs), unchanged from 1.02 to 1.50; it carries no
    vendor string and has not been examined, being licensed third-party code. The DSP answers
    the main CPU on **RSPI0** as an SPI slave with `length, opcode, payload, 0xFF` frames, and
    both firmwares agree on the 20 commands each way; see [dsp-protocol.md](dsp-protocol.md).
  - *The FPGA's image* is a compressed RBF stored bit-reversed in every byte, which the
    open-source Mistral project decodes completely. Its memories hold the NCO, FIR and log
    tables and the program of **two** embedded soft CPUs (224 width-one M10K blocks in all: a
    system-domain core of 5×32 bits and a DSP-domain core of 2×32 bits, both now disassembled as
    **Nios II**), and the 3.25 → 3.27 update changed only the system core (136 of the 224 blocks,
    all in that core; the DSP core is byte-identical). That 136-block change is a **12-byte relink
    around one deleted call**, not a rewrite (corrected 30 Nov 2026): 3.27 deletes a 3-instruction
    call in a per-receiver TX/RX state routine and relinks what follows (84dcd99; relink
    internal analysis notes, emulator re-diff icom-emu `main`
    db2a808). See [fpga-link.md](fpga-link.md), "What the bitstreams have in common".

The update path for the sub CPU, the DV DSP and the FPGA has not been exercised in the
emulator: every official file carries the same sub-CPU image, and the emulated flash already
held a matching IC331.

**Public and internal versions.** Icom's release pages quote different numbers from the ones
the firmware checks. The public FPGA and DV DSP versions per release are:

| Release | 1.05 | 1.06 | 1.10, 1.11 | 1.13 | 1.20 | 1.21 | 1.23 | 1.24–1.31 | 1.50 |
|---|---|---|---|---|---|---|---|---|---|
| FPGA | 1.02 | 1.03 | 1.03 | 1.04 | 1.05 | 1.06 | 1.06 | 1.07 | 1.08 |
| DV DSP | 1.01 | 1.02 | 1.02 | 1.03 | 1.04 | 1.05 | 1.06 | 1.06 | 1.10 |

Sub CPU, Front CPU and FPGA Data are 1.00 in every release. Set against the internal versions
in the header, public DV DSP 1.10 is internal 3.62 and public FPGA 1.08 is internal 3.27 at
1.50. The DV DSP itself reports both: its RSPI0 status frame carries "1.10-000" in bytes 0–7,
which the main CPU stores and never checks, and "3.62-000" in bytes 8–15, which it checks
against the header. So for this unit at least the public number is the DSP's own, not a label
Icom adds on the web page (confirmed for E1.50 only). The public 1.00 for the front CPU most likely stands for the `2.00-000` it reports, and
the sub CPU's 1.00 for `2.10-E00` (inferred). Either way, "1.00 throughout" agrees with the byte-identical sub-CPU and
front-CPU images. The internal series that one cross-version note calls "sub CPU 3.03 → 3.13"
is the DV DSP's. The full per-release table belongs on a version-history page.

## IC-705: one flash for three chips

The IC-705's header carries seven version fields (`4.52-E00`, `1.00-000`, `1.20-E00`, `1.41`,
`3.06`, `3.00`, `3.00` in E1.40). The fifth to seventh are the IF DSP/FPGA identity records 0,
2 and 1, stored in that order. The third is the sub CPU's, the fourth the DV DSP's. The first
equals the main image's internal version (`AVSX4075 V4.52-E00`), and rises with every release;
the second is always `1.00-000`, and is the tag in the last 16 bytes of the constant region that
holds the fonts (`SX4075 V1.00-000`), which have never changed. So all seven are identified, and
only the third to seventh are checked at boot. The boot check compares the
replies of the sub CPU (SCIF3), the IF DSP (RSPI3) and the DV DSP (RSPI0) with these, and a
blank or wrong reply brings up "DSP/FPGA firmware is wrong version" or "sub CPU not operating
normally".

- **Sub CPU.** Aux 1 (896 bytes, Thumb, linked to run at `0x20000008` in the STM32's SRAM) and
  aux 2 (64 KiB, the STM32L051R8's full flash, Cortex-M vectors) are the IC-9700's arrangement
  with the two parts in the opposite order. A second copy of both sits inside the main domain,
  which suggests that the main CPU feeds the sub CPU from its own flash rather than from the SD
  card. The sub-CPU sheet has BOOT0, SWDIO/SWCLK and a SUBTXD/SUBRXD UART. J files carry no
  sub-CPU image. The delivery has not been traced.
- **The "DSP" domain (2 MiB)** is the whole of IC553, and is now mapped:

  | Offset | Content | Confidence |
  |---|---|---|
  | `0x000000` | C55x boot table: the DV DSP's boot | confirmed (it changes exactly when the header's DV-DSP field does); "DV DSP" inferred from that |
  | `0x010000` | C55x boot table: the DV-DSP program | as above |
  | `0x040000` | IF-DSP (SHARC) program, identity record 0 ("3.06" in 1.40), streamed from `0x040008` | confirmed |
  | `0x080000` | tagged payload, possibly Icom's "DSP Data" | content confirmed, role inferred |
  | `0x180000` | FPGA configuration record, read at `0x180008` for `0x7fff8` bytes | confirmed |

  [Complete IC553 intervals and stock E1.40 caller evidence](../../ic705/firmware-architecture.md#ic553-boot-records-and-the-fpga-source-address).

  That is why the domain changes both when Icom's "DSP Program" version changes and when the "DV
  DSP" version changes (BI1BIF's comparison of the J releases), and it fits the service manual's
  RBT_*_DV boot nets from the FPGA to the DV DSP. How the C5517 loads its tables is not traced.
- **WLAN.** A TI CC3120 "ProgrammingImage" package (its internal paths name it), 4 MB decoded.
  It changed once, at 1.20 (service pack 3.11.1.0 → 3.17.0.4). The CC3120 sits on RSPI1 for
  its SimpleLink host interface, but the update does not use that: the updater, the only user of
  RSPI2, powers the module (P2_0), holds it in reset (P2_4) and drives the module's flash port
  over RSPI2, under the screen "Updating WLAN firmware." (emulated E1.12 to E1.40 update; with
  the same service pack the step appears skipped). Nothing is modelled behind RSPI2, so what is
  sent, and whether it is the package's flash-filesystem files, is not known (IC-705 session test
  results, 22 Nov 2026, claim 12).
- **Bluetooth.** No image. The module, IC1131, is a Hosiden HRM1016 on SCIF4, and it runs the
  Bluetooth stack itself: the main CPU only powers it, resets it and sends it control frames
  (IC-705 session test results, 22 Nov 2026, claim 1). Icom's 1.40
  notes give its firmware as "1.12 or 2.01" depending on when the radio was shipped, where
  every earlier note says 1.12. A version that depends on the shipping date, not the release,
  means the firmware lives in the module and no update file changes it; the change at 2.01 may
  even be a different module revision. The same notes give the other public versions for
  1.40: Sub CPU 1.01, DSP Program 1.12, DSP Data 1.00, FPGA 1.01, DV DSP 1.11, GPS 13196 (the
  GPS module's own firmware, also not in the file) and WLAN 2.0.0.0_2.2.0.7_3.17.0.4.

SQ6EMM's modified IC-705 files change only the main image and the bootstrap, and pass every
other domain through untouched. The same is true of his IC-9700 files.

## IC-7610: two CPUs, two FPGAs, three domains

The IC-7610's header carries four unit versions (`3.01-000`, `3.91-000`, `2.00`, `3.38` in
v1.45). One is now tied: `3.91-000` is the display CPU's, whose image calls itself `SX3864 V3.91`.
The other three are not. The three domains are:

| Domain | Codec | Contents | Target |
|---|---|---|---|
| 1 | autokey + LZSS | the main CPU's bootstrap and slot image | the main CPU's boot flash IC4201 (confirmed) |
| 2 | autokey (a different initial byte) + LZSS | the display CPU's ARM image (VDC5, EGL/OpenVG, FreeType, libpng, 800 × 480), with a fallback fonts/icons/logo package appended in the same slot (corrected 24 Nov 2026) | the display CPU's flash IC6211 (inferred) |
| 3 | autokey (seed `0xcc`, counter `0x40`) then LZSS — corrected 24 Nov 2026 from "raw LZSS, no autokey"; `0x7a8690` = 8,029,840 bytes decoded | high-entropy data with no ARM vectors or strings: FPGA/DDC data | most likely the Arria V's image in IC9651 (plausible) |

The updater's code has two kinds of worker besides the main flash writer: a page loop that
streams staged bytes undecoded to CS2 `0x08001bc0` in `0x400`-byte pages with a GPIO strobe,
and an LZSS-per-64 KiB worker followed by compare-then-program. The 7610 branch's updater note
gives the page loop to domain 2 and the LZSS worker to domain 3; Advance 54 says that pairing is
off by one, and nobody has re-traced it. `0x08001bc0` lies inside the dual-port RAM through which
the two CPUs talk, which leaves room for a third reading: the page loop hands the still-coded
domain 2 to the display CPU, which decodes it and writes its own flash, as the IC-7300's DSP
writes its own. All three are open (see [../../ic7610/firmware.md](../../ic7610/firmware.md)).

**What the update carries for the display resources (corrected 24 Nov 2026).** An earlier version
of this section said the display CPU reads its menu typeface and icons from an area of IC6211 that
is in no update file, programmed at the factory and, like the alignment EEPROM, restored by
nothing. An independent static analysis, 24 Nov 2026 verification, folded as the 7610
session's Advance 66 (icom-emu `feature/7610-fw` `8c1689d`), overturns that: re-running the display
CPU's own resource loader recovered a **fallback** graphics package (OEM logo, menu tiles; prefix
`0x18010000`, resource stream `0x180f4648`, 4,770,804 B, sha `4dfac9d1…`) and two fallback faces
(`0x18320004`/`0x18370004`) appended in the **domain-2 slot** of the update. The old negative was
an extraction artifact — the decoder read only the display image and missed the package in the
same slot. So the update carries a recoverable fallback set and, unlike the alignment EEPROM, the
display resources are **not** restored by nothing: no chip dump is needed for a working set. The stock updater writes those same assets to the lower or upper addresses based on
the saved marker. [Display flash and resource trace](../../ic7610/firmware.md#display-resource-banks)

The COMM FPGA (MachXO2) configures itself from its own internal flash, and no image for it has
been found.

**Icom's four units.** Icom name the IC-7610's programmable units Main CPU, Sub CPU, Front CPU
and FPGA, and the Advanced Manual says the updater writes all four. All four now have an image.
Domains 1, 2 and 3 are the main CPU, the display (Sub) CPU and the FPGA; the fourth, the Front
CPU, is a separate programmable target inside domain 1 at flash offset `0x3f0000` — a serial loader and
a 64 KiB controller program carrying `ICOM3864F`, version `3.01-000` and reset vector
`0xfffff175`, present in all three releases, reprogrammed over the serial link by the updater at
`0x2003c578` (invoked `0x2003f574`). That a fourth target ships is confirmed (static); its
RX-family identity is inferred (an independent static analysis, 24 Nov 2026). Icom's
service manual labels IC6001 "SUB CPU" and IC101 "FRONT CPU", and this page follows Icom; that is
agreed with the 7610 session, Advance 63 (`275d714`), and only its verbal update of 24 Nov used
"Front CPU" for the display CPU. The header's four unit versions map onto these four units:
`3.91-000` is the display CPU's (its image calls itself `SX3864 V3.91`) and `3.01-000` is the
front CPU's controller-program version; the other two (`2.00`, `3.38`) are not individually tied
(**inferred**). Icom's release pages show how rarely the smaller units change: the Sub CPU went
from 1.01 to 1.07 over thirteen releases, the Front CPU changed once (1.00 to 1.01, at 1.06), and
the FPGA from 1.02 to 1.12; the front-CPU package being byte-identical in all three held releases
fits 1.01 throughout since 1.06. The full release table belongs on a version-history page.

## Disagreements and open points

- **IC-7300 component names.** `notes/container-format.md` and the extraction tool's early
  file names (`front_cpu.bin`, `dsp_program.bin`, `dsp_data.bin`) are shifted by one. The
  components are DSP Program, DSP Data and FPGA, in that order. The "front CPU" reading was
  retracted: the component is C674x code, far larger than the RL78's 32 KB, and goes over SCIF5,
  not to the panel.
- **What DSP Data is.** `notes/multi-cpu-images.md` calls it "real, executable C674x object
  code"; `notes/dsp-protocol.md` found that reading came from mis-aligned disassembly and decodes
  it as a directory of IMA-ADPCM announcer clips. The later note is followed here, and
  [../firmware/container-format.md](../firmware/container-format.md) now follows it too.
- **The IC-7300 header's middle version `2.00`.** container-format.md used to say what it names
  was not known. It is the internal version of DSP Data, whose tag is `20001000`.
- **IC-9700 front-CPU image.** Earlier versions of
  [../firmware/update-mechanism.md](../firmware/update-mechanism.md) and container-format.md
  ("further data blobs … at fixed slot offsets") predate the cross-version report, which
  identifies the `+0x3e0000`/`+0x3e4000` streams as the front CPU's firmware from their strings
  (`ICOM3913F`, `2.00-000`) and their size. Both pages now follow it. The attribution was
  **inferred** until the firmware study tied the SCIF4 update routine to the header at
  `+0x3e0000` (confirmed, static; 24 Nov 2026).
- **IC-9700 sub-CPU and IC331 writes "not traced" (superseded 24 Nov 2026).** Earlier versions of
  this page said how the main CPU programs the sub CPU had not been traced, suggesting the STM32's
  own boot loader by the shape of aux 1 and aux 2, and that the main CPU writing IC331 was
  inferred. The firmware study reads both paths from the code (icom-emu
  `machines/ic9700/notes/firmware/11-storage-update.md` §4, §6): a bootloader protocol of Icom's
  own over SCIF3, and compare-before-write to IC331 split at `0x40000`. Neither has been run.
  See [../../ic9700/firmware.md](../../ic9700/firmware.md).
- **IC-9700 unit names: sub CPU and DV DSP.** The early IC-9700 notes and the emulator's model
  files called the RSPI0 unit the "sub CPU" (after the STM32F030 in the parts list) and the
  SCIF3 unit something else. The firmware settles it: a wrong version from the RSPI0 unit
  brings up Icom's own "DV DSP firmware version is different" dialog, and a wrong region string
  from the SCIF3 unit "sub CPU firmware version is different". This page uses Icom's names: sub
  CPU on SCIF3, DV DSP on RSPI0. The emulator's model of the RSPI0 unit is now named for the DV
  DSP and answers its link from the protocol rather than replaying a script.
- **IC-9700 aux 2.** The DMR desk study calls it "probably the front CPU or a loader"; the
  cross-version report pairs it with aux 1 as the sub CPU's RAM stub. The IC-705's identical
  pair (RAM stub plus STM32 flash image) supports the second reading.
- **IC-9700 big-domain map.** container-format.md (from the early bring-up note) named
  `0x3fffc` "FPGA data" and `0xffff8` "FPGA program"; the later decode puts the FPGA's tag at
  `0xffff8` with the bitstream from `0x100564`, and the `ICOM2000` table at `0x3fffc`. They agree
  once read this way.
- **IC-705 DSP domain.** The DSP domain carries the DV DSP's two C55x tables and the
  SHARC and FPGA records. The stock E1.40 configuration callers establish flash READs at
  `0x040008` for the SHARC and `0x180008` for the FPGA. The earlier attribution of the FPGA
  to `0x080000` came from grouping the version stamps. The consumer of that separately
  tagged region remains open. [E1.40 read evidence](../../ic705/firmware-architecture.md#ic553-boot-records-and-the-fpga-source-address).
- **IC-705 flash beyond `0x600000`.** SQ6EMM's note puts copies of other images there. The
  stock updater, run in the emulator, writes only slot B, the marker and (when it differs) the
  constant region there, so no update puts another processor's image in the main flash (IC-705
  session test results, 22 Nov 2026, claims 7 and 8; see
  [../firmware/container-format.md](../firmware/container-format.md)). A real radio's dump is
  still lacking.
- **IC-7610 domain 2's target (superseded 24 Nov 2026, Advance 54).** Earlier versions of this
  page said domain 2 is the Arria V's bitstream, raw and uncoded, by elimination from the parts
  list, and that domain 3 was the best candidate for the display CPU's image by size. Domain 2
  decodes with the autokey into the display CPU's ARM image, which boots in the emulator; domain
  3 holds no ARM code. The FPGA's image is now most likely domain 3. What stands: IC5001 loads
  the FPGA from IC9651 at power-up, so whatever carries the FPGA's image goes into IC9651
  through IC5001 (wiring confirmed; the write path inferred; see [fpga-link.md](fpga-link.md)).
- **IC-7610 "two CPUs share only IC5001 and the SDRAM".** Earlier versions said this as a
  reason the main CPU might not reach IC6211. The CPUs do share IC5001, and through it a
  dual-port RAM at CS2 `0x08000000` (Advance 60), which is the most likely route.
- **J files.** Both the IC-9700 and the IC-705 omit the sub-CPU image from Japanese files. Why
  is not known; J radios still check the sub CPU's version (expecting the `J00` string).
- **IC-7610: four targets or three domains (resolved 24 Nov 2026).** Icom's Advanced Manual says
  the updater writes the main CPU, sub CPU, front CPU and FPGA. Earlier versions of this page found
  only three domains and no place for the front CPU, and said the display unit's MCU "has no known
  image". An independent static analysis, 24 Nov 2026, found the front-CPU image as a
  fourth programmable target inside domain 1 at flash offset `0x3f0000` (loader + 64 KiB controller
  program, `ICOM3864F`, `3.01-000`), reprogrammed by the updater at `0x2003c578`. The container
  reading is now complete: three domains plus the in-domain-1 front-CPU target match Icom's four
  units. That a fourth target ships is confirmed (static); its RX-family identity is inferred.
- **IC-9700 soft CPU: one or two (corrected 30 Nov 2026).** This page and
  [fpga-link.md](fpga-link.md) described the FPGA's 224 width-one M10K blocks as one soft
  processor's memory. Two independent structural traces — the OpenHamShack project (30 Nov 2026,
  internal analysis notes) and the 9700 Emulator session against the 3.27 bitstream (icom-emu
  `main` f9af9de) — resolve them as **two** soft CPUs: a system-clock-domain core of 5×32 bits
  (160 blocks) and a DSP-clock-domain core of 2×32 bits (64 blocks), 7×32 in all. The 3.25→3.27
  update changed 136 of the 224 blocks, all in the system core (the DSP core byte-identical) — a
  12-byte relink around one deleted call, not a rewrite (see the dedicated correction below). The
  organisation is understood, and both cores have since been **disassembled as Nios II** (confirmed:
  OpenHamShack's exact `ret`/`nop` reassembly, and the
  Emulator session's `nios2-elf-objdump` disassembly, icom-emu `main` 4342f78). A later check
  corrected an earlier "shared 13-bit port-B address, port A split 160/64" reading: an independent review, 30 Nov 2026 (via OpenHamShack), and the 9700 Emulator session (icom-emu `main`
  3523643, retracting its own earlier claim), find port B unrouted on all 224 blocks, each a
  writable 32-bit RAM lane (12 ADDRA, DATAAIN.0/WREN write, DATAAOUT.0 read) written only by its own
  CPU's bus (no ARM, IC331 or cross-CPU port); grouped by write-enable they form seven initialised
  banks of 32 (system code 0/1/2 + data 3/4, DSP code 0 + data 2) within 8 system + 4 DSP read
  banks — two writable RAMs, 5×32 + 2×32 (for example `M10K.025.072`), with `DATAAIN.4` very likely
  address bit 12 in width-1 mode (8,192 positions, inferred). Whether the lanes are written at run
  time is unproven, and the per-bit bank-mux order remains open. The two
  cores' byte bases are now pinned (system sets 0–4 at `0x01000000`–`0x01027fff`, set 3 holding the
  `.data` load image and set 4 `.bss`; DSP core reset `0x00120000`, exception `0x00120020`, startup
  `0x00120244`, `gp 0x0013018c`, `sp 0x0013ffd0`), which resolves the loaded `.data` placement, and
  the ARM-side CS1 window is mapped (mailbox X `+0x400`–`+0x7FF` = the system core's `0x81xx` view,
  mailbox R2 `+0x800`–`+0xFFF`, and `+0x000`–`+0x3FF` ARM scratch RAM; OpenHamShack project, 30 Nov
  2026 (inverter-aware netlist decode),
  `+0x000` owner internal analysis notes; see
  [../../ic9700/firmware.md](../../ic9700/firmware.md)). See [fpga-link.md](fpga-link.md).
- **IC-9700 FPGA 3.25 → 3.27: a relink, not a rewrite (corrected 30 Nov 2026).** This page (above)
  said the 3.25→3.27 step rewrote the system core's program pervasively. That misread a 12-byte
  shift: 3.27 deletes one 3-instruction call (3.25 `0x010081dc`–`0x010081e7`, to helper
  `0x01007ca8` with argument 3) inside the per-receiver TX/RX state-transition routine `0x01007e24`
  (off the `+0x738` poller), and the rest shifts down 12 bytes and relinks (1,019 call/jump
  relocations, 510 address constructions, 141 pointers, zero unexplained). The DSP core is
  byte-identical; the deleted call pulsed a receiver-processing control bit (reset-like,
  **inferred**) (OpenHamShack project, 30 Nov 2026 (static analysis),
  internal analysis notes, and the 9700 Emulator session's
  re-diff, icom-emu `main` db2a808; **confirmed (disassembly, two independent diffs)**).

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| IC-7300 component identities and order | icom-emu `notes/multi-cpu-images.md:13-69` | confirmed (version correlation) |
| IC-7300 components go to the DSP over SCIF5; DSP flashes IC902 | `notes/multi-cpu-images.md:78-106`; `notes/firmware-update.md:38-62`, `:118-132` | confirmed (static + Icom's dialogs) |
| IC-7300 DSP flash map; FPGA streamed by the DSP | icom-emu `notes/dsp-protocol.md:174-201` | confirmed (static) |
| IC-7300 DSP Data = announcer ADPCM | `notes/dsp-protocol.md:460-483` | confirmed |
| IC-7300 public component versions at 1.12 | Icom, Service Bulletin ZSM00291, 14 April 2016 | confirmed |
| IC-7300 public component versions at 1.41 | Icom America IC-7300 1.41 firmware page (3339) | confirmed (official web page; copy not held) |
| IC-7300 change points of the three components | icom-emu `machines/ic7300/notes/firmware-versions-diff.md:13-38` | confirmed |
| IC-7300 no front-panel image | `notes/front-panel-firmware.md:31-88` | confirmed (negative, not exhaustive) |
| IC-9700 unit versions, check flags, conditional MD5, seeds | icom-emu `machines/ic9700/notes/firmware-versions-diff.md:40-48`, `:290-311` | confirmed (disassembly); flags' J case inferred |
| IC-9700 part contents, front-CPU streams, identity across releases | `machines/ic9700/notes/firmware-versions-diff.md:50-100`; front-CPU identity from the version check and update path, `machines/ic9700/notes/bring-up.md:131-138` | confirmed (decode, sha256); "front CPU" from strings and code (the diff note alone marks it inferred) |
| IC-9700 C55x boot signature, DV-DSP and FPGA tags, "FPGA Data" | internal reverse-engineering notes | confirmed (decode); purposes inferred |
| IC-9700 front-CPU update over SCIF4 | icom-emu `machines/ic9700/notes/bring-up.md:121-144` | confirmed (static) |
| IC-9700 unit bootloader (both units), aux 2 then aux 1, IC331 split at `0x40000`, no read-back | icom-emu `machines/ic9700/notes/firmware/11-storage-update.md` §4, §6 (study `97d124a`) | confirmed (static); not run |
| IC-9700 FPGA loaded from IC331 via the CPLD | `machines/ic9700/notes/bring-up.md:81-96`; IC-9700 session handover, 22 Nov 2026, §1 | confirmed |
| IC-9700 unit naming | IC-9700 session handover, 22 Nov 2026, §5; icom-emu `machines/ic9700/notes/bring-up.md:378-388` (gate 24, the "DV DSP firmware version is different" dialog) | confirmed (firmware dialog) |
| IC-9700 DV DSP answers on RSPI0; status bytes 0–7 "1.10-000", 8–15 the checked version | icom-emu `machines/ic9700/notes/bring-up.md:389-411` (gate 25, commit dcb27c2) | confirmed (both firmwares + emulator) |
| IC-9700 DV-DSP images are C55x boot tables; loader size, 25 sections; vocoder library unchanged 1.02–1.50 | icom-emu `machines/ic9700/notes/dsp-fpga-images.md:7-30` | confirmed (parsed); vocoder identity inferred |
| IC-9700 FPGA image: bit-reversed compressed RBF from `0x100000`, decoded by Mistral; a soft CPU (refined to two Nios II cores, 30 Nov 2026 — below); 3.25 → 3.27 system-core only, a relink around one deleted call (below) | icom-emu `machines/ic9700/notes/dsp-fpga-images.md:32-58` (commits 2cdc6f6, 74c29b1); Nios II disassembly 30 Nov 2026 (below) | confirmed (decode, block comparison); soft-CPU type now confirmed Nios II (below) |
| IC-9700 FPGA has two Nios II soft CPUs (system-domain 5×32 + DSP-domain 2×32 initialised width-one blocks, of 8 system + 4 DSP read banks), not one; each RAM set written only by its own CPU's bus; 3.25→3.27 changes the system core only (DSP core byte-identical) — a 12-byte relink around one deleted call (3.25 `0x010081dc`–`0x010081e7`, to `0x01007ca8` arg 3, in TX/RX routine `0x01007e24`), not a rewrite; deleted call pulsed a receiver-processing control bit (reset-like, inferred) | OpenHamShack project, 30 Nov 2026, and the 9700 Emulator session (icom-emu `main` f9af9de; disassembly `main` 4342f78; relink re-diff `main` db2a808) | split and Nios II ISA confirmed (structural + disassembly); relink confirmed (disassembly, two independent diffs); run-time write open; control-bit meaning inferred |
| IC-9700 IC331 FPGA image `0x100000`–`0x8d455c` (8,209,756 B), `0xFF` tail its own; space above (7,471,104 B) too small for a second copy; not encrypted; Mistral round trip byte-identical; top four 64 KiB sectors (`0xFC0000`–`0xFFFFFF`) hold four 1,024-byte calibration arrays (not free), one per RF path (`0xFC0000` 2 m, `0xFD0000` 70 cm, `0xFE0000`/`0xFF0000` 23 cm IF routing-bit clear/set), 8-byte id block at `0x040000` | OpenHamShack project, 30 Nov 2026; calibration internal analysis notes; per-path internal analysis notes | confirmed (bytes/static); no radio tested with a modified image; calibration offsets software-requested; per-path assignment high confidence, analogue interpretation moderate |
| IC-9700 sub-CPU sheet nets (BOOT0, SWD) | IC-9700 Service Manual, March 2019, PDF page 75 | confirmed |
| IC-705 header fields, version order, boot check | IC-705 session handover, 22 Nov 2026, §2; icom-emu `machines/ic705/notes/bring-up.md:114-131` | confirmed |
| IC-705 aux 1/aux 2 load addresses, embedded copy | SQ6EMM, ic705-ic9700-ic905-bring-your-own-firmware, `IC705_DAT_FORMAT.md` (Main structure) | confirmed (SQ6EMM) |
| IC-705 J files without sub-CPU image | IC-705 session handover, 22 Nov 2026, §2; BI1BIF `docs/FIRMWARE_COMPONENTS.md` (header fields) | confirmed |
| IC-705 DSP domain = IC553; FPGA and IF-DSP loads | `machines/ic705/notes/bring-up.md:140-147`, `:186-193`; `machines/ic705/notes/sq6emm.md:84-90` | confirmed (loads) |
| IC-705 DSP domain records and header fields 0 and 1 | icom-emu `machines/ic705/notes/firmware-versions-diff.md` §1 (24 releases). [Stock E1.40 IC553 records and load calls](../../ic705/firmware-architecture.md#ic553-boot-records-and-the-fpga-source-address) | confirmed for the FPGA/SHARC reads, C55x record shapes and field strings. "DSP Data" inferred |
| IC-705 DSP domain tracks DSP Program and DV DSP versions | BI1BIF `docs/FIRMWARE_COMPONENTS.md` (nine-release comparison) | confirmed (BI1BIF) |
| IC-705 RBT_*_DV, sub-CPU BOOT0/SWD/SUBTXD nets | IC-705 Service Manual, May 2021 addendum, PDF pages 43, 44, 46 | confirmed |
| IC-705 WLAN package and its single change | BI1BIF `docs/FIRMWARE_COMPONENTS.md`; IC-705 session handover, 22 Nov 2026, §2 | confirmed |
| SQ6EMM's files change only main and bootstrap | internal reverse-engineering notes; SQ6EMM `IC705_FLASH_LAYOUT.md` (beyond `0x600000`) | confirmed |
| IC-7610 workers and their codecs | icom-emu feature/7610-fw `notes/ic7610-updater.md:18-56` | confirmed (static); their pairing with domains disputed (Advance 54) |
| IC-7610 parts: IC8901, IC5001, IC6001, IC6211, IC9651 | IC-7610 Service Manual, parts list, MAIN unit (PDF page 19) | confirmed |
| IC-7610 Arria V configured by IC5001 from IC9651 (MSEL 1-0-0-0-1, nCE grounded, IC9651 only on `RFL_*`) | IC-7610 Service Manual, MAIN 9/11 (PDF page 92), MAIN 11/11 (PDF page 94); [fpga-link.md](fpga-link.md) | confirmed (wiring); passive serial inferred |
| IC-7610 domain 3 = display CPU's image | size only | superseded (Advance 54) |
| IC-7610 domain 2 = the display CPU's ARM image; `SX3864 V3.91`; domain 3 non-ARM | icom-emu branch feature/7610-fw at fdc56d4, `notes/ic7610-emulation.md:2513-2533` (Advance 54); boots, Advances 55–60 | confirmed (static and emulator) |
| IC-7610 updater worker pairing off by one | same, `:2541-2548` | unknown (asserted, not re-traced) |
| IC-7610 CPUs linked by a dual-port RAM on CS2 | same, `:3017-3038` (Advance 60) | confirmed (emulator) |
| IC-7610 a fallback fonts/icons/logo package is carried in the domain-2 slot (`0x18010000`/`0x180f4648`, 4,770,804 B, sha `4dfac9d1…`; faces `0x18320004`/`0x18370004`); no chip dump needed — supersedes "in no update" (Advances 56–58); identity `SX3864 V1.00-000` | an independent static analysis, 24 Nov 2026 verification, folded as the 7610 session's Advance 66 (icom-emu `feature/7610-fw` `8c1689d`) | confirmed (static, independent analysis); bank-selection policy confirmed by the display updater replay |
| IC-7610 upper display resource bank receives the same domain-2 body as the lower bank | [Display flash and resource trace](../../ic7610/firmware.md#display-resource-banks) | confirmed (stock instructions and synthetic flash replay) |
| IC-7610 domain 3 codec: autokey (seed `0xcc`, counter `0x40`) then LZSS, `0x7a8690` = 8,029,840 B; supersedes "raw LZSS, no autokey" | same verification | confirmed (static, independent analysis) |
| IC-7610 display CPU = Sub CPU, agreed | icom-emu branch feature/7610-fw at 275d714, `notes/ic7610-emulation.md:3245-3254` (Advance 63); service manual MAIN 5/11, 7/11, 11/11 (PDF pages 88, 90, 94) | inferred; the naming inferred from Icom's documents and agreed by the session |
| IC-7610 IC6001 "SUB CPU", IC101 "FRONT CPU" | IC-7610 Service Manual S-15418XZ-C1, MAIN unit inside view (PDF page 7), block diagram (PDF pages 77, 78) | confirmed (Icom's labels) |
| IC-7610 updater writes main CPU, sub CPU, front CPU and FPGA | Icom, *IC-7610 Advanced Manual* A7380-2EX-6a, §13, p. 100 | confirmed |
| IC-7610 front-CPU image: fourth target in domain 1 at flash offset `0x3f0000` (loader + 64 KiB controller, `ICOM3864F`, `3.01-000`, reset vector `0xfffff175`); updater `0x2003c578` (invoked `0x2003f574`) | an independent static analysis, 24 Nov 2026 (B10); consistent with Advance 63 | confirmed (static) that it ships and is an updatable target; RX-family identity inferred |
| IC-7610 unit names Main/Sub/Front CPU, FPGA; sub CPU draws the scope | Icom, *IC-7610 Technical Report* Vol. 2 (2018), Fig. 01-06; Vol. 3 (2018), Fig. 02-04, p. 6 | confirmed (names); the drawing confirmed (emulator, Advance 59) |
| IC-7610 public unit versions per release (Sub 1.01–1.07, Front 1.00–1.01, FPGA 1.02–1.12) | Icom Japan IC-7610 firmware release pages and old-version list | confirmed (official web pages; copies not held) |
| IC-9700 public FPGA and DV DSP versions per release; others 1.00 | Icom America IC-9700 firmware pages (2400–2406, 2650, 2709, 3251, 3338, 4407) | confirmed (official web pages; copies not held) |
| IC-705 1.40 public versions; Bluetooth 1.12 or 2.01 by shipping date | Icom Japan IC-705 E1.40 release page (4422), text saved with the firmware | confirmed |
| IC1131 = Hosiden HRM1016, on SCIF4 | IC-705 Service Manual, May 2021 addendum (PDF pages 45, 47) | confirmed |
| Bluetooth stack in the module, vendor control frames on SCIF4 | IC-705 session test results, 22 Nov 2026, claim 1 | confirmed (static and emulator) |
| WLAN update over RSPI2 with the module held in reset | IC-705 session test results, 22 Nov 2026, claim 12 | confirmed (static and emulator); the bytes not seen |

Credits: the IC-7300 component work is jeskko's (icom-emu `notes/`, MIT). The generation-2
container and the IC-705 layout are SQ6EMM's (MIT). BI1BIF's release comparison placed the
IC-705's DSP and WLAN domains. The IC-9700, IC-705 and IC-7610 tracing is the Emulator
sessions'. Chip references and nets are from Icom's service manuals, cited by page.
