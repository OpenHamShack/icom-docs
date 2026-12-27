# IC-7300 hardware reference (detailed)

This is the deep hardware reference for the original IC-7300 (not the IC-7300MK2): boards and PCB
revisions, the IC census, processors and memories, clocks and rails, the RF path as hardware, the
interface hardware, the pin, MMIO and DMA map, the factory adjustments in outline, and failure
behaviour. It expands [hardware.md](hardware.md), which keeps the parts narrative, the latch, DAC
and tuner-relay tables, the connectors and J491; the frequency plan and audio paths are on
[signal-chain.md](signal-chain.md), the firmware contracts that drive this hardware on
[firmware-implementation.md](firmware-implementation.md), and the update file's byte map on
[firmware-audit.md](firmware-audit.md).

**Evidence marks.** Every non-obvious fact carries a mark: **confirmed (manual)** from the service
manual, the operating manuals or a manufacturer's datasheet; **confirmed (static)** from a
firmware study of E1.43 (its code read, or bounded execution of its routines on synthetic
inputs); **inferred**; **unknown**. **No IC-7300 is on hand, so nothing here is measured on a
radio** and no radio mark appears. A *nominal* figure is a design or programmed value, not a
measurement. Where readings disagreed, the correction is stated and wins.

**Provenance.** **SM** is Icom, *IC-7300 Service Manual*, S-15218XZ-C1 (March 2016), cited by
printed sheet where the other IC-7300 pages cite the PDF page. To convert: the circuit
description 3-1…3-6 is PDF 10–15, section 4 adjustments are PDF 16–21, the parts lists PDF 22–40, the
layouts PDF 47–56, the wiring diagrams 8-1/8-2 = PDF 57/58, the block diagrams 9-1…9-3 = PDF 59–61
and the schematics 10-1…10-12 = PDF 62–73. The schematics have no zone grid, so a region of the
sheet is named instead. IC references are **board-local**: MAIN IC1301 is an RF ADC position, RF
IC1301 a shift register. Firmware addresses are E1.43 MAIN, loaded at `0x20005000`; E1.43's DSP
Program (3.11), DSP Data (2.00) and FPGA (3.16) components are byte-identical to 1.42's. Addresses
prefixed `DSP:` belong to the C6745 program. No firmware bytes, DSP payloads or per-unit
calibration values are reproduced. Register facts for the RZ/A1H come from Renesas R01UH0403EJ0700
(Rev. 7), whose chapters are: 6 clocks, 7 interrupts, 9 DMA, 10 MTU2, 11 OSTM, 12 watchdog, 14
SCIF, 16 RSPI, 17 SPIBSC, 18 RIIC, 19 SSIF, 27 ADC, 31–38 VDC5, 54 ports, 55 power modes, 58
register lists.

## 1. Boards, PCB revisions and the IC census

### Boards

The manual's layout section identifies **eleven PCBs** (**confirmed (manual)**, SM 7-1…7-10,
PDF 47–56). "FRONT" is a panel assembly carrying the LCD (DS1) and main-dial encoder (EP1); its
processor, touch controller and backlight driver are on DISPLAY, and there is no second FRONT CPU
board.

| Board | PCB | Layout (PDF) | Carries |
|---|---|---|---|
| MAIN | B-8327F | 53/54 | CPU, boot flash, EEPROM, RTC, DSP and its flash, FPGA and SRAM, RF ADC and TX DAC, audio converters, USB hub/UART/codec, control latch and DAC, most regulators |
| RF | B-8306E | 51/52 | RX mute and attenuator, band filters, RX gain stage, TX filter branches, YGR TX amplifier, APC/ALC conditioning, three latches |
| PA | B-8328B | 55/56 | operating-supply switch, PA chain, seven TX low-pass filters, directional coupler, current sense, one latch |
| TUNER | B-8329B | 49/50 | relay L/C network, four relay drivers, phase/impedance comparators, detectors |
| DISPLAY | B-8330C | 47/48 | front RL78 MCU, touch controller, backlight boost, keys and LEDs |
| PBT / VR / RIT | B-8331C / B-8332C / B-8333C | 47/48 | twin-PBT encoder / AF and RF-SQL pots / MULTI encoder |
| PHONE / MIC / SD | B-8334B / B-8335C / B-8336C | 47/48 | phones jack / microphone socket / SD slot |

The FILTER and VARISTOR assemblies and the six front sub-boards carry no ICs. **No later revision
or addendum is in the base manual**, so this is the documented revision's census, not a
fitted-board audit (fitted revisions **unknown**).

### IC census

The section-5 parts lists name **73 ICs** (MAIN 53, RF 7, PA 4, TUNER 6, DISPLAY 3), and the
schematic adds **MAIN IC121**, which is drawn (10-2, PDF 63 lower-centre) but missing from the
parts list: **74 identifiers** in all (**confirmed (manual)**, SM 5-1/5-7/5-10/5-13/5-15). The
lists give each an ordering number (except the two RF ADC rows), mounting side and H/V location.
Grouped by job:

| Board | Reference(s) | Part | Job |
|---|---|---|---|
| MAIN | IC301 | R7S721000VCFP (RZ/A1H, 256-pin QFP) | main CPU |
| MAIN | IC391 | EN25Q64-104HIP, 8 MiB | boot flash (SPIBSC0); 8-pin SOP (SOIC-8) footprint, top side, board grid 106.7/43.6 (PDF pages 22, 53) — so the H5 SOIC-8 clip fits |
| MAIN | IC351 | GT24C128B, 16 KiB | settings and calibration EEPROM |
| MAIN | IC381 | RX-8803LC | RTC (backup cell BT381) |
| MAIN | IC361 / IC371 | NJU7704F3-28A ×2 | supply-good detector `PDV` / reset generator |
| MAIN | IC901 | TMS320C6745DPTPA3 | IF DSP |
| MAIN | IC902 | EN25QH32A-104HIP, 4 MiB | DSP-owned flash: DSP program, voice data, FPGA image |
| MAIN | IC1351 | EP4CE55F23I7N (Cyclone IV E) | FPGA: digital down/up-conversion, scope, audio clocks |
| MAIN | IC1401 | 23LC1024T-I/SN, 128 KiB | FPGA-owned serial SRAM |
| MAIN | IC1261, IC1301 | "RF ADC", no part or ordering number | receive ADC block (undrawn) |
| MAIN | IC1331 | ISL5857IAZ | 12-bit parallel TX DAC |
| MAIN | IC1211 / IC1221 | SN74AHC1GU04 / SN74LVC1G04 | 41.344 MHz reference buffer / DAC-clock squarer |
| MAIN | IC1212 | SN65LVDS1 | drawn LVDS driver: sends the 41.344 MHz reference to the FPGA (`CLK41M_P`/`_N`) |
| MAIN | IC1315 | SN65LVDS1 | a second SN65LVDS1DBVR, fitted but **undrawn** — in the parts list and layout only (PDF pages 22, 53; grid 76.7/130.4, by the 124 MHz DAC-clock filter FI1221), on no circuit sheet; endpoints not readable from the manual |
| MAIN | IC121 | R2A20169SA | 12-output serial DAC: bias, power, current, tuner and oscillator references, fan, BAND |
| MAIN | IC141 | SN74AHC595 | audio/routing latch (`MSTB2`) |
| MAIN | IC971, IC991 / IC1001 | PCM1754 ×2 / PCM1802 | AGC-voltage and AF DACs / modulation ADC |
| MAIN | IC1003 / IC992, IC1002 / IC721 | TC7W53 / TS462 ×2 / MP7741 | modulation selector / audio filters, mic amp / speaker amp |
| MAIN | IC621 / IC641 / IC661 | TUSB2046B / CP2102-GMR / PCM2901E | USB hub / USB UART / USB audio codec |
| MAIN | IC681, IC691, IC662, IC701 | TC7S66, TC7W66, SN74AHC1G32, 74VHC04 | USB/CI-V switching and inverters |
| MAIN | IC125, IC135, IC151, IC791, IC972 | NJM2904 | fan, drive, bias, sense, mic and DAC buffers |
| MAIN | regulators | TPS62110 ×3, XC6222 ×3, ADP2370, TLV70025, NJM7808 ×2, XC6209 ×5, BA033 | section 3 |
| RF | IC1031 | BGA2866 | **TX YGR amplifier** (not a receive preamp) |
| RF | IC1301–IC1303 | SN74AHC595 ×3 | 24-bit filter, preamp, attenuator latch chain (`MSTB1`) |
| RF | IC1501 / IC1502 | NJM13403 / NJM2904 | APC/ALC and protection conditioning |
| RF | IC1061 | XC6209F502 | RF-board 5 V |
| PA | IC211 / IC221 | INA199A2 / BA09FP | drain-current sense / 9 V regulator |
| PA | IC751 / IC981 | SN74AHC595 / NJM2904 | low-pass relay latch (`PSTB`) / detector buffer |
| TUNER | IC2811, IC2821, IC2831, IC2841 | BU2092FV ×4 | serial relay drivers |
| TUNER | IC1701 / IC1901 | BA2903 / NJM2904 | phase and impedance comparators / detector buffer |
| DISPLAY | IC501 | R5F104LCAFB (RL78/G14), marked SX-3765C(-1) | front-panel MCU |
| DISPLAY | IC152 / IC101 | UC6528XBNQ4GRC / TPS61161ADRVR | resistive-touch controller / LED backlight boost |

Part identities are **confirmed (manual)**; roles come from each part's sheet and nets, and
generic roles (an NJM2904 as a fan buffer) are **inferred** from the nets. **The receive ADC is
not identified**: both MAIN "RF ADC" rows have no ordering number and the RX-ADC block on 10-6
(PDF 67) is drawn as an empty box. An absent part number is not evidence for any third-party
identification; two designators do not establish two receivers (**unknown**). There is no
IC-9700-style sub CPU, CPLD or second front CPU board in this inventory (**confirmed (manual)**).

**PA transistors.** Q101 2SK2854 (RF amplifier), Q111 RD01MUS2 (pre-driver), Q121 (driver,
Mitsubishi RD15HVF1, SM 5-10) and push-pull finals Q131/Q132 RD70HUP2
(**confirmed (manual)**). Rated output is 100 W on HF and 50 MHz and 50 W on 70 MHz (**confirmed
(manual)**, operating manual).

## 2. Processors and memories

### RZ/A1H main CPU (IC301)

**Straps.** Boot mode 3 (serial flash): `MD_BOOT0` P0.0 (QFP 110) up through R313, `MD_BOOT1`
P0.1 (116) down through R312, `MD_BOOT2` P7.0 (15) up through R304; `MD_CLK` P0.2 (205) up through
R302, selecting the 48 MHz crystal on `USB_X1`/`USB_X2` (108/109). P0.3 is strapped separately
through R303 at QFP **249** (**confirmed (manual)**, 10-3/PDF 64; strap decode from the RZ/A1H
hardware manual, Table 3.1). Fitted strap voltages are **unknown**.

**Fixed pins.** All 256 contacts have a documented owner (**confirmed (manual)**, 10-3): core
`Vcc` on H1R18V, `PVcc` on H3R3V; `RES` (77) from IC371 and S371; `NMI` (78) pulled up; `BSCANP`
(129) pulled down, so JTAG (140–144, to J491) is the TAP from power-on; `EXTAL`/`XTAL` (112/113),
`RTC_X1/X2`, `CKIO` (49) and the video/audio crystal pins **unconnected**; the on-chip **USB PHY
unused** (DM/DP/VBUS grounded). See [../common/hardware/rza1h.md](../common/hardware/rza1h.md).

**Memory and boot.** No external SDRAM: everything runs in the 10 MiB on-chip RAM
`0x20000000–0x20A00000` (**confirmed (manual)**, no memory bus on 10-3). The ROM reads IC391 with
READ `0x03` and enters XIP at `0x18000000`; the bootstrap sets the clocks, copies `0x650` bytes to
`0x20004000` and enters the loader at `0x200045d0`, which switches to quad read `0xEB`,
decompresses the selected slot to `0x20005000` and jumps to the reset target `0x20005050`
(**confirmed (static)**). Container and updater: [firmware-audit.md](firmware-audit.md),
[backup-and-recovery.md](backup-and-recovery.md).

### IC391 boot flash map

| IC391 offset | CPU address | Contents |
|---|---|---|
| `0x000000–0x010000` | `0x18000000` | bootstrap, relocated-loader source at `+0x4000` |
| `0x010000–0x400000` | `0x18010000` | MAIN slot A (4-byte decoded length, compressed body, resources) |
| `0x400000–0x7F0000` | `0x18400000` | MAIN slot B, same format |
| `0x7F0000–0x7F0010` | `0x187F0000` | 16-byte selector: an exact model tag selects B, any other value A |
| `0x7F0010–0x800000` | `0x187F0010` | reserved; no general settings use established |

(**confirmed (static)**, loader `0x20004374`.) The selector has no structural check, CRC or
fallback (**confirmed (static)**). See [../common/hardware/flash-eeprom.md](../common/hardware/flash-eeprom.md).

### EEPROM (IC351) and RTC (IC381)

IC351 is on **RIIC2** (P1.4/P1.5) at `0x50` and holds user settings and the per-unit factory
calibration together; the firmware moves it in chunks of at most 32 bytes that never cross a
32-byte boundary, inside the chip's 64-byte page (**confirmed (static)**, `0x2001e484`). Its
Identification Page (`0x58`) is never addressed; whether the factory wrote it is **unknown**.
Contents: [eeprom.md](eeprom.md). IC381 is on **RIIC1** (P1.2/P1.3) at `0x32`, interrupt P1.1
(IRQ1), with its own crystal and BT381 (ML414HIV01E) through D381/R382; the cell backs the clock
only (**confirmed (manual)**, 10-3).

### C6745 IF DSP (IC901) and its flash (IC902)

IC901 boots by itself: its ROM reads IC902 on the DSP's SPI0 and interprets the TI AIS stream
(seven section loads, entry `DSP:0x118177A0`). The main CPU never downloads DSP code in a normal
boot and **cannot reach IC902**, which has no ARM XIP alias (**confirmed (manual)** wiring;
**confirmed (static)** load records). Reset is P2.6 `DRESD`, which also drives IC902's
write-protect through R927, so the flash is protected while the DSP is held in reset (**confirmed
(manual)**, 10-5). X901 is 12.288 MHz; the program's PLL setup runs the core at a nominal
**368.64 MHz** (×30), after 184.32 MHz from the ROM's AIS setup (**confirmed (static)**,
superseding a 393.216 MHz assumption).

| IC902 offset | Contents |
|---|---|
| `0x000000–0x027F08` | DSP Program (AIS) and its version suffix |
| `0x028000–0x050000` | a separate store the CPU can write by command; its role is **unknown** |
| `0x050000–0x0FFF08` | DSP Data: the voice-announcer clips and version suffix |
| `0x100000` | FPGA tag; the configuration stream starts at `0x100008` |

(**confirmed (static)**.) The DSP's own peripheral map is in section 6. Header J901 brings IC902's SPI bus out (see
[hardware.md](hardware.md#connectors-and-headers)).

### FPGA (IC1351) and SRAM (IC1401)

**The DSP configures the FPGA, not the CPU.** DSP GP5[8]/GP5[9]/GP5[5] (`CFG`, `STAT`, `DONE`)
connect to `nCONFIG`/`nSTATUS`/`CONF_DONE`; IC902's data-out `SPDO` also reaches FPGA `DATA0`
and `SPCK` its `DCLK`, so the FPGA takes its image by listening to the DSP's own flash read
(**confirmed (manual)**, 10-5/10-7; sequence **confirmed (static)**). Supplies F1R2V/F2R5V/F3R3V
are ferrite-isolated from the 1R2V/2R5V/3R3V rails. IC1401 is on FPGA-only nets and is not CPU
memory. Its use, the MSEL straps, the bitstream and any soft core are **unknown**. See [../common/links/fpga-link.md](../common/links/fpga-link.md).

## 3. Reference, clocks and power

### Clocks

| Source | Nominal | Path | Evidence |
|---|---|---|---|
| X301 CR-1017 | 48.000 MHz | `USB_X1/X2`, clock mode 1 | **confirmed (manual)** |
| CPU PLL | 384 MHz | 48 ÷ 4 × 32; `FRQCR = 0x1035`, `FRQCR2 = 0x0001` at `0x180000a0`/`0x180000b0` | **confirmed (static)** |
| CPU domains | Iφ 384, Gφ 256, Bφ 128, P1φ 64, P0φ 32 MHz | P1φ clocks SCIF and RSPI; P0φ the OS timer and watchdog | **confirmed (static)** + RZ/A1H manual |
| X1201 CR-932 | 41.344 MHz VCXO | `VCONT` trimmed by `REFV` (IC121 Ao9) → Q1201/Q1202 → IC1211 → IC1212 LVDS → FPGA | **confirmed (manual)**, 10-6 |
| `DACLK` | 124.032 MHz | FPGA → FI1221 crystal filter → IC1221 → ISL5857 | **confirmed (manual)**; 3 × 41.344 from an FPGA PLL **inferred** |
| RF ADC clock | — | inside the undrawn RX-ADC block | **unknown** |
| X901 CR-1021 | 12.288 MHz | C6745 | **confirmed (manual)** |
| X621 / X661 | 6 / 12 MHz | USB hub / USB codec | **confirmed (manual)** |

The block diagram prints the filtered `DACLK` as 124.033 MHz; the FI1221 part value
(124.032 MHz) is taken as correct and the label does not imply another ratio. Icom specifies
frequency stability better than ±0.5 ppm from −10 to +60 °C (**confirmed (manual)**). The audio
fabric's 96 kHz frame and 6.144 MHz bit clock are firmware-side conventions, not measured edges
(**inferred**). The ADC rate, FPGA PLLs and decimation are **unknown**.

### Rail tree

MAIN receives the **unswitched supply** from the PA board on J1/J301 contacts 11–13 and the
switched 14V on contacts 1–10 (**confirmed (manual)**, 8-1; that the DC input is wired to the PA
board first is **inferred** from this). Everything the processors need in standby runs from the
unswitched supply without a firmware switch. This corrects two sources given earlier: **the CPU core regulator IC221 is fed from H3R3V
through L221** (not from H4V), and **the operating 3R3V regulator IC216 is fed from H4V with CE =
`PWRS`** (not from 5V).

| Rail | Source | Control / loads |
|---|---|---|
| H4V | IC201 TPS62110 from the unswitched supply | always on; feeds IC211, IC216, IC611 |
| H3R3V | IC211 XC6222A331 from H4V; backup IC241 from 5V through D241 | always on: CPU I/O, IC391, EEPROM, RTC, reset |
| H1R18V | IC221 ADP2370 from H3R3V via L221 | always on: CPU core and PLL (EP302/EP304); EN tied to input |
| 14V | PA Q221 TJ50S06M3L, gated by Q222 RUM002N02 | **`PWRS`** (P6.14): the operating supply |
| 3R3V | IC216 XC6222A331 from H4V | CE = **`PWRS`**: operating logic, FRONT, RF/PA/tuner latches |
| 5V / 1R2V / 2R5V | IC251, IC261 TPS62110 / IC231 TLV70025 | from 14V and 3R3V; DSP and FPGA domains |
| 8V / F8V | IC271 / IC276 NJM7808 | from 14V: RF/analogue / fan (Q45, FANVP) |
| local LDOs | IC961 (audio 5V), IC1241, IC1318, IC1325 (ADC), IC1321 (DAC), RF IC1061 | from 8V or 5V; no CPU enable |
| USB3R3V / SD VDD | IC611 from H4V / Q111, Q112 from 3R3V | **`UPWS`** (P6.15) / **`SDPWS`** (P6.6) |
| T5V / T9V | RF Q1061/Q1062 / PA Q341/Q342 from P9V (PA IC221 BA09) | gated by **`TXS`** (P9.0): TX-biased RF, PA, filter and mute circuits |

(**confirmed (manual)**, 10-2, 10-6, 10-8, 10-11.) **The PA drain feed branches from the
unswitched supply ahead of the 14V switch**, so `PWRS` low neither isolates nor discharges the PA
(**confirmed (manual)**, 10-11). Rail names are labels; ramps, thresholds and standby currents
are **unknown**. Icom specifies 13.8 V ±15 %, 0.9 A receive standby and 21 A at full power
(**confirmed (manual)**, operating manual).

### Reset, supply-good and the power key

- **Reset.** IC371 drives `RES` (pin 77) from an open-drain output; S371 on MAIN pulls the same
  net low, as does J491 pin 2 (**confirmed (manual)**, 10-3). Its threshold on the rail depends on
  how its divider is read (see open questions).
- **Supply-good.** IC361 watches the unswitched supply and drives `PDV` into P1.6 (IRQ6, GIC 38).
  The early start-up polls P1.6 for up to 22,400,000 OS-timer counts (700 ms nominal); the main
  loop branches to its shutdown/reset path when `PDV` falls; the wake handler refuses to wake on
  `PDV` low (**confirmed (static)**, `0x2002b89c`, `0x20053064`, `0x20029774`).
- **`PWRK` is P1.7, active low, IRQ7/GIC 39**, wired from DISPLAY J601 straight to the CPU, not
  through the RL78 (**confirmed (manual)**, 8-1/10-1). It is an input, not a supply switch.

### Power-on, power-off and standby

Power-on (`0x2002afe4`): `PWRS` high, 10 ms, release `FRES`, 30 ms, front-panel handshake and
POWER lamp; later `DRESH` low and `DRESD` high (`0x2002b08c`), 100 µs, then the DSP link,
DSP/FPGA identity, scope and audio (**confirmed (static)**). The delays are software budgets, with
no rail-ready acknowledgement. Power-off (`0x20029ca4`) darkens the panel, stops audio, the serial
links and RSPI2, waits 200 ms, drops `PWRS` (keeping the USB supply if it was on) and enters the
off loop, which arms wake on POWER (90 ms low), REMOTE, USB, VBUS and supply interrupts and
executes **WFI in software standby**; the CPU, flash, EEPROM and RTC stay powered
(**confirmed (static)**, `0x20029914`). Whether every setting is flushed within the 200 ms is
**unknown**; it is not a safe-to-unplug guarantee.

**Watchdog reset primitive.** `WRCSR = 0x5A5F`, `WTCNT = 0x5AFE`, `WTCSR = 0xA57F`: watchdog mode
at P0φ/16384 from 254, overflowing after a nominal **1.024 ms** (**confirmed (static)**,
`0x2002938c`). It is a deliberate reset, not evidence of periodic feeding.

## 4. The RF path in hardware terms

Filter edges, mixing and audio are on [signal-chain.md](signal-chain.md); this section adds the
parts, switching and branch structure that the latest manual pass settled.

### Receive path and filter branches

ANT → tuner (through or relay network) → **PA board RL801 receive path with its own 76 MHz low-pass
and mute network** → RF board: D1001 RX mute, D1081–D1083 0/20 dB attenuator → band filter →
preamp bypass, P.AMP1 or P.AMP2 → MAIN J8 → D1231 RX/TX branch → **D1251 PIN attenuator driven by
`AGCV`** → RF ADC → FPGA (**confirmed (manual)**, 3-1/3-2, 9-1, 10-6, 10-8, 10-11). Ordinary receive
does **not** pass through the seven TX harmonic filters: RL801 and the 76 MHz low-pass own that
route, whatever the PA latch holds. `AGCV` comes from IC971 through IC972/Q971/Q972: gain control
sits ahead of the ADC because nothing after it can prevent overload.

The RF board has **thirteen frequency branches**; with the shared HPF A and HF LPF that makes the
manual's "15 filters", not fifteen select bits (**confirmed (manual)**, 10-8 filter rows):

| Printed range, MHz | Route | Select |
|---|---|---|
| 0.03–1.59 | LPF A only | `B0S` |
| 1.60–1.99 … 22.00–29.99 (nine branches) | HPF A, HF LPF, band BPF | `B1S`–`B9S` |
| 30.00–49.99 and 54.01–69.99 | HPF A, shared BPF | `B10S` |
| 50.00–54.00 | HPF A, 50 MHz RX BPF | `B11S`; TX branch `B11TXS` (D1231/D1232 region) |
| 70.00–74.80 | HPF A, 70 MHz RX BPF | `B12S`; TX branch `B12TXS`; TX labelled 70.00–72.00 |

The firmware's 35-profile table, not these labels, decides the switch points (for example at
5 MHz and 54,000,001 Hz); see [hardware.md](hardware.md#the-latches) for the latch bits and
[firmware-implementation.md](firmware-implementation.md) for the table. RF-unit component numbers
repeat across regions: BPF-bank D1201 is not MAIN D1251.

**The receive gain stage is Q1411 (2SC3356L)**, with `HPR1S`/Q1413 and `HPR2S`/Q1412 switching
its gain network; section 3's block labels Q1211/Q1212/Q1213 are superseded by the schematic and
parts list for physical location (**confirmed (manual)**, 10-8 right, 5-7). **IC1031 BGA2866 is
the TX YGR amplifier**, not either receive preamp. P.AMP1 favours HF dynamic range and P.AMP2
50 MHz sensitivity (**confirmed (manual)**, operating manual); calibrated gains, noise figure and
switching time are **unknown**.

### Control latches and DAC

`MDAT` P2.0 and `MCK` P2.1 feed every latch and the DAC; `MSTB1` (RF, 24 bits), `MSTB2` (MAIN
IC141), `DSTB` (IC121) and `PSTB` (PA IC751) choose the destination, and **`DRESH` P2.7 drives
every 595's output enable `G`**: high disables the outputs, low enables the retained values, and
**`SCLR` is tied high, so nothing clears the latches**; IC121 has no `DRESH` pin (**confirmed
(manual)**, 10-2/10-8/10-12). DMA channel 0 writes the waveform into PSR2 (`0xFCFE3108`), MSB
first, in the order RF, MAIN, PA, then DAC channels (**confirmed (static)**, `0x200b5cf8`). Bit
names, IC121 outputs and the tuner relays: [hardware.md](hardware.md#the-latches).

On a band change stock writes each latch only when its value changes, in order: first the DSP
`0x10` word pair, then the `MSTB1` 24-bit RF latch (band-pass filter and the IC1303
preamp/attenuator bits). When the low-pass filter changes it writes `PSTB` = `0x00` to open every
low-pass relay, then the new `PSTB` bit 3.9–4.0 ms later, so the relays break before they make; a
band-pass-only change writes `MSTB1` alone and a low-pass-only change writes only the `PSTB` pair.
A tune within the same band, or crossing a filter edge whose selection does not change, writes
nothing. A mode change writes `MSTB1` (the `AMS`/`NASBS` bits) after the DSP words. The ACC band
voltage `BANV` (DAC `Ao8`) follows its own table rows, not every band change (correction,
27 Dec 2026: an earlier reading had it in the per-change sequence). The preamp/ATT bits follow
stock's per-band settings, stored per unit (**confirmed (emulator)**, 1.42).

**MAIN IC141 byte** (`MSTB2`): bit 0 `AFONS`, 1 `SPS`, 2 `UMODS`, 3 `USQLS`, 4 `ASQLS`, 5
`HTRAS`, on outputs QA–QF; **QG and QH are unconnected** in this drawing (**confirmed (manual)**,
10-2, PDF 63; bit order **confirmed (static)** from the 8-bit sender). These are net names, not
analogue laws, and the byte mixes audio routing with a transmit-related line, so it is built bit
by bit, never re-sent whole.

**IC121 serial word.** Each DAC transaction is 12 bits: the **4-bit-reversed value of (software
channel + 1)** in bits 11:8 and the unchanged 8-bit value in bits 7:0, expanded into 27 PSR
waveform words per channel, MSB first (**confirmed (static)**: `0x200b5cf8` with expander
`0x200b5c7c`, checked for all 12 software channels × 256 values by running the RAM-side builder
only). This settles the software channel-address encoding. Read against the R2A20169SA's frame
format, whose channel field takes D11 as its least significant bit, software channel *n* reaches
output Ao(*n* + 1), and the power-on clear order (8, 4, C, 2, … = Ao1 to Ao12) agrees
(**confirmed (datasheet, static)**; the per-output table is in
[hardware.md](hardware.md#ic121-the-control-voltage-dac)). **The code-to-voltage law at each load
and the outputs' state before the first write remain unknown**.

`NASBS` and `AMS` (RF IC1303) are **also analogue limiter controls**: `NASBS` drives Q1512, which
switches Q1511 (R1511) and Q1513 (C1511/C1513) in the current/APC network (PDF page 69) and `AMS` drives Q1561 in the `POCV`/ALC network, not further filter branches
(**confirmed (manual)**, 10-8 upper right). Their full analogue effect is **unknown**. Stock
asserts `AMS` in AM and `NASBS` in CW, RTTY and FM (and their `-R` variants), neither in SSB. On
the `MSTB1` latch P.AMP1 is `HPR1S`+`HATOFS`, P.AMP2 is `HPR2S`+`HATOFS`, preamp off is
`HPOFS`+`HATOFS`, and the attenuator is `HATTS`+`HPOFS` — so the attenuator forces the preamp path
out while the stored preamp choice is kept (**confirmed (emulator)**, 1.42).

### Transmit driver, PA and PA filters

DSP 36 kHz IF → FPGA up-conversion → IC1331 ISL5857 → MAIN L1281/L1282 low-pass → RF band
filter (with the `B11TXS`/`B12TXS` branches at 50/70 MHz) → D1051/D1052 band-balance gain → PIN
ALC attenuators D1021/D1041 → IC1031 YGR → PA Q101 → Q111 → Q121 → Q131/Q132 → selected
Chebyshev low-pass → coupler D961/D962 → tuner → ANT (**confirmed (manual)**, 3-1/3-3, 10-8,
10-11, 10-12). The circuit description prints D1201 where the RF drawing shows D1021; the drawing
is followed.

| `PSTB` bit | Printed range, MHz | 10-12 filter row |
|---:|---|---|
| 0 | 0.03–2.0 | fourth row, L881/L882 |
| 1 | 2.0–4.0 | top row, L921/L922 |
| 2 | 4.0–7.3 | second row, L841/L842 |
| 3 | 7.3–14.35 | bottom row, L901–L903 |
| 4 | 14.35–21.45 | sixth row, L942/L943 |
| 5 | 21.45–33.0 | fifth row, L822/L823 |
| 6 | 33.0–76 | third row, L861–L863 |

(**confirmed (manual)** ranges and rows; bit order **confirmed (static)** from the profile table.)
The labels are filter design edges, not legal band edges or relay settling times. Bias comes from
IC121 Ao1/Ao2 (`HFID1V`/`HFID2V` via IC135, finals) and Ao3 (`DIDV`, driver; `DRIDV` at the PA
connector); drive level from Ao10 `DRIV` via IC125 (**confirmed (manual)**, 10-2 lower centre).

### Power control and protection sensors

| Quantity | Hardware | CPU input |
|---|---|---|
| PA supply Vd | `VDL` | AN0, P1.8 (QFP 118) |
| PA drain current | PA R211 (1 mΩ) and IC211 INA199A2 | AN1 `IDL`, P1.9 (122) |
| PA temperature | `THML` | AN2, P1.10 (123) |
| Forward / reflected | D961/D962, IC981 → `FORLP`/`REFLP` | AN3 `FORL` / AN4 `REFL` |
| ALC | RF IC1501/IC1502 network | AN5 `ALCL` |
| Tuner power / SWR | TUNER IC1901 → `TPWRL` / `SWRL` | AN6 / AN7 |
| Tuner phase / impedance | TUNER IC1701 comparators, threshold `IREFV` | P7.8 `PHASEI` / P7.9 `IMPI` |

(**confirmed (manual)**, 10-3, 10-8, 10-9, 10-11, 10-12.) The ADC is at `0xE8005800`, with
16-bit data registers ADDR0–7 at `+0x00`…`+0x0E` and ADCSR at `+0x60`. **The converter is 12-bit**:
the result sits in bits 15:4, bits 3:0 always read 0, the reset value is `0x0000`, and 8-bit
accesses are prohibited (**confirmed (manual)**, RZ/A1H hardware manual §27.3.1). The firmware's
sampler `0x200b4e68` shifts each reading right by six, deliberately keeping the **top ten bits**,
so every firmware count on this page (thermal thresholds, the AN4 comparator) is a 10-bit count
of a 12-bit converter (**confirmed (static)**). *Corrected 8 Dec 2026: an earlier reading called
the ADC itself ten-bit; the ten bits are the firmware's reduction.* The ADC is initialised by
`0x200b0694`, which writes ADCSR = `0x20bf` at `0x200b0734`; `0x200b5abc` is a higher-level
producer, not the register initialiser (**confirmed (static)**). AN3–AN5 are read only while the
transmit-side flag (F bit 5) is set and forced to zero otherwise (**confirmed (static)**, sampler
run with the flag both set and clear). AN6/AN7 are the tuner's detectors, not spare PA sensors.
No counts-to-volts or counts-to-amps law follows from this.

**Power control is an analogue loop.** RF POWER becomes `POCV` (IC121 Ao5) through per-unit
calibration; RF IC1501 compares it, through D1561, with `FORLP`, and the ALC holds them equal.
`ICCV` (Ao6) sets the drain-current limit against `IDL` (ID-APC); `REFLP` feeds the reflected-wave
APC; the [ACC] `EALC` input joins the ALC (**confirmed (manual)**, 10-8; set-point topology
**inferred** as a closed loop). No numeric trip margin, time constant or SWR threshold is printed
(**unknown**). Details: [signal-chain.md](signal-chain.md#transmit-power-control).

## 5. Interface hardware

**USB.** J601 → IC621 TUSB2046B hub → **IC641 CP2102** (a USB-to-UART bridge) and **IC661
PCM2901E** (a separate USB audio codec with analogue I/O); the RZ/A1H's own USB is unused, and
USB3R3V is switched by `UPWS` (**confirmed (manual)**, 10-4). Q643 turns VBUS into an active-low
sense on **P6.8, which is not the SEND jack**. CP2102 RTS/DTR reach P6.4/P6.5 inverted (USB SEND
and keying, active high at the CPU) (**confirmed (manual)**; **confirmed (static)**,
`0x200b819c`). [REMOTE] reaches SCIF0; IC691 joins the CP2102 to that bus while `UCLKS` (P6.11)
is high, otherwise the CP2102 uses SCIF1 (**confirmed (static)**, `0x20011bb8`). Baud is
`64 MHz / (32 × 4^CKS × (BRR + 1))`, so "115,200" runs at 117,647 nominal. The installed USB
descriptors are **unknown**. See [civ.md](civ.md).

**Audio converters.** IC991 PCM1754 (I²S, FMT low) drives the speaker path from `VOUTL` through
IC992's AAF filter and the [ACC]/USB path from `VOUTR` through the DETAF filter; IC971's DATA is
`FPX_AGC` for `AGCV`. IC1001 PCM1802 takes the microphone on `VINL` and the IC1003-selected ACC
(`AMOD`) or USB (`UMOD`) modulation on `VINR`, with IC1003 switched by `UMODS` from IC141; all
three converters take MCLK/BCLK/frame from the FPGA (**confirmed (manual)**, 10-5). IC721 MP7741
drives the speaker, 2.5 W into 8 Ω, through L731/L732 and switch Q746 (**confirmed (manual)**,
3-5). An ideal analysis of the printed filter parts gives AAF gain −10, f0 ≈ 36.4 kHz, and DETAF
−1, f0 ≈ 10.9 kHz (**inferred**, not measured). USB capture is an
**analogue** copy of the DETAF output, not a copy of the CPU's sample stream, and no connector
carries quadrature I/Q (**confirmed (manual)**).

**CPU audio ports.** SSIF0 (P2.8 `BCLK_`, P2.9 `FRM_`, P2.10 `DX_REC`, P2.11 `DR_AF`) and SSIF1
(P3.4–P3.7, `DX_FMT`, `DR_RSV`) are clock slaves to the DSP/FPGA fabric; 32-bit slots carrying
24-bit data at a nominal 96 kHz frame (**confirmed (manual)** pins; format **confirmed
(static)**). Lanes: [../common/links/dsp-protocol.md](../common/links/dsp-protocol.md).

**Front-unit link.** MAIN J71 ↔ DISPLAY J601, 40 ways, reversed (`n` ↔ `41 − n`): `PWRK`,
`LRXD`/`LTXD` (SCIF3, 38,400-labelled 8N1, 38,461.54 baud nominal), `FRES`, the LCD timing lines
and 3R3V/5V/8V (**confirmed (manual)**, 8-1). The panel frames are `FE … FD` with an escape byte
and no checksum (**confirmed (static)**). The LCD is driven directly by VDC5 channel 0 over **16
RGB wires (5/6/5)**: `LCD_B7`–`B3`, `G7`–`G2`, `R7`–`R3`. The panel's flex (DISPLAY J101) names 24
colour positions, and the eight low bits are grounded on DISPLAY, which supersedes an earlier
"18-bit" reading (**confirmed (manual)**, 10-1/10-3). The flex also carries the four touch
electrodes to IC152 and `VLED±` from IC101. See [../common/hardware/display.md](../common/hardware/display.md).

**MIC socket** (front J1): 1 MIC (600 Ω), 2 +8 V (≤ 10 mA), 3 UP/DOWN (up to ground, down through
470 Ω), 4 SQL out (grounded when open), 5 PTT, 6 PTT ground, 7 MIC ground, 8 AF out
(**confirmed (manual)**, 10-1; operating manual). **[ACC]** pin 11 MOD is 100 mV rms into 10 kΩ;
pin 12 is fixed AF or a 12 kHz IF, 100–300 mV rms from 4.7 kΩ (**confirmed (manual)**, operating
manual). **[TUNER]** is PA J331 → rear J12: `EKEY`, `ESTA`, 14V, ground (**confirmed (manual)**,
8-1); the `START`/`TCON` logic is on [hardware.md](hardware.md#the-tuner-jack-and-tcon). **[SEND]**
joins the `HSENT` net with RL101/Q101 on the RF board and reaches the CPU as **`HSENI`, P2.15**
(**confirmed (manual)**, 10-8/10-3). **[KEY]** contacts are `DSHK` P2.12 and `SKYS` P2.13.

**SD.** SDHI0 at `0xE804E000`, P4.8 `SD_CD`, P4.9 `SD_WP`, data/clock/command on P4.10–P4.15,
supply via `SDPWS`; DMA channel 7 (**confirmed (manual)** pins; **confirmed (static)** DMA). SD to
2 GB and SDHC to 32 GB are supported (**confirmed (manual)**, operating manual). The 8-2 wiring
diagram and the 10-2 schematic **number SD J2 in opposite directions**; they agree on the twelve
nets and on MAIN J101, so only the SD-side orientation is open. Whether the firmware uses one
data line or four is **inferred** (one) on [hardware.md](hardware.md#the-main-cpus-pins).

**Not present.** No Ethernet PHY, no WLAN, no Bluetooth and no GNSS (**confirmed (manual)**).

## 6. GPIO, MMIO, DMA and contact highlights

### Main-CPU pins

The pin-by-pin table is on [hardware.md](hardware.md#the-main-cpus-pins). These are the rows the
latest manual pass added or corrected:

| Pin (QFP) | Net | Dir. / active | Role |
|---|---|---|---|
| P0.3 (249) | strap via R303 | — | separate from `MD_BOOT2` (P7.0, QFP 15) |
| P1.0 (197) / P1.6 (203) / P1.7 (204) | `FRES` / `PDV` / `PWRK` | out, low = reset / in, high = good / in, low | front reset / supply-good IRQ6 / POWER IRQ7 |
| P2.6 (183) / P2.7 (185) | `DRESD` / `DRESH` | out | DSP reset and IC902 WP / 595 output enable, high = off |
| P2.15 (196) | `HSENI` | in | **[SEND] jack** (via RF RL101/Q101) |
| P5.8–P5.10 (240–242) | `IMR0`–`IMR2` | in | region diode-matrix rows (R401 array) |
| P6.8 (5) | `VBUS` | in, low = USB present | USB sense via Q643; IRQ0 wake; **not SEND** |
| P6.14 (13) / P6.15 (14) | `PWRS` / `UPWS` | out, high = on | PA Q221/Q222 14V switch and IC216 / USB3R3V |
| P8.11 / P8.14, P8.15 | `FPDX` / `FPSX`, `FPSR` | out | alternate FPGA reply select / FPGA sync |
| P9.0 (65) / P9.1 (66) | `TXS` / `RXS` | out | operating state; `TXS` gates T5V and T9V |
| P9.2–P9.7 (243–248) | SPIBSC0 | periph. | IC391 quad XIP |

Nets and QFP numbers are **confirmed (manual)** from 10-3; directions and polarities **confirmed
(static)** from use. The P0.3, P5 and SPIBSC0 numbers are read from IC301's actual edge,
superseding a column read one place out. The diode matrix is described on
[hardware.md](hardware.md#the-region-diode-matrix); this page does not cover changing it.

### Front RL78 pins (all 64 documented)

IC501 runs from 3R3V and scans keys, encoders, pots and touch and drives the LEDs and backlight;
its firmware is in no update file and has not been read (**unknown**; protocol on
[front-panel.md](front-panel.md)). Highlights (**confirmed (manual)**, 10-1): pin 6 `RESET`
(`RESETO`, from the CPU's `FRES`); pin 5 `TOOL0` (to DISPLAY J301); P50/P51
(33/34) `FLRXD`/`FLTXD` to the main CPU; P52/P53 main dial; P121–P124 and P43 twin PBT; P140/P141
MULTI; ANI4 (52) `AFL` and ANI5 (51) `RFL` pots; ANI0–ANI3 (53–56) key ladders `KI10`–`KI13`;
ANI19 (1) `FUDL` microphone UP/DOWN; P137 (9) `PHK` phones detect; P31 (21) `FSENI` from the PTT
conditioner Q491–Q493 and P77 (22) `FTRAS` back to Q493; P146 (47) `FSQS`; P17/P16/P15 the POWER,
TX and RX lamps; P14 `BKLV` backlight; P00–P04 and P30 the touch controller. About twenty pins are
not connected. The meaning of `FTRAS` and of the PTT conditioner's states is **unknown**.

### Inter-board contact highlights

| Link | Cable | Important contacts (MAIN end) |
|---|---|---|
| MAIN J21 ↔ RF J1311, 30 | FFC, reversed | `FORLP`, `REFLP`, `IDL`, `POCV`, `DRIV`, `ICCV`, `EALC`, `ALCL`, `SKYS`, `DSHK`, `MCK`, `DRESH`, `MSTB1`, `MDAT`, `HSENI`, `TXS`, 3R3V, 8V, 14V |
| MAIN J1 ↔ PA J301, 40 | FFC, reversed | 14V ×10, **unswitched supply ×3**, `IDL`, `PWRS`, `FORLP`, `REFLP`, `HFID1V`, `HFID2V`, `DRIDV`, `KEY`, `THML`, `TXS`, `START`, 3R3V, `DRESH`, `PSTB`, `MDAT`, `MCK` |
| MAIN J51 ↔ TUNER J1801, 30 | FFC, reversed | `TOE`, `TCLK`, `TDAT`, `TSTB1`–`4`, `PHASEI`, `SWRL`, `IMPI`, `TPWRL`, `IREFV`, `CNTRS(EXT)`, `RFCNT(EXT)`, 3R3V, 14V |
| MAIN J71 ↔ DISPLAY J601, 40 | FFC, reversed | `PWRK`, `LRXD`, `LTXD`, `FRES`, 16 RGB + timing, 3R3V, 5V, 8V |
| MAIN J101 ↔ SD J2, 12 | OPC-1974 | SD bus; SD-end numbering conflict (section 5) |
| MAIN J8 ↔ RF J1431 | 240 mm coax | main RF between MAIN and RF |
| RF J1001 → PA J101 / PA J801 → RF J1071 | coax | TX drive / RX from the PA's receive path |
| PA J961 ↔ TUNER J1001 | coax | antenna side |

(**confirmed (manual)**, 8-1/8-2, 10-2.) Contact numbers are drawing contact numbers, not cable
colours; equal numbers at both ends do not imply continuity on the reversed cables. MAIN J491 and
DISPLAY J301 are debug headers, not missing links. The per-pin net lists of the four MAIN-unit
flat cables are below; the SD, coax and RF joins above are not transcribed.

### Inter-board flat-cable connector net lists

The four FFC cables from the MAIN unit are each wired **pin n → pin (N+1−n)** (reversed), checked
at both ends on the General Wiring sheet (8-1, PDF 57) and on each board schematic
(**confirmed (manual)**). The connector part (5-6, PDF 27), cable number and far end are:

| MAIN conn. | Pins | Cable | Far end | Mapping |
|---|---|---|---|---|
| J1  | 40 | W22, FFC-1024 | PA J301 | MAIN n ↔ PA 41−n |
| J21 | 30 | W21, FFC-1055 | RF J1311 | MAIN n ↔ RF 31−n |
| J51 | 30 | W23, FFC-1057 | TUNER J1801 | MAIN n ↔ TUNER 31−n |
| J71 | 40 | W24, FFC-1056 | FRONT J601 | MAIN n ↔ FRONT 41−n |

**Caveats** (all **confirmed (manual)** unless marked): the manual prints **no per-pin signal
direction or level** for these connectors — the only hint is that MAIN `LTXD` (J71-5) lands on a
net labelled `FLRXD` at the front CPU, so MAIN transmits on that line. The "Dir./level" column
below carries only what the sheets mark (supply, ground, NC). The PDF text layer names the PA end
"J201", but the rendered sheet shows **J301** (J201 is elsewhere); the names below are read off the
renders. The MAIN schematic (10-2) labels J71's far end "DISPLAY BOARD" while the wiring sheet (8-1)
and the front schematic (10-1) put it on the **FRONT unit**, which is where the cable lands. The RF
schematic (10-8) prints no names at J1311 itself; those came from the net labels beside it, so the
J21 signal names are **inferred**. Per-pin resistor and bead *values* are printed one row out of
line against their designators on 10-1/10-2/10-8, so only the designators are given, not the values.

**J1 (MAIN) ↔ J301 (PA), 40 pins, W22** — wiring 8-1 (PDF 57), MAIN 10-2 (PDF 63), PA 10-11 (PDF
72). **(confirmed (manual))**

| MAIN J1 | Signal | PA J301 | Dir./level | MAIN series part (10-2) |
|---|---|---|---|---|
| 1–10 | 14V | 40–31 | supply | bussed 1–10, then EP1 |
| 11–13 | HV | 30–28 | supply | bussed 11–13, then EP2 |
| 14 | NC | 27 | X both schematics | — |
| 15–23 | GND | 26–18 | ground | — |
| 24 | NC | 17 | MAIN: "NC" with EP19 in line (no X); PA: X | EP19 |
| 25 | IDL | 16 | — | EP3 |
| 26 | PWRS | 15 | — | R4 |
| 27 | FORLP | 14 | — | EP5 |
| 28 | HFID2V | 13 | — | EP6 |
| 29 | REFLP | 12 | — | EP7 |
| 30 | DRIDV | 11 | — | EP8 |
| 31 | HFID1V | 10 | — | EP9 |
| 32 | KEY | 9 | — | R10 |
| 33 | THML | 8 | — | EP11 |
| 34 | TXS | 7 | — | R12 |
| 35 | START | 6 | — | R13 |
| 36 | 3R3V | 5 | supply | EP14 |
| 37 | DRESH | 4 | — | R15 |
| 38 | PSTB | 3 | — | R16 |
| 39 | MDAT | 2 | — | R17 |
| 40 | MCK | 1 | — | R18 |

**J21 (MAIN) ↔ J1311 (RF), 30 pins, W21** — wiring 8-1 (PDF 57), MAIN 10-2 (PDF 63), RF 10-8 (PDF
69). Names at the RF end are **inferred** (see caveats). **(confirmed (manual); RF-end names
inferred)**

| MAIN J21 | Signal | RF J1311 | Dir./level | MAIN series part (10-2) |
|---|---|---|---|---|
| 1, 2 | NC | 30, 29 | X both ends | — |
| 3 | FORLP | 28 | — | EP39 |
| 4 | REFLP | 27 | — | EP38 |
| 5 | IDL | 26 | — | EP37 |
| 6 | POCV | 25 | — | EP36 |
| 7 | DRIV | 24 | — | EP35 |
| 8 | ICCV | 23 | — | EP34 |
| 9 | EALC | 22 | — | EP33 |
| 10 | ALCL | 21 | — | EP32 |
| 11 | SKYS | 20 | — | R31 |
| 12 | DSHK | 19 | — | R30 |
| 13 | MCK | 18 | — | R29 |
| 14 | DRESH | 17 | — | R28 |
| 15 | MSTB1 | 16 | — | R27 |
| 16 | MDAT | 15 | — | R26 |
| 17 | HSENI | 14 | — | R25 |
| 18 | TXS | 13 | — | R24 |
| 19–23 | GND | 12–8 | ground | — |
| 24 | NC | 7 | X both ends | — |
| 25 | 3R3V | 6 | supply | EP23 |
| 26 | NC | 5 | X both ends | — |
| 27, 28 | 8V | 4, 3 | supply | bussed 27–28, EP22 |
| 29 | NC | 2 | X both ends | — |
| 30 | 14V | 1 | supply | EP21 |

**J51 (MAIN) ↔ J1801 (TUNER), 30 pins, W23** — wiring 8-1 (PDF 57), MAIN 10-2 (PDF 63), TUNER 10-9
(PDF 70). **(confirmed (manual))**

| MAIN J51 | Signal | TUNER J1801 | Dir./level | MAIN series part (10-2) |
|---|---|---|---|---|
| 1–4 | GND | 30–27 | ground | — |
| 5 | TOE | 26 | — | R64 |
| 6 | TCLK | 25 | — | EP63 |
| 7 | TDAT | 24 | — | EP62 |
| 8 | TSTB4 | 23 | — | EP61 |
| 9 | TSTB3 | 22 | — | EP60 |
| 10 | TSTB2 | 21 | — | EP59 |
| 11 | TSTB1 | 20 | — | EP58 |
| 12 | GND | 19 | ground | — |
| 13 | PHASEI | 18 | — | R57 |
| 14 | SWRL | 17 | — | R56 |
| 15 | IMPI | 16 | — | R55 |
| 16 | TPWRL | 15 | — | R54 |
| 17 | IREFV | 14 | — | R53 |
| 18, 19 | NC | 13, 12 | X both ends | — |
| 20 | CNTRS(EXT) | 11 | MAIN: X; TUNER: open stub — connected at neither end | — |
| 21 | GND | 10 | ground | — |
| 22 | RFCNT(EXT) | 9 | MAIN: X; TUNER: open stub — connected at neither end | — |
| 23 | GND | 8 | ground | — |
| 24 | NC | 7 | X both ends | — |
| 25, 26 | 3R3V | 6, 5 | supply | bussed 25–26, EP52 |
| 27 | NC | 4 | X both ends | — |
| 28–30 | 14V | 3–1 | supply | bussed 28–30, EP51 |

`CNTRS(EXT)`/`RFCNT(EXT)` are named on all three sheets but connect to nothing on either board in
this revision; the names suggest an unpopulated external-tuner control path (**inferred**; not
stated in the manual).

**J71 (MAIN) ↔ J601 (FRONT), 40 pins, W24** — wiring 8-1 (PDF 57), MAIN 10-2 (PDF 63), FRONT 10-1
(PDF 62). **(confirmed (manual))**

| MAIN J71 | Signal | FRONT J601 | Dir./level | MAIN part (10-2) | FRONT part / net (10-1) |
|---|---|---|---|---|---|
| 1, 2 | GND | 40, 39 | ground | — | — |
| 3 | PWRK | 38 | — | R71 | R625 (net PWRK) |
| 4 | LRXD | 37 | — | R72 | R612 |
| 5 | LTXD | 36 | — | R73 | R624 (net FLRXD) |
| 6 | FRES | 35 | — | R74 | R611 |
| 7, 8 | GND | 34, 33 | ground | — | — |
| 9 | LCD_DE | 32 | — | EP75, R75 | R623 (net DE) |
| 10 | LCD_VS | 31 | — | direct | R610 |
| 11 | LCD_HS | 30 | — | direct | R622 (net HSYNC) |
| 12 | LCD_ON | 29 | — | R78 | R609 |
| 13 | LCD_CLK | 28 | — | EP79, R79 | R621 (net CLK) |
| 14 | LCD_B7 | 27 | — | EP80, R80 | R608 |
| 15 | LCD_B6 | 26 | — | EP81, R81 | R620 |
| 16 | LCD_B5 | 25 | — | EP82, R82 | R607 |
| 17 | LCD_B4 | 24 | — | EP83, R83 | R619 |
| 18 | LCD_B3 | 23 | — | EP84, R84 | R606 |
| 19 | LCD_G7 | 22 | — | EP85, R85 | R618 |
| 20 | LCD_G6 | 21 | — | EP86, R86 | R605 |
| 21 | LCD_G5 | 20 | — | EP87, R87 | R617 |
| 22 | LCD_G4 | 19 | — | EP88, R88 | R604 |
| 23 | LCD_G3 | 18 | — | EP89, R89 | R616 |
| 24 | LCD_G2 | 17 | — | EP90, R90 | R603 |
| 25 | LCD_R7 | 16 | — | EP91, R91 | R615 |
| 26 | LCD_R6 | 15 | — | EP92, R92 | R602 |
| 27 | LCD_R5 | 14 | — | EP93, R93 | R614 |
| 28 | LCD_R4 | 13 | — | EP94, R94 | R601 |
| 29 | LCD_R3 | 12 | — | EP95, R95 | R613 |
| 30 | GND | 11 | ground | — | — |
| 31 | NC | 10 | X both ends | — | — |
| 32–34 | 3R3V | 9–7 | supply | bussed 32–34, EP96 | bussed 7–9, EP603 |
| 35 | NC | 6 | X both ends | — | — |
| 36 | 5V | 5 | supply | EP97 | EP602 |
| 37 | NC | 4 | X both ends | — | — |
| 38–40 | 8V | 3–1 | supply | bussed 38–40, EP98 | bussed 1–3, EP601 |

The LCD carries red R3–R7, green G2–G7 and blue B3–B7 (16 data lines; no R2/B2 on this connector)
plus DE, VS, HS, CLK and ON. On the front side the `LCD_*` names change after the series resistors
(to R3…B6/CLK/HSYNC/DE), and `LTXD` (J71-5) passes R624 onto the net `FLRXD` — the front CPU's
receive line — so MAIN drives front RX on it; this is the only directional hint on the cable and it
comes from net naming (**confirmed (manual)**).

### MMIO, interrupts and DMA

**MMIO in use** (**confirmed (static)**): SPIBSC0 `0x3FEFA000`; CPG/WDT `0xFCFE0000`; GPIO
`0xFCFE3000`; OSTM0/1 `0xFCFEC000`/`C400` (OSTM0 a nominal 1 ms tick); MTU2 `0xFCFF0000`; GIC
`0xE8201000`/`2000`; DMAC `0xE8200000`; SCIF0/1/3/5/7 `0xE8007000`/`7800`/`8800`/`9800`/`A800`;
RSPI2 `0xE800D800`; RIIC1/2 `0xFCFEE400`/`E800`; ADC `0xE8005800`; SSIF0/1 `0xE820B000`/`B800`;
SDHI0 `0xE804E000`; VDC5 `0xFCFF7400`. SCIF2/4/6, RSPI0/1/3/4, RIIC0/3, SPIBSC1, SoC USB and
Ethernet have **no board endpoint**. **Interrupts**: IRQ0 VBUS (GIC 32), IRQ1 RTC (33), IRQ3/IRQ4
REMOTE/USB busy (35/36), IRQ6 `PDV` (38), IRQ7 `PWRK` (39); TGI1A 146 samples `RTD` every 1 ms.
**DMA**: channel 0 RAM → PSR2 (latch waveform); 1/2 the 475-byte scope sweep on RSPI2; 3/4/5 SSIF
audio; 7 SDHI0. Other channels have no established role (**unknown**, not "unused").

**Processor links** (**confirmed (static)** formats, **confirmed (manual)** pins): SCIF5 is
clock-synchronous at a nominal 2 Mbit/s to the DSP's McASP1, 32-bit words sent bit-reversed,
`DCSX` pulsed for a reply and `DCSR` the command frame; FPGA pins Y1/AA1 also see `DSPCK`/`DSPR`,
and `FPDX`/`FPSX` select an alternate FPGA reply with no established caller. RSPI2 (nominal 2
Mbit/s, mode 0, MSB first) carries a seven-byte register image and 475-byte sweeps. SCIF7
(synchronous, nominal 444,444 bit/s) drives the tuner's BU2092s: **SCIF7 is the tuner
relay-driver bus, not an unidentified processor** (**confirmed (manual)**, 10-3/10-9/10-10).

**Other ARM address windows** (**confirmed (static)** unless marked). `0x1C000000`, the SPIBSC1
XIP aperture, is a generic mapping with no fitted peer: IC902 belongs to the DSP. No resolved
access reaches `0x04000000` or `0x08000000`; literals in those ranges have so far resolved to
instruction encodings or plain numbers, though that is not yet a whole-image negative (**inferred**
that no external-bus peer exists). VDC5 has pointer tables for **both channel 0 and channel 1** at
`0x2019eef4`–`0x2019fcd8` (indexed at `0x2007516c`–`0x20075180` and `0x20075774`–`0x2007579c`,
copied at `0x20077bf8`); channel 1's table is not evidence of a fitted second display.

**C6745 address map** (DSP-side, **confirmed (static)** from the AIS sections; not ARM MMIO or
shared RAM):

| DSP address | Peripheral | Firmware entry points |
|---|---|---|
| `0x11800000–0x11840000`, alias `0x00800000` | L2 code and state, eight AIS load sections | command, reply, ring and shadow state |
| `0x01800104` | INTMUX1; vector table (ISTP) `0x11832400` | init `0x118136ec`, `0x11813710` |
| `0x01C00000–0x01C08000` | EDMA3 channel controller, PaRAM at `0x01C04000` | init `0x11814664`, descriptors `0x11814c44`, completion `0x11812688`/`0x11812338` |
| `0x01D00000` / `0x01D02000` | McASP0 control and sample stream (FPGA, codecs, ARM SSIF) | setup `0x11813d24`, EDMA `0x11814954`/`0x118147d0` |
| `0x01D04000` / `0x01D06000` | McASP1, the ARM command link (RSTAT `+0x80`, RBUF2 `+0x288`) | setup `0x1181422c`, reply `0x11814ae8`, command ISR `0x11811f60`/`0x11812098` |
| `0x01C41000` | SPI0 to IC902 (boot, resources, FPGA image) | setup `0x11815248`, transfer `0x118153c4` |

The DSP's PLL, PSC and full computed-access census, and the FPGA's internal NCO/FFT producers, are
**unknown**.

### Peripheral register contracts (summary)

For each RZ/A1H peripheral the firmware uses, the register fields come from the Renesas manual
(about 1,200 register names and 1,000 reset entries apply) and the firmware's own initialisation
values from the firmware study. **A firmware initialisation value is not a silicon reset value**,
and an unanswered field is unknown, never zero. Only two families are complete end to end: the
eight ADC result registers and the eight SCIF BRR bytes.

| Family | Firmware values and ordering (**confirmed (static)**) |
|---|---|
| GPIO | P latch, PSR (mask high 16, value low 16), PPR sample, PM 1 = input, PMC, PFC/PFCE/PFCAE, PIBC, PBDC, PIPC; P0 is input-only. Write the latch before enabling an output; never turn a PSR write into a read-modify-write. |
| SCIF | Asynchronous SMR = 0, EMR = 0 (38,400 baud: BRR 51); DSP link synchronous SMR `0x80`, BRR 7. Disable TE/RE before mode, divisor or FIFO changes; clear errors before enabling interrupts. |
| RSPI2 | SPBR 1, SPCMD0 `0xe78c`, SPBFCR `0xf0` (FIFO reset) then `0x30`; configure with SPE clear, hold SSL through a frame; DMA 1/2 move together. |
| DMAC | 16 channels, stride `0x40`; CHCFG scope `0x00100261`/`0x0030026a`, audio DMA 3/4/5 `0x61122263`/`0x6122226c`/`0x61122265` with 576-byte halves. DMARS codes: scope RX `0x12a`, TX `0x129`; audio RX `0xe2`/`0xe6`, TX `0xe1`. Select the request before enabling a stopped channel. |
| SSIF | SSICR `0x002b0030`; FIFO reset `0xc3`; start SSIF0 `0x3c2b0033`/`0xcc`, SSIF1 `0x0c2b0031`/`0xc4`; prime a zero, wait for word select, start 0 then 1. |
| OSTM | OSTM0: stop, CTL 1, CMP 32,000, start (1 ms tick); OSTM1 free-running at P0φ. |
| CPG | FRQCR `0x1035`, FRQCR2 `0x0001`, STBCR3 `0x0f`; PL310 standby handshake (`0x3fffff80` bit 0) before frequency or standby changes. |
| WDT | Deliberate reset: mask GIC 38 and clear IRQRR bit 6, then WRCSR `0x5a5f`, WTCNT `0x5afe`, WTCSR `0xa57f`. Software standby: WTCSR `0xa518`, WTCNT `0x5ab1`, WTCSR `0xa51e` (the counter as the standby-exit settling timer, **inferred**). IRQRR (`0xfcfef804`) is read-modify-written to keep other sources. |
| GIC | Per-ID priority, trigger and enable set at init; acknowledge, dispatch if not spurious, then EOI. Handler table `0x204201d0`, limit `0x203907dc`. |
| VDC5 | GR2 at `0xFCFF7700`: read enable `+0x04` bit 0, base `+0x0c`, stride `+0x10`, height `+0x18`, width `+0x1c`; VLINE status `0xFCFF7A80`, enable `0xFCFF7A8C` bit 12 (GIC 78); RGB565 480 × 272, stride 960. |
| RIIC / SDHI / SPIBSC / MTU2 / OpenVG | Controller-specific stores only; full error, recovery and reset contracts **unknown**. |

Per-pin and per-lifecycle joins, every DMA and interrupt user, and silicon reset values not given
in the manual remain open (section 9).

## 7. Service adjustments (summary)

Section 4 of the service manual is a factory procedure, summarised here so that the hardware it
touches is clear. It was not run, and **no per-unit value is given here**: every result is stored
per radio, and most steps are automatic and transmit by themselves. Entry is a shunt plug in
[REMOTE] with MENU and FUNCTION held at power-on; removing the plug and cycling power leaves
(**confirmed (manual)**, 4-1/4-2; the firmware's check is in [eeprom.md](eeprom.md#service-and-adjust-modes)).
The equipment list includes 50/100 Ω loads, an RF power meter, a 50 dB attenuator, a 0.1–60 MHz
generator and a 1 ppm counter. The menu has FRONT, Preset, TX/ID, TUNER/REF and RX; **FRONT and Preset have no
procedure in this edition**, and the manual gives no test points or EEPROM addresses.

| Group / item | What it adjusts | Why |
|---|---|---|
| RX Total Gain PRE OFF, PRE1 (ref and set) | the receive gain reference for each preamp state, with a stimulus at ANT and then with the source off | a direct-sampling front end's gain varies with filters, preamp and the unnamed ADC; this ties the raw level to a known input |
| RX HF S9 Level, HF S9+60 Level | the S-meter's two scale anchors (stimuli −73 dBm and −17 dBm at 14.1515 MHz) | the meter is a DSP raw level mapped through calibration, not an analogue meter |
| TX/ID: VDL IDL Set | the zero of the Vd and Id sensing (receive) | the current and voltage readings drive metering, foldback and the bias steps |
| TX/ID: FINAL ID SET, FINAL1/FINAL2 IDV, DRIVER ID SET, DRIVER IDV | the idling current of each final and the driver, through `HFID1V`/`HFID2V`/`DIDV` (automatic TX, no printed target) | MOSFET thresholds differ per device; bias sets linearity and dissipation |
| TX/ID: Power, per HF / 50 / 70 MHz group | total TX gain, then the 1 %, 10 %, TUNE, 50 % and 100 % knots and the AM carrier ratio, each to a printed meter target | these are the calibration ordinates that turn RF POWER into a `POCV` code; they are not equally spaced in watts |
| TX/ID: ALC, DRIVE, SWR2 per group; ID-APC | the ALC reference, drive level, reflected-power (SWR) reference into a load, and the drain-current APC | the analogue loop's set-points and protective limits depend on detector and stage gains |
| TUNER/REF: Tune IREFV HF 50M, HF 70M | `IREFV`, the tuner impedance comparator's reference | the tuner's search relies on `IMPI` switching at a known impedance |
| TUNER/REF: REF OSC | `REFV`, trimming X1201 so a transmitted carrier reads 50.100000 MHz ±1.2 Hz on the counter | every frequency in the radio derives from X1201 |

(**confirmed (manual)**, 4-2…4-6, PDF 17–21.) The 70 MHz rows apply only to versions #03/#05/#06
(EUR, ITR, ESP). Two document conflicts are kept, not corrected: the SWR2 rows print a **50 Ω**
load while the equipment list carries 100 Ω; and the 60 MHz generator range does not cover the
70 MHz rows. The manual's targets are calibration stimuli, not operating limits, and settle no
universal antenna-to-raw law. The firmware side of these items (where each lands in the EEPROM's
adjustment block) is on [eeprom.md](eeprom.md).

## 8. Failure behaviour and emergency stop

- **The POWER key is an input to the main CPU, not a power switch.** H4V, H3R3V and H1R18V have no
  firmware enable, so the CPU stays powered whenever DC is connected, and switching off is a
  firmware sequence (**confirmed (manual)**, 10-2; **confirmed (static)**). If the CPU hangs,
  POWER does nothing. **The only reliable emergency stop is to remove the DC supply** (**inferred**
  from the rail tree). The IC-7300 has no internal battery, so unplugging DC removes every source
  except the RTC cell.
- **Nothing established drops transmit if the main CPU dies.** The request gate, eligibility check,
  time-out timer, thermal policy and the DSP's transmit flag all run on the main CPU. `TXS`
  (P9.0), which gates the T5V and T9V transmit supplies, is a GPIO the CPU writes; the 595 latches
  keep their outputs while `DRESH` stays low; the PA drain is fed ahead of the `PWRS` switch
  (**confirmed (manual)** for each part; consequence **inferred**). What the hold state of `TXS`,
  `DRESH` and the DAC outputs is across a watchdog reset or a hang, and whether the DSP stops
  transmitting when its command link goes silent, are **unknown**. No independent hardware dekey
  has been identified (**unknown**).
- **Hardware that acts without firmware**: the analogue APC/ALC loop around the last `POCV`,
  `ICCV` and reflected-wave set-points, and `TOE` held high by R2814 so the tuner relay coils stay
  undriven while the CPU is in reset (**confirmed (manual)** for presence; behaviour with frozen
  set-points **unknown**). The tuner relays are latching, so they keep their last positions.
- **Thermal policy (firmware)**: raw AN2 counts select five fan steps; power reduction at 679
  rising (645 falling) and transmit inhibit at 761 (731) (**confirmed (static)**, `0x2001f9b8`).
  Counts are not degrees, and a stalled CPU runs none of it.
- **Supply**: a filtered Vd reading feeds a power foldback, a ceiling rather than a trip
  (**confirmed (static)**, `0x200203fc`); `PDV` low takes the main loop to shutdown/reset.
- **Time-out timer**: 3/5/10/20/30 min or off; on expiry it clears only the panel/CI-V request
  bit, so it is not an all-source watchdog (**confirmed (static)**, `0x20065aec`).
- **A driver comparator** reads AN4 (reflected) against 186 and 217 during transmit; what it
  finally controls is **unknown**, and it must not be read as an SWR trip (**confirmed (static)**,
  `0x200b42c4`).
- **The tuner's 16.7–150 Ω matching range is not a transmitter over-SWR trip** (**confirmed
  (manual)**, operating manual).

## 9. Open questions

**Resolved here** (the correction wins): the core regulator IC221 is fed from H3R3V and the
operating 3R3V regulator IC216 from H4V with CE = `PWRS`; P0.3 is QFP 249 and the P5.8–P5.10 and
SPIBSC0 QFP numbers are 240–248 as tabled; the CPU drives 16 RGB wires, not 18; the receive gain
stage is Q1411 with Q1412/Q1413, and IC1031 is the TX YGR amplifier; SCIF7 is the tuner
relay-driver bus; P6.8 is USB VBUS sense and [SEND] is `HSENI` P2.15; `DRESH` is the 595 output
enable and never clears the latches; the front-unit cable is MAIN J71 ↔ DISPLAY J601; receive goes
through the PA's RL801 path and 76 MHz low-pass, not the TX harmonic filters; the 50 and 70 MHz
transmit branches `B11TXS`/`B12TXS` are on the RF schematic; the S9+60 stimulus is −17 dBm; the
DSP core runs at 368.64 MHz nominal, not 393.216 MHz.

**Resolved 8 Dec 2026:** the ADC is 12-bit and the firmware keeps the top ten bits (section 4);
IC141's bit-to-net order, with QG/QH unconnected, and IC121's software channel-address encoding
(section 4); the ADC initialiser is `0x200b0694`; the RSPI2, SSIF and audio-DMA initial values
(section 6). Read against the DAC's datasheet frame format, the encoding also gives the channel-to-output mapping, software channel *n* = Ao(*n* + 1); the IC121 question narrows to the voltage law (item 5).

**Still open:**

1. **The RF ADC**: part, resolution, rate, clock, and why two designators (IC1261, IC1301); part
   markings or a later service edition would settle it.
2. **Fitted units**: board revisions, strap levels, substitutions. (IC1315's endpoints are no
   longer "to be read net by net": the part is fitted but drawn on no sheet, PDF pages 22 and 53
   only, so the manual cannot give them — see the IC census.)
3. **Document conflicts**: SD J2 orientation (8-2 against 10-2); the SWR2 load (50 Ω printed,
   100 Ω listed). (IC371's rail threshold is resolved: its sense pin sits on an R373 5.6 kΩ / R372
   68 kΩ divider off the rail, so the rail trip is ≈3.0 V, not 2.8 V — MAIN-2, PDF page 64.)
4. **Rails and timing**: ramps, reset widths, wake latency, standby currents, real clock
   frequencies and the `REFV`-to-Hz slope.
5. **IC121**: the code-to-voltage law at each load and the outputs' state before the first write
   (the serial encoding and the channel-to-output mapping are settled).
6. **Analogue protection**: APC/ALC/ID-APC/SWR margins and time constants; what the AN4 comparator
   controls; counts-to-units laws for AN0–AN7.
7. **Independent dekey**: hold states of `TXS`, `DRESH` and the DAC across reset or hang; the
   DSP's behaviour when its link stops.
8. **Front panel**: the RL78 firmware, `FTRAS` and the PTT conditioner, and how MIC UP/DOWN and
   PTT reach the main CPU.
9. **FPGA and DSP flash**: bitstream, PLLs, decimation, IC1401's use, the `FPDX`/`FPSX` reply;
   what IC902 `0x28000–0x50000` holds.
10. **USB descriptors** beyond the IDs (the CP2102 enumerates `10c4:ea60`, the PCM2901 `08bb:2901`,
    both the stock SiLabs/TI IDs — **confirmed (third-party)**), and the roles of `RTKI` (P2.14 —
    its net is traced, buffered by Q821 on MAIN-3, but the external source and firmware consumer are
    still open), `CNTRS(EXT)` and `RFCNT(EXT)`.
11. **Section 4 gaps**: no FRONT/Preset procedure, idle-current targets or calibration format.
12. **Address coverage**: of 2,097 address-like literals in MAIN, 532 are not yet classified as
    code, data or pointer; computed and table-driven accesses, Thumb paths and the bootstrap's
    indirect accesses are not exhausted, and the internal ROM is not available to read.
13. **Register completeness**: silicon reset values the manual leaves undefined or strap-dependent;
    every caller and init/stop/error path for each register family; all 16 DMA channels and their
    descriptors, the GIC handler table, and cache and interrupt ordering at hand-over.
14. **DSP internals**: the C6745's PLL/PSC/EDMA PaRAM fields and McASP serializer values in full.

The wider list is on [open-questions.md](open-questions.md).

## Evidence

Built from the marks and citations in the sections above; a row's confidence is the page's own.
"SM" is the service manual S-15218XZ-C1, cited by sheet with the PDF page; "E1.43" is the
firmware study of that release's MAIN image. No row rests on a radio measurement.

| Claim | Source | Confidence |
|---|---|---|
| Eleven PCBs; 74 IC identifiers; no sub CPU, CPLD or second front CPU board | SM 7-1…7-10 (PDF 47–56); parts lists 5-1, 5-7, 5-10, 5-13, 5-15 | confirmed (manual) |
| The RF ADC's part, resolution, rate and clock; why IC1261 and IC1301 are both listed | SM: the RX-ADC block is undrawn | unknown |
| Boot mode 3 and clock-mode straps; P0.3 at QFP 249; every one of the 256 contacts owned; JTAG live from power-on (`BSCANP` low) | SM 10-3 (PDF 64); Renesas R01UH0403EJ0700, Table 3.1 | confirmed (manual) |
| No external SDRAM: everything in the 10 MiB on-chip RAM | SM 10-3, no memory bus drawn | confirmed (manual) |
| Bootstrap copy to `0x20004000`, loader `0x200045d0`, slot decompressed to `0x20005000`; flash map and the 16-byte selector with no check or fallback | E1.43, loader `0x20004374` | confirmed (static) |
| EEPROM on RIIC2 at `0x50`, 32-byte chunks inside the 64-byte page; Identification Page never addressed | E1.43, `0x2001e484` | confirmed (static); whether the factory wrote the page unknown |
| RTC IC381 on RIIC1 at `0x32`, cell backs the clock only | SM 10-3 | confirmed (manual) |
| C6745 self-boots from IC902 by AIS; the main CPU cannot reach IC902; `DRESD` also write-protects it | SM 10-5 (PDF 66); AIS load records | confirmed (manual, static) |
| DSP core 368.64 MHz (× 30 from 12.288 MHz) | E1.43 DSP program PLL set-up | confirmed (static) |
| IC902 `0x028000`–`0x050000` store's role | — | unknown |
| FPGA configured by the DSP; IC1401 use, MSEL straps, bitstream and any soft core | SM 10-5, 10-7; sequence from E1.43 | sequence confirmed (static); the rest unknown |
| CPU PLL 384 MHz and its domains | E1.43, `FRQCR = 0x1035`, `FRQCR2 = 0x0001`; RZ/A1H manual §6 | confirmed (static) |
| X1201 41.344 MHz VCXO trimmed by `REFV`; `DACLK` 124.032 MHz | SM 10-6; 3 × 41.344 from an FPGA PLL | confirmed (manual); the PLL multiple inferred |
| Rail tree: IC221 from H3R3V, IC216 from H4V with CE = `PWRS`; PA drain feed | SM 8-1, 10-2, 10-6, 10-8, 10-11 | confirmed (manual); ramps, thresholds and standby currents unknown |
| `PDV` low starts the shutdown path; power-off budget 200 ms | E1.43, `0x2002b89c`, `0x20053064`, `0x20029774`, `0x20029914` | confirmed (static); whether every setting is flushed in time unknown |
| Watchdog reset primitive: overflow after a nominal 1.024 ms, a deliberate reset, not periodic feeding | E1.43, `0x2002938c` | confirmed (static) |
| Receive path: band filters, preamp Q1411 with Q1412/Q1413, PIN attenuator on `AGCV`, RF ADC | SM 3-1/3-2, 9-1, 10-6, 10-8, 10-11 | confirmed (manual); gains, noise figure, switching time unknown |
| `DRESH` is every 595's output enable; `SCLR` tied high; IC121 has no `DRESH` pin | SM 10-2, 10-8, 10-12 | confirmed (manual) |
| Latch and DAC stream by DMA 0 into PSR2, order RF, MAIN, PA, DAC | E1.43, `0x200b5cf8` | confirmed (static) |
| IC141 bit order, QG/QH unconnected | SM 10-2 (PDF 63); E1.43 8-bit sender | confirmed (manual, static) |
| IC121 word `reverse4(channel + 1) << 8 \| value`; software channel *n* = Ao(*n* + 1) | E1.43, `0x200b5cf8`, `0x200b5c7c` (all 12 × 256 cases); R2A20169SA datasheet frame format | confirmed (datasheet, static); voltage law and pre-write state unknown |
| `NASBS` drives Q1512, which switches Q1511 (R1511) and Q1513 (C1511/C1513); `AMS` drives Q1561 | SM 10-8 (PDF 69) | confirmed (manual); full analogue effect unknown |
| Transmit chain from the 36 kHz IF to the antenna; the drawing's D1021 followed over the prose's D1201 | SM 3-1/3-3, 10-8, 10-11, 10-12 | confirmed (manual) |
| Protection sensors AN0–AN7; the ADC is 12-bit and the firmware keeps ten bits; AN3–AN5 read only with F bit 5 | SM 10-3, 10-8, 10-9, 10-11, 10-12; RZ/A1H manual §27.3.1; E1.43 `0x200b0694`, `0x200b4e68` | confirmed (manual, static) |
| APC/ALC as a closed loop on `POCV` and `FORLP` | SM 10-8 | topology confirmed (manual); the closed-loop reading inferred; margins and time constants unknown |
| USB: VBUS sense on P6.8 (not SEND); CP2102 RTS/DTR on P6.4/P6.5; IC691 switching on `UCLKS` | SM 10-4; E1.43 `0x200b819c`, `0x20011bb8` | confirmed (manual, static); USB descriptors unknown |
| Audio converters IC991, IC1001, IC971; USB capture an analogue copy of DETAF | SM 10-5, 3-5 | confirmed (manual); filter gains and corner frequencies inferred |
| Front-unit link MAIN J71 ↔ DISPLAY J601 with SCIF3 at 38,461.54 baud nominal; `FE … FD` frames; 16 RGB wires, not 18 | SM 8-1, 10-1, 10-3; E1.43 panel frames | confirmed (manual, static) |
| SCIF7 is the tuner relay-driver bus, not a processor | SM 10-3, 10-9, 10-10 | confirmed (manual) |
| MMIO in use, DMA channel roles, processor-link formats, C6745 address map | E1.43; AIS sections | confirmed (static); other DMA channels' roles unknown |
| Service adjustment procedures and ranges | SM 4-1…4-6 (PDF 16–21) | confirmed (manual) |
| Thermal power reduction at 679 (645 falling) and inhibit at 761 (731); supply fold-back a ceiling, not a trip; the time-out timer clears only the panel/CI-V request | E1.43, `0x2001f9b8`, `0x200203fc`, `0x20065aec` | confirmed (static) |
| AN4 driver comparator against 186 and 217 during transmit; what it controls | E1.43, `0x200b42c4` | confirmed (static); its effect unknown |
| POWER is a CPU input, not a switch; removing DC is the only reliable emergency stop; nothing shown to drop transmit if the main CPU dies | SM 10-2 and the rail tree; the firmware's switch-off sequence | parts confirmed (manual); the consequence inferred; an independent dekey unknown |
| The tuner's 16.7–150 Ω matching range is not an over-SWR trip | IC-7300 Full Manual (A7292-4EX-11), §11 | confirmed (manual) |
