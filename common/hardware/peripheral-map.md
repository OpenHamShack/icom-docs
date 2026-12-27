# Peripheral map: which RZ/A1H channel carries what

The RZ/A1H has many copies of each peripheral: eight SCIF UARTs, five RSPI SPI channels,
several RIIC I²C channels, six SSIF audio ports, sixteen DMA channels. Each radio wires a different
selection of them to its companion chips: the DSP, the FPGA, the front-panel MCU, the sub CPU,
the EEPROMs, the RTC, the codecs. This page is the cross-reference. It says, for each channel
and each radio, what is on the other end, and how sure we are. It is the table to read before
you write an emulator model, attach a logic analyser, or read a driver in a disassembly. The
four radios share far less here than their common SoC suggests. The front panel sits on SCIF3
on the IC-7300 and on SCIF4 on the IC-9700, and on the IC-7610 it is on the separate SCI, while
that radio's SCIF3 is its [REMOTE] CI-V port. The FPGA link is RSPI2, RSPI3 or an external-bus window, depending on the radio.

See also: [rza1h.md](rza1h.md) (the chip and its clocks), [flash-eeprom.md](flash-eeprom.md),
[display.md](display.md), [../firmware/memory-map.md](../firmware/memory-map.md) (register base
addresses).

## A naming correction for the IC-9700

Icom's own names for the IC-9700's two companion processors are the reverse of the names in
the early emulator notes and model files:

| Link | Icom's name (version dialog) | Old notes / model file | Probable part |
|---|---|---|---|
| SCIF3, framed register blocks plus a GPIO handshake | **sub CPU** | `ic9700_scif3unit.c` ("SCIF3 unit") | IC311 STM32F030C6T6 (inferred) |
| RSPI0, L-prefixed frames | **DV DSP** | `ic9700_subcpu.c` ("sub CPU") | IC502 TMS320C5517 (inferred) |

This page uses Icom's names throughout. When reading `machines/ic9700/hw/`, swap them.

## Serial ports (SCIF, SCI)

Base addresses: SCIF*n* at `0xe8007000 + 0x800·n`. The SCI at `0xe800b800` is a separate,
simpler serial block.

| Channel | IC-7300 | IC-9700 | IC-705 | IC-7610 |
|---|---|---|---|---|
| SCIF0 | **CI-V** (the REMOTE jack's single-wire bus; CTXD/CRXD, busy on CBSY) | **CI-V, USB (A)** through a CP2102N: CI-V mailbox source 3; no echo unless "CI-V USB Echo Back" (`1A 05 0130`) is on; busy input UDBSY on P4_8, with IRQ0 (USB (A) = the CI-V USB port confirmed on a real IC-9700 (E1.50), 2 Dec 2026: `FE FE A2 E0 03 FD` answered on "A" only) | unknown | **RF-FPGA link, the SUB receiver's replies only**: receives the four reply bytes, sends nothing (**confirmed (static)**, ISR `0x2009f3f8`; **confirmed (emulator)** that it sends nothing). Set up by `0x2009f774` and at a second boot site `0x2009f9d4`, cleared at shut-down by `0x2009fb54` (**confirmed (static)**). Corrected 25 Dec 2026 from "command link, receiver B"; earlier versions called it the 4-byte reply completing a type-3 "sub-CPU" command (emulator); see [../../ic7610/hardware.md](../../ic7610/hardware.md) |
| SCIF1 | **CI-V, USB** when "CI-V USB Port" is Unlink: the CP2102 USB bridge IC641 (P6_12 TX, P6_13 = P7_12 RX); busy input UDBSY on P7_12, with IRQ4; switched off when linked; also the factory service mode's link | **USB (B)**, carrying data (RTTY decode, DV data), not CI-V: async at the CI-V ports' speed, feeds no CI-V mailbox (**confirmed (static)**; [../../ic9700/civ.md](../../ic9700/civ.md)) | referenced; role unknown | **RF-FPGA command link, both receivers**: synchronous 32-bit command and status words to the Arria V, receiver chosen by P2_9/P2_11, read select on P2_8 (`DCSAX`) or P2_10 (`DCSBX`); also the MAIN receiver's replies (**confirmed (static)**, `0x2009f774`, `0x2009e358`, `0x2009f3f8`; corrected 25 Dec 2026 from "receiver A"). Earlier versions called it the reply completing a type-1 "sub-CPU" command, read after FSR TEND on GIC 159 (emulator) |
| SCIF2 | — | **CI-V, [REMOTE]**: the single-wire bus, so every byte sent comes back; `FC` jam on a collision; mailbox source 0; one ISR on GIC 229–231 (`0xe5`–`0xe7`); busy input CBSY on P3_0, with IRQ2 | **GPS receiver** (Sony GNSS "@" commands, NMEA back) | unknown |
| SCIF3 | **front-panel MCU** IC501 (RL78), FE…FD frames, 32-byte report; pins LTXD/LRXD | **sub CPU** (STM32): FC…FE framed register blocks, FF escape; GPIO handshake below | **sub CPU** IC901 STM32L051, clock-synchronous (SMR=`0x80`), main CPU is clock master; TX by DMA ch15 | **CI-V, [REMOTE]**: the jack's single-wire CI-V UART, owned by the main CPU (**confirmed (static)**, init `0x20016cc4`; firmware study of Main 1.45). Earlier versions called it "the operate feed from a sub CPU"; withdrawn 8 Dec 2026, see [../../ic7610/civ.md](../../ic7610/civ.md). The de-framer (`FE 98 … FD`, an `FC` interrupt rejecting the frame) and router are the [REMOTE] receive path |
| SCIF4 | — | **front-unit CPU** IC501 (RL78): FE reg data FD into a 32-byte register file (keys, touch, dials, pots) | **Bluetooth module** IC1131 Hosiden HRM1016: BT_TXD to P7_1 (TxD4, through R864, 0 Ω), BT_RXD from P7_2 (RxD4); the module's RTS/CTS do not reach the CPU sheet. 76,923 baud 8N1 (BRR 25; earlier editions said 38400), no flow control; a vendor protocol in CI-V-style frames to address `F1` (below) | referenced; role unknown |
| SCIF5 | **IF-DSP** IC901 (TMS320C6745) command/status link; also carries DSP-flash updates | **[DATA]**: async; fills CI-V mailbox 2 (source 2) only while DATA Function is CI-V (**confirmed (static)**; [../../ic9700/civ.md](../../ic9700/civ.md)) | referenced; role unknown | referenced; role unknown |
| SCIF6 | unknown | **DD data link to the FPGA**: the main CPU sends DD over SCIF6 as `DD_DOUT` on the FPGA's `DD_CLK` (transmit **confirmed (static)**, code at `0x2022dc24`; [../../ic9700/firmware-implementation.md](../../ic9700/firmware-implementation.md)); that the FPGA drives SCIF6 with the DD GMSK decisions (DD_DIN on P11_2, DD_CLK on P11_0) is still reported; DD receive itself runs on the main CPU (**confirmed (static)**, [../../ic9700/firmware.md](../../ic9700/firmware.md)). Stock sets it clock-synchronous (SMR `0x80`) on an **external clock** (SCR CKE = `10`), with transmitter and receiver left off at rest (SCR `0x0002`), which fits the FPGA driving DD_CLK (**confirmed (static)**, traced execution of E1.50, 11 Dec 2026) | unknown | **CI-V, USB** (the first CP2102, UDTXD1/UDRXD1) (**confirmed (static)**, `0x20018594`; [../../ic7610/hardware.md](../../ic7610/hardware.md)) |
| SCIF7 | **internal antenna tuner**: clocked synchronous, transmit only, on P7_3 SCK7 (`TCLK`) and P7_4 TxD7 (`TDAT`), into four Rohm BU2092 relay drivers latched by GPIO strobes (below) | unknown | unknown | unknown |
| SCI (`0xe800b800`) | — | — | — | **front-panel MCU** IC101 (Renesas RX) on the display unit, inferred: nets LTXD/LRXD/FRES; family `FE … FD` protocol, bring-up handshake (32 frames, then `F0`/`F1`); RXI is GIC 352. The 7610 notes call the peer the display CPU (see "Disagreements") |
| Bluetooth control | — | — | IC1131 HRM1016 on SCIF4 (above); BTPWS P4_10 (power), BTRST P4_11 (reset), BTPTT P5_6, BT_DEMP P5_8 (P5_7 is CPU_DEMP, driven high by the firmware at Bluetooth start-up), BTDET P5_9 | — |

"Referenced" means the channel's base address appears as a literal in the main image, but no
driver has been traced. Literal counts under-count (drivers that compute `base + offset` leave
none) and say nothing about use.

**An RZ/A1H SCIF silicon quirk, observed on the IC-9700.** `SCFSR.DR` and `SCFSR.RDF` can still
read set immediately after the write that is meant to clear them, so a driver cannot trust that
write alone; it should decide from `SCFDR`'s receive-FIFO count instead. This is shared RZ/A1H
SCIF silicon behaviour — like the Ethernet E-DMAC quirk below — so it holds wherever this SoC's
SCIF is used, but it was seen on a real IC-9700 (E1.50), 2 Dec 2026 (OpenHamShack)
(**confirmed (radio)**).

**Receive errors latched by an earlier owner fire as soon as RIE is set.** On the RZ/A1H SCIF,
SCSCR.RIE enables not only the receive-data interrupt (RXI, on RDF or DR) but also the error
interrupt (ERI, on ER) and the break interrupt (BRI, on BRK in SCFSR or ORER in SCLSR). Clearing
RE does **not** clear DR, ER, BRK, RDF, FER, PER or ORER; they keep their values. So a break,
framing error or overrun latched while one program owned the port raises BRI or ERI the moment the
next owner sets RIE. A new owner should clear the SCFSR flags by reading 1 and writing 0
(§14.3.7), clear SCLSR.ORER the same way (§14.3.12), and only then set RIE (Renesas RZ/A1H
hardware manual R01UH0403EJ0700 Rev. 7.00, §14.3.6, §14.3.7, §14.3.12; **confirmed (manual)**; the
interrupts firing that way was also reproduced by traced execution, 12 Dec 2026, **confirmed
(static)**). A related trap: with the receive trigger at 1 (RTRG = 1), DR ("FIFO below the trigger
and no data for 15 ETU") is true for an empty FIFO after the last byte of a burst, so DR can
already be 1 when RIE is set and RXI then fires at once (**inferred** from the manual's
definition). How stock sets up the IC-9700's SCIF3 and SCIF4 is on
[../../ic9700/front-panel.md](../../ic9700/front-panel.md).

### The handshake lines that go with the serial links

| Radio | Link | Lines |
|---|---|---|
| IC-9700 | SCIF3 sub CPU | P0_5 (CPLD_INT) ready/ack; P5_5 request; P5_4 (RxD3) "reply waiting"; P5_3 (TxD3 as GPIO) "send now" |
| IC-9700 | SCIF2 CI-V [REMOTE] | P3_0 CBSY bus busy, with IRQ2: the driver holds its reply while it reads low |
| IC-9700 | SCIF0 CI-V USB (A) | P4_8 UDBSY bus busy, with IRQ0: as CBSY |
| IC-705 | SCIF3 sub CPU | P5_2 SCSCK, P5_3 SCTXD, P5_4 SCRXD; P7_11 the main CPU's request; P7_9 the sub CPU's SCACK |
| IC-7300 | SCIF0 CI-V [REMOTE] | P7_11 CBSY (bus busy, IRQ3) |
| IC-7300 | SCIF1 CI-V USB (unlinked) | P7_12 UDBSY bus busy, with IRQ4: the reply waits while it reads low or IRQ4 has flagged a byte, as CBSY. P7_12 is the same net as RxD1 (P6_13) |
| IC-7610 | none | SCIF3 is the [REMOTE] CI-V port, not an inter-processor link (corrected 8 Dec 2026); SCIF1 carries the RF-FPGA command words for both receivers, and SCIF0 sends nothing (corrected 25 Dec 2026). The CS1 mailbox (in IC5001, inferred) once read as an operate link is not used for it: its receive loop never runs |

## SPI (RSPI) and the SPI multi-I/O bus (SPIBSC)

RSPI*n* at `0xe800c800 + 0x800·n`. SPIBSC0 registers at `0x3fefa000` (XIP window `0x18000000`),
SPIBSC1 at `0x3fefb000` (window `0x1c000000`).

| Channel | IC-7300 | IC-9700 | IC-705 | IC-7610 |
|---|---|---|---|---|
| SPIBSC0 | IC391 EN25Q64 boot flash | IC181 S25FL127S boot flash | IC704 IS25LP128F boot flash | IC4201 EN25QH64A boot flash (main); IC6211 on the display CPU's own SPIBSC0 |
| SPIBSC1 | unused | IC331 S25FL127S (FPGA / DV-DSP images, inferred) | unused | unknown |
| RSPI0 | — | **DV DSP** (C5517): L-prefixed frames; request line via the CPLD (`+0xa` bit 1); version in status bytes 8–11 | **DV DSP** IC602 (C5517): 45-byte DMA transactions (ch13 TX, ch5 RX), `len type data… FF`; P3_8 "data waiting" | — |
| RSPI1 | — | — | **WLAN** IC1101 CC3120MOD host SPI on P4_4–P4_7, driven by TI's **SimpleLink** host driver linked into the main image: master, 8-bit words, SPI mode 0, MSB first, PIO to 8 bytes, DMA beyond; host IRQ WI_IRQ on P2_5 (TINT29, GIC 445, edge); P2_0 power, nHIB P2_1, reset P2_4. See [../../ic705/hardware.md](../../ic705/hardware.md), "The WLAN module and TI SimpleLink" | — |
| RSPI2 | **scope FPGA** IC1351 (Cyclone IV): sweep protocol, 475-sample reply by DMA ch1/2; SSL0 active high; SPRI2 is GIC 277 | — | **the WLAN module's own flash port**: P8_3–P8_6 (RSPCK2, SSL20, MOSI2, MISO2) wired as WI_FL_SCK/SS/MOSI/MISO to IC1101's FLASH_SPI_* pins. Only the updater uses it (`0x2006a598`, `0x2006a780`, set-up `0x2006d8d8`), with the module powered (P2_0) and held in reset (P2_4); the traffic itself has not been seen | none (0 literals) |
| RSPI3 | — | — | **IF DSP/FPGA command link**: 32-bit class-tagged words by PIO; P7_6 "reply waiting" | **scope ingest and range writes** to the FPGA side (set-up `0x200a862c`, range write `0x200a8944`), and the updater's path to IC9651 (`0x2003bca8`) (**confirmed (static)**, [../../ic7610/firmware-implementation.md](../../ic7610/firmware-implementation.md#rspi3-range-writes); once inferred from literals alone) |
| RSPI4 | — | — | **FPGA/IF-DSP config flash** IC553 IS25LP016D, read by the CPU while the FPGA takes the bits off the same wires (DMA ch1) | referenced (1 literal); role unknown |

The IC-705 FPGA load deserves a note. It is Altera passive-serial configuration done by
eavesdropping. The CPU drives nCONFIG (P2_2) and watches nSTATUS (P2_3) and CONF_DONE (P2_7).
It then issues a plain READ (`0x03`) to the config flash over RSPI4 and lets the FPGA's DATA0
and DCLK take the bitstream off the same wires. After the FPGA is up, P7_5 releases the IF DSP
for a slave boot of `0x40000` bytes, paced by P7_6 (IRQ 521), with P7_7 as the boot flag.

**SPIBSC0 (IC-9700 boot flash) in XIP, and the updater's manual-mode sequence.** E1.50 firmware
leaves SPIBSC0 in external-address (XIP) read mode with `DRCR = 0x010F0301` (RBE and SSLE set).
To write the boot flash the updater drops into SPI manual mode: it sets `DRCR` with SSLN and RCF,
then `DRCR = 0`, `DREAR = 1`, `CMNCR = 0x81FFF320`, and sends the command and the data as separate
transfers with SSLKP asserted between them. Because SSLE is set in XIP, `CMNSR.SSLF` stays set
after an XIP burst: on a real IC-9700 (E1.50), 2 Dec 2026 (OpenHamShack), `CMNSR` read `0x2`
(SSLF set) at manual-mode entry (**confirmed (radio)**). The rest is read from E1.50 firmware
(**confirmed (static)**).

## External bus (CS1–CS3)

| Window | IC-7300 | IC-9700 | IC-705 | IC-7610 |
|---|---|---|---|---|
| CS1 `0x04000000` | unused | **Cyclone V FPGA** IC7601 register window (read side), 8 KB: `+0x000`–`+0x3FF` ARM scratch RAM (read back by the one-shot bulk DMA); `+0x400`–`+0x7FF` mailbox X, system soft CPU param/status RAM (identity "Icom" `+0x7ec`, version `+0x7f0`, mode/TX `+0x738`; readback `+0x720` MAIN frequency in Hz, `+0x74c` FM noise-squelch input (`0x3f` in SSB), both read on a real IC-9700 (E1.50), 3 Dec 2026 (OpenHamShack)); `+0x800`–`+0xFFF` mailbox R2, DSP soft CPU scope interface (scope units `+0x800`/`+0xc00`); `+0x1000`–`+0x1FFF` unassigned | unknown | 16-bit mailbox (via IC5001, inferred); once read as the link to the display CPU, but its receive loop never runs; use unknown |
| CS2 `0x08000000` | unused | **MachXO CPLD** IC301 register file: `+0x0` bands in use (bits 0–2), DV DSP sleep (bit 3, DSP_PD) and reset release (bit 5); FPGA configuration handshake (`+0x2` nCONFIG, `+0x8` nSTATUS/CONF_DONE and a CPLD-made final-ready bit (not the FPGA's INIT_DONE pin, which is unconnected), `+0xc` data phase), DV-DSP request `+0xa` bit 1, port-10 bus chip select `+0xe` | unknown | **dual-port RAM shared with the display CPU** IC6001 (most likely inside IC5001, inferred): boot handshake at `+0x48`, the display CPU's readiness at `+0x54`, screen fields and scope data; the updater's page writes and the debug-console font widths at `0x08001bc0` fall inside it |
| CS3 `0x0c000000` | none | IC102 SDRAM, 8 MiB (graphics pack) | none known | SDRAM (IC5101/IC5151): the 30-second audio recorder, written by DMA ch6; also the display CPU's working memory |

The IC-9700 reads its FPGA through CS1, and writes the mailbox-X parameter words there too, but
it **writes** the FPGA fabric's registers and the other serial-bus chips by a different route:
DMA channel 10 plays a waveform into GPIO port 10 (PSR10), bit-banging a serial bus. The
writes are queued at `0x204b72c0`. **They are paced by MTU2 ch2 compare-A** (resolved
11 Dec 2026): DMARS5 gives channel 10 the request value `0x004b`, which Renesas's Table 9.4
decodes as TGIA_2; channel 2 clears on TGRA with TGRA_2 = 12 (13 P0φ counts, about 406 ns), and
stock sets TSTR bit 2 before each burst and clears it after (**confirmed (static)**, observed by
traced execution of E1.50, 11 Dec 2026). Each word on the bus is `2 × data-bits + 3` beats — three
latch beats plus two per data bit — so a select-2 8-bit word is 19 beats, a select-4 12-bit word
27 and a select-1 16-bit word 35; the DMA transfer count `N0TB` is four times the beat count, and
the encoder `0x20102468` shifts each word out MSB-first (**confirmed (static)**). The earlier reading of ch0 compare-F is withdrawn; ch0's
TGRF is written once with its interrupt enables at 0 (see "Disagreements").

On a mode-class change, stock firmware alters only the **select-1 bits 7:6** of the port-10 word
(bit 6 set for AM, bit 7 for every class except SSB and AM). That decode is from E1.50 firmware
(**confirmed (static)**) and was seen on a real IC-9700 (E1.50), 3 Dec 2026 (OpenHamShack)
(**confirmed (radio)**); the service manual reads those same two bits as driving the **ALC control
nets**, which is physically consistent with the firmware setting them per mode (the value→mode
decode is OpenHamShack's, the ALC-net role is the SM's). The same word also carries **select-1
bit 5 = the ACC squelch output**, and in **select-2 bits 2–7 the VHF/UHF preamp, the external-preamp
supply and the ATT**; the rest of the word is RF routing, front-end and TX control. **Refined
12 Dec 2026:** traced execution of E1.50 shows stock recomputing the whole select-1 word on a mode
change, so bit 5 is re-evaluated in the same write and may change with bits 7:6 (it follows the
squelch state, not the mode); FM `0x228c` → USB `0x222c` changes bits 7 and 5 (**confirmed
(static)**). The 3 Dec radio reading of bits 7:6 is kept; the per-mode words are on
[../../ic9700/signal-chain.md](../../ic9700/signal-chain.md).

The level channels on the bus are the outputs of the 12-channel D/A IC2851 (R2A20169SA). From the
service manual's net list they are **0–5 PA bias** (FIDV/DIDV per band), **6 RF power / APC**,
**7 drive**, **8 ID-APC reference**, **9 fan**, **10–11 reference adjust** (**confirmed (manual)**);
the earlier emulator reading of "channel 6 = RF POWER/APC" matches.

The structural FPGA trace (OpenHamShack project, 30 Nov 2026)
shows the FPGA decoding only an 8 KB window on CS1 (from A10–A12) and taking writes on WE1 only.
Earlier editions read that as "the CPU cannot write registers over CS1"; **corrected 11 Dec
2026**: the CPU does store to the mailbox-X parameter words there (traced execution of E1.50,
**confirmed (static)**), and only the fabric's control registers go over port 10. In the trace,
**RZ_WE0 (ball B20) has no logic behind it**, and
RZ_D0–D15 are bidirectional behind one shared output enable. Each read is a per-bit mux over two
mailboxes (a 512×16 and a 1024×16 dual-port RAM) and readback registers, with no read-side FIFO;
FC_DREQ (ball G12) reaches the CPU's P1_8/DREQ0 but is a software-set output bit, not a hardware
FIFO flag. A later inverter-aware netlist decode (OpenHamShack project, 30 Nov 2026 (inverter-aware netlist decode)) places the window's
quarters, superseding the earlier "mailbox X at offset 0" reading: `+0x400`–`+0x7FF` is the 512×16
mailbox X (the system soft CPU's parameter/status RAM), `+0x800`–`+0xFFF` the 1024×16 mailbox R2
(the DSP soft CPU's scope interface), `+0x000`–`+0x3FF` **ARM scratch RAM** (resolved — read back by
the one-shot bulk DMA, the ARM's `+8`/`+4` writes there scratch markers not Nios commands/acks;
OpenHamShack project, 30 Nov 2026) and `+0x1000`–`+0x1FFF` unassigned.
The window's contents and the CPU's one bulk-DMA path to
the FPGA are in [../../ic9700/firmware.md](../../ic9700/firmware.md).

## I²C (RIIC)

RIIC*n* at `0xfcfee000 + 0x400·n`. Pins: RIIC0 is P1_0/P1_1, RIIC1 P1_2/P1_3, RIIC2 P1_4/P1_5.

| Channel | IC-7300 | IC-9700 | IC-705 | IC-7610 |
|---|---|---|---|---|
| RIIC0 | no driver found | **EEPROMs** IC191/IC192 GT24C1024 at `0x50`–`0x53` | **EEPROMs** IC705/IC706 GT24C1024 at `0x50`–`0x53` | **settings EEPROM** at `0x50` (IC4211 GT24C128B per the parts list) |
| RIIC1 | **RTC** IC381 RX-8803LC at `0x32` (RTC_SCL/RTC_SDA, IRQ on P1_1) | **RTC** IC251 RX-8803LC at `0x32`; 1 Hz /INT on IRQ4, set falling-edge in ICR1 but never enabled in the GIC: the firmware polls it, clearing IRQRR about once a second (traced execution of E1.50, 11 Dec 2026) | **RTC** IC751 RX8130CE `0x32`; **charger** BQ25703A `0x6b`; **USB charger detect** MAX14656 `0x35` | **RTC** IC4521 RX-8803LC on `RTC_SCL`/`RTC_SDA`, P1_2 (B18) / P1_3 (A18), RIIC1's pins, with `RTC_IRQ` on P1_4 (B17) (**confirmed (manual)**, sheet 10-8); RIIC1 as the controller **inferred**; [../../ic7610/hardware-reference.md](../../ic7610/hardware-reference.md#eeprom-ic4211-and-rtc-ic4521) |
| RIIC2 | **EEPROM** IC351 GT24C128B at `0x50` (ECK/EDT) | — | — | — |

On the IC-9700 and IC-705 the EEPROM driver also **bit-bangs RIIC0's own pins** (SCL P1_0,
SDA P1_1) for its synchronous reads, with the RIIC peripheral used for writes. An emulator that
models only the RIIC block reads a blank EEPROM. On the IC-705 the visible symptom is an
S-meter stuck at S9.

## Audio (SSIF) and DMA

SSIF*n* at `0xe820b000 + 0x800·n`. All the radios use I²S frames clocked by the far end.

| | IC-7300 | IC-9700 | IC-705 | IC-7610 |
|---|---|---|---|---|
| SSIF channels | SSIF0, SSIF1 (96 kHz) | SSIF0, 1, 3, 4, 5 (96 kHz, FPGA as master) | SSIF0, 3, 5 (48 kHz; 3 and 5 share SSIF0's clocks) | SSIF1 receive and **SSIF3** transmit used by the audio recorder; others unknown. The transmit/playback endpoint is `0xe820c818`, which by the `0xe820b000 + 0x800·n` formula above is SSIF3 (SSIF2 at `0xe820c000` is unused). The physical codec on the far end is inferred |
| What they carry | DX_REC L/R, DX_FMT L/R in; DR_AF out (DSP audio) | SSIF1 RX: MAIN (slot 0) and SUB (slot 1) AF; SSIF0 TX slot 0: modulation. All five are slaves with 32-bit system words and **24-bit data**; SSIF0 and SSIF3 transmit and receive, SSIF1, 4 and 5 receive only (**confirmed (static)**, traced execution of E1.50, 11 Dec 2026) | SSIF0 L: receive audio (DCX_REC); SSIF3 L: RTTY/decoder audio (DCX_FMT); SSIF3 R: spectrum data; SSIF5: LAN audio (DCX_LAN) | unknown |
| Word-select pin the firmware waits on | P2_9 and P3_5 | P2_9 (SSIWS0) | P2_9 (SSIWS0) | unknown |

DMA channels known to be in use (DMAC at `0xe8200000`; DMAINT*n* is GIC 41 + *n*):

| Ch | IC-7300 | IC-9700 | IC-705 | IC-7610 |
|---|---|---|---|---|
| 0 | the port-2 serial bus: band/PA latches (74AHC595) and IC121, the transmit control-voltage DAC | the one-shot bulk read CS1 → RAM `0x204671e0`, 40,000 bytes, CHCFG `0x00574220` (as on the radio) | | display CPU: the latch-bus waveform RAM `0x20261ea0` → PSR10 (`0xfcfe3128`, `MDAT`/`MCK`); its end is GIC 41, once read as a mailbox doorbell |
| 1 | RSPI2 sweep | scope reads from the FPGA (475 points from `+0x40`; the transfer is programmed as 476 bytes) | RSPI4 FPGA load (`0x7fff8` bytes) | |
| 2 | RSPI2 sweep | **never touched by stock** in any traced scenario (boot, mode, band, dual watch): the one free channel | | |
| 3–5, 8, 9, 11, 12 | | SSIF audio | ch5: RSPI0 RX | the audio recorder's seven serial SSIF streams (geometry below) |
| 6 | | the bulk block RAM → SDRAM `0x0c2d99c0`, 40,000 bytes | | audio-recorder buffer `0x202ccc80` → CS3 (mem-to-mem) |
| 7 | SDHI0 | | SDHI0 | |
| 10 | | port-10 waveform into PSR10: FPGA register writes, paced by MTU2 ch2 compare-A | relay shift-register stream to PSR6 (with MTU2 ch2) | |
| 13 | | RSPI0 RX (DV DSP) | RSPI0 TX | |
| 14 | | RSPI0 TX (DV DSP) | | |
| 15 | | SCIF3 TX (sub CPU) | SCIF3 TX | |

Blank cells are unknown, not unused. The IC-9700 cells for channels 0, 1, 6, 10, 13, 14 and 15
are **confirmed (static)**, observed by traced execution of E1.50 (11 Dec 2026); the request
values decode with Renesas's Table 9.4 (DMARS7: SPTI0 for ch14, TXI3 for ch15; DMARS6: SPRI0
for ch13). The IC-9700's ch2 cell is **confirmed (static)** the same way (12 Dec 2026).

Several of the RZ/A1H's image engines never appear in a DMARS request table at all, because they
are their own bus masters and never use the shared DMAC: both VDC5 channels, the OpenVG engine,
the IMR-LS2 and IMR-LSD image renderers, the JPEG codec (JCU), the capture engine (CEU), the
digital video decoder (DVDEC), the DRC and the display output comparison unit (DISCOM). VDC5
channel 0 shares its clock gate, MSTP91, with the LVDS PLL, and DVDEC has no GIC interrupt ID at
all (Renesas RZ/A1H hardware manual R01UH0403EJ0700 Rev. 7.00, Table 9.4 and chapter 55;
**confirmed (manual)**). Stock IC-9700 firmware never touches VDC5 channel 1 (**confirmed
(static)**, traced execution of E1.50, 12 Dec 2026). The display engines' use is on
[display.md](display.md).

On a real IC-9700 (E1.50), 2 Dec 2026 (OpenHamShack), the seven IC-9700 DMAC channels above were
watched at the main loop and all carry **SSIF audio only** — ch3 SSIF0 RX, ch4 SSIF0 TX (DR_MOD),
ch5 SSIF1 RX, ch8 SSIF3 RX, ch9 SSIF3 TX, ch11 SSIF4, ch12 SSIF5 RX — with **no Ethernet or SDHI
channel** among them. All seven **run continuously** at the main loop: the DMAC clears each
channel's `CHCFG.REN` at every half-buffer end, so each audio half is re-armed as it completes.
The frame-word usage was read too — **SSIF1 and SSIF3 take the odd words only, SSIF5 the even
words only, and SSIF3's frame rate is 96 kHz**. The channel assignments were already known from
the firmware; the continuous running, the per-half re-arm, the word usage and the CLREN stop are
the radio-observed facts (**confirmed (radio)**).

At **hand-over** (earlier, before the main loop settles) **eight** channels run: the seven
continuous SSIF audio channels plus **ch0, the one-shot bulk DMA to `0x204671e0`** (probed at
hand-over with `CHSTAT 0x00000001` and `CHCFG 0x00574220`; its request source is unknown, DMARS
not read). That ch0 is the block-mode bulk-DMA transaction already documented — one block per
power-on, `0x204671e0`–`0x20470e20`, copied on to SDRAM by ch6 — which has completed by about 20 s
into the main loop, so the main-loop sample above saw only the seven continuous channels. **All
eight stop cleanly at a CLREN.** See [../../ic9700/firmware.md](../../ic9700/firmware.md), "The CS1
window structure and the FPGA bulk-DMA path" (**confirmed (radio)**).

On the IC-7300 (**confirmed (emulator)**, a live register dump of stock 1.42), the three audio
channels run double-buffered with continuation re-armed each half: **ch3** `DX_REC` copies the
SSIF0 RX FIFO (`0xE820B01C`) into `0x203faf40` and `0x203fb180`, `0x240` bytes each (72 stereo
frames at 96 kHz, 750 µs), `CHCFG 0x20122263`; **ch4** `DR_AF` sends `0x203fb3c0`/`0x203fb600`
into SSIF0 TDR (`0xE820B018`), `CHCFG 0x2022226c`; **ch5** `DX_FMT` takes SSIF1 RX into
`0x203fb840`/`0x203fba80`, `CHCFG 0x20122265`. **Ch0** (the port-2 bus above) moves `0x20415340`
into `0xFCFE3108` (PSR2), `0x4c` bytes, `CHCFG 0x00222160` — the BPF/latch path; **ch7** is SDHI0
(`0xE804E000`) into `0x20428a00`. The link set-up is SSIF0 `CR 0x3c2b0033`/`FCR 0xcc` and SSIF1
`CR 0x0c2b0031`/`FCR 0xc4`. DMARS reads 0 in the emulator (not modelled), so the request sources
are not a fact here. The DSP plays the speaker audio itself; `0x42` alone sets AF.

**Detecting DMA completion: use TC, not END** (**confirmed (radio)**, IC-9700, 16 Dec 2026). A
transfer's completion shows in CHSTAT.TC (bit 6). CHSTAT.END is set only when the channel's DEM bit
is 0, so a driver that polls END on a channel with the end interrupt masked waits for ever. An
OpenHamShack driver for the DV DSP link hit exactly this.

The IC-7610's audio recorder uses seven of those channels as serial streams, each with two
`0x240`-byte halves (N1 = N0 + `0x240`): ch3 RX `0xe820b01c`/`0x202c9180`, ch4 TX
`0xe820b018`/`0x202c9600`, ch5 RX `0xe820b81c`/`0x202c9a80`, ch8 RX `0xe820c81c`/`0x202c9f00`,
ch9 TX `0xe820c818`/`0x202ca380`, ch11 RX `0xe820d01c`/`0x202ca800`, ch12 RX
`0xe820d81c`/`0x202cac80` (each RAM base is the previous plus `0x240`). Each RX half holds 36
groups of four words — word 0 MAIN, word 1 SUB, each a 16-bit PCM sample in the word's top half;
REN grants a single continuation and clears at each half-switch, so if nothing re-arms it within a
half the channel's EN clears and the stream stops rather than overrunning (**confirmed
(emulator)**, 27 Dec 2026). The ch5 stream feeds an
eight-entry recorder queue at `0x202cb736`, `0x90`-byte entries (seven usable), with head and
tail indices at `0x202cbbb6`/`0x202cbbb7`; enqueue does not wait for space. The channel-mem-to-CS3
copy on ch6 (above) is the 30-second store these streams fill. The per-stream USB/LAN/knob roles
are not established from the DMA geometry alone.

## Timers

| Timer | IC-7300 | IC-9700 | IC-705 | IC-7610 |
|---|---|---|---|---|
| OSTM0 | **OS tick**, 1 ms (CMP 32000, GIC 134) | **OS tick**, 1 ms, interval mode (CMP 32000, GIC 134) | unknown | unknown |
| OSTM1 | polled for delays | free-running (CTL `0x02`), polled for delays | unknown | unknown |
| MTU2 ch0 | | TGRF written once, interrupts off; no longer read as the port-10 pacer (see "Disagreements") | TGFB handshake timeout | |
| MTU2 ch1 | TGI1A RTTY bit sampler | | **MAIN DIAL** in phase-counting mode | |
| MTU2 ch2 | | **paces the port-10 DMA** (ch10): compare A every 13 P0φ counts, started and stopped around each burst | paces the relay DMA stream | |
| MTU2 ch3 | TGI3A fast tick (GIC 154) | **system tick**, 250 µs (TGRA_3 += 8000) | | |
| MTU2 ch4 | TGI4A–D in use (TGI4D is the RSPI2 wait's completion) | SCIF3 timeouts | **RTOS tick** (TGI4A, TGRA_4 = 8000) | **RF-FPGA reply reads**: TGI4C (GIC 161, `0x2009f1d4`) collects at count + `0x200`, TGI4A (GIC 159, `0x2009f708`) is the long timeout (**confirmed (static)**, `0x2009db94`); TGI4D (GIC 162) is the scope read's completion (below) |
| WDT | the restart primitive (post-update reset) | post-update reset | post-update restart, and switch-off with a wake source asserted (WRCSR `0x5a5f`) | unknown |

## Storage, network, USB

| | IC-7300 | IC-9700 | IC-705 | IC-7610 |
|---|---|---|---|---|
| SD card | SDHI0 (`0xe804e000`), DMA ch7; P4_8–P4_15 (SD_CD, SD_WP, D1, D0, CLK, CMD, D3, D2); MMCIF unused | SDHI0; card detect from status bits | SDHI0; P11_3 `SDPWS` (slot power), P11_4 `SD_CD` (card detect, low = card in), P11_5 no net (a 100 kΩ pull-down holds the `SD_WP` function low — the pull-down confirmed (manual), the SD_WP role inferred) (SM pages 45/175; the earlier P11_4 `SDPWS` / P11_5 `SD_CD` was off by one, [../../ic705/hardware.md](../../ic705/hardware.md)) | SDHI0 on P11_4–P11_11, via cable W308, the card's supply switched by `SDPWS` (P5_5) (**confirmed (manual)**, sheets 10-8, 10-10; [../../ic7610/hardware-reference.md](../../ic7610/hardware-reference.md)) |
| Ethernet | none (ETHER left in the emulator's unimplemented catch-all) | ETHER (`0xe8203000`–`0xe82049fc`, ETHERI GIC 359) + IC1901 LAN8710AI at MDIO address 0 (the PHY confirmed as a LAN8710A on a real IC-9700 (E1.50), 2 Dec 2026 (OpenHamShack)); MDIO bit-banged through PIR, BMSR polled every 20 ms (no PHY interrupt); reset LAN_RSTL on P9_0; 16 transmit and 50 receive descriptors at `0x2080c000` (E1.50). Modelled and running in icom-emu since 23 Nov 2026 | none (WLAN instead; ETHER not created) | ETHER + IC7401 LAN8710AI-EZK; 16 transmit and 16 receive descriptors, stride 16, rings at `0x209ff000` (TX) and `0x209ff100` (RX), built by the initializer `0x200f4e80`; TX buffers from `0x20747e40`, RX buffers from `0x2074e240`, buffer stride `0x640`. These are the IC-7610's own figures and are **not** the IC-9700's (which has 50 RX descriptors at `0x2080c000`) |
| On-chip USB | not used: the CPU's VBUS, DP and DM pins are tied to ground (service manual, PDF page 64) | unknown | **USB0** function (`0xE8010000`, USBI0 = GIC 73, FIFOs by programmed I/O), through hub IC1221 TUSB2046: the PC's two virtual COM ports (below). The USB stack waits on USB0's own VBUS status; P3_9, the board's VBUS detect, serves power management only | USB0 and USB1: the front-panel host pairs `USB1_HP/HM` and `USB2_HP/HM` on cable W51 to DP0/DM0 and DP1/DM1, `VBUS0`/`VBUS1`, VBUS from IC4171 (**confirmed (manual)**, sheets 9-1, 10-8); the SUB CPU's USB pins are grounded |
| PC USB path | hub + USB bridge IC641 CP2102GMR + codec PCM2901E | hub IC1601 TUSB2046, two CP2102N UART bridges (IC1551, IC1571), codec IC1531 PCM2901E | hub + codec IC1191 PCM2901E | hub IC7101 TUSB2046, two CP2102 (IC7051, IC7071), codec IC7031 PCM2901E; I/Q over USB 3 by IC9401 FT601Q from the FPGA side |

**An E-DMAC silicon quirk, observed on the IC-9700.** Writing 0 to `EDRRR` does **not** clear the
receive-request bit RR: with receive armed and no frames arriving, RR stays 1. Only the E-DMAC
software reset — `EDMR` bits 1:0 written `0x03`, which self-clears — clears `EDRRR` and `EDTRR`.
On a real IC-9700 (E1.50), 2 Dec 2026, RR read 1 before the reset and 0 after, the reset
completing in about 5 µs. This is RZ/A1H silicon behaviour, so it holds for the Ethernet
controller wherever this SoC carries one, but it was seen on the IC-9700 (**confirmed (radio)**).

The same software reset also clears the controller's MAC address registers, `MAHR` and `MALR`
(**confirmed (emulator)**, IC-7610, 25 Dec 2026, in agreement with the RZ/A1H hardware manual,
R01UH0403EJ0700). So the station address the controller sends with is whatever was
written after the last software reset, and it cannot be inherited from code that ran earlier:
anything that resets the controller, as stock does at start-up, has to write the address again
(**inferred**), and an address left in `MAHR`/`MALR` by a previous image says nothing about where
the firmware keeps it.

The USB-UART bridges explain why the PC's "COM ports" on three of the radios are ordinary SCIF
traffic on the CPU side. The bridge nets are UDTXD/UDRXD on the IC-7300, UDTXD1/2 and UDRXD1/2
on the IC-9700 and IC-7610. On the IC-9700 the CI-V bridge, USB (A), is on SCIF0 (icom-emu
`machines/ic9700/notes/bring-up.md`, gate 26); which of IC1551 and IC1571 that is, and where
USB (B) lands, are not traced. On the IC-7300 the bridge reaches SCIF1 (service manual, PDF page 65), which serves it only
when the port is unlinked; linked, the firmware closes IC691 onto [REMOTE] and turns SCIF1 off
(see "Disagreements"). The IC-7610's is not traced. The IC-705 has no bridge, and its USB driver runs the RZ/A1H's own USB function controller.

**The IC-705's USB function** (E1.40, observed through icom-emu's controller model). The firmware
presents one composite device, VID `0C26` (Icom) PID `0036`, full speed, class `EF/02/01` with
interface associations, holding two CDC-ACM functions. The image carries placeholder descriptors
(VID `0F68`) that it patches at run time. The driver maps endpoints to the controller's pipes as
follows, and moves all FIFO data by programmed I/O; it never sets a DMA request (DREQE), so the
DMAC plays no part.

| Function | Endpoint | Pipe | Pipe set-up |
|---|---|---|---|
| both | EP0 control, 64 bytes | DCP | control transfers through CFIFO; SET_ADDRESS handled by the controller |
| 0, "Serial Port A (CI-V)" | EP1 bulk OUT | PIPE1 | continuous mode, SHTNAK, two 1 KiB planes; armed one transaction at a time (PIPE1TRE/TRN) and read from D0FIFO 32 bits at a time |
| 0 | EP2 bulk IN | PIPE2 | 512-byte planes |
| 0 | EP3 interrupt IN (notifications, 16 bytes) | PIPE6 or PIPE7 | interrupt |
| 1, "Serial Port B" (RTTY decode, DV data, GPS out) | bulk OUT and IN | PIPE3, PIPE4 | |
| 1 | EP6 interrupt IN (notifications, 16 bytes) | PIPE6 or PIPE7 | interrupt |

The driver polls INTSTS0.VBSTS continuously at boot, so even a radio with no cable needs a
consistent "VBUS absent" answer. The USB audio codec (PCM2901E) is its own device on the hub and
never touches the CPU's USB controller. Where the CI-V bytes go after the FIFO is on
[../../ic705/civ.md](../../ic705/civ.md).

The bridge's modem-control lines matter as much as its data lines. Icom's note on the IC-7300's
USB port shows RTS and DTR running from the converter **into** the CPU, carrying USB SEND, USB
Keying (CW) and USB Keying (RTTY) as the Set mode assigns them, with transmit when USB SEND at
the CPU is **high**. On the IC-7300 they are traced: RTS arrives on P6_4 (`USSENI`) and DTR on
P6_5 (`USKI`), each through an inverting digital transistor (Q645, Q644) with a 47 kΩ pull-down
at the CPU side, so the CP2102's active-low outputs arrive active high (service manual, PDF
page 65). Both are plain GPIO inputs (a booted 1.42 has PM6 = `0x3535`, PMC6 = `0x3603`, PIBC6 =
`0x2d35`), read without inversion and polled from the meter scan (**confirmed**, IC-7300 session
test results, 22 Nov 2026, claim 13). An emulator that wants DTR/RTS keying must drive those two
pins from the virtual port's modem lines. On the other radios the pins have not been traced (see
[../civ/overview.md](../civ/overview.md)).

Icom's own USB vendor ID is `0x0C26`: the Linux `ftdi_sio` driver lists it (`ICOM_VID`) for
FTDI-based Icom products. The radios' CP2102 bridges are Silicon Labs parts and may present
Silicon Labs' ID rather than Icom's; which IDs each radio's bridges and the IC-7610's FT601Q
enumerate with has not been recorded here. The IC-705's on-chip function uses Icom's own,
`0C26:0036` (above).

## GPIO pins the firmware depends on

Only pins with a traced or schematic-confirmed role are listed. Emulators need the idle levels;
a pin left floating low has stopped boots on every radio.

| Function | IC-7300 | IC-9700 | IC-705 | IC-7610 |
|---|---|---|---|---|
| POWER key | P1_7 PWRK (IRQ7) | P1_5 POWER (IRQ5, active low, needs P4_11 high, ≥90 ms) | P8_7 PWRK (active low) | P1_6 PWRK (ball A17; IRQ6) |
| Power hold / supply good | P1_6 PDV (supply detector IC361) | none for the CPU: its regulators are always enabled on DC, so "off" is software standby. P2_2 PWRS switches the radio's rails, UPWS and SDPWS the USB and SD supplies | none: the CPU's regulators are always enabled. P10_3 PWRDS is the POWER LED (Q81) | P1_6 / IRQ6 natural power-on (emulator) |
| Wake sources, sub-CPU reset | | | P7_8 DCIN, P3_9 VBUS, P5_9 (see "Disagreements"), each active low and idle high; P10_7 SCRES pulsed before a watchdog restart | |
| Boot-time "ready" gates | P8_9 HSK1 | P0_5 CPLD_INT | P1_7 SCEN high (gates radio power-up); P1_6 TCON high | P2_0 FPGA/companion ready; P0_4 |
| PTT, key | P2_13 `SKYS` and P2_12 `DSHK`, the [KEY] jack's two contacts, 47 kΩ pull-ups, active low (with a paddle the keyer takes them as dot and dash); P6_4 RTS, P6_5 DTR from the CP2102 (inputs, active high) | | P5_5 MICPTT (active high); P5_6 BTPTT. The [KEY] jack's CW dot/dash are **not** on a digital pin but on the ADC (AN4 tip, AN5 ring; decoded `0x2008de40`). P4_13 EKEY serves the [TUNER] jack, not [KEY] — see the Tuner row | |
| Encoders | (via the front MCU) | (via the front MCU) | P8_0/1 PBT, P8_8/9 AF/RF-SQL, P8_10/11 MULTI, idle high; MAIN DIAL on MTU2 ch1 | (via the display side) |
| Touch | (via the front MCU) | (via the front MCU) | P3_4/5/6 DCLK/DIN/DOUT, P3_10 CS, P3_11 BUSY, P3_12 PENIRQ (bit-banged) | (display side) |
| DSP / FPGA control | P2_6 DRESD (DSP reset) | | P2_2 nCONFIG, P2_3 nSTATUS, P2_7 CONF_DONE; P7_5–P7_7 IF-DSP boot | |
| RTTY data | P8_7 RTD | | P0_5 RTD (via R219) | |
| Tuner | P7_1/P7_2/P7_5/P7_6 TSTB1–4 (driver strobes), P7_3 TCLK and P7_4 TDAT (SCIF7), P7_7 TOE (drivers' output enable, high = off); P7_8 PHASEI, P7_9 IMPI (detector comparators); P6_2/P6_3 EKEY/ESTA; P0_4 TCON, the [TUNER] jack's START inverted: **idle high**, low = an AH-4 connected, which disables the internal tuner | | P1_6 TCON and P4_13 EKEY, both the [TUNER] jack (the AH-705): the jack's "Start" and "Key" reach the CPU through IC161 (SN74LVC3G04 inverters) as TCON and EKEY; `0x2010b3dc` runs the external-tuner keying sequence from them (confirmed; the earlier "P1_6 TCON inferred, EKEY = key jack" reading is corrected) | on the display CPU's sheet |
| RTC 1 Hz | P1_1 RTC_IRQ | IRQ4 | P8_2 (IRQ0, falling edge) | |
| CI-V bus busy | P7_11 CBSY (IRQ3, [REMOTE]); P7_12 UDBSY (IRQ4, USB, the same net as RxD1 on P6_13); a reply waits while the input reads low | P3_0 CBSY with IRQ2 ([REMOTE]); P4_8 UDBSY with IRQ0 (USB (A)); a reply waits while the input reads low | | |
| Ethernet PHY reset | | P9_0 LAN_RSTL (IC1901's nRST; pulsed low about 100 µs at 0.23 s; the PHY is deaf while it is low) | | |
| Wake cause | | in standby ICR1 = 0 (all eight IRQs level-sensitive) and the CI-V receivers are off; a CI-V byte's IRQ (IRQ2 or IRQ0) wakes the CPU | DSFR `0xfcff1808` (`0x8400` = PWRK wake + IOKEEP) | |

## Disagreements and open points

- **SCIF0 is not the same port on every radio.** On the IC-7300 it is the [REMOTE] bus; on the
  IC-9700 it is USB (A), and [REMOTE] is SCIF2. Earlier versions of this page left the IC-9700's
  SCIF0, SCIF1, SCIF2 and SCIF5 as unknown. SCIF1 and SCIF5 are still assigned only by
  elimination, and how [DATA] CI-V reaches the dispatcher is open. The drivers appear to measure
  the controller's speed by timing edges on the busy IRQ with MTU2 (**inferred**, gate 26). An
  emulator must keep both busy inputs high and pulse them, with their IRQs, for each byte it
  delivers: read as 0 they leave the radio building replies it never sends.

- **IC-9700 USB codec reference.** An earlier version of this page gave the codec as IC1532;
  the parts list and block diagram put the PCM2901E at IC1531, and IC1532 is a single OR gate.
- **IC-9700 sub CPU and DV DSP names.** Reversed in the early notes and model file names; see
  the table at the top. `notes/ic9700-hardware.md` should link IC311 to SCIF3 and IC502 to RSPI0.
- **IC-705 SCIF2 is the GPS, not Bluetooth.** The emulator first modelled it as Bluetooth
  (`btmodule.c`, now `gnss.c` since icom-emu `de217ba`). The command set is Sony's GNSS one, and
  NMEA fed on SCIF2 (P4_14/P4_15, TxD2/RxD2 on the CPU sheet) gives a position fix.
- **IC-705 Bluetooth UART (resolved).** Earlier versions of this page gave it as unknown. The
  service manual's CPU sheet (MAIN 6/8, PDF page 45) runs BT_TXD through R864 to P7_1 and
  BT_RXD to P7_2, which are TxD4 and RxD4 in the RZ/A1H's pin table, and the main image refers
  to SCIF4. The module, IC1131, is a Hosiden HRM1016 (PDF page 47), a Bluetooth module built on
  a CSR8670 according to Hosiden's FCC filing. Icom's 1.40 notes say its firmware is 1.12 or
  2.01 depending on shipping date, so the module itself may have changed in production. The
  firmware and the emulator agree (IC-705 session test results, 22 Nov 2026, claim 1): E1.40
  selects function 4 (TxD4/RxD4) on P7_1/P7_2 and sets SCIF4 to BRR 25, i.e. 76,923 baud 8N1 at P1φ 64 MHz (earlier editions said 38400), without flow control.
  At boot it pulls BTRST low, raises BTPWS, releases BTRST, and two seconds later sends its first
  frame. The frames are `FE F1 <cmd> [data] FD`, a vendor protocol in CI-V framing, not HCI or
  BCSP; one carries the default device name. With nothing answering, the host powers the module
  down again about 3.5 s after its first frame, and the radio boots normally either way. So the Bluetooth stack
  runs in the module; the host only controls it. On receive, frames to `F1` go to the module
  control handlers, frames to `EE` are re-sent on another port, and every other address joins
  the shared CI-V input queue (static, `0x20015a1c`). The service manual's BT_DEMP is P5_8, not
  P5_7 as a first reading of the PDF's text layer gave; P5_7 is CPU_DEMP.
- **IC-705 PWRDS is the POWER LED, not a power hold (superseded reading).** The IC-705 session
  handover of 22 Nov 2026 read P10_3 PWRDS as the line that holds the supply on, and earlier
  versions of this page listed it so. The service manual's block diagram (PDF page 167) draws
  PWRDS into Q81, "POWER LED", beside STBYDS (Q82, standby LED) and BATTDS (Q111, charge LED),
  and MAIN 1/8 (PDF page 40) ties the enables of the CPU's regulators (IC1 TPS62110, IC2 and
  IC3 ADP2370) to their inputs. Nothing on the board cuts the CPU's power; switching off is
  deep standby, and the watchdog reset only restarts (icom-emu commit `9865d8e`).
- **IC-705 P5_9: BTDET or USB_INT.** The emulator notes (icom-emu commit `9865d8e`) name the
  third wake source the switch-off sequence checks "USB_INT (P5_9)". On the CPU sheet (MAIN 6/8,
  PDF page 45, rendered) P5_9 is BTDET and USB_INT is P5_10. The pin the firmware reads is
  P5_9 either way. The emulator has since adopted the schematic's name (icom-emu commit
  `69a76c2`, labels and comments only); why the firmware treats Bluetooth-detect as a wake
  source is open.
- **IC-705 P4_13 EKEY: the mic PTT, the [KEY] jack, or the tuner (resolved 24 Nov 2026).** This
  pin was first read as the mic PTT, then (22 Nov 2026) corrected to EKEY — the mic PTT is P5_5.
  A further correction now places EKEY, with P1_6 TCON, on the **[TUNER] jack** (the AH-705), not
  the [KEY] jack: the service manual's jack table names the [TUNER] pins "Start"/"Key", on the
  MAIN unit they pass through IC161 (SN74LVC3G04 inverters) to TCON/EKEY, and `0x2010b3dc` runs
  an external-tuner keying sequence from them. The [KEY] jack's CW dot and dash reach the CPU as
  analogue inputs AN4/AN5 (decoded `0x2008de40`), with the mic key ladder on AN6 (`0x2008dc10`).
  An independent static analysis, 24 Nov 2026 (icom-emu),
  adjudicated against the IC-705 service manual by the 705 Emulator session.
- **IC-7300 SCIF1 (resolved, 23 Nov 2026).** Its pins are traced to the CP2102 bridge IC641 by
  code (`scif1_svc_driver_init`), by Brian's check of the PCB (P6_13 and P7_12 are one net into
  IC641 pin 26), and on the schematic (MAIN-3, PDF page 65: IC641's TXD, pin 26, to
  `UDRXD/UDBSY`, and its RXD, pin 25, from `UDTXD`). The schematic also shows the "Link"
  hardware: IC691, under `UCLKS` (P6_11), joins the same two lines to the [REMOTE] jack.
  jeskko's notes called SCIF1 the service/calibration link, and this page once called it that
  and "probably" the unlinked USB CI-V port. Both hold. The routine `0x20011bb8` reads "CI-V
  USB Port" (config `+0x5d`, `1A 05 0074`): Unlink drives `UCLKS` low and enables SCIF1's
  interrupts (`0xe1`–`0xe3`) and transmitter and receiver; Link drives `UCLKS` high, closing
  IC691, and turns SCIF1 off, so a linked port is served by SCIF0 as one more station on the
  [REMOTE] bus. The factory service mode (`svc_mode_idle_loop`) also uses SCIF1, which is where
  the old name came from (icom-emu `notes/kernel-rtos.md:609-634`, commit `128e004`;
  **confirmed (static, 1.42)**, **confirmed (emulator)**; zarthur's
  `research/civ-diagnostic-transport.md`, commit `2a29126`, traced the settings to SCIF1
  first). The emulator now models SCIF1's far end as the CP2102, with UDBSY pulled up and
  pulsed on IRQ4 for each byte.
- **What the IC-7610's SCI talks to.** The 7610 session's notes call the SCI at `0xe800b800`
  the link to the display ("sub") CPU IC6001, and earlier versions of this page followed them.
  [../links/front-panel.md](../links/front-panel.md) reads it as the display unit's RX MCU IC101:
  the service manual runs LTXD/LRXD/FRES from the main CPU sheet to IC101's FLTXD/FLRXD, IC6001's
  sheet carries no such lines, and the frames are the family front-panel protocol with the
  IC-9700's sign-on bytes. This page follows front-panel.md, but the reading is **inferred**: it needs the pin function of LTXD/LRXD on
  IC4001, or a capture on the panel connector, to settle.
- **IC-7610 SCIF3 and CS1.** Earlier versions of this page gave SCIF3 as "role unknown" and
  put the display CPU's link on the CS1 mailbox; the 7610 session's handover of 23 Nov 2026 then
  made SCIF3 the operate feed and found that the CS1 receive loop never runs. **Corrected 8 Dec
  2026:** SCIF3 is the [REMOTE] jack's CI-V port (firmware study of Main 1.45,
  [../../ic7610/civ.md](../../ic7610/civ.md)); there is no operate feed. What CS1 is for is
  open.
- **IC-7610: IC6001 as the SCIF3 peer (superseded 24 Nov 2026, Advance 60).** Earlier versions of
  this page inferred that the SCIF3 peer is the display CPU IC6001, from Icom's "Sub CPU" name.
  The display CPU's link to the main CPU is the dual-port RAM at CS2 `0x08000000`, so the
  inference has lost its support. Since 8 Dec 2026 there is no peer to identify: SCIF3 is the
  [REMOTE] port. See [../../ic7610/civ.md](../../ic7610/civ.md).
- **IC-7610 CS2 as FPGA configuration, CS3 as a frame buffer (superseded 24 Nov 2026, Advances
  54 and 60).** Earlier versions of this page called CS2 "FPGA configuration and control" with a
  config port at `0x08001bc0`, and had DMA channel 6 copying a back buffer to a CS3 frame buffer.
  CS2 carries the dual-port RAM between the two CPUs (the `+0x54` byte once read as "FPGA ready"
  is the display CPU's readiness), and the DMA path is the main CPU's 30-second audio recorder;
  the display CPU draws the screen. See [../../ic7610/firmware.md](../../ic7610/firmware.md).
- **IC-7610 `0xe800e000`.** The 7610 machine models this address, RSPI3's base, as a sub-CPU
  command FIFO (`cmd_fifo.c`, Advance 27), while this page reads RSPI3 as the scope SPI to
  IC5001. One leg of the dispute is now settled: **GIC 162 is the read-completion of MTU2
  channel 4's compare D, not a FIFO-endpoint interrupt.** The scope sender schedules the local
  compare `0xfcff022a` at `0x200a89d4`, counting `160·(len+1)`, so the interrupt that the
  command-FIFO reading treated as its endpoint is a timer completion on the scope read's own
  path (an independent static analysis, 24 Nov 2026). That weighs for the scope-SPI
  reading, and the firmware implementation page now traces RSPI3's set-up as the scope ingest
  (689-byte DMA rows) and its range writes (**confirmed (static)**,
  [../../ic7610/firmware-implementation.md](../../ic7610/firmware-implementation.md#rspi3-range-writes)).
  The emulator's `cmd_fifo` model is what still disagrees.
- **IC-7610 FPGA link (narrowed).** Earlier versions of this page said RSPI3 is inferred from
  literal counts alone and the updater's delivery of the FPGA image not traced. The firmware
  implementation page now has the runtime contract: 32-bit RF command words on SCIF1 for both
  receivers, with replies on SCIF1 for MAIN and SCIF0 for SUB (corrected 25 Dec 2026 from
  "SCIF0/SCIF1", one per receiver) and
  range writes and scope ingest on RSPI3; and the updater writes IC9651 over RSPI3 from domain 3
  (`0x2003bca8`) (**confirmed (static)**,
  [../../ic7610/firmware-implementation.md](../../ic7610/firmware-implementation.md#2-fpgadsp-interface-and-protocols)).
  The scope SPI nets (SCP*) still run from the CPU to the COMM FPGA IC5001 rather than to the
  RF-FPGA, so which device answers on the wire is inferred.
- **IC-7610 EEPROM size.** The emulator attaches a 32 KiB EEPROM; the parts list fits a
  16 KiB GT24C128B. Every offset the firmware uses (`0x3d80`, `0x3e00`, `0x3fc0`) fits in
  16 KiB.
- **IC-7300 `TCON` (P0_4) idles high (emulator corrected).** The IC-7300 emulator used to leave
  it low, which 1.42 reads as an external tuner on the [TUNER] jack, so the internal tuner could
  never be switched on. The jack's `START` reaches the pin through an inverter with a 47 kΩ
  pull-up on the CPU side (IC-7300 Service Manual, PDF page 65). Like the boot-time gates above, it
  is a pin an emulator must hold at its idle level.
- **`0xe8008800` on the IC-7300.** Listed in early notes as an FPGA-adjacent block. It is SCIF3,
  the front-panel link.
- **The SPIBSC1 comment in `hw/rza1/rz_a1h.h`** says "the IC-9700 and IC-705 keep a second
  flash there". The IC-705's second flash (IC553) is on RSPI4, not SPIBSC1.
- **IC-9700 port-10 pacing timer (open 4 Dec 2026, resolved 11 Dec 2026).** This page read the
  port-10/CPLD register writes as paced by **MTU2 ch0 compare-F (TGRF)**; an emulator reading had
  them paced by **MTU2 ch2 compare-A**. The DMARS check settles it for ch2: DMA channel 10's
  request value is `0x004b`, TGIA_2 in Renesas's Table 9.4, and traced execution of E1.50 shows
  ch2 started and stopped around every burst while ch0's interrupt enables stay 0. See "External
  bus (CS1–CS3)" above.
- **IC-9700: the CPU writing over CS1 (corrected 11 Dec 2026).** Earlier editions said the CPU
  cannot write FPGA registers over CS1, from the WE1-only structural finding. It does write the
  mailbox-X parameter words there; only the fabric's own registers go over port 10.
- **IC-9700 SCIF6 (4 Dec 2026).** SCIF6, previously unlisted/unknown, was **reported** as the
  FPGA's DD data link (FPGA → SCIF6, DD_DIN P11_2, DD_CLK P11_0; main CPU runs DD over SCIF6). The
  transmit half is now **confirmed (static)** (`0x2022dc24`, with the 11 Dec trace of the SCIF6
  set-up); the receive half stays reported.
- **IC-9700 port-10 level-channel map (resolved, 4 Dec 2026).** The service manual's Ao1–12 net
  list for IC2851 (R2A20169SA) gives the full map — 0–5 PA bias, 6 RF power/APC, 7 drive, 8 ID-APC
  reference, 9 fan, 10–11 reference adjust — confirming the earlier emulator reading of channel 6.
  The select-1 bits 7:6 reading is unaffected; the SM additionally names those bits the ALC-net
  select and gives select-1 bit 5 = ACC squelch and select-2 bits 2–7 = preamp/ext-preamp/ATT.

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| IC-7300 channel map (SCIF0/3/5, RSPI2, RIIC1/2, SSIF0/1, DMAC, SDHI0, OSTM, MTU2) | IC-7300 session handover, 22 Nov 2026, §2; icom-emu `machines/ic7300/hw/ic7300.c:267-465`; `machines/ic7300/README.md:258-282` | confirmed (code + emulator) |
| IC-7300 SCIF1 pins to CP2102 IC641; RTS/DTR through Q645/Q644; IC691 on `UCLKS` | icom-emu `notes/ic7300-signal-chain.md:462,467` (code and PCB check); IC-7300 Service Manual (S-15218XZ-C1), PDF page 65 | confirmed |
| Icom USB vendor ID `0x0C26` | Linux kernel `ftdi_sio` module aliases (`usb:v0C26p…`, eleven product IDs), Linux 6.12 | confirmed (ID); radios' enumeration not recorded |
| CP2102 RTS/DTR run into the CPU; TX when USB SEND is high (IC-7300) | Icom, *Tips for the USB port settings* (March 2016), §1, Fig. 1-6, pp. 4-5 | confirmed (direction and level) |
| IC-7300 RTS on P6_4, DTR on P6_5, GPIO inputs, polled | IC-7300 session test results, 22 Nov 2026, claim 13 | confirmed (static + emulator) |
| IC-7300 SCIF1 role: unlinked USB CI-V, off when linked; also the factory service link; `UCLKS` driven from CI-V USB Port by `0x20011bb8`; UDBSY on P7_12/IRQ4 holds replies | icom-emu `notes/kernel-rtos.md:609-634` (commit `128e004`); [../civ/civ-engine.md](../civ/civ-engine.md) | confirmed (static, 1.42); confirmed (emulator) |
| IC-7300 CI-V USB settings program SCIF1, which feeds the CI-V dispatcher | zarthur `research/civ-diagnostic-transport.md` (commit `2a29126`) | reported (zarthur), static; confirmed, previous row |
| IC-7300 pin-to-net map | IC-7300 Service Manual (S-15218XZ-C1), PDF page 64 (MAIN-2), checked against icom-emu `notes/ic7300-signal-chain.md:423-470` (jeskko); differences on [../../ic7300/hardware.md](../../ic7300/hardware.md) | confirmed |
| IC-7300 P2_12 `DSHK` and P2_13 `SKYS` on the [KEY] jack; dot and dash in the keyer | IC-7300 Service Manual (S-15218XZ-C1), PDF pages 64, 69; icom-emu `machines/ic7300/hw/ic7300.c` (commit `6112eed`) | confirmed (schematic; dot/dash from code + emulator) |
| IC-7300 SCIF7 drives the tuner's relay drivers, clocked synchronous; strobes, `TOE`, `PHASEI`/`IMPI` | IC-7300 Service Manual (S-15218XZ-C1), PDF pages 64, 70–71; Renesas R01UH0403EJ0700 Rev. 7.00, Table 1.5 (P7_3 SCK7, P7_4 TxD7), p. 1-28; icom-emu `machines/ic7300/hw/tuner.c` (commit `61eb60d`) | confirmed (schematic + static + emulator) |
| IC-7300 `TCON` (P0_4) idle high; low means an AH-4 | IC-7300 Service Manual (S-15218XZ-C1), PDF page 65; icom-emu `machines/ic7300/hw/ic7300.c` (commit `f6d2079`) | confirmed (schematic + emulator) |
| IC-9700 channel map, handshakes, CS1/CS2, port-10 writes, MTU2 | IC-9700 session handover, 22 Nov 2026, §1 | confirmed (code + emulator) |
| IC-9700 CS2 `+0x8` final-ready bit is not the FPGA's INIT_DONE (ball T18 not connected) | IC-9700 Service Manual, sheet 10-11, PDF page 84; sheet 10-2, PDF page 75 | confirmed (manual); its source in the CPLD unknown |
| IC-9700 naming correction | IC-9700 session handover, 22 Nov 2026, §5 (gate 24) | confirmed |
| IC-9700 SCIF0 = CI-V USB (A), SCIF2 = CI-V [REMOTE]; mailbox sources; `FC` jam; GIC IDs; busy inputs P3_0/P4_8 with IRQ2/IRQ0; standby ICR1 = 0 and CI-V wake | icom-emu `machines/ic9700/notes/bring-up.md`, gate 26 | confirmed (static + emulator) |
| IC-9700 SCIF1/SCIF5 = USB (B)/[DATA]; auto-baud by MTU2 edge timing | the same gate | inferred |
| IC-9700 USB codec IC1531 PCM2901E (IC1532 is an SN74AHC1G32 gate) | IC-9700 Service Manual, parts list (PDF page 22), block diagram (PDF page 71) | confirmed |
| IC-9700 sub-CPU and DSP nets (SCSCK/SCTXD/SCRXD/SCACK, DSP_CK/SI/SO/STB, CPLD_INT) | IC-9700 Service Manual, main CPU sheet (PDF page 74) | confirmed |
| IC-9700 USB bridges, PHY, hub, codec | IC-9700 SM, parts list (PDF page 22) | confirmed |
| IC-705 channel map, pins, DMA, MTU2, FPGA and IF-DSP boot | IC-705 session handover, 22 Nov 2026, §1; IC-705 SM, May 2021 addendum (PDF pages 45, 46, 167) | confirmed (emulator + schematic) |
| IC-705 SCIF2 = GPS, P4_13 = EKEY | icom-emu commit `de217ba`; `machines/ic705/notes/bring-up.md:37-38`, `:316-324`, `:525-530`; IC-705 SM, May 2021 addendum, MAIN 6/8 (PDF page 45) | confirmed |
| IC-705 P4_13 EKEY and P1_6 TCON serve [TUNER] (via IC161), `0x2010b3dc` keying sequence; [KEY] jack CW dot/dash on AN4/AN5 (`0x2008de40`), mic key ladder on AN6 (`0x2008dc10`) | an independent static analysis, 24 Nov 2026 (icom-emu), adjudicated against the IC-705 service manual (jack table) by the 705 Emulator session | confirmed (emulator; SM jack table) |
| IC-705 Bluetooth on SCIF4: BT_TXD via R864 to P7_1, BT_RXD to P7_2; BTPWS P4_10, BTRST P4_11; BTPTT P5_6, BT_DEMP P5_8, BTDET P5_9 | IC-705 SM (PDF page 45), rendered and checked visually; Renesas R01UH0403EJ0700 Rev. 7.00, pin function table (P7_1 TxD4, P7_2 RxD4) | confirmed |
| IC1131 = Hosiden HRM1016 | IC-705 SM (PDF page 47) | confirmed |
| HRM1016 built on CSR8670 | Hosiden, *Installation manual of HRM1016* and internal photographs, FCC ID VIYHRM1016 (2017) | confirmed (FCC filing) |
| IC-705 WI_IRQ on P2_5 = TINT29, GIC 445 | IC-705 SM (PDF page 45); R01UH0403EJ0700, interrupt table (TINT29, ID 445); the driver registers 445 (IC-705 session test results, 22 Nov 2026, T-checks) | confirmed |
| IC-705 RSPI2 (P8_3–P8_6) to the CC3120MOD flash port | IC-705 SM (PDF pages 45, 47); R01UH0403EJ0700, pin function table (P8_3 RSPCK2, P8_4 SSL20, P8_5 MOSI2, P8_6 MISO2) | confirmed (wiring) |
| IC-705 CPU regulators IC1 TPS62110, IC2/IC3 ADP2370 with EN tied to their inputs | IC-705 Service Manual Addendum S-15707XZ-C1, MAIN UNIT (1/8) (PDF page 40) | confirmed |
| IC-705 PWRDS → Q81 "POWER LED" | IC-705 Service Manual Addendum S-15707XZ-C1, block diagram (PDF page 167) | confirmed |
| IC-705 DCIN P7_8, VBUS P3_9, SCRES P10_7, PWRDS P10_3; P5_9 BTDET, P5_10 USB_INT | IC-705 Service Manual Addendum S-15707XZ-C1, MAIN 6/8 (PDF page 45), rendered | confirmed (wiring) |
| IC-9700 CPU rails unswitched on DC; "off" is software standby; PWRS (P2_2) switches the radio rails | IC-9700 session test results (forum claims), 22 Nov 2026, claim 18; IC-9700 Service Manual, MAIN unit (pp. 72, 78; P2_2 PWRS on the CPU sheet, PDF page 74) | confirmed (disassembly, schematic) |
| IC-705 wake sources checked at switch-off, SCRES pulse and watchdog restart | icom-emu `machines/ic705/notes/bring-up.md` ("POWER key and power-off"), commit `9865d8e` | confirmed (emulator, E1.40) |
| IC-705 P10_3 PWRDS as a power hold | IC-705 session handover, 22 Nov 2026, §1 | superseded |
| IC-705 RSPI2 used only by the updater, CC3120 powered and held in reset meanwhile | IC-705 session test results, 22 Nov 2026, claim 12 | confirmed (static and emulator); traffic not seen |
| IC-705 SCIF4: function 4 on P7_1/P7_2, 76,923 baud 8N1 (corrected 8 Dec 2026 from 38400), BTRST/BTPWS sequence, `FE F1` vendor frames, receive routing by address | IC-705 session test results, 22 Nov 2026, claim 1 and T3 | confirmed (static and emulator) |
| IC-705 USB0 polled at boot | icom-emu `hw/rza1/usb.c:7-16` (commit `f1a357b`) | confirmed (emulator) |
| IC-705 USB0 enumeration, `0C26:0036`, two CDC-ACM functions, endpoint-to-pipe map, programmed I/O on D0FIFO, PIPE1TRN read back, placeholder descriptors | icom-emu `machines/ic705/notes/bring-up.md` ("CI-V over USB"), commit `e3b8028`; `hw/rza1/usb.c` header (lines 17-67, commit `f1a357b`) | confirmed (emulator, E1.40) |
| IC-705 RSPI1 settings, SimpleLink host driver, GIC 445 edge; USB0 base, GIC 73, programmed I/O, VBUS status versus P3_9 | IC-705 static reading, 705E140, 24 Nov 2026 (relayed by the 705 Emulator session); Renesas R01UH0403EJ0700 Rev. 7.00, chapter 29, Table 7.3 | confirmed (static); USB confirmed (emulator) |
| IC-7610 SCI link, CS1 mailbox registers, CS2, CS3, DMA ch6, RIIC0 EEPROM | icom-emu `feature/7610-fw:notes/ic7610-emulation.md:78-97`, `:379-451`, `:731-748` | confirmed (emulator); CS1 as a panel link, CS2 as FPGA configuration and CS3 as a frame buffer superseded |
| IC-7610 CS2 dual-port RAM; CS3 and DMA ch6 the audio recorder (SSIF1 in, SSIF3 out) | icom-emu branch feature/7610-fw at fdc56d4, `notes/ic7610-emulation.md:2500-2512` (Advance 54), `:3017-3038` (Advance 60); SSIF3 (not SSIF2) and the TX endpoint `0xe820c818` from an independent static analysis, 24 Nov 2026 | confirmed (static and emulator); inside IC5001 inferred |
| IC-7610 audio-recorder seven serial DMA streams (ch3/4/5/8/9/11/12, two `0x240`-byte halves, endpoints/RAM bases as tabled) and the ch5 eight-entry queue at `0x202cb736` (`0x90`-byte entries, 7 usable, head/tail `0x202cbbb6`/`b7`) | an independent static analysis, 24 Nov 2026 (audio A01/A07/A10) | confirmed (static/emulator); per-stream USB/LAN/knob roles not established |
| IC-7610 Ethernet rings: 16 TX + 16 RX descriptors, stride 16, rings `0x209ff000`/`0x209ff100`, TX buffers `0x20747e40`, RX `0x2074e240`, buffer stride `0x640`, initializer `0x200f4e80` | an independent static analysis, 24 Nov 2026 (lan L02) | confirmed (static) |
| IC-7610 SCI peer is IC101 | IC-7610 Service Manual, MAIN 5/11 (PDF page 88), front and display unit sheets (PDF pages 80, 81); [../links/front-panel.md](../links/front-panel.md) | inferred |
| IC-7610 SCI peer is the display CPU | `feature/7610-fw:notes/ic7610-emulation.md:377-439` | disputed (see "Disagreements") |
| IC-7610 SCIF3 operate feed (CI-V frames, synchronous, echo) and SCIF0/SCIF1 completion replies | IC-7610 session handover, 23 Nov 2026, §2, §5; `feature/7610-fw:notes/ic7610-emulation.md` Advances 29, 30, 39; `machines/ic7610/hw/subcpu3.c` (header comment) | withdrawn 8 Dec 2026 |
| IC-7610 SCIF3 = [REMOTE], SCIF6 = USB CI-V, SCIF0/1 = RF-FPGA command links; SCIF0 set up by `0x2009f774` and `0x2009f9d4`, cleared at shut-down by `0x2009fb54` | firmware study of Main 1.45 (`0x20016cc4`, `0x20018594`, `0x2009f774`, `0x2009f9d4`, `0x2009fb54`), via [../../ic7610/hardware.md](../../ic7610/hardware.md) | confirmed (static); the split narrowed by the next row |
| IC-7610 RF command words for both receivers on SCIF1 (sender `0x2009e358`, receiver strobes P2_9/P2_11); SCIF0 sends nothing | the IC-7610 Emulator session, icom-emu `machines/ic7610/notes/ic7610-tx.md` at `c6b0245`, §10, via [../../ic7610/firmware-implementation.md](../../ic7610/firmware-implementation.md#rf-command-words-over-scif1) | confirmed (static); confirmed (emulator) for SCIF0 |
| IC-7610 replies on SCIF1 for MAIN and SCIF0 for SUB; reads timed by MTU2 ch4 (TGI4C collect, TGI4A timeout) | Main 1.45 `0x2009f3f8`, `0x2009db94`, via [../../ic7610/firmware-implementation.md](../../ic7610/firmware-implementation.md#rf-command-words-over-scif1); an emulator run, 25 Dec 2026 | confirmed (static); confirmed (emulator) for the MTU2 arming |
| IC-7610 SCIF3 peer is IC6001 | Icom's "SUB CPU" naming; no named inter-CPU serial net on IC-7610 SM PDF pages 88, 90 | withdrawn (the CPUs' link is CS2; SCIF3 is the [REMOTE] port) |
| IC-7610 `0xe800e000` as a command FIFO | `feature/7610-fw:machines/ic7610/hw/cmd_fifo.c` (header comment) | disputed (the GIC 162 leg resolved, next row) |
| IC-7610 GIC 162 is MTU2 ch4 compare-D read-completion, not a FIFO-endpoint IRQ; scope sender schedules local compare `0xfcff022a` at `0x200a89d4`, counting `160·(len+1)` | an independent static analysis, 24 Nov 2026 (scope S02, mmio I04) | confirmed (static) |
| IC-7610 scope SPI nets to IC5001 | IC-7610 SM, MAIN 5/11 and 6/11 (PDF pages 88, 89) | confirmed (nets) |
| IC-7610 RSPI3, EtherC, USB0/1, SSIF, RIIC literals | `feature/7610-fw:notes/ic7610-hardware.md:22-36` | confirmed (literal counts); roles inferred |
| IC-7610 CPU-sheet nets (CI-V, LTXD/LRXD, LAN, SD, USB, RTC) | IC-7610 Service Manual, MAIN 5/11 (PDF page 88) | confirmed |
| IC-7610 POWER key PWRK on P1_6, ball A17 | IC-7610 Service Manual, MAIN 5/11 (PDF page 88) | confirmed |
| IC-7610 power key raises IRQ6 (not IRQ5, as an earlier emulator advance had it) | [../../ic7610/emulator.md](../../ic7610/emulator.md) | confirmed (emulator) |
| IC-7610 parts (EEPROM, RTC, PHY, bridges, FT601Q) | IC-7610 SM, parts list (PDF page 19) | confirmed |
| IC-7610 display-CPU DMA channel 0 plays the latch-bus waveform into PSR10; its end, GIC 41, is not a mailbox doorbell | the IC-7610 Emulator session, icom-emu `notes/ic7610-platform-for-docs.md` at `7925d5d`, the GIC 41 section of 25 Dec (`:173-189`); [../../ic7610/hardware-reference.md](../../ic7610/hardware-reference.md#4-the-rf-path-in-hardware-terms) | confirmed (static) |
| IC-9700 ETHER window, ETHERI GIC 359; created only with the SoC's `has-ether` (the IC-9700 sets it; the IC-7300 and IC-705 do not) | icom-emu `hw/rza1/ether.c` header, `hw/rza1/rz_a1h.h`, `hw/rza1/rza1_soc.c` (commit `ca9542e`) | confirmed (code) |
| IC-9700 PHY at MDIO address 0, PIR bit-banging, BMSR every 20 ms, no PHY interrupt, P9_0 LAN_RSTL, descriptor rings (E1.50) | icom-emu `machines/ic9700/hw/ic9700.c` (commit `9ea1ca0`), `machines/ic9700/notes/bring-up.md` gate 27 (commit `dfcda2b`); the P9_0 net is the service manual's as read in `9ea1ca0` | confirmed (emulator, E1.50); pin reported (icom-emu) |
| Base addresses and GIC numbers | `hw/rza1/rz_a1h.h` | confirmed |
| Literal references per radio | base-address literal counts in each decoded main image (705E140, 9700 E1.50, 7610 v1.45), 22 Nov 2026 | confirmed (presence only) |
| IC-9700 CS1 is an 8 KB FPGA window (A10–A12), writes on WE1 only (RZ_WE0/ball B20 unused), read mux over two mailboxes + readback, no FIFO; FC_DREQ (G12→P1_8/DREQ0) a software-set output | OpenHamShack project, 30 Nov 2026 (structural FPGA trace) | confirmed (structural) |
| IC-9700 CS1 `+0x000`–`+0x3FF` is ARM scratch RAM (`M10K.072.114` + `M10K.087.113`, 512 halfwords ARM-facing), read back by the one-shot bulk DMA; ARM `+8`/`+4` writes are scratch markers, not Nios commands/acks | OpenHamShack project, 30 Nov 2026 (static analysis) | confirmed (structural) |
| IC-9700 USB (A) (CP2102N "A") = SCIF0 = the CI-V USB port: `FE FE A2 E0 03 FD` answered on "A" only | a real IC-9700 (E1.50), 2 Dec 2026 | confirmed (radio) |
| IC-9700 seven SSIF DMAC channels (ch3/4/5/8/9/11/12) carry only SSIF audio, no Ethernet/SDHI; all run continuously at the main loop (DMAC clears `CHCFG.REN` at each half-buffer end, so each half is re-armed); SSIF1/SSIF3 odd words only, SSIF5 even words only, SSIF3 frame 96 kHz; all stop within ~4 µs of CLREN | a real IC-9700 (E1.50), 2 Dec 2026 (OpenHamShack) (channel map already known from the firmware) | confirmed (radio) for the continuous running, per-half re-arm, word usage and CLREN stop |
| IC-9700 at hand-over eight DMAC channels run: the seven continuous SSIF channels plus ch0, the one-shot bulk DMA to `0x204671e0` (`CHSTAT 0x00000001`, `CHCFG 0x00574220`; request source unknown, DMARS not read); ch0 completes by ~20 s into the main loop, leaving seven; all eight stop at CLREN | a real IC-9700 (E1.50), 2 Dec 2026 (OpenHamShack); ch0 is the block-mode bulk DMA already documented (see [../../ic9700/firmware.md](../../ic9700/firmware.md)) | confirmed (radio) |
| RZ/A1H SCIF: `SCFSR.DR`/`RDF` can read set just after the clearing write; a driver should use `SCFDR`'s receive-FIFO count instead (shared RZ/A1H silicon) | a real IC-9700 (E1.50), 2 Dec 2026 (OpenHamShack) | confirmed (radio) |
| IC-9700 Ethernet PHY is a LAN8710A | a real IC-9700 (E1.50), 2 Dec 2026 (OpenHamShack); parts list gives IC1901 LAN8710AI | confirmed (radio) |
| RZ/A1H E-DMAC: writing 0 to `EDRRR` does not clear RR (stays 1 with RX armed, no frames); only the `EDMR` bits 1:0 = `0x03` software reset clears `EDRRR`/`EDTRR`, in ~5 µs | a real IC-9700 (E1.50), 2 Dec 2026 (RR 1 before the reset, 0 after); shared RZ/A1H silicon | confirmed (radio) |
| RZ/A1H E-DMAC software reset (`EDMR` = 3) clears `MAHR`/`MALR` | an emulator run, IC-7610, 25 Dec 2026; agrees with the RZ/A1H hardware manual (R01UH0403EJ0700) | confirmed (emulator); the consequence for where the MAC comes from inferred |
| IC-9700 SPIBSC0 XIP `DRCR = 0x010F0301` (RBE/SSLE); updater manual mode: `DRCR` SSLN|RCF, then `DRCR=0`, `DREAR=1`, `CMNCR=0x81FFF320`, command and data as separate SSLKP transfers; `CMNSR.SSLF` stays set after an XIP burst (`CMNSR = 0x2`, SSLF set, observed at manual-mode entry) | E1.50 firmware; `CMNSR = 0x2` on a real IC-9700 (E1.50), 2 Dec 2026 (OpenHamShack) | confirmed (static); SSLF confirmed (radio) |
| IC-9700 port-10 mode-class change touches only select-1 bits 7:6 (bit 6 = AM, bit 7 = every class but SSB and AM); rest of the word RF routing / front end / TX; the SM names these two bits the ALC-net select | E1.50 firmware; a real IC-9700 (E1.50), 3 Dec 2026 (OpenHamShack); ALC-net role from the SM | confirmed (static/radio) for the decode; (manual) for the ALC role |
| IC-9700 port-10 level channels = IC2851 (R2A20169SA) Ao1–12: 0–5 PA bias, 6 RF power/APC, 7 drive, 8 ID-APC ref, 9 fan, 10–11 ref adjust; select-1 bit 5 = ACC squelch; select-2 bits 2–7 = preamp/ext-preamp/ATT | IC-9700 SM net list (PDF page 82) | confirmed (manual) |
| IC-9700 SCIF6 = DD data link to the FPGA (FPGA → SCIF6, DD_DIN P11_2, DD_CLK P11_0; main CPU runs DD over SCIF6) | the firmware study (reported); E1.50 SCIF6 transmit set-up at `0x2022dc24` and traced execution, 11 Dec 2026 | transmit confirmed (static); receive reported |
| IC-9700 CS1 readback `+0x720` = MAIN frequency in Hz; `+0x74c` = FM noise-squelch input (`0x3f` in SSB) | a real IC-9700 (E1.50), 3 Dec 2026 (OpenHamShack) | confirmed (radio) |
| IC-9700 DMA ch0/1/6/10/13/14/15 roles and sizes; OSTM0 1 ms interval tick, OSTM1 free-running; port-10 DMA paced by MTU2 ch2 compare A (DMARS5 ch10 `0x004b` = TGIA_2); SCIF6 clock-synchronous on an external clock; SSIF slaves, 32-bit words, 24-bit data, SSIF0/3 TX+RX, SSIF1/4/5 RX; RTC IRQ4 polled; mailbox X written over CS1 | traced execution of E1.50, 11 Dec 2026; Renesas RZ/A1H hardware manual R01UH0403EJ0700 Rev. 7.00, Table 9.4, pp. 9-35 to 9-39 | confirmed (static) |
| IC-9700 DMA ch2 never touched by stock (boot, mode, band, dual watch) | traced execution of E1.50, 12 Dec 2026 | confirmed (static) |
| IC-9700 select-1 bit 5 (ACC squelch) re-evaluated with bits 7:6 on a mode change | traced execution of E1.50, 12 Dec 2026 | confirmed (static) |
| SCIF RIE also enables ERI and BRI; clearing RE leaves DR/ER/BRK/RDF/FER/PER/ORER set; clear SCFSR and SCLSR.ORER (read 1, write 0) before setting RIE | Renesas R01UH0403EJ0700 Rev. 7.00, §14.3.6, §14.3.7, §14.3.12; latched BRI/ERI firing reproduced by traced execution, 12 Dec 2026 | confirmed (manual); the firing confirmed (static) |
| With RTRG = 1, DR can be set for an empty FIFO after a burst, so RXI fires as RIE is set | the same manual's DR definition (§14.3.7) | inferred |
| VDC5, OpenVG, IMR-LS2, IMR-LSD, JCU, CEU, DVDEC, DRC and DISCOM have no DMARS entry; VDC5 ch0 shares MSTP91 with the LVDS PLL; DVDEC has no GIC ID; VDC5 ch1 untouched by IC-9700 stock | R01UH0403EJ0700 Rev. 7.00, Table 9.4, chapter 55; traced execution of E1.50, 12 Dec 2026 (ch1) | confirmed (manual); ch1 confirmed (static) |

Credits: the IC-7300 map is jeskko's work and the 7300 Emulator session's (icom-emu, MIT). The
IC-9700, IC-705 and IC-7610 maps are the respective Emulator sessions'. The IC-705 board
identification follows BI1BIF's `HARDWARE.md`. SQ6EMM's notes supplied the IC-705/9700 flash
parts. Chip references and nets are from Icom's service manuals, cited by page. The IC-7300
SCIF1 trace from the CI-V USB settings is zarthur's (`ic-7300_firmware`, MIT); its confirmation in
1.42 and on the emulator, the Link/Unlink routine and UDBSY are the 7300 Emulator session's.
