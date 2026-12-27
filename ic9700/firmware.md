# IC-9700 firmware: container, flash, memory map and releases

One IC-9700 update file (`9700E150.dat`, `9700J150.dat`) carries firmware for five processors in
three MD5-checked domains: the main CPU's bootstrap and slot image (which also carries the front
MCU's firmware, fonts and graphics), the sub CPU's image, and the contents of the second flash
IC331 (the DV DSP's boot loader and program, and the FPGA's bitstream). The main CPU runs from
the boot flash IC181 with two slots and a marker, as all four radios do. The release archive lists 37 regional builds between February 2019 and
August 2025.
The original 31-build corpus booted in the emulator. A later static audit decoded six additional
E-region releases and compared the current E and J downloads against the archived copies. The common pages describe the family mechanisms.

See also: [../common/firmware/container-format.md](../common/firmware/container-format.md),
[../common/firmware/boot-chain.md](../common/firmware/boot-chain.md),
[../common/firmware/update-mechanism.md](../common/firmware/update-mechanism.md),
[../common/firmware/memory-map.md](../common/firmware/memory-map.md),
[../common/firmware/rtos-and-tasks.md](../common/firmware/rtos-and-tasks.md),
[../common/links/multi-cpu-images.md](../common/links/multi-cpu-images.md),
[eeprom.md](eeprom.md), [civ-commands.md](civ-commands.md).

## Current release and complete file map

Icom lists firmware **1.50**, dated **21 August 2025**, for both regions. Both release pages give
Main CPU 1.50, Sub CPU 1.00, Front CPU 1.00, FPGA Program 1.08, FPGA Data 1.00 and DV DSP 1.10
for the radio's Version Information screen. The international release is `9700E150.dat`.
The Japanese IC-9700/IC-9700S release is `9700J150.dat`. Each official ZIP was downloaded again on
29 November 2026. Both files passed ZIP CRC checks and reproduced their archived firmware images. [Icom Global release](https://www.icomjapan.com/support/firmware_driver/4424/), [Icom Japan release](https://www.icom.co.jp/support/drivers/8599/)

| File | Bytes | SHA-256 |
|---|---:|---|
| `9700E150.zip` | 13,707,301 | `ecf6c7729fc9699311a260388d5e6f1bfceaf64bf86022a81d344a3d10f12627` |
| `9700E150.dat` | 15,629,913 | `001f34f2263bddebbf4a277d675918f1d68bef4c96537461d1fc495745ba8bb5` |
| `9700J150.zip` | 13,691,349 | `e4aa012ca554da1db7865845b582ca7790d2f51a4b710a209d0f342b2a46dd9f` |
| `9700J150.dat` | 15,613,952 | `4bbb457f20bfee950ebc6789c64b825de757bba369cfba496c9eba385c14b6ca` |

These are file offsets and lengths. Each span excludes the next span's first byte. Each nonempty
stored domain matched the 16-byte MD5 recorded immediately after it. The Japanese file keeps a
16-byte zero placeholder for its omitted auxiliary group. The map reaches the final model word
with no unassigned trailing bytes (**confirmed**, bytes).

| Part | E1.50 start | J1.50 start | Bytes and contents |
|---|---:|---:|---|
| Header | `0x000000` | `0x000000` | 56 bytes, unit versions and stored/decoded lengths |
| Main domain | `0x000038` | `0x000038` | 8,388,608 encoded bytes, followed by MD5 at `0x800038` |
| Sub-CPU aux group | `0x800048` | — | E only, 14,726 + 1,235 stored bytes expand to 32,768 + 1,288 bytes |
| Aux MD5 / zero placeholder | `0x803ea1` | `0x800048` | 16 bytes |
| IC331 domain | `0x803eb1` | `0x800058` | 7,225,222 encoded bytes expand to 9,258,332 bytes |
| IC331 MD5 | `0xee7e37` | `0xee3fde` | 16 bytes |
| Trailer | `0xee7e47` | `0xee3fee` | 18 bytes, `5.43-E00` / `5.43-J00`, `1.00-000`, model bytes `39 13` |

The descrambled main domain starts with the common 65,536-byte bootstrap, then the slot image.
Its main stream at decoded-domain offset `0x10008` expands to 4,215,604 bytes (E) or 4,215,316
bytes (J). The compressed graphics stream starts at `0x224600` (E) or `0x22454c` (J) and expands
to the same 527,404 bytes in both. The two releases share the bootstrap, font and front-MCU
regions and the complete IC331 image. The main-program region ID differs between E and J, as
described under the updater's checks. E's sub-CPU image and Thumb loader share one descrambler run
and have separate LZSS streams (**confirmed**, static extract and hashes). That image and its
loader (SUB `2.10-E00`) are byte-identical across every global release from E1.32 to E1.50; the
Japanese containers carry no sub image at all.

The decoded IC331 image is byte-identical in the two regions and across the E1.40–E1.50 files
examined. Its SHA-256 is `cee11ce3aa1e112645652ef234c2c6857a2afc3f5808123c0f4d230950840f64`.
The C55x loader begins at `0x000000`, the C55x application at `0x010000`, and the indexed
`ICOM2000` block starts at `0x03fffc`. The eight-byte FPGA tag `32701080` is at `0x0ffff8`.
The bit-reversed configuration region occupies `0x100000` to `0x8d455c` exclusive
(8,209,756 bytes, including its preamble and tail). Its SHA-256 is
`364139ef7f2d81c23303936974ceca4bbec183be9300a2180c04b13c9d70b1e0`.
The FPGA image runs from `0x100000` to `0x8d455c`; the `0xFF` run from `0x8d436c` is its own
495-byte tail, not free space (located from the `.rbf` header's bitstream-size field and verified
by its CRC16, correcting an earlier reading of `0x8d436c` as the last written byte). The region
above it, `0x8e0000`–`0xffffff` (7,471,104 bytes), is smaller than the image, so **no second full
copy fits** — but it is **not free space** either, correcting the earlier "unknown content"
reading: at run time the system soft CPU SPI-reads (opcode `0x03`) the **top four 64 KiB sectors**
(`0xFC0000`, `0xFD0000`, `0xFE0000`, `0xFF0000`) as **four 1,024-byte calibration arrays**, each
with four metadata words at `+0x400`, and an 8-byte identification block at `0x040000`, so those
sectors hold calibration data (OpenHamShack project, 30 Nov 2026 (inverter-aware netlist decode), **confirmed (static)**; the
offsets are software-requested, not a wire trace). The four arrays are **receive gain/AGC-response
linearisation plus detector/meter calibration, one per RF path**: `0xFC0000` = 2 m direct,
`0xFD0000` = 70 cm direct, `0xFE0000` = 23 cm IF (routing bit clear), `0xFF0000` = 23 cm IF
(routing bit set); **both receivers install all four** (OpenHamShack project, 30 Nov 2026 (static analysis); the per-path assignment is high confidence, the
analogue interpretation moderate). The image decodes with no
unknown bits, so it is **not encrypted**, and Mistral round-trips it to a configuration-identical
(and, with an EDCRC fix, byte-identical) image, so a one-word M10K edit changes only its own frame
— the image is editable and re-packable, though **no radio has been shown to accept a modified
image** (OpenHamShack project, 30 Nov 2026).
[Flash layouts](#flash-layouts) gives the subranges. The semantics of individual speech
records, FPGA routes and embedded-memory words remain open.

### Where a new mode would run

| Layer | Confirmed boundary | What remains to establish |
|---|---|---|
| ARM main CPU | The RZ/A1H receives 48 kHz MAIN/SUB decoded audio on SSIF1 and sends modulation PCM on SSIF0. `DX_FMT` reaches SSIF5 for both receivers. `DX_IF` reaches SSIF3 and can replace SSIF0 as the LAN audio source. | Measure the width, de-emphasis, gain and timing of the chosen receive tap before using it for a 4FSK decoder. A receive-only software decoder can be evaluated from recordings before any firmware change. |
| TI C5517 DV DSP | Separate C55x loader and program in IC331. The 1.50 main boot table has 25 loaded sections and enters at byte address `0xA9AC`. RSPI0 carries framed D-STAR commands and data. Separate I²S wires carry DV samples between the DSP and FPGA. | Adding another digital voice mode requires mode-specific framing, error coding and modulation. The disassembled C55x routines and FPGA DV sample boundary need semantic tracing. |
| Cyclone V RF FPGA | Performs the ordinary receive demodulation/filtering and TX modulation. `+0x738` in the CS1 window holds the per-receiver audio gates and processing mutes, watched by the system Nios (see [../common/links/fpga-link.md](../common/links/fpga-link.md)). Previously decoded bitstream 3.27 matched the current extracted configuration bytes. | A stock FM→FM-D test showed no change on the observed FPGA, sub-CPU or DSP interfaces. The standard SSIF0 modulation PCM path still needs a measured transfer function and deviation. Locating space for a new modulation path requires tracing the extracted routes and RAM back to live sample interfaces. |
| STM32 sub CPU and RL78 front MCU | SCIF3 housekeeping and SCIF4 front-panel control, with separate bootloaders. | A baseband sample path has yet to be found on either interface. |

TI's C55x disassembler covers all 25 main boot sections. Boot-table section sizes and load
addresses use 16-bit words. Entry addresses above are byte addresses. The SPI link has 20 valid
commands and a 20-entry reply table. The transport and version handshake are documented.
The meaning of individual sample-format fields and the vocoder/modem algorithm boundaries
still require tracing. [DSP command and sample links](../common/links/dsp-protocol.md)

The prior Mistral comparison pinned FPGA 3.25→3.27 to changes in 137 of 816 M10K blocks while
logic and routing stayed identical. 136 changed blocks are among the 224 width-one memories now
resolved as the code and data of **two** soft CPUs, not one — and the disassembly localises them:
all 136 fall in the **system** core, while the **DSP core is byte-identical** across the step, so
the update is a system-firmware change, not a DSP or filter change. The 136-block count is **not a
rewrite**: it is the signature of a **12-byte relink**. 3.27 (FPGA 1.07→1.08) **deletes one
3-instruction call** present in 3.25 at `0x010081dc`–`0x010081e7` (a call to helper `0x01007ca8`
with argument 3) inside the per-receiver TX/RX state-transition routine `0x01007e24` (reached from
the `+0x738` poller), and everything after it shifts down 12 bytes and is relinked. Over 35,912
words the diff is 1,019 call/jump relocations, 510 address constructions and 141 pointers, with
**zero unexplained differences**; two independent diffs agree (before the deletion point, word
8311 = `0x81dc`, only 342 words differ; after it 3.27[i] == 3.25[i+3] for 14,979 of 16,262 words,
the remainder relocations). The deleted call pulsed a receiver-processing control bit — a
reset-like request (**inferred**; no user-visible feature name is proved). So the 3.25→3.27 step
removes one call and relinks; it is not the near-total rewrite an earlier same-index word diff
reported (OpenHamShack project, 30 Nov 2026 (static analysis)
and internal analysis notes, and the 9700 Emulator session's re-diff, icom-emu `main`
db2a808; **confirmed (disassembly, two independent diffs)**). The two cores are a system-clock-domain core of 5×32
bits (160 blocks; bank mux CMUXHG.121.056.0) and a DSP-clock-domain core of 2×32 bits (64 blocks;
bank mux CMUXVG.058.000.2) — 7×32 in all, as 5×32 + 2×32, with 32 per-bit bank muxes per CPU.
In the 3.27 dump port B is unrouted on all 224 blocks; each block is a writable 32-bit RAM lane
(twelve routed ADDRA inputs, a DATAAIN.0 write input with WREN, a DATAAOUT.0 read output), and
grouping by write-enable gives seven banks of 32 — five system-clock banks and two DSP-clock
banks, so the 160/64 port-A split maps onto the CMUXHG (system) and CMUXVG (DSP) clocks. The two
cores are therefore writable soft-CPU RAMs, 5×32 + 2×32 (for example `M10K.025.072`); bit-lane
numbering follows the shared write-data sources, and whether the lanes are written at run time is
unproven. A further structural trace (OpenHamShack project, 30 Nov 2026 (structural trace),
internal analysis notes) adds that each program-RAM set is **written only by its own
processor's memory bus** — there is no direct ARM, IC331 or cross-CPU write port — and that,
counting the erased lanes too, the fabric provides **8 system-clock + 4 DSP-clock read banks**, of
which the initialised ones are the 5 + 2 above: by role the system core's code sets 0/1/2 and data
sets 3/4, and the DSP core's code set 0 and data set 2. `DATAAIN.4`, shared across all lanes, is
**very likely address bit 12** in width-1 mode (8,192 positions, **inferred**). The organisation is
confirmed structurally by two independent traces — the OpenHamShack project with an independent review, 30 Nov 2026 (via OpenHamShack), and the 9700 Emulator session (icom-emu `main`
3523643, which retracts its own earlier "shared 13-bit port-B" reading). The ISA is now **confirmed
Nios II**: OpenHamShack's reassembly found hundreds of exact Nios II `ret`/`nop` encodings, and the
Emulator session de-interleaved both cores through that lane map and disassembled them with
`nios2-elf-objdump` (icom-emu `main` 4342f78) to clean, coherent Nios II, reproducing the counts
exactly.

The two cores' memory maps are now pinned (confirmed by the Emulator session, 30 Nov 2026,
`main` d57726b; validated by running ~44,000 instructions through `nios2-run` with no bus fault,
which a wrong calibration would not survive). The **system** Nios II has its code at base
`0x01000000`, three contiguous `0x8000` banks in order (set 0 `0x01000000`, set 1 `0x01008000`,
set 2 `0x01010000`); its reset vector is `0x01000000` (an instruction-cache init loop, then a jump
to `crt0` at `0x01000244`), its exception vector `0x01000020` (the standard Nios II context-save
handler), and `crt0` sets `sp = 0x01040000`, `gp = 0x01027ce8`, clears `.bss` over
`0x01023120`–`0x01025314`, then calls `main`; its data region is at `0x01020000` and its MMIO
window at `0x81xx_0000`. A later inverter-aware netlist decode (OpenHamShack project, 30 Nov 2026
(inverter-aware netlist decode)) pins
the rest. The system core's **sets 0–4 cover `0x01000000`–`0x01027fff` contiguously**, and **set 3
holds the code tail, the rodata and the `.data` load image, with set 4 continuing it and carrying
`.bss`** — so the loaded `.data` lives in set 3, which **resolves the open ".data placement"
question** (`crt0` does no `.data` copy because the load image is already mapped). The same decode
pins the **DSP** Nios II: code base `0x00120000`, reset vector `0x00120000`, exception vector
`0x00120020`, startup `0x00120244`, `gp = 0x0013018c`, `sp = 0x0013ffd0`. The `0x81xx` window is
the system core's own view of mailbox X (its parameter/status RAM; the CS1 map below is the ARM's
side of the same store), so it carries parameter words, not an IQ feed. **Still open: the per-bit
bank-mux order** (the owner of CS1 `+0x000`–`+0x3FF` is now resolved as ARM scratch RAM — see the
CS1 window section below). Filter ownership stays open.
[Signal-chain measurements](signal-chain.md), [Mistral bitstream documentation](https://prjmistral.readthedocs.io/en/latest/)

Receive decoding can be assessed from recorded samples. Testing transmit needs a measured
RF waveform. Generated and recorded modem vectors give references for each direction.

### Spoken announcements and the FPGA control path

The 1.50 Main CPU's CI-V announcement handlers at `0x20013b1c` and `0x20013b94` build
speech sequences. The scheduler at `0x200e8c48` selects a one-byte token at
`0x200e8d68` and stores it at speech state `+0x28`. The publisher at `0x200e8bd0` copies
the token into the FPGA parameter shadow at `0x204799dc + 0x5cc + 0x4e × receiver`, with a
one-shot flag, language, speed and level in adjacent bytes. The register builder at
`0x200fde78–0x200fdeb8` writes the token into the desired register word, speed into bit 16,
and sets bit 31 on the language-byte-nonzero branch. The other language branch starts with
bit 17 set and uses the same speed and token insertion. `0x200fd0e0–0x200fd0ec` queues the
word to **CS1 `+0x488` for MAIN or `+0x588` for SUB**. FPGA readback at `+0x740`/`+0x780`
bit 8 reaches shadow `+0x5ce` in `0x20101bec`. The scheduler checks that bit before
advancing.

Independent instruction replay with token `0x52`, language 1, speed 1 and level `0x96`
produced `0x80010052` in both desired words. The stock flush routine queued it to
`0x04000488` and `0x04000588` for the corresponding receiver. This identifies a stock
announcement control interface to the RF FPGA. The record fetch, payload decode and
mapping from language and token to flash records still need tracing. The command transports
a token rather than waveform samples, so it gives no baseband injection path.

The likely announcement bank in IC331 starts at `0x03fffc` with ASCII `ICOM20001000`.
Its directory starts 12 bytes later and has **756 records** of two little-endian 32-bit
fields. The first record's offset (`0x17a0`) is also the directory's byte length.
Record `(offset, count)` refers to `2 × count` bytes at `bank + 12 + offset`. Of 370
populated slots, 286 point to distinct ranges and 285 contain distinct byte strings.
The ranges tile the entire data section through bank-relative `0xa915c` exclusive.
148 populated slot IDs match the IC-7610's bank byte for byte, representing 118 distinct
shared payloads.
[IC-7610 directory and comparison](../ic7610/firmware.md#indexed-data-shared-with-the-ic-9700)

### What the existing audio paths expose

In E1.50 stock ARM code, SSIF5 at `0x200e7584` sends each receiver's 48 kHz input to its
two-reader queue at `0x204ae2f8`. Replay of `0x200e7610–0x200e7650` with 36 synthetic
four-word DMA frames copied only the high 16 bits of words 0 and 1. The other two words
per frame were ignored. Reader 0 runs CTCSS/DTCS before the ARM's AF gate and reader 1 feeds
the RTTY FFT. That makes it a candidate for pre-squelch software decoding.
Icom names this net DX_FMT at IC101 E20/P2_6. The pin-mux and DMA routes were reproduced by replaying the stock initializer. The RF-side filter remains open. SSIF0 sends
CPU-generated modulation PCM such as playback or selected LAN audio to the FPGA. The trace
ends at that PCM boundary. Icom's stock feature list has no 9600-bps packet mode, and Icom
explicitly excludes it in its IC-9700 FAQ.
[Icom FAQ](https://www.icom.co.jp/support/personal/faq/?category=1&class=1&genre=15&pg=6&subcategory=6&type=), [Signal-chain analysis](signal-chain.md)

### The CS1 window structure and the FPGA bulk-DMA path

A structural trace of the FPGA 3.27 netlist, cross-checked against the service manual, and a
static read of the ARM E1.50 image (identical in SQ6EMM's v14) give the shape of the CS1 window
and of the one DMA path the main CPU keeps to the FPGA (OpenHamShack project, 30 Nov 2026,
internal analysis notes).

- **The window is 8 KB, and writes land on WE1 only.** The FPGA decodes a single 8 KB window at
  CS1, from address lines A10–A12. A1–A12, CS1, RD, WE1 and BCLK are inputs; RZ_D0–D15 are
  bidirectional 3.3 V LVTTL 16 mA drivers behind one shared output enable; RSV1/RSV2 are
  open-drain inputs; FC_DREQ (ball G12) and CPLD_WAIT (ball C13) are outputs. **RZ_WE0 (ball B20)
  has no logic behind it**, so the FPGA takes writes on WE1 alone. Earlier editions read this as
  the reason the firmware never writes FPGA registers over CS1. **Corrected 11 Dec 2026:** the
  CPU does store to the mailbox-X parameter words over CS1 (the parameter protocol below depends
  on it), and traced execution of E1.50 shows stores to 68 CS1 addresses, including `+0x008` at
  boot (**confirmed (static)**). Only the fabric's control registers and the other serial-bus
  chips are written by bit-banging port 10
  ([../common/links/fpga-link.md](../common/links/fpga-link.md), "Writing the FPGA").
- **Each read is a per-bit mux, not a FIFO, and the window is now mapped.** A10–A12 select, one
  LUT per RZ_D bit, among mailbox X (`M10K.087.112/114`, a 512×16 dual-port RAM, CPU side addressed
  from A1–A9 and clocked by BCLK, FPGA side in the system clock domain), a second mailbox R2
  (`M10K.094.113/114`, 1024×16, from A1–A10, in the DSP clock domain) and readback registers.
  **Nothing advances a pointer on a read: there is no read-side FIFO.** A later inverter-aware
  netlist decode (OpenHamShack project, 30 Nov 2026 (inverter-aware netlist
  decode)) **supersedes the earlier "mailbox X answers offset 0"
  reading** and places the four quarters of the 8 KB window: **`+0x000`–`+0x3FF` is ARM scratch
  RAM** (resolved — see the bulk-DMA note below); **`+0x400`–`+0x7FF` is mailbox X**, the
  system soft CPU's parameter/status RAM — so the ARM "receiver registers" and mailbox X are one
  dual-port store (the identity at `+0x7ec`, version at `+0x7f0`, audio gates and mutes at `+0x738` and the
  announcement words at `+0x488`/`+0x588` all sit inside it, and stay as read); **`+0x800`–`+0xFFF`
  is mailbox R2**, the DSP soft CPU's scope interface (the two scope units at `+0x800` and `+0xC00`
  live here); and **`+0x1000`–`+0x1FFF` is unassigned** (**confirmed (structural)**; the `+0x000`
  quarter now resolved as ARM scratch RAM, below).
- **FC_DREQ is software-set, not a hardware flag.** G12 drives the CPU's P1_8/DREQ0, but inside
  the FPGA it is one bit of a software-written output port in the system domain, beside DARST,
  DATXE, DASLP, RTAD, RTBD and CPLD_WAIT. It is not a FIFO flag, a counter or a divider; its
  cadence is set by the soft CPU's code, not by sample arrival.
- **No raw-sample route exists.** The mailboxes' FPGA side is fed from the DSP-domain processing
  chain — DSP multipliers and self-accumulating buffers — and the shortest path from an ADC input
  to a mailbox is 38 or more cells. **There is no structural raw-sample (I/Q) route from the ADC
  to the CPU bus.** So raw I/Q cannot be taken off the IC-9700 over the CPU/CS1 bus whatever the
  firmware does; this is the hardware counterpart to the finding that the LAN "I/Q" stream is two
  receivers' demodulated audio ([signal-chain.md](signal-chain.md)).
- **One bulk-DMA path, opened at power-on and never re-steered — one block-mode transaction.**
  On the ARM side, `fpga_bulk_dma_init` (E1.50 `0x2006c538`) has exactly one caller, `0x2006b1f8`
  on the power-on path, and `fpga_bulk_dma_stop` (`0x2006c6cc`) exactly three (`0x20068e60`,
  `0x200697b4`, `0x2006bb60`), each just before a power-off or standby path. A decode of the DMAC
  registers (independent review, 30 Nov 2026 (via OpenHamShack),
  and independently the 9700 Emulator session) shows `CHCFG0` selects **block mode** (TM=1;
  DMS=REN=RSW=RSEL=0), a fixed source with 16-byte source transfers (SDS) and an incrementing
  destination with 128-byte destination transfers (DDS). In block mode **one accepted DREQ runs
  the whole 40,000-byte transaction**, and nothing re-arms ch0 (the `CHCTRL` command bits read as
  zero, and REN=0), so the transfer is **at most one block per power-on, not a periodic stream** —
  not the 2,500 handshakes a per-DREQ reading would imply. With the source address fixed and CS1
  16 bits wide (`CS1BCR`), the external bus repeats offsets 0–14 (0, 2, … 14) 2,500 times; those
  offsets fall in the `+0x000`–`+0x3FF` quarter, which is now resolved as **ARM scratch RAM**
  (`M10K.072.114` + `M10K.087.113`, 512 halfwords, both ports ARM-facing — written from `RZ_D`,
  addressed by `RZ_A1`–`RZ_A9`, clocked by `RZ_BCLK`, selected when `A12`–`A10` = 0; nothing else
  writes it, no soft CPU or sample producer). So **the one-shot bulk DMA simply reads back the
  ARM-written scratch halfwords at offsets 0–14**; ch6 then copies the on-chip block into SDRAM
  `[0x0c2d99c0, 0x0c2e3600)`. **There is no runtime reconfiguration and no command path** that
  re-opens or steers it. Because `+0x000` is ARM scratch, the ARM's `+8` (init) and `+4`
  (completion) writes into this region are **scratch markers, not Nios commands or acks** — this
  supersedes any reading of `+8`/`+4` as soft-CPU commands/acks, or of a `0x55` ack handed to the
  FPGA (OpenHamShack project, 30 Nov 2026 (static analysis);
  **confirmed (structural)**).
- **The two 40,000-byte buffers, and who does not read them.** The literal pool names two
  40,000-byte buffers, one on-chip at `0x204671e0` (the block is `[0x204671e0, 0x20470e20)`) and
  one in SDRAM at `0x0c2d99c0`, each referenced exactly once, in E1.50 and in v14 alike. **No code
  reads either buffer.** The review specifically **excludes** the candidate consumers: the VDC5
  framebuffers (`0x2086f000` / `0x208aec00`), OpenVG's region (`0x2080d000`–`0x2086f000`), the
  Ethernet descriptors and buffers (`0x2080c000`, `0x20558e80`), SD recording (whose allocation
  starts at `0x0c2e3600`, exactly the end of the bulk copy) and USB/JCU/ROMDEC. The
  **display/framebuffer hypothesis is specifically contradicted** (the live layer-2 setup points
  at the on-chip frames, and the FPGA source address does not walk an image). Port-10 bus updates
  are **not** paced by bulk completions: the normal port-10 job path (`0x20102628` → `0x201023a8`)
  runs on its own. With the `+0x000` quarter resolved as ARM scratch RAM, the buffers hold the
  read-back of the ARM's own scratch halfwords, so the path is a scratch read-back rather than a
  sample or image feed ([../common/firmware/memory-map.md](../common/firmware/memory-map.md)).

### The ARM ↔ soft-CPU parameter protocol

How the ARM drives the system soft CPU through mailbox X is now read statically (OpenHamShack
project, 30 Nov 2026 (inverter-aware netlist decode),
internal analysis notes):

- **It is a parameter interface, not a command interface.** The system Nios II polls the low
  nibble at ARM `+0x73c`; when it changes, it compares 206 parameter words against a shadow, calls
  a per-word handler for each that moved, and reflects the nibble back at `+0x7e8` as the ack. So
  the ARM changes parameter words and raises the nibble; **there is no general opcode/command
  interface.** Example parameter words: `+0x420`/`+0x520` per-receiver tuning (updating the
  `0x8150xxxx` instance); `+0x440`/`+0x540` passband and coefficient builders; `+0x444`/`+0x544`
  mode-dependent processing; `+0x4e0`/`+0x5e0` a calibration/measurement state machine; `+0x738`
  (the per-receiver audio gates and processing mutes) polled separately (**confirmed (static)**).
  The full meaning of `+0x7e8` above its low nibble is **unknown**, and whether a sequence mismatch
  is ever flagged back to the ARM is **open**.
- **The tuning write, read out in full.** The `+0x420`/`+0x520` handler is routine
  `0x0100735c(0/1)`, which programs the two receiver instances at Nios `0x81500000` (MAIN) and
  `0x81508000` (SUB): from mailbox-X `+0x320`/`+0x324` plus the receiver's signed 13-bit offset it
  writes an 8-bit coarse field at instance `+0` and a masked 26-bit residual at `+4`. Its
  argument 2 is a **common-processing branch** (`0x8140xxxx`, X `+0x328`), **not a third
  receiver**; the passband builders write a section record at receiver `+0x1868` (OpenHamShack
  project, 30 Nov 2026 (static analysis); **confirmed
  (static)**).
- **The DSP soft CPU services the two scope units in mailbox R2.** It takes a request at `+0x0c`,
  returns a response at `+0x10` and writes 475 bytes at `+0x40` — the same figures the ARM's scope
  reader uses ([signal-chain.md](signal-chain.md)) (**confirmed (static)**).
- **No code loader, and no sample copy into the mailboxes.** A bounded static search found **no
  code loader** for either soft CPU — their code lives only in the bitstream, not loaded at run
  time — and **no ADC, mixer-IQ or IF copy** into mailbox X or R2. This reinforces the existing
  "no structural raw-IQ route to the CPU bus" finding ([signal-chain.md](signal-chain.md)) (bounded
  static finding).

### CS1 window and mode state read on a real radio (3 Dec 2026)

A second radio session (a real IC-9700 (E1.50), 3 Dec 2026 (OpenHamShack)) read live values in
the CS1 window and the main CPU's mode state:

- **Two more CS1 readback registers.** CS1 `+0x720` reads **MAIN's applied frequency in Hz**, and
  CS1 `+0x74c` is the **FM noise-squelch input** — live in FM, reading `0x3f` in SSB. Both are
  FPGA → ARM readback registers in the window's mailbox-X quarter (**confirmed (radio)**).
- **A DV-mode mailbox-X snapshot.** In DV mode the mailbox-X parameter words read CS1 `+0x440` =
  `0x80270000`, `+0x444` = `0x00001000` (the mode-dependent-processing word; FM reads `0x0c`/`0x0b`
  here) and `+0x448` = `0x0000ff00`. These are the snapshot values for that mode, confirmed on the
  radio (**confirmed (radio)**). `+0x440` = `0x80270000` is FM FIL1's passband, not a DV marker: only
  `+0x444` = `0x1000` marks DV (clarified 10 Dec 2026; see "MAIN's mode words" below). `+0x440`/`+0x444` are the passband/coefficient and mode-processing
  words of the ARM ↔ soft-CPU parameter protocol above.
- **More readback on the radio (10 Dec 2026).** With MAIN in FM FIL1 on 145.300 MHz and SUB off,
  an OpenHamShack image read the following at receive attach (**confirmed (radio)**):
  - CS1 `+0x7ec` holds the ASCII text `Icom`, an identity word;
  - the parameter nibble `+0x73c` and its ack `+0x7e8` both read 1;
  - port-10 select-1 read `0x228c`, the 2 m rest value, and select-2 read `0x04`. **Tied to the
    mode table (12 Dec 2026):** `0x228c` is the FM row of select-1's per-mode words, traced in
    stock E1.50 ([signal-chain.md](signal-chain.md)). On 12 Dec 2026 an OpenHamShack image read
    stock's select-1 shadow at `0x204109d2` as `0x228c` with the radio in FM (mode index 7), which
    matches that row (**confirmed (radio)**). The image ran after an earlier OpenHamShack image,
    and the shadow holds the last word stock sent;
  - the CPLD latch at CS2 `0x08000000` read `0x39`, its receive rest value on 2 m.
- **The mode/filter byte at `0x2047a42b`.** This main-CPU RAM byte holds the current mode in its
  high nibble (`0x80` means high nibble 8 = DV) and the filter in its low nibble, and **the filter
  nibble is 0-based** — so `0x10` is USB FIL1. The high-nibble reading was seen in DV on the radio;
  the 0-based filter nibble is read from E1.50 firmware and matches the radio (**confirmed
  (static/radio)**). The full mode numbering, from traced execution of E1.50 with modes set by CI-V
  `06` (10 Dec 2026; **confirmed (static)**): LSB 0, USB 1, CW 2, CW-R 3, RTTY 4, AM 6, FM 7, DV 8.
  DV 8 and FM 7 are also **confirmed (radio)**: on 10 Dec 2026 the byte read `0x70` with MAIN in
  FM FIL1 on 145.300 MHz, and the data flag beside it at `0x2047a42c` read 0. 5 is presumably RTTY-R (**inferred**, not captured). SUB's byte is
  `0x2047a424`, with copies at `0x2047a432`, `0x2047a440` and `0x2047a44e`; setting SUB's mode
  leaves MAIN's byte alone. Near `0x2047a482` the SUB records appear to hold the FIL1 widths as
  little-endian 16-bit Hz: FM 15000, SSB 3000, CW 1200, RTTY 2400, AM 9000 (**inferred**). These
  match Icom's default FIL1 widths.

### Receive controls: what stock writes (E1.50)

Each receiver's control words sit in CS1 at `+0x400 + 0x100·r` (r = 0 MAIN, 1 SUB). They are
write-only, so stock keeps shadow copies in RAM. Stock flushes changed words in a fixed order, word
`+0x400` first, and ends each batch with the `+0x73c` commit (**confirmed (static)**, read from the
code). The values below are for MAIN; SUB is `0x100` higher.

| Control | What stock writes |
|---|---|
| AGC FAST/MID/SLOW, AGC time | `+0x448` = RF gain << 8 \| (T−1)&15, with `+0x400` bit 8 = (T ≠ 0). T is the time index in SSB/CW/RTTY; in AM it is 0 for index 0, otherwise index + 2; in FM/DV/DD it is fixed at 1 |
| NB on | `+0x400` bit 14, in SSB/CW/RTTY/AM |
| NB level, width, depth | `+0x44c` = depth << 16 \| raw width << 8 \| raw level |
| NR on, level | `+0x400` bit 13; then `+0x48c` = level >> 4 (0–15) while NR is on; with NR off `+0x48c` keeps its last value. The same handler serves every mode, FM and DV included: no NR word depends on the mode, and toggling NR moves only these two. CI-V `14 06` reads back 16·L + 8 |
| Auto notch | `+0x400` bit 12 set, bit 6 clear |
| Manual notch | `+0x400` bit 6 set, bit 12 clear; `+0x450` = position, width and sideband, from the knob position, mode and CW pitch |
| P.AMP (internal and external), ATT | Not FPGA words: bits in the port-10 select words, one set per band, plus a gain-compensation word at `+0x454`. ATT forces the internal preamp off |
| Twin PBT | Only the passband word, `+0x440` (SUB `+0x540`), then the commit. See "Twin PBT" below |
| RIT | No FPGA register. The RIT amount is added in Hz to the receive frequency sent to the sub CPU as BCD, changing only the bytes that differ: at 145.000 MHz, +1.20 kHz sends `FC 03 12 FE` and −0.50 kHz sends `FC 01 44 99 95 FE`. Changing the amount while RIT is off sends nothing. `+0x420` and the FPGA's mailbox offset field are not written CI-V `21 00` sets the amount (BCD magnitude, sign byte 00 = +, 01 = −), applied only while `21 01` has RIT on. SUB in Dualwatch behaves the same way, though the trace had MAIN and SUB on the same dial frequency, so SUB's own record is not separately shown (**confirmed (static)**, traced execution, 16 Dec 2026; packer `0x20104e94`) |

All rows are **confirmed (static)**. The P.AMP and ATT select bits are also confirmed on a real
radio for MAIN on every band, and the NR, NB and auto-notch enable toggles (`+0x400` bits 13, 14
and 12) were confirmed on a real radio on 16 Dec 2026; the AGC gain/time word `+0x448` was not, and
stays **confirmed (static)** only. The control-word order matters: `+0x400` before the word it enables,
then the commit. Unrelated fields must be preserved, because `+0x400` is shared with transmit state.

**NR at level 0 rings in FM** (**confirmed (radio)**, OpenHamShack's replacement firmware driving
the stock FPGA, 19 Dec 2026). With NR on at L = 0, a weak FM signal produced a steady tone; at
L = 4 the same signal was clean. `+0x48c` reads 0 after power-up until something writes it, so a
replacement that enables NR without first setting a level gets L = 0. Level 0 is also a valid menu
setting on stock, which should then behave the same (**inferred**; not tried on stock).

**The scope during transmit** (**confirmed (emulator)** for what is shown here). SET `0187`,
"Scope during Tx (CENTER TYPE)", is the byte `0x204815fa`. Stock writes the scope control word
CS1 `+0x800` from `0x200fc5ec` at key-up and unkey and when a scope setting changes (a change of
sweep speed writes it at once; setting the value it already has writes nothing), and the word
holds its last value in between. Its fields, from the composer `0x2010367c` (which keeps a copy at
`0x204b7bc0`), are the routing in bits 31:30, video bandwidth from bit 7, an acquisition select in
bit 5, sweep speed in bits 4:3 (0 FAST, 1 MID, 2 SLOW, in the menu's order; **confirmed (emulator)** with `27 1A`), and restart, transient and hold flags in bits 2, 1 and 0
(**confirmed (static)**). The transient flag is set briefly at every edge and is clear in the settled word,
so it does not mark transmit. Transmit shows in the routing bits instead: they read 2 while keyed on
every band (`0x80000028` at MID sweep speed, `0x80000020` at FAST, which is the default), and on unkey return to
a per-band idle value, 0 on 2 m and 23 cm and 1 on 70 cm (**confirmed (emulator)** on all
three). The idle value follows the receive context, not the band alone: with MAIN on 23 cm and a
Dualwatch SUB on 2 m it is 1 (`0x40000028` idle and after unkey). The routing 2 is put together
in a register just before the bus write; the RAM copy at `0x204b7bc0` keeps the idle routing
throughout and never holds 2. **With the SUB scope shown** (selected with `27 12 01`, which has an
effect only with dualwatch on), MAIN's `+0x800` holds `0x0000002a`, bit 1 set for hidden, and
SUB's scope word at `+0xc00` goes `0x40000026` → `0x40000020` as it comes on (**confirmed
(emulator)**, held for about 10 s). Keying then writes neither word: routing 2 appears only when
the MAIN scope is shown. An earlier reading gave the SUB-scope idle as `0x0000002c`, with keying
and unkey as for MAIN. It came from runs that sent `07 D1`, which changes the operating receiver
and never switches the scope, and it is withdrawn (corrected 25 Dec 2026). `0x2c`, with bit 2
set, does appear on `+0x800` just after a `07` receiver select, with dualwatch on or off; that
bit 2 marks a processed receiver select is **inferred**. The distinct values written at each edge
are (**confirmed (emulator)**, MID sweep speed):

| Edge | Stores, in order | 23 cm example |
|---|---|---|
| Key-up | idle routing with the transient flag, then routing 2 with the flag, then routing 2 settled | `0x0000002a`, `0x8000002a`, `0x80000028` |
| Unkey | idle routing with the transient flag, then idle routing settled | `0x0000002a`, `0x00000028` |

On 70 cm the idle words are `0x4000002a` and `0x40000028`. In the emulator's
clock the gaps between stores ran from about 1 ms to 150 ms and differed from
one cycle to the next, which suggests they follow the scope's refresh rather than
a fixed width; the emulator's clock is not the radio's, so the real durations are
**unknown**. The capture records each
change of value, so whether stock then rewrites the settled word unchanged is
**unknown**. The varying gap before the routing-2 store fits a wait for the next scope
refresh rather than a fixed delay (**inferred**). What the idle value means, and why 70 cm differs, are
**unknown**. Bit 3 is set at MID sweep speed and bit 5 is always set. Keyed, Dualwatch does not move
the routing, which is 2 in every case seen; idle, it can (above). The companion word `+0x80c` is a free-running count of scope refreshes. Setting `0187` changed none of these
words, and no code found reads its byte, so what it controls, and what the scope shows while
keyed, are **unknown**.

**The OVF indicator** (**confirmed (static)** for the path; its meaning **inferred**). Bit 31
of the FPGA status word `+0x744` (MAIN; `+0x784` SUB), whose low 10 bits are the calibrated
relative signal level, drives the OVF icon and the CI-V reading. It is copied from bit 31 of a
word the receive soft CPU publishes (`R+0x5800`). Whether that bit comes from the ADC's own
overflow outputs (the pair `OVF_N`/`OVF_P` on balls Y14/Y15, both connected to the FPGA: **confirmed (manual)**, IC-9700 Service Manual, sheet 10-11, PDF page 84) or from a clip computed on the samples,
and its threshold on a radio, are **unknown**.

**Twin PBT** (**confirmed (static)**: the documented passband formula matched every one of 236
word writes and 358 CI-V read-backs, across USB, LSB, CW and AM and FIL1–3, in traced execution of
E1.50, 16 Dec 2026).
- **Step:** h = 50 Hz in SSB, CW and RTTY, 200 Hz in AM. One detent is one CI-V step, 2 field units
  (8 in AM).
- **CI-V mapping:** level v maps to `p = floor(v·(2n+1)/256) − n − b`, where `n = floor(W/2h)` for
  filter width W. In CW with W ≥ 600 Hz, `b = floor((W−600)/2h)`, otherwise 0. Reading back returns
  the quantised step.
- **Symmetric:** PBT1 and PBT2 are interchangeable; the higher of the two sets the low edge.
- **CW default:** stock stores 0, not the CI-V centre, so a wide CW filter sits b·h above the pitch.
  That is why CW at 3.0 kHz reads `0x014c0084` against the `0x014c003c` default.
- **Storage:** per band, mode group and filter, not per receiver. USB and LSB share; data, CW and RTTY
  are separate. Mode, filter and band changes never reset it. SUB on 70 cm uses the 70 cm values
  through its own word at `+0x540`.
- **PBT clear:** not yet confirmed (**unknown**).

### How stock decides squelch (E1.50)

Read from the code of E1.50 and FPGA 3.27, with bounded execution (**confirmed (static)**, 4 Dec
2026). Stock writes no squelch threshold to the FPGA: the decision is made in main-CPU software,
which then drives only the gate, `+0x738` bit 0, plus the select-1 squelch bit and the front lamp.

- **The noise word.** The system Nios (`010027bc`) reads a raw 24-bit noise count from receiver
  `R + 0x5808` (`R = 0x81500000 + rx·0x8000`). It scales the count by one of three laws, chosen by
  the FM filter width (`(raw−100)·0.2`, `(raw−95)·0.5` or `(raw−60)·0.7`), clamps it at 127, and
  publishes the average of the last two samples. It goes to CS1 `+0x74c` (MAIN) / `+0x78c` (SUB),
  payload in byte 0 and a sequence number in byte 1. Higher means noisier; in SSB the word stays
  at `0x3f`. The main CPU reads it on each new sequence (`0x200fc814`), keeps a ten-slot ring,
  smooths it (`0x20101f30`, `0x20101ef0`), and shifts it right by 6 before comparing.
- **From the knob.** The RF/SQL ring's byte `v` (front register `0x1d`) is used unscaled. RF gain
  is `(max(v,1)−1)·255/101` below `v` = 102 and 255 above it. The internal SQL level is 0 below 102
  and `(min(v,254)−102)·255/152` above, stored at `0x20410620` (SUB `0x20410621`), so 12 o'clock
  is the split. With the knob set to Auto, AM/FM/DV take the knob as squelch with RF fixed at 255.
  SSB, CW and RTTY take it as RF gain with SQL fixed at 0, so they are never squelched.
- **The decision** (`0x200997f0`):
  - SQL 0–41 is open.
  - SQL 42–84 is noise squelch: open when the noise is at or below a filter-specific threshold,
    interpolated over 43 steps (`0x200995d0`).
  - SQL 85 and above also requires the calibrated signal to be strictly above
    `(SQL−85)·16383/170` (`0x20099a90`).
  - Noise squelch exists only in FM and DV. Its table, at `0x2030a6ae` in E1.50, has one entry per
    FM filter, plus three more for DV, and no SSB, CW or AM rows. Other modes therefore get
    signal squelch only. The threshold falls linearly from the SQL-42 endpoint to the SQL-85 endpoint,
    `thr = e0 − (e0−e1)·(sql−42)/43` with integer division, and the squelch opens when the smoothed
    noise is at or below `thr` (**confirmed (static)**, 11 Dec 2026).
  - The smoothed noise compared is the published 0–127 byte scaled by about 4, so 0–507 (`0x200995bc`,
    state >> 6). The smoother (`0x20101ef0`) is a first-order filter, keeping about 0.98 of its state on
    each half-sample step. It starts at the closed side (**confirmed (static)**).
  - The calibrated signal is the S-meter scale, interpolated from the radio's three S-meter
    calibration points: 0 = S0, 8191 = S9, 16383 = S9+60 dB (`0x200996f0`; **confirmed (static)**).
- **Hysteresis.** Once open, the noise threshold is raised by an allowance of 32 counts for the FM
  filters. While closed, the signal threshold is raised by 364. There are no open or close timers:
  the debounce is the averaging plus these allowances.

Raw-count units, per-band noise floors and the signal level at which the squelch opens at the
antenna are not yet measured (**unknown**).

### MAIN's mode words (read on a real radio, 2 Dec 2026)

Three mailbox-X words set MAIN's mode: `+0x420` (the processing or tuning offset), `+0x440` (the
passband) and `+0x444` (the processing case, a byte in bits 15:8). These are E1.50's values for
MAIN, read on a real IC-9700 on 2 December 2026, with FIL1 throughout and FIL3 for FM-N (OpenHamShack
firmware, MAIN mode table, commit `08e4671`; **confirmed (radio)**):

| Mode | `+0x420` | `+0x440` | `+0x444` |
|---|---|---|---|
| USB | `0x00000000` | `0x41400078` | `0x0000` |
| LSB | `0x00000000` | `0x61400078` | `0x0100` |
| CW | `0x00001da8` | `0x014c0084` | `0x0200` |
| AM | `0x00000000` | `0x008c00b4` | `0x0a00` |
| FM | `0x00000000` | `0x80270000` | `0x0c00` |
| FM-N (FIL3) | `0x00000000` | `0x80170000` | `0x0b00` |

DV uses case `0x10` (`+0x444` = `0x00001000`) on FM's passband (see the snapshot above). The FM
FIL1 row was read again on the radio on 10 Dec 2026, in MAIN FM FIL1, by an OpenHamShack image at
receive attach: `0x00000000`/`0x80270000`/`0x00000c00` (**confirmed (radio)**).

Traced execution of stock E1.50 (10 Dec 2026, MAIN, FIL1, SUB off; **confirmed (static)**, not yet
read on the radio) agrees with every row above, with CW at the stock default width. It adds:

| Mode | `+0x420` | `+0x440` | `+0x444` |
|---|---|---|---|
| CW (stock default) | `0x00001da8` | `0x014c003c` | `0x0200` |
| CW-R | `0x00000258` | `0x214c003c` | `0x0300` |
| RTTY | `0x0000084d` | `0x21680088` | `0x0400` |

SUB uses the same values in its own words, `0x100` higher (`+0x520`/`+0x540`/`+0x544`/`+0x548`): SUB
USB is `+0x540` `0x41400078`, `+0x544` `0x0000`, `+0x548` `0xff07`, and SUB FM is `0x80270000`/`0x0c00`/`0xff00`
(**confirmed (static)**).

**DV mode change** (traced execution of E1.50, 10 Dec 2026, at 145.000 and 438.700 MHz alike;
**confirmed (static)**): FM → DV writes `+0x404` = `0x38000`, `+0x444` = `0x1000` and `+0x620` =
`0x01100003`. DV → FM writes `+0x404` = `0x8000`, `+0x444` = `0x0c00` and `+0x620` = `0x010c0003`. The
mode byte goes `0x70` → `0x80`. `+0x440` stays at FM's passband.

The DV → FM exit, step by step (**confirmed (static)**, observed by traced execution of E1.50
with Icom's DSP image, 12 Dec 2026). DSP_PD (CS2 `+0x0` bit 3) stays low while stock writes
`+0x404` = `0x8000`, `+0x444` = `0x0c00` and `+0x620` = `0x010c0003` and commits through `+0x73c`.
It then sends the DSP op `0x01` (FM) by DMA, with MISO idle at `0xff`, waits for the request line
(CS2 `+0xa` bit 1), clocks two PIO `0xFF` dummies and takes a 4-byte reply `04 02 00 00` and its
`ff` by DMA. **DSP_PD goes high last**, in one rising edge, about 0.83 ms after the `+0x73c`
commit. Stock rewrites CS2 `+0x0` from its shadow every 0.5 ms throughout. The DSP side of this
exchange is on [../common/links/dsp-protocol.md](../common/links/dsp-protocol.md).

**DATA modes** (traced execution of E1.50, 10 Dec 2026; **confirmed (static)**). The flag at
`0x2047a42c` is the data flag: 00 off, 01 on, the same for D1–D3. In SSB, DATA clears `+0x440`
bit 30 (USB `0x41400078` → `0x01400078`, LSB `0x61400078` → `0x21400078`) and changes `+0x620` from
`0x03` to `0x21`. FM-D and AM-D change no FPGA word, which agrees with "FM-D sends nothing" in
[signal-chain.md](signal-chain.md).

A fourth word, `+0x448`, also follows the mode: USB `0xff07`, CW `0xff03`, AM `0xff0b`, FM `0xff00`
(**confirmed (static)**). Its meaning is now read (**confirmed (static)**, observed by traced
execution of E1.50, 11 Dec 2026): bits 3:0 are an **AGC index** (`0x7` USB, `0x3` CW, `0xb` AM,
`0x0` FM), and bits 15:8 the **RF gain** from the RF/SQL knob, `0x00` with the knob at 0, `0x9f`
at 64 and `0xff` from 128 upwards (the squelch half of the knob). SUB's `+0x548` has the same
layout. The value read on the radio in DV, `0x0000ff00` (above), is FM's AGC index with full RF gain.
Corrected 11 Dec 2026 from "meaning unknown".

`+0x620` carries the mode too (**confirmed (static)**, observed by traced execution of E1.50,
11 Dec 2026): bits 23:16 repeat the `+0x444` case (`00` USB, `01` LSB, `02` CW, `03` CW-R, `04`
RTTY, `0a` AM, `0c` FM, `10` DV), and the low byte is `0x03`, or `0x21` with DATA on in SSB. That
is the change the DV and DATA paragraphs above record.

**Caution: the passband word is not a constant.** Its edge fields, bits 24:16 and 12:0, follow
the radio's own filter-width and PBT settings, which are user settings. On this radio CW FIL1 reads
`0x014c0084`, where the stock default is `0x014c003c`. The difference is the PBT offset that a wide CW
filter carries (see "Twin PBT" below), not a different mode. Only bits 31:25 and 15:13 belong to the mode
itself. Bit 29 is the sideband reversal (the only difference between USB and LSB), bit 31 the
narrow width/shift format and bit 30 a shape input (**inferred**, from fitting the values). The
`+0x444` case is the same for FIL1, FIL2 and FIL3; only the passband changes with the filter.

FIL2 and FIL3 values for USB, LSB, CW and AM come from traced execution of E1.50 at 145.2 MHz,
not from silicon (**confirmed (static)**):

| Mode | FIL2 `+0x440` | FIL3 `+0x440` |
|---|---|---|
| USB | `0x414c006c` | `0x41580060` |
| LSB | `0x614c006c` | `0x61580060` |
| CW | `0x800a0078` | `0x80050078` |
| AM | `0x00c80078` | `0x0104003c` |

Bit 15 of `+0x420` selects MAIN's ADC input. It is set for MAIN on 70 cm, and for MAIN on 23 cm
while SUB is on 2 m (traced execution of E1.50, 5 Dec 2026; **confirmed (static)**). Leaving the
bit wrong blanks the 70 cm scope.

**SSB has been received on silicon by replacement firmware.** An earlier OpenHamShack build used
these words to put MAIN into USB on Brian's IC-9700 and monitored the 2 m beacon in Northern
Ireland. It also compared stock's S-meter on the beacon with its own reading, on 3 December 2026
(OpenHamShack firmware commit `385b949b`; **confirmed (radio)**). On 10 Dec 2026 a later
OpenHamShack build switched MAIN from FM to USB on the radio and received the beacon at 144.481 MHz
with clean audio. It had already received FM on 2 m with the `+0x738` bit-0 gate open, with a raw
S-meter of 45–70 (**confirmed (radio)**).

## What the update file carries

| Domain | Decoded size | Goes to | How it gets there | Changed in |
|---|---|---|---|---|
| main (`0x800000`) | 64 KiB bootstrap + `0x7f0000` slot | IC181, the slot not running, only the 64 KiB sectors that differ; sector 0 only if it differs | the SD updater | every release (the bootstrap never) |
| ↳ inside the slot | main image (LZSS), graphics pack (LZSS, behind it), front-MCU firmware at `+0x3e0000`/`+0x3e4000`, TrueType fonts at `+0x3f0000` and `+0x7e0000`, a bitmap at `+0x7ec000`, slot tag in the last 16 bytes | the front MCU, over SCIF4, through its bootloader: at power-up from the running slot if its version differs, or from the new slot during an SD update if the file's front version differs (never the case in an official file) | main CPU | main image and graphics only; front MCU, fonts and bitmap never |
| aux 1 + aux 2 (32 KiB + 1,288 B) | Cortex-M0 flash image (STM32 vectors) and a Thumb RAM loader | the sub CPU on SCIF3 (IC311, STM32F030: inferred from the schematic and the vectors) | the main CPU, through the sub CPU's bootloader (`sub_cpu_update`, E1.50 `0x2005dca4`): aux 2 first as a RAM loader, then aux 1 in 256-byte frames; only if the sub CPU's version differs | never; absent from J files |
| aux 3 "big" (about 8.8 MB) | IC331's contents | IC331, for the DV DSP and the FPGA | the main CPU, compare-before-write per 64 KiB: the DSP part (below `0x40000`) only if the DV DSP's version differs, the speech data and FPGA part (from `0x40000`) only if the FPGA's does | DV DSP and FPGA parts at most releases (table below) |

The descrambling and LZSS are the generation-2 scheme in
[../common/firmware/container-format.md](../common/firmware/container-format.md). On the IC-9700
the KEY is a constant (`0x2b`, so the counter starts at `0x0d`) and the **initial feedback byte**
of each domain is the byte sum of a version string from the file: the trailer's main version for
the main domain, the sub-CPU string for aux 1+2, the FPGA version for aux 3. That rule matches
the original 31 files and the six newly checked E builds, and is read from the updater's code.

### The updater's checks

The same in the original 31-build code survey (the check and verify routines are semantically identical; only
offsets move):

1. magic `33 99 11 33` at the start, model `39 13` in the last two bytes;
2. each unit version in the header is first checked against a character set (digits, `.` and
   `-`, plus `A E J P S` for the sub CPU's field), then compared with what the unit reports,
   giving "needs update" flags for the front CPU, sub CPU, DV DSP and FPGA. **Any** difference
   flags a unit, older as well as newer. On a J radio whose slot does not carry "JSP" the
   sub-CPU field is skipped;
3. the first 0x80 bytes of the new main image are decompressed, and a 16-byte image ID at
   image `+0x40` must equal the running image's, or a "universal" ID: E images carry one ID and J
   images another in the surveyed builds, so an E radio refuses a J file and vice versa. A radio
   *running* an image with the universal ID accepts any file, and then erases its old slot after
   the install (read from the code, not tried; the universal ID's purpose, probably factory or
   service images, is inferred);
4. plain MD5 per domain, over the file's encoded bytes rather than the decoded image: main always,
   aux 1+2 only if the sub CPU is flagged, aux 3 only if the DV DSP or FPGA is;
5. nothing else: no signature, no CRC over the image, no check of the trailer's version beyond
   summing it, no read-back of the flash after writing it, and **no downgrade protection**. Any
   official file of the same region installs over any other.

The updater looks for the file in `IC-9700\`; from 1.30 it also scans an `IC-9700\IC-9700_factory\`
folder. Its errors are three codes, shown as three dialogs: −14 (bad magic, model or image ID, an
MD5 mismatch, or a unit that did not answer), −19 (a short read, or a version field outside its
character set) and −24 (the front unit's update failed).

### The order of writes

From the updater's write routine (`fwupd_write_all`, E1.50 `0x2005f860`; icom-emu
`machines/ic9700/notes/firmware/11-storage-update.md` §4, **confirmed (static)**; the slot steps
are also **confirmed (emulator)**):

1. set the boot flash's quad-enable bit;
2. the bootstrap, compared per 64 KiB and written only if it differs; then the inactive slot,
   sector by sector where different. **If the bootstrap changed, the slot marker is written
   straight after the slot**, before the MD5 check and the other units;
3. the main MD5 is checked against the file stream (not the flash);
4. the sub CPU, if flagged;
5. IC331, if flagged, with its own MD5;
6. the slot marker, if not already written (the ordinary case), and the old-slot erase after a
   universal-ID install;
7. the front CPU, if flagged;
8. a restart through the watchdog; the radio then switches itself back on from the EEPROM's
   "was on" flag.

So in an ordinary update the marker is committed after the sub CPU and IC331 and before the front
unit. A power cut during the sub-CPU or IC331 stage leaves the old main image running with a
half-written unit, which the unit check at power-up reports ([backup-and-recovery.md](backup-and-recovery.md)).
A file whose bootstrap's marker string is not Icom's (a loader with another scheme) takes a third
path: the marker is erased and the whole main domain is written from flash address 0, over
bootstrap and slot A.

**The units' bootloader.** The sub CPU and the front MCU are reprogrammed the same way, through a
small bootloader in each, driven by a 24-state machine stepped about once a tick. The main CPU
sends an "enter loader" frame and resends a 9-byte magic every 3 ticks (`ICOM3913S` for the sub
CPU, `ICOM3913F` for the front) until the unit answers; a short handshake then keys a byte
scrambler from a code byte; the image follows as 32 KiB in 256-byte pages, each acknowledged,
with a final 16-bit sum. Neither unit has a read or dump command in the main CPU's code, so
neither image can be read back this way (11 §6, **confirmed (static)**; not run in the emulator).

How the writes are ordered, and what a power cut does at each point, is in
[../common/firmware/update-mechanism.md](../common/firmware/update-mechanism.md); the emulator
has now cut power at each point of a slot update and the radio booted its old slot every time.
The updater always writes the slot it is not running, skips 64 KiB sectors that already match,
and then switches to that slot on every update, as the IC-705's does: installing the same release
twice writes no slot sector, only the marker, and moves the radio to the other slot (IC-9700
session test results, 22 Nov 2026, follow-up on inactive-slot rewrite). Three official updates
watched on a real IC-9700 (E1.50), 2 Dec 2026 **confirm the slot switch on hardware** — each
wrote the slot not running and flipped the marker even where sectors already matched, so the
landing slot follows update-count parity — and show that an install erases and programs **only
the slot's image sectors** (43 × 64 KiB from `0x800000` to about `0xAB0000` for E1.50 slot B),
leaving the sectors above the image (for example `0xBD0000`) untouched; the count scales with the
release's image size (**confirmed (radio)**).

## Flash layouts

**IC181 (boot flash, SPIBSC0, XIP `0x18000000`).** Bootstrap `0x000000`, slot A `0x010000`, slot
B `0x800000` (`0x7f0000` each), 16-byte marker at `0xff0000`: `SX3913 V0.10-000` selects slot B,
anything else slot A. Details, and the slot interior, in
[../common/firmware/boot-chain.md](../common/firmware/boot-chain.md) and
[../common/firmware/memory-map.md](../common/firmware/memory-map.md).

**IC331 (configuration flash, through the CPLD on SPIBSC1, window `0x1c000000`).** Its contents
are the decoded aux 3 domain:

| IC331 offset | Size | Content |
|---|---|---|
| `0x000000` | `0x14b0` | DV DSP second-stage loader: a TI C55x boot table that sets the PLL, loads at byte address `0xE000` and enters at `0xF256` |
| `0x0014b0` | 60,240 | All `ff` up to the DSP program |
| `0x010000` | 196,604 | Region through `0x03fffc`, including the 25-section C55x boot table, load data and its padding. Program entry `0xA9AC`, version pair `3.62-000` |
| `0x03fffc` | `0xa915c` | `ICOM2000…` block ("FPGA Data 1.00"): an offset/word-count directory followed by payloads shared with the IC-7610. The stock speech path points to an FPGA announcement resource. The payload codec remains open |
| `0x0e9158` | 93,856 | All `ff` up to the FPGA tag |
| `0x0ffff8` | 8 | FPGA version tag, e.g. `32701080` = internal 3.27, public 1.08 |
| `0x100000` | about 7.9 MB | FPGA bitstream: a compressed Cyclone V `.rbf` with every byte bit-reversed. Its first `0x564` bytes are almost all `0xFF` preamble, so the data proper starts at `0x100564`. Ends at `0x8d455c` |
| `0xfc0000` | 4 × 1 KiB | Four 1,024-byte calibration arrays, **one per RF path** — `0xFC0000` 2 m direct, `0xFD0000` 70 cm direct, `0xFE0000` 23 cm IF (routing bit clear), `0xFF0000` 23 cm IF (routing bit set) — each with four metadata words at `+0x400`, SPI-read (opcode `0x03`) by the system soft CPU at run time; receive gain/AGC-response linearisation plus detector/meter calibration, both receivers installing all four. With the 8-byte identification block at `0x040000`, these are the only live content above the bitstream (the rest of `0x8e0000`–`0xffffff` holds no second image copy) |

The DV DSP's images are in TI's own boot-table format, which is what the C5517's ROM loader
reads from a serial flash, so the DSP most likely boots itself from IC331 over its `DBT_*`
lines (DBT_CLK/CS/DO/DI on the CPLD sheet) rather than being loaded by the main CPU. See
[open-questions.md](open-questions.md), claim 23.

Both IC331 images are **single copies**: an interrupted write to IC331 has no slot to fall back
on (see [backup-and-recovery.md](backup-and-recovery.md)).

## Memory map: what the IC-9700 adds

The common skeleton (on-chip RAM, image at `0x20005000`, peripherals) is in
[../common/firmware/memory-map.md](../common/firmware/memory-map.md). IC-9700 E1.50 specifics:

| Address | What |
|---|---|
| `0x04000000` (CS1) | FPGA read window, 8 KB: `+0x000`–`+0x3FF` ARM scratch RAM (read back by the one-shot bulk DMA); `+0x400`–`+0x7FF` mailbox X, the system soft CPU's parameter/status RAM (identity "Icom" at `+0x7ec`, version `+0x7f0`, mode/TX `+0x738`; passband/coefficient `+0x440`, mode-processing `+0x444`; readback `+0x720` MAIN frequency in Hz, `+0x74c` FM noise-squelch input (`0x3f` in SSB)); `+0x800`–`+0xFFF` mailbox R2, the DSP soft CPU's scope interface (scope units at `+0x800`/`+0xc00`); `+0x1000`–`+0x1FFF` unassigned |
| `0x08000000` (CS2) | CPLD: `+0x0` (bits 0–2 bands in use, MAIN or SUB; bit 3 DSP_PD; bit 4 clear only while keyed; bit 5 DV DSP reset release), `+0x2` nCONFIG, `+0x8` status, `+0xa` DV-DSP request, `+0xc` data phase, `+0xe` serial-bus select |
| `0x0c000000` (CS3) | SDRAM: graphics pack, about 6 MiB written at start-up |
| `0x1c000000` | IC331 through SPIBSC1 |
| `0x20004000` | the bootstrap's loader (`0x890` bytes stock, `0xf00` in SQ6EMM's) |
| `0x20005000`–`0x2040a333` | main image, entry `0x20005060` (4,215,604 bytes) |
| `0x204799dc` | unit version table (below) |
| `0x2047a03c` / `0x2047a01c` | front-panel register file, live / snapshot |
| `0x204109ce` / `0x204109d2` | select-1, desired / last sent (port-10 shadows); select-2's are `0x204109cc` / `0x204109d0`. Stock goes ahead with a new port-10 update only when desired equals last sent; otherwise one is still in flight (**confirmed (static)**, read from E1.50's code, 12 Dec 2026) |
| `0x2047a42b` | MAIN mode/filter byte: mode in the high nibble (LSB 0, USB 1, CW 2, CW-R 3, RTTY 4, AM 6, FM 7, DV 8), 0-based filter in the low nibble (`0x10` = USB FIL1); SUB's is `0x2047a424` |
| `0x202ebea4` | the table of five settings blocks shadowed in EEPROM |
| `0x20664000` | the DV DSP's settings shadow (dirty bitmap at `0x204113a6`) |
| `0x204b72c0` | the job queue for port-10 (FPGA and serial-bus) writes |
| `0x2041039a` | power state: 0 deciding, 1 inspecting a wake, 2 on, 3 the off loop, 4 remote standby ([hardware-reference.md](hardware-reference.md), "The power-off sequence") |
| `0x202e8e4c` / `0x202e8f94` | CI-V command table / handler rows ([civ-commands.md](civ-commands.md)) |
| `0x203c7434` | the LAN log-in passcode substitution table; the scramble loop is at `0x20200b38` (`0x20200b2c`, given here before, is a getter beside it) and the RS-BA1 server code lies around `0x202008xx`–`0x20200cxx`; see [../common/civ/rs-ba1.md](../common/civ/rs-ba1.md) |
| `0x207f1800` | SQ6EMM's ICAP runtime (his patched builds only) |

Code addresses worth knowing (E1.50): CI-V bound test `0x2000faac`; updater check
`0x2005e8c0` and verify `0x2005ef20`; unit-version check `0x200698a8`; settings-signature
compare `0x20068014` and All Reset `0x2006a090`; key scanner `0x2006e27c` and key-to-function
`0x2006cccc`; SCIF4 receive parser `0x2007b5d4`; FPGA configuration `0x20101060`; scope reader
`0x20103134`; audio start-up `0x200e65f4`; fast-tick ISR `0x20005c74` (GIC 154).

**Addresses move.** Only start-up code below about `0x20008ec0` keeps its address across
releases (about 0.6 % of functions); J builds sit `0x10` after E beyond about `0x20010000`. A
patch or a note quoting an address must say which build. The cross-version report in icom-emu
(`machines/ic9700/notes/firmware-versions-diff.md` §6) maps a set of anchors through all 31.

### The unit check at power-up

At every start the main image fills the version table with placeholders, collects each unit's
report, and compares (`0x200698a8`):

| Slot | From | Must be (E1.50) | If not |
|---|---|---|---|
| `+0x00` | sub CPU (SCIF3), report bytes 3–8 | `2.10-E00` (`2.10-J00` in J builds) | "sub CPU firmware version is different" |
| `+0x08` | sub CPU, report bytes 9–14 | anything but the placeholder | "SUB CPU is not working" |
| `+0x10` | FPGA, CS1 `+0x7f0` | `3.27` | "FPGA firmware version is different" |
| `+0x2a` | DV DSP (RSPI0), status bytes 8–11 | `3.62` | "DV DSP firmware version is different" |
| `+0x32` | DV DSP, status bytes 0–7 | not checked (`1.10-000`) | – |
| separate | front MCU, registers 7–12 | `2.00-000` | "Updating FRONT CPU firmware" and a 32 KiB update over SCIF4 |

The DV DSP thus reports both its internal (`3.62`) and its public (`1.10`) number, and the FPGA's
tag in IC331 likewise carries both (`327` and `108`). These dialogs are what a real radio shows
when a unit's flash and the main image disagree, for example after an interrupted IC331 write.

## Inside the main image

The 9700 Emulator session's fourteen-part study of E1.50 (and of SQ6EMM's v14) is the broadest
reading of this radio's firmware so far (icom-emu
`machines/ic9700/notes/firmware/`, README and documents 01–14, commit `97d124a`). It names about
4,250 of some 14,500 functions in the main image, 29 % by count; every document had a sceptic
pass that re-checked a sample of its claims against the code, and 82 % of the sample stood as
written. Its own warning is worth repeating: its statements of address and layout are firmer
than its statements of mechanism. What it says about the image as a whole:

- **The kernel is Keil's CMSIS-RTOS RTX 4** for Cortex-A, configured for 55 task slots with a
  1 ms scheduler tick on OSTM0 (GIC 134). About 31 threads are alive in a running radio, which
  is SQ6EMM's SYSINFO figure "31 of 55" ([../common/firmware/rtos-and-tasks.md](../common/firmware/rtos-and-tasks.md)).
- **The radio is one big main loop, not a set of cooperating tasks.** `main_task` (`0x200843f4`)
  runs at kernel priority 244, above every application thread, and on each pass makes about 130
  calls from a step list (`0x200b8c74`–`0x200b9048`): front-panel input, keys, CI-V, transceive,
  the DV gateway tick, meters, tone decoders, beeps, settings write-back, and twice the routine
  that copies the radio's state into the hardware structure (`hwif_params_update`). Each pass is
  woken by the **application tick, MTU2 channel 3 at 250 µs** (4 kHz; compare value 8000 at the
  32 MHz peripheral clock the firmware assumes), whose interrupt also polls the seven SSIF audio
  streams, runs the CI-V busy timers and polls the network. Threads carry the work that waits:
  the Ethernet stack, the RS-BA1 server (started on demand), the DV gateway (likewise), audio
  helpers, the SD service, the filesystem and the audio-scope FFT (**confirmed (static)**,
  01 §8, README §2.3).
- **The frequency never reaches an FPGA receiver register.** It goes to the sub CPU on SCIF3 as
  packed BCD in a 19-byte block of which only the changed span is sent; only the scope's centre
  in the FPGA follows it (08; **confirmed (static)**). See [signal-chain.md](signal-chain.md).
- **The SD card's filesystem is Grape Systems' GR-FILE, not FatFs**, over Renesas's "RZ/A1 SD
  Driver Ver4.01" (11 §1). The vendor name rests on the `GRP_FS:` and `FAT:` diagnostics, the
  Grape-style device names `sd2a` and `us0a`, the two filesystem tasks `FS_TK` and `FS_CTL`, and
  the literal string "GR-FILE" beside the filesystem task's handler table (**inferred** for the
  vendor; the string is **confirmed (bytes)**). Its FAT core handles FAT12, FAT16 and FAT32 with
  long names. See [../common/firmware/sd-card.md](../common/firmware/sd-card.md).
- **The network stack** is a BSD-style TCP/IP stack whose `tf*` symbols are Treck's (the name
  itself does not occur, so **inferred**), on the RZ/A1H's Ethernet controller with the LAN8710A
  PHY managed by bit-banged MDIO. There is **no TLS anywhere** in the image: the DV gateway's
  repeater list comes over plain HTTP (10; **confirmed (static)**). A telnet engine is present
  with no thread or port found for it (dead code or a factory option, **unknown**).
- **Third-party libraries**, found by their strings (14 §8; **confirmed (static)**):

  | Library | Use (inferred from where it sits and what calls it) | Identified by |
  |---|---|---|
  | libpng 1.6.12 | screen captures, graphics | its version string and copyright block |
  | zlib (inflate/deflate) | for libpng; a second copy for the font engine | its messages; no author string |
  | FreeType 2, under Renesas's TxtRender | text | `TxtRender_FT2_*` messages |
  | Renesas R-GPVG 2.6.2 (OpenVG 1.1) and EGL | drawing, on the VDC5 at 480 × 272 | `R-GPVG 2.6.2/`, `egl*` messages |
  | a PostScript/CID/TrueType font back end with CJK faces | Japanese text | its encodings and face names |
  | libjpeg 9c (14 January 2018) | picture decoding (Share Pictures) | the IJG version string and messages, found in the E1.50 image for this page (the study names libjpeg only through the `setjmp`/`longjmp` error handling it shares with libpng, 01 §10) |
  | Renesas RZ/A1 SD Driver 4.01; GR-FILE | SD card | strings, above |
  | Treck-style TCP/IP, telnet/FTP layer | network | `tf*` symbols, errno table |
  | ARM microlib and the VFP maths routines | C library | function shapes |

  The main image's own header carries the build ID `AVSX3913 V5.43-E00`; the settings signature
  `SX3913 V5.41-E00` and the slot marker `SX3913 V0.10-000` are separate strings.
- **DD mode is in this radio.** The IC-9700 manuals have a chapter on DD (128 kbit/s data on
  1200 MHz, with Ethernet access) and the image holds its menu strings ("DD Repeater", "MY CALL
  SIGN (DD)"). The main CPU runs DD over **SCIF6**: for transmit, stock sets it clock-synchronous
  on the FPGA's `DD_CLK` and sends the bits as `DD_DOUT` (**confirmed (static)**, code at
  `0x2022dc24`; [firmware-implementation.md](firmware-implementation.md)). Receive is traced as well
  (**confirmed (static)**): the SCIF6 receive interrupt (`0x2022da3c`) only fills a byte ring, and
  the whole DD receiver, sync, descrambling, header, length and CRC, runs on the main CPU in
  `0x2022d43c`, not in the DV DSP. Accepted frames go out through `0x2022e9dc` and `0x2022ed10` to
  the Ethernet driver, on the same LAN8710AI as the network CI-V. The task that does the
  forwarding is **inferred** (`0x201fcca4`, priority 239), and frames reach the wire only while
  the link-poll task (`0x201fc8c0`) is also scheduled. This **supersedes** the earlier guess of
  "the FPGA plus the Ethernet driver" (09, 10). The study's network part first wrote that the IC-9700 has no DD
  mode; its synthesis corrected that (see "Disagreements").
- **Persistence.** The EEPROM is the only store for settings, memories, lists and the factory
  calibration; the SD card holds only exports, captures and recordings ([eeprom.md](eeprom.md)).

The study's 26 open questions, ranked, are in [open-questions.md](open-questions.md).

## Releases

The 37 known regional builds are listed by release number below. The six E builds added to the
static corpus came from Icom Global. Earlier E evidence came from Icom America, and J files came
from Icom Japan. The date column follows the applicable Icom release pages. "DSP / FPGA" gives internal versions
with Icom's public numbers in brackets. "Settings" is the EEPROM layout signature (see [eeprom.md](eeprom.md)): a change there resets settings on first boot,
in either direction. "Parts changed" is against the previous file of the same region.

| Version | Files, date | DSP / FPGA | Settings | Parts changed | Headline changes (Icom's notes, abridged) and code |
|---|---|---|---|---|---|
| 1.02 | J, 8 Feb 2019 | 2.40 / 3.04 | V2.92 | (first) | launch firmware (Japan) |
| 1.03 | J, 8 Mar 2019 | 3.03 / 3.08 | V2.92 | main, DSP, FPGA | weak-signal AGC; lost RX audio; DV PTT; SUB-band auto-repeater (CI-V `0F` handlers changed) |
| 1.05 | E 29 Mar 2019; J same day | 3.03 / 3.08 (1.01 / 1.02) | V2.92 | main | faster boot; DR and call-sign display |
| 1.06 | E, J 19 Apr 2019 | 3.13 / 3.11 (1.02 / 1.03) | V2.92 | main, DSP boot and program, FPGA | reference auto-calibration accuracy; DV audio gap on filter change |
| 1.10 | E, J 7 Jun 2019 | 3.13 / 3.11 (1.02 / 1.03) | **V3.62** | main, graphics | Sync to REF IN; UDP hole punch; settings saved in older format; "CI-V `25` and `26` work correctly" |
| 1.11 | E, J 14 Jun 2019 | 3.13 / 3.11 | V3.62 | main | hang on multi-function dial |
| 1.13 | E, J 30 Aug 2019 | 3.21 / 3.16 (1.03 / 1.04) | V3.62 | main, DSP, FPGA | "save settings?" in the update dialog; REF tuning scale; TX drawn shifted on the scope |
| 1.20 | E, J 11 Oct 2019 | 3.31 / 3.20 (1.04 / 1.05) | **V3.91** | main, graphics, DSP, FPGA | Share Pictures; DCS/XLX; +918 functions; new CI-V `1A 0B` |
| 1.21 | E, J 13 Dec 2019 | 3.41 / 3.24 (1.05 / 1.06) | V3.91 | main, DSP, FPGA | scan not stopping; late standby beep with other makers' DV radios |
| 1.23 | E, 3 Apr 2020 | 3.51 / 3.24 (1.06 / 1.06) | V3.91 | main, DSP | redraw after full screen; DV gateway; RTTY decode screen |
| 1.24 | E 22 May 2020; J 31 Jul 2020 | 3.51 / 3.25 (1.06 / 1.07) | V3.91 | E: main (version text only), FPGA | "improved transmission quality in the 1.2 GHz band": an **FPGA-only** fix |
| 1.30 | E, J 26 Feb 2021 | 3.51 / 3.25 (1.06 / 1.07) | **V4.62** | main, graphics | scope scroll mode and four fixed edges; per-band REF; presets; key and mic customisation; new CI-V `27 20` |
| 1.31 | E, J 9 Jul 2021 | 3.51 / 3.25 (1.06 / 1.07) | **V4.72** | main | Centre-mode REF level during TX (CI-V `27 19` handler changed) |
| 1.32 | E, J 5 Aug 2022 | 3.51 / 3.25 (1.06 / 1.07) | V4.72 | main | satellite tracking step MAIN/SUB; forced All Reset (PBT + V/M on DC connect); rare freeze at power-off |
| 1.40 | E, J 22 Mar 2023 | 3.62 / 3.27 (1.10 / 1.08) | **V4.92** | main, graphics, DSP, FPGA | DV Repeater Monitor (new CI-V `1A 0C`); RX route in logs; `1F 01` with UR only |
| 1.41 | E, J 6 Apr 2023 | 3.62 / 3.27 (1.10 / 1.08) | V4.92 | main | satellite QSO playback TX frequency |
| 1.42 | E, J 18 May 2023 | 3.62 / 3.27 (1.10 / 1.08) | V4.92 | main | repeater-monitor time-out plays the previous repeater |
| 1.43 | E, J 21 Jul 2023 | 3.62 / 3.27 (1.10 / 1.08) | V4.92 | main | [kHz/M-CH] dead in satellite memory mode: one function fixed (it indexed band 0 instead of MAIN/SUB) |
| 1.44 | E, J 15 Sep 2023 | 3.62 / 3.27 (1.10 / 1.08) | V4.92 | main | freeze on repeated standby/ON; RS-BA1 delay at power-on (a LAN call now gated on a flag) |
| 1.50 | E, J 21 Aug 2025 | 3.62 / 3.27 (1.10 / 1.08) | **V5.41** | main, graphics (E and J); IC331 unchanged | repeater-list import; Near-repeater dial; SDXC to 256 GB; DR set "ON(GW)"; new CI-V `1A D7` |

Through every release the public Sub CPU, Front CPU and FPGA Data numbers stay at 1.00, which
agrees with their images being byte-identical throughout.

What the history says about the hardware and the design:

- **The 1.24 fix was in the FPGA.** Main changed only in its version text, and the FPGA went from
  3.24 to 3.25. The Japanese page says only "change due to overseas-production circumstances",
  which points to a production part change on the 1.2 GHz path that new FPGA logic compensates
  for (inferred).
- **The reference oscillator took three passes** (1.06 accuracy, 1.10 Sync to REF IN, 1.13 the
  tuning scale), each with a DSP or FPGA change alongside.
- **MAIN/SUB asymmetry bugs recur** (1.03, 1.32, 1.43): code paths per receiver are easy to get
  wrong, so tests should exercise SUB.
- **The E line also received 1.32 and 1.40–1.44.** Six ZIPs from the [Icom Global archive](https://www.icomjapan.com/support/firmware_driver/?business=3&class=&frm_type=Firmware&old=true&open=tab2&product=%7CIC-9700%28EUR%29%7CIC-9700%28USA%29%7C&type=5) contain
  those actual E `.dat` members. Their main images retain the E image ID. E1.32 has the same IC331
  as E1.31. From E1.32 to E1.40 the DV DSP application and FPGA configuration change. The DSP
  boot loader and the `ICOM2000` speech-data candidate retain identical bytes. From E1.40
  through E1.50 the entire IC331 image stays identical. E1.44→E1.50 and J1.44→J1.50 each change the
  ARM application and graphics. The graphics are byte-identical between regions at the same version.

The release-by-release function matching, the changed-function addresses and the method are in
icom-emu `machines/ic9700/notes/firmware-versions-diff.md` §3.

## Disagreements and open points

- **When 1.50 came out.** Icom America's 1.50 page gives "Jul.09.2021", the same date as its 1.31
  page. Icom Global and Icom Japan both give 21 August 2025. The Firmware Update Information sheet for
  1.50 also dates the release to August 2025. Both regions already had 1.40–1.44 in 2023.
  The American date is a carry-over.
- **KEY or IV.** [../common/firmware/container-format.md](../common/firmware/container-format.md)
  ("The autokey transform") reports the 9700 session's early reading that the *KEY* is a sum over
  the version text, and says it could not be reproduced. The cross-version report (§8) settles
  it: the KEY is the constant `0x2b`, and it is each domain's *initial feedback byte* that is a
  byte sum of a version string, matching all 31 files.
  [../common/links/multi-cpu-images.md](../common/links/multi-cpu-images.md) already says this.
- **FPGA bitstream start: `0x100000` or `0x100564`.** Both appear in the notes. The image region
  begins at `0x100000`, and its first `0x564` bytes are almost all `0xFF` preamble (checked on the
  decoded E1.50 image for this page), so the two figures describe the same thing.
- **"Sub CPU 3.03 → 3.13".** An early version of the cross-version summary called the header's
  DSP field the sub CPU; it is the DV DSP's (the column the flash builder calls `sub_cpu`).
- **How the sub CPU is programmed (resolved statically).** This page said it was not traced. The
  firmware study traces it: the updater drives the sub CPU's bootloader over SCIF3 (above). No
  official file has ever changed the sub CPU's image, and the path has not been run.
- **IC331 writes** are now read from the code, part by part, but still not exercised: the emulated
  IC331 already held the matching images.
- **E↔J region lock and the "universal" ID** are read from the code, not run.
- **"No DD mode" (corrected in the source).** The study's network document first said the
  IC-9700 has no DD mode, calling it a feature of Icom's ID-1 class of radios; the study's own
  synthesis corrected it from the manuals' DD chapter, and the network document now says so. These
  pages never said otherwise; the open question is where the DD path is, not whether it exists.
  *Where* was **reported** on 4 Dec 2026 as **SCIF6**, driven by the FPGA with the DD GMSK
  decisions (DD_DIN on P11_2, DD_CLK on P11_0), the main CPU running DD over SCIF6, superseding the
  "FPGA plus Ethernet" guess. The transmit half is now **confirmed (static)** (`0x2022dc24`;
  [firmware-implementation.md](firmware-implementation.md)); the receive half stays reported.
- **FatFs or GR-FILE.** The study's document on SQ6EMM's v14 calls the filesystem wrappers
  "FatFs"; the storage document identifies GR-FILE, and the synthesis follows it. So does this
  page.
- **What `0x2005dca4` is.** The front-unit document names it `front_fw_update_from_file`
  (inferred); the storage document shows it drives SCIF3, the sub CPU, and its verifier confirmed
  that. It is `sub_cpu_update`. The CIV-reference work's reading of it as a CI-V "auto-output
  sequencer" (on [civ.md](civ.md) until 24 Nov 2026) is also superseded.
- **Order of the marker write.** [backup-and-recovery.md](backup-and-recovery.md) said the
  updater "commits it with one marker write at the end". The marker comes after the sub CPU and
  IC331 but before the front unit, and straight after the slot when the bootstrap changed.
- **One soft CPU or two in the FPGA (corrected 30 Nov 2026).** This page (above) and
  [../common/links/fpga-link.md](../common/links/fpga-link.md) described the FPGA's 224 width-one
  M10K blocks as a single soft processor. Two independent structural traces — the OpenHamShack
  project (30 Nov 2026) and the 9700 Emulator session against the
  3.27 bitstream (icom-emu `main` f9af9de) — resolve them as **two** soft CPUs: a
  system-clock-domain core of 5×32 bits (160 blocks, bank mux CMUXHG.121.056.0) and a
  DSP-clock-domain core of 2×32 bits (64 blocks, bank mux CMUXVG.058.000.2), 7×32 in all with 32
  per-bit bank muxes per CPU. The organisation is now understood (confirmed structurally by both
  traces), and both cores have since been **disassembled as Nios II** (confirmed — see the next two
  points). The 3.25→3.27 update changed 136 of the 224 blocks, all in the system core (a 12-byte
  relink around one deleted call, **not** a rewrite — see "What the 3.25→3.27 FPGA update changed"
  below); the DSP core is byte-identical.
- **Soft-CPU port B, not a shared 13-bit address (corrected 30 Nov 2026).** The first two-core
  write-up described the 224 blocks as sharing one routed 13-bit port-B address while port A split
  160/64. That is wrong: an independent review, 30 Nov 2026 (via OpenHamShack), and
  independently the 9700 Emulator session (icom-emu `main` 3523643, retracting its own earlier
  claim), find that in the 3.27 dump **port B is unrouted on all 224 blocks**. Each block is a
  writable 32-bit RAM lane (twelve routed ADDRA inputs, a DATAAIN.0 write input with WREN, a
  DATAAOUT.0 read output); grouping by write-enable gives seven banks of 32 — five system-clock
  banks and two DSP-clock banks, so the 160/64 port-A split maps onto the CMUXHG (system) and
  CMUXVG (DSP) clocks. The two cores are thus writable soft-CPU RAMs, 5×32 + 2×32, with real write
  circuitry (for example `M10K.025.072`), not one wide program word read over a shared B port.
  Bit-lane numbering follows the shared write-data sources. A further structural trace (OpenHamShack
  project, 30 Nov 2026 (structural trace)) adds that each
  program-RAM set is **written only by its own processor's memory bus** (no direct ARM, IC331 or
  cross-CPU write port); that, counting erased lanes, the fabric carries **8 system-clock + 4
  DSP-clock read banks**, the initialised 5 + 2 being, by role, the system core's code sets 0/1/2
  and data sets 3/4 and the DSP core's code set 0 and data set 2; and that `DATAAIN.4`, shared
  across all lanes, is **very likely address bit 12** in width-1 mode (8,192 positions, inferred).
  The 5×32 + 2×32 organisation and the 160/64 clock split are confirmed (structural, two independent
  traces); the ISA is **confirmed Nios II** (OpenHamShack's exact `ret`/`nop` reassembly, and the
  Emulator session's `nios2-elf-objdump` disassembly of both de-interleaved cores, icom-emu `main`
  4342f78). Still open: **whether the lanes are written at run time**, the per-bit bank-mux order,
  the loaded `.data` placement, and the mailbox-vs-IQ register identities in the `0x81xx` MMIO window.
- **The FPGA bulk-DMA buffers: block-mode one-shot, consumers excluded (refined 30 Nov 2026).**
  This page (above) and [../common/firmware/memory-map.md](../common/firmware/memory-map.md) left
  "a hardware consumer not excluded" for the two 40,000-byte buffers. A decoded-DMA review
  (independent review, 30 Nov 2026 (via OpenHamShack),
  corroborated by the 9700 Emulator session) refines this. `CHCFG0` is **block mode** (TM=1;
  DMS=REN=RSW=RSEL=0; 16-byte source, 128-byte destination transfers): one accepted DREQ runs the
  whole 40,000-byte transaction and ch0 is never re-armed (CHCTRL command bits read zero, REN=0),
  so it is **at most one block per power-on, not a periodic stream or 2,500 handshakes**; with a
  fixed source and 16-bit CS1 the bus repeats offsets 0–14 2,500 times. The candidate consumers —
  VDC5 framebuffers (`0x2086f000` / `0x208aec00`), OpenVG (`0x2080d000`–`0x2086f000`), Ethernet
  (`0x2080c000`, `0x20558e80`), SD recording (from `0x0c2e3600`, the exact end of the bulk copy)
  and USB/JCU/ROMDEC — are now **specifically excluded**, and the display/framebuffer hypothesis
  is **contradicted**. Port-10 updates are not paced by bulk completions. The purpose stays
  unknown; a boot-time exercise or handshake is plausible (low confidence).
- **CS1 mailbox placement (corrected 30 Nov 2026).** This page (above, and
  [../common/hardware/peripheral-map.md](../common/hardware/peripheral-map.md) and
  [../common/firmware/memory-map.md](../common/firmware/memory-map.md)) previously read mailbox X as
  the store answering CS1 offset 0, with the LUT bit order unrecovered. An inverter-aware netlist
  decode (OpenHamShack project, 30 Nov 2026 (inverter-aware netlist decode),
  internal analysis notes) places the window instead: `+0x000`–`+0x3FF` ARM scratch RAM
  (resolved 30 Nov 2026, next entry), `+0x400`–`+0x7FF` mailbox X (`M10K.087.112/114`,
  the system soft CPU's parameter/status RAM, so the ARM "receiver registers" and mailbox X are one
  store), `+0x800`–`+0xFFF` mailbox R2 (`M10K.094.113/114`, the DSP soft CPU's scope interface) and
  `+0x1000`–`+0x1FFF` unassigned. The earlier `+0x7ec`/`+0x7f0`/`+0x738` and `+0x488`/`+0x588`
  registers sit inside the X region and are unchanged. Confirmed (structural).
- **IC331's top sectors are not free (corrected 30 Nov 2026).** This page (above) and
  [../common/links/multi-cpu-images.md](../common/links/multi-cpu-images.md) said the space above
  the FPGA image (`0x8e0000`–`0xffffff`) was of unknown content, with "whether a radio carries
  factory data there is unknown". The same decode shows the system soft CPU SPI-reads (opcode
  `0x03`) the top four 64 KiB sectors (`0xFC0000`, `0xFD0000`, `0xFE0000`, `0xFF0000`) as four
  1,024-byte calibration arrays, each with four metadata words at `+0x400`, and an 8-byte
  identification block at `0x040000` — so those sectors hold calibration data, not free space. The
  "no second full copy fits" point stands. Confirmed (static); the offsets are software-requested,
  not a wire trace.
- **System core memory map and DSP vectors (resolved 30 Nov 2026).** The ".data placement" left
  open above is resolved: the system core's sets 0–4 cover `0x01000000`–`0x01027fff` contiguously,
  with set 3 holding the code tail, rodata and the `.data` load image and set 4 continuing it plus
  `.bss`. The DSP Nios II is pinned too (reset `0x00120000`, exception `0x00120020`, startup
  `0x00120244`, `gp = 0x0013018c`, `sp = 0x0013ffd0`). The per-bit bank-mux order remains open
  (same source); the CS1 `+0x000` owner is resolved below.
- **CS1 `+0x000`–`+0x3FF` is ARM scratch RAM (resolved 30 Nov 2026).** The owner of this quarter,
  left open by the window map above, is now read as **ARM scratch RAM** (`M10K.072.114` +
  `M10K.087.113`, 512 halfwords, both ports ARM-facing — written from `RZ_D`, addressed by
  `RZ_A1`–`RZ_A9`, clocked by `RZ_BCLK`, selected when `A12`–`A10` = 0); nothing else writes it, no
  soft CPU or sample producer. This resolves the one-shot bulk-DMA path above: ch0 reads back the
  ARM's own scratch halfwords (offsets 0–14), and the ARM's `+8` (init) and `+4` (completion)
  writes here are **scratch markers, not Nios commands or acks** — superseding any reading of them
  as soft-CPU commands/acks, or of a `0x55` ack to the FPGA (OpenHamShack project, 30 Nov 2026
  (static analysis); **confirmed (structural)**).
- **What the 3.25→3.27 FPGA update changed: a relink, not a rewrite (corrected 30 Nov 2026).** An
  earlier same-index word diff reported the system core's 136 changed blocks as a near-total
  rewrite of its Nios II firmware. That was a misread: the diff was taken without accounting for a
  12-byte shift. 3.27 **deletes one 3-instruction call** (present in 3.25 at
  `0x010081dc`–`0x010081e7`, a call to helper `0x01007ca8` with argument 3) inside the per-receiver
  TX/RX state-transition routine `0x01007e24` (reached from the `+0x738` poller); everything after
  it shifts down 12 bytes and is relinked. Over 35,912 words the diff is 1,019 call/jump
  relocations, 510 address constructions and 141 pointers, with zero unexplained differences, and
  two independent diffs agree (before word 8311 = `0x81dc` only 342 words differ; after it
  3.27[i] == 3.25[i+3] for 14,979 of 16,262 words). The deleted call pulsed a receiver-processing
  control bit, a reset-like request (**inferred**; no user-visible feature name is proved); the DSP
  core is byte-identical (OpenHamShack project, 30 Nov 2026 (static analysis),
  internal analysis notes, and the 9700 Emulator session's
  re-diff, icom-emu `main` db2a808; **confirmed (disassembly, two independent diffs)**).

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| CS1 `+0x448`/`+0x548`: bits 3:0 AGC index (`0x7` USB, `0x3` CW, `0xb` AM, `0x0` FM), bits 15:8 RF gain from the RF/SQL knob (`0x00` at 0, `0x9f` at 64, `0xff` from 128); `+0x620` bits 23:16 repeat the `+0x444` case, low byte `0x03` or `0x21` with DATA in SSB | traced execution of E1.50, 11 Dec 2026 | confirmed (static) |
| The CPU stores to mailbox X and `+0x008` over CS1 (68 addresses); only fabric registers and serial-bus chips go over port 10 | traced execution of E1.50, 11 Dec 2026 | confirmed (static) |
| The ADC's overflow pair `OVF_N`/`OVF_P` reaches the FPGA on balls Y14/Y15, both connected | IC-9700 Service Manual, sheet 10-11, PDF page 84 | confirmed (manual); whether the OVF bit comes from it unknown |
| CS2 `+0x0` bits 0–2 bands in use (MAIN or SUB), bit 3 DSP_PD, bit 4 clear while keyed, bit 5 DSP reset release | traced execution of E1.50, 11 Dec 2026; `0x39` on 2 m on a real IC-9700 (E1.50), 10 Dec 2026 (OpenHamShack) | confirmed (static); `0x39` confirmed (radio) |
| Current E/J 1.50 archives, release dates, unit versions and 1.44 predecessor | Icom Global entries 4424 and 3930, Icom Japan entries 8599 and 7495 | confirmed (Icom, fresh downloads checked) |
| Speech token publisher, FPGA register encoding and queued addresses | Stock E1.50 instruction trace and replay at `0x200e8bd0`, `0x200fde78` and `0x200fce6c` | confirmed (static and synthetic replay), announcement-bank codec and token mapping open |
| All file bytes accounted for and exact current regional differences | 29 November 2026 static read of both ZIPs, domain MD5 checks and decoded spans, compared to the held IC181 and IC331 images | confirmed (bytes) |
| Six earlier E builds exist and the IC331 image is stable E1.40–E1.50 | Icom Global older-version entries 3626, 3741, 3779, 3820, 3877 and 3930, ZIP members and per-region decoded component hash comparison | confirmed (bytes), original emulator corpus unchanged |
| Domains, sizes, MD5s, trailer, per-release part hashes | icom-emu `machines/ic9700/notes/firmware-versions-diff.md` §1 | confirmed (decode of all 31) |
| KEY `0x2b`; per-domain initial feedback = version byte sum | `firmware-versions-diff.md` §8 (code at `0x2005eb4c`, `0x2005ecac`, `0x2005ed38`) | confirmed (all 31 files) |
| Writes the slot not running, sector by sector when different; switches slots every update | IC-9700 session test results, 22 Nov 2026, follow-up on inactive-slot rewrite; three official updates on a real IC-9700 (E1.50), 2 Dec 2026 | confirmed (emulator and radio) |
| Install erases/programs only the image's sectors (E1.50 slot B: 43 × 64 KiB, `0x800000`–~`0xAB0000`), not the whole ~8 MiB slot; sectors above the image (e.g. `0xBD0000`) untouched; landing slot follows update-count parity | three official updates on a real IC-9700 (E1.50), 2 Dec 2026 | confirmed (radio) |
| Update checks identical in all 31; no signature, CRC or downgrade guard | `firmware-versions-diff.md` §8 | confirmed (semantic compare); "none" inferred from disassembly |
| E/J destination lock, universal code | `firmware-versions-diff.md` §8 point 4 | inferred (disassembly) |
| IC331 layout; DV-DSP boot tables, entries, sections | `machines/ic9700/notes/dsp-fpga-images.md`; `firmware-versions-diff.md` §1 | confirmed (decode) |
| FPGA image bit-reversed compressed RBF, Mistral decode | `dsp-fpga-images.md` (FPGA) | confirmed |
| `0x100000`–`0x100563` mostly `0xFF` | byte check of the decoded E1.50 aux 3 (this page, 22 Nov 2026) | confirmed |
| DV DSP boots itself from IC331 (boot-table format) | IC-9700 session test results, 22 Nov 2026, claim 23; TI SPRS727C boot modes | confirmed (format); path over DBT_* inferred |
| Unit-check slots, codes and dialogs | `machines/ic9700/notes/bring-up.md` gates 14–17, 24, 25 | confirmed (emulator) |
| Memory addresses | `bring-up.md`; `audio-path.md`; `front-panel.md`; `firmware-versions-diff.md` §4–§6 (all icom-emu `machines/ic9700/notes/`) | confirmed (static + emulator) |
| LAN passcode table, scramble routine, server region | IC-9700 session test results, 22 Nov 2026, claim 1 | confirmed (static) |
| RTX, 31 of 55 tasks, MTU2 ch3 250 µs | IC-9700 session handover, 22 Nov 2026, §2 (RTX, tasks) and §1 (the 250 µs tick); [../common/firmware/rtos-and-tasks.md](../common/firmware/rtos-and-tasks.md) | confirmed |
| RTX 4 for Cortex-A, 55 slots, OSTM0 1 ms; MTU2 ch3 250 µs application tick; main loop at priority 244 with its step list | icom-emu `machines/ic9700/notes/firmware/01-boot-rtos.md` §8, `README.md` §2.3 (commit `97d124a`) | confirmed (static); the 32 MHz clock inferred |
| Coverage and the sceptic passes' figures | `firmware/README.md` §7, §8 | as stated there |
| Updater checks: charset, any-difference rule, JSP rule, image ID and universal ID with old-slot erase, MD5 over encoded bytes, no read-back, factory folder from 1.30, error codes | `firmware/11-storage-update.md` §2–§3 and its verifier table | confirmed (static) |
| Order of writes; IC331 split at `0x40000`; marker timing; watchdog restart | `11-storage-update.md` §4 | confirmed (static); slot steps also confirmed (emulator) |
| Sub-CPU and front-unit bootloader paths; magics; no read-back | `11-storage-update.md` §6 | confirmed (static); not run |
| Frequency to the sub CPU as BCD, not to an FPGA register | `firmware/08-hw-links-fpga-subcpu.md`; README §2.4 | confirmed (static) |
| GR-FILE over Renesas's SD driver 4.01 | `11-storage-update.md` §1 and verifier item 1 | vendor inferred; "GR-FILE" string confirmed (bytes), checked in the E1.50 image for this page |
| Treck-style stack, no TLS, telnet engine | `firmware/10-network.md` §1, §7 and its verifier section | confirmed (static); "Treck" inferred |
| Library list and build ID | `firmware/14-misc-protection-power.md` §8 | confirmed (static) |
| libjpeg 9c | its version string, found in the E1.50 image for this page, 24 Nov 2026 | confirmed (bytes) |
| DD mode exists; a candidate data path reported on SCIF6 (FPGA → SCIF6, DD_DIN P11_2, DD_CLK P11_0; main CPU runs DD over SCIF6), superseding the FPGA+Ethernet guess; "no DD mode" corrected | IC-9700 manuals' DD chapter, as cited in `firmware/README.md` §5 and `10-network.md` (synthesis notes); `09-dstar-dvdsp.md`; SCIF6 candidate reported (the firmware study); SCIF6 transmit set-up at `0x2022dc24` ([firmware-implementation.md](firmware-implementation.md)) | confirmed (manual); SCIF6 transmit confirmed (static); receive reported; DD receive and the Ethernet bridge unknown |
| Release dates | Icom America firmware pages 2400–2406, 2650, 2709, 3251, 3338, 4407; Icom Japan driver pages (3557 … 8599), as saved with each file, 22 Nov 2026 | confirmed (pages) |
| Public FPGA / DV DSP numbers | the same Icom America pages | confirmed |
| Internal versions, parts changed, settings signatures, CI-V additions | `firmware-versions-diff.md` §1, §4, §5 | confirmed |
| Release-note items and their code ties | `firmware-versions-diff.md` §3, §7 | items confirmed (Icom's notes); ties mostly inferred |
| 1.50 features and "As of August 2025" | Icom, *IC-9700 Firmware Update Information* (A7508-17EX, Version 1.50 sheet) | confirmed |
| All 31 boot in the emulator | `bring-up.md` gate 24 | confirmed (emulator) |
| Calibration record (206 B at `0x3fd00`), destination record at `0x3fc81` → band-edge table, universal image id with conditional old-slot erase, MD5 over the encoded payload compared after the inactive slot is written, six older settings layouts migrated, sub-CPU `ICOM3913S`/SCIF3 and front-unit `ICOM3913F`/SCIF4 handoffs | an independent static analysis, 24 Nov 2026 (`icd-ic9700internalsverif`) | confirmed (static); it also notes early-switch/marker-reset paths (`0x2005fc7c`, `0x2005fd34`) that run before the install-time MD5 compare, so the marker does not *always* move after the digest |
| CS1 is an 8 KB window (A10–A12 decode); writes on WE1 only (RZ_WE0/ball B20 unused); reads are a per-bit mux over mailbox X, a 512×16 and a 1024×16 dual-port RAM and readback registers, with no read-side FIFO | OpenHamShack project, 30 Nov 2026 (structural FPGA trace) | confirmed (structural); the "mailbox X at offset 0" reading superseded by the window map below |
| CS1 window map: `+0x000`–`+0x3FF` ARM scratch RAM, `+0x400`–`+0x7FF` mailbox X (`M10K.087.112/114`, system soft CPU param/status RAM = the ARM "receiver registers"), `+0x800`–`+0xFFF` mailbox R2 (`M10K.094.113/114`, DSP soft CPU scope interface), `+0x1000`–`+0x1FFF` unassigned | OpenHamShack project, 30 Nov 2026 (inverter-aware netlist decode); `+0x000` owner internal analysis notes | confirmed (structural) |
| CS1 `+0x000`–`+0x3FF` is ARM scratch RAM (`M10K.072.114` + `M10K.087.113`, 512 halfwords, both ports ARM-facing, written from `RZ_D`, addressed `RZ_A1`–`RZ_A9`, clocked `RZ_BCLK`, selected `A12`–`A10` = 0); nothing else writes it; the one-shot bulk DMA reads back these scratch halfwords (offsets 0–14), and the ARM's `+8`/`+4` writes are scratch markers, not Nios commands/acks | OpenHamShack project, 30 Nov 2026 (static analysis) | confirmed (structural) |
| `+0x420`/`+0x520` tuning handler `0x0100735c(0/1)` programs receiver instances at Nios `0x81500000` (MAIN) / `0x81508000` (SUB): 8-bit coarse at `+0`, masked 26-bit residual at `+4` from X `+0x320`/`+0x324` plus the signed 13-bit offset; argument 2 is a common-processing branch (`0x8140xxxx`, X `+0x328`), not a third receiver; passband builders write a section record at receiver `+0x1868` | OpenHamShack project, 30 Nov 2026 (static analysis) | confirmed (static) |
| ARM ↔ system soft-CPU protocol: ARM `+0x73c` low nibble polled, 206 parameter words compared to a shadow with per-word handlers, ack nibble reflected at `+0x7e8`; a parameter interface, no opcode/command path (words `+0x420`/`+0x520`, `+0x440`/`+0x540`, `+0x444`/`+0x544`, `+0x4e0`/`+0x5e0`; `+0x738` separate) | OpenHamShack project, 30 Nov 2026 (static analysis) | confirmed (static) |
| DSP soft CPU services the two R2 scope units (request `+0x0c`, response `+0x10`, 475 bytes `+0x40`); no code loader for either soft CPU and no ADC/mixer-IQ/IF copy into mailbox X or R2 | OpenHamShack project, 30 Nov 2026 (static analysis) | confirmed (static); the no-loader/no-copy result is a bounded static finding |
| System core sets 0–4 cover `0x01000000`–`0x01027fff` contiguously, set 3 holds code tail/rodata/`.data` load image and set 4 continues it plus `.bss` (resolving `.data` placement); DSP Nios II reset `0x00120000`, exception `0x00120020`, startup `0x00120244`, `gp 0x0013018c`, `sp 0x0013ffd0` | OpenHamShack project, 30 Nov 2026 (inverter-aware netlist decode) | confirmed (static); per-bit bank-mux order open |
| IC331 top four 64 KiB sectors (`0xFC0000`–`0xFFFFFF`) hold four 1,024-byte calibration arrays (four metadata words each at `+0x400`), SPI-read by the system soft CPU; 8-byte identification block at `0x040000` — the space above the bitstream is not free, correcting "unknown content" | OpenHamShack project, 30 Nov 2026 (inverter-aware netlist decode) | confirmed (static); offsets software-requested, not a wire trace |
| The four IC331 calibration arrays are receive gain/AGC-response linearisation plus detector/meter calibration, one per RF path: `0xFC0000` 2 m direct, `0xFD0000` 70 cm direct, `0xFE0000` 23 cm IF (routing bit clear), `0xFF0000` 23 cm IF (routing bit set); both receivers install all four | OpenHamShack project, 30 Nov 2026 (static analysis) | per-path assignment high confidence; analogue interpretation moderate |
| FC_DREQ (ball G12 → P1_8/DREQ0) is a software-written output-port bit, not a hardware FIFO flag, counter or divider | OpenHamShack project, 30 Nov 2026 (structural FPGA trace) | confirmed (structural) |
| No structural raw-sample (I/Q) route from the ADC to the CS1 bus; the mailboxes' FPGA side is fed from the DSP-domain chain (shortest ADC→mailbox path 38+ cells) | OpenHamShack project, 30 Nov 2026 (structural FPGA trace / mailbox trace) | confirmed (structural) |
| `fpga_bulk_dma_init` (`0x2006c538`) has one caller (power-on); `fpga_bulk_dma_stop` (`0x2006c6cc`) three (power-off/standby); no runtime reconfiguration or command path | OpenHamShack project, 30 Nov 2026 (static analysis of E1.50/v14) | confirmed (static) |
| Two 40,000-byte buffers (`0x204671e0` RAM, `0x0c2d99c0` SDRAM) in that init's literal pool, each once, in E1.50 and v14; no software reads them, and the VDC5/OpenVG/Ethernet/SD/USB/JCU/ROMDEC consumers are specifically excluded (display/framebuffer hypothesis contradicted; port-10 not paced by them) | OpenHamShack project, 30 Nov 2026 (static analysis); consumer exclusion and block-mode decode by an independent review, 30 Nov 2026 (via OpenHamShack), and the 9700 Emulator session | confirmed (static, two sources); purpose unknown (boot-time exercise/handshake plausible, low confidence) |
| The bulk DMA is `CHCFG0` **block mode** (TM=1; DMS=REN=RSW=RSEL=0; SDS 16-byte source, DDS 128-byte destination): one accepted DREQ runs the whole 40,000-byte transaction, ch0 never re-armed (CHCTRL command bits zero, REN=0), so at most one block per power-on — not 2,500 handshakes; ch6 then copies it to SDRAM | independent review, 30 Nov 2026 (via OpenHamShack) (RZ/A1H manual R01UH0403EJ0700 §§9.4.8–9, 9.6.1, 9.7.1), corroborated by the 9700 Emulator session | confirmed (static, two sources) |
| IC331 FPGA image runs `0x100000`–`0x8d455c` (8,209,756 B); the `0xFF` tail from `0x8d436c` is the image's own 495 bytes; the space above (`0x8e0000`–`0xffffff`, 7,471,104 B) can't hold a second copy; image not encrypted; Mistral round trip byte-identical | OpenHamShack project, 30 Nov 2026 (`.rbf` size field + CRC16) | confirmed (bytes); no modified image accepted by a radio |
| The FPGA's 224 width-one M10K blocks are two Nios II soft CPUs (system-domain 5×32 + DSP-domain 2×32 initialised, of 8 system + 4 DSP read banks), not one; 3.25→3.27 changes the system core only (DSP core byte-identical) | OpenHamShack project, 30 Nov 2026 and internal analysis notes, and the 9700 Emulator session (icom-emu `main` f9af9de; Nios II disassembly `main` 4342f78) | split and Nios II ISA confirmed (structural + disassembly, two independent traces) |
| 3.25→3.27 is a relink, not a rewrite: 3.27 deletes one 3-instruction call (3.25 `0x010081dc`–`0x010081e7`, to helper `0x01007ca8` arg 3) in the per-receiver TX/RX state routine `0x01007e24` (off the `+0x738` poller); the rest shifts down 12 bytes and relinks (1,019 call/jump relocations, 510 address constructions, 141 pointers, zero unexplained; before word 8311 only 342 differ, after it 3.27[i]==3.25[i+3] for 14,979/16,262); deleted call pulsed a receiver-processing control bit (reset-like, inferred); DSP core byte-identical | OpenHamShack project, 30 Nov 2026 (static analysis), and the 9700 Emulator session's re-diff (icom-emu `main` db2a808) | confirmed (disassembly, two independent diffs); control-bit meaning inferred |
| The 224 soft-CPU blocks are writable 32-bit RAM lanes: port B unrouted, each with 12 ADDRA + DATAAIN.0/WREN write + DATAAOUT.0 read, written only by its own CPU's bus (no ARM/IC331/cross-CPU port); 7 initialised banks of 32 by write-enable (system code 0/1/2 + data 3/4, DSP code 0 + data 2) within 8 system + 4 DSP read banks; `DATAAIN.4` likely address bit 12 (width-1, 8,192 positions) | independent review, 30 Nov 2026 (via OpenHamShack), and the 9700 Emulator session (icom-emu `main` 3523643, retracting its earlier "shared 13-bit port-B" reading) | confirmed (structural, two independent traces); run-time write, per-bit bank-mux order, `.data` placement and `0x81xx` register identities open (code bases and vectors confirmed); `DATAAIN.4` = addr bit 12 inferred |
| Select-1 shadows: desired `0x204109ce`, last sent `0x204109d2`; select-2 desired `0x204109cc`, last sent `0x204109d0`; an update proceeds only when desired = last sent | E1.50 code read, 12 Dec 2026 | confirmed (static) |
| Stock's select-1 shadow `0x204109d2` reads `0x228c` in FM (mode index 7), the FM row of the per-mode table | a real IC-9700 (E1.50), 12 Dec 2026 (OpenHamShack), after an earlier OpenHamShack image | confirmed (radio) |
| DV → FM exit order: DSP_PD low, `+0x404`/`+0x444`/`+0x620`, `+0x73c` commit, op `0x01` by DMA, request wait, two PIO dummies, 4-byte reply, DSP_PD high last ~0.83 ms after the commit; CS2 `+0x0` rewritten from its shadow every 0.5 ms | traced execution of E1.50 with Icom's DSP image, 12 Dec 2026 | confirmed (static) |
| CS1 readback `+0x720` = MAIN's applied frequency in Hz; `+0x74c` = FM noise-squelch input (`0x3f` in SSB) | a real IC-9700 (E1.50), 3 Dec 2026 (OpenHamShack) | confirmed (radio) |
| DV-mode mailbox-X snapshot: CS1 `+0x440` = `0x80270000`, `+0x444` = `0x00001000` (FM `0x0c`/`0x0b`), `+0x448` = `0x0000ff00` | a real IC-9700 (E1.50), 3 Dec 2026 (OpenHamShack) | confirmed (radio) for the snapshot |
| Mode/filter byte `0x2047a42b`: mode high nibble (8 = DV), 0-based filter low nibble (`0x10` = USB FIL1) | E1.50 firmware; high nibble seen in DV on a real IC-9700 (E1.50), 3 Dec 2026 (OpenHamShack) | confirmed (static/radio) |

Credits: the generation-2 format, the decoder and the flash layout are SQ6EMM's
(`ic705-ic9700-ic905-bring-your-own-firmware`, MIT; cited, not copied). The cross-version report,
the unit checks, the DV-DSP and FPGA image analysis, the test results and the fourteen-part
firmware study are the 9700 Emulator session's (icom-emu, MIT). The table design the CI-V engine shares with the IC-7300 is jeskko's.
