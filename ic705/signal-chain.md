# IC-705 signal chain: RF, IF, converters, FPGA and DSPs

The IC-705 is a direct-sampling radio below 25 MHz and a single-conversion superheterodyne with
IF sampling above it. From 0.03 to 24.999999 MHz the antenna signal is filtered, amplified and
handed straight to the ADC. From 25 to 199.999999 MHz and from 400 to 470 MHz it is mixed down to
a **38.85 MHz IF** first, and the ADC samples that. Either way the ADC feeds the Cyclone 10 FPGA,
which does the high-rate work and passes a narrow stream to the SHARC IF DSP; the SHARC
demodulates, filters and drives the audio codec. Transmit runs the same way backwards: the DAC
synthesises the HF signal directly, or a 38.85 MHz IF that the RF unit converts up to the VHF and
UHF bands. One 64.512 MHz TCXO clocks the converters and the FPGA and references the RF unit's
synthesiser. The speaker and microphone connect to the DSP's codec. The main CPU sets DSP
parameters with 32-bit command words, consumes serial audio samples and can supply PCM
for native playback or modulation. [Firmware architecture](firmware-architecture.md),
[BI1BIF receive and transmit evidence](bi1bif-firmware.md).

This is the IC-705's chain end to end. How the main CPU talks to the DSP and FPGA (the RSPI3
command words, the identity query, the boot) is on
[../common/links/dsp-protocol.md](../common/links/dsp-protocol.md) and
[../common/links/fpga-link.md](../common/links/fpga-link.md); this page links there rather than
repeating them.

Abbreviations: **SM** is Icom, *IC-705 Service Manual Addendum*, S-15707XZ-C1 (May 2021), by PDF
page; the RF block diagram is page 166 and the MAIN unit's block diagram page 167. **BM** is the
*IC-705 Basic Manual*, A7560D-1EX-6, by printed page.

## The chain in one picture

```
 RECEIVE
                         0.03-25 MHz: preselector bank, preamp/attenuator, LPF 25 MHz
 [ANT]--FILTER unit--+---------------------------------------------------------------+
        (TX LPFs,    |                                                               |
         relays)     |  25-470 MHz: band BPFs, preamp --> mixer IC352 --> 38.85 MHz  |
                     +----------------------------------  (LO from PLL IC201)  BPF --+
                                                                                     |
                                                         RF unit  RF_I/O  -----------+
                                                                    |
 MAIN unit:  RF SW IC441 -- ATT -- RF SW IC442 --> [ RX ADC ] --> FPGA IC521 (10CL025)
                                                       ^             |  ^
                                    X411 TCXO 64.512 --+-- DACCLK    |  | RSPI4 boot bus
                                                                     v  |
                                    band scope (SSIF3 R) <------ IF DSP IC202 (SHARC) <-- RSPI3 words
                                                                     |   \__ DV DSP IC602 (C5517)
                                                                     v
                                     codec (AK4951 / TLV320AIC3105) --> [SP], phones
                                     SSIF0/3/5 copies --> main CPU (recorder, decoders, WLAN)
                                     analog USB_AF --> PCM2901E --> USB audio
 TRANSMIT
   [MIC] / USB / Bluetooth / WLAN audio --> codec / SHARC --> FPGA --> [ TX DAC ]
        0.03-25 MHz: DAC output direct --> PA-A unit
        25-470 MHz:  DAC makes 38.85 MHz IF --> RF unit mixer --> band filters --> PA-A unit
   PA-A: pre-drive IC915, drive Q931, power amp Q945 --> FILTER unit LPF bank (HF/50)
         or VHF/UHF filters --> PWR/SWR detectors --> [ANT]
```

The picture follows the block diagrams (SM pages 166–167). Which path carries which band is
read from the labels on those pages; the converters themselves are not drawn.

## Receive

| Stage | What the block diagram shows | Evidence |
|---|---|---|
| Antenna and T/R switching | BNC [ANT]; relay-controlled paths split HF/50 MHz from VHF/UHF; a reverse-power protector (D631–D636) on the HF/50 transmit path | SM page 166 |
| HF and 50 MHz preselection | a bank of band-pass filters selected by RF switches and two SN74CBT3251 8:1 analogue multiplexers (IC472, IC551 — not relays): 0.03–1.6, 1.6–2.0, 2.0–3.4, 3.4–6.9, 6.9–13.9, 13.9–20.9, 20.9–40.0, 40.0–60.0 and 60.0–74.8 MHz; a switchable preamplifier (HPRE1S/HPRE2S) and attenuator | SM pages 59, 166 |
| VHF and UHF preselection | 74.8–200 MHz: band-pass filters for 75–108 and 108–200 MHz around RF switches IC1111/IC1112 and preamplifier IC1131; 400–470 MHz: its own path with preamplifier | SM page 166 |
| Below 25 MHz | straight to RF_I/O through a 25 MHz low-pass filter: **direct sampling** | SM pages 3, 166 |
| 25 MHz and above | mixer IC352 to the IF; the IF is filtered between a 38.35 MHz high-pass and a 39.35 MHz low-pass (38.85 ± 0.5 MHz), then IF amplifier Q341 | SM pages 3, 166 |
| Local oscillator | PLL IC201, referenced to REF_CLK (64.512 MHz from the MAIN unit), through LO amplifier IC211 and switched filters with edges at 63.85, 78.85, 113.85, 263.85, 438.85 and 508.85 MHz | SM page 166 |
| MAIN-unit front end | RF switch IC441, a switchable attenuator (RXATTS/RXTHRUS), RF switch IC442, into the "RX ADC BLOCK" | SM pages 42, 167 |
| ADC | **not named**; clocked from the TCXO through buffers IC414/IC416 | SM pages 42, 167 |
| FPGA | IC521, Cyclone 10 LP 10CL025: down-conversion and decimation for the DSP, and the band scope | SM page 43; [../common/links/fpga-link.md](../common/links/fpga-link.md) |
| IF DSP | IC202, ADSP-21478: demodulation, de-emphasis, AF filters, squelch, AGC, noise reduction, the RTTY decoder | SM page 41; icom-emu `machines/ic705/notes/sq6emm.md` |
| Audio out | the codec on the SHARC's serial port drives the speaker amplifier (IC271 buffer, IC273 AF amp) and [SP]; a separate analog USB_AF line feeds the PCM2901E | SM page 167 |
| AF (volume) | the firmware's AF-level command to the DSP is RSPI3 class `0x50`, traced across all 101 knob detents (AF 0–255). The resulting speaker level is **a labelled estimate only** — `(AF/255)²` — because the DSP's level-to-SPL conversion is unknown; the emulator's `audio_out_check` exits "UNRESOLVED" on that account by default (`--transport-only` runs the behaviour checks) | an independent static analysis, 24 Nov 2026 (icom-emu `machines/ic705/notes/af-gain.md`, commit `205f29c`); confirmed (emulator) for the command, estimate for the level |

The LO filter edges are all 38.85 MHz above a band edge (25 + 38.85 = 63.85, 75 + 38.85 =
113.85, 225 + 38.85 = 263.85, 400 + 38.85 = 438.85, 470 + 38.85 = 508.85), so the LO runs
**above** the signal (high-side injection). That is read from the numbers, not stated by Icom
(**inferred**).

### The converters and their clocks

Icom's schematics hide the converters: MAIN 3/8 (SM pages 42 and 50) draws "RX ADC BLOCK" and
"TX DAC BLOCK" as empty boxes, and no converter appears in the parts printed elsewhere in the
addendum. What the surrounding circuitry says:

- The TCXO X411 runs at **64.512 MHz**. Its output is buffered four ways with no multiplier or
  PLL drawn between it and the loads: to DACCLK (IC413), to the FPGA (IC412), to the ADC block
  (IC414, then IC416), and out as REF_CLK to the RF unit. The ADC and DAC therefore most likely
  sample at 64.512 MHz (**inferred**).
- At that rate the first Nyquist zone ends at 32.256 MHz, which covers the 0.03–25 MHz
  direct-sampling range with room for the anti-alias filter. The 38.85 MHz IF lies in the second
  zone and would fold to 64.512 − 38.85 = 25.662 MHz, just above the direct-sampling band, so
  one ADC at one rate serves both (**inferred** from the arithmetic; not confirmed).
- The specification's image and IF rejection on HF is given "except for ADC aliasing" (SM page 4;
  BM p. 11-2 has the same wording), Icom's own acknowledgement that the ADC's aliases are the
  limit there.

The ADC's resolution and the FPGA's output rate are **unknown**. A secondary source (VA7OJ, as
quoted in the SQ6EMM notes) gives the stream the FPGA hands the DSP as 12 kHz wide at 36 kHz;
that has not been checked against the firmware.

**What Open705 measured behind the FPGA** (10–13 Dec 2026; source: Open705 (MIT), va3bpf,
`docs/ic705/DSP.md` "The main receiver's IQ", "Transmit from our SHARC program", "Band scope",
`src/dsp/board.c`, commit 4fc97be). Running its own SHARC program on a radio, Open705 captured
the FPGA's outputs (**confirmed (radio)**, measured on a radio by the Open705 project):

- The main receiver reaches the SHARC on **SPORT4A as complex baseband at 48,000 samples a
  second**, I in slot 0 and Q in slot 1, 24-bit, centred on the tuned frequency and flat to about
  ±12 kHz. The spectrum is **mirrored** (a station above the dial appears at negative frequency;
  I − jQ is the true baseband). WWV came about 4 ppm off before the `REFV` trim was set up.
- **Wide FM is demodulated in the FPGA**, not the SHARC: SPORT4B slot 0 carries it at 48 kHz, flat
  to about 15 kHz with the 19 kHz pilot, mono, nothing above 20 kHz (so no RDS).
- The band scope's samples come on SPORT3A in bursts of 1,024 complex samples every 33.3 ms.
- **Transmit** leaves the SHARC on SPORT2A in the same complex 48 kHz format, also mirrored; the RF
  follows the level linearly to about 0.03 of full scale, above which the ALC holds the power at
  the RF POWER setting.
- The receive ADC and transmit DAC are written by the SHARC over its own SPI (FLAG7 and FLAG6
  selects): the ADC has a power-mode register that stock toggles when the receiver is off, and
  the DAC must be enabled or there is no RF at all. Their part numbers are still unknown.
- The RF-gain control is an attenuator in hardware: the SHARC turns the `23` word's RF-gain byte
  into a 6-bit 0.5 dB step attenuator plus a 30 dB pad, both on its own SPI (Open705's reading of
  the stock SHARC program; Open705's claim; not independently checked).

This contradicts the 12 kHz at 36 kHz figure; see "Disagreements". The 64.512 MS/s converter
rate is still not measured.

## Transmit

| Stage | What is known | Evidence |
|---|---|---|
| Modulation | all digital: SSB by "digital PSN", FM by "digital reactance", AM by "digital low power" modulation, DV by digital GMSK | SM page 3 |
| Audio sources | microphone through the codec; USB (PCM2901E, analog into the codec side); Bluetooth (BT_AF/BT_MOD); WLAN (DCX_LAN path). The firmware keeps the choice as a bit mask: MIC `0x01`, Bluetooth `0x02`, USB `0x04`, LAN `0x08`. DATA MOD offers four values (MIC, USB, MIC+USB, LAN: `01 04 05 08` at E1.40 `0x202e0531`); Bluetooth is not one of them, but when transmit is keyed from Bluetooth, or a Bluetooth headset is in use with MIC selected, the firmware swaps the MIC bit for `0x02` | SM page 167; BM p. 8-15; IC-705 session test results, 22 Nov 2026, claim 3 |
| DSP | the SHARC applies the transmit filters, compressor and modulation | icom-emu `machines/ic705/notes/sq6emm.md` |
| DAC | **not named**; clocked by DACCLK from the TCXO | SM pages 42, 167 |
| Up-conversion | 0.03–25 MHz leaves the MAIN unit at final frequency through a 25 MHz low-pass filter; for 25–470 MHz the RF unit's IF amplifier (Q291, labelled "25–470 MHz TX") and mixer convert the 38.85 MHz IF up, then a 75 MHz low-pass (25–75 MHz TX), or 144–148 MHz and 430–450 MHz filters, a 180–230 MHz band-stop filter, a 10 dB attenuator and RF amplifier IC401 (144/430 MHz) | SM page 166 |
| PA-A unit | attenuators, pre-driver IC915, driver Q931, power amplifier Q945, with bias control from DIDV/FIDV | SM page 166 |
| Harmonic filters | FILTER unit relay bank, six HF low-pass sections up to 33 MHz (0.03–2.0, 2.0–4.7, 4.7–7.3, 7.3–14.35, 14.35–21.45 and 21.45–33.0 MHz); the 33.0–74.8 MHz section is on the **PA-A** unit (RL661/RL662, driven by L7SS/L7RS), not the FILTER board; separate filters for 144 and 430 MHz | SM pages 60, 63, 166 |
| Metering | directional detectors D781/D782 (HF/50 MHz) and D1010/D1011 (VHF/UHF) give HFFOR/HFREF and VUFOR/VUREF, buffered by IC791, to the CPU's FORL and REFL inputs | SM page 166; [hardware.md](hardware.md) |
| What the CPU tells the DSP | `00` bit 23 "transmitting", `58` bits 7..0 the microphone-gain drive word (0–255; **not** RF POWER — corrected 24 Nov 2026, see below); in CW no `58` word, and `11` carries the pitch | [../common/links/dsp-protocol.md](../common/links/dsp-protocol.md) |
| What sets the PA's output power | RF POWER does not travel over RSPI3: the requested value (`0x203e1e55`, CI-V `14 0A`) becomes a supply-limited working value (`0x20380709`, battery-capped near 128) and reaches the PA through the first serial DAC, channel 1 (the frame's channel address 1, which Open705 calls "DAC 1 channel 0"; see [hardware-reference.md](hardware-reference.md)) (APC on DMAC ch10, `P6_0` data, `P6_1` clock, `P6_3` select) | an independent static analysis, 24 Nov 2026 (icom-emu), confirmed in the emulator |

**The filter switching, from Open705.** Open705's emulator traces of the latch frames agree with
the block diagram's edges: the HF band-pass pattern changes at 1.6, 2.0, 3.4, 6.9, 13.9 and
20.9 MHz, and the six transmit low-pass relays it exercised switch at 2.0, 4.7, 7.3, 14.35 and
21.45 MHz (50 MHz was not reached) ([VM]; Open705's claim; not independently checked). Those
low-pass relays are **latching**, pulsed by stock at each change, and without the pulses no HF
filter is in circuit after power-on (**confirmed (radio)**, measured on a radio by the Open705
project). The V/UHF tracking band-pass is tuned by PA-A serial-DAC voltages (`VUT1V`/`VUT2V`) from
per-radio calibration (**confirmed (radio)**, as above). The DSP is tuned in 100 Hz steps (word
`13`), and the full frequency in Hz goes to the STM32 sub CPU, which passes it on over its `FP_*`
serial lines ([VM]; Open705's claim). Source: Open705 (MIT), va3bpf, `docs/ic705/DSP.md`,
`src/drivers/radio.c`, commit 4fc97be.

The routing of the 25–75 MHz band through the IF and mixer, rather than straight from the DAC,
is read from the "25–470 MHz TX" label on the IF amplifier (**inferred**). A 64.512 MHz DAC could
not produce 50 MHz in its first Nyquist zone, which agrees.

## The digital audio and data paths

| Path | Carries | Rate and format | Evidence |
|---|---|---|---|
| SSIF0 left (DCX_REC) | receive audio to the main CPU, for the recorder, the audio scope and ICAP apps | 48 kHz; the CPU keeps the top 16 bits of 24-bit words | icom-emu `machines/ic705/notes/sq6emm.md` (audio probe) |
| SSIF0 transmit | native modulation samples from the main CPU to the DSP in the captured software routes. SQ6EMM ICAP FT8 uses slot 0 and BI1BIF APRS uses slot 1 | 48 kHz PCM in the upper sample bits of 32-bit slots | icom-emu `machines/ic705/notes/apps.md` (FT8 transmit), [APRS DMA proof](bi1bif-firmware.md#what-the-aprs-transmit-proof-establishes) |
| SSIF3 left (DCX_FMT) | RTTY/decoder audio | 48 kHz | [../common/hardware/peripheral-map.md](../common/hardware/peripheral-map.md) |
| SSIF3 right | the band scope from the FPGA: 7 blocks of 36 words a frame, 475 points | — | [../common/links/fpga-link.md](../common/links/fpga-link.md) |
| SSIF5 (DCX_LAN) | WLAN audio | 48 kHz | the same |
| P0_5 (RTD, via R219) | RTTY decoder output from the SHARC as a GPIO bit stream; the CPU assembles the 5-bit codes | — | BI1BIF `docs/HARDWARE.md`; `docs/MAIN_CPU_DECODE.md` |
| DDX_DVI / DDR_DVO | digital audio between the IF DSP and the DV DSP | not traced | SM page 167 |
| USB audio | analog: codec side ↔ PCM2901E ↔ USB; "AF" or a 12 kHz IF, selectable | the PCM2901E's own rates | BM p. 8-15; SM page 47 |
| Voice recorder | WAV files at 8 kHz | 8 kHz | BI1BIF `docs/HARDWARE.md` (audio row) |

Open705 adds the SHARC end of these lines ([SM p81], [HW]; source: Open705 (MIT), va3bpf,
`docs/ic705/DSP.md` "Links between the ARM and the SHARC", commit 4fc97be): `DCX_FMT` is SHARC DAI
P10 to SSIF3 (P7_10), `DCX_LAN` DAI P05 to SSIF5 (P2_6), `DCR_PLAY` the CPU's SSIF0 transmit
(P2_11) into DAI P09, and `DCX_REC` DAI P02; all share the FPGA's 48 kHz bit and frame clocks on
P2_8/P2_9, and each line carries 96,000 words a second whether used or not. Stock already routes
DAI P09 to SPORT5B. The microphone is the right ADC channel of codec IC251, after 21 dB of PGA,
into SPORT3B (DAI P19); codec IC301's ADC (the USB and Bluetooth modulation inputs) enters on
SPORT0A (DAI P11) (**confirmed (radio)** for the microphone path, measured on a radio by the
Open705 project; the rest Open705's claim; not independently checked).

Because USB audio crosses the board as an analog signal through the PCM2901E, it has no DC
response and its level depends on analog gains, not on numbers in the firmware. That matters to
anyone hoping for a flat FM data path over USB: see "Issue #6" below.

### The SHARC serial ports: SPORT to DAI map

The 705 Emulator session read the SHARC 3.06 program's serial-port set-up (27 Dec 2026,
**confirmed (static)**). All eight SPORTs are I²S slaves clocked by the FPGA's bit clock (DAI
`P04` / ball L14) and frame clock (DAI `P14` / N14), with 32-bit slots; the B halves of SPORT0 and
SPORT1 are disabled, and the PCM2901E has no SPORT (it is analogue only, through IC301). Fourteen
DMA chains of eight words each are armed at `0x12d71c`–`0x12d76a` and serviced by the ISR at
`0x1256f9`.

| SPORT | Dir | DAI pin / ball | Net | Endpoint |
|---|---|---|---|---|
| 0A | RX | `P11` / J12 | `DAR_MIC2` | from IC301 |
| 1A | TX | `P12` / M14 | `DAX_DET2` | to IC301 (USB/Bluetooth analogue codec) |
| 2A | TX | `P03` / L1 | `DFX_TXIF` | to the FPGA (transmit baseband) |
| 2B | TX | `P13` / P7 | `DAX_DET1` | to IC251 (speaker/phones AF) |
| 3A | RX | `P07` / M8 | `DFR_SCIF` | from the FPGA (band scope) |
| 3B | RX | `P19` / P6 | `DAR_MIC1` | from IC251 (microphone) |
| 4A | RX | `P01` / N6 | `DFR_RXIF` | from the FPGA (main RX IF) |
| 4B | RX | `P06` / M11 | `DFR_WFM` | from the FPGA (wide FM) |
| 5A | RX | `P08` / M13 | `DDR_DVO` | from the DV DSP |
| 5B | RX | `P09` / N11 | `DCR_PLAY` | from the ARM |
| 6A | TX | `P05` / M12 | `DCX_LAN` | to the ARM |
| 6B | TX | `P10` / L11 | `DCX_FMT` | to the ARM |
| 7A | TX | `P20` / L12 | `DDX_DVI` | to the DV DSP |
| 7B | TX | `P02` / N8 | `DCX_REC` | to the ARM (recording) |
| 0B, 1B | — | — | — | disabled |

This agrees with the endpoints Open705 gave for `DCX_FMT`/`DCX_LAN`/`DCR_PLAY`/`DCX_REC` and the
microphone and USB-codec paths above, and fills in the ball names and the full set. What each
carries (**inferred** from the callbacks): SPORT2A the transmit baseband I/Q to the FPGA
(`0x12ee75`/`0x12f270` → `0x12e4ac` → `b2991`/`b2995`); 2B the speaker AF; 1A the USB/Bluetooth
audio; 7A the FM discriminator to the DV DSP (`b298d`/`b299d`, before the AF filter); and 6A/6B the
ARM `LAN` and `FMT` streams, whose payloads depend on the mixer/monitor selection.

### How the SHARC chooses each codec

Each MAIN set carries two audio codecs, IC251 and IC301, and either can be an **AK4951A** (TWI
address `0x12`) or a **TLV320AIC3105** (TWI `0x18`);
[hardware-reference.md](hardware-reference.md#1-boards-and-the-ic-census) lists the parts.
The stock SHARC 3.06 program decides which part each one is at reset, and the main CPU is not
involved (the 705 Emulator session's reading, 27 Dec 2026; **mechanism confirmed (static)**): it
samples `FLAG11` (into `b2d2c` at `0x12762e`) and `FLAG12` (into `b2d2d` at `0x12763d`) on the reset
nets `PDN_CODEC1`/`PDN_CODEC2` before those nets are driven, and each flag **independently** picks
the AK4951A or the TLV320AIC3105 for its codec — two separate decisions, not a single
board-revision bit. Codec control then runs over the SHARC's own TWI master (writer `0x1275cd`),
with SRU2 switching the bus between `SCL`/`SDAT` (DPI `P13`/`P14`, IC251) and `SCL2`/`SDAT2` (DPI
`P10`/`P11`, IC301). The program holds a register=value start-up list for each part (for the TI
part, register `09 = 20` selects 24-bit I²S, for instance).

This is the cause behind Icom's rule that downgrading below 1.26 fails audio on the later-codec
boards. DSP program **3.02 (firmware 1.24) has AK4951A-only start-up with no part identification**:
it never samples `FLAG11`/`FLAG12`, stores `TWIMADDR` exactly once (`= 0x12`), and holds only the
two AK lists — no `0x18` list, no selection read, no branch. **3.03 (firmware 1.26) adds the
identification**: a short delay and the two `FLAG` samples before the reset nets become outputs,
then a per-position branch to the TLV320AIC3105 lists (sampled high = AK `0x12`, low = TI `0x18`,
each codec independently). The TWI writer, the bus selectors and all 46 DAI routing writes are
unchanged across 3.02/3.03/3.06, so 1.26 is not a timing or bus fix — it adds the TI part (3.06
differs from 3.03 only by relocation). So the downgrade floor is the TI codec: a board fitted with
a TLV320AIC3105 needs firmware 1.26 or later (**confirmed (static)**; the causal link to Icom's rule
**inferred**). Not established: which physical boards carry the TI part, the electrical origin of
the sampled levels, and whether any release existed between 1.24 and 1.26. See F6 in
[open-questions.md](open-questions.md#firmware-and-the-update).

### What the WLAN stream carries (no I/Q on the ARM side)

The RS-BA1 audio stream over the WLAN (Audio port 50003) carries the same 48 kHz demodulated audio
as the other paths, not I/Q. On the ARM, the LAN server has **no I/Q negotiation, endpoint or
producer**: the stream control (`0x201f8344`) handles only requests `0100`–`0105`, and the stream
handler (`0x201f78c4`) has no stream-type selector (**confirmed (static)**, the 705 Emulator
session's reading of 705E140, 27 Dec 2026). What the "WLAN AF/IF Output" menu offers is not I/Q but
a switch of that one audio stream to the receiver's 12 kHz IF: the setting (`0x202f0258`, byte
`0x203eaac5`, copied to `0x203e1e5f`) selects AF or the 12 kHz IF ([inferred]; Advanced Manual
p. 11-2).

The stream-request codec and rate fields the ARM accepts (**confirmed (static)**, with a session
run in the emulator; the full RS-BA1 field layouts are on
[../common/civ/rs-ba1.md](../common/civ/rs-ba1.md)):

| Field | Accepted | Rejected |
|---|---|---|
| RX codec | `1`/`2`/`4` = µ-law / PCM8 / PCM16 mono, **and** an unadvertised stereo `8`/`16`/`32` | others |
| TX codec | `1`/`2`/`4` only | others |
| Sample rate | 8000, 12000, 16000, 24000, 48000 | 11025, 22050, 32000, 44100, 96000 (answered `-4`) |

Rates are compared on their low 16 bits only. The capability record advertises codec masks `07`/`07`
and rate masks `018b`/`018b` (station and access-point alike). The **unadvertised stereo mode is not
I/Q**: stereo audio is two audio channels, not I and Q. The SHARC side has now been examined too (the
705 Emulator session's reading of the SHARC 3.06 program, 27 Dec 2026): the receive IF does arrive
at the SHARC as I/Q (on SPORT4A, buffers `b2940`/`b2944`), but nothing forwards raw IF I/Q to the ARM
unconditionally — the SPORT6A/6B transmit links to the ARM (`DCX_LAN`, `DCX_FMT`) are mixer-dependent
and their net names do not prove raw I/Q. So there is **no raw-IF-over-LAN path**: confirmed (static)
on the ARM side, inferred on the SHARC side. This closes gap C4; see the
[SPORT to DAI map](#the-sharc-serial-ports-sport-to-dai-map) and C4 in
[open-questions.md](open-questions.md#ci-v-and-connectivity).

## The FM-data question (SQ6EMM issue #6)

A user asked SQ6EMM for a flat FM-D path for high-speed packet and 4FSK. In
receive, toggling FM-D did not send new mode words to the DSP or FPGA. The
ARM recorder copied the PCM supplied by the modeled DSP. **AF/IF Output → IF**
sets opcode `0x01` bit 13 and selects the existing 12 kHz receive IF.

A follow-up ran the unchanged export 1.40 ARM firmware in QEMU with the
official decoded IC553 image attached as read-only flash. At 14.100 MHz and
FM FIL1, the microphone PTT set request `0x400`, reached transmit state 3
and status `0xbe`, and returned to receive state 0 on release. The display
showed FM or FM-D throughout each keyed run. Idle `0x80000000` polls were
excluded from the word lists.

| Settings and active route | FM PTT entry | FM-D PTT entry |
|---|---|---|
| Factory settings, DATA OFF MOD `MIC, USB`, DATA MOD `USB` | `020011a6 00000102 45800000 58000080 00800102 00800512` | `020011a6 00000106 45800000 00800106 00800516` |
| DATA OFF MOD and DATA MOD both set to `MIC` in the stock menu | `020011a6 00000102 45800000 58000080 00800102 00800512` | `020011a6 00000102 45800000 58000080 00800102 00800512` |

With MIC configured in both profiles, release words also matched
(`00800102 020001a6 00000106 45800000 58000000 01841651 00400106 01841650`).
With factory source selection, only source-related class `0x00` bit 2 and
the `0x58` mic-drive word changed at entry. The stock ARM composer at
`0x2011a8c8` builds `0x58` from working bytes at `0x203e1e54`,
`0x203e1e5b` and `0x203e1e9d`. The trace gives a concrete source-routing
difference and no extra mode/filter command under this fixed-source test.
The conclusion is scoped to export 1.40, FM FIL1, these two route profiles
and the simulated board. The simulator does not execute the SHARC
modulation code. The USB and MIC physical inputs and the actual
pre-emphasis, limiting and baseband transfer remain separate questions.

Reproduction uses local QEMU's `ptt` property and `RZA1H_DEBUG=dspfpga`.
Change both source profiles through **SET → Connectors → MOD Input**,
record a mode screen and validate guest state `0x203809a0` around each
PTT edge. The stock control path runs entirely in QEMU. See
[what BI1BIF's APRS replay measures](bi1bif-firmware.md#relationship-to-a-flat-fm-path) ·
[SQ6EMM issue #6](https://github.com/sq6emm/icom-custom-firmware/issues/6).

## Disagreements and open points

- **The converter parts, resolution and rates** are not documented. The 64.512 MHz sampling rate
  is an inference from the clock tree. A board photograph showing the ADC and DAC markings would
  settle the parts; the FPGA bitstream or a scope on the converter clocks would settle the rates.
- **Who answers on RSPI3**: the SHARC, the FPGA or both. The nets point at the SHARC (see
  [../common/links/dsp-protocol.md](../common/links/dsp-protocol.md)). Open705 finds that the SHARC
  answers (its own SHARC program does, and stock's version tags are read by the SHARC from the
  flash), while the FPGA, on the same clock, select and data-in lines, takes the boot words and
  acts on the scope span words itself (Open705's claim; not independently checked).
- **The FPGA-to-DSP stream (recorded 13 Dec 2026).** The 12 kHz at 36 kHz figure (VA7OJ, secondary)
  disagrees with Open705's radio capture: 48,000 complex samples a second on SPORT4A, flat to about
  ±12 kHz (**confirmed (radio)**, measured on a radio by the Open705 project). Both may describe
  different things (a usable bandwidth against a sample rate), but the 36 kHz rate is not what
  Open705 saw on the wire. The measurement is preferred here.
- **What the FPGA does exactly** (DDC filter chain, decimation, the scope FFT or sweep) is not
  known; the bitstream has not been examined for the IC-705 as it has for the IC-9700.
- **The DV DSP's place in the audio path.** The DDX_DVI/DDR_DVO pair joins it to the IF DSP; how
  D-STAR audio and the GMSK modem are split between the two DSPs has not been traced.
- **FM-D baseband response.** The fixed-MIC replay above establishes identical ARM-to-DSP
  commands for FM and FM-D at FIL1. Identifying the final SHARC modulation buffer and its
  processing, and measuring the physical transfer function, remain open.
- **`58` is microphone gain, not RF POWER (corrected 24 Nov 2026).** Earlier versions of this
  page read the DSP's `58` word's low byte as the live RF POWER. An independent static analysis, 24 Nov 2026 (icom-emu), confirmed in the
  emulator, found it to be the microphone-gain drive word (built from `0x20380268` via
  `0x20060fdc`); poking it changed drive, not power. RF POWER is requested at `0x203e1e55`,
  worked out at `0x20380709`, and reaches the PA through the first serial DAC (channel 1, APC),
  not RSPI3 (see the Transmit table and [firmware.md](firmware.md)).
- **IC472/IC551 are multiplexers, not relays (corrected 27 Dec 2026).** Earlier editions of this
  page called the HF preselection IC472/IC551 relays. The RF unit page (SM page 59) shows them as
  SN74CBT3251 8:1 analogue multiplexers; the RF unit's HF preselector has no relays.
- **The 33–75 MHz low-pass is on PA-A, not FILTER (corrected 27 Dec 2026).** The FILTER board
  carries six HF low-pass sections up to 33 MHz (SM page 63); the 33.0–74.8 MHz section
  (RL661/RL662, driven by L7SS/L7RS) is on the PA-A unit (SM page 60).
- **"Bluetooth is a DATA MOD source = `0x02`"** (iqw1345, in SQ6EMM's issue #5) is half right:
  `0x02` is the Bluetooth bit of the transmit source mask, but it is set by the Bluetooth PTT or
  headset path (`0x20060b84`), not chosen in the DATA MOD menu. That still explains FT8 over
  Bluetooth working on his radio. The settings records that hold the menu value were not traced
  (IC-705 session test results, 22 Nov 2026, claim 3).

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| Direct sampling below 25 MHz; down-conversion IF sampling 25–200 and 400–470 MHz; IF 38.85 ± 0.5 MHz | SM page 3; BM p. i (features) and p. 11-2 | confirmed |
| HF/VHF/UHF filter banks, mixer, PLL, LO filter edges, IF filter edges | SM page 166 (RF block diagram), read visually | confirmed |
| High-side LO | arithmetic on the LO filter edges | inferred |
| ADC and DAC not named | SM pages 42, 50, 167 | confirmed |
| TCXO 64.512 MHz buffered to DACCLK, FPGA, ADC and REF_CLK | SM page 167 | confirmed |
| ADC and DAC at 64.512 MS/s; IF folds to 25.662 MHz | clock tree on SM page 167, arithmetic | inferred |
| "except for ADC aliasing" | SM page 4; BM p. 11-2 | confirmed |
| Modulation systems | SM page 3 | confirmed |
| PA-A chain, filter unit LPFs, power detectors | SM page 166 | confirmed |
| 25–75 MHz transmit through the IF | "25–470 MHz TX" label, SM page 166 | inferred |
| SSIF channel roles and the scope stream | [../common/hardware/peripheral-map.md](../common/hardware/peripheral-map.md), [../common/links/fpga-link.md](../common/links/fpga-link.md) | confirmed (emulator) |
| Receive ring copies modeled PCM, FM-D changes no receive control traffic, IF output is opcode `0x01` bit 13 | icom-emu `machines/ic705/notes/sq6emm.md` ("What the main CPU tells the DSP about FM") | confirmed (emulator, receive) |
| Captured transmit modulation slots and sample delivery | icom-emu `machines/ic705/notes/apps.md` (FT8 transmit), [BI1BIF APRS grant and DMA replay](bi1bif-firmware.md#what-the-aprs-transmit-proof-establishes) | confirmed through the ARM output boundary in software |
| 12 kHz IF output over USB and WLAN | BM p. 8-15 | confirmed |
| No I/Q on the ARM LAN server (control `0x201f8344`, stream handler `0x201f78c4`); "WLAN AF/IF Output" (`0x202f0258`) switches the audio stream to the 12 kHz IF; RX/TX codec and rate accept table; stereo ≠ I/Q | the 705 Emulator session's reading of 705E140, 27 Dec 2026; Advanced Manual p. 11-2 for the AF/IF setting | no I/Q on the ARM side confirmed (static), with a session run in the emulator; AF/IF meaning inferred; SHARC side open (gap C4) |
| Transmit source mask, DATA MOD table, Bluetooth bit `0x02` replacing MIC | IC-705 session test results, 22 Nov 2026, claim 3 | confirmed (static) |
| `58` word is microphone gain (`0x20380268`), not RF POWER; RF POWER (`0x203e1e55` → `0x20380709`) reaches the PA via serial DAC channel 1 (APC) | an independent static analysis, 24 Nov 2026 (icom-emu) | confirmed (emulator) |
| RTTY decoder output on P0_5 | BI1BIF `docs/HARDWARE.md` (audio/IQ table), `docs/MAIN_CPU_DECODE.md` (J1.40 replay) | confirmed by BI1BIF |
| Recorder WAV at 8 kHz | BI1BIF `docs/HARDWARE.md` | confirmed by BI1BIF |
| FPGA-to-DSP stream 12 kHz wide at 36 kHz | VA7OJ, as quoted in icom-emu `machines/ic705/notes/sq6emm.md` | secondary; unchecked; contradicted by Open705's capture |
| FPGA → SHARC I/Q at 48 kS/s, mirrored; WFM demodulated in the FPGA; transmit I/Q on SPORT2A; ADC/DAC programmed by the SHARC; relay pulses; tracking-filter calibration; DAI line map | Open705 (MIT), va3bpf, `docs/ic705/DSP.md`, `src/dsp/board.c`, `src/drivers/radio.c`, commit 4fc97be | confirmed (radio), measured on a radio by the Open705 project, where so marked above; otherwise Open705's claim; not independently checked |

## Credits

The RF and IF structure is Icom's, read from the service manual's block diagrams and cited by
page. The FM-data analysis and the audio measurements are the 705 Emulator session's (icom-emu,
MIT), done for SQ6EMM's issue #6 (SQ6EMM, MIT). BI1BIF (no licence; facts used with credit)
traced the RTTY and receive-audio paths on J1.40.
