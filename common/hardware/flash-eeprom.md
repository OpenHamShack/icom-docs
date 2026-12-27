# Flash and EEPROM parts

Every radio here keeps its firmware in serial NOR flash and its settings and calibration in
I²C EEPROM, and every one has more than one of each. The main CPU's boot flash holds the
bootstrap and the two firmware slots. Other flashes belong to the DSP, the FPGA, the display
CPU or a radio module, and the main CPU may or may not be able to reach them. The EEPROMs hold
the user's settings and the factory alignment, which no firmware file can restore. Getting the
parts right matters for backup and recovery: which chip to read, what size of dump to expect,
which programmer setting to use, and which chips an Icom update rewrites. Getting the units
right matters too. Part numbers and datasheets give sizes in **megabits**, and dumps and the
firmware's address maps are in **bytes**. Several notes have mixed the two (an "EN25Q64,
64 MB" that is 8 MiB). This page gives both, every time.

See also: [../firmware/memory-map.md](../firmware/memory-map.md) (flash slot maps),
[../firmware/boot-chain.md](../firmware/boot-chain.md),
[../firmware/update-mechanism.md](../firmware/update-mechanism.md),
[peripheral-map.md](peripheral-map.md), [debug-access.md](debug-access.md).

## Serial NOR flash

| Radio | Ref | Part | Size | Bus | Holds | Confidence |
|---|---|---|---|---|---|---|
| IC-7300 | IC391 | EN25Q64-104HIP | 64 Mbit = 8 MiB | main CPU SPIBSC0 (SFLCK/SFLSS/SFLD0–3 on P9_2–P9_7), XIP `0x18000000` | bootstrap, slots A and B, slot marker, fonts and splash masks inside each slot | confirmed |
| IC-7300 | IC902 | EN25QH32A-104HIP | 32 Mbit = 4 MiB | the IF-DSP IC901's own SPI0 boot port (its pins double as the DSP's BOOT straps) | DSP Program at `0x000000`, a CPU-writable store at `0x028000`, DSP Data (the voice announcer's ADPCM clips) at `0x050000`, the FPGA tag and bitstream from `0x100000`; the DSP self-boots from it and configures the FPGA from it | confirmed (wiring; map and FPGA load from the DSP's code) |
| IC-9700 | IC181 | S25FL127SABMFI100 | 128 Mbit = 16 MiB | main CPU SPIBSC0, XIP `0x18000000`; JEDEC `01 20 18` | bootstrap, slots A (`0x010000`) and B (`0x800000`), marker at `0xff0000` | confirmed |
| IC-9700 | IC331 | S25FL127SABMFI100 | 128 Mbit = 16 MiB | main CPU SPIBSC1, window `0x1c000000` | DV-DSP boot image at `0`, DV-DSP program at `0x10000`, "FPGA Data" block at `0x3fffc`, FPGA tag at `0xffff8` and the bitstream region from `0x100000`, whose first `0x564` bytes are a preamble (mostly `0xff`), so the data proper starts at `0x100564` (the `.dat`'s big domain) | access confirmed; layout confirmed by decode of the `.dat`, not of the chip |
| IC-705 | IC704 | IS25LP128F | 128 Mbit = 16 MiB | main CPU SPIBSC0, XIP; JEDEC `9d 60 18`; 4 KiB sectors | bootstrap, slot A, slot B at `0x600000`, marker at `0xbf0000`, the constant region (fonts) at `0xc00000`–`0xfbffff`, the opening picture at `0xfc0000`. The updater sets the status register to `0x42` (quad enable, no block protection) before erasing; the bootstrap sets `0x40` | confirmed (code and an emulated update); slot B on a real radio inferred |
| IC-705 | IC553 | IS25LP016D | 16 Mbit = 2 MiB | main CPU RSPI4, shared with the FPGA's passive-serial pins | the DAT's DSP domain. DV-DSP boot tables at `0x0` and `0x10000`, IF-DSP at `0x040000`, tagged data at `0x080000`, FPGA configuration at `0x180000`. [Load addresses and record details](../../ic705/firmware-architecture.md#ic553-boot-records-and-the-fpga-source-address) | confirmed |
| IC-705 | inside IC1101 | CC3120MOD's own flash | 4 MiB | the WLAN module | WLAN service pack (the `.dat`'s `wlan` part) | confirmed |
| IC-7610 | IC4201 | EN25QH64A-104HIP | 64 Mbit = 8 MiB | main CPU SPIBSC0 (RZM_SFL*) | bootstrap, slots, marker at `0x7f0000` | confirmed |
| IC-7610 | IC6211 | EN25QH64A-104HIP | 8 MiB | display CPU SPIBSC0 (RZD_SFL*), XIP `0x18000000` | shared bootstrap, two display firmware and resource banks, selector at `0x7f0000` | official domain-2 body written into the selected bank. [Display flash and resource trace](../../ic7610/firmware.md#display-resource-banks) |
| IC-7610 | IC9651 | S25FL127SABMFI100 | 128 Mbit = 16 MiB | the COMM FPGA IC5001's `RFL_*` flash nets, beside the RF-FPGA | the RF-FPGA IC8901's (Arria V GX) configuration: IC5001 loads the FPGA serially from it at power-up; most likely the `.dat`'s domain 3 (FPGA/DDC data) | wiring confirmed (configuration flash); contents inferred |

Not flash, but often mistaken for it: the IC-7300's IC1401 23LC1024 is a 1 Mbit (128 KiB)
**SPI SRAM** next to the FPGA, scratch memory with no firmware in it.

### Who writes each flash

| Flash | Written by | Notes |
|---|---|---|
| Boot flash, all four | the main CPU's SD-card updater (inactive slot + marker) | the 64 KiB bootstrap is single-copy; it has not changed across any release held (since v1.12 on the IC-7300) |
| IC-7300 IC902 | the IF-DSP itself, on commands from the main CPU over SCIF5 | the main CPU has no other path to it. The board has J901, a 10-way socket on IC902's SPI bus, the same JST 10FLT-SM2-TB part as the JTAG socket J491 (service manual, PDF page 66), probably the factory programming port; untried. IC902's WP pin follows `DRESD`, the DSP's reset, so the reset that keeps the DSP off the bus also write-protects the chip: J901 could read it but not write it without WP released |
| IC-9700 IC331 | the main CPU through SPIBSC1, compare-before-write per 64 KiB, the DV-DSP part below `0x40000` and the FPGA part above it each only when that unit's version differs (confirmed, static; not run) | SQ6EMM places it on "the DSP/CPLD side"; the main CPU holds the DV DSP and the FPGA off the bus while it writes |
| IC-705 IC553 | the main CPU over RSPI4 (inferred: it already reads it there) | |
| IC-705 CC3120 flash | through the module (inferred) | |
| IC-7610 IC6211 | the program half: domain 2 of the `.dat`, by a path not traced (the main CPU's updater, or the display CPU itself from pages handed over through the CS2 dual-port RAM); the resource half: the factory programs the match banks, but the update container also carries a recoverable fallback resource set (corrected 24 Nov 2026), so an update is not powerless over the resources after all | inferred; the in-container fallback set confirmed (static, independent analysis) |
| IC-7610 IC9651 | through IC5001, by an updater path not traced; the FPGA is configured from IC9651, not loaded straight by the updater | inferred (the writer); see [../links/fpga-link.md](../links/fpga-link.md) |

### Reading a boot flash off the board

SQ6EMM's procedure for the IC-9700 (IC181) and IC-705 (IC704), in short:

- use a **3.3 V** programmer (a CH341A modified for 3.3 V, or a 3.3 V variant) with flashrom.
  Both parts have 3.3 V I/O and are not 5 V tolerant;
- **desolder the chip.** In circuit, the SoC and the 3.3 V rail load the SPI lines. On the
  IC-705, RDID reads back `0x00`. The IC-9700's flash lines run only to the CPU, with no
  service connector or test point;
- confirm the JEDEC ID (`01 20 18` or `9d 60 18`) and read twice, requiring identical dumps,
  before writing anything;
- on a stock IC-9700 the status register reads `0x00` (no block protection).

The IC-7300's route is JTAG instead: a flasher loaded into RAM through J491 reads and writes
IC391 with the chip in place. See [debug-access.md](debug-access.md) and icom-emu
`docs/RECOVERY-IC7300.md`. An in-circuit clip read with the CPU held in reset is untested; its
bench procedure is test 7300-T3-01 in [../tools/real-radio-tests.md](../tools/real-radio-tests.md).
For flashrom the chip is `EN25Q64` (JEDEC `1C 70 17`).

### How the IC-7300's updater drives its boot flash

The 7300 Emulator session read the updater's flash routines in 1.42 and logged them in an
emulated 1.41 → 1.42 update (IC-7300 session test results, 23 Nov 2026, H3; **confirmed
(static)** and **(emulator)**):

- **Before every 64 KiB erase**, not once per update, the erase routine (`0x20024bb8`) sends
  write-enable (`06`) and waits for the write-enable latch, then writes the status register
  (`01`) with the single byte `0x00`, then sends write-enable again and the block erase (`D8`).
  Writing `0x00` clears every block-protection bit, so whatever protection a radio left the
  factory with does not stop an update. In the log the first flash event is the status write
  (latch set), just before the first erase, and there are 28 status writes for 28 erases. The
  flash model does not log write-enable itself; the latch being set at the status write shows it
  was sent.
- **Programming** (`0x20024a60`) uses 256-byte page programs and skips words that are already
  all `ff`, so erased space costs nothing to "write".

A JTAG flasher that does not clear the status register would find any protection a radio
carries; the updater's own path never would. What a shipped radio's status register holds is
still unread.

## EEPROM

| Radio | Ref | Part | Size | Bus and address | Known contents |
|---|---|---|---|---|---|
| IC-7300 | IC351 | GT24C128B-2ZLI-TR | 128 Kbit = 16 KiB | RIIC2 (ECK/EDT, P1_4/P1_5), `0x50` | all settings; diode-matrix scan result; power flag at `0x3e00` bit 7 (auto power-on); meter adjustment block at `0x3ec0` (`0xb4` bytes) |
| IC-9700 | IC191, IC192 | GT24C1024-2CLI-TR ×2 | 1 Mbit = 128 KiB each, 256 KiB in all | RIIC0, `0x50`–`0x53` (four 64 KiB halves, linear `0x00000`–`0x3ffff`) | five RAM blocks shadowed at `0x33180`, `0x33a80`, `0x33f80`, `0x34e00`, `0x37200`; power flags `0x3fb40`; signature "SX3913 V5.41-E00" at `0x3fcc0`; **the calibration (alignment) record, 206 bytes at `0x3fd00`**, written only by the adjust mode and by first boot on a blank EEPROM; the format marker "Chip2" at `0x3ff80` |
| IC-705 | IC705, IC706 | GT24C1024 ×2 | 1 Mbit = 128 KiB each, 256 KiB in all | RIIC0, `0x50`–`0x53`; device address `0x50 | chip<<1 | A16` | S-meter record (404 bytes) at logical `0x3fd00`; settings signature at `0x3fcc0` ("SX4075 V4.51-E00" in E1.40); a per-chip version record "SX4075 V1.91-000" + `Chip1`/`Chip2` at `0x3ff80`/`0x3ffc0`, unchanged in every release; defaults written on first power-up |
| IC-7610 | IC4211 | GT24C128B-2ZLI-TR | 128 Kbit = 16 KiB | RIIC0, `0x50` | operate byte `0x3d80`; version markers at `0x3e00` and `0x3fc0` |
| IC-7610 | IC1 on DIGISEL-A, IC1 on DIGISEL-B | CAT24C256XI-T2 ×2 | 256 Kbit = 32 KiB each | on the preselector units; bus not traced | unknown (per-unit alignment is the likely use) |
| IC-7610 | IC9481 | BR24L16FV-WE2 | 16 Kbit = 2 KiB | main unit; bus not traced | unknown |
| IC-9700 front unit, IC-7300 display unit | IC501 | R5F104LCAFB (RL78) data flash | | the front MCU's own | front-MCU settings, if any (not examined) |

### The GT24C128B's Identification Page

The GT24C128B used on the IC-7300 (IC351) and the IC-7610 (IC4211) is a 16 KiB I²C EEPROM with
64-byte write pages, a self-timed write cycle of at most 5 ms and a hardware write-protect (WP)
pin. It also has a second, separate 64-byte **Identification Page**, reached at device type
`1011b` instead of the array's `1010b`: with A2–A0 tied low, 7-bit address `0x58` beside the
array's `0x50`. The page can be written, then permanently locked read-only with a "Lock ID"
write (address bit A10 set, data `xxxx xx1x`). A locked page refuses further writes with a
NoAck, and the lock state can be read by sending a truncated write.

This matters for backups. A dump of `0x50` alone does not include the Identification Page. If
Icom store anything there (a serial number, a factory flag), a replacement EEPROM loaded from
such a dump would be missing it, and if the page is locked it cannot be recreated on a new part
at all without the original being unlocked. Whether the radios use the page is not settled:
nobody has yet logged RIIC traffic to `0x58`–`0x5f` or read the page on a real radio. Earlier
versions of this page gave one pointer on the IC-7610: its emulator machine attaches the EEPROM
image at both `0x50` and `0x58`, with a code comment saying the settings driver addresses both
(routines `0x20032d48` and `0x20032ec0` in 1.45). The firmware study of Main 1.45 finds the
driver addressing only `0x50`, so that pointer is not supported (8 Dec 2026, see
[../../ic7610/eeprom.md](../../ic7610/eeprom.md); **confirmed (static)**). The IC-7300 does **not** use it: all
RIIC2 accesses in the 1.42 main firmware use the device bytes `0xa0`/`0xa1`, and none uses
`0xb0`/`0xb1`, so the firmware neither reads nor locks the page (IC-7300 session test results,
22 Nov 2026, claim 9). Whether the factory wrote anything there is still unknown. Reading the
page is harmless, and should be part of any EEPROM backup until that is settled.

The EEPROM is the one thing a firmware file cannot put back. It carries the factory alignment
as well as the user's settings, and the firmware refuses to run normally on a blank or
mismatched one. In the emulators, the IC-7610 stays off and the IC-705's S-meter sticks at S9. The signatures above are what the firmware checks. Back up the EEPROM before any work on
a radio. The Icom "Save Setting" file on the SD card (about 590 KB on the IC-705) is a settings
export and not an EEPROM image.

On the IC-9700 this is now traced. The alignment is one 206-byte record at logical `0x3fd00`,
read at boot into RAM and written back only by Icom's adjust mode (and by the first boot after
the "Chip2" format marker at `0x3ff80` goes missing, which writes a factory default). Save
Setting does not include it, nor do the resets touch it, so **no stock route backs up the
IC-9700's calibration** (confirmed, static; see [../../ic9700/eeprom.md](../../ic9700/eeprom.md)).
The only route found that reads it in place is the IC-9700 Emulator session's **EEBACKUP** app,
which runs on SQ6EMM's v14 firmware and writes all 256 KiB of EEPROM (as stored and in logical
order), the 16 MiB boot flash, an identity file and a SHA-256 manifest to the card, reading
only, through the firmware's own EEPROM request and the flash's read window. It has been
verified byte for byte against the emulated chips and has **never run on a radio**; installing
v14 also rewrites the bootstrap once (icom-emu `machines/ic9700/apps/eebackup/README.md`,
commits `beefd06`, `c152025`; see [../../ic9700/backup-and-recovery.md](../../ic9700/backup-and-recovery.md)).
Otherwise the EEPROMs must be desoldered and read with an I²C programmer.

## Disagreements and open points

- **Mbit and MB.** `notes/ic7300-hardware.md` and the IC-705 service manual's board view call
  64 Mbit and 128 Mbit parts "64 MB" and "128 MB". The parts are 8 MiB and 16 MiB.
- **IC-9700 calibration "not located" (superseded 24 Nov 2026).** Earlier versions of this page
  listed no calibration record for the IC-9700, following notes that had not found it. The
  firmware study locates it at `0x3fd00` (206 bytes) and shows that Save Setting leaves it out
  (icom-emu `machines/ic9700/notes/firmware/05-settings-eeprom-cal.md` §11;
  `machines/ic9700/notes/eeprom-backup.md`). How much of the rest Save Setting covers was
  disputed upstream (about 6.5 % or about 89 % of the 256 KiB). Settled 24 Nov 2026 in the
  emulator; the storage study was right: the file covers `0x00000`–`0x391ff`, about 89 %, all the
  memories and settings, and calibration, destination, signature and MAC all lie above it
  (**confirmed (emulator, E1.50)**; `eeprom-backup.md` at `1cdb4dc`). See [../../ic9700/eeprom.md](../../ic9700/eeprom.md).
- **IC-9700 IC331.** The IC-9700 session sees the main CPU access it through SPIBSC1 and
  infers that it holds the FPGA and DV-DSP images. SQ6EMM's flash note says it "belongs to the
  DSP/CPLD side, not to the main CPU". Both can be true if the CPLD multiplexes it. Unresolved.
- **IC-705 flash above `0x600000`.** The emulator's layout (slot B at `0x600000`, fonts at
  `0xc00000`) follows BI1BIF's J140 trace, and the stock updater, run in the emulator, writes
  exactly that: all of slot B from `0x600000`, the marker at `0xbf0000` and nothing between
  `0xbf0010` and `0xc00000`; the constant region is compared and, being the same in every
  release, left alone. A separate routine writes the opening picture at `0xfc0000`. Two readings
  are therefore wrong: SQ6EMM's note, which puts DSP, WLAN and aux images at other offsets there
  (no update writes them; those parts go to IC553, the sub CPU and the CC3120), and BI1BIF's
  "only the shared tail above `0x600000`" (IC-705 session test results, 22 Nov 2026, claim 8,
  refuted). No real dump past `0x600000` is available, so what the factory left there is unknown.
- **IC-7300 IC902's role** moved twice in the notes (main-CPU flash, then FPGA config, then the
  DSP's boot flash). The pin-level trace to the DSP's SPI0 and BOOT pins is the settled answer,
  and the DSP program's flash code (see [../links/dsp-protocol.md](../links/dsp-protocol.md))
  shows it holds the FPGA's bitstream as well. The schematic agrees: the FPGA's configuration
  pins go to the DSP's `CFG`/`STAT`/`DONE` lines and to the SPI clock and data it shares with
  IC902 (service manual, PDF pages 66, 68), and the circuit description says the FPGA loads its
  program "from the external EEPROM" at power-on (PDF page 14).
- **IC-7610 EEPROM size in the emulator** (32 KiB) differs from the part (16 KiB); harmless,
  since all the offsets fit in 16 KiB.
- **IC-7610 IC9651.** Earlier versions of this page gave its role as unknown, then as most
  likely the Arria V's configuration flash. The service manual now settles it: IC9651 is wired
  only to IC5001's `RFL_*` nets, the Arria V's configuration pins (MSEL 1-0-0-0-1, nCE grounded)
  go only to IC5001, so IC5001 loads the FPGA serially from IC9651 at power-up (wiring
  confirmed; passive serial inferred from MSEL; see [../links/fpga-link.md](../links/fpga-link.md)).
  That its contents come from the update file's domain 3 remains inferred.
- **IC-7610 domain 2 in IC9651, domain 3 in IC6211 (superseded 24 Nov 2026, Advance 54).**
  Earlier versions of this page put the update file's domain 2 in IC9651 as the Arria V's
  bitstream, written through CS2 `0x08001bc0`, gave domain 3 to IC6211 by size, and listed only
  firmware on IC6211. Domain 2 is the display CPU's ARM image and belongs on IC6211; domain 3 is
  FPGA/DDC data, most likely IC9651's (inferred); `0x08001bc0` is inside the dual-port RAM the
  two CPUs share. See
  [../../ic7610/firmware.md](../../ic7610/firmware.md) and
  [../../ic7610/hardware.md](../../ic7610/hardware.md).
- **IC-7610 fonts and icons "in no update file" (superseded 24 Nov 2026).** Earlier versions of
  this page (including the bullet above) said IC6211 holds the factory fonts and icons and no
  update file carries them, so a chip dump was their only backup. An independent static analysis, 24 Nov 2026 verification, folded as the 7610 session's Advance 66 (icom-emu
  `feature/7610-fw` `8c1689d`), overturns this: re-running the display CPU's resource loader
  recovered a fallback resource package (OEM logo, menu tiles; prefix `0x18010000`, stream
  `0x180f4648`, 4,770,804 B, sha `4dfac9d1…`) and two fallback faces (`0x18320004`/`0x18370004`)
  from the domain-2 slot of the update. The old negative was an extraction artifact. So the update
  carries the working assets. The stock updater can place those same bytes in the upper
  or lower IC6211 bank. [Display flash and resource trace](../../ic7610/firmware.md#display-resource-banks)
- **IC-7610 IC9481 and the DIGISEL EEPROMs**: roles unknown.
- **Sector sizes and protection** on the IC-7300 and IC-7610 parts have not been recorded; the
  IC-7300's status register as shipped is unread.
- **The IC-7300 updater's status-register write (resolved, 23 Nov 2026).** HB-7300
  (`docs/flash-driver.md`) reported that the updater's flash driver sends write-enable and then
  writes the status register as zero before it erases, erases in 64 KiB blocks (`0xD8`) and
  programs 256-byte pages, skipping words already `0xffffffff`. This page carried the status
  write as **reported (HB-7300)**. The 7300 Emulator session has confirmed all of it, statically
  and in an emulated update, and found that the status write comes before *each* erase, not only
  the first (IC-7300 session test results, 23 Nov 2026, H3; above).
- **IC-7300 boot-flash maker (HB-7300).** HB-7300 calls IC391 a Winbond W25-series part, most
  likely a W25Q64, inferring the size from the marker's address and the maker from the opcodes
  (`docs/flash-driver.md`, `docs/flash-backup-restore.md`, `docs/hardware.md`). The parts list
  says Eon EN25Q64-104HIP (service manual, PDF page 22), as does zarthur's reading of the same
  manual (`research/hardware.md`). The opcodes are common to both makers' 64 Mbit parts, so
  nothing in the firmware tells them apart; the JEDEC ID does (`1C 70 17` for the EN25Q64, which
  icom-emu's recovery tool checks). This page follows the parts list, as does the 7300 Emulator
  session's review of HB-7300's flashrom route, which tells flashrom `EN25Q64` (IC-7300 session
  test results, 23 Nov 2026, H5).
- **GT24C128B Identification Page in use?** Not by the IC-7300's firmware (1.42 never addresses
  it); whether the factory wrote it is unknown. Nor by the IC-7610's: the emulator's comment
  said its settings driver addresses `0x58`, but the firmware study of Main 1.45 finds only
  `0x50` (8 Dec 2026, above).

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| IC-7300 IC391, IC902, IC351, IC1401 parts | IC-7300 Service Manual (S-15218XZ-C1), parts list, PDF page 22 | confirmed |
| IC-7300 IC391 on P9_2–P9_7; IC351 on P1_4/P1_5 with A0–A2 and WP grounded | IC-7300 Service Manual (S-15218XZ-C1), MAIN-2, PDF page 64 | confirmed |
| IC-7300 IC902 on the DSP's SPI bus with the FPGA's configuration pins; WP on `DRESD`; J901 | IC-7300 Service Manual (S-15218XZ-C1), MAIN-4 and MAIN-6, PDF pages 66, 68; `notes/ic7300-hardware.md:26` (jeskko) | confirmed |
| IC-7300 J901 the same part as J491 (10FLT-SM2-TB) | icom-emu `notes/hardware-debug-access.md`, J901 section (commit `14a7107`) | confirmed |
| IC-7300 IC902 map; DSP configures the FPGA from it | icom-emu `notes/dsp-protocol.md:174-201` | confirmed (static, DSP code) |
| IC-9700 IC331 layout | icom-emu `machines/ic9700/notes/firmware-versions-diff.md:50-60` | confirmed (decode of the `.dat`) |
| IC-9700 bitstream region `0x100000`, data from `0x100564` after a `0x564`-byte preamble | the decoded big domain of the IC-9700 E1.50 update file (FPGA 3.27); [../links/fpga-link.md](../links/fpga-link.md) | confirmed (bytes) |
| IC-7610 IC9651 on IC5001's `RFL_*` nets; the Arria V configured from it by IC5001 | IC-7610 SM, MAIN 6/11 (PDF page 89), MAIN 9/11 (PDF page 92), RF-FPGA sheet MAIN 11/11 (PDF page 94) | confirmed (wiring); contents inferred |
| IC-7300 EEPROM offsets | IC-7300 session handover, 22 Nov 2026, §1 | confirmed |
| GT24C128B: 64-byte page, 5 ms write, WP pin, Identification Page at device type `1011b`, lockable | Giantec Semiconductor, *GT24C128B* datasheet, Rev. C4 (Jul 2019): §1 (features), §5.9.4–5.9.5 (p. 9), §5.10.4–5.10.5 (p. 10) | confirmed |
| IC-7610 settings driver addresses `0x50` and `0x58` | icom-emu `feature/7610-fw:machines/ic7610/hw/ic7610.c` (code comment citing `0x20032d48`, `0x20032ec0`, 1.45) | not supported (8 Dec 2026) |
| IC-7610 settings driver addresses only `0x50` | firmware study of Main 1.45, via [../../ic7610/eeprom.md](../../ic7610/eeprom.md) | confirmed (static) |
| IC-7300 firmware never addresses the Identification Page (1.42) | IC-7300 session test results, 22 Nov 2026, claim 9 | confirmed (static) |
| IC-9700 parts | IC-9700 Service Manual, parts list (PDF page 22) | confirmed |
| IC-9700 SPIBSC1 access, EEPROM map, signature | IC-9700 session handover, 22 Nov 2026, §1–§2 | confirmed (access, map); inferred (IC331 contents) |
| IC-9700 calibration record at `0x3fd00`, 206 bytes; written only by the adjust mode and first boot; "Chip2" marker | icom-emu `machines/ic9700/notes/firmware/05-settings-eeprom-cal.md` §11 (study `97d124a`); [../../ic9700/eeprom.md](../../ic9700/eeprom.md) | confirmed (static) |
| IC-9700 Save Setting excludes calibration | `machines/ic9700/notes/eeprom-backup.md` (commits `c261fab`, `beefd06`, `ac48470`); `firmware/11-storage-update.md` §9 | confirmed (static) |
| IC-9700 Save Setting covers `0x00000`–`0x391ff`, about 89 %; calibration, destination, signature and MAC above it | `machines/ic9700/notes/eeprom-backup.md` (commit `1cdb4dc`) | confirmed (emulator, E1.50) |
| IC-9700 EEBACKUP reads all EEPROM and the boot flash in place on v14 | icom-emu `machines/ic9700/apps/eebackup/README.md` (commits `beefd06`, `c152025`) | confirmed (emulator only) |
| IC-9700 IC331 write path | `firmware/11-storage-update.md` §4, §5 | confirmed (static); not run |
| IC-9700 JEDEC ID, no test point, desolder, status register `0x00` | SQ6EMM `IC9700_FLASH_LAYOUT.md` (Flash device; Reading) | confirmed (SQ6EMM) |
| IC-705 parts, sizes, RSPI4, `.dat` parts | IC-705 session handover, 22 Nov 2026, §1–§2; IC-705 SM, May 2021 addendum (PDF pages 43, 45, 47, 99-100) | confirmed |
| IC-705 JEDEC ID, 4 KiB sectors, in-circuit failure | SQ6EMM `IC705_FLASH_LAYOUT.md` (Flash device; Reading) | confirmed (SQ6EMM) |
| IC-705 EEPROM addressing, S-meter record, signature | IC-705 session handover, 22 Nov 2026, §2 | confirmed (emulator) |
| IC-705 settings signature at `0x3fcc0`; `0x3ff80` a per-chip version record | icom-emu `machines/ic705/notes/firmware-versions-diff.md` §4 (all 24 releases); [../../ic705/eeprom.md](../../ic705/eeprom.md) | confirmed |
| IC-705 IC704 layout above `0x600000`; IC553 map | icom-emu `machines/ic705/notes/firmware-versions-diff.md` §1–§3; [../../ic705/firmware.md](../../ic705/firmware.md) | confirmed (code) |
| IC-705 updater writes slot B, the marker and nothing else above `0x600000`; status register `0x42` | IC-705 session test results, 22 Nov 2026, claims 7 and 8; icom-emu `machines/ic705/notes/firmware-versions-diff.md` §2 (commit `2dc22fc`) | confirmed (emulator) |
| IC-7610 parts | IC-7610 Service Manual, parts list (PDF page 19; DIGISEL units PDF pages 37-38) | confirmed |
| IC-7610 flash per CPU | IC-7610 SM, MAIN 5/11 and the display-CPU sheet (PDF pages 88, 90) | confirmed (wiring) |
| IC-7610 domain 2 = the display CPU's image; domain 3 FPGA/DDC data | icom-emu branch feature/7610-fw at fdc56d4, `notes/ic7610-emulation.md:2513-2533` (Advance 54) | confirmed (static and emulator); their flashes inferred |
| IC-7610 a fallback fonts/icons/logo package is carried in the domain-2 slot (`0x18010000`/`0x180f4648`, 4,770,804 B, sha `4dfac9d1…`; faces `0x18320004`/`0x18370004`); no chip dump needed — supersedes "in no update file" (Advances 57–58, `:2731-2881`) | an independent static analysis, 24 Nov 2026 verification, folded as the 7610 session's Advance 66 (icom-emu `feature/7610-fw` `8c1689d`); [../../ic7610/hardware.md](../../ic7610/hardware.md) | confirmed (static, independent analysis); bank-selection policy confirmed by the display updater replay |
| IC-7610 upper display resource bank receives the same domain-2 body as the lower bank | [Display flash and resource trace](../../ic7610/firmware.md#display-resource-banks) | confirmed (stock instructions and synthetic flash replay) |
| IC-7610 EEPROM offsets | icom-emu `feature/7610-fw:notes/ic7610-emulation.md:457-502` | confirmed (emulator) |
| Bootstrap unchanged across releases | [../firmware/boot-chain.md](../firmware/boot-chain.md) | confirmed |
| IC-7300 JTAG flashing route | icom-emu `docs/RECOVERY-IC7300.md` | rehearsed in the emulator only |
| IC-7300 updater clears the boot flash's status register (WREN, WRSR 0) before erasing | HB-7300 `docs/flash-driver.md` | reported (HB-7300); since confirmed (next row) |
| IC-7300 updater: WREN, WRSR `0x00`, WREN, `D8` before each 64 KiB erase; 256-byte page programs skipping all-`ff` words; 28 status writes for 28 erases in a 1.41 → 1.42 update | IC-7300 session test results, 23 Nov 2026, H3; static reading of `0x20024bb8`, `0x20024a60`; icom-emu `notes/firmware-update.md` (commit `2af59fd`) | confirmed (static, emulator) |
| IC-7300 boot flash is a Winbond W25Q64 | HB-7300 `docs/flash-backup-restore.md`, `docs/hardware.md` | contradicted by the parts list (above) |

Credits: the IC-7300 part list and the IC902 trace are jeskko's (icom-emu `notes/`, MIT). The
IC-9700 and IC-705 flash-reading procedure and JEDEC IDs are SQ6EMM's (MIT; cited, not copied).
The IC-705 board identification follows BI1BIF. The EEPROM maps are the Emulator sessions'. The IC-7300 flash-driver report is from VK3TR's
HB-7300 (no licence; paraphrased only), and its confirmation is the 7300 Emulator session's;
zarthur's `ic-7300_firmware` (MIT) agrees with the parts list on IC391. See [../../SOURCES.md](../../SOURCES.md).
