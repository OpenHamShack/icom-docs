# The front panel: MCU, protocol and firmware

The keys, the dials, the pots and the touch screen are not wired to the main CPU on most of
these radios. A small microcontroller behind the front panel scans them and reports their state
over a serial link, and the main CPU reads that report. The IC-7300 and IC-9700 use the same
Renesas RL78 part and the same protocol: a 32-byte register file mirrored from the MCU to the
main CPU in `FE … FD` frames, sent only when something changes. The IC-7610 runs the same
protocol to a Renesas RX MCU on its display unit, and also has a second RZ/A1H that draws the
whole screen, fed by the main CPU through a dual-port RAM on CS2; its SCIF3, once read as an internal
CI-V feed, is the [REMOTE] jack's CI-V port. The IC-705 has no front MCU at all: its keys report through the
STM32 sub CPU, its encoders and touch controller are read by the main CPU's own pins. This page
documents the protocol once, gives each radio's register map and wiring, and says what is known
about the panel firmware. It also records the control protocol the emulators expose to their
front ends, which is the practical way to press a key on an emulated radio.

See also: [../hardware/display.md](../hardware/display.md) (panels and touch controllers),
[../hardware/peripheral-map.md](../hardware/peripheral-map.md), [multi-cpu-images.md](multi-cpu-images.md),
[../hardware/debug-access.md](../hardware/debug-access.md) (the MCUs' debug pins).

## At a glance

| | IC-7300 | IC-9700 | IC-705 | IC-7610 |
|---|---|---|---|---|
| Panel MCU | IC501 R5F104LCAFB, Renesas RL78/G14 (32 KB flash), marked "SX-3765C-1" (parts list; "SX-3765C" on the schematic), on the display unit | IC501 R5F104LCAFB (RL78/G14), display unit | **none** | IC101 R5F52103BDFM, Renesas RX, display unit |
| Link to the main CPU | SCIF3, async; nets LTXD/LRXD (P6_1/P6_0), FRES (P1_0), PWRK, on a 40-way FFC (main J1 to display J601) | SCIF4, async (BRR `0x33`); nets LTXD/LRXD/FRES/PWRK/STBDV | keys through the sub CPU on SCIF3 (mode disputed; see below) | the SCI at `0xe800b800`; nets FLTXD/FLRXD on the display unit, LTXD/LRXD/FRES on the main CPU sheet |
| Protocol | `FE reg data… FD`, 32-byte register file | the same | `FC off data… FE`, 54-byte status mirror | `FE reg data… FD` (the same family) |
| Touch controller | IC152 UC6528, read by the MCU | UC6528, read by the MCU | UC6528 (TSC2046-compatible), bit-banged by the main CPU | IC251 UC6528, on the display unit (beside the MCU) |
| Main dial | EP1, an encoder unit on the front unit ("EX-2500"), MAINDAK/MAINDBK to the MCU; reported as a 16-bit counter | reported by the MCU | MTU2 ch1 in phase-counting mode | MAINDAK/B on the display unit (MCU, inferred) |
| Other encoders | MCU | MCU | P8_0/1 PBT, P8_8/9 AF/RF-SQL, P8_10/11 MULTI (GPIO, idle high) | not traced |
| POWER key | P1_7 PWRK direct to the CPU | P1_5 (IRQ5) direct | P8_7 PWRK direct | P1_6 (IRQ6) direct (the emulator's earlier IRQ5 is superseded; [../../ic7610/hardware.md](../../ic7610/hardware.md)); PWRK also on the panel connector |
| Panel firmware in the update file | no | yes, inside the main slot | — | yes, inside the domain-1 slot (`+0x3f0000`) |
| Version shown as | "Front CPU" (bytes 1–3 of the register file) | "Front CPU" `2.00-000` (registers 7–12) | — | not traced |

## The protocol (IC-7300, IC-9700, IC-7610)

**Framing.** A frame is `FE`, a type byte (a register offset, or `F0`/`F1`), zero or more data
bytes, and `FD`, in both directions. Only the three bytes that would read as framing are escaped,
wherever they fall in the type or the data: `FD`, `FE` and `FF` travel as `FF` followed by their
low nibble (`FF 0D`, `FF 0E`, `FF 0F`). **`FB` and `FC` travel raw**, and `FF 0B` or `FF 0C` is
invalid on this link. An `FE` restarts reception; an incomplete escape, a repeated `FF`, an
overflow or an invalid escape drops the whole frame. The front MCU accepts a type and at most 16
data bytes, the main CPU a type and at most 32, and a control write from the main CPU that would
cross offset 15 is discarded, not truncated. For example, `FE 18 FF 0F FC FD` is type `0x18`
with the data bytes `FF FC`. This is the IC-9700's normal link as both ends implement it
(**confirmed (static)**: the main CPU's parser in E1.50, `0x2007b684`–`0x2007b848`, and the front
MCU's own parser, both read, with a bounded probe of all 256 payload values and five malformed
cases, 12 Dec 2026). The IC-7300's 1.42 code decodes the same escape — its receive handler at
`0x20036c68` and transmit at `0x20036e34`, read from the code, with no radio capture on the IC-7300
(**confirmed (static)**). The front MCU's update loader uses a wider escape (below); the IC-9700 sub-CPU
link on SCIF3 has its own rule, also below.

A real IC-9700 (E1.50, 2 Dec 2026, OpenHamShack) confirmed the framing, the **38400 baud** rate
and the escaping of the high bytes: RF/SQL at `0xFE`, for instance, arrived as `FE 1D FF 0E FD`
(**confirmed (radio)**). **Corrected 12 Dec 2026:** earlier editions gave the escaped range as
`FB`–`FF` and marked it confirmed on the radio. That range was probably merged from the loader
protocol's escape rule; the radio did not show `FB` or `FC` escaped. Indirect radio evidence
points the other way: the 2 Dec probe read frames without un-escaping them and still saw MAIN AF
(register `0x1c`) and RF/SQL (`0x1d`) values up to `0xFC`, which would have appeared as `FF 0C`
had the unit escaped them, so a raw `FC` on the wire is **inferred**. The raw 2 Dec log has not
been re-examined for a raw `FB` or `FC`; that check, and a direct capture, are planned.

The receiver copies the data into its register file starting at the given offset; offsets of
`0x20` or more are rejected. Types `F0` and `F1` are not register frames but the
bring-up handshake. This is the same framing as CI-V and as the IC-7300's SCIF1 service mode, which
is why one receive state machine serves all three.

**Direction.** The MCU sends a frame whenever a key, dial, pot or touch changes; there is no
polling and no keep-alive beyond the start-up handshake. On a real IC-9700 left unattended for about
15 minutes (12 Dec 2026), an OpenHamShack image polling the port about three million times saw no
front-panel byte at all, and no receive error (**confirmed (radio)**). The main CPU writes back rarely: at
start-up, for LEDs and backlight, and to send touch-calibration points.

**Bring-up.** The main CPU sends `FE F0 FD` until the MCU echoes it, then sends `F1` and a full
register block of its own, and waits a few ticks for a data frame carrying the MCU's version.
The IC-9700 captures show the main CPU's block as `FE 00 00 00 00 00 67 80 90 a7 af c3 ca dc 86
aa 20 08 FD`. The IC-7610's main CPU sends a frame with the same twelve bytes from `67` onwards
on its SCI, which the 7610 model's comment reads as a sign-on ("ICOM INC. (C)2016"). That shared
payload is the strongest evidence that the IC-7610's SCI peer is a front-panel MCU of the same
family (see "Disagreements").

**The register file.** The first half is the same on both decoded radios; the knobs differ
because the panels differ.

| Offset | IC-7300 | IC-9700 |
|---|---|---|
| `0x00` | not read | not read |
| `0x01`–`0x0c` | version text; bytes 1–3 shown as `d.dd` | version text; `0x07`–`0x0c` must read "200000" (`2.00-000`) |
| `0x0d`–`0x11` | key bits, 40 keys, 1 = held | key bits, 1 = held |
| `0x10` bits 0, 1 | two status flags (meaning unknown) | |
| `0x13` | touch tag: 0 calibrated, 1 raw, other = no touch | |
| `0x14`–`0x17` | touch X, Y, big-endian pixels | touch X, Y, big-endian pixels; 9999 = not touching |
| `0x18`–`0x19` | MAIN DIAL, big-endian 16-bit up-counter (1 count = 1 step) | MAIN DIAL, 16-bit (12 counts per detent) |
| `0x1a` | dial-fast flag | copied with the dial count |
| `0x1b`, `0x1c` | TWIN PBT inner, outer (8-bit counters) | `0x1b` MULTI; `0x1c` AF MAIN |
| `0x1d` | MULTI (also RIT/ΔTX) | RF/SQL MAIN (below `0x80` RF gain, above squelch) |
| `0x1e`, `0x1f` | AF pot, RF/SQL pot (0–255 absolute) | AF SUB, RF/SQL SUB |

**Keys.** The main CPU scans one byte of `0x0d`–`0x11` per main-loop pass against a snapshot,
takes the lowest newly set bit, and looks it up in a 40-entry key-code table. The key codes,
not the bit numbers, are what the rest of the firmware sees, and they differ by radio (MENU is
code `0x0f` at `0x0d` bit 3 on the IC-7300, code `0x0a` at the same bit on the IC-9700). The
full tables are in the notes cited below. Two behaviours matter for anyone driving the panel:

- **Short presses act on release; holds are timed.** A handler registers a short and a long
  callback with a hold time, in UI ticks. On the IC-7300 the UI tick is 250 a second; the
  generic hold helper is given `0x54` ticks, and M.SCOPE's hold is 125 ticks (0.5 s). On the
  IC-9700 the usual hold is 125 ticks (about 1 s on its slower tick) and a short one 37 ticks
  (0.3 s). While a hold is pending, other keys are ignored.
- **Input is dropped while the radio is busy.** The IC-9700 ignores keys, touch and MULTI for
  about 0.7 s after an accepted press, and at times resets its snapshot to all ones, so the
  first press after that is lost unless the bytes are first sent as zero.

**Touch.** The MCU reads the UC6528 resistive controller over a "TW" serial link and sends
calibrated pixel positions. Calibration is done in the MCU: the main CPU's calibration screen
asks for raw coordinates (IC-7300 tag 1), collects four points and sends them back in its own
register block. The main CPU hit-tests touches against button rectangles and turns them into
synthetic key codes.

**Power-on combinations** read the same register file: MENU + FUNCTION for the adjust mode,
which on the IC-7300 also needs a shorted plug in [REMOTE] (the check reads the CI-V receive pin,
P6_10, and requires it low; **confirmed** in the firmware and the emulator, IC-7300 session test
results, 22 Nov 2026, claim 1), MENU + EXIT for touch calibration, CLEAR + V/M for an all-reset
(IC-7300). See [../hardware/debug-access.md](../hardware/debug-access.md), "Serial consoles".

## Panel firmware and how it is updated

**IC-9700.** The front MCU's firmware is in every update file, inside the main slot: a 16-byte
header at slot `+0x3e0000` giving the sizes, a loader stream from `+0x3e0010` and the 32 KiB
image from `+0x3e4000`, carrying the strings `ICOM3913F` and `2.00-000`. It is byte-identical in
all 31 official releases. At every boot the main CPU formats registers 7–12 as a version and
compares it with `2.00-000`. A mismatch draws "Updating FRONT CPU firmware. Please wait for
15sec." and runs an update from the **running** slot over the same SCIF4 link
(`front_cpu_boot_update`, E1.50 `0x2005d658`). The SD updater can send the image too, from the
new slot, but only when the file's front version differs from the unit's, which no official file
does. 32 KiB is the RL78/G14's flash size.

Both paths drive a small bootloader in the MCU through a 24-state machine in the main CPU,
stepped about once a tick, with SCIF4's interrupts masked: an "enter loader" frame (`FE 00 02
FD`); the magic `ICOM3913F` resent every 3 ticks until the unit answers `55`; a handshake
(`00`, `55`, a code byte fixed at `0x1e`, then `0.00-000`, each answered `AA`) that keys a
rolling byte scrambler; the loader, byte by byte; then the image as scrambled frames `FE FE
<cmd> <24-bit address> <256 bytes> FD`, each acknowledged with `FB`, ending with a 16-bit sum
over the whole 32 KiB. The first 8 KiB go first as command `08` and, on any refusal, again as
command `00`, skipping blank pages (read as "write if different" and "program", inferred). The
loader frames do **not** follow the normal link's escape rule: before scrambling, any parameter
byte from `FA` to `FF` is escaped as `FF` plus its low nibble, and the whole frame, delimiters
included, is then scrambled, the scrambler's state running on from frame to frame. The `FB`
(accepted) and `FA` (failed) acknowledgements travel raw (**confirmed (static)**, E1.50
`0x2005c97c`–`0x2005d654` and the MCU's loader, read 12 Dec 2026). So `FB` and `FC` are escaped
inside the loader but raw in normal reports. There is no read or dump command in
the main CPU's code, so this path cannot back the MCU up, and the only verification is the
per-frame acknowledgement and the sum (icom-emu
`machines/ic9700/notes/firmware/11-storage-update.md` §6.1, §6.3; **confirmed (static)**, not
run). The sub CPU on SCIF3 is reprogrammed by the same protocol with the magic `ICOM3913S`
(below). This is the only panel-firmware update path found in the family.

**IC-7300.** No image has been found. The container's three components all go to the DSP
over SCIF5; the SCIF3 driver's only outbound path sends single frames of at most 33 bytes, and
nothing shaped like an erase or program sequence has been found (not an exhaustive search). The
version-info screen does compare the live "Front CPU" version with a stored one, but the
mismatch only changes what the screen draws. The working assumption is that the RL78 is
programmed once at the factory, as its "SX-3765C" marking suggests. RL78 tooling (a Ghidra
processor module and GNU binutils) is ready if an image turns up.

Getting the image off the chip is harder than it looks. The R5F104LC has 32 KB of code flash,
4 KB of data flash and 4 KB of RAM in a 64-pin package. Its serial programming protocol, the
one a flash programmer speaks over TOOL0, has **no read command**: the full command set is
Verify, Block Erase, Block Blank Check, Programming, Silicon Signature, Checksum, Security
Set/Get/Release, Reset and Baud Rate Set. A programmer can confirm a guess (Verify) or return a
checksum of a range, but cannot dump the flash. Security Set can also forbid block erase,
writing, and rewriting of boot cluster 0 over the same interface. Reading the flash needs the
on-chip debug interface instead, which is protected by a 10-byte security ID at
`0x000C4`–`0x000CD` in the chip's own flash and an enable bit at `0x000C3`. Whether Icom set
those is unknown. So the TOOL0 net on the IC-7300 and IC-9700 boards gives a way to *rewrite*
the panel MCU, not, by itself, a way to back it up. On the IC-7300 it is brought out on a fitted
6-way socket, J301 (VDD, RESET_IN, RESET_OUT, TOOL0, VSS; service manual, PDF pages 37, 62).

**IC-7610.** The front-CPU (RX MCU IC101) image is in the container, inside the domain-1 slot at
offset `+0x3f0000` — a loader plus a 64 KiB controller program carrying `ICOM3864F` and version
`3.01-000`, present in every release, reprogrammed over a serial link by an updater at `0x2003c578`
(an independent static analysis, 24 Nov 2026). It sits past the main image's LZSS stream,
so a tool that decodes only the main image misses it, which is why it was long thought absent. That
matches Icom's Advanced Manual (the updater writes the "front CPU" as well as the main CPU, sub CPU
and FPGA) and the one published front-CPU change (1.00 to 1.01, in release 1.06). See
[multi-cpu-images.md](multi-cpu-images.md).

## IC-705: no front MCU

The IC-705 spreads the panel over the main CPU's own pins and the sub CPU.

- **Keys.** The sixteen front keys come in the sub CPU's report, bytes 51 and 52 (byte 52 bit 0
  is M.SCOPE). Some key inputs arrive on ADC channels E, F and G instead: AN4/AN5 (E, F) are the
  [KEY] jack's CW dot and dash contacts (decoded `0x2008de40`), and AN6 (G) is the HM-243
  microphone's key ladder (`0x2008dc10`). At mid-scale they read as held, so an emulator must idle
  them at `0x3c0`.
- **Encoders.** The MAIN DIAL is counted by MTU2 channel 1 in phase-counting mode. PBT, AF/RF-SQL
  and MULTI are quadrature pairs on port 8 (P8_0/1, P8_8/9, P8_10/11), all idle high, read on
  the tick.
- **Touch.** The main CPU bit-bangs the controller (P3_4 DCLK, P3_5 DIN, P3_6 DOUT, P3_10 CS,
  P3_11 BUSY, P3_12 PENIRQ); see [../hardware/display.md](../hardware/display.md).
- **PTT and tuner keying.** P5_5 MICPTT (active high) and P5_6 BTPTT. P4_13 EKEY and P1_6 TCON
  serve the [TUNER] jack (the AH-705), not the [KEY] jack; the CW key reaches the CPU on AN4/AN5
  (above). This corrects an earlier reading of EKEY as the key jack (an independent static
  analysis, 24 Nov 2026, adjudicated against the IC-705 service manual; see
  [../../ic705/hardware.md](../../ic705/hardware.md)).

### The sub-CPU link (IC-705 and IC-9700)

Both radios with an STM32 sub CPU use one link design, which is also how the IC-705's keys
arrive.

| | IC-705 (IC901 STM32L051R8) | IC-9700 (IC311 STM32F030C6) |
|---|---|---|
| Channel | SCIF3, main CPU is the clock master; clock-synchronous (SMR `0x80`) vs asynchronous is **disputed, under verification** (an independent pass reads init `SCSMR=0` = async; the definitive `SCSMR` write is not yet pinned) | SCIF3, **clock-synchronous** (`SCSMR = 0x80`, C/A = 1, CKS = 0), main CPU the clock master, with `SCBRR = 0x07`; by the RZ/A1H clock-synchronous formula the burst clock is `B = P1φ / 32` ≈ **2.0 Mbit/s** at P1φ = 64 MHz (~2.08 at 66.67 MHz). The registers were read on a real IC-9700's silicon (E1.50, 2 Dec 2026 (OpenHamShack), identical across 63 snapshots); **confirmed (radio)**. (An earlier "about 1 Mbit/s" figure was a miscalculation — the wrong divisor for clock-synchronous mode — now corrected.) |
| Nets | SCSCK P5_2, SCTXD P5_3, SCRXD P5_4; SCACK; SCTRG, SCRES, SCEN, SCTXS | the same names on the CPU and sub-CPU sheets |
| Handshake | main pulls P7_11 low to request; sub CPU's SCACK (P7_9) drops to acknowledge; main sends only then | P5_5 main's request, P0_5 (CPLD_INT) ready/ack, P5_4 held low by the sub CPU when a reply waits, P5_3 driven low by main to say "send now" |
| Main → sub transmit | DMA ch15 | DMA ch15 |
| Frame | `FC offset data… FE`; `FF n` escapes a byte `n + 0xF0` | `FC offset data… FE`; bytes ≥ `0xFB` sent as `FF`, byte − `0xF0` |
| Sub → main | one status byte at a time, `FC off value FE`, into a 54-byte mirror | register blocks |
| Version | report bytes 3–8 and 9–14: "1.20-E00", "1.01-E00" | bytes 3–8 and 9–14: "2.10-E00" (region, checked), and a second version |
| Other content | ten 7-bit-packed 14-bit readings in bytes 31–50 (ALC, Vd, and the power-source sense as the ninth, bytes 47/48, …); keys in 51/52 | transmit on/off as blocks `05 01 01` / `05 00 00`; status poll `06 20` reads `06 21` in TX |

**The IC-9700's SCIF3 handshake and timing, on a real radio.** The four handshake lines above were
confirmed on a real IC-9700 (E1.50), 3 Dec 2026 (OpenHamShack): **P5_5 request**, **P0_5 ACK**,
**P5_4 offer** (raised by the sub when a reply is waiting) and **P5_3 send-now** (driven by the
main to take the reply). The same session read the link's cadence and two failure modes. Stock
polls the sub **every 520 ms** with `FC 06 20 FE`, and the sub's **reply timer is 8N + 50 µs** for
an N-byte reply (122 µs for a 9-byte reply). Two fault states appear on silicon: (a) **re-raising
the request within about 10–12 µs of a release permanently wedges the sub with ACK stuck low**
(about one trip per 500 cycles); (b) a rarer state in which the sub **ACKs in about 43 µs and
returns to ready but never offers a reply again** — seen three times, cleared only by a power-off.
All of this is **confirmed (radio)**. See [../../ic9700/front-panel.md](../../ic9700/front-panel.md),
"The sub-CPU link (SCIF3)".

**The IC-9700 sub CPU's end of the link** (**confirmed (static)**, observed by traced execution
of SUB V2.10 and E1.50, 11 Dec 2026). The STM32 receives on SPI1 as a slave in mode 3, LSB
first, with software slave select, which is what SCIF3's clock-synchronous mode looks like from
the other side. Each frame from the main CPU lands by a 22-byte DMA (`FC`, offset, the 19-byte
block, `FE`); replies go out by a 9-byte DMA, 58 bytes for the first. TIM14 at 6 MHz times the
8N + 50 µs reply. The sub CPU's own set-up is on
[../../ic9700/front-panel.md](../../ic9700/front-panel.md).

**Programming the IC-9700's sub CPU.** The SD updater reprograms the sub CPU over this link when
the file's sub-CPU version differs from the unit's (never between official releases, which all
carry the same image, and never from a J file, which carries none). It uses the front MCU's
bootloader protocol (above) with the magic `ICOM3913S` and the enter frame `FB 02 FE`; the
link's GPIO handshake is used for every block, with the normal SCIF3 interrupts masked. The code
byte comes from a tag the image itself names (a pointer at offset `0x1ffc`; `CTCSS AGC`, code
`0x1e`, in E1.50); aux 2 is the RAM loader and aux 1 the 32 KiB image. No read-back
(`sub_cpu_update`, E1.50 `0x2005dca4`; `11-storage-update.md` §6.2; **confirmed (static)**, not
run).

The first version string carries the region letter (`E` or `J`): a J main expects "2.10-J00" on
the IC-9700, and the IC-705 branches on `J` at the same position. A missing report produces
"sub CPU not operating normally"; a wrong region string produces Icom's "sub CPU firmware
version is different". The sub CPU is the radio-side housekeeper: on the IC-705 it reports
voltages and the ALC, and both radios' FPGA sheets carry an FP_CLK/FP_STB/FP_TXD serial group
whose other end is the sub CPU on both: on the IC-9700 it leaves IC311 on pins 31, 30 and 29
(IC-9700 Service Manual, PDF page 75; **confirmed (manual)**).

## IC-7610: a front MCU and a display CPU

The IC-7610 has both of the things the other radios have one of.

**The front MCU.** The display unit carries IC101, a Renesas RX MCU (R5F52103BDFM), beside the
UC6528 touch controller IC251, the main-dial pick-up (MAINDAK/MAINDBK) and the key switches.
Its serial lines FLTXD/FLRXD, with FRES and PWRK, run through the front unit to the main CPU
sheet as LTXD/LRXD/FRES/PWRK, the IC-7300's names. On the main CPU the matching driver is the
SCI at `0xe800b800` (a simple Renesas SCI, not a SCIF: SMR, BRR, SCR, TDR, SSR, RDR; GIC 351
ERI, 352 RXI, 353 TXI). Its traffic is the family protocol: `FE … FD` frames with the `FF`
escape, an `F0` identify echoed back, `F1` after the main CPU's register block, register frames
with indices below `0x28` carrying a 12-byte version, and the shared sign-on payload. The inbound
register block is 40 bytes (at `0x208675ea`, with the 12-byte version as its first field); a
single-register update needs no padding, a frame that overflows the final register is rejected,
and the handshake bytes carry a request — `F0` clears the main CPU's wait and asks for an
`F1`/full snapshot, while `F1` clears the wait without that request (an independent static
analysis, 24 Nov 2026). Key codes follow the family scheme: bit number
`(register − 13) · 8 + bit` indexes a code table at `0x2011b4eb` (`0x2004c70c`, **confirmed
(static)**, 25 Dec 2026); register 13 bit 7, code `0x03`, is TRANSMIT, a toggle (**confirmed (static)** and
**confirmed (emulator)**). Eight codes have been seen to act in the emulator (in decimal: 17 the MULTI menu,
18 SPLIT, 19 DUAL-W, 24 RIT, 25 ∂TX, 26 and 27 in the RIT area, 28 the MAIN/SUB VFO swap;
**confirmed (emulator)**; 28 corrected 25 Dec 2026 from "the MAIN/SUB focus"), and code 8 is
MENU (**confirmed (emulator)**, 25 Dec 2026); which physical key each code is remains unknown
([../../ic7610/firmware-implementation.md](../../ic7610/firmware-implementation.md#10-front-controls-and-display)). In operate
mode the main CPU also runs a polled "link-training" exchange on the same port, then a handful
of frames (`0x00`, `0x02`, `0x04`, `0x05`, `0xf0`) before it goes quiet.

**The display CPU.** IC6001, a second R7S721001 (RZ/A1H) with its own flash IC6211, Icom's
"Sub CPU", drives the 800 × 480 LCD through an LVDS transmitter (IC6301) and the external monitor
through a DVI transmitter (IC6201). It draws the whole screen itself, from its own image
(container domain 2), with VDC5, OpenVG and FreeType. The main CPU draws nothing: it writes what
the screen should show (the frequency as characters, the screen and pane, scope data, a paint
request) into a dual-port RAM at CS2 `0x08000000` that both CPUs see, most likely inside IC5001
(inferred). The field map is on [../../ic7610/firmware.md](../../ic7610/firmware.md). The display
CPU's fonts, icons and the OEM logo are not only on its flash: a fallback resource set is carried
in the update container, appended in the domain-2 slot, so no chip dump is needed to recover a
working set (an independent static analysis, 24 Nov 2026 verification, folded as the 7610
session's Advance 66, icom-emu `feature/7610-fw` `8c1689d`). The stock updater places those resources in either display-flash bank. [Display flash and resource trace](../../ic7610/firmware.md#display-resource-banks)

**SCIF3 is [REMOTE], not an operate feed (corrected 8 Dec 2026).** Earlier versions of this page
said the operate state the main CPU exports to the display CPU (frequency, mode, the operate
fields, which operate screen to show) arrives from a "sub CPU" as CI-V command frames on SCIF3
(`0xe8008800`). The firmware study of Main 1.45 shows SCIF3 is the [REMOTE] jack's single-wire
CI-V UART, owned by the main CPU, with USB CI-V on SCIF6; the main CPU has no internal CI-V link,
and the frames the emulator work saw were external CI-V from its stand-in
([../../ic7610/civ.md](../../ic7610/civ.md), **confirmed (static)**). What follows is the
[REMOTE] receive path as traced. The main CPU is the clock master and
the link is echo-verified (each byte must come back before the next); whether it is
clock-synchronous or **asynchronous is disputed and under verification** (24 Nov 2026 — an
independent static analysis reads the SCIF3 init as `SCSMR=0`, i.e. asynchronous, but the
definitive `SCSMR` write is not yet pinned; the earlier "clock-synchronous" reading was already
wrong on the `FC` byte below, so neither mode is asserted as fact). Frames are
`FE <addr> … FD`; the parser (`0x2001698c`) accepts a single or a double leading `FE`, and an
`FC` is not an escape but a reception reset or collision that makes it reject the interrupted
frame (an independent static analysis, 24 Nov 2026 — the earlier "`FC` escape" reading is
superseded). A frame is accepted only when addressed to the node address `0x98`, the radio's own
CI-V address. The main CPU hands each frame to a CI-V router with its own command
and handler tables; command `0x00` (set frequency) writes VFO-A. So this radio runs the CI-V
command set on [REMOTE] (IC-7610 session handover, 23 Nov 2026, §5, read as an internal link
there; [../../ic7610/civ.md](../../ic7610/civ.md)). The emulator calls its stand-in the sub CPU;
there is no such peer. SCIF0/SCIF1, read at first as a command-completion handshake (a 4-byte
reply ends each queued command), are the RF-FPGA command links
([../../ic7610/hardware.md](../../ic7610/hardware.md)).

**The CS1 mailbox.** The main image also has a driver for a 16-bit mailbox on CS1, implemented
(inferred) in IC5001, the MachXO2 that joins the CPUs' buses. Earlier readings made it the panel
feed; in the emulator its receive loop never runs, so it is not (handover §2). Its registers, as
read statically:

| CS1 offset | Direction | Function |
|---|---|---|
| `+0x0a` | main → display | transmit data, 16-bit; also a request or poll |
| `+0x80` | display → main | receive data, two bytes per word, high byte first |
| `+0x82` | | receive status: bit 0 = data available |

The static reading was that a received frame is `FE`, a header, 100 payload bytes and `FD`,
landing in one of four receive buffers, with byte 3 a page id; the main CPU would ring doorbells
(GIC pending bits) to request pages. The four receive buffers turned out to be the SCIF3 ([REMOTE]) path's,
and the "page" payloads are CI-V frames (command at byte 1, not a page id at byte 3). What the
mailbox itself carries, if anything, in normal operation is unknown.

The display CPU boots its own image, container domain 2, from its flash (IC6211, inferred), and
has been booted and made to draw in the emulator; see
[../../ic7610/emulator.md](../../ic7610/emulator.md),
[multi-cpu-images.md](multi-cpu-images.md) and [../hardware/rza1h.md](../hardware/rza1h.md).

## The emulators' panel control

Every emulator exposes the panel through the same line protocol, `fpctl`, on a QEMU socket
character device (`-chardev socket,id=fpctl,path=…,server=on,wait=off`), so one front end can
drive any radio. One reply line per command, `ok …` or `err …`:

| Verb | Effect |
|---|---|
| `list` | the radio's keys, encoders and pots |
| `key NAME 1/0` | press or release |
| `press NAME [MS]`, `hold NAME`, `tap X Y` | timed press, long press, touch tap; timed in **guest** time, because the firmware times presses in emulated time and wall-clock holds came out short under `-icount` |
| `enc NAME N [exact]` | turn an encoder N detents; `exact` waits out the firmware's acceleration |
| `pot NAME V` | set a pot, 0–255 |
| `touch X Y`, `release` | touch down, move, lift |
| `ptt 1/0`, `power 1/0` | the PTT and POWER keys |

Names are case-insensitive, with `.`, `/`, `-` and spaces folded to `_`, and match the 3D
models' control ids (`P_AMP_ATT`, `DELTA_TX`, `MULTI_PUSH`). The IC-9700 cannot know from a
timer when an input has been taken, so its machine watches the firmware's own RAM and defers
the reply. Each radio's machine model behind the socket answers the bring-up handshake and keeps
the register mirror: `machines/ic7300/hw/frontpanel.c`, `machines/ic9700/hw/ic9700_front.c`, and
on the IC-705 the sub-CPU model with the touch and encoder pins.

Above `fpctl`, the panel protocol in icom-emu-mac PROTOCOL.md (Brian's design) connects any
radio to the Mac app and the web panel over one WebSocket per radio: a `hello` with the radio
id, screen size and control manifest; PNG rectangles of the changed screen; and JSON `key`,
`enc`, `pot` and `touch` messages back. A per-radio adapter translates those into `fpctl` verbs.
The LCD sizes it records are 480 × 272 for the IC-7300, IC-9700 and IC-705, and 800 × 480 for
the IC-7610.

## Disagreements and open points

- **What the IC-7610's SCI talks to.** The 7610 session's notes, and so
  [../hardware/peripheral-map.md](../hardware/peripheral-map.md), call the SCI peer the display
  CPU (IC6001). The service manual and the traffic point at the front MCU instead: LTXD/LRXD
  run from the main CPU sheet to the display unit's IC101, IC6001's sheet carries no such lines,
  and the frames are the family front-panel protocol with the IC-9700's own sign-on bytes. This
  page reads the SCI peer as IC101, **inferred**, and that reading still stands after the
  23 Nov handover (which keeps the "sub CPU" name for it);
  confirming it needs either the pin function of LTXD/LRXD on IC4001 or a capture on the panel
  connector.
- **IC-7610 operate feed: CS1 mailbox or SCIF3.** Earlier versions of this page said the
  display CPU's link to the main CPU is the CS1 mailbox and that the operate screen is built from
  its "panel pages" (Advances 24–25). **Superseded**: the CS1 receive loop `0x2004aaf8` never
  runs, and the operate feed was then read as CI-V over SCIF3 (Advances 38–39; handover §2, §5),
  itself withdrawn on 8 Dec 2026: SCIF3 is the [REMOTE] port ([../../ic7610/civ.md](../../ic7610/civ.md)).
  What still stands: the mailbox registers as a static reading, and the SCI-to-IC101 reading
  above. What is open: what CS1 is for.
- **IC-7610: IC6001 as the SCIF3 peer (superseded 24 Nov 2026, Advance 60).** Earlier versions
  of this page inferred that the SCIF3 peer is the display CPU IC6001, from Icom's "Sub CPU" name
  and the emulator's "sub CPU". The display CPU's link to the main CPU is the dual-port RAM at CS2
  `0x08000000`, so the inference has lost its support; since 8 Dec 2026 there is no peer, SCIF3
  being the [REMOTE] port. See
  [../../ic7610/firmware.md](../../ic7610/firmware.md) and
  [../../ic7610/front-panel.md](../../ic7610/front-panel.md).
- **IC-7610: the main CPU renders the screen (superseded 24 Nov 2026, Advance 54).** Earlier
  versions of this page said the main CPU renders into a RAM back buffer and copies it by DMA
  channel 6 into CS3, for the display CPU to scan out. That DMA path is the main CPU's 30-second
  audio recorder; the display CPU draws everything from domain 2.
- **IC-7610: how the display CPU boots (superseded, Advances 54–55).** Earlier versions of this
  page called it unknown. Its image is domain 2, which boots in the emulator.
- **The 7610 notes' "the sub CPU scans the front panel per the service manual".** The manual's
  display unit has its own MCU (IC101) next to the keys and the touch controller, so the panel
  scan is IC101's. The block diagram does put some controls (MULTI, meters, tuner, fan) on the
  display CPU's sheet; which controls each processor reads is not traced.
- **IC-9700 panel firmware location.** [../firmware/update-mechanism.md](../firmware/update-mechanism.md)
  used to say no container domain had been identified as the front CPU's image (it has been
  corrected). The IC-9700 cross-version report found it inside the main slot (above). The
  attribution rested on the strings and the 32 KiB size and was marked **inferred** until the
  firmware study traced the update code to the header at `+0x3e0000` (confirmed, static;
  superseded 24 Nov 2026).
- **IC-9700 front update "with `0xAA`/`0xFB` acknowledgements and a rolling XOR" (refined 24 Nov
  2026).** Earlier versions of this page described the boot-time update only in that outline,
  from the bring-up notes, and said nothing of an SD-updater path. The firmware study gives the
  full bootloader protocol, shows that the SD updater can drive it too (only when the file's
  front version differs) and that the sub CPU uses the same protocol over SCIF3. The outline
  stands.
- **IC-9700 aux 2.** One desk note calls the 1,288-byte aux 2 "probably the front CPU or a
  loader". The cross-version report places it with aux 1 as the sub CPU's RAM stub, which fits
  the IC-705's identical arrangement. See [multi-cpu-images.md](multi-cpu-images.md).
- **IC-9700 front-unit channel.** An early bring-up gate guessed SCIF3 from the IC-7300; the
  link is SCIF4. SCIF3 is the sub CPU.
- **IC-7300 key names.** Early notes gave MENU as code 9 and QUICK as code 12; those were list
  positions in the factory FRONT CHECK screen. The codes are `0x0f` and `0x11`.
- **IC-7300 MIC UP/DOWN** bit order and the real "no touch" tag value are not confirmed on
  hardware; registers `0x00`, `0x12` and the two flags at `0x10` have no known reader.
- **IC-705 Bluetooth.** Not part of the panel, but the emulator once modelled SCIF2 as the
  Bluetooth module; it is the GPS. The Bluetooth module's UART is SCIF4 (P7_1/P7_2), from the
  service manual; see [../hardware/peripheral-map.md](../hardware/peripheral-map.md).
- **IC-705 [KEY] jack and EKEY (resolved 24 Nov 2026).** Earlier versions of this page named
  P4_13 EKEY as the key jack and called ADC channels E, F and G alike "resistor-ladder key
  lines". Both are corrected: P4_13 EKEY and P1_6 TCON serve the [TUNER] jack (the AH-705), and
  the [KEY] jack's CW dot and dash reach the CPU as AN4/AN5, decoded by `0x2008de40`; only AN6
  (ADC G) is a resistor ladder, the microphone's. An independent static analysis,
  24 Nov 2026, adjudicated against the IC-705 service manual by the 705 Emulator session (the SM
  jack table names the [TUNER] pins "Start"/"Key"); see [../../ic705/hardware.md](../../ic705/hardware.md).
- **IC-705 sub-CPU readings (corrected 24 Nov 2026).** The status mirror holds ten packed
  readings in bytes 31–50, not nine in 31–48; the power-source sense is the ninth (bytes 47/48),
  with bytes 45/46 a pack-voltage cross-check and 49/50 the pack thermistor (an independent static
  analysis, 24 Nov 2026).
- **IC-7610 panel firmware (resolved 24 Nov 2026).** Earlier versions of this page said Icom
  write a front-CPU image but none had been found in the container. It has since been located: a
  fourth programmable target inside the domain-1 slot at `+0x3f0000` (loader plus a 64 KiB
  controller program carrying `ICOM3864F` and `3.01-000`), reprogrammed over the serial link by the
  updater at `0x2003c578` (above). That a fourth target ships is confirmed (static); its RX-family
  identity is inferred.

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| IC-7300 MCU part, marking, pins, nets, J301, main-dial encoder | IC-7300 Service Manual (S-15218XZ-C1), PDF pages 36–37 (parts lists), 45 (front-unit exploded view), 62 (front and display schematic), 64 (CPU side); first read by jeskko (icom-emu `notes/ic7300-signal-chain.md:198-212`; `notes/front-panel-firmware.md:14-28`) | confirmed |
| IC-7300 framing, register file, field table, key codes | icom-emu `notes/front-panel-report.md:13-111` | confirmed (static + emulator) |
| IC-7300 long press, touch, calibration, bring-up | `notes/front-panel-report.md:112-152` | confirmed |
| IC-7610 updater writes the front CPU; front CPU 1.00 → 1.01 at release 1.06 | Icom, *IC-7610 Advanced Manual* A7380-2EX-6a, §13, p. 100; Icom Japan IC-7610 1.06 release page | confirmed (manual); release page not held |
| IC-7610 a fallback fonts/icons/logo package is carried in the domain-2 slot (`0x18010000`/`0x180f4648`, 4,770,804 B; faces `0x18320004`/`0x18370004`); no chip dump needed; the stock writer also places these assets in the upper bank | an independent static analysis, 24 Nov 2026 verification, folded as the 7610 session's Advance 66 (icom-emu `feature/7610-fw` `8c1689d`); [../../ic7610/hardware.md](../../ic7610/hardware.md) | confirmed (static, independent analysis); upper-bank writer confirmed by replay |
| IC-7300 no panel image; no write path found | `notes/front-panel-firmware.md:31-88`; `notes/multi-cpu-images.md:78-87` | confirmed (negative, not exhaustive) |
| R5F104LC: 32 KB code flash, 4 KB data flash, 4 KB RAM, 64 pins | Renesas, *RL78/G14 User's Manual: Hardware*, R01UH0186EJ0370 Rev. 3.70 (Oct 2024), §1 product list | confirmed |
| Serial programming has no read command | R01UH0186EJ0370, §30.4.4, Table 30-7, p. 1124 | confirmed |
| Security Set can block erase, write and boot-cluster-0 rewrite | R01UH0186EJ0370, §30.7, p. 1132 | confirmed |
| On-chip debug security ID at `0x000C4`–`0x000CD`, enable bit at `0x000C3` | R01UH0186EJ0370, §31.2, p. 1138 | confirmed |
| Icom's security settings on the panel MCU | none | unknown |
| IC-7300 hold timing at 250 ticks/s | IC-7300 session handover, 22 Nov 2026, §1 | confirmed |
| IC-9700 SCIF4, frames, bring-up capture | icom-emu `machines/ic9700/notes/bring-up.md:121-144` | confirmed (emulator) |
| IC-9700 register map, keys, holds, lost input | `machines/ic9700/notes/front-panel.md:10-138`; IC-9700 session handover, 22 Nov 2026, §5 | confirmed (emulator) |
| IC-9700 front SCIF4 at 38400 baud; `FE reg data FD` frames on change; high bytes escaped with `FF` (e.g. `FE 1D FF 0E FD`); keys in `0x0D`–`0x10`; `0x1C` = MAIN AF, `0x1D` = RF/SQL | a real IC-9700 (E1.50), 2 Dec 2026 (OpenHamShack) | confirmed (radio); the "`FB`–`FF` escaped" range once given here withdrawn 12 Dec 2026 (next row) |
| IC-9700 normal front link: only `FD`/`FE`/`FF` escaped, as `FF` + low nibble; `FB`/`FC` raw, `FF 0B`/`FF 0C` invalid; `FE` restarts; bad escape, repeated `FF` or overflow drops the frame; front takes type + ≤ 16 data, main type + ≤ 32; a control write crossing offset 15 discarded | both parsers read (E1.50 `0x2007b684`–`0x2007b848`; the front MCU's), with a bounded probe of all 256 payload values and five malformed cases, 12 Dec 2026; MAIN AF and RF/SQL values up to `0xFC` seen unescaped by the 2 Dec 2026 radio probe | confirmed (static); raw `FC` on the radio inferred (the raw 2 Dec log not yet re-examined; a direct capture planned) |
| IC-9700 front-MCU loader frames: `FA`–`FF` escaped as `FF` + low nibble, then the whole frame scrambled; `FB`/`FA` acknowledgements raw | E1.50 `0x2005c97c`–`0x2005d654` and the MCU's loader, read 12 Dec 2026 | confirmed (static) |
| IC-9700 front MCU sends nothing when untouched: no front byte in ~15 min unattended (~3 million polls, no errors) | a real IC-9700 (E1.50), 12 Dec 2026 (OpenHamShack) | confirmed (radio) |
| IC-9700 sub CPU's end: SPI1 slave mode 3, LSB first, software NSS; 22-byte receive DMA; 9-byte reply DMA (58 first); TIM14 6 MHz reply timer | traced execution of SUB V2.10 and E1.50, 11 Dec 2026 | confirmed (static) |
| IC-9700 front-CPU update over SCIF4 (32 KiB, acks, XOR) | `machines/ic9700/notes/bring-up.md:131-136`, `:97-101` | confirmed (static); update not run |
| IC-9700 unit bootloader protocol, front and sub CPU; SD-updater and boot-time paths; no read-back | icom-emu `machines/ic9700/notes/firmware/11-storage-update.md` §6 (study `97d124a`) | confirmed (static); not run |
| IC-9700 front-CPU image in the main slot, unchanged in 31 releases | `machines/ic9700/notes/firmware-versions-diff.md:50-66`; `firmware/11-storage-update.md` §6.3 for the header | confirmed (decode); attribution confirmed (static) |
| IC-9700 front MCU part | IC-9700 Service Manual, March 2019, display-unit parts list (PDF page 41) | confirmed |
| IC-9700 nets LTXD/LRXD/FRES/PWRK/STBDV, SC*, CPLD_INT | IC-9700 SM, block diagram (PDF page 71), CPU sheet (PDF page 74), sub-CPU sheet (PDF page 75) | confirmed |
| IC-9700 FP_CLK/FP_TXD/FP_STB leave IC311 pins 31/30/29 for the FPGA | IC-9700 Service Manual, PDF page 75 | confirmed (manual) |
| IC-9700 sub-CPU frames, handshake, versions, TX blocks | `machines/ic9700/notes/bring-up.md:248-265`, `:357-368`, `:369-388`; handover §1, §3 | confirmed (emulator) |
| IC-9700 SCIF3 sub-CPU link clock-synchronous (`SCSMR 0x80`, CKS 0), main CPU clock master; `SCBRR 0x07` → burst clock `B = P1φ/32` ≈ 2.0 Mbit/s at P1φ 64 MHz; the per-byte gated timing (≈5–6 µs/byte inside a ~100 µs 9-byte reply) is consistent with it (an earlier ~1 Mbit/s figure was a wrong-divisor miscalculation, dropped) | registers read on a real IC-9700 (E1.50), 2 Dec 2026 (OpenHamShack), identical across 63 snapshots, plus the RZ/A1H §14 formula | confirmed (radio) |
| IC-9700 SCIF3 handshake P5_5 request / P0_5 ACK / P5_4 offer / P5_3 send-now; poll every 520 ms with `FC 06 20 FE`; reply timer 8N + 50 µs (122 µs for 9 bytes); two fault states (request re-raised within ~10–12 µs wedges ACK low ~1/500; rare ~43 µs ACK then never offers, cleared only by power-off) | a real IC-9700 (E1.50), 3 Dec 2026 (OpenHamShack) | confirmed (radio) |
| IC-705 sub-CPU link, report bytes, keys, readings | icom-emu `machines/ic705/notes/bring-up.md:52-56`, `:96-131`, `:211-223`; `machines/ic705/hw/subcpu.c:1-30`; IC-705 session handover, 22 Nov 2026, §1 | confirmed (emulator) |
| IC-705 encoders, touch, PTT/KEY pins | `machines/ic705/notes/bring-up.md:397-441`; handover §1, §5 | confirmed (emulator + schematic) |
| IC-705 [KEY] jack CW dot/dash on AN4/AN5 (`0x2008de40`); mic key ladder on AN6 (`0x2008dc10`); EKEY/TCON serve [TUNER]; ten packed sub-CPU readings (power source 9th, 47/48) | an independent static analysis, 24 Nov 2026 (icom-emu), the CW item adjudicated against the IC-705 service manual by the 705 Emulator session | confirmed (emulator; SM jack table) |
| IC-705 SC*, FP_*, sub-CPU nets | IC-705 Service Manual, May 2021 addendum, CPU sheet (PDF page 45), sub-CPU sheet (PDF page 46), FPGA sheet (PDF page 43) | confirmed |
| IC-7610 IC101, IC251, display-unit nets FLTXD/FLRXD, MAINDAK | IC-7610 Service Manual, display-unit parts list (PDF page 45); front and display unit sheets (PDF pages 80, 81) | confirmed |
| IC-7610 LTXD/LRXD/FRES on the main CPU sheet | IC-7610 SM, block diagram (PDF page 77); MAIN 5/11 (PDF page 88) | confirmed |
| IC-7610 SCI registers, GIC numbers, framing, sign-on | icom-emu feature/7610-fw `machines/ic7610/hw/subcpu_sci.c:1-33`; `notes/ic7610-emulation.md:377-439`, `:526-596` | confirmed (static + emulator) |
| IC-7610 SCI 40-byte register block at `0x208675ea` (dispatcher `0x200553fc`); single-register update unpadded, final-register overflow rejected; `F0` clears the wait and requests `F1`/full snapshot, `F1` clears it without the request | an independent static analysis, 24 Nov 2026 (subcpu B02/B03) | confirmed (static) |
| IC-7610 SCIF3 parser `0x2001698c`: single/double leading `FE` accepted, `FC`-interrupted frame rejected (reception reset/collision, not an escape) — supersedes the "`FC` escape" reading | an independent static analysis, 24 Nov 2026 (subcpu B08) | confirmed (static) |
| Same sign-on payload on the IC-9700 and IC-7610 | `machines/ic9700/notes/bring-up.md:125-130`; feature/7610-fw `notes/ic7610-emulation.md:572-576` | confirmed (captures compared) |
| IC-7610 display CPU, LVDS/DVI | IC-7610 SM, parts list (PDF page 19), MAIN 7/11 (PDF page 90) | confirmed |
| IC-7610 CS3 frame buffer drawn by the main CPU | feature/7610-fw `notes/ic7610-emulation.md:407-439` | superseded (Advance 54): the audio recorder |
| IC-7610 display CPU draws from domain 2; fed through the CS2 dual-port RAM | icom-emu branch feature/7610-fw at fdc56d4, `notes/ic7610-emulation.md` Advances 54–60 (`:2496-3038`) | confirmed (static and emulator); inside IC5001 inferred |
| IC-7610 CS1 mailbox registers, frames, page buffers | feature/7610-fw `notes/ic7610-emulation.md:699-760` | confirmed (static) |
| IC-7610 CS1 mailbox as the operate feed | the same, Advances 24–25 | superseded |
| IC-7610 CS1 receive loop never runs; CI-V over SCIF3, framing, node `0x98`, router | IC-7610 session handover, 23 Nov 2026, §2, §5; feature/7610-fw `notes/ic7610-emulation.md` Advances 29, 38, 39; `machines/ic7610/hw/subcpu3.c` (header comment) | confirmed (emulator); "operate feed" withdrawn 8 Dec 2026 |
| IC-7610 SCIF3 is the [REMOTE] port, SCIF6 USB CI-V; no internal CI-V link | firmware study of Main 1.45 (`0x20016cc4`, `0x20018594`), via [../../ic7610/civ.md](../../ic7610/civ.md) | confirmed (static) |
| IC-7610 SCIF3 peer is IC6001 | Icom's "SUB CPU" naming; no named inter-CPU serial net on the IC-7610 SM CPU sheets (PDF pages 88, 90) | withdrawn (the CPUs' link is CS2; SCIF3 is the [REMOTE] port) |
| IC-7610 key codes 17, 18, 19, 24, 25, 26, 27, 28: MULTI menu, SPLIT, DUAL-W, RIT, ∂TX, RIT area (26, 27), MAIN/SUB VFO swap (corrected 25 Dec 2026 from "MAIN/SUB focus") | an emulator run, 25 Dec 2026; [../../ic7610/firmware-implementation.md](../../ic7610/firmware-implementation.md#10-front-controls-and-display) | confirmed (emulator); physical keys unknown |
| IC-7610 key code 8 is MENU | an emulator run, 25 Dec 2026, stock Main 1.45 | confirmed (emulator) |
| `fpctl` verbs and guest-time holds | icom-emu `hw/parts/fpctl.c:1-40` | confirmed |
| Panel protocol, adapters, LCD sizes | icom-emu-mac PROTOCOL.md; icom-emu-mac `notes-radios.md` | confirmed (design document) |

Credits: the IC-7300 panel work is jeskko's and the 7300 Emulator session's (icom-emu `notes/`,
MIT). The IC-9700, IC-705 and IC-7610 panel and sub-CPU links were traced by their Emulator
sessions; BI1BIF's J140 trace gave the IC-705's first sub-CPU frame. The panel protocol in
icom-emu-mac PROTOCOL.md is Brian's (GM4BRI) design. Chip references and nets are from Icom's
service manuals, cited by page.
