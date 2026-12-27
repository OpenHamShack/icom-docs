# IC-7610 hardware reference (detailed)

This is the deep hardware reference for the IC-7610: the board and IC census, the two
processors and their memories, clocks, the supply tree and standby, the RF path as hardware
(both receivers, the transmit chain, the PA shunts and sensors), the interface hardware, and the
pin and cable maps. It expands [hardware.md](hardware.md), which keeps the board inventory,
connectors and the display-resource story; the frequency plan and the FPGA's role are on
[signal-chain.md](signal-chain.md), and the control-side contracts that drive this hardware
(sequencer, RF command words, power reference, link protocols) are on
[firmware-implementation.md](firmware-implementation.md). Family-wide tables are in
[../common/hardware/](../common/hardware/rza1h.md).

**Evidence marks.** Every non-obvious fact carries a mark: **confirmed** / **inferred** /
**unknown**, with a parenthetical source: **(manual)** from the service manual, a
manufacturer's datasheet, the Technical Reports or the operating manuals; **(static)** from
firmware study of Main 1.45 (internal `SX3864 V4.91-000`), with the matching display (SUB)
image V3.91 and RF image 3.38 (its code read, or its execution traced in isolation); **(radio)**
measured on a radio. Nothing here has yet been measured on a radio, so no **(radio)** mark
appears. A *nominal* figure is a design or programmed value, not a measurement. Where readings
disagreed, the correction is stated and wins.

**Provenance.** **SM** is Icom, *IC-7610 Service Manual*, S-15418XZ-C1 (December 2017). It is
cited by printed sheet with the PDF page: "sheet 10-8 (PDF 88)". Parts lists are sheets
5-1…5-34 (PDF 19–52), board layouts 7-1…7-14 (PDF 61–74), block diagrams 8-1…8-4 (PDF 75–78),
wiring 9-1/9-2 (PDF 79–80) and circuits 10-1…10-25 (PDF 81–105). IC references are
**board-local**: RF IC4001 is an op-amp, MAIN IC4001 the main CPU. Firmware addresses are Main
1.45, loaded at `0x20005000`. No firmware bytes, coefficient payloads or per-unit calibration
values are reproduced.

**Names.** IC4001 is the **main CPU**. IC6001 is Icom's **SUB CPU**, which draws the display
and, on this radio, also drives the analogue latch and tuner buses. IC101 is the **Front CPU**
(panel MCU). "MAIN" and "SUB" *receivers* are the A and B RF chains and have nothing to do with
which CPU is meant.

## 1. Boards and IC census

The parts list names **16 boards**; seven carry ICs, **137 IC references in all**, every one
with a printed part number (**confirmed (manual)**, SM sheets 5-1…5-34).

| Unit | ICs | Parts sheets | Circuit sheets | What it carries |
|---|---:|---|---|---|
| MAIN | 90 | 5-1…5-12 | 10-4…10-14 | both CPUs, flashes, SDRAM, COMM FPGA, Arria V, ADCs, DAC, clocks, codecs, USB, LAN, regulators |
| RF | 17 | 5-12…5-18 | 10-15…10-18 | both receive paths' switching and pads, TX low-level stages, latch chain, rear-jack buffers |
| DIGISEL-A / -B | 3 + 3 | 5-19…5-21 | 10-22 / 10-23 | tracking preselectors, each with its own EEPROM and two serial expanders |
| PA | 6 | 5-22…5-24 | 10-20/10-21 | 100 W chain, bias buffers, current sense, low-pass relay latch, +14 V switch |
| TUNER | 7 | 5-24…5-26 | 10-24/10-25 | antenna relays, detectors, tuner relay drivers |
| DISPLAY | 11 | 5-27/5-28 | 10-1/10-2 | Front CPU, touch, LED latches, pot multiplexers, LVDS receiver, backlight |
| MIC, USB, SD, JACK, VR, MULTI, PBT | 0 | 5-29…5-32 | 10-3 | front sockets, pots and encoders |
| BPF-A / BPF-B | 0 | 5-32…5-34 | 10-19 | 13-branch receive filter banks |

The ICs that matter (identities **confirmed (manual)**, SM sheets 5-1, 5-12, 5-19, 5-22, 5-24,
5-27; jobs from each circuit sheet; display, LVDS and amplifier parts are on
[hardware.md](hardware.md#main-unit-the-parts-that-matter)):

| Board | Reference(s) | Part | Job |
|---|---|---|---|
| MAIN | IC4001 / IC6001 | R7S721001VCBG (RZ/A1H) ×2 | main CPU / SUB (display) CPU, independent address spaces |
| MAIN | IC4201 / IC6211 | EN25QH64A-104HIP, 8 MiB each | main / SUB boot flash |
| MAIN | IC5151 / IC5101 | MT48LC4M16A2P-6A, 8 MiB each | main SDRAM (`RZM` bus) / SUB SDRAM (`RZD` bus) |
| MAIN | IC4211 | GT24C128B-2ZLI-TR, 16 KiB | settings and calibration EEPROM |
| MAIN | IC4521 | RX-8803LC UB | RTC, battery-backed |
| MAIN | IC4231 / IC4361 | NJU7704F3-28A / S-1009N30I | reset supervisor for both CPUs (`MNSRST` main, `DNSRST` display, via diode-OR) / raw-supply voltage detector (`PDV`) |
| MAIN | IC5001 | LCMXO2-1200UHC (MachXO2) | "COMM": joins the CPU buses, routes FPGA configuration |
| MAIN | IC8901 | 5AGXMA3D4F27I5N (Arria V GX) | RF FPGA: digital conversion, DSP, scope, TX modulation, USB 2 stream |
| MAIN | IC9651 | S25FL127SABMFI100, 16 MiB | RF FPGA configuration flash (`RFL_*`) |
| MAIN | IC8201 / IC8701 | LTC2208IUP, 16-bit | receiver A / B direct-sampling ADCs |
| MAIN | IC8101 / IC8601 | LTC6409 | ADC drivers A / B |
| MAIN | IC9101 | ISL5961IAZ, 14-bit | transmit DAC |
| MAIN | IC2301 / IC2511 | ADF4002 / ADCLK944 | reference PLL / ADC-and-FPGA clock fan-out |
| MAIN | IC3001 / IC3301, IC3341 | AK4621EFP / PCM1754 ×2 | AF codec / USB and ACC AF DACs (section 5) |
| MAIN | IC7101 / IC7051, IC7071 / IC7031 | TUSB2046B / CP2102 ×2 / PCM2901E | [USB 1] hub / two UART bridges / USB audio codec |
| MAIN | IC9401 / IC9481 | FT601Q / BR24L16 | [USB 2] SuperSpeed FIFO bridge / its configuration EEPROM |
| MAIN | IC1001, IC1051/1301/1401, IC1201/1251, IC1351, others | MP2224, TPS62110 ×3, ISL8023 ×2, ADP2384, LDOs | supply tree (section 3) |
| DISPLAY | IC101 / IC251 | R5F52103BDFM / UC6528 | Front CPU / touch controller |

The RF, PA, TUNER and DIGI-SEL ICs, and MAIN's analogue-control parts (control DAC IC401, latch
IC411, multiplexer IC501, ALC summers IC2405/IC2407, auxiliary ADC IC9501), are given in section
4 where they act.

**PA transistors** (discrete, SM sheet 5-22, PDF 40; **confirmed (manual)**): Q101 RD06HVF1
pre-driver, Q201/Q202 RD15HVF1 drivers, Q301/Q302 RD100HHF1C finals; Q431/Q432 switch the +14 V
rail (section 3).

**Everything programmable except the Front CPU is on the MAIN unit**, the Arria V and both ADCs
included. "RF FPGA" names the function, not RF-unit placement (**confirmed (manual)**, sheet
5-1). The RF unit is analogue switching and filtering.

## 2. Processors and memories

### The two RZ/A1H CPUs (IC4001, IC6001)

**Clock and strap wiring.** Both CPUs have `EXTAL` grounded, `XTAL` open and a 48 MHz crystal
on `USB_X1`/`USB_X2` (X4021 main, X6021 SUB, each returned through 470 Ω), and identical port-0
strap networks of 10 kΩ resistors: P0_0 up, P0_1 down, P0_2 up, P0_3 down, low nibble `0101`
(R4001–R4004, R6001–R6004) (**confirmed (manual)**, sheets 10-8/10-10, PDF 88/90). P0_2 high is
`MD_CLK` = clock mode 1, consistent with the 48 MHz `USB_X1` source (**inferred**). The boot-mode
straps are now read: the RZ/A1H samples MD_BOOT0 = P0_0 (up = 1), MD_BOOT1 = P0_1 (down = 0) and
MD_BOOT2 = P7_0, and that encoding is not binary (Renesas R01UH0403EJ0700 ch. 3, Table 3.1). The
only row consistent with the strap read is MD_BOOT2 = 1 / MD_BOOT1 = 0 / MD_BOOT0 = 1 = **Boot
Mode 3** (serial-flash boot, SPI multi-I/O), which matches the rest of the picture: reset vector
`0xFFFF0000` maps the serial flash into the SPI window and jumps, the bootstrap is a clean ARM
vector table at `0x18000000`, and the fitted EN25QH64A 8 MiB serial flash is exactly what Boot
Mode 3 expects (**confirmed (datasheet)** via Table 3.1; [../common/hardware/rza1h.md](../common/hardware/rza1h.md)).
The one soft spot is the P7_0/MD_BOOT2 strap itself (R4011, same schematic row, PDF 88): it is not
pixel-traced net-by-net, so that single strap is **inferred** from the table rather than confirmed
on the schematic.

**Core clock.** The main bootstrap writes `FRQCR = 0x5035`, `FRQCR2 = 0x0001` to the registers at
`0xFCFE0010` / `0xFCFE0014` before anything else (**confirmed (static)**; the write instruction is
at bootstrap code address `0x1800008c` — that is a code address, not the register). The five clock
rates these dividers give are now pinned from the datasheet: Renesas R01UH0403EJ0700, Table 6.3,
the mode-1 PLL×32 row at the 48.00 MHz `USB_X1` input, yields **Iφ = 384, Gφ = 256, Bφ = 128,
P1φ = 64 and P0φ = 32 MHz**. So the firmware's own arithmetic — **P0φ = 32 MHz** (its microsecond
timer, `0x20005e54`) and **P1φ = 64 MHz** for serial baud rows — is exact (**confirmed
(datasheet)**, upgraded from the earlier static-only reading). SUB 1.45 runs the byte-identical
bootstrap (the same `FRQCR`/`FRQCR2` pair at the same offset) off the same 48 MHz crystal, so all
five rates are identical for both CPUs; there is no separate SUB divider value.

**Memory.** Each CPU has its own 8 MiB SDRAM on its own bus: IC5151 on the main CPU's `RZM`
data bus, IC5101 on the SUB's `RZD` bus, both at CS3 `0x0c000000` in their own address space
(**confirmed (manual)**, sheet 10-9, PDF 89). The main firmware zeroes `0x0c000000–0x0c1d4a2c`
at start-up and uses CS3 for its audio recorder; the SUB keeps its display resources there
(**confirmed (static)**, `0x20005300` scatter records). CS2 `0x08000000` is the shared aperture
through IC5001 (section 5). Reset releases: `RES` = `MNSRST` (main) and `DNSRST` (SUB), both from
IC4231 through isolation diodes; `NMI` is pulled up; `TRST` = `MNTRST`/`DNTRST`, also from IC4231
(**confirmed (manual)**, sheets 10-8/10-10).

### Boot flash IC4201 (main) and IC6211 (SUB)

Both are **EN25QH64A, 8 MiB**; the IS25LP128 (16 MiB) that earlier models assumed is not the
fitted part (**confirmed (manual)**, sheet 5-1). Main SPIBSC0 wiring on sheet 10-8: `RZM_SFLCK`
P9_2 (C8), `RZM_SFLSS` P9_3 (A6), **`RZM_SFLD0` P9_4 (B6)**, `SFLD1` P9_5 (C7), `SFLD2` P9_6 (A5),
`SFLD3` P9_7 (B5) (**confirmed (manual)**); the SUB uses the same balls for `RZD_SFL*` on IC6211.
The bootstrap runs XIP from `0x18000000`, copies its RAM loader to `0x20004000` and expands the
selected slot to `0x20005000` (**confirmed (static)**; the SoC boot-ROM mode itself was not
observed).

| IC4201 offset | Contents |
|---|---|
| `0x000000–0x010000` | bootstrap and RAM loader (64 KiB) |
| `0x010000` | main slot A: 4-byte expanded length, then LZSS stream |
| `0x3f0000` | Front CPU package (loader stream `+0x10`, program `+0x4000`) |
| `0x400000` | main slot B, same format |
| `0x7e0000` | alternate Front package |
| `0x7f0000` | 16-byte selector: an exact match of the B identity selects B, anything else A |

(**confirmed (static)**, RAM loader `0x20004374`, updater `0x2003f554`.) The selector does no
validity check and never falls back. Slot extents between the listed starts are **inferred**.
The SUB's flash uses the same `0x187f0000` identity and `0x18010000`/`0x18400000` banks for its
program and resources ([hardware.md](hardware.md#the-two-cpus-link-and-the-display-cpus-flash)).
Recovery: [backup-and-recovery.md](backup-and-recovery.md).

### EEPROM IC4211 and RTC IC4521

IC4211 (GT24C128B, 16 KiB) is on the main CPU's RIIC0, nets `ECK`/`EDT` on P1_0 (A19) / P1_1
(C17), 7-bit address `0x50` (**confirmed (manual)** nets; **confirmed (static)** address). The
RTC is on `RTC_SCL`/`RTC_SDA` P1_2 (B18) / P1_3 (A18) with `RTC_IRQ` on P1_4 (B17) (**confirmed
(manual)**); RIIC1 is the matching controller (**inferred**). Calibration lives in two IC4211
regions read at boot; layout on [eeprom.md](eeprom.md).

### COMM FPGA IC5001 and RF FPGA configuration

IC5001 (MachXO2-1200) holds both CPUs' external bus nets (`RZM_*`, `RZD_*`), their interrupt
lines (`RZM_IRQO` P11_0, `RZM_IRQI` P2_7) and the `RFL_*` nets to IC9651 and `RBT_*` nets toward
the Arria (**confirmed (manual)**, sheets 10-9, 10-12, 10-14); the Arria's MSEL straps read
`10001` with nCE grounded ([open-questions.md](open-questions.md), claim 10), which the Arria V
Device Handbook (Intel document 683213, Table 94 "MSEL Pin Settings") decodes as **passive serial
(PS)** configuration with the standard POR delay (**confirmed (datasheet)**; `10000` would be PS
with the fast POR). That IC5001 reads
IC9651 and configures the Arria serially at power-up is **inferred** from the wiring; the manual
shows its package pins, not its logic (**unknown**). The main CPU writes IC9651 only during an
update, through its RSPI3 (`0xe800e000`) with ordinary serial-flash opcodes (**confirmed
(static)**, `0x2003bca8`). The expanded RF image carries a configuration-stream candidate from
offset `0x100000` (**inferred**).

### Front CPU IC101

R5F52103BDFM (Renesas RX), 64 pins on DISPLAY sheet 10-1 (PDF 81): `RES#` pin 6 = `FRES` from
main P1_5; `MD` pin 3 = `FINED`; `FLRXD`/`FLTXD` (pins 14/16) to the main CPU's `LTXD`/`LRXD`
(P3_1/P3_2); LED latches on `FSTB`/`FCK`/`FDAT`/`FOE`; touch on PE0–PE5; the encoders; and the
front key jack's `DOTK`/`DSHK` (**confirmed (manual)**). That IC101 therefore decodes the
operator's paddle is **inferred**: its firmware has not been read. The SUB CPU's `ESTA`/`EKEY`
are the external tuner's lines, not the paddle: the main CPU drives `ESTA` (low while tuning)
and reads `EKEY`, both through the SUB (**confirmed (static)**, section 6), and `KEYI_` is
an input to the SUB, the CW key the main CPU's break-in reads (**confirmed (static)**, section 6);
`RTKI`'s direction is not established (an independent static analysis, 25 Dec 2026). The main CPU raises `FRES` 10 ms into
start-up and waits 30 ms more before the panel handshake (**confirmed (static)**, `0x2004406c`).
Protocol: [front-panel.md](front-panel.md).

## 3. Reference, clocks and power

### Clocks

| Source | Nominal | Use |
|---|---|---|
| X4021, X6021 | 48 MHz | main / SUB CPU (`USB_X1`) |
| X2302 | 122.88 MHz | master sample clock, through IC2511 to both ADCs and the Arria (`SYS122M_*` nets) |
| X2401 | 10.0 MHz | internal reference for IC2301 ([hardware.md](hardware.md#clocks)) |
| [REF IN] | 10 MHz, about −10 dBm, 50 Ω | external reference, selected by `REFSEL` (main P4_8); default OFF |

(**confirmed (manual)**, parts list and Basic manual §13-5; the USB, LAN and FT601 crystals are
on [hardware.md](hardware.md#clocks).) The main CPU programs the ADF4002 by bit-banging
`REFCK`/`REFDT`/`REFLE` on P2_1 (K22) / P2_2 (F21) / P2_3 (G20) and reads lock on **`REFULK`,
P0_5 (AA9)** (**confirmed (manual)**, sheet 10-8). One clock serves both receivers
(**confirmed (manual)**, Technical Report Vol. 3).

**The PLL's dividers** (**confirmed (static)**, `0x200a6688`/`0x200a6700`, called from
`0x20045c14`, with the words at `0x2012f5cc`). The main CPU bit-banges four 24-bit words to the
ADF4002 in the datasheet's initialisation order: initialisation latch, function latch, then
**R = 125** and **N = 1536**. 10 MHz / 125 is an 80 kHz comparison frequency, and 80 kHz × 1536
is **122.88 MHz**, so the loop is programmed to hold X2302 at its marked frequency. The same R
serves the external 10 MHz reference. MUXOUT is set to digital lock detect, which fits `REFULK`.
The words leave in table order, once, at boot (**confirmed (static)**, `0x200a6700`; corrected
25 Dec 2026 from inferred). `0x200a6688` sends each one MSB first as a DMA-played sequence of
port writes: for every bit, `REFDT` set to the bit with `REFCK` low, then `REFCK` high; after the
24th bit, `REFCK` low, then a `REFLE` pulse to load the latch. That is the datasheet's serial
load.

**The latch words.** These are the ADF4002's configuration words, the values any replacement
firmware has to write to bring the master clock up; they are given here as chip settings, not as
firmware bytes. The words, in the order sent (**confirmed (static)**, the table at
`0x2012f5cc`), and their reading against the latch map of Analog Devices' ADF4002 datasheet
(the control bits, the R and N counts and the latch field names are all **confirmed (datasheet)** against the Analog Devices ADF4002 data sheet (Rev. D) — its reference-counter, N-counter and function-latch maps; the part has only the 14-bit R counter and the 13-bit N/B counter, no A counter; DB0 is the last bit clocked in):

| Order | Word | Latch (DB1:DB0) | Fields |
|---|---|---|---|
| 1 | `018093` | initialisation (`11`) | as the function latch below; loading it first is the datasheet's initialisation-latch method |
| 2 | `018092` | function (`10`) | DB2 counter reset 0 (normal); DB3 power-down 1 = 0; DB6:DB4 MUXOUT `001`, digital lock detect; DB7 phase-detector polarity 1 (positive); DB8 charge-pump output 0 (normal, not three-state); DB9 fastlock 0 (off), DB10 fastlock mode 0; DB14:DB11 timer 0 (unused with fastlock off); DB17:DB15 charge-pump current setting 1 = `011`; DB20:DB18 current setting 2 = `000`; DB21 power-down 2 = 0 |
| 3 | `0001f4` | R counter (`00`) | DB15:DB2 R = 125; DB17:DB16 anti-backlash pulse width `00` (2.9 ns); DB19:DB18 test-mode bits 0 (normal); DB20 lock-detect precision 0 (three consecutive cycles) |
| 4 | `060001` | N counter (`01`) | DB20:DB8 N (the 13-bit B counter) = 1536; DB21 charge-pump gain 0 (current setting 1 used throughout) |

The bits not named in a row are all zero and are left **undecoded** here. The charge-pump current
in milliamperes is **undecoded**: code `011` scales with the external `R_SET` resistor on the
chip's RSET pin, whose value is not read from the service manual for this page.

The sample rate itself, 122.88 MS/s, is
still **inferred** from this clock and the 1.92 MS/s I/Q rate
([signal-chain.md](signal-chain.md#receive)): the ADCs take it through IC2511, whose outputs
the manual leaves blank.

**The service manual leaves the clock interiors blank.** The MASTER CLOCK block on sheet 10-6
(PDF 86) and the Clock Distribution block on sheet 10-13 (PDF 93) are empty dashed boxes; block
sheet 8-3 gives a functional drawing, not divider values. The oscillator's control path and the
ADCLK944's outputs are therefore **unknown** (section 8); the ADF4002's dividers come from the
firmware instead (above).

**Reference trim.** The factory REF OSC stage transmits automatically at 50.100 MHz into a
counter through a 50 dB attenuator, target ±1.2 Hz, and is trimmed with DIAL then stored with
SET; stage 6 checks `ULKck` (**confirmed (manual)**, SM §4, sheet 4-6, PDF 17). The trim
voltage's route is open: `REFV` is drawn both as a control-DAC IC401 output and on SUB P8_8
(**unknown** which drives the oscillator).

### Supply tree

The manual draws 25 supply branches, on sheet 10-5 (PDF 85), 10-20 (PDF 100) and neighbours
(**confirmed (manual)**; voltages are the drawing's annotations, not measurements). The ones that
matter for control and safety:

| Rail | From | Producer | Control / load |
|---|---|---|---|
| unswitched DC supply | DC input | — | present whenever DC is connected; PA drains, MAIN J2001 pin 3, display J902 pins 10/11, `PDV` detector |
| +14V | unswitched supply | PA Q431 + Q432 | **`PWRS`** (main P3_12); RF, tuner, DIGI-SEL and BPF feeds |
| H4V | unswitched supply | IC1001 MP2224 | always on; 3.8 V annotation |
| H3R3V | H4V | IC1101 XC6230 | always on; both CPUs' I/O, flash, EEPROM |
| H1R18V | H3R3V | IC1251 ISL8023 | always on; both CPUs' cores (drawn 1.2 V) |
| F3R3V / USB3R3V | H4V | IC1141 / IC1131 XC6222 | `FPWS` (P5_10) Front CPU / `UPWS` (P8_11) USB codec side |
| AD3R3V / +1R1V | H4V | IC1161 XC6230 / IC1201 ISL8023 | `PWRS`: ADC supply / FPGA core (**inferred** load) |
| H3R3V backup | USA5V | IC1111 XC6222 + D1111 | `CAPONS` (P3_13); joins H3R3V (test point CP161) |
| +3R3V, +3R3TU | +14V | IC1051 TPS62110 | after the +14 V switch; tuner branch through EP1093 |
| USA5V / +8V | +14V | IC1301 / IC1401 TPS62110 | after the switch; 7.9 V on +8V |
| T8V / R8V | +8V | MAIN Q201/Q202, Q212/Q213 | **`TXS`** (P8_15) / **`RXS`** (P11_12) |
| RF T5V | T8V | RF IC3441 XC6209 | transmit-only; RF IC1091/IC3421 supply |

The rest (H2R5V, SD3R3V under `SDPWS`, +5V, MIC8V, ADC5V, −12V, +2R5V, +1R5V, and the front USB
VBUS through IC4171 under `USB1PENC`/`USB2PENC`) are on service manual sheet 10-5 and 10-8.

**The PA's Q431 switches only +14V.** The unswitched DC supply enters on MAIN J2001 pin 3 ahead
of Q431 and stays connected to the PA drain network in receive and in standby (**confirmed
(manual)**, sheets 10-5, 10-20). Q431 is **TJ50S06M3L** per the parts list; the circuit symbol
prints TJ90S04M3L, and the parts list, which the sheet tells the reader to follow, is taken as
the fitted part (**confirmed (manual)**, sheet 5-22 against 10-20).

**Standby keeps both CPUs powered.** H4V, H3R3V and H1R18V come straight off the unswitched
supply with no enable from either CPU, and both RZ/A1Hs take their I/O and core from them
(**confirmed (manual)**, sheet 10-5 and the CPU supply balls). What else stays live in standby
(SDRAM, COMM) and every ramp and hold-up time are **unknown**.

**`PDV`, the supply-present detector.** IC4361 (S-1009N30I, open-drain, pulled to H3R3V by
R4361) watches the unswitched supply through R4362/R4363 (56 kΩ / 22 kΩ) and drives **`PDV` on
main P2_0 (L21)** (**confirmed (manual)**, sheet 10-8). With the part's 3.0 V detection level the
divider gives a nominal trip near **10.6 V** of supply, before hysteresis (**inferred**). The
firmware waits up to 700 ms for P2_0 high at reset and qualifies the POWER key only while it is
high (**confirmed (static)**, `0x200471ec`, `0x200439d8`). The published supply range is
13.8 V ±15 %, **11.73–15.87 V** (**confirmed (manual)**, Basic manual §12-1).

### Power key, off and remote standby

- **`PWRK` is main P1_6 (A17), active low, IRQ6/GIC 38**, arriving from the display unit on
  J902 pin 23 (**confirmed (manual)**, sheets 9-1, 10-8; **confirmed (static)**, `0x20043a64`).
  The standby handler qualifies a press for a nominal 90 ms with `PDV` high (**confirmed
  (static)**); the operating manual's 2-second hold to switch off is a separate front-end rule.
- **Ordinary off** (`0x20043e4c`) persists the power flags, runs the shutdown calls, installs
  the "off" GPIO masks, clears the COMM control word (`CS2+0x2002`), lowers `RZM_IRQO` (P11_0)
  and enters a WFI loop (**confirmed (static)**, `0x20043b74`): a sleeping CPU on live rails.
- **Remote standby** (Network > Power OFF Setting) uses the same shutdown but **never executes
  WFI**: the main CPU keeps servicing the CI-V and LAN wake paths (**confirmed (static)**,
  `0x20044854`).
- **Start-up** (`0x20045b70`): "on" masks, `CS2+0x2002 = 0x8000`, the `FRES` sequence, then
  **`DRESD` (P4_2, P21) high**, 100 µs, and a wait for **`HSK1` (P0_4, AB9)** (**confirmed
  (static)**; nets **confirmed (manual)**). Both are part of an eight-signal bundle to the
  COMM-FPGA `IC5001` (`DRESD` ball D7, pulled down; `HSK1` ball D8, pulled up), so the handshake
  is with `IC5001`, not the display CPU (load resolved 27 Dec 2026, sheet 10-9). `DRESD` is not a
  regulator enable.
- **Forced reset**: `WRCSR = 0x5A5F`, `WTCNT = 0x5AFE`, `WTCSR = 0xA55F` then `0xA57F`: watchdog
  mode at P0φ/16384 from `0xFE`, overflowing after a nominal **1.024 ms** (**confirmed
  (static)**, `0x200434c8`). The watchdog block (WTCSR/WTCNT/WRCSR) is at `0xFCFE0000`. No
  periodically serviced watchdog has been established.
- **Overflow flag at boot**: early in application start the firmware reads **WRCSR bit 7 (WOVF)**
  to choose a boot path — a watchdog restart against a cold start — then writes `WTCSR = 0xA518`
  and `WRCSR = 0xA500` to clear the flag (**confirmed (static)**); in operation the registers read
  `WTCSR = 0x18`, `WRCSR = 0x1f` (**confirmed (emulator)**). This is distinct from the stored
  power flags the boot path may also read (section "Open questions").
- **A watchdog reset and the display CPU**: in the emulator a watchdog reset restarts the main
  CPU alone. Stock then boots but goes no further than idling with its operate flag at `0x10`,
  with WOVF still set because it never reaches the point where it clears it, while the display
  CPU runs on with the old mailbox contents. Resetting the display CPU too, and clearing the CS2
  RAM with it, brings the main CPU back to operate, and stock clears WOVF itself
  (**confirmed (emulator)**, 25 Dec 2026). So stock's restart path expects the display CPU to
  start again with it. The schematic explains why it does not in the emulator: both resets come
  from IC4231 (`MNSRST` main, `DNSRST` display, via diode-OR), but IC4231 trips on its own voltage
  detection only, and no software or watchdog path reaches `DNSRST` — the main CPU's only outbound
  nets here (`DRESD`/`HSK1`) dead-end at the COMM-FPGA `IC5001`. So a main-CPU watchdog reset
  cannot reset the display CPU, matching the emulator; the one residual is whether `IC5001`'s
  internal logic bridges those nets to a reset, which a schematic read cannot see (**confirmed
  (manual)**, sheets 10-8/10-10; 27 Dec 2026; [open-questions.md](open-questions.md#hardware)).

## 4. The RF path in hardware terms

Frequency plan and the FPGA's processing: [signal-chain.md](signal-chain.md). This section adds
parts and control hardware.

### Two receivers, direct sampling

Each receiver has its own chain from the tuner's antenna relays to its own ADC; **there is no
analogue first mixer or LO** (**confirmed (manual)**, block sheets 8-1/8-2, RF sheets
10-15…10-18; Technical Report Vol. 3 §01–02). Per receiver (A shown; B is identical with B-suffixed
nets):

1. TUNER antenna and receive relays → coax `RX_A` (W191, RF J1101).
2. DIGISEL-A or bypass (coax `DIGIA_IN`/`DIGIA_OUT`, W171/W151).
3. Preamp OFF / 1 / 2, optional 1.6 MHz HPF, mute (`PR*AS`, `HPFAS`, `RMUTAS`).
4. One of 13 BPF-A branches (`BA0AS`…`BA12AS`).
5. Switched **3 / 6 / 12 / 24 dB** pads (`AT3AS`…`AT24AS`) and the low-pass filters (fc 1.6 MHz
   low-frequency path, 60 MHz common).
6. Coax `ATRRF` (W111) → MAIN J8001 → PIN AGC attenuator → LTC6409 IC8101 → **LTC2208 IC8201**
   (B: `BRRF`, IC8601, IC8701).

| Branch | Labelled range (MHz) | Branch | Labelled range (MHz) |
|---:|---|---:|---|
| 0 | 0.03–0.499 (low-pass) | 7 | 8.00–10.999 |
| 1 | 0.5–1.599 (low-pass) | 8 | 11.00–14.999 |
| 2 | 1.60–1.999 | 9 | 15.00–21.999 |
| 3 | 2.00–2.999 | 10 | 22.00–29.999 |
| 4 | 3.00–3.999 | 11 | 30.00–60.00 |
| 5 | 4.00–5.999 | 12 | 50.00–54.00 (dedicated 6 m) |
| 6 | 6.00–7.999 | | |

(**confirmed (manual)**, block sheet 8-2, PDF 76; printed labels.) The firmware's receive-filter
masks use bits 2–14, one per branch, on the same edges (**confirmed (static)**, `0x200a59e8`,
table `0x2012add8`), and bit *n*+2 selects branch *n* (**confirmed (emulator)**, with the net
names; see "The control latches" below). Branch 11 also serves everything above 54 MHz.
At 50–54 MHz each band descriptor has a second mask, used for MAIN only while transmitting:
it sets b15, `BA12TXS`, in place of the receive mask's b14, `BA12AS`; SUB always takes the
receive mask (**confirmed (static)**, `0x200a5a24`; the receive b14 also **confirmed
(emulator)**).

**The band descriptor table** at `0x2012add8` has 31 entries of 20 bytes, one per frequency
class from 30 kHz to the 54,000,001 Hz sentinel (**confirmed (static/emulator)**, 26 Dec 2026).
Each entry selects the whole front-end filter set for its band:

| Offset | Width | Field |
|---|---|---|
| `+0` | u32 | lower band edge, Hz |
| `+4` | u16 | PA low-pass one-hot (`+0x99`) |
| `+6` | u16 | band-pass mask used while transmitting (`BA12TXS` at 50–54 MHz) |
| `+8` | u16 | receive band-pass mask, both receivers |
| `+10` | u8 | HPF flag (set from 1.8 MHz up) |
| `+11` | u8 | under-30-MHz path flag (`+0x90` b13/b14) |
| `+12` | u8 | DAC channel 10 value |

The receive band-pass sections `BA0`…`BA12` carry the band-plan boundaries of the branch table
above: lower edges 30 kHz, 0.5, 1.6, 2, 3, 4, 6, 8, 11, 15, 22 and 30 MHz for `BA0`…`BA11`, then
`BA12` for 50–54 MHz and `BA11` again above 54 MHz; the HPF is switched in from 1.8 MHz. These
are filter-bank boundaries, not per-unit calibration (**confirmed (static)**, table read; the
receive masks and the under-30 flag also **confirmed (emulator)**).

The
four pads sum to 45 dB, matching the operating manual's 0–45 dB in 3 dB steps (**confirmed
(manual)**, Basic manual §4-1); 3, 6, 12 and 24 dB are one bit each and the other steps set
them together (**confirmed (emulator)**). Preamp gains are nominally 12 and 20 dB (**confirmed
(manual)**). `ADDITHA/B` and `AD_PGAA/B` end at the
Arria's pins, but both RX-ADC blocks on sheet 10-12 are blank, so how IP+ reaches the converters
is **unknown**. The AGC voltages `AGCAV`/`AGCBV` come from IC9202/IC9201 (**confirmed (manual)**,
sheet 10-14); that they drive the PIN attenuators is **inferred**.

**DIGI-SEL.** Each unit has a CAT24C256 on its own I²C pair and two BU2099 expanders on a shared
`DSCK`/`DSDAT`/`DSRES` bus with strobes `DSTBA`/`DSTBB` (**confirmed (manual)**, sheets
10-22/10-23). Factory calibration ("DSEL ALL") takes about 50 minutes with both antenna sockets
empty (**confirmed (manual)**, sheet 4-7). The actuator law is **unknown**.

### The control latches and who drives them

On this radio the **SUB CPU drives the analogue control buses** (**confirmed (manual)**, sheet
10-10, PDF 90):

| SUB pin (ball) | Net | Destination |
|---|---|---|
| P10_0 / P10_1 (AB4 / AA5) | `MDAT` / `MCK` | shared data and clock: RF, PA and MAIN latches |
| P10_2 (Y6) | `MSTB` | MAIN IC411 |
| P10_3 (AB5) | `DSTB` | the control DAC **IC401** (R2A20169SA): its LD load strobe, with DI←`MDAT` and CLK←`MCK` (sheet 10-4, PDF page 84). The DIGI-SEL units take their own strobes `DSTBA`/`DSTBB` — distinct nets, not this one (**confirmed (manual)**) |
| P10_4 (N19) | `PSTB` | PA IC941: low-pass groups `L1S`…`L7S` |
| P10_5 / P10_6 (N20 / N21) | `RSTB1` / `RSTB2` | RF IC1201/IC1202 (routing, split, B pads) / IC1203 (A mute, A pads) |
| P10_7 (M22) | `RSTB3` | RF IC2502/IC2503: `BA0BS`…`BA12BS` |
| P10_8 (J21) | `RSTB4` | RF IC3502/IC3503: `BA0AS`…`BA12AS`, `BA12TXS` |
| P10_9 (J20) | `RSTB5` | RF IC3504: preamps, `POF` A/B, squelch and split selection |
| **P9_0 (AB2)** | **`DRESL`** | output enable of the RF and PA 74HC4094s |
| P2_0–P2_3 / P2_4 / P2_5 / P2_6 | `TSTB1–4` / `TCLK` / `TDAT` / `TOE` | TUNER IC2811–IC2841 (BU2092), a separate bus |
| P10_10 / P10_11 | `MPSA` / `MPSB` | IC501 (TC74HC4052) analogue multiplexer select |

**`DRESL` is not `DRESD`.** `DRESL` is SUB P9_0, carried to RF (W303 pin 3) and PA (W301 pin 16);
`DRESD` is main P4_2. They are different nets (**confirmed (manual)**, sheets 10-8/10-10).
**And `DRESL` is an output enable, not a clear**: the 74HC4094's OE only floats the outputs; the
storage register keeps its contents (**confirmed (manual)**, datasheet). What the relay drivers
see while the outputs float depends on pull resistors not read here (**unknown**).

**How the SUB CPU clocks `MDAT`/`MCK`** (**confirmed (static)**, display image `SUB:0x2005f558`,
`SUB:0x2005f494`, `SUB:0x2005f5c4`). The bus is not a serial peripheral: the SUB builds a RAM
waveform of port-10 set/reset operations and lets **DMA channel 0** play it into PSR10
(`0xfcfe3128`), paced by an MTU timer. Each bit is two operations: a masked write of P10_0/P10_1
that sets the data level on `MDAT` (P10_0) with `MCK` (P10_1) low, then a masked `MCK`-high
write. Bits go **MSB first**; a transfer ends with both lines low and two route-specific latch
operations, so an *n*-bit transfer is 2*n*+3 DMA words. Before starting, the SUB cleans the
waveform's cache lines in 32-byte steps with a barrier after each, writes the idle PSR10 value,
programs DMA0 (source the waveform, byte count four per word), resets the timer, enables DMA0 and
starts the timer. The end of the transfer raises DMAINT0, GIC 41, whose handler (`SUB:0x2005f7ec`)
only clears channel 0's end state for a small ring worker (**confirmed (static)**; this is the
interrupt earlier pages called a mailbox doorbell). The fields it serialises come from the shared aperture
([firmware-implementation.md](firmware-implementation.md#main--display-cpu-over-cs2)): seven
low-mask fields `CS2+0x90…+0x9a` (widths 16, 8, 16, 16, 8, 8, 8 bits, dirty bits 0–6, one field
per call, lowest bit first, never merged into one record), then twelve high-mask channels sent
as **12-bit words: high nibble the 4-bit bit-reversal of (channel + 1), low byte the datum**,
checked for all twelve channels. Which field reaches which 74HC4094, and in what bit order, is
settled below; which strobe pin the SUB pulses to end each route has not been read in its code
(the field-to-chip agreement below implies it), and the BU2092 tuner chain's bit order and the
trigger period are **unknown**.

**What each latch output drives** (**confirmed (manual)**, sheets 10-4, 10-15 to 10-17 and 10-21,
PDF pages 84, 95–97 and 101). All nine 74HC4094s share `MDAT`, `MCK` and `DRESL`; IC1201–IC1203
reach their loads through 62783G drivers (IC1204–IC1206) wired output for output, the rest drive
their nets directly; IC941 runs from 3.3 V, the others from 5 V. "—" is an unused output.

| Chip | Strobe | Q1 | Q2 | Q3 | Q4 | Q5 | Q6 | Q7 | Q8 |
|---|---|---|---|---|---|---|---|---|---|
| RF IC1201 | `RSTB1` | `RANTBS` | `TRVRBS` | `RMUTBS` | `SPLTRS` | `AT3BS` | `AT6BS` | `AT12BS` | `AT24BS` |
| RF IC1202 | `RSTB1` (chained) | `HPFBS` | unnamed | `DSELBS` | `DSELAS` | — | — | — | `HPFAS` |
| RF IC1203 | `RSTB2` | `RANTAS` | `TRVRAS` | `RMUTAS` | `AT3AS` | `AT6AS` | `AT12AS` | `AT24AS` | — |
| RF IC2502 | `RSTB3` | — | — | `BA0BS` | `BA1BS` | `BA2BS` | `BA3BS` | `BA4BS` | `BA5BS` |
| RF IC2503 | `RSTB3` (chained) | `BA6BS` | `BA7BS` | `BA8BS` | `BA9BS` | `BA10BS` | `BA11BS` | `BA12BS` | — |
| RF IC3502 | `RSTB4` | — | `SPLONS` | `BA0AS` | `BA1AS` | `BA2AS` | `BA3AS` | `BA4AS` | `BA5AS` |
| RF IC3503 | `RSTB4` (chained) | `BA6AS` | `BA7AS` | `BA8AS` | `BA9AS` | `BA10AS` | `BA11AS` | `BA12AS` | `BA12TXS` |
| RF IC3504 | `RSTB5` | `POFBS` | `PR1BS` | `PR2BS` | `POFAS` | `PR1AS` | `PR2AS` | `ASQLS` | `SPLOFS` |
| MAIN IC411 | `MSTB` | `SPONBS` | `SPONAS` | `PHONS` | `ISPBS` | `ANTS` | `AMS` | `NASBS` | `PW2FBS` |
| PA IC941 | `PSTB` | `L1S` | `L2S` | `L3S` | `L4S` | `L5S` | `L6S` | `L7S` | — |

**Which field drives which chip** (**confirmed (static)**, export `0x200a68e4`; **confirmed
(emulator)**). The main CPU's export writes one field per strobe group, in this order, and then
the twelve DAC channels:

| CS2 field | Width | Dirty bit | Strobe | Chips |
|---|---|---|---|---|
| `+0x90` | 16 | 0 | `RSTB1` | IC1201 (low byte), IC1202 (high byte) |
| `+0x92` | 8 | 1 | `RSTB2` | IC1203 |
| `+0x94` | 16 | 2 | `RSTB3` | IC2502, IC2503: SUB band-pass |
| `+0x96` | 16 | 3 | `RSTB4` | IC3502, IC3503: MAIN band-pass |
| `+0x98` | 8 | 4 | `RSTB5` | IC3504: preamps |
| `+0x99` | 8 | 5 | `PSTB` | IC941: PA low-pass |
| `+0x9a` | 8 | 6 | `MSTB` | IC411 |

(Corrected 25 Dec 2026: an earlier version of this page put `MSTB` before `PSTB`. That was
inferred from the field widths alone, which cannot tell two 8-bit fields apart; the export's
code, the write addresses logged in the emulator, and the contents each field takes all put
the PA low-pass field at `+0x99` and IC411 at `+0x9a`.)

**The DAC channels.** After the seven strobe fields the export writes the twelve control-DAC
channels (data bytes at `+0x9e`+channel, dirty mask at `+0x9c`, section 2). Two move with the
band: channel 10 (`+0xa8`) takes a per-band value, and channel 8 (`+0xa6`) changes as the MAIN
receiver crosses 30 MHz (**confirmed (emulator)**, 26 Dec 2026). What channel 8 sets, and the
source of its value, are **unknown**. These feed control DAC IC401 (transmit section below).

**Bit *n* of a byte drives Q(*n*+1), and the high byte of a 16-bit field goes to the chained
chip.** Of a 16-bit field the low byte belongs to the first-named chip of the pair and the high
byte to the chip chained after it (IC1202, IC2503, IC3503). This is established by the
agreement of three independent readings: the export's field layout in the code, the bits the
emulator saw each control set, and the net names in the table above. Every control exercised
lands on the output whose net names it:

| Control (emulator) | Field and bits | Output by the rule |
|---|---|---|
| MAIN ATT 3 / 6 / 12 / 24 dB | `+0x92` b3 / b4 / b5 / b6, set together for the other steps | IC1203 Q4–Q7, `AT3AS`…`AT24AS` |
| SUB ATT 12 dB | `+0x90` b6 | IC1201 Q7, `AT12BS` |
| SUB / MAIN HPF | `+0x90` b8 / b15 | IC1202 Q1 `HPFBS` / Q8 `HPFAS` |
| SUB / MAIN DIGI-SEL | `+0x90` b10 / b11 | IC1202 Q3 `DSELBS` / Q4 `DSELAS` |
| SUB / MAIN under-30-MHz path | `+0x90` b13 / b14 (set below 30 MHz, cleared above) | IC1202 Q6 / Q7, the two outputs the drawing leaves unnamed (**confirmed (emulator)**, 26 Dec 2026; the band descriptor's `+11` flag, section 4) |
| Dual watch on | sets `+0x90` b3 and `+0x96` b1, clears `+0x98` b7 | IC1201 Q4 `SPLTRS`, IC3502 Q2 `SPLONS`, IC3504 Q8 `SPLOFS` |
| Preamps off (`+0x98` = `0x89`) | b0, b3, b7 | IC3504 Q1 `POFBS`, Q4 `POFAS`, Q8 `SPLOFS` |
| MAIN P.AMP 1 / 2 (`0x91` / `0xa1`) | b3 cleared; b4 / b5 set | Q4 `POFAS` off; Q5 `PR1AS` / Q6 `PR2AS` |
| SUB P.AMP 1 | `+0x98` b1 | IC3504 Q2 `PR1BS` |
| Band-pass section BA*k* | `+0x94` (SUB) or `+0x96` (MAIN), one-hot bit *k*+2 | IC2502/IC3502 Q3 = `BA0`, through IC2503/IC3503 Q7 = `BA12` |
| PA low-pass | `+0x99`, one-hot: `01` at 1.8 MHz, `04` at 7 MHz, `08` at 14 MHz | IC941 Q1 `L1S`, Q3 `L3S`, Q4 `L4S` |
| AM | `+0x9a` b5 (`0x07` → `0x27`) | IC411 Q6 `AMS` |
| ANT2 (CI-V `12 01`; first seen with the transverter interlock bypassed, since with the transverter sense idle) | `+0x9a` b4 cleared (`0x17` → `0x07`) | IC411 Q5 `ANTS` |
| RX-ANT (CI-V `12 01 01`, likewise) | `+0x92` b0 set (`0x04` → `0x05`) | IC1203 Q1 `RANTAS` |
| Transverter on (state injected) | `+0x92` b1 set and `+0x9a` b4 cleared; both restored when it goes off | IC1203 Q2 `TRVRAS`; IC411 Q5 `ANTS` |

So the `A` nets are the MAIN receiver's and the `B` nets the SUB receiver's. The resting
values (`+0x98` = `0x89`, IC411 = `0x07`, `+0x92` = `0x06` with no attenuation) are the stock
firmware's defaults, not per-unit calibration. What their other set bits do electrically (for
example `TRVRAS` and `RMUTAS` in `0x06`) depends on the drivers' polarity, which is still
**unknown**. Bits 13 and 14 of `+0x90`, set at boot and once read as unused outputs, are the
SUB and MAIN under-30-MHz path: both are set below 30 MHz and clear above it, moving at the same
transition as the band descriptor's `+11` under-30 flag (**confirmed (emulator)**, 26 Dec 2026;
section 4). Their electrical effect still depends on the driver polarity. Two
of those resting values are most likely the transverter-on state (**inferred**): `+0x92` b1 and
IC411 b4 low are exactly what turning the transverter on sets in the emulator, IC411's `0x07`
was read while the emulator's transverter sense said "connected", and with the sense idle the
fields rest at `0x04` and `0x17`, as the ANT2 and RX-ANT rows show (25 Dec 2026). The
emulator also shows DIGI-SEL clearing the preamp, as the operating manual says, and the
attenuator and preamp bits as independent.

**Break before make** (**confirmed (emulator)**). A band change writes the PA low-pass field as
0, together with the new band-pass value, and writes the new one-hot value one or more service
passes later; a preamp change passes through `0x81` (every preamp output off) between the old
value and the new. The gaps seen, about 8–10 ms and 1.5–3 ms, are on the emulator's virtual
clock and are not radio timings; whether the relays need them is **unknown**. The PA low-pass
field (`+0x99`) tracks the **MAIN receiver's** band even on receive, not only on transmit: a MAIN
receive band change moves it like any other front-end field (**confirmed (emulator)**, 26 Dec
2026).

**The MAIN band-change sequence** (**confirmed (emulator)**, 26 Dec 2026; emulated times, not
radio timings). A MAIN band change goes out as: the new frequency words (section 3), then one
latch publication carrying the new band-pass value, the PA low-pass field at 0 and DAC channel 10;
about 2 ms later the RF command word `29200000`; about 4 ms the new PA low-pass one-hot value; and
about 35 ms the word `29000000` that ends the `29` pulse. The `29` pulse and the low-pass break
happen **only when the PA low-pass group changes**, not on every band step (the word `29` field is
in [firmware-implementation.md](firmware-implementation.md#3-receive-chain-control-dual-receiver)). A **SUB** band change is
smaller: it touches only the SUB band-pass field `+0x94` and `RSTB1` bits 8 and 13 (SUB HPF and
SUB under-30-MHz path), with no low-pass break and no `29` pulse.

### Transmit chain

| Stage | Parts | Sheet |
|---|---|---|
| Modulation and DPD | IC8901 Arria | 10-13 |
| DAC | IC9101 ISL5961, 14-bit | 10-13 |
| Filter and variable attenuation | MAIN filter, RF IC3421 BGA616 | 10-17 |
| Gain stage | RF IC1091 BGA616 → coax `YGR` (W181) | 10-15 |
| Pre-driver / drivers / finals | PA Q101 RD06HVF1 / Q201, Q202 RD15HVF1 / Q301, Q302 RD100HHF1C | 10-20 |
| Low-pass | PA relay groups under IC941 | 10-21 |
| Detection and tuner | PA → coax `PAO` (W101) → TUNER detectors, network and antenna relays | 10-24/10-25 |

(**confirmed (manual)**.) Rated 1–100 W, AM 1–25 W; 23 A at full power (**confirmed (manual)**,
Basic manual §11-1). Two RF feedback coaxes return to MAIN: **`RFMON`** from TUNER J1003 to MAIN
J8502 and **`PW2FB`** from RF J4051 to MAIN J8521 (selected through IC411) (**confirmed (manual)**,
sheet 9-1). That they carry the DPD feedback, the second for an IC-PW2, is **inferred**.

**PA low-pass groups**, each a relay pair: `L1S` 1.8 MHz (RL401/402), `L2S` 3.5–4.63 MHz
(RL351/352), `L3S` 5/7 MHz (RL251/252), `L4S` 10/14 MHz (RL151/152), `L5S` 18/21 MHz (RL301/302),
`L6S` 24/28 MHz (RL201/202), `L7S` 50 MHz (RL101/102) (**confirmed (manual)**, sheets 8-1,
10-21). Block sheet 8-1 repeats RL202 for `L6S`; sheet 10-21 settles it as RL201/RL202.

**Bias and set-points.** Control DAC IC401 (R2A20169SA) supplies `PDIDV`, `DID1V`/`DID2V`,
`FID1V`/`FID2V`, `POCV`, `DRIV`, `ICCV`, `REFV` and `BANDV`; PA IC151/IC251/IC351 buffer the
three bias groups (**confirmed (manual)**, sheets 10-4, 10-20). The firmware computes an RF-power
code and a drive code and posts them to the shared aperture at `CS2+0xa4`/`+0xa5` (**confirmed
(static)**, `0x200a68e4`); that the SUB CPU then loads them into IC401 as `POCV`/`DRIV` is
**inferred**. Those two codes are channels 6 and 7 of the twelve high-mask channels, which the
SUB sends as 4-bit-address, 8-bit-datum words on `MDAT`/`MCK` (above) (**confirmed (static)**);
the word shape fits a multi-channel serial DAC such as IC401, but the destination strobe and the
channel-to-output order are still **inferred**. Per-unit bias and power calibration is stored,
not reproduced.

**The ALC/APC loop is analogue.** NJM2058 IC2405/IC2407 sum the ALC, APC and protection signals
on sheet 10-6, and IC9501 (ADS7866, 12-bit) samples `DPALCL` for the Arria (**confirmed
(manual)**). Power control is a hardware loop around DAC set-points (**inferred** from the
topology); its limits are **unknown**. The firmware runs no ALC loop of its own: the main CPU's
ALC sample feeds only the meter and the display (**confirmed (static)**,
[firmware-implementation.md](firmware-implementation.md#power-supply-and-drive)).

### The PA current shunts are unequal

| Shunt | Value | Stage | Amplifier | Net to MAIN | Nominal law |
|---|---|---|---|---|---|
| R401 | **0.001 Ω** | finals | INA199A2 | `FIDL` → main P1_12 | 0.1 V/A |
| R411 | **0.01 Ω** | driver | INA199A2 | `DIDL` → main P1_14 | 1 V/A |

(Shunts and amplifiers **confirmed (manual)**, sheets 5-22, 10-20; pairing of IC401/IC411 to
R401/R411 by reference number **inferred**; the nominal law uses the INA199A2's 100 V/V gain
(datasheet) and ignores the MAIN buffer IC431, so it is **inferred**.) The two must not be
interchanged in any conversion.

### Protection sensors

| Quantity | Hardware | Reaches |
|---|---|---|
| Supply voltage | PA `PVDL` → MAIN `VDL` | main P1_11 (AN3) |
| Final / driver current | R401/R411, INA199A2, IC431 | main P1_12 (AN4) / P1_14 (AN6) |
| Tuner power / SWR | TUNER IC1901 `TPWRL` / `SWRL` | main P1_9 (AN1) / P1_10 (AN2) |
| Forward / reflected | TUNER IC351, MAIN IC421 `FORLP`/`REFLP` | SUB P1_8 `FORL` / P1_9 `REFL` |
| ALC / reflected level | `ALCL_` / `REFLVL_` | SUB P1_10 / P1_11 |
| Impedance / phase | TUNER IC1701 `IMPI` / `PHASEI` | main P9_0 / P9_1 |
| PA temperature | R451 NTCG16 (33 kΩ NTC) with R452 1 kΩ → `THML` | MAIN; drawn 0.3 V at 25 °C |

(Nets **confirmed (manual)**, sheets 10-4, 10-8, 10-10, 10-20, 10-24.) The firmware samples ADC
channels 1, 2, 3, 4, 6 and takes channel 3 as the supply (**confirmed (static)**, `0x200a4d04`);
with AN0–AN7 on P1_8–P1_15, channel 3 is `VDL` (**inferred**, as is every channel-to-net pair).
Temperature does not come from the main ADC (**confirmed (static)**); a route from `THML` through
IC501 to the SUB CPU is **inferred**. The drawn operating point is not a temperature law.

**Firmware protection, as designed** (all on the main CPU, **confirmed (static)**):

- **Thermal** (`0x20034a84`, about once a second and on every T/R edge): **reduced power** at
  raw ≥ 706 (clears ≤ 639), **transmit inhibit** at ≥ 772 (clears ≤ 706); both transitions
  unkey. The thresholds and their hysteresis come from the 14-row ROM table `0x20118e8e`, which the
  evaluator reads through the literal at `0x200358a4`
  ([firmware-implementation.md](firmware-implementation.md#power-supply-and-drive)). In the
  emulator, sensor values injected on either side of each threshold set and cleared the
  reduction and the inhibit as the table predicts, and the inhibit unkeyed the radio, set the
  power code to 0 and refused a new key (**confirmed (emulator)**); the injected values are not
  thresholds (corrected 25 Dec 2026). Counts are not degrees.
  The fan latches on at ≥ 157 and off below 138, rising to a maximum command by interpolation;
  the main CPU posts the fan command to `CS2+0x84` for the SUB (`FANV_` on SUB P8_10, then
  IC1021) (route **inferred**). The SUB copies the four 16-bit words `CS2+0x82/+0x84/+0x86/+0x88`,
  in that order, into its PWM timer registers `0xfcff50e8/ea/ec/ee` (**confirmed (static)**,
  `SUB:0x2005ea9c`), so the fan command is the second PWM word; which PWM output is `FANV_`, the
  timer's period and divider, and the duty-to-volts law are **unknown**.
- **Where the thermal reading comes from.** The raw input the thermal routine reads
  (`0x206d7f36`) is the fifth of eight 16-bit values the SUB publishes at `CS2+0x68…+0x76`, which
  the main CPU copies to `0x206d7f2e…` (**confirmed (static)**, `SUB:0x20009de8`, `0x200a4c10`).
  This confirms that temperature reaches the main CPU through the SUB. The eight values are the
  SUB's ADC results (next item), and the thermal one is ADC channel 4 in mux phase 0
  (**confirmed (static)**); which net that is (and so whether it is `THML` through IC501) is
  still **inferred**. The first three values,
  `CS2+0x68`, `+0x6a` and `+0x6c`, are forward, reflected and ALC: values injected there appear
  in the main CPU's meter block only while keyed and do not follow the power request, so they
  are sensor inputs (**confirmed (emulator)**; that they come from `FORL`, `REFL` and `ALCL_` is
  **inferred** from the nets above).
- **The SUB's ADC driver** (**confirmed (static)**, the display CPU's firmware, version 1.45).
  Init `SUB:0x2005e814` registers the ISR `SUB:0x2005e724` for GIC 170, the ADC's ADI, through
  `SUB:0x200612fc(170, isr)` and sets its priority with `SUB:0x20060260(170, 16)`. The scan
  `SUB:0x2005e728` reads ADDRA–ADDRD (channels 0–3) into `0x20261de8[0..3]` on every pass, and
  ADDRE and ADDRG (channels 4 and 6) into `[4]`/`[5]` in mux phase 0 or `[6]`/`[7]` in phase 1;
  it stores each result shifted right by 6. Its state is three bytes at `0x201e37f4`: a
  scan-done flag, the mux phase and a scan counter. At the end of a scan it writes ADCSR
  (`0xe8005860`) `0x40af`, leaving the interrupt enabled and the converter stopped, and sets the
  flag. The periodic routine `SUB:0x2005e950` restarts the scan with `0x60af` when it finds the
  flag set, so each scan completes before the next one starts. After eight scans the counter
  resets and the phase toggles: the ISR writes PSR10 (`0xfcfe3128`) with
  `0x4000000 | phase << 10`, which drives P10_10 to the phase. Channels 4 and 6 therefore each
  carry two inputs behind an external multiplexer selected by P10_10 (the multiplexer is
  **inferred**). The init routine also clears P10_11 once (`0x8000000`); the ADC code does not
  touch P10_11 again, and what it selects is **unknown**. The same init sets P1_8–P1_15 to AN0–AN7
  and starts the first scan with `0x60af`. The input-record
  builder `SUB:0x20009de8` copies `[0..7]` in order to `CS2+0x68…+0x76`, at `SUB:0x20009ed0`, a
  site inside the builder rather than a function (the routine before it, `SUB:0x20009da4`…
  `0x20009de4`, initialises the record and clears `+0x54`):

  | CS2 | Slot | ADC channel | Use on the main CPU |
  |---|---|---|---|
  | `+0x68`, `+0x6a`, `+0x6c` | 0–2 | 0–2 | forward (`FORL`), reflected (`REFL`), ALC (`ALCL`) |
  | `+0x6e` | 3 | 3 | `REFLVL` (SUB CPU AN3, ball AA18) |
  | `+0x70` | 4 | 4, phase 0 | thermal (`THML`, mux IC501 input X0) |
  | `+0x72` | 5 | 6, phase 0 | `FANI`, fan sense (mux IC501 input Y0) |
  | `+0x74`, `+0x76` | 6, 7 | 4 and 6, phase 1 | the two resistor-ladder key lines `EPAD1L`/`EPAD2L` (mux IC501 inputs X1/Y1), decoded by `0x2004b0ec` ([firmware-implementation.md](firmware-implementation.md#10-front-controls-and-display)) |

  The channel-to-net join is now read on the service manual (sheet 10-10 PDF page 90 for
  the SUB CPU's AN pins, sheet 10-4 PDF page 84 for the mux IC501, a TC74HC4052 selected by
  `MPSA`/`MPSB`): AN0–AN3 are `FORL`, `REFL`, `ALCL`, `REFLVL`; AN4 (ch 4) is the mux output
  `MP1XL` — `THML` in phase 0, `EPAD1L` in phase 1; AN6 (ch 6) is the mux output `MP1YL` —
  `FANI` in phase 0, `EPAD2L` in phase 1; AN7 is `ADRSV`. The former unknowns `+0x6e` and
  `+0x72` are `REFLVL` and `FANI`, and the two ladder-key lines `EPAD1L`/`EPAD2L` go to the
  [EXT KEYPAD] jack (sheet 10-18; **confirmed (manual)**).
- **The main CPU's ADC** (**confirmed (static)**, **confirmed (emulator)**), distinct from the
  SUB's driver above — the same register `0xe8005860`, but in the main CPU's own map. Stock
  programs it once, at `0x2009a36c`, writing ADCSR `0x20bf`: `ADST` set for a continuous scan of
  channels 0–7; while it runs, the readback reads `0xa0bf`. The stop routine `0x2009a378` writes 0.
  Its per-channel meter uses (Vd on channel 3, and so on) are in
  [firmware-implementation.md](firmware-implementation.md).
- **Supply foldback** (`0x20035acc`): a filtered `VDL` reading caps the power code; a ceiling,
  not a trip. Its knots are derived at start-up into `0x202001a0`; in the emulator it did not
  move the power code. It has two call sites — `0x20035ce0` (inside `0x20035b18`) and `0x20035e38`
  (inside `0x20035de8`) — both unconditional unless an early exit (b3 power 0 at `0x20035898`;
  `0x200358d4` == 1; `0x20047fb8()`/`0x20092830()` not ready; or the 128-cap `0x200358dc`+1 b2),
  with the `VDL`-threshold gating living inside `0x20035acc` itself. Both containing routines run
  only from the TX power-code **table builders** `0x20029520`/`0x200295f0` (gated by `0x20029454`),
  so the foldback is recomputed when the power-code tables are (re)built — on a band or mode change
  (**inferred**) — with **no live supply read and no periodic tick** (**confirmed (static)**;
  corrects the earlier "every recompute (key-down, power change, periodic recompute)" reading,
  which named a periodic tick that does not exist). The time-out timer (3–30 min) covers the front/CI-V latch only; sequencer and
  timer detail: [firmware-implementation.md](firmware-implementation.md).
- **Output-stage gate** (`0x200aa228`): drives **P8_15 = `TXS`** from the phase table and
  **P11_12 = `RXS`** from the routed enables, and drops the transmit enables when **P0_5
  (`REFULK`)** reads low or a ladder key line reads as held (`0x202006ee` bit 1) (pins **confirmed (static)**; that this switches T8V/R8V and that it is a
  reference-unlock interlock are **inferred** from the nets; polarities **unknown**). What it
  drops is the sequencer's output bits `0x16`: with `REFULK` low, `TXS` is never driven and the
  transmit meters stay off, as the emulator shows (**confirmed (static)** and emulator). The
  held-key case comes from the ladder line at `CS2+0x76`: `0x2004b0ec` sets `0x202014b9` bit 2,
  which sets `0x202006ee` bit 1; released, the ladder reads full scale (**confirmed (static)**,
  **confirmed (emulator)**). Measured from the key edge with TX Delay OFF, `RXS` drops about
  0.1 ms after `TRAS`/`FTRAS`, `TXS` rises at about 3.3 ms (about 3.8 ms after a mode change) and
  on unkey `TXS` drops at about 5.1 ms (about 2.1 ms in CW) and `RXS` rises at about 8.3–8.8 ms
  (**confirmed (emulator)**; the word-by-word order is in
  [firmware-implementation.md](firmware-implementation.md#key-and-unkey)).
- **SEND gate** (`0x200aa1a4`): drives **P8_13 = `TRAS`** (ball V4) and **P10_13 = `FTRAS`**
  (F20) from request bytes `0x20866df0`/`df2`, writing only bit 13 of PSR8/PSR10 (a zero request
  drives the pin **high**, any non-zero request **low**), and reads **P8_12 = `SENI`** (Y1) and
  **P10_12 = `FSENI`** (E21) into `0x20866df1`/`df3`; other pins on those ports are untouched
  (**confirmed (static)**, every request and sense pattern checked; balls **confirmed (manual)**,
  sheet 10-8). This settles the software side of the rear and front SEND lines, not their
  electrical polarity at the jack or any hardware lease. Both outputs assert together on the
  first pass with a transmit reason, before the TX delay, `TRAS` except when the reason is
  `SENI`'s (`0x0800`) and `FTRAS` except for `FSENI`'s (`0x0400`) (**confirmed (static)**; in
  the emulator, `SENI` high keyed with `FTRAS` asserted and `TRAS` not, and `FSENI` the reverse,
  **confirmed (emulator)**; settled 25 Dec 2026, formerly disputed between two static readings;
  [firmware-implementation.md](firmware-implementation.md#key-and-unkey)). A sense byte of 1 is
  the pin high; which level at the jack that is remains **unknown**.

**No firmware trip on SWR or current.** Outside the DPD adjust, which aborts on SWR, the firmware
has no SWR trip or foldback and no drain-current trip; the supply limit is a foldback, not a trip
(**confirmed (static)**, two independent static readings for SWR; [firmware-implementation.md](firmware-implementation.md#power-supply-and-drive)).
A bad load is therefore not dekeyed by the main CPU; in the emulator, keyed into SWR 2.0 and
into infinite SWR, it neither tripped nor folded back (**confirmed (emulator)**). Whether the analogue network or the FPGA
protects the PA, and at what level, is **unknown**.

## 5. Interface hardware

**Inter-CPU link.** The two RZ/A1Hs share no serial line; they exchange data through the CS2
aperture `0x08000000` behind IC5001, each polling with its own timers (**confirmed (static)**;
location inside IC5001 **inferred**). Field map: [firmware.md](firmware.md); the ordered
handshakes are in [firmware-implementation.md](firmware-implementation.md#main--display-cpu-over-cs2).
Three of those fields are hardware paths in all but name (**confirmed (static)**): the SUB
publishes **17 of its own input-pin levels** at `CS2+0x56…+0x66` (next section) and eight 16-bit
values at `+0x68…+0x76`; it applies the main CPU's GPIO and PWM outputs from the `+0x78` record;
and it forwards one auxiliary byte at a time (`CS2+0xb5`, flag `+0xb6`) out of its own **SCIF5**
(TDR `0xe800980c`, waiting on TDFE in SCFSR `0xe8009810`); nothing else in the display image reads the byte. SCIF5's peer is the **second USB CP2102 bridge
(IC7071)**: the SUB CPU's P8_14/P8_15 carry its serial lines `UDTXD2`/`UDRXD2` (service manual
sheets 10-10/10-11, PDF pages 90/91), so this one-byte-at-a-time output is the radio's transmit
toward the second USB CI-V/serial port — a SUB-side bridge, not any of the main CPU's ports
(**confirmed (manual)** for the net routing).

**Main CPU to the Arria.** Synchronous **SCIF1** carries the command words for **both**
receivers, four-byte bit-reversed words at a nominal 2 MHz (`SCBRR = 7`, P1φ/32); the sender
`0x2009e358` chooses the receiver with strobes **P2_9 (MAIN)** and **P2_11 (SUB)** in PSR2, P2_4
clocked as well, and reads use the sync lines P2_8 (`DCSAX`) and P2_10 (`DCSBX`) (**confirmed
(static)**, `0x2009f774`, `0x2009e358`; nets on P2_8/P2_10 **confirmed (manual)**). SCIF0 is
set up by `0x2009f774` and again at a second boot site `0x2009f9d4`, and cleared at shut-down by
`0x2009fb54` (**confirmed (static)**). Replies
come back on SCIF1 for MAIN and on **SCIF0 for SUB**: SCIF0 is SUB's reply channel and nothing
else, and it sent nothing in any emulator run (**confirmed (static)**, ISR `0x2009f3f8`;
**confirmed (emulator)** for its silence; answered 25 Dec 2026, formerly unknown). Corrected
25 Dec 2026: earlier versions gave SCIF1 to receiver A and SCIF0 to receiver B.
The rest of the DSP-named nets on sheet 10-8 (`DSPCK1–3`, `DSPR`, `DSPAX`, `DSPBX`, `DCSAR`,
`DCSBR`, `FPSX`, `FPDX`, `FRWT`) run to the Arria; which SCIF pin is which is **inferred**. The
scope and range writes use **RSPI3**; the scope-port nets `SCPCK`/`SCPSS`/`SCPR`/`SCPX` sit on
P5_0–P5_3 with **`SCPSEL` on P5_4**, and the firmware's receiver-bank select is PSR5 bit 4
(**confirmed (manual)** nets; **confirmed (static)**, `0x200a8974`; the pairing **inferred**).
SCIF2 is initialised by the same routine but has no identified peer (**unknown**). Protocol:
[../common/links/fpga-link.md](../common/links/fpga-link.md).

**Audio.** SSIF0/1/3/4/5 are slaves (two 32-bit slots of 24-bit data, nominal 96 kframe/s),
started on `FRM` (P4_5) (**confirmed (static)**, `0x20089ad0`). The serial nets, with the
pins the firmware sets up (**confirmed (manual)**, sheet 10-8, PDF page 88, ball numbers for the
324-ball package; **confirmed (static)** for the pin functions):

| Net | Pin (ball) | CPU function | Other end: RF FPGA IC8901 ball (sheets 10-13/10-14) |
|---|---|---|---|
| `BCLK` | P4_4 (M21) | SSISCK0 | T7, out of the FPGA |
| `FRM` | P4_5 (M20) | SSIWS0 | U3, out |
| `DX_AF` | P4_6 (L22) | SSIRxD0 | V1, out |
| `DR_MOD` | P4_7 (L20) | SSITxD0 | AC16, in |
| `DX_FMT` | P4_10 (J22) | SSIRxD5 | R3, out |
| `DX_IF` | P4_14 (G19) | SSIRxD3 | J2, out |
| `DR_PLY` | P4_15 (F22) | SSITxD3 | Y18, in |
| `DX_REC` | P10_14 (D22) | SSIRxD1 | T1, out |
| `DX_MIC` | P8_14 (Y2) | SSIDATA4 | T2, out |

Corrected 25 Dec 2026: earlier versions put `DX_IF` on P4_12, `DR_PLY` on P4_13 and `DX_REC` on
P4_15. P4_12 and P4_13 carry no net; each goes only to a test point (CP4001, CP4002) with a 47 kΩ
pull-down, and the firmware leaves them unconfigured. **The RF FPGA is the clock master**: it
drives `BCLK`, `FRM` and `MCLK` (W2), and every SSIF is a slave on those clocks, routed by SCUX
([firmware-implementation.md](firmware-implementation.md#7-usb-and-audio)). That the FPGA drives
them is read from the direction of the off-sheet connector arrows (**inferred**; 22 Ω series
resistors sit at both ends). SSIF0 carries LAN AF in and modulation out, SSIF3 LAN IF in and
playback out, SSIF1 the recorder (**confirmed (static)**).

**The AK4621 talks to the FPGA, not the CPU** (**confirmed (manual)**, sheet 10-7, PDF page 87).
It shares `MCLK`, `FRM` (LRCK) and `BCLK` (BICK). It takes speaker audio on `FPX_SPK` from FPGA
ball M2 and returns its ADC (the microphone) on `FPR_MOD` to ball K3. `DX_AF` and `DR_MOD` do not
reach it. The same clocks feed IC3301 (sheet 10-7) and the PCM1754 IC9202 (sheet 10-13), whose
data lines are not traced here. The AK4621 (speaker AF, modulation) and the two PCM1754s ([USB 1]
and ACC AF) are distinct from the ISL5961 and PCM2901 (**confirmed (manual)**, 10-7).

**[USB 1].** TUSB2046 hub → PCM2901E audio, and two CP2102 bridges (**confirmed (manual)**, sheet
10-11). The first bridge's data lines `UDTXD1`/`UDRXD1` reach the main CPU (P5_6, P1_7/P5_7),
which runs USB CI-V on **SCIF6** (`0xe800a000`). Its modem lines `USSPD1`/`USKI1`/`USSENI1`, and
all of the second bridge's (`UDTXD2`/`UDRXD2`/`UDRES`, `USSPD2`/`USKI2`/`USSENI2`), go to the
**SUB CPU** (**confirmed (manual)**, sheets 10-10/10-11; SCIF6 **confirmed (static)**). USB SEND
is read through the SUB CPU: the main CPU takes it from one of four SUB input pins, P3_3 or P3_0
for one port and P10_13 or P10_12 for the other, as the USB SEND setting chooses (**confirmed
(static)**, `0x200a42a0`; keying from P3_3's level **confirmed (emulator)**; section 6). The
four pins have now been traced to the bridges on sheet MAIN 8/11 (PDF page 91) and the SUB CPU
ball list on MAIN 7/11 (PDF page 90): both CP2102 bridges are symmetric — IC7051 `DTR` (pin 28) =
`USKI1` = SUB ball AA6 = **P3_3**, `RTS` (pin 24) = `USSENI1` = ball AB6 = **P3_0**; IC7071 `DTR`
(28) = `USKI2` = **P10_13**, `RTS` (24) = `USSENI2` = **P10_12**. `CTS`/`DSR` on both run to the
R7059/R7060 bias network, unused for USB SEND, so `DTR` (the `USKI` key line) and `RTS` (the
`USSENI` SEND line) match the naming and the emulator finding that P3_3 high = transmit
(**confirmed (manual)**). USB keying (CW, RTTY) is not traced. `UCLKS` (main P8_10, W2) links the
USB and [REMOTE] CI-V routes when set to Link (**confirmed (static)**, `0x20017b50`).

**[REMOTE].** Single-wire CI-V on **SCIF3** (`0xe8008800`) (**confirmed (static)**). The circuit,
from the jack to the CPU (**confirmed (manual)**: sheets 10-18, 10-15, 10-4, 10-11 and 10-8, PDF
pages 98, 95, 84, 91 and 88):
- **The path:** the jack, J4005, is on the RF unit. Its line `CIV` reaches MAIN through ferrite
  beads and small capacitors only, by way of J1401 and J251 pin 30.
- **Transmit:** `CTXD` (P8_8, ball V2) drives the line through an inverter in IC7001
  (74VHC04) and NPN Q7011, whose collector sits directly on `CIV`. That is open collector, not
  inverted overall. R7015 (100 kΩ) holds `CTXD` high so the transmitter stays off while the pin
  floats.
- **Receive:** the line is sensed through D7011 and R7011/R7012 by PNP Q7012, then another
  IC7001 inverter, onto `CRXD/CBSY`, which goes to P8_9 (V3, SCIF3's receive pin) and P4_11
  (H19). It is driven, not merely pulled up, and is not inverted relative to the jack.
- **Idle and pull-up:** with nothing plugged in, `CRXD/CBSY` sits high at 3.3 V (H3R3V). The
  bus's own pull-up is only the sensing chain, about 28 kΩ and a diode per channel.
- **Echo:** Q7011 pulls down the node that Q7012 senses, so the radio's own transmission
  comes back on `CRXD/CBSY` in hardware.
- **USB link:** a second identical channel (Q7001/Q7002) hangs on the same `CIV` node for the
  USB bridge's Link mode.

Corrected 25 Dec 2026: earlier versions put `CTXD`/`CRXD/CBSY` on P4_14/P4_11, but P4_14 is
`DX_IF`. Still open: whether the SHORT1005 jumpers CP7011/CP712 in Q7011's emitter path are
fitted (the circuit needs them), and whether H3R3V stays up in standby. SCIF3 is the REMOTE port, not an internal peer. Stock baud rows: 4800,
9600, 19200 and Auto (`BRR = 0xCF` for 9600 at P1φ 64 MHz) (**confirmed (static)**). CI-V use:
[civ.md](civ.md).

**[USB 2] (I/Q).** FT601Q fed by the Arria's 32-bit `U3_D00–31` FIFO bus with byte enables and
handshakes, BR24L16 IC9481 as its configuration EEPROM, X9401 30 MHz (**confirmed (manual)**,
sheet 10-14). It is invisible to both CPUs' USB controllers. Format: 1.92 MS/s, 16-bit I and Q,
one receiver at a time, bulk endpoints `0x84` (samples), `0x02`/`0x82` (CI-V commands, padded to
four bytes) (**confirmed (manual)**, *I/Q Output Reference Guide*). Enumeration and the
FT601's own configuration are **unknown** ([open-questions.md](open-questions.md), claims 1–2).

**Front USB host.** Cable W51 carries two host pairs, `USB1_HP/HM` and `USB2_HP/HM`, to the main
CPU's own USB ports (DP0/DM0, DP1/DM1, `VBUS0`/`VBUS1`), with VBUS from IC4171 (**confirmed
(manual)**, sheets 9-1, 10-8). The SUB CPU's USB pins are grounded.

**LAN.** LAN8710AI on **sheet 10-11 (PDF 91)**, X7401 25 MHz, four-bit MII to the main CPU:
`LAN_TXD0–3` P10_4–P10_7, `LAN_RXD0–3` P10_8–P10_11, clocks, `TXEN`/`RXDV`/`RXER`/`CRS`/`COL`,
`LAN_MDC` P5_9, `LAN_MDIO` P3_3, reset `LAN_RSTL` P10_15 (**confirmed (manual)**). R7415 (1.5 kΩ)
pulls `RXER`/`PHYAD0` low; the MODE/RMII strap pins share CPU MII nets, so their reset-time
levels are **unknown**. MAC: ETHER `0xe8203000`, IRQ 359, 16 + 16 descriptors of 1600-byte
buffers (**confirmed (static)**, `0x200f501c`). Protocol: [civ.md](civ.md) and
[../common/civ/rs-ba1.md](../common/civ/rs-ba1.md).

**SD and display.** SD is on SDHI0 (P11_4–P11_11) via cable W308, switched by `SDPWS`. The SUB
CPU drives the LCD through IC6301 (LVDS, cable W61) and a second RGB bus (`ELCD_*`) to the TFP410
for [EXT-DISPLAY] (**confirmed (manual)**, sheets 10-8, 10-10;
[../common/hardware/display.md](../common/hardware/display.md)).

### The external display ([EXT-DISPLAY]) and its limits

The question is whether replacement display-CPU firmware could drive [EXT-DISPLAY] (J6201) above
the 800×600 that stock offers (SET items `0152`/`0153`: on/off and 800×480 or 800×600,
[civ-set-items.md](civ-set-items.md)).

**The two buses are the two VDC5 channels, both 16-bit.** On sheet 10-10 (PDF page 90) every
`ELCD_*` data, clock and sync net leaves IC6001 through a 0 Ω resistor: `ELCD_R7–R3` on
P2_15–P2_11, `G7–G5` on P2_10–P2_8, `G4–G2` on P5_7–P5_5, `B7–B3` on P5_4–P5_0, `ELCD_CLK` P4_12,
`VS` P4_13, `HS` P4_14, `DE` P4_15 (**confirmed (manual)**). In the RZ/A1H pin list those are
LCD1_DATA15–0, LCD1_CLK and LCD1_TCON0–2: **VDC5 channel 1**, RGB565 (**confirmed (datasheet)**,
Table 1.6). The panel's `LCD_*` bus is P4_7–P4_0 and P11_0–P11_7 (data), P11_12–P11_15 (`DE`,
`HS`, `VS`, `CLK`), which are LCD0_DATA15–0, three LCD0_TCON pins and LCD0_CLK: **channel 0**,
also RGB565, to IC6301, an external DS90CF363B, not the chip's own LVDS block (**confirmed
(manual)**; the channel **confirmed (datasheet)**). P5_0–P5_7 are also the on-chip LVDS pins, so
Icom's DVI bus uses them up (**confirmed (datasheet)**, Table 1.6). `LCD1_DATA23–16` are not
wired, so channel 1 can only send 16 bits.

**The TFP410 (IC6201) is in I²C mode.** `ISEL/RST` is driven by `ELCD_RST` (P4_9) with a 4.7 kΩ
pull-up; `BSEL/SCL` and `DSEL/SDA` are `DVICK`/`DVIDT` on P1_0/P1_1, which are RIIC0's SCL/SDA;
`PD` is `DVIPD` (P2_7) and `MSEN/PO1` is `DVIMSEN` (P1_3), all pulled up to DVDD; `DKEN` and
`RESERVED` go to ground (DKEN through R6201); `EDGE/HTPLG` goes to ground through R6208; `VREF` is
tied to DVDD (3.3 V swing); `CTL1–3/A1–A3` are open (**confirmed (manual)**). With `ISEL` high the
chip takes its bus width, clock edge and power-down state from I²C registers, the open A pins make
its address `0111000x` (7-bit 0x38), and `EDGE/HTPLG` becomes the hot-plug input (**confirmed
(datasheet)**, TI TFP410 datasheet, Table 4-1 and section 6.6). Register `CTL_1_MODE` resets to
24-bit single-edge input, powered down (**confirmed (datasheet)**, section 6.6.5); what the stock
firmware writes is **unknown**. The 16 bits sit at the top of each colour byte of the 24-bit
input: `ELCD_R7–R3` on DATA23–19, `G7–G2` on DATA15–10, `B7–B3` on DATA7–3; DATA18 and DATA2
repeat R7 and B7, and the other low bits are grounded (**confirmed (manual)**). The clock is
`ELCD_CLK`, the VDC5's own LCD1_CLK, into `IDCK+`, with `IDCK−` grounded; there is no separate
oscillator (**confirmed (manual)**). (The 48 MHz "Fig.1" waveform on the same sheet is X6021, the
USB crystal, not this clock.)

**No DDC and no hot-plug.** J6201 pins 6 and 7 (`DDC_CLK`, `DDC_DAT`) and pin 16 (`HPD`) are
marked not connected; pin 14 (+5 V) is fed (**confirmed (manual)**, PDF page 90). The radio cannot
read the monitor's EDID or see it plugged in, and with `HTPLG` grounded the TFP410's hot-plug bit
reads 0. Its receiver-sense bit (RSEN, readable over I²C or on `DVIMSEN`) is the only presence
signal left (**inferred**). That is why the resolution is a menu choice: firmware has to pick a
mode blind.

**Limits in the chip.** The VDC5 panel clock is 87 MHz or less on either channel (**confirmed
(datasheet)**, Renesas RZ/A1H Group User's Manual: Hardware, R01UH0403EJ0700, Table 31.1 and Table
59.25, PDF pages 1777, 3367). The output raster may be set up to 1999×2035, each graphics plane
reads at most 1440×1440, and the line offset (stride) is a 15-bit byte count, up to 32,767 bytes
(**confirmed (datasheet)**, Table 31.1; section 33.2.51, PDF page 1919). Output formats are RGB888
(24-bit), RGB666 (18-bit), RGB565 (16-bit) and serial RGB888 (8-bit). The panel clock comes from
the video clock (VIDEO_X1 or DV_CLK), LCD0_EXTCLK or LCD1_EXTCLK, or P1φ, divided by 1–9, 12, 16,
24 or 32, or from the LVDS PLL (**confirmed (datasheet)**, section 31.4, section 38.2.7 and Table
38.5, PDF pages 1781, 2256, 2267). Divided by 1 or 4, the LVDS PLL gives a digital-RGB panel clock
of 23.44–87 MHz from a 9–30 MHz input (**confirmed (datasheet)**, section 40.5.1, Figure 40.3, PDF
pages 2277–2279). On IC6001 `VIDEO_X1` is grounded and `VIDEO_X2` open; the balls that carry
LCD0/1_EXTCLK (P5_8, P1_2, P1_5) are used for `RZD_CS2`, `RZD_IRQI` and a test point (**confirmed
(manual)**). That leaves P1φ divided down (64, 32, 21.3 MHz and so on, if the main CPU's P1φ = 64
MHz holds here), or the LVDS PLL fed from P1φ for any rate in between (**inferred**). Which one
stock uses for the DVI channel is **unknown**. The on-chip RAM is 10 MiB in all
(0x20000000–0x209fffff) (**confirmed (datasheet)**, Table 1.1, PDF page 71).

**The TFP410 is not the limit.** It takes 25–165 MHz on `IDCK` (**confirmed (datasheet)**, TI
TFP410 datasheet, SLDS145D, section 5.5). Its 25 MHz floor matters only for small modes: 640×480
at 60 Hz (25.175 MHz) only just clears it.

**Conclusion (inferred).** The VDC5's 87 MHz pixel clock is the binding limit. Within it are
1024×768 at 60 Hz (65 MHz, VESA), 1280×720 at 60 Hz (74.25 MHz), 1280×800 at 60 Hz with reduced
blanking (71 MHz) and 1360×768 at 60 Hz (85.5 MHz). 1280×1024 at 60 Hz (108 MHz; 91 MHz reduced)
and 1440×900 (88.75 MHz reduced) are past it. The plausible ceiling is therefore **about 1280×800
or 1360×768, with 1024×768 and 1280×720 the safe choices** that nearly every monitor accepts. P1φ
undivided (64 MHz, or 66.67 MHz nominal) is within a few per cent of 1024×768's 65 MHz; the others
need the LVDS PLL as the clock. The 16-bit bus is not a resolution limit; it caps the picture at
65,536 colours, as now. The other costs are memory and drawing time. Stock keeps three 800×480
RGB565 buffers (768,000 bytes each, 2.2 MiB, `0x205b8000`–`0x207ea7ff`; [firmware.md](firmware.md))
in the 10 MiB. One 1280×800 RGB565 buffer is 2,048,000 bytes, three are 5.9 MiB; 1024×768 is 1.5 MiB
each, 4.5 MiB for three. Only about 2.1 MiB lies above stock's buffers, and what stock keeps in the
rest of the RAM is **unknown**, so a larger screen means double rather than triple buffering, or
buffers in the 8 MiB CS3 SDRAM, whose bandwidth the scope and waterfall already share and which
has not been measured. Scan-out bandwidth itself is modest: 1280×800×2 bytes at 60 Hz is 123 MB/s,
beside 46 MB/s for the panel. Drawing is the larger cost: the panel and monitor are separate VDC5
channels, so a monitor at its own resolution is a second screen to draw with OpenVG, two to nearly
three times stock's 384,000 pixels per frame. The cheap alternative, the panel's 800×480 buffer
shown unscaled in a larger raster, costs no drawing and no memory but adds nothing to see. Stock
does set channel 1 up as a live output of its own: the display CPU runs a dedicated channel-1 setup
path (`0x20018720`) that indexes a resolution-preset timing table (`0x20019410`) and programs the
channel through `0x2000f6a4` with the channel fixed at 1, giving it its own base (`0xfcff9400`) and
TCON descriptor (`0x2011e310`, against channel 0's `0x2011e2b0`), its control and format registers
written from a per-channel register block (indexed by channel, the writes masking off the top byte
so they are control words, not addresses). The resolution is taken from a configuration byte
(runtime `+0xed5`) that the boot settings-load copies from the EEPROM image — one of a five-byte
external-display group — plausibly SET > Display > External Display Resolution (800×480 / 800×600),
**inferred**, the menu or CI-V item not traced; the setup itself is **confirmed (static)**. What
that output shows is **answered (emulator)**: channel 1's GR2 plane (`0xfcff970c`) is written every
frame with the panel's own three operate-screen buffers (`0x205b8000` → `0x20673800` →
`0x2072f000`), so the main picture is a **mirror** of the panel, not a separately drawn image — and
channel 1 additionally runs three planes the panel channel does not (GR0 `0xfcff960c`, GR1
`0xfcff9d0c`, GR3 `0xfcff978c`; channel 0 uses only GR2), each triple-buffered and flipped every
frame, so the monitor shows the panel picture **plus overlay layers of its own**. No buffer larger
than the three 800×480 panel buffers exists anywhere, so the external raster is the 800×480 picture,
not a larger one. The run also settles the driver: 2,506-plus channel-1 accesses came from the
display CPU and none from the Main CPU, which has no VDC5 reference at all, so the external display
is driven entirely by the display CPU (**confirmed (emulator)**). What forcing the external-display
resolution setting does is still open — the menu or CI-V item behind the `+0xed5` byte is not pinned.

## 6. GPIO, MMIO, DMA and cable highlights

The service manual maps **all 712 CPU terminals**: 324 balls on each RZ/A1H and 64 pins on the
Front CPU (sheets 10-8, 10-10 and 10-1). The rows that matter are below; the rest are the
SDRAM buses (`RZM_*`/`RZD_*` on P6_0–P8_6), supplies, the trace ports
(`MTRD0–3`/`MTRCLK`/`MTRCTL`, SUB `DTRD*`) and the SUB's two RGB buses. JTAG nets end without a
connector: [../common/hardware/debug-access.md](../common/hardware/debug-access.md).

**Main CPU IC4001** (service manual sheet 10-8, PDF 88), beyond the EEPROM/RTC, boot-flash,
Front-serial, scope-port, audio, LAN, SD and USB-power pins already given in sections 2, 3 and 5:

| Pin (ball) | Net | Role |
|---|---|---|
| P0_0–P0_3 | straps | `0101`; P0_2 clock mode |
| P0_4 (AB9) / P0_5 (AA9) | `HSK1` / `REFULK` | start-up handshake / reference PLL unlock |
| P1_5 (C16) / P1_6 (A17) | `FRES` / `PWRK` | Front CPU reset / POWER key |
| P1_8 / P1_13 | `RZM_DREQ` / `RZM_WAIT` | COMM bus handshakes |
| P1_9–P1_12, P1_14 | `TPWRL`, `SWRL`, `VDL`, `FIDL`, `DIDL` | analogue inputs (section 4) |
| P2_0 (L21) | `PDV` | supply-present detector |
| P2_1–P2_3 / P4_8 | `REFCK`, `REFDT`, `REFLE` / `REFSEL` | ADF4002 programming / reference select |
| P2_4–P2_15, P4_0, P4_1, P4_3 | `DSP*`, `DCS*`, `FPSX`, `FRWT`, `FPDX` | Arria command links |
| P2_7 / P11_0 | `RZM_IRQI` / `RZM_IRQO` | COMM interrupts |
| P3_12 / P3_13 | `PWRS` / `CAPONS` | +14V switch / backup feed |
| P4_2 (P21) | `DRESD` | late start-up output |
| P5_5 / P5_10 / P8_11 | `SDPWS` / `FPWS` / `UPWS` | SD / Front / USB-codec supply enables |
| P8_10 (W2) | `UCLKS` | USB/REMOTE CI-V link |
| P8_12 (Y1) / P8_13 (V4) / P10_12 (E21) / P10_13 (F20) | `SENI` / `TRAS` / `FSENI` / `FTRAS` | rear and front SEND: inputs read, outputs driven by the SEND gate (section 4) |
| P8_15 / P11_12 | `TXS` / `RXS` | T8V / R8V switching |
| P9_0 / P9_1 | `IMPI` / `PHASEI` | tuner bridge. `0x20048214` reads PPR9 and copies P9_1 into bit 0 of the tuner byte `0x202b97b0+0x6a` always, and P9_0 into bit 1 only while `0x2020052b` is 0 (clearing `+0x6c` when it does); `0x2000901c` reads P9_0 alone (**confirmed (static)**; the names are the service manual's) |

**SUB CPU IC6001** (sheet 10-10, PDF 90), beyond the latch, tuner and sensor pins in section 4:
P3_1/P3_2 `ESTA`/`EKEY`; P3_6 `KEYI_`; P3_7 `RTKI`; P3_12/P3_13 `TRVI`/`TRVTS`; P4_10/P4_11
`EXRL1S`/`EXRL2S`; P8_8 `REFV`; P8_10 `FANV_`; P8_12/P8_14 `METAV_`/`METBV_`; P11_8–P11_11 `RTAD`,
`PSKAD`, `RTBD`, `PSKBD`; and the USB modem lines (**confirmed (manual)**).

**SUB input pins published to the main CPU** (**confirmed (static)**, `SUB:0x20009de8` →
`0x200a4c10`). The SUB copies 17 pin levels (PPR bits, 0/1, no polarity inversion) into
`CS2+0x56…+0x66` in this order: P1_7, P1_6, P3_0, P3_3, P10_14, P10_12, P10_13, P10_15, **P3_6
`KEYI_`**, **P3_7 `RTKI`**, **P3_12 `TRVI`**, **P11_8–P11_11 `RTAD`, `PSKAD`, `RTBD`, `PSKBD`**,
P0_4, **P3_2 `EKEY`** (nets for the named ones from sheet 10-10; the rest were not joined here).
The main CPU copies them to `0x206d7f1c…0x206d7f2c`. Each level is one bit the SUB reads from
its own port pin registers (PPR, at `0xFCFE3200 + 4n`, so PPR0 at `+0x00` and PPR3 at `+0x0c`):
of the named offsets, `+0x5e` is PPR3 b6 (`KEYI_`, the rear key, active low), `+0x5f` PPR3 b7
(`RTKI`, the FSK key in), `+0x60` PPR3 b12 (`TRVI`), `+0x65` PPR0 b4 (the external-tuner-present
sense) and `+0x66` PPR3 b2 (`EKEY`) (**confirmed (static)**; consistent with the pin order above,
which names the balls). These are the SUB's balls: equal port
numbers on the main CPU are different nets (SUB P3_12 is `TRVI`, main P3_12 is `PWRS`; SUB P0_4
is not the main CPU's `HSK1`). Where the main CPU's use of a level has been traced
(**confirmed (static)**; [firmware-implementation.md](firmware-implementation.md#key-and-unkey)):

- `TRVI` at `CS2+0x60` (the SUB's PPR3 bit 12, stored at `SUB:0x20009e7c`) is read active-low
  as "transverter connected", and while it (or the
  Transverter Function setting) is on the main CPU refuses antenna selection (`0x200a4568`,
  `0x2000bc48`; [firmware-implementation.md](firmware-implementation.md#3-receive-chain-control-dual-receiver)).
- P3_3, P3_0, P10_13 and P10_12 (`CS2+0x59`, `+0x58`, `+0x5c`, `+0x5b`) are the four USB SEND
  sources, read high = transmit (section 5; the high level **confirmed (emulator)** for P3_3).
- **P3_2 `EKEY`** (`CS2+0x66`) is the external tuner's input, into bit 0 of `0x20200578`
  (`0x20092a6c`).
- P0_4 (`CS2+0x65`) is a second external-tuner input: only while it reads 0 does the tuner code
  set two state bits (`0x200923a4`, `0x20092900`), and in the emulator only then do ATU commands
  go to an external (AH-type) tuner, so it acts as the external-tuner-present sense (**confirmed
  (emulator)**). Its net is **unknown**.
- **P3_6 `KEYI_`** (`CS2+0x5e`) is the CW key input, active low: the main CPU folds it into the
  break-in reason (`0x20034058`; [firmware-implementation.md](firmware-implementation.md#key-and-unkey))
  (**confirmed (static)**, **confirmed (emulator)**).

The rest are **unknown**, and so is the active polarity of each.

**SUB output pins driven for the main CPU** (**confirmed (static)**, `0x200a4b20` →
`SUB:0x20009f28`; corrected 25 Dec 2026: `CS2+0x7a…+0x80` are GPIO, not display state). Through
the `+0x78` record the main CPU sets seven SUB pins: `+0x7a` → P3_4, `+0x7b` → P3_5, `+0x7c` →
**P3_13 `TRVTS`**, `+0x7d` → **P4_10 `EXRL1S`**, `+0x7e` → **P4_11 `EXRL2S`**, `+0x7f` → P8_9 and
`+0x80` → **P3_1 `ESTA`**, which is held low while the external tuner tunes (`0x2009245c`).
With no transverter, neither `TRVTS` nor `EXRL1S` moves in transmit (**confirmed (emulator)**;
corrected 25 Dec 2026: an earlier run saw both rise while keyed, but there `TRVI` at `CS2+0x60`
read 0, which the main CPU takes as "transverter connected"). `EXRL1S` and `EXRL2S` are both
low while one inhibit bit is set and are otherwise complementary, from one transmit setting
(`0x2009fcb8`); what the two relays switch is **unknown**. `EXRL2S` is **not** a transverter-only
line (corrected 26 Dec 2026): its source `0x20866d74+0x686` goes non-zero on every key-down, so
with the transverter off `EXRL2S` rises on each key-down and falls about 8 ms after unkey, in all
modes (**confirmed (emulator)**). `EXRL1S` was the complement an earlier run saw stay put in
transmit, so whether it too moves on the key is **unknown**.

**MMIO in use on the main CPU** (**confirmed (static)**), beyond the controllers named above:
SPIBSC0 `0x3FEFA000`; BSC `0x3FFFC000`; PL310 `0x3FFFF000`; GIC `0xE8201000`/`0xE8202000`; DMAC
`0xE8200000`; SCIF2 `0xE8008000`; SCI `0xE800B800`; RIIC0/1 `0xFCFEE000`/`E400`; SDHI0
`0xE804E000`; ADC `0xE8005800`; SCUX `0xE8209700`; OSTM `0xFCFEC000`; MTU2 `0xFCFF0000`; CPG/WDT
`0xFCFE0000`; GPIO `0xFCFE3000`. VDC5 and the graphics engine belong to the SUB CPU, as do the
PWM timer words at `0xFCFF50E8`–`0xFCFF50EE`, SCIF5 at `0xE8009800` and the DMA0 waveform player
for the latch bus (section 4) (**confirmed (static)**). Both images carry indexed baud tables
for their serial channels (main `0x2012f4c8`, SCIF0–7 then SCI0/1; SUB `SUB:0x201a9c24`,
SCIF0–7); an entry proves the register address, not that the channel is used.

| DMA ch | Transfer | Use |
|---:|---|---|
| 1 / 2 | RSPI3 RX → RAM / dummy TX | scope rows (689 bytes) |
| 3 / 4 | SSIF0 RX / TX | LAN AF / modulation |
| 5 | SSIF1 RX | recorder |
| 8 / 9 | SSIF3 RX / TX | LAN IF / receive playback |
| 11 / 12 | SSIF4 RX / SSIF5 RX | mono analysis / two CPU consumers |

(**confirmed (static)**, `0x20089d28`, `0x200a862c`.) Audio halves are 576 bytes, 72 stereo
frames, 0.75 ms at the nominal rate. [hardware.md](hardware.md) reports channel 6 as the
recorder's copy into CS3; it was not re-derived here. Interrupts: POWER GIC 38; Front SCI
351–353; ETHER 359; MTU2 local frame tick GIC 154; OSTM tick 134; scope 280/42/43. On the SUB:
DMAINT0 GIC 41 (the latch-bus DMA), the MTU2 tick GIC 154 and the ADC's ADI, GIC 170 (section 4).

**Cable and header highlights.** Section 9 of the service manual maps **44 cables and headers
(537 contact pairs)**, contacts numbered from each end, so pin 1 often meets pin 30. The ones that
matter for control and power:

| Cable | Ends | Carries |
|---|---|---|
| W303 | MAIN J201 ↔ RF J1301 | `RSTB1–5`, `DRESL`, `MCK`, `MDAT`; +3R3V, +8V, +14V |
| W304 | MAIN J251 ↔ RF J1401 | `SENI`, `TRAS`, `KEYI`, `RXS`, `T8V`, `AMOD`, `AAF`, `EALC`, `ALC`, `DRIVE`, `BANDV`, `METAV`/`METBV`, `DPGV`, `CIV`/`CIVE`, `EXRL1S`/`EXRL2S`, `TRVI`/`TRVTS`, ACC5V |
| W301 | MAIN J151 ↔ PA J701 | `PSTB`, `MCK`, `MDAT`, `DRESL`, `PWRS`; bias `PDIDV`, `DID1V/2V`, `FID1V/2V`; `FIDL`, `DIDL`, `PVDL`, `THML`; `START`/`KEY` (external tuner); +3R3V, +5V |
| W302 | MAIN J101 ↔ TUNER J1801 | `TCLK`, `TDAT`, `TSTB1–4`, `TOE`, `TCALV`, `IREFV`, `FORLP`, `REFLP`, `SWRL`, `TPWRL`, `IMPI`, `PHASEI`, `ATNS`, `T8V`; −12V, +3R3V, +14V |
| W11 | MAIN J2001 ↔ PA J721 | pins 1–2 switched +14V, **pin 3 the unswitched supply**, 4–5 ground |
| W307 | MAIN J361 ↔ DISPLAY J902 | F3R3V, USA5V, unswitched supply, +8V; `LRXD`/`LTXD`, `FRES`, `PWRK`, `FSENI`, `FTRAS` |
| W305, W306 / W21, W31 | MAIN J601, J611 / J602, **J612** ↔ DIGISEL | DIGI-SEL bus / +3R3V, +14V |

(**confirmed (manual)**, sheets 9-1/9-2, PDF 79/80.) W71 takes `EKEY`/`ESTA`/+14V to the [TUNER]
socket; the RF coaxes are listed in section 4. The full contact lists, including the BPF
headers, the front-panel cables and the LCD's 40-way connector, are on service manual sheets
9-1 and 9-2. The PA sheet names W301's pins 28 and 30 `EKEY` and `ESTA` where the wiring sheet
says `KEY` and `START`. The inside view (sheet 2-2) labels the DIGISEL-A supply header J621; the
wiring and circuit sheets say **J612**, which is used here.

## 7. Failure behaviour and emergency stop

- **POWER is an input to the main CPU, not a switch.** The CPU and standby rails run off the
  unswitched supply whenever DC is connected, and switching off is a firmware sequence into a
  sleep loop (**confirmed (manual)** / **confirmed (static)**). POWER does nothing if the main
  CPU has hung, and is ignored while `PDV` is low. **The only reliable emergency stop is to
  remove the DC supply** (**inferred** from the supply tree).
- **The finals stay on the unswitched supply.** `PWRS` dropping +14V removes the +8V, +5V and
  +3R3V rails, so it removes T8V and the PA bias buffers' supplies (**inferred**), but `PWRS` is
  a main-CPU output. At reset an RZ/A1H pin reverts to an input, and `PWRS`'s pull resistor was
  not read (**unknown**).
- **Nothing established drops transmit if the main CPU dies.** The request gate, time-out
  timer, thermal policy and sequencer all run on the main CPU (**confirmed (static)**). The SUB
  CPU, which holds the latch buses, has no identified independent transmit lease. The 74HC4094
  and BU2092 outputs, the control DAC's set-points and the `CS2` power and drive codes all hold
  their last value (**confirmed (manual)** for the latches; **unknown** for the rest). A
  watchdog reset does not reach them: it is a power-on reset, so it tristates the main CPU's own
  pins but leaves the SUB-held latches, DAC set-points and `CS2` codes at their last value, so
  it is not shown to release bias, drive or relays.
- **A main-CPU reset tristates the T/R lines.** A watchdog reset is a power-on reset
  (RZ/A1H hardware manual R01UH0403, ch. 12, table 60.1 note 1), so every port returns to a
  high-impedance input: the main CPU's own `TXS` (P8_15), `RXS` (P11_12), `TRAS` (P8_13) and
  `FTRAS` (P10_13) drivers go high-impedance and the lines then sit at their board pull levels
  (**confirmed (manual)** that the reset tristates them; the resulting line direction is
  **inferred**, the pulls not read — item 6 below). So whether a main reset leaves the radio
  keyed is decided by the board pulls, not by a held driver; it is not a firmware dekey.
- **Hardware that acts without firmware:** the analogue ALC/APC/protection network around the
  last set-points and the IC4361/IC4231 supervisors (**confirmed (manual)** for presence). Their
  behaviour with frozen set-points is **unknown**.
- **Reference unlock blocks transmit**, through the firmware's check of `REFULK` in the
  output-stage gate (**inferred**; see section 4).
- **A stalled SUB CPU stalls the fan.** The main CPU posts the fan command only when the
  mailbox handshake byte is clear, so a stuck SUB consumer delays it (**confirmed (static)**,
  `0x200a4af8`). Whether the fan has a hardware default is **unknown**. The same applies to
  every analogue output: the GPIO and PWM record, the latch fields and the twelve DAC channels
  all reach hardware only through the SUB's import and its DMA waveform, and the main CPU's wait
  on several of those handshakes has no time limit (**confirmed (static)**; see
  [firmware-implementation.md](firmware-implementation.md#main--display-cpu-over-cs2)).
- **Service adjustments transmit.** Several TX/ID, tuner and reference stages key the radio
  automatically, and SET stores calibration (**confirmed (manual)**, SM §4; section 8).
- **The stock boot's safe state is staged.** Timed from reset in the emulator, stock releases
  `TRAS` and holds `TXS` low about 84 ms after reset, zeroes the PA low-pass, the APC and the
  drive about 248 ms after reset, and does not send its first RF command word until about 948 ms
  (**confirmed (emulator)**). So at boot the T/R lines are unkeyed and the drive is zero well
  before any RF word; a replacement should reach that state before its first word
  ([firmware-implementation.md](firmware-implementation.md#11-getting-started-replacement-firmware-work-on-the-ic-7610)).

## 8. Open questions

**Service stages, for reference.** SM §4 (sheets 4-1…4-7, PDF 12–18) lists **60 stages**: six
per receiver (gain and S-meter at 14.1515 MHz: −47 dBm with PRE OFF and PRE1, S9 at −73 dBm, S9+60
at −13 dBm), 42 TX/ID stages (bias currents, HF and 50 MHz power points, AM ratio, ALC, drive,
SWR2, ID-APC), two tuner `IREFV` stages, three reference stages and DSEL ALL (**confirmed
(manual)**). Entry: [eeprom.md](eeprom.md). No calibration values are reproduced.

**Resolved here** (the correction wins): boot-flash D0 is `RZM_SFLD0` on P9_4 (B6); `DRESL`
(SUB P9_0) and `DRESD` (main P4_2) are different nets, and `DRESL` is an output enable, not a
latch clear; the unswitched supply is distinct from the `PWRS`-switched +14V; the PA shunts are
unequal; the PHY is on sheet 10-11, not 10-8; Q431 is TJ50S06M3L, the DIGISEL-A header J612 and
`L6S` RL201/RL202; the flashes are 8 MiB EN25QH64A and the SDRAMs 8 MiB each, IC5151 main and
IC5101 SUB; P2_0 is `PDV` and P0_4 `HSK1`; `PWRK` is IRQ6, not IRQ5; SCIF3 is the [REMOTE] port,
not an internal peer; the Arria and ADCs are on MAIN, and there is no analogue first mixer.
[hardware.md](hardware.md) and [open-questions.md](open-questions.md) predate several of these.

**Answered 8 Dec 2026** (firmware study of Main 1.45 and the display image): the latch bus's bit
order and framing (MSB first, bit-banged by DMA0 into PSR10, 2*n*+3 words, 12-bit DAC-channel
words; section 4), formerly part of item 5; which SUB pins are read and handed to the main CPU
(17 levels at `CS2+0x56…+0x66`; section 6), formerly part of item 7; that the fan command ends
in a SUB PWM register and that the thermal reading arrives from the SUB (section 4); and the
software side of the `SENI`/`FSENI`/`TRAS`/`FTRAS` pins (section 4). The remainders stay below.

**Answered 25 Dec 2026** (static reading and the emulator): the order of the seven latch
fields, which field drives which chip, the bit-to-output rule and the chained pairs' byte split
(section 4), formerly part of item 5; and the ADF4002's dividers, R = 125 and N = 1536 for
122.88 MHz from 10 MHz (section 3), formerly part of item 1.

**Still open:**

1. **MASTER CLOCK (sheet 10-6)**: the interior is blank. The oscillator's control and the lock
   threshold need another source (the ADF4002's dividers are answered, section 3). The reference itself is settled as 10 MHz:
   block sheet 8-3's "30.0 MHz" is the USB 3 bridge's X9401 ([hardware.md](hardware.md)).
2. **RX-ADC (sheet 10-12)**: both converter blocks are blank. The fitted sample clock, the
   `ADDITHA/B` and `AD_PGAA/B` pin joins, and so how IP+ acts, are unknown.
3. **TX-DAC and Clock Distribution (sheet 10-13)**: both blank. The ISL5961's pin-level wiring
   and the ADCLK944's divider equations are unknown.
4. **COMM logic**: IC5001's CS2 implementation, its Arria configuration sequence and its reset
   and ready behaviour; the manual shows package pins only.
5. **Latch bus packing**: which strobe pin the SUB pulses for each route (implied, not read),
   the waveform's trigger period, and polarity for `MSTB`, `PSTB`, `RSTB1–5`; the tuner bus's
   bit order; the destination of `DSTB` and of the twelve DAC-channel words; who drives the
   DIGI-SEL strobes. (Bit order, word shape, field order, bit-to-output order and the chained
   pairs' byte split are now known; section 4.)
6. **Reset defaults**: the pulls on `DRESL`, `PWRS`, `TXS`/`RXS` and the latch inputs; what the
   PA does with frozen set-points; any independent dekey. A watchdog reset is now known to be a
   power-on reset that tristates every main-CPU pin (section 7), so for the T/R lines the open
   part is only the board pull levels, which decide whether a reset leaves the radio keyed.
7. **Sensor laws**: counts to volts, amps and degrees for `VDL`, `FIDL`, `DIDL`, `THML`,
   `TPWRL`, `SWRL`; the full ADC channel-to-net join; what the main CPU does with the rest of
   the 17 published SUB pin levels (`TRVI`, `KEYI_`, `EKEY`, P0_4 and the four USB SEND pins are placed,
   section 6) and of the eight SUB 16-bit values (the thermal one, and forward, reflected and
   ALC at `CS2+0x68`/`+0x6a`/`+0x6c`, and the two ladder key lines at `+0x74`/`+0x76`, are
   placed; each value's ADC channel and mux phase is known, section 4, but not its net); the net
   on SUB P0_4;
   which PWM output drives `FANV_`; the peer of the SUB's SCIF5.
8. **SWR and over-current protection in hardware**, and the analogue loop's limits. (The
   firmware has no such trip outside the DPD adjust, answered 25 Dec 2026, section 4.)
9. **Reference trim route**: which of IC401's `REFV` and SUB P8_8 `REFV` sets the oscillator.
   **Narrowed 27 Dec 2026 (emulator):** at operate the display (SUB) CPU's P8_8 reads a
   peripheral function in alt mode 6 (`PMC`/`PFC`/`PFCAE`/`PIPC` = 1, `PFCE` = 0) — not GPIO,
   not an input — whereas Main's P8_8 is `CTXD` (SCIF3 TX) in mode 7, so the display's P8_8 is a
   distinct peripheral, likely a timer/PWM output, which would make **SUB P8_8 the `REFV`
   driver**. Which peripheral exactly needs the RZ/A1H pin-function table for P8_8 alt mode 6
   (**uncertain**). See [open-questions.md](open-questions.md).
10. **Standby states**: which rails and parts beyond the three H rails stay live in ordinary
    off and in remote standby; ramps and hold-up; `PDV`'s real threshold with hysteresis.
11. **Boot-mode straps**: resolved — MD_BOOT0 = P0_0 (1), MD_BOOT1 = P0_1 (0), MD_BOOT2 = P7_0,
    which by Renesas Table 3.1 is **Boot Mode 3** (serial flash, SPI multi-I/O); the SUB CPU runs
    the byte-identical bootstrap off the same crystal, so its clock programming matches the main's
    (section 2). The one residual is that the P7_0/MD_BOOT2 strap (R4011) is not pixel-traced on
    the schematic, so that single strap is inferred from the table.
12. **USB 2**: the FT601's enumeration and the contents of IC9481.
13. **Measurements**: every clock, rail, reset width and gain figure on this page is a design
    value; none has been measured on a radio.

The wider list is on [open-questions.md](open-questions.md).

## Evidence

Every fact above carries its own mark and source in place; this table gathers them by section so
the provenance of each part can be seen at once. Where a section mixes kinds, the strongest
evidence for its central claims comes first. No claim on this page is from a radio.

| Claims | Source | Confidence |
|---|---|---|
| Board and IC census; part numbers, fitted EN25QH64A flashes, 8 MiB SDRAM per CPU (sections 1, 2) | SM parts lists (sheets 5-1…5-34) and circuits 10-8, 10-9 | confirmed (manual) |
| CPU clock straps and crystals; clock mode 1 from P0_2; boot mode 3 (serial flash) from MD_BOOT2/1/0 = P7_0/P0_1/P0_0 = 1/0/1 | SM sheets 10-8, 10-10; Renesas R01UH0403EJ0700 ch. 3, Table 3.1 | confirmed (manual) for the wiring; confirmed (datasheet) via Table 3.1 for clock mode 1 and boot mode 3; the P7_0/MD_BOOT2 strap itself inferred from the table (R4011 untraced on the schematic) |
| `FRQCR = 0x5035`/`FRQCR2 = 0x0001` at registers `0xFCFE0010`/`0xFCFE0014` (written from bootstrap code `0x1800008c`); the five clock rates Iφ 384, Gφ 256, Bφ 128, P1φ 64, P0φ 32 MHz from the mode-1 PLL×32 row at 48.00 MHz input; SUB runs the byte-identical bootstrap | Main 1.45 bootstrap; Renesas R01UH0403EJ0700, Table 6.3; timer `0x20005e54` | confirmed (static) for the register writes; confirmed (datasheet) for the rates |
| IC4201 layout: bootstrap, slots A and B, Front packages, selector at `0x7f0000` | RAM loader `0x20004374`, updater `0x2003f554` | confirmed (static); slot extents inferred |
| IC4211 on RIIC0 at `0x50`; RTC pins | SM sheet 10-8; settings driver | confirmed (manual) nets; confirmed (static) address |
| IC5001 nets to both CPUs, IC9651 and the Arria; IC9651 written only by the updater over RSPI3 | SM sheets 10-9, 10-12, 10-14; `0x2003bca8` | confirmed (manual); confirmed (static); IC5001's logic unknown |
| Front CPU IC101 pins and its reset timing | DISPLAY sheet 10-1; `0x2004406c` | confirmed (manual); confirmed (static) |
| Reference and sample clocks (section 3) | parts list, Basic manual §13-5, Technical Report Vol. 3 | confirmed (manual); the 122.88 MS/s rate inferred; the oscillator control path unknown |
| ADF4002 programmed with R = 125, N = 1536: 10 MHz → 122.88 MHz; MUXOUT = lock detect (section 3) | `0x200a6688`/`0x200a6700`, words at `0x2012f5cc`, decoded with the ADF4002 datasheet's register map; the IC-7610 Emulator session, icom-emu `notes/ic7610-rx.md` at `102def4`, §9 (`:290-304`) | confirmed (static) |
| ADF4002 latch words `018093` (initialisation), `018092` (function), `0001f4` (R = 125), `060001` (N = 1536) and their field decode (section 3) | words at `0x2012f5cc`, sent by `0x200a6700`; Analog Devices, ADF4002 datasheet, latch maps | confirmed (static) for the words; confirmed (datasheet) for the control bits and the R and N counts, inferred for the other field names (to be checked against the datasheet); charge-pump current in mA and the zero bits not named undecoded |
| The four words sent once at boot in table order, each MSB first with a `REFLE` pulse after 24 bits (section 3) | `0x20045c14` → `0x200a6700`, `0x200a6688`; the IC-7610 Emulator session, icom-emu `notes/ic7610-rx.md` at `a825b46`, §9 (`:367-373`) | confirmed (static) |
| Supply tree, `PDV` detector, standby, POWER key and off path | SM sheets 10-5, 10-8, 9-1; `0x200471ec`, `0x200439d8`, `0x20043a64`, `0x20043b74` | confirmed (manual) for nets; confirmed (static) for the firmware; trip voltage inferred; ramps and hold-up unknown |
| Watchdog block at `0xFCFE0000`; forced-reset arm (`0x200434c8`); app start reads WRCSR bit 7 (WOVF) to pick a boot path, then writes `WTCSR = 0xA518`, `WRCSR = 0xA500`; operate reads `WTCSR = 0x18`, `WRCSR = 0x1f` (section 3) | `0x200434c8`, 1.45; the operate register values from a run, 25 Dec 2026 | confirmed (static) for the arm and the WOVF-read boot path; the operate readings confirmed (emulator) |
| After a main-CPU watchdog reset alone, stock idles at operate flag `0x10` with WOVF set; resetting the display CPU and CS2 with it restores operate and stock clears WOVF; whether the board resets the display CPU with the main CPU unknown | an emulator run, 25 Dec 2026, stock Main and display images 1.45; reset nets from the service manual, sheets 10-8/10-10 | confirmed (emulator); the board's behaviour unknown |
| A watchdog reset is a power-on reset, so every main-CPU port returns to a high-impedance input: `TXS` (P8_15), `RXS` (P11_12), `TRAS` (P8_13) and `FTRAS` (P10_13) tristate and the T/R lines sit at their board pull levels; SUB-held latches, DAC set-points and `CS2` codes keep their last value (section 7) | Renesas RZ/A1H Group User's Manual: Hardware, R01UH0403EJ0700, ch. 12, table 60.1 note 1 | confirmed (manual) that the reset tristates the pins; the resulting line direction inferred, the pulls not read |
| Two direct-sampling receivers, no analogue first mixer; filter and pad branches | SM block sheets 8-1, 8-2; Basic manual §4-1; mask `0x200a59e8`, table `0x2012add8`; the IC-7610 Emulator session, icom-emu `notes/ic7610-rx.md` at `102def4`, §5 (`:144-211`) | confirmed (manual); confirmed (static) for the masks; bit-to-branch and step-to-pad confirmed (emulator) |
| MAIN's 6 m section on its transmit net when keyed: b15 `BA12TXS` from the descriptor's transmit mask, b14 `BA12AS` on receive (section 4) | `0x200a5a24`, `0x200a2e80`, table `0x2012add8`; the IC-7610 Emulator session, icom-emu `notes/ic7610-rx.md` at `a825b46`, §5 (`:211-227`) | confirmed (static); the receive bit also confirmed (emulator) |
| ANT2 = IC411 Q5 `ANTS` (`+0x9a` b4 low), RX-ANT = IC1203 Q1 `RANTAS` (`+0x92` b0); `TRVI` read active-low by the main CPU as the transverter interlock (sections 4, 6) | the IC-7610 Emulator session, icom-emu `notes/ic7610-rx.md` at `a825b46`, §5 (`:235-267`); `0x200a4568`, `0x2000bc48`; SM sheets 10-10, 10-15, 10-21 | confirmed (emulator) for the bits, with the interlock bypassed and again with the sense idle (25 Dec 2026); confirmed (static) for the interlock; the nets by the latch rule |
| Transverter on sets `+0x92` b1 and clears `+0x9a` b4, with `0x202014bf`/`c0` = 1 and `0x202014b5` b2; off reverses them; every antenna selection answers `FB` with the sense idle and `+0xbe` = 2 (section 4) | an emulator run with the state injected, 25 Dec 2026 | confirmed (emulator); `TRVRAS` by the latch rule, inferred |
| The SUB CPU drives the analogue latch buses; how it clocks `MDAT`/`MCK` | SM sheets 10-10 and following; display image `SUB:0x2005f558` | confirmed (manual); confirmed (static); `DSTB`'s target unknown |
| Latch field order RSTB1–5, PSTB, MSTB; bit *n* = Q(*n*+1); high byte of a 16-bit field to the chained chip; the bits each receive control sets; break before make on the PA low-pass and preamp fields (section 4) | export `0x200a68e4`; the IC-7610 Emulator session, icom-emu `notes/ic7610-rx.md` at `102def4`, §5 (`:144-211`); SM sheets 10-4, 10-15 to 10-17, 10-21 | confirmed (static) for the order; confirmed (emulator) for the bits and the sequencing; the pair split by the agreement of code, emulator and drawing; driver polarity unknown |
| `+0x90` b13/b14 are the SUB/MAIN under-30-MHz path (set below 30 MHz, clear above), IC1202's two unnamed outputs; DAC channel 10 (`+0xa8`) is per-band and channel 8 (`+0xa6`) moves across 30 MHz; the PA low-pass field tracks the MAIN receive band on receive (section 4) | an emulator run, 26 Dec 2026, stock Main 1.45 | confirmed (emulator); channel 8's source unknown; the under-30 bits' electrical effect depends on driver polarity, unknown |
| MAIN band change: frequency words, then a publication with the new band-pass, PA low-pass 0 and DAC channel 10; ~2 ms word `29200000`; ~4 ms the new PA low-pass; ~35 ms `29000000`; the `29` pulse and the low-pass break only when the PA low-pass group changes. SUB band change touches only `+0x94` and `RSTB1` b8/b13 (section 4) | an emulator run, 26 Dec 2026, stock Main 1.45 | confirmed (emulator); emulated times, not radio timings |
| Band descriptor table `0x2012add8`, 31 × 20 bytes: `+0` lower edge Hz, `+4` PA low-pass one-hot, `+6` transmit band-pass mask, `+8` receive band-pass mask, `+10` HPF flag, `+11` under-30 flag, `+12` DAC channel 10; receive-BPF boundaries 30 kHz…30 MHz then BA12 50–54 MHz and BA11 above 54 MHz, HPF from 1.8 MHz (section 4) | the table read in Main 1.45; an emulator run, 26 Dec 2026, stock Main 1.45 | confirmed (static) for the layout and boundaries; the receive masks and under-30 flag also confirmed (emulator) |
| Transmit chain, band relays, bias groups, power and drive codes at `CS2+0xa4`/`+0xa5` | SM sheets 8-1, 9-1, 10-4, 10-6, 10-20 | confirmed (manual); confirmed (static) for the codes; channel-to-output order inferred |
| Unequal PA shunts | SM sheets 5-22, 10-20; INA199A2 datasheet | confirmed (manual) for the parts; the nominal law inferred |
| Protection sensors and the firmware's protection as designed | SM sheets 10-4, 10-8, 10-10, 10-20, 10-24; `0x200a4d04`, `SUB:0x20009de8`, `0x200a4c10` | confirmed (manual) for nets; confirmed (static) for the firmware; channel-to-net pairs inferred |
| The SUB's ADC driver: ADI on GIC 170 (`SUB:0x2005e814`, `SUB:0x200612fc`, `SUB:0x20060260`), scan `SUB:0x2005e728`, ADCSR `0xe8005860`, mux phase on PSR10 every eight scans, slots copied to `CS2+0x68…+0x76` by the builder `SUB:0x20009de8` at `SUB:0x20009ed0` (section 4) | the display CPU's firmware, version 1.45; the registration seen in an emulator run | confirmed (static); GIC 170 confirmed (emulator); the external mux inferred; nets per slot unknown |
| No firmware ALC loop, SWR trip or foldback (outside DPD) or Id trip; `REFULK` low drops the output bits `0x16` (section 4) | the IC-7610 Emulator session, icom-emu `machines/ic7610/notes/ic7610-tx.md` at `c6b0245`, §2, §4 (`:84-89`, `:197-245`); an independent static analysis, 25 Dec 2026 | confirmed (static); for SWR by two independent static readings; the `REFULK` drop also confirmed (emulator) |
| Output-stage drop on `REFULK` low or `0x202006ee` bit 1 (held ladder key at `CS2+0x76`); thermal thresholds crossed by injected sensor values; no trip or fold-back at SWR 2.0 or infinity; the supply fold-back's knots at `0x202001a0` (section 4) | `0x200aa228`, `0x2004b0ec`, `0x20035acc`; an emulator run, 25 Dec 2026 | confirmed (static); confirmed (emulator); the fold-back's call condition confirmed (static) — it runs only when the TX power-code tables are (re)built (builders `0x20029520`/`0x200295f0`), on a band or mode change (inferred), not on a periodic tick; two unconditional call sites |
| T/R line order from the key edge, TX Delay OFF: `RXS` drops about 0.1 ms after `TRAS`/`FTRAS`, `TXS` rises at about 3.3 ms (about 3.8 ms after a mode change); on unkey `TXS` drops at about 5.1 ms (about 2.1 ms in CW) and `RXS` rises at about 8.3–8.8 ms (section 4) | an emulator run, 26 Dec 2026, stock Main 1.45 | confirmed (emulator); times in emulated time at a P0φ of 32 MHz |
| CS2 aperture, SCIF1 RF-FPGA link for both receivers, SSIF assignments (section 5) | `0x2009f774`, `0x2009f9d4`, `0x2009fb54`, `0x2009e358`, `0x200a8974`, `0x20089ad0`; SM sheets 10-7, 10-8; the IC-7610 Emulator session, icom-emu `machines/ic7610/notes/ic7610-tx.md` at `c6b0245`, §10 | confirmed (static); confirmed (emulator) that SCIF0 sends nothing; SCIF0 = SUB's replies confirmed (static), `0x2009f3f8`; confirmed (manual) nets; pin pairings inferred; SCIF2's and SCIF5's peers unknown |
| Audio serial nets: CPU pins and FPGA balls, the RF FPGA as clock master, the AK4621 on its own FPGA nets (section 5); corrected 25 Dec 2026 from P4_12/P4_13/P4_15 | SM sheets 10-7, 10-8, 10-13, 10-14 (PDF pages 87, 88, 93, 94); pin functions `0x20089ad0` | confirmed (manual) and confirmed (static); clock direction inferred from the connector arrows |
| [USB 1] on the SUB CPU; [REMOTE] on SCIF3; `UCLKS` link | SM sheets 10-10, 10-11; `0x20017b50` | confirmed (manual); confirmed (static) |
| [USB 2] FT601 path and its I/Q format | SM; *IC-7610 I/Q Output Reference Guide* | confirmed (manual); enumeration unknown |
| Ethernet PHY wiring and MAC rings | SM sheet 10-8; `0x200f501c` | confirmed (manual); confirmed (static) |
| External display: `ELCD_*` = VDC5 channel 1 and `LCD_*` = channel 0, both RGB565; TFP410 in I²C mode on RIIC0, its strapping and bit wiring; DDC and HPD not connected; no EXTCLK or VIDEO_X1 clock; VDC5 87 MHz panel clock, 1440×1440 plane read, clock sources and dividers, 10 MiB on-chip RAM; TFP410 25–165 MHz; ceiling about 1280×800 or 1360×768 at 60 Hz (section 5) | IC-7610 Service Manual, PDF page 90 (sheet 10-10), parts list PDF page 19; Renesas RZ/A1H Group User's Manual: Hardware, R01UH0403EJ0700, Tables 1.1, 1.6, 31.1, 38.5, 59.25, sections 31.4, 33.2.51, 38.2.7, 40.5.1 (PDF pages 71, 97–102, 1777–1781, 1919, 2256, 2267, 2277–2279, 3367); TI TFP410 datasheet, SLDS145D, Table 4-1, sections 5.5, 6.6 | confirmed (manual) for the wiring; confirmed (datasheet) for the chip limits; the ceiling, memory budget and drawing cost inferred; stock's DVI clock source, TFP410 register writes and 800×600 method unknown |
| GPIO, MMIO, DMA and cable maps (section 6) | SM sheets 9-1, 9-2, 10-8, 10-10; `0x20089d28`, `0x200a862c`, `SUB:0x20009de8` | confirmed (manual); confirmed (static); polarities unknown |
| `SENI`/`FSENI` as reasons `0x0800`/`0x0400`; USB SEND from SUB P3_3/P3_0/P10_13/P10_12; `EKEY` and SUB P0_4 read by the tuner code; `CS2+0x7a…+0x80` as SUB output pins (`TRVTS`, `EXRL1S`/`EXRL2S`, `ESTA`); `CS2+0x68`/`+0x6a`/`+0x6c` as forward, reflected and ALC; `KEYI_` as the CW key; SUB P0_4 as the external-tuner-present sense (sections 4–6) | `0x20091414`, `0x200a42a0`, `0x20092a6c`, `0x200923a4`, `0x2009245c`, `0x200a4b20`, `SUB:0x20009f28`, `0x2009fcb8`; an emulator run with each input injected, 25 Dec 2026 | confirmed (static); keying, the tuner inputs and a tune cycle, `TRVTS`/`EXRL1S` staying put with no transverter (corrected 25 Dec 2026) and the meter offsets confirmed (emulator); jack polarity, SUB P0_4's net and the relays' function unknown; the RTS/DTR join since traced (**confirmed (manual)**) |
| Input block `CS2+0x56…+0x66` is the SUB's own port-pin levels, read from its PPRs at `0xFCFE3200+4n`: `+0x5e` PPR3 b6 `KEYI_` (rear key, active low), `+0x5f` PPR3 b7 `RTKI` (FSK key in), `+0x60` PPR3 b12 `TRVI`, `+0x65` PPR0 b4 (tuner present), `+0x66` PPR3 b2 `EKEY` (section 6) | a static reading of Main 1.45 and the display CPU's firmware 1.45, 26 Dec 2026 | confirmed (static) |
| `EXRL2S` (`CS2+0x7e`) is a keying line, not a transverter relay: with the transverter off it rises on every key-down and falls about 8 ms after unkey, in all modes; its source `0x20866d74+0x686` is non-zero only while keyed (section 6; corrects the earlier grouping with the transverter relays) | an emulator run, 26 Dec 2026, stock Main 1.45 | confirmed (emulator); whether `EXRL1S` also moves on the key unknown |
| Failure behaviour and emergency stop (section 7) | the sections above; SM §4 | confirmed (static) for the main CPU's role; removing DC inferred; frozen set-points unknown |
| Stock boot's safe state, timed from reset: `TRAS` released and `TXS` low at about 84 ms, PA low-pass/APC/drive 0 at about 248 ms, first RF command word at about 948 ms (section 7) | an emulator run, 26 Dec 2026, stock Main 1.45 | confirmed (emulator); times in emulated time at a P0φ of 32 MHz |
