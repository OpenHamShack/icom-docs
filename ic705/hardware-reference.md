# IC-705 hardware reference (detailed)

This is the deep hardware reference for the IC-705: the full IC census, the processors and
their memories, clocks, rails, the power key and standby, the RF path as hardware (latches,
switches, PA, sensors), the interface hardware and the GPIO map. It expands
[hardware.md](hardware.md), which keeps the versions, board numbers, connectors and debug
access; the frequency plan and audio paths are on [signal-chain.md](signal-chain.md), and the
per-channel map for all four radios on
[../common/hardware/peripheral-map.md](../common/hardware/peripheral-map.md).

**Evidence marks.** Every non-obvious fact carries a mark: **confirmed** / **inferred** /
**unknown**, with a parenthetical source: **(manual)** from the service manual, a
manufacturer's datasheet or the operating manuals; **(static)** from firmware study of
705E140 (its code read, or its execution traced); **(radio)** measured on a radio. This project
has measured nothing on a radio itself; the only **(radio)** marks are measurements that the
Open705 project reports making on its own IC-705 (December 2026), and each says so. Other
facts taken from Open705 carry its own source tag ([FW] read from stock firmware, [SM] service
manual, [VM] its emulator, [HW] its radio) and "(Open705's claim; not independently checked)".
Open705 is cited as "source: Open705 (MIT), va3bpf, *file*, commit 4fc97be". A *nominal* figure is a design
or programmed value, not a measurement. Where readings disagreed, the correction is stated.

**Provenance.** **SM** is Icom, *IC-705 Service Manual Addendum*, S-15707XZ-C1 (May 2021), by
PDF page, as on [hardware.md](hardware.md). The MAIN unit is drawn twice: SM pages 40–47 for
versions #12/#13/#16/#17 and 48–55 for #32/#33/#36/#37. IC reference numbers are
**board-local**: MAIN IC201 is a regulator, RF IC201 a synthesiser. Firmware addresses are
705E140 MAIN, loaded at `0x20005000`. No firmware bytes, DSP payloads or per-unit calibration
values are reproduced.

## 1. Boards and the IC census

| Unit | What it carries | SM pages |
|---|---|---|
| MAIN | CPU, flash, EEPROMs, RTC, FPGA, IF DSP, DV DSP, sub CPU, codecs, converters, WLAN, Bluetooth, USB | 40–55 |
| RF | preselection above 25 MHz, synthesiser, mixer, V/UHF transmit chain before the PA | 57–59 |
| PA-A | pre-driver, driver, final, detectors, V/UHF preamplifiers, charger and power path | 60–62 |
| FILTER / CONNECT | transmit low-pass relay bank / side-panel jacks (no IC symbols) | 63 / 30 |
| DISPLAY | backlight, touch, ambient-light sensor, GNSS module | 38 |

The amended sheets show **107 board-local IC labels (57 MAIN, 29 RF, 16 PA-A, 5 DISPLAY), every
one with a printed part number** (**confirmed (manual)**). Grouped by job:

| Board | Reference(s) | Part | Job |
|---|---|---|---|
| MAIN | IC701 | R7S721001VCBG (RZ/A1H) | main CPU |
| MAIN | IC704 | IS25LP128F, 16 MiB QSPI NOR | boot flash |
| MAIN | IC705, IC706 | GT24C1024, 128 KiB each | EEPROM |
| MAIN | IC751 | RX8130CE | RTC (backup cell ML414HIV01E) |
| MAIN | IC703 | XC6119N30A7R | reset supervisor → CPU `RES` |
| MAIN | IC752 / IC753 | TMP303BDRLR / KX123 | temperature switch / accelerometer (uses not traced) |
| MAIN | IC521 | 10CL025ZU256I8G (Cyclone 10 LP) | FPGA |
| MAIN | IC553 | IS25LP016D, 2 MiB NOR | DSP/FPGA image flash |
| MAIN | IC202 | ADSP-21478BBCZ (SHARC) | IF DSP |
| MAIN | IC251, IC301 | AK4951AEN (#12–#17) / TLV320AIC3105 (#32–#37) | audio codecs |
| MAIN | IC273 | TPA0211DGN | speaker amplifier |
| MAIN | IC271, IC781, IC1001–1003, IC1051, IC1052 | TLV9002IDGK | AF buffer, `REFV` buffer, APC/ALC/meter network |
| MAIN | IC602 | TMS320C5517AZCHA20 | DV (D-STAR) DSP |
| MAIN | IC901 | STM32L051R8H6 | sub CPU |
| MAIN | IC111 | BH2226FV | serial DAC: `ICCV`, `DAIV`, `DRIV`, `POCV` |
| MAIN | IC161, IC191 | SN74LVC3G04DCTR | inverters (IC161: [TUNER] Start/Key) |
| MAIN | IC412, IC413, IC415 / IC414 / IC416 | SN74LVC1G04 / SN74LVC1GU04 / SN65LVDS1 | TCXO buffers, LVDS clock driver |
| MAIN | IC441, IC442 | NJG1650HB6 | RF switches round the receive attenuator |
| MAIN | IC1101 / IC1131 | CC3120MODRNMMOBR / HRM1016 | WLAN / Bluetooth modules |
| MAIN | IC1191 / IC1221 / IC1251 | PCM2901E / TUSB2046IBVFR / MAX14656EWE | USB audio / hub / charger detector |
| MAIN | others | TPS62110, ADP2370 ×2, XC6209, TPS62300 ×4, TLV70025, XC6221, LP5907 ×4, NJM2831, 74LVC2G17 ×2, SN74AHC1G32 ×2 | regulators (section 3), buffers, gates |
| RF | IC201 / IC352 | LMX2571 / ADE-2+ | synthesiser / mixer |
| RF | IC211, IC401, IC432 | BGB741L7ESD | LO and RF amplifiers |
| RF | IC152–IC156 | MC74HC4094ADTR2G | five-stage control latch chain |
| RF | IC472, IC551 | SN74CBT3251PWR | 8:1 analogue selectors (HF filters) |
| RF | 16 others | NJG1650HB6, NJG1801K75, NJG1667MD7 | RF switches |
| PA-A | IC915 | MMG3H21NT1 | pre-driver |
| PA-A | IC601–IC603 | MC74HC4094ADTR2G | PA/filter control latches |
| PA-A | IC131 | BH2226FV | second serial DAC: DA1 `FIDV` (final bias), DA2 `DIDV` (driver bias), DA3 `VUT1V`, DA4 `VUT2V` (V/UHF RX filter tuning), DA5 `TRAPV` (RF-unit trap varactors); no `FILV` or `POCV` (SM page 62) |
| PA-A | IC791, IC916, IC991 / IC901 | TLV9002IDGK / INA199A2 | detector buffer, PA analogue / current-sense amplifier |
| PA-A | IC1111, IC1112 / IC1131, IC1151 | NJG1650HB6, NJG1801K75 / NJG1152KA1 | V/UHF switching / preamplifiers |
| PA-A | IC2 / IC1 / IC151 | BQ25703A / S-80845CNMC / NJM2884U1 | charger / voltage detector / regulator |
| DISPLAY | IC181 / IC41 | GSU-141A / UC6528XBNQ4G | GNSS module / touch controller |
| DISPLAY | IC21 / IC62, IC61 | TPS61160ADRV / BH1620FVC, NJU7056F3 | backlight / ambient-light sensor and op-amp |

Part identities are **confirmed (manual)**; the "job" column comes from each part's sheet and
nets, and generic roles (the INA199A2 as the drain-current source, for one) are **inferred**.
**The receive ADC and transmit DAC are absent**: both MAIN sets draw them as empty dashed boxes
(SM pages 42, 50) and the parts lists do not name them (**unknown**).

**Codecs.** Both MAIN sets carry two codecs, IC251 and IC301: AK4951AEN on SM page 41,
**TLV320AIC3105 on SM page 49** (**confirmed (manual)**). The firmware consequence is on
[hardware.md](hardware.md#versions-and-boards).

**PA transistors.** The PA-A parts list (SM page 68) names IC915 **MMG3H21NT1**, Q931
**AFT05MS003NT1** (driver), Q945 **AFT05MS031NR1** (final) and Q1 TPCF8107 (power switching
FET) (**confirmed (manual)**). The photograph on that page labels Q931 AFT05MS031NR1; the
parts table, which carries order numbers, is taken as correct.

## 2. Processors and memories

### RZ/A1H main CPU (IC701)

**Clock mode.** Straps select clock mode 1: P0_2 `MD_CLK` pulled up by R707, P0_3 `MD_CLKS`
down by R702; X701 is a CR-1017 48.000 MHz crystal on `USB_X1`/`USB_X2` (balls AB15/AA15)
(**confirmed (manual)**, SM page 45), with EXTAL grounded and XTAL left open as clock mode 1
expects (the exact R724/R725 topology around `USB_X2` is not settled on the sheet, **unclear**). The bootstrap's first stores set `FRQCR = 0x7035`,
`FRQCR2 = 0x0001` (**confirmed (static)**, 0x180000a4), giving nominal Iφ **384 MHz** (PLL
48 ÷ 4 × 32), Gφ 256 MHz, Bφ 128 MHz, **P1φ 64 MHz** (SCIF, RSPI) and **P0φ 32 MHz** (timers,
watchdog), with the CKIO output disabled. Before that write the core runs at 128 MHz.

**Memory.** There is no external SDRAM; everything runs in the 10 MiB of on-chip RAM,
`0x20000000–0x20A00000` (**confirmed (manual)**, no memory part on SM page 45; **confirmed
(static)** for the map). Deep standby retains **only page 1, 16 KiB at `0x20004000`**
(`RRAMKP = 0x02`), holding the RAM loader and two power-transition records at `0x20004f20` and
`0x20004ff0` (**confirmed (static)**). Chip selects CS1–CS3 are not used at cold boot: there is
no IC-9700-style CPLD or FPGA aperture on the CPU bus (**confirmed (static)**, cold-boot path).

**Boot chain.** Serial-flash boot mode 3: the on-chip ROM reads IC704 with plain READ `0x03`,
three-byte addresses, no dummy cycles, at an initial Bφ/8 = **16 MHz**, then enters XIP at
`0x18000000` (**confirmed (manual)**, RZ/A1H hardware manual). The five boot/clock straps on
MAIN 6/8 are all fitted and read **MD_BOOT2/1/0 = 1/0/1** (R709/R701/R708, up/down/up) and
**MD_CLK/MD_CLKS = 1/0** (R707/R702, up/down): boot mode 3 (serial flash on SPIBSC0 channel 0,
IC704, matching the `0x18000000` XIP), clock mode 1 (48 MHz on `USB_X1`) and the spread-spectrum
clock generator off (**confirmed (manual)** for the levels, SM page 45; the mode decode
**inferred** from the RZ/A1H boot and clock tables). The bootstrap copies a 0x9bc-byte RAM loader to `0x20004000`, enters it at
`0x20004840`, and the loader decompresses the selected MAIN slot to `0x20005000` (**confirmed
(static)**). The chain and the updater are on [firmware-architecture.md](firmware-architecture.md)
and [../common/hardware/flash-eeprom.md](../common/hardware/flash-eeprom.md).

### IC704 boot flash map

| IC704 offset | Size | Contents |
|---|---:|---|
| `0x000000–0x010000` | 64 KiB | single bootstrap and RAM-loader source |
| `0x010000–0x600000` | 6,225,920 B | MAIN slot A (compressed, 8-byte length header) |
| `0x600000–0xBF0000` | 6,225,920 B | MAIN slot B, same format |
| `0xBF0000–0xBF0010` | 16 B | selector: an exact 16-byte tag selects B, anything else A |
| `0xBF0010–0xC00000` | 65,520 B | reserved |
| `0xC00000–0xFC0000` | 3.75 MiB | constants, fonts, resources |
| `0xFC0000–0x1000000` | 256 KiB | opening picture, settings, reserved (subdivision not settled) |

(**confirmed (static)**.) The selector does no structural check and has no fallback: a damaged
active slot, or bootstrap, is not rescued by the stock loader (**confirmed (static)**; recovery
is on [backup-and-recovery.md](backup-and-recovery.md)).

### EEPROMs (IC705, IC706)

Two GT24C1024 on RIIC0 (P1_0 SCL, P1_1 SDA), 7-bit addresses `0x50–0x53` (A16 in the device
address), two-byte word address, 256-byte pages (**confirmed (manual)** parts; **confirmed
(static)** addressing). The firmware also bit-bangs those pins, so only one owner may drive them
at a time. Contents: [eeprom.md](eeprom.md).

### IC553 shared image flash

IC553 (IS25LP016D, 2 MiB) is on **RSPI4** (P4_0–P4_3), not SPIBSC1. The FPGA and the SHARC take
their images by listening to the read data while the CPU clocks it, at a nominal 32 MHz (byte
mode) or 16 MHz (32-bit mode) (**confirmed (static)**, 0x2011cdec).

| IC553 offset | Contents |
|---|---|
| `0x000000–0x0014B0` | C5517 bootstrap boot table (TI format, entry `0xF256`, 5 sections) |
| `0x010000–0x029998` | C5517 application boot table (entry `0xA9AC`, 11 sections, 104,750 bytes) |
| `0x040008–0x040608` | SHARC external boot kernel, 256 × 48-bit words |
| `0x040608–0x0633E4` | 231 SHARC loader records, ending with the final-vector record |
| `0x180008` | start of the FPGA configuration read |

(**confirmed (static)**.) The CPU clocks **262,148 bytes** to the SHARC (one initial word plus
65,536 interrupt-driven 32-bit words), more than the loader records need, and requests a
0x80000-byte read for the FPGA that `CONF_DONE` ends early (0x2011d3e0, 0x2011d1d4). The exact
bitstream length, whether the slice from `0x080008` is a second FPGA image, and how the C5517
reads its tables are **unknown**.

**What Open705 measured on IC553** (13 Dec 2026; source: Open705 (MIT), va3bpf,
`docs/ic705/DSP_BOOT.md` and `docs/install.md`, commit 4fc97be):

- The flash answers RDID `9F` with `9D 60 15`, ISSI IS25LP016D (**confirmed (radio)**, measured on
  a radio by the Open705 project), agreeing with the parts list.
- The SHARC program ends 144,348 bytes after `0x040008`, that is at `0x0633E4`, with erased bytes
  after it (Open705's claim; not independently checked). This is exactly the end of the loader
  records in the table above, so the two readings agree.
- On the radio the SHARC drops P7_7 ("load over") after about **188 KB** (188,044 to 188,448
  bytes, about 173 ms, the same every time), so the stock stream of 262,148 bytes is only the
  ceiling; the surplus after `0x0633E4` grows as the clock gets faster, so P7_7 falls a fixed
  time after the program starts (**confirmed (radio)**, measured on a radio by the Open705
  project).
- The FPGA raised CONF_DONE after **348,928 bytes** clocked from `0x180008`; the bitstream starts
  after 32 `FF` bytes; Open705's splitter finds it 348,812 bytes long (radio count **confirmed
  (radio)**, measured on a radio by the Open705 project; the length from the tag is Open705's
  claim; not independently checked). That narrows the "bitstream length" question below.
- The region at `0x080000` carries an 8-character tag (`30001000`) that the SHARC returns as
  version records 4 and 5. Open705 calls the region "SHARC data (filter tables etc.)" [inferred];
  [firmware.md](firmware.md#the-fpgadsp-domain-mapped) maps it as the voice-announcement clips,
  which settles that it is not a second FPGA image. See section 8 for the disagreement.

### FPGA (IC521)

**Passive configuration under CPU control**: `nCONFIG` P2_2 (out), `nSTATUS` P2_3 and
`CONF_DONE` P2_7 (in) — the MAIN 6/8 nets for these three are `RBT_CFG`, `RBT_ST` and `RBT_BT`
(**confirmed (manual)**, SM page 45), a naming difference only, not a different assignment.
Sequence (0x2011d1d4): wait `nSTATUS` high, drive `nCONFIG` low, wait
`nSTATUS` low, start an RSPI4 READ at `0x180008`, release `nCONFIG`, wait `nSTATUS` high, pump
dummy bytes by **DMA channel 1** until `CONF_DONE` rises, settle 100 ms (**confirmed (static)**).
Rails FPGA1R0V and FPGA2R5V from IC501/IC502 (TPS62300) and IC503, plus 3.3 V and 1.8 V banks
(**confirmed (manual)**, SM page 43). The fabric is not studied for this radio; no Nios soft CPU
is established (**unknown**). See [../common/links/fpga-link.md](../common/links/fpga-link.md).

Open705 ran the same sequence from its own code on a radio (source: Open705 (MIT), va3bpf,
`docs/ic705/DSP_BOOT.md`, commit 4fc97be), which adds:

- **Pin functions matter.** P4_0–P4_3 must be in **alternative function 7** for RSPI4 (PFC clear,
  PFCE and PFCAE set), while P3_0–P3_3 take function 8 for RSPI3. With RSPI4 on function 8 the
  transmitter works but receive is not connected to the pin: every byte reads `00` and CONF_DONE
  never comes (**confirmed (radio)**, measured on a radio by the Open705 project). An emulator
  that does not check pin functions will not show this.
- **`SCEN` (P1_7)** is an FPGA output with a 100 kΩ pull-down that reads high once the FPGA is
  configured; its input buffer is off by default, so `PPR1` shows 0 until `PIBC1` bit 7 is set
  ([SM], [HW]; Open705's claim; not independently checked). Open705 also notes that stock runs
  the FPGA and SHARC start only when P1_7 is high, and has not settled what P1_7 means.
- The FPGA's MSEL straps are read as passive serial, and its own configuration-flash pins (ASDO,
  nCSO) are unconnected ([SM]; Open705's claim; not independently checked).

### SHARC IF DSP (IC202) and DV DSP (IC602)

**IC202** runs from IFDSP1R2V (MAIN IC201, TPS62300) (**confirmed (manual)**, SM page 41). It boots
as an SPI slave from IC553: P7_5 releases reset, P7_6 is flow control while loading and "reply
waiting" at run time (TINT105, GIC 521), P7_7 reports boot phase. Its command channel is
**RSPI3** (P3_0–P3_3), 32-bit words at a nominal 2 MHz (**confirmed (static)**); protocol on
[../common/links/dsp-protocol.md](../common/links/dsp-protocol.md).

**IC602** (TMS320C5517) runs from DV1R3V (IC601, XC6221B132) (**confirmed (manual)**, SM page
44). The CPU reaches it on **RSPI0** (P2_12–P2_15), 45-byte transactions at a nominal 1 MHz by
DMA channels 13 (TX) and 5 (RX); P3_8 high means a report is waiting (**confirmed (static)**,
0x20200368). Its audio joins the IF DSP over `DDX_DVI`/`DDR_DVO` (SM page 167). Both DSPs' clock
sources and PLL settings, and the C5517's reset net, are **unknown**.

**What Open705 adds on the SHARC** (13 Dec 2026; source: Open705 (MIT), va3bpf,
`docs/ic705/DSP.md`, `docs/ic705/DSP_BOOT.md`, `src/dsp/board.c`, `src/dsp/rf.c`,
`src/drivers/dsp.c`, commit 4fc97be):

- **Clock.** CLKIN is **12.288 MHz**: a build that left the PLL in bypass ran the core at exactly
  that rate (**confirmed (radio)**, measured on a radio by the Open705 project). Open705 reports
  that stock's PLL steps pass through about 393 MHz (the reset multiplier), above the part's
  266 MHz rating, and that following ADI's sequence for anomaly 15000020 instead brings the core
  cleanly to **245.76 MHz**, 5,120 cycles per 48 kHz frame ([HW]; Open705's claim; not
  independently checked). This answers part of open question 8.
- **Nets** (SM, as Open705 reads them): RSPI3's DSPCK/DSPCS/DSPR go to SHARC DPI pins 5, 6, 8 and
  also to the FPGA, DSPX (SHARC → CPU) to DPI 7; P7_6 `HSK0` is SHARC DATA2 (its FLAG0–3 are not
  connected), P7_7 `HSK1` DATA1, P0_5 `RTD` DATA3, P7_3 `PSVS` DPI 12 and DATA0; P4_8 `DRESDD`,
  P3_8 `DSP_REQ`, P3_7 `DSP_DEMP` and P7_14 `DSP_PD` (GP16 and INT0) go to the C5517. No CPU pin
  carries a DSP clock; MCLK comes from the FPGA (Open705's claim; not independently checked).
- **P7_14 (`DSP_PD`) must be low** after the FPGA is configured, or the SHARC loads to the end but
  never raises P7_7 after the run word (**confirmed (radio)**, measured on a radio by the Open705
  project). Stock drives it low at that point and later high again.
- **Boot ROM.** The SHARC's boot ROM takes the first 384 32-bit words (1,536 bytes) as its kernel
  at IW `0x8C000`, which is the same span as the 256 × 48-bit kernel above (Open705's claim;
  agrees with the IC553 table).
- **Devices on the SHARC's own SPI**, each selected by a FLAG held low ([stock] read in the stock
  SHARC program, then used on the radio): FLAG7 the **receive ADC** (3-byte writes: 16-bit
  register, value; register 8 is its power mode), FLAG6 the **transmit DAC** (2-byte writes;
  without its enable write there is no RF at all, **confirmed (radio)**, measured on a radio by the
  Open705 project), FLAG8 an unidentified device written three times at start, FLAG9 a 6-bit
  0.5 dB receive attenuator and FLAG10/FLAG5 a 30 dB pad. So the converters this project could
  not name (section 1) are programmed by the SHARC, not the CPU; their parts stay **unknown**.
- **Codecs.** Both are written over the SHARC's TWI. The stock SHARC program carries set-ups for
  an AK4951A (TWI `0x12`) and a TLV320AIC3105 (`0x18`) and picks one per codec at reset: it samples
  `FLAG11` (`0x12762e`) and `FLAG12` (`0x12763d`) on the reset nets `PDN_CODEC1`/`PDN_CODEC2` before
  those nets are driven, and each flag **independently** selects the part for IC251 and IC301 — two
  decisions, not a single board-revision bit. The TWI master is the SHARC's own (writer `0x1275cd`),
  with SRU2 switching between `SCL`/`SDAT` (IC251) and `SCL2`/`SDAT2` (IC301); the main CPU is not
  involved (the 705 Emulator session's reading, 27 Dec 2026, **mechanism confirmed (static)**; on
  Open705's radio both codecs read as the TLV type). This makes the codec choice a DSP-program
  matter, as [open-questions.md](open-questions.md) F6 suspected; see
  [signal-chain.md](signal-chain.md#how-the-sharc-chooses-each-codec).
- **SPORT/DAI map** (Open705's claim; not independently checked except where tagged): every SPORT
  clock from DAI P04 and frame sync from P14, 48 kHz, two 32-bit slots. In: SPORT4A the FPGA's
  main-receiver I/Q, SPORT4B the FPGA's wide-FM output, SPORT3A the FPGA's band-scope samples,
  SPORT3B the speaker/microphone codec IC251's ADC (DAI P19), SPORT0A the USB codec IC301's ADC
  (DAI P11), SPORT5B the CPU's SSIF0 transmit (DAI P09). Out: SPORT2A the transmit I/Q to the
  FPGA (DAI P03), SPORT2B the speaker codec (DAI P13), SPORT1A the USB codec (DAI P12), SPORT6A
  DAI P05 to SSIF5, SPORT6B DAI P10 to SSIF3. Stock also drives DAI P20 (`DDX_DVI`) toward the
  C5517. The full pin/ball table, with DMA details, is on
  [signal-chain.md](signal-chain.md#the-sharc-serial-ports-sport-to-dai-map).
- Reading an empty SPORT receive buffer from the core stalls the SHARC; read SPORTs by DMA
  (**confirmed (radio)**, measured on a radio by the Open705 project).

### Sub CPU (IC901, STM32L051R8H6)

On H3R3V, so always powered with the CPU (**confirmed (manual)**, SM page 46). Link: **SCIF3,
clock-synchronous, nominal 2 Mbit/s** (P5_2 SCK, P5_3 TX, P5_4 RX doubling as active-low data
ready), request P7_11 (asserted low), acknowledge `SCACK` P7_9, DMA channel 15, reset `SCRES`
P10_7 (ball M22). D701 (an L1SS400 from `SCRES`, anode, to the main CPU's own `RES`, cathode) ties
the two resets, so a main-CPU reset also pulls the sub CPU's reset low (**confirmed (manual)**,
SM page 45; the diode's effect **inferred** from its direction). Waits: 200 µs for `SCACK` idle, 200 µs (16 ms for start/stop) for the
acknowledge, 2 ms for data ready (**confirmed (static)**, 0x20120960). Front panel:
[front-panel.md](front-panel.md).

It returns **ten** readings (status-mirror offsets 31–50, each `128 × high + low`), not
nine (**confirmed (static)**, 0x201215b4). The seven-plus-seven-bit pair is only the transport
format: the STM32 emits 10-bit ADC samples (`SUB:0x080045f4`) (corrected 8 Dec 2026: this
paragraph called them 14-bit readings). The STM32 channel-to-net wiring is now settled from the
ADC's `CHSELR` (`0xC3F3`, channels 0, 1, 4, 5, 6, 7, 8, 9, 14, 15) and the firmware's report
order (the 705 Emulator session's reading of 705E140 and the STM32 image, 27 Dec 2026, **confirmed
(static)**): the readings are, in order, pairs 0–3 the four key ladders `KI0`–`KI3` (PA0, PA1,
PC4, PC5), pair 4 `ALCL` (PA6), pair 5 `VDL` (PB0, the drain/supply voltage used by foldback),
pair 6 `THML` (PB1, the PA-A thermistor — the single input to the thermal policy), pair 7
`BTSENC_` (PA7), pair 8 `VIN_` (PA4, the external-DC-versus-battery sense) and pair 9 `TEMP` (PA5).
That **resolves** which net is pair 6: it is `THML` (PB1), and `THML` and `TEMP` (PA5, pair 9) are
distinct measurements, not the same input — MAIN7/8's `TEMP_PWS`/`TEMP` branch is pair 9, separate
from the PA thermistor net `THML` (SM pages 46, 61).

**The STM32's pins and control block, as Open705 reads them** (13 Dec 2026; source: Open705
(MIT), va3bpf, `docs/ic705/IO_MAP.md`, `src/drivers/sublink.c`, `src/drivers/bt.c`, commit
4fc97be; Open705's claim; not independently checked unless tagged):

| STM32 pin | Net [SM p86] | Role |
|---|---|---|
| PA0, PA1, PC4, PC5 | KI0–KI3 | the four front-key ladders (its ADC channels 0, 1, 14, 15) |
| PA8 / PA9 / PA10 | `FP_CLK` / `FP_TXD` / `FP_STB` | USART1 out: after each frequency change, four big-endian bytes to the FPGA (IC521), then the `FP_STB` strobe — `FP_STB` is a GPIO strobe on PA10, **not** USART1_RX (**confirmed (static)**, the 705 Emulator session, 27 Dec 2026) |
| PA11 / PA12 | `RDS` / `TDS` | RX and TX LEDs |
| PA15 | `BKLV` | backlight PWM (TIM2 CH1) to the TPS61160 |
| PB2 | `TEMP_PWS` | thermistor supply |
| PB3–PB5, PB7 | SPI1 and `SCACK` | the link to SCIF3 |
| PB6 | `SCTXS` | from CPU P4_9; Open705 raises it during transmit [VM] |
| PC9 / PC10 / PC11 | `PCK` / `PDAT` / `PLSTB` | a serial clock, data and strobe; PLSTB bursts after power-on [VM] |
| PC12 | `RESPL` | a reset line to MAIN 1/8 and the PA unit, **not** an LED |
| PC13 / PC15 | `SCTRG` (EXTI13) / `XFCK` | link request and STOP wake / XFC key |
| PH0 / PH1 | `BT_TEST` / `BTHOP` | Bluetooth module test and hold-power inputs |

Control bytes (the 22-byte block of [firmware-implementation.md](firmware-implementation.md#main--sub-cpu-scif3)):
0–1 backlight compare, big-endian, capped at 416; **2 outputs**: bit 0 RX LED, 1 TX LED,
2 `TEMP_PWS`, 3 `BT_TEST`, 4 `BTHOP` (stock keeps bit 2 set); 3–5 duplex shift and direction;
**6–10 the operating frequency in BCD**, from which the STM32 picks the band; 11 bit 0 follows
transmit; 12–13 one-shot requests for readings (each bit asks once); 14–21 the key-ladder
thresholds. Clearing `BTHOP` makes the Bluetooth module switch itself off (**confirmed (radio)**,
measured on a radio by the Open705 project). The service manual settles the synthesiser control: `PCK`/`PDAT`/`PLSTB`/`RESPL` (STM32 PC9–PC12)
cross to the RF unit through PA-A as the **RF IC201 LMX2571**'s CLK/DATA/LE/CE, so the RF PLL is
programmed by the STM32 sub CPU, not the RZ/A1H (**confirmed (manual)**, SM pages 46, 58); this
answers which part drives `PCK`/`PDAT`/`PLSTB`. `UNLK` returns the lock state to the main CPU and
gates the LO amplifier IC211. Since the STM32 also receives the operating frequency and drives
`FP_*`, part of the fine-tuning control lives in the STM32 as well (**inferred**).

## 3. Reference, clocks and power

### Clocks

The 64.512 MHz TCXO X411, its four buffered outputs (DAC IC413, FPGA IC412, ADC IC414 then LVDS
driver IC416, `REF_CLK` to the RF unit via IC415) and the `REFV` trim via IC781 are on
[hardware.md](hardware.md#clocks) (**confirmed (manual)**, SM pages 42, 167); X1191 12 MHz
clocks the PCM2901E and X1221 6 MHz the hub. The CPU's divider programming does not reveal the
DSP, FPGA or converter rates (**unknown**).

**The `REFV` trim is a PWM output** (the channel and register-level reading by the 705 Emulator
session of 705E140, 27 Dec 2026, **confirmed (static + emulator)**; Open705 first reported it as a
PWM, measured on a radio). P8_14 is `REFV`; stock puts it in function 6, which is **Motor Control
PWM channel 1G (PWM1G)** of the PWM timer block at `0xFCFF5000` — **not PWM2G** (Open705's reading)
and **not an MTU2 output**. The channel-1G registers are `PWCYR_1` (`0xFCFF50E6`) = `511` for the
period, `PWBFR_1G` (`0xFCFF50EE`, written by `0x2011B480`) for the trim, `PWCR_1` (`0xFCFF50E0`)
and `PWBTCR` (`0xFCFF5006`) = `0xF7`; at `P0φ` = 32 MHz that is about 62.6 kHz, with duty =
trim/511 (**inferred**). Its low-passed output drives X411's VCONT ([SM]). That gives the PWM
block its board role, which section 6 below left open. Held low as a GPIO the radio ran about
9 ppm low, held high about 6 ppm high, and run as stock near the middle within about 0.4 kHz at
438.5 MHz (**confirmed (radio)**, measured on a radio by the Open705 project).

The trim value is **not** summed from two sources. Stock drives the **user** REF Adjust value, a
0–511 number at EEPROM `0x39330` (RAM `0x203EAAB9`); on reset (`0x2009F8B8`) that value is seeded
from the **factory** REF OSC word at EEPROM `0x3FE18` (RAM `0x203EBEAF`, default 255), after which
the user value is what moves. A service flag at `0x20380707`, when 1, makes the output use the
factory word instead (`0x200D40C4`). Open705 quotes `0x12E` for its radio's trim, consistent with
the 0–511 range. The SHARC's 12.288 MHz CLKIN is in section 2.

### Rail tree

| Rail | Source | Load / control |
|---|---|---|
| H5R3V | IC1 TPS62110 from `VCC` | downstream converters; EN tied to input |
| H3R3V | IC2 ADP2370 | CPU I/O, sub CPU, flash, EEPROMs; EN tied to input |
| H1R18V | IC3 ADP2370 | CPU core; EN tied to input |
| 5 V analogue / 5R3V | IC31 XC6209F502 / IC41 TPS62300 | radio side, switched by firmware (`PWRS`) |
| IFDSP1R2V / FPGA1R0V, FPGA2R5V / DV1R3V | IC201 / IC501, IC502, IC503 / IC601 | SHARC / FPGA / C5517 |
| USB3R3V | H3R3V via Q1192 | PCM2901E; `USBPWS` via Q1191 |
| BT3R3V | H3R3V via Q1132 | HRM1016; `BTPWS` (P4_10) via Q1131 |
| GPS supply | H3R3V via Q181/Q182 (DISPLAY) | GSU-141A; `GPSPWS` |
| WLAN supply | switched | CC3120MOD; P2_0 high = on |

(**confirmed (manual)**, SM pages 38, 40–47; WLAN polarity **confirmed (static)**, 0x2024ee5c.)
Open705 names three more switches (source: Open705 (MIT), va3bpf, `docs/ic705/IO_MAP.md`,
`src/drivers/lcd.c`, commit 4fc97be): **P7_13 `UPWS`** turns USB3R3V (hub and PCM2901E) on via
Q1191/Q1192, which stock raises only while P3_9 shows a cable ([SM], [FW]); **P8_15 `LCD_PWS`**
powers the display unit (J71 pin 26) and **P6_7 `LCD_ON`** is the panel's DISP (J71 pin 6). Without
`LCD_PWS` the screen stays dark (**confirmed (radio)**, measured on a radio by the Open705 project).
**P7_15 `PWRS`** is the radio-side rail switch, high while on ([SM], [FW]; Open705's claim, agreeing
with this page's `PWRS`).
**The CPU and sub-CPU regulators have their enables tied to their inputs, so both processors run
whenever a battery, DC or USB source is present**; POWER does not remove their supply
(**confirmed (manual)**, SM page 40). Programmed voltages, ramp order and which radio-side rails
are off in standby are **unknown**; rail names are labels, not measurements.

### Power key, LEDs and power-off

- **`PWRK` is P8_7, active low**, also deep-standby wake bit 10 and IRQ5/GIC 37 (**confirmed
  (static)**). At a POWER wake the RAM loader polls P8_7 and, if it stays low, drives **P10_3
  `PWRDS` high, lighting the POWER LED through Q81**; it is not a supply hold (**confirmed
  (manual)**, SM pages 38, 167; **confirmed (static)**, 0x20004888). `STBYDS` drives Q82 (standby
  LED), `BATTDS` (P10_5) Q111 (CHARGE LED).
- **Power-off** (0x20078644) stops the sub CPU, persists power-policy flags, saves the transition
  records and stops the workers, then either **pulses `SCRES` low for 10 ms and forces a watchdog
  reset** (if a restart was requested, as the updater does, or a wake source is already active),
  or **enters deep standby** (**confirmed (static)**).
- **Forced reset**: `WRCSR = 0x5A5F`, `WTCNT = 0x5AFE`, `WTCSR = 0xA55F` then `0xA57F`, i.e.
  watchdog mode at P0φ/16384 from `0xFE`, overflowing after a nominal **1.024 ms** (**confirmed
  (static)**, 0x2007805c, 0x200780b4).

### Deep standby and wake

Entry (0x20078278–0x20078488): PL310 standby enable; clear `EBUSKEEPE` and `RAMBOOT` in `DSCTR`,
so wake restarts the bootstrap from flash; arm four **falling-edge** wake pins in `DSSSR`; clear
`GICC_CTLR`; `STBCR1 = 0xC0`; `WFI` (**confirmed (static)**; register meanings **confirmed
(manual)**, RZ/A1H hardware manual).

| Wake pin | `DSSSR` bit | Net |
|---|---:|---|
| P8_7 | 10 | `PWRK`; `DSFR` reads `0x8400` after a POWER wake |
| P3_9 | 13 | `VBUS`, low = USB present |
| P7_8 | 3 | `DCIN`, low = external DC present |
| P5_9 | 4 | `BTDET`, power-source detection |

**Wake is a full restart through the bootstrap**, not a resume; only the 16 KiB retained page
survives (**confirmed (static)**).

Open705 shuts its own firmware down in stock's order (L2 standby, `DSCTR` at `0xFCFF1802`, `DSSSR`
at `0xFCFF1804`, `DSESR`, `DSFR` read then cleared, GIC CPU interface off, `STBCR1 = 0xC0`, `WFI`)
and reports that an earlier test program which armed the wake source in the wrong register left a
real radio that would not wake until the battery was removed (**confirmed (radio)**, measured on a
radio by the Open705 project; source: Open705 (MIT), va3bpf, `hook/README.md`,
`src/drivers/power.c`, commit 4fc97be). Because the CPU's regulators never switch off, a wrong
wake configuration is a soft brick until every source is removed (section 7). The manual's 0.3 A "receive standby" is the receiver idling,
not POWER-off current (**confirmed (manual)**, Basic manual §11).

**`BTDET` is not Bluetooth.** P5_8 `BT_DEMP`, P5_9 `BTDET` and P5_10 `USB_INT` (balls B8, A7,
B7) are three nets. `BTDET` comes from the MAIN1/8 source-detection pair Q181/Q182, fed from
`DCIN` and `BTDETP`, which arrives from PA-A on J51 pin 18 (**confirmed (manual)**, SM pages 40,
45, 62). This settles the P5_9 question on [hardware.md](hardware.md#disagreements-and-open-points).

### Charger, battery and RTC backup

The charger is **on PA-A**: IC2 **BQ25703A** with its power FETs, current-sense branches,
`ILIM_HIZ` and `CELL_BATPRESZ`; IC1 S-80845CNMC detector; battery, DC and VBUS switches;
`RIC_SCL`/`RIC_SDA`, `CHG_OK`, `PROCHOT`, `BTDETP` and `BTVIN` cross to MAIN on J51
(**confirmed (manual)**, SM pages 40, 62). The CPU reaches it on RIIC1 (P1_2/P1_3) at `0x6B`,
beside the MAX14656 at `0x35` and the RTC at `0x32` (**confirmed (static)**, 0x200e3fe4). The
MAX14656 sits in the external USB path ahead of the hub (SM page 47).

Packs: BP-272 7.4 V 1880 mAh and BP-307 7.2 V 3050 mAh, charging at 0–40 °C; external DC
13.8 V, ≥ 5 A recommended (**confirmed (manual)**, Advanced manual 1-2…1-5). The firmware turns
the Vd reading into a display value by three-knot interpolation (raw 0/264/847 → 0/5120/16383,
extrapolating above) and grades battery level into four hysteretic states from input codes
(**confirmed (static)**, 0x200b4d4c, 0x2000b984); codes are not volts. The level routine has two
threshold banks, probably chosen by the BP-307 battery selection that 1.12 added
([firmware.md](firmware.md#releases); **inferred**), but which bank serves which pack is
**unknown**. The charger's programmed limits were not re-derived (section 8).

**Charger programming, from Open705** (13 Dec 2026; source: Open705 (MIT), va3bpf,
`docs/ic705/IO_MAP.md`, `src/drivers/charger.c`, commit 4fc97be; [FW `0x20019c00`–`0x2001a540`],
Open705's claim; not independently checked). At power-on stock writes ChargeOption0 `0x860F`
(charge inhibited, low-power mode, watchdog off), charge current 192 mA, MaxChargeVoltage
`0x20C0` (8.384 V, agreeing with [hardware.md](hardware.md#power)), input limit 500 mA and further
options; charging stays inhibited until the main program enables it under SET > Function >
Charging (Power ON). The source type comes from MAX14656 register 3, low nibble, through a
16-entry table to six kinds, each with an input limit (500, 500, 1000, 1500, 2000, 2800 mA) and
a charge current while on (64, 64, 64, 192, 192, 192 mA) and while off (192, 192, 448, 704, 960,
960 mA). Battery current and voltage are read after a one-shot ADC conversion (registers `0x28`,
`0x2C`). Open705 calls the part a BQ25713 and the RTC an RX-8803; the service manual's parts list
says BQ25703A and RX8130CE (see section 8).

The battery voltage reaches AN7 (`BTVIN`, P1_15) through a 1 MΩ / 560 kΩ divider on PA-A and
1 kΩ on MAIN, so `BTVIN` ≈ 0.359 × V_BAT, about 9.19 mV per 10-bit count at 3.3 V ([SM]; Open705's
claim; not independently checked).

The RX8130CE keeps time on its own backup cell, unrelated to the pack; register `0x1D` bit 7
`VBLF` is backup-low, bit 1 `VLF` time-loss (**confirmed (manual)**, Epson manual; use
**confirmed (static)**, 0x200e4334). The source dates a change, that the calendar is no longer reset on `VBLF` alone, to "E1.41"; no
main release 1.41 exists (1.41 is the DV DSP program's version,
[firmware.md](firmware.md#the-headers-version-fields)), so which release made it is **unknown**.

### Module power sequences

WLAN on (0x2024ee5c): P2_4 reset low, P2_0 supply high, wait, P2_4 high, wait, P2_1 `nHIB` high,
wait; off reverses it with P2_0 last. Bluetooth (0x20010b10): assert `BTRST` P4_11, enable
`BTPWS` P4_10, wait, release reset (**confirmed (static)**; delay units not settled). GNSS:
`GPSPWS` switches the supply and `GPS_RST` drives `X_RST` (**confirmed (manual)**, SM page 38).

## 4. The RF path in hardware terms

Frequency plan and filter edges: [signal-chain.md](signal-chain.md). This section adds parts and
control hardware.

### Receive front end

Above 25 MHz the RF unit carries the preselection switches, amplifiers IC401/IC432, synthesiser
**IC201 LMX2571** (programmed by the STM32 over `PCK`/`PDAT`/`PLSTB`/`RESPL`, not the RZ/A1H;
section 2) with LO amplifier IC211 (gated by `UNLK`), and mixer **IC352 ADE-2+**; HF filter
selection uses two SN74CBT3251 8:1 analogue multiplexers, IC472 and IC551 — not relays
(**confirmed (manual)**, SM pages 57–59). The
V/UHF preamplifiers are PA-A IC1131/IC1151 (NJG1152KA1). On MAIN the signal passes IC441, the
switchable attenuator (`RXATTS`/`RXTHRUS`) and IC442 into the ADC block (SM page 42). The STM32
programs the LMX2571 as bit-banged 24-bit words, MSB first, on `PCK` (LMX pin 11), `PDAT`
(pin 12) and `PLSTB`/LE (pin 13); the set-up routine (`SUB:0x08002F54`) writes registers 23, 22,
21, 20, 19, 18, 17 and 0 in that order (the 705 Emulator session's reading of the STM32 image,
27 Dec 2026; **confirmed (static)** for the mechanism, with the 184.35 MHz register words read in
the emulator). The specific per-band register values are otherwise unenumerated.

### The serial-latch control bus

Band, filter, preamplifier, attenuator and T/R selection uses no SoC SPI channel. The CPU drives
a **bit-banged bus by DMA**: `MDAT` P6_0 (ball B3), `MCK` P6_1 (D6) and four strobes
(**confirmed (manual)**, SM page 45):

| Strobe | Pin / ball | Software group | Destination |
|---|---|---:|---|
| `RFSTB` | P6_2 / C4 | 0 | RF latch chain IC152–IC156 |
| `PASTB` | P6_5 / C1 | 1 | PA-A latches IC601–IC603 |
| `DMSTB` | P6_3 / D5 | 2 | MAIN DAC IC111 (**inferred**) |
| `DPSTB` | P6_6 / D2 | 3 | PA-A DAC IC131 (**confirmed (manual)**, SM page 62) |

DMA channel 10 writes a prepared waveform into the masked port-6 set register (`PSR6`,
`0xFCFE3118`), paced by MTU2 channel 2, **LSB first**, data then clock (**confirmed (static)**,
0x2011ebbc, 0x2011ec88). **`RESL` (P10_6, ball N21) is the output enable of the PA-A latches**,
set high during startup (**confirmed (manual)**, SM pages 45, 60; **confirmed (static)**,
0x2007b258). `RESL`, `SCRES` (P10_7) and `SCEN` (P1_7, a ready input checked before FPGA/IF
start) are three different nets.

**The RF unit has no direct control cable from MAIN.** `MDAT`, `MCK`, the strobes, the LMX2571
lines (`PCK`/`PDAT`/`PLSTB`/`RESPL`), `TXS`, `UNLK` and the PA-A-generated `VUTXS`/`TRAPV` all
reach the RF unit through the PA-A unit: MAIN J51 → PA-A J101 (W2), then the 20-way board-to-board
link PA-A J51 → RF J161 (**confirmed (manual)**, SM pages 40, 57, 62). The RF latch chain
IC152–IC156 is clocked over this path, its 40 output bits all mapped on SM page 57.

| PA-A latch | Q1…Q8 (**confirmed (manual)**, SM page 60) |
|---|---|
| IC601 | `L1SS`, `L1RS`, `L2SS`, `L2RS`, `L3SS`, `L3RS`, `L4SS`, `L4RS` |
| IC602 | `L5SS`, `L5RS`, `L6SS`, `L6RS`, `L7SS`, `L7RS`, `HTXSS`, `HTXRS` |
| IC603 | `VUF1S`, `VUF2S`, `VUF3S`, `VPRES`, `UPRES`, `HF_VUSS`, `HF_VURS`, unused |

The `SS`/`RS` pairs are the set and reset coils of latching relays for the HF/50 MHz low-pass
sections and the HF T/R relay (**inferred**). Six of those sections (`L1`–`L6`, up to 33 MHz) are
on the FILTER unit; the seventh, `L7SS`/`L7RS` for 33.0–74.8 MHz, drives RL661/RL662 on the PA-A
unit itself, not the FILTER board (**confirmed (manual)**, SM pages 60, 63). Because the PA-A group holds transmit
switches, the whole bus is transmit-capable. How the firmware composes latch bytes 1–5 from the
frequency descriptor is now traced (**confirmed (static)**; see
[firmware-implementation.md](firmware-implementation.md#3-receive-chain-control-words)), but a
known software bit still does not identify its relay, switch or polarity: the bit order from
firmware byte to latch output is **unknown**.

**The latch frames on the wire, from Open705** (13 Dec 2026; source: Open705 (MIT), va3bpf,
`docs/ic705/DSP.md` "Port 6 serial outputs", `src/drivers/rf.c`, `src/drivers/radio.c`, commit
4fc97be). Open705 decoded the pins in its emulator and drove the chain from its own firmware on a
radio. Its readings agree with this page's groups and widths (40 bits on `RFSTB`, 24 on `PASTB`,
12-bit records on the two DAC strobes) and with the profile values of
[firmware-implementation.md](firmware-implementation.md#3-receive-chain-control-words)
(`c0`/`a0`/`00`/`10` in byte 0), and add meanings ([VM]; Open705's claim; not independently
checked unless tagged):

- **40-bit frame (P6_2):** byte 0 bit 7 preamp on, bit 6 P.AMP1, bit 5 P.AMP2, bit 4 attenuator
  (also set on V/UHF); byte 1 bit 0 preamp bypassed, bits 7:1 the HF band-pass filter (patterns
  change at 1.6, 2.0, 3.4, 6.9, 13.9 and 20.9 MHz, the service manual's filter edges); byte 2
  bit 6 "no attenuator", bit 7 transmit; bytes 3–4 change from 28 MHz up and on V/UHF.
- **24-bit frame (P6_5) pulses latching relays** on the PA-A unit; its resting value hides that.
  Six HF low-pass relays each have a set and a reset coil (bytes 1–2), switched at 2.0, 4.7, 7.3,
  14.35 and 21.45 MHz (the service manual's FILTER-unit edges; 50 MHz was not reached), and byte 0
  bits 2/1 switch between the HF and V/UHF paths. Coils are pulsed for 4.5–14 ms, not held. At
  power-on stock sends `02 55 55`: every filter reset, path on V/UHF. **Without the pulses no HF
  filter is in circuit after power-on and the HF antenna is cut off** (**confirmed (radio)**,
  measured on a radio by the Open705 project: an AM station's S-meter reading rose from about
  `0x1C` to `0x1C6` once the relays were pulsed).
- **DAC frames (P6_3, P6_6):** the strobe is held low as a chip select for the whole frame;
  4 bits of channel + 1 then 8 bits of value, the usual 8-channel serial-DAC format, consistent
  with the two BH2226FV. Only changed channels are sent; at power-on stock writes codes 9, 12 and
  15 (set-up) then zeros. Channel numbering is a trap: Open705's "DAC 1 channel 0" is the frame's
  address 1, which is what [signal-chain.md](signal-chain.md#transmit) calls "channel 1 (APC)".
- **DAC 1** (`DMSTB`, MAIN IC111): ch0 transmit drive (stock `0x93` at RF POWER 50 %), ch1
  non-zero only in transmit, ch2 `0x44`. **DAC 2** (`DPSTB`, PA-A IC131): ch0 `FIDV` (final bias,
  Q945), ch1 `DIDV` (driver bias, Q931), ch2/ch3 `VUT1V`/`VUT2V` tracking band-pass tuning on
  V/UHF, ch4 `TRAFV`. The final starts drawing current at `FIDV` about `0xB0`, and the tracking
  voltage is per radio (the quiet point at 89.5 MHz was `0x2A` against stock's blank-EEPROM
  `0x40` at 88 MHz) (**confirmed (radio)**, measured on a radio by the Open705 project). This
  settles `DMSTB`'s destination as a DAC (open question 7), and matches the PA-A sheet's DA1–DA5
  map — DA1 `FIDV`, DA2 `DIDV`, DA3 `VUT1V`, DA4 `VUT2V`, DA5 `TRAPV` (**confirmed (manual)**,
  SM page 62); the ch4 net the frame trace calls `TRAFV` is the sheet's `TRAPV`, the trap-varactor
  supply carried to the RF unit.
- **Port 3 receive switches:** P3_13 `RXS` (high while receiving), P3_14 `VRXS` (VHF), P3_15
  `URXS` (UHF) ([SM p85], [VM]). Transmit also raises P5_0 `TRAS` and P4_9 `SCTXS` ([VM]).

### Transmit driver and PA

Attenuators, pre-driver IC915 MMG3H21NT1, driver Q931 AFT05MS003NT1, final Q945 AFT05MS031NR1,
bias from `DIDV`/`FIDV`, then the FILTER relay bank (HF/50 MHz) or the 144/430 MHz filters
(**confirmed (manual)**, SM pages 61, 68, 166). Rated 10 W on external DC, 5 W on battery, AM a
quarter (SM page 3). A reverse-power protector (D631–D636) sits on the HF/50 MHz path; the DC
input has over-voltage and reverse-connection protection (**confirmed (manual)**, SM page 166).

### Detectors, sensors and the APC/ALC network

| Quantity | Hardware | CPU input |
|---|---|---|
| Forward / reflected, HF/50 | PA-A IC791, `HFFOR`/`HFREF` | `FORL` AN2 (P1_10), `REFL` AN3 (P1_11) |
| Forward / reflected, V/UHF | `VUFOR`/`VUREF` (PA-A2/3) | same inputs |
| Drain current | PA-A IC901 INA199A2 (**inferred**) | `IDL` AN1 (P1_9) |
| PA / board temperature | PA-A heatsink NTC R961 → `THMP`, read on MAIN by the STM32 as `THML`; MAIN7/8 `TEMP` | sub CPU (`THML` **confirmed (manual)**, SM pages 46, 61) |

(**confirmed (manual)**, SM pages 45, 46, 60, 61.) The TLV9002 network IC1001–IC1003 and
IC1051/IC1052 joins `FORL`/`REFL`/`IOP` to `FORP`/`REFP`/`ICCV`/`POCV`/`EALC` and the
`ALCV`/`DRIV` paths, with IC111 supplying `ICCV`, `DAIV`, `DRIV` and `POCV` (**confirmed
(manual)**, SM pages 40, 46). So **power control is an analogue loop closed in hardware around
DAC set-points** (**inferred** from the topology). RF POWER reaches the PA as a serial-DAC
reference, not a DSP word (**confirmed (static)**; see
[signal-chain.md](signal-chain.md#transmit)). The [SEND/ALC] jack's `EALC` enters the same
network. `FORL`/`FORP`, `REFL`/`REFP` and `POCV` are distinct domains.

Open705 scales `IDL` at about 4.7 mA per count ([VM]; 0.6 A at count 121 on its radio), which agrees
with [hardware.md](hardware.md#pins-not-on-the-common-pages)'s 512 counts for 2.35 A; it names the
AN4–AN7 nets `SKYS`, `DSHK`, `MUDL` and `BTVIN` ([SM]); and it reads the ALC level `ALCL` from the
STM32 (reading pair 39/40), which saturates as the analogue loop takes over (source: Open705 (MIT),
va3bpf, `docs/ic705/IO_MAP.md`, `docs/ic705/DSP.md` "Transmit meters", commit 4fc97be;
Open705's claim; not independently checked).

### Firmware protection layers (as designed)

All run on the main CPU (**confirmed (static)**):

- **Thermal** (0x20060788, about once a second), on pair 6, graded at raw 371 / 531 / 598 / 1023:
  **reduced power** at ≥ 531 (clears ≤ 371); **transmit inhibit** at ≥ 598 (clears ≤ 531);
  **sensor fault** at raw ≤ 6 or ≥ 983 (open or short), which inhibits and does not clear while
  transmitting. Counts are not degrees.
- **Supply foldback** (0x200625a8): a filtered Vd reading caps the power reference along two
  calibrated segments; a ceiling, not a low-voltage trip.
- **Power ceilings**: 5 / 10 / 25 / 50 / 100 % of 10 W, separately for battery and DC, 100 % on DC
  only; an unknown source state takes the lowest (0x2002f264).
- **Power reference** (0x200626f4): per-band seven-knot calibrated interpolation, thermal
  scaling, foldback, one-code slew, AM scaling. Calibration is per-unit and not reproduced.
- **Time-out timer**: OFF or 3/5/10/20/30 min, default 5 (0x2010a904).
- **Key/unkey**: an eight-phase state machine on a nominal 500 µs tick; the TX DELAY choices give
  nominal 7–30 ms (tick length **inferred** from P0φ).

The request gate does not read forward, reflected or drain-current samples; whether anything
trips on SWR or current, and the analogue loop's limits, are **unknown**.

## 5. Interface hardware

**USB.** External USB enters the MAX14656 and the **TUSB2046 hub**. Hub port 4 (pins 24/23)
goes to the CPU's **USB0**; port 1 (pins 1/2) to the **PCM2901E**, a separate USB audio device
on switched USB3R3V (**confirmed (manual)**, SM page 47). USB0 is at `0xE8010000`, GIC 73,
programmed I/O, two CDC-ACM functions (CI-V on A), self-powered (**confirmed (static)**). USB
audio crosses as analogue: no DC response, no quadrature I/Q. CI-V use: [civ.md](civ.md).
Open705 reads the same sheet (its p87) as **hub port 2 to USB0 and port 4 to the PCM2901**, the
reverse of the port numbers here; see section 8. It adds that USB0's `VBUS0` pin is fed from the
hub's port-2 power switch, so it rises only after the host has configured the hub, and that the
hub is USB 1.1, so USB0 runs at full speed with 64-byte bulk packets ([SM], [HW]; source: Open705
(MIT), va3bpf, `docs/ic705/IO_MAP.md`, `docs/card.md`, commit 4fc97be). Its USB0 driver findings
are on [firmware-implementation.md](firmware-implementation.md#6-usb-audio-wlan-and-serial-interfaces).

**Audio codecs.** IC251 and IC301 sit on the SHARC's serial ports and feed buffer IC271, speaker
amplifier IC273 and separate record paths (**confirmed (manual)**, SM pages 41, 49). The CPU sees
audio only on SSIF0/3/5 at a nominal 48 kHz frame clock from P2_9, 24-bit samples in 32-bit slots
(**confirmed (static)**). SPORT-to-codec wiring and codec settings are **unknown** to this
project's own reading; Open705's SPORT/DAI map and codec detection are in section 2. Open705 adds
that the 48 kHz bit and frame clocks on P2_8/P2_9 come **from the FPGA**, that SSIF3's data is on
P7_10 (function 2), and that SSIF3 has no clock pins of its own: stock sets the SCUX register
`SSICTRL` (`0xE820975C`) to `0x4101` so SSIF3 and SSIF5 share SSIF0's clocks, without which SSIF3
stays idle ([FW `0x200FEEE0`], **confirmed (radio)**, measured on a radio by the Open705 project;
source: Open705 (MIT), va3bpf, `docs/ic705/DSP.md` "Band scope", `src/drivers/scope_rx.c`, commit
4fc97be).

**WLAN (IC1101).** CC3120MOD on **RSPI1** (P4_4–P4_7; 8-bit, mode 0, MSB first); `WI_IRQ` P2_5
(GIC 445, edge), `nHIB` P2_1, supply P2_0, reset P2_4. Its own flash is on **RSPI2** (P8_3–P8_6),
used only by the updater with the module in reset (**confirmed (static)**; pins **confirmed
(manual)**, SM page 47). Driver and server:
[hardware.md](hardware.md#the-wlan-module-and-ti-simplelink).

**Bluetooth (IC1131).** HRM1016 (CSR8670) on **SCIF4**, P7_1 TX via R864 / P7_2 RX, no RTS/CTS
at the CPU; `BTPWS` P4_10, `BTRST` P4_11, `CPU_DEMP` P5_7 (out), `BT_DEMP` P5_8 (in), `BTPTT`
P5_6 (**confirmed (manual)**, SM pages 45, 47). Stock baud row `BRR = 25`, 8N1: **76,923 baud** at
64 MHz P1φ (**confirmed (static)**, 0x2011862c), superseding "38400", which assumed 32 MHz.
Open705 agrees on the pins and rate and adds the module side: `BTRST` also drives the module's
VREGENABLE, `BTPTT`, `CPU_DEMP` and `BT_DEMP` are its PIO[6], PIO[4] and PIO[3], and its PIO[2]
**`BTHOP` comes from the STM32** (control byte 2 bit 4): when it goes low the module powers itself
off. After a short power-off the module stays silent and needs about 10 s off
(**confirmed (radio)**, measured on a radio by the Open705 project; source: Open705 (MIT),
va3bpf, `src/drivers/bt.c`, commit 4fc97be).

**External antenna tuner (SCIF1).** The [TUNER] jack's control is a serial link on **SCIF1**, not
plain GPIO keying: TxD1 on **P4_12** (`ESTA`) and RxD1 on **P4_13** (`EKEY`), function 7. Stock sets
`SCSMR = 2`, `SCBRR = 0x67` → **1200 baud 8N1** at P1φ = 64 MHz, and the link is brought up on demand,
never at boot (init `0x2010c350`, transmit `0x2010c29c`/`0x2010c0a0`, receive `0x2010c134`, interrupts
GIC `0xE1`–`0xE4`; **confirmed (static)**, the 705 Emulator session's reading of 705E140,
27 Dec 2026). The frames are CI-V-like without the address pair: `FE FE 00 00 FD` (status/identity),
`01 01 <arg>`, `02 02` (tune), `D1 D1`, `E0 E0 "EX-4255 Adjust"` and `E1 E1` (tuner firmware
transfer) — read as the **AH-705 serial protocol** ([inferred]). This refines the "external-tuner
keying sequence" of [hardware.md](hardware.md#connectors): `EKEY` on P4_13 is this SCIF1
receive line, not an idle-high GPIO key input.

**DV-check diagnostic (SCIF5).** A transmit-only diagnostic is muxed onto two of the microSD
socket's pins: SCK5 on **P11_9** (`SD_CMD`) and TxD5 on **P11_10** (`SD_D3`), clock-synchronous,
`SCSMR = 0x82`, `SCBRR = 0xCF` (~4.8 kbit/s). It is enabled only when the 16-byte identifier at
`0x203892db` reads `SX-4075 DV Check` (routine `0x20021f94`), and it sends 6 bit-reversed bytes from
`0x205d9f0b`; the meaning of those bytes is **[open]** (**confirmed (static)**, the same source).

**GNSS (DISPLAY IC181).** **IC181 is the GSU-141A GNSS module**, not the touch controller
(**confirmed (manual)**, SM page 38): `UART0_RX` B4 ← `GPS_TXD`, `UART0_TX` B7 → `GPS_RXD`,
`X_RST` C4 ← `GPS_RST`, backup inputs `VDD_BKUP_IN` A5 and `VDD_BKUP_BAT_IN` D5. CPU side:
**SCIF2**, P4_14 TX / P4_15 RX, via J81. Stock row `BRR = 16`: **117,647 baud** at 64 MHz
(**confirmed (static)**, 0x20123470), superseding an assumed 9600. Measured rates for both links
are **unknown**. Command set: [hardware.md](hardware.md#disagreements-and-open-points).
Open705 gives `GPSPWS` as P11_1 (via Q181) and `GPS_RST` as P11_2, active low; SCIF2 pins in
function 7; and finds no 1PPS path: the module's GPIO0 ends at a capacitor (C186) and GPIO1 is
unconnected ([SM]). On its radio the module needs about 1 s from a cold supply before it answers
`@GVI`, BeiDou and Galileo bits are accepted but never yield satellites, and its clock counts from
2080-01-06 until it has satellite time (**confirmed (radio)**, measured on a radio by the Open705
project; source: Open705 (MIT), va3bpf, `src/drivers/gps.c`, commit 4fc97be).

**microSD.** SDHI0 at `0xE804E000`, DMA channel 7. On MAIN 6/8 (SM page 45) the slot sits on
P11_3–P11_11 (**confirmed (manual)**): **P11_3 `SDPWS`** switches the slot's 3.3 V through Q801
(RUM002N02) and Q802 (RZF020P01TL), high = powered; **P11_4 `SD_CD`** reaches J831's card-detect
contact through 22 Ω (R852) with a 47 kΩ pull-up to the slot supply, low = card in; **P11_5**
carries no net, only a 100 kΩ pull-down (R726) holding the SDHI0 `SD_WP` function low
(**inferred**); **P11_6–P11_11** are `SD_D1`, `SD_D0`, `SD_CLK`, `SD_CMD`, `SD_D3`, `SD_D2`, each
through 22 Ω with 100 kΩ pull-ups; and **P11_12–P11_15** are the LCD's `LCD_DE`/`LCD_HS`/`LCD_VS`/
`LCD_CLK`. SD to 2 GB, SDHC to 32 GB and SDXC are supported (**confirmed (manual)**, Basic manual
§6-1).
This corrects an earlier reading that placed `SDPWS` on P11_4 and `SD_CD` on P11_5 with the data
from P11_7 — one pin high, because the sheet's net labels sit above their wire and the pin labels
on it, so pairing each net with its nearest pin shifted every SD line up by one. The correction
agrees with Open705, which reads the same sheet as P11_3 `SDPWS`, P11_4 `SD_CD`, P11_5 `SD_WP`,
P11_6–P11_11 data and sets P11_4–P11_11 to function 2 as stock does; on its radio `SDPWS` high
powered the slot and `SD_CD` read low in 5 of 5 samples with a card and 0 of 5 without, 20 ms
after power-up (**confirmed (radio)**, measured on a radio by the Open705 project; source:
Open705 (MIT), va3bpf, `docs/card.md`, commit 4fc97be). Two traps follow: with the slot
unpowered, `SD_CD` reads low as if a card were in; and after its reset SDHI0 reports the card only
after the `SD_OPTION.CTOP` time, P1φ × 2²⁴ ≈ 262 ms. The SDHI0 module clocks are `STBCR12` bits 3:2.

**Display (from Open705).** The panel takes 480×272 RGB565 with no command interface, scanned as
530 clocks × 287 lines; data and syncs are on P6_8–P6_15 (function 6), P10_8–P10_15 and
P11_12–P11_15 (function 5); stock uses graphics plane GR2 (address register `0xFCFF770C`, 960-byte
stride), matching [firmware-implementation.md](firmware-implementation.md#12-front-controls-touch-and-display);
the panel clock register `0xFCFF7A98` is set to `0x3107` ([FW], [HW]; Open705's claim; not
independently checked; source: Open705 (MIT), va3bpf, `src/drivers/lcd.c`, commit 4fc97be).
The backlight is the DISPLAY unit's TPS61160, dimmed by the STM32's `BKLV` PWM, which the STM32
starts only after the stock power-on frames (**confirmed (radio)**, measured on a radio by the
Open705 project). The main dial's quadrature inputs are P10_0/P10_1 (`MAINDAK`/`MAINDBK`,
function 2, MTU2 TCLKA/TCLKB) ([SM]; Open705's claim).

**Display and sensors.** VDC5 channel 0 drives the 480×272 LCD as parallel RGB. Touch is **IC41
UC6528XBNQ4G** (TSC2046-compatible), bit-banged on P3_4/P3_5/P3_6 (`DCLK`/`DIN`/`DOUT`), P3_10
`CS`, P3_11 `BUSY`, P3_12 `PENIRQ`, with DMA channel 2 generating the clock (**confirmed
(static)**, 0x2008cecc). The ambient-light sensor IC62 is the likely source of `PHOTOL` on AN0
(**inferred**). The backlight control route, accelerometer and TMP303 have no traced consumer
(**unknown**). Open705 traces the light sensor's consumer: stock's automatic backlight reads AN0
(`PHOTOL`) and filters it into the STM32's backlight compare (details on
[firmware-implementation.md](firmware-implementation.md#12-front-controls-touch-and-display)),
and it reads the touch panel's raw X growing to the left and raw Y upwards, about 450–3630 by
760–3370 corner to corner, with the first sample after touch-down often several hundred off
(**confirmed (radio)**, measured on a radio by the Open705 project; source: Open705 (MIT),
va3bpf, `docs/ic705/BOARD.md`, `docs/ic705/IO_MAP.md`, commit 4fc97be).

### Inter-board cabling

Five flat-flex cables and a set of coax jumpers tie the boards together (**confirmed (manual)**,
SM pages 15, 37):

| Cable | Part | From | To | Carries |
|---|---|---|---|---|
| W2 | FFC-1056, 40-way | MAIN J51 | PA-A J101 | PA/charger control and sense, the serial-latch bus, the LMX2571 lines, `TXS`/`UNLK` (and on to the RF unit via PA-A J51) |
| W4 | FFC-1056, 40-way | MAIN J71 | DISPLAY J71 | the LCD's RGB565 data, syncs, backlight and speaker lines |
| W5 | FFC-1056, 40-way | MAIN J81 | DISPLAY J81 | keys, encoders, touch SPI, GNSS and LED drives |
| W3 | FFC-1020, 14-way | MAIN J52 | CONNECT J1 | USB D±/VBUS and the side-jack key/ALC lines |
| W1 | FFC-1020, 14-way | FILTER J2 | PA-A J603 | the six HF low-pass relay set/reset drives (`L1SS`…`L6RS`) and 5 V |

Every FFC reverses pin order end to end (pin *n* meets pin *N*+1−*n*, N = 40 or 14), and the nets
agree end to end except at **DISPLAY J71 pin 17**, drawn no-connect on the DISPLAY sheet (SM page
38) but grounded on the wiring diagram (SM page 37) and at the MAIN end (SM page 40) — harmless
either way. The coax jumpers are W9 MAIN J411 → RF J201 (`REF_CLK`), W10 MAIN J441 → RF J301
(TX/RX IF), and W6/W7/W8 between RF and PA-A. **W9's part number changed** from CAB-1355 on the
original parts list (SM page 143) to **CAB-1480** in the May 2021 amendment (SM pages 15, 37).

## 6. GPIO, MMIO and DMA

| Pin | Net | Dir. / active | Role |
|---|---|---|---|
| P0_2 / P0_3 | `MD_CLK` / `MD_CLKS` | strap | clock mode 1 |
| P0_5 | `RTD` | in | RTTY decoder bits from the SHARC |
| P1_0 / P1_1, P1_2 / P1_3 | RIIC0, RIIC1 | I/O | EEPROMs; RTC, charger, detector |
| P1_6 | `TCON` | in, idle high | [TUNER] plug-detect / Start via IC161 (not [KEY]) |
| P4_12 / P4_13 | `ESTA` / `EKEY` | SCIF1 func. 7 | [TUNER] AH-705 serial link, TxD1 / RxD1, 1200 8N1 on demand (section 5) |
| P1_7 | `SCEN` | in, high = ready | gates FPGA/IF start |
| P1_8–P1_11 | `PHOTOL`, `IDL`, `FORL`, `REFL` | AN0–AN3 | light, drain current, forward, reflected |
| AN4–AN7 | [KEY] tip, ring; mic keys; battery | analogue | CW dot/dash ladders, HM-243 keys, battery |
| P2_0 / P2_1 / P2_4 / P2_5 | WLAN supply / `nHIB` / reset / IRQ | out, out, out (low = reset), in | CC3120 |
| P2_2 / P2_3 / P2_7 | `RBT_CFG` / `RBT_ST` / `RBT_BT` (= `nCONFIG` / `nSTATUS` / `CONF_DONE`) | out / in / in | FPGA configuration |
| P2_8 / P2_9 | `SSISCK0` / `SSIWS0` | in | 48 kHz audio clocks |
| P2_12–15, P3_0–3, P4_0–3, P4_4–7, P8_3–6 | RSPI0, 3, 4, 1, 2 | periph. | DV DSP, IF DSP, IC553, WLAN, WLAN flash |
| P3_4–6, P3_10–12 | touch | bit-bang | UC6528 |
| P3_8 | DV data waiting | in, high | C5517 report |
| P3_9 / P7_8 / P5_9 | `VBUS` / `DCIN` / `BTDET` | in, low = present | source sense; wake |
| P4_10 / P4_11 | `BTPWS` / `BTRST` | out | Bluetooth |
| P4_14 / P4_15, P7_1 / P7_2 | SCIF2, SCIF4 | periph. | GNSS, Bluetooth |
| P5_2–P5_4 | SCIF3 | periph. | sub CPU; P5_4 data ready (low) |
| P5_5 / P5_6 | `MICPTT` / `BTPTT` | in, **MICPTT active high** | PTT inputs |
| P5_7 / P5_8 / P5_10 | `CPU_DEMP` / `BT_DEMP` / `USB_INT` | out / in / in | Bluetooth handshake; USB |
| P6_0 / P6_1 | `MDAT` / `MCK` | out | serial-latch bus |
| P6_2 / P6_3 / P6_5 / P6_6 | `RFSTB` / `DMSTB` / `PASTB` / `DPSTB` | out | latch strobes |
| P7_5 / P7_6 / P7_7 | IF reset / flow-ready / boot status | out / in / in | SHARC |
| P7_9 / P7_11 | `SCACK` / request | in / out (low) | sub-CPU handshake |
| P8_0–1, P8_8–11 | encoders | in, idle high | PBT, AF/RF-SQL, MULTI |
| P8_2 | RTC IRQ | in, falling | IRQ0 / GIC 32, 1 Hz |
| P8_7 | `PWRK` | in, low | POWER key; wake |
| P9_2–P9_7 | SPIBSC0 | periph. | IC704 quad XIP |
| P10_3 / P10_5 | `PWRDS` / `BATTDS` | out | POWER / CHARGE LED |
| P10_4 | `HIZS` | out | ball N19, 100 kΩ to GND, to MAIN 1/8 (likely the BQ25703A `ILIM_HIZ` control, **inferred**) |
| P10_6 / P10_7 | `RESL` / `SCRES` | out | PA-A latch enable / sub-CPU reset |
| P11_3 / P11_4 / P11_5 | `SDPWS` / `SD_CD` / — | out / in (low = card) / — | microSD slot power, card detect, `SD_WP` function held low (data P11_6–P11_11; corrected to MAIN 6/8, section 8) |

Nets are **confirmed (manual)** from SM page 45 where named there; directions and polarities
**confirmed (static)** from use.

Pins Open705 adds (13 Dec 2026; source: Open705 (MIT), va3bpf, `docs/ic705/IO_MAP.md`,
`docs/ic705/DSP_BOOT.md`, `hook/hook.c`, `src/drivers/*.c`, commit 4fc97be; Open705's claim; not
independently checked unless marked):

| Pin | Net | Dir. / active | Role |
|---|---|---|---|
| P3_13 / P3_14 / P3_15 | `RXS` / `VRXS` / `URXS` | out, high | receive path on; VHF; UHF |
| P4_9 | `SCTXS` | out | to STM32 PB6; raised in transmit |
| P5_0 | `TRAS` | out | raised at transmit start |
| P6_7 / P8_15 | `LCD_ON` / `LCD_PWS` | out, high | panel DISP / display-unit supply (**confirmed (radio)**) |
| P7_3 | `PSVS` | out, high | SHARC DPI 12 and DATA0, FPGA |
| P7_13 | `UPWS` | out, high | USB hub and PCM2901 supply |
| P7_14 | `DSP_PD` | out | C5517 GP16/INT0; must be low for the SHARC to run (**confirmed (radio)**) |
| P7_15 | `PWRS` | out, high | radio-side rails |
| P8_14 | `REFV` | PWM1G | TCXO trim (**confirmed (radio)** effect) |
| P10_0 / P10_1 | `MAINDAK` / `MAINDBK` | MTU2 TCLKA/B | main dial |
| P10_2 | `STBYDS` | out | standby LED |
| P11_1 / P11_2 | `GPSPWS` / `GPS_RST` | out; reset low | GNSS supply and reset |
| P11_3 | `SDPWS` | out, high | microSD slot supply (**confirmed (radio)**) |
| P11_4 | `SD_CD` | in, low = card | card detect (**confirmed (radio)**) |

Unlisted pins are unassigned here, not "not connected". JTAG
ends at resistors with no connector: [../common/hardware/debug-access.md](../common/hardware/debug-access.md).

**MMIO in use** (**confirmed (static)**): SPIBSC0 `0x3FEFA000` (window `0x18000000`); ADC
`0xE8005800`; SCIF1/2/3/4/5 `0xE8007800`/`8000`/`8800`/`9000`/`9800` (SCIF1 the tuner link, SCIF5 the DV-check output; both section 5); RSPI0–4 from `0xE800C800`, stride `0x800`;
RIIC0/1 `0xFCFEE000`/`E400`; USB0 `0xE8010000`; SSIF0/3/5 `0xE820B000`/`C800`/`D800`; SDHI0
`0xE804E000`; VDC5 `0xFCFF7400`; DMAC from `0xE8200000`, stride `0x40`; MTU2 `0xFCFF0000` (2 MHz
waits on ch 0, dial ch 1, latch pacing ch 2, 250 µs tick ch 4); WDT/CPG `0xFCFE0000`; deep
standby `0xFCFF1800`; GIC `0xE8201000`/`0xE8202000`. USB1, SPIBSC1, ETHER and CS1–CS3 have no
IC-705 endpoint established. **SCIF0** is unused too: no init and no callers, only a channel-table
entry at `0x2030bf78`, its candidate pads muxed to RSPI0, GPIO or the LCD.

**Two more apertures with firmware references** (**confirmed (static)** for the references;
register names **confirmed (manual)**, RZ/A1H hardware manual): `0xFCFF5000` is the **PWM
timer** block, with operations at `0xFCFF5006` (PWBTCR) and `0xFCFF50E0`–`0xFCFF50FA` (the
timer registers; the base itself is not a register); and `0xFCFF9400`–`0xFCFF9FFF` is **VDC5
channel 1**, including its status and enable registers at `0xFCFF9A80`–`0xFCFF9A94`. Neither
shows a board role: the PWM block's presence does not make it the backlight driver (the
backlight compare goes to the sub CPU; see
[firmware-implementation.md](firmware-implementation.md#12-front-controls-touch-and-display)),
and channel-1 entries in address tables do not show channel 1 driving the panel. (Update,
27 Dec 2026: the `REFV` TCXO trim (section 3) uses the PWM block's channel-1G output **PWM1G** on
P8_14 — correcting Open705's "PWM2G" — so the block does have a board role; the channel and
registers confirmed (static + emulator) by the 705 Emulator session, the effect on frequency
measured on a radio by Open705.)

**Literals that look like external-bus or peripheral addresses but are not** (**confirmed
(static)**, each use judged separately):

| Value | Where | What it is |
|---|---|---|
| `0x04000400` | 0x20010b44, 0x2019fee4, 0x201a8078 | PSR4 output command and bit masks, not CS1 |
| `0x08000800` | 0x20010bbc, 0x2006b47c, 0x201207c4, 0x20120a6c | PSR7 upper/lower-half masks selecting pin 11 (the sub-CPU request), not CS2 |
| `0x0800E3C0` | 0x2012d50c | graphics AND mask |
| `0xE8287BFF` / `0xE8287C00`, `0xE8C7B756` | 0x2009862c, 0x20098844, 0x20099c08 | arithmetic range bounds; a rounding constant |
| `0x3FE00000` / `0x3FF00000` | 0x20125194, 0x201251a8 | MMU region bounds, not transactions |
| `0xFCFE3000/3300/3500/7100` | port helpers | array anchors for port arithmetic; P0 is input-only in GPIO mode and has no output, direction or function register |

These settle only those literals. For **CS1 and CS2** the conclusion is now stronger: no code writes
the BSC registers anywhere (**static**), and a boot and a UI run reach no address in
`0x04000000`–`0x0BFFFFFF` or the BSC block at all (**emulator**), so CS1 and CS2 are **unused**
(**[inferred, strong]**, the 705 Emulator session's reading of 705E140, 27 Dec 2026). Their pads stay
GPIO — **CS1 = P3_7 (`DSP_DEMP`)** and **CS2 = P5_8 (`BT_DEMP`, the Bluetooth send-ready input, see
[civ.md](civ.md#ci-v-over-bluetooth-scif4))** — with no address/data mux selected and no Nios alias
inferred. **CS3** (`0x0C000000`) is still **unknown**. SPIBSC1
(`0x3FEFB000`, window `0x1C000000`) has no fitted endpoint: IC553 is on RSPI4, so the
IC-9700's IC331 mapping must not be carried over.

| DMA ch | Transfer | Use |
|---:|---|---|
| 1 | RSPI4 → discard | FPGA configuration pump |
| 2 | RAM → port 3 | touch clock |
| 3 / 4 | SSIF0 RX → RAM / RAM → SSIF0 TX | receive audio / CPU playback and modulation |
| 5 / 13 | RSPI0 RX / TX | DV DSP |
| 7 | SDHI0 | microSD |
| 8 | SSIF3 RX → RAM | RTTY audio (left), band scope (right) |
| 10 | RAM → port 6 | serial-latch waveform |
| 12 | SSIF5 RX → RAM | WLAN audio |
| 15 | RAM → SCIF3 TX | sub-CPU link |

(**confirmed (static)**.) Channels 0, 6, 9, 11 and 14 have no assigned role (**unknown**, not
"unused"). Audio DMA halves are 288 bytes: 36 stereo frames of two 32-bit slots, 750 µs at
48 kHz. (Corrected 8 Dec 2026: this line said 120 bytes; 36 frames × 8 bytes is 288, as the
firmware page's audio table has it.) The DV setup programs `CHCFG5 = 0x00100265` and
`CHCFG13 = 0x0020026D` (0x20200368); these are configuration stores, not evidence that a
45-byte exchange completed (**confirmed (static)**).

### Register reset values, widths and field meanings

The documented power-on values below come from the RZ/A1H hardware manual (Rev 7.00, register
chapters and the retention matrix in §58.3) (**confirmed (manual)**). They are the manual's
initial values, not values read from a radio or after boot; "undefined" means the manual leaves
the data undefined. A register file read as all zero is not reset evidence.

| Family | Initial values and access widths |
|---|---|
| SCIF | SCSMR, SCSCR, FCR, FDR, LSR, EMR = 0; BRR = `FF`; FSR = `0060`; SPTR = `0050`; data undefined. BRR, FTDR, FRDR 8-bit; the rest 16-bit |
| RSPI | SPCR, SSLP, SPPCR, SPSCR, SPSSR, delays, SPBFCR = 0; SPSR = `60`; SPBR = `FF`; SPDCR = `20`; SPCMD = `070D`; data undefined. SPDR access width must match SPDCR |
| RIIC | CR1 `1F`, CR2 0, MR1 `08`, MR2 `06`, MR3 0, FER `72`, SER `09`, IER/SR1/SR2 0, BRL/BRH/DRT `FF`, DRR 0. MAIN uses byte accesses at four-byte spacing (**confirmed (static)**) |
| DMA | channel address, count, configuration, control and link registers 0. CHCTRL is a command register, not state; each DMARS half belongs to one of a channel pair |
| OSTM | CMP 0, CNT `FFFFFFFF`, TE/TS/TT/CTL 0; CMP/CNT 32-bit, control 8-bit. A running CNT is not the programmed CMP |
| SSIF | CR/FCR 0, SR `02000013`, FSR `00010000`; FIFOs undefined; all accesses 32-bit |
| WDT | at power-on WTCSR `18`, WTCNT `00`, WRCSR `1F`; read 8-bit, written 16-bit with the `A5`/`5A` keys; WRCSR retention depends on the reset cause |
| GPIO | per-port values and masks from chapter 54. Some fields survive a watchdog reset (P3 mux and direction bit 7, for one); PPR reads the pins even where its table value is 0 |

The firmware's cold port routine 0x2011c458 preserves the live XIP pin fields, so it is not a
power-on image of the port registers (**confirmed (static)**).

**Field meanings checked against the RZ/A1H manual** (**confirmed (manual)**); similarly named
registers on other Renesas parts differ, so summaries taken from them are not safe:

| Register | Fields |
|---|---|
| SCSPTR | SPB2DT 0 / SPB2IO 1, SCKDT 2 / SCKIO 3, CTSDT 4 / CTSIO 5, RTSDT 6 / RTSIO 7 (DT data, IO direction) |
| SPPCR | SPLP 0 loopback, MOIFV 4 MOSI idle value, MOIFE 5 idle-value enable |
| SPSSR | SPCP[1:0] current SPCMD0–3; upper bits reserved 0 |
| SPDCR | SPLW[6:5]: 00 prohibited, 01 byte, 10 halfword, 11 word; TXDMY 7 dummy transmit. Wait for TEND before changing width |
| SPBFDR | receive count [5:0], transmit count [11:8]; counts do not prove wire completion |
| RIIC CR1 | SDAI 0 / SCLI 1 input monitors, SDAO 2 / SCLO 3 outputs, SOWP 4, CLO 5, IICRST 6, ICE 7 |
| RIIC MR2 | TMOS 0, TMOL 1, TMOH 2, SDDL[6:4], DLCS 7 |
| SSICR | REN 0, TEN 1, MUEN 3, CKDV[7:4], DEL 8, PDTA 9, SDTA 10, SPDP 11, SWSP 12, SCKP 13, SWSD 14, SCKD 15, SWL[18:16], DWL[21:19], CHNL[23:22], IIEN 25, ROIEN 26, RUIEN 27, TOIEN 28, TUIEN 29, CKS 30 |
| SSIFSR | RDF 0, RDC[11:8], TDE 16, TDC[27:24]; flags clear on writing 0 and reassert while the FIFO condition persists |

**Stock link set-up** (**confirmed (static)**, 0x20119304, 0x20200368, 0x200e3fe4–0x200e4220,
0x200fedc4, traced with all-zero and all-ones port states): the IF DSP channel (RSPI3) uses
SPBR 1, SPCMD `E70C` and SPBFCR `F2 → 32`; the DV DSP channel (RSPI0) SPBR 3, SPCMD `E78C` and
SPBFCR `F0 → 30`. Their FIFO trigger settings differ, so the two cannot share one initialisation
image. Nominal 2 MHz and 1 MHz follow from 64 MHz P1φ and BRDV 3; electrical timing is not
measured. Programming order for these blocks is on
[firmware-implementation.md](firmware-implementation.md#13-getting-started-replacement-firmware-work-on-the-ic-705).

## 7. Failure behaviour and emergency stop

- **The POWER key is an input to the main CPU, not a power switch.** The processor regulators are
  always on and switching off is a firmware sequence (**confirmed (manual)** / **confirmed
  (static)**), so POWER does nothing if the main CPU has hung. **The only reliable emergency stop
  is to remove every source: the DC lead *and* the battery pack, and USB** (**inferred** from the
  rail tree). Unplugging DC alone leaves a fitted battery feeding the radio.
- **Nothing established drops transmit if the main CPU dies.** The request gate, time-out timer,
  thermal policy and queued "transmit off" all need the main CPU; the sub-CPU link's waits run
  on it too, and a stalled frame can hang it (**confirmed (static)**). A watchdog reset is not
  shown to release PA bias, drive or the latched relay and DAC outputs. The 74HC4094 latches hold
  their state while `RESL` enables them; what `RESL` does when P10_6 reverts to an input at reset
  depends on an unread pull resistor (**unknown**). No independent hardware dekey has been
  identified (**unknown**).
- **Hardware that acts without firmware**: the reverse-power protector, DC-input over-voltage and
  reverse protection, and the analogue APC/ALC loop around the last DAC set-points (**confirmed
  (manual)** for presence; behaviour with frozen set-points **unknown**).
- **A failed temperature sensor inhibits transmit** (raw ≤ 6 or ≥ 983) (**confirmed (static)**).
- **A silent WLAN module wedges power-off**: the WLAN manager stays busy and Save Setting and
  switch-off hang (**confirmed (static)**; see
  [hardware.md](hardware.md#the-wlan-module-and-ti-simplelink)).

## 8. Open questions

**Resolved here** (the correction wins): DISPLAY IC41 is the touch controller and IC181 the GNSS
module (earlier editions of [hardware.md](hardware.md#main-chips), front-panel.md and the README gave IC181 as touch; all now corrected); the later board's codecs are
TLV320AIC3105 (SM page 49), against one inventory that listed AK4951AEN for both sets; P5_9 is
`BTDET`, a power-source detector; the stock Bluetooth and GNSS baud rows are 76,923 and 117,647
baud, not 38,400 and 9,600; FPGA configuration uses DMA channel 1, not 0; the sub CPU returns ten
readings, not nine; the radio enumerates with Icom's IDs, VID `0C26` PID `0036`, set before
enumeration over the descriptor's placeholder VID `0F68` PID `1001` (see [civ.md](civ.md); item 2
below keeps the part still open).

**Narrowed or answered by Open705** (13 Dec 2026; each Open705's claim unless marked as
measured on its radio; details in the sections above): the charger's programming (item 3); `DMSTB`
goes to a serial DAC and PA-A IC131's channels are bias, tracking-filter and `TRAFV` voltages
(item 7); the SHARC's CLKIN is 12.288 MHz (item 8, measured on a radio); CONF_DONE comes after
348,928 bytes (item 9, measured on a radio), and `0x080000` is not a second FPGA image; the PWM
timer block drives `REFV` (item 13); the receive ADC and transmit DAC are programmed by the
SHARC over its own SPI (item 1: still unnamed).

**Disagreements with Open705** (recorded 13 Dec 2026; both sides kept, nothing here overwritten):

- **microSD pins (resolved 27 Dec 2026).** A fresh label-by-label transcription of MAIN 6/8
  (SM page 45, cross-read on the #32–#37 copy at SM page 53 and the original at SM page 175)
  agrees with Open705 and the radio measurement: P11_3 `SDPWS`, P11_4 `SD_CD`, P11_5 no net
  (`SD_WP` function held low by a 100 kΩ pull-down — inferred), P11_6–P11_11 data, clock and
  command, and P11_12–P11_15 the LCD's DE/HS/VS/CLK. The earlier `SD_CD`-on-P11_5 reading was one
  pin high; this page and [hardware.md](hardware.md#pins-not-on-the-common-pages) are corrected to
  the sheet. Open705 measured `SD_CD` low on P11_4 in 5 of 5 samples with a card and 0 of 5 without.
- **USB hub ports.** This page reads SM page 47 as hub port 4 → USB0 and port 1 → PCM2901E;
  Open705 reads it (its p87) as port 2 → USB0 and port 4 → PCM2901, with `VBUS0` taken from the
  port-2 power switch. Neither side measured it.
- **RTC part.** The parts list gives IC751 **RX8130CE** (**confirmed (manual)**); Open705's notes
  call it an RX-8803. Both sit at I²C `0x32`. The manual reading stands.
- **Charger part.** The parts list gives **BQ25703A** (**confirmed (manual)**, PA-A); Open705's
  driver calls it a BQ25713 (a register-compatible relative). The manual reading stands; the
  register values Open705 quotes apply to either.
- **Region `0x080000` of IC553.** [firmware.md](firmware.md#the-fpgadsp-domain-mapped) maps it as
  voice-announcement clips (**confirmed (static)**); Open705 calls it "SHARC data (filter tables
  etc.)", marked [inferred] in its own notes.
- **Clock figures inside Open705.** Its hook and SD code assume 384 MHz core, P1φ 64 MHz and P0φ
  32 MHz, as this page does; its DSP notes call RSPI4's 32-bit mode "33 MHz / 4" and its own RSPI3
  stream 16.7 MHz, which imply 66.67 MHz. Its own radio timing (188 KB in about 170 ms, about
  8.8 Mbit/s including waits) is faster than 33/4 MHz allows, so this page's 64 MHz P1φ stands.

**Still open:**

1. **Receive ADC and transmit DAC**: part, resolution, rate. 64.512 MS/s on
   [signal-chain.md](signal-chain.md) is inferred from the clock tree. Needs part markings.
2. **USB identity's second record.** The enumeration IDs are resolved (above). Beside the
   placeholder record the image has a second one (PID `1103`); whether it is ever activated is
   not traced.
3. **Charger programming** (narrowed by Open705, above; not independently checked). [hardware.md](hardware.md#power) quotes 8.384 V maximum charge and
   6.144 V minimum system voltage; this pass re-derived no BQ25703A setting, sense resistor,
   termination or NTC policy.
4. **Boot-mode strap levels** — *resolved 27 Dec 2026*: all five (R701/R702/R707/R708/R709) are
   fitted and read on MAIN 6/8 as MD_BOOT2/1/0 = 1/0/1 (boot mode 3, serial flash from IC704) and
   MD_CLK/MD_CLKS = 1/0 (clock mode 1, SSCG off); mode decode inferred from the RZ/A1H tables
   (section 2).
5. **Sensor identities** of sub-CPU pairs 0–4, which of `THML`/`TEMP` is pair 6, and every
   counts-to-units law.
6. **Latch bit order** from firmware bytes to RF and PA-A outputs, and the receive/transmit
   control states. (Narrowed 8 Dec 2026: the software composition of the descriptor-driven
   latch bytes is traced; only the byte-to-pin and polarity mapping remains.)
7. **DMSTB's destination** (assumed IC111) and the role of PA-A IC131's outputs (both answered
   by Open705, above; not independently checked).
8. **DSP, FPGA and LMX2571 clocks and PLLs**; how the C5517 boots from IC553.
9. **FPGA bitstream length**; whether IC553 holds a second FPGA image from `0x080008` (both
   answered by Open705, above, the length measured on its radio; not rechecked here).
10. **Independent dekey**: an STM32 link-loss or watchdog path, `RESL`'s reset default, PA
    behaviour with frozen DAC set-points.
11. **SWR and over-current trips** in firmware, and the analogue loop's limits.
12. **Standby rail states** in deep standby and the charge-only off state; module delay units.
13. **Unused consumers**: accelerometer, TMP303, backlight control, and the six undrawn 10-way
    sockets ([hardware.md](hardware.md#debug-access)); whether the on-chip PWM timer block and
    VDC5 channel 1, both referenced by the firmware, drive anything on the board.
14. **External bus**: CS1 and CS2 are now **unused** ([inferred, strong]) — no BSC writes anywhere
    (static) and no access to their windows in a boot or UI run (emulator), their pads (P3_7
    `DSP_DEMP`, P5_8 `BT_DEMP`) staying GPIO; only **CS3** is still unaccounted for. Computed pointers
    and secondary-processor (STM32, SHARC, C5517) register use are not yet enumerated.
15. **Register retention** for each peripheral through software, watchdog and deep-standby
    resets, beyond the families tabled in section 6.

The wider list is on [open-questions.md](open-questions.md).

## Evidence

Every fact above carries its own mark and source in place; this table gathers them by section so
the provenance of each part can be seen at once. Where a section mixes kinds, the strongest
evidence for its central claims comes first. Disagreements, and what Open705 narrows, are in
section 8.

| Claims | Source | Confidence |
|---|---|---|
| Units, the 107 board-local IC labels and their part numbers, codecs per MAIN set, PA transistors (section 1) | IC-705 Service Manual Addendum S-15707XZ-C1 (May 2021), schematics and parts lists, by PDF page as cited | confirmed (manual) |
| Clock mode, memory, boot chain, IC704 map and EEPROM addressing (section 2) | the service manual's CPU sheet for straps and nets; 705E140 MAIN for the boot path, flash map and EEPROM driver | confirmed (manual) for straps and nets; confirmed (static) for the firmware's use |
| IC553 contents and the FPGA load, CONF_DONE after 348,928 bytes, the SHARC's CLKIN (section 2) | 705E140 and its IC553 image; Open705 (MIT), va3bpf, `docs/ic705/*.md`, as cited in the body | confirmed (static); the two figures confirmed (radio) by the Open705 project; the rest Open705's claim |
| SHARC and C5517 links, the codec choice in the SHARC program, the ADC/DAC programmed over the SHARC's SPI (section 2) | 705E140 (RSPI3, RSPI0); the service manual for rails and nets; Open705 for the SHARC side | confirmed (static) and (manual); Open705's claim for the SHARC side |
| The STM32's pins, ADC channels and control block (section 2) | the service manual's MAIN 7/8; Open705's reading of the STM32 image | confirmed (manual) for nets; Open705's claim for the rest |
| Clock tree, P1φ 64 MHz and P0φ 32 MHz, the `REFV` PWM trim (section 3) | the CPU sheet's straps; 705E140's peripheral set-up; Open705's radio test of `REFV` | confirmed (manual) and (static); the `REFV` effect confirmed (radio) by the Open705 project |
| Rail tree, power key and LEDs, deep standby and wake, module power sequences (section 3) | the service manual's block diagram and MAIN sheets; 705E140's switch-off and wake code | confirmed (manual); confirmed (static) for sequences |
| Charger programming, the source-type table, the battery divider, RTC backup (section 3) | Open705's reading of stock's charger set-up; the parts list (BQ25703A, RX8130CE); the RTC maker's manual | Open705's claim; part numbers and RTC bits confirmed (manual) |
| Receive front end, the serial-latch bus and its frames, the transmit driver and PA, detectors and the APC/ALC network (section 4) | the service manual's RF, PA-A and MAIN sheets; 705E140's latch composition; Open705's latch-frame and DAC traces and its relay test | confirmed (manual) and (static); the relay effect confirmed (radio) by the Open705 project; frame order Open705's claim |
| Firmware protection layers (section 4) | 705E140's transmit gates | confirmed (static) where traced; no SWR or over-current trip found; independent dekey unknown |
| USB hub and detector, codecs, WLAN, Bluetooth, GNSS, microSD, display and touch (section 5) | the service manual; 705E140's drivers; Open705's SD-card and display readings and its `SD_CD` measurement | confirmed (manual) and (static); `SD_CD` and slot supply confirmed (radio) by the Open705 project |
| The external-tuner SCIF1 link (P4_12/P4_13, 1200 8N1, AH-705 frame set) and the SCIF5 DV-check output (P11_9/P11_10, ~4.8 kbit/s, `SX-4075 DV Check`); SCIF0 unused (section 5, section 6) | the 705 Emulator session's reading of 705E140, 27 Dec 2026 | confirmed (static); the AH-705 protocol and the DV-check byte meaning inferred/open |
| GPIO map, MMIO in use, DMA channels, register reset values and field meanings, stock link set-up (section 6) | the CPU sheet; 705E140's peripheral writes; Renesas RZ/A1H hardware manual for field meanings | confirmed (manual) and (static); individual pins confirmed (radio) by the Open705 project where marked |
| Failure behaviour and emergency stop (section 7) | 705E140's fault paths; the service manual | confirmed (static) where traced; the replacement requirements inferred |

## Credits

Part numbers, nets and board structure are Icom's, from the service manual, cited by page. The
firmware readings are this project's static study of 705E140, with the 705 Emulator session's
(icom-emu, MIT) bring-up behind the board map and an independent static analysis checking
several readings. The radio measurements, the calibration and latch readings and the STM32,
SHARC, charger and display readings marked as Open705's are va3bpf's (Open705, MIT), restated,
not copied.
