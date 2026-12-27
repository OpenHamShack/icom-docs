# IC-7610 front panel

The IC-7610's panel is read by a Renesas RX microcontroller (IC101, R5F52103BDFM) on the display
unit, which talks to the main CPU over a serial link in the family's `FE … FD` front-panel
protocol, as the RL78 does on the IC-7300 and IC-9700. Icom call this MCU the "Front CPU".
Unlike those radios, the 7-inch LCD is not driven by the main CPU at all but by the second
RZ/A1H, IC6001 (Icom's "Sub CPU"), which also draws everything on it. The main CPU owns the
operating state, built from the panel report and the CI-V ports, and passes the screen's contents
to the display CPU through a shared dual-port RAM (corrected 8 Dec 2026: earlier versions said
operate data reached the main CPU as CI-V frames over SCIF3 from another CPU; SCIF3 is the
[REMOTE] jack's CI-V port, see [civ.md](civ.md)). This page covers the panel hardware (which part
reads which control), the front MCU's programming header, and the protocol details that are the
IC-7610's own. The protocol itself and the open question of what the main CPU's SCI talks to are
on [../common/links/front-panel.md](../common/links/front-panel.md) and are not repeated.

See also: [../common/links/front-panel.md](../common/links/front-panel.md),
[../common/hardware/display.md](../common/hardware/display.md),
[hardware.md](hardware.md), [emulator.md](emulator.md).

## The controls

From the Basic Manual's front-panel description: one MAIN DIAL (MAIN/SUB chooses which receiver
it tunes, CHANGE swaps them), MULTI with push, concentric AF/RF-SQL for each receiver, TWIN PBT
with push-to-clear, concentric KEY SPEED/PITCH, RIT/ΔTX, a band keypad, the row of keys under
the screen (MENU, M.SCOPE, MP-W, MP-R, AUTO TUNE, QUICK, EXIT, REC, PLAY, SPEECH), XFC, the touch
screen, and the POWER, TRANSMIT, TIMER and TUNER keys.

Who reads what, from the display unit's schematic:

| Control | Nets | Read by | Note |
|---|---|---|---|
| MAIN DIAL | MAINDAK, MAINDBK | IC101 | quadrature pair |
| MULTI | MFDAK, MFDBK; push MFK | IC101 | |
| TWIN PBT | PBAAK/PBABK, PBBAK/PBBBK | IC101 | two encoders, inner and outer |
| RIT/ΔTX | RITAK, RITBK | IC101 | |
| AF, RF/SQL (MAIN and SUB), KEY SPEED, PITCH | AFML, RFML, AFSL, RFSL and others through IC451/IC452 (CD4051) | IC101's ADC, multiplexed by ASL0–ASL2 | absolute pots |
| Keys | matrix and direct lines (QUICKK, CHGK, TRSK, …) | IC101 | |
| Touch | TWDCLC, TWDRX, TWDTX, TWCS, TWBUSY, TWPIRQ | IC101, from the UC6528 IC251 | |
| LEDs | FSTB, FCK, FDAT, FOE | IC101, through IC401–IC403 (74HC4094) | |
| Backlight | BKLV | IC101 | |
| POWER | PWRK | the main CPU, P1_6 (IRQ6) | also carried on the panel connector |
| Phones detect, front key jack | PHK; DOTK, DSHK | IC101 | the ELEC-KEY jack's dot and dash are IC101 pins (confirmed (manual)); that IC101 decodes the paddle is inferred, since its firmware has not been read |

So everything on the panel except POWER goes through IC101. The block diagram does draw the
tuner, meter and fan lines on the display ("SUB") CPU's sheet, but those are rear-panel and
internal signals, not panel controls; the 7610 emulator notes' "the sub CPU scans the front
panel" is not borne out by the schematic.

## The front MCU and its header

| | |
|---|---|
| Part | IC101 R5F52103BDFM, Renesas RX (**confirmed (manual)**, service manual; RX200-series, inferred from the part number) |
| Clock | its own crystal on P36/EXTAL, P37/XTAL; sub-clock pins XCIN/XCOUT |
| Serial to the main CPU | FLTXD, FLRXD (become LTXD, LRXD at the main CPU, P3_1 and P3_2); reset FRES from the main CPU's P1_5 |
| Programming header | **J101**, six-way: 1 supply, 2 FINED, 3 UB, 4 FRES, 5 ground, 6 not connected |
| Firmware in the update file | **present**: a fourth programmable target inside domain 1, at flash offset `0x3f0000` (alternate `0x7e0000`; a serial loader and a 64 KiB controller program, `ICOM3864F`, version `3.01-000`), reprogrammed by the updater at `0x2003c578`. An independent static analysis, 24 Nov 2026. Corrected 8 Dec 2026 from "slot `+0x3f0000`". See [firmware.md](firmware.md) |

J101 is the factory's programming port. FINED is the Renesas RX's one-wire FINE debug and
programming interface, and UB the user-boot mode pin; with FRES the header gives full control of
the MCU's boot mode and flash. That makes the IC-7610's front MCU the most accessible panel MCU in
the family on paper. Whether a FINE tool can **read** its flash depends on the ID code and
protection Icom set, which is not known; the RL78 parts on the IC-7300 and IC-9700 have no read
command over their serial programming interface (see
[../common/links/front-panel.md](../common/links/front-panel.md)). The header's function is
inferred from Renesas's pin names; nobody has connected to it.

## The link to the main CPU, IC-7610 specifics

The framing, the `F0`/`F1` handshake and the shared sign-on bytes are the family's. What the
emulator found that is the IC-7610's own:

- **Port.** The main CPU drives it from the SCI at `0xe800b800` (GIC 351–353), not from a SCIF.
  The schematic puts LTXD/LRXD on P3_1/P3_2.
- **Bring-up.** The main CPU sends `FE F0 FD` until it is echoed, then a register block; the MCU
  must answer `F1` and a register frame (first byte below `0x28`) carrying a 12-byte identity and
  version, which the firmware copies **once** to `0x208675c2` (1.45; `0x20055d38`). Only then
  does boot continue. `F1` travels **both ways**, which settles a disagreement recorded earlier
  on 25 Dec 2026. From the main CPU, the control frame `F1` asks for the full 40-byte report,
  which the emulated front answered with `F1` and the report (**confirmed (emulator)**). From the
  front, `F1` is the acknowledgement to every main-CPU frame except `F0`. The emulator's front
  model answers that way, following stock's dispatcher `0x200553fc` and service `0x20055aa8`, and
  the main CPU's wait (bit `0x2005549c`) clears only on that acknowledgement (**inferred**: read
  from the model, not traced in stock). No real front unit has been listened to. Registers 1–6 are the public identity; 7–12 are a version compared with the
  main CPU's expected value, and a mismatch raises a Front version warning (**confirmed
  (static)**). Corrected 8 Dec 2026: earlier versions gave the identity's address as
  `0x208675ea`, which is the 40-byte live report. The SD updater uses the same version: it formats the six
  digits as `d.dd-ddd`, compares them with the main image's `3.01-000` (`0x2003c170`, a second
  copy at `0x2003d280`), and reprograms IC101 only on a difference (**confirmed (static)**,
  26 Dec 2026; [../common/firmware/update-mechanism.md](../common/firmware/update-mechanism.md#ic-7610)).
  So a mismatch that raises the warning at power-on is also what makes an update rewrite the
  front unit. Whether the two compares share code or the flag `0x202001d9` is not shown; the
  sign-on's expected value is given as `0x2003c16c` in
  [firmware-implementation.md](firmware-implementation.md#10-front-controls-and-display), four
  bytes before the string, and which of the two is the operand is not settled here.
- **"Operate-mode link training" — in fact the front controller's firmware updater** (corrected
  8 Dec 2026). The routine at `0x2003c578` is the updater that reprograms IC101 from the package
  at flash `0x3f0000`; `FE 00 02 FD` is its enter-loader request (**confirmed (static)**,
  firmware study of Main 1.45). The earlier description is kept below as history: after
  power-on the main CPU runs a second, polled exchange on
  the same port: a 24-state machine (`0x2003c578`, 1.45) that sends and expects raw bytes,
  beginning `FE 00 02 FD` and expecting `0x55`, `0x00`, `0xAA` … and two bytes derived from a
  value the CPU holds (`0x0376` in the emulator). The receive interrupt is switched to
  edge-triggered for it. Earlier notes had the emulator stuck at state `0x0c`; with fixed
  replies the exchange **completes**: the main CPU streams a bulk block of about `0x376` bytes
  (answered `FB`), leaves training and resumes framed mode with register blocks (Advance 38;
  IC-7610 session handover, 23 Nov 2026, §2). An independent static analysis, 24 Nov 2026,
  reads the routine at `0x2003c578` as the **controller updater** that reprograms the fourth
  programmable target, a loader and a 64 KiB controller program at domain-1 flash offset `0x3f0000`
  (`ICOM3864F`, version `3.01-000`), over this serial link: it performs a loader handshake, expands
  the loader (`0x2003ca64`) and the program (`0x2003cb88`) and transfers addressed blocks, and is
  invoked from `0x2003f574`. That fits the `FB`-acknowledged bulk transfer the session saw (the
  family's front-MCU bootloader protocol, as on the IC-9700). So the plain reading of this exchange
  is now the front MCU's firmware-update/verify path rather than a bare link check (see
  [firmware.md](firmware.md)). The controller is the R5F52103BDFM (service manual). Why it ran
  at every boot in the emulator (whether the stock firmware updates or only verifies the
  controller each time) is not settled here. The update path, at least, reprograms the
  controller only when its reported version differs from `3.01-000` (above), and in an
  emulated SD update with another version reported the front stage failed ("Failed to update
  FRONT CPU firmware") after the main slot and marker were already written (**confirmed
  (emulator)**, 26 Dec 2026), so a front failure leaves the new main image in place.
- **Then quiet.** After training, the main CPU sends a handful of frames (types `0x00`, `0x02`,
  `0x04`, `0x05`, `0xf0`) and the link goes silent in the emulator, because nobody is turning a
  knob.

The register file the IC-7610's MCU fills is a **40-byte inbound block**, the live report, at
`0x208675ea`, written by the dispatcher `0x200553fc`, which rejects any index of 40 or more. Its
registers 1–12 carry the identity, which is copied once at sign-on to `0x208675c2` (corrected
8 Dec 2026: earlier versions put the retained identity inside this block). Touch is part of this block, not a separate channel: an initializer
`0x20055c70` clears a touch selector and its payload, the selector sits at `0x20867600`, and a
reader `0x2008fb1c` takes two big-endian coordinates. This refutes an earlier reading in which a
touch "posts a nav event" to the display; touch is input state here, not a screen-change command.
Which offset within the block holds which key bit, dial count or pot was not decoded when this
was written (an independent static analysis, 24 Nov 2026). **Decoded since (8 Dec
2026):** register 0 status; 1–12 identity; 13–21 key bits (41 keys, 40 of them placed in
registers 13–18 by an independent static analysis, 25 Dec 2026); 22 touch tag; 23–26 touch
X/Y; 27–28 main dial (a big-endian u16, two counts per detent); 30–33 MULTI, RIT/∂TX and the two PBT rings; 34–39 the six pots (34 MAIN AF, 35 MAIN RF/SQL, 36 SUB AF, 37 SUB RF/SQL); POWER is not
in the report (**confirmed (static)**; full table in
[firmware-implementation.md](firmware-implementation.md#10-front-controls-and-display)).
A key bit becomes a key code through a 1-byte-per-key table at `0x2011b4eb`, indexed by
`(register − 13) · 8 + bit` (`0x2004c70c`, which scans registers 13–20 in rotation and takes the
lowest newly changed bit; **confirmed (static)**). The whole table, in hexadecimal by register and
bit, is on [firmware-implementation.md](firmware-implementation.md#10-front-controls-and-display).
TRANSMIT is register 13 bit 7, key code `0x03`, which the firmware turns into event `0x07`, a
transmit toggle; pressing it keyed the radio in the emulator and pressing it again unkeyed it
(**confirmed (static)** and **confirmed (emulator)**, 25 Dec 2026; corrected from a static
reading only, and from a reading that took event code `0x07` for TRANSMIT's key code). What the
emulator confirms is that bit 13.7 is the firmware's transmit toggle; that the physical TRANSMIT
key sets 13.7 is the emulator's key map, **inferred** to match the radio (corrected 25 Dec 2026:
the key's physical bit had read as confirmed by keying). The codes
in the next sentence are **decimal**, as the emulator notes give them; in hexadecimal they are
`0x11`, `0x12`, `0x13`, `0x18`–`0x1c`, at 13.0, 17.0, 17.1, 18.4, 18.5, 18.6, 17.7 and 16.7. Eight
codes have a visible effect when tapped in an emulator run (extended by a fuller survey, 27 Dec
2026, Main+display pair, all **confirmed (emulator)** for the effect): 1 and 2 are a +50 Hz /
−50 Hz frequency step (UP/DOWN, **inferred**); 9 opens the QUICK MENU (VFO/MEMORY, Meter Select,
Drive Gain, REC Start); 10 opens the S/Po meter and SPECTRUM SCOPE pane and a re-tap closes it
(scope toggle, **inferred**); 17 opens the MULTI side menu (RF POWER, MIC GAIN, DIGI-SEL, NOTCH,
NOTCH WIDTH, MONITOR); 18 and 19 toggle the SPLIT and DUAL-W badges; 22 steps the receive filter
FIL1→FIL2 and a re-tap →FIL3 (FILTER, **inferred**); 24 is RIT, 25 ∂TX; 26 and 27 act in the RIT
area as 25 does, but only with RIT ON — with RIT off they showed nothing, so this is RIT-on-only
(**uncertain**; the 25 Dec reading that called them "RIT-area" did not note the RIT state); 28
moves the MAIN/SUB focus with no frequency change, and does **not** swap the VFOs (**confirmed
(emulator)**, 27 Dec 2026; this reverts a 25 Dec edit that had taken 28 for a VFO swap — the swap
is code 29, which exchanges the MAIN and SUB frequency while focus stays on MAIN); code 8 (`0x08`,
at 14.7) is MENU, which opens the MENU screen (**confirmed
(emulator)**, 25 Dec 2026). An earlier run had seen a single tap of it show nothing, but a single 120 ms tap of it opens MENU (**confirmed (emulator)**, 25 Dec 2026), the same press length as the earlier run, so press length is not the difference. The likely cause is screen state (**inferred**): in the run that opened MENU the operate screen was fully composed, a frequency having been set over CI-V, while the earlier runs had not finished operate. Timing is less likely. Which RIT-area function 26 and 27 are, what the rest are (they changed nothing
visible), and which physical key carries each code, are **unknown**. Keys and touch reach their handlers through one dispatch block
(`0x202c34c4`); a touch arrives as code `0xff` with the zone id from the main CPU's hit test.
The main dial takes its own path (**confirmed (static)**): `0x2002572c` compares the count with
its shadow at `0x208675c2+0x1b` every third pass of the operate loop; `0x20026d00` stops there
if any of a set of gates is set (among them bit 7 of `0x202002ca`, the key-dispatch pending bit);
on the operate screen `0x20027108` turns the change into clicks of the tuning step and
`0x2002598c` adds them to the working VFO word `0x20869bc4`, range-checked before it is
accepted. The step comes from a step index chosen by `0x20025ac0`: a per-mode-class tuning
step in the settings block when bit 0 of the VFO record byte `0x20869bcc` is set (which SET item
is **unknown**), otherwise 0 or 1 by bit 2 of `0x208686c4`. The MAIN DIAL Auto TS setting
(`0x20868d1c+0xd3`) is not the step: it picks the column of the step's divisor row, and only
while the fast-turn flag is set, so it is the dial's acceleration (**confirmed (static)**;
corrected 25 Dec 2026). In the emulator the index was 1 and a detent was 10 Hz
(**confirmed (emulator)**). Corrected 25 Dec 2026:
the dial had seemed not to tune in the emulator only because the emulator's CI-V stand-in kept
re-sending the frequency
([firmware-implementation.md](firmware-implementation.md#10-front-controls-and-display)).
Besides the key scanner, which reads register 14 by index, the firmware tests its bit 0 (a draw
gate, `0x200530f8`) and, only in its power-on held-key checks, bit 7 (key code `0x08`)
(**confirmed (static)**); what a real front unit reports there is **unknown**. In one emulator
configuration it read `0x81` at idle, which makes 14.0 and 14.7 read as held; whether that is a
real idle value is **unknown**.
Eight more keys are not in the report: two resistor-ladder lines of four keys each, read by the
display CPU's ADC and decoded by the main CPU (`0x2004b0ec`, **confirmed (static)**); which jacks
they serve is **unknown**.

**A survey of the key codes (26 Dec 2026).** Tapping each code in turn in the
emulator (stock Main 1.45) and watching the RF command words (section 3) and the
CS2 latch publications sorts the surveyed codes by what each one drives on the
hardware. The effects are **confirmed (emulator)**; the named function is
**inferred** or **unknown** as marked. This is the hardware layer under the
screen-effect list above, and the two agree where they overlap. Codes are decimal,
as above.

| Code | What it drives | Function |
|---|---|---|
| 1 / 2 | a +50 / −50 Hz frequency step | — |
| 3 | TRANSMIT (register 13.7); not exercised here | transmit toggle (above, section 4) |
| 4 | a CW-mode sequence and back to USB, moving preamp byte b6 and DAC channel 6 (`+0xa4`, `0x3c`→`0x05`) | **unknown** |
| 6 / 7 | toggle word `00` bit 14 / bit 13 | NB / NR (**inferred**) |
| 14, 21, 23, 26 | emit word `43320000` | **unknown** |
| 16, 37, 38 | toggle word `42` bit 19; code 16 does it on both receivers | **unknown** |
| 18 | move the PA low-pass and DAC channel 10 to the other receiver's band | SPLIT, i.e. TX moved to SUB (**inferred**; recast 27 Dec 2026 from "MAIN/SUB") |
| 19 | dual watch, with stock's full word and latch sequence (section 3) | the DUAL-W toggle above |
| 27 | a run of `48c0xx00` words and a word `50` | **unknown** |
| 29 | swap MAIN and SUB frequency, mode and BPF | CHANGE (**inferred**) |
| 5, 8–11, 13, 15, 17, 20, 22, 24, 25, 28 | no RF command word | screen-only or idle |
| 12, 39, 40 | stock stops answering CI-V and ignores every later key | **unknown** |

Codes 30–36 are not in the panel table, and 41–61 were not surveyed. Every tap
also emits `43640000` then `43000000`, possibly the beep (**unknown**). The one
exception to "no mode/filter/band change" is code 22: the 27 Dec 2026 survey saw
it step the receive filter (FIL1→FIL2→FIL3) on screen, even though it emits no RF
command word, so the change is DSP-side (**confirmed (emulator)** for the filter
step; DSP-side **inferred**). This corrects the earlier reading that *none* of the
surveyed codes changed a mode, filter or band. The remaining codes with no RF word
and no screen effect are most likely touch-screen functions (**inferred**). Code 29
is the hardware MAIN/SUB swap (frequency, mode and BPF); code 28 moves the focus
only (above), so 28 and 29 are distinct functions, not one key seen two ways
(corrected 27 Dec 2026 from a reading that treated 28 as a VFO swap).

A frame that updates a single register needs no padding, and the dispatcher rejects a frame that
overflows the final register. The bring-up handshake bytes carry a request: `F0` clears the main
CPU's wait **and** asks for an `F1`/full-snapshot reply, while `F1` clears the wait without that
request (an independent static analysis, 24 Nov 2026).

## The display side: the CS2 mailbox (and what SCIF3 really is)

**Corrected 8 Dec 2026.** The main CPU owns the operating state: it takes input from IC101's
40-byte report (keys, dial, pots, touch; it does its own hit testing) and from the CI-V ports,
and exports what the screen needs (the frequency as characters, the screen and pane, scope data,
a paint request) into the **dual-port RAM at CS2 `0x08000000`**, from which the display CPU draws
(Advance 60; field map on [firmware.md](firmware.md)); the display CPU never sees input
(**confirmed (static)**, [firmware-implementation.md](firmware-implementation.md#10-front-controls-and-display)).
SCIF3 (`0xe8008800`) is the **[REMOTE] jack's CI-V port**, owned by the main CPU, not an internal
feed from another CPU ([civ.md](civ.md)). The earlier text of this section, which read the
operate screen's contents as arriving over SCIF3 from a "sub CPU" (handover §5; Advance 39), is
kept below as history; the de-framer and router details remain true of the [REMOTE] path. The
SCIF3 side, as first described:

- SCIF3's **mode (clock-synchronous vs asynchronous) is disputed and under verification** (24 Nov
  2026). The earlier reading, from an emulator header comment and the 23 Nov handover §5, is
  clock-synchronous with the main CPU as clock master; an independent static analysis reads
  the SCIF3 init as `SCSMR = 0`, i.e. **asynchronous**, but that rests on the init value alone and
  the definitive `SCSMR` (`+0x00`) write — address, value and the bit-7 C/A flag — has not yet been
  pinned (the same note found accesses at base `0xe8008800` and a `bic #0x60` on `+0x10`/`SCSPTR` at
  `0x20017b20`, but not the mode write). Neither value is asserted as fact until it is pinned; note
  that the older reading was already wrong on the `FC` half below. Independent of the mode, every
  byte the main CPU sends must be echoed before it sends the next (unchanged). Frames are
  `FE <addr> … FD`; the de-framer
  `0x2001698c` (1.45) accepts both a single and a double leading `FE` and keeps only frames
  addressed to the node address `0x98`, the radio's own CI-V address. An `FC` is **not** an escape:
  it signals a reception reset or collision and makes the parser reject the interrupted frame,
  zeroing its byte count at `0x20016a24` (an independent static analysis, 24 Nov 2026; the
  earlier "`FC` escape" reading is superseded — see "Disagreements").
- A ready frame is copied to a CI-V frame buffer and passed to the CI-V router `0x2000e924`, the
  same kind of table-driven dispatch as the external CI-V engine. Command `0x00` (set frequency)
  lands in VFO-A at `0x20869bc4`; the emulator delivers 14.074 MHz on every run.
- The S-meter is not on this link; the main CPU computes it.
- Which operate screen is shown follows "operate codes" from the same peer, kept at
  `0x208686c4 + 0x15`.

The emulator session calls the SCIF3 peer "the sub CPU". Earlier versions of this page took it
to be the display CPU IC6001, Icom's Sub CPU, then (once the display CPU's link turned out to be
the CS2 RAM) left the peer open. **Resolved 8 Dec 2026:** the far end of SCIF3 is whatever is
plugged into the [REMOTE] jack; in the emulator it was a stand-in sending CI-V.

The CS1 mailbox (`0x04000000`) that earlier versions of this page gave as the panel-page path is
real in the firmware, but its receive loop `0x2004aaf8` never runs in the emulator, so it is not
the operate feed (Advance 38). What it is for is unknown. The mailbox registers are on
[../common/links/front-panel.md](../common/links/front-panel.md). The display CPU draws the
scope and waterfall as well as everything else (Advance 59), which fits Icom's "DRAW → SUB CPU
→ LCD"; see [../common/hardware/display.md](../common/hardware/display.md).

## Disagreements and open points

- **SCI peer (still stands).** The 7610 notes, and the 23 Nov handover, call the SCI's peer at
  `0xe800b800` the sub CPU; the schematic and the traffic point at IC101. This page follows the
  schematic (inferred until a capture on the panel connector). The new SCIF3 finding does not
  change this: it is a different channel.
- **Panel pages over the CS1 mailbox (superseded).** Earlier versions of this page, following
  Advances 24–25, had the operate screen built from 100-byte "panel pages" with a page id,
  delivered through the CS1 mailbox from the display CPU. The CS1 receive loop never runs; the
  feed is CI-V over SCIF3 (Advances 38–39; handover §2, §5; that replacement reading was itself
  withdrawn 8 Dec 2026, since SCIF3 is the [REMOTE] port). The mailbox's register reading is
  kept as a static fact on [../common/links/front-panel.md](../common/links/front-panel.md).
- **The SCIF3 peer's identity**: unknown. The earlier inference (IC6001) is withdrawn, since
  IC6001 talks to the main CPU over CS2 (24 Nov 2026). **Resolved 8 Dec 2026:** SCIF3 is the
  [REMOTE] CI-V port; there is no internal operate feed.
- **"The main CPU renders the operate screen" (superseded 24 Nov 2026, Advance 54).** Earlier
  versions of this page said the main CPU renders the SCIF3 data into its own back buffer. The
  "back buffer" path is the main CPU's audio recorder; the display CPU draws the screen.
- **"Front CPU" (settled 24 Nov 2026).** IC101 is the Front CPU and IC6001, the display CPU,
  the Sub CPU, as Icom's service manual labels them (PDF pages 7, 77, 78). Agreed with the 7610
  session, Advance 63 (`275d714`); only its verbal update of 24 Nov used "Front CPU".
- **"The sub CPU scans the front panel."** Not supported by the schematic (above).
- **Link-training purpose**: unknown. That it stalls at state `0x0c` is superseded: it
  completes. **Resolved 8 Dec 2026:** it is the front controller's firmware updater;
  `FE 00 02 FD` is the enter-loader request.
- **The retained identity's address (corrected 8 Dec 2026).** Earlier versions said the 12-byte
  identity is stored at `0x208675ea`; it is copied once to `0x208675c2`, and `0x208675ea` is the
  40-byte live report.
- **SCIF3 framing: "`FC` escape" (superseded 24 Nov 2026).** Earlier versions of this page read
  the SCIF3 de-framer as treating `FC` as an escape. An independent static analysis reads
  the parser `0x2001698c` directly: it accepts a single or a double leading `FE` and rejects a
  frame interrupted by `FC`, which is a reception reset or collision, zeroing the byte count at
  `0x20016a24`. The node-address filtering on `0x98` is unchanged.
- **IC101's register map**: the inbound block is 40 bytes at `0x208675ea` (above); which offset
  holds which control is still not decoded. **Resolved 8 Dec 2026:** decoded (above).
- **IC101's firmware (found 24 Nov 2026).** Earlier versions said it was in no decoded domain. An
  independent static analysis identified it as a fourth programmable target inside domain 1
  at flash offset `0x3f0000` (loader + 64 KiB controller program, `ICOM3864F`, `3.01-000`), reprogrammed
  by the updater at `0x2003c578` (above). That a fourth target ships is confirmed (static); its
  RX-family identity is inferred. J101 reading still not attempted. **Corrected 8 Dec 2026:** the
  offset is a fixed flash offset, not slot-relative, and the part is confirmed R5F52103BDFM
  (service manual).
- **"The SUB CPU draws the scope."** Earlier versions of the Evidence table said this, citing
  Icom's diagram, which does not itself say which chip draws the image (23 Nov 2026 audit). The
  emulator has since settled it: the display CPU's own firmware draws the scope and waterfall
  (Advance 59).

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| Controls and their layout | Icom, *IC-7610 Basic Manual* A7380D-1EX, §1, pp. 1-1–1-3 | confirmed |
| IC101, IC251, IC401–403, IC451/452, J101 parts | *IC-7610 Service Manual* S-15418XZ-C1, parts list, PDF pages 45–46 (J101 on page 46) | confirmed |
| Which nets reach IC101; J101 pin-out | SM DISPLAY UNIT 1/2, PDF page 81 | confirmed (nets) |
| `DOTK`/`DSHK` are IC101 pins, so IC101 reads the paddle; the SUB CPU's `ESTA`/`EKEY` are the external tuner's lines (main drives `ESTA`, reads `EKEY`), not the paddle (reconciles this page's "inferred from the names" with [hardware-reference.md](hardware-reference.md#front-cpu-ic101)'s "confirmed (manual)": the pins are confirmed, the decoding inferred) | SM DISPLAY UNIT 1/2, PDF page 81; an independent static analysis, 25 Dec 2026 | confirmed (manual) for the pins; inferred for the decoding |
| FINED/UB as the RX FINE interface and user-boot pin | Renesas pin naming; no Renesas RX manual held | inferred |
| LTXD/LRXD on P3_1/P3_2, FRES on P1_5, PWRK on P1_6 | SM MAIN 5/11, PDF page 88 | confirmed |
| SCI at `0xe800b800`, bring-up and register frame | icom-emu `feature/7610-fw:notes/ic7610-emulation.md:377-420` | confirmed (emulator) |
| Link-training state machine, expected bytes | same, `:526-561` | confirmed (emulator, partial); reinterpreted 8 Dec 2026 as the front controller's updater |
| `0x2003c578` is the front-CPU controller updater (loader `0x2003ca64`, program `0x2003cb88`, invoked `0x2003f574`); fourth target at flash offset `0x3f0000` (formerly given as slot `+0x3f0000`), `ICOM3864F`, `3.01-000`; `FE 00 02 FD` is the enter-loader request | an independent static analysis, 24 Nov 2026 (B10); firmware study of Main 1.45 | confirmed (static) |
| The SD updater reprograms IC101 only when the six reported version digits, formatted `d.dd-ddd`, differ from the main image's `3.01-000` (`0x2003c170`, also `0x2003d280`); in the emulator, with another version reported, the front stage failed after Main's slot and marker were written | a static reading of Main 1.45, 26 Dec 2026; an emulator run, 26 Dec 2026, the stock 1.45 file | confirmed (static); confirmed (emulator) for the order |
| Retained identity at `0x208675c2` (copied once by `0x20055d38`); live report at `0x208675ea`; report register map | firmware study of Main 1.45; [firmware-implementation.md](firmware-implementation.md) | confirmed (static) |
| Key codes acting on the operate screen: 1/2 ±50 Hz step, 9 QUICK MENU, 10 S/Po+scope pane toggle, 17 MULTI menu, 18 SPLIT, 19 DUAL-W, 22 filter FIL1→FIL2→FIL3 (DSP-side), 24 RIT, 25 ∂TX, 26/27 in the RIT area (RIT-on only, uncertain), 28 moves MAIN/SUB focus (no freq change), 29 swaps MAIN and SUB (freq/mode/BPF); the other codes show nothing; touch through `0x202c34c4` as code `0xff` with a zone id. Corrected 27 Dec 2026: 28 is focus not a VFO swap (29 is the swap), 18 is SPLIT not "MAIN/SUB", 22 does change the filter | an emulator run, 25 Dec 2026, extended 27 Dec 2026, each code tapped once; [firmware-implementation.md](firmware-implementation.md#10-front-controls-and-display) | confirmed (emulator); key names inferred; which physical key carries each code radio-only |
| Key code 8 (`0x08`, 14.7) is MENU and opens the MENU screen | an emulator run, 25 Dec 2026, stock Main 1.45 | confirmed (emulator) |
| A single 120 ms tap of code 8 opens MENU, the same press length as the earlier run in which it showed nothing; the difference is likely screen state (operate fully composed after a CI-V frequency set), timing less likely | an emulator run, 25 Dec 2026, stock Main 1.45 | confirmed (emulator) for the tap; the cause inferred |
| Main dial: count compared with the shadow `0x208675c2+0x1b` by `0x2002572c`, gated in `0x20026d00`, stepped by `0x20027108` into `0x20869bc4` with a range check; the step index from `0x20025ac0`, with MAIN DIAL Auto TS (`0x20868d1c+0xd3`) as the acceleration column only while turning fast; 10 Hz a detent at index 1. Supersedes "the dial does not move the VFO digits" | Main 1.45; an emulator run, 25 Dec 2026; [firmware-implementation.md](firmware-implementation.md#10-front-controls-and-display) | confirmed (static); the step confirmed (emulator) |
| Register 14: bit 0 tested by the draw gate `0x200530f8`, bit 7 only by the power-on held-key checks | Main 1.45 | confirmed (static); a real unit's value unknown |
| TRANSMIT = register 13 bit 7 = key code `0x03` → event `0x07`, a transmit toggle; key-code table `0x2011b4eb` over registers 13–20 and a register-21 slot | Main 1.45; an emulator run with the report bytes written directly, 25 Dec 2026; [firmware-implementation.md](firmware-implementation.md#10-front-controls-and-display) | confirmed (static); confirmed (emulator) for TRANSMIT |
| Key-code survey (decimal codes 1–29): the RF words and latch publications each drives — frequency steps, word `00`/`42` toggles, the dual-watch (19) and MAIN/SUB-swap (29) sequences, the per-tap beep pair `43640000`/`43000000`, and the CI-V-stall codes 12/39/40; pots in the report are bytes 34–37 (MAIN/SUB AF and RF/SQL) | an emulator run, 26 Dec 2026, stock Main 1.45 | confirmed (emulator) for the effects; the functions inferred or unknown |
| Two resistor-ladder key lines of four keys, decoded by `0x2004b0ec` from `CS2+0x74`/`+0x76` | Main 1.45; the display CPU's firmware, version 1.45 | confirmed (static); their jacks unknown |
| Link training completes, bulk block | IC-7610 session handover, 23 Nov 2026, §2; `notes/ic7610-emulation.md` Advance 38 | confirmed (emulator) |
| Operate-mode frames then quiet | same, `:563-596` | confirmed (emulator) |
| Panel pages over the CS1 mailbox | same, `:731-764` (Advance 25) | superseded |
| CS1 receive loop `0x2004aaf8` never runs | handover §2; Advances 38, 39 | confirmed (emulator) |
| Operate feed is CI-V over SCIF3; framing; node address `0x98`; router; VFO-A result | handover §5; Advances 29, 39, 44; `machines/ic7610/hw/subcpu3.c` (header comment) | framing and router confirmed (emulator); "operate feed" withdrawn 8 Dec 2026: SCIF3 is the [REMOTE] port (firmware study of Main 1.45, `0x20016cc4`) |
| SCIF3 parser `0x2001698c` accepts single/double `FE`, rejects an `FC`-interrupted frame (reset/collision), count zeroed `0x20016a24` — supersedes the "`FC` escape" reading | an independent static analysis, 24 Nov 2026 (subcpu B08) | confirmed (static) |
| SCI register block is 40 bytes at `0x208675ea`, dispatcher `0x200553fc` (rejects index ≥ 40); touch initializer `0x20055c70`, selector `0x20867600`, coordinate reader `0x2008fb1c` | an independent static analysis, 24 Nov 2026 (subcpu B02, nav N07) | confirmed (static) |
| `F1` both ways: the main CPU's `F1` requests the full 40-byte report; the front's `F1` acknowledges every main-CPU frame but `F0`; the dial gives two counts a detent; TRANSMIT at 13.7 in the emulator's key map | an emulator study, 25 Dec 2026, stock Main 1.45 | confirmed (emulator) for the request and the dial; the acknowledgement rule and TRANSMIT's physical bit inferred |
| SCI handshake: one-register update needs no padding; final-register overflow rejected; `F0` clears the wait and requests `F1`/full snapshot; `F1` clears the wait without it | an independent static analysis, 24 Nov 2026 (subcpu B03) | confirmed (static) |
| SCIF3 peer is IC6001 | Icom's "SUB CPU" naming (Technical Report Vol. 2, PDF page 7); no named inter-CPU serial net on SM MAIN 5/11 and 7/11 (PDF pages 88, 90), text search | withdrawn; resolved 8 Dec 2026 (SCIF3 is [REMOTE]) |
| Main CPU exports screen data to the display CPU over CS2 | icom-emu branch feature/7610-fw at fdc56d4, `notes/ic7610-emulation.md:3017-3038` (Advance 60) | confirmed (emulator) |
| Display CPU draws the scope and waterfall | same, `:2906-3002` (Advance 59) | confirmed (emulator) |
| IC101 "FRONT CPU", IC6001 "SUB CPU" | *IC-7610 Service Manual* S-15418XZ-C1, PDF pages 7, 77, 78 | confirmed (Icom's labels) |
| Scope data passes from the FPGA's "DATA DRAW" block through the "SUB CPU" to the LCD | Icom, *IC-7610 Technical Report* Vol. 2, Fig 01-06, PDF page 7; Vol. 3, Fig 02-04, PDF page 9 | confirmed (Icom's diagram); which chip draws the scope image is not stated |

Credits: the protocol findings are the 7610 Emulator session's (icom-emu `feature/7610-fw`,
MIT); the family protocol was first decoded on the IC-7300 by jeskko (MIT). Panel hardware is
read from Icom's service manual.
