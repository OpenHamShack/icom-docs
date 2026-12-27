# IC-7300 front panel

Every key, knob and touch on the IC-7300 except POWER reaches the main CPU through one small
microcontroller on the display unit: IC501, a Renesas RL78/G14 marked with the radio's project
code. It scans the keys and encoders, reads the two pots and the resistive touch controller, and
mirrors the result into a 32-byte register file on the main CPU, one changed field at a time, over
SCIF3. The main CPU never polls; it reacts to frames. The protocol is shared with the IC-9700 and
IC-7610 and is described once in [../common/links/front-panel.md](../common/links/front-panel.md).
This page is the IC-7300's side of it: the hardware, the register map's IC-7300 fields, the keys,
the timings, the power-on combinations, and what is known about the panel MCU's own firmware.
These details matter to anyone driving an emulated panel, writing homebrew that takes input, or
attaching an analyser to the panel cable.

**Addresses.** Firmware code addresses on this page are release 1.42 unless the sentence or row
says E1.43. E1.43's code sits `+0x1c`, `+0x24` or `+0x20` higher, depending on the region (see
[firmware.md](firmware.md#memory-map-deltas-from-the-family-skeleton)); RAM, EEPROM and peripheral addresses are the same in both.

See also: [../common/links/front-panel.md](../common/links/front-panel.md),
[../common/hardware/display.md](../common/hardware/display.md), [hardware.md](hardware.md).

## Hardware

| Item | IC-7300 | Source |
|---|---|---|
| Panel MCU | IC501, R5F104LCAFB (RL78/G14, 64-pin LQFP; 32 KB code flash, 4 KB data flash, 4 KB RAM), marked "SX-3765C-1" in the parts list and "SX-3765C" on the schematic | service manual, PDF pages 36 and 62; Renesas RL78/G14 manual for the memory sizes |
| Reset | `FRES` from the main CPU's P1_0, on pin 35 of the display unit's 40-way socket J601, through R611 (100 Ω) to the `RESETI` net (pulled up by R303, 1 kΩ), then through R301 (10 kΩ) to `RESETO` and IC501's RESET pin. The two nets are also J301's RESET_IN and RESET_OUT, so a debugger can drive the MCU's reset without fighting the main CPU. The firmware raises `FRES` early in cold boot | service manual, PDF pages 37 and 62; code |
| Serial link | SCIF3 at `0xe8008800`: `LTXD` P6_1, `LRXD` P6_0; asynchronous, 38,400 baud nominal (38,461.5 exact from the 64 MHz clock, the same nominal rate as the IC-9700's measured panel link) | code |
| POWER | P1_7 (`PWRK`, IRQ7) **directly** to the main CPU on J601 pin 38, through R625 (100 Ω), not through the MCU | service manual, PDF page 62; code |
| Touch | IC152 UC6528XBNQ4GRC resistive controller, read by IC501 over the `TWCS`, `TWDCLC`, `TWDTX`, `TWDRX`, `TWBUSY` and `TWPIRQ` lines | service manual, PDF pages 36 and 62 |
| Encoders | MAIN DIAL (EP1, the "EX-2500" encoder unit on the front unit; quadrature `MAINDAK`/`MAINDBK`), MULTI (quadrature plus push `MFK`), TWIN PBT inner and outer (the PBT unit's S1) | service manual, PDF pages 36–37, 45 and 62; code |
| Pots | AF and RF/SQL, read as 0–255 by the MCU | code |
| Debug and programming | the RL78's TOOL0 single-wire interface, brought out on J301, a 6-way FFC socket labelled "JTAG": 1 VDD, 2 RESET_IN (`RESETI`), 3 RESET_OUT (`RESETO`), 4 TOOL0 (1 kΩ pull-up, R302), 5 VSS, 6 not connected | service manual, PDF pages 37 and 62; not used |
| Backlight | IC101 TPS61161ADRVR boost driver | service manual, PDF page 36 |
| Front sub-boards | MIC, PHONE, RIT, VR, PBT and SD boards around the display board; the LCD and main-dial encoder belong to the FRONT unit | service manual, PDF pages 36–40, 47–58 |

## The register file: the IC-7300's fields

| Offset | Content |
|---|---|
| `0x00` | no reader found |
| `0x01`–`0x0c` | the panel MCU's version text; bytes 1–3 are shown as "Front CPU" `d.dd` |
| `0x0d`–`0x11` | 40 key bits, 1 = held |
| `0x10` bits 0, 1 | two status flags, meaning unknown |
| `0x12` | no reader found |
| `0x13` | touch tag: 0 calibrated pixels, 1 raw 12-bit coordinates (calibration only), anything else no touch |
| `0x14`–`0x17` | touch X, Y, big-endian (pixels 0–479 and 0–271 when calibrated) |
| `0x18`–`0x19` | MAIN DIAL, big-endian wrapping up-counter, clockwise up; one count is one tuning step |
| `0x1a` | dial-fast flag |
| `0x1b`, `0x1c` | TWIN PBT inner, outer (8-bit counters) |
| `0x1d` | MULTI (there is no separate RIT knob; MULTI does RIT and ΔTX) |
| `0x1e`, `0x1f` | AF pot, RF/SQL pot, 0–255 |

The main CPU keeps its copy of this 32-byte file at `0x203dcab6` (1.42).

The firmware's power-on defaults are zeros, spaces in the version field, and 1 in both pot bytes.
The RF/SQL byte below `0x66` is RF gain; above it, squelch.

The main CPU writes back only at start-up, during touch calibration, and for the LEDs: at power-off
it sends `FE 01 01 00 FD` and then `FE 01 00 00 00 FD`, where bit 0 of control byte 1 is the POWER
LED. The LED and backlight bytes of the outbound file are now read (**confirmed (static)**,
firmware study of E1.43, `0x20020068`; corrected 8 Dec 2026, previously "apparently LED bits" and
"backlight-like"):

| Output byte | Content |
|---|---|
| 1 | bit 0 the POWER LED; bit 1 the green RX LED (from `0x203df1da` bit 0); bit 2 the red TX LED (from `0x203def5a` bit 4) |
| 3 | backlight: 0 while the screen saver is active, otherwise `min(SET 0081 + 1, 255)` |

The green LED follows `0x203df1da` bit 0, not `0x203df1f8` bit 0 or `0x203903f1` bit 6. The
outlined TX badge on screen shows eligibility, not transmission. The rest of the outbound file is
not confirmed. See [firmware-implementation.md](firmware-implementation.md#9-front-controls-and-display).

## Keys

The key codes the rest of the firmware sees (not the bit positions; those are in
icom-emu `notes/front-panel-report.md` §4):

| Code | Key | Code | Key | Code | Key |
|---|---|---|---|---|---|
| `01`, `02` | MIC UP, MIC DN (order unconfirmed) | `0c` | SPLIT | `17` | MPAD |
| `03` | TRANSMIT | `0d`, `0e` | M-CH UP, M-CH DN | `18` | AUTO TUNE |
| `04` | TUNER | `0f` | MENU | `19` | PBT-CLR |
| `05`, `06` | RIT, ΔTX | `10` | NOTCH | `1a` | MULTI push |
| `07` | CLEAR | `11` | QUICK | `1b` | M.SCOPE |
| `08` | XFC (also read as a held level) | `12` | VOX/BK-IN | `1c` | FUNCTION |
| `09` | A/B | `13`, `14` | NB, NR | `1d`, `1e` | touch press, touch hold (synthetic) |
| `0a` | P.AMP/ATT | `15` | EXIT | `1f`–`22` | external keypad 1–4 |
| `0b` | V/M | `16` | SPEECH/LOCK | `23`–`26` | auto-repeat (M-CH, MIC UP/DN) |

Early notes gave MENU as 9 and QUICK as 12. Those were list positions on the factory FRONT CHECK
screen, not key codes.

## Timing: presses and holds

The main loop's input poll runs the touch state machine, the key scanner, auto-repeat and the
long-press timers once a pass. The UI tick is **250 a second**, every 4 ms: the 250 µs MTU2
channel 3 interrupt (`0x20005b98`) divides by 16, and its last stage, `0x200631ec`, increments
the UI counters. It is a separate clock from the RTX scheduler's 1 kHz tick on OSTM0 (see
[../common/firmware/rtos-and-tasks.md](../common/firmware/rtos-and-tasks.md#ticks-and-timers)).

- **Short presses act on release.** A handler registers a short and a long callback with a hold
  time in ticks; while a hold is pending, other keys are ignored.
- **M.SCOPE.** A push toggles the mini scope under the frequency display; a hold opens the full
  SPECTRUM SCOPE screen. Icom's Basic Manual says to hold it for 1 second (p. 5-3); the firmware's
  threshold is 125 ticks, 0.5 s, an open discrepancy (see "Disagreements"). From 1.40 a 1 s hold
  also closes the scope screen.
- **The generic hold helper** is given `0x54` ticks.
- **Touch** is sampled as a level every tick, then hit-tested against button rectangles and turned
  into key codes `1d`/`1e`. "Touch for 1 second" in the manual is 250 ticks. The four stages behind
  that — reader, hit-test, state machine and debounce — are in "The touch pipeline" below.
- **POWER**: hold 2 s to switch off (manual); the firmware arms power-off only after it has seen
  the key **up** for three ticks, then counts 50 ticks of its slower power-key scan. A press of at
  least 90 ms wakes it from standby.
- **P.AMP/ATT** (key code `0a`). With the attenuator off, a press released within 500 ms steps
  the preamp P.AMP1 → P.AMP2 → OFF → P.AMP1, acting on release; holding the key turns the
  attenuator on at about 500 ms, while it is still down. With the attenuator on, it turns off the
  instant the key goes down (keeping the preamp) and the rest of that press does nothing. Over
  CI-V, `16 02` sets the preamp and turns the attenuator off, while `11` toggles the attenuator
  and keeps the preamp (**confirmed (emulator)**, 1.42).

A tool that times holds on the host's clock will fail on a loaded emulator, because the firmware
times them in its own ticks. The emulator's control socket times them on the guest clock.

## The touch pipeline

The one-line summary above expands into four stages on the main CPU (**confirmed
(static)**, 1.42, except the state transitions, which are also **confirmed
(emulator)**):

**Reader** (`0x200640c8`). With interrupts off it copies the touch tag `0x13`
and the big-endian X/Y at `0x14`/`0x16` out of the register file
(`0x203dcab6`). It hands back X and Y only when the tag equals the one the
caller asked for — 0 (calibrated pixels) in normal use, 1 (raw 12-bit) on the
calibration screen — and returns 9999 for both on any other tag. On the main CPU
the normal path applies no transform at all to tag-0 coordinates; this is the
mechanism behind the calibration-in-the-RL78 note below, and why nothing
per-unit lives on the main CPU.

**Hit-test** (`0x20064120`). It walks a list of button rectangles — pointers to
`{u16 id, x0, x1, y0, y1}` — treating both edges as inside (`x0 ≤ x ≤ x1`,
`y0 ≤ y ≤ y1`), taking the first match, and storing the hit X/Y into the state
block (`+6`/`+8`). Which rectangle table it uses is chosen from the screen state
by `0x20064884` (tables `0x2006486c`, `0x20064878`, `0x20064820`, `0x200647dc`,
`0x200646c8`, `0x2006459c`).

**State machine** (`0x20064944`, state at `0x203fc708`). The state byte's bit 6
marks a touch active on a region and bit 5 one that is ignored until the finger
lifts; the current region id is the u16 at `+2` and the last hit X/Y the u16s at
`+6`/`+8`. Per sample: X and Y both 9999 clears the state and emits no key; a new
touch landing on a region emits `1d` (press) on the **first** sample and `1e`
(hold) on each later sample on the same region; a touch that begins on no region,
or slides onto a different region, sets the ignore flags (byte `0x60`), emits no
key, and stays ignored until the lift. The state clears on the first sample after
the finger lifts. (In the emulator a tap on empty screen area is ignored at once,
while taps inside the step box and the frequency readout resolve to their region
ids, and a region that changes under a held finger flips to the ignore state.)

**Debounce** (**confirmed (static)**; interpretation **inferred**). The normal
path has no debounce count — the press is simply the first sample, since the
RL78 does the scanning. A 16-sample confirmation applies only when a modal flag
(`0x2001cbac`, not identified) is non-zero: a counter at `0x203903b5` must pass
15, with the region held at `0x203903e6` and an armed byte at `0x203903e4`;
region ids `0x54`–`0x75`, and ids that `0x2001cc04` accepts, skip it. Separately,
the hold threshold that promotes a press to `1e` comes from a three-entry byte
table at `0x2019d294`, indexed by screen/mode and compared against a counter at
`0x203fc5fe+0x0e`; what each of the three entries is for has **not been traced**.

## Power-on combinations

Read from the same register file during cold boot:

| Keys held at power-on | Effect | Source |
|---|---|---|
| CLEAR + V/M | All reset, for when the Set mode cannot be reached | Full Manual, p. 14-4; code (`0x0f` bits 6 and 1) |
| MENU + EXIT | touch-screen calibration | Full Manual, p. 14-3; code (`0x0d` bit 3, `0x0e` bit 4) |
| MENU + FUNCTION, with a shorted plug in [REMOTE] | adjust mode (ADJUST MODE screen); without the plug, a normal start | code (`0x0d` bits 3 and 4, and P6_10 low; `0x2002ae18` in 1.42); emulator. **Confirmed** ([open-questions.md](open-questions.md), claim 1) |

Touch calibration happens **in the RL78**. The main CPU's calibration screen asks for raw
coordinates, collects four corner points inside fixed windows, and sends them to the MCU, which
stores and applies them. A replacement display unit would therefore carry its own calibration (an
inference from where the arithmetic is; where the RL78 keeps the points has not been seen).

## The panel MCU's firmware

There is **no panel firmware in any IC-7300 update file.** The three components go to the DSP, and
the SCIF3 driver sends single frames of at most 33 bytes with nothing shaped like an erase or
program sequence (a search, not a proof). The version screen compares the reported "Front CPU"
version with a stored one, but a mismatch only changes what it draws. The working assumption is
that IC501 is programmed once at the factory, and the "SX-3765C" marking fits that. The fitted
J301 socket, with TOOL0 and the reset pair, is the RL78's standard programming connection, and is
presumably how the factory does it (inferred). This differs
from the IC-9700, whose identical RL78 part is updated from an image inside the main slot.

Reading the RL78 out is harder than writing it: its serial programming protocol has no read
command (verify and checksum only), and its on-chip debugger is protected by a 10-byte ID in its
own flash. See [../common/links/front-panel.md](../common/links/front-panel.md), "Panel firmware
and how it is updated". RL78 tooling (a Ghidra processor module and GNU binutils) is ready if an
image appears.

## In the emulator

`machines/ic7300/hw/frontpanel.c` models the MCU as the register mirror; the first data frame
carries a power-on report (version "100", no touch, AF `0x80`, RF/SQL `0x60`, which keeps squelch
open), and later frames echo what changed. The fpctl socket gives named verbs (`press`, `hold`,
`enc`, `pot`, `touch`, `power`, `ptt`), and `tools/fp.py` and the web panel use it. Key names are
listed in [emulator.md](emulator.md).

## Disagreements and open points

- **M.SCOPE's hold time (open).** The Basic Manual says to hold M.SCOPE for 1 second (p. 5-3);
  the firmware's threshold is `0x7d`, 125 UI ticks, 0.5 s at 250 ticks a second. The same
  constant is used at about 28 other call sites in 1.42. Either the manual rounds up or its
  figure is loose; it needs a hold timed on a real radio.
- **RL78 manual page** (audit, 23 Nov 2026): the Evidence row cited p. 1123 for Table 30-7; in
  Rev. 3.70 §30.4.4 and the table are on p. 1124. Citation corrected; the claim stands.
- **MIC UP/DOWN order**, the real "no touch" tag value (the emulator sends `0xff`), registers `0x00`
  and `0x12`, and the flags at `0x10`: not confirmed on hardware.
- **The adjust-mode combination** (resolved). The [REMOTE]-plug condition was reported but not
  found in code; it is now: the key check also needs P6_10 low (claim 1).
- **The block diagram's key list** omits VOX/BK-IN, PBT-CLR, FUNCTION and EXIT and lists others
  twice; the code's table is followed here.
- **"EX-2500 SENSOR" (resolved).** The parts list gives EP1, "EX-2500 SENSOR", on the FRONT unit
  (PDF page 36), and the front unit's exploded view draws EP1 behind the main dial knob (PDF
  page 45): it is the **main-dial encoder**, as the firmware suggested (no ambient-light field in
  the RL78's report; the dial's count arrives at byte `0x18`). It is not a light sensor (claim 3).
- **The reset path (confirmed, and more of it).** jeskko's "through a 10 kΩ resistor" is R301;
  the manual adds R611 (100 Ω) at the connector, R303 (1 kΩ) pulling the cable side up, and J301's
  RESET_IN/RESET_OUT tapping either side of R301 (PDF pages 37, 62).

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| IC501 part, marking; UC6528; TPS61161; EP1; J301; J601 | IC-7300 Service Manual (S-15218XZ-C1), PDF pages 36–37 (parts lists), 62 (schematic) | confirmed |
| EP1 is the main-dial encoder | IC-7300 Service Manual (S-15218XZ-C1), PDF page 45 (front-unit exploded view) | confirmed |
| RL78/G14 R5F104LC memory sizes; no serial read command | Renesas, *RL78/G14 User's Manual: Hardware*, R01UH0186EJ0370 Rev. 3.70, R5F104LC row; §30.4.4, Table 30-7, p. 1124 | confirmed |
| `FRES` on P1_0 releases the MCU | `notes/kernel-rtos.md`, `cold_boot_hw_init` sweep (`frontpanel_mcu_release_reset`); IC-7300 Service Manual (S-15218XZ-C1), PDF pages 62, 64 | confirmed (code + schematic) |
| Register file, fields, key codes, combos, calibration, handshake | icom-emu `notes/front-panel-report.md` §1–§7 | confirmed (static + emulator) |
| Adjust mode needs P6_10 low as well as MENU + FUNCTION | IC-7300 session test results, 22 Nov 2026, claim 1 | confirmed (static + emulator) |
| No ambient-light field in the panel report | IC-7300 session test results, 22 Nov 2026, claim 3 | confirmed (static) |
| Power-off LED frames, key-up arming, 90 ms wake | icom-emu `notes/ic7300-signal-chain.md`, "Power-off and wake" | confirmed (code + emulator) |
| 250 ticks/s; M.SCOPE 125 ticks | IC-7300 session handover, 22 Nov 2026, §1; `notes/ui-menu.md` | confirmed |
| The 250 µs interrupt divided by 16 to the UI stage `0x200631ec`; RTX tick on OSTM0 separate; M.SCOPE 0.5 s against the manual's 1 s | icom-emu `machines/ic7300/README.md`, open issue 6; `notes/ui-menu.md`, "UI tick counters" (commit `4843b56`) | confirmed (disassembly + emulator); the discrepancy open |
| M.SCOPE push and hold | Icom, *IC-7300 Basic Manual*, A7292H-1EX-4, p. 5-3 | confirmed |
| 1 s hold closes the scope from 1.40 | Icom, *IC-7300 Firmware Update Information*, V1.40/1.41 sheet (A7292-10EX-2), p. 1 | confirmed |
| CLEAR + V/M all reset | Icom, *IC-7300 Full Manual*, A7292-4EX-11, p. 14-4 | confirmed |
| No panel image in the container | `notes/front-panel-firmware.md`; [../common/links/multi-cpu-images.md](../common/links/multi-cpu-images.md) | confirmed (negative, not exhaustive) |

Credits: the panel protocol, key table and calibration analysis are jeskko's (icom-emu `notes/`,
MIT); the hold timing and power-off trace are the 7300 Emulator session's. Renesas's manual is cited
for the MCU's properties.
