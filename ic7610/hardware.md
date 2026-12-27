# IC-7610 hardware

The IC-7610 is the only radio in the family for which this project holds an official service
manual with full schematics, and it is also the most unusual board in the family. It carries
**two** Renesas RZ/A1H processors (one runs the radio, one drives the display), **two** FPGAs (a
small Lattice MachXO2 that joins the two CPUs' buses, and an Intel Arria V GX that is the whole
receiver, transmitter and "DSP"), two 16-bit ADCs fed by two identical front ends, and a USB 3
bridge for wideband I/Q. Everything programmable except the front-panel MCU is on the main unit.
This page is the radio's own inventory: which part is where, which main-CPU pin goes where, the
connectors, clocks and power. The family-wide tables (CPU parts, peripheral channels, flash and
EEPROM parts, JTAG nets, display) are in `common/` and are linked rather than repeated.

Every part number, pin and net here comes from Icom's *IC-7610 Service Manual* (S-15418XZ-C1,
December 2017), cited by PDF page. Sheet labels are given as printed on the sheet; see
"Disagreements" for a numbering slip in the `common/` pages.

See also: [../common/hardware/rza1h.md](../common/hardware/rza1h.md) (the two CPUs),
[../common/hardware/peripheral-map.md](../common/hardware/peripheral-map.md),
[../common/hardware/flash-eeprom.md](../common/hardware/flash-eeprom.md),
[../common/hardware/debug-access.md](../common/hardware/debug-access.md),
[../common/hardware/display.md](../common/hardware/display.md),
[../common/links/fpga-link.md](../common/links/fpga-link.md),
[signal-chain.md](signal-chain.md), [front-panel.md](front-panel.md).

## The boards

The parts list (Section 5) names sixteen units. The block diagram (PDF pages 75–80) adds a FRONT
unit as the wiring between the display unit and the main unit.

| Unit | What is on it | Programmable parts |
|---|---|---|
| **MAIN** | both CPUs, their boot flashes and their own SDRAMs, the COMM FPGA, the RF-FPGA and its configuration flash, both ADCs and the TX DAC, the reference and sample clocks, audio codec and DACs, USB hub/bridges/codec, the USB 3 I/Q bridge, Ethernet PHY, EEPROM, RTC, LVDS and DVI transmitters, the switching regulators | IC4001, IC6001 (RZ/A1H); IC5001 (MachXO2); IC8901 (Arria V GX) |
| **DISPLAY** | the 7-inch LCD connection (LVDS receiver), the resistive touch controller, the front MCU that reads keys, encoders and pots, LED shift registers | IC101 (Renesas RX) |
| **RF** | the two receive paths (preamps, switched 3/6/12/24 dB pads, BPF switching), the TX low-level path (two BGA616 stages), relay and switching shift registers (74HC4094, loaded by the SUB CPU) and driver arrays | none |
| **BPF-A**, **BPF-B** | the 13-section receive filter groups for the MAIN (A) and SUB (B) receivers; the first two sections (0.03–0.499 and 0.5–1.599 MHz) are low-pass, the rest band-pass | none |
| **DIGISEL-A**, **DIGISEL-B** | the tracking preselectors, one per receiver; each has its own EEPROM (IC1, CAT24C256) and two BU2099 serial-to-parallel drivers | none (an EEPROM each) |
| **PA** | the 100 W amplifier: RD06HVF1 (Q101), two RD15HVF1 (Q201, Q202), two RD100HHF1C finals (Q301, Q302); INA199 current monitors on **unequal** shunts, R401 0.001 Ω (finals) and R411 0.01 Ω (driver) | none |
| **TUNER** | the internal antenna tuner, and the antenna and receive relays for both receivers | none |
| **MIC**, **USB**, **SD**, **JACK**, **VR**, **MULTI**, **PBT** | front connectors, the front USB socket, the SD slot, rear jacks, and the pot and encoder boards | none |

Sources: parts list, PDF pages 19–52; block diagram, PDF pages 75–80.

## Main unit: the parts that matter

| Ref | Part | Role | Sheet (PDF page) |
|---|---|---|---|
| IC4001 | R7S721001VCBG (RZ/A1H) | main CPU: CI-V, LAN, SD, USB bridges, EEPROM, RTC, the RF-FPGA's command lines, the audio recorder; sends screen data to IC6001 | MAIN 5/11 (88) |
| IC6001 | R7S721001VCBG (RZ/A1H) | "SUB CPU", the display CPU: draws the whole screen (VDC5, OpenVG, FreeType) from container domain 2 and drives the LCD (LVDS) and the external DVI port; also drives the analogue latch buses to the RF, PA and MAIN shift registers (`MDAT`/`MCK`, `RSTB1–5`, `PSTB`, `MSTB`), the tuner bus, and the meter and fan nets | MAIN 7/11 (90) |
| IC4201 | EN25QH64A-104HIP, 8 MiB | main CPU boot flash | 88 |
| IC6211 | EN25QH64A-104HIP, 8 MiB | the display CPU's SPI flash (`RZD_SFL*` nets): its program (inferred), plus a resource window (fonts, icons) at `0x18000000` up — a fallback set of which the update container also carries, so the chip is no longer the only source (corrected 24 Nov 2026; below) | MAIN 7/11 (90) |
| IC5001 | LCMXO2-1200UHC-4FTG256C (Lattice MachXO2) | "COMM FPGA": joins both CPUs' external buses, the SDRAM, the scope SPI, and the RF-FPGA's bus, boot and flash lines | MAIN 6/11 (89) |
| IC5151, IC5101 | MT48LC4M16A2P-6A, 8 MiB each | IC5151 is the main CPU's SDRAM (`RZM` bus: its audio recorder), IC5101 the SUB CPU's (`RZD` bus: its display working memory); each at CS3 in its own CPU's address space, not shared (corrected 8 Dec 2026; earlier "which CPU reaches which chip is not traced") | MAIN 6/11, sheet 10-9 (89) |
| IC8901 | 5AGXMA3D4F27I5N (Intel Arria V GX) | "RF-FPGA": both receivers, the transmitter, the detector and DSP functions, the scope FFT | MAIN 9/11–11/11 (92–94) |
| IC9651 | S25FL127SABMFI100, 16 MiB | the RF-FPGA's configuration flash, on IC5001's `RFL_*` nets | MAIN 11/11 (94) |
| IC8201, IC8701 | LTC2208IUP, 16-bit ADC | MAIN (A) and SUB (B) receiver ADCs, driven by IC8101 and IC8601 (LTC6409) | 19, block diagram (77) |
| IC9101 | ISL5961IAZ, 14-bit DAC | the transmit DAC | 19, 77 |
| IC2301 | ADF4002 PLL | locks the 122.88 MHz sample clock to the 10 MHz reference; programmed by the main CPU over REFCK/REFDT/REFLE | 19, 77 |
| IC2511 | ADCLK944 | clock fan-out to the ADCs and the FPGA | 19, 77 |
| IC9401 | FT601Q-B-T (FTDI) | USB 3.0 FIFO bridge for I/Q ([USB 2] on the rear) | MAIN 11/11, sheet 10-14 (94) |
| IC9481 | BR24L16FV-WE2, 16 Kbit EEPROM | the FT601Q's configuration EEPROM; contents unknown | 19, 94 |
| IC9501 | ADS7866 | 12-bit ADC (ALC/detector sampling for the FPGA, inferred from its `ALCS/ALCK/ALDO` nets) | 19, 77, 94 |
| IC4211 | GT24C128B-2ZLI-TR, 16 KiB | settings and adjustment EEPROM, main CPU RIIC0 | 88 |
| IC4521 | RX-8803LC | real-time clock | 88 |
| IC4231 | NJU7704F3-28A | reset supervisor: its open-drain output fans out through four diodes (`D4231`–`D4234`) to `MNTRST`/`MNSRST` (main CPU) and `DNTRST`/`DNSRST` (display CPU), so it resets **both** CPUs; it trips on its own voltage detection only, `MR` unstuffed (corrected 27 Dec 2026) | 88, 90 |
| IC4361 | S-1009N30I | supply-present detector: drives `PDV` on main P2_0 | 88 |
| IC7401 | LAN8710AI-EZK | Ethernet PHY (25 MHz crystal X7401) | MAIN 8/11, sheet 10-11 (91) |
| IC7101 | TUSB2046B | USB 2.0 hub for the [USB 1] port | 19 |
| IC7051, IC7071 | CP2102-GMR ×2 | USB-UART bridges (the two COM ports) | 19 |
| IC7031 | PCM2901E | USB audio codec (12 MHz crystal X7031) | 19 |
| IC3001 | AK4621EF | audio codec | 19 |
| IC3301, IC3341, IC9202 | PCM1754 | audio and control-voltage DACs | 19 |
| IC6301 | DS90CF363B | LVDS transmitter to the display unit | 90 |
| IC6201 | TFP410PAP | DVI transmitter for [EXT-DISPLAY] (J6201) | 90 |

The parts list gives every IC the same "S.IC" class, so roles not stated on a schematic are
inferred from net names and are marked so in "Evidence".

## The main CPU's pins

Read from the IC4001 symbol on the CPU sheet (PDF page 88) by pairing each port name with its
ball and the net drawn to that ball. The reading was checked against two fixed points: the boot
straps R4001–R4004 land on P0_0–P0_3, and the SPI flash nets land on P9_2–P9_7, the RZ/A1H's
SPIBSC0 pins (as on the IC-7300). Pins with no net label at the symbol (several run to a bus
drawn elsewhere on the sheet) are left out rather than guessed.

| Pin (ball) | Net | Meaning |
|---|---|---|
| P0_0–P0_3 (Y15, Y16, A16, A3) | R4001–R4004 | boot-mode and clock-mode straps; see [../common/hardware/debug-access.md](../common/hardware/debug-access.md) |
| P0_4 (AB9) | HSK1 | start-up handshake with the COMM-FPGA `IC5001` (ball D8; 47 kΩ pull-up `R4166` to the always-on rail): the main CPU waits for it after raising `DRESD`, so the wait is on `IC5001`, not the display CPU (resolved 27 Dec 2026, sheet 10-9; see note below) |
| P0_5 (AA9) | REFULK | reference PLL unlock, from IC2301 |
| P1_5 (C16) | FRES | reset to the front MCU IC101 |
| **P1_6 (A17)** | **PWRK** | the POWER key. P1_6 is IRQ6 (GIC 38) on this chip; the emulator independently found the power key on P1_6/IRQ6 |
| P1_7 (B16) | UDRXD1/UDBSY | USB bridge 1 receive / busy (SCIF6) |
| P1_8, P1_13 | RZM_DREQ, RZM_WAIT | COMM bus handshakes with IC5001, not analogue inputs |
| P1_9–P1_12, P1_14 | TPWRL, SWRL, VDL, FIDL, DIDL | analogue inputs: tuner power, SWR, supply voltage, final current (`FIDL`, from R401) and driver current (`DIDL`, from R411) (P1_9–P1_15 carry AN1–AN7, inferred) |
| P2_0 (L21) | PDV | supply-present detector, from IC4361; the firmware waits up to 700 ms for it at reset |
| P2_1–P2_3 (K22, F21, G20) | REFCK, REFDT, REFLE | bit-banged serial programming of the ADF4002 reference PLL |
| P2_13 (A20) | DSPCK2 | second clock of the RF-FPGA command link |
| P2_14 (C18) | VBUS | USB VBUS sense |
| **P3_1 (AA7), P3_2 (Y7)** | **LTXD, LRXD** | the serial link to the front MCU IC101; per the RZ/A1H datasheet (R01DS0479EJ, pin-function tables) these pins' serial alternates are `SCI_TXD1`/`SCI_RXD1` (the SCI channel used for the front link) and `TxD2`/`RxD2` (SCIF2), among `LCD0_TCON`, `ET_TXER`/`ET_TXEN`, `IRQ6` |
| P3_8–P3_11, P3_14, P3_15 | MTRD0–3, MTRCLK, MTRCTL | the ARM trace port (see [../common/hardware/debug-access.md](../common/hardware/debug-access.md)) |
| P3_12 (T22) | PWRS | power switching |
| P4_1 (P22) | DSPCK3 | third RF-FPGA link clock |
| P4_8, P4_9 | REFSEL, TCALS | reference select (internal or [REF IN]); a calibration strobe |
| P4_2 (P21) | DRESD | late start-up output to the COMM-FPGA `IC5001` (ball D7, an ordinary GPIO; 47 kΩ pull-down `R4169`), pulsed high ~100 µs at start-up; not the SUB CPU's `DRESL` (load resolved 27 Dec 2026, sheet 10-9) |
| P4_11 (H19) | CRXD/CBSY | [REMOTE] CI-V receive / bus busy, the same net as SCIF3's receive pin P8_9 (V3); CTXD is P8_8 (V2) only (corrected 25 Dec 2026) |
| P5_5, P5_10 | SDPWS, FPWS | SD and front-panel power switches |
| P5_6 (A9) | UDTXD1 | USB bridge 1 transmit |
| P6_0–P8_6 | RZM_D0–D15, RZM_CS3, RAS, CAS, CKE, RD/WR, WE0/1, RD, RZM_A1–A14 | the external bus to IC5001 and the SDRAM |
| P8_7, P10_0–P10_11, P10_15 | LAN_COL, LAN_TXCLK/TXER/TXEN/CRS, LAN_TXD0–3, LAN_RXD0–3, LAN_RSTL | Ethernet MII to IC7401 |
| P9_2–P9_7 | RZM_SFLCK, SFLSS, SFLD0–3 | the boot flash IC4201 (SPIBSC0); D0 is P9_4, ball B6 |
| P11_0–P11_3 | RZM_IRQO, RZM_RAMRES, RZM_RSV1, RZM_RSV2 | interrupt and control lines from IC5001 |
| P11_4–P11_11 | SD_CD, SD_WP, SD_D0–D3, SD_CLK, SD_CMD | the SD slot (SDHI) |
| P11_12–P11_15 | RXS, USB1PENC, USB2PENC, USB2OVC | receive switch; USB power enable and over-current |

Several of these settle questions the emulator raised. **PWRK is on P1_6**, matching the
emulator's Advance 13; its earlier IRQ5 reading (Advance 5) is superseded. **P2_0**, which the
emulator holds high as an "FPGA ready" line, is `PDV`, the supply-present detector from IC4361,
and **P0_4**, the emulator's "sub-unit ready" line, is `HSK1`, the start-up handshake
(**confirmed (manual)**, service manual sheet 10-8; corrected 8 Dec 2026: earlier versions said
both were unlabelled at the symbol). The schematic then resolves what that handshake
is (27 Dec 2026, sheets 10-8/10-9): `HSK1` and `DRESD` are two of an eight-signal bundle
between the main CPU and the COMM-FPGA `IC5001`, on ordinary FPGA GPIOs (`HSK1` ball D8,
pulled up to the always-on rail; `DRESD` ball D7, pulled down), so Main's wait on `HSK1`
after pulsing `DRESD` is a handshake with `IC5001`, not the display CPU. The emulator's
idle-high `HSK1` was electrically right but did not mean "waiting on the display CPU".
The CI-V transmit net CTXD is on P4_14; the DSP command
nets are on P2_4–P2_15, P4_0, P4_1 and P4_3 ([hardware-reference.md](hardware-reference.md#6-gpio-mmio-dma-and-cable-highlights)).

**The main CPU's serial channels, as the firmware uses them** (**confirmed (static)**, firmware
study of Main 1.45; corrected 8 Dec 2026):

| Channel | Role in the firmware | Far end |
|---|---|---|
| SCI `0xe800b800` | the family front-panel protocol: sign-on, the 40-byte panel report, and the front controller's firmware updater | IC101, on LTXD/LRXD (P3_1/P3_2); see [front-panel.md](front-panel.md) |
| SCIF3 `0xe8008800` | the **[REMOTE] jack's CI-V port** | CTXD on P8_8; CRXD/CBSY on P8_9 and P4_11 |
| SCIF6 `0xe800a000` | USB CI-V | the first CP2102 bridge, UDTXD1/UDRXD1 (P5_6, P1_7) |
| SCIF1 | synchronous 32-bit RF command and status words for **both** receivers, the receiver chosen by strobes P2_9 (MAIN) and P2_11 (SUB) (corrected 25 Dec 2026); also the MAIN receiver's replies | the Arria V, with read select on P2_8 (`DCSAX`) and P2_10 (`DCSBX`) |
| SCIF0 `0xe8007000` | the SUB receiver's replies only: receives, sends nothing (answered 25 Dec 2026; [firmware-implementation.md](firmware-implementation.md#rf-command-words-over-scif1)) | the Arria V |
| SCIF2 `0xe8008000` | **never enabled** in Main 1.45: the shared channel-init `0x2009f774` is called from only two sites — `0x2009f9dc` (r0=0, SCIF0) and `0x2009f9e8` (r0=1, SCIF1), never r0=2 — and a byte-level search for the little-endian address `0x2009f774` finds no other reference, so there is no indirect call either; P3_1/P3_2's SCIF2 alternate is committed instead to SCI1 (front-panel `LTXD`/`LRXD`) | confirmed (static) |

Earlier versions of this table, following the emulator work, called SCIF3 "the operate feed"
(CI-V frames from a sub CPU) and SCIF0/SCIF1 the "completion reply" of that same peer. Both were
wrong: SCIF3 is the [REMOTE] port and SCIF0/SCIF1 are the RF-FPGA links. There is no serial link
between the two RZ/A1Hs, which is why a text search of MAIN 5/11 and 7/11 found no serial net
between them; they share the CS2 RAM (below).

## The two CPUs' link, and the display CPU's flash

**The CPUs talk through a dual-port RAM, not a serial line.** The emulator work found that both
RZ/A1Hs reach a shared block of RAM at `0x08000000` on chip select CS2, about 8 KiB of it in use:
the main CPU writes commands and screen data, and the display CPU reads them (icom-emu, Advance
60). That explains why a search of the CPU sheets finds no serial net between the two chips. Both
CPUs' external buses run to IC5001, the MachXO2, so the dual-port RAM is most likely inside it
(inferred from the wiring; IC5001's logic is not available). The field map is on
[firmware.md](firmware.md).

**The update container carries a fallback set of the display resources; IC6211 holds whatever
the "match" path needs (corrected 24 Nov 2026).** The display image (domain 2) reads a resource
package and two typefaces from the `0x18000000` window — the RZ/A1H's address space for its SPI
boot flash — after checking an identity string at `0x187f0000`. An earlier version of this page
said those resources (the menu and label typefaces, and the icons for the mode, filter and
meters) were in no domain of any update file and were put there at the factory, so only a chip
dump could back them up. That is **wrong**: an independent static analysis, 24 Nov 2026
verification, folded as the 7610 session's Advance 66 (icom-emu `feature/7610-fw` `8c1689d`),
re-ran the display CPU's own resource loader (`0x20009048`) over the domain-2 slot and recovered a
**fallback** graphics package — the OEM logo, menu-tile bitmaps and two SFNT faces — appended in
the slot after the 1,908,076-byte display image (prefix word `0x18010000`, resource stream
`0x180f4648`, 4,770,804 bytes, sha-256 `4dfac9d1…`, loaded to `0x0c000000`; faces at `0x18320004`
and `0x18370004`). The old negative was an extraction artifact — the decoder had read only the
display image and missed the package in the same slot. So a working fallback set of fonts, icons
and logo is in the update and needs **no** chip dump. The identity at `0x187f0000` selects between
this fallback set (`0x18010000`, `0x18320000`/`0x18370000`) and an identity-matched "match" set
(`0x18400000`, `0x18710000`/`0x18760000`). The display CPU writes the same program and
resources to either bank from official domain 2. [Display flash and resource trace](firmware.md#display-resource-banks)

The service manual has exactly three serial flash parts: IC4201 and IC6211, both EN25QH64A
(8 MiB), and IC9651, an S25FL127S (16 MiB). IC4201 is wired to the main CPU's SPI pins
(`RZM_SFL*`, MAIN 5/11, PDF page 88) and IC9651 to IC5001 (`RFL_*`, MAIN 11/11). **IC6211 is the
one on the display CPU's SPI pins** (`RZD_SFLCK`, `RZD_SFLSS`, `RZD_SFLD0`–`SFLD3`, MAIN 7/11, PDF
page 90; the block diagram, PDF page 77, draws the same nets from IC6001). IC6211 is the flash
the `0x18000000` window maps, so any resource the display CPU reads at run time that is **not**
supplied by the update must sit on IC6211. The display image uses two flash address sets:
with the identity present it takes the "match" package from `0x18400000` and the faces from
`0x18710000` and `0x18760000`, all in the upper 4 MiB, while the fallback set (now known to be in
the update container — above) sits at `0x18010000`/`0x18320000`/`0x18370000`. The
stock updater chooses where in IC6211 to write the single supplied body.

Two consequences. A chip dump of IC6211 is no longer required to recover a **working** set of
fonts, icons and logo — the update carries a fallback set — but a dump is still the way to capture
whatever that chip actually holds, including the identity-matched set if it lives there; see
[backup-and-recovery.md](backup-and-recovery.md). And the resource format is understood well
enough to read such a dump: a 4-byte length before each typeface, which is a plain font file
(Advance 58), and an LZSS-packed package that the display CPU unpacks into CS3. The 7610 session
reversed the package's codec and committed an offline decoder,
`machines/ic7610/tools/extract_resflash.py` (icom-emu `feature/7610-fw` at `275d714`, Advance
63), which reimplements the display image's resource loader; it remains valid for a physical dump
and has been checked against a synthetic package built for the purpose.

## The display unit

| Ref | Part | Role |
|---|---|---|
| IC101 | R5F52103BDFM (Renesas RX) | front MCU: keys, MAIN dial, MULTI, RIT, PBT, the pots, touch, LEDs; serial FLTXD/FLRXD to the main CPU |
| IC251 | UC6528 | resistive touch controller (TW* nets to IC101) |
| IC453 | DS90CF364A | LVDS receiver from IC6301 |
| IC401–IC403 | MC74HC4094 | LED and indicator shift registers (FSTB/FCK/FDAT/FOE from IC101) |
| IC451, IC452 | CD4051 | analogue multiplexers for the pots (select lines ASL0–ASL2 from IC101) |
| IC221 | APW7136 | switching regulator |
| J101 | 6-way header | IC101's programming port: pin 1 supply, 2 FINED, 3 UB, 4 FRES, 5 ground, 6 not connected |

The detail of what IC101 reads is on [front-panel.md](front-panel.md). Source: parts list, PDF
page 45; DISPLAY UNIT (1/2), PDF page 81.

## Connectors

The user-facing connectors are tabulated, with pin-outs, in Section 3 of the service manual (PDF
pages 8–11) and in the Basic Manual; they are not repeated here. The points that matter for this
documentation:

| Connector | Why it matters here |
|---|---|
| [REMOTE] (3.5 mm) | the single-wire CI-V bus; a shorted plug here plus [MENU]+[M.SCOPE] at power-on enters the adjust mode ([eeprom.md](eeprom.md)) |
| [USB 1] (rear, type B) | the hub IC7101: two CP2102 COM ports and the PCM2901E codec |
| [USB 2] (rear, USB 3.0, J9401) | the FT601Q I/Q bridge; accepts a short CI-V allow-list ([civ.md](civ.md)) |
| [LAN] (J7401) | Ethernet, RS-BA1 remote control (ports 50001–50003) |
| [EXT-DISPLAY] (J6201, DVI-D) | the sub CPU's second output through the TFP410 |
| [REF IN] (BNC) | 10 MHz, about −10 dBm, selected by REFSEL |
| [X-VERTER] (rear) | a low-level transmit and receive port for a transverter, −20 dBm out; enabled by the Transverter Function item (default Auto) or, in Auto, by 2 to 13.8 V on [ACC 2] pin 6 (`TRV`), which reaches the SUB CPU as `TRVI` (P3_12). While it is on, antenna selection and the internal tuner are disabled, and the Transverter Offset (default 16.000 MHz) is added to the displayed frequency (Basic Manual A7380D-1EX; Advanced Manual A7380-2EX-6a). In firmware, the SUB CPU passes the `TRVI` level to the main CPU at `CS2+0x60`, which reads it active-low and, while it or the Transverter Function item is on, refuses antenna selection (**confirmed (static)**, [firmware-implementation.md](firmware-implementation.md#3-receive-chain-control-dual-receiver)). Whether `TRVI` also switches a relay directly (it runs to the RF unit in W304) and the internal-tuner lock-out are not traced. `TRVTS` is a SUB CPU output (P3_13) that the main CPU sets through `CS2+0x7c`; it rises while keyed (**confirmed (static)** and **confirmed (emulator)**, [hardware-reference.md](hardware-reference.md#6-gpio-mmio-dma-and-cable-highlights)), but what it switches is not traced |
| [EXT KEYPAD] (3.5 mm) | resistor-ladder keypad; its "mute" switch mutes transmit and receive (SM PDF page 9) |
| front USB socket (USB unit) | USB flash drive for settings and firmware updates |
| SD slot (SD unit) | SD card for settings and firmware updates |

On the main unit the only headers that touch a processor's programming pins are the
display unit's J101 (front MCU) and, for the RF-FPGA, a JTAG chain (ATCK/ATMS/ATDI/ATDO) buffered
through IC9601 and IC9602. The schematic asterisk on those parts means only "refer to the parts
list" (its own legend on sheet 10-14), but IC9601, IC9602 and their companions R9601/R9602,
C9601/C9602 and the header J9601 have **footprints on the RF board layout (PDF page 65) yet appear
nowhere in the parts list** (PDF pages 19–52, which do carry IC8901, IC9501 and IC9651) — so the
RF-FPGA JTAG buffers and header are **not fitted** (**confirmed (manual)**, by their absence from
the parts list). No connector reaches either RZ/A1H's JTAG nets; see
[backup-and-recovery.md](backup-and-recovery.md).

## Clocks

| Crystal | Frequency | Use |
|---|---|---|
| X4021, X6021 (CR-1017) | 48.000 MHz | one per RZ/A1H (clock mode 1; see [../common/hardware/rza1h.md](../common/hardware/rza1h.md)) |
| X2302 (CR-1047) | 122.88 MHz | the master sample clock: ADCs and RF-FPGA, through IC2511 |
| X2401 (CR-1033) | 10.0 MHz | the internal reference; IC2301 locks the 122.88 MHz oscillator to it or to [REF IN] |
| X7031 (CR-1020) | 12.000 MHz | PCM2901E USB codec |
| X7111 (CR-1019) | 6.000 MHz | TUSB2046 hub |
| X7401 (CR-1030) | 25.000 MHz | LAN8710 PHY |
| X9401 (CR-1053) | 30.0 MHz | FT601Q |

One clock serves both receivers. Icom make a point of it in Technical Report Vol. 3 (diversity
reception needs the MAIN and SUB ADCs on one master clock), and the board bears it out: there is
one 122.88 MHz crystal and one fan-out buffer. Source: parts list, PDF page 20; block diagram,
PDF page 77.

**The reference is 10 MHz (settled 25 Dec 2026).** Block sheet 8-3 (PDF page 77) draws the
reference chain as [EXT-REF IN] through a 6 dB attenuator and Q2410, or X2401 through IC2412 and
IC2411, chosen by `REFSEL`, then Q2431 and Q2302 into the PLL IC2301 (`REFCK`, `REFDT`, `REFLE`,
lock flag `REFULK`), whose loop filter steers X2302 into IC2511's four outputs. The sheet's only
"30.0 MHz" label is X9401, the USB 3 bridge's crystal beside IC9401, which an earlier reading took
for the reference (**confirmed (manual)**).

**The PLL's dividers are R = 125 and N = 1536** (**confirmed (static)**). The main CPU programs
the ADF4002 at start-up (`0x200a6688`/`0x200a6700`): 10 MHz / 125 = 80 kHz at the phase
detector, × 1536 = 122.88 MHz, the frequency of X2302. Details on
[hardware-reference.md](hardware-reference.md#clocks).

## Power

The radio runs from 13.8 V DC (±15 %), drawing 3.0 A in receive with the radio switched on
(the manual's "standby" means receive, not off) and 23 A transmitting at 100 W (SM PDF page 4; corrected
8 Dec 2026: earlier versions read the 3.0 A as the switched-off current, which is not
published). The main unit makes its logic rails with switching regulators (MP2224 IC1001,
two ISL8023 IC1201/IC1251, three TPS62110 IC1051/IC1301/IC1401, ADP2384 IC1351) and LDOs. The
schematics show +14V, +3R3V, +2R5V and +1R1V rails among others; +2R5V is the Arria V's
configuration-bank supply (it pulls up MSEL0 and MSEL4). The reset supervisor IC4231 drives
**both** CPUs' resets: its open-drain output fans out through four isolation diodes —
`D4231`→`MNTRST` and `D4232`→`MNSRST` to the main CPU, `D4233`→`DNTRST` and `D4234`→`DNSRST`
across to the display CPU (sheet 10-10, with their own 10 kΩ pull-ups) — so one supervisor
resets both together by a diode-OR (**confirmed (manual)**, sheets 10-8/10-10; re-corrected
27 Dec 2026: the 8 Dec reading of "`MNSRST` only" was wrong, and the original "both CPUs share
IC4231" — including the TRST nets through diodes — was right). IC4231 trips on its own voltage
detection only: its `MR` manual-reset pin is unstuffed and no wire runs from the main CPU to it,
so nothing software-side can command a reset through it. An unfitted switch
position, S4231, sits on the `MNSRST` network. The CPU, flash and EEPROM rails (H4V, H3R3V, H1R18V) run straight off the
unswitched supply, so both CPUs stay powered when the radio is "off"; `PWRS` (P3_12) switches
only the +14 V branch ([hardware-reference.md](hardware-reference.md#3-reference-clocks-and-power)).

Three main-unit parts are most likely the heat sinks of the converters and the RF-FPGA: EP8200 and
EP8700 (CMBA0210101402-00) and EP8901 (CMBA0140402001-00), listed under the main unit (parts
list, PDF page 30) and again as mechanical parts (PDF page 53). The manual gives them no
description; that they are heat sinks on the two LTC2208s (IC8201, IC8701) and the Arria V
(IC8901) is inferred from their reference numbers and their "E.O" class. A community report says the ADC heat sinks
came loose on early serial numbers; Icom's bulletin on it is no longer served, so that is listed
under [open-questions.md](open-questions.md).

## Region versions

The service manual lists three versions: USA #12, EUR #13 and EXP #18 (PDF page 2). Their
transmit ranges differ (136 kHz for EUR only, the 5 MHz channels for USA only; PDF page 4). The firmware learns its version from a **diode strap matrix** (as on the IC-7300), read through the
COMM FPGA IC5001: `0x2005d640` drives a one-hot column out to `CS2+0x2002` and takes a debounced
read of `CS2+0x2000` bits 0–2, building a 24-bit word at `0x20200310`. That word is mirrored to
EEPROM `0x3dc4` purely as a boot-time cache — re-read by `0x2005d724` and rewritten by `0x2005d734`
only on a mismatch — so the EEPROM byte is a cached copy, not an independent source. The version
index runs through `0x20127700[…] → 0x2020030e`, and the RX/TX band-edge tables are built by
`0x2005dc2c` from `0x201276ec` (**confirmed (static)**). [eeprom.md](eeprom.md) lists the
hardware/region profile span that holds this cache (see [open-questions.md](open-questions.md)).

## Disagreements and open points

- **Sheet numbers in `common/`.** Several `common/` pages call PDF page 88 "MAIN 6/11", page 89
  "MAIN 7/11" and the MSEL page "MAIN 10/11". The sheets are printed MAIN 5/11 (page 88, IC4001),
  MAIN 6/11 (page 89, IC5001 and the SDRAM), MAIN 7/11 (page 90, IC6001) and MAIN 9/11 (page 92,
  the IC8901 configuration pins). The cross-references printed on the sheets agree with the
  printed labels (page 92 sends RBT_* to "(6/11)"; page 94 sends the DSP nets to "(5/11)"). The
  PDF page numbers in `common/` are right; only the sheet labels are off by one.
- **Power key: P1_6/IRQ6 (settled).** The emulator first armed IRQ5, then found P1_6/IRQ6; the
  schematic puts PWRK on P1_6.
- **IC9481 and IC9501.** IC9501's role is inferred from its net names only. IC9481 is the
  FT601Q's configuration EEPROM (**confirmed (manual)**, sheet 10-14; resolved 8 Dec 2026,
  earlier "role unknown"); its contents are unknown.
- **The RF-FPGA JTAG buffers** (IC9601, IC9602) and the header J9601 are drawn on the board layout
  (PDF page 65) but are **absent from the parts list** (PDF pages 19–52), so they are not fitted
  (**confirmed (manual)**; the schematic asterisk means only "refer to the parts list").
- **P2_0 and P0_4** (resolved 8 Dec 2026). Earlier versions said they have no net name at the
  CPU symbol. P2_0 is `PDV` from IC4361 and P0_4 is `HSK1` (sheet 10-8).
- **SDRAM ownership** (resolved 8 Dec 2026). IC5151 is the main CPU's and IC5101 the SUB CPU's,
  8 MiB each (sheet 10-9); earlier versions called them a shared pair and left the pairing open.
- **Reset supervisor** (re-corrected 27 Dec 2026). IC4231 drives both CPUs' resets through four
  diodes — `MNSRST`/`MNTRST` to the main CPU, `DNSRST`/`DNTRST` to the display CPU — so it resets
  both together; the 8 Dec "`MNSRST` only" reading was wrong (sheets 10-8/10-10).
- **P1_8 and P1_13** (corrected 8 Dec 2026). These are `RZM_DREQ` and `RZM_WAIT`, not analogue
  inputs; earlier versions included them in the AN0–AN7 range.
- **IC9401 and the LAN PHY sheets** (corrected 8 Dec 2026). The FT601Q is on sheet 10-14, MAIN
  11/11 (PDF 94), not MAIN 10/11; the LAN8710 is on sheet 10-11 (PDF 91).
- **Standby current** (corrected 8 Dec 2026). The manual's 3.0 A is the receive current with the
  radio on, not a power-off current.
- **The heat-sink parts.** Earlier versions of this page said "the PA unit's heat sinks and the
  ADC heat sinks are listed as mechanical parts" and marked it confirmed. The parts EP8200, EP8700
  and EP8901 are listed, but with no description, and none of them is on the PA unit; their role
  is read from their numbering (23 Nov 2026 audit).
- **SCIF3's far end (resolved 8 Dec 2026).** SCIF3 is the [REMOTE] jack's CI-V port, owned by
  the main CPU; there is no internal "operate feed", and USB CI-V is on SCIF6 (firmware study of
  Main 1.45, `0x20016cc4`, `0x20018594`; [civ.md](civ.md)). Earlier versions of this page said
  the firmware's operate feed was on SCIF3 (handover §5) and inferred that its peer was IC6001,
  because Icom call IC6001 the Sub CPU and the emulator calls its SCIF3 stand-in "the sub CPU";
  on 24 Nov 2026, once the display CPU was found to use the CS2 dual-port RAM, the peer was
  reopened. Both readings are withdrawn.
- **The SDRAM as "the frame buffer" (superseded 24 Nov 2026, Advance 54).** Earlier versions said
  IC5101/IC5151 held the main CPU's frame buffer, following the emulator's reading of the main
  CPU's CS3 writes. Those writes are the 30-second audio recorder, and the display CPU keeps its
  frame buffers in its own on-chip RAM (`0x205b8000`; see [firmware.md](firmware.md)). No display
  rendering was found in the main image at all; an independent static analysis, 24 Nov
  2026, reconfirms the audio chain from the main image alone (ring `0x200932ec` → `0x202ccc80`,
  DMA channel 6 `0x20093ab4` → `0x0c000000`, ~30.5 s). The IC4001 row no longer says the main CPU
  renders the screen.
- **Which chip holds the resources (settled 24 Nov 2026, Advance 63).** The 7610 session's
  verbal update of 24 Nov described the resource flash as "a separate factory EN25QH64A ...
  IC4201/IC6211". The manual shows only three serial flashes, IC4201 (main CPU), IC6211 (Sub
  CPU) and IC9651 (FPGA), so there is no separate resource chip; any resource the display CPU
  reads but the update does not supply is on IC6211's upper window.
- **"The resources are in no update file; only a chip dump backs them up" (superseded 24 Nov
  2026).** Earlier versions of this page said the display CPU's fonts, icons and logo live only
  on IC6211 and that a chip dump was the only backup. An independent static analysis,
  24 Nov 2026 verification, folded as the 7610 session's Advance 66 (icom-emu `feature/7610-fw`
  `8c1689d`), overturns this: re-running the display CPU's resource loader recovered a fallback
  graphics package and two fallback faces from the domain-2 slot of the update (detail above). The
  old negative was an extraction artifact. So the update carries a recoverable fallback set and no
  chip dump is needed for a working set of resources. The stock updater can place the
  same assets in the upper bank.
- **"Front CPU" (settled 24 Nov 2026).** IC6001 is the Sub CPU and IC101 the Front CPU, as the
  manual labels them (PDF pages 7, 77, 78). Agreed with the 7610 session, Advance 63
  (`275d714`); only its verbal update of 24 Nov used "Front CPU". See [firmware.md](firmware.md).

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| The main CPU reads `TRVI` (via `CS2+0x60`) active-low as the transverter sense and blocks antenna selection while it or Transverter Function is on | Main 1.45 `0x200a4568`, `0x2000bc48`, `0x2001099c`; the IC-7610 Emulator session, icom-emu `notes/ic7610-rx.md` at `a825b46`, §5 (`:235-249`); Basic Manual A7380D-1EX | confirmed (static); agrees with the manual |
| Units and their parts | *IC-7610 Service Manual* S-15418XZ-C1, parts list, PDF pages 19–52 | confirmed |
| CPU, flash, EEPROM, RTC, reset parts | same, PDF page 19; MAIN 5/11 (PDF page 88); MAIN 7/11 (PDF page 90) | confirmed |
| IC5001 MachXO2, SDRAM pair | parts list (PDF page 19); MAIN 6/11 (PDF page 89) | confirmed |
| IC8901 5AGXMA3D4F27I5N; IC9651 on `RFL_*` | parts list (PDF page 19); MAIN 9/11 and 11/11 (PDF pages 92, 94) | confirmed |
| LTC2208 ×2, ISL5961, ADF4002, ADCLK944, FT601Q, LAN8710, CP2102 ×2, TUSB2046, PCM2901E | parts list (PDF page 19); block diagram (PDF page 77); Technical Report Vol. 3, PDF page 8 (ADC and DAC choice) | confirmed |
| IC9501 role | block diagram (PDF page 77); MAIN 11/11 (PDF page 94) net names | inferred |
| IC9481 is the FT601Q's configuration EEPROM; IC9401 on sheet 10-14 | service manual, sheet 10-14 (PDF page 94) | confirmed (manual) |
| P2_0 `PDV`, P0_4 `HSK1`, P1_8 `RZM_DREQ`, P1_13 `RZM_WAIT`, P4_2 `DRESD`; IC4231 → `MNSRST` only; IC5151 main / IC5101 SUB SDRAM | service manual, sheets 10-8, 10-9, 10-10 | confirmed (manual) |
| SCIF3 = [REMOTE], SCIF6 = USB CI-V, SCIF0/1 = RF-FPGA links; SCIF0 also set up at `0x2009f9d4` and cleared at shut-down by `0x2009fb54` | firmware study of Main 1.45 (`0x20016cc4`, `0x20018594`, `0x2009f774`, `0x2009f9d4`, `0x2009fb54`) | confirmed (static); the one-per-receiver split corrected by the next row |
| RF words for both receivers on SCIF1, receiver chosen by P2_9/P2_11; SCIF0 sends nothing and carries only SUB's replies (ISR `0x2009f3f8`) | Main 1.45 sender `0x2009e358`; the IC-7610 Emulator session, icom-emu `machines/ic7610/notes/ic7610-tx.md` at `c6b0245`, §10 (`:367-369`) | confirmed (static); confirmed (emulator) for SCIF0's silence |
| Main-CPU pin table | MAIN 5/11 (PDF page 88), IC4001 symbol, read for this page 22 Nov 2026 | confirmed (each labelled pin); AN0–AN7 function inferred |
| PWRK on P1_6 = emulator's power key | PDF page 88; icom-emu `feature/7610-fw:notes/ic7610-emulation.md:342-357` | confirmed |
| Display-unit parts and J101 pin-out | parts list (PDF page 45); DISPLAY UNIT 1/2 (PDF page 81) | confirmed |
| Crystals | parts list (PDF page 20) | confirmed |
| 122.88 MHz is the ADC and FPGA clock | block diagram (PDF page 77): X2302 → IC2511 → ADCs, FPGA | inferred from the drawing |
| ADF4002 dividers R = 125, N = 1536 (10 MHz → 122.88 MHz) | Main 1.45, `0x200a6688`/`0x200a6700`, words at `0x2012f5cc`; the IC-7610 Emulator session, icom-emu `notes/ic7610-rx.md` at `102def4`, §9 (`:290-304`) | confirmed (static) |
| One master clock for both receivers | Technical Report Vol. 3, PDF pages 6, 8 | confirmed (Icom) |
| Power figures | SM Section 1, PDF page 4 | confirmed |
| Heat-sink parts | parts list (PDF page 30); mechanical parts (PDF page 53) | confirmed (parts); heat-sink role inferred from the reference numbers |
| Region versions #12, #13, #18 | SM PDF page 2 | confirmed |
| Sheet labels vs `common/` | PDF pages 88–94, printed labels and cross-references | confirmed |
| SCIF3 operate feed, SCIF0/SCIF1 completion reply | IC-7610 session handover, 23 Nov 2026, §2, §5; icom-emu `feature/7610-fw:notes/ic7610-emulation.md` Advances 29–30, 39 | withdrawn 8 Dec 2026 (SCIF3 is [REMOTE]; SCIF0/1 are the RF-FPGA links) |
| No named inter-CPU serial net | text layer of MAIN 5/11 and 7/11 (PDF pages 88, 90), searched 23 Nov 2026 | confirmed (negative, not exhaustive) |
| SCIF3 peer is IC6001 | the above, and Icom's "SUB CPU" naming | withdrawn; SCIF3 is the [REMOTE] port (8 Dec 2026) |
| CPUs linked by a dual-port RAM on CS2 `0x08000000` | icom-emu branch feature/7610-fw at fdc56d4, `notes/ic7610-emulation.md:3017-3038` (Advance 60) | confirmed (emulator); inside IC5001 inferred |
| IC6001 draws the screen from domain 2 | same, `:2518-2541` (Advance 54) and Advances 55–60 | confirmed (static and emulator) |
| Main-CPU CS3 is the audio recorder | same, `:2500-2512`; `notes/ic7610-hardware.md:46-63` | confirmed (static) |
| IC4201 on `RZM_SFL*`, IC6211 on `RZD_SFL*`; only three serial flashes | *IC-7610 Service Manual* S-15418XZ-C1, parts list (PDF page 19), MAIN 5/11 (PDF page 88), MAIN 7/11 (PDF page 90), block diagram (PDF page 77) | confirmed |
| IC6001 "SUB CPU", IC101 "FRONT CPU" | same, inside view (PDF page 7), block diagram (PDF pages 77, 78) | confirmed (Icom's labels) |
| A fallback resource package (fonts, icons, logo) and two fallback faces are in the domain-2 slot of the update (prefix `0x18010000`, stream `0x180f4648`, 4,770,804 B, sha `4dfac9d1…`; faces `0x18320004`/`0x18370004`); no chip dump needed; supersedes the "not in any update" reading of Advances 56–58 (`:2702-2848`) | an independent static analysis, 24 Nov 2026 verification, folded as the 7610 session's Advance 66 (icom-emu `feature/7610-fw` `8c1689d`) | confirmed (static, independent analysis); bank-selection policy confirmed by the display updater replay |
| IC-7610 upper display resource bank receives the same domain-2 body as the lower bank | [Display flash and resource trace](firmware.md#display-resource-banks) | confirmed (stock instructions and synthetic flash replay) |
| Resource codec reversed; offline decoder | icom-emu branch feature/7610-fw at 275d714, `machines/ic7610/tools/extract_resflash.py`; `notes/ic7610-emulation.md:3270-3272` (Advance 63) | face format confirmed (emulator, Advance 58); package codec reported by the session, checked against a synthetic package only |
| Display CPU = Sub CPU (IC6001), agreed by the 7610 session | icom-emu branch feature/7610-fw at 275d714, `notes/ic7610-emulation.md:3245-3254` (Advance 63) | inferred (from Icom's documents); agreed by the session |

Credits: the board facts are Icom's, from the service manual, read and tabulated (not copied) for
this page. The cross-check against the emulator's pins, the dual-port RAM and the resource
flash findings are the 7610 Emulator session's work on icom-emu `feature/7610-fw` (MIT, built on
jeskko's RZ/A1H models).
