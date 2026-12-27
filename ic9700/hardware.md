# IC-9700 hardware: units, chips, buses, connectors and clocks

The IC-9700 is built from one large MAIN unit that carries every processor, three power-amplifier
units (one per band), and a FRONT unit made of several small boards around the display. The MAIN
unit holds the Renesas RZ/A1H main CPU, a Cyclone V FPGA that does all the signal processing
between a fast ADC and a fast DAC, a TI C5517 DSP for D-STAR, an STM32 "sub CPU", a Lattice CPLD
that glues the CPU to the FPGA, two serial flashes and two EEPROMs. The front panel has its own
Renesas RL78 MCU. This page lists those parts with their service-manual references, says which
bus each hangs on (in summary; the full channel map is in
[../common/hardware/peripheral-map.md](../common/hardware/peripheral-map.md)), and gathers the
IC-9700-specific facts the common pages do not carry: the board list, the rear-panel pin-outs,
the clock tree and the serial bus to the shift registers.

All page numbers below are PDF pages of Icom, *IC-9700 Service Manual*, S-15513XZ-C1 (March
2019). This copy carries no revision history and does not itself reference the later amendment.
The June 2019 addendum, which amends the MAIN, PA and FRONT parts lists and diagrams, has
since been read; its amendments are folded in below, marked **confirmed (manual, addendum)** with
the addendum's own sheet numbers. Its Section 10 Voltage Diagram re-draws the schematic with
voltages and waveforms overlaid — no net or ball changes — so it settles parts, revisions and a
few clock values, not the pinouts the March schematic already fixed (see [../SOURCES.md](../SOURCES.md)).

See also: [signal-chain.md](signal-chain.md), [front-panel.md](front-panel.md),
[../common/hardware/rza1h.md](../common/hardware/rza1h.md),
[../common/hardware/flash-eeprom.md](../common/hardware/flash-eeprom.md),
[../common/hardware/debug-access.md](../common/hardware/debug-access.md),
[../common/hardware/display.md](../common/hardware/display.md).

## The units

| Unit | Board | What is on it | Layout pages |
|---|---|---|---|
| MAIN | B-8824F | every processor, both flashes, both EEPROMs, the ADC/DAC/clock generator, USB, LAN, audio codecs, the RF switching and receive front end, rear-panel jacks | 55, 56 |
| PA-A | B-8825D | 144 MHz: pre-driver MMG3H21NT1 (IC101), driver PD85004 (Q201), final AFT05MP075NR1 (Q301); TX/RX relay RL401; an RF SPDT switch NJG1152KA1 (IC1161 — a switch, not an amplifier) and a PIN-diode attenuator in the receive front end | 57, 58 |
| PA-B | B-8826C→D | 430 MHz: the same pre-driver, driver and final parts as PA-A; a current-sense amplifier INA199A2 (IC51); TX/RX switched by a PIN-diode quad (D401–D404), **not** a relay | 59, 60 |
| PA-C | B-8827E→F | 1200 MHz: pre-driver MMG3H21NT1 (IC141), driver PD85004 (Q101), final AFT09MS031NR1 (Q81); PLL synthesiser LMX2581 (IC271), mixer ADL5350 (IC231), preamplifier TQP3M9037 (IC321), AK1228 (IC361), MMIC BGA616 (IC191), 3.3 V LDO NJM2881F33 (IC301), SAW and IF filters; TX/RX relay RL51 | 61, 62 |
| DISPLAY | B-8828C | front MCU IC501 (R5F104LCAFB, RL78/G14), touch controller IC152, backlight driver IC101, the keys S1–S25 | 63, 64 |
| VR-A, VR-B, RIT | B-8829C, B-8830C, B-8831B | the concentric AF and RF/SQL controls and the RIT/MULTI area | 65 |
| PHONE, MIC, SD | B-8832B, B-8833B, B-8834C | [PHONES], [MIC] and the SD slot | 66 |

Which PA unit serves which band is read from the inside views (page 8: PA-A beside [144MHz ANT],
PA-C beside [1200MHz ANT]), from PA-C's 1.2 GHz synthesiser and mixer, and from the flat-cable net
prefixes (`V` 144 MHz on J9001, `U` 430 MHz on J9101, `12` 1200 MHz on J9201); the parts lists do
not say it in words. The full per-band line-up — pre-driver, driver, final, TX/RX switch and the
PA-C conversion chain — is in [hardware-reference.md](hardware-reference.md), "The PA units".

## Chips on the MAIN unit

| Ref | Part | Role | Schematic page | More |
|---|---|---|---|---|
| IC101 | R7S721001VCBG | main CPU, RZ/A1H, BGA | 74 | [../common/hardware/rza1h.md](../common/hardware/rza1h.md) |
| IC102 | MT48LC4M16A2P-6A | 8 MiB SDRAM on CS3 (graphics pack) | 74 | [../common/firmware/memory-map.md](../common/firmware/memory-map.md) |
| IC181 | S25FL127SABMFI100 | 16 MiB boot flash, SPIBSC0 | 74 | [firmware.md](firmware.md) |
| IC191, IC192 | GT24C1024-2CLI-TR | 2 × 128 KiB EEPROM, RIIC0 | 74 | [eeprom.md](eeprom.md) |
| IC251 | RX-8803LC UB | RTC, RIIC1 at `0x32`, 1 Hz on IRQ4 | 74 | |
| IC301 | LCMXO256C-4TN100C | Lattice MachXO CPLD on CS2: FPGA configuration, DV-DSP request line, strobes for the serial bus | 75 | [../common/links/fpga-link.md](../common/links/fpga-link.md) |
| IC311 | STM32F030C6T6 | Icom's "sub CPU", on SCIF3 (confirmed; see below); its SWD port (`SWDIO` on PA13, `SWCLK` on PA14), `NRST` and `BOOT0` are brought out as nets | 75 | [../common/links/front-panel.md](../common/links/front-panel.md) |
| IC331 | S25FL127SABMFI100 | 16 MiB configuration flash: DV-DSP images, FPGA bitstream; on the CPLD's `RFL_*` lines | 75 | [firmware.md](firmware.md) |
| IC502 | TMS320C5517AZCHA20 | Icom's "DV DSP": AMBE vocoder and GMSK modem, RSPI0 | 76 | [../common/links/dsp-protocol.md](../common/links/dsp-protocol.md) |
| IC7601 | 5CEFA9F23I7N | Intel Cyclone V E FPGA: all signal processing | 84, 85 | [signal-chain.md](signal-chain.md) |
| IC7501 | LTC2156IUP-14 | dual 14-bit ADC | (block diagram 70) | [signal-chain.md](signal-chain.md) |
| IC7201 | DAC3482IRKD | dual 16-bit DAC | 84 | [signal-chain.md](signal-chain.md) |
| IC8701 | AD9518-1ABCPZ | clock generator | (block diagram 70) | "Clocks" below |
| IC8691, IC8692, IC8693 | SN74AHC1GU04, SN74AHC74, SN65LVDS1 | reference buffer, the ÷2 and ÷4 dividers (24.576 and 12.288 MHz), and the LVDS driver for `FPCK` | 86 | "Clocks" below |
| IC1601 | TUSB2046IBVFR | 4-port USB hub | 79 | |
| IC1551, IC1571 | CP2102N ×2 | USB-UART bridges: **IC1551 = USB (A)** (CI-V, on SCIF0), **IC1571 = USB (B)**, read from the net prefixes (`USKA*` vs `USKB*`) and IC1571's `UDTXD2`/`UDRXD2` data nets | 79 | [civ.md](civ.md) |
| IC1531 | PCM2901E | USB audio codec | 79 | |
| IC1901 | LAN8710AI | Ethernet PHY on the CPU's ETHER MAC; MDIO address 0, reset LAN_RSTL on P9_0 | 79 | "The LAN" below |
| IC2001 | PCM1681 | 8-channel audio DAC on the I²S bus | 80 | [signal-chain.md](signal-chain.md) |
| IC2101 | PCM1802 | stereo audio ADC on the I²S bus | 80 | [signal-chain.md](signal-chain.md) |
| IC2801, IC2811, IC2821 | MC74HC4094 ×3 | serial-in shift registers (`MCK`, `MDAT`, `MSTB`) | 82 | "The port-10 serial bus" below |
| IC2851 | R2A20169SA | 12-channel D/A converter on the same `MCK`/`MDAT` serial bus as the shift registers; its Ao1–12 outputs are the control voltages POCV, 12DIDV, UDIDV, VFIDV and the other level channels (service-manual parts list and net list) | 82 | "The port-10 serial bus" below |
| IC2901 | MAX3221 | RS-232 level converter for the [DATA] jack | 82 | |
| IC3031, IC3151, IC3351 | BGA616, PGA-103+ ×2 | receive gain blocks | – | [signal-chain.md](signal-chain.md) |
| IC3061, IC3101… | NJG1650, NJG1801 ×7 | RF switches (band and antenna routing) | – | |

Parts list: page 22 (ICs), page 23 (crystals), page 32 (connectors). The roles are Icom's labels
where the inside views (page 7) or block diagram (pages 69–73) name them, and otherwise follow
from the part and its nets.

## Buses, in summary

The full channel map, with every handshake line, is in
[../common/hardware/peripheral-map.md](../common/hardware/peripheral-map.md). Read Icom's names
for the companion processors: the unit on **SCIF3** is the **sub CPU** and the unit on
**RSPI0** is the **DV DSP**. The early emulator notes and model files had them the other way
round.

| CPU interface | Device | Nets on the CPU sheet (page 74) |
|---|---|---|
| SPIBSC0 (XIP `0x18000000`) | IC181 boot flash | SFL_CK, SFL_SS, SFL_D0–D3 |
| SPIBSC1 (`0x1c000000`) | IC331, through the CPLD | RBT_CLK, RBT_CS, RBT_DI, RBT_DO (CPU side); RFL_* (CPLD to flash) |
| CS1 (`0x04000000`) | FPGA register window, read path | RZ_CS1, RZ_D0–D15 |
| CS2 (`0x08000000`) | CPLD register file | RZ_CS2, CPLD_INT, CPLD_RES, CPLD_SLP, CPLD_WAIT |
| CS3 (`0x0c000000`) | SDRAM | |
| SCIF0, async | CI-V, USB (A), through a CP2102N | bus-busy input UDBSY on P4_8, with IRQ0; data nets not recorded here |
| SCIF2, async | CI-V, the [REMOTE] jack's single-wire bus | bus-busy input CBSY on P3_0, with IRQ2; data nets not recorded here |
| SCIF1, SCIF5, async | USB (B) (data) and [DATA] (CI-V mailbox 2 when DATA Function is CI-V); confirmed (static) by the firmware study, see [civ.md](civ.md) | |
| SCIF3, clock-synchronous | sub CPU IC311 | SCSCK, SCTXD, SCRXD, SCACK, SCTRG, SCRES |
| SCIF4, async | front MCU (display unit) | LTXD, LRXD, FRES, PWRK, STBDV |
| RSPI0 | DV DSP IC502 | DSP_CK, DSP_SI, DSP_SO, DSP_STB (DSP_REQ, DSP_PD, DSP_DEMP on the CPLD sheet) |
| RIIC0 | EEPROMs | SCL, SDA |
| SSIF0/1/3/4/5 | the FPGA's I²S hub | DX_AF, DX_REC, DX_FMT, DX_MIC, DX_IF in; DR_MOD, DR_PLY out |
| ETHER (`0xE8203000`, ETHERI = GIC 359) | LAN8710AI | LAN_TX*, LAN_RX*, LAN_MDIO/MDC (MDIO bit-banged through ETHER's PIR register); LAN_RSTL on P9_0; no PHY interrupt to the CPU |
| GPIO port 10 | serial bus to the FPGA, the shift registers and other loads | P10_0–P10_15, MCK, MDAT |
| JTAG | J101 | MTCK, MTMS, MTDI, MTDO, MTRST, RES1 |

The FPGA side of CS1 is now traced structurally (OpenHamShack project, 30 Nov 2026,
internal analysis notes): the FPGA decodes an 8 KB window from A10–A12, with A1–A12, CS1,
RD, WE1 and BCLK as inputs and RZ_D0–D15 as bidirectional 3.3 V LVTTL 16 mA drivers behind one
shared output enable. **RZ_WE0 (ball B20) has no logic behind it**, so the FPGA takes writes on
WE1 only. Earlier editions took that as consistent with the firmware never writing FPGA registers
over CS1; **corrected 11 Dec 2026**: the CPU stores the mailbox-X parameter words over CS1
(traced execution of E1.50, **confirmed (static)**), and only the fabric's control registers and
the other serial-bus chips are bit-banged on port 10 (below). RSV1/RSV2 are open-drain inputs, and FC_DREQ (ball G12, to the CPU's
P1_8/DREQ0) and CPLD_WAIT (ball C13) are FPGA outputs. A later inverter-aware netlist decode
(OpenHamShack project, 30 Nov 2026 (inverter-aware netlist decode),
internal analysis notes) maps the window's four quarters, superseding the earlier
"mailbox X at offset 0" reading: `+0x000`–`+0x3FF` **ARM scratch RAM** (resolved — read back by the
one-shot bulk DMA; OpenHamShack project, 30 Nov 2026),
`+0x400`–`+0x7FF` mailbox X (the system soft CPU's parameter/status RAM), `+0x800`–`+0xFFF`
mailbox R2 (the DSP soft CPU's scope interface) and `+0x1000`–`+0x1FFF` unassigned. What the window
reads back, and the one bulk-DMA path the CPU keeps to the FPGA, are in [firmware.md](firmware.md).

The same structural work places the FPGA-side origin of two audio outputs (OpenHamShack project,
30 Nov 2026): **`DX_IF` leaves the FPGA on ball E10 (from
`MLAB.046.103.2:FFB0`) and `DX_AF` on ball H9**, the two halves of one cell; the final mux there
selects a shift stage or two parallel families (word 0 MAIN, word 1 SUB). The upstream mixer tap is
open. See [signal-chain.md](signal-chain.md).

The transmit end of the FPGA's pinout is traced too (OpenHamShack project, 30 Nov 2026 (static analysis)): **`DR_MOD` (transmit modulation) enters the FPGA
on ball H11** and reaches the `DSP.033.099/101` multipliers, and the DAC output to IC7201 is **16
DDR pairs DAD00–15 (balls `AB12`…`M20`, with FRAME on `W21`)**. The clip/filter/limiter chain
between the modulation input and the DAC is not recovered, and whether `DX_IF` follows the passband
is open (**confirmed (structural)** for the balls; the chain open). See
[signal-chain.md](signal-chain.md), "Transmit".

### The port-10 serial bus

The firmware writes FPGA registers, and some other loads, by having DMA channel 10 play a table
of words into GPIO port 10's set/reset register: a serial clock and data line bit-banged by DMA.
The CPLD register at CS2 `+0xe` chooses which device is addressed. That much is traced in the
firmware (see [../common/links/fpga-link.md](../common/links/fpga-link.md)). The service manual
adds where it goes:

- `MCK` and `MDAT` leave the CPU sheet (sheet 10-1, page 74) on port 10: `MCK` = P10_12 (ball
  E21), `MDAT` = P10_13 (ball F20), with `DX_REC` on P10_14 and `RZ_STB` on P10_15 beside them
  (**confirmed (manual)**, reading the port labels as sitting one row below the net names, which is
  how the sheet's text lays out);
- `RZ_STB` goes into the CPLD IC301, which drives the strobes `MSTB`, `PASTB` and `DSTB` (sheet
  10-2, page 75);
- `MCK` (clock) and `MDAT` (data) are shared, but the three strobes select different latches
  (page 82): `MSTB` latches the 74HC4094 shift registers IC2801 **and** IC2811, whose outputs
  switch the MAIN-unit RX/AF paths; `PASTB` latches the third 74HC4094, IC2821, whose outputs are
  the V/U-band PA on/off and tone lines (`VATONS`, `UPONS`, `UEPS`, `UATONS`, `VEPS`, `VPONS`);
  and `DSTB` latches the 12-channel D/A converter IC2851 at its `LD` pin (pin 15), with `MCK` on
  `CLK` (pin 16) and `MDAT` on `DI` (pin 17);
- IC2851 (R2A20169SA) sits on that same `MCK`/`MDAT` bus (page 82);
  its Ao1–12 outputs (POCV, 12DIDV, UDIDV, VFIDV and the rest) are the analogue control voltages
  the port-10 stream sets. From the service manual's Ao1–12 net list the channels are 0–5 PA bias
  (FIDV/DIDV per band), 6 RF power/APC, 7 drive, 8 ID-APC reference, 9 fan, 10–11 reference adjust
  (**confirmed (manual)**; the port-10 serial bus is in [peripheral-map.md](../common/hardware/peripheral-map.md));
- the FPGA and CPLD sheets also carry `FP_CLK`, `FP_TXD`, `FP_STB`, but these are **not** the
  port-10 bus: they leave the sub CPU IC311 on its pins 31, 30 and 29 and run to the FPGA sheet
  MAIN 12/13 (**confirmed (manual)**, PDF page 75). Corrected 25 Dec 2026: earlier versions listed
  them here as part of the port-10 bus.

So the "chip select at CPLD `+0xe`" is most likely the choice of which strobe the CPLD passes the
CPU's one strobe, `RZ_STB`, on to after a word has been clocked out on `MCK`/`MDAT` (**inferred**
from the nets; the CPLD's logic is not readable). It explains why mode and transmit changes produce 16-bit words on the bus
(`0x2627`/`0x2687` for USB/FM; `0x20`, `0x2487`, `0x164` at TX on), which look like band, filter
and PA-switching bits rather than FPGA register values. Those select-1 words came from the
emulator's modelled speaker and SUB state; the low byte follows those settings, and the per-mode
words stock uses (FM `0x228c`, USB `0x222c`, keyed `0x208c` on 2 m with SUB off) are in
[signal-chain.md](signal-chain.md), "Select-1 by mode, and bit 5", with the explanation in
[firmware-implementation.md](firmware-implementation.md), "How select-1's low byte is built".

### The LAN: ETHER and the LAN8710AI as the firmware uses them

The [LAN] jack J1901 is driven by the RZ/A1H's own Ethernet controller, ETHER (E-DMAC, E-MAC
and the TSU, hardware manual section 26), with IC1901 as the PHY and X1901 (25 MHz) as its
clock. ETHER's window runs from `0xE8203000` to the end of the TSU's CAM table at `0xE82049FC`,
with ARSTR at `0xE8204800`, and its interrupt is ETHERI, GIC 359. What E1.50 does with them was
traced in icom-emu, where both are now modelled (icom-emu `machines/ic9700/notes/bring-up.md`
gate 27; **confirmed (emulator, E1.50)** unless marked):

- **The PHY is managed by bit-banging.** The firmware drives MDC and MDIO through ETHER's PIR
  register, not through any MDIO engine, and addresses the PHY as **address 0**. A BMSR poll is
  512 PIR writes and 16 reads. It writes register 18 (SMR) back as `0x00E0`, which is the
  LAN8710A's "all capable, auto-negotiation on" strap setting with PHYAD 0.
- **Reset is LAN_RSTL on P9_0**, CPU ball **AA1** through the common-mode filter CP103 (service
  manual sheet 10-1, **confirmed (manual)**; an earlier reading put it on ball L9, which the manual
  lists among the grounds). Main pulses it low for about 100 µs at 0.23 s, then
  powers the PHY down over MDIO (BMCR 0, then `0x0800`).
- **No PHY interrupt reaches the CPU.** A task polls BMSR every 20 ms; once the link bit is set
  it also reads register 5, the partner's abilities, presumably for the duplex (**inferred**).
- **Bring-up after power-on:** ARSTR, an EDMR software reset, the MAC address from the settings
  into MAHR/MALR (Icom's OUI, `00:90:C7:xx:xx:xx`), SMR, a BMCR reset, 50 ms, BMCR `0x1200`
  (auto-negotiate, restart). Then 16 transmit and 50 receive descriptors of 16 bytes at
  `0x2080C000`, 1,600-byte buffers from `0x20558E80`, EDMR `0x40` (little-endian frame data),
  RMCR.RNC, EESIPR `0x3F7F009F`, ECMR and EDRRR. ECMR is written in three steps, `0x02`, `0x03`, `0x63`, ending with RE, TE, DM (full duplex) and PRM (promiscuous) set; DM may follow the PHY partner's abilities, while PRM looks deliberate (**inferred**). The values are **confirmed (static)** (traced execution of E1.50, 11 Dec 2026; corrected 11 Dec 2026 from "ECMR RE|TE"). Driver entry points in E1.50 main: init
  `0x201FB5A4`, descriptor set-up `0x201FB408`, receive `0x201FB69C`, PHY read `0x201FC0F4`, link
  check `0x201FC124` from the poll loop `0x201FB8BC`.
- **The checksum engine is not used** (CSMR written 0), and a received frame is dropped when RFE
  is set with any of RFS bits 0–4, 6 or 9; a multicast flag alone is accepted.
- **The driver is interrupt-driven.** ETHERI (GIC 359) is enabled (ICDISER11 bit 7) at priority
  `0x18`, left with target `0x0f`, and masked and unmasked around its handling; EESIPR is written
  once, `0x3F7F009F` as above (**confirmed (static)**, traced execution of E1.50, 12 Dec 2026).

The firmware sends traffic only after the link bit: DHCP, ARP, DNS and NTP whatever the
Network Control setting, and the RS-BA1 server only with Network Control on
([civ.md](civ.md), "The LAN side"; [../common/civ/rs-ba1.md](../common/civ/rs-ba1.md)). The
CPU-side pins and channel are in
[../common/hardware/peripheral-map.md](../common/hardware/peripheral-map.md).

## Connectors

### Rear panel

From the service manual's interface pages (pages 11–12) and parts list (page 32).

| Jack | Ref | Type | Pins and levels |
|---|---|---|---|
| [DC 13.8 V] | W51 (chassis) | | 13.8 V ±15 %, negative ground; under 18 A at full power |
| [144MHz ANT], [430MHz ANT], [1200MHz ANT] | J1, J2, J3 (chassis) | | 50 Ω; never apply more than 20 dBm (page 2) |
| [REF IN 10MHz] | W131 (chassis) | SMA, 50 Ω | 10 MHz at about −10 dBm |
| [REMOTE] | J2891 or J7402 | 3.5 mm mono | CI-V single-wire bus: tip I/O, sleeve ground; SCIF2 with busy-sense CBSY on P3_0 |
| [KEY] | J2891 or J7402 | 3.5 mm stereo | paddle (dot, dash, common) or straight key |
| [DATA] | J2901 | 2.5 mm stereo | TxD, RxD, GND; RS-232C levels through IC2901 MAX3221 |
| [ACC] | J2911 | 8-pin DIN | table below |
| [USB] | J1621 | USB type B | to the hub IC1601 (two COM ports and the audio codec) |
| [LAN] | J1901 | RJ-45 | LAN8710AI PHY |
| [EXT-SP MAIN], [EXT-SP SUB] | J2891 or J7402 | 3.5 mm mono | 4–8 Ω, over 2 W |

J2891 and J7402 are the same twin-jack part (ABA-JAK-038-K54); the inside view (page 7) labels
both pairs of jacks near J2891, so which pair is which reference is not settled here.

[ACC] pin-out (page 12):

| Pin | Name | Function | Level |
|---|---|---|---|
| 1 | RTTY | RTTY keying input | high > 2.4 V, low < 0.6 V, 2 mA max |
| 2 | GND | ground | |
| 3 | SEND | input and output: grounding it transmits; it goes low while transmitting | RX input 2–20 V; TX < 0.1 V, 200 mA max |
| 4 | MOD | modulator input | 10 kΩ; about 100 mV rms at the 50 % default of "ACC MOD Level" |
| 5 | AF/IF | fixed-level AF, or the 12 kHz receive IF ("ACC Output Select") | 4.7 kΩ; 100–300 mV rms |
| 6 | SQL S | grounded when the squelch opens | open < 0.3 V; closed > 6 V |
| 7 | 13.8 V | supply out while the radio is on | 1 A max |
| 8 | ALC | ALC input from an amplifier | −4 to 0 V, > 10 kΩ |

The 12 kHz IF on pin 5 is the only place the radio offers anything below audio processing to the
outside; it is what SDR software uses where Icom offers no I/Q output on this model.

### Front panel

[MIC] is an 8-pin modular jack: 1 microphone in, 2 +8 V out (10 mA), 3 up/down (and an external
four-key keypad through a resistor ladder of 4.7, 2.2, 1.5 and 1.5 kΩ), 4 squelch out (grounded
when open), 5 PTT, 6 PTT/keypad ground, 7 microphone ground, 8 AF out (page 10). The four keypad
keys arrive at the main CPU as front-register key bits 34–37 ([front-panel.md](front-panel.md)).

### Internal

| Ref | Part | Use |
|---|---|---|
| J101 | 10FLT-SM2-TB | main-CPU JTAG, populated; pin-out in [../common/hardware/debug-access.md](../common/hardware/debug-access.md) and against the CPU balls in [hardware-reference.md](hardware-reference.md) |
| J9001 | 30FLT-SM2-TB | flat cable to PA-A (144 MHz); net list in [hardware-reference.md](hardware-reference.md) |
| J9101 | 30FLT-SM2-TB | flat cable to PA-B (430 MHz); net list in [hardware-reference.md](hardware-reference.md) |
| J9201 | 30FLT-SM2-TB | flat cable to PA-C (1200 MHz); carries the LMX2581 programming bus; net list in [hardware-reference.md](hardware-reference.md) |
| J9301 | 40FLT-SM2-TB | flat cable to the DISPLAY unit (J601), confirmed by its RGB bus and front-panel UART; net list in [hardware-reference.md](hardware-reference.md) |
| J9401 | 12FLT-SM2-TB | flat cable to the SD-card slot; net list in [hardware-reference.md](hardware-reference.md) |
| J3071–J3121, J8661, J8801 | 20279-001E-01 | coaxial (U.FL-class) RF links between the MAIN and PA units |

Which socket goes to which unit is on the wiring diagram (pages 67–68) and the board layout
(sheet 7-1); the net lists are tabulated in
[hardware-reference.md](hardware-reference.md), "Inter-board flat-cable connector net lists".

## Clocks

| Ref | Frequency | Feeds |
|---|---|---|
| X101 | 48.000 MHz (CR-1017) | the RZ/A1H's USB_X1: clock mode 1, P0φ = 32 MHz (see [../common/hardware/rza1h.md](../common/hardware/rza1h.md)) |
| X1531 | 12.000 MHz (CR-1020) | the PCM2901 USB codec |
| X1611 | 6.000 MHz (CR-1019) in the parts list | the TUSB2046 hub (the block diagram labels it 24.000 MHz; see below) |
| X1901 | 25.000 MHz (CR-1030) | the LAN8710 PHY |
| X8601 | **49.152 MHz** (CR-1080) | the radio's reference: halved to 24.576 MHz for the AD9518 clock generator IC8701 and the FPGA, and quartered to 12.288 MHz for the DV DSP |

The reference is a 49.152 MHz crystal oscillator, specified at ±0.5 ppm from −10 to +60 °C
(page 4). It does not reach the AD9518 directly. On the clock sheet (sheet 10-13, PDF page 86)
X8601's output is buffered by IC8691 (SN74AHC1GU04) and divided by two in the first flip-flop of
IC8692 (SN74AHC74). That flip-flop's 1Q output, at **24.576 MHz**, goes three ways: through R8695
to the AD9518's `CLOCK` input; through R8694 to IC8693 (SN65LVDS1, an LVDS driver and nothing
more), which sends it to the FPGA as `FPCK_P/N`; and to the second flip-flop's clock input (2CK).
The second flip-flop halves it again, and its 12.288 MHz leaves through R8693 as `DVCK`
(**confirmed (manual)**).

The arithmetic agrees. The AD9518-1's VCO runs from 2.30 to 2.65 GHz (**confirmed (datasheet)**,
Analog Devices AD9518-1 product page; the datasheet table is not yet checked), and the firmware's set-up (R = 1, N = 96;
[hardware-reference.md](hardware-reference.md)) gives 24.576 × 96 = 2359.296 MHz, inside that
range; the VCO ÷ 2 is 1179.648 MHz and a further ÷ 6 is 196.608 MHz. From 49.152 MHz the same
R and N would need a 4.72 GHz VCO, which the part does not have. The block diagram (page 70) labels
the derived clocks:

- **1179.648 MHz**, labelled "For DAC Sampling Clock" (the AD9518's VCO ÷ 2, 48 × 24.576 MHz),
  on `DACK_P/N` to the DAC3482's `DACCLK` ([hardware-reference.md](hardware-reference.md));
- **196.608 MHz**, labelled "For ADC Sampling Clock" (4 × 49.152 MHz);
- **24.576 MHz**, sent over LVDS by IC8693: this is `FPCK`, the FPGA's reference clock
  (**inferred** from the wiring, since IC8693's only input is the divider's 1Q). The diagram places
  the label towards the 1200 MHz PLL (LMX2581) on PA-C, but the firmware programs the LMX2581 from
  196.608 MHz (see "Disagreements");
- **12.288 MHz**, labelled "For DV-DSP Core Clock" (`DVCK`).

Corrected 25 Dec 2026: earlier versions said the AD9518 took 49.152 MHz directly from X8601, and
that `FPCK` (and the DAC's data clock on `DACK_P/N`) ran at 196.608 MHz. The clock sheet shows the
÷ 2 in front of the AD9518 and IC8693 driven from it, so `FPCK` is 24.576 MHz; `DACK_P/N`
carries the DAC's 1179.648 MHz sampling clock from the AD9518's OUT1
([hardware-reference.md](hardware-reference.md)).

Every clock in the RF and DSP chain is therefore an integer multiple or fraction of 49.152 MHz,
and 48 kHz audio is 49.152 MHz / 1024. That is why one oscillator's error moves every band by
the same proportion, and why the [REF IN 10MHz] function can correct all of them together. The
labels' placement on the rotated diagram is close but not unambiguous, so the pairing of
196.608 MHz with the ADC, rather than another of the three loads drawn beside it, is **inferred**.

The structural FPGA trace (OpenHamShack project, 30 Nov 2026)
places the two clocks at the FPGA: the ADC's samples are captured DDR, on both edges of **ADCLK** at
FPGA balls N9/P9, and the main PLL reference **FPCK** (24.576 MHz, above) is on balls W16/V16, with the 10 MHz reference REF10M on ball M9. A later structural trace resolves the
data pairs (OpenHamShack project, 30 Nov 2026 (structural trace)):
**all fifteen of the LTC2156-14's LVDS pairs are captured** — channel A on nets ADDA00–ADDA06,
channel B on ADDB00–ADDB06, and the overflow pair (`OVF_N` on ball Y14, `OVF_P` on Y15, both
connected: **confirmed (manual)**, IC-9700 Service Manual, sheet 10-11, PDF page 84) — with both
DDR outputs routed, so **both channels reach the FPGA at the full 14 bits** (**confirmed (structural)**; the pair-to-bit numbering follows
the net suffixes, and the IC7501 pin drawing was not checked — see [signal-chain.md](signal-chain.md)).
Inside the FPGA the remaining clocks are PLL multiples of MCLK; the ratios are in
[signal-chain.md](signal-chain.md).

The inside view (page 7) labels a "REFERENCE OSCILLATOR (X1)" inside a shielded can, while the
parts list's only reference crystal is X8601. They are most likely the same part under a
location label.

## Power

The radio runs from 13.8 V DC ±15 %: 1.2 A in standby, under 1.8 A at maximum audio, under 18 A
transmitting at full power (page 4). The MAIN unit makes its rails with switching regulators
(MAX17503 IC1001, TPS54418 IC1041 and IC1111, MP2224 IC1101 and IC1201, TPS62110 IC1211) and a
row of linear regulators and supervisors (NJM7805, LP5912-3.3, XC62xx, S-1313, S-1200). Rail
voltages are on the voltage diagram in the block-diagram section (page 72); they are not
reproduced here.

Power on and off is the main CPU's job, not a hard switch:

- POWER is a key on the display unit (S1) wired to the CPU as `PWRK`, on P1_5 (IRQ5, active
  low);
- with the radio "off" on DC, the firmware sits in software standby (`wfi`);
- a press held at least 90 ms with P4_11 high wakes it. P4_11 is `PDV`, the supply-detect input
  on IRQ3: a wake is rejected while it is low, and its going low is the loss-of-supply path that
  saves and restarts (**confirmed (static)**; [hardware-reference.md](hardware-reference.md), "Power rails, the power key and
  standby").

**"Off" is standby, and the CPU stays powered whenever DC is present**, as on the IC-705.
Switching off sets the CPU's standby control and parks it on `wfi`; POWER (IRQ5) resumes it
with no reset. The CPU's supplies are not switched: DC feeds IC1001 (MAX17503, enable tied to
its input) to make H4V, then IC1011 makes H3R3V and IC1041 the 1.18 V core rail (Service Manual,
MAIN unit, pp. 72 and 78). PWRS (P2_2) switches only the radio's rails, and UPWS and SDPWS the
USB and SD supplies. A reset comes only from IC171 (NJU7704 voltage detector), the reset switch
S171 or SCRES; the only reset software makes is a deliberate watchdog restart, used by the
updater (IC-9700 session test results (forum claims), 22 Nov 2026, claim 18). So the only way to
give the CPU a power-on reset is to remove DC long enough for the always-on rails to fall below
IC171's threshold. How long that takes is not measured; it presumably depends on the board's
capacitance (inferred). The supercapacitor circuit (IC1091, enabled by CAPONS on P9_1) is off
while the radio is off.

**SQ6EMM's loader reads POWER on P1_5 itself.** The stock firmware sees the key through IRQ5;
SQ6EMM's A/B loader, which runs before the main image, reads the P1_5 pin directly, without the
front-panel MCU or an interrupt, and only after a power-on reset. That is why switching his
slots needs DC unplugged and POWER held as it returns
([backup-and-recovery.md](backup-and-recovery.md), recovery step 4).

CI-V can also wake it. In standby ICR1 is 0, so all eight IRQ pins are low-level sensitive, and
both CI-V receivers are off. Each CI-V port has an IRQ that follows its line activity, IRQ2
for [REMOTE] (beside CBSY on P3_0) and IRQ0 for USB (A) (beside UDBSY on P4_8), so the first
byte arriving on either port wakes the CPU, which then acks `18 01` and powers up (icom-emu `machines/ic9700/notes/bring-up.md`, gate 26;
timing in [civ.md](civ.md)).

So a radio with dead firmware does not "turn on" at all, and an EEPROM flag (bit 7 at `0x3fb40`)
lets the firmware power itself back on after a watchdog reset such as the end of an update. See
[firmware.md](firmware.md) and [eeprom.md](eeprom.md).

## Disagreements and open points

- **The CI-V busy pins.** Each CI-V driver waits for its busy input to read high before
  replying: P3_0 (CBSY) for [REMOTE], P4_8 (UDBSY) for USB (A). Read as 0, the radio parsed every
  command and built its reply but never sent it, so an emulator, or a board with a fault on
  either line, goes silent rather than refusing. The pin numbers come from the firmware; the net
  names have not been checked against the CPU sheet (page 74) here. USB (A) is served by IC1551
  (above), so `UDBSY` is that bridge's bus-busy line.

- **ADC channel and bit mapping (resolved 30 Nov 2026).** The structural trace's "12 data pairs
  plus overflow" was first read here as a single 12-bit ADC channel, then qualified to "about six
  pairs per channel" pending the schematic. A later structural trace (OpenHamShack project,
  30 Nov 2026 (structural trace)) resolves it: **all fifteen
  LTC2156-14 (IC7501) LVDS pairs are captured** — channel A on ADDA00–ADDA06, channel B on
  ADDB00–ADDB06, and the overflow pair — with both DDR outputs routed, so **both channels arrive at
  the full 14 bits**. The ball names (overflow Y14/Y15, ADCLK N9/P9, W16/V16, M9) stand; the channel and bit
  mapping is now **confirmed (structural)**, the one caveat being that the pair-to-bit numbering
  follows the net suffixes and the IC7501 pin drawing was not checked. See
  [signal-chain.md](signal-chain.md).
- **USB codec reference.** The service manual's parts list (page 22), inside view (page 7) and
  block diagram (page 71) all put the PCM2901E at **IC1531**; IC1532 is an SN74AHC1G32 gate.
  [../common/hardware/peripheral-map.md](../common/hardware/peripheral-map.md) ("PC USB path",
  IC-9700 column) and icom-emu `notes/ic9700-hardware.md` say IC1532. The parts list is followed
  here.
- **X1611: 6 MHz or 24 MHz.** The parts list gives CR-1019 at 6.000 MHz; the block diagram
  (page 71) writes 24.000 MHz beside it. The TUSB2046 takes a 6 MHz crystal and multiplies it
  internally, so the parts list is the likelier, but neither has been measured.
- **1.2 GHz IF.** The specification (page 6) gives the receive IF as 311–371 MHz for USA, EUR
  and EXP radios; the block diagram (page 70) writes "12IF: 305.632~365.632 MHz" beside the DAC.
  The second is most likely the *transmit* IF the DAC synthesises (6.368 MHz lower), not a
  contradiction; not checked against the PA-C schematic.
- **The CPLD's family.** icom-emu `notes/ic9700-hardware.md` calls IC301 a "MachXO2-256"; the part
  number LCMXO256C is the original MachXO family. Both behave the same for this page.
- **The sub CPU's chip (resolved 27 Dec 2026).** The SCIF3 unit is IC311, labelled
  **STM32F030C6T6** on the sub-CPU sheet (sheet 10-2, PDF page 75), which carries the same
  `SCSCK`/`SCTXD`/`SCRXD`/`SCACK`/`SCTRG` nets the CPU sheet runs to SCIF3 (**confirmed (manual)**).
  Its SWD debug port is on PA13 (`SWDIO`, pin 34) and PA14 (`SWCLK`, pin 37), with `NRST` (pin 7)
  and `BOOT0` (pin 44) brought out as nets, so the part can in principle be reached for debug and
  its boot source selected; continuity to a pad or connector is still not probed on a board.
- **The June 2019 addendum** amends the MAIN, PA, DISPLAY, FRONT, VR, PHONE, MIC and SD parts
  lists. Nothing here has been checked against it (see [open-questions.md](open-questions.md)).
- **The 1200 MHz PLL reference: 196.608 MHz (disputed 4 Dec 2026, resolved from the firmware).**
  This page first read the LMX2581's reference as **24.576 MHz** fed over LVDS (IC8693,
  SN65LVDS1); the same block diagram also shows the LMX2581 OSCin as **196.608 MHz**. The firmware
  settles it: stock programs the LMX2581 from `DCREF`, OSCin 196.608 MHz with the doubler off, and
  the nominal LO outputs (about 929 MHz and 1605.632 MHz) follow from the decoded registers at that
  reference (**confirmed (static)**, one source; [hardware-reference.md](hardware-reference.md),
  "The reference oscillator and clock tree"). The block diagram's 24.576 MHz LVDS feed is `FPCK`
  to the FPGA, driven by IC8693 (SN65LVDS1) from the reference ÷ 2 (resolved 25 Dec 2026 from the
  clock sheet; see the next item and "Clocks").
- **The AD9518's own reference: 24.576 MHz (resolved 25 Dec 2026).** This page read the AD9518-1
  as fed directly from X8601 at 49.152 MHz, from the block diagram, while
  [hardware-reference.md](hardware-reference.md) decoded the firmware's set-up as programmed from a
  24.576 MHz reference (R = 1, N = 96). The clock sheet (sheet 10-13, PDF page 86) settles it for
  24.576 MHz: X8601 → IC8691 (SN74AHC1GU04) → IC8692 (SN74AHC74) ÷ 2, whose 1Q drives the AD9518's
  `CLOCK` input through R8695 (**confirmed (manual)**), and only that reference puts N = 96 inside
  the AD9518-1's 2.30–2.65 GHz VCO range (**confirmed (datasheet)**, from the
  Analog Devices AD9518-1 product page; the datasheet table is not yet checked). Corrected 25 Dec 2026:
  earlier versions said the AD9518 took 49.152 MHz directly and that `FPCK` ran at 196.608 MHz.
- **P4_11** (needed high for power-on) is `PDV`, the supply-detect input (answered; see "Power"
  and [hardware-reference.md](hardware-reference.md)). **IC2851** (R2A20169SA) is identified from the service manual as the
  port-10 12-channel D/A converter (see "The port-10 serial bus"); the roles of its Ao1–12 level
  channels, first wanted on 4 Dec 2026, are now tabulated from the service-manual nets in
  [hardware-reference.md](hardware-reference.md), "Transmit hardware" (channel 6 = Ao7 `POCV`, as
  [signal-chain.md](signal-chain.md) also has it).
- **When the LAN is set up.** icom-emu's `hw/rza1/ether.c` header (from a QEMU trace of 22 Nov
  2026) puts the second ETHER set-up at 3.78 s; gate 27 of `machines/ic9700/notes/bring-up.md`
  puts it "after power-on (6.8 s here)". Both describe the same sequence; the time follows when
  POWER was pressed in each run (**inferred**). Neither is a real radio's timing.
- **LAN8710AI or LAN8710A.** The parts list has the LAN8710AI; icom-emu models the LAN8710A
  (PHY id `0x0007`/`0xC0F1`, "rev 1"), from the LAN8710A/LAN8720A data sheet DS00002164. The "I"
  is the industrial-temperature grade of the same part (**inferred** from the part number). The
  real IC1901's identifier registers have not been read.
- **The PHY's interrupt pin** is not wired to the CPU by the firmware's evidence (it polls); the
  schematic net from IC1901's nINT has not been checked here.

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| Units, board numbers | IC-9700 Service Manual S-15513XZ-C1 (March 2019), board layouts (PDF pages 55–66); the June-2019 addendum's board-layout section (Section 7) for the revision bumps PA-B →D and PA-C →F and the VR-B (B-8830C) and SD (B-8834C) numbers | confirmed (manual); the revisions confirmed (manual, addendum) |
| PA-A = 144 MHz, PA-B = 430 MHz, PA-C = 1200 MHz | SM inside views (PDF page 8); PA-C parts list (PDF page 38: LMX2581, ADL5350); flat-cable net prefixes V/U/12 on J9001/J9101/J9201 (sheet 7-1) | confirmed (manual) |
| PA per-band line-up and parts; IC1161 NJG1152KA1 is an RF SPDT switch (not a preamp); TX/RX by relay on PA-A/PA-C but PIN-diode quad on PA-B; final AFT05MP075NR1 on PA-A/PA-B and AFT09MS031NR1 on PA-C; PA-C's LMX2581/ADL5350/BGA616/NJM2881F33 | SM schematics, MAIN sheets 10-14/10-15/10-16 (PDF pages 87–89) | confirmed (manual); full tables in [hardware-reference.md](hardware-reference.md) |
| Inter-board flat cables: J9001→PA-A, J9101→PA-B, J9201→PA-C (carrying the LMX2581 bus), J9301→DISPLAY, J9401→SD card; full net lists | SM board-layout sheet 7-1 (PDF page 55), checked against sheets 7-3/7-5/7-7/7-10 | confirmed (manual); tables in [hardware-reference.md](hardware-reference.md) |
| Front MCU IC501 = R5F104LCAFB (RL78/G14) | SM parts list (PDF page 41) and DISPLAY schematic (sheet 10-17, PDF page 90), re-read character-by-character 27 Dec 2026; the June-2019 addendum agrees (its parts list and schematic) | confirmed (manual) |
| Main-CPU ball map, JTAG header J101 pinout and CPU JTAG balls, the CPU-sheet devices IC171/IC201/IC251 | SM CPU sheet 10-1 (PDF page 74) | confirmed (manual); tables and caveats in [hardware-reference.md](hardware-reference.md) |
| MAIN-unit IC parts and references | SM parts list (PDF page 22) | confirmed |
| Crystals X101, X1531, X1611, X1901, X8601 | SM parts list (PDF page 23) | confirmed |
| Connector parts J101, J1621, J1901, J2891, J7402, J2901, J2911, J9001–J9401 | SM parts list (PDF page 32) | confirmed |
| Chip-to-sheet placement | SM schematics (PDF pages 74–86): text of each sheet | confirmed |
| Bus nets per CPU interface | SM CPU sheet (PDF page 74), CPLD/sub-CPU sheet (PDF page 75), DV-DSP sheet (PDF page 76), FPGA sheets (PDF pages 84–85) | confirmed (nets) |
| CPU-side use of each interface | IC-9700 session handover, 22 Nov 2026, §1; icom-emu `machines/ic9700/notes/bring-up.md` gates 6–17 | confirmed (code + emulator) |
| MCK/MDAT on the CPU sheet; MSTB/PASTB/DSTB on the CPLD sheet; MSTB latches the 74HC4094s IC2801+IC2811, PASTB latches IC2821, DSTB latches the DAC IC2851 (`LD`) | SM PDF pages 74, 75, 82 | confirmed (manual) |
| Port-10 pins: `MCK` P10_12 (E21), `MDAT` P10_13 (F20), `DX_REC` P10_14, `RZ_STB` P10_15; `RZ_STB` into IC301, which drives `MSTB`, `PASTB`, `DSTB` | IC-9700 Service Manual, sheet 10-1, PDF page 74; CPLD sheet, PDF page 75 | confirmed (manual), reading the port labels one row below the net names; `+0xe` choosing the strobe inferred |
| `FP_CLK`/`FP_TXD`/`FP_STB` from IC311 pins 31/30/29 to the FPGA, not port 10 | IC-9700 Service Manual, PDF page 75 | confirmed (manual) |
| Sub CPU IC311 = STM32F030C6T6; SWD port `SWDIO` (PA13, pin 34)/`SWCLK` (PA14, pin 37), `NRST` (pin 7), `BOOT0` (pin 44) as nets; `SCSCK`/`SCTXD`/`SCRXD`/`SCACK`/`SCTRG` to the CPU's SCIF3 | IC-9700 Service Manual, sheet 10-2, PDF page 75 | confirmed (manual); on-board continuity to a pad not probed |
| Port-10 bus = those shift registers, chosen by strobe | the nets above with `machines/ic9700/notes/bring-up.md` gates 6 and 23 | inferred |
| IC2851 R2A20169SA is a 12-channel D/A converter on the `MCK`/`MDAT` bus, latched by `DSTB` on `LD` (pin 15), `MCK` on `CLK` (pin 16), `MDAT` on `DI` (pin 17); Ao1–12 → POCV, 12DIDV, UDIDV, VFIDV etc. | SM parts list and net list (PDF page 82) | confirmed (manual); the per-channel level roles to be checked against the Ao1–12 net list |
| Rear-panel and [ACC] pin-outs and levels | SM §3, interface information (PDF pages 11–12) | confirmed |
| [MIC] pin-out and keypad ladder | SM §3 (PDF page 10) | confirmed |
| Reference 49.152 MHz, ±0.5 ppm | SM parts list (PDF page 23); specifications (PDF page 4) | confirmed |
| Derived clocks 1179.648, 196.608, 24.576, 12.288 MHz | SM block diagram (PDF page 70), word positions read from the PDF | confirmed (labels); ADC pairing inferred; the LMX2581 takes 196.608 MHz, not 24.576 MHz (confirmed (static), [hardware-reference.md](hardware-reference.md)) |
| X8601 → IC8691 → IC8692 ÷ 2: 24.576 MHz to the AD9518 `CLOCK` input (R8695) and through IC8693 to `FPCK_P/N` (R8694); second ÷ 2 → `DVCK` 12.288 MHz (R8693) | IC-9700 Service Manual, sheet 10-13, PDF page 86 | confirmed (manual); `FPCK` = 24.576 MHz inferred from the wiring |
| N = 96 from 24.576 MHz is 2359.296 MHz, inside the AD9518-1's 2.30–2.65 GHz VCO; from 49.152 MHz it would be 4.72 GHz | Analog Devices AD9518-1 product page; the datasheet table is not yet checked; arithmetic | confirmed (datasheet) |
| Power figures | SM specifications (PDF page 4) | confirmed |
| POWER on P1_5, 90 ms, P4_11; standby `wfi` | `machines/ic9700/notes/bring-up.md` gates 3–5 | confirmed (static + emulator) |
| "Off" is software standby with the CPU's rails unswitched; reset sources; only software reset is the updater's watchdog restart; CAPONS off when off; SQ6EMM's loader reads P1_5 directly | IC-9700 session test results (forum claims), 22 Nov 2026, claim 18; IC-9700 Service Manual, MAIN unit (pp. 72, 78) | confirmed (disassembly, schematic); time for the rails to fall unknown |
| CI-V: [REMOTE] on SCIF2 with CBSY P3_0 / IRQ2, USB (A) on SCIF0 with UDBSY P4_8 / IRQ0; replies held while busy reads low; standby ICR1 = 0 and wake by a CI-V byte | icom-emu `machines/ic9700/notes/bring-up.md`, gate 26 | confirmed (static + emulator) |
| SCIF1 and SCIF5 are USB (B) and [DATA] | the same gate, by elimination; then icom-emu `machines/ic9700/notes/firmware/04-civ.md` §1, §4 and `README.md` §2.1 (commit `97d124a`) | confirmed (static) |
| The two CP2102N bridges: IC1551 = USB (A), IC1571 = USB (B) | IC-9700 Service Manual, sheet 10-6, PDF page 79, from the net prefixes (`USKA*` on IC1551, `USKB*` on IC1571) and IC1571's `UDTXD2`/`UDRXD2` | confirmed (manual) |
| PCM2901E at IC1531, not IC1532 | SM parts list (PDF page 22), inside view (PDF page 7), block diagram (PDF page 71) | confirmed |
| ETHER window `0xE8203000`–`0xE82049FC`, ARSTR `+0x1800`, ETHERI GIC 359 | icom-emu `hw/rza1/ether.c` header and `hw/rza1/rz_a1h.h` (commit `ca9542e`), from the RZ/A1H hardware manual R01UH0403EJ0700 §26 and table 7.3 | confirmed (manual, as read there) |
| Ethernet interrupt-driven: ETHERI (GIC 359) enabled, priority `0x18`, target left `0x0f`, masked around handling; EESIPR written once | traced execution of E1.50, 12 Dec 2026 | confirmed (static) |
| PHY at MDIO address 0, SMR `0x00E0`, PIR bit-banging, BMSR every 20 ms, register 5 after link, no PHY interrupt; bring-up sequence, descriptors, driver addresses (E1.50) | icom-emu `machines/ic9700/notes/bring-up.md` gate 27 (commit `dfcda2b`); `machines/ic9700/hw/ic9700.c` (commit `9ea1ca0`); `hw/parts/lan8710.c` header (commit `4ee9299`) | confirmed (emulator, E1.50) |
| LAN_RSTL on P9_0, CPU ball AA1 (via CP103); 100 µs pulse at 0.23 s | IC-9700 Service Manual, sheet 10-1, for the ball; the E1.50 firmware study for the pulse | confirmed (manual) for the pin; confirmed (emulator, E1.50) for the pulse |
| DHCP, ARP, DNS and NTP sent whatever Network Control is; server only with it on | `bring-up.md` gate 27 | confirmed (emulator, E1.50) |
| CS1 is an 8 KB FPGA window (A10–A12), writes on WE1 only (RZ_WE0/ball B20 unused), RZ_D0–D15 bidirectional behind one OE; FC_DREQ (G12), CPLD_WAIT (C13) FPGA outputs | OpenHamShack project, 30 Nov 2026 (structural FPGA trace) | confirmed (structural) |
| CS1 window map: `+0x000`–`+0x3FF` ARM scratch RAM, `+0x400`–`+0x7FF` mailbox X (system soft CPU param/status RAM), `+0x800`–`+0xFFF` mailbox R2 (DSP soft CPU scope interface), `+0x1000`–`+0x1FFF` unassigned; `DX_IF` on ball E10 (`MLAB.046.103.2:FFB0`), `DX_AF` on ball H9 | OpenHamShack project, 30 Nov 2026 (inverter-aware netlist decode); `+0x000` owner internal analysis notes | confirmed (structural); the `DX_IF` upstream tap open |
| Transmit path (partial): `DR_MOD` enters the FPGA on ball H11, reaching the `DSP.033.099/101` multipliers; DAC output is 16 DDR pairs DAD00–15 (balls `AB12`…`M20`, FRAME on `W21`); clip/filter/limiter chain not recovered; `DX_IF`-follows-passband open | OpenHamShack project, 30 Nov 2026 (static analysis) | balls confirmed (structural); the chain open |
| ADC data on all 15 LTC2156-14 LVDS pairs (channel A ADDA00–06, channel B ADDB00–06, + overflow pair Y14/Y15), both channels at full 14 bits, DDR on ADCLK (N9/P9); FPCK W16/V16, REF10M M9 | OpenHamShack project, 30 Nov 2026 (structural trace) and internal analysis notes | ball names and ADC channel/bit mapping confirmed (structural; pair-to-bit numbering follows the net suffixes, IC7501 pin drawing not checked) |
| ADC overflow pair: `OVF_N` ball Y14, `OVF_P` ball Y15, both connected (corrected 25 Dec 2026: earlier versions gave Y15 alone) | IC-9700 Service Manual, sheet 10-11, PDF page 84 | confirmed (manual) |

Credits: the CPU-side map of every interface, the port-10 discovery and the power-key gates are
the 9700 Emulator session's (icom-emu, MIT). The first parts-list transcription in icom-emu
`notes/ic9700-hardware.md` and the IC-9700 DMR desk study (internal reverse-engineering notes
§1) were the starting points. Service-manual facts are cited, not copied.
