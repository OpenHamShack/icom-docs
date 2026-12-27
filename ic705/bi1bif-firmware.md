# IC-705 firmware audit: BI1BIF v1.6.1 and Icom 1.40

**Audit date:** 29 November 2026. Icom's current IC-705 firmware is **1.40**, dated
**21 August 2025**. Icom distributes distinct export (`705E140.dat`) and Japanese
(`705J140.dat`) images. BI1BIF **v1.6.1**, dated **26 November 2026**, is the
version of the community patch applied to those images. The converter builds
the matching variant locally from the original DAT. Stock 1.40 provides
D-STAR DV. The patch also adds receive modes for other digital voice
systems and separate packet, SSTV and FT8/FT4 features. This page covers
what the patch changes in the images, the APRS transmit evidence and what
both say about a flat FM path; the added digital voice modes are outside
this documentation's scope. [Icom export release][icom-e],
[Icom Japanese release][icom-j], [BI1BIF release notes][release],
[BI1BIF converter][converter].

## Package comparison

The official E140 and J140 archives were downloaded from Icom. For each
region, the stock DAT, downloaded XOR delta and patched DAT were checked
against the BI1BIF release manifest. The converter expands the gzip delta
and XORs it with the region's stock DAT. The stock and patched DATs were
then decoded with the IC-705 flash builder and SQ6EMM decoder in `icom-emu`.
[Icom export release][icom-e], [Icom Japanese release][icom-j],
[E140 manifest][manifest-e], [J140 manifest][manifest-j],
[converter implementation][app], [DAT region map](firmware-architecture.md#package-layout-and-ownership).

| Artifact | Bytes | SHA-256 |
|---|---:|---|
| Stock `705E140.zip` | 8,569,218 | `ee4336193485790f8addcb15af79cb92aec701bb70d3734b176af446dde958d7` |
| Stock `705E140.dat` | 12,279,020 | `132383f8388641d02d0fadaccf9878d01a1960fa77a028328f0eb33dcfbc147b` |
| v1.6.1 compressed E140 XOR delta | 2,454,571 | `2d53cc21f8847d746442a4c3bb1d79257eb80e76d2565c4877746b9c4c56c1d1` |
| Patched `705E140.dat` | 12,279,020 | `e9f8a0e24e4c0b2df322be976102ffb79ce2647d7a746a3226f37ba5ffe901d1` |
| Stock `705J140.zip` | 8,534,581 | `0bd11ab2dc9c9dbf38840dadcc825b0c0a030b7eacb4f050fc585e386f9fa833` |
| Stock `705J140.dat` | 12,259,086 | `2522f62211ad5fdb313e793f94bb0574a22327660bdbde47ba9124f424114e45` |
| v1.6.1 compressed J140 XOR delta | 2,495,917 | `474d9c71a5cef66eaace2d69d0c4c9f04633e465aa39f48b45a2806f5ff91f5a` |
| Patched `705J140.dat` | 12,259,086 | `e164686de88f818f720529ec90920a7d7366e0e4e4a20edf1ee0600efcccfc94` |
| Common decoded IC553 image, all four DATs | 2,097,152 | `0bf7c9921e3c603dda92a7cac2f688a100f39084fd4fe115efcf82d454fdadf4` |

For each region, the stock and patched versions have byte-identical headers
`[0, 0x64)`, decoded 64 KiB bootstrap/loader and decoded constant region
`[0x600000, 0x9c0000)`. After the changed main-domain digest, all stored
bytes from DAT offset `0x9c0074` onward also match for each region. This
includes the separate auxiliary and WLAN domains and the entire IC553
image, covering the SHARC IF DSP, the C5517 DV DSP and the FPGA. The
firmware-side additions are all in the main CPU domain. **Confirmed by
byte comparison on E140 and J140.**

| Variant | Stock → patched compressed application bytes | Stock → patched expanded application bytes | Expanded application MD5, stock → patched |
|---|---|---|---|
| E140 | `0x1f9da8` → `0x207135` | `0x364ddc` → `0x381180` | `62fbe39f29bcf0b3cc341b861912047d` → `8d68e71ea6b6360914cd19738570e200` |
| J140 | `0x1f9c7c` → `0x206d40` | `0x364abc` → `0x381180` | `c8202dfae07bca21b2d28f6015346863` → `9b90212e2c253ae85f269d52fcc44b28` |

In the decoded main domain, E140 changes are in spans bounded by
`0x10000`–`0x261ff7` and `0x5efa80`–`0x5fffdd`, inclusive. J140 has the
same two spans and additionally uses `0x262020`–`0x26af5f` in the
factory-empty embedded auxiliary area. The separate J140 STM32 update
domains remain absent. These intervals give first and last changed offsets,
with some unchanged bytes between them. The sizes and MD5 values in the
table apply to the expanded ARM application alone.

Icom's public versions shown for 1.40 are Main 1.40, Sub 1.01, DSP Program
1.12, DSP Data 1.00, FPGA 1.01, DV DSP 1.11 and GPS 13196. The WLAN tuple is
`2.0.0.0_2.2.0.7_3.17.0.4`. Bluetooth shows 1.12 or 2.01 depending on when
the unit shipped. The update header identifies
the export ARM image as `4.52-E00`, the IF DSP record as `3.06` and the
DV DSP as `1.41`. Use public 1.40 plus the E/J region to identify the
base image. [Icom v1.40 version information][icom-e],
[Internal version fields](firmware.md#the-headers-version-fields).

The digital voice modes also need a separate module loaded from the microSD
card, which is not covered here. [SD package and install notes][converter].

## The receive hook's boundary

The added receive modes take tagged 48 kHz PCM blocks from the factory FM
receive consumer in the main CPU, so the unchanged IC553 image, and with it
the C5517's factory D-STAR modem, is untouched. That consumer carries **FM
discriminator audio** at a factory PCM boundary. That a decoder works there
does not establish an unfiltered or DC-coupled signal; BI1BIF's own source
carries alternate equalisation and timing recovery for distorted input. The
modes are receive only, and BI1BIF's validation is recorded-signal replay,
not RF. [Release validation notes][release],
[IC-705 audio and data paths](signal-chain.md#the-digital-audio-and-data-paths).

## What the APRS transmit proof establishes

BI1BIF's APRS implementation supplies 1200-baud Bell 202 AFSK as 48 kHz PCM
through the native FM modulation path. Its hook fills 36 mono samples per
block at `0x20401c14`, chooses the stock full-rate WLAN modulation scaling,
and starts producing nonzero samples only after the transmit-grant state.
This is a main-CPU modulation-audio injection point. The stock DMA alternates
two 288-byte banks, at `0x20400a40` and `0x20400b60`, into SSIF0 TDR
`0xe820b018`. The replay extracts signed samples from the upper 16 bits of
slot 1 and checks that the original receive route is restored after both banks
drain. Dire Wolf verifies the expected AX.25 frame and FCS in the resulting
WAV. [APRS modulation hook][aprs], [DMA and grant replay][aprs-test],
[FCS comparison][fcs].

**Confirmed in the author's replay.** The test supplies the DSP grant by
setting the modeled raw status and calling the stock ARM status mirror.
That evidence ends at the CPU-to-IF-DSP bus. It does not measure on-air
modulation, RF turn-around, the SHARC's signal shaping, or the ability to
preserve a four-level baseband waveform. APRS's 1200/2200 Hz tones can work
through an audio path that significantly distorts the low-frequency content of
4FSK. No digital voice transmitter is shown by this test.
[Grant stimulus][grant].

## Relationship to a flat FM path

The earlier stock E1.40 trace saw no DSP or FPGA reconfiguration when FM was
switched to FM-D **in receive**. The CPU's recorder-ring probe agreed with the
samples supplied by the simulated DSP; it did not measure the radio's RF
receive response. The stock AF/IF Output setting selects the existing 12 kHz
receive IF via RSPI3 opcode `0x01`, bit 13. This gives a host a signal before
FM audio shaping, within the available IF bandwidth. On transmit, stock E1.40
sent identical ARM-to-SHARC words in FM FIL1 and FM-D FIL1 when both input
profiles selected MIC. The factory profiles select different modulation
sources and change the source-control words. Response through the SHARC
and the analogue path remains unmeasured.
[FM-data traces and IF route](signal-chain.md#the-fm-data-question-sq6emm-issue-6),
[SQ6EMM issue #6][flat-issue].

A proposed DSP-level change would select a fixed-level FM discriminator tap
before receive de-emphasis and AF filtering. It would also route transmit
baseband to the FM modulator after voice pre-emphasis, equalisation, filtering
and compression. The candidate component is IC202's SHARC program, in the
version-3.06 record at IC553 offset `0x040000`. The exact internal taps,
control interface, timing and gain calibration are **unknown**. BI1BIF leaves
that record intact and supplies no evidence of a working stock flat TX path.
The PCM2901E route crosses analogue coupling, so changing a DSP branch alone
would not establish DC response on USB. The WLAN serial audio route is a
separate candidate whose transfer behaviour would need measurement.
[IC553 map](firmware.md#the-fpgadsp-domain-mapped),
[USB and WLAN connections](signal-chain.md#the-digital-audio-and-data-paths).

The next reproducible check is to compare native FM/FM-D modulation blocks
for additional fixed input profiles, then use an independently decoded
4FSK I/Q fixture to check the modem separately. The opt-in stereo
`tx-wav` capture in `icom-emu` already distinguishes the two SSIF0 slots
and retains idle blocks with timing. Its FT8 proof uses slot 0. The APRS
proof above uses slot 1. Keep both slots and the PTT/grant events in a
comparison. A conducted RF test would still be needed for deviation versus
input level and frequency, offset, occupied bandwidth, and leading and
trailing symbol integrity. These quantities remain unmeasured for this
route. `icom-emu` `machines/ic705/notes/apps.md` (FT8 transmit) and
`machines/ic705/tools/audio_tx_check.py` (`37029cd`).
[Outstanding signal-path questions](open-questions.md).

## Provenance

The pinned BI1BIF source is `3eee83013e096e4826a3d7b2bba8a629dcc02c90`,
28 November 2026. The repository has no blanket licence for its own patches
or prose. This audit paraphrases
its findings and records version identifiers, hashes and test boundaries.
Icom firmware, generated patches, DSP images, the SD binary and recordings
remain outside this repository. [Pinned source][pin], [BI1BIF distribution
terms][release].

## Evidence

| Claims | Source | Confidence |
|---|---|---|
| Stock and patched DATs, their sizes and digests; identical headers, bootstrap, constant region, auxiliary, WLAN and IC553 domains; all changes in the main CPU domain | Icom's E140 and J140 archives; BI1BIF's release manifests and converter; decoding with the icom-emu flash builder and SQ6EMM's decoder | confirmed (byte comparison, E140 and J140) |
| Public and internal version identifiers of 1.40 | Icom's v1.40 version information; [firmware.md](firmware.md#the-headers-version-fields) | confirmed (manual, static) |
| The receive hook's boundary | BI1BIF's source at the pinned commit and its release notes | BI1BIF's claim, confirmed by BI1BIF in recorded-signal replay only; no RF test |
| APRS modulation audio through the native FM path, the DMA banks and the restored receive route | BI1BIF's APRS hook and replay tools; Dire Wolf's frame and FCS check of the output | confirmed in the author's replay, up to the CPU-to-IF-DSP bus; on-air modulation unmeasured |
| Flat FM path: no DSP or FPGA reconfiguration from FM to FM-D in receive; identical transmit words with MIC selected | the stock E1.40 traces on [signal-chain.md](signal-chain.md#the-fm-data-question-sq6emm-issue-6) | confirmed (emulator); response through the SHARC and analogue path unknown |

## Disagreements and open points

- **Whether the receive boundary is flat.** A decoder working there does not establish an
  unfiltered or DC-coupled signal; nothing here settles it (**unknown**; see
  [open-questions.md](open-questions.md#dsp-and-fpga-mode-changes)).
- **A stock flat transmit path.** BI1BIF supplies no evidence of one; the SHARC's internal taps
  are **unknown** (above).

## Credits

BI1BIF's patches, converter, release notes and replay tools (no blanket licence; facts
paraphrased with credit, nothing copied). Icom's archives and version pages are cited, not
reproduced. SQ6EMM's decoder (MIT) and icom-emu (MIT) did the decoding.

[icom-e]: https://www.icomjapan.com/support/firmware_driver/4422/
[icom-j]: https://www.icom.co.jp/support/drivers/8603/
[release]: https://github.com/BI1BIF/IC-705-Firmware/blob/3eee83013e096e4826a3d7b2bba8a629dcc02c90/README.md
[converter]: https://bi1bif.github.io/IC-705-Firmware/#install
[manifest-e]: https://github.com/BI1BIF/IC-705-Firmware/blob/3eee83013e096e4826a3d7b2bba8a629dcc02c90/docs/converter/e140.json
[manifest-j]: https://github.com/BI1BIF/IC-705-Firmware/blob/3eee83013e096e4826a3d7b2bba8a629dcc02c90/docs/converter/latest.json
[app]: https://github.com/BI1BIF/IC-705-Firmware/blob/3eee83013e096e4826a3d7b2bba8a629dcc02c90/docs/converter/app.js#L171-L190
[aprs]: https://github.com/BI1BIF/IC-705-Firmware/blob/3eee83013e096e4826a3d7b2bba8a629dcc02c90/samples/aprs-j140-beacon.c#L515-L569
[aprs-test]: https://github.com/BI1BIF/IC-705-Firmware/blob/3eee83013e096e4826a3d7b2bba8a629dcc02c90/tools/replay_705_aprs_beacon.py#L303-L355
[fcs]: https://github.com/BI1BIF/IC-705-Firmware/blob/3eee83013e096e4826a3d7b2bba8a629dcc02c90/tools/replay_705_aprs_beacon.py#L391-L401
[grant]: https://github.com/BI1BIF/IC-705-Firmware/blob/3eee83013e096e4826a3d7b2bba8a629dcc02c90/tools/probe_705_cw_pcm.py#L23-L34
[flat-issue]: https://github.com/sq6emm/icom-custom-firmware/issues/6
[pin]: https://github.com/BI1BIF/IC-705-Firmware/tree/3eee83013e096e4826a3d7b2bba8a629dcc02c90
