# IC-9700 front panel: hardware, MCU, keys and the register file

The IC-9700's front unit is a group of small boards around the 4.3-inch touch screen: the
DISPLAY unit with 25 key switches, the front MCU and the touch controller, the VR-A and VR-B
units for the concentric AF and RF/SQL controls, the RIT unit, and the PHONE, MIC and SD boards.
The front MCU, a Renesas RL78/G14 (IC501, R5F104LCAFB), scans the keys, the main dial, MULTI and
the pots, reads the touch controller, and reports it all to the main CPU over SCIF4 in the
family's `FE reg data FD` frames, into a 32-byte register file. POWER bypasses it and goes to
the CPU directly. The main CPU carries the MCU's firmware in every update file and reflashes it
at boot if its version is wrong, the only panel-update path found in the family. This page gives
the IC-9700's register map and key codes; the protocol and its family comparison are in
[../common/links/front-panel.md](../common/links/front-panel.md).

See also: [../common/hardware/display.md](../common/hardware/display.md) (LCD, touch, backlight),
[hardware.md](hardware.md), [emulator.md](emulator.md).

## Hardware

| Part | Ref | Unit | Notes |
|---|---|---|---|
| Front MCU | IC501 R5F104LCAFB (RL78/G14: 32 KB code flash, 4 KB data flash) | DISPLAY | its debug/programming line `TOOL0` is a net on the sheet |
| Touch controller | IC152 UC6528 | DISPLAY | 4-wire resistive; read by the MCU over `TW*` lines |
| Backlight driver | IC101 TPS61161 | DISPLAY | labelled "LCD DRIVER" in the inside view |
| LCD | DS1 RFE430H-AZH-DNS-001 | FRONT | 4.3-inch; 480 × 272 inferred; parallel RGB from the CPU (`LCD_R3–R7`, `G2–G7`, `B3–B7`) |
| Keys | S1–S25 | DISPLAY | below |
| Main dial | EP1 | FRONT | quadrature into the MCU (`MAINDAK`, `MAINDBK`) |
| MULTI | | RIT / VR area | quadrature (`MFDAK`, `MFDBK`) and push (`MFK`) |
| AF and RF/SQL, MAIN and SUB | | VR-A, VR-B | analogue (`MAFL`, `MRFL`, `SAFL`, `SRFL`); pushes `MVRK`, `SVRK` |

Service Manual S-15513XZ-C1: inside views PDF page 9; display-unit parts list PDF page 41; front
parts list PDF page 50; display-unit sheet PDF page 90; VR-B/display sheet PDF page 91.

The key switches, by reference (inside view, PDF page 9): POWER S1, TRANSMIT S2, CALL/DR S3,
VOX/BK-IN S4, P.AMP/ATT S5, NOTCH S6, NB S7, NR S8, MENU S9, FUNCTION S10, M.SCOPE S11, QUICK S12,
EXIT S13, XFC S14, AFC/AUTO TUNE S15, SPEECH/LOCK S16, RIT S17, kHz/M-CH S18, PBT S19, SPLIT S20,
A/B S21, V/M S22, SCAN S23, TONE (RX→CS) S24, MPAD S25. The MCU's sheet carries a key matrix
(`KR0`–`KR7` returns, `KI0`–`KI3`) and a set of single-key nets (`MENUK`, `FUNCK`, `QMENUK`,
`VOXK`, `TRSK`, `CALK` and others). Which keys are in the matrix and which are wired singly has
not been tabulated.

**How the MCU sets itself up** (**confirmed (static)**, observed by traced execution of the
panel's E1.50 firmware, 11 Dec 2026). It runs from its internal high-speed oscillator (CMC 0,
CSC `0xc0`). The link to the main CPU is UART0 on serial array unit 0, channels 0 and 1: 8N1,
LSB first, 38400 baud from 32 MHz, as read on the radio below. The ADC cycles continuously
through ANI0–ANI7 and ANI19, the pots among them. Timer array unit 0 channel 0 gives a 2 ms tick;
touch is bit-banged on port 0, paced by channel 3. A key change sends one 4-byte frame, and a dial
step one 5-byte frame for register `0x18`.

**Links to the MAIN unit** (CPU sheet, PDF page 74): `LTXD`/`LRXD` (SCIF4; `FLTXD`/`FLRXD` at the
MCU end), `FRES` (the MCU's reset, driven by the CPU), `PWRK` (POWER, to P1_5), `STBDV`
(standby). The SD card's lines (`SDCLK`, `SDCMD`, `SDDAT0`–`3`, `SDCD`, `SDWP`) pass through the
front unit straight to the CPU's SDHI0; the MCU has no part in them.

## The register file

The main CPU's SCIF4 parser (E1.50 `0x2007b5d4`) copies any frame whose type byte is below
`0x20` into a live register file at `0x2047a03c`, starting at that offset. The key and dial code
works from a snapshot at `0x2047a01c`.

| Offset | Meaning | Idle |
|---|---|---|
| `0x00` | unknown | 0 |
| `0x01`–`0x0c` | version text; `0x07`–`0x0c` must read "200000", formatted as `2.00-000` | spaces |
| `0x0d`–`0x11` | key bits, 1 = held | 0 |
| `0x12`–`0x13` | unknown (not read by the key scanner) | 0 |
| `0x14`–`0x15`, `0x16`–`0x17` | touch X and Y, big-endian pixels; 9999 = not touching | `0x270f` |
| `0x18`–`0x19` | MAIN DIAL counter, big-endian 16-bit; 12 counts per detent | 0 |
| `0x1a` | dial speed tier, 0, 1 or 2, computed by the panel from the dial rate against two thresholds (panel defaults `0x86`/`0xAA`); kept by the main CPU beside its dial state (**confirmed (static)**) | 0 |
| `0x1b` | MULTI counter, 8-bit, one count per detent | 0 |
| `0x1c`, `0x1e` | AF, MAIN and SUB knobs (0 = minimum) | `0x01` |
| `0x1d`, `0x1f` | RF/SQL, MAIN and SUB: below `0x80` RF gain, above it squelch | `0x80` |

The main CPU's own sign-on frame and the IC-7610's are the same bytes, so the IC-7610's panel
MCU speaks this protocol too ([../common/links/front-panel.md](../common/links/front-panel.md)).

### What the main CPU writes to the panel (output registers)

The main CPU's frames *to* the panel address a separate, output register file; its `0x01` and
`0x02` are not the version text above. Traced execution of the stock main image through a
transmit cycle decodes the lamp and SEND bits as follows (9 Dec 2026). The front cable has not
been captured on a real radio, so the `0x01` rows are **inferred**; the `0x02` rows were read from
the firmware of both ends on 12 Dec 2026 (**confirmed (static)**):

| Register | Bit | Meaning |
|---|---|---|
| `0x01` | 0 | POWER lamp |
| `0x01` | 1 | green lamp: lit when MAIN or SUB is busy (signal present), not for receive in general (**confirmed (static)**, writer `0x2005478c`, 16 Dec 2026) |
| `0x01` | 2 | red (TX) lamp |
| `0x02` | 0 | the front unit's **PTT-port output**, set by the main CPU in its SCIF4 frames: it follows key-up and unkey and enables no RF itself (corrected 12 Dec 2026 from "probably the [MIC] jack's sequencer output"); the pin has not been watched on a radio |
| `0x02` | 1 | MAIN-busy lamp |

Because both bits share register `0x02`, a write to either must carry the current value of the
other.

On key-up the main CPU sends `FE 01 01 01 FD`, then raises the CS2 latch from `0x0b` to `0x0f`,
then sends `FE 01 05 FD` (red lamp). On unkey it sends `FE 02 00 FD` (SEND off), lowers the CS2
latch to `0x0b`, then sends `FE 01 01 FD` and `FE 01 03 02 FD`. The CS2 latch writes are main-CPU
bus stores, not panel frames; they are listed only to show the order. The register meanings rest
on the observed sequence alone.

## Key codes

The scanner (`0x2006e27c`) visits one of the five key bytes per main-loop pass. A key is a bit
that changed and now differs from an all-zero polarity table; the lowest such bit is looked up
in a code table at `0x202f0028`. Bit number = (register − `0x0d`) × 8 + bit.

| Bit | Code | Key | Bit | Code | Key |
|---|---|---|---|---|---|
| 0 | `03` | TRANSMIT | 16 | `18` | SCAN |
| 1 | `04` | CALL/DR | 17 | `19` | TONE |
| 2 | `05` | VOX/BK-IN | 18 | `16` | A/B |
| 3 | `0a` | MENU | 19 | `17` | VFO/MEMORY |
| 4 | `0b` | FUNCTION | 20 | `15` | SPLIT |
| 5 | `0c` | M.SCOPE | 21 | `12` | RIT |
| 6 | `0d` | QUICK | 22 | `13` | kHz/M-CH |
| 7 | `0f` | XFC | 23 | `14` | PBT |
| 8 | `06` | P.AMP/ATT | 26 | `1b` | MULTI push |
| 9 | `07` | NOTCH | 27 | `1e` | MAIN knob push |
| 10 | `08` | NB | 28 | `1f` | SUB knob push |
| 11 | `09` | NR | 34–37 | `23`–`20` | external keypad M1–M4 (via [MIC]) |
| 12 | `0e` | EXIT | 38 | `02` | MIC DOWN |
| 13 | `11` | SPEECH/LOCK | 39 | `01` | MIC UP |
| 14 | `10` | AFC/AUTO TUNE | | | |
| 15 | `1a` | MEMO PAD | | | |

**Dial steps.** Each detent (12 counts) moves one tuning step, set per mode by touching the
kHz digits for 1 s. 1 Hz fine tuning (SSB/CW/RTTY) toggles on the Hz digits and 1 MHz steps on the MHz
digits, each held 1 s. MAIN DIAL Auto TS (`1A 05 0061`: OFF, Low, High; default High) speeds the step
up on a fast spin: Low by about 2×, High by about 5× when the step is 1 kHz or less and about 2×
above (Basic Manual pp. 3-4, 3-5; **confirmed (manual)**). The speed comes from the panel's tier in
register `0x1a`. Which tier gives which multiplier has not been read from the main CPU's code
(**inferred**: tier 1 ≈ ×2, tier 2 ≈ ×5).

**There is no MODE, BAND, MAIN/SUB or DUAL key.** Mode and band are chosen on the touchscreen: touch
the mode icon to open the MODE screen, and touch the MHz digits to open the band stacking register.
Touching the grayed frequency readout selects MAIN or SUB. Holding the MAIN knob push (M/S, code
`1e`) for 1 s swaps MAIN and SUB, and holding the SUB knob push (OFF, code `1f`) for 1 s turns
Dualwatch on or off (IC-9700 Basic Manual A7508H-1EX-7, pp. 3-2 and 3-3; **confirmed (manual)**).

POWER has no bit: it is `PWRK` on the CPU's P1_5, so the panel MCU plays no part in powering on,
nor in SQ6EMM's slot switch, whose loader reads P1_5 directly ([hardware.md](hardware.md),
"Power"; IC-9700 session test results (forum claims), 22 Nov 2026, claim 18). Names are Icom's legends, matched to what each
bit did on the emulated screen; MEMO PAD, LOCK and kHz/M-CH were placed by behaviour.

One of these has now been read directly on hardware: **EXIT** is **register `0x0E` bit 4** (at
`0x2047a03c + 0x0E`), that is bit 12, code `0e`, confirmed on a real IC-9700 (E1.50), 2 Dec 2026
(**confirmed (radio)**) — matching the table above.

The SCIF4 link itself was read on the same radio. It runs at **38400 baud**, carrying `FE reg
data FD` frames sent only on change, with the high framing bytes escaped by `FF`. The key bits sit
in registers `0x0D`–`0x10`, `0x1C` is MAIN AF and `0x1D` is RF/SQL — confirming the protocol and
the register map above on a real IC-9700 (E1.50), 2 Dec 2026 (OpenHamShack) (**confirmed
(radio)**). **Corrected 12 Dec 2026:** this page used to say that bytes `FB`–`FF` are escaped.
On the normal link only `FD`, `FE` and `FF` are escaped (as `FF 0D`, `FF 0E`, `FF 0F`), and `FB`
and `FC` travel raw; both parsers say so (**confirmed (static)**), and the 2 Dec radio probe saw
knob values up to `0xFC` unescaped, which supports a raw `FC` (**inferred**; the raw log has not
been re-examined, and a direct capture is planned). The `FB`–`FF` range was probably taken from
the update loader, which escapes `FA`–`FF`. The full rule is on
[../common/links/front-panel.md](../common/links/front-panel.md).

**How stock sets up SCIF4** (**confirmed (static)**, observed by traced execution of E1.50,
12 Dec 2026). SMR `0x00` (asynchronous), BRR `0x33`, EMR 0, FCR `0x06` then `0x30`, SPTR `0x03`;
SCR goes `0` → `0x20` → `0x30` → `0x70` → `0x78` and rests at **`0x78`** (RIE, TE, RE and REIE;
TIE off), toggled to `0xf8` (TIE on) around each transmission. There is no DMA: reception is by
interrupt with the receive trigger at 1 byte, one handler serving BRI4, ERI4 and RXI4, and
transmission is paced by TXI4. The interrupt IDs are BRI4 237, ERI4 238, RXI4 239 and TXI4 240,
all level-sensitive (Renesas RZ/A1H hardware manual R01UH0403EJ0700 Rev. 7.00, chapter 7 interrupt
table; **confirmed (manual)**). A program that takes the port over from stock should clear any
latched receive error before it sets RIE; see
[../common/hardware/peripheral-map.md](../common/hardware/peripheral-map.md).

**The state a successor inherits** (**confirmed (radio)**, measured on an IC-9700 after stock E1.50
and an SD-card loader, 15 Dec 2026). A full register census at the hand-over found stock's values
intact: SCIF4 SCR `0x78`, BRR `0x33`, SMR 0, and GIC IDs 237–239 (BRI4, ERI4, RXI4) enabled at priority
`0x10`, target `0x01`, level-sensitive. A successor that resets the GIC must re-enable them at a
priority above its mask, or the panel goes silent. (Corrected 15 Dec 2026: a first report had them
disabled at priority `0xF8`, but that was read after the successor's own start-up code had disabled
all interrupts.) With them enabled, keys, dial and touch all arrived by RXI4 (239) alone, with no
BRI4 or ERI4: about 39,600 bytes in 7,560 frames without an error, e.g. `FE 0E 10 FD` / `FE 0E 00 FD`,
EXIT down and up. The panel sent nothing until an input changed.

**The AF and RF/SQL knobs reach a main-CPU level byte.** The MAIN AF knob (register `0x1C`) and
SUB AF knob (register `0x1E`) are turned into the main-CPU AF-level bytes at `0x2041061c` (MAIN)
and `0x2041061d` (SUB), 0–255 on the CI-V `14 01` scale; the knob byte reads `0x02`–`0xFC` on
silicon, with a ±10 "unhold" dead-band while the knob is held (a real IC-9700 (E1.50), 3 Dec 2026
(OpenHamShack); **confirmed (radio)** for the range, **confirmed (static)** for the addresses). See
[signal-chain.md](signal-chain.md), "Audio between the FPGA and the CPU".

## The sub-CPU link (SCIF3)

The STM32 sub CPU (IC311) is not the front MCU; it sits on **SCIF3**, clock-synchronous (`SCSMR = 0x80`,
`SCBRR = 0x07`) at about **2.0 Mbit/s** (P1φ/32) with the main CPU as clock master (registers read
on a real radio, 2 Dec 2026; corrected 9 Dec 2026 from "about 1 Mbit/s", a miscalculation already
retired on [../common/links/front-panel.md](../common/links/front-panel.md)). Its GPIO handshake
and timing were read on a real IC-9700 (E1.50), 3 Dec 2026 (OpenHamShack):

- **The handshake lines** are **P5_5 request**, **P0_5 ACK**, **P5_4 offer** (the sub raises it
  when a reply is waiting) and **P5_3 send-now** (the main drives it to take the reply).
- **Stock polls the sub every 520 ms** with `FC 06 20 FE`; the sub's **reply timer is 8N + 50 µs**
  for an N-byte reply (122 µs for a 9-byte reply).
- **Two fault states seen on silicon.** (a) Re-raising the request within about **10–12 µs** of a
  release **permanently wedges the sub with ACK stuck low** (about one trip per 500 cycles). (b) A
  rarer state in which the sub ACKs in about **43 µs** and returns to ready but never offers a
  reply again — seen three times, and only a power-off clears it.

All four handshake lines, the 520 ms poll, the reply timer and both fault states are
**confirmed (radio)**.

**The sub CPU's side of the link, and its set-up** (**confirmed (static)**, observed by traced
execution of SUB V2.10 and E1.50, 11 Dec 2026). The sub's SPI1 is a slave in mode 3,
LSB first, with software slave select, which matches SCIF3's clock-synchronous mode. Its
receive DMA is 22 bytes: `FC`, the offset, a 19-byte block and `FE`, the 19-byte block being the
packed-BCD block the main CPU sends. Its reply DMA is 9 bytes (58 for the first reply; see
[signal-chain.md](signal-chain.md), "Disagreements", for the 52-byte reading). TIM14, counting at
6 MHz, implements the 8N + 50 µs reply timer. The main CPU's request appears to arrive on PB6, as a
falling-edge EXTI6 interrupt (**inferred** from the interrupt set-up). The sub runs from HSI/2 ×
12 = 48 MHz with one flash wait state and prefetch on. Its ADC scans PA0–PA5 (six channels,
10-bit) into a circular DMA buffer, the scan restarted by software. TIM16 ticks at 2 kHz and
TIM17 at 4 kHz. PB8–PB15 are outputs, and PB2 (`SCTXS`, the transmit permit) is an input. The
frequency it passes on goes out over USART1 as a receiver byte and a 32-bit hertz value; see
[signal-chain.md](signal-chain.md), "Audio between the FPGA and the CPU". The family comparison of this link is in
[../common/links/front-panel.md](../common/links/front-panel.md), "The sub-CPU link".

From E1.50's code (static, not yet checked on silicon; OpenHamShack): there is **no runtime sub
recovery** — the firmware never resets, re-inits or counts failures of the sub at run time, and the
only sub error it raises is the boot version check; this is why a wedged sub (above) clears only on
a power cycle. The boot routine `0x2006b034` (front_reset_release_and_start) drives **P5_6 low for 10 ms, then
high, then holds 30 ms** before it sets up the front-unit SCIF4 link, and runs just before the
SCIF3 init and the `FB 01 FE` frame; the updater reruns the whole routine. An earlier reading took
P5_6 for the *sub's* reset; in fact the service manual's CPU sheet shows **P5_6 (ball A9) is
`FRES`, the front unit's reset** (via J9301/6), and the release helper at `0x20100d7c` writes PSR5
(`0xFCFE3114`) with `0x00400040` (mask bit 6 | data bit 6, i.e. P5_6 high), so this routine releases
the **front** reset — which is why it re-initialises the front link (**confirmed (static)**).

The **sub's** reset is a separate net, **`SCRES` on P5_10 (ball B7)**, with a 10 kΩ pull-up (R173)
and diode D171 from the main supervisor's `RES1` (IC171 NJU7704, 2.8 V) (**confirmed (manual)** for
the nets, balls and parts). E1.50 drives P5_10 as an output through PSR5 (set value `0x04000400`,
bit 10; it appears 17× in the image), consistent with a reset line (**confirmed (static)** for the
driven output). How the sub is held and released is not yet pinned: an SM-side reading had it
**released by switching P5_10 to an input**, but that PM5 write was not located and the firmware
drives the pin instead, so the release mechanism stays open. The frame
collector skips up to 10 leading non-`FC` bytes and ends a frame at `FE`, after 10 junk bytes, or at
offset `0x36`.

**Replacement firmware has tuned through this link.** On 10 Dec 2026 an OpenHamShack image on a
real IC-9700 retuned MAIN from 145.300 to 145.500 MHz by sending the sub a packed-BCD frequency
frame. The sub acknowledged it and answered the next status poll (**confirmed (radio)**). Over 605
status polls in that run there were no timeouts and no ACK wedges.

**What the main CPU sends the sub.** The producer `0x20104f14` is the only thing that changes
E1.50's frames to the sub over SCIF3, and it touches only: the frequency digits; byte 5 bit 0
(MAIN TX); byte 6 bit 0 (TX); byte 6 bit 1 (a per-band byte from `radio_state + 0x4d4` / `+0x510`,
meaning unknown); byte 12 bit 4; and the request for a status reply every 50 passes. There is **no
keep-alive and no periodic full block**. Stock's second boot frame sets byte 5 = `01`, and
MAIN-only frequency frames (bytes 0–4) never rewrite it, so the sub keeps it. (E1.50 code; not yet
checked on silicon; OpenHamShack.)

**How stock drives SCIF3** (**confirmed (static)**, observed by traced execution of E1.50,
12 Dec 2026, unless marked):

- **Set up once, at boot:** SMR `0x80`, BRR `0x07`, FCR `0x06` then `0x30`, SPTR `0x03`, FSR 0.
  There are no per-frame FCR or SPTR writes.
- **SCR is rewritten per phase**, using only three values: 0, `0x50` (RE and RIE) and `0xa0` (TE and
  TIE), thousands of times a run. FSR is written `0x0060` at every received byte, which clears
  ER, BRK, FER, PER, RDF and DR and leaves TEND and TDFE alone. (So SCIF3, unlike SCIF4, is not
  set up once and left.)
- **Transmit is DMA channel 15, set up per frame:** CHCFG `0x0020026f` with the end interrupt on,
  DMARS7's upper half `0x006d` (TXI3), destination `0xe800880c` (FTDR), source `0x204b8020`, a
  transfer count equal to the frame's length (3, `0x16`, `0x10` and 4 seen), CHCTRL 8 (software
  reset) then 1 (enable), then SCR `0xa0`. TXI3 paces one byte at a time. Completion is DMAINT15,
  GIC 56 at priority `0x18`: the handler writes CHCTRL `0x62`, waits for TEND, then sets SCR 0.
  At hand-over DMARS7 reads `0x006d0121` (channel 15 on TXI3, channel 14 on SPTI0).
- **Receive is by interrupt, one byte per RXI3 (GIC 235)**, with RE toggled for every byte: SCR 0,
  read FRDR, FSR `0x0060`, then SCR `0x50` to clock the next byte. RXI3 has priority `0x18`, target
  CPU 1, level-sensitive, and is enabled once. BRI3 (233) and ERI3 (234) are never enabled; errors
  are read as status with each byte. TXI3 (236) is left unrouted (priority `0x7c`, target `0x0f`),
  since the DMAC consumes it. There is no receive DMA.
- **The GPIO steps of one frame:** PSR5 `0x00200000` (request), `0x00080008`, `0x00200020`
  (release), `0x00080000` (send-now low), `0x00080008`; PMC5 toggles `0x0317` ↔ `0x031f` to hand
  P5_3 to TxD3 for the send. The firmware waits at most 200 µs (400 MTU0 counts) for the ACK
  (the bound read from the code). In the traced run the modelled sub acknowledged 12–35 µs after
  the request; the radio's own timing is the 3 Dec reading above.

**What tuning and band changes send** (**confirmed (static)**, observed by traced execution of
E1.50, 12 Dec 2026, with the dial, sub CPU and FPGA modelled):

- **Tuning within a band** sends only `FC 02 NN FE` per detent: offset 2, one BCD byte, which on a
  20 kHz step moves by 2 per detent and wraps from 98 to 00. A wider `FC 01 …` frame appears only at
  faster spin rates, and `FC 00`, the full frequency, only on a band crossing (and at boot). Frames
  follow detents almost one for one (100 %, 98.8 % and 96.2 % at slow, medium and fast spin), with
  no fixed pacing (the interval follows the input, 3.8 ms at the fastest) and no trailing settle
  frame. Tuning within a band writes nothing to CS1. A two-write CS2 `+0xe` strobe (4, then 0,
  0.5–0.8 ms apart) appears about every third or fourth detent, always 150–250 µs *after* the
  nearest `FC 02` frame, never before it: a side effect of the same task, not what triggers it.
- **A ceiling at the fastest spin.** There only about one detent in five produced a frequency step,
  while the `FC 02` counter kept up. That some ceiling exists is likely; where it sets in is
  probably an artefact of the model, which delivered dial counts in 100 ms bursts and did not drive
  the register-`0x1a` speed tier, so Auto TS never engaged (**inferred**).
- **The band-change frame** is `FC 00`, MAIN's MHz as two BCD bytes, `00 00 00 00`, a marker byte,
  optionally a 4-digit BCD MHz field (two bytes), then `FE`. The marker is `0x20` when the target
  band is 70 cm or 23 cm and `0x00` for 2 m. The 9-byte form, with the trailing field, appears
  whenever 23 cm is the source or the destination, SUB on or off; otherwise the frame has 7 bytes.
  With SUB parked on 23 cm the trailing field is SUB's new frequency: stock moves SUB to the band
  MAIN has just left (or back to 1296 MHz) **inside MAIN's own `FC 00` frame**, never in a frame of
  its own. With SUB off, it is the last band SUB occupied.
- **Around band changes involving 23 cm** (MAIN, traced with a full EEPROM image loaded), the CPLD's CS2 `+0x0`
  steps through 2 m → 23 cm `0x39` → `0x39` → `0x38` → `0x3c`; 23 cm → 2 m `0x3c` → `0x3d` → `0x39`;
  70 cm → 23 cm `0x3a` → `0x38` → `0x3c`; 23 cm → 70 cm `0x3c` → `0x3e` → `0x3a`; and 2 m → 70 cm
  `0x39` → `0x38` → `0x3a`. CS1 `+0x404` is written `0x00088000` each time and the `+0x73c` commit
  counter steps (wrapping as a byte). 23 cm changes write nothing to the DV DSP, to CS1 `+0x440`,
  `+0x444`, `+0x448`, `+0x620` or `+0x704`, to the scope from `+0x800`, or to select-4; select-1 and
  select-2 use the usual staged pair. CS1 `+0x420`/`+0x520` bit 15 changes exactly when 430 MHz is
  involved on either side.
- **Dual watch.** CS2 `+0x0` bit 2 (the 1200 MHz band bit) follows dual watch, not the band SUB
  has parked: with SUB parked on 23 cm, it clears when dual watch goes off. In that
  trace the sub CPU received `FC 07 12 96 FE` (SUB's frequency at offset 7) and `FC 0C 00 FE`
  (the dual-watch flag, offset `0x0c`, off). `FC 0C 01 FE` for on is **inferred** by symmetry.
- **Key-up in split** folds the transmit frequency into the key-up frame: `FC 02`, the transmit
  frequency from the 100 kHz digit, then offsets 5 and 6 (`01 01`), in place of the simplex
  `FC 05 01 01 FE`; at unkey `FC 02` with the receive frequency and `00 00`. No `FC 05` is sent
  (**confirmed (emulator)**, stock E1.50, 25 Dec 2026; see
  [firmware-implementation.md](firmware-implementation.md), "Duplex and split").

**How a key acts.** `0x2006cccc` turns the key code into a function code through a table at
`0x202f0050` (knob pushes give `0x3a`; codes `1c`/`1d` are the touch soft keys, `24`/`25` mic
auto-repeat), per-screen lists remap it, and handler pairs at `0x202f009c` dispatch it. A
handler can register a short and a long callback with a hold time, usually 125 ticks (taken to be 1 s), or
37 (0.3 s on the same assumption; the tick rate is inferred, see "Disagreements"). **Short actions happen on release**; the long one fires when the counter reaches the
hold time with the key still down; while a hold is pending other keys are ignored. Touch acts on
the press, with no debounce. After an accepted press the main CPU ignores keys, touch and MULTI
for about 0.7 s. At times the firmware sets its snapshot of all five key bytes to `0xff`, so the
first press afterwards is lost unless each byte is first sent once as `00`.

The external keypad's four keys map to nothing unless the keypad VOICE, KEYER or RTTY settings
assign them (`0x20481243`–`45`, inferred).

## The panel's firmware

The MCU's image rides in every update file, inside the main slot, as two LZSS streams at slot
`+0x3e0000` and `+0x3e4000` carrying `ICOM3913F` and `2.00-000`; it has been byte-identical in all
31 releases. At each boot the main CPU compares registers 7–12 with `2.00-000`
(`0x2005c900`); on a mismatch it shows "Updating FRONT CPU firmware. Please wait for 15sec." and
sends 32 KiB over SCIF4 with `0xAA`/`0xFB` acknowledgements and a rolling-XOR coding
(`0x2005c97c`). 32 KiB is the RL78's whole code flash, so this rewrites it entirely. The
attribution of the two streams to the MCU rests on their strings and size (**inferred**); the
update routine has not yet been tied to the offsets, and has not been run in the emulator.

Two consequences:

- A front MCU with damaged firmware that still answers the identify and reports a wrong version
  is repaired by the main CPU at the next boot. One that does not answer at all is not: the
  update rides on the same link. Then the RL78's `TOOL0` single-wire programming interface on the
  display unit is the route, with Renesas's flash protocol (see the common page for its limits:
  it can write and verify but not read).
- No official release has ever changed the panel firmware, so an update cannot have broken it.

## In the emulator

The front unit is built into the machine (`hw/ic9700_front.c`): it answers the identify, keeps
the register mirror, and takes the cross-radio control verbs on an `fpctl` socket (key, hold,
press, enc, pot, touch, tap, power, ptt). It waits on the main CPU's RAM flags above before each
step, checking first that the E1.50 addresses still hold, and falls back to fixed guest-time
delays on other builds. `-M icom-ic9700,front-cpu=external` gives SCIF4 back to an external
stand-in (`machines/ic9700/tools/front_cpu.py`, the protocol reference). See
[emulator.md](emulator.md) and [../common/tools/web-panels.md](../common/tools/web-panels.md).

## Disagreements and open points

- **Panel image attribution** (above): inferred from strings and size.
- **Registers `0x00`, `0x12`, `0x13`, `0x1a`**: no reader or meaning found.
- **Matrix versus direct keys**: not tabulated from the display-unit sheet.
- **The hold tick.** Holds are 125 ticks. The 9700 session's test of claim 20 took that to be
  Icom's documented 1 s, and earlier versions of this page marked "125 ticks = 1 s" confirmed;
  the tick's rate has not been measured, and on the IC-7300 the same 125-tick constant is 0.5 s
  at a measured 250 ticks a second ([../ic7300/front-panel.md](../ic7300/front-panel.md)), so
  1 s is now inferred. The front-panel note's "every second MTU2 ch3 compare"
  does not give 125 a second from a 250 µs compare, so the counter must be divided further
  ([../common/firmware/rtos-and-tasks.md](../common/firmware/rtos-and-tasks.md),
  "Disagreements").
- **Corrections in the source notes**: an early table had EXIT at bit 5 and M.SCOPE at bit 38,
  and the MAIN knob push at bit 28; the code table settled both. An early bring-up gate guessed
  SCIF3 for the panel; it is SCIF4.
- **What the RL78 stores** in its 4 KB data flash is the **touch calibration**: eight 16-bit
  corner samples plus a validity tag, and it falls back to default calibration if that tag is
  missing (E1.50 study / service manual).

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| MCU, touch controller, backlight driver parts | IC-9700 Service Manual S-15513XZ-C1 (March 2019), display-unit parts list (PDF page 41) | confirmed |
| LCD part | SM front parts list (PDF page 50) | confirmed |
| Key switch references S1–S25, unit list | SM inside views (PDF page 9) | confirmed |
| MCU nets (matrix, encoders, pots, TOOL0, TW*, FLTXD/FLRXD) | SM display-unit sheet (PDF page 90), VR-B sheet (PDF page 91) | confirmed (nets); roles inferred from names |
| CPU-side nets LTXD/LRXD/FRES/PWRK/STBDV | SM CPU sheet (PDF page 74) | confirmed |
| SCIF4, frame format, register map, scanner, code table, handlers, holds, lost input | icom-emu `machines/ic9700/notes/front-panel.md`; `machines/ic9700/notes/bring-up.md` gate 11 | confirmed (static + emulator) |
| Key legends per bit | `front-panel.md` (keymap sweep, behaviour) | confirmed (emulator) |
| EXIT = register `0x0E` bit 4 (`0x2047a03c + 0x0E`, bit 12, code `0e`) read in the live register file | a real IC-9700 (E1.50), 2 Dec 2026 | confirmed (radio) |
| SCIF4 front link: 38400 baud, `FE reg data FD` frames on change, high framing bytes escaped by `FF`; keys in registers `0x0D`–`0x10`; `0x1C` = MAIN AF, `0x1D` = RF/SQL | a real IC-9700 (E1.50), 2 Dec 2026 (OpenHamShack) | confirmed (radio); the "`FB`–`FF` escaped" range withdrawn 12 Dec 2026 (next row) |
| Normal link escapes only `FD`/`FE`/`FF` (`FF 0D`/`0E`/`0F`); `FB` and `FC` raw | both parsers read, with a bounded probe of all 256 payload values, 12 Dec 2026; knob values up to `0xFC` seen unescaped by the 2 Dec 2026 radio probe | confirmed (static); raw `FC` on the radio inferred (raw log not yet re-examined; direct capture planned) |
| Output register `0x02`: bit 0 the front unit's PTT-port output, bit 1 the MAIN-busy lamp, sharing one register | the front MCU's firmware and the main CPU's SCIF4 frames, read 12 Dec 2026 | confirmed (static); the pin not watched on a radio |
| SCIF4 set-up (SMR `0x00`, BRR `0x33`, FCR `0x06`/`0x30`, SPTR `0x03`, SCR resting `0x78`, `0xf8` while sending); no DMA; one handler for BRI4/ERI4/RXI4, TXI4 for sending | traced execution of E1.50, 12 Dec 2026 | confirmed (static) |
| SCIF4 interrupt IDs BRI4 237, ERI4 238, RXI4 239, TXI4 240, level | Renesas R01UH0403EJ0700 Rev. 7.00, chapter 7 interrupt table | confirmed (manual) |
| SCIF3 set-up once at boot; SCR per phase (0, `0x50`, `0xa0`); FSR `0x0060` per byte; TX by DMA ch15 per frame (CHCFG `0x0020026f`, DMARS7 `0x006d`, count = frame length, DMAINT15 = GIC 56); RX one byte per RXI3 (GIC 235), BRI3/ERI3 never enabled, no RX DMA; per-frame PSR5/PMC5 steps | traced execution of E1.50, 12 Dec 2026 | confirmed (static); the 200 µs ACK bound read from the code |
| Sub-link frames: in-band tuning `FC 02 NN FE` per detent, `FC 01` only at fast spin, `FC 00` only on a band crossing; no fixed pacing; CS2 `+0xe` strobe after the frame; band-change frame layout, 23 cm 9-byte form, SUB relocation inside MAIN's `FC 00`; CS2 `+0x0` sequences around 23 cm; dual-watch frames `FC 07 …`/`FC 0C 00` | traced execution of E1.50, 12 Dec 2026 | confirmed (static); the fast-spin ceiling's crossover inferred to be a model artefact |
| AF knobs reach main-CPU level bytes `0x2041061c` (MAIN) / `0x2041061d` (SUB), 0–255 on the CI-V `14 01` scale; knob byte `0x02`–`0xFC`, ±10 unhold dead-band while held | a real IC-9700 (E1.50), 3 Dec 2026 (OpenHamShack); addresses from E1.50 firmware | confirmed (radio) for the range, (static) for the bytes |
| Split key-up and unkey as `FC 02` frames running through offsets 5 and 6; no `FC 05` | stock E1.50 in the emulator, a split over, 25 Dec 2026 (OpenHamShack project) | confirmed (emulator) |
| SCIF3 sub-CPU link handshake P5_5 request / P0_5 ACK / P5_4 offer / P5_3 send-now; stock polls every 520 ms with `FC 06 20 FE`; reply timer 8N + 50 µs (122 µs for a 9-byte reply); two fault states (request re-raised within ~10–12 µs wedges ACK low ~1/500 cycles; rare ~43 µs ACK then never offers, power-off only) | a real IC-9700 (E1.50), 3 Dec 2026 (OpenHamShack) | confirmed (radio) |
| Hold 125 ticks; that this is Icom's 1 s | IC-9700 session test results, 22 Nov 2026, claim 20 | confirmed (125 ticks); 1 s inferred (tick rate not measured; 0.5 s on the IC-7300) |
| Panel image in the slot, unchanged in 31 releases | `machines/ic9700/notes/firmware-versions-diff.md` §1 | confirmed (decode); attribution inferred |
| Boot-time update over SCIF4 | `bring-up.md` gate 11 | confirmed (static); not run |
| RL78 flash protocol has no read | [../common/links/front-panel.md](../common/links/front-panel.md) (Renesas RL78/G14 User's Manual) | confirmed |
| P5_6 (ball A9) is `FRES`, the front-unit reset; `0x2006b034` releases it via a PSR5 write (`0xFCFE3114` = `0x00400040`, bit 6 high) at helper `0x20100d7c` | IC-9700 SM CPU sheet; E1.50 study (icom-emu) | confirmed (static) |
| Sub reset is `SCRES` on P5_10 (ball B7), 10 kΩ pull-up R173 + diode D171 from IC171 (NJU7704, `RES1` 2.8 V); E1.50 drives P5_10 as an output via PSR5 (`0x04000400`, bit 10, 17× in the image) | IC-9700 SM CPU sheet; E1.50 study (icom-emu) | confirmed (manual) for the nets/parts, (static) for the driven output; the assert/release sequence not yet pinned |
| Touch calibration is eight 16-bit corner samples + a validity tag in the RL78 data flash, default fallback | E1.50 study | confirmed (static) |
| RL78 set-up: HOCO clock, UART0 38400 8N1 LSB-first, ADC cycling ANI0–7 and ANI19, 2 ms TAU0 ch0 tick, touch bit-banged on P0 paced by TAU0 ch3; 4-byte key frame, 5-byte dial frame (register `0x18`) | traced execution of the panel's E1.50 firmware, 11 Dec 2026 | confirmed (static) |
| Sub CPU side: SPI1 slave mode 3 LSB-first, software NSS; 22-byte receive DMA, 9-byte reply (58 first); TIM14 at 6 MHz for the reply timer; request on PB6/EXTI6 (inferred); 48 MHz HSI, 1 wait state; ADC PA0–PA5 by circular DMA; TIM16 2 kHz, TIM17 4 kHz; PB8–PB15 out, PB2 in | traced execution of SUB V2.10 and E1.50, 11 Dec 2026 | confirmed (static); PB6 as the request inferred |
| Emulator front unit, fpctl, waits | `front-panel.md` ("The front unit in QEMU") | confirmed |

Credits: the register map, key table and input behaviour were found by the 9700 Emulator session
(icom-emu, MIT); the frame format was first decoded by jeskko on the IC-7300 (icom-emu, MIT).
Service-manual facts are cited, not copied.
