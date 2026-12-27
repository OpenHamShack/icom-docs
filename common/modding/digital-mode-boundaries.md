# Where a new digital mode can run

The processing boundary differs across these six radios. The IC-7300 has a
programmable IF DSP, the IC-705 has separate IF and digital-voice DSPs, and the
IC-9700 and IC-7610 put their main digital signal processing in an FPGA. The
ID-5100 and ID-51 PLUS use a C5517 digital-voice DSP alongside analogue FM
circuits. An ARM or RX firmware change can add a menu and redirect samples
that reach the CPU. To change what happens to samples before that boundary,
first identify the processor or analogue circuit that owns the signal.

## Processors, sample paths and controls

| Radio | Stock processing path | Candidate boundary for a new mode | What remains to prove |
|---|---|---|---|
| IC-7300 | ARM configures the C6745 over SCIF5 and controls the Cyclone IV scope over RSPI2. The FPGA and DSP exchange 36 kHz IF. | CPU-side DX_FMT or DX_REC for received audio. DR_AF right for CPU-generated transmit audio. The C6745 owns modulation and demodulation at IF. | A flat RX discriminator or TX deviation path has not been demonstrated. The FPGA logic remains opaque. [IC-7300 firmware audit](../../ic7300/firmware-audit.md) |
| IC-705 | ARM routes samples and controls the ADSP-21478 SHARC. The Cyclone 10 handles RF conversion. A separate C5517 implements the digital-voice path. | BI1BIF proved a CPU-side receive decoder and an APRS transmit PCM hook. The existing AF/IF Output setting exposes a 12 kHz receive IF. A native filter bypass belongs at the SHARC's modulation boundary. | The transfer from injected PCM to deviation and the SHARC modulation code path. Stock FM/FIL1 and FM-D/FIL1 send the same words with MIC selected in both profiles. [IC-705 signal chain](../../ic705/signal-chain.md) |
| IC-9700 | Cyclone V handles most of the signal chain. The C5517 handles digital voice. The ARM accesses FPGA configuration/control through the CPLD, memory window and serial bus. | Examine the FPGA's sample paths, its recovered soft-core firmware and existing receive outputs. Keep C5517 vocoder questions separate from FPGA modem questions. | Which pre-voice PCM or digital IF is available to the ARM, and whether any existing input reaches a flat transmit modulator. [IC-9700 signal chain](../../ic9700/signal-chain.md) |
| IC-7610 | Arria V RF-FPGA processes the two receivers. The MachXO2 connects control and display CPUs to the RF unit. | The supplied USB I/Q output supports external receive experiments on supported bands. A native mode would need a verified RF-FPGA or audio entry point. | RF-FPGA logic and a native TX I/Q hook. The USB I/Q feature is an output. [IC-7610 wideband I/Q](../../ic7610/signal-chain.md#wideband-iq) · [Icom USB I/Q feature](https://www.icomjapan.com/lineup/products/147/?open=1) |
| ID-5100 | RX main CPU, Cortex-M3 control head and C5517 DSP. The documented analogue FM path bypasses the DV DSP. | For a digital voice mode, investigate the C5517 sample and control transfers and the input selector. A front-panel feature alone only changes control state. | The DSP boot and runtime handoff, digital sample routing and the analogue deviation path. [ID-5100 firmware](../../id5100/firmware.md) |
| ID-51 PLUS | RX main CPU and C5517 DSP with analogue filter and switching stages. The documented FM path bypasses the DV DSP. | Investigate the DV sample and command boundary before changing the DSP. A flat path must also account for the analogue filters and VCO modulation. | Which DSP program runs, sample/clock formats and injection point. [ID-51 PLUS firmware](../../id51plus/firmware.md) |

The four stock D-STAR models in this set are the IC-705, IC-9700, ID-5100
and ID-51 PLUS. The IC-7300 and IC-7610 can still support useful experiments
with modes that fit their receive bands and available sample outputs. D-STAR
support by itself does not identify the RF modem, provide a flat FM port,
or establish that a vocoder has the AMBE or IMBE variant another mode needs.
[Icom D-STAR lineup](https://www.icomjapan.com/explore/d-star/) · [IC-7300 specifications](https://www.icomjapan.com/lineup/products/IC-7300EUR/) · [IC-7610 specifications](https://www.icomjapan.com/lineup/products/IC-7610/)

## What the IC-705 extension demonstrates

BI1BIF v1.6.1 adds DMR, Yaesu System Fusion and P25 voice **reception** through
software on the main CPU. It taps the FM receive path, runs the decoder loaded
from `IC-705/DMRRX.BIN`, and routes decoded speech into normal speaker playback.
It leaves the stock D-STAR DSP separate. Its APRS transmitter is a useful
precedent for custom modulation audio. The published replay checks Bell 202 PCM
at the main CPU's DMA output and decodes the AX.25 packet. The replay's DSP grant
is modelled, so it does not establish an RF transmitter response for 4FSK.
[BI1BIF release and feature list](https://github.com/BI1BIF/IC-705-Firmware#radio-features) · [APRS TX injection](https://github.com/BI1BIF/IC-705-Firmware/blob/3eee83013e096e4826a3d7b2bba8a629dcc02c90/samples/aprs-j140-beacon.c#L533-L568) · [APRS replay](https://github.com/BI1BIF/IC-705-Firmware/blob/3eee83013e096e4826a3d7b2bba8a629dcc02c90/tools/replay_705_aprs_beacon.py#L303-L355)

Turning on FM-D while receiving did not send a new control word to the stock
IC-705 DSP or FPGA in the recorded trace. A menu labelled DATA can select a
different modulation source. In an E1.40 keyed replay, the stock firmware
sent identical RSPI3 commands for FM and FM-D at FIL1 when both selected MIC.
The default source settings produced different source-control words.
The 12 kHz receive IF selection is a distinct, observed control. Sensitivity
to the analog source and the actual keyed SHARC signal path remain open.
If the transmitted waveform has to bypass pre-emphasis, filtering or limiting,
the next static targets are the WLAN modulation path and the final SHARC
modulator input. A patch could retain the standard FM/DV paths and provide an
explicit flat route. There is no demonstrated stock switch or tested SHARC
bypass yet. [IC-705 FM-data traces](../../ic705/signal-chain.md#the-fm-data-question-sq6emm-issue-6) · [Open flat FM request](https://github.com/SQ6EMM/icom-custom-firmware/issues/6)

## Evidence needed for TX work

1. Verify a codec and modem separately. Start with known speech frames or an
   agreed bit pattern. Generate a file of complex I/Q and have an independent
   decoder confirm the recovered symbols, frames and payload. This gives a
   reference waveform without transmitting it.
2. Trace where the radio first accepts a candidate sample stream. Capture the
   control changes and sample format at that boundary. For example, on the
   IC-705 compare FM and FM-D from the same modulation source and capture the
   DSP command stream and SSIF0 transmit samples around the grant.
3. Establish what processing happens between that boundary and the RF
   modulator. On a suitable conducted test setup, use known sample sequences
   to measure deviation, near-DC response, filter delay and occupied
   bandwidth. A voice-audio path may decode 1,200-baud AFSK yet distort a
   four-level FSK waveform.
4. Verify the protocol-specific timing separately. Fusion uses FDMA with
   C4FM. DMR air-interface frames use two 30 ms slots, and repeater operation
   adds synchronisation requirements. Verify DMR slot alignment against an
   independent receiver and distinguish Fusion narrow-voice from wide-voice
   codec requirements. [Yaesu System Fusion](https://systemfusion.yaesu.com/what-is-system-fusion/) · [ETSI DMR air interface V2.7.1](https://www.etsi.org/deliver/etsi_ts/102300_102399/10236101/02.07.01_60/ts_10236101v020701p.pdf)

## What a full file audit establishes

Each model's audit gives the version, source, archive fingerprint and the
regions or records that account for the updater bytes. It distinguishes where
a payload is stored, where it executes, and which processor or peripheral it
controls. The package can supply firmware for more than one processor. Some
regions are versioned configuration or audio data, some executable, and some
opaque. Complete byte accounting does not give the purpose of every machine
instruction, FPGA LUT or DSP coefficient. The model pages record the narrower
limits that matter for the proposed mode work.
