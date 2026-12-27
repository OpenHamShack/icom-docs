# IC-7610 signal chain

The IC-7610 is a direct-sampling radio with two complete, identical receivers. Each antenna
signal passes a tracking preselector (Digi-Sel) and a band-pass filter, is digitised at RF by its
own 16-bit ADC, and is then handled entirely inside one Intel Arria V GX FPGA: mixing to I/Q with a
DDS, filtering, detection, noise reduction, the scope's FFT. There is no separate DSP chip, which
is the main difference from the IC-7300 and the reason the 7300's DSP protocol has no counterpart
here. The transmit path is the mirror image: modulation in the FPGA, a 14-bit DAC, then the
low-level and power amplifiers. This page follows both paths through the parts, and says which
facts are Icom's and which are read from the schematic. How the main CPU talks to the FPGA is on
[../common/links/dsp-protocol.md](../common/links/dsp-protocol.md) and
[../common/links/fpga-link.md](../common/links/fpga-link.md).

See also: [hardware.md](hardware.md); for the same paths at part and pin level,
[hardware-reference.md](hardware-reference.md#4-the-rf-path-in-hardware-terms); for the control
side, [firmware-implementation.md](firmware-implementation.md).

## Receive

```
ANT1/ANT2/RX-ANT ─► TUNER relays/splitter ─┬─► DIGISEL-A ─► BPF-A (13) ─► RF pads ─► PIN att. ─► LTC6409 ─► LTC2208 (IC8201) ─┐
                                           └─► DIGISEL-B ─► BPF-B (13) ─► RF pads ─► PIN att. ─► LTC6409 ─► LTC2208 (IC8701) ─┤
                                                                                                                              ▼
            122.88 MHz (X2302) ─► ADCLK944 ─► both ADCs and the FPGA                                   IC8901 Arria V GX "RF-FPGA"
                ▲ ADF4002 PLL, locked to 10 MHz (X2401) or [REF IN]                                    per receiver: I/Q mixer + DDS,
                                                                                                       filter, NB/NR/notch/PBT,
                                                                                                       detector, squelch; scope FFT
                                                                                                              │
                     ┌───────────────────────────── audio (DX_AF, DX_REC, DX_FMT, DX_IF) ◄────────────────────┤
                     ▼                                                                                        ├─► FT601Q ─► [USB 2] I/Q
   main CPU, codecs, speakers, USB audio, LAN audio                       scope data ─► "SUB CPU" ─► LCD       │   (1.92 MHz, 16-bit)
```

| Stage | Parts | What it does | Source |
|---|---|---|---|
| Antenna selection | TUNER unit antenna and receive relays; splitter | ANT1 or ANT2 per receiver; with one antenna for both, a splitter feeds both chains, its loss made up by a following amplifier. The relays are on the TUNER unit, not the RF unit (corrected 8 Dec 2026); each receiver leaves the tuner on its own coax (`RX_A`, W191, to RF J1101) | Technical Report Vol. 3, Figs 01-10 and 01-11 (PDF page 5); service manual, block sheets 8-1/8-2 |
| Digi-Sel | DIGISEL-A, DIGISEL-B | a one-pole tracking preselector of high-Q coils and capacitors; the LC setting for each frequency is held in the unit's own memory (about 380 points) | Technical Report Vol. 3, Section 01 (PDF page 4); parts list (CAT24C256 on each unit) |
| Band-pass filters | BPF-A, BPF-B | 13 sections from 0.03 to 60 MHz, chosen so that second-order products from out-of-band signals fall outside the passband. The first two are low-pass: 0.03–0.499 MHz and 0.5–1.599 MHz; the rest are band-pass, with a dedicated 50–54 MHz section (corrected 8 Dec 2026: earlier versions started the bank at 0.5 MHz and omitted the 0.03–0.5 MHz low-pass branch) | Technical Report Vol. 3, Section 01 (PDF page 4); service manual, block sheet 8-2 |
| Preamps, attenuators | RF unit: preamp OFF/1/2 (nominally 12 and 20 dB), optional 1.6 MHz HPF, and switched **3 / 6 / 12 / 24 dB** pads (0–45 dB in 3 dB steps); then on MAIN a **PIN attenuator**, the AGC stage (`AGCAV`/`AGCBV`), ahead of the ADC driver | the RF unit's shift registers, and those on MAIN and the PA, are loaded over the `MDAT`/`MCK` bus by the **SUB CPU (IC6001)** on the MAIN board, not by the main CPU (corrected 8 Dec 2026: earlier versions put BGA616 amplifiers and PIN attenuators in the RF unit's receive path; the RF unit's BGA616s are transmit stages) | parts list (PDF pages 30–36); block diagram (PDF page 77); service manual sheets 10-10, 10-14 to 10-18 |
| ADC driver and ADC | IC8101/IC8601 LTC6409, IC8201/IC8701 LTC2208 | 16-bit, chosen for SNR and SFDR rather than bit count | Technical Report Vol. 3, Section 02 (PDF page 8) |
| Sample clock | X2302 122.88 MHz, IC2511, IC2301 | one clock for both ADCs, locked to the reference | block diagram (PDF page 77) |
| RF-FPGA | IC8901 | A/D → I/Q mixer with its own DDS → filter → detector, per receiver; noise reduction, noise blanker, notch, PBT, squelch and the FFT for the scope | Technical Report Vol. 2, Fig 01-06 (PDF page 7); Vol. 3, Fig 02-04 (PDF page 9) |
| Audio out | DX_* nets to the main CPU; AK4621, PCM1754, MAX97220, LA4425 | receive audio to speakers, phones, USB and LAN | block diagram (PDF page 77) |

**The sample rate.** Icom say only that the ADCs "can sample up to 130 MHz" (the LTC2208's
limit). The one crystal on the clock path is 122.88 MHz, and the wideband I/Q output is
1.92 MHz, which is exactly 122.88 MHz divided by 64. That makes 122.88 Msps the sample rate,
**inferred** from the parts and the I/Q rate; nobody has measured it.

**The reference is 10 MHz.** Block sheet 8-3 draws X2401 or [REF IN], chosen by `REFSEL`, into
the PLL that locks X2302; the "30.0 MHz" once read there as the reference is the USB 3 bridge's
crystal X9401 (**confirmed (manual)**, 25 Dec 2026). The firmware programs the PLL with R = 125
and N = 1536: 10 MHz / 125 = 80 kHz, × 1536 = 122.88 MHz (**confirmed (static)**,
[hardware-reference.md](hardware-reference.md#clocks)). That fixes the clock the loop holds; that
the ADCs sample at it, rather than at a division of it, is still the inference above.

**The scope.** The FPGA computes the spectrum (Icom: up to about 30 frames a second) and the
block diagram ends the chain "FFT → DRAW → SUB CPU → LCD". The emulator agrees: the display
CPU, IC6001, draws the scope and the waterfall itself, colouring the magnitudes it receives
through its own palettes (icom-emu, Advance 59). The magnitudes reach it from the main CPU
through the dual-port RAM between the CPUs, 689 bins a frame.

How those bins reach the main CPU from the FPGA is now traced. The main CPU reads the scope over
**RSPI3** (SPDR `0xe800e004`). The driver is set up at `0x200a862c` and programmes two DMA
channels: a receive channel (DMA1) into the row buffer at `0x206d7fe0`, and a dummy transmit
channel (DMA2) sourced from `0x2012fe44`, for 689-byte rows; its interrupts are GIC 280, 42 and
43. The receiver bank is chosen through GPIO `0xfcfe3114` bit 4 (`0x200a8974`), and register
writes are index-then-payload (`0x200a89a8`). A read is commanded with status command `0x90`, and
a row is accepted only when the status byte's high nibble matches the generation held in register
6 **and** its low nibble has changed from that bank's last sequence; the driver then moves to
state 3 and starts the DMA (`0x200a84f0`–`0x628`, with the compare at `0x200a8518`–`0x548`). That
this port carries the FPGA/DDC spectrum itself is plausible, not proven; what Icom's "DATA DRAW"
block does upstream of it is still unknown. (An independent static analysis, 24 Nov 2026:
the RSPI3 setup confirmed (emulator), the status handshake confirmed (static).) See
[../common/hardware/display.md](../common/hardware/display.md).

The same port carries the scope's settings the other way: eight control bytes per receiver
(on or off, sweep speed, VBW, the offset from the dial, the half-span, a generation counter and
RBW). Reference level and HOLD are not among them; both are applied on the CPU side (the
reference by the main CPU, HOLD in the two CS2 records passed to the display CPU), so the FPGA computes the
same spectrum whatever they are set to (**confirmed (emulator)**; the byte table is
on [firmware-implementation.md](firmware-implementation.md#rspi3-range-writes)).

**A second, audio-domain FFT.** Distinct from the RF scope, the main CPU runs an FFT on serial
audio: a windowed transform with the window at `0x20119f3c`, alternating double-buffers at
`0x20289500`/`0x2028a500`, and the transform itself at `0x20036b3c`. It is not the RF spectrum
path and does not touch RSPI3; its own export to the display over CS2 is on
[../common/hardware/display.md](../common/hardware/display.md). (An independent static analysis, 24 Nov 2026, confirmed (static).)

## Transmit

| Stage | Parts | Source |
|---|---|---|
| Microphone, USB, LAN, ACC audio | MIC unit, codecs; DR_MOD and DR_PLY to the FPGA | block diagram (PDF page 77) |
| Modulation | IC8901: filter and modulator ("MOD") per Icom's diagram; DPD (digital pre-distortion) from 1.41 | Technical Report Vol. 3, Fig 02-04; *Firmware Update Information* V1.41 sheet, pp. 1–4 |
| DAC | IC9101 ISL5961, 14-bit | Technical Report Vol. 3 (PDF page 8) |
| Low-level and drive | RF unit: IC3421 BGA616 (filter and variable attenuation) and IC1091 BGA616 (gain stage) → coax `YGR` to the PA | parts list; service manual sheets 10-15, 10-17 |
| Power amplifier | PA unit: RD06HVF1 → 2 × RD15HVF1 → 2 × RD100HHF1C, 100 W (25 W AM) | parts list (PDF pages 40–42); SM Section 1 |
| ALC and DPD feedback | IC9501 ADS7866 and the `ALC*` nets into the FPGA (inferred) | block diagram (PDF page 77); MAIN 11/11 (PDF page 94) |
| Tuner | TUNER unit; TPWRL and SWRL to the main CPU's analogue inputs | MAIN 5/11 (PDF page 88) |

DPD needs a feedback path from the PA output (or, with the IC-PW2, from the linear's output
over an OPC-2501 cable) back into the FPGA. Icom describe it as adjusting "the ALC circuit
voltage and gain in the FPGA". Where its per-band adjustment values are stored is open; see
[eeprom.md](eeprom.md).

The transmit chain at part level, with its bias groups and the power and drive codes, is in
[hardware-reference.md](hardware-reference.md#transmit-chain); the firmware's side, from the
request gate through key and unkey to the power reference and protection, is in
[firmware-implementation.md](firmware-implementation.md#4-transmit-sequence-gates-and-protection).

## Audio between the codecs and the CPU

Audio does not pass through this page's chains as a separate path: the codecs and the main CPU's
SSIF channels carry it, and the firmware's SSIF and DMA channel map, the USB audio and the
playback paths are in [firmware-implementation.md](firmware-implementation.md#7-usb-and-audio).
The parts are in [hardware-reference.md](hardware-reference.md#5-interface-hardware).

## Wideband I/Q

The [USB 2] port is a USB 3.0 FIFO bridge, IC9401 FT601Q, fed from the FPGA side (the `U3_*`
bus on the block diagram) and invisible to the main CPU's USB controllers. Icom's *I/Q Output
Reference Guide* gives the format: one receiver (Main or Sub) at a time, 1.92 MHz, 16-bit,
about 1.66 MHz usable, little-endian `I I Q Q`; lower rates are made on the PC. The bridge also
carries a short list of CI-V commands; see [civ.md](civ.md). Firmware 1.20 or later is needed.

## Where the "DSP link" goes

The main CPU sheet keeps the IC-7300's DSP net names (DSPCK1–3, DSPR, DSPAX, DSPBX, DCSAX/R,
DCSBX/R, FPSX), but they run to IC8901. The table and its reading are on
[../common/links/dsp-protocol.md](../common/links/dsp-protocol.md) ("The IC-7610: the DSP inside
the RF FPGA"); this page adds only the pins found for two of the clocks: DSPCK2 on P2_13 and
DSPCK3 on P4_1 (see [hardware.md](hardware.md)). The firmware side of the link has not been
traced, and the emulator does not model it.

## Disagreements and open points

- **Sample rate 122.88 Msps**: inferred, not stated by Icom.
- **Receive front-end parts (corrected 8 Dec 2026).** Earlier versions of this page put the
  antenna relays in the RF unit, gave the receive path BGA616 amplifiers and PIN attenuators on
  the RF unit, started the filter bank at 0.5 MHz, and said the shift registers were "driven from
  the main unit". The relays are on the TUNER unit; the RF unit's receive level control is the
  switched 3/6/12/24 dB pads, and its BGA616s are transmit stages; the PIN attenuator is the AGC
  stage on MAIN; the bank includes a 0.03–0.5 MHz low-pass branch; and the latches are loaded by
  the SUB CPU (IC6001), which sits on the MAIN board, not by the main CPU.
- **Who draws the scope** (settled 24 Nov 2026): the display CPU (IC6001, Icom's Sub CPU)
  draws it. Earlier versions of this page set Icom's diagram against the emulator's reading that
  the main CPU renders the whole screen; that reading is retracted (icom-emu Advance 54: the
  main CPU's "screen" path is its audio recorder), and the display CPU's firmware draws the
  scope and waterfall in the emulator (Advance 59). What Icom's "DATA DRAW" block in the FPGA
  does before the data reaches the display CPU is still not known.
- **The DSPAX/DSPBX split** as one line per receiver is a reading of names only.
- **The LAN "IF" output** (12 kHz IF for DRM, per ACC pin 5) versus a community claim of I/Q over
  LAN is open; see [open-questions.md](open-questions.md), claim 20.

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| Digi-Sel, 13 BPF sections, splitter | Icom, *IC-7610 Technical Report* Vol. 3 (July 2018), Section 01, PDF pages 4–5 | confirmed |
| 16-bit LTC2208, 14-bit ISL5961, chosen for SNR/SFDR | Technical Report Vol. 3, Section 02, PDF page 8 | confirmed |
| All RX/TX processing, DET and the FFT in the FPGA; "FFT → DRAW → SUB CPU → LCD" | Technical Report Vol. 2 (May 2018), Fig 01-06, PDF page 7; Vol. 3, Fig 02-04, PDF page 9 | confirmed (Icom) |
| One master clock for both receivers | Technical Report Vol. 3, PDF pages 6, 8 | confirmed |
| Parts on each stage | *IC-7610 Service Manual* S-15418XZ-C1, parts list PDF pages 19–42; block diagram PDF page 77 | confirmed |
| TUNER-unit antenna relays; 3/6/12/24 dB pads; PIN AGC attenuator on MAIN; RF-unit BGA616s in transmit; 0.03–0.5 MHz low-pass branch; latch buses driven by the SUB CPU | service manual, block sheets 8-1/8-2, sheets 10-10, 10-14 to 10-18; [hardware-reference.md](hardware-reference.md) | confirmed (manual); that `AGCAV`/`AGCBV` drive the PIN attenuators inferred |
| 122.88 Msps | X2302 (parts list PDF page 20); 1.92 MHz I/Q (*I/Q Output Reference Guide* A7380-10EX) | inferred |
| Reference PLL programmed R = 125, N = 1536: 122.88 MHz from 10 MHz | Main 1.45 `0x200a6688`/`0x200a6700`; the IC-7610 Emulator session, icom-emu `notes/ic7610-rx.md` at `102def4`, §9 (`:290-304`) | confirmed (static) |
| I/Q format and rates | *IC-7610 I/Q Output Reference Guide* A7380-10EX (2018), printed pp. 3–12 | confirmed |
| DPD in the FPGA's ALC path | *IC-7610 Firmware Update Information*, V1.41 sheet (A7380-12EX), p. 1 | confirmed |
| Power-amplifier transistors | parts list, PDF pages 40–42 | confirmed |
| DSPCK2, DSPCK3 pins | MAIN 5/11, PDF page 88 | confirmed |
| The display CPU draws the scope and waterfall; 689 bins a frame through the CS2 dual-port RAM | icom-emu branch feature/7610-fw at fdc56d4, `notes/ic7610-emulation.md:2906-3002` (Advance 59), `:3017-3038` (Advance 60) | confirmed (emulator) |
| Scope ingest over RSPI3 (SPDR `0xe800e004`): setup `0x200a862c`, RX DMA1 → `0x206d7fe0`, dummy TX DMA2 from `0x2012fe44`, 689-byte rows, GIC 280/42/43; bank select GPIO `0xfcfe3114` bit 4 (`0x200a8974`); index-then-payload writes (`0x200a89a8`) | an independent static analysis, 24 Nov 2026 (scope S01/S02) | confirmed (static) |
| Scope status handshake: command `0x90`; a row is accepted only when the status high nibble matches register-6 generation and the low nibble changed from the bank's last sequence, then state 3 + DMA (`0x200a84f0`–`0x628`, `0x200a8518`–`0x548`) | an independent static analysis, 24 Nov 2026 (scope S04) | confirmed (static) |
| Scope control over RSPI3, eight bytes per receiver; reference level and HOLD applied in the main CPU, not sent | the IC-7610 Emulator session, icom-emu `notes/ic7610-rx.md` at `102def4`, §7 (`:248-266`) | confirmed (emulator) |
| Audio-domain FFT, separate from the RF scope: window `0x20119f3c`, double-buffers `0x20289500`/`0x2028a500`, transform `0x20036b3c` | an independent static analysis, 24 Nov 2026 (audio A08) | confirmed (static) |

Credits: the architecture is Icom's own account in its Technical Reports, summarised. The
part-level reading is from the service manual. The scope finding is the 7610 Emulator session's
(icom-emu, MIT).
