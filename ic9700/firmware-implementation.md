# IC-9700 firmware implementation reference

This is the control-contract reference for the IC-9700: what the firmware writes
and reads to run the radio, at register, bit, field, timing and ordering level.
It is organised one contract per subsystem and is detailed enough to reason about
a replacement firmware. The physical parts these contracts drive are in
[hardware-reference.md](hardware-reference.md); the higher-level overview is in
[firmware.md](firmware.md) and [signal-chain.md](signal-chain.md).

**Evidence marks.** Every non-obvious fact carries a mark: **confirmed** /
**inferred** / **unknown**, with a parenthetical source — **(radio)** measured or
read back on a real IC-9700, **(manual)** from the service manual, **(static)**
from study of the E1.50 firmware (its code read, or its execution traced),
**(structural)** from the FPGA fabric. A later per-field definition or explicit
correction wins over an earlier dated hypothesis. Where two readings disagree,
both are kept and the disagreement dated.

**Provenance.** Facts here are about the radio. Sources are firmware addresses
(global E1.50 MAIN, FPGA image 3.27, SUB V2.10-E00), service-manual pages, or
measurements. No firmware bytes, instruction listings, coefficient payloads or
per-unit calibration values are reproduced; a source address is a citation, not a
value to copy out of the firmware.

**Transmit material.** This reference includes the transmit control contracts
(keying sequence, modulation routing, PA/bias/drive/APC and protection). It
documents how a type-accepted amateur transceiver's firmware controls its own
transmitter, for understanding and for licensed experimental firmware on hardware
you own. It is **not** a guide to transmitting outside the bands or limits the
radio is type-accepted for; nothing here is written to defeat band or region
restriction. Operate only within your licence.

**Addressing conventions.** Addresses and register displacements are hexadecimal
unless marked decimal. The main CPU reads the FPGA through CS1 at `0x04000000`
and the CPLD through CS2 at `0x08000000`. The FPGA's two soft CPUs have their own
address domains (the system core's X region and the DSP core's), which are *not*
main-CPU apertures; where a soft-CPU address is given it is labelled as such.
Integer division truncates toward zero unless stated otherwise.

**What this page holds.** Three chapters so far: the D-STAR DV DSP (its image, the I²S and RSPI0
links, start-up and sleep, and a guide for an open DV modem); the FPGA and its two Nios II soft
CPUs; and transmit (signal path and modulation source, key-up and unkey, DV transmit, TX Delay and
SEND, RF power, ALC and APC, thermal and fan, timers and failure, and what a replacement must do).
Receive, the front panel, the sub-CPU link, the scope, settings and LAN/USB control are covered
on the other IC-9700 pages: [signal-chain.md](signal-chain.md), [front-panel.md](front-panel.md),
[firmware.md](firmware.md), [eeprom.md](eeprom.md) and [civ.md](civ.md).

## The D-STAR DV DSP (C5517): firmware, control and a contributor guide

The IC-9700 does **all** of D-STAR on a dedicated DSP (TMS320C5517) — the GMSK
modem, the AMBE vocoder, header FEC/CRC and slow-data scrambling. The main CPU
never touches GMSK or AMBE; it drives the DSP over a control link and the DSP
exchanges audio/symbols with the FPGA directly. The physical chip, its boot
flash (IC331) and the access paths are in
[hardware-reference.md](hardware-reference.md); this chapter is the firmware
contract, written so an outside developer could take on an open DV modem for the
part. Confidence is tagged on every claim.

### What the DSP does, and its image

The DSP image carries the **AMBE vocoder** (licensed; unchanged since firmware
1.02) plus the GMSK modem and D-STAR framing. Icom's licence notice says the radio embodies DVSI's
**AMBE+2™** voice coding technology, which includes D-STAR's AMBE mode (Basic Manual A7508H-1EX-7,
"Voice coding technology"; **confirmed (manual)**). The image shows that mode only: no half-rate mode
of the kind DMR or System Fusion use was found (**confirmed (static)**). The same notice forbids
extracting, decompiling or disassembling the vocoder, so it is documented here only as an opaque
block. (Revised 13 Dec 2026: earlier editions said there was "no AMBE+2 in the image".) The image is a ~5,200-byte loader (loader entry
`0xF256`) plus a main image of 171,366 loaded bytes, of which 93,292 are the
opaque licensed AMBE blocks at DSP program ranges `[0x30000,0x3B636)` and
`[0x3FBF0,0x4B226)`; the rest (≈ 78 KiB) is non-opaque code/tables. Loader and
program live in IC331's `[0, 0x40000)` 256 KiB partition (see the region map in
the hardware reference); the application boot table at flash `0x10000` has entry
`0xA9AC`.

### Audio links: I²S to the FPGA

Audio never passes through the main CPU. The DSP talks to the FPGA over a
dedicated I²S family — `DX_DVTX`/`DX_DVRX` and `DR_DVTX`/`DR_DVRX`, separate from
the main CPU's SSIF audio. The FPGA is the I²S master; the DSP configures `I2S0`
and `I2S2` as **stereo 32-bit slaves and keeps every other frame** (a 48 kHz
payload on a 96 kHz frame) (**confirmed (static)**). Received speech goes
DSP → FPGA → DAC → speaker. **What the receive-side I²S carries is not proven**: Icom calls it
"DV voice and modem", and because the FPGA does everything else from ADC to
audio, it is more likely demodulated GMSK bits / soft symbols plus vocoder audio
than wideband discriminator or I/Q (**inferred**; this is the single fact that
would most change an open-modem design, and it wants a read-only logic-analyser
capture of `DX_DVRX`/`DR_DVRX` to settle).

**The transmit direction is settled** (**confirmed (static)**, DSP program 3.62 read, 16 Dec 2026;
the licensed vocoder was not read). `DR_DVTX`, the DSP's I²S2 output, carries **16-bit signed
instantaneous-frequency samples**, the FM drive itself, not I/Q, symbols or bits: 48 k samples/s
in the upper half of the left slot of every other frame, with the right slot 0, which is 10
samples per 4800 bit/s symbol. The **Gaussian filter is in the DSP** (32 taps, BT 0.5), and the
amplitude, DC offset and polarity of the output are set by DSP op `30`. The modulator is binary
GMSK only: the op `40` test patterns (1010, PN9) skip the framing but keep the shaping, the
op `70` gateway path is the same 4800 bit/s GMSK, and the DSP's non-DV PCM path is low-passed at
about 3.9 kHz. No main-CPU command writes arbitrary samples to `DR_DVTX`. In the other direction
the DSP takes microphone audio on I²S2 at 48 kHz and decimates it 6:1 to 8 kHz into a five-slot
vocoder frame queue. Whether the fabric filters `DR_DVTX` on its way to the modulator is
**unknown**; D-STAR's long runs of equal bits suggest a DC-coupled route (**inferred**).

### Control link: RSPI0 (main CPU ↔ DSP)

RSPI0 carries **control only** (**confirmed (static)**): byte mode, DMA channels
13/14, framed packets up to 45 bytes of the form `L, op, payload…, 0xFF`. Flow
control is on **CPLD `+0xa` bit 1**: when a reply is queued the DSP raises the
request and releases it after exactly four receive clocks. Stock sets the
RSPI0 bit rate to **1 Mbit/s**: `SPBR` = 3, `BRDV` = 3, so P1φ 64 MHz / (2 × 4 × 8) (**confirmed
(static)**, from E1.50's register set-up; not yet measured on the wire). That is ample for headers,
9-byte voice frames and status, but too slow to carry 48 kHz complex 16-bit samples (~1.5 Mbit/s).
A raw-sample route to the main CPU therefore cannot go over this link at stock rate. (Filled 10 Dec
2026; earlier editions had it as unknown.)

Main CPU → DSP commands (**confirmed (static)**):

| Command | Meaning |
|---|---|
| `03 00` | status request (a fallback; see below) |
| `08 01` | operating bits, including **DV-on per side** (MAIN/SUB). Stock sends it in three forms that differ in one mode byte: a start-up form at main-loop start, a DV form on entering DV and an FM form on leaving it |
| `12 30` | op 30, a parameter bank (L = 18), sent once at main-loop start |
| `0c 31` | op 31, a second parameter block (L = 12), sent once at main-loop start |
| `29 03 / 74 / 76` | own header / queue-A / queue-B headers (transmit) |
| `10 70 / 77` | DV frames into queue A / B (transmit) |
| `02 72` | queue room |
| (various) | scalar settings |

DSP → main CPU replies (**confirmed (static)**):

| Reply | Meaning |
|---|---|
| `00` | status and version |
| `02` | DV state; bits for MAIN/SUB receive start |
| `04` | received header, 42 bytes; the source of the call signs shown |
| `06` | received digital code-squelch code (byte 0; byte 1 bit 7 = band). Compared with the band's code when DSQL is on; the main CPU sets its copy to `0xFF` (invalid) at power-up and at every end of reception |
| `08` | one slow-data block, both 3-byte halves, **already descrambled by the DSP** (see below) |
| `09` | DV error count, 16-bit big-endian; byte 2 bit 7 = band. Stored per band and shown only as "DV Err", the count mod 1000 in the RX-message line, behind one setting. Scale and counting window **unknown** |
| `41` | 6 bytes of DV-check data, used only in the factory DV-check mode: bit-reversed and sent out a serial port, never displayed |
| `60` | the received **14-byte DV frame**: sequence, flags, 9 bytes AMBE, 3 bytes slow data |
| `0C` | end of reception |
| `71 / 78` | transmit-queue acks |

No reply feeds the S-meter (**inferred**). The DV signal icon comes from reply `02`'s state byte.
Replies `06`, `08`, `09` and `41` and the layouts below are **confirmed (static)**, read from E1.50's
ARM code and checked by running stock firmware against synthetic DSP replies (15 Dec 2026), except
where marked.

**Slow data (reply `08`).** The main CPU has no descrambler and no superframe logic, so the DSP must
pair and synchronise the halves (**inferred**). Byte 0's high nibble is the type; byte 6 holds flags
(bit 7 band, bit 6 gateway path).
- `0x40` clears the 20-character message; `0x41`, `0x42` and `0x43` each add five characters, and an
  out-of-order block abandons the message. On `0x43`, bytes ≥ `0xF0` become `_` and the message is
  committed, with the sender's call sign, to the log, CI-V and the RX history.
- `0x3n` (1–5 bytes) is GPS / D-PRS data.
- `0x2n` goes only to a serial output, purpose **unknown**.
- `0x5n`, the header repeated in slow data, is ignored.
In the 14-byte DV frame (reply `60`), byte 1 bit 6 marks end of stream; its low bits are probably the
frame counter (**inferred**).

**D-STAR receive by replacement firmware on the radio** (**confirmed (radio)**, 16 Dec 2026). An
OpenHamShack image running from RAM drove the DSP itself on MAIN at 438.700 MHz in DV, receiving the
operator's own hotspot as it linked to and unlinked from a reflector. The DSP's replies decoded as
described above: the header gave the four call-sign fields, and the slow-data message came through as
"Linked to …" and then "Not linked". Replies seen on the wire included `08 42 …` and `08 43 …` (message
blocks, five characters each), a repeated `08 66 66 66 66 66 66` (filler slow data), `0c 00 00` (end of
reception) and `02 00 00` (DV state), each ending in the `0xFF` terminator. Open: an all-blank header
arriving late in a stream, and the exact format of the DSP's first (version) reply.

**The operating command (op 01, six payload bytes P0–P5).** In MAIN-only DV receive stock sends
`10 00 00 0a 00 00` on entry, `10 00 00 02 00 00` while steady and `18 00 00 02 00 00` with a signal
present.
- **P0:** bits 3 and 2 = signal present on MAIN and SUB; bit 4 = a transmit-routing flag, 1 in every
  receive case (meaning **unknown**); bit 0 = DV transmit active and bit 1 = transmit-start one-shot
  (both **inferred**). "Signal present" follows the S-meter crossing a threshold, not the squelch
  decision.
- **P1:** bit 4 = gateway terminal mode; bit 7 = one setting, possibly Digital Carrier Sense
  (**inferred**).
- **P2:** bit 7 = DV fast-data transmit (**inferred**).
- **P3:** bit 7 = access-point mode; bit 6 = gateway band; bit 5 = a gateway setting (meaning
  **unknown**); bit 4 = transmit side (**inferred**); bits 3 and 2 = one-shot decoder restart for MAIN
  and SUB, raised on DV entry, a retune of more than 5 kHz, a settings load, DSP wake and end of
  signal; bits 1 and 0 = MAIN and SUB in DV.
- **P4** = 0. **P5:** bit 0 = gateway-path restart one-shot.

The op 01, 30 and 31 rows, and the three forms of op 01, are **confirmed (static)**, observed by
traced execution of E1.50 with Icom's DSP image running (11 Dec 2026); none of the three
start-up frames drew a reply in that trace.

### Startup and the audio gate

Stock's order of operations (**confirmed (static)**): release **CS2 `+0` bit 5**
(the DSP reset); wait up to **2 s** for an unprompted status frame, otherwise send
`03 00 01` and wait **400 ms**; a mode change to DV sets `08 01` DV-on for that
side. (An earlier note that the **CS1 `+0x738`** gates route the DV audio is unsupported: `+0x738`
holds the per-receiver audio gates and processing mutes, and nothing found ties it to DV specifically;
withdrawn 10 Dec 2026.) The main CPU's wait is
**bounded, not an infinite poll** (the startup routine waits 2,000,000 µs then
`03 00 01` then a further 400,000 µs), which strongly suggests a dead or missing
DSP leaves the main CPU, FPGA and every non-DV mode (FM, SSB, CW, RTTY, AM, DD)
working, with only DV unavailable (**inferred**, not proven on hardware). The
FPGA's own DV-select register bits are **unknown**.

**The normal path, and DSP sleep** (**confirmed (static)**, observed by traced execution of
E1.50 with Icom's DSP image running, 11 Dec 2026). The 2 s wait and `03 00 01` above are a
fallback: in the trace the DSP raised its request about 1.4 ms after the reset release, and the
fallback never ran. `03 00 01` was never sent, at boot, in FM, in DV or across the FM↔DV changes.
What stock does instead:

1. After the reset release it reads the DSP's unprompted 22-byte status frame (op `00`), then
   a second unprompted frame, the operating report `04 02 00 00`.
2. At main-loop start, with DSP_PD (CS2 `+0` bit 3) low, it sends op 01 (start-up form), op 30
   and op 31, about 9 ms apart.
3. It then raises DSP_PD, letting the DSP sleep, and leaves the link silent: in FM there is no
   traffic either way and the request line is not polled.
4. FM → DV drops DSP_PD. Stock waits about 9.3 ms without polling, then sends op 01 (DV form).
   The DSP's wake report, `04 02 00 00`, arrives on MISO inside that same transfer. In DV the
   request line is polled every 0.5 ms tick; at idle no frames pass either way.
5. DV → FM sends op 01 (FM form) with DSP_PD still low, reads the DSP's `04 02 00 00`, and raises
   DSP_PD again. The FM form is `10 00 00 08 00 00`, and DV → USB sends the same; the raise
   changes bit 3 alone, `0x33` → `0x3b` with MAIN and SUB on 2 m and 70 cm (**confirmed
   (emulator)**, stock E1.50, 25 Dec 2026).

A MAIN/SUB exchange (CI-V `07 B0`) in FM also produced the DSP's op 02 report and woke its clocks
(see [hardware-reference.md](hardware-reference.md), "The TMS320C5517"), so stock appears to
wake the DSP on an exchange as well as on DV entry; the mechanism was not captured.

**What a replacement must do** follows from that (**inferred** from stock's behaviour; nothing
here has been tried on a radio): hold DSP_PD low for the whole of an exchange, and allow about
10 ms after its falling edge before clocking; read MISO during every transfer, because the DSP's
wake report arrives inside the CPU's own frame; and do not reset the DSP (bit 5) unless the
22-byte status and the `04 02 00 00` report that follow are then clocked out, since stock sends
nothing after a reset until both are read. Keep CS2 `+0` bits 0–2 at the bands actually in use
(`0x39` on 2 m, as a radio showed) and change only bit 3 for the DSP; the bit map is in
[../common/links/fpga-link.md](../common/links/fpga-link.md). The per-transfer DMA set-up is in
[../common/links/dsp-protocol.md](../common/links/dsp-protocol.md).

**23 cm DD** (128 kbit/s GMSK decisions on SCIF6) bypasses the C5517 entirely;
its producer is **unknown** (see the DD note in [signal-chain.md](signal-chain.md)).

### Getting started: an open DV modem on the C5517

For a developer who wants to run their own code on this DSP. **Everything here is
documentation of the stock radio and public datasheets; it is not a modification
recipe, and writing a real DSP image to a radio is the last step, needing the
owner's sign-off.**

**The part.** TMS320C5517, C55x fixed-point, 320 KiB on-chip RAM, 256 KiB usable
code/table space in the flash partition, a running clock not yet measured (rated
to 200 MHz). Datasheet and manuals:
[datasheet SPRS727C](https://www.ti.com/document-viewer/TMS320C5517/datasheet/detailed_description),
[TRM SPRUH16B](https://www.ti.com/lit/ug/spruh16b/spruh16b.pdf),
and the peripheral guides SPRU371F/374G/375G and SWPU067E/073E.

**Toolchain.** TI's C5500 Code Generation Tools (`cl55`) and Code Composer Studio
are free of charge, but **legacy** — CGT 4.4.2 is TI's stated final release, so
there will be no further fixes or optimisation. There is **no working open-source
C compiler** for the C55x (an open `c55x-binutils` assembler/linker exists but is
described by its authors as not production-ready, and the old GCC C54x port is a
different, incompatible ISA). Hand assembly is the fallback for hot loops.

**Where the image lives and how big.** IC331 `[0, 0x40000)` = 256 KiB: loader at
`0`, application boot table at `0x10000` (entry `0xA9AC`), resources at `0x40000`,
the 4-byte marker at `0x03FFFC`. The DSP boots itself over SPI; the main CPU does
not feed it. 320 KiB on-chip RAM comfortably holds a modem's working state; the
256 KiB flash partition fits a one-mode build with headroom and a multi-mode
build only tightly.

**Interfaces a replacement image must honour.** To interoperate with the stock
main CPU: the RSPI0 command/reply contract above (`03`/`08`/`29`/`10`/`02` in,
`00`/`02`/`04`/`60`/`08`/`0C`/`71`/`78` out), the `L,op,…,0xFF` framing and the
CPLD `+0xa` bit 1 flow control; the I²S slave setup to the FPGA (stereo 32-bit,
every-other-frame, FPGA as master); and the `0x03FFFC` marker so the DSP loader
will run the image. A standalone modem that ignores the stock main CPU need only
honour the I²S link and the marker.

**Recovery, and what is unknown.** The DV-DSP region and the FPGA bitstream are
disjoint byte ranges of the same part, so a DV-DSP write failure should not touch
the FPGA image. The DSP's only boot check is the `0x03FFFC` marker; what a bad
image does (hang vs. refuse) is **not traced**. Because the main CPU's wait for
the DSP is bounded, a bad DSP image **very likely** leaves the radio otherwise
bootable with only DV failing, and a stock SD update rewrites the DV-DSP region
by the same ARM/SPIBSC1 path that installs it — so it **should** repair a bad
region — but **neither is proven on real silicon** (**inferred**; no radio was
written). Treat recovery as unverified until a marker-fail case and an SD repair
have actually been exercised.

**Open problems for an open DV modem.**
- A **fixed-point AMBE port** is the real work. The published vocoders (mbelib,
  OP25-class encoders) are floating-point C; the C55x has no FPU, so every
  codebook search, LSP interpolation and gain calc needs manual requantisation to
  Q15/Q31 — a multi-iteration hand port, not a recompile, and the dominant risk
  for real-time fit. (Codec2/M17 is better placed but its fixed-point ports tend
  to cost *more* MIPS than the float reference, not less.)
- A **GMSK / 4FSK modem** (D-STAR 4800 bit/s GMSK; DMR/YSF/C4FM 4800 baud 4FSK):
  matched filter + timing recovery + small-K Viterbi/block FEC. Individually
  modest (order ~5 MIPS for GMSK, ~15–20 for 4FSK — **inferred estimates**, not
  benchmarked on this part).

### Open questions (DV DSP)

- What the FPGA → DSP receive I²S actually carries (demodulated bits/symbols vs. wider) —
  the key unknown for receive; wants a read-only `DX_DVRX`/`DR_DVRX` capture. The transmit
  direction is settled (`DR_DVTX` carries frequency samples; "Audio links" above).
- The RSPI0 bit rate as measured on the wire (stock programs 1 Mbit/s, above).
- The FPGA's DV-select register bits; the `08` slow-data field layout; whether
  decoded DV audio also appears on `DX_REC` (for recording/TCI).
- The DSP's actual running core clock after its PLL programming.
- On real silicon: what a failed `0x03FFFC` marker check does, and whether a
  stock SD update repairs a bad DV-DSP region.
- The 23 cm DD modem's producer (bypasses the DSP).

## The FPGA (IC7601) and its two Nios II soft CPUs: a contributor guide

The IC-9700's signal processing lives in the Cyclone V FPGA (IC7601), which
carries **two independent Nios II soft CPUs**. The physical device,
configuration path and wiring are in
[hardware-reference.md](hardware-reference.md); the CS1 register-window map, the soft CPUs'
disassembly and the parameter protocol are in [firmware.md](firmware.md), which is the fuller
and later account (see also [peripheral-map.md](../common/hardware/peripheral-map.md)).
This chapter summarises it and adds what matters to a developer considering open FPGA or Nios
work: the bitstream's integrity, the interfaces a modified design must keep, and recovery. Confidence is tagged per claim.

An independent re-derivation (7 Dec 2026) confirmed the Nios reset addresses, the loader register
sequence, the block-mode one-shot bulk-DMA set-up, `FC_DREQ` → P1_8, the runtime SPI balls, the
IC331 part and the absence of supported partial reconfiguration. It refuted an earlier
pin-isolation claim (`DCLK`/`DATA0` do reach the main CPU, as the
[hardware reference](hardware-reference.md) now says), and it could not re-derive the purely
structural claims (mailbox dimensions, soft-CPU bank layout, the no-raw-I/Q negative), which rest
on the fabric decode.

### The bitstream

Stored in IC331 at `0x100000`–`0x8D455C`, **8,209,756 bytes**, located from the
header size field and confirmed by its CRC16 and an independent decompressor
(**confirmed (static)**). It is **not encrypted** — it decodes cleanly with no
unknown bits; options are compression on, `JTAG_ID 19ddaf04`, `IDCODE 14`,
background CRC error-detection and scrubbing **off**. A decode→re-encode round
trip is **byte-identical** to the stock image once the 8 writable MLABs (which
Quartus leaves out of the EDCRC) are handled, so a modified image limited to M10K
contents (e.g. a soft-CPU code change or a table edit) can be produced with every
frame CRC and the EDCRC correctly recomputed (**confirmed (static)**, from source;
not yet accepted by a radio). **No partial reconfiguration**; a change replaces
the whole stock image in place, and the ~7.1 MiB of IC331 above the image is
**too small for a second full image**, so an IC331 write needs its own recovery
story. Other integrity checks on the FPGA path (the version tag at `0x0FFFF8`, the
updater's unkeyed MD5) are in the [hardware reference](hardware-reference.md); none
is a signature.

### The two Nios II soft CPUs

Two independent soft CPUs, each with its own tightly-coupled code memory in M10K blocks. Both
cores have been de-interleaved and disassembled as **Nios II** (**confirmed (structural +
disassembly)**); the bank layout, the memory maps, the 3.25 → 3.27 relink and the evidence for
each are in [firmware.md](firmware.md), "Where a new mode would run", which supersedes this page's
earlier reading that the ISA was only inferred and the code could not yet be assembled. In
summary:

| Soft CPU | Clock domain | Code memory | Nios reset / exception |
|---|---|---|---|
| System | system (×3 MCLK) | 160 width-1 M10K = 5 banks × 32-bit | `0x01000000` / `0x01000020` (startup `0x01000244`) |
| DSP | DSP (×2 MCLK) | 64 blocks = 2 banks × 32-bit | `0x00120000` / `0x00120020` (startup `0x00120244`) |

These are Nios **byte addresses**, not ARM CS1 offsets. Port B of the code memories is unrouted;
they are writable 32-bit RAM lanes, each set written only by its own processor's bus. The system
CPU owns `FC_DREQ` and the IC331 runtime SPI read; the DSP-domain processing chain (DSP
multipliers and self-accumulating buffers, ~1,140 cells) feeds the mailboxes.

### The ARM ↔ FPGA interface, and why there is no raw-I/Q route

The main CPU's 8 KB CS1 window is mapped in [firmware.md](firmware.md), "The CS1 window structure
and the FPGA bulk-DMA path": `+0x000`–`+0x3FF` ARM scratch RAM, `+0x400`–`+0x7FF` **mailbox X**
(512×16, the system soft CPU's parameter and status RAM), `+0x800`–`+0xFFF` **mailbox R2**
(1024×16, the DSP soft CPU's scope interface) and `+0x1000` upward unassigned (**confirmed
(structural)**). That decode supersedes an earlier reading here that left open which mailbox
answers offset 0. The CPU-side RAM address comes straight from the address pins and **no read
pointer advances: it is not a FIFO**. `FC_DREQ` (→ P1_8) is one bit of a software-written output
port, not a hardware FIFO flag, and the single ~40,000-byte bulk DMA is **block-mode and
one-shot**, reading back the ARM's own scratch halfwords once per power-on; it does not pace the
port-10 bus (**confirmed (structural)**). The ARM drives the system Nios by changing parameter
words in mailbox X and raising the `+0x73c` commit nibble ([firmware.md](firmware.md), "The ARM ↔
soft-CPU parameter protocol").

The consequence for anyone wanting I/Q: **there is no structural raw-sample route from the ADC to
the ARM bus.** The shortest path from an ADC pin to a mailbox is ~38–48 cells through the DSP
chain and the self-accumulating buffers — i.e. accumulated/filtered data (scope, FFT, meter-like),
not a sample copy — and a bounded static search of both soft CPUs found no ADC, mixer-I/Q or IF
copy into either mailbox. I/Q could reach the ARM **only if a soft CPU deliberately copied it into
a mailbox**, which the stock code does not (**confirmed (structural)** for the absence of a direct
route; the no-copy result is a bounded static finding). See also the real IF path on the LAN side
in [signal-chain.md](signal-chain.md).

### Getting started: open FPGA or Nios work

**Everything here documents the stock radio; writing a modified bitstream to a
radio is the last step and needs the owner's sign-off and a proven recovery path.**

- **Device.** Cyclone V E `5CEFA9F23I7N` (see the [hardware reference](hardware-reference.md)
  for pins, config path and clock domains).
- **Toolchain.** Intel Quartus (Cyclone V support) for synthesis/bitstream, and
  an open bitstream library (the Mistral project) for decoding and *editing* a
  stock image at the fabric level — the decode→edit→re-encode round trip is
  byte-exact for M10K-limited changes, with frame CRCs and the EDCRC recomputed.
  Nios II is a standard soft core with GNU tooling, and the stock cores disassemble with it
  ([firmware.md](firmware.md)).
- **Where the code lives.** The whole configuration (fabric + both soft CPUs'
  code, held in M10K initialisation) is one bitstream in IC331 `0x100000`; there
  is no separate Nios firmware file. Changing what a soft CPU runs means changing
  M10K init inside the bitstream (and re-encoding), or replacing the design.
- **Interfaces a replacement/modified design must honour** to interoperate with
  the stock main CPU: the CS1 register window and the two mailboxes (X system-
  domain, R2 DSP-domain), `FC_DREQ`/`CPLD_WAIT`, the CS1-write rule (writes on
  `WE1`, `WE0` unused), the one-shot bulk-DMA hand-over, and — for DV — the I²S
  links to the C5517 (see the DV DSP chapter). The ADC (15 LVDS pairs, DDR off
  `ADCLK`) and DAC (DAC3482) formats are fixed by the board. Both are documented by their
  datasheets: the ADC's even bits arrive while `CLKOUT+` is low and odd bits while it is high,
  edge-aligned with `CLKOUT`, and the DAC takes I and Q word-wide on both edges of `DATACLK`
  (**confirmed (datasheet)**; [hardware-reference.md](hardware-reference.md), "LTC2156-14 dual ADC"
  and "DAC3482 transmit DAC").
- **Recovery.** Configuration streams from IC331 at power-up (passive serial,
  `MSEL[4:0]`=`10000`; `nCONFIG`/`nSTATUS`/`CONF_DONE` on the CPLD, `DCLK`/`DATA0`
  on the main CPU's P2_4/P2_1 through the CPLD mux); a bad bitstream is recovered by rewriting IC331 `0x100000` over the
  ARM's SPIBSC1 path (the same path the stock updater uses), **if** the ARM still
  boots to run it — unverified, and there is only one image slot (no in-place
  fallback), so treat an IC331 bitstream write as needing a rehearsed recovery
  before it is attempted.

### Open questions (FPGA / Nios)

- The per-bit bank-mux order of the soft CPUs' code memories (the cores are disassembled; this is
  what remains of the layout; [firmware.md](firmware.md)).
- Whether any mode copies wider samples (towards I/Q) into a mailbox beyond what the bounded
  static search covered.
- The runtime IC331-read sequencer: a soft-CPU routine or a hard state machine.
- The exact `ADCLK` rate (it is the ADC's `CLKOUT`, **inferred**, so it follows the encode clock
  on `ADC_ENC`); stock's ADC register A2 `CLKOUT` delay; whether stock enables the DAC3482's
  `SYNC`, `FRAME` parity or `PARITY` check. Inverter polarities from the structural trace are
  unreliable (the tracer treats `.bt` inverter records as constants).

## Transmit: the control contract

What the E1.50 main CPU writes and reads to key, modulate, set the power of and protect the
transmitter, and in what order. The physical parts (PA units, the slow DAC, the ALC/APC network,
the meter inputs) are in [hardware-reference.md](hardware-reference.md), "Transmit hardware"; the
overview of the transmit path, the DAC3482 and the port-10 mode bits is in
[signal-chain.md](signal-chain.md), "Transmit"; the CS1 and CS2 register maps are in
[../common/links/fpga-link.md](../common/links/fpga-link.md); the front lamp and SEND bits are in
[front-panel.md](front-panel.md), "What the main CPU writes to the panel".

**Scope.** This chapter covers service-level transmit control on the bands the radio is
type-accepted for. The firmware's transmit-frequency eligibility, band-edge and region handling
are deliberately not documented here, in keeping with the transmit-material note at the top.

**How these facts were obtained.** Most sequence facts are **confirmed (static)**, observed by
traced execution of stock E1.50 (6–8 Dec 2026): 66 overs (FM, USB, CW, AM, DV on 145.000, 435.000
and 1296.100 MHz, RF POWER 0 and 255, keyed by CI-V `1C 00 01` and by SEND), plus LSB, FM-N and
four CW keyer cases, with a silent microphone, a stub DSP, a modelled sub CPU and no RF. Times
are milliseconds from the keying request in the trace's own clock. They include firmware
scheduling and the modelled peers' latency, so **the order is the contract, not the times**. Nothing in this chapter was
measured on a radio unless marked **(radio)**. DAC codes and CS1 words that depend on the unit's
alignment record are described by their structure, never by value.

**The main CPU's transmit state** (**confirmed (static)**). Byte `0x204105fa` carries the
sequence: bit 5 = a software request (CI-V, front TRANSMIT key), bit 7 = operating transmit,
bit 4 = keyer/USB request history, bits 1 and 0 = the delayed sequencer bits that TX Delay
produces. A CI-V over goes `00 → 20 → a0 → 80 → 00`; a SEND-input over goes `00 → 80 → 00` (no
request bit); a CW element shows `13 → 93 → 83 → 80 → 00`. Byte `0x204105fb` holds protection
flags: bit 3 thermal inhibit, bit 5 thermal power reduction, bit 4 a mirror of bit 5.

### Signal path and modulation source

Four independent modulation inputs reach the FPGA (**confirmed (manual)**, service manual sheets
10-3, 10-7, 10-12; source selection **confirmed (static)**):

| Input | Path | FPGA ball |
|---|---|---|
| MIC, ACC MOD, USB audio | analogue into the PCM1802 codec (IC2101), out as `DR_AMOD`. USB playback first becomes analogue `UMOD` at the PCM2901 (IC1531); select-1 bit 8, **UMODS**, switches that branch into the codec | B5 |
| LAN audio, voice memory and reply playback | main CPU samples over SSIF0 (DMA channel 4) as `DR_MOD` | H11 |
| DV | the C5517's I²S2 output `DR_DVTX` | F7 |
| DD (23 cm only, **confirmed (manual)**) | main CPU SCIF6 transmit data `DD_DOUT`, clocked by the FPGA's `DD_CLK` | D12 |

So **ACC and USB are not `DR_MOD` inputs**: they pass the analogue codec and its coupling and
filtering, while LAN bypasses it. Silencing one source does not silence the others; all four
must be accounted for in any transmit inventory.

**Source selection** (**confirmed (static)**, `0x200542fc`). SET `0115` (DATA OFF MOD) and `0116`
(DATA MOD) each choose one of MIC, ACC, MIC+ACC, USB, MIC+USB, LAN
([civ-set-items.md](civ-set-items.md)); the DATA setting picks which of the two is consulted. The
choice becomes a mask (MIC = 1, ACC = 2, USB = 4, LAN = 8). Separately, the main CPU's sample
pump (`0x200e6f10`) has a source byte at `0x204107c1`: 0 = silence, 1 = the mono voice/reply
queue, 2 = LAN. Source 1 needs MIC with DATA off and active voice playback, or reply playback.
Source 2 is chosen only while operating transmit is set, and **switching to it clears the LAN
queue** (`0x200e6ca4`), so samples queued before the switch are lost. The SSIF0 transfer itself
runs continuously from boot in every mode, feeding zeros when the source is silent; keying
starts no DMA.

**Gains.** `+0x704` carries byte 0 MIC, byte 1 LAN and byte 2 analogue (ACC or USB through
their own curves, from SET `0112`–`0114`). The system Nios (`0x01006dc0`) writes MIC and LAN as
`byte << 7`, and uses the analogue byte as an index into a 32-bit curve: indices 0–201 are used directly and **202–255 all select entry 200**,
which is not a clamp at 201 (**confirmed (static)**). `+0x704` is a modulation gain, not a power
word; it is zero in CW and zeroed at unkey.

**`DR_MOD` format** (**confirmed (static)**, `0x200e6f10`, `0x200e6158`):

| Property | Value |
|---|---|
| SSIF0 | I²S slave, 24 data bits in 32-bit slots, stereo, 96 k frames/s; `SSICR` = `0x3c2b0033`, `SSIFCR` = `0xcc` |
| DMA channel 4 | destination `0xe820b018`, request `0xe1`, `CHCFG` = `0x6122226c`, two ping-pong buffers of 576 bytes |
| Block | 36 logical samples = 144 words = 0.75 ms at 48 k samples/s |
| Per sample | four 32-bit words `[w, 0, w, 0]`: the pump writes words 0 and 2 and never touches 1 and 3, which start-up clears |
| Scaling | `w = int32(s) × G`, `G = floor(2^19 / r)` for source rate `r` kHz (8, 12, 16, 24, 48). LAN at 48 kHz uses 10922; voice at 16 kHz uses 2^15 and is expanded 1:3 by **zero insertion** (12 samples into 36 slots). No rounding, saturation or clipping in the pump; full-scale PCM16 reaches about ±1/6 of signed 32-bit range |

Deviation per input count, the FPGA's deserialiser and sample-valid strobe, and any
interpolation after the pump are **unknown**; zero insertion is not an interpolation filter.

**What the FPGA does with the sample** between `DR_MOD` and the DAC (pre-emphasis, filters,
compressor, limiter, interpolation, phase accumulator) is **unknown**; see
[signal-chain.md](signal-chain.md) for the structural trace of the two ends. The manual's SSB
transmit passbands, transmit bass/treble and SSB compressor (**confirmed (manual)**) are not tied
to any FPGA stage. The system Nios sets up the DAC3482 at start-up (`0x01008220`): 8×
interpolation, inverse-sinc off, complex mixing, the serial transmit enable **clear**, the DAC's
internal clock PLL **bypassed and slept**, and the
alarm-driven shutdown bits **clear** (**confirmed (static)**); retuning rewrites its mixer and NCO.
The DAC's output enable is the OR of that serial bit and its TXENABLE pin, so the clear bit proves
nothing about the output.

**Common transmit words.** The system Nios consumes these (**confirmed (static)**):

| Word | What is known |
|---|---|
| `+0x600` | transmit state: bit 23 transmitting, bit 16 CW mark, bit 2 MIC suppressed, bit 1 analogue suppressed, bits 0/3/15/19/20 tone and signalling, bits 4/24/25 operating-state qualifiers |
| `+0x610` | the raw effective RF POWER byte (below). Its 3.27 handler is a no-op |
| `+0x614` | no-op handler; the earlier idea of a limiter switch here is unsupported |
| `+0x620` | operating mode case in bits 23:16 (FM `0c`, FM-N `0b`, USB `00`, LSB `01`, CW `02`, AM `0a`, DV `10`, DD `11`), plus ancillary selectors in bits 25:24, 5:4 and 1:0. It follows the **operating** receiver |
| `+0x640` | three tone/EQ selector nibbles. With DATA on and transmitting, stock writes `0x00000505`, suppressing the saved bass/treble and a third selector |
| `+0x644`, `+0x648` | CW pitch (`+0x644` bits 14:8 = (pitch − 300)/5) and two 2-bit signalling selectors (bits 5:4, 1:0); CTCSS/DTCS coding, below |

**Tone and DTCS encode** (**confirmed (static)**, read in the code; not yet on a radio). In FM
while transmitting, `+0x648` carries either a CTCSS tone code in byte 2, enabled by `+0x600` bit 20,
or a DTCS code in bits 8:0 with the polarity in bit 9, enabled by `+0x600` bit 19. The system Nios
(`0x01007038`) gives bit 0's fixed tone priority, then DTCS, then CTCSS, and builds the 12-bit DTCS
word itself (`0x01007bc4`: the 9-bit code with bit 11 set, extended by twelve shift-and-XOR steps
with `0x3189`, and inverted for reverse polarity).

**Duplex and split** (**confirmed (static)**; the helper `0x200e9648` that applies the offset is
**inferred** by name). At key-up `0x200e956c` chooses the transmit frequency: VFO B in split, else
the receive frequency moved by the duplex offset, else the VFO itself; `0x20025b34` then checks it
against the band. There is no separate transmit-frequency message: the result goes to the sub CPU
in the ordinary per-receiver frequency record, with the transmit tag marking the side. A split
over shows it on the wire (**confirmed (emulator)**, stock E1.50, 25 Dec 2026): where a simplex
over sends `FC 05 01 01 FE`, split sends `FC 02`, the transmit frequency's three BCD bytes from
the 100 kHz digit down, then `01 01 FE`, so one frame retunes the record and raises the tag and
request; select-2, select-1 and DAC7 then follow for the transmit frequency. At unkey `FC 02`
carries the receive frequency and `00 00` in the slot of `FC 05 00 00 FE`. No `FC 05` frame is
sent in a split over. A memory
channel stores its tone, TSQL and DTCS indices at offsets 7–9 and the offset as a little-endian
32-bit count of Hz at 10–13.

**Mode specifics** (**confirmed (static)**). Select-1 bit 6, **AMS**, is set only in AM; bit 7,
**NASBS**, is clear in SSB and AM and set in the other classes; both switch branches of the
analogue ALC network (see the hardware reference). AM's power reference is scaled down by a
per-band calibrated ratio (see "RF power"). FM and FM-N differ only in the mode case (`0c`/`0b`);
the Nios halves several signalling scales for FM-N, which is not an overall deviation law. For
CW, see "Key-up and unkey" below.

**FM-D through LAN** is the one digital-modulation input the main CPU owns sample by sample:
FM with DATA on consults DATA MOD; with LAN selected, operating transmit selects source byte 2,
DATA forces `+0x640` = `0x00000505`, and the mode case stays `0c`. Nothing found selects or
bypasses pre-emphasis, limiter, clipper or microphone filters, and no DV DSP command affects the
FM stages: the controlling owner is the system Nios. An earlier OpenHamShack measurement on a
radio reported an FM-D deviation ceiling of about 4.1 kHz peak over LAN MOD levels 35–50 %
(**confirmed (radio)**, as reported; the responsible stage is **unknown**).

**Measured response of the LAN path** (**confirmed (radio)**, real IC-9700, 16 and 17 Dec 2026;
the stock FPGA driven through `DR_MOD` by OpenHamShack's replacement at 145.300 MHz, minimum
power into a dummy load, stepped tones from 50 Hz to 5 kHz read on an SDR; the 17 Dec run is the
authoritative one). Relative to 1 kHz:

| Region | Response |
|---|---|
| 50 Hz | nothing |
| 100 Hz, 200 Hz | −34.8 dB, −16.8 dB: about 18 dB per octave, the pre-emphasis plus a high-pass of about 12 dB per octave. Against the pre-emphasis slope the high-pass is −2.8 dB at 200 Hz, −6.2 dB at 150 Hz and −14.8 dB at 100 Hz |
| 300 Hz – 2 kHz | **pre-emphasis of +6 dB per octave**, within 0.4 dB of ideal (300 Hz −10.9, 500 Hz −5.8, 700 Hz −3.0, 1.5 kHz +3.4, 2 kHz +5.6 dB), measured below the limiter |
| above 2 kHz | roll-off begins: −1.6 dB at 2.5 kHz and −3.8 dB at 3 kHz against the slope; more than 60 dB down by 4 kHz |
| limiter | peak deviation held at 4.35–4.40 kHz; below it, doubling the input doubles the deviation |

**FM and FM-D agree within 0.05 dB from 100 Hz to 2.5 kHz**, with FM-D about 0.7 dB lower at 3 kHz.
Writing `+0x640` = `0x0505` while keyed, as stock does for DATA, changes nothing else. So **FM-D is
not a flat data path**: it is pre-emphasised, high-passed below about 200 Hz, low-passed below
4 kHz and limited. Static analysis finds no transmit audio filter in the system Nios and no DATA
flag reaching it (**confirmed (static)**), so the shaping is fixed in the fabric (**inferred**). A
DC-coupled modulation such as 4FSK cannot use this path without pre-compensation: sent
uncompensated, 4FSK came back with a symbol error rate of about 0.45. Nothing below about 100 Hz
can be recovered at all. AFSK at 1200 Bd, which sits inside the pre-emphasised band, does work through it: an APRS
packet sent as PCM into the LAN input at 144.800 MHz decoded cleanly off-air and was carried
onward by local digipeaters (**confirmed (radio)**, OpenHamShack's replacement firmware, 20 Dec
2026). The pre-emphasis lifts the 2200 Hz tone about 3–4.5 dB above the 1200 Hz one when both are fed
at equal level, as the sweep predicts, so a sender wanting equal tones off-air must cut 2200 Hz
by that much first. The high-pass behaves as an underdamped second-order section, ringing for 3–5 ms after a
step. A 4FSK signal pre-equalised in the PCM against that response (a causal second-order
high-pass model and its least-squares inverse, with almost nothing clipped) does pass: received
on a commercial 4FSK handheld it decoded reliably, at about 2 % bit errors, the remainder being
pattern-dependent intersymbol interference from the high-pass (**confirmed (radio)**,
OpenHamShack's replacement firmware, 21 Dec 2026).

**Two modulator inputs** (**confirmed (static)** for the inputs; a register and selector census
of the transmit fabric). No setting or register was found that bypasses the analogue chain
above for any analogue mode, and FM-D enters the same chain. D-STAR enters the modulator on a
separate input, `DR_DVTX` at ball F7, rather than `DR_MOD` at H11, as already-shaped frequency
samples from the DSP (see "DV" below); the voice-modulator bit in `+0x600` is clear during a DV
key-up, so DV does not pass through the voice chain. That the fabric applies no filtering of its
own to the DV input is the remaining **unknown**; it is the only candidate for a flat modulation
path. **The IC-9700 has no 9600 or 1200 bps packet mode** (**confirmed (manual)**): a census of the
manuals and the CI-V reference finds 9600 only as a serial baud rate, and Icom's FAQ excludes
9600 bps packet. Wide data on the analogue path is therefore not supported.

**DV** (**confirmed (static)**). The C5517 sends `DR_DVTX` as 32-bit stereo slave I²S words carrying
16-bit instantaneous-frequency samples, already Gaussian-shaped in the DSP (see "Audio links"
above); what the fabric does with them before the modulator is **unknown**. On a DV key-up stock sends the DSP the local header (op `03`, 39 bytes: three flag
bytes, RPT2, RPT1, UR and MY of eight bytes each, a four-byte suffix; the DSP adds the check
bytes), an op `05` byte and an op `01` operating frame whose P0 is `02` (transmit start), then
`01` while held and `10` after release, which agrees with the P0 bits in "The D-STAR DV DSP"
above. **Microphone DV sent no op `77` traffic** in the traced overs; the DSP presumably encodes
speech it receives over its own I²S link (**inferred**). Ops `76`/`77` and reply `78` (14-byte records of sequence, control, nine AMBE
bytes and three slow-data bytes) carry the gateway (Terminal/AP) path only.

**DD** (**confirmed (static)**, `0x2022dc24`). SCIF6 runs synchronous with an external clock from
the FPGA (`SCSMR` = `0x80`, `SCSCR` = `0x02`, then `0xa2` to transmit): 16 bytes are preloaded
and 8 refilled per interrupt, which at 128 kbit/s is a 0.5 ms service interval. The bytes are
binary bits; the fabric's shaping, bit order and polarity are **unknown**. No DD over was traced. DD receive runs on the main CPU (see firmware.md, "Inside the main image").

#### Open questions (signal path)

- The FPGA's transmit chain: filter, pre-emphasis, compressor, limiter and interpolation order,
  and any bypass; deviation in Hz per `DR_MOD` count; FM-D's flatness and group delay.
- The `DR_MOD` sample-valid strobe and which slot the fabric uses.
- Whether the fabric filters the DSP's `DR_DVTX` frequency samples (the Gaussian filter is in the
  DSP).
- The DAC3482 TXENABLE pin's driver (an FPGA output whose control equation is not recovered).
- Whether any fabric route bypasses the fixed FM high-pass, low-pass and limiter (the DV path is
  the candidate); the measured response above settles that FM-D does not.

### Key-up and unkey

**Who can request transmit** (**confirmed (static)**). The front TRANSMIT key and CI-V go through
the request routine `0x2006e65c(on, source)`, which refuses an ON while the time-out timer has
expired, PTT Lock (SET `0042`) is on, the DV repeater timer has latched or the thermal inhibit is
set, and **always accepts OFF**. Microphone PTT does not call it: `0x200f0c5c` reads the front
unit's PTT contact and ORs source bit `0x400` into the request word `0x2041087c` (while
`0x204aee82` is 0). The keying itself is the transmit-state byte `0x204105fa` bit 5, which
`0x2006e65c` sets and `0x200f13c0` then sequences. The contact, [MIC] pin 5
(net `PSEND`, which it shares with the SEND output; pin 6 is its ground), reaches the front MCU's
port P31 through Q491 and is reported as **bit 0 of the panel's register `0x10`**, among the key
bits, which the main CPU shadows at `0x2047a04c` bit 0. SET `0341` chooses the pin's role: 0 PTT
input only, 1 PTT input and SEND output, the output being the panel's output register `0x02` bit 0
(**confirmed (static)**; not yet seen on a radio). The ACC SEND line (J2911 pin 3) is not a transmit
input: it is the `TRAS` output, CS2 `+0` bit 4, and its read-back `SENI`, CS2 `+4` bit 1, is used
only to wait for the line to follow (`0x201053cc`, `0x20105440`); no transmit-request word ever
reads it (**confirmed (static)**, consistent with a keyed run in the emulator; grounding the line
with the output idle was not tried). External equipment cannot key the radio through it. The SEND input
goes straight to operating transmit. CW contacts are read by the sub CPU and arrive as active-low
bits in its reply. `0x200f1d30` applies the time-out and inhibits; `0x200f13c0` sequences the
accepted sources. A replacement must cover each source separately.

**VOX** (**confirmed (emulator)** for the settings; detection **unknown**). CI-V `16 46` sets the
enable, bit 7 of `0x2047f032` (`0x2006f6c8`), and `14 16`/`14 17` the VOX and anti-VOX gains at
`0x204816dd`/`0x204816de` (`0x2009d098`). With VOX enabled and no microphone audio nothing is
written to the transmit state, so enabling it alone never keys. Where the detector runs and how it
reaches the request routine were not found, statically or in the emulator, which had no audio
input; the microphone samples' only traced consumer is the level meter.

**Key-up, in order** (2 m FM, MAIN 145.000 MHz, SUB on 70 cm, RF POWER 0, CI-V keyed; the front
frames are from a second trace on 8 Dec with SUB off, placed by their order against the same
stores):

| ms | Write | Notes |
|---:|---|---|
| ~1 | request accepted, state `00 → 20` | |
| 5.6 | **CS2 `+0` bit 4 (TRAS) clears**, `0x3b → 0x2b` | store at `0x2010545c`; TRAS low = keyed |
| 5.6 | state `20 → a0`, operating transmit | |
| 5.7 | CS2 `+0` bit 0 clears, `0x2b → 0x2a` | the transmitting band's bit; see the open questions |
| | CS2 `+2` written `0x0b` | value unchanged at this point |
| 5.7 | `+0x400` = `0x00000100`: bit 22 (receive/meter enable) clears | |
| 5.8 | `+0x488`, `+0x588` = `0x80020000` | a one-shot request (bit 31) that the Nios turns into an FPGA output-port write; meaning **unknown** |
| 5.9 | `+0x600` = 0, `+0x704` = gains, commit `+0x73c` | all FPGA words go through one queued store helper (`0x200fc5ec`) |
| 6.1 | port-10 chip select (CS2 `+0xe`) | |
| 6.2 | sub CPU `FC 05 01 01 FE` | offset 5 = MAIN TX tag 1, offset 6 = TX request 1 |
| 6.4 | **select-2** = `0x20` | VHF preamp (bit 2) off |
| 7.0 | **select-1** = `0x2487` | receive-route bit 9 off; ASQLS (bit 5) off where it was set |
| 8.7 | **DAC7 (drive)** latched | calibration-dependent; DAC6 is normally already set in receive |
| (5) | front `FE 01 01 01 FD` | green off, **register `0x02` bit 0, PTT-port output, on** |
| 12.8 | `+0x400` = `0x00800100`: **bit 23, transmitting** | CS2 `+2` `0x0b → 0x0f` (bit 2) at the same point |
| 12.8 | `+0x688`, `+0x68c` bit 27 set | |
| 12.9 | `+0x600` = `0x00800000`, commit | |
| (+2–5) | front `FE 01 05 FD` | **red lamp on**, 2.0–4.6 ms after CS2 `+2` goes `0x0f` |
| 15–101 | `+0x600` = final held value, commit | 15 ms on 2 m, 71 ms on 70 cm, 101 ms on 23 cm in one set of FM overs |

Request to operating transmit ranged 0.05–9.9 ms across the non-CW overs; it is a scheduling
outcome. RF POWER 0 and 255 change only `+0x610`, DAC6 and DAC7; `+0x610` and DAC6 are
set before keying and not resent at the key edge (**confirmed (static)**).

**Held words by mode** (2 m; the same on all three bands at these settings):

| Mode | `+0x400` | `+0x404` | `+0x600` held | `+0x704` | select-1 low 9 bits, receive → keyed |
|---|---|---|---|---|---|
| FM, FM-N, AM, USB, LSB | `0x00800100` | `0x00008000` | `0x01800010` | gains | FM `087 → 087`; USB `027 → 007`; AM `067 → 047` |
| CW | `0x00a00100` (bit 21 = sidetone gate) | `0x00100000` | `0x01810016` (bit 16 = mark) | 0 | `0a7 → 087` |
| DV | `0x00800100` | `0x00038000` | `0x00800010` | gains | `087 → 087` |

**How select-1's low byte is built** (**confirmed (static)**, stock E1.50 code read, 16 Dec 2026;
not yet run). No single routine composes it. Each producer reads the *desired* word
(`0x204109ce`), rewrites only its own bits and stores it back, and `0x20102528` copies desired
to the *sent* word (`0x204109d2`) as it sends; nothing reads the sent word.

| Bits | Producer | When | Source |
|---|---|---|---|
| 0, 1, 3, 4 | `0x200ff900` | every pass | speaker/phones settings, dual watch, separate speaker, CPLD `+8` input bits 1–2 |
| 2 | `0x20102870` / `0x201028fc`, `0x20102a18` | set at start-up, cleared at shutdown and init | carried otherwise |
| 5, ASQLS | `0x200ff298` | every pass | the side's flag at `0x204109f0` (probably squelch open), less a transmit mute/hold mask; forced 0 by the routine's argument or a nonzero state word |
| 6, AMS; 7, NASBS | `0x20102290` | **only on a mode-class change** | bit 6 = AM; bit 7 = 0 in SSB and AM, 1 in CW, RTTY, FM and DV, except under one state flag where it copies another state bit |
| 8, UMODS | `0x200ff0c4` | on its own change flag | USB modulation source |

Key-up and unkey recompute only bits 0, 1, 3, 4 and 5 and **carry bits 6 and 7**: in a stock
2 m FM trace with SUB off, only bit 9 moved, `0x228c` → `0x208c` → `0x228c`; with the squelch
open, `0x22ac` → `0x208c` → `0x22ac`, bit 5 dropping while keyed (**confirmed (static)**, traced
execution, 16 Dec 2026). The low nibble is a
speaker and dual-watch function, not a transmit switch. The table's `087` values and the
`0x2487` in the key-up list come from traces with different speaker and SUB state, so compare
like with like. An earlier edition of this paragraph read the low nibble as `c` in receive and
`7` keyed; that was wrong.

So a replacement must set bits 6 and 7 from the mode itself and recompute the rest as above,
not inherit them. A real IC-9700 handed over in 2 m FM with low byte `0x2c`, stock's USB/LSB
value (16 Dec 2026, E1.50, OpenHamShack; **confirmed (radio)**). Because stock would resend a
sent word that differed from the desired one, the desired word itself held NASBS = 0 in FM. How
it got there is **unknown**, but no normal stock path produces it. Bits 6 and 7 are recomputed on
the first pass after init and whenever the *selected* side changes mode, DATA state or side; a
mode change on the unselected side never touches them. The one override (bit 7 from a saved
setting) applies only in the adjust mode. A traced stock run in 2 m FM, SUB off, through boot,
DV↔FM, 70 cm and back, a memory recall, squelch open, USB and back to FM, kept the desired and
sent words equal throughout. It showed `0x222c` only in USB (**confirmed (static)**). What remains:
the radio was really in SSB when the word was taken, it was read before stock's first FM pass, a
mode change and its recompute fell in different passes (never seen), or the adjust mode. The
first is the likely one (**inferred**): that radio had last run stock in USB, and stock boots from
its saved state before the replacement takes over. The replacement then switched to FM without
recomputing bits 6 and 7. An early read of the shadow is not yet ruled out. Keyed as stock would carry it, FM would transmit with the ALC network in its SSB
configuration (**inferred**).

**Port-10 by band** (**confirmed (static)**; SUB pairing changes the high bits, so compare like
with like). 2 m: select-2 `0x24 → 0x20`, select-1 high part `0x2600 → 0x2400`. 70 cm: select-2
`0x20 → 0x00`, `0x1600 → 0x1200`. 23 cm: select-2 unchanged and **two** select-1 words,
`0x1600 → 0x0400 → 0x2400`: the 23 cm preamp route bits 13:12 pass through `00` before the
bypass is selected. The staging is a timer in `0x20102b98`: the pair is cleared while the word
differs from the staged one and applied once a timer passes 3. It waited 2.7–18 ms in the traces;
it is a queue wait, not an RF acknowledgement. DAC7 can latch between the two words.

**Unkey, in order, as traced** (same 2 m FM case; **this is not the key-up list reversed**):

| ms after release | Write | Notes |
|---:|---|---|
| 2.3 | state `a0 → 80` | request clears; operating transmit still set |
| 6.9 | **CS2 `+0` TRAS released**, `0x2a → 0x3a` | store at `0x201053dc`; the band bit stays clear |
| (3) | front `FE 02 00 FD` | **PTT-port output off**, right after TRAS |
| 7.0 | `+0x600` = `0x00800000`, commit | common gates off; bit 23 still set |
| 53.0 | state `80 → 00` | |
| 53.1 | `+0x400` = `0x00000100`: **bit 23 clears** | CS2 `+2` `0x0f → 0x0b` here |
| 53.2 | `+0x688`, `+0x68c` bit 27 clear | |
| 53.4 | `+0x600` = `0x00000006`, `+0x704` = 0 | |
| 53.6 | sub CPU `FC 05 00 00 FE` | |
| 53.6 | commit | |
| (+2–4) | front `FE 01 01 FD` | **red lamp off**, 2.0–3.9 ms after CS2 `+2` `0x0b` |
| 85.2 | `+0x738` = 2 (MAIN processing mute) | |
| 85.3 | CS2 `+0` `0x3a → 0x3b` | band bit back |
| 85.3 | `+0x400` = `0x00400100`, `+0x404` = `0x00088000` (bit 19 reset hold), commit | receive re-enabled |
| 85.9 | select-2 = `0x24` | preamp back |
| 86.5 | select-1 = `0x2687` | receive route back |
| 87.8 | DAC7 = 0 | drive off **last** |
| 114.4 | `+0x738` = 0 | mute released (SSB, AM, CW: `3` then `1`, the audio gate reopening) |
| 119.0 | `+0x404` = `0x00008000`, commit | |
| | front `FE 01 03 02 FD` | green and busy back |

Release to receive (state `00`) mostly took 46–56 ms in FM, SSB, AM and DV (8–56 ms overall) and
19–28 ms in CW. The 8 Dec trace (SUB off, three overs) kept the same order but completed the unkey in about 16 ms:
TRAS 1.6 ms, SEND off 3.0, `+0x400` bit 23 and CS2 `+2` 7.3–8.9, red off 10.2–11.6, receive
back 10.4–12.5, green 14–16. What sets the longer tail in the first trace is **unknown**.

So the unkey has three stages: TRAS and SEND first, with the PA path still configured; the
transmit words and the sub CPU's TX block tens of ms later; then front end, route and drive,
inside a processing-mute pulse. Drive is zeroed after the receive route returns.

**`+0x738` in transmit (disputed, 16 Dec 2026; open).** In these traces (SUB on) key-up only
closes MAIN's audio gate (bit 0) where it was open; bit 1, the processing mute, is pulsed for 7–45 ms
at the unkey's receive restore, not held through the over. The earlier emulator reading in
[signal-chain.md](signal-chain.md), "Transmit", had bit 1 held for the whole over with SUB off.
Which behaviour holds may depend on SUB being on or off; no over has been traced with SUB off
(compare [../common/links/fpga-link.md](../common/links/fpga-link.md)).

**Waits and handshakes** (**confirmed (static)**):

- **FPGA commit.** Each batch ends with `+0x73c` = `(previous & 15) + 1`; stock polls `+0x7e8`
  (`0x200fc96c`) until its low nibble matches. The echo proves the Nios finished scanning its
  206 words, not that the fabric, DAC or PA settled. Write `+0x73c` last and keep the batch
  stable until the echo returns.
- **Sub CPU link.** A link-level ACK handshake only (`0x201042ec`); a failed send is retried on a
  later tick. **There is no PA-applied acknowledgement** to `FC 05 01 01 FE`.
- **Port-10.** The 23 cm two-step above.
- **SEND sense at start-up.** `0x201053cc` sets TRAS released and waits, bounded by a timer
  argument of 200, while CS2 `+4` bit 1 reads high; `0x20105440` then keeps the output and
  samples `+4` bit 1 each pass. `+4` bit 1 is the ACC SEND sense, **SENI** (**inferred** from the
  wiring).
- No wait for PLL lock: neither the sub CPU's frequency record nor any traced path returns a lock
  report.

**CW** (**confirmed (static)**). Key contacts are the sub CPU's reply bits 1 and 0, active-low.
Key Type (SET `0227`) 0 = straight (second contact ignored), 1 = bug, 2 = paddle; reverse
polarity swaps the paddle bits. Speed byte `s` (0–255) gives a dot of
`D = floor(102000 / (7s + 255))` counts of a nominal 0.5 ms (400–50, i.e. 200–25 ms, displayed
6–48 WPM); the dash is `floor(ratio × D / 10)`. Dot has priority over dash in a fresh state.
Break-in (CI-V `16 47`: 0 off, 1 semi, 2 full) adds request source bit `0x2000`; semi holds a
previously active source for `H = floor(delay × D / 20)` counts of a nominal 1 ms, where
`delay` is the break-in delay byte (CI-V `14 0F`, **inferred**). Full break-in can return to
receive between elements. A contact opening does not end the over: the keyer finishes the
element and any queued one. The sidetone (gated by `+0x400` bit 21) can sound without operating
transmit; the RF mark is qualified separately (`+0x600` bit 16).

#### Open questions (key sequence)

- RF, LO and PA settling at each stage, and the minimum safe gap between DAC7 and `+0x400`
  bit 23 on a radio. No trace time is a hardware deadline.
- CS2 `+0` bit 0 clearing during transmit: it is the transmitting band's bit in these traces;
  what it switches is **unknown**.
- `+0x488`/`+0x588` and the FPGA output port they drive; the rest of `+0x600`.
- When the bias DACs 0–5 are latched relative to TRAS: the traced key-up lists only DAC7.
- What sets the 46–56 ms unkey tail.
- The DV transmit queue under microphone use (no op `72`/`77` traffic appears) and any DSP
  acknowledgement stock waits for. DD key-up has not been traced.
- `+0x738` with SUB off during an over.

### Satellite mode

How stock E1.50 runs satellite mode (**confirmed (static)**, read in the code; not yet traced
keyed on a radio). MAIN is the downlink and SUB the uplink (**confirmed (manual)**, Basic Manual
p. 7-1).

- **Which side transmits.** The selector `0x20025b34` reads the transmitting side as
  `rx = (0x2047f032 >> 1) & 1` — MAIN (0) normally, SUB (1) when the satellite bit (`0x2047f032`
  bit 1) is set — and the PA-protection selector `0x20053ee8` follows the same choice through its
  per-receiver record at `0x20410644 + rx`, so both the transmit path and PA protection track the
  uplink side in firmware, not only in the UI. The chosen side's transmit tag in the sub-CPU record
  goes nonzero, which also suppresses that side's receiver rather than adding a transmit bit beside
  it. In the record,
  bytes 0–4 are MAIN's frequency in BCD and byte 5 bit 0 its tag; bytes 7–11 are SUB's frequency,
  byte 12's low nibble its tag and its high nibble SUB on.
- **The downlink stays requested during the uplink.** The band-occupancy builder `0x201054b0`
  forces MAIN's band bit on in satellite mode regardless of MAIN's RX-enable bit, while SUB's
  occupancy stays gated by its RX-enable bit 6 (`0x20410a2a`). So in satellite mode clearing
  RX-enable withdraws the SUB (uplink) path and keeps MAIN (downlink) — the reverse of
  non-satellite mode. The per-receiver audio mute is independent per side (CS1 `+738` bits 1/9,
  through `0x200fe67c`), so the non-transmitting side's speaker-open bit (bits 0/8) is not cleared
  while the other side transmits. This is a firmware-**request** fact — the CPU keeps the downlink
  receive path requested through the uplink transmission — not a measured RF result
  (**confirmed (static)**).
- **Routing.** Bit 15 of each receiver's frequency word (`+0x420`, `+0x520`) is a routing bit,
  set when MAIN is on 430 MHz, or in Dualwatch with MAIN on 1200 and SUB on 144 MHz; the system
  Nios (`0x0100735c`) copies it into the receive bank. Select-1 bits 9 and 10 (`MDONS`, `SDONS`)
  and bit 11 (`12RSS`) and the per-band select-2 preamplifier and attenuator bits follow the
  bands, as does the CPLD's band occupancy in `+0` bits 0–2.
- **Tracking.** A dial step moves the uplink by the same number of hertz: normal tracking sets
  the uplink to G + (F′ − F), reverse to G − (F′ − F), where F is the downlink (`0x200ead60` →
  `0x200eab88`; `0x200ce12c` toggles reverse). It is an equal step, not a ratio. Setting a
  frequency with CI-V `05` bypasses this coupling (the commit at `0x200ead60` takes its no-pairing
  branch, argument `r3 = 0`, even in satellite), so a tracking program sets both sides itself; LAN
  reassembles whole CI-V frames into the same dispatcher, so this per-leg behaviour is identical on
  serial and LAN.
- **The physical TX path in satellite.** The uplink PA and band-switch selection runs on the sub
  CPU's own GPIO (PF0 = TXS, one-hot PF1/PF6/PF7 = VTXS/UTXS/12TXS into IC3031/IC3061), independent
  of the ARM/CPLD band-occupancy path above. Its band follows MAIN's frequency while MAIN's TX tag
  (record byte 5) is set and switches to SUB's own once that tag clears (**confirmed (static)** for
  the mechanism); in satellite that tag is expected to clear, putting the physical path on the
  uplink (SUB), but the satellite transmit sequence that clears it has not been traced, so the
  physical satellite switching itself stays **inferred** (an open item). The key sequencer and SEND handshake are otherwise
  receiver-agnostic — mute, wait for the sub-link/MTU idle, write occupancy and inhibit, release
  `TRAS`, poll SEND feedback — with no satellite-specific branch; only the side selection and this
  physical path differ. The Time-Out Timer (`0x204811f7`) is global, not per receiver, unlike the
  PA-protection selector (`0x20053ee8`), which follows the uplink side (**confirmed (static)**).
- **Telling entry/exit housekeeping from a keying burst (observed on stock firmware, cross-checked
  across band pairs).** On satellite-mode entry, and immediately after exit, the firmware writes
  both sub-band control blocks as one cluster — MAIN's `+0x400` and SUB's `+0x500` co-occur. A
  genuine satellite transmit instead touches only the uplink (SUB) `+0x500` block — consistent with
  SUB being the TX-eligible side above — alongside the mute settle (SUB muted, MAIN open), CS2
  `00 → 0e`, the sub-CPU record tag `fc06` `21 → 20`, the front-panel TX lamp, and the SCIF3 nibble
  `11 → 10`. So a `+0x400`-and-`+0x500` co-occurrence is a reliable marker that a register burst is
  mode entry/exit, **not** a keying event; only a SUB-only `+0x500` write carrying those keying
  markers is a transmit. This is an observed firmware-behaviour fact, useful so an entry/exit burst
  is not mis-read as keying; it is not a static trace of the sequence that clears MAIN's TX tag,
  which stays the open item above. An independent emulator run (E1.50, 27 Dec 2026, all six band
  pairs captured as isolated single-pair runs — 144/430, 430/144, 1200/144, 144/1200, 430/1200,
  1200/430) confirms the key side is **band-independent**: every pair shows the same marker chain,
  in the same order and values — CS1 `+0x500` `00000100 → 00800100`, a long sub-link tag (whose
  content alone varies with the SUB band), the front-link `fe0105fd`, and the sub-link `fc0621fe`
  — with **no MAIN-bank (`+0x400`/`+0x404`) write in any keyed cycle**. That directly confirms the
  SUB-only-`+0x500` reading above and that a `+0x400` co-occurrence marks entry/exit, not keying
  (**confirmed (emulator)**, all pairs). The per-side TX mute settles uplink-muted, downlink-open,
  on every keyed pair (**confirmed (emulator)**). The **unkey** side could not be observed in
  isolation — a plain CI-V read after unkey did not release it, and it was seen only folded into the
  next pair's set-up — so the satellite unkey/commit timing stays open and timing-dependent (not a
  recorded fact), alongside the SAT-specific Time-Out-Timer release and the physical PA/TXS switch
  (the inferred item above; not modelled in the emulator).
- **Meters.** Only the uplink (TX-eligible) leg shows the RF-power/Po scale; the downlink leg
  shows the S-meter only, mirroring the TX-eligibility selection at `0x20025b34`. The S-meter is
  strictly per receiver (CS1 `+744` / `+784`), while PO, ALC and SWR are single shared analogue
  meters with no downlink-leg duplicate — the downlink never transmits (**confirmed (static)**).
- **Display.** Satellite reuses the ordinary dual-watch two-row layout with an added VFO/tracking
  column (the NOR/REV toggle and a BLANK flag) between the rows; leaving satellite restores the
  exact pre-entry single-VFO screen, meter presentation included. The scope has no satellite-
  specific hardware or layout — both scope units follow the generic MAIN/SUB physical-path swap
  (`0x20105084`) used elsewhere for the receiver and gain banks (**confirmed (static)**).
- **Not established (open).** Whether keeping the downlink requested amounts to RF full duplex on
  the hardware — antenna and RF isolation, how far the downlink receiver is desensitised, and
  whether its audio is actually continuous while the other side transmits — is **unknown**. The
  firmware keeps the receive path requested (above); the RF outcome is a separate question and has
  not been measured.

### D-STAR (DV) transmit

From stock E1.50 run with a stand-in DSP and its ARM code read (**confirmed (static)** unless
marked; anything that depends on the real C5517's replies is **unknown**). The ARM is the RSPI0
master throughout and waits for no reply at any step. Frame formats are in "Control link: RSPI0"
above.

**Frames per over.** At key-up, after TRAS, the ARM sends the own-station header (`29 03`), then
`op05 FF`, then `op01` with payload byte 0 = `02` (the transmit-start one-shot, cleared by the
builder after one frame). About 140–160 ms later `op01` goes out with `01` (DV transmit active;
the absolute timing is **inferred**). At unkey `op01` returns to receive (`10`). Nothing is sent per
voice frame: microphone audio reaches the C5517 on I²S from the FPGA, and the GMSK bitstream goes
back to the FPGA on I²S. The only DSP signal transmit depends on is DSP_DEMP (CS2 `+0xa` bit 0),
which paces the slow data and has a fallback. Stock has no runtime DSP-alive check.

**The header** (`29 03`, 39 data bytes): three flag bytes, then **RPT2, RPT1, UR, MY** (8 characters
each) and MY's 4-character suffix, in D-STAR header order. The ARM sends the plain header; the DSP
computes the CRC (X.25), applies the rate-½ K=3 convolutional code, interleaves and scrambles it
(**confirmed (static)**, DSP program read). In flag 1, bit 7 = DD mode, bit 6 = via repeater (set unless the channel's
duplex bits say simplex), **bit 5 = BK**, **bit 3 = EMR**, and the low three bits are 6 for an
auto-reply; repeater control forces bit 6, bit 4 and low bits 7. Simplex sends `DIRECT  ` in both
RPT fields, and UR defaults to `CQCQCQ  `. No writer of flags 2 and 3 was found (**unknown**). The
header goes out only when it differs from the last one sent, and the DSP stores it between overs,
so that is safe (**confirmed (static)**).

**Slow data.** The TX message goes as four `op07` blocks, `09 07 [0x40 + i] <5 characters> 01 FF`,
for i = 0–3, covering the 20-character message selected in SET (CI-V `1F 02` writes the selected
text). GPS data alternates with it as `0x3n` blocks (`0x2n` under repeater control), built but not
exercised (**unknown** at run time). On the DSP side each `op07` block is sent once, and DSP_DEMP
signals free space; with nothing queued the DSP sends the header in the slow data, then `0x66`
filler, with a sync pattern every 21st frame (**confirmed (static)**).

**End of an over, in the DSP** (**confirmed (static)**). Transmit on or off is `op01` P0 bit 0;
the DSP never reads P0 bit 1, the main CPU's start one-shot. After release it drains its queue,
sends three more frames, then the end pattern `55 55 55 55 C8 7A`, then two zero-deviation
symbols. The DSP has no timeout of its own for a main CPU that falls silent, so with the main CPU
also never unkeying on DSP silence, neither side ends an over on the other's failure.

**Keying, DV against FM.** Select-1, select-2, the drive DAC and the lamp match FM. The
differences: CS2 `+0` bit 3 (DSP power-down) stays low, the final `+0x600` commit lacks bit 24 (DV
holds `0x00800010`, FM `0x01800010`; see "Held words by mode"), and the receive restore of `+0x404`
differs. Bit 3 is the mode's, not the over's: in a fourteen-over run of stock across the modes
in the emulator it stayed high through key-up and unkey in FM, SSB, AM, CW, RTTY and the data
modes, on 70 cm as on 2 m, and only DV overs kept it low (**confirmed (emulator)**, E1.50,
25 Dec 2026). A replacement that keeps the DSP awake outside DV therefore keys differently from
stock in that one bit.

**Behaviour (confirmed (static), by run).** Stock does **not** unkey if the DSP falls silent. After
PTT is released, transmit is held until the TX message has gone out, and CI-V set commands are
refused during that hold.

#### Open questions (DV transmit)

- Repeater-mode headers on a real repeater, GPS slow data at run time, the time-out timer in DV,
  and the DV transmit tone path.
- The real C5517's replies during transmit, measured on a radio.
- The meaning of the other `op01` payload bits (one-shots in byte 3 and byte 5).
- Whether the fabric passes `DR_DVTX` to the modulator unfiltered (the DC response of the DV
  route), and the deviation per sample count at op `30`'s settings.

### TX Delay and SEND for external sequencers

**The settings** ([civ-set-items.md](civ-set-items.md)). TX Delay 144M/430M/1200M, SET
`0038`–`0040`: OFF, 10, 15, 20, 25 or 30 ms. ACC SEND Output 144M/430M/1200M, SET `0117`–`0119`:
off/on. Related: PTT Port Function, SET `0341` (PTT input, or PTT input plus SEND output on the
[MIC] jack), and USB SEND/Keying, SET `0120`–`0122`. The manual describes TX Delay as holding RF
off for the chosen time after SEND, for an external amplifier or preamplifier to switch
(**confirmed (manual)**, Basic manual 8-3).

**What TX Delay changes** (**confirmed (static)**). The per-band values sit at
`0x204811f4`–`0x204811f6`; `0x200eb034` returns the active band's (Terminal mode forces OFF). It
is a sequencing selector with two consumers, neither a plain sleep:

1. **Request history** (`0x20053538`): a table at `0x202ed88a`, indexed by hardware class and
   choice, gives a history length; nonzero lengths advance every 2 ms (a counter over 3 on the
   0.5 ms tick) and produce the delayed request bits that become state bits 1 and 0. OFF passes
   the request straight through. A change of setting clears the history.
2. **Transition guard** (`0x200f1ae4`): a second table at `0x203132e6` plus a baseline of 7 ticks
   (class 0) or 20 ticks (otherwise), timed against `0x204aee74`, before the next sequencer
   state. This guard **re-checks the transmit-inhibit routine every time**, so OFF bypasses no
   protection. The preceding state adds its own settling, with a DD-specific case.

The class is hardware, not mode (`0x200f18e0`): 0 normally, **1 on 2 m or 70 cm with the external
preamp selected**, 2 on 23 cm. The two tables use different counts and timebases, so neither is
a delay in milliseconds by itself. The table contents are not reproduced here.

**The SEND output.** The CPLD's TRAS output drives the Q2933/Q2932 pull-down on ACC SEND (J2911
pin 3), and Q2931 feeds the line back as SENI (**confirmed (manual)**). That CS2 `+0` bit 4 is TRAS
and `+4` bit 1 is SENI is **inferred** from the wiring and the keyed polarity; the timing below is
**confirmed (static)**. TRAS goes low **before** operating transmit and before the drive (DAC7) is
latched, and is released **first** at unkey. The front unit's PTT-port output is separate: front
register `0x02` bit 0 ([front-panel.md](front-panel.md)), set when a source other than the microphone PTT keys and SET `0341` is 1.
It goes out over the front link about 3 ms after TRAS at key-up and about 1.5 ms after it at
unkey. When that output drops, the main CPU ignores microphone PTT for 30 ticks
(`0x204aee82`). How the ACC SEND Output setting gates TRAS was not found (**unknown**).

**The SEND input** keys the radio directly to operating transmit with no request bit, and is
sampled each pass into `0x20479f2a` (**confirmed (static)**).

**Measured and not measured.** Nothing in this section was measured on a radio: not the SEND to
bias to RF times, the effect of each TX Delay choice, relay bounce, or the release tail. The
manual's 0/10 ms diagram is a description, not a bound. Stock's offer of 30 ms at most and the
transverter delay in a modified firmware are in [open-questions.md](open-questions.md) (item 19).

#### Open questions (TX Delay and SEND)

- SEND (TRAS low) to RF onset, per band and per TX Delay choice, and RF decay to SEND release,
  measured into a load.
- How SET `0117`–`0119` gate the ACC SEND output; the CPLD equation from TRAS to SENI and to the
  sub CPU's SCTXS.
- Whether the release tail (operating transmit staying set 20–55 ms after TRAS is released) leaves
  RF present after SEND has dropped. A sequencer that switches on SEND alone would then be
  exposed at unkey.

### RF power

**The set-point path** (**confirmed (static)**):

1. **RF POWER** (CI-V `14 0A`, 0–255) is held per band at `0x204816ab + band`. If that band's TX
   PWR LIMIT is on (`0x204816ae + band`, SET `0332`–`0337`, **inferred** match), the effective
   level is `min(request, limit)` (`0x2002617c`), stored at `0x20410624`. The gateway band in
   Terminal/AP mode is exempt.
2. The raw effective byte is also copied, untouched by any later step, to **CS1 `+0x610`**
   (`0x200fe438`). FPGA 3.27 ignores it. Keep writing it for compatibility, but it is not a power
   control.
3. The POCV producer `0x20055220` builds DAC6:
   - **inhibit** (flags bit 3) selects 0; **thermal reduction** (bit 5) replaces `r` with
     `floor(r × K[0x3f] / 255)`;
   - interpolate `r` at the five fixed knots **0, 3, 26, 128, 255** (MIN, 1, 10, 50, 100 %) into
     the band's five calibrated power bytes `K[0x30 + 5·band]`;
   - apply the supply-voltage limiter (see "ALC, APC…"), publishing a target at `0x20410206`;
   - move the working code `0x20410205` toward it by **at most one code per main-loop pass**, up
     and down, where slew is enabled (sequencer and service branches bypass it);
   - multiply by the frequency-interpolated balance byte and divide by the band's 100 % point:
     `floor(working × B(f) / K[0x34 + 5·band])`, with frequency taken as `Hz >> 16` against fixed
     knots per band;
   - in AM only, multiply by `K[0xa5 + band] / 255`;
   - store `0x20479a1a`, sent as **DAC6, POCV** (IC2851 Ao7).
4. The drive producer `0x200554a4` builds **DAC7, DRIV**: interpolate the band's three drive
   columns (MIN, 50 %, 100 %) at the frequency, then interpolate across the calibrated MIN/50/100 %
   power points using the working code, with its own one-code slew. Outside the frequency knots
   it **extrapolates**. Sequencer-off and gateway branches can force 0. Byte-width arithmetic
   means **POCV = 0 does not imply DRIV = 0**.
5. **DAC8, ICCV** is the band's current-limit reference `K[0xa0 + band]`, refreshed on common
   changes and **not** zeroed in receive. **DAC0–5** carry final and driver bias for the three
   bands: the active band's calibrated codes are selected only under the transmit gate
   (`0x20410875` bit 4) and the others are zeroed.

The calibration record (`K`) is the 206-byte alignment record at EEPROM `0x3fd00`, working copy
`0x20482d23` ([eeprom.md](eeprom.md)). Loading rewrites a few working fields, so always compute
from the working copy and keep the original separately. A replacement should require the five
power bytes to be **non-decreasing**, not strictly increasing, with the 100 % point nonzero, and
should refuse to transmit on a record that fails rather than substitute defaults. That is this
page's advice, not a check found in the stock firmware, which interpolates whatever the record
holds (**inferred**). Equal neighbours are legitimate: on 23 cm the MIN and 1 % targets are the
same 0.1 W. On 2 m (0.5 W against 1 W) and 70 cm (0.5 W against 0.75 W) the targets differ, but
both sit at the bottom of the control range, where one code covers a large step, so a real radio
can plausibly be aligned with MIN and 1 % on the same code (**inferred**). A MIN code *above*
1 % would put more power at MIN than at 1 %, against the alignment targets, yet a real IC-9700
holds exactly that on 2 m: its 1 % code is below its MIN code, in both the stored record and the
working copy (16 Dec 2026, E1.50, **confirmed (radio)**). So a non-decreasing check rejects a
factory-aligned radio, and what that radio actually puts out at raw 0 and raw 3 is open (below). No values from
any radio's record appear here.

**Mapping and limits.** The menu shows `floor(100 × r / 255)` percent, so 50 % covers raw
128–130: keep the raw byte (**confirmed (static)**, all 256 values). **Raw 0 is the calibrated
MIN point, not off**: it keys normally (**confirmed (static)**). The manual specifies, for SSB,
CW, FM, RTTY and DV, 100 / 75 / 10 W maximum and 0.5 / 0.5 / 0.1 W minimum on 2 m / 70 cm /
23 cm; AM carrier 25 / 18.75 / 2.5 W (**confirmed (manual)**). The service manual's alignment
targets for the five points are 0.5, 1, 10, 50, 100 W on 2 m; 0.5, 0.75, 7.5, 37.5, 75 W on
70 cm; 0.1, 0.1, 1, 5, 10 W on 23 cm; AM 25, 18.75, 2.5 W (**confirmed (manual)**). These are
design targets the factory aligns to, not this firmware's codes. No mode other than AM has its
own power multiplier; FM-N uses the FM curve.

DAC6 is recomputed every pass, even in receive, but a port-10 word goes out only when a value
changes, so a nonzero DAC6 in receive is not a keying indication.

**The contract on a radio** (**confirmed (radio)**, real IC-9700, 16 Dec 2026, OpenHamShack's
replacement firmware). A replacement following this chapter keyed a real IC-9700: 2 m FM at
145.300 MHz, SUB off, preamplifier on, RF POWER at MIN, 2 s into a dummy load. An external
wattmeter read 0.39 W forward, no reflected power, SWR 1.00, against the manual's 0.5 W minimum.
The red lamp lit, nothing tripped, and the release was clean, with unkey complete in 14 ms. Select-1
went `0x228c` → `0x208c` → `0x228c`, the stock FM sequence. The replacement's own reading of the
forward-power detector stayed at 0 around the key, so how the forward meter is read while keyed is
still open (below). This is the replacement's behaviour, not stock's. It shows that the key-up and
unkey order, the latches and the power producers described here are enough to transmit safely at
minimum power.
Later the same day the replacement sent FM voice from the microphone (stock's MIC gain byte in
`+0x704`, DATA off), keyed from the front TRANSMIT key at minimum power into a dummy load. The
deviation read 4.55 kHz peak and 3.41 kHz at the 99th percentile, the peak at about the
limiter level measured on the LAN path below, and the demodulated audio was judged good by ear (**confirmed (radio)**). The microphone
path to the FPGA needs no main-CPU sample handling, as described under "Signal path and
modulation source".

#### Open questions (RF power)

- Volts and watts per code for POCV and DRIV on a radio, and the loaded drive law.
- How stock reads the forward-power detector while keyed. Its scaling is now traced
  (**confirmed (static)**): `0x2009aa48` maps the count through the band's five calibrated points,
  normalised against a frequency-interpolated 100 % point, then through a fixed table in the image,
  to the CI-V `15 11` level (`0x20108794`). There is no stored watt scale, so a count means watts
  only with the unit's own calibration. A replacement transmitting 0.39 W read 0
  from it, so either the read happens elsewhere or later than it looked, or 0.39 W is below the
  detector's floor.
- Why a factory-aligned radio's 2 m 1 % power byte sits below its MIN byte, and what it transmits
  at raw 0 against raw 3 on a power meter. Until that is measured, a replacement cannot tell a
  genuine dip from a byte that means something other than the interpolation suggests, so it should
  not refuse to transmit on this alone.
- The full cross-product of band, mode and frequency through the producers; whether any other
  reader of `+0x610` exists.
- Whether the AM ratio, frequency balance and slew order matter for a replacement at the
  edges of the knots.

### ALC, APC, SWR, supply and current foldback

**The loop is analogue.** The forward-power ALC, the reflected-power SWR APC, the drain-current
ID APC and the external ALC input all join one control node driving the TX PIN attenuators
(**confirmed (manual)**, service manual sheets 10-8 and 10-10; see the hardware reference). The
firmware supplies set-points (POCV, DRIV, ICCV), mode switching (AMS, NASBS) and supervision. No
software proportional or integral loop around the meter ADCs was found in the power producers
(**confirmed (static)**). The factory DRIVE adjustment searches against an ALC target, but that is
an alignment procedure, not the running loop.

**Protection inputs** (**confirmed (static)**; nominal scaling **inferred** from the schematic):

| Input | Main CPU source | Use |
|---|---|---|
| Supply Vd | AN1 (`ADDRB >> 6`), `0x20479f3e` | supply limiter (below). Nominal `count × 3.3/1023 × 5.7` V |
| Drain current Id | AN2 (`ADDRC >> 4`, i.e. 4 × the 10-bit count) | meter only; peak-held and latched every nominal 10 ms. Reads zero over CI-V in receive |
| Forward | AN3 (`ADDRD >> 6`), `FORL` from IC2621, shadow `0x20479f36` (getter `0x2009a6b8`) | power meter, SWR; scaled as below |
| Reflected | AN4 (`ADDRE >> 6`) | SWR meter |
| ALC | AN6 (`ADDRG >> 6`), the separate **ALCL** sense, not the actuator | ALC meter, per-band calibrated endpoints |
| PA temperatures | the sub CPU's ADC channels 3–5, 10-bit, packed as `high7 × 128 + low7` | thermal and fan (next section) |

The ADC scans continuously (`ADCSR` = `0x20bf`, 10-bit, left-justified). Stock samples once per
hardware-service pass, nominally every 500 µs but stretched by main-loop work; it is not a fixed
rate. Forward, reflected and ALC read as zero unless `0x20410a2a` bit 5 (transmitting) is set; Vd
and Id are always sampled.

**SWR.** From the band's matched-load pair (F0, R0) and 2:1 pair (F2, R2), stock computes
`B(F) = floor(R0·F/F0)` and `A = floor(85·F2/(R2 − B(F2)))`; for `F ≤ 20` or `R ≤ B(F)` the ratio
is 0, otherwise `P = (R − B(F))·A`, saturating at 1023 if `P > 262143` or `floor(P/4) > 64·(F & 1023)`,
else `floor(1023·floor(P/4) / (64·(F & 1023)))` (`0x2009ab18`). That is a calibrated reflection
amplitude on 0–1023 (2:1 lands near a third of full scale), mapped to the meter by a fixed curve.
**No software SWR trip, hold-off or recovery threshold was found** in the meter and power
consumers (**confirmed (static)** for those routines; not a whole-program proof). Protection is the
analogue SWR APC, whose trip level and response are **unknown**.

**Supply foldback** (`0x20055064`, `0x200551a0`, `0x20055114`, `0x200551d4`). Per band the firmware
builds an upper threshold H and a lower threshold L in ADC counts,
`T(k) = floor(floor((k + c) × 1754 / 100) × 1023 / 3300)`, from the alignment fields
`K[0xa3]` and `K[0xa4]` (VD APC START and VD APC 75 %) plus a small firmware offset `c` of 0, 2 or
4; nominally the fields are tenths of a volt. The filtered voltage `v` follows a falling reading
**at once** and a rising one only when it exceeds `v + 20` (then `v = raw − 20`). With `P` the
current power code and `M = floor(P × floor((P50 + P100)/2) / P100)` from the band's 50 % and
100 % points: `v ≥ H` gives P; below H the result is
`max(0, floor(M + (P − M)(v − L)/(H − L)))`, **extrapolating below L** down to zero. It limits
POCV only. There is **no low-voltage unkey, lock-out or warning**, and **no high-voltage rule**
(the 13.8 V ±15 % specification is an operating range, not a trip).

**Current.** DAC8 (ICCV) against the IDLP current sense at the ID APC comparator is the current
limit. There is no software Id trip; AN2 is a meter (**confirmed (static)** for the identified
consumers).

**A trace that shows no CPU foldback says nothing about the analogue protection.** Forcing
reflected, current or ALC readings to full scale in the traced firmware left DAC6, DAC7 and the
flags unchanged, as expected.

#### Open questions (ALC/APC)

- Attack, release, loop gain, stability and overshoot of the ALC; the SWR APC's trip level and
  foldback curve; the ID APC's onset in amperes. All need a radio and a load.
- Whether any software path outside the meter chain reacts to SWR, Id or high voltage.
- Absolute units for each ADC input on a given radio.

### Thermal and fan state machines

**Timing** (**confirmed (static)**). The sub CPU rescans its ADCs every 250 µs; the main CPU polls
them with the sub-CPU status request every nominal 500 ms (`0x20410a11` reaching 50 at one count
per 20 half-ms services; about 520 ms in practice). The policy routine `0x20053ee8` runs when its
100 ms counter `0x204aef3b` reaches 10 (1 s), or when the sequence bit `0x20410875` bit 4 changes.
There is no averaging and no consecutive-sample rule inside it.

**Two roles.** The **hottest** PA drives the fan; the PA of the **selected transmit band** drives
protection, so a hot idle PA can run the fan flat out without setting any flag.

| Rule | Raw 10-bit thresholds (identical for all three bands) | Action |
|---|---|---|
| Fan switch | on at **157**, off below **138**; between them keep the previous state | DAC9 (FANV) |
| Fan level | knots (raw, code): (157, 53), (193, 62), (233, 70), (279, 79), (330, 88), (385, 96), (445, 105), (508, 114), (639, 114), (706, 124); 124 above 706 | integer interpolation; 0 when off; 53 in the hold band once on |
| Power reduction | set rising at **706**; clear on cooling at **639** (inclusive) | flags bit 5 (bit 4 mirrors it); requested level × `K[0x3f]` / 255 before the power curve; the display shows LMT |
| TX inhibit | set rising at **772**; clear on cooling at **706** (inclusive); hold in 707–771 | flags bit 3; power request 0; **unkey** (`0x2006e65c(0, 0xff)`) on either change, except in gateway mode 2; a new request is refused while hot |

At a reading exactly on a threshold without a rise, stock keeps the preceding action
(`0x20053f98`); that is what makes the cooling releases inclusive. There is no fan-stall
detection and no RPM input. The TEMP meter (maximum of the three, a nine-count deadband, 35
segments) is display only; protection uses the raw values.

**Nominal Celsius** (**inferred**, not in the firmware): with the PA thermistor (33 kΩ at 25 °C,
B = 4550 K, over 1.8 kΩ from 5 V, read against 3.3 V), the thresholds come to about 40 °C fan on,
85/90 °C reduction release/set and 90/95 °C inhibit release/set. Component tolerances
(±5 % resistance, ±3 % B), placement and lag make these rough.

#### Open questions (thermal)

- Real PA temperature against the raw count on a radio; thermal lag between the device and the
  thermistor.
- The time from crossing 772 to RF off (acquisition, poll, the 1 s policy and the unkey sequence
  add up to more than 1.5 s nominal).
- Fan airflow per code; behaviour with a stalled fan.

### Timers, recovery and failure behaviour

The hardware facts (the POWER key is firmware-read, the CPLD and FPGA transmit latches and the
sub CPU's last command survive a main-CPU crash, only the DC switch is a sure stop) are in
[hardware-reference.md](hardware-reference.md), "Failure behaviour and emergency stop". To that
the traced firmware adds (**confirmed (static)**):

- **Time-Out Timer** (SET `0041`, `0x204811f7`): OFF, 180, 300, 600, 1200 or 1800 s, counted in
  100 ms ticks. A new eligible request resets it; at the limit the request is cleared and later
  requests are refused until the key is released. A beep sounds on each new second of the last
  10 s. In the request-source mask, sources `0x8` and `0x100` and gateway mode 2 are exempt; a
  replacement should time every continuous emission regardless of source.
- **DV repeater/Terminal timer**, independent of the user setting: in DV with duplex (or gateway
  mode 2), 570 s, then a 20 s warning, then the request is dropped and a latch (`0x204106aa`)
  set; a 5 s clean-up state follows. 590 s in all from arming. Releasing the key clears the latch
  at once; it is not a five-second rekey lock-out.
- **Thermal inhibit** unkeys and refuses rekey (above). **Low supply** only reduces power.
- **OFF is always accepted** by the request routine, whatever blocks ON.
- **The sub CPU's TX gate** (`0x080039d0`) is a saved permit: recomputed as `PB2 && T && !I`
  (PB2 = SCTXS from the CPLD, T = control byte 6 bit 0, I = a start-up inhibit) whenever it
  differs from PB2, and forced clear by a falling T. PF0 (TXS) and one of PF1/PF6/PF7
  (2 m / 70 cm / 23 cm) follow it; the band comes from MAIN's frequency when byte 5 (MAIN TX tag)
  is nonzero. It has **no** SWR, temperature, current, voltage or watchdog shutdown.
- **At power-up** stock sends the sub CPU one control block with byte 5 (MAIN TX tag) = 1 before
  normal operation. PF0 still needs byte 6 bit 0 and PB2, so this alone does not key.
- **Stuck-key recovery** in stock is the time-out timer only.

#### Open questions (failure)

- Whether the CPLD drops SCTXS (and so the sub CPU's PF0) when TRAS is released, independent of
  the main CPU; the CPLD equations are unread.
- How long a keyed radio would take to drop RF if the main CPU halted, with each latch in its
  keyed state.
- Whether any FPGA-side timeout exists for `+0x400` bit 23.

### What a replacement must do to be at least as protective as stock

These are necessary conditions, from the firmware alone. Meeting them is **not** proof of equal
protection: the analogue loops and the physical latencies are unmeasured.

| Item | Requirement | Still open |
|---|---|---|
| Acquisition | AN1, 3, 4, 6 10-bit; AN2 × 4; F/R/ALC read only while transmitting; the three PA temperatures raw and each kept with its PA | conversion latency |
| Thermal reduction | trip 706, release ≤ 639; multiply the requested level by the radio's own `K[0x3f]` / 255 before the power curve; act on the PA actually transmitting, at least as fast as stock's ~0.5 s poll plus 1 s policy | real temperatures |
| Thermal inhibit | trip 772, release ≤ 706, hold in between; unkey and refuse rekey while hot. Stock's gateway exemption need not be copied | RF-off latency |
| Fan | on 157, off < 138, hold between; hottest PA; the knot curve; keep cooling through receive and after an inhibit | airflow, stall |
| Low supply | the radio's `K[0xa3]`/`K[0xa4]` thresholds, immediate falling filter, 20-count recovery, the interpolated limit including extrapolation below L | no stock unkey exists to copy |
| High supply | none in stock; do not claim parity with an invented trip | — |
| Over-current | the band's `K[0xa0 + band]` to DAC8 at all times; keep the analogue ID APC | amperes, response |
| High SWR | keep the reflected detector and analogue SWR APC path working; meter polling is not a substitute | trip level |
| Power | `min(request, user limit)`; the five-point curve; voltage limit; balance; AM ratio; drive columns; slew; raw level to `+0x610`; refuse to key with invalid calibration | full cross-product |
| ALC set-up | POCV, DRIV and ICCV correct for the band before bit 23; AMS and NASBS for the mode; DAC0–5 bias only for the active band, zero for the others | loop gains |
| Time-out | OFF or 180–1800 s; final 10 s warning; unkey at the limit; hold until release; cover every source | — |
| DV timer | 570 + 20 s to inhibit for the duplex/Terminal case | end-to-end integration |
| Request gate | PTT Lock, time-out, DV latch and thermal inhibit refuse ON; OFF always accepted | — |
| Unkey | release TRAS and SEND first; clear bit 23, the common words and the sub CPU's TX bit; zero DRIV; return bias to zero; never leave a path where a key source is uncovered | settling |

### Getting started with TX work safely

**Everything above documents the stock radio. Keying a radio with new firmware is the last step,
with its owner's agreement and a way to remove DC within reach.**

- **Load and measurement.** A 50 Ω dummy load rated above 120 W, and a calibrated coupler with
  50–60 dB of attenuation before any analyser or SDR.
- **Minimum power is not zero.** RF POWER 0 is the calibrated MIN point: 0.5 W on 2 m and 70 cm,
  0.1 W on 23 cm (**confirmed (manual)**). A DAC code of 0 is not 0 V either: the slow DAC's
  output is nominally `5 × (code + 1) / 256` V. Start at stock's MIN with stock's own calibration.
- **External sequencers and amplifiers.** Disconnect external amplifiers until SEND timing has
  been measured on the bench. Set the TX Delay the external device needs, check ACC SEND Output
  for the band, and remember that stock releases SEND **before** the transmit words clear (the
  release-tail question above): until measured, assume RF may outlast SEND.
- **Masthead preamps.** With the external preamp selected (2 m, 70 cm) stock uses its longer
  transition class. Disconnect or bypass masthead preamps for first tests.
- **Guaranteed unkey.** Account for every key source: the TRANSMIT key, microphone PTT, ACC SEND,
  CI-V `1C 00`, CI-V CW text (`17`) and DV voice transmit (`28`), VOX (`16 46`), CW contacts with
  break-in (`16 47`), USB DTR/RTS keying (SET `0120`–`0122`), USB or LAN audio driving VOX, voice
  and keyer memories, and the gateway modes. Make unkey idempotent and always accepted, release
  TRAS first, and run an independent time-out on every emission. Remember that a crash leaves the
  radio keyed: the DC switch is the emergency stop.
- **Silence is not inhibit.** Zero modulation, a clear DAC3482 serial enable, or POCV = 0 does not
  stop RF: the DAC's TXENABLE pin is ORed with its serial bit, and DRIV and bias are separate.
- **Watch stock first.** Capture stock's own key-up and unkey into the load at MIN (TRAS, SEND,
  port-10, sub CPU frames) and compare with the tables above before keying your own code.


## Evidence

| Claim | Source | Confidence |
|---|---|---|
| The radio's vocoder is AMBE+2, D-STAR's mode only in the image | Basic Manual A7508H-1EX-7, "Voice coding technology"; E1.50 DSP image | confirmed (manual); one mode confirmed (static) |
| DSP image layout: loader, main image, opaque vocoder ranges, IC331 partition | E1.50 DSP image | confirmed (static) |
| DSP I²S0/I²S2 as stereo 32-bit slaves, every other frame | E1.50 DSP image; traced execution, 11 Dec 2026 | confirmed (static) |
| What the receive I²S carries | none yet | inferred (demodulated bits or symbols plus audio) |
| `DR_DVTX` carries 16-bit instantaneous-frequency samples; Gaussian filter and op `30` in the DSP; microphone audio decimated to 8 kHz | DSP program 3.62 read, 16 Dec 2026 | confirmed (static) |
| RSPI0 framing, flow control on CPLD `+0xa` bit 1, 1 Mbit/s set-up | E1.50 register set-up | confirmed (static); not measured on the wire |
| Command and reply tables; reply `06`, `08`, `09`, `41` layouts | E1.50 ARM code; stock run against synthetic DSP replies, 15 Dec 2026 | confirmed (static) |
| Op 01 payload bits | traced execution of E1.50 with Icom's DSP image, 11 Dec 2026 | confirmed (static) for the three forms; several bits inferred or unknown |
| D-STAR receive by replacement firmware: header, slow-data message, end of reception | OpenHamShack image on a real IC-9700, 438.700 MHz, 16 Dec 2026 | confirmed (radio) |
| DSP start-up, sleep on DSP_PD, wake on DV entry; the 2 s fallback never runs | traced execution of E1.50 with Icom's DSP image, 11 Dec 2026 | confirmed (static) |
| DSP_PD high through every non-DV over (FM, SSB, AM, CW, RTTY, data; 2 m and 70 cm), low in DV; DV exit frame `10 00 00 08 00 00` then bit 3 alone raised | stock E1.50 in the emulator, per-mode and DV captures, 25 Dec 2026 (OpenHamShack project) | confirmed (emulator) |
| A dead DSP leaves non-DV modes working | the bounded start-up wait | inferred |
| What a replacement must do to drive the DSP | stock's behaviour | inferred |
| DD on SCIF6, synchronous on the FPGA's clock, `SCSMR` `0x80`, 16 bytes preloaded and 8 per interrupt | E1.50 code at `0x2022dc24` | confirmed (static); no DD over traced |
| DD receive on the main CPU, forwarded to the LAN8710AI | E1.50 code at `0x2022da3c`, `0x2022d43c`, `0x2022ed10` | confirmed (static); the forwarding task inferred |
| Recovery from a bad DSP image | the bounded wait and the updater path | inferred; not exercised |
| FPGA bitstream location, size, no encryption; byte-identical re-encode | IC331 image; an independent decompressor | confirmed (static); not accepted by a radio |
| Two Nios II soft CPUs, their code memories and reset addresses | FPGA fabric; disassembly ([firmware.md](firmware.md)) | confirmed (structural + disassembly) |
| CS1 window: scratch, mailbox X, mailbox R2; dual-port RAM, not FIFOs; one-shot block-mode bulk DMA; no raw-sample route from the ADC | FPGA fabric decode ([firmware.md](firmware.md)) | confirmed (structural); no soft-CPU sample copy a bounded static finding |
| Four modulation inputs and their balls; DD's input on 23 cm only | service manual sheets 10-3, 10-7 and 10-12 | confirmed (manual) |
| Source selection, the sample pump and the `DR_MOD` format | E1.50 code at `0x200542fc`, `0x200e6f10`, `0x200e6158` | confirmed (static) |
| `+0x704` gains and the analogue curve index | system Nios code at `0x01006dc0` | confirmed (static) |
| DAC3482 set-up by the system Nios | system Nios code at `0x01008220` | confirmed (static) |
| ADC DDR bit order and edge alignment; DAC3482 word-wide input format | Linear Technology LTC2157-14/LTC2156-14/LTC2155-14 datasheet rev B; TI DAC3482 datasheet SLAS748G (January 2024) | confirmed (datasheet); that stock runs the DAC word-wide inferred |
| Common transmit words `+0x600`–`+0x648` | system Nios handlers | confirmed (static) |
| FM-D deviation ceiling about 4.1 kHz | an earlier OpenHamShack measurement | confirmed (radio), as reported |
| LAN path response: pre-emphasis, high-pass, roll-off, limiter; FM and FM-D agree | stepped tones through OpenHamShack's replacement on a real IC-9700, 16–17 Dec 2026 | confirmed (radio) |
| Transmit shaping fixed in the fabric | no audio filter or DATA flag in the system Nios | confirmed (static) for the Nios; inferred for the fabric |
| AFSK APRS and pre-equalised 4FSK through the LAN path | OpenHamShack's replacement on a real IC-9700, 20 and 21 Dec 2026 | confirmed (radio) |
| No 9600 or 1200 bps packet mode | manuals, CI-V reference, Icom's FAQ | confirmed (manual) |
| Split key-up and unkey: `FC 02` with the transmit (then receive) frequency and `01 01` (then `00 00`) in place of `FC 05`; no `FC 05` in split | stock E1.50 in the emulator, a split over, 25 Dec 2026 (OpenHamShack project) | confirmed (emulator) |
| Transmit request sources and the request routine | E1.50 code at `0x2006e65c`, `0x200f0c5c`, `0x200f1d30`, `0x200f13c0` | confirmed (static) |
| Key-up and unkey order, held words by mode, port-10 by band | traced execution of stock E1.50, 6–8 Dec 2026 (66 overs) | confirmed (static); the order is the contract, not the times |
| How select-1's low byte is built; bits 6 and 7 carried at key-up | E1.50 code read, 16 Dec 2026; traced execution, 16 Dec 2026 | confirmed (static) |
| A radio handed over in FM with the SSB low byte | a real IC-9700, E1.50, 16 Dec 2026 (OpenHamShack) | confirmed (radio); cause inferred |
| Commit echo on `+0x7e8`; sub-CPU link ACK only; no PLL-lock wait | E1.50 code at `0x200fc96c`, `0x201042ec` | confirmed (static) |
| CW keyer timing and break-in | E1.50 code | confirmed (static); the delay byte inferred |
| DV transmit frames, header layout, slow-data blocks, the DSP's end of over | stock E1.50 with a stand-in DSP; DSP program read | confirmed (static) |
| TX Delay's two consumers and the hardware class | E1.50 code at `0x200eb034`, `0x20053538`, `0x200f1ae4`, `0x200f18e0` | confirmed (static) |
| TRAS drives ACC SEND, returned as SENI | service manual | confirmed (manual); the CS2 bits inferred |
| The front unit's PTT-port output (front register `0x02` bit 0) and its timing against TRAS | E1.50 code; front-link traces | confirmed (static); which bit carries the PTT input unknown |
| RF power set-point path, POCV and DRIV producers, bias gating | E1.50 code at `0x2002617c`, `0x200fe438`, `0x20055220`, `0x200554a4` | confirmed (static) |
| Raw 0 is the calibrated MIN point; the menu mapping | E1.50 code, all 256 values | confirmed (static) |
| Power limits and alignment targets | Basic Manual; service manual | confirmed (manual) |
| A factory-aligned radio's 2 m 1 % byte below its MIN byte | a real IC-9700, E1.50, 16 Dec 2026 | confirmed (radio) |
| Minimum-power key-up and FM voice by a replacement following this page | OpenHamShack's replacement on a real IC-9700, 16 Dec 2026 | confirmed (radio) |
| ALC/APC loop analogue; no software loop | service manual sheets 10-8 and 10-10; E1.50 power producers | confirmed (manual, static) |
| Protection inputs, SWR arithmetic, supply foldback; no software SWR, current or high-voltage trip | E1.50 code at `0x2009ab18`, `0x20055064` and neighbours | confirmed (static) for those routines; not a whole-program proof |
| Thermal and fan thresholds, timing and the two roles | E1.50 code at `0x20053ee8`, `0x20053f98` | confirmed (static) |
| Nominal Celsius for the thresholds | the PA thermistor's datasheet values | inferred |
| Time-out timer, DV repeater timer, sub CPU TX gate, power-up control block | E1.50 and SUB V2.10 code | confirmed (static) |
| What a replacement must do to be as protective as stock | the firmware alone | necessary conditions only; analogue loops unmeasured |
