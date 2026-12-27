# IC-7300 hardware

The IC-7300 is built from a main unit carrying every processor, a display unit with its own small
microcontroller behind a front unit that holds the LCD and the main-dial encoder, and RF, PA and
tuner units that hold filters, amplifiers and relays driven from the main unit through shift
registers. Everything programmable is on the main unit and the display unit. This page is the
IC-7300's own inventory: which part is where, which main-CPU pin goes where, and the clocks and
power arrangements that the firmware depends on. The family-wide tables (which RZ/A1H channel
carries what on each radio, the flash and EEPROM parts, the JTAG headers) are in `common/` and
are linked rather than repeated.

**Sources.** The parts, pins, nets, values and boards on this page are checked against the
*IC-7300 Service Manual* (S-15218XZ-C1, March 2016), cited by PDF page: the parts lists (PDF pages
22–40), the board layouts (47–56), the block diagrams (59–61) and the schematics (62–73). Until
that copy was obtained on 23 November 2026, every fact here was second-hand, from jeskko's notes,
which he wrote from a copy of the same manual his user supplied. Most of his readings stand; where
the manual disagrees, this page follows the manual and records the old reading under
"Disagreements". The roles of the pins, as opposed to their wiring, still come from the firmware
and the emulator, and the table says which.

**Addresses.** Firmware code addresses on this page are release 1.42 unless the sentence or row
says E1.43. E1.43's code sits `+0x1c`, `+0x24` or `+0x20` higher, depending on the region (see
[firmware.md](firmware.md#memory-map-deltas-from-the-family-skeleton)); RAM, EEPROM and peripheral addresses are the same in both.

See also: [../common/hardware/rza1h.md](../common/hardware/rza1h.md),
[../common/hardware/peripheral-map.md](../common/hardware/peripheral-map.md),
[../common/hardware/flash-eeprom.md](../common/hardware/flash-eeprom.md),
[../common/hardware/debug-access.md](../common/hardware/debug-access.md),
[../common/hardware/display.md](../common/hardware/display.md),
[signal-chain.md](signal-chain.md), [front-panel.md](front-panel.md).

## The boards

| Unit (board) | What is on it | Programmable parts |
|---|---|---|
| **MAIN** (B-8327F) | main CPU, boot flash, EEPROM, RTC, reset and supply detectors, IF-DSP and its flash, FPGA and its SRAM, RF ADC and TX DAC, audio converters, USB hub/bridge/codec, CI-V interface, a shift register and a 12-channel serial DAC for control voltages, the region diode matrix | IC301 (RZ/A1H), IC901 (C6745 DSP), IC1351 (Cyclone IV FPGA) |
| **FRONT** (no board of its own) | the 4.3-inch LCD (DS1) and the main-dial encoder (EP1) | none |
| **DISPLAY** (B-8330C) | the key/encoder scanning MCU, the resistive touch controller, the backlight driver, the keys and LEDs | IC501 (RL78/G14) |
| **PBT, VR, RIT, PHONE, MIC, SD** (B-8331C, B-8332C, B-8333C, B-8334B, B-8335C, B-8336C) | the front sub-boards: twin-PBT encoder, pots, RIT control, phones jack, microphone socket, SD slot | none |
| **RF** (B-8306E) | receive attenuator, the band-pass filter bank, preamps, TX drive stages, three shift registers for the relays | none |
| **PA** (B-8328B) | RF amp, pre-driver, driver and push-pull final, the 7-section TX low-pass bank, SWR/power detection, one shift register, the current-sense amplifier | none |
| **TUNER** (B-8329B) | the relay-switched L/C network and four serial relay drivers | none |

The board numbers are from the layout pages (PDF pages 47–56). The LCD and the main-dial encoder
are listed under a separate FRONT UNIT, not the display unit (PDF page 36).

## Main unit: the parts that matter

| Ref | Part | Role | Notes |
|---|---|---|---|
| IC301 | Renesas R7S721000VCFP (RZ/A1H, QFP) | main CPU | the only QFP-package CPU in the family; the others use the BGA R7S721001 |
| X301 | 48.000 MHz crystal (CR-1017) | CPU clock, on USB_X1/USB_X2 | EXTAL and XTAL (QFP 112/113) are both unconnected (corrected 8 Dec 2026: this row used to say EXTAL was tied to ground); see "Clocks" |
| IC391 | Eon EN25Q64-104HIP | boot flash, 64 Mbit = 8 MiB | SPIBSC0, XIP at `0x18000000`; JEDEC ID `1C 70 17` (the recovery tool checks it); flashrom's chip name `EN25Q64` |
| IC351 | Giantec GT24C128B-2ZLI-TR | EEPROM, 128 Kbit = 16 KiB | RIIC2; A0–A2 and WP tied to ground (address `0x50`, never write-protected); 4.7 kΩ pull-ups R351/R352; see [eeprom.md](eeprom.md) |
| IC381 | Epson RX-8803LC | real-time clock | RIIC1 at `0x32`; the same part as the IC-9700's IC251; backed by BT381, an ML414H rechargeable lithium cell, through D381 and R382 |
| IC361 | NJR NJU7704F3-28A | supply detector | watches `HV` through a 56 k/22 k divider and drives `PDV` into P1_6 (the power-fail input), with a 47 kΩ pull-up |
| IC371 | NJU7704F3-28A | reset generator | watches the 3.3 V rail through a 5.6 k/68 k divider and drives `RESET` into the CPU's RES pin and J491 pin 2 from an open-drain output, with a 10 kΩ pull-up (R371); S371, a push switch, can pull it low by hand |
| IC901 | TI TMS320C6745DPTPA3 | IF-DSP | self-boots from IC902; command link on SCIF5; its own 12.288 MHz crystal, X901 |
| IC902 | Eon EN25QH32A-104HIP | the DSP's own flash, 32 Mbit = 4 MiB | on the DSP's SPI bus; holds DSP Program, DSP Data and the FPGA bitstream; WP driven from `DRESD` through 22 Ω; the main CPU cannot reach it, but header J901 can (see "Connectors") |
| IC1351 | Intel (Altera) EP4CE55F23I7N, Cyclone IV E | FPGA: digital down- and up-conversion, scope sweep, audio clocks | configured by the DSP at every boot, over the SPI bus it shares with IC902 |
| IC1401 | Microchip 23LC1024T-I/SN | 1 Mbit SPI **SRAM** beside the FPGA | scratch memory, not a flash |
| IC1261, IC1301 | "RF ADC" | receive ADC | the parts list gives no part number or order number, and the schematic draws the ADC as an unlabelled "RX-ADC" box; see "Disagreements" |
| IC1331 | Renesas (Intersil) ISL5857IAZ | transmit DAC | clocked by `DACLK` through FI1221 and IC1221 |
| IC1211 | TI SN74AHC1GU04 | buffer for the 41.344 MHz reference from X1201 | feeds IC1212 |
| IC1212 | TI SN65LVDS1DBVR | LVDS driver | sends the 41.344 MHz reference to the FPGA as `CLK41M_P`/`CLK41M_N` |
| FI1221 | DSF334SAF (FL-391), 124.032 MHz | crystal band-pass filter | cleans the FPGA's `DACLK` |
| IC1221 | TI SN74LVC1G04 | inverter | squares the filtered `DACLK` into the TX DAC's clock |
| IC1315 | TI SN65LVDS1DBVR | LVDS driver (fitted, undrawn) | a second SN65LVDS1DBVR, identical to IC1212. It appears only in the parts list (PDF page 22) and on the board layout (PDF page 53, top side, grid 76.7/130.4), never on a circuit sheet: MAIN-5, MAIN-6 and the block diagram (PDF pages 67, 68, 60) draw only IC1212. Its endpoints are therefore not readable from the manual. Its placement sits by the 124.032 MHz DAC-clock filter FI1221 (grid 63.6/128.2), away from IC1212's 41.344 MHz cluster (grid 50.3/97.8), which suggests a `DACLK`-path LVDS link rather than a second 41 MHz clock (**inferred** from placement; the net is undrawn). Corrected 27 Dec 2026: an earlier note had this part drawn on 10-6/10-7, reading IC1212 as IC1315 |
| IC141 | TI SN74AHC595PWR | shift register on the main unit, latched by `MSTB2` | outputs `AFONS`, `SPS`, `UMODS`, `USQLS`, `ASQLS`, `HTRAS` (audio, squelch and modulation switching, going by the names); see "The latches" below |
| IC121 | Renesas R2A20169SA, a 12-output, 8-bit serial D/A converter | the transmitter's control voltages, among them `POCV`, the transmit-power set point; loaded by `DSTB` (a DAC, not a latch) | on the `MDAT`/`MCK` bus; drawn on MAIN-1 (PDF page 63) but missing from the parts list; channels under "IC121" below |
| IC621 | TI TUSB2046BIVFRG4 | USB 2.0 hub | the same part as the IC-9700's; 6 MHz crystal X621 |
| IC641 | Silicon Labs CP2102-GMR | USB-to-UART bridge (the radio's one COM port) | TXD/RXD to SCIF1, which the firmware uses only when the port is unlinked; RTS and DTR to P6_4/P6_5 through inverting transistors (see the pin table). Enumerates with the stock Silicon Labs ID `10c4:ea60` ("CP210x UART Bridge"): the descriptors are not customised, so a host sees the same ID as any CP210x radio (**confirmed (third-party)**, publicly posted `lsusb`/`dmesg`; see [open-questions.md](open-questions.md)) |
| IC661 | TI PCM2901E | USB audio codec (the radio's USB sound card) | 12 MHz crystal X661. Enumerates with the stock TI/Burr-Brown ID `08bb:2901` ("USB Audio CODEC"), again uncustomised (**confirmed (third-party)**, publicly posted `lsusb`/`dmesg`). The radio presents both IC641 and IC661 behind the IC621 TUSB2046 hub |
| IC691 | Toshiba TC7W66FU | analogue switch joining the [REMOTE] jack's second transceiver to the CP2102's UART lines | controlled by `UCLKS` (P6_11), which the firmware sets from "CI-V USB Port": high (closed) for Link, low for Unlink (see [civ.md](civ.md)) |
| IC701 | Toshiba 74VHC04FT | hex inverter in the CI-V interface | |
| IC971, IC991 | TI PCM1754DBQR | stereo DACs | IC991 drives the receive audio; IC971 produces `AGCV`, the PIN attenuator's AGC voltage |
| IC1001 | TI PCM1802DBR | stereo ADC, microphone and [ACC] input | mic amp IC1002, [ACC] mute switch IC1003 |
| IC721 | MPS MP7741DQ | class-D speaker amplifier | up to 2.5 W into 8 Ω |

Sources: main-unit parts list, PDF pages 22–27 (ICs, crystals and diodes on page 22); the
schematic sheets MAIN-1 to MAIN-6, PDF pages 63–68; the main block diagram, PDF page 60. The
firmware independently confirms the roles of IC301, IC391, IC351, IC381, IC901/IC902 (through the
DSP link), IC1351 (through the scope link) and IC641 (through SCIF1).

No Ethernet PHY is fitted. The IC-7300 has no LAN, unlike the IC-9700 and IC-7610, and unlike the
IC-7300MK2 (see [README.md](README.md)).

## Front and display units

| Unit | Ref | Part | Role |
|---|---|---|---|
| FRONT | DS1 | RFE430H-AZH-DNS-000 (order number 5030004050) | the 4.3-inch, 480 × 272 TFT LCD |
| FRONT | EP1 | "EX-2500 SENSOR" (order number 0880001360) | the **main-dial encoder**: the exploded view of the front unit draws it behind the main dial knob |
| DISPLAY | IC501 | Renesas R5F104LCAFB (RL78/G14, 64-pin, 32 KB flash), marked "SX-3765C-1" | front-panel MCU: keys, encoders, pots, touch; talks to the main CPU on SCIF3 |
| DISPLAY | IC152 | UC6528XBNQ4GRC | 4-wire resistive touch controller, read by IC501 over the `TW*` lines |
| DISPLAY | IC101 | TI TPS61161ADRVR | LED backlight boost driver |
| DISPLAY | J601 | 40-way FFC socket | the cable from the main unit's J71 (reversed, contact n to 41 − n; the main unit's J1 is the PA cable): LCD bus, `FRES`, `LTXD`/`LRXD`, `PWRK`, supplies |
| DISPLAY | J301 | 6-way FFC socket, labelled "JTAG" | the RL78's debug and programming port: VDD, RESET_IN, RESET_OUT, TOOL0, VSS |

Sources: front and display parts lists, PDF pages 36–37; mechanical parts list, PDF page 42;
front-unit exploded view, PDF page 45; front and display schematic, PDF page 62. The 480 × 272
resolution is the firmware's VDC5 set-up; the 4.3-inch size is Icom's.

The panel MCU, its link and its protocol are on [front-panel.md](front-panel.md). The LCD is driven
directly from the main CPU's VDC5 over a parallel RGB bus (P3_0–P3_3 timing, P3_8–P4_7 data,
`LCD_ON` on P6_7), passing through the display unit's 22 Ω series resistors to the panel; see
[../common/hardware/display.md](../common/hardware/display.md).

## RF, PA and tuner units

| Unit | Ref | Part | Role |
|---|---|---|---|
| RF | IC1031 | NXP BGA2866 | gain-block MMIC (the "YGR AMP" of the TX chain) |
| RF | IC1301–IC1303 | TI SN74AHC595PWR ×3 | 24 bits of filter/relay control, latched by `MSTB1` |
| RF | IC1501, IC1502 | NJM13403, NJM2904 | comparator, op-amp |
| PA | IC751 | SN74AHC595PWR | 8 bits: the PA's low-pass relay selects `L1S`–`L7S`, latched by `PSTB` |
| PA | IC211 | TI INA199A2 | PA current-sense amplifier |
| PA | IC221 | Rohm BA09FP | 9 V regulator |
| PA | IC981 | NJM2904 | buffer for the forward and reflected power detectors (D961, D962) |
| TUNER | IC2811, IC2821, IC2831, IC2841 | Rohm BU2092FV-E2 ×4 | serial-in, latched relay drivers sharing `TDAT`/`TCLK`/`TOE`, one strobe each (`TSTB1`–`TSTB4`) |
| TUNER | IC1701, IC1901 | BA2903, NJM2904 | comparator, op-amp |

Sources: RF, PA and tuner parts lists, PDF pages 28–35; RF schematic, PDF page 69; PA schematic,
PDF pages 72–73; the RF/PA/tuner block diagram, PDF page 59. Designators restart on each unit,
so the RF unit's IC1301 (a shift register) and the main unit's IC1301 (an RF ADC position) are
different parts.

**The shift-register bus.** All five 74AHC595s, on three units, hang off one serial bus from the
main CPU: data `MDAT` (P2_0), clock `MCK` (P2_1), and one latch strobe per unit: `MSTB1` (P2_2)
for the RF unit, `MSTB2` (P2_3) for the main unit's IC141, and `PSTB` (P2_5) for the PA. `DSTB`
(P2_4) loads the main unit's serial DAC, IC121, rather than a latch. `DRESH` (P2_7) is wired to the output-enable
(G) pin of every 595, so the CPU can hold all the relay drivers' outputs off until it has shifted
a valid pattern in (MAIN-1, PDF page 63; RF, page 69; PA, page 73). High disables the outputs and
low enables the values already held; every 595's `SCLR` is tied high, so `DRESH` never clears the
latches and nothing else does either. The DSP's reset is a different line, `DRESD` (P2_6). The firmware streams the bus
by DMA channel 0. Every chip on it sees every clock; only the strobe decides which one keeps the
bits. The DAC ignores `DRESH`, having no output enable.

### The latches

What each latch output is called, from QA to QH. The RF unit's three 595s are chained, IC1301
nearest the CPU and IC1303 at the far end, and take 24 bits per `MSTB1`; the others take 8.

| Strobe | Chip | QA → QH |
|---|---|---|
| `MSTB1` | RF IC1301 | `B0S`–`B7S`: the band-pass filters, in order (`B7S` is 10.00–14.99 MHz) |
| `MSTB1` | RF IC1302 | `B8S`, `B9S`, `B10S`, `B11S`, `B11TXS`, `B12S`, `B12TXS`, unused |
| `MSTB1` | RF IC1303 | `NASBS`, `AMS`, `HPR2S`, `HPR1S`, `HPOFS`, `HATTS`, `HATOFS`, unused |
| `MSTB2` | MAIN IC141 | `AFONS`, `SPS`, `UMODS`, `USQLS`, `ASQLS`, `HTRAS`, unused, unused |
| `PSTB` | PA IC751 | `L1S`–`L7S`: the low-pass sections, 0.03–2 MHz up to 33–76 MHz, unused |

The names and the RF unit's pin order are read from the sheets (PDF pages 63, 69, 73); the
IC141 and IC751 bit order is the emulator's (icom-emu `machines/ic7300/hw/sr595.c`). What the
firmware sets, seen in the emulator (v1.42, at 14.1 MHz): `B7S` and the PA's 7.3–14.35 MHz
section; `HPR1S` for P.AMP1; `HPOFS` while transmitting; `NASBS` whenever the internal tuner is
switched on, receiving or transmitting. `MSTB2` carries `AFONS SPS USQLS ASQLS HTRAS` on
receive, and transmit clears `ASQLS` and `HTRAS`. `B11TXS` and `B12TXS` are the transmit branches
of the 50 and 70 MHz filters, drawn on the RF schematic in the D1231/D1232 region (**confirmed
(manual)**, SM 10-8; corrected 8 Dec 2026: this was an inference from the names). `NASBS` drives
the base of Q1512 (LDTC143ZE), whose collector switches both Q1511 (LDTA114EE, putting R1511 in)
and Q1513 (RUM002N02, putting the capacitors C1511 and C1513 in) onto the node of the transmit
APC amplifier (**confirmed (manual)**, PDF page 69), and `AMS` drives Q1561 in the `POCV`/ALC network: both are analogue
limiter controls as well as latch bits, not further filter branches (**confirmed (manual)**,
SM 10-8 upper right); what that does to the output during a tune is not worked out.

The net is `NASBS`: that is how the service manual prints it on every sheet where it appears
(the RF unit, PDF page 69, and the RF/PA block diagram, page 59), and it is the IC-9700's and IC-7610's name for
the same function. Pages written in early December read it `NSBS`; that reading did not survive
a second look at the sheet.

### IC121, the control-voltage DAC

IC121 is a Renesas R2A20169SA: twelve 8-bit outputs, loaded serially. Its frame is 12 bits, D11
first: D11–D8 select the channel and D7–D0 are the code, taken when `LD` (`DSTB`) goes high.
The channel field is read D8 D9 D10 D11, so D11 is its least significant bit: `0001` is Ao1 and
`1100` Ao12, and the other codes load nothing (Renesas R2A20169SA datasheet R03DS0020EJ0300,
"Digital Data Format", as read for icom-emu). The firmware confirms the odd order: at power-on
it zeroes the twelve channels as 8, 4, C, 2, A, 6, E, 1, 9, 5, D, 3, which is 1 to 12 read that
way (**confirmed (datasheet, static)**; the builder is `0x200b5cf8`, see
[hardware-reference.md](hardware-reference.md#control-latches-and-dac)). Which channels the
firmware writes when, in the table's last column, is **confirmed (emulator)** only; what voltage a
code gives at each load is not established. The outputs reach their loads through the 100 Ω arrays R121–R123 (MAIN-1, PDF page 63):

| Output | Net | What it sets | Written by v1.42 in the emulator |
|---|---|---|---|
| Ao1, Ao2 | `HFID1V`, `HFID2V` | the finals' bias (Q131, Q132) | not seen |
| Ao3 | `DIDV` | the driver's bias (Q121) | not seen |
| Ao4 | `IREFV` | the reference for the tuner's impedance comparator (`IMPI`) | during a tune |
| Ao5 | `POCV` | **the transmit-power set point** (below) | on every RF POWER change; 0 for a tune |
| Ao6 | `ICCV` | the drain-current limit, compared with `IDL` by IC1501 (PDF page 69) | not seen |
| Ao7 | `FANV` | fan speed, through IC125B | at each key-up and a few seconds after |
| Ao8 | `BANV` | the [ACC] socket's BAND voltage, through IC791 (PDF page 65) | at boot |
| Ao9 | `REFV` | the 41.344 MHz reference's `VCONT` (X1201, through R1201; PDF page 67) | not seen |
| Ao10 | `DRIV` | drive level, through IC125A to the RF unit | not seen |
| Ao11, Ao12 | — | test points CP122, CP121 | — |

"Not seen" means the emulated firmware never loaded the channel in the session's runs, which
went through boot, receive, transmit and tuning but not the adjustment menu; the bias, `REFV`
and `DRIV` channels are presumably set from the adjustment values somewhere the runs did not
reach (**inferred**).

**`POCV` and RF POWER.** RF POWER is not sent to the DSP or the FPGA. The firmware turns it into a
`POCV` code through the factory calibration in the EEPROM's adjustment block (`+0x24`, five
points per band group; [eeprom.md](eeprom.md)) and loads it into Ao5. On the RF unit, IC1501
compares `POCV`, through D1561, with the forward-power detector's `FORLP`, and the ALC holds the
two equal (PDF page 69): `POCV` is the APC's set point. With the emulator's EEPROM image, whose
calibration was filled in for a square law, RF POWER 5, 50 and 100 % gave `POCV` 51, 181 and 255;
a real radio's codes depend on its own calibration. That output power goes as the square of
`POCV` is the emulator's model, not a reading (**inferred**).

### The internal tuner

The tuner unit is a relay-switched L-network driven from the main CPU by a synchronous serial
port and four relay drivers (TUNER-1 and TUNER-2, PDF pages 70–71; the CPU's pins, page 64).

- **The port.** `TCLK` (P7_3) and `TDAT` (P7_4) are SCK7 and TxD7, so the relay data goes out on
  **SCIF7**, which 1.42 sets to clocked synchronous mode (`0x200b3a30`); the bytes arrive least
  significant bit first. The firmware sends two bytes per chip, of which the 12-bit register keeps
  the last twelve bits.
- **The drivers.** `TSTB1` (P7_1), `TSTB2` (P7_2), `TSTB3` (P7_5) and `TSTB4` (P7_6) latch IC2811,
  IC2821, IC2831 and IC2841, four Rohm BU2092FV 12-bit serial-in, open-drain drivers. `TOE` (P7_7)
  is their shared output enable, high = all outputs off, and R2814 pulls it up, so the coils stay
  quiet while the CPU is in reset. A latch bit of 0 turns an output on (Rohm BU2092 datasheet, as
  read for icom-emu).
- **The relays.** Each output drives one coil of a two-coil latching relay (EC2-9TNU): output 2k
  the set coil, 2k + 1 the reset coil of relay k on that chip (the `N…S` and `N…R` nets, PDF
  page 71). Twenty-four relays in all:

  | Chip | Relays, in output order |
  |---|---|
  | IC2811 | `NL0`–`NL5` |
  | IC2821 | `NL6`–`NL9`, `NC1`, `NC2` |
  | IC2831 | `NC3`–`NC8` |
  | IC2841 | `NC9`, `NCIN`, `NCOUT`, `NCRED`, `NATT1`, `NATT2` |

  The firmware pulses a coil for 10 ms and then releases every output. At power-on and whenever
  the tuner is switched on it pulses every reset coil. It keeps `NATT1` and `NATT2` set while it
  transmits (emulator).
- **The network.** Nine series coils, L2011–L2091 (`NL1`–`NL9`), each shorted by its relay when
  reset; `NL0` puts a short coax, W2001, across the coils after L2011. Nine shunt capacitors
  (`NC1`–`NC9`) on a common bus that `NCIN` connects to the transmitter side and `NCOUT` to the
  antenna side. The schematic draws them as series or parallel pairs that make a binary ladder:
  9, 17.9, 37, 75, 150, 300, 600, 1200 and 2400 pF (18 + 18 pF in series, 39 + 33, 82 + 68,
  150 + 150; then 150, 150 ∥ 150, 270 ∥ 330, 1200, 1200 ∥ 1200). The firmware counts through the
  coil and capacitor relays as binary numbers. `NCRED` switches RL2261 (EC2-9TNU), which hangs
  C2281 and C2282 (56 + 56 pF in series, 28 pF) off the **antenna-side** node, the [ANT]-jack end
  of the network, not the transmitter side (TUNER-2, PDF page 71). `NATT1` and `NATT2` are the two
  relays RL1011 and RL1021 (EC2-9TNU latching, driven by `NATT1S`/`NATT1R` and `NATT2S`/`NATT2R`
  from IC2841 through R1011/R1021 100 Ω and LDAN222 steering diodes), **on TUNER-1** (sheet 10-9,
  PDF page 70, not TUNER-2): they sit in the through-line between the PA unit (J1001) and the
  network input (`DET_OUT`), bracketing a resistive π-pad that they switch in or bypass. The pad is
  symmetric: an input shunt of ≈100 Ω (R1401 + R1402, R1411 + R1412, R1421 + R1422 — three
  150 + 150 Ω legs to ground in parallel), a series arm of ≈73 Ω (R1431 + R1432, R1441 + R1442,
  R1451 + R1452 — three 120 + 100 Ω branches in parallel), and an output shunt of ≈102 Ω (R1461
  330 Ω ∥ R1471 330 Ω ∥ R1481 270 Ω). In a 50 Ω line that network's insertion loss is **about
  10 dB** (computed from the values), not the 6 dB the emulator assumed (**confirmed (manual)** for
  the topology and resistor values, PDF pages 70–71; the dB is computed from them).
- **The detectors.** The unit answers on `TPWRL` (AN6) and `SWRL` (AN7), through the IC1901
  buffers, and on `PHASEI` (P7_8) and `IMPI` (P7_9), two comparators in IC1701; `IMPI`'s threshold
  is `IREFV`, IC121's Ao4 (PDF page 70). 1.42 samples all four together (`0x2002c7d0`).
- **Not printed, so inferred:** the coil values (the parts list gives part numbers only; the
  emulator uses a binary ladder from 0.05 µH, L2011, to 12.8 µH, L2091); the detectors' scaling
  and the comparators' polarities (the emulator derives them from 1.42's own threshold tables, and
  the firmware's search converges with them); and the power of the tune carrier. For a tune the
  firmware sets `POCV` to 0 with `NASBS` on, yet the radio sends a carrier, so the `NASBS` network
  must hold a floor of its own; the emulator guesses 10 W. (The `NATT1`/`NATT2` pad loss and which
  side `NCRED` loads were on this list; both are now read from the manual, above.)

With a model of all this, the emulated 1.42 detects the tuner and runs its own tuning search to
the end: 25 − j30 Ω at 14.1 MHz tunes to SWR 1.15 in 2.6 s, 120 + j50 Ω at 7.1 MHz to 1.28 in
2.5 s, 30 + j35 Ω at 28.5 MHz to 1.22 in 10 s, and an 8:1 load is refused and the tuner switched
off. Icom specifies the matching range as 16.7–150 Ω (about 3:1); that is a matching range, not a
transmitter over-SWR trip or a protection the radio is shown to enforce, and the refusal here is
the model's behaviour, not a radio fact (qualified 8 Dec 2026; see
[firmware-implementation.md](firmware-implementation.md#4-transmit-sequence-gates-and-protection)). Those times and SWRs rest on the inferred
coil values and detector scaling, so they show that the firmware's path is understood, not how a
real tuner performs.

**What kind of evidence this is.** The model (icom-emu `machines/ic7300/hw/tuner.c`, commit
`61eb60d`; the tune checks, `8cea657`) is not radio evidence. Three layers need keeping apart: the
wiring (SCIF7 on P7_3/P7_4, the four BU2092 drivers and their strobes, the 24 relays and their
nets, the capacitor values) is **confirmed** from the service manual; what 1.42 does with it
(clocked synchronous SCIF7, two bytes per chip, 10 ms coil pulses, the resets, the sampling at
`0x2002c7d0`, the binary search) is **confirmed (static)** from the code and **confirmed
(emulator)** in that the firmware drives the model to the end of a tune; and the coil values,
detector scaling and comparator polarities are the model's **inference**, supported only by the
firmware's search converging with them. No real tuner has been probed.

### The [TUNER] jack and `TCON`

The [TUNER] jack's `START` line comes back to the CPU inverted, as `TCON` (P0_4), through IC701
(a 74VHC04, pin 11 in, pin 10 out). R852 (1 MΩ) pulls `START` down and R851 (47 kΩ) pulls `TCON`
up (MAIN-3, PDF page 65). With nothing on the jack, `TCON` reads **high**. An AH-4 on the jack
holds `START` up (**inferred**: the AH-4's side is not in this manual), and the firmware takes
`TCON` low as "external tuner connected"
(`tuner_jack_signal_precheck`, `0x20066154`) and sends every tuner command, the TUNER key and
CI-V `1C 01`, to the AH-4 path, leaving the internal tuner off. On the same sheet `ESTA` (P6_3)
drives `START` through Q851/Q852, and the jack's `KEY` comes back through another IC701 gate as
`EKEY` (P6_2), idle low. The [ACC] socket's pin 4 is **the same `START` net** as the [TUNER]
jack's: traced on MAIN-3 (PDF page 65), `ESTA` drives one node through Q851/Q852, and that node
reaches [ACC] J771 pin 4 (through EP774) and the PA connector J1 pin 35 (through R13) as well as
the [TUNER] jack, with `TCON` reading it back through IC701. So an external tuner's `START`, an
AH-4 on the [TUNER] jack, and the [ACC] pin-4 `START` all share one line (**confirmed (manual)**,
MAIN-3, PDF page 65).

## The main CPU's pins

This is the IC-7300's own pin map, read from the MAIN-2 schematic sheet (PDF page 64) and checked
against jeskko's sweep, with the role confirmed in firmware where it has been. The family
comparison by peripheral is in
[../common/hardware/peripheral-map.md](../common/hardware/peripheral-map.md); this table is by pin.

| Pins | Nets | What they are | Confirmed in firmware? |
|---|---|---|---|
| P0_0, P0_1, P7_0 (during reset) | boot straps | MD_BOOT0 up (R313, 10 kΩ), MD_BOOT1 down (R312, 10 kΩ), MD_BOOT2 up (R304, 10 kΩ): 1/0/1, boot mode 3, serial flash | the boot from `0x18000000` agrees |
| P0_2, P0_3 (during reset) | clock straps | MD_CLK up (R302, 10 kΩ): clock mode 1, the USB_X1 crystal; MD_CLKS up (R303, 10 kΩ): the spread-spectrum clock generator **on** | clock mode 1 agrees with the firmware's timer constants |
| RES | `RESET` | from IC371; also J491 pin 2 | — |
| NMI | | pulled up, R315 10 kΩ; unused | — |
| BSCANP | | pulled down, R311 10 kΩ: JTAG is the normal debug TAP from power-on | — |
| P0_4 | `TCON` | the [TUNER] jack's `START`, inverted by IC701; pulled up by R851 (47 kΩ), so **idle high**; low means an external tuner (AH-4) is connected and disables the internal one | yes (`tuner_jack_signal_precheck` reads PPR0 bit 4; emulator) |
| P0_5 | `USSPD` | the CP2102's SUSPEND output, through inverter Q642 | no |
| P1_0 | `FRES` | front-panel MCU reset; the firmware raises it to release IC501 | yes |
| P1_1–P1_3 | `RTC_IRQ`, `RTC_SCL`, `RTC_SDA` | RTC interrupt and RIIC1 | yes |
| P1_4, P1_5 | `ECK`, `EDT` | EEPROM, RIIC2 | yes |
| P1_6 | `PDV` | supply-good from IC361 | yes |
| P1_7 | `PWRK` | POWER key, IRQ7, straight from the display unit's connector | yes |
| P1_8–P1_15 | `VDL`, `IDL`, `THML`, `FORL`, `REFL`, `ALCL`, `TPWRL`, `SWRL` | the RZ/A1H's **analogue inputs AN0–AN7**: PA voltage and current, heat-sink temperature, forward and reflected power, ALC, TX power, SWR | yes: the meters read them through the A/D converter (emulator) |
| P2_0–P2_5 | `MDAT`, `MCK`, `MSTB1`, `MSTB2`, `DSTB`, `PSTB` | the shift-register bus above, fed by DMA channel 0 | yes |
| P2_6 | `DRESD` | DSP reset (active low); the same net drives IC902's write-protect pin | yes: low at boot set-up, then high to release the DSP; see "Disagreements" |
| P2_7 | `DRESH` | output enable for every 74AHC595 on the shift-register bus (not IC121) | written low with the DSP bring-up (`0x2002b078`); its role comes from the schematic, not the code |
| P2_8–P2_11, P3_4–P3_7 | `BCLK_`, `FRM_`, `DX_REC`, `DR_AF`, `DX_FMT`, `DR_RSV` | SSIF0/SSIF1 I²S audio to and from the DSP | yes |
| P2_12, P2_13 | `DSHK`, `SKYS` | the two contacts of the [KEY] jack (J201), each pulled up to 3.3 V by 47 kΩ (PDF pages 64, 69), so idle high and active low. With a paddle in the jack, the firmware's keyer takes P2_13 (`SKYS`) as dot and P2_12 (`DSHK`) as dash; that split comes from the code, not the schematic | yes: the keyer reads both inverted (emulator) |
| P2_14 | `RTKI` | CPU pin 195 (MAIN-2). The net is buffered on MAIN-3 by Q821 (2SC4081): R821 (4.7 kΩ) pull-up on the collector feeding `RTKI`, R822 (15 kΩ), and a base network R823 (33 kΩ)/D821 (L1SS400)/R824 (4.7 kΩ) from a rail in the [ACC]/keying area. The wiring is traced; the external source and the firmware consumer are not established (**confirmed (manual)** for the net, MAIN-2/MAIN-3, PDF pages 63–65; role still open) | no |
| P2_15 (QFP 196) | `HSENI` | the **[SEND] jack** input: the jack joins the `HSENT` net with RL101/Q101 on the RF board and reaches the CPU as `HSENI` (**confirmed (manual)**, SM 10-8/10-3; corrected 8 Dec 2026: this row used to say it was not traced) | read as a request input; its consumer is not traced |
| P3_0–P3_3, P3_8–P4_7 | `LCD_CLK`, `LCD_VS`, `LCD_HS`, `LCD_DE`; `LCD_B3`–`B7`, `LCD_G2`–`G7`, `LCD_R3`–`R7` | LCD timing and 16 data lines (RGB565) | yes |
| P4_8–P4_15 | `SD_CD`, `SD_WP`, `SD_D1`, `SD_D0`, `SD_CLK`, `SD_CMD`, `SD_D3`, `SD_D2` | SD card (SDHI0) | yes; see the note below |
| P5_0–P5_10 | `IMR0`–`IMR2` and columns | the region diode matrix (below) | yes |
| P6_0, P6_1 | `LRXD`, `LTXD` | front-panel MCU, SCIF3 | yes |
| P6_2, P6_3 | `EKEY`, `ESTA` | [TUNER] jack: `KEY` in, through IC701 (idle low); `START` out, through Q851/Q852 | yes (P6_2) |
| P6_4, P6_5 | `USSENI`, `USKI` | **inputs** from the CP2102's RTS (P6_4, through Q645) and DTR (P6_5, through Q644), each with a 47 kΩ pull-down: USB SEND and USB keying, active high, polled | yes ([open-questions.md](open-questions.md), claim 13) |
| P6_6, P6_8, P6_15 | `SDPWS`, `VBUS`, `UPWS` | SD power; USB VBUS sense (active low through Q643, IRQ0 wake; **not** the SEND jack); USB power (USB3R3V) | yes: P6_8 read inverted into the request mirrors and as a wake source; `UPWS` kept through power-off if it was on (**confirmed (static)**) |
| P6_7 | `LCD_ON` | panel enable | no |
| P6_9 | `CTXD` | CI-V transmit, SCIF0 | yes |
| P6_10 = P7_11 | `CRXD/CBSY` | CI-V receive (SCIF0) and the bus-busy input (IRQ3): **one net** on two pins | yes; the adjust-mode check reads it low with the shorting plug fitted |
| P6_11 | `UCLKS` | control of IC691, the switch that links [REMOTE] to the USB COM port; 47 kΩ pull-down | yes: `0x20011bb8` drives it high for "Link to [REMOTE]" and low for Unlink, from config `+0x5d` (static, 1.42; emulator) |
| P6_12, P6_13 = P7_12 | `UDTXD`, `UDRXD/UDBSY` | SCIF1 to the CP2102 (P6_13 and P7_12 are one net): P6_13 is RxD1, P7_12 the USB port's bus-busy input (`UDBSY`, IRQ4), as `CRXD/CBSY` is for [REMOTE] | yes (`scif1_svc_driver_init`; the USB transmit service `0x20012854` holds a reply while P7_12 reads low or IRQ4 has flagged a byte: static, 1.42; emulator) |
| P6_14 (QFP 13) | `PWRS` | the **operating-supply switch**, high = on: it gates the PA board's 14V switch (Q221/Q222) and is the CE of the 3R3V regulator IC216 (**confirmed (manual)**, SM 10-2/10-11; corrected 8 Dec 2026: this row used to say it was not traced) | yes: driven high first at power-on and dropped last at power-off (`0x2002afe4`, `0x20029ca4`; **confirmed (static)**) |
| P7_1, P7_2, P7_5, P7_6 | `TSTB1`, `TSTB2`, `TSTB3`, `TSTB4` | strobes for the tuner's relay drivers IC2811–IC2841 | yes (emulator) |
| P7_3, P7_4, P7_7 | `TCLK`, `TDAT`, `TOE` | the tuner relay drivers' clock and data, **SCIF7** (SCK7, TxD7) in clocked synchronous mode, and their shared output enable (high = off) | yes (SCIF7 set up at `0x200b3a30`; emulator) |
| P7_8, P7_9 | `PHASEI`, `IMPI` | the tuner's phase and impedance comparators (IC1701) | yes (sampled at `0x2002c7d0`) |
| P7_10, P7_13–P7_15 | — | unused, each pulled down by 47 kΩ (R305, R308–R310) | — |
| P8_0–P8_2 | `DSPCK`, `DSPR`, `DSPX` | SCIF5 in clock-synchronous mode, the DSP command link | yes |
| P8_3–P8_6 | `SCPCK`, `SCPSS`, `SCPR`, `SCPX` | RSPI2, the band-scope link to the FPGA | yes |
| P8_7 | `RTD` | RTTY data bit from the DSP, sampled at 1 kHz | yes |
| P8_8–P8_10 | `HSK0`, `HSK1`, `FRWT` | handshake lines to the DSP | P8_9 (`HSK1`) only |
| P8_11–P8_15 | `FPDX`, `DCSX`, `DCSR`, `FPSX`, `FPSR` | `DCSX` (P8_12) pulses for a DSP reply and `DCSR` (P8_13) frames a DSP command; `FPDX`/`FPSX` (P8_11/P8_14) select an alternate FPGA reply; `FPSR` (P8_15) is an FPGA sync line | `DCSX`/`DCSR`: yes, in the SCIF5 reader (`0x200b0cf0`); `FPDX`/`FPSX`: no known caller (**confirmed (static)**) |
| P9_0, P9_1 (QFP 65/66) | `TXS`, `RXS` | the transmit/receive **state lines**; `TXS` gates the T5V and T9V transmit supplies on the RF and PA boards (**confirmed (manual)**, SM 10-6/10-8/10-11; corrected 8 Dec 2026: this row used to say they were not traced) | yes: the transmit driver sets `TXS` from the TX/RX flag's bit 4 and `RXS` from bit 6 after the handshake (`0x200b7d80`, `0x200b7fac`; **confirmed (static)**) |
| P9_2–P9_7 | `SFLCK`, `SFLSS`, `SFLD0`–`SFLD3` | the boot flash's quad-SPI bus | yes |
| TCK, TMS, JP0_0 (TDI), JP0_1 (TDO), TRST | | JTAG, to J491 | — |

The P1_8–P1_15 row corrects jeskko's port sweep, which read those nets as "fast digital threshold
flags" because the block diagram routes some analogue readings to separate converters. Renesas's
manual says P1_8–P1_15 are multiplexed with the A/D converter's inputs AN0–AN7 (§27.7.7), and the
emulator's meters work by feeding values into that converter's eight result registers. The nets'
names (Vd, Id, temperature, forward, reflected, ALC, power, SWR) are the meter set.

**The SD bus.** The schematic gives the full SDHI0 set on P4_8–P4_15, which is exactly the
RZ/A1H's channel-0 SD pin assignment. Stock sets PMC4 in stages through boot: `0x00ff` at about
0.3 s, `0x3bff` from about 0.8 s, and — when a card is present — `0xffff` at about 3.7 s as it
initialises the card; with no card it stays at `0x3bff` (**confirmed (emulator)**, PMC4 polled
through stock 1.42's boot). So the running card bus is **4-bit**: all of P4_8–P4_15 in their SDHI0
function, `CMD` and `D0`–`D3` bidirectional, SDHI0 `SD_OPTION` = `0x40b8` (bit 15 clear). The
earlier PMC4 = `0x3bff` reading, from which a single-data-line use was inferred, was the
pre-init / no-card state, not a narrower bus. Real hardware is unverified, and the emulator may
only reflect what stock wrote. `STBCR12` = `0xf0` clocks SDHI0
and SDHI1, as on the IC-705, and SDHI0 (`0xE804E000`) idles with `SOFT_RST` = `0x0007` and
`CLK_CTRL` = `0`. P6_6 is a GPIO output held high while the card runs and is the likely slot-power
switch, though it was not found in stock's card code (**inferred**).

## The region diode matrix

A 3 × 8 grid of diode positions, D401–D423, sits on port 5: rows on P5_8–P5_10 (`IMR0`–`IMR2`,
through R401, a 47 kΩ network) and columns on P5_0–P5_7. The firmware scans it at every cold boot (`diode_matrix_scan`, `0x2003bb88`: it drives P5_0–P5_7 high one at a time and reads the rows on PPR5 bits 8–10),
stores the 24-bit result in the EEPROM (parameter `0x3e44`), and derives the region code, the
transmit band table and several region-specific defaults from it. Which diodes are fitted is the
only hardware difference between the national versions. The schematic omits the matrix: it draws
P5_0–P5_7 as unconnected stubs and only R401 and the `IMR` lines (PDF page 64). The diodes, all
L1SS400, appear only in the parts list, with the versions that fit each (PDF page 22), and on the
main-unit layout (PDF page 53).

In the emulator a stock board's diodes are now fitted from the parts list, chosen with
`-M region=` (eur, the default, usa, jap, itr, esp, tpe, kor or exp; icom-emu `f9ca905`). Every
version receives 0.03–74.8 MHz. EUR (scan `0x13ee9`, region code 2) transmits on 50–52 and
70.0–70.5 MHz; USA on 50–54 MHz, with no transmit on 70 MHz (confirmed (emulator)).

| Diode(s) | Role | Status |
|---|---|---|
| D401 | enables everything above 30 MHz: when absent, the receive and transmit range builders (`0x2003bd80`, `0x2003be94` in 1.42) drop every segment starting between 30 and 74.8 MHz. An earlier note had it backwards ("absent = no restriction"); corrected in icom-emu `f9ca905` | confirmed (code) |
| D404, D407, D410, D413 | the 4-bit region code (weights 8, 4, 2, 1) | confirmed (code); the code-to-country table does not fully fit the parts list (see open questions) |
| D419, D422 | together select the transmit frequency table: both fitted (stock), the region's table; D422 removed, 0.1–74.8 MHz; D419 removed, 1.6–54 MHz; both removed, 1.6–30 plus 50–54 MHz | confirmed (code); not checked on a board |
| D403 | Type 1 / Type 2 designation; a 51st CTCSS tone | confirmed |
| D405 | a 5.255 MHz (60 m) entry in the range table | confirmed |
| D402, D416 | widen 40 m for regions 5 and 6; general-coverage receive | confirmed |
| D406, D409 | a classification sent to the DSP | confirmed |
| D420 | shows the Japanese 4630 kHz emergency item | confirmed |
| D423 | region-specific defaults at reset | confirmed |
| D408, D411, D414, D417 | none found in any release | unknown |
| D412, D415, D418, D421 | pads only, never populated | — |

The full table, the per-version population from the parts list, and the traced consumers are
jeskko's, in `notes/diode-matrix.md`. The population there was read from the same parts-list page
(PDF page 22); it has not been re-checked diode by diode here. Removing D422 alone **does** open
transmit to 0.1–74.8 MHz, as the modification sites say (**confirmed**, claim 14 in
[open-questions.md](open-questions.md)). D419 and D422 form a two-bit selector, `FUN_2003bd34`
(`0x2003bd34` in 1.42). It computes bit 7 + 2 × bit 6 and then remaps the result, 3 to 0 and any
other n to n + 1, before `FUN_2003be94` picks a table, 0 meaning the region's own. A fitted diode
reads 1, so a stock radio, with both fitted, gets the region's table:

| D419 (bit 6) | D422 (bit 7) | Selector | Transmit range |
|---|---|---|---|
| fitted | fitted | 0 | the region's own table (stock) |
| fitted | removed | 3 | 0.1–74.8 MHz, continuous |
| removed | fitted | 2 | 1.6–54 MHz, continuous |
| removed | removed | 1 | 1.6–30 MHz plus 50–54 MHz |

The selector's code is byte-identical in 1.11, 1.14, 1.30, 1.41 and 1.42 (icom-emu
`notes/diode-matrix.md`, under `FUN_2003bd34`, commit `69ab778`).

### Which diodes each version fits

The fwmod specification restates the population per market version, from the parts list's
version tags, and uses it as the band-plan recipe's data (icom-emu `docs/FWMOD-SPEC.md` §10.1,
commit `d70bbe6`). Diode D(401 + 3k + r) is bit 8r + k of the scan word, so D401 is bit 0,
D419 bit 6 and D422 bit 7, as above. Nine positions are fitted on **every** version, the parts
list's untagged lines: D401, D403, D405, D408, D411, D414, D416, D419 and D422. The versions add:

| Version | Service-manual number | Extra diodes | Region code | Transmit plan |
|---|---|---|---|---|
| USA | #02 | none | 0 | 160–6 m, the 60 m channels, no 4 m |
| Japan | #01 | D420, D423 | 0 | as USA, plus the 4630 kHz emergency mode |
| EUR | #03 | D410, D417 | 2 | 6 m 50–52 MHz, 4 m 70.0–70.5 MHz |
| Italy | #05 | D407, D417 | 3 | as EUR, 160 m from 1.830 MHz |
| Spain | #06 | D407, D413, D417 | 4 | as EUR, 160 m 1.810–1.850 MHz, 4 m 70.150–70.250 MHz |
| Taiwan | #07 | D407, D410 | 5 | channelised 80 m and 6 m, no 4 m |
| Korea | #08 | D407, D410, D413 | 6 | narrow 160 m and 80 m, no 4 m |
| EXP | #12 | D404, D413 | 7 | as USA, 160 m from 1.810 MHz |

Every version therefore has D401 fitted, which is what enables everything above 30 MHz, and both
D419 and D422, which select the region's own transmit table. The region code is not the raw
4-bit index of D404/D407/D410/D413 (EXP's is 9, Taiwan's 6) but what the lookup table at
`0x20198a40` makes of it; in the emulator, each word gives the band plan in the table above
(**confirmed (emulator)**, 1.42, all eight). The diode lists are the parts list as read by
jeskko and restated in the specification; they have not been compared with a board of each
version (**confirmed (static)** from the manual, not from radios).

**Checked against this page.** The specification agrees with the roles above in every point it
touches: D401 enables the segments above 30 MHz and is fitted everywhere; D419 and D422 are
fitted everywhere and select the region's table; D416 is fitted everywhere, so the
general-coverage receive it gates is universal, which matches "every version receives
0.03–74.8 MHz"; D402 is fitted nowhere, so the 40 m clamp it controls is always active. D408,
D411 and D414 are fitted everywhere and D417 on EUR, Italy and Spain, yet none of the four has a
consumer in any release (table above). No disagreement was found.

**Firmware instead of diodes.** Because the firmware reads the matrix once at boot and acts only
on the result, the band plan can be chosen in firmware by replacing the scan with a constant:
fwmod's region recipe does this, for any release from 1.11 to 1.42
([../common/modding/patch-pipeline.md](../common/modding/patch-pipeline.md), "fwmod"). fwmod also
has a recipe equivalent to removing D422, opening transmit from 0.1 to 74.8 MHz. It is
**restricted and off by default**, behind an operator gate, and carries a warning: transmitting
outside your licence is illegal and the operator's responsibility. This page does not give the
patch.

## Connectors and headers

| Ref or jack | What | Notes |
|---|---|---|
| J491 | main-CPU JTAG, JST 10FLT-SM2-TB (10-way FFC socket) | populated; pin-out below |
| J901 | the DSP flash's SPI bus, JST 10FLT-SM2-TB, the same part as J491 | populated (parts list); pin 1 `SPDO`, 2 `SPDI`, 3 `SPCK`, 5 `SPCS`, 9 and 10 ground, 4 and 8 not connected; pin 6 is the DSP-section 3.3 V supply (traced to the C902/C903 47 µF bulk caps and the EP904/EP905 ferrites that feed IC902's VCC and the CPU's analogue rail), and pin 7 goes into the DSP reset/oscillator block (R901/R910/X901, where `DRESD` arrives through R902), i.e. the DSP reset line (MAIN-4, PDF page 66, **confirmed (manual)**). So the header carries the full SPI bus, ground, the flash supply and a DSP reset — a route to IC902 that does not pass through the running DSP (**inferred**: a factory programming port). Holding `DRESD` low keeps the DSP off the bus but also write-protects IC902 (through R927), so it would read, not write, without more. Whether a programmer can drive pin 6 to power the flash, and read IC902 cleanly with the DSP in reset, still needs a bench test (**C**) |
| J301 (display unit) | the RL78's debug and programming port, 6-way FFC socket | VDD, RESET_IN, RESET_OUT, TOOL0, VSS; not used |
| S371 | push switch from `RESET` to ground | a reset button on the main unit (PDF page 64; layout page 53) |
| J71 (main) – J601 (display) | 40-way FFC, reversed (contact n to 41 − n) | LCD bus (16 RGB wires plus timing), panel serial link, `FRES`, `PWRK`, supplies (corrected 8 Dec 2026: this row used to give the main end as J1) |
| J1 (main) – J301 (PA) | 40-way FFC, straight | the PA cable: 14V ×10, the unswitched supply ×3, `PWRS`, `TXS`, `DRESH`, `PSTB`, `MDAT`, `MCK`, bias and sense lines |
| [REMOTE] (J691) | 3.5 mm CI-V jack | single-wire bus via Q711/Q712 to SCIF0, and via Q691/Q692 and IC691 to the CP2102. Designator confirmed J691 on MAIN-3 (PDF page 65); the earlier J611 reading is dropped (see "Disagreements") |
| [USB] (J601, main unit) | USB socket to the hub: CP2102 COM port and PCM2901 sound card | |
| [EXT-SP] (J751) | external speaker jack | J751 is not the USB connector |
| [ACC] (J771) | 13-pin accessory socket | 1 8 V, 2 GND, 3 HSEND, 4 START, 5 BAND, 6 ALC, 7 NC, 8 14 V, 9 KEY, 10 FSKK, 11 MOD, 12 AF, 13 SQLS (main block diagram, PDF page 13 and 60, where it is drawn as J1302) |
| [TUNER] | `START` and `KEY` for an external tuner (AH-4), and 14 V | `START` is read back as `TCON` (P0_4) and driven from `ESTA`; `KEY` reaches the CPU as `EKEY`; see "The [TUNER] jack and `TCON`" |
| [SEND] | send input | joins `HSENT` with RL101/Q101 on the RF board and reaches the CPU as `HSENI`, P2_15 (not P6_8, which is USB VBUS sense) |
| [ALC], [KEY], [DC], [ANT] | as the manual describes | [KEY] contacts are `DSHK` P2_12 and `SKYS` P2_13 |
| SD slot | on the SD unit, SDHI0 | |

### J491 pin-out

Read from the MAIN-2 sheet (PDF page 64), with the values from the parts list (PDF page 23):

| Pin | Net | On the board |
|---|---|---|
| 1 | `H3R3V` (3.3 V) | supply, for the probe's reference sense only |
| 2 | `RESET` | the CPU's reset; no pull at the socket, but IC371's 10 kΩ pull-up (R371) holds it high, and S371 shorts it to ground: a probe's nSRST must be open-drain (see [backup-and-recovery.md](backup-and-recovery.md)) |
| 3 | `TDO` | pulled up, 10 kΩ (R491, one of four in an EXB28V103 array) |
| 4 | — | pulled down, 10 kΩ (R491) |
| 5 | `TCK` | pulled down, 10 kΩ (R493) |
| 6 | `TMS` | pulled up, 10 kΩ (R491) |
| 7 | `TDI` | pulled up, 10 kΩ (R491) |
| 8 | `TRST` | pulled down, **100 kΩ** (R492) |
| 9 | — | not connected |
| 10 | GND | |

**Pin 1** is the end marked with a triangle on the main unit's top-view layout (PDF page 53): the
end towards IC351, the EEPROM. The pin-out is the same as the one icom-emu's recovery guide took
from the IC-9700, and it is now **confirmed** for the IC-7300 from its own schematic; only the
TRST pull-down value differs from jeskko's reading (100 kΩ, not 10 kΩ). It has still not been
metered on a real radio.

## Clocks

| Source | Frequency | Feeds | Status |
|---|---|---|---|
| X301 (CR-1017) | 48.000 MHz | the RZ/A1H on USB_X1/USB_X2 (clock mode 1, MD_CLK high): PLL 384 MHz (48 ÷ 4 × 32); Iφ 384, Gφ 256, Bφ 128, P1φ 64, P0φ 32 MHz; spread spectrum on (MD_CLKS high) | crystal and straps confirmed (manual); the 384 MHz CPU clock **confirmed (static)** from the bootstrap's clock register writes, `FRQCR = 0x1035` and `FRQCR2 = 0x0001` (corrected 8 Dec 2026: previously inferred) |
| X1201 (CR-932) | 41.344 MHz | a voltage-controlled reference (its `VCONT` pin is driven by `REFV`, IC121's Ao9, which "REF Adjust" trims), buffered by Q1201/Q1202 and IC1211, sent to the FPGA as LVDS by IC1212 (`CLK41M_P`/`_N`) | confirmed |
| `DACLK` | 124.032 MHz | generated by the FPGA, filtered by FI1221 (a 124.032 MHz crystal filter), squared by IC1221, and used as the TX DAC's clock | confirmed; that it is 3 × 41.344 MHz from an FPGA PLL is inferred |
| RF ADC clock | not shown | the ADC block is not drawn | unknown |
| X901 (CR-1021) | 12.288 MHz | the C6745 DSP (MAIN-4); the DSP program's PLL set-up runs the core at a nominal **368.64 MHz** (× 30), after 184.32 MHz from the ROM's boot set-up | crystal confirmed (manual); 368.64 MHz **confirmed (static)**, not 393.216 MHz |
| X621, X661 | 6 MHz, 12 MHz | the USB hub, the USB codec | confirmed |
| RTC | none external | the RX-8803LC has its own crystal (Epson's datasheet); the schematic shows none | confirmed (schematic) |

The block diagram labels the filtered `DACLK` "124.033 MHz" (PDF page 60); the parts list gives
FI1221 as 124.032 MHz (PDF page 22), and this page uses the parts list. Icom's specification gives
frequency stability as better than ±0.5 ppm from −10 °C to +60 °C (Full Manual, p. 16-2; service
manual, PDF page 4). The user-visible "REF Adjust" item trims the reference (Full Manual, §13), and
is one of the settings "Load Setting" can restore; the service adjustment "REF OSC" sets it to
50.100000 MHz ±1.2 Hz on a counter (PDF page 21).

## Power

The radio runs from 13.8 V DC ±15 %, drawing 0.9 A on receive standby and 21 A at full transmit
power (Full Manual, p. 16-2). On the main unit, Torex XC6209/XC6222, TI TPS62110 and TLV70025,
Analog Devices ADP2370, NJR NJM7808 and Rohm BA033FP regulators make the rails, and the PA unit has
its own 9 V regulator (IC221) (PDF pages 22, 31). The main unit's CPU core regulator, IC221
(ADP2370, H1R18V), is fed from the always-on H3R3V rail through L221, and the operating 3R3V
regulator, IC216 (XC6222), is fed from H4V with its CE on `PWRS` (P6_14), so `PWRS` switches the
operating 3R3V rail as well as the PA board's 14V (**confirmed (manual)**, SM 10-2; corrected
8 Dec 2026: earlier sources gave IC221 from H4V and IC216 from 5V). The full rail tree is on
[hardware-reference.md](hardware-reference.md#rail-tree). Three things matter to the firmware:

- **Supply-good (P1_6, `PDV`).** IC361 watches the `HV` supply through a 56 k/22 k divider and
  raises `PDV` when it is up; with the detector's 2.8 V threshold that is about 10 V on `HV`
  (**inferred** from the divider). The firmware waits on it, and an emulator has to hold it high.
- **Reset (`RESET`).** IC371 holds the CPU in reset until the 3.3 V rail is up, and S371 on the
  main unit pulls the same line by hand. The same net is J491 pin 2. IC371's output is
  open-drain, so the line is only ever pulled down: anything else that grounds it, S371, a JTAG
  probe's open-drain nSRST, or a jumper from J491 pin 2 to pin 10, simply holds the CPU in reset
  (IC-7300 session test results, 23 Nov 2026, H5). The NJU7704F3-28A's detection voltage is
  2.8 V (the `-28` in its part number), but that is the trip point at its own sense pin, not on the
  rail. Re-read on MAIN-2 (PDF page 64), IC371 does **not** sense the 3.3 V rail directly: its
  sense input sits at the midpoint of a divider — R373 (5.6 kΩ) from the H3R3V rail down to the
  pin, R372 (68 kΩ) from the pin to ground (C372 0.1 µF decoupling) — exactly as IC361 does on
  `HV`. The pin reaches 2.8 V when the rail is 2.8 × (5.6 + 68) / 68 ≈ **3.0 V**, so the rail
  threshold is about 3.0 V, not 2.8 V (**confirmed (manual)**, MAIN-2, PDF page 64; the H5 figure of
  2.8 V on the rail was the un-divided reading). `RESET` (R371 10 kΩ pull-up, open-drain output, the
  same net as J491 pin 2 and S371) is held low until the rail crosses ≈3.0 V.
- **Soft power.** POWER (P1_7) is a key, not a switch. "Off" is the RZ/A1H's software standby: the
  firmware saves the operating state, turns off the POWER LED and backlight through the panel MCU,
  and executes WFI with IRQ7 armed. A press of at least 90 ms wakes it. EEPROM `0x3e00` bit 7
  records whether the radio was on, which decides at the next power-up between switching straight
  on and waiting for POWER. See [eeprom.md](eeprom.md) and
  [../common/hardware/rza1h.md](../common/hardware/rza1h.md), "Low-power states".

## Disagreements and open points

Where the manual and jeskko's notes disagree, the manual is followed. The old readings:

- **The reset detector is IC371, not IC373.** `notes/ic7300-hardware.md` and
  `notes/ic7300-signal-chain.md` name the second NJU7704F3 IC373 and say its `RESET` net is not
  traced to a CPU pin. The parts list (PDF page 22) and MAIN-2 (PDF page 64) give IC371, and its
  `RESET` goes to the CPU's RES pin and J491 pin 2. There is no IC373.
- **Latch strobes.** The notes give `MSTB1` to the PA's IC751 and `MSTB2` to the RF unit. The
  schematics give `MSTB1` to the RF unit's IC1301–IC1303 (PDF page 69), `MSTB2` to the main unit's
  IC141 (PDF page 63) and `PSTB` to the PA's IC751 (PDF page 73); `DSTB` loads the serial DAC
  IC121. The PA's only register is the low-pass select; RF POWER reaches the transmitter as
  `POCV`, IC121's Ao5, the APC's set point (resolved; see "IC121, the control-voltage DAC").
- **`DRESH` is not a DSP line.** The notes read P2_7 as "a second DSP reset/halt-style line". It
  is the output enable of every 74AHC595 (PDF pages 63, 69, 73).
- **The RF-unit shift-register designators (resolved).** The notes found IC1301–IC1303 in the
  parts list and IC1101–IC1103 on the block diagram, and the same IC1301 used for an RF ADC. The
  manual has IC1301–IC1303 in both places (PDF pages 28, 59, 69); there is no IC1101. The main
  unit's IC1301 is a different part, because designators restart on each unit.
- **The RF ADC.** The notes say the part number was "not legible in this scan". It is not printed
  at all: the parts list gives IC1261 and IC1301 as "RF ADC" with no order number (PDF page 22),
  and the schematic draws "RX-ADC" as an unlabelled box (PDF page 67), as Icom does for parts it
  does not want to name. The third-party identification (LTC2208-14 with an LTC6401-20 driver,
  [open-questions.md](open-questions.md), claim 6) is still unconfirmed; only the chip markings
  will settle it.
- **`DACLK` and IC1221.** The notes say IC1221 is "a crystal buffer producing 124.032 MHz" from
  X1201 and that `DACLK` is "almost certainly the ADC/DAC sample clock". The manual shows the
  FPGA producing `DACLK`, FI1221 filtering it and IC1221 squaring it for the TX DAC only (PDF
  pages 60, 67); the buffer for X1201 is IC1211. Whether the ADC also runs at 124.032 MS/s is not
  shown.
- **The tuner relays.** This page used to describe nine inductance relays, nine capacitance
  relays, a bypass pair and two measurement-bypass relays, and to say the code that shifts a
  relay pattern out had not been found. The sheet has 24 relays: `NL0`–`NL9`, `NC1`–`NC9`, `NCIN`,
  `NCOUT`, `NCRED`, `NATT1` and `NATT2`, with set and reset nets for each (PDF page 71), and 1.42
  drives them over SCIF7 (icom-emu `machines/ic7300/hw/tuner.c`, commit `61eb60d`).
- **`TCON`'s idle level (emulator corrected).** The emulator left P0_4 low, which the firmware
  takes as an AH-4 on the [TUNER] jack, so the internal tuner could never be switched on. The
  inverter and pull-ups on MAIN-3 (PDF page 65) make it idle high, and the emulator now holds it
  there (icom-emu `machines/ic7300/hw/ic7300.c`, commit `f6d2079`).
- **`REFV` (emulator comment was wrong; resolved).** icom-emu's `sr595.c` comment (commit `470ef15`) gives Ao9,
  `REFV`, as a "reflected-power reference (protection)". The sheets run `REFV` from MAIN-1 to
  X1201's `VCONT` through R1201 (PDF page 67): it is the reference oscillator's tuning voltage.
  Nothing in the emulator reads Ao9, so only the comment was affected. **Resolved:** icom-emu
  corrected the comment and README to "REF ADJUST" (commit `4ad1745`).
- **`NASBS`.** The emulator (`dsp.c`, commit `6d949f6`) says `NASBS` switches part of the APC's
  reference network. The sheet (RF unit, PDF page 69) shows it driving Q1512 (LDTC143ZE), whose
  collector switches both Q1511 (LDTA114EE, which puts **R1511 = 270 kΩ** in) and Q1513
  (RUM002N02, which puts **C1511 = 1 µF and C1513 = 1 µF** in) onto the ID-APC error amplifier's
  node. So asserting `NASBS` does **both**: it adds a 270 kΩ resistor, shifting the amplifier's
  set-point, and it hangs ≈2 µF on the node, lengthening the APC loop's time constant — together a
  low, slowly-settling drive (**confirmed (manual)** for the switching and values, PDF page 69). The
  carrier power that floor leaves is not printed and still needs a wattmeter on a radio (the
  emulator guesses 10 W). The name was briefly read `NSBS`; the sheet prints `NASBS`.
- **[REMOTE] designator (resolved 27 Dec 2026).** The jack is **J691**, confirmed on MAIN-3 (PDF
  page 65), where the CI-V bus for the second transceiver runs through EP691/C693/Q691/Q711 (the
  69x designators cluster on the same net). The earlier J611 reading was a mis-read of that sheet;
  there is no J611 (**confirmed (manual)**, MAIN-3, PDF page 65 and wiring diagram 8-1).
- **Front-unit cable (corrected 8 Dec 2026).** This page gave the display cable's main end as J1.
  It is MAIN J71 ↔ DISPLAY J601 (SM 8-1); J1 is the PA cable, MAIN J1 ↔ PA J301.
- **Old clock and rail readings (corrected 8 Dec 2026).** X301's `EXTAL` was given as tied to
  ground; `EXTAL` and `XTAL` are both unconnected. The DSP clock was assumed to be 393.216 MHz; the
  DSP program sets 368.64 MHz. See [hardware-reference.md](hardware-reference.md).
- **IC1315 is not drawn (corrected 27 Dec 2026).** An 8 December note moved IC1315 from "undrawn"
  to "drawn on 10-6/10-7". That was wrong: MAIN-5, MAIN-6 and the block diagram (PDF pages 67, 68,
  60) draw only IC1212, the other SN65LVDS1DBVR. IC1315 is a fitted part shown only in the parts
  list and on the board layout (PDF pages 22, 53); its net is not drawn anywhere, so its endpoints
  cannot be read from the manual (see the IC census and [hardware-reference.md](hardware-reference.md)).
- **Tuner pin order.** The notes give P7_1–P7_6 as `TSTB1`–`TSTB4`, `TCLK`, `TDAT`. The schematic
  has P7_1 `TSTB1`, P7_2 `TSTB2`, P7_3 `TCLK`, P7_4 `TDAT`, P7_5 `TSTB3`, P7_6 `TSTB4`, and adds P7_7
  `TOE` (PDF page 64).
- **SD pins.** The notes give P4_8–P4_14 as `SD_CMD` (twice), `SD_CLK`, `SD_D0`–`D3` and `SD_WP`.
  The schematic has eight pins, P4_8–P4_15, with a card-detect line (`SD_CD`, P4_8) and no repeat
  (PDF page 64).
- **`CRXD`/`CBSY`.** The notes list P6_10 as `CRXD` and P7_11 as `CBSY`. They are one net, named
  `CRXD/CBSY`, on two pins, as `UDRXD/UDBSY` is on P6_13 and P7_12 (PDF page 64).
- **`MCLK`.** The notes call P2_1 `MCLK`; the net is `MCK` (PDF pages 63–64). `MCLK` is an audio
  clock on the DSP sheet.
- **`USSPD` and `UCLKS`.** The notes take `USSPD` as "likely a USB suspend indicator" and
  `UCLKS` as a USB clock. `USSPD` is the CP2102's SUSPEND output through Q642, and `UCLKS` drives
  IC691's switch inputs (PDF page 65). What drives `UCLKS` is now settled: the "CI-V USB Port"
  setting, through `0x20011bb8` (icom-emu `notes/kernel-rtos.md:619`, commit `128e004`;
  **confirmed (static, 1.42)**, **confirmed (emulator)**).
- **Panel MCU marking.** The parts list gives "SX-3765C-1" (PDF page 36) and the schematic
  "SX-3765C" (PDF page 62). Both are in the manual; the schematic drops the suffix.
- **`DRESD` polarity and order (resolved).** `notes/ic7300-signal-chain.md` used to say the
  firmware drives P2_6 low once and never again, which would hold the DSP in reset. It is corrected
  on icom-emu main (commit `fdd8a7f`): the bulk port set-up drives P2_6 low at boot, and the DSP
  bring-up later writes PSR2 with `0x00800000` (P2_7, `DRESH`, low) and then `0x00400040` at
  `0x2002b078` in 1.42, which drives P2_6 **high** and releases the DSP. That `DRESD` also drives
  IC902's write-protect pin, through R927 (22 Ω), is now confirmed from the schematic (PDF
  page 66): while the DSP is held in reset, its flash is write-protected.
- **P1_8–P1_15: analogue or digital? (resolved).** `notes/ic7300-signal-chain.md` used to read them
  as digital threshold flags. Renesas's manual (§27.7.7) puts AN0–AN7 on exactly these pins, and the
  emulator's meter path uses the A/D converter. They are the meter inputs, and the note now says so
  (icom-emu commit `4eeeb74`).
- **Claim 14 reversed (resolved).** This page and [open-questions.md](open-questions.md) first
  recorded claim 14 ("removing D422 alone opens TX 0.1–74.8 MHz") as refuted. That reading took
  `FUN_2003bd34`'s bit 7 + 2 × bit 6 as the selector and missed the remap (3 to 0, n to n + 1) that
  follows it. With the remap, the claim and jeskko's rows stand (icom-emu `notes/diode-matrix.md`,
  commit `69ab778`).
- **"64 MB" flash.** Some notes call IC391 "64 MB" and IC902 "32 MB". They are 64 and 32 Mbit
  (8 and 4 MiB). See [../common/hardware/flash-eeprom.md](../common/hardware/flash-eeprom.md).
- **P2_12/P2_13: paddle inputs or the KEY jack? (resolved).** The emulator and earlier versions of
  this page called them the paddle inputs, from the firmware's keyer. The schematic names them
  `DSHK` and `SKYS`, the two contacts of the [KEY] jack, each with a 47 kΩ pull-up (PDF pages 64,
  69). The two readings agree: the jack takes a paddle, and the keyer reads `SKYS` as dot and
  `DSHK` as dash; the net names alone do not settle which is which (icom-emu
  `machines/ic7300/hw/ic7300.c`, commit `6112eed`).
- **HB-7300's hardware map.** VK3TR's HB-7300 (`docs/hardware.md`, with
  `docs/flash-backup-restore.md`) gives a short parts table and a feature-feasibility matrix.
  Where it agrees with this page it adds nothing new (RZ/A1H, C6745, EP4CE55F23I7N, PCM1802 and
  PCM1754, the 23LC1024 as SRAM not flash, no SDRAM on the main CPU, the J491 pin-out, which it
  takes from jeskko). Four points differ, and this page follows the service manual on each:
  - it calls the boot flash a Winbond W25-series part (most likely W25Q64). The parts list says
    Eon EN25Q64-104HIP (PDF page 22), JEDEC `1C 70 17`, and the 7300 Emulator session's review
    of HB-7300's flashrom route agrees (H5); see
    [../common/hardware/flash-eeprom.md](../common/hardware/flash-eeprom.md);
  - it places "the DSP/FPGA firmware blobs" at flash `0x18400000` and `0x187f0000`. Those are
    slot B and the slot marker of the main CPU's own flash; the DSP and FPGA images live in the
    DSP's flash IC902, which the main CPU cannot reach;
  - it calls the `SX3765 Vx.xx` strings the panel MCU's version checks. They are the main
    image's build tag; see [../common/firmware/container-format.md](../common/firmware/container-format.md),
    "Disagreements";
  - it gives the CPU clock as about 400 MHz from the 48 MHz crystal. The bootstrap writes
    `FRQCR = 0x1035`, which with the straps gives 384 MHz (**confirmed (static)**; corrected
    8 Dec 2026, previously inferred from the straps and the timer constants; see "Clocks").
    That is a reading of the register write, not a measurement on a radio, which nobody has
    made. 400 MHz is the part's rated maximum, not a reading of FRQCR.
  It also gives the DSP's memory as 256 KiB of L2 plus L1 and no external memory, and the DSP
  clock as 375–456 MHz. The memory sizes are the C6745's own (zarthur reads the same from TI's
  datasheet, `research/hardware.md`), and the main unit's parts above give it no memory beyond
  its flash IC902 (no external memory **inferred** from the parts list, not traced on the sheet). The DSP
  clock is a nominal 368.64 MHz (12.288 MHz × 30) from the DSP program's PLL set-up
  (**confirmed (static)**; added 8 Dec 2026), just below HB-7300's range, and not the 393.216 MHz an earlier assumption gave. J491's Icom order number, which
  HB-7300 gives, has not been checked against the parts list.
- **IC371's threshold (open, 23 Nov 2026).** The H5 result gave `RESET` as held low until the
  3.3 V rail exceeds about 2.8 V. The IC-7300 session has since said that figure is not in
  icom-emu's notes, so it is **unsourced** beyond the part's 2.8 V detection voltage. This page's
  reading of a 5.6 k/68 k divider in front of the detector (orientation unconfirmed) would put it
  nearer 3.0 V. Both agree that the line is open-drain and
  that grounding it is harmless; see "Power".
- **Settled 8 Dec 2026:** P2_15 `HSENI` is the [SEND] jack input; P6_14 `PWRS` is the
  operating-supply switch; P9_0/P9_1 `TXS`/`RXS` are the TX/RX state lines, `TXS` gating the
  transmit supplies; P6_8 is USB VBUS sense; `DCSX`/`DCSR` are the DSP link's reply and command
  frames. See [hardware-reference.md](hardware-reference.md#main-cpu-pins).
- **Still open:** the role of P2_14 `RTKI`; the caller of the alternate FPGA reply
  (`FPDX`/`FPSX`) and `FPSR`'s use; IC1315's exact endpoints; the RF ADC part and its clock; J901 pins 6 and 7; the
  tuner's coil values, detector scaling and tune power; when the firmware writes IC121's bias,
  `REFV` and `DRIV` channels. See
  [open-questions.md](open-questions.md).

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| Boards and board numbers; LCD and encoder on the FRONT unit | IC-7300 Service Manual (S-15218XZ-C1), PDF pages 36, 47–56 | confirmed |
| Main-unit parts, crystals, FI1221, diodes | IC-7300 Service Manual (S-15218XZ-C1), PDF page 22 | confirmed |
| Strap, J491 and reset resistor values (R302–R315, R491–R493) | IC-7300 Service Manual (S-15218XZ-C1), PDF page 23 (parts list, read on the rendered page) | confirmed |
| CPU pin-to-net table; straps and their directions; J491 wiring; IC361/IC371/S371; EEPROM and RTC wiring | IC-7300 Service Manual (S-15218XZ-C1), PDF page 64 (MAIN-2), read from the rendered sheet | confirmed |
| Strap decode: 1/0/1 is mode 3; MD_CLK 1 is USB_X1; MD_CLKS 1 is SSCG on | Renesas R01UH0403EJ0700 Rev. 7.00, Table 3.1 (p. 3-1), Tables 6.4 and 6.5 (p. 6-6) | confirmed |
| J491 pin 1 at the triangle, towards IC351 | IC-7300 Service Manual (S-15218XZ-C1), PDF page 53 (main unit, top view) | confirmed (layout drawing; not seen on a board) |
| Shift-register strobes, `DRESH` as output enable, IC121 on `DSTB` | IC-7300 Service Manual (S-15218XZ-C1), PDF pages 59, 63, 69, 72–73 | confirmed |
| CP2102 RTS/DTR through Q645/Q644 to P6_4/P6_5; SUSPEND to `USSPD`; IC691 on `UCLKS`; CI-V transceivers | IC-7300 Service Manual (S-15218XZ-C1), PDF page 65 (MAIN-3) | confirmed |
| P2_12 `DSHK` and P2_13 `SKYS` are the [KEY] jack's contacts, 47 kΩ pull-ups | IC-7300 Service Manual (S-15218XZ-C1), PDF pages 64, 69 | confirmed |
| Keyer reads P2_13 as dot, P2_12 as dash | icom-emu `machines/ic7300/hw/ic7300.c`, idle-high pin list (commit `6112eed`) | confirmed (static + emulator) |
| `DRESD` to IC902 WP; J901 | IC-7300 Service Manual (S-15218XZ-C1), PDF page 66 (MAIN-4) | confirmed |
| J901 the same part as J491 (10FLT-SM2-TB) | icom-emu `notes/hardware-debug-access.md`, J901 section (commit `14a7107`), from the service manual's parts list | confirmed |
| IC371 open-drain on `RESET`; grounding J491 pin 2 to pin 10 is equivalent to S371; `RESET` held low below about 2.8–3.0 V | IC-7300 session test results, 23 Nov 2026, H5; IC-7300 Service Manual (S-15218XZ-C1), PDF page 64 | confirmed (schematic and part) for the wiring; the rail threshold **unknown** (2.8 V detector, divider orientation unconfirmed; see "Power") |
| nSRST must be open-drain on J491 pin 2 | icom-emu `docs/RECOVERY-IC7300.md`, "OpenOCD" (commit `2a8516b`); IC-7300 Service Manual (S-15218XZ-C1), PDF page 64 | confirmed (schematic) |
| Clock chain: X1201, IC1211, IC1212, `DACLK`, FI1221, IC1221; ADC undrawn | IC-7300 Service Manual (S-15218XZ-C1), PDF pages 60 and 67 | confirmed |
| RF, PA and tuner parts | IC-7300 Service Manual (S-15218XZ-C1), PDF pages 28–35 | confirmed |
| EP1 is the main-dial encoder | IC-7300 Service Manual (S-15218XZ-C1), PDF page 45 (front-unit exploded view) | confirmed |
| [ACC] pin list | IC-7300 Service Manual (S-15218XZ-C1), PDF pages 13 and 60 | confirmed |
| `UCLKS` set from CI-V USB Port by `0x20011bb8` (Link high, Unlink low; SCIF1 off when linked); USB replies held on `UDBSY` (P7_12, IRQ4) | icom-emu `notes/kernel-rtos.md:609-634` (commit `128e004`) | confirmed (static, 1.42); confirmed (emulator) |
| Roles confirmed in firmware (RIIC2, SCIF0/1/3/5, RSPI2, SSIF, SDHI0, P1_0 `FRES`, P8_7 `RTD`) | `notes/ic7300-signal-chain.md`; `notes/kernel-rtos.md`; [../common/hardware/peripheral-map.md](../common/hardware/peripheral-map.md) | confirmed (code) |
| P1_8–P1_15 are AN0–AN7 | Renesas, *RZ/A1H Group, RZ/A1M Group User's Manual: Hardware*, R01UH0403EJ0700 Rev. 7.00, §27.7.7, p. 27-25 | confirmed |
| Meters read through the ADC | IC-7300 session handover, 22 Nov 2026, §2 ("Transmit"); icom-emu `machines/ic7300/README.md`, peripheral table (ADC) | confirmed (emulator) |
| SD run as a 4-bit bus (PMC4 = `0xffff`, `SD_OPTION` 4-bit) | stock 1.42, after it initialises a present card (PMC4 polled through boot) | confirmed (emulator); corrects the earlier one-data-line inference (`0x3bff` is the pre-init / no-card state); real hardware unverified |
| JEDEC ID `1C 70 17` | icom-emu `docs/RECOVERY-IC7300.md`, "The procedure" | inferred (the tool's expectation; not read from a radio) |
| Tuner relays: 24, their nets, chip and output order; capacitor values; W2001, C2281/C2282, R2814 | IC-7300 Service Manual (S-15218XZ-C1), PDF pages 70–71 (net names read from the sheet's text); icom-emu `machines/ic7300/hw/tuner.c`, header comment (commit `61eb60d`) | confirmed |
| BU2092: 12-bit register, DATA11 first, latch 0 = output on, OE high = all off | Rohm BU2092 datasheet, as cited in icom-emu `machines/ic7300/hw/tuner.c` (commit `61eb60d`); not held here | confirmed (secondary) |
| P7_3 = SCK7, P7_4 = TxD7 | Renesas R01UH0403EJ0700 Rev. 7.00, Table 1.5 (256-pin QFP), p. 1-28 | confirmed |
| SCIF7 clocked synchronous for the tuner; 10 ms coil pulses; resets at power-on and tuner-on; detectors sampled at `0x2002c7d0` | icom-emu `machines/ic7300/hw/tuner.c` (commit `61eb60d`); `machines/ic7300/README.md`, "Transmit power and the internal antenna tuner" (commits `6c02d60`, `8cea657`) | confirmed (static + emulator, v1.42) |
| Coil values, detector scaling, comparator polarities, pad loss, `NCRED` side, tune-carrier power | the same; none printed in the manual | inferred |
| Emulated tune results (14.1, 7.1, 28.5 MHz; 8:1 refused) | icom-emu `machines/ic7300/README.md` (commit `8cea657`); `machines/ic7300/tools/tuner_check.py` | confirmed (emulator only; rest on the inferred values) |
| `TCON`: `START` through IC701 pins 11 → 10, R852 1 MΩ, R851 47 kΩ; idle high | IC-7300 Service Manual (S-15218XZ-C1), PDF page 65 (rendered); icom-emu `machines/ic7300/hw/ic7300.c` (commit `f6d2079`) | confirmed |
| `TCON` low taken as an external tuner, blocking the internal one | icom-emu commit `f6d2079` (`tuner_jack_signal_precheck`, `0x20066154`) | confirmed (static + emulator) |
| Latch bit names, all five 595s | IC-7300 Service Manual (S-15218XZ-C1), PDF pages 63, 69 (IC1301–IC1303 rendered), 73; icom-emu `machines/ic7300/hw/sr595.c`, header comment (commit `470ef15`) | confirmed; IC141 and IC751 bit order from the emulator |
| What the firmware sets in each latch | icom-emu `machines/ic7300/hw/sr595.c` (commit `470ef15`) | confirmed (emulator, v1.42) |
| IC121's outputs Ao1–Ao12 and their nets | IC-7300 Service Manual (S-15218XZ-C1), PDF page 63 (rendered) | confirmed |
| IC121's frame and channel order | Renesas R2A20169SA datasheet R03DS0020EJ0300, "Digital Data Format", as cited in icom-emu `sr595.c` (commit `470ef15`); the firmware's power-on clear order | confirmed (datasheet not held here) |
| `REFV` to X1201 `VCONT` | IC-7300 Service Manual (S-15218XZ-C1), PDF page 67 (rendered) | confirmed |
| `POCV` as the APC set point (IC1501, D1561, `FORLP`); `NASBS` on Q1512, which switches Q1511 and Q1513; `ICCV` against `IDL` | IC-7300 Service Manual (S-15218XZ-C1), PDF page 69 (rendered) | confirmed |
| RF POWER to `POCV` through adjustment block `+0x24`; 5/50/100 % → `POCV` 51/181/255 with the emulator's EEPROM image | icom-emu `machines/ic7300/hw/dsp.c` "The transmitter" and commit `6d949f6` | confirmed (emulator); the codes depend on calibration |
| Output power as the square of `POCV` | icom-emu `machines/ic7300/hw/dsp.c` (commit `6d949f6`) | inferred |
| Diode matrix roles | icom-emu `notes/diode-matrix.md` (jeskko; PCB photos, code) | confirmed (code); population from PDF page 22 as jeskko read it |
| Per-version diode population, region codes and transmit plans; bit numbering | icom-emu `docs/FWMOD-SPEC.md` §10.1 (commit `d70bbe6`), from the service manual's parts list (PDF page 22) and `notes/diode-matrix.md`, `notes/band-plans.md` | confirmed (static, parts list); band plans confirmed (emulator, 1.42, all eight) |
| Band-plan and general-coverage TX recipes; the latter restricted and off by default | FWMOD-SPEC §1, §10.1, §10.2, §12 | confirmed (code); emulator-verified on 1.42 |
| Transmit-table selector over D419/D422, with its remap | icom-emu `notes/diode-matrix.md`, `FUN_2003bd34` (commit `69ab778`), correcting IC-7300 session test results, 22 Nov 2026, claim 14 | confirmed (static) |
| P2_6 driven high to release the DSP (PSR2 = `0x00400040` at `0x2002b078`) | icom-emu `notes/ic7300-signal-chain.md` (commit `fdd8a7f`) | confirmed (code + emulator) |
| P6_4/P6_5 inputs from RTS/DTR, active high | IC-7300 session test results, 22 Nov 2026, claim 13; PDF page 65 | confirmed (static + emulator + schematic) |
| Supply, current, stability | Icom, *IC-7300 Full Manual*, A7292-4EX-11 (August 2021), p. 16-2; IC-7300 Service Manual, PDF page 4 | confirmed |
| Power-off, standby and wake sequence | `notes/ic7300-signal-chain.md`, "Power-off and wake, traced in the emulator" | confirmed (code + emulator) |
| No Ethernet PHY | main-unit parts list, PDF pages 22–27 | confirmed |
| Boot flash Winbond W25Q64; DSP/FPGA images at `0x18400000`/`0x187f0000`; `SX3765` strings belong to the panel MCU | HB-7300 `docs/hardware.md`, `docs/flash-backup-restore.md` | contradicted (see "Disagreements") |
| DSP clock 375–456 MHz | HB-7300 `docs/hardware.md` | reported (HB-7300) |
| CPU PLL 384 MHz (`FRQCR = 0x1035`); DSP core 368.64 MHz | firmware study of E1.43 (bootstrap clock writes; DSP program PLL set-up) | confirmed (static) |
| `HSENI` P2_15 is [SEND]; `PWRS` P6_14 the operating-supply switch; `TXS`/`RXS` P9_0/P9_1, `TXS` gating T5V/T9V; P6_8 USB VBUS; IC221 from H3R3V, IC216 from H4V with CE = `PWRS`; IC1315 fitted but undrawn (parts list + layout only); display cable on MAIN J71 | IC-7300 Service Manual (S-15218XZ-C1), sheets 8-1, 10-2, 10-3, 10-6–10-8, 10-11, and PDF pages 22, 53 | confirmed (manual) |
| `TXS` ← flag bit 4, `RXS` ← flag bit 6; `DCSX`/`DCSR` in the SCIF5 reader; no caller for `FPDX`/`FPSX` | firmware study of E1.43, `0x200b7d80`, `0x200b0cf0` | confirmed (static) |

Credits: the first parts survey, the pin sweep, the tuner relay map and the diode-matrix work are
jeskko's (icom-emu `notes/`, MIT), from service-manual material his user supplied. The power-off
trace, the meter path, the `UCLKS`/`UDBSY` trace, the tuner model and fwmod's per-version
population table are the 7300 Emulator session's. Schematic facts are cited from Icom's
service manual; specifications are summarised from Icom's Full Manual. The comparison with
VK3TR's HB-7300 cites it by file and paraphrases it (it has no licence); zarthur's
`ic-7300_firmware` is MIT. See [../SOURCES.md](../SOURCES.md).
