# Boot chain: boot ROM, bootstrap, A/B slots, main image

All four radios start the same way. The RZ/A1H's internal boot ROM hands over to a 64 KiB
**bootstrap** at the start of the serial flash. The bootstrap reads a 16-byte **slot marker** to
choose one of two copies of the firmware (slot A or slot B). It then decompresses that slot's
main image into on-chip RAM at `0x20005000` and jumps to it. Understanding this chain matters for
three practical reasons. It is the reason an interrupted Icom update is usually survivable: the
old slot stays intact. It is the reason a damaged bootstrap is not survivable: there is only
one copy, and nothing checks it. And it is what any custom loader, such as SQ6EMM's, has to
reproduce. The stock bootstrap has not changed in any release held for the IC-9700, IC-705 or
IC-7610, and has not changed on the IC-7300 since v1.12. An ordinary update therefore rarely
needs to rewrite it.

See also: [container-format.md](container-format.md), [update-mechanism.md](update-mechanism.md),
[memory-map.md](memory-map.md).

## The chain

```mermaid
flowchart TD
  R[Reset] --> ROM[RZ/A1H boot ROM<br/>boot mode set by MD_BOOT straps]
  ROM --> BS[Bootstrap, XIP at 0x18000000<br/>vector table, MMU/SPI set-up]
  BS --> LD[Loader, bootstrap+0x4000<br/>reads marker]
  LD -->|marker = this model's tag| B[slot B]
  LD -->|anything else, incl. erased| A[slot A, 0x18010000]
  A --> LZ[LZSS-decompress main image<br/>to RAM 0x20005000]
  B --> LZ
  LZ --> J[MMU and caches off, VBAR = 0x20005000,<br/>jump to 0x20005000]
  J --> M[Main image: own MMU tables, RTOS,<br/>reads fonts/graphics from the active slot,<br/>starts DSP, FPGA, sub CPU]
```

### Stage 0: the boot ROM

The RZ/A1H samples its MD_BOOT pins while RES is low. jeskko's notes record MD_BOOT0 (P0_0)
pulled up, MD_BOOT1 (P0_1) pulled down and MD_BOOT2 (P7_0) pulled up, and call it "boot mode 3".
Renesas's boot-mode table confirms it: the encoding is not binary, and MD_BOOT2/1/0 = 1/0/1 is
mode 3, serial-flash boot (1/1/1 is mode 5, eMMC). The IC-7610's straps decode the same way;
see [../hardware/debug-access.md](../hardware/debug-access.md) for the tables.

In mode 3 the chip starts in its on-chip boot ROM at `0xffff0000` (high vectors). The ROM:

1. sets the SPI multi-I/O bus controller (SPIBSC) to external-address read mode, so reads of
   the `0x18000000` window become SPI transfers;
2. programs the plainest read the flash supports: opcode `03h`, a 3-byte address, no dummy
   cycles, with the SPI clock at Bφ/8;
3. uses on-chip RAM `0x20020000`–`0x20023fff` as its work area;
4. branches to `0x18000000` in supervisor mode, Arm state, with IRQ and FIQ masked.

The exception vectors are still at `0xffff0000` when the bootstrap's first instruction runs.
Renesas warn that any exception other than reset taken in that state sends the PC to its vector
in the ROM, where it loops for ever; software must clear SCTLR.V before anything can fault. The
ROM's read command is the slowest the flash offers, which is presumably why the bootstrap
reconfigures the SPI controller early (step 2 below; inferred, the new mode has not been
decoded).

The rest of the chain is confirmed by the bootstrap's contents, by the emulators (which start
the real bootstrap at `0x18000000` on all four machines), and by the vector table at flash offset 0.

### Stage 1: the bootstrap (flash `0x000000`–`0x00ffff`)

The bootstrap is the first 64 KiB of every radio's flash, and of every container's first
domain. Its structure is the same on all four:

| Bootstrap offset | Content | All four radios? |
|---|---|---|
| `0x0000` | ARM exception vector table, eight `LDR PC, [PC, #…]` (`18 f0 9f e5`), then a literal pool | yes |
| `0x0084` | a literal `0x20004000`, the loader's RAM address | yes (C4) |
| `0x4000` | the **loader**, copied to RAM at `0x20004000` (length `0x890` on the IC-9700, `0x9bc` on the IC-705) | 705, 9700 confirmed; 7300, 7610 inferred |
| `~0x4560`–`0x4800` | slot-select literals: slot A address, slot B address, marker address, the marker tag, the RAM target `0x20005000` | yes (C4) |
| `0x4f00` | the **bootloader tag**: a 16-byte copy of the marker string | yes (C4) |
| rest | `0xff` padding (erased flash) | yes |

On the IC-7300, jeskko traced the bootstrap in full. In order, it:

1. builds a flat translation table at `0x20000000` and turns on the MMU and caches. The table
   identity-maps flash (`0x18000000`, 64 MB, cacheable), RAM (`0x20000000`, 10 MB) and two
   device windows (`0x3fe00000`, `0xfcf00000`);
2. waits on the SPI controller's status bit (`0x3fefa048` bit 0), then reconfigures the port-9
   pins and the SPI multi-I/O bus controller;
3. compares 16 bytes at `0x187f0000` with its tag; picks `0x18400000` if they match, else
   `0x18010000`;
4. reads the 4-byte decompressed length at the chosen address and LZSS-decompresses the stream
   that follows into `0x20005000`;
5. sets VBAR to `0x20005000`;
6. turns the MMU, both caches and branch prediction **off** again, then branches to
   `0x20005000`.

It touches neither the EEPROM (RIIC2) nor the diode matrix (port 5). Region and settings are
entirely the main image's business.

SQ6EMM describes the IC-9700 and IC-705 loaders the same way: run from `0x20004000`, compare
the marker, decompress, jump. He adds a point that matters for recovery: **the stock loader
does not check the selected slot**. It reads no key, GPIO or reset cause, and has no
fallback. If the selected slot is bad, the radio stays dark.

### The slots

The bootstrap literals give each radio's slot addresses directly (C4):

| | IC-7300 | IC-9700 | IC-705 | IC-7610 |
|---|---|---|---|---|
| Boot flash | IC391 EN25Q64, 8 MiB | IC181 S25FL127S, 16 MiB | IC704 IS25LP128, 16 MiB | IC4201 EN25QH64A, 8 MiB |
| Bootstrap | `0x18000000` | `0x18000000` | `0x18000000` | `0x18000000` |
| Slot A | `0x18010000` | `0x18010000` | `0x18010000` | `0x18010000` |
| Slot B | `0x18400000` | `0x18800000` | `0x18600000` | `0x18400000` |
| Slot size | `0x3f0000` | `0x7f0000` | `0x5f0000` | `0x3f0000` |
| Marker | `0x187f0000` | `0x18ff0000` | `0x18bf0000` | `0x187f0000` |
| Tag that selects slot B | `SX3765 V1.00-003` | `SX3913 V0.10-000` | `SX4075 V0.10-000` | `SX3864 V0.10-000` |
| Slot header | u32 length, LZSS at `+4` | `csz`, `osz`, LZSS at `+8` | `compressed_size`, `output_size`, LZSS at `+8` | u32 length, LZSS at `+4` |
| Main image entry (reset vector target) | `0x20005050` | `0x20005060` | `0x20005060` | `0x20005050` |
| Single-copy data outside the slots | none known | none known | constant region (fonts, resources) at `0x18c00000`; the updater compares it separately (emulator) | unknown |
| A/B confirmed by | code trace + emulator update | emulator update + SQ6EMM's dump | bootstrap literals; SQ6EMM loader patch; emulator update in both directions | bootstrap literals; loader and updater read statically (1.45); emulator update with the stock 1.45 file |

The IC-7610 matches the IC-7300 address for address, and its main domain (`0x400000` = 64 KiB
bootstrap + a `0x3f0000` slot) has exactly the IC-7300's slot size. Its loader has since been
read statically in the 1.45 image and uses these slots as the IC-7300's does: relocated to
`0x20004000`, it compares the 16 bytes at `0x187f0000` with `SX3864 V0.10-000`, takes slot B at
`0x18400000` on a match and slot A at `0x18010000` otherwise, reads the selected slot's 4-byte
decoded length, LZSS-decompresses it into `0x20005000` and jumps, performing no checksum, MD5 or
signature check over the slot it runs (**confirmed (static)**, 25 Dec 2026). The running
application re-derives which slot it is from the same 16-byte compare and keeps it as a byte
flag. Its updater has since been read statically and run in the emulator with the stock 1.45
file (see [update-mechanism.md](update-mechanism.md#ic-7610)). It writes the inactive slot and
switches the marker at `0x187f0000` last, leaving the old image in the other slot, and a power
cut while the Main slot was being written (8 of its 64 KiB blocks done) left the marker
untouched, so the old slot booted (**confirmed (emulator)**, 26 Dec 2026). Stock 1.45 installed
over a different main image also gave a stock slot and booted it after a power cycle, so the SD
updater is a way back to stock from a non-stock main image, provided the radio reaches its
menus.

The decoded 1.45 domain shows how much room a slot has (**read, counts only**, 26 Dec 2026). Slot
A's LZSS stream is 1,686,354 bytes (domain offset `0x10004` to `0x1abb56`); every byte from there
to `0x3f0000` is `0xff`, about 2.2 MiB of erased flash past the stream. The front package fills
`0x3f0000`–`0x3f8cb2` and is `0xff` after it. In the bootstrap the last non-`0xff` byte is at
`0x4f0f` (the `0x4f00` tag), so `0x4f10`–`0xffff` of sector 0 is erased — the same shape as the
IC-705's, where the Open705 hook sits at `0x5000`. So a slot could hold a small loader and a
complete second copy of stock's stream with room to spare: `0x3e0000` lies before the slot's front
package. One caveat for anything placed in sector 0: the bootstrap has not changed from 1.30 to
1.45, and the main worker rewrites domain offset 0 (length `0x10000`, by compare, `0x2003edb8`)
only when a container's bootstrap differs from the one in flash (**confirmed (static)**, 26 Dec
2026; the same rewrite is seen on the IC-7300 and IC-705). A bootstrap-placed loader whose bytes
differ would therefore be rewritten at install, at uninstall and at every later official update
(not yet run on the IC-7610). By the same slot logic — now exercised in the emulator, where an update
run from slot B writes slot A and erases the marker (**confirmed (emulator)**, 26 Dec 2026) — a
loader that runs from slot B and falls back to a stock copy in slot A would leave stock believing
it runs from B, so an ordinary update would write slot A, half-overwriting that fallback while the
marker still selects B (**inferred**). A loader whose fallback stock instead lives in slot B with
it is never overwritten by such an update, since every update started from B writes slot A
(**inferred**).

Each slot holds more than the main image. The running firmware reads resources from the
active slot by absolute XIP address, so the main image too has to know which slot it is in.
On the IC-7300 a resource locator (`FUN_20062c64`) reads the same marker and adds the slot base.
The resources are the fonts at `+0x200000` and `+0x230000` and the logo at `+0x240000`. On the
IC-9700 they are the graphics pack (decompressed to SDRAM at `0x0c000000`), data blobs and a
component image at fixed slot offsets. In E1.50 the graphics pack follows the main stream at
`slot+8+csz` and the front package/resources sit at a fixed `slot+0x3e0000`, with an erased gap
(`0x29522e`–`0x3e0000`) between them (**read**, counts only, 26 Dec 2026).

**The marker is a string, not a flag.** Slot B is selected when the 16 bytes equal the model's
tag. Anything else, including erased flash (`0xff…`) or a torn, partly-written marker, selects
slot A — so a power cut during the marker write falls back to A rather than an undefined
selection (the torn and not-yet-programmed cases **confirmed (emulator)** on the IC-9700, 26 Dec
2026). A radio that has never been updated has an erased marker and boots slot A. The IC-7300's tag differs in form from the others
(`V1.00-003` against `V0.10-000`). The reason is not known.

On the IC-7300 this has been shown directly: the marker alone selects the slot. After an
emulated 1.41 → 1.42 update into slot B, erasing only the 4 KiB sector at `0x7f0000` over JTAG
(icom-emu `tools/recovery/jtag_flash.py`, through QEMU's debug stub) left that sector as the one
difference from a dump, and the radio booted 1.41 from slot A. Writing the sector back as it was,
the 16-byte tag followed by `ff`, made the chip equal the dump again, and the radio booted 1.42.
`jtag_flash.py` writes whole 4 KiB sectors only: an attempt to write just the 16-byte tag was
refused, so a restore writes the whole sector (IC-7300 session test results, 23 Nov 2026, H6;
**confirmed (emulator)**). This is the IC-7300's only way back to
the previous slot without the updater: the stock loader has no key for it. See
[../../ic7300/backup-and-recovery.md](../../ic7300/backup-and-recovery.md).

On the IC-705 the stock updater sets the marker on every update to the slot it has just written,
the one it was not running from: programmed for slot B, left erased for slot A. It does so even
when no block changed, so the same release installed twice ends up in both slots, and the
previous firmware is gone from the other one (emulator; IC-705 session test results,
22 Nov 2026, claim 7; see [update-mechanism.md](update-mechanism.md)).

### Stage 2: the main image

On the IC-9700, Icom's loader branches to `0x20005000`, the base of the image's vector table, and
the reset vector there branches straight on to the entry in the table above, `0x20005060`, with
nothing else changed, so code that hands over to stock can enter at either address (**confirmed (emulator)**, E1.50, 24 Dec 2026).

In the emulator's cold-power model, that hand-over happens at **1.585 s** of guest time from reset
on a direct slot-A boot; the loader's LZSS expansion of slot A (4,215,604 bytes) accounts for 69 ms
of it, and `SCTLR` at hand-over reads `0x08c50078` (MMU and caches off) (**confirmed (emulator)**,
E1.50, 26 Dec 2026). Stock then reaches its first port-10 store (the `front8` job `0x20102a40`) at
1.816 s, enables the FPGA common/power path and SSIF0 at 12.75 s, and paints the first LCD picture
at 14.86 s. These step times are measured from stock's own first instruction, so they are a
property of its code rather than of the hand-over latency (**inferred**).

The main image begins with its own vector table. After the bootstrap has pointed VBAR at
`0x20005000`, the image runs with the MMU and caches off. It then builds its own tables:
`mmu_init_body` on the IC-7300 puts them at `0x20000000` and `0x2080c400`, with cached,
uncached and execute-never regions. After that it brings up the RTOS (Keil CMSIS-RTOS RTX on all four radios. On the IC-7300 this is confirmed by
disassembly of the v1.42 SVC handler at `0x200056dc`: SVC 0 calls through `ip` as RTX's
`__svc_indirect` does, other numbers go to a user SVC table, and the switch compares RTX's
`os_tsk.run`/`os_tsk.new` pair. An earlier identification as FreeRTOS, made by comparison with
Renesas's port, is superseded; the shapes it relied on fit any RTOS on this chip. Icom's manuals
carry an "RTX" licence notice for all four.) and the radio's other processors:

| Radio | Other processors and how they get their code at boot |
|---|---|
| IC-7300 | DSP (TMS320C6745) self-boots from its own flash IC902; the main CPU releases its reset (`DRESD`, P2_6) during start-up. The DSP program then configures the FPGA from the same flash (confirmed from the DSP's code; not watched on hardware). The front-panel MCU (RL78) runs its own code. |
| IC-9700 | FPGA configured by the main CPU from IC331 (SPIBSC1) through the CS2 CPLD handshake (nCONFIG / nSTATUS / CONF_DONE). DV DSP on RSPI0, sub CPU on SCIF3, front CPU on SCIF4 report versions, which the main CPU checks. |
| IC-705 | Sub CPU (STM32L051) on SCIF3 handshake; DV DSP on RSPI0; IF DSP and FPGA via RSPI3 and an FPGA flash (IC553) on RSPI4. Versions checked at boot. |
| IC-7610 | Waits on an FPGA-ready input (P2_0), then a boot handshake with the display CPU through the dual-port RAM at CS2 `0x08000000` (`+0x48`, and the display CPU's readiness at `+0x54`, once read as an FPGA status byte), then brings up the front-panel link on the SCI at `0xe800b800` (to the display unit's RX MCU IC101, inferred) and, in operate mode, feeds the display CPU through the same CS2 RAM. (Earlier versions said operate mode brought up an internal CI-V feed on SCIF3 from an unidentified "sub CPU", and before that a CS1 mailbox; both are withdrawn. SCIF3 is the [REMOTE] CI-V port; corrected 25 Dec 2026 here, 8 Dec 2026 on the 7610 pages.) The display CPU boots the same way from its own flash IC6211 (inferred), running container domain 2, which boots in the emulator. See [../../ic7610/firmware.md](../../ic7610/firmware.md) and [../links/front-panel.md](../links/front-panel.md). |

If a unit's reported version differs from what the main image expects, the radio shows a
warning, or on the IC-9700 starts an "Updating FRONT CPU firmware" screen. These checks belong
to the main image, not to the boot chain.

## Stability of the bootstrap across releases

The bootstrap was hashed for every release held (C5):

| Radio | Releases checked | Distinct bootstraps |
|---|---|---|
| IC-7300 | 10 (1.11–1.42) | 2: v1.11, and one shared by v1.12–v1.42 |
| IC-9700 | 31 (all official) | 1 |
| IC-705 | 24 (E 1.10–1.40, J 1.08–1.40) | 1 |
| IC-7610 | 3 (1.30, 1.44, 1.45) | 1 |

This matters because the bootstrap is the one part of flash with a single copy. Icom's
updaters compare each 64 KiB block with what is already in flash and skip unchanged ones. This
is traced on the IC-7300 and seen in the IC-7300, IC-9700 and IC-705 emulators. In the IC-705's,
an official update left sector 0 alone, and a flash with one bootstrap byte changed had sector 0
erased and rewritten first, before the slot. An ordinary Icom update
between any two releases above therefore rewrites no bootstrap byte. The exception is from
IC-7300 v1.11, which was published in 2016. Installing a container whose bootstrap differs is a
different matter. A custom loader is one example; going back to stock from one is another.
Either way, the updater rewrites sector 0, and a power cut during that write leaves a radio
that needs its flash chip desoldered and reprogrammed.

The IC-7300 adds a second consequence. When sector 0 changes, its updater writes the bootstrap
first and commits the slot marker as soon as the slot is written, before its in-write MD5
compare and before the DSP/FPGA stage. When sector 0 is unchanged, the marker is written last,
after both. In the emulator, a stock 1.41 → 1.42 update erased nothing in sector 0 and wrote the
marker last; a re-sealed file with one bootstrap byte changed erased sector 0 first, and with a
DSP/FPGA stage as well, committed the marker while that stage was still running, so that a
power cut then booted the new main image with the old DSP and FPGA images (IC-7300 session test
results, 23 Nov 2026, H2; **confirmed (emulator)**). See
[update-mechanism.md](update-mechanism.md), "The order problem".

## SQ6EMM's custom loader (IC-9700, IC-705)

SQ6EMM's patched releases change the bootstrap, not just the main image. The loader copy grows
from `0x890` to `0xf00` bytes on the IC-9700, and the stock "select slot" call is redirected to
new code. The tag at `0x4f00` is kept, and his re-packer refuses a bootstrap that changes it,
because the updater copies that tag into the marker. The new loader:

1. reads the marker as before;
2. polls POWER for about 3 s (via the cycle counter);
3. if POWER is not held, checks the selected slot's structure (`csz`/`osz` in range, the
   graphics-pack header at `csz + 8`, both LZSS streams decoding to the right length) and boots
   it if it passes;
4. if POWER is held, or the slot fails, checks the other slot. Only if that one passes does it
   erase and rewrite the marker sector, and then it boots that slot;
5. if both fail, boots the selected slot anyway.

This adds the fallback the stock loader lacks. "Hold POWER while connecting DC" boots the
previous firmware. The structural check is not a checksum, so corruption that still parses
will boot. On the IC-705 the same loader reads PWRK on P8_7. In the IC-705 emulator, which holds
POWER from power-on, this shows up as a slower boot that switches slots.

## OpenHamShack's card loader (IC-9700)

OpenHamShack's replacement firmware uses slot B for a loader of its own instead. Selected by the
marker as any slot-B image would be, it reads the replacement from the SD card, checks it, and
enters it; if the card or the image fails any check it expands stock from slot A and enters it at
`0x20005000` with the CPU state the bootstrap left. Before arming its own watchdog it records and
then clears WOVF, because a retained WOVF would stop its watchdog from resetting the chip (see
[../hardware/rza1h.md](../hardware/rza1h.md), "The watchdog"); stock reached by that fallback
therefore sees WOVF clear, as after a power-on (**inferred** for what stock then decides). The
chain from the bootstrap to the replacement running from the card, and the fallback to stock,
run in the emulator (**confirmed (emulator)**, 24–25 Dec 2026). It has not been installed on a
radio.

## Disagreements and open points

- **Does the IC-7300 loader run from flash or from RAM? (resolved, 29 Nov 2026).** The first
  stage runs from flash. The stock call at `0x180000f4` copies `0x650` bytes from `0x18004000`
  to `0x20004000`, then the jump through the literal at `0x18000130` enters RAM at
  `0x200045d0`. jeskko's `0x180045c4` address is in the flash copy of the second stage.
  See the [IC-7300 static audit](../../ic7300/firmware-audit.md#main-cpu-loader-and-application).
- **Boot-mode straps: mode 5 or mode 3 (resolved).** Earlier versions of this page read
  jeskko's 1/0/1 as binary 5 and called it disputed. Renesas's Table 3.1 is not binary; 1/0/1
  is mode 3. The strap reading and the observed boot agree.
- **Reset during a flash erase.** Because the ROM sends only a plain read, a reset while the
  boot flash is busy erasing may leave the chip unable to boot until the flash finishes or is
  power-cycled. Whether Icom's flash parts and reset wiring guard against this has not been
  checked; see [update-mechanism.md](update-mechanism.md).
- **Flash sizes in the IC-7300 notes.** `notes/memory-map.md` and `notes/multi-cpu-images.md`
  call IC391 "64 MB" and IC902 "32 MB". The parts (EN25Q64, EN25QH32A) are 64 Mbit (8 MiB) and
  32 Mbit (4 MiB). This agrees with `notes/ic7300-hardware.md` and with the marker at
  `0x7f0000`. The "64 MB" is the size of the SPI bus *window*, not of the chip.
- **The IC-7300 marker address.** The `0x187f0000` in jeskko's tables is correct as written. The
  `0x2c` correction in `notes/base-loader.md` applies to the file-offset prose in its first
  table, not to the slot literals, which are true flash addresses.
- **IC-7610 sub (display) CPU (superseded 24 Nov 2026, Advance 54).** Earlier versions of this
  page said its boot path, flash (IC6211, 8 MiB) contents and relation to container domain 3 were
  unknown, with domain 3 the candidate by size, and that the "sub CPU" on SCIF3 was most likely
  IC6001. Its image is domain 2, which boots in the emulator; a fallback set of its fonts, icons
  and logo is carried in the update container's domain-2 slot (corrected 24 Nov 2026, so no chip
  dump is needed for a working set — an independent static analysis, 24 Nov 2026
  verification, folded as the 7610 session's Advance 66, icom-emu `feature/7610-fw` `8c1689d`; the
  stock updater maps the same body into the upper bank when the marker selects it). The display
  CPU talks to the Main CPU
  through the CS2 dual-port RAM; SCIF3 has no internal peer at all, being the [REMOTE] CI-V
  port (corrected 8 Dec 2026, [../../ic7610/civ.md](../../ic7610/civ.md)).
  See [../../ic7610/firmware.md](../../ic7610/firmware.md).
- **IC-7610 SCI peer.** The 7610 notes call the SCI at `0xe800b800` the link to the sub CPU
  (IC6001). The service manual runs that link's nets (LTXD/LRXD/FRES) to the display unit's RX
  MCU IC101, and the traffic is the family front-panel protocol, so this page reads the SCI peer
  as IC101 (inferred; see [../links/front-panel.md](../links/front-panel.md)). The display
  CPU's link was then read as the CS1 mailbox, and after that as an operate feed on SCIF3
  (IC-7610 session handover, 23 Nov 2026, §2, §5); both are withdrawn: the display CPU uses CS2,
  and SCIF3 is the [REMOTE] port (8 Dec 2026).
- **IC-7300 FPGA configuration.** Earlier versions of this page said the FPGA was "most likely"
  configured by the DSP. The DSP program's code that reads the FPGA tag at flash `0x100000` and
  streams the bitstream from `0x100008` has since been found, so it is confirmed statically. It
  has not been observed on a radio.

## Checks made for this page

- **C4, bootstrap literals.** Each radio's decoded bootstrap was searched for the little-endian
  words `0x18010000`, the candidate slot-B and marker addresses, `0x20005000` and `0x20004000`,
  and for `SX` tag strings. The sources were IC-7300 v1.42 (file `0x2c`–`0x1002c`), IC-9700
  E1.50, IC-705 E1.40 and IC-7610 v1.45 (decoded with SQ6EMM's tools). Results are in the slot
  table above. The tag string appears twice in each: once next to the slot literals and once at
  `0x4f00`.
- **C5, bootstrap stability.** MD5 of the 64 KiB bootstrap for every release held: IC-7300 from
  file offsets `0x2c`–`0x1002c`; IC-9700 from the emulator flash images built per release;
  IC-705 via SQ6EMM's `feedback_reverse`; IC-7610 via `icom_rza1_decode.find_start`.
- **C6, reset vectors.** The entry addresses in the slot table are the third vector-table
  literal (offset `0x20`) of each decoded main image.

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| Vectors at `0xffff0000` at boot; boot from SPI window at `0x18000000` | icom-emu `notes/memory-map.md:31`, `:37-50` | confirmed (vector table, emulator) |
| Straps P0_0 up, P0_1 down, P7_0 up (IC-7300) | IC-7300 Service Manual (S-15218XZ-C1), PDF pages 23, 64; first read in icom-emu `notes/memory-map.md:37-42` | confirmed |
| 1/0/1 = boot mode 3 (encoding not binary) | Renesas, *RZ/A1H Group, RZ/A1M Group User's Manual: Hardware*, R01UH0403EJ0700 Rev. 7.00 (Sep 2024), §3.2, Table 3.1, p. 3-1 | confirmed |
| Mode-3 ROM: high vectors, SPIBSC read mode with `03h`/3-byte/no dummy, clock Bφ/8, work RAM `0x20020000`–`0x20023fff`, branch to `0x18000000` in SVC, IRQ/FIQ masked | R01UH0403EJ0700, §3.3 Table 3.2, §3.4, §3.5.2, pp. 3-2 to 3-4 | confirmed |
| Non-reset exceptions loop in ROM until SCTLR.V is cleared | R01UH0403EJ0700, §3.6.2, p. 3-9 | confirmed |
| Reset while the flash is busy may stop the chip booting | R01UH0403EJ0700, §3.6.3, p. 3-9 | confirmed (as a Renesas warning); not seen on a radio |
| IC-7300 bootstrap steps 1–6 | icom-emu `notes/base-loader.md:53-104` | confirmed (disassembly, emulator) |
| Bootstrap does not touch EEPROM or diode matrix | icom-emu `notes/base-loader.md:106-124` | confirmed |
| Loader at `+0x4000` copied to `0x20004000` (705: length `0x9bc`, entry `0x20004840`) | SQ6EMM `IC705_DAT_FORMAT.md` (Main structure); `IC705_FLASH_LAYOUT.md` | confirmed (705) |
| 9700 loader length `0x890`, select call at `0x20004840`; custom loader steps | internal reverse-engineering notes (review of SQ6EMM's loader) | confirmed (disassembly in that review) |
| IC-9700: Icom's loader enters the image at `0x20005000`; its reset vector branches to `0x20005060` with the state unchanged | traced execution of E1.50 in the emulator, 24 Dec 2026 (OpenHamShack project) | confirmed (emulator) |
| OpenHamShack's slot-B card loader: replacement from the SD card, fallback to stock A at `0x20005000`, WOVF recorded then cleared | OpenHamShack project, 24–25 Dec 2026, in the emulator | confirmed (emulator); not on a radio |
| Stock loader compares marker only, no fallback | SQ6EMM `IC9700_FLASH_LAYOUT.md` (On-flash layout) | confirmed (SQ6EMM) |
| Slot and marker addresses, tags, `0x4f00` copy, for all four | C4 | confirmed |
| IC-9700 A/B slots and marker behaviour | SQ6EMM `IC9700_FLASH_LAYOUT.md`; icom-emu `machines/ic9700/notes/bring-up.md:319-333` (gate 21) | confirmed |
| IC-705 slot B at `0x600000`, marker `0xbf0000`, erased marker = slot A | icom-emu `machines/ic705/tools/build_flash.py` (docstring, citing BI1BIF); C4; IC-705 session test results, 22 Nov 2026, claim 7 (the updater writes exactly that layout) | confirmed (literals and emulated update) |
| IC-705 marker set on every update; sector 0 rewritten only when it differs | IC-705 session test results, 22 Nov 2026, claim 7; icom-emu `machines/ic705/notes/firmware-versions-diff.md` §2 (commit `2dc22fc`) | confirmed (emulator) |
| IC-7610 slots used like the IC-7300's: the 1.45 loader compares the marker at `0x187f0000`, selects slot A `0x18010000` / slot B `0x18400000`, LZSS-decompresses the chosen slot to `0x20005000`, and makes no checksum, MD5 or signature check over it | C4; static read of the 1.45 loader, 25 Dec 2026 | confirmed (static) |
| IC-7610 updater writes the inactive slot and switches the marker at `0x187f0000` last; a power cut after 8 of the Main slot's 64 KiB blocks left the marker untouched and the old slot booted; stock 1.45 over a different main image restores a stock slot that boots | an emulator run, 26 Dec 2026, the stock 1.45 file; [update-mechanism.md](update-mechanism.md#ic-7610) | confirmed (emulator) |
| Boot flash parts | icom-emu `notes/ic7300-hardware.md:24`; SQ6EMM `IC9700_FLASH_LAYOUT.md`; SQ6EMM `IC705_FLASH_LAYOUT.md`; IC-7610 Service Manual parts list (PDF page 19) | confirmed |
| IC-7300 resource locator reads the marker | icom-emu `notes/memory-map.md:95-115`; `notes/multi-cpu-images.md:150-152` | confirmed |
| Entry addresses `0x20005050` / `0x20005060` | C6; SQ6EMM `IC9700_FLASH_LAYOUT.md`, `IC705_FLASH_LAYOUT.md`; SQ6EMM ic7610 `README.md` | confirmed |
| Main image MMU tables and regions (IC-7300) | icom-emu `notes/memory-map.md:259-289` | confirmed (live tables in emulator) |
| RTOS per radio | icom-emu `notes/status.md:31`; handover §2; `machines/ic705/notes/bring-up.md:41` | confirmed (7300, 9700), stated by Icom's licence list (705) |
| IC-7300 DSP self-boots from IC902; `DRESD` released at boot | icom-emu `notes/multi-cpu-images.md:88-96`, `:132-139` | confirmed |
| IC-7300 DSP configures the FPGA from IC902 `0x100000` | icom-emu `notes/dsp-protocol.md:174-201` | confirmed (static, DSP code); not seen on hardware |
| IC-9700 FPGA configuration from IC331 via CS2 | icom-emu `machines/ic9700/notes/bring-up.md:81-96` | confirmed |
| IC-705 start-up links | icom-emu `machines/ic705/notes/bring-up.md:45-112` | confirmed (emulator) |
| IC-7610 FPGA-ready wait, CS2 status handshake, SCI and CS1 mailbox bring-up | icom-emu feature/7610-fw `notes/ic7610-emulation.md:15-38`, `:731-748`; `machines/ic7610/hw/cs2_fpga.c:1-25`; IC-7610 session handover, 23 Nov 2026, §2 | confirmed (emulator) for the FPGA-ready wait, CS2 handshake and SCI; the CS1 mailbox as the panel feed superseded (handover §2) |
| IC-7610 SCI peer is IC101, not IC6001 | IC-7610 Service Manual, MAIN 5/11 (PDF page 88), front and display unit sheets (PDF pages 80, 81); see [../links/front-panel.md](../links/front-panel.md) | inferred |
| Bootstrap unchanged across releases | C5 | confirmed |
| IC-7300: erasing the 4 KiB marker sector over JTAG boots slot A; restoring it boots slot B; `jtag_flash.py` writes whole sectors only | IC-7300 session test results, 23 Nov 2026, H6; icom-emu `notes/firmware-update.md`, "Tested in the emulator" (commit `cb58640`) | confirmed (emulator) |
| IC-7300: sector 0 untouched by a stock update; when it changes, written first and the marker committed before the in-write MD5 compare and the DSP/FPGA stage | IC-7300 session test results, 23 Nov 2026, H2 | confirmed (emulator, static) |
| Updaters skip unchanged 64 KiB blocks | icom-emu `notes/firmware-update.md:170-183`, `:429-432` | confirmed (7300 trace and emulator) |
| Bootstrap write is single-copy, recovery needs desoldering | `SQ6EMM-REVIEW.md:99-101`, `:186-196` | confirmed (no other copy exists) |
| Flash "64 MB"/"32 MB" in IC-7300 notes | icom-emu `notes/memory-map.md:119-121`; `notes/multi-cpu-images.md:150` vs `notes/ic7300-hardware.md:24-26` | units error in the former |

Credits: the IC-7300 boot chain is jeskko's work (icom-emu `notes/base-loader.md`,
`notes/memory-map.md`, MIT). The IC-9700 and IC-705 flash layouts and the custom loader are
SQ6EMM's (cited, not copied). The IC-705 slot-B and font addresses come via BI1BIF's traces,
used by the 705 Emulator session. The IC-7300 marker and write-order tests are the 7300 Emulator session's,
made to check VK3TR's HB-7300 (see [../../SOURCES.md](../../SOURCES.md)).
