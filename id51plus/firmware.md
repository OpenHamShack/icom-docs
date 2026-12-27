# ID-51 PLUS firmware and digital signal path

Icom groups the original ID-51A/E PLUS and the 50th Anniversary Limited Edition under one firmware family. The current export archive for these models is Release E5. Japanese PLUS/50th Anniversary uses J5. The earlier plain ID-51A/E and the later PLUS2 have separate support listings. On this page, E4 and E5 refer to the **original PLUS** unless marked PLUS2. [Icom PLUS E5](https://www.icomjapan.com/support/firmware_driver/2585/), [Icom PLUS J5](https://www.icom.co.jp/support/drivers/4511/), [Icom PLUS2 E4](https://www.icomjapan.com/support/firmware_driver/2586/), [Icom original ID-51 software](https://www.icomjapan.com/support/firmware_driver/3255/)

## Release and package verification

On 29 November 2026 the fresh official E5 archive matched the retained file byte for byte. The official J5 and PLUS2 E4 archives were also downloaded and verified. The E5 archive includes the full RX program and DSP 1.05. J5 carries only a placeholder for the RX program; its actual DSP bytes and RX programming helper are identical to E5. Icom's E5 and J5 notes describe the same DV standby-beep fix after keying up a repeater. Their shared firmware-update guide specifies a cable update via OPC-2350LU or OPC-2218LU. Firmware updates are separate from SD data, memories and programming software. [Icom E5](https://www.icomjapan.com/support/firmware_driver/2585/), [Icom J5](https://www.icom.co.jp/support/drivers/4511/), [Icom update information](https://www.icomjapan.com/support/manual/1926/)

| Package | Published | ZIP bytes | EXE bytes | ZIP SHA-256 |
|---|---|---:|---:|---|
| [PLUS E5](https://www.icomjapan.com/support/firmware_driver/2585/) | 31 January 2020 | 1,593,750 | 2,915,840 | `b56d3131251d079e8d7c887343d496824d4554481be44203a61f5dcd3427b953` |
| [PLUS J5](https://www.icom.co.jp/support/drivers/4511/) | 24 January 2020 | 535,725 | 1,342,464 | `16510c12905a07583cb80f33fa658cfa9fb72ba9f80368b6d7aa2fa784196502` |
| [PLUS E4](https://www.icomjapan.com/support/firmware_driver/2450/) | 13 December 2019 | 1,593,176 | 2,915,328 | `0d6cf0e9cedb29fe4d7b43069890befa40bb9d6a54c8702a30ac7e6ae9955c25` |
| [PLUS E3](https://www.icomjapan.com/support/firmware_driver/2449/) | 5 December 2019 | 1,593,122 | 2,915,328 | `fd75ab618c84ff223cd0a7415ea07e770348b40175a7c35f7ccdd27321ec2539` |
| [PLUS2 E4](https://www.icomjapan.com/support/firmware_driver/2586/) | 31 January 2020 | 1,607,109 | 2,915,840 | `4e2cc0fe299fc287fd85a1c9ef26b0b2c714d27d0e502e663057f3567e60a240` |

Each ZIP contains one DEFLATE-compressed executable. All member CRCs passed. The latest member names are `51PLUS_fu_release_e5.exe` and `51PLUS_fu_release_j5.exe`. Their SHA-256 values are `1fb4a1891c6d21d2ef60cdb6ee9f182cd1342412ab2b5c636175d7d358b91577` and `6aff2dff93f7bb440268f89abf8525707e1d2846cf4f19a3b187bd7aea2da55f`, respectively. The end-of-central-directory record accounts for each archive’s end.

## File accounting

Like the [ID-5100 package](../id5100/firmware.md#file-accounting), the updater is i386 PE32 at image base `0x00400000`. The firmware arrays reside in `.data`, with an eight-byte inclusive little-endian range header and one encoded byte per destination byte. The accumulator resets for each array and applies the family’s 27-byte host-table transform. The table VA is `0x0064f3c2` for E5 and `0x004cf3c6` for J5. The host table, PE structures and resource data are outside the destination arrays. All eight PE sections are file-backed and consecutive after the `0x600`-byte header, with no overlay or PE certificate. The 52 resource leaves include Windows version strings, icons, dialogs and form data. This identifies and accounts for both complete files without assigning behavior to every host-code or initializer byte. The original static procedure and parser are recorded in icom-emu `19232f5:docs/radios/id5100-updaters.md` and `19232f5:tools/icom_wired_extract.py`.

| Section | E5 file range, half-open | J5 file range, half-open |
|---|---|---|
| `.text` | `0x600–0xa2800` | same |
| `.data` | `0xa2800–0x257e00` | `0xa2800–0xd7c00` |
| `.tls` | `0x257e00–0x258000` | `0xd7c00–0xd7e00` |
| `.rdata` | `0x258000–0x258200` | `0xd7e00–0xd8000` |
| `.idata` | `0x258200–0x25ac00` | `0xd8000–0xdaa00` |
| `.edata` | `0x25ac00–0x25ae00` | `0xdaa00–0xdac00` |
| `.rsrc` | `0x25ae00–0x2bce00` | `0xdac00–0x13cc00` |
| `.reloc` | `0x2bce00–0x2c7e00` | `0x13cc00–0x147c00` |

The host `.data` prefix `0xa2800–0xa5030` is the same extent in both. E5 has 1,739,642 encoded payload bytes and 24 header bytes. Its `.data` suffix spans `0x24dbc2–0x257e00`. J5 has 166,780 encoded bytes including the placeholder, the same 24 header bytes, and 2 alignment bytes after the placeholder at `0xa5386`. Its suffix spans `0xcdbc6–0xd7c00`. Those ranges account for all `.data` bytes in both PEs.

| Domain | E5 header | J5 header | Destination | E5 bytes |
|---|---:|---:|---|---:|
| RX helper | `0xa5030` | same | RX RAM `0x028c–0x05cf` | 836 |
| Main RX | `0xa537c` | same | update `0xe80000–0xffffff`, CPU `0xffe80000–0xffffffff` | 1,572,864 |
| C5517 DSP | `0x225384` | `0xa5388` | DSP SPI `0–0x28835` | 165,942 |

J5’s main record covers just `0–1` and does not contain reset vectors. The decoded E5 main has a big-endian reset vector at `0xfffffffc` targeting `0xffffc4ce`, an internal tag `1.01-000` at image offset `0x480`, and Smalight OS 3.10 for big-endian RX600. The E5 flash contains executable code below `0xfff00000`. The leading 512 KiB contributes to the program. RX instruction fetch and data access have the same endian distinction as on the [ID-5100](../id5100/firmware.md#file-accounting). The observed RX register layout and 1.5 MiB executable range support RX610-class silicon. A PLUS-specific board parts list is still needed to confirm the exact MCU part. [Renesas RX610 hardware manual](https://www.renesas.com/en/document/mah/rx610-group-users-manual-hardware-rev120?r=1054406)

The main image SHA-256 is `e9748d03f08ee90578a805aab50a9def78eefab120e008c5328bae658023f030`. The programming helper SHA-256 is `1337216d438cd49e7ab81da2f56c30cdc2d830d6920d241d7f37c32c84547068`. PLUS E3, E4 and E5 have identical main programs, helpers and DSP boot tables. Among the decoded radio payloads, the difference affecting the releases lies in the DSP application table. Its SPI image grew from 165,462 bytes in E3 (DSP 1.03) to 165,518 in E4 (DSP 1.04) to 165,942 in E5 (DSP 1.05). PLUS2 E4 uses the identical helper but its different RX main is tagged `1.02-000` and its DSP app image differs. Its DSP payload is 166,030 bytes. The common DSP version display does not establish interchangeable builds.

## DSP image and hardware controls

The E5/J5 DSP SHA-256 is `6acb0fd206b506cb728348c01be027cff5795025d069ac33bed5a0275d50a417`. Both TI serial8 tables parse to complete, bounded sections. All bytes between the tables are `0xff`. The array ends exactly after the application table’s zero-count terminator. The app’s DSP word `0x60` holds `1.05-0000` and `4.12-0000`. The role of the second string is unconfirmed. PLUS2 E4 also reports `1.05-0000` but carries `4.22-0000` and enters its application at byte `0x1efa8` rather than `0x1ef5c`. The PLUS/PLUS2 boot table is byte-identical. [TI SPRABP1A serial8 format, §3.1, Table 3](https://www.ti.com/lit/an/sprabp1a/sprabp1a.pdf)

| Table | SPI extent, half-open | Entry byte | Setup entries | Loaded spans, DSP word addresses inclusive |
|---|---|---|---:|---|
| Boot | `0x0–0x1548` | `0xf31a` | 9 | `7000–7920`, `7922–79bd`, `79be–79e2`, `79e4–79f8`, `7f80–7fff` |
| Application | `0x10000–0x28836` | `0x1ef5c` | 0 | `0060–0073`, `0080–00ff`, `4c8e–55a3`, `8000–807b`, `807c–80e5`, `8100–c8b7`, `e1b0–f656`, `f658–f7f3`, `f7f4–f834`, `10000–15b1a` |

The table compares with the ID-5100 at the structural level. The two radios share `0x09aa`, an app directory at SPI `0x10000`, version data at DSP word `0x60`, and a section with the same `0x10000–0x15b1a` destination extent. The E5 and E8 section bytes at that extent differ, as do all other sections with matching start addresses. Format and extent alone do not establish common codec code or interchangeability.

| Interface | Evidence and boundary |
|---|---|
| Main RX → panel and controls | E5 firmware owns the LCD writes and inputs directly. The earlier board’s schematic labels the five serial LCD signals on P80–P84 and the two encoder pairs on PD0–PD3. The E5 display stream corroborates this organization. The update has no separate display-controller image. Exact LCD controller silicon in the PLUS module is unknown. |
| Main RX → C5517 control | The earlier schematic shows synchronous DSP signals, strobe, request, reset, and power-down. The E5 RX code owns SCI3 framing and selects model-specific report and bulk data buffers. The converter sample format remains open. |
| DV receive audio | On the original LOGIC board, discriminator output goes via analog filters and amplifiers, ADC IC19 and C5517 IC18, then through linear codec IC25 into the analog AF and speaker path. These are candidate boundaries to confirm on an actual PLUS board. |
| FM/FM-N transmit | On the original LOGIC board, microphone audio crosses the mute switch, analog high-pass and IC25 voice filters, then a mode switch and level-control path before VCO modulation. It bypasses the DV DSP. |
| DV transmit | On the original board, the codec sends samples to C5517 and takes the generated signal back through low-pass and switched stages before modulation. This gives a plausible sampled path for new waveforms, subject to proving the response and routing on PLUS hardware. |

The original ID-51A/E service manual identifies LOGIC IC5 as R5F56107WNBG, IC18 as TMS320C5517AZCHA20, and IC20 as EN25Q40 512 KiB SPI flash. The two M24M01 EEPROMs cover settings and the GPS-side bus. These are hardware facts for the **original ID-51A/E**. The PLUS E5 updater confirms an RX main program and a C5517-format DSP image. It does not independently identify equivalent PLUS components or prove the precise physical flash size. The package omits the silicon ROM, the rest of the DSP flash after the second table, external memories and calibration. No separate FPGA/CPLD is identified in the original parts list, the signal path or any PLUS update payload. [ID-51A/E service manual S-14914XZ-C1, §§4, 6, 10–11](https://www.radiomanual.info/schemi/ICOM_VU/ID-51A_E_serv_2013.pdf), [TI C5517 datasheet](https://www.ti.com/lit/ds/symlink/tms320c5517.pdf)

### Stock E5 SCI3 receive and transmit paths

At `0xffed2213`, the E5 RX program sets up SCI3 starting at `0x00088258`. The register writes include SMR `0x81`, SCMR `0xf2`, BRR `0x01` and SCR `0x70`. The receive handler starts at `0xffed2f4c` and reads RDR at `0xffed2f81`. It reverses each byte through `0xfff4530b` before testing the frame. A synthetic cold boot of the unmodified E5 RX image reproduced the setup and RDR/TDR accesses. The exact PLUS layout also follows directly from the stock validator at `0xffed2ec2` and stock dispatch at `0xffed3184`.

- **Short reports.** Report `08` permits length byte 8 and therefore six payload bytes. The handler at `0xffed321a` copies them into a 12-entry ring at `0x1101e`, indexed at `0x1101c`. The E8 ID-5100 handler uses seven bytes per entry. E5 also expects length 14 for `00`, length 3 for `06` and length 4 for `09`, and rejects `41`. See the [cross-model validator table](../id5100/firmware.md#stock-e8-sci3-bulk-transfer-and-report-validation) for all accepted length/opcode pairs.
- **DSP to main.** The `a6 18` frame carries 164 body bytes. `0xffed2fcc–0xffed30b6` stages the body at `0x150c2 + 164 × write_index`. Ring metadata is at `0x16d96`. The byte producer index at `+1` wraps at 45 and writes are gated by the full flag at `+2`. A valid final `ff` publishes through bit 0 at `0x10fe1` and advances the index if space is available. The handler also copies the first byte of the current slot to `0x1106c`. Readers at `0xffed3bcf` and `0xffed3bf6` extract its upper three bits and bits 2–4, respectively. The bit-field meanings are open.
- **Main to DSP.** The builder at `0xffed35fd` requires bit 5 at `0x10f26` and writes `a5 17` to `0x11088`. The sender at `0xffed37b3` selects this bulk case at `0xffed37f1`. The subsequent receive-clock path at `0xffed3143` reads 163 payload bytes from `0x12da6 + 163 × index`, using the byte index at `0x140c0`. The frame ends in `ff` and goes through SCI3 TDR (`0x0008825b`).

The same bounded stock-code replay as on E8 swept all 65,536 byte-length/opcode pairs, using `0xb3f4` for the opcode and `0xb422` for the length field. The replay delivered `08` at both the E5 and E8 lengths and with a bad terminator. Only the native, complete frame advanced the short-report ring. A valid `18` staged all 164 patterned bytes, advanced its ring and set the publish bit. Replacing the terminator with `fe` prevented publication. The transmit-side replay seeded 163 patterned bytes and checked the complete 166-byte `17` packet at TDR. The recorder and playback consumers establish the PCM body layout below.

### Voice recorder and playback PCM on SCI3

The stock E5 RX code uses the same audio unit as the [ID-5100](../id5100/firmware.md#voice-recorder-and-playback-pcm-on-sci3). The E5 WAV header builders at `0xffef87be`, `0xffef775c` and `0xffef87cb` emit mono 8 kHz, 16-bit little-endian PCM. A full 160-byte audio block contains 80 samples, equivalent to 10 ms in the recording.

- **Recorder.** The consumer at `0xfff0326c` compares body byte 1 in the `18` ring against the active stream selector at `0x18ced`. It tests bit 1 of body byte 0 and copies the audio starting at body offset 4. The copy at `0xfff03452–0xfff03470` writes to `0x16d99`. Helper `0xffef88a8` posts event 8 with request 4 at `0x17d9e`, staging pointer at `0x7fd0` and byte count at `0x7fd4`.
- **Playback.** Refill helper `0xffef9c81` posts event 12 with request 6 at `0x17d9f` for staging at `0x140c2`. The block beginning at `0xfff03f6a` packs 160 audio bytes at offset 3 of the `17` body, after a stream selector and a big-endian two-byte block counter. It advances the producer index at `0x140c1` with a 30-slot wrap. The dispatch at `0xfff0433e` checks that the ring is nonempty and tests GPIO input bit 1 at `0x0008c045` before setting the pending send bit.

In a bounded stock E5 replay, the main RX handler accepted an `18` frame with four synthetic metadata bytes and 160 patterned audio bytes. The recorder posted the expected pointer and 160-byte length, and a mismatched selector prevented the request. The playback packer and SCI3 sender produced all 166 expected wire bytes from a seeded 160-byte block. The scratch test also built and parsed the 44-byte WAV header in memory. The C5517’s internal source and sink routing, raw converter words and clocks, and other `18` metadata remain unresolved.

## Disagreements and open points for new modes

- The release note lists a DSP update, yet E5 also ships the full RX firmware. The E3, E4 and E5 main images are identical, and J5 carries no main firmware. The documented E4-to-E5 standby-beep change agrees with the application-table-only difference across the decoded radio payloads. The exact C55x routine has not been traced.
- The original ID-51 schematic is the starting point for PLUS research. A PLUS-specific schematic or board reading is needed for the analog filter response, converter parts, exact processor ordering and the PCM/discriminator wire format. An opaque C55x executable is available for isolated analysis. Its boot sections have been enumerated, with no routine-level identification of the filtering, modem or vocoder code yet.
- For receive, the candidate is the sampled discriminator input before speaker conditioning. A software DMR/YSF receiver would need correct sample timing, independent frame and voice decoding, and routing of decoded speech into a controlled sink. For transmit, characterize the existing DV path through the physical filters and modulator before assuming it can pass a 4FSK waveform. A patch to the C5517 cannot bypass external analog filters on its own. The existing firmware shows no confirmed flat FM setting, DMR option or YSF mode. See the [ID-5100 mode research boundaries](../id5100/firmware.md#disagreements-and-open-points-for-new-modes).

## Evidence

| Claim | Status and source |
|---|---|
| E5/J5 release pairing, whole package and array boundaries, content differences and exact DSP spans | Confirmed with current Icom downloads and offline byte comparisons. Firmware bytes are kept outside the reference. |
| RXv1 image, reset vector and C5517 boot format | Confirmed by raw values, valid loaded ranges and corresponding manufacturer formats. The exact PLUS processor part is inferred. |
| Original ID-51 audio paths, chips and ports | Confirmed for S-14914XZ-C1 hardware. Transfer to PLUS is a variant lead. |
| E5 SCI3 report sizes and bulk transfer | Confirmed in stock RX code and bounded synthetic register replay. |
| PCM recorder/playback layout and storage-task handoff | Confirmed by the stock WAV builders and bounded replay of the E5 RX recorder and playback code. |
| C5517 internal routing, remaining metadata, converter format, DMR/YSF algorithm locations, flat I/Q or FM TX path | Unknown. The updater, C5517 code and physical radio were outside the tests. |
