# IC-9700 signal chain: RF, ADC, FPGA, DAC and audio

The IC-9700 is a direct-sampling SDR on 144 and 430 MHz and an IF-sampling one on 1200 MHz. A
dual 14-bit ADC digitises the antenna signal (after filters and preamplifiers) or the 1.2 GHz
band's IF, and a Cyclone V FPGA does everything from there to audio: tuning, filtering,
demodulation, AGC, the spectrum scope, and on transmit the modulators and the up-conversion to
RF, which a 16-bit DAC turns straight into the 144 and 430 MHz signals (and the 1.2 GHz band's
IF, which PA-C mixes up). There is **no IF DSP chip** of the IC-7300 kind. The main CPU sees
audio, not RF: 48 kHz streams over I²S with the FPGA as bus master, plus 475-point scope
sweeps. The DV DSP (C5517) is a side branch that talks to the FPGA directly for D-STAR. This
matters for anyone hoping to add a mode or a data path: the place to do it is the FPGA, whose
bitstream can now be decoded but not yet rebuilt, or the main CPU's 48 kHz audio, which is
where SQ6EMM's apps work.

See also: [hardware.md](hardware.md) (parts and clocks),
[../common/links/fpga-link.md](../common/links/fpga-link.md) (the FPGA's configuration and
registers, and what the bitstream holds),
[../common/links/dsp-protocol.md](../common/links/dsp-protocol.md) (the DV DSP link and "no IF
DSP"), [../common/hardware/peripheral-map.md](../common/hardware/peripheral-map.md).

## The chain at a glance

```mermaid
flowchart LR
  subgraph RX
    A1[144 / 430 MHz<br/>antennas, PA units] --> F1[BPF, preamp<br/>BGA616, PGA-103+]
    A2[1200 MHz antenna] --> P1[PA-C: preamp, SAW,<br/>mixer ADL5350, PLL LMX2581]
    P1 -->|IF 311-371 MHz| F1
    F1 --> ADC[IC7501 LTC2156-14<br/>dual 14-bit ADC]
  end
  ADC --> FPGA[IC7601 Cyclone V<br/>DDC, filters, demod, AGC,<br/>scope, modulators, DUC]
  FPGA --> DAC[IC7201 DAC3482<br/>dual 16-bit DAC]
  DAC -->|144 / 430 MHz direct| PA[PA-A, PA-B]
  DAC -->|1.2 GHz TX IF| PC[PA-C up-conversion]
  FPGA <-->|I2S, FPGA is master| CPU[IC101 RZ/A1H<br/>SSIF0/1/3/4/5]
  FPGA <-->|I2S DX_DV*, DR_DV*| DV[IC502 C5517<br/>DV DSP]
  FPGA <-->|I2S| COD[IC2001 PCM1681 DAC,<br/>IC2101 PCM1802 ADC,<br/>IC1531 PCM2901 USB]
  CPU -->|CS1 read, port-10 write| FPGA
```

## Receive

Icom's specification gives the architecture in words: "RF direct sampling" on the 144 and 430
MHz bands and "down conversion IF sampling" on 1200 MHz, with an IF of 311–371 MHz for USA, EUR
and EXP radios (311–316 and 341–369 MHz for ITA, 331–336 MHz for TPE, 331–371 MHz for KOR).

The clock tree in [hardware.md](hardware.md) puts the ADC's sample clock at **196.608 MHz**
(inferred from the block diagram's labels). At that rate the three inputs fall in different
Nyquist zones, which is how one ADC can take all of them without an analogue mixer on two bands:

| Input | Frequency | Nyquist zone at 196.608 MS/s | Appears at |
|---|---|---|---|
| 144 MHz band | 144–148 MHz | 2nd (98.3–196.6 MHz) | 48.6–52.6 MHz, spectrum inverted |
| 430 MHz band | 430–450 MHz | 5th (393.2–491.5 MHz) | 36.8–56.8 MHz |
| 1200 MHz IF | 311–371 MHz | 4th (294.9–393.2 MHz) | 22.2–82.2 MHz, spectrum inverted |

The arithmetic is this page's, from Icom's figures; the sampling rate itself is the inferred
step. It explains the band-pass filters ahead of the ADC on the block diagram: in undersampling,
anything in another zone folds onto the wanted signal, so the analogue filters, not the ADC,
set the image rejection (specified at more than 70 dB on SSB/CW at 144/430 MHz and 50 dB at
1200 MHz).

**Receiving beyond the 2 m band** (**confirmed (radio)**, a European IC-9700 under OpenHamShack's
replacement firmware, receive only, 19 Dec 2026). Stock stops tuning at the band-edge table's
146 MHz. With that limit lifted, MAIN tuned from 147.5 to 162.5 MHz in steps of 2 MHz or less: each
step applied and read back correctly, and the sub CPU neither refused nor wedged on any of them, so
neither it nor the FPGA's tuning imposes a limit in that range. What limits it is the 2 m input
filtering: at 161.975 MHz the S-meter reads zero and the scope floor is flat, yet AIS bursts from
nearby vessels still stood about 15–17 dB over the noise in 16 kHz, and FM-demodulating the LAN
IF output in software decoded 27 valid AIS messages in 130 s. How the loss grows per MHz above
146 MHz has not been measured. One oddity is unexplained: at 161.975 MHz MAIN's signal appeared
in the second channel of the LAN IF output, not the first. The demodulated FM audio (`DX_REC`) is no route for wideband data such as
9600 bps GMSK: the FPGA low-passes it at about 3 kHz, about 21 dB down at 3–5 kHz and 58 dB at
5–8 kHz; the IF output, flat from about 3 to 21 kHz around its 12 kHz centre, is the usable one.

The LTC2156-14 has two channels. The IC-9700 receives on two bands at once (MAIN and SUB, and
satellite mode needs the uplink and downlink bands together), so one ADC channel per receiver is
the natural reading, but which channel serves which input has not been traced on the schematic
(**inferred**).

The structural FPGA trace (OpenHamShack project, 30 Nov 2026)
shows the samples entering the FPGA on LVDS data pairs plus an overflow pair, `OVF_N` on ball
Y14 and `OVF_P` on Y15, both connected (**confirmed (manual)**, IC-9700 Service Manual, sheet
10-11, PDF page 84; corrected 25 Dec 2026: earlier versions gave Y15 alone), captured DDR on both edges of **ADCLK** at balls N9/P9. The main PLL reference **FPCK** is
on balls W16/V16 and the 10 MHz reference REF10M on ball M9. A later structural trace resolves how
those pairs map to the two ADC channels (OpenHamShack project, 30 Nov 2026 (structural trace),
internal analysis notes): **all fifteen of the LTC2156-14's LVDS pairs are captured** — the
seven of channel A (nets ADDA00–ADDA06), the seven of channel B (ADDB00–ADDB06) and the overflow
pair — with both DDR outputs routed, so **both channels arrive at the full 14 bits**, not twelve.
This supersedes the earlier "about a dozen data pairs" reading of one ~12-bit channel; the one
caveat is that the pair-to-bit numbering follows the net suffixes and the IC7501 pin drawing was
not checked (**confirmed (structural)**; see "Disagreements"). Inside the FPGA the other clocks are
PLL multiples of MCLK: the DSP domain 2× (C7), the system and soft-CPU domain 3× (C2), the DAC
domain 6× (C3) and, **probably**, a TX domain 4× (C0); the ADC front end runs on ADCLK itself.
The PLL input-select decode is **inferred**, and the "TX 4×" reading is a hedge.

The order of bits on the two DDR edges is documented by the ADC's datasheet rather than left to
the trace: each lane carries the even bit while `CLKOUT+` is low and the odd bit while it is high,
the overflow pair carries channel A's flag on the low half and channel B's on the high half, and
the data is edge-aligned with `CLKOUT` (**confirmed (datasheet)**). `ADCLK` is that `CLKOUT`,
since the encode clock reaches the ADC separately on `ADC_ENC` (**inferred**). The details, and the
DAC3482's matching input format, are in [hardware-reference.md](hardware-reference.md), "LTC2156-14
dual ADC" and "DAC3482 transmit DAC".

Inside the FPGA, the decoded bitstream ([../common/links/fpga-link.md](../common/links/fpga-link.md))
holds a 20-bit sine and a 16-bit cosine (a numerically controlled oscillator, the digital local
oscillator that tunes each receiver), log and exponential curves, a windowed-sinc FIR and banks
of FIR coefficients, plus **two** embedded soft CPUs — one in the system clock domain, one in the
DSP clock domain, both now disassembled as **Nios II** (confirmed; see "Disagreements"). A later
structural trace (OpenHamShack project, 30 Nov 2026 (structural trace))
finds **four** matching receive mixer pairs (NCO sin/cos), not the two a receiver-per-pair reading
implied (the four-pair count is **confirmed (structural)**). Of the four, **two are scope-controlled
and two receiver-controlled** (candidates), and the MAIN/SUB physical order is **unresolved**
(OpenHamShack project, 30 Nov 2026 (static analysis)). Whether
any of them has a useful IQ tap, and whether a software route carries that IQ to the ARM, is
**unproved** (see "Disagreements"). That
is the shape of digital down-converters with selectable IF filters. The specification's
filter figures (SSB 2.4 kHz, CW/RTTY 500 Hz, AM 6 kHz, FM 15 kHz) and the "Filter shape
SOFT/SHARP" option are therefore FPGA coefficient sets, not crystal filters.

The default widths of the three IF filters, from the Basic Manual (A7508H-1EX-7, p. 4-4;
**confirmed (manual)**):

| Mode | FIL1 / FIL2 / FIL3 | Adjustable |
|---|---|---|
| SSB | 3.0 / 2.4 / 1.8 kHz | 50–500 Hz in 50 Hz steps, 600 Hz–3.6 kHz in 100 Hz steps |
| SSB-D | 3.0 kHz / 1.2 kHz / 500 Hz | as SSB |
| CW (and CW-R) | 1.2 kHz / 500 Hz / 250 Hz | as SSB |
| RTTY (and RTTY-R) | 2.4 kHz / 500 Hz / 250 Hz | 50–500 Hz, then 600 Hz–2.7 kHz |
| AM, AM-D | 9.0 / 6.0 / 3.0 kHz | 200 Hz–10.0 kHz in 200 Hz steps |
| FM, FM-D, DV | 15 / 10 / 7.0 kHz | fixed; FIL2 or FIL3 in FM also transmits narrow FM |
| DD | 150 kHz (FIL1 only) | fixed |

The selected filter is the low nibble of the mode/filter byte (see [firmware.md](firmware.md)).
These are **not switched hardware banks**: a static read finds no discrete, independently-loadable
FIR-coefficient bank register. Each receiver (r = 0, 1) holds a 12-slot descriptor table in
soft-CPU RAM (Nios `0x81500000 + 0x8000·r`, slots 1–12, slot 0 unused) whose indices assemble a
filter descriptor, and the system Nios **recomputes the coefficient records and copies them from
its own RAM** — a gain word, a section count, then four 32-bit float words per section (up to 14
sections in an "edge" format, up to 12 in a "width/shift" format) — into the receiver's channel
port whenever the mode, filter, PBT or width words (`+0x440`/`+0x540`, `+0x444`/`+0x544`) change,
rather than reading them from flash at request time (**confirmed (static)**). So the open item is
not which fixed bank is selected but the fabric's own tap count and decimation: the candidate M10K
storage blocks are 512 words × 20 bits, yet the active tap count, CIC stages and decimation are
**unknown** — capacity is not tap count. The per-filter passband words are read for most modes (see
[firmware.md](firmware.md), "MAIN's mode words"); FM FIL2/FIL3 and RTTY-R FIL2/FIL3 are not yet
captured.

## Transmit

The DAC3482 runs at **1179.648 MHz** ("For DAC Sampling Clock" on the block diagram). That is
fast enough to synthesise 144–148 MHz and 420–450 MHz directly in its first Nyquist zone, and
the block diagram's labels beside the DAC are exactly those two ranges and "12IF:
305.632–365.632 MHz", the 1.2 GHz band's transmit IF, which PA-C's mixer and synthesiser
(LMX2581, programmed from the 196.608 MHz `DCREF`, **confirmed (static)**; see
[hardware-reference.md](hardware-reference.md) and [hardware.md](hardware.md), "Disagreements") move up to 1240–1300 MHz. The modulators are all digital
(specification, page 5): SSB "Digital PSN" (phasing), FM "Digital Reactance", AM "Digital Low
Power", DV/DD "Digital GMSK".

A structural trace recovers the two ends of the transmit path inside the FPGA, but not the middle
(OpenHamShack project, 30 Nov 2026 (static analysis)):
`DR_MOD` (transmit modulation) enters the FPGA on ball **H11** and reaches the `DSP.033.099/101`
multipliers; the DAC output is **16 DDR pairs DAD00–15** (balls `AB12`…`M20`, FRAME on `W21`). The
**clip/filter/limiter chain between the modulation input and the DAC is not recovered**, and
whether `DX_IF` follows the passband is **open** (**confirmed (structural)** for the balls; the
chain open). See [hardware.md](hardware.md) for the DAC ball detail. Sixteen pairs means the
DAC3482 runs word-wide: I and Q alternate on both edges of a 147.456 MHz `DATACLK` at 8×
interpolation (**inferred**; the datasheet format is in
[hardware-reference.md](hardware-reference.md), "DAC3482 transmit DAC").

What the main CPU does when transmitting, as watched in the emulator:

- FPGA register `+0x738` (CS1 window `0x04000738`) sets bit 1, MAIN's processing mute, while
  transmitting, and returns to its rest value at the end: `0x200` with SUB off. The register is a
  **per-receiver audio gate and processing mute**, one byte per receiver: bit 0 is MAIN's audio
  gate and bit 1 MAIN's processing mute; bit 8 is SUB's audio gate and bit 9 SUB's processing mute.
  The only reader is the system Nios II, routine `0x01006e6c`, which checks the register on every pass,
  apart from the `+0x73c` commit. A change of a mute bit calls the per-receiver routine `0x01007e24`,
  which stops that receiver's signal-meter count, freezes its noise-squelch readings, clears its gains
  and resets its mode state. Nothing on that path touches the other receiver, the speaker routing
  (`+0x684`/`+0x6c4`) or the scope (**confirmed (static)**, stock code read and traced, 10 Dec 2026).
  Stock sets the gate bit from its squelch decision: across 402 traced RF/SQL settings of stock E1.50,
  every squelch opening wrote bit 0 = 1, FM included (**confirmed (static)**). On the radio, MAIN
  became audible only once bit 0 was opened (OpenHamShack, 2 Dec 2026), which agrees. Bit 8 as SUB's
  gate is traced but not yet tested on the radio. With SUB off, stock keeps bit 9 set: it writes
  `0 → 2 → 0x202 → 0x200` about 18.6 s after boot, mutes MAIN's processing (bit 1) during a
  transmission, and returns to `0x200` on unkey. (Disputed, 16 Dec 2026; open: transmit traces of
  stock taken with SUB on show key-up closing only the audio gate, bit 0, and bit 1 pulsed for
  7–45 ms during the unkey's receive restore, not held through the over. Which behaviour holds may
  depend on SUB being on or off; no over has been traced with SUB off. See
  [firmware-implementation.md](firmware-implementation.md), "Key-up and unkey".) With dual watch on, the same boot sequence clears
  bit 9 once SUB starts, and band changes use only `0x3`/`0x1`; mode changes pulse the mute bit, as
  `0x201`/`0x203` (**confirmed (static)**). On a real radio (E1.50, 10 Dec 2026) the firmware's RAM
  shadow of the register held `0x200` after stock had run (**confirmed (radio)** for the shadow); the
  live register was not read in stock's state. **Corrected 10 Dec 2026:** earlier editions called this
  "mode and transmit, bit 0 set in SSB, cleared in FM". The traces behind that had the squelch closed,
  so FM's gate read 0 while unsquelched SSB read 1 (see [../common/links/fpga-link.md](../common/links/fpga-link.md));
- the CPLD latch at CS2 `0x08000000` rests at `0x3_` in receive, `0x39` on 2 m (**confirmed
  (radio)**, 10 Dec 2026). In traced stock E1.50, bits 0–2 follow the band, key-up steps it
  `0x39` → `0x29` → `0x28` and unkey sets `0x38`, so bit 4 is clear only while keyed. While keyed,
  the transmitting band's bit (bit 0 on 2 m) also clears; after unkey the latch returns to `0x39` about
  78 ms later, when receive is restored (**confirmed (static)**, 16 Dec 2026). Bits 0–2
  are one bit per band in use, 2 m, 70 cm and 23 cm, across MAIN and SUB: `0x39` on 2 m, `0x3a`
  on 70 cm, `0x3c` on 23 cm, and `0x3b` with MAIN and SUB on 2 m and 70 cm. Bit 3 is the DV DSP's
  sleep line (DSP_PD) and bit 5 its reset release (**confirmed (static)**, observed by traced
  execution of E1.50, 11 Dec 2026; [../common/links/fpga-link.md](../common/links/fpga-link.md)). The second
  latch, `0x08000002`, rests at `0x0b` and reads `0x0f` keyed, with `0x18`/`0x19` also seen
  (**confirmed (static)**; `0x08000002` has not been read on the radio). A change at `0x08000000`
  is therefore not by itself a transmit event: only bit 4 going clear is;
- the sub CPU on SCIF3 gets the block `05 01 01` (TX on) and `05 00 00` (off); its status poll
  `06 20` reads back `06 21` while transmitting;
- three 16-bit words go out on the port-10 serial bus (TX on `0x20`, `0x2487`, `0x164`; off
  `0x24`, `0x2687`, `0x100`), which by the nets drive the shift registers on the MAIN and PA
  units ([hardware.md](hardware.md)). These select-1 words were taken with the emulator's modelled
  speaker and SUB state; select-1's low byte follows those settings, so traced stock in 2 m FM
  with SUB off shows `0x228c` in receive and `0x208c` keyed instead. Compare like with like: see
  "Select-1 by mode, and bit 5" below and [firmware-implementation.md](firmware-implementation.md),
  "How select-1's low byte is built".

The sub CPU's part in transmit (it is told about it, and reports it) suits a housekeeping role
like the IC-705's, where the same kind of chip reports ALC and supply voltage; on the IC-9700
its sheet carries `IDLP`/`DIDL` (idling) and `SCTXI`/`SCTXS` nets near the PA-B connection
(block diagram, page 71). What it measures or switches is **not traced**.

**The port-10 word on a mode-class change.** On a change of mode class, stock firmware alters
only the **select-1 bits 7:6** of the port-10 serial word: bit 6 is set for AM, and bit 7 for
every class except SSB and AM. The remainder of the port-10 word is RF routing, front-end and
TX-related control, not mode select. Of the level channels that ride the same bus, **channel 6
(zero-based) is the RF POWER / APC set-point**: it is IC2851's Ao7 output (pin 6), the `POCV` net of
the R2A20169SA 12-channel DAC (**confirmed (manual + static)**, 16 Dec 2026; [hardware.md](hardware.md)).
The third port-10 transmit word, `0x164`, is channel 7 (drive), not channel 6, and its value depends on
calibration.
The select-1 bit assignment is from E1.50 firmware (**confirmed (static)**) and was seen on a real
IC-9700 (E1.50), 3 Dec 2026 (OpenHamShack) (**confirmed (radio)**). See [../common/hardware/peripheral-map.md](../common/hardware/peripheral-map.md)
for the port-10 bit-banged stream.

**Select-1 by mode, and bit 5 (12 Dec 2026).** Traced execution of stock E1.50 (MAIN on 2 m, SUB
off; **confirmed (static)**) refines the paragraph above without overturning the radio reading.
Stock recomputes the whole select-1 word on a mode change, so besides the mode bits 7:6 it
re-evaluates **bit 5, the ACC squelch output**, in the same write: FM `0x228c` → USB `0x222c`
changes bits 7 *and* 5. Bit 5 follows the squelch state at that moment, not the mode. The words
seen were FM and DV `0x228c`, USB and LSB `0x222c`, CW, CW-R and RTTY `0x22ac`, AM `0x226c`, and
`0x248c` for FM on 70 cm; bit 5 in these depends on the squelch. Bit 8 never set in any receive
case. Bits 0–8 never change on a band command, and bits 9–15 follow the occupied band (MDONS and
SDONS swap between 2 m and 70 cm, so they are per-band path enables, not MAIN/SUB roles); a band
SUB holds while switched off has no effect. Turning DATA on or off (D1–D3) sends **no port-10
write at all**, even in FM. Stock sends select-1 only when the computed word changes: it skips
the whole port-10 send, chip-select strobe included, when the word it wants equals the last one it
sent (check at `0x20102b98`), so USB↔LSB, CW→CW-R→RTTY and DV→FM send nothing on port 10. On a
mode change the order inside the roughly 0.9 ms burst of CS1 stores is: mute (`+0x738`), `+0x440`,
mute, `+0x444`, `+0x448`, `+0x620`, the `+0x73c` commit, the CS2 `+0xe` strobe, the select-1
latch, `+0xe` cleared, a `+0x404` pulse, `+0x73c` again, and the unmute 3–8 ms later. AM and DV
also re-latch select-4 channel 6 about 1 ms later. A band change sends select-2, then select-1
0.67 ms later, then select-4 0.81 ms later. At boot select-1 goes `0x0000` → `0x0004` → `0x028c` →
`0x228c`. Earlier in the power-on sequence, before those per-band and per-mode values are filled, a
single select-4 burst writes all twelve DAC channels (DAC0–DAC11) to zero in one job — 324 beats,
twelve 12-bit zero words, emitted MSB-first by `0x20102468` from the all-zero job at `0x20102acc`
(**confirmed (static)**) — so the slow DAC's outputs, the bias, APC, drive and fan set-points among
them ([hardware-reference.md](hardware-reference.md)), all start at zero. The 3 Dec radio reading that only bits 7:6 move between mode classes is kept as it was
recorded: it would fit a switch across which the squelch state did not change (**inferred**), and
the radio has not yet been read with bit 5 changing. On 12 Dec 2026 an OpenHamShack image read stock's
select-1 shadow as `0x228c` with the radio in FM, which matches the FM row (**confirmed (radio)**;
[firmware.md](firmware.md)).

## Audio between the FPGA and the CPU

One I²S bus family (MCLK, BCLK, FRM) runs from the FPGA to the CPU, the codecs and the DV DSP,
and **the FPGA is master**. The service manual's net names say which way each stream goes:
`DX_*` come out of the FPGA, `DR_*` go into it.

| Stream | Nets | Between the FPGA and |
|---|---|---|
| RX audio, recorder, per-mode demodulator output, microphone, IF | DX_AF, DX_REC, DX_FMT, DX_MIC, DX_IF | the main CPU |
| TX modulation, playback | DR_MOD, DR_PLY | the main CPU |
| DV voice and modem | DX_DVTX, DX_DVRX, DR_DVTX, DR_DVRX | the DV DSP only |
| USB, ACC, AF out, AGC, ACC modulation | DX_USB, DX_ACC, DX_AFO, DX_AGC, DR_AMOD | the codecs |

The main CPU's side, from the firmware (E1.50) with the emulator: five SSIF channels, all as
**slaves**, 32-bit slots carrying 24-bit left-justified samples (the firmware uses the top 16
bits), a 96 kHz I²S frame with each 48 kHz sample spread over two frames, moved by seven
continuous DMA channels in 0.75 ms blocks of 36 samples, and handled from the 250 µs tick rather
than by interrupt.

The audio DMA was watched directly on a real IC-9700 (E1.50), 2 Dec 2026 (OpenHamShack). The
DMAC clears each channel's `CHCFG.REN` at every half-buffer end, so the firmware re-arms each
audio half as it completes; that per-half re-arming is how these channels stay continuous
(**confirmed (radio)**). The same session read which word of the 96 kHz frame each interface
uses: **SSIF1 and SSIF3 take the odd words only, SSIF5 the even words only**, with **SSIF3's
frame rate 96 kHz** (**confirmed (radio)**).

| SSIF | Direction | DMA | Signal | Stock consumer or source |
|---|---|---|---|---|
| 0 | RX | ch3 | DX_AF, IC101 B22/P2_10 | MAIN/SUB AF to the LAN sender when LAN AF/IF select is 0 |
| 0 | TX | ch4 | DR_MOD, IC101 E19/P2_11 | Mono modulation audio, selected from playback, LAN or silence |
| 1 | RX | ch5 | DX_REC, IC101 D22/P10_14 | MAIN/SUB audio to the recorder |
| 3 | RX | ch8 | DX_IF, IC101 G19/P4_14 | MAIN/SUB IF to the LAN sender when LAN AF/IF select is 1 |
| 3 | TX | ch9 | DR_PLY | 16 kHz stereo playback |
| 4 | RX | ch11 | DX_MIC, IC101 Y2/P8_14 | Mono microphone-side samples for recording and peak metering |
| 5 | RX | ch12 | DX_FMT, IC101 E20/P2_6 | MAIN/SUB demodulator stream to the tone-squelch queues; the RTTY *characters* are decoded elsewhere in software from CPLD bits, and the RTTY *tuning display* is a separate audio path (see "Disagreements") |

The service drawing identifies the listed Main CPU pads and the DX_/DR_ signal nets. The stock E1.50 initializer at `0x200e5a3c` was replayed against synthetic
MMIO. For P2_6, port bit 6 of `0xfcfe3508`, `0xfcfe3608`, and `0xfcfe3a08` becomes
`1,1,0`, selecting alternative 4, `SSIRxD5`. It sets P4_14, P8_14 and P10_14 to
alternatives 6, 8 and 2. At `0xe820975c` the initializer writes clock routing `0x4501`,
so the five interfaces share P2_8/P2_9's bit and word clocks. The separate DMA initializer
at `0x200e5d0c` puts request `0xf6` at the channel-12 selector `0xfcfe1018`. It configures
source `0xe820d81c` (SSIF5 RDR), 576 bytes per DMA completion, and alternating destinations
`0x204ad3c0` and `0x204ad600`. This closes the pin-to-buffer mapping.
[Renesas RZ/A1H pin functions](https://www.renesas.com/en/document/dst/rza1h-group-rza1m-group-datasheet)

The three-row order table at `0x2030e868` is `00 00 00 / 00 03 00 / 00 03 00`.
SSIF5 always consumes byte zero, which is zero in every row. The stock `0x200e7654`
queue assignment therefore keeps word 0 as MAIN and word 1 as SUB in all three
order states. Lane swaps on other audio paths do not turn this into an I/Q pair.
"LAN Output Select" (CI-V `1A 05 0110`, RAM `0x20481235`, callback `0x200e4274`) only chooses
which SSIF stream the LAN audio pump copies — SSIF0 `DX_AF` at `0x200e6de0` or SSIF3 `DX_IF` at
`0x200e72a4`; it writes nothing to the FPGA (CS1) or the CPLD, and `DX_IF` runs all the time (MAIN
in word 0, SUB in word 1) whatever the setting (**confirmed (static)**, the firmware study). Under
default AF the two channels are the two receivers; with IF selected the source is the physical
`DX_IF` line.

What that IF line carries has now been **measured on a real radio** (OpenHamShack project,
28–29 Nov 2026): over the LAN with IF selected it is 48 kHz 16-bit
stereo, and analytic IQ taken from a 7.6–16.4 kHz band-pass of it decoded off-air C4FM **byte-exact**
(0 of 1680 bytes wrong) — so the LAN IF output is a genuine ~12 kHz IF usable for a software
decoder, not merely AF (**confirmed (radio)** for the decode; the IF's true 3 dB width and its
position relative to the IF filter and AGC are **not yet measured**). The **USB** AF/IF switch must
sit inside the FPGA/codec chain rather than the ARM, because the PCM2901 is reached by
an **analogue** path, not a direct FPGA I²S feed: per the service manual it is an ordinary USB
sound chip digitising analogue AF/IF that the FPGA/CODEC chain has already selected and converted,
so the AF/IF *selection* is still upstream in the FPGA but the PCM2901 is not on the I²S hub. The
exact switch point is **not traced** here (**confirmed (manual)** for the analogue feed). [Icom command mapping](civ-commands.md)

Where `DX_IF` and `DX_AF` leave the FPGA is now traced structurally (OpenHamShack project, 30 Nov
2026 (inverter-aware netlist decode)):
**`DX_IF` leaves on ball E10 from `MLAB.046.103.2:FFB0`, and `DX_AF` is the other half of the same
cell, on ball H9.** The final mux there selects a shift stage or two parallel families (word 0 =
MAIN, word 1 = SUB), which matches the LAN-side reading that `DX_IF` always runs with MAIN in word 0
and SUB in word 1. The upstream mixer tap feeding that cell is **unresolved** (**confirmed
(structural)** for the ball origin; the upstream tap open).

The other codecs: the PCM2901 (IC1531) is the USB audio device the PC sees; the PCM1681 (IC2001,
eight-channel DAC) and PCM1802 (IC2101, stereo ADC) sit on the same I²S bus on the audio sheet
(page 80). Their roles, by part and by the block diagram's low-pass filters after the DAC (15 kHz,
45 kHz), are analogue outputs (speakers, phones, [ACC] AF/IF) and the microphone and [ACC] MOD
inputs (**inferred**; not traced pin by pin).

**Squelch is done on the main CPU, in software.** On a real IC-9700 (E1.50), 2 Dec 2026
(OpenHamShack), the mute was observed to be the MAIN audio gate rather than anything inside the
FPGA: bits 0 and 8 of the gate word open and close the MAIN receive audio (**confirmed (radio)**).

**The AF level is a main-CPU byte.** MAIN AF level is the byte at `0x2041061c` and SUB AF level at
`0x2041061d`, each 0–255 on the same scale CI-V `14 01` reports. The value tracks the front-unit
AF knob byte (which reads `0x02`–`0xFC` on silicon, not the full 0–255 span), with a ±10 "unhold"
dead-band applied while the knob is held. The two level addresses are from E1.50 firmware
(**confirmed (static)**); the knob byte's `0x02`–`0xFC` range was read on a real IC-9700 (E1.50),
3 Dec 2026 (OpenHamShack) (**confirmed (radio)**). The knob itself is register `0x1C` (MAIN) /
`0x1E` (SUB) of the front-panel register file ([front-panel.md](front-panel.md)).

**The Vd and Id meters come from the main CPU's own RZ/A1 on-chip ADC**, not the FPGA or the sub
CPU. `adc_start` (`0x200fb994`) writes `ADCSR` (`0xE8005860`) = `0x20BF` once at boot (MDS = 111,
read as a continuous scan of AN0–7, **inferred**); after that `hw_status_tick` (near `0x201019ac`)
only reads the result registers:

- **Vd** = `ADDRB` (`0xE8005802`, AN1), the top 10 bits (`>> 6`), stored at `radio_state + 0x562`;
  meter 4 (`0x20099ef4`) maps 0 → 0, 543 → 910, 869 → 16383, and it is smoothed (it moves only on a
  change of ≥ 50, in steps of 49). Volts per count is uncalibrated (about 18.4 mV/count,
  **inferred**).
- **Id** = `ADDRC` (`0xE8005804`, AN2), 12 bits (`>> 4`), stored at `+0x560`; meter 5 (`0x2009acd4`)
  shows the raw value × 4, peak-held.
- **Po, reflected power and ALC** are `ADDRD`/`E`/`G`, read only during transmit.

The channels actually read are **AN1 (Vd), AN2 (Id), AN3, AN4 and AN6** (E1.50 code). Tuning does
**not** reach the FPGA or any synthesiser from the main CPU at all: it goes only to the sub CPU,
which sends 5-byte per-receiver frequency records over its own USART1. What consumes them is **not**
an analogue PLL on 144/430 (those bands are direct-sampled, and the 1200 MHz LMX2581's LOs are
fixed), so the records **most likely set the FPGA's DDC NCO** (**inferred**); the applied MAIN
frequency reads back at CS1 `+0x720` on silicon, which fits. The record's form is now read from
the sub CPU's own code (**confirmed (static)**, observed by traced execution of E1.50 and SUB
V2.10, 11 Dec 2026): one receiver byte (MAIN or SUB), then the frequency in **hertz as a 32-bit
big-endian integer**. USART1 runs **synchronous and transmit-only** (CK on PA8, TX on PA9), with
BRR `0x10`, so 3 Mbit/s from 48 MHz. When the whole board was traced, the system soft CPU published
the same hertz values at mailbox X `+0x720` (MAIN) and `+0x724` (SUB) and retuned its two receiver
instances. That supports the NCO reading, but the wiring from the sub CPU into the FPGA was a
model there, so the reading stays **inferred**. Across band changes (145, 435 and 1296 MHz),
exchange, dual watch, select, scope and mode steps, DV included, the sub CPU changed **no** pin or
peripheral configuration, only the USART1 record: band switching is not done by the sub CPU's
GPIO. And
there is **no temperature compensation anywhere** in E1.50 — the temperature sensors have a single
reader, and the fan is held off below a raw reading of 138 (all static, from E1.50 code; not yet
checked on silicon; OpenHamShack).

This is read from E1.50 code and **not yet freshness-checked on silicon** (**confirmed (static)**;
the mV/count scale **inferred**). The continuous scan, previously inferred, is now observed: the
single write ADCSR = `0x20BF` sets ADST with MDS = `111`, Renesas's scan mode over AN0–AN7, which
repeats until ADST is cleared (**confirmed (static)**, observed by traced execution of E1.50,
11 Dec 2026; RZ/A1H hardware manual R01UH0403EJ0700 Rev. 7.00, §27.3, ADCSR, pp. 27-8 to 27-9). (The sub-CPU status mirror's reply
values 1–3 have no reader in E1.50.)

## The spectrum scope

The scope is computed in the FPGA. Two scope units sit in the CS1 window at `+0x800` (MAIN) and
`+0xc00` (SUB, inferred from the layout), inside **mailbox R2** (`+0x800`–`+0xFFF`), the DSP soft
CPU's interface ([firmware.md](firmware.md)). The CPU writes a request at `+0xc`, waits for its
echo in the status word at `+0x10`, then DMA channel 1 copies 0x1dc bytes from `+0x40`; the
firmware keeps **475 points**, adds the reference-level offset and clamps each to 0–160. On the
FPGA side it is the **DSP Nios II** that services the two R2 scope units — a request at `+0x0c`, a
response at `+0x10` and 475 bytes at `+0x40`, the same figures the ARM reader uses (OpenHamShack
project, 30 Nov 2026 (inverter-aware netlist decode),
internal analysis notes, **confirmed (static)**). That is exactly the CI-V `27 00`
waveform format (475 points, amplitude 0–160; see [civ.md](civ.md)), so the radio sends the FPGA's
sweep almost as it arrives.

The scope's control and its bin-to-frequency mapping were read on a real IC-9700 (E1.50),
2–3 Dec 2026 (OpenHamShack). The scope control word's low byte must be `0x28` before the FPGA
returns levels. The scope centre **follows the receiver's tuned frequency** (via the LO): on
3 Dec a 144.4815 MHz USB beacon moved 5 kHz on the scope with each 5 kHz tuning step
(**confirmed (radio)**; an earlier "does not follow" reading of 2 Dec was a run that never actually
retuned, now retracted). A bin maps to frequency as **centre + (bin − 237) × 200 kHz / 475**, where
`centre` is the current tuned centre; this was measured at the 200 kHz span (475 bins) and has not
been re-measured at other spans.

## D-STAR (DV) and DD

The DV DSP (IC502, C5517) holds the AMBE vocoder and the GMSK modem in software: two copies of
one vocoder library sit in its program, unchanged from 1.02 to 1.50, and no DVSI chip is on the
board. All 25 sections of the 1.50 DV-DSP image now disassemble with TI's `dis55` (verified
address-correct, ELF entry byte `0xA9AC`; 84dcd99). Its voice and modem samples go to and from the FPGA over their own I²S lines, so **the
main CPU never sees DV audio**: it sends the DSP settings and D-STAR frames (14-byte DV data
frames in two eight-deep queues) over RSPI0, and gets status back. The DSP runs from a 12.288
MHz core clock from the clock generator. The link and boot are in
[../common/links/dsp-protocol.md](../common/links/dsp-protocol.md); the image in
[firmware.md](firmware.md).

DD (128 kbit/s data, 1200 MHz only, with Ethernet access) is specified at a 300 kHz channel, and
the IC-9700 has it: the manuals give it a chapter, and the main image holds its menu strings
("DD Repeater", "MY CALL SIGN (DD)"). The main CPU runs DD over **SCIF6**. For transmit this is
**confirmed (static)**: stock sets SCIF6 clock-synchronous on an external clock from the FPGA
(`SCSMR` = `0x80`, code at `0x2022dc24`) and sends the DD bits as SCIF6 transmit data, `DD_DOUT`,
clocked by the FPGA's `DD_CLK`, with the nets from the service manual
([firmware-implementation.md](firmware-implementation.md), "Signal path and modulation source").
The receive direction, the FPGA driving SCIF6 with the DD GMSK decisions on `DD_DIN` (P11_2), is
still **reported**, not traced; what consumes the received bytes, and what moves frames between
SCIF6 and the LAN, are **unknown**. This **supersedes** the earlier guess that the DD modem sat in
the FPGA plus the Ethernet driver; the firmware study had found no DD data
path to the DV DSP or the FPGA (icom-emu `machines/ic9700/notes/firmware/09-dstar-dvdsp.md`,
`10-network.md`, synthesis notes). One of its documents first concluded from the missing path that
the IC-9700 has no DD mode; the synthesis corrected that, and this page never said it. See
[open-questions.md](open-questions.md).

## Consequences for data modes

- **No flat 9600 bit/s path on stock firmware.** Switching FM to FM-D sends nothing to the
  FPGA, the sub CPU, the port-10 bus or the DV DSP; only main-side state changes (most likely the
  choice of modulator input). The firmware's "9600" strings are CI-V, GPS, RTTY and DV baud
  rates. A 9600 bit/s packet path would have to be built in the FPGA, or accepted through the
  existing FM filters (see claim 27 in [open-questions.md](open-questions.md)).
- **USB and FM differ by one FPGA bit and one serial word, plus the mode words.** USB to FM
  writes `+0x738` from 1 to 0 (bit 0 is MAIN's audio gate: open in unsquelched SSB, closed in FM with the squelch shut) and changes the port-10 word `0x2627` to
  `0x2687` (emulator words with its modelled speaker and SUB state; the 12 Dec per-mode words are
  USB `0x222c` and FM `0x228c`, see "Select-1 by mode, and bit 5" and
  [firmware-implementation.md](firmware-implementation.md), "How select-1's low byte is built"). The passband and processing words (`+0x440`/`+0x444`) change too. Their values for
  each mode were read on a real radio, and an OpenHamShack build has received SSB on silicon with
  them: see [firmware.md](firmware.md), "MAIN's mode words".
- **An app's audio is 48 kHz, filtered and demodulated.** SQ6EMM's ICAP runtime decimates the
  SSIF1 stream 6:1 to 8 kHz with a 96-tap FIR, and feeds transmit audio back through the LAN-audio
  source into SSIF0 TX. See [../common/modding/sq6emm.md](../common/modding/sq6emm.md).
- **No raw I/Q leaves the FPGA over the CPU bus.** The structural FPGA trace finds the CS1
  mailboxes fed only from the DSP-domain processing chain (the shortest ADC-to-mailbox path is
  38+ cells), with no route carrying unprocessed samples to the bus. So the absence of an I/Q
  stream in the firmware is not only a software choice: the hardware has no raw-sample path to the
  CPU, and raw I/Q cannot be taken off this radio over CS1 (OpenHamShack project, 30 Nov 2026).
  A later bounded static search reinforces this from the other side: there is **no ADC, mixer-IQ or
  IF copy** into mailbox X or R2, and **no code loader** for either soft CPU (their code lives only
  in the bitstream) (OpenHamShack project, 30 Nov 2026 (static analysis),
  internal analysis notes). See [firmware.md](firmware.md), "The CS1 window structure and
  the FPGA bulk-DMA path".

## Disagreements and open points

- **RTTY decode source (resolved, 4 Dec 2026).** RTTY is a **software** decode, not a
  `DX_FMT`/SSIF5 hardware consumer. The **characters** come from two CPLD `CS2 +4` bits — bit 2
  MAIN (`0x200fbf3c`), bit 3 SUB (`0x200fbf80`), the FPGA's hard-decision mark/space outputs
  (**inferred** for the mark/space role) — read through a software UART (`0x200fbd6c`) at **45.45
  Bd** (MTU1 1 ms tick: 33 ticks to the first sample, 22 ticks per bit, five LSB-first bits and a
  checked stop), gated on processing case 4/5 (RTTY / RTTY-R, from CS1 `+444`/`+544` bits 15:8) at
  `0x200fc060`; decoded characters drain through a ring buffer to the text display. Two independent
  firmware studies agree on this (**confirmed (static)**). The RTTY **tuning display** (FFT /
  indicator) is a *separate* path driven by demodulated audio — a task near `0x20055d00` reads
  recorder-queue samples ("copy 36 samples of the selected channel", `0x20055e94`); whether that
  audio is `DX_FMT` or the recorder stream (DX_REC) is a minor open detail.
- **USB codec feed (4 Dec 2026).** An earlier note had the PCM2901 (IC1531) fed digitally by the
  FPGA; the service manual shows it reached by an **analogue** path (it is a plain USB sound chip),
  so the AF/IF selection is upstream in the FPGA/CODEC chain and the PCM2901 is not on the I²S hub.
  The analogue feed is **confirmed (manual)**; the exact switch point is still untraced.
- **Which clock goes where.** The block diagram's frequency labels sit beside several loads on a
  rotated page; the ADC = 196.608 MHz and DAC = 1179.648 MHz pairings follow the "For ADC/DAC
  Sampling Clock" captions, but the ADC's clock pin has not been followed on the schematic
  (the ADC itself is not on a text-searchable sheet). The clock sheet (sheet 10-13, PDF page 86)
  does settle the slower clocks: X8601 is halved by IC8692 to 24.576 MHz for the AD9518 and, through
  IC8693, for `FPCK`, and halved again to 12.288 MHz for `DVCK` (**confirmed (manual)**; `FPCK` =
  24.576 MHz **inferred** from the wiring; [hardware.md](hardware.md), "Clocks").
- **ADC channels.** One per receiver, or one for 144/430 MHz and one for the 1.2 GHz IF:
  not traced.
- **DX_FMT filtering.** SSIF5 receives DX_FMT on P2_6 and feeds the stock tone-squelch
  consumers. The RTTY *character* decode is a separate software path reading CPLD bits, not DX_FMT
  (see below). Passband, de-emphasis, usable deviation range and behavior across mode settings
  still require signal-level measurement.
- **Scope unit 1 = SUB** is inferred; only MAIN has been driven in the emulator.
- **VDC5 plane blending (confirmed (radio)).** On a plane stacked above the panel plane,
  `AB1 = 0` shows the **background colour (black)** over that plane rather than transparency.
  Reasoned first from the black panel and the manual's DISP_SEL encoding, it was proven on a
  real IC-9700 (E1.50), 2 Dec 2026 (OpenHamShack) (**confirmed (radio)**). A second radio session
  (a real IC-9700 (E1.50), 3 Dec 2026 (OpenHamShack)) refines what `AB1` does above the content:
  at hand-over GR3 and OIR sit with `AB1 = 0` and `0×0` windows, and `AB1 = 0` ("background") above
  the content **blanks the whole panel regardless of the window**, while `AB1 = 1` ("lower layer")
  is pass-through. So the bit is not a per-window transparency flag: `0` fills, `1` lets the layer
  below through (**confirmed (radio)**).
  **What stock itself sets (12 Dec 2026).** The `AB1 = 0` above was read after OpenHamShack's code
  had taken over, not in stock's own state. Traced execution of stock E1.50 shows stock writing GR3
  only at initialisation, GR3_UPDATE (`0xfcff7780`) and then **GR3_AB1 (`0xfcff77a0`) from 0 to 1**
  (DISP_SEL = lower layer, pass-through), and never giving GR3 a frame base (**confirmed
  (static)**). Run the same way, OpenHamShack's current loader takes over with GR3 at `AB1 = 1`,
  its FLM2 = 0 and its FLM3 = `0x03c00000`, and its quiesce then sets all four planes to
  DISP_SEL = 1 (**confirmed (static)**). The two readings do not contradict each other: stock's own
  value is 1, and the radio's 0 on 3 Dec was what an older OpenHamShack hand-over left. Which code
  wrote that 0 has not been traced. The radio findings above (that `0` fills and `1` passes
  through) stand.
- **The receive filters are rebuilt, not banked** (see "Receive" above): a static read finds stock
  recomputing each filter's coefficient records from the mode/filter/PBT/width words rather than
  selecting a fixed bank, so there is no fixed bank count to fit; what is left open is the fabric's
  tap count and decimation, and the FM FIL2/FIL3 and RTTY-R FIL2/FIL3 passband words. The 1.24
  "1.2 GHz transmit quality" fix (FPGA only, 3.24 → 3.25) has not been located in the bitstream,
  because the intermediate versions were not decoded.
- **The FPGA↔M10K layout** was tested with one-block Quartus Lite 23.1 reference ROMs.
  Widths 1, 5, 10, 20 and 40 were recovered. Width 10 uses swapped address lanes and width 5
  uses the solved column mapping. The width-2 blocks in FPGA 3.27 have no initial contents
  and this design uses no width-40 blocks. The remaining work is tracing FIR use and fitting
  passbands; the two soft CPUs' instruction data has since been de-interleaved and disassembled
  (Nios II, confirmed — see below).
- **FPGA 3.25→3.27 changes embedded memory.** The earlier comparison found identical logic and
  routing and changed contents in 137 of 816 M10K blocks. Of these, 136 belong to the 224
  width-one blocks now resolved as two soft CPUs (corrected 30 Nov 2026; next point).
  [Firmware audit](firmware.md#current-release-and-complete-file-map)
- **One soft CPU or two (corrected 30 Nov 2026).** Earlier text here and on
  [firmware.md](firmware.md) and [../common/links/fpga-link.md](../common/links/fpga-link.md) read
  the 224 width-one M10K blocks as a single soft processor. Two independent structural traces — the
  OpenHamShack project (30 Nov 2026) and the 9700 Emulator session
  against the 3.27 bitstream (icom-emu `main` f9af9de) — resolve them as **two** soft CPUs: a
  system-clock-domain core of 5×32 bits (160 blocks, bank mux CMUXHG.121.056.0) and a
  DSP-clock-domain core of 2×32 bits (64 blocks, bank mux CMUXVG.058.000.2) — 7×32 in all, with 32
  per-bit bank muxes per CPU. The organisation is understood, and both cores have since been
  **disassembled as Nios II** (confirmed; see the next two points). A later check
  corrected an earlier "shared 13-bit port-B address, port A split 160/64" reading: an independent review, 30 Nov 2026 (via OpenHamShack), and the 9700 Emulator session (icom-emu `main`
  3523643, retracting its own earlier claim), find port B unrouted on all 224 blocks, each a
  writable 32-bit RAM lane (12 ADDRA, DATAAIN.0/WREN write, DATAAOUT.0 read); grouping by
  write-enable gives seven banks of 32 — five system-clock and two DSP-clock, the 160/64 split
  mapping onto the CMUXHG/CMUXVG clocks — so the cores are writable RAMs, 5×32 + 2×32 (for example
  `M10K.025.072`). The split stands (confirmed, structural, two traces); whether the lanes are
  written at run time is unproven.
- **Soft-CPU write ports, bank roles, addressing and ISA (strengthened/confirmed 30 Nov 2026).** A
  further structural trace (OpenHamShack project, 30 Nov 2026 (structural trace),
  internal analysis notes) and the 9700 Emulator session (icom-emu `main` 4342f78) add
  to the two-core reading above. Each program-RAM set is **written only by its own processor's
  memory bus** — there is no direct ARM, IC331 or cross-CPU write port. Counting the erased lanes
  too, the fabric carries **8 system-clock + 4 DSP-clock read banks**; the initialised ones are 5 +
  2, by role the **system** CPU's code sets 0/1/2 and data sets 3/4 and the **DSP** CPU's code set 0
  and data set 2. `DATAAIN.4`, shared across all lanes, is **very likely address bit 12** in width-1
  mode (8,192 positions, **inferred**). The ISA is now **confirmed Nios II**: OpenHamShack's
  reassembly found hundreds of exact Nios II `ret`/`nop` encodings, and the Emulator session
  de-interleaved both cores through OpenHamShack's lane map and disassembled them with
  `nios2-elf-objdump` to clean, coherent Nios II, reproducing those `ret`/`nop` counts exactly.
  Still open: the loaded `.data` placement, and the mailbox-vs-IQ register identities in the `0x81xx`
  MMIO window.
- **What the 3.25→3.27 FPGA update changed: a relink, not a rewrite (corrected 30 Nov 2026).**
  Earlier text (above, and on [firmware.md](firmware.md) and
  [../common/links/fpga-link.md](../common/links/fpga-link.md)) said the 3.25→3.27 step was a
  **near-total rewrite of the system Nios II core's firmware** (FPGA 1.07→1.08). That was a misread:
  an earlier same-index word diff did not account for a 12-byte shift. 3.27 **deletes one
  3-instruction call** (3.25 `0x010081dc`–`0x010081e7`, to helper `0x01007ca8` with argument 3) in
  the per-receiver TX/RX state-transition routine `0x01007e24` (off the `+0x738` poller), and the
  rest shifts down 12 bytes and is relinked (1,019 call/jump relocations, 510 address
  constructions, 141 pointers, zero unexplained; two independent diffs agree). The 136 changed
  blocks are the system core's, but the change is **one deleted call and a relink**, not a rewrite;
  the deleted call pulsed a receiver-processing control bit (reset-like, **inferred**), and the
  **DSP core is byte-identical** (OpenHamShack project, 30 Nov 2026 (static analysis),
  internal analysis notes, and the 9700 Emulator session's
  re-diff, icom-emu `main` db2a808; **confirmed (disassembly, two independent diffs)**).
- **The ADC channel and bit mapping (resolved 30 Nov 2026).** Earlier text here read the ADC's
  arrival at the FPGA as "13 LVDS pairs — 12 data plus overflow", implying one 12-bit channel, and
  a first review qualified that to "about six pairs per channel" pending the schematic. A
  later structural trace (OpenHamShack project, 30 Nov 2026 (structural trace),
  internal analysis notes) resolves it: **all fifteen LTC2156-14 LVDS pairs are captured** —
  channel A on ADDA00–ADDA06 (seven pairs), channel B on ADDB00–ADDB06 (seven pairs) and the
  overflow pair — with both DDR outputs routed, so **both channels arrive at the full 14 bits**. The
  ball names (overflow Y14/Y15, ADCLK N9/P9, FPCK W16/V16, REF10M M9) stand. The ADC channel and bit
  mapping is now **confirmed (structural)**; the only caveat is that the pair-to-bit numbering
  follows the net suffixes and the IC7501 pin drawing was not checked.
- **The sub CPU's reply size: 58 bytes first, then 9 (11 Dec 2026).** The firmware study gives a
  52-byte reply. Traced execution of the sub CPU's own code shows its first reply DMA as 58 bytes
  and later replies as 9; the reply timer for that first reply was 514 µs, which is 8 × 58 + 50
  by the 8N + 50 µs rule read on the radio. These pages follow the traced figure, as
  [front-panel.md](front-panel.md) does; the study's 52 is kept as the earlier reading, and
  framing or padding may account for the difference. The reply has not been captured on a radio.
- **The sub CPU's measurements** (idling current, ALC, supply?) are not traced. The firmware
  study reads its reply (52 bytes in its reading; 58 traced, above) as carrying versions, analogue values and the PA temperatures,
  and the frequency as going *to* it, as packed BCD in a 19-byte block of which only the changed
  span is sent: the frequency never reaches an FPGA receiver register, and only the scope's
  centre in the FPGA follows it (study 08, **confirmed (static)**). Whether the sub CPU also sets
  the receivers' digital NCO is open.
- **Where the AF processing lives.** The study's top-ranked open question: one part reads
  filters, NR, AGC and PBT as FPGA parameters in the main CPU's hardware structure, another saw none
  of them change an FPGA register in the emulator, even with the FPGA's commit handshake forced
  ([open-questions.md](open-questions.md), study question 1). The 30 Nov 2026 parameter-protocol
  reading ([firmware.md](firmware.md), "The ARM ↔ soft-CPU parameter protocol") fits the first
  view: the ARM writes passband and coefficient builders (`+0x440`/`+0x540`) and mode-dependent
  processing (`+0x444`/`+0x544`) as mailbox-X parameter words that the system soft CPU acts on —
  though which FPGA filter each word drives is still untraced. A separate reading instead places
  demodulation, selectivity, AGC and the digital-mode modulator **upstream — in the ARM and the
  C5517/DSP, with the fabric not shaping deviation**; this may describe the digital-voice/C5517
  path rather than contradict the analogue AGC/NR/NB/notch picture above, and the two were not
  reconciled.
- **DX_IF/DX_AF cell and its upstream tap (new 30 Nov 2026).** `DX_IF` leaves the FPGA on ball E10
  from `MLAB.046.103.2:FFB0` and `DX_AF` is the other half of that cell (ball H9); the final mux
  selects a shift stage or two parallel families (word 0 MAIN, word 1 SUB). The ball origin is
  confirmed (structural); the upstream mixer tap feeding the cell is open (OpenHamShack project,
  30 Nov 2026).
- **The DD data path — SCIF6 (reported 4 Dec 2026; transmit confirmed since).** The DD
  (128 kbit/s) data path was **reported** on **SCIF6** on 4 Dec: the FPGA drives SCIF6 with the
  DD GMSK decisions (DD_DIN on P11_2, DD_CLK on P11_0), and the main CPU runs DD over SCIF6. The
  transmit half is now **confirmed (static)** from stock's SCIF6 set-up and transmit service
  (`0x2022dc24`; [firmware-implementation.md](firmware-implementation.md)); the receive half is
  now traced too: the main CPU demodulates DD itself and forwards it to the Ethernet driver
  (**confirmed (static)**; see firmware.md, "Inside the main image"). It supersedes the earlier
  "FPGA plus the Ethernet driver" guess. See "D-STAR (DV) and DD" above and
  [open-questions.md](open-questions.md).
- **Port-10 level channel 6 (softened, 4 Dec 2026).** The "level channel 6 = RF POWER / APC
  setpoint" role is an emulator reading and is now marked **reported**, to be checked against the
  service manual's Ao1–12 net list for IC2851 (the R2A20169SA 12-channel DAC). The select-1 bit
  assignment (bits 7:6) is unaffected. **Resolved 16 Dec 2026:** channel 6 is Ao7 (pin 6), `POCV`,
  confirmed against the service manual and the code.
- **The 1200 MHz PLL reference (disputed 4 Dec 2026, resolved from the firmware).** Both 24.576 MHz
  over LVDS and 196.608 MHz appear on the service-manual block diagram; stock programs the LMX2581
  from `DCREF` at 196.608 MHz, with three fixed profiles (**confirmed (static)**, one source;
  [hardware-reference.md](hardware-reference.md)). Corrected 25 Dec 2026: earlier versions left
  the 24.576 MHz feed's load and the AD9518's own reference **unknown**. The clock sheet (sheet
  10-13, PDF page 86) shows both: the AD9518 takes 24.576 MHz from the reference ÷ 2, and the
  24.576 MHz LVDS feed is `FPCK` to the FPGA ([hardware.md](hardware.md), "Disagreements").

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| RF direct sampling 144/430; IF sampling 1200; IF ranges per version | IC-9700 Service Manual S-15513XZ-C1 (March 2019), specifications (PDF page 6) | confirmed |
| Modulation methods | SM specifications (PDF page 5) | confirmed |
| ADC, DAC, clock generator, mixer, PLL parts | SM parts lists (PDF pages 22, 38) | confirmed |
| DAC 1179.648 MHz; ADC 196.608 MHz; 24.576 MHz LVDS; DV DSP 12.288 MHz | SM block diagram (PDF page 70), word positions | confirmed (labels); pairing inferred |
| AD9518 reference 24.576 MHz (X8601 ÷ 2 by IC8692); the 24.576 MHz LVDS feed is `FPCK` (IC8693); `DVCK` 12.288 MHz | IC-9700 Service Manual, sheet 10-13, PDF page 86 | confirmed (manual); `FPCK` = 24.576 MHz inferred from the wiring |
| LMX2581 programmed from `DCREF`, 196.608 MHz, three fixed profiles | E1.50 firmware, one source ([hardware-reference.md](hardware-reference.md)) | confirmed (static) |
| DAC output ranges incl. 12IF 305.632–365.632 MHz | SM block diagram (PDF page 70) | confirmed (label); "TX IF" reading inferred |
| Nyquist-zone table | arithmetic on the figures above (this page) | inferred |
| FPGA tables (NCO, FIR, log), soft CPU | icom-emu `machines/ic9700/notes/dsp-fpga-images.md` (FPGA) | confirmed (sine table; the soft CPU, now two Nios II cores, as in the row on them below); inferred (the other tables) |
| No IF DSP; processing in the FPGA | SM parts list (PDF page 22); internal reverse-engineering notes | confirmed (parts); inferred (where) |
| DX_/DR_ nets and their ends | SM CPU sheet (PDF page 74), DV-DSP sheet (PDF page 76), audio sheet (PDF page 80), FPGA sheet (PDF page 85); `CUSTOM-FW.md` §1.3 | confirmed (nets); roles inferred |
| SSIF set-up, slave mode, 96 kHz frames, seven DMA channels, handlers | icom-emu `machines/ic9700/notes/audio-path.md` §1–§2 | confirmed (static + emulator) |
| SSIF1 = MAIN/SUB AF, SSIF0 TX = modulation | `audio-path.md` §2, §5; ICAP hook sites in `CUSTOM-FW.md` §2.2–2.3 | confirmed (static), roles strong |
| Pin alternatives, shared clocks and DMA12 path | Service Manual MAIN 1/13 (PDF page 74), MAIN 12/13 (PDF page 85), Renesas pin table and stock init replay at `0x200e5a3c` / `0x200e5d0c` | confirmed (firmware and schematic) |
| SSIF5 keeps receiver order while LAN AF/IF changes input stream | E1.50 table `0x2030e868`, SSIF5 at `0x200e7654`, LAN source tests at `0x200e6de0` / `0x200e72a4` | confirmed (static) |
| LAN Output Select (`1A 05 0110`, `0x20481235`, callback `0x200e4274`) only picks SSIF0 `DX_AF` vs SSIF3 `DX_IF`; writes nothing to CS1/CPLD; `DX_IF` always runs (MAIN word 0, SUB word 1) | OpenHamShack project, 30 Nov 2026 (firmware study) | confirmed (static) |
| IC-9700 RTTY characters decoded in software from two CPLD `CS2 +4` bits (bit 2 MAIN `0x200fbf3c`, bit 3 SUB `0x200fbf80`) via a Baudot software UART (`0x200fbd6c`) at 45.45 Bd (MTU1 1 ms tick; 33 ticks to first sample, 22 ticks/bit, 5 LSB-first bits + checked stop), gated on case 4/5 (CS1 `+444`/`+544` bits 15:8, `0x200fc060`); the RTTY tuning display is a separate audio path (task near `0x20055d00`, recorder-queue samples) | E1.50 firmware (two independent static readings) | confirmed (static); the two CPLD bits as FPGA mark/space inferred; the tuning-display audio source (DX_FMT vs DX_REC) a minor open detail |
| LAN IF output is a real ~12 kHz IF: 48 kHz 16-bit stereo, analytic IQ (7.6–16.4 kHz band-pass) decoded off-air C4FM byte-exact (0/1680) | OpenHamShack project, 28–29 Nov 2026, real IC-9700 over LAN | confirmed (radio); IF 3 dB width and position vs IF filter/AGC not measured |
| LAN "I/Q" is MAIN/SUB audio | IC-9700 session test results, 22 Nov 2026, claim 6 | confirmed (static) |
| Scope units, 475 points, 0–160 clamp | `audio-path.md` §3; `machines/ic9700/notes/bring-up.md` gate 17 and "CS1 block" | confirmed (static); unit 1 = SUB inferred |
| TX traffic: `+0x738`, SCIF3 blocks, port-10 words; FM-D sends nothing | `machines/ic9700/notes/bring-up.md` gate 23 | confirmed (emulator) |
| DV DSP: vocoder library, DV frame queues | `dsp-fpga-images.md` (DV DSP); `bring-up.md` gate 25 | confirmed (decode, emulator); "AMBE" inferred |
| DD exists; strings present; a candidate data path reported on SCIF6 (FPGA → SCIF6, DD_DIN P11_2, DD_CLK P11_0; main CPU runs DD over SCIF6), superseding the FPGA+Ethernet guess | `firmware/README.md` §5; `firmware/09-dstar-dvdsp.md`, `10-network.md` (synthesis notes) (commit `97d124a`); SCIF6 candidate reported (the firmware study); SCIF6 transmit set-up at `0x2022dc24` ([firmware-implementation.md](firmware-implementation.md)) | confirmed (manual, strings); SCIF6 transmit confirmed (static); receive reported; DD receive and the Ethernet bridge unknown |
| Frequency to the sub CPU as BCD, changed span only; a 52-byte reply (superseded by the traced 58, row below); AF-DSP location open | `firmware/08-hw-links-fpga-subcpu.md` §7; `firmware/README.md` §2.4, §9 | confirmed (static); the AF question open |
| ADC data on all 15 LTC2156-14 LVDS pairs (channel A ADDA00–06, channel B ADDB00–06, + overflow pair Y14/Y15), both channels at full 14 bits, DDR on ADCLK (N9/P9); FPCK W16/V16, REF10M M9; FPGA clock domains DSP 2× (C7), system/soft-CPU 3× (C2), DAC 6× (C3), TX 4× (C0) | OpenHamShack project, 30 Nov 2026 (structural trace) and internal analysis notes; LTC2156-14 datasheet pp. 14–16 | ball names, clock domains and ADC channel/bit mapping confirmed (structural; pair-to-bit numbering follows the net suffixes, IC7501 pin drawing not checked); PLL input-select decode and "TX 4×" inferred |
| ADC overflow pair: `OVF_N` ball Y14, `OVF_P` ball Y15, both connected | IC-9700 Service Manual, sheet 10-11, PDF page 84 | confirmed (manual) |
| LTC2156-14 DDR order (even bit while `CLKOUT+` low, odd while high; `OF` A then B), edge-aligned data; `ADCLK` is `CLKOUT` | Linear Technology LTC2157-14/LTC2156-14/LTC2155-14 datasheet rev B; `ADC_ENC` net on sheet 10-13 | confirmed (datasheet); `ADCLK` = `CLKOUT` inferred |
| DAC3482 word-wide, `DATACLK` 147.456 MHz at 8× interpolation | TI DAC3482 datasheet SLAS748G (January 2024), §6.3.2; 16 wired pairs; arithmetic | inferred |
| Four matching receive mixer pairs (NCO sin/cos) in the FPGA, not two; of the four, two scope-controlled and two receiver-controlled (candidates), MAIN/SUB physical order unresolved; useful IQ tap and any software route to the ARM unproved | OpenHamShack project, 30 Nov 2026 (structural trace); scope/receiver split internal analysis notes | four-pair count confirmed (structural); two-scope/two-receiver split candidate; MAIN/SUB order, IQ tap and ARM route open |
| Transmit path (partial): `DR_MOD` enters the FPGA on ball H11 and reaches the `DSP.033.099/101` multipliers; DAC output is 16 DDR pairs DAD00–15 (balls `AB12`…`M20`, FRAME on `W21`); the clip/filter/limiter chain between is not recovered; whether `DX_IF` follows the passband is open | OpenHamShack project, 30 Nov 2026 (static analysis) | balls confirmed (structural); the chain and the `DX_IF` question open |
| The FPGA carries two Nios II soft CPUs (system-domain 5×32 + DSP-domain 2×32 initialised width-one blocks, of 8 system + 4 DSP read banks), each RAM set written only by its own CPU's bus; 3.25→3.27 changes the system core only (DSP core untouched) — a 12-byte relink around one deleted call, not a rewrite | OpenHamShack project, 30 Nov 2026 (structural trace), relink internal analysis notes, and the 9700 Emulator session (icom-emu `main` f9af9de, disassembly `main` 4342f78, relink re-diff `main` db2a808) | split and Nios II ISA confirmed (structural + disassembly); relink confirmed (disassembly, two independent diffs); run-time write unproven; `0x81xx` mailbox/IQ register identities open |
| No structural raw-sample (I/Q) route from the ADC to the CS1 bus; mailboxes fed from the DSP-domain chain (≥38 cells) | OpenHamShack project, 30 Nov 2026 (structural FPGA trace / mailbox trace) | confirmed (structural) |
| Scope units sit in mailbox R2 (`+0x800`/`+0xc00`); the DSP soft CPU services them (request `+0x0c`, response `+0x10`, 475 bytes `+0x40`); bounded search finds no code loader and no ADC/mixer-IQ/IF copy into mailbox X or R2 | OpenHamShack project, 30 Nov 2026 (inverter-aware netlist decode) | confirmed (static); no-loader/no-copy a bounded static finding |
| `DX_IF` leaves the FPGA on ball E10 from `MLAB.046.103.2:FFB0`; `DX_AF` is the other half of the same cell (ball H9); final mux selects a shift stage or two parallel families (word 0 MAIN, word 1 SUB); upstream mixer tap unresolved | OpenHamShack project, 30 Nov 2026 (inverter-aware netlist decode) | ball origin confirmed (structural); upstream tap open |
| VDC5: on a plane above the panel plane, `AB1 = 0` shows the background colour (black), not transparency; `AB1 = 0` above the content blanks the whole panel regardless of the window, `AB1 = 1` is pass-through (GR3/OIR sit at `AB1 = 0`, `0×0` windows at hand-over) | reasoning from the black panel and the manual's DISP_SEL encoding, proven on a real IC-9700 (E1.50), 2 Dec 2026 (OpenHamShack); whole-panel-blanking refinement on a real IC-9700 (E1.50), 3 Dec 2026 (OpenHamShack) | confirmed (radio) |
| Stock writes GR3 only at init: GR3_UPDATE, then GR3_AB1 0 → 1 (lower layer, pass-through), no GR3 frame base; OpenHamShack's current loader takes over with GR3 AB1 = 1, FLM2 = 0, FLM3 = `0x03c00000` and sets all four planes DISP_SEL = 1; the 3 Dec `AB1 = 0` was after an older OpenHamShack hand-over | traced execution of E1.50, and of E1.50 followed by OpenHamShack's loader, 12 Dec 2026 | confirmed (static); the 3 Dec reading stays confirmed (radio) for its conditions |
| AF level bytes MAIN `0x2041061c` / SUB `0x2041061d` (0–255, the CI-V `14 01` scale); knob byte `0x02`–`0xFC` with a ±10 unhold dead-band while held | E1.50 firmware (addresses); a real IC-9700 (E1.50), 3 Dec 2026 (OpenHamShack) (knob range) | confirmed (static) for the bytes, (radio) for the range |
| Vd/Id meters from the RZ/A1 on-chip ADC (`0xE8005800`): `adc_start 0x200fb994` sets ADCSR 0x20BF; Vd = AN1 (ADDRB>>6) meter 4 `0x20099ef4`, Id = AN2 (ADDRC>>4) meter 5 `0x2009acd4`; Po/refl/ALC = ADDRD/E/G on TX | E1.50 firmware (read from code; not yet checked on silicon), via OpenHamShack | confirmed (static); mV/count scale inferred |
| ADCSR `0x20BF` is one write starting continuous scan of AN0–AN7 | traced execution of E1.50, 11 Dec 2026; RZ/A1H hardware manual R01UH0403EJ0700 Rev. 7.00, §27.3 | confirmed (static) |
| CS2 `+0x0` bits 0–2 one per band in use (MAIN or SUB), bit 3 DSP_PD, bit 5 DSP reset | traced execution of E1.50, 11 Dec 2026; `0x39` on 2 m on a real IC-9700 (E1.50), 10 Dec 2026 (OpenHamShack) | confirmed (static); `0x39` confirmed (radio) |
| Sub CPU → FPGA frequency record: receiver byte + 32-bit big-endian Hz over USART1, synchronous, transmit-only, 3 Mbit/s (PA8 CK, PA9 TX, BRR `0x10`); no sub-CPU pin or peripheral change on band, mode, exchange or dual-watch steps; first reply 58 bytes, later 9 | traced execution of E1.50 and SUB V2.10, 11 Dec 2026 | confirmed (static); the NCO as consumer inferred |
| Port-10 mode-class change touches only select-1 bits 7:6 (bit 6 = AM, bit 7 = every class but SSB and AM); rest of the word is RF routing / front end / TX | E1.50 firmware; a real IC-9700 (E1.50), 3 Dec 2026 (OpenHamShack) | confirmed (static/radio) |
| Select-1 recomputed on a mode change: bit 5 (ACC squelch) re-evaluated with bits 7:6, following the squelch state; per-mode words FM/DV `0x228c`, USB/LSB `0x222c`, CW/CW-R/RTTY `0x22ac`, AM `0x226c`, 70 cm FM `0x248c`; bit 8 never set in receive; bits 9–15 follow the band; DATA sends no port-10 write; sent only when the word changes (`0x20102b98`); mode-change and band-change ordering; boot sequence to `0x228c` | traced execution of E1.50, 12 Dec 2026 | confirmed (static); bit 5 moving not yet seen on the radio |
| Stock's select-1 shadow reads `0x228c` in FM | a real IC-9700 (E1.50), 12 Dec 2026 (OpenHamShack) | confirmed (radio) |
| Port-10 level channel 6 = RF POWER / APC set-point, IC2851 Ao7 `POCV` | service manual IC2851 (R2A20169SA) net list, and the code | confirmed (manual + static) |
| Audio DMA: DMAC clears `CHCFG.REN` at each half-buffer end, so each audio half is re-armed (the channels are continuous by re-arming); SSIF1/SSIF3 use odd words only, SSIF5 even words only; SSIF3 frame rate 96 kHz | a real IC-9700 (E1.50), 2 Dec 2026 (OpenHamShack) | confirmed (radio) |
| Squelch is a main-CPU software gate on the MAIN audio (gate-word bits 0 and 8), not an FPGA function | a real IC-9700 (E1.50), 2 Dec 2026 (OpenHamShack) | confirmed (radio) |
| Scope control low byte must be `0x28` for levels; scope centre **follows** the tuned frequency (144.4815 MHz beacon moved 5 kHz per 5 kHz step, 3 Dec); bin→frequency = centre + (bin − 237) × 200 kHz / 475 at the 200 kHz span (475 bins), not re-measured at other spans | a real IC-9700 (E1.50), 2–3 Dec 2026 (OpenHamShack) | confirmed (radio) |

Credits: the audio path, the transmit traffic and the FPGA image analysis are the 9700 Emulator
session's (icom-emu, MIT); the FPGA decode uses the open-source Mistral project. The audio
interconnect reading and the ICAP hook sites come from the IC-9700 DMR desk study, built on
SQ6EMM's ICAP work (MIT). Service-manual facts are cited, not copied.
