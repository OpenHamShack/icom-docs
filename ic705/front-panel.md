# IC-705 front panel: keys, encoders, touch and the sub-CPU link

The IC-705 has no front-panel microcontroller. On the IC-7300, IC-9700 and IC-7610 a small MCU
scans the keys, counts the dial and reads the touch screen, then reports to the main CPU over a
serial link. On the IC-705 that job is split three ways: the **main CPU** counts the MAIN DIAL
with a timer, decodes the three smaller encoders from GPIO pins and bit-bangs the touch
controller itself; the **STM32 sub CPU** reports the sixteen front keys (with voltages and the ALC)
in a 54-byte status block; and some key inputs arrive on the CPU's **ADC** — the [KEY] jack's CW
dot/dash contacts and the microphone's key ladder. There is
therefore no panel firmware to update and no panel protocol of the family's `FE … FD` kind.

The comparison with the other radios, the sub-CPU link's framing and the IC-9700's version of it
are on [../common/links/front-panel.md](../common/links/front-panel.md); the display and touch
hardware on [../common/hardware/display.md](../common/hardware/display.md). This page adds the
IC-705's key map, the encoder decoders, the touch and power-key timing, and the report layout.

## The panel hardware

| Unit | Board | What is on it | Source |
|---|---|---|---|
| DISPLAY | B-9127E / B-9127F | LCD DS1 (M9-2367TXW-1, 4.3-inch 480×272), touch controller IC41 (UC6528), backlight driver (TPS61160), the GPS module | SM pages 16, 19–22, 38 |
| FRONT | — | front-panel parts and wiring to the DIAL units; EP1 (a sensor) and EP2 (GNBA-960A), roles unknown | SM pages 16, 39 |
| DIAL-A | B-9152A | **PBT** knob; rotary encoder RE1107CM1-V03-5391 | SM pages 16, 23, 45 |
| DIAL-B | B-9152A | **AF/RF-SQL** knob; rotary encoder RE1107CM1-V03-5391 | SM pages 16, 23, 45 |
| DIAL-C | B-9154B | **MULTI** knob; rotary encoder RE1107CM1-V03-4673 | SM pages 16, 23, 45 |
| MAIN DIAL | EX-3956 (FRONT) | powered quadrature encoder, four wires (5V, MAINDAK, MAINDBK, GND) | SM page 16, section 9 wiring diagram (PDF page 37) |
| MAIN (CPU sheet) | B-8984x | encoder, touch and key lines into IC701; sub CPU IC901 | SM pages 45, 46 |

SM is Icom, *IC-705 Service Manual Addendum*, S-15707XZ-C1 (May 2021), by PDF page. Which DIAL
unit carries which knob is read from the CPU sheet (MAIN 6/8, PDF page 45): the three encoders
reach port 8 as **DIAL-A → P8_0/P8_1 (PBT)**, **DIAL-B → P8_8/P8_9 (AF/RF-SQL)** and **DIAL-C →
P8_10/P8_11 (MULTI)**, matched against the port-8 decoders in the Encoders table below. The MAIN
DIAL is the **EX-3956** unit on the FRONT (section 9 wiring diagram, PDF page 37): a powered
quadrature encoder whose MAINDAK/MAINDBK phases reach the CPU on P10_0/P10_1 and are counted by
MTU2 ch1 (below). The addendum does not name the knobs on the DIAL sheet itself; the mapping is
the schematic's.

## Keys

Sixteen keys come in the sub CPU's report, bytes 51 and 52 (`0x33`, `0x34`), one bit each, set
while held. The map is read from the firmware's front-check table (`0x202da0a6`) and key-code
table (`0x202e2a66`); M.SCOPE, MENU and EXIT have been pressed in the emulator and do what the
manual says.

| Bit | Byte 51 (`0x33`) | Byte 52 (`0x34`) |
|---|---|---|
| 0 | PBT push | **M.SCOPE** |
| 1 | MULTI push | QUICK |
| 2 | RIT/ΔTX | EXIT |
| 3 | MENU | SPEECH/LOCK |
| 4 | AF/RF-SQL push | AUTO TUNE |
| 5 | CALL/DR | SCAN |
| 6 | VOX/BK-IN | MPAD |
| 7 | FUNCTION | XFC |

Behaviours worth knowing, from the manual and confirmed in the emulator:

- **M.SCOPE**: a short press opens the mini scope; a hold of about a second opens the full
  Spectrum Scope screen with its soft keys (BM pp. 2-1, 5-3).
- **The home screen has no permanent soft-key row**: MENU and FUNCTION open touch grids
  (BM pp. 2-4–2-7). Most operation is by touch.
- **RIT/ΔTX + XFC + POWER** is the All Reset of last resort (BM p. 10-2); from 1.27 holding the
  two while connecting DC does the same.
- **Key holds are timed in the firmware's own ticks**: a 200 ms press was too short for its key
  scanner in the emulator; 500 ms works. Front ends drive holds in guest time for that reason.

**The analogue key inputs.** Three ADC channels (E, F, G; AN4–AN6) carry key information, idling
near full scale (`0x3c0`); left at mid-scale they read as held keys and the radio tuned itself
downwards about nine steps a second. AN4 (ADC E) and AN5 (ADC F) are the [KEY] jack's **DOT (tip)**
and **DASH (ring)** CW-key contacts, decoded by `0x2008de40` (≤ 372 grounded, ≥ 920 released); KEY
TYPE (Straight 0 / Bug 1 / Paddle 2) is at `0x2005fc30`. AN6 (ADC G) is a separate resistor-ladder,
the HM-243 speaker-microphone's key ladder, decoded at `0x2008dc10`. This corrects an earlier
reading that called all three "resistor-ladder key lines" (an independent static analysis,
24 Nov 2026, icom-emu, adjudicated against the IC-705 service manual
by the 705 Emulator session; see [hardware.md](hardware.md)).

**POWER** is not in the report: it is PWRK on P8_7, active low, read directly. The tick code adds
10 to a hold counter each call; the key must first be seen released (arming), then a release
before the counter reaches 50 is a short press, which toggles the display off and on, and a hold
past 50 is a long press, which shows "POWER OFF…" and switches off. Switched off, the CPU is
still powered and waits in deep standby, and a press of the key wakes it; see
[hardware.md](hardware.md).

**PTT and tuner keying**: P5_5 MICPTT (active high, debounced 35 counts to press and 20 to
release) and P5_6 BTPTT for a Bluetooth headset. P4_13 EKEY and P1_6 TCON are **not** the CW key:
they serve the [TUNER] jack (the AH-705), and `0x2010b3dc` runs an external-tuner keying sequence
from them (see [hardware.md](hardware.md)). The CW key itself is on the analogue inputs AN4/AN5,
above.

## Encoders

| Knob | Pins / timer | Decoder | Counting | Effect at the main screen |
|---|---|---|---|---|
| MAIN DIAL (EX-3956) | MTU2 ch1, phase-counting mode (P10_0/P10_1, MAINDAK/MAINDBK) | hardware | 10 Hz steps at the default setting; one MTU2 count is one 10 Hz step (Open705's emulator, below) | tunes |
| PBT (DIAL-A) | P8_0 (A), P8_1 (B) | `0x2008e200` | one count per two edges; the pin that moves first sets the direction, A first is up; two pins changing between samples lose the count | 25 Hz of passband shift a count |
| AF/RF-SQL (DIAL-B) | P8_8, P8_9 | `0x2008e200` | as PBT | AF gain, with its pop-up |
| MULTI (DIAL-C) | P8_10, P8_11, active low | `0x2008e13c` | one count per full cycle: latches which pin fell first, waits for both low, counts when that pin rises; counts only from rest with both high | kHz steps with no menu open |

All six encoder pins are pulled up and idle high; with them low MULTI never moves. Port 8 is read
from PPR8 by `0x2008e2f0` from the RTOS tick interrupt (MTU2 ch4), every other tick, and the
counts land in `0x2038046c`–`0x2038046e`. The ISR adds 8000 to TGRA4 each interrupt (0.25 ms at
32 MHz with no prescale) and samples the pins on every other one, so the **sampler period is
0.5 ms** (an independent static analysis, 24 Nov 2026, icom-emu; correcting an earlier 2 ms estimate).

## Touch

The main CPU bit-bangs a TSC2046-compatible controller (the UC6528, IC41 on the DISPLAY unit):
DCLK P3_4, DIN P3_5, DOUT P3_6, CS P3_10, BUSY P3_11, PENIRQ P3_12 (nets TW*).

- The firmware polls PENIRQ (open-drain, idle high) and then reads X with command `0xD0`
  (channel 5) and Y with `0x90` (channel 1), 12 bits each.
- The position is kept at `0x20380460` as u16 x, y; 9999 means not touched.
- With no calibration stored, a built-in fallback maps raw X from about `0xE77` at x = 25 to
  `0x1A0` at x = 454, and raw Y from `0xD10` at y = 25 to `0x28D` at y = 246.
- PENIRQ must idle high, or the firmware sees a permanent touch. BUSY must not hang low, or the
  boot stops at the touch-controller wait (`0x2008e8cc`).

## The sub-CPU report

The link itself (SCIF3, clock-synchronous, the P7_11/P7_9 handshake, `FC offset data… FE` frames
with `FF n` escapes) is described on [../common/links/front-panel.md](../common/links/front-panel.md).
What the 54-byte status mirror (`0x20499553`) holds:

| Bytes | Content | Confidence |
|---|---|---|
| 3–8 | sub-CPU version, formatted "X.YY-ZZZ": must be `1.20-E00` (`-J00` on J; an E main also accepts a J sub CPU unless it ends `JSP`) | confirmed |
| 9–14 | second version string; the STM32 image carries `1.01-E00` here (bytes `101E00`; Icom's public sub-CPU version is 1.01), with the loader string `0.00-000`. In the mirror, `0.00-000` reads as "not working" and `0.01-000` as wrong. What the second string names is still open | confirmed (static) from the image; refusals confirmed (emulator) |
| 31–50 | ten 14-bit readings, each packed as two 7-bit bytes | confirmed |
| — 5th (39/40) | ALC | confirmed |
| — 6th (41/42) | Vd (512 reads 10 V) | confirmed |
| — 7th (43/44) | `THML`, the PA-A thermistor (STM32 PB1): ≤ 6 or ≥ 983 greys the TX icon and inhibits transmit — an open/short test | confirmed (behaviour); net resolved (static), 27 Dec 2026 |
| — 8th (45/46) | pack-voltage cross-check (`0x2000bf5c`): zero sets a voltage-mismatch fault that inhibits charging and keeps the CHARGE LED dark | confirmed (emulator) |
| — 9th (47/48) | power-source sense (`0x203e1dd2`): ≥ 528 external DC, ≤ 484 battery | confirmed |
| — 10th (49/50) | pack thermistor (`0x2000bbcc`), feeding the low-voltage power limiter (`0x2000e428`) | confirmed (emulator) |
| — others | not identified | unknown |
| 51–52 | the sixteen keys (table above) | confirmed |

The mirror is the driver's own buffer, `0x204994e0 + 0x73`. The boot version query is the driver's
first receive, and after every send the driver arms a receive and waits for the parser with no
timeout. The version checker (`0x200799d8`) reads the mirror after a command: a second version
string of `0.00-000` is taken as "sub CPU not working", at which it clears the driver-enabled byte
`0x203e1da0` and no further sends start, and the error dialog appears. This is 705E140 firmware
behaviour read from a QEMU instruction trace (an independent trace analysis), not a timing measurement of the real IC901 sub CPU, whose pacing has not
been captured.

The parser drops any frame whose decoded length reaches `0x38`, so a full report has to arrive in
pieces. Main-to-sub frames are commands 1, 2 and 4 once at boot and command 3 periodically, with
12- or 22-byte payloads. `FC 02 xx FE` is sent with `04` early in
boot and again at switch-off, `05`, then `15` once up, and `06` at key-up; nothing waits for an
answer. This page read it as the main CPU reporting its power state; Open705 reads byte 2 as the
STM32's output bits (below, and "Disagreements"). The FPGA's FP_CLK/FP_STB/FP_TXD group also ends
at the sub CPU; Open705 reports what travels on it (below).

**Open705's reading of the same link** (13 Dec 2026; source: Open705 (MIT), va3bpf,
`docs/ic705/IO_MAP.md`, `docs/ic705/DSP.md`, `src/drivers/sublink.c`, `src/drivers/keys.c`,
commit 4fc97be; [FW] from the STM32 image, [VM], Open705's claim; not independently checked
unless marked):

- **The key bitmap** in status bytes 51/52 is the same as the table above, read on a radio.
- **The key ladders** are four, on the STM32's ADC channels 0, 1, 14 and 15 (nets KI0–KI3), four
  keys each at about `0x0C0`, `0x400`, `0x800` and `0xC00` of 12 bits, open at `0xFFF`; the STM32
  classifies them against the eight thresholds the main CPU writes to control bytes 14–21
  (stock: `E6 CC B9 8D 74 48 35 19`).
- **Control byte 2 is output bits, not a power state**: bit 0 the RX LED (PA11), bit 1 the TX LED
  (PA12), bit 2 `TEMP_PWS` (thermistor supply, PB2), bit 3 `BT_TEST`, bit 4 `BTHOP` (Bluetooth
  hold-power). Read that way the `04`, `05`, `15` and `06` above are "thermistor on", "+ RX lamp",
  "+ Bluetooth", and "TX lamp" at key-up. Clearing bit 4 switched the Bluetooth module off on
  Open705's radio (**confirmed (radio)**, measured on a radio by the Open705 project). See
  "Disagreements".
- **The `FP_*` lines** are the STM32's USART1 (PA8 clock, PA9 data) and a PA10 GPIO strobe
  (`FP_STB`, not USART1_RX): after each frequency change it sends four big-endian bytes to the FPGA
  (IC521) — synchronous, 2 Mbaud 8N1 — then pulses `FP_STB`, and nothing else in a whole trace.
  Below 25 MHz the four bytes are the operating frequency in Hz (14.100 MHz → `00 D7 26 20`); at and
  above 25 MHz they split into an FPGA word `25,162,000 + (f mod 1 MHz)` and a PLL word
  `39,350,000 + f − (f mod 1 MHz)`. So the FPGA takes its fine tuning from the STM32, settling
  [open-questions.md](open-questions.md) H11 (the Hz-on-`FP_*` behaviour Open705's [VM]; the
  destination, framing and ≥ 25 MHz split the 705 Emulator session's reading, 27 Dec 2026,
  **confirmed (static)** with the example read in the emulator).
- **The fifth reading (39/40) is `ALCL`**, agreeing with the table above; each request bit in
  control byte 12 asks for a reading only once.
- **MAIN DIAL**: one MTU2 count is 10 Hz at the default step [VM]; its inputs are P10_0/P10_1
  (`MAINDAK`/`MAINDBK`, MTU2 TCLKA/TCLKB) ([SM]).
- **Microphone keys** on AN6 (`MUDL`): four 10-bit windows (about 56–124, 160–236, 312–397,
  509–597, none at ≥ 836); which key is which is not consistent between Open705's notes and code,
  and not checked on a radio. AN4/AN5 are named `SKYS`/`DSHK` ([SM]), consistent with the [KEY]
  jack's dot and dash.
- **Touch** on a radio: raw X grows to the left and raw Y upwards, about 450–3630 by 760–3370 corner
  to corner; the first sample after touch-down is often several hundred off; and interleaving X
  and Y conversions gave bad readings, so each axis needs settling conversions (**confirmed
  (radio)**, measured on a radio by the Open705 project). Open705's default calibration values
  (`0x3FF30`, tag at `0x3FF40`) match the fallback above.

## The TX indicator

Top left of the screen: a red outline in receive, solid red while transmitting, dotted out of
band, **grey when transmit is inhibited** (BM p. 2-4). Grey comes from a low battery grade or
from the seventh sub-CPU reading being out of range; an emulator that reports zero there shows a
radio that will not transmit.

## Disagreements and open points

- **The MAIN DIAL's step (23 Nov 2026; updated 13 Dec 2026).** This page used to give "10 Hz a
  count". The emulator showed 10 Hz steps at the default setting (forum claim 4) without recording
  how many encoder counts make a step; Open705's emulator gives one MTU2 count per 10 Hz step
  [VM], which restores the old figure. Not checked on a radio.
- **The analogue key inputs (resolved for AN4/AN5).** AN4 and AN5 are the [KEY] jack's CW dot and
  dash contacts (decoded `0x2008de40`); AN6 (ADC G) is the HM-243 microphone's key ladder
  (`0x2008dc10`). Which individual microphone keys sit at which rungs, and their exact thresholds,
  is still untraced (an independent static analysis, 24 Nov 2026, adjudicated against the
  service manual; see [hardware.md](hardware.md)).
- **The seventh sub-CPU reading**: which sensor. Its limits look like a thermistor's open/short
  test, and the PA-A unit has a heat sensor; that is a guess.
- **How the sub CPU reads the keys (updated).** Earlier versions of this page said the STM32
  image had not been disassembled. Its ladder classifier is now traced (`SUB:0x08004714`, the
  thresholds from control bytes 14–21, a key changing only on two consecutive equal valid
  samples; **confirmed (static)**, [firmware-implementation.md](firmware-implementation.md#12-front-controls-touch-and-display)),
  and Open705 names the ladders' ADC channels (above). The scan rate is not traced.
- **The FRONT unit's EP1 (EX-3210) and EP2 (GNBA-960A)** roles. (The DIAL-A/B/C-to-knob mapping
  — PBT, AF/RF-SQL, MULTI respectively — and the MAIN DIAL's encoder, the EX-3956 unit, are now
  read from the Section 9 wiring diagram and the CPU sheet; see "The panel hardware" and
  "Encoders" above, and [open-questions.md](open-questions.md) H13.)
- **The FP_* bus** from the FPGA to the sub CPU. Open705 (13 Dec 2026) sees the STM32 sending the
  frequency in Hz on it (above); the direction and the receiving end are not confirmed here.
- **`FC 02 xx FE` (recorded 13 Dec 2026).** This page reads it as the main CPU reporting its power
  state; Open705 reads control byte 2 as the STM32's output bits (LEDs, thermistor supply,
  Bluetooth test and hold-power), which accounts for every value seen and is supported by its
  radio test of the Bluetooth bit. Both readings are kept; Open705's is the more specific, and
  the trace on [firmware-implementation.md](firmware-implementation.md#corrections-and-disagreements)
  (lamps in bits 0–1) fits it.
- **`FB A3` (recorded 13 Dec 2026).** The static reading finds no caller of the sub-CPU command
  `A3` in E1.40; Open705 sees stock send `FB A3` at power-on and power-off in its emulator and
  reads it as the backlight PWM switch. Not rechecked; which is right is **unknown**. See
  [firmware-implementation.md](firmware-implementation.md#corrections-and-disagreements).
- **Which bytes are escaped (recorded 13 Dec 2026).** Stock's traced encoder escapes `0xFB`–`0xFF`
  only; Open705 says `0xF0`–`0xFF` never appear bare and escapes from `0xF0`. The STM32's decoder
  accepts both, so for stock's wire the static trace stands and a replacement may escape the wider
  range (same section).
- **The touch controller's reference (corrected).** Earlier versions of "The panel hardware"
  table and "Touch" above called it IC181; [hardware-reference.md](hardware-reference.md) and
  [hardware.md](hardware.md) give IC41, with IC181 the GPS module, as Open705 also has it, and
  this page now does too.
- **POWER and the supply (superseded).** Earlier versions of this page said the key also
  switches the supply on in hardware at power-on. It does not: the CPU's regulators are always
  enabled (IC-705 Service Manual Addendum S-15707XZ-C1, MAIN UNIT (1/8), PDF page 40), and the
  key wakes the chip from deep standby (icom-emu commit `9865d8e`).
- **Stale comment.** `machines/ic705/hw/subcpu.c` still says the key and dial bytes are "being
  decoded"; `bring-up.md` and `webpanel.py` have them.

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| No front MCU; sub-CPU link | [../common/links/front-panel.md](../common/links/front-panel.md) | confirmed |
| Panel units, boards, encoder and LCD parts | SM pages 15–16, 19–23, 38–39 | confirmed |
| DIAL-A/B/C → PBT/AF-RF-SQL/MULTI (port-8 pairs on the CPU sheet); DIAL encoder parts; MAIN DIAL is the EX-3956 unit | SM Section 9 wiring diagram (PDF page 37), MAIN 6/8 (PDF page 45), unit parts (PDF page 16) | confirmed (manual) |
| Key bit map | firmware tables `0x202da0a6`, `0x202e2a66`, as recorded in icom-emu `machines/ic705/tools/webpanel.py` and `hw/ic705_fpctl.c`; M.SCOPE, MENU, EXIT exercised (commit `fdf371a`) | confirmed (table); three keys exercised |
| M.SCOPE short and long, no soft-key row, TX indicator | IC-705 Basic Manual A7560D-1EX-6, pp. 2-1, 2-4–2-7, 5-3; 705 Emulator session, 22 Nov 2026 | confirmed |
| Key-reset combination | Basic Manual p. 10-2 | confirmed |
| Analogue key inputs, mid-scale failure | icom-emu `machines/ic705/notes/bring-up.md` ("Inputs that must idle correctly") | confirmed (emulator) |
| AN4/AN5 are the [KEY] jack's CW dot/dash (`0x2008de40`, KEY TYPE `0x2005fc30`); AN6 is the mic key ladder (`0x2008dc10`); P4_13 EKEY/P1_6 TCON serve [TUNER] | an independent static analysis, 24 Nov 2026 (icom-emu), adjudicated against the IC-705 service manual by the 705 Emulator session | confirmed (emulator; SM jack table) |
| Ten packed sub-CPU readings; 9th (47/48) power-source sense, 8th (45/46) pack-voltage cross-check, 10th (49/50) pack thermistor | an independent static analysis, 24 Nov 2026 (icom-emu) | confirmed (emulator) |
| POWER key handler and timing | `bring-up.md` ("POWER key and power-off") | confirmed (emulator) |
| PTT debounce; EKEY/TCON drive the external-tuner keying sequence | `bring-up.md` ("Transmit", "CW from the KEY jack") | confirmed (emulator) |
| Encoder pins, decoders, step sizes | `bring-up.md` ("Rotary encoders"; MAIN DIAL on MTU2 ch1 in "Inputs that must idle correctly"); MAIN DIAL 10 Hz steps: IC-705 session test results (forum claims), 22 Nov 2026, claim 4 | confirmed (emulator) |
| Touch commands, fallback calibration, position | `bring-up.md` ("Touch"); [../common/hardware/display.md](../common/hardware/display.md) | confirmed (emulator) |
| Report layout, readings, version checks | `bring-up.md` (gate 15 and after, "The TX indicator", "Power source"); `firmware-matrix.md` | confirmed (emulator) |
| Off is deep standby, woken by POWER; the supply is not switched | IC-705 Service Manual Addendum S-15707XZ-C1, MAIN UNIT (1/8) (PDF page 40); `bring-up.md` ("POWER key and power-off"), commit `9865d8e` | confirmed |
| Power-state frames | `bring-up.md` ("POWER key and power-off") | confirmed (emulator) |
| 500 ms key hold | icom-emu commit `fdf371a` | confirmed (emulator) |
| Ladder levels and thresholds, control byte 2's bits, `FP_*` content, ALCL pair, dial pins and step, mic ladder, touch on a radio | Open705 (MIT), va3bpf, `docs/ic705/IO_MAP.md`, `docs/ic705/BOARD.md`, `docs/ic705/DSP.md`, `src/drivers/sublink.c`, `src/drivers/touch.c`, commit 4fc97be | the Bluetooth bit and touch behaviour confirmed (radio), measured on a radio by the Open705 project; the rest Open705's claim; not independently checked |

## Credits

The sub-CPU link, key map, encoders and touch were traced by the 705 Emulator session (icom-emu,
MIT). BI1BIF's J1.40 trace (no licence; facts used with credit) gave the first sub-CPU frame and
the TX indicator's meanings from Icom's Japanese manual. Part numbers are Icom's, from the service
manual, cited by page.
The Open705 readings and radio measurements are va3bpf's (Open705, MIT), restated, not copied.
