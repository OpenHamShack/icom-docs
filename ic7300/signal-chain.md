# IC-7300 signal chain

The IC-7300 was Icom's first direct-sampling HF radio. The antenna signal, after filters, a preamp
and an attenuator, goes straight into an ADC; there is no analogue IF. The Cyclone IV FPGA mixes
the samples down to a 36 kHz digital IF and feeds the band scope, and the TI C6745 DSP does the
filtering, demodulation, noise reduction and AGC detection. On transmit the path runs the other
way: the DSP modulates onto the 36 kHz IF, the FPGA up-converts it, and a TX DAC makes RF. The
main CPU is not in the signal path at all. It sets the DSP and FPGA up through two narrow control
links and receives audio for its decoders, recorder and USB. That split is why the emulators can
model the DSP and FPGA as behaviour without running their code, and why a firmware patch to the
main CPU cannot change how the radio sounds. The protocols are in
[../common/links/dsp-protocol.md](../common/links/dsp-protocol.md) and
[../common/links/fpga-link.md](../common/links/fpga-link.md); this page is the path itself.

**Sources.** Icom's own statements are the Full Manual's feature list and specifications. The
block-level detail is from the *IC-7300 Service Manual* (S-15218XZ-C1): its circuit description
(§3-1 to §3-3, PDF pages 10–15), block diagrams (PDF pages 59–61) and schematics (PDF pages 62–73),
cited by PDF page. jeskko first read the same material for icom-emu's notes; his readings were
checked against the manual on 23 November 2026, and the few that differ are under
"Disagreements".

**Addresses.** Firmware code addresses on this page are release 1.42 unless the sentence or row
says E1.43. E1.43's code sits `+0x1c`, `+0x24` or `+0x20` higher, depending on the region (see
[firmware.md](firmware.md#memory-map-deltas-from-the-family-skeleton)); RAM, EEPROM and peripheral addresses are the same in both.

See also: [hardware.md](hardware.md) (the parts), [firmware.md](firmware.md) (where the DSP and
FPGA images live).

The [1.42 C6745 receive replay](firmware-audit.md#fm-sample-tap-in-the-running-c6745) compares the speaker, recorder and DX_FMT samples with fixed FM inputs and both squelch states.

## Receive

```
ANT ─ TUNER unit (through, or the relay network)
    ─ PA unit: RL801 receive path, its own 76 MHz low-pass and mute network (not the 7 TX filters)
    ─ RF unit: RX mute D1001, attenuator, 15-way BPF bank, P.AMP1 / P.AMP2 / bypass
    ─ MAIN unit: TX/RX diode D1231 ─ PIN-diode attenuator D1251 (AGC, AGCV from DAC IC971)
    ─ RF ADC (IC1261/IC1301; part, rate and clock not shown in the manual)
    ─ FPGA IC1351: digital mixer (LO from an on-chip DDS) ─ 36 kHz BPF ─ image-rejection mixer
          │                                                    └─ band-scope sweep ─ RSPI2 ─ main CPU
    ─ DSP IC901: BPF ─ IF amp ─ detector ─ NB / NR / notch / squelch
    ─ audio, via the FPGA's I²S clocks ─ DAC IC991 ─ AF amp IC992 ─ class-D amp IC721 ─ speaker
                                           └─ DX_REC / DX_FMT on SSIF0/1 ─ main CPU (decoders, recorder, USB)
```

| Stage | What it does | Why it matters |
|---|---|---|
| PA-board receive path | relay RL801 takes the antenna signal past the transmit harmonic filters, through its own 76 MHz low-pass and mute network, to the RF unit (PA J801 → RF J1071) (**confirmed (manual)**, SM 9-1, 10-11) | ordinary receive does **not** pass through the seven TX low-pass filters, whatever the PA latch holds (added 8 Dec 2026) |
| Receive attenuator (RF unit) | PIN diodes D1081–D1083, 0 (bypass) to 20 dB, behind the RX mute switch D1001 | the ATT key's hardware (PDF page 11) |
| Band-pass bank (RF unit) | 15 filters: LPF (A) alone below 1.6 MHz; above it HPF (A), which gives more than 20 dB of isolation from the MF broadcast band, then one of the band-pass segments up to 70.00–74.80 MHz; relay-selected through shift registers | it is all that stands between a direct-sampling ADC and strong out-of-band signals; the firmware picks a segment for every frequency change |
| Preamps | P.AMP1 (normal gain) and P.AMP2 (higher gain), or bypass: one gain stage, Q1411 (2SC3356L), with `HPR1S`/Q1413 and `HPR2S`/Q1412 switching its gain network (**confirmed (manual)**, SM 10-8, 5-7; corrected 8 Dec 2026 from the block diagram's Q1211, Q1212/Q1213). IC1031 (BGA2866) is the TX YGR amplifier, not a receive preamp | front-end latches; they never reach the DSP |
| PIN attenuator D1251 | gain control **ahead of** the ADC, driven by `AGCV` from DAC IC971 | in a direct-sampling radio the DSP cannot stop the ADC overloading, so Icom moved AGC in front of it (PDF page 13) |
| ADC | rate, resolution and clock **unknown**: the manual draws the ADC block empty, and 124.032 MHz is the TX DAC's clock, which says nothing about the ADC's | Icom's "except for ADC aliasing" in the image-rejection specification shows there is aliasing to except, not at what rate. This page used to infer a 124.032 MHz rate from the DAC clock; that inference is withdrawn (corrected 8 Dec 2026) |
| FPGA | down-conversion to a 36 kHz IF; the scope's 475-point sweep | Icom: "RF signals are directly converted to digital data and processed in the FPGA" |
| DSP | demodulation, filters, NB/NR/notch, AGC detection, squelch | the service manual says the DSP's design "is based totally on that of the IC-7100" (PDF page 14) |

Icom's specification calls the receiver "direct sampling superheterodyne" with a 36 kHz
intermediate frequency (Full Manual, p. 16-3). The superheterodyne is digital: the IF exists only
as numbers inside the FPGA and DSP.

The receive filter cutoffs, from the RF unit's block diagram (PDF page 11): 0.03–1.59,
1.60–1.99, 2.00–2.99, 3.00–4.49, 4.50–6.49, 6.50–7.99, 8.00–9.99, 10.00–14.99, 15.00–21.99,
22.00–29.99, 30.00–49.99 with 54.01–69.99 (one shared filter), 50.00–54.00 and 70.00–74.80 MHz.
The 50 and 70 MHz filters also have transmit branches, `B11TXS` and `B12TXS` (transmit labelled
70.00–72.00 MHz), in the D1231/D1232 region of the RF schematic (**confirmed (manual)**, SM 10-8;
corrected 8 Dec 2026: jeskko's reading of them was recorded as not re-checked). The firmware's
35-profile table, not these labels, sets the switch points; see
[hardware-reference.md](hardware-reference.md#receive-path-and-filter-branches).

## Transmit

```
MIC ─ mic amp IC1002 ─ ADC IC1001 ─ DSP IC901: BPF, modulator ─ 36 kHz TX IF
    ─ FPGA IC1351: up-conversion (image-rejection mixer, DDS LO)
    ─ TX DAC IC1331 (ISL5857, clocked by DACLK) ─ LPF ─ RF unit: BPF (B11TXS/B12TXS branches at 50/70 MHz), gain adjust D1051/D1052,
      ALC PIN attenuators D1021/D1041 around the YGR amp IC1031
    ─ PA unit: RF amp Q101 ─ pre-driver Q111 ─ driver Q121 ─ push-pull final Q131/Q132
    ─ 7-way Chebyshev LPF bank ─ SWR / power coupler D961/D962, buffer IC981
    ─ TUNER unit ─ ANT
```

| Stage | Notes |
|---|---|
| Microphone and external modulation | Front MIC passes through IC1002 to IC1001's microphone input. USB audio is converted to analogue `UMOD` by the PCM2901E. IC1003 selects it or `AMOD` from ACC for the other input of the PCM1802 ADC (IC1001), which sends modulation samples on `FPX_MOD`. The main CPU selects the analogue route with IC141's `UMODS`. Its independent DR_AF path supplies TX voice-memory audio. [Stock FM/FM-D trace](firmware-audit.md#fm-and-fm-d-transmit-on-142) |
| TX DAC | the ISL5857 is a high-speed DAC; the FPGA does the up-conversion and the DAC converts the result (PDF page 15). An early note took it for a receive-side down-converter; the block diagram labels it the transmit D/A. Its clock, `DACLK`, comes from the FPGA through the 124.032 MHz crystal filter FI1221 and IC1221 |
| PA | 100 W on HF and 50 MHz, 50 W on 70 MHz (Full Manual, p. 16-2); AM is a quarter of that |
| Low-pass bank | 0.03–2.0, 2.0–4.0, 4.0–7.3, 7.3–14.35, 14.35–21.45, 21.45–33.0, 33.0–76.0 MHz, Chebyshev, relay-selected by IC751 (`L1S`–`L7S`) (PDF page 10) |
| Protection and meters | Vd, Id, heat-sink temperature, forward, reflected, ALC, TX power and SWR reach the main CPU's analogue inputs AN0–AN7 (P1_8–P1_15). The firmware scales them through the meter adjustment block in the EEPROM ([eeprom.md](eeprom.md)) |
| Power setting | RF POWER is not a DSP command. It is `POCV`, a control voltage from IC121, the 12-output serial DAC that `DSTB` loads on the main unit; see "Transmit power control" below |
| Tuner | the internal tuner unit sits between the low-pass bank and the antenna; see "The internal tuner" below |

### Transmit power control

```
RF POWER (0–100 %) ─ main CPU: factory calibration, EEPROM adjustment block +0x24
    ─ DMA ch0 on MDAT/MCK, DSTB ─ IC121 (R2A20169SA) Ao5 = POCV
    ─ RF unit: D1561 ─ IC1501 (+) ┐
      forward detector ─ FORLP ─ IC1501 (−) ┴─ APC/ALC ─ PIN attenuators D1021/D1041 ─ drive
```

`POCV` is the set point of the automatic power control. IC1501 on the RF unit compares it,
through D1561, with the forward-power detector's `FORLP`, and the ALC holds the two equal, so the
forward power follows `POCV` (PDF page 69). Two more IC121 channels sit on the same comparator
pair: `ICCV` sets the drain-current limit against `IDL` ("ID-APC" on the sheet), and the
reflected detector `REFLP` feeds the "SWR-APC" section. The firmware writes `POCV` every time RF
POWER changes, through a five-point calibration per band group in the EEPROM's adjustment block
([eeprom.md](eeprom.md)). In the emulator, with a calibration filled in for a square law,
5, 50 and 100 % gave `POCV` 51, 181 and 255; a real radio's codes come from its own factory
adjustment. That power goes as the square of `POCV` is the emulator's model (**inferred**). The
emulator was not run through the adjustment menu, so how `POCV` is set during the TX POWER
adjustments themselves was not seen.

The frame format, channel order and every IC121 output are in [hardware.md](hardware.md), "IC121,
the control-voltage DAC".

### The internal tuner

```
PA low-pass bank ─ SWR coupler ─ TUNER unit:
    [pad: NATT1, NATT2] ─┬─ series coils NL1–NL9 (L2011–L2091; each shorted when reset) ─┬─ ANT
                        NCIN                                                            NCOUT
                         └────────── shunt capacitor bus NC1–NC9 (9 … 2400 pF) ──────────┘
    detectors: TPWRL (AN6), SWRL (AN7), PHASEI (P7_8), IMPI (P7_9; threshold IREFV = IC121 Ao4)
```

The capacitor bank hangs on a common bus that `NCIN` connects to the transmitter side of the coils
or `NCOUT` to the antenna side, which turns the network into either L-network orientation. The
main CPU sets the 24 latching relays over SCIF7 and four BU2092 drivers, and reads the four
detector lines back. A tune, as 1.42 runs it: the tuner is switched on (`NASBS` set on the RF
unit, every relay reset), the firmware loads `POCV` 0
and `IREFV`, keys a carrier with the pad in, and steps the coil and capacitor relays as binary
counters while it watches the phase and impedance comparators and the SWR reading, until the SWR
is low enough or it gives up. In the emulator it refused an SWR above 3:1 and switched the tuner
off (emulator, v1.42). That is the model's behaviour, not a radio protection fact: Icom's
16.7–150 Ω (about 3:1) figure is the tuner's matching range, not a transmitter over-SWR trip
(qualified 8 Dec 2026; see
[firmware-implementation.md](firmware-implementation.md#4-transmit-sequence-gates-and-protection)).
The link itself is not in doubt: the SCIF7 framing to the four BU2092 drivers, two bytes per chip
and the set/reset coil order, is **confirmed (static)** and **confirmed (emulator)** in
[hardware.md](hardware.md#the-internal-tuner). The coil values, the detectors' scaling and the tune carrier's power are not printed in the
manual (**inferred**; see [open-questions.md](open-questions.md)). The tune itself is the
emulator's model answering the real firmware: it shows what 1.42 does, **confirmed (emulator)**,
not how a real tuner responds, which nobody has yet measured. An AH-4 on the [TUNER] jack
pulls `TCON` (P0_4) low and takes the tuner commands instead. The parts and wiring are in
[hardware.md](hardware.md), "The internal tuner".

**What "transmitting" means in firmware.** The main CPU tells the DSP through bit 23 of command
word `0x00`. That bit is the real transmit flag; an inhibited PTT (outside a band edge, TX inhibit
from CI-V `16 66`) never sets it. The on-screen TX box is **not** a transmit indicator: Icom's manual
draws it solid red inside an amateur band whether or not the radio is transmitting, and dotted
outside one. The CW sidetone, the RTTY space bit and the COMP meter also travel on this link; see
[../common/links/dsp-protocol.md](../common/links/dsp-protocol.md).

## Rates and formats at each boundary

| Boundary | Format | Rate | Source |
|---|---|---|---|
| Antenna → ADC | real RF | **unknown**: not shown in the manual, and not to be inferred from the DAC's 124.032 MHz clock; width not known | ADC part not printed in the manual and untestable in firmware ([open-questions.md](open-questions.md), claim 6) |
| FPGA → TX DAC | real RF samples | 124.032 MHz `DACLK` | confirmed (PDF pages 60, 67) |
| FPGA → DSP | a **real** 36 kHz digital IF in slot 0 of the McASP0 AXR3 lane (the slot's low byte carries FPGA status) | nominal 96 kframe/s; the DSP keeps 48 kS/s, which aliases the IF to 12 kHz, inverted | confirmed (static), firmware study of E1.43; see [firmware-implementation.md](firmware-implementation.md#6-usb-and-audio) |
| DSP ↔ main CPU, audio | I²S, two links (SSIF0, SSIF1) sharing one bit clock and word select from the FPGA | 96 kHz frames, 24-bit slots; payload effectively 48 kHz; recorder and voice memory 8 kHz within it | confirmed (code + DSP code) |
| DSP ↔ main CPU, commands | 32-bit words on SCIF5 (clock-synchronous) ↔ the DSP's McASP1 | one word each way per frame | confirmed |
| FPGA → main CPU, scope | 475 amplitude bytes per sweep on RSPI2; the displayed level is `clamp(raw + floor(REF/5) − 80, 0, 160)`, so the reference level shifts it by half a dB per count, but the absolute dBm per count is **unknown** (corrected 8 Dec 2026: not an absolute scale) | at the FPGA's pace; the CPU asks every main-loop pass | confirmed |
| RTTY bit | the DSP's demodulated mark/space on a GPIO wire (`RTD`, P8_7) | sampled at 1 kHz by MTU2 ch1 | confirmed |
| Speaker and AGC audio | DSP → FPGA → DAC | never crosses the CPU | confirmed (DSP code) |
| USB sound card | PCM2901E codec on the USB hub. Its transmit output is analogue `UMOD` | at most 48 kHz (the codec's limit, TI datasheet) | transmit wiring confirmed from the service manual. Receive level and routing behaviour remain unmeasured |

The audio slot assignments (DX_REC left receive audio, right microphone; DX_FMT left demodulator
output; DR_AF left playback, right TX audio) are in
[../common/links/dsp-protocol.md](../common/links/dsp-protocol.md), "Audio".

The audio scope and the QSO recorder read the same DX_REC words as any other consumer of receive
audio on the CPU. In one emulator trial, audio from that path, as the firmware reads it, was
clean enough for an outside FT8 decoder to decode real off-air signals; a second trial decoded
nothing, and is unexplained (**confirmed (emulator)** for the first; details in
[../common/links/dsp-protocol.md](../common/links/dsp-protocol.md), "Audio"). Whether the real
radio's audio is as good is not shown.

zarthur has since captured that path on a real IC-7300 (a modified 1.42 that copies the CPU's
receive samples into a card recording, 7.074 MHz USB-D): the stream ran at about 48,000 samples a
second against the firmware's own timer, and the recorder took every sixth sample of it at unity
gain (**reported (zarthur, radio)**; `research/native-receive-target-capture.md`, commit
`2a29126`). The CPU keeps only alternate 96 kHz frames before that point, so the captures cannot
say whether the DSP repeats or interpolates samples within the frames, and squelch was not
varied: both questions stay open. Details in
[../common/links/dsp-protocol.md](../common/links/dsp-protocol.md), "Audio".

The emulator's model of this path agrees with zarthur's captures (frame layout, receive audio on
the first stream, the second all zero in receive), and since 23 Nov 2026 its USB sound card
carries that receive stream before the AF gain rather than the speaker audio (icom-emu
`notes/dsp-protocol.md:525-554`, commit `128e004`; **confirmed (emulator)**, about the emulator).
That is a model made consistent with zarthur's evidence, not new evidence. The emulator's level
was unchanged at AF 0, 128 and 255, but on a real radio only minimum AF has been captured. Still
unknown on the radio: how squelch, RF gain and AGC (and modes other than USB-D) affect that
stream; whether the DSP repeats or interpolates samples across frames; what the second stream
carries with the microphone live or during a TX voice-memory recording; and how ACC/USB AF
Output Level scales the USB codec's audio, and what the codec carries in transmit.

## The band scope

The scope is the one part of the receive chain the main CPU reaches directly. The FPGA
sweeps the span and returns 475 amplitude bytes per sweep over RSPI2 (2 Mbit/s); the CPU
asks for a sweep each main-loop pass and scales every byte to a display level of
`clamp(raw + floor(REF/5) − 80, 0, 160)`, so the reference level shifts the trace half a
dB per count while the dBm per count is **unknown** (**confirmed (static)**). Span, centre
and a one-shot resync go the other way as a 7-byte register image on the same link
(half-span ±2.5 … ±500 kHz, a signed 24-bit Hz acquisition offset); a register bit
inhibits the sweep during TX. Everything else the scope menu offers — sweep speed,
averaging, VBW, waterfall, the hold, the fixed-edge table and the centre/fixed/scroll
choice — stays in the CPU and is never sent to the FPGA, so it shapes only how the
returned rows are drawn, not what the FPGA measures. The register layout, the sweep
handshake, the fixed-edge storage and the CI-V `27` scope commands are in
[firmware-implementation.md](firmware-implementation.md#5-scope-and-iq); the FPGA's FFT,
window and cadence, and the absolute dBm-per-count scale, are not known.

## What the main CPU controls, and how

| Setting | Path |
|---|---|
| Frequency, mode, passband, PBT, filters, AGC, NB, NR, notch, AF and RF gain, COMP, CW pitch, VOX gain, the voice announcer | DSP command words on SCIF5 (opcodes `0x00`–`0x4c`) |
| Band filters, preamp, attenuator, PA low-pass, audio switching | 74AHC595 latches on P2_0–P2_5, written by DMA channel 0 (`MSTB1`, `MSTB2`, `PSTB`) |
| RF POWER | `POCV`, IC121's Ao5, loaded by `DSTB` on the same bus |
| Fan speed, [ACC] BAND voltage | `FANV` and `BANV`, IC121's Ao7 and Ao8 |
| Band scope span, centre and resync | 7-byte register image to the FPGA on RSPI2 |
| Tuner | SCIF7 (`TCLK`, `TDAT`) into four BU2092 relay drivers latched by `TSTB1`–`TSTB4`, `TOE` their output enable; `IREFV` (IC121 Ao4); detectors on AN6, AN7, P7_8, P7_9 |
| Scope speed, averaging, VBW, hold, edges | in the CPU; never sent to the FPGA |

## Disagreements and open points

- **The RF ADC part.** The manual does not name it. The parts list gives IC1261 and IC1301 as "RF
  ADC" with no order number (PDF page 22), and the MAIN-5 sheet draws "RX-ADC" as an unlabelled box
  (PDF page 67). jeskko's notes put this down to an illegible scan; it is Icom's omission. A
  third-party page names an LTC2208-14 with an LTC6401-20 driver; the firmware cannot settle it (no
  124.032 MHz constant or ADC sample reaches the main CPU; claim 6), so it is not used here until
  the chips' markings are read.
- **Two ADC positions.** The radio has one receiver, so the two "RF ADC" designators are probably
  the converter and its driver (inferred; two designators do not establish two receivers, and
  their split is **unknown**). IC1315, an LVDS driver listed beside them, was recorded here as
  undrawn; it is drawn on sheets 10-6/10-7 as an LVDS clock driver for the FPGA, its exact
  endpoints not yet read (**confirmed (manual)**; corrected 8 Dec 2026).
- **The sample clock (corrected).** jeskko's notes call `DACLK` (124.032 MHz) "almost certainly the
  ADC/DAC sample clock", produced by IC1221 from X1201. The manual shows the FPGA producing
  `DACLK` and IC1221 squaring it, after the crystal filter FI1221, for the TX DAC alone (PDF pages
  60, 67); X1201's 41.344 MHz goes to the FPGA through IC1211 and IC1212. The ADC's clock is not
  drawn, so the ADC rate is **unknown**; the DAC clock is no evidence for it (8 Dec 2026).
- **PA stage names (corrected).** This page used to call Q101 the pre-driver and Q111/Q121 the
  drivers. The circuit description names Q101 the RF amplifier, Q111 the pre-drive amplifier and
  Q121 the drive amplifier (PDF page 10).
- **IC971's role (resolved).** The parts list gives IC971 as a stereo audio DAC (PCM1754, PDF
  page 22), and the circuit description says the PIN attenuator is "controlled by the AGC voltage
  from the D/A converter (IC971)" (PDF page 13). Both are true: an audio DAC used for a slow
  control voltage.
- **FPGA as a listener on the command link.** `DSPCK` and `DSPR` also reach FPGA pins Y1 and AA1
  (MAIN-6, PDF page 68). Whether the FPGA uses them is unknown.
- **RF POWER (resolved).** This page used to say RF POWER was not decoded and probably reached
  the PA as one of IC121's outputs. It is `POCV`, Ao5, the APC's set point (PDF pages 63, 69;
  icom-emu `machines/ic7300/hw/dsp.c`, commit `6d949f6`). The law relating `POCV` to output
  power, and how the TX POWER adjustments set the calibration, are still not seen on a radio.
- **The tuner (resolved in the emulator).** This page said the tuner's code path was not found.
  1.42 drives it over SCIF7 and samples its detectors (icom-emu `machines/ic7300/hw/tuner.c`,
  commit `61eb60d`); its coil values, detector scaling and tune power remain inferred.
- **The FPGA's bit width and decimation**, and anything inside the bitstream: unknown.
- **DX_REC on a real radio.** Whether the DSP repeats or interpolates samples within the 96 kHz
  frames, and whether DX_REC is affected by the squelch, RF gain or AGC, are still open. The
  emulator's agreement with zarthur's captures does not settle either, and icom-emu's README
  saying its USB audio ignores the squelch "as on the radio" goes further than the captures do
  (see [../common/links/dsp-protocol.md](../common/links/dsp-protocol.md), "Disagreements"). zarthur's real-radio
  captures (above) sit after the CPU drops alternate frames, so they cannot decide the first,
  and they did not vary the squelch. A capture of DX_REC on the wire with its clocks would.

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| DX_REC path on a real radio: about 48 kHz after extraction; recorder every sixth sample at unity gain; alternate frames dropped before the tap | zarthur `research/native-receive-interface.md`, `native-receive-target-capture.md` (commit `2a29126`) | reported (zarthur, radio) |
| Emulator's SSIF model agrees with zarthur's captures; emulated USB codec is a pre-AF tap; level unchanged at AF 0/128/255 in the emulator | icom-emu `notes/dsp-protocol.md:525-554` (commit `128e004`) | confirmed (emulator), about the emulator only |
| Direct sampling; processing in the FPGA | Icom, *IC-7300 Full Manual*, A7292-4EX-11 (August 2021), "Features" (p. i) | confirmed |
| Receive system, 36 kHz IF, sensitivity by preamp, "except for ADC aliasing" | Full Manual, p. 16-3; IC-7300 Service Manual (S-15218XZ-C1), PDF page 5 | confirmed |
| Output power per band; supply | Full Manual, p. 16-2 | confirmed |
| Receive and transmit chains, external AGC, "based totally on that of the IC-7100" | IC-7300 Service Manual (S-15218XZ-C1), §3-1 to §3-3, PDF pages 10–15 | confirmed |
| Filter-bank cutoffs; PA low-pass bank | IC-7300 Service Manual (S-15218XZ-C1), PDF pages 10–11 | confirmed |
| Transmit branches `B11TXS`/`B12TXS` of the 50 and 70 MHz filters | IC-7300 Service Manual (S-15218XZ-C1), sheet 10-8 (RF) | confirmed (manual) |
| PA-board RL801 receive path and 76 MHz low-pass; receive skips the TX filters | IC-7300 Service Manual (S-15218XZ-C1), sheets 9-1, 10-11 | confirmed (manual) |
| Receive gain stage Q1411 with Q1412/Q1413; IC1031 the TX YGR amplifier | IC-7300 Service Manual (S-15218XZ-C1), sheet 10-8, parts list 5-7 | confirmed (manual) |
| FPGA → DSP real 36 kHz IF in slot 0, 96 kframe/s, 48 kS/s kept | firmware study of E1.43 | confirmed (static) |
| Scope level formula; 0.5 dB per count of reference shift | firmware study of E1.43, `0x200b742c` | confirmed (static); absolute scale unknown |
| 41.344 MHz reference path; `DACLK` 124.032 MHz to the TX DAC only | IC-7300 Service Manual (S-15218XZ-C1), PDF pages 22, 60, 67 | confirmed; ADC rate unknown |
| RF ADC not named | IC-7300 Service Manual (S-15218XZ-C1), PDF pages 22, 67 | confirmed (that it is not named) |
| IC1331 is the TX DAC | IC-7300 Service Manual (S-15218XZ-C1), PDF pages 15, 22, 60 | confirmed |
| `DSPCK`/`DSPR` on FPGA pins Y1/AA1 | IC-7300 Service Manual (S-15218XZ-C1), PDF page 68 | confirmed |
| Audio links, rates, command link, `RTD` | [../common/links/dsp-protocol.md](../common/links/dsp-protocol.md) (icom-emu `notes/dsp-protocol.md`) | confirmed (code) |
| FM/FM-D modulation input, IC141 `UMODS`, IC1003 and PCM1802 path | IC-7300 Service Manual S-15218XZ-C1, PDF pages 60, 63, 65 and 66. [Stock 1.42 replay](firmware-audit.md#fm-and-fm-d-transmit-on-142) | confirmed (schematic and emulator control trace) |
| Scope link and sample scaling | [../common/links/fpga-link.md](../common/links/fpga-link.md) (icom-emu `notes/fpga-link.md`) | confirmed (code) |
| TX bit 23; TX box not a TX indicator | IC-7300 session handover, 22 Nov 2026, §1 and §2 | confirmed (emulator, manual) |
| `DSTB` loads IC121, an R2A20169SA serial DAC, not a latch | IC-7300 Service Manual (S-15218XZ-C1), PDF page 63; icom-emu `machines/ic7300/hw/dsp.c` and `sr595.c` comments, commit `6112eed` | confirmed (schematic) |
| `POCV` is IC121's Ao5 and the APC's set point; `ICCV` against `IDL` | IC-7300 Service Manual (S-15218XZ-C1), PDF pages 63 and 69 (rendered) | confirmed |
| RF POWER written as `POCV` through the adjustment block; 5/50/100 % → 51/181/255 with the emulator's calibration | icom-emu `machines/ic7300/hw/dsp.c`, "The transmitter" (commit `6d949f6`); `machines/ic7300/README.md` (commit `6c02d60`) | confirmed (emulator); codes depend on calibration |
| Output power ∝ `POCV`² | the same | inferred |
| Tuner network, relays, detectors | IC-7300 Service Manual (S-15218XZ-C1), PDF pages 64, 70–71; icom-emu `machines/ic7300/hw/tuner.c` (commit `61eb60d`) | confirmed (manual) for the wiring; the firmware's driving of SCIF7 and the BU2092s confirmed (static + emulator); coil values and detector scaling inferred |
| Tune sequence; 3:1 refusal | icom-emu `machines/ic7300/hw/tuner.c` and `dsp.c` (commits `61eb60d`, `6d949f6`); `machines/ic7300/README.md` (commit `8cea657`) | confirmed (emulator, v1.42) only; the refusal is the model's, not a radio protection |
| Coil values, detector scaling, tune power | the same | inferred |
| Meters on AN0–AN7 | Renesas R01UH0403EJ0700 Rev. 7.00, §27.7.7, p. 27-25; [hardware.md](hardware.md) | confirmed |

Credits: the first signal-chain reading of the service manual is jeskko's (icom-emu `notes/`, MIT). The
DSP and FPGA protocols are jeskko's and the 7300 Emulator session's. Icom's specifications are
summarised, not copied. The real-radio receive captures are zarthur's (`ic-7300_firmware`, MIT); the comparison of the
emulator with them is the 7300 Emulator session's.
