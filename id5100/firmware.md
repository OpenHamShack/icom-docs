# ID-5100 firmware and digital signal path

Icom’s current export updater is Release E8 for the ID-5100A/E. It contains the RX main CPU, detachable STM32 controller, H8S sub CPU and C55x digital voice DSP programs, plus three RAM programming helpers. Japanese Release J8 carries the same controller and DSP images and a region-specific main image. Its sub-CPU record is a placeholder. This is a Windows cable updater in a ZIP. Its program images use a different container and CPU architecture from the [RZ/A1 family](../common/firmware/container-format.md). [Icom E8](https://www.icomjapan.com/support/firmware_driver/3615/), [Icom J8](https://www.icom.co.jp/support/drivers/6886/)

## Release and package verification

On 29 November 2026 the official E8 ZIP matched the retained archive byte for byte. All seven independently decoded E8 arrays also matched the retained outputs. The official J8 and E7 downloads were checked alongside the retained E3. Each ZIP has one DEFLATE-compressed executable. Its CRC-32 verified and the archive’s end record accounted for its end. These are digest pins for the downloaded files.

| Release | Published | ZIP bytes | EXE bytes | ZIP SHA-256 |
|---|---|---:|---:|---|
| [E8](https://www.icomjapan.com/support/firmware_driver/3615/) | 22 July 2022 | 1,902,621 | 3,194,368 | `576913ee2c802dd1e8a9d8a9c6fc422ed3b19092bda47706f24db0e3c600d0b0` |
| [J8](https://www.icom.co.jp/support/drivers/6886/) | 30 June 2022 | 1,889,192 | 3,096,064 | `efb05bf9ea4b824ca25ab355b1adacf239a03cdd2dcb222333e8eaa00a917f2e` |
| [E7](https://www.icomjapan.com/support/firmware_driver/2589/) | 24 January 2020 | 1,898,141 | 3,194,368 | `dfe3ec0100590135227246e09c314fd439def2620721a452a68d72461c201472` |
| [E3](https://www.icomjapan.com/support/firmware_driver/2432/) | 22 May 2015 | 1,896,728 | 3,194,368 | `634b18f71e16b5bf121f81a20b5da2f66e91a9e1d6694c63e07e3067cb20cb30` |

The respective latest executable members are `5100_fu_release_e8.exe` and `5100_fu_release_j8.exe`. Their SHA-256 values are `081f1148391b8a6c219dbf762d236101b3c164fb9da65a77303b905914f0aa4f` and `8ca83ae215565291fc761fa6037301f620db43ee33c14e1bf4e78a20de8e38d7`. E8’s release page lists CPU M 1.22, S 1.01 and C 1.21. J8 lists CPU M 1.22 and C 1.21. Icom describes both updates as production changes and reports unchanged operations. Comparing decoded E7 with E8 found changes in M, C and S, with the entire DSP program and all three helpers byte-identical. E3 has earlier M 1.20, C 1.20, S 1.00 and DSP 1.11. E7’s change addressed delayed DV standby beeps after a repeater key-up. [E8 notes](https://www.icomjapan.com/support/firmware_driver/3615/), [J8 notes](https://www.icom.co.jp/support/drivers/6886/), [E7 notes](https://www.icomjapan.com/support/firmware_driver/2589/), [E3 notes](https://www.icomjapan.com/support/firmware_driver/2432/)

## File accounting

The i386 PE32 image uses base `0x00400000`. File ranges below are half-open and start immediately after the `0x600`-byte DOS/PE header area. The 52 resource leaves are Windows UI and version resources. Both files have an empty PE certificate directory and end exactly at the end of `.reloc`. This establishes the executable envelope and payload locations. It does not determine every updater host-code or radio-side verification behavior.

| PE section | E8 file range | J8 file range | Role |
|---|---|---|---|
| `.text` | `0x600–0xa3200` | same | Windows executable code |
| `.data` | `0xa3200–0x2c8800` | `0xa3200–0x2b0800` | Range arrays, PE-side descriptors, initialized data and padding |
| `.tls` | `0x2c8800–0x2c8a00` | `0x2b0800–0x2b0a00` | Thread-local data |
| `.rdata` | `0x2c8a00–0x2c8c00` | `0x2b0a00–0x2b0c00` | Read-only host data |
| `.idata` | `0x2c8c00–0x2cb600` | `0x2b0c00–0x2b3600` | Imports |
| `.edata` | `0x2cb600–0x2cb800` | `0x2b3600–0x2b3800` | Export section |
| `.rsrc` | `0x2cb800–0x300c00` | `0x2b3800–0x2e8c00` | Resources |
| `.reloc` | `0x300c00–0x30be00` | `0x2e8c00–0x2f3e00` | Relocation entries |

Each array starts with inclusive little-endian start and end words, then one encoded byte per destination byte. The executable uses a 27-byte table with cumulative byte-wise XOR. The accumulator starts from zero for each array. Its table is at host VA `0x004a67d0` in E8 and `0x004a67e4` in J8. The ZIP adds the only compression needed for this outer extraction. The per-array range headers and PE-side checksum exchange are separate from the observed C55x boot format. The static PC trace found an additive 16-bit CPU-region sum and framed transfer acknowledgements. No cryptographic signature fields were identified in the inspected range arrays or PE certificate directory. Whether every radio-side writer performs additional checks is open. The trace is recorded in icom-emu `19232f5:docs/radios/id5100-updaters.md`.

In E8, seven 8-byte headers and 2,196,578 encoded bytes hold the listed programs and helpers. File range `0xa3200–0xa879c` precedes the arrays. Two padding bytes at `0xa93f6` align the main record. The PE data suffix starts at `0x2c0c38` and occupies `0x7bc8` bytes. In J8 the same prefix and first alignment gap remain. The two-byte placeholder at `0x268c28` adds a second alignment gap at `0x268c32`. Its data suffix is `0x2a8c3c–0x2b0800`. Seven headers and 2,098,276 encoded bytes account for the rest of `.data`, including the placeholder. The prefix and suffix contain host data and padding outside the bounded radio arrays. The host-side meaning of individual bytes in those regions has not been assigned throughout.

| Domain | E8 header offset | J8 header offset | Destination range, inclusive | E8 bytes and identity |
|---|---:|---:|---|---|
| M helper | `0xa879c` | same | RX RAM `0x0290–0x05eb` | 860, temporary programming helper |
| C helper | `0xa8b00` | same | Controller RAM `0x20000008–0x2000043f` | 1,080, Thumb helper |
| S helper | `0xa8f40` | same | Sub RAM `0xffe0fc–0xffe5a9` | 1,198, H8S helper |
| Main M | `0xa93f8` | same | update `0xf00000–0xffffff`, RX CPU `0xfff00000–0xffffffff` | 1,048,576, `1.22-E00`; J8 is `1.22-J00` |
| Controller C | `0x1a9400` | same | `0x08000000–0x080bf81f` | 784,416, `1.21-000` |
| Sub S | `0x268c28` | same | `0x000000–0x017fff` in E8 | 98,304, `1.01-E00`; J8 has a 2-byte `0–1` record |
| DSP | `0x280c30` | `0x268c34` | DSP SPI flash `0–0x3ffff` | 262,144, `1.14-000`; same in E7 and J8 |

The E8 RX reset vector at `0xfffffffc` points to `0xffffc633` and the program identifies Smalight OS 3.10 for big-endian RX600. RX instruction fetch reverses lanes within each aligned longword. Data and vectors retain big-endian interpretation. The controller vectors give SP `0x20014000` and Thumb reset `0x08001009`. Its first 784,416 bytes include reset and boot code. The final 2,016 bytes of the 768 KiB controller flash capacity are outside the array. E8’s H8S reset vector points to `0x106a`. The RX data-flash settings, external EEPROM and calibration, silicon ROM and runtime RAM are outside these program images. [Renesas RX610 hardware manual](https://www.renesas.com/en/document/mah/rx610-group-users-manual-hardware-rev120?r=1054406), [ST STM32F101VF](https://www.st.com/en/microcontrollers-microprocessors/stm32f101vf.html), [ID-5100 service manual](https://dl-nordwest.com/wp-content/uploads/2020/05/ID-5100-Service_Manual.pdf)

## DSP image and processor handoffs

The documented 2014 MAIN board places an RX610 R5F56106 at IC300, an H8S/20102 at IC303, and a TI TMS320C5517 at IC400. The detachable CONTROL board uses an STM32F101VFT6 at IC2. The source clocks are 12.288 MHz on RX and DSP, 19.6608 MHz on H8S and 9.8304 MHz on the controller. The clock inputs alone do not give the internal CPU frequencies. Page 9-1 and the schematic sheets identify the C5517 with its own SPI flash at IC401, the DSP audio converters, and the main processor’s separate controls. No FPGA/CPLD appears in the reviewed parts lists, signal path or update inventory. [ID-5100 service manual S-15103XZ-C1, §§4–6, 9–10](https://dl-nordwest.com/wp-content/uploads/2020/05/ID-5100-Service_Manual.pdf), [TI C5517 datasheet](https://www.ti.com/lit/ds/symlink/tms320c5517.pdf)

The common E7/E8/J8 DSP array holds two `0x09aa` TI serial8 tables. Words are serialized big-endian. The boot entry is a **byte** address. Each destination is a **16-bit word** address. A count of zero terminates the table and each destination-plus-body rounds to four words. The parsed entries land inside loaded ranges. Icom's 512 KiB SPI part exceeds the 256 KiB updater extent. The upper half and on-chip boot ROM are outside this package. [TI SPRABP1A §3.1, Table 3](https://www.ti.com/lit/an/sprabp1a/sprabp1a.pdf)

| Table | SPI extent, half-open | Entry byte | Setup entries | Loaded spans, DSP word addresses inclusive |
|---|---|---|---:|---|
| Boot | `0x0–0x1540` | `0xf2ea` | 9 | `7000–7908`, `790a–79a5`, `79a6–79dc`, `79de–79f2`, `7f80–7fff` |
| Application | `0x10000–0x28166` | `0x1b4ec` | 0 | `0060–0071`, `0080–00ff`, `38ca–41c5`, `41c6–4241`, `4242–429f`, `8000–c476`, `c478–d91e`, `d920–dabb`, `dabc–dafc`, `10000–15b1a` |

All bytes from the end of the boot table to `0x10000` are `0xff`. After the application table, the array is `0xff` to `0x3fffb` and ends in the four-byte ICOM marker. Application word `0x60` contains the DSP `1.14-000` and second `3.53-000` version fields. The latter’s role remains unknown. The complete 262,144-byte image hashes to `4983182336d011ee8c3a056833d36c8acc9ca7783fe7b93e05d11aee560bac32`. The section map establishes load boundaries and version data. The modem, filtering and vocoder routines within the loaded ranges have not been assigned to individual sections.

| Link | Established role |
|---|---|
| RX SCI1 ↔ controller USART3 | `38,400` baud, 8N1. The main sends screen/state changes and the head sends user input and status. F0/F1 resynchronizes control state. The controller drives the 320×128 panel and acquires touch locally. The main CPU handles tuning. A separate main relay carries controller programming traffic. |
| RX SCI3 ↔ C5517 | Synchronous main-clocked control with strobe, request, reset and power-down. E8 anchors `0xfff68635` setup, `0xfff693c4` request ISR, `0xfff69468` receive ISR and `0xfff69cc1` send. The main-side dispatch at `0xfff6968b` copies 42 bytes for report `04` and seven for `08`. SCI3 also carries the longer `17` and `18` messages described below. The converter sample links and their exact rate and data format remain open. |
| Main ↔ H8S | Main trigger and sub acknowledge are visible in the port tables. The H8S drives PLL clock/data and some AF/mute and modulation switching. Mode selection influences this hardware even if modem computation is moved elsewhere. |
| C5517 ↔ audio converters | On DV reception, filtered discriminator audio from either band runs through IC402 to the C5517. Decoded speech returns through IC402 and downstream analog AF switching and volume. The TX DV route uses the DSP and selected filter/level-control stages before the modulator. |

Link sources are Icom's [port tables and MAIN schematic](https://dl-nordwest.com/wp-content/uploads/2020/05/ID-5100-Service_Manual.pdf#page=17), plus the static source anchors in icom-emu `2d74fc2:docs/radios/id5100-head-link.md` and `19232f5:docs/radios/id5100-dsp-peer.md`. The static addresses apply to E8. The PC↔radio update channel is distinct from runtime control. Icom specifies wired update accessories and describes E3 as updating the transceiver and controller together. [Icom Release E3](https://www.icomjapan.com/support/firmware_driver/2432/)

### Stock E8 SCI3 bulk transfer and report validation

The E8 main program reverses each byte read from SCI3 RDR (`0x0008825d`) through the table at `0xfffc9d57`. The receive handler starts at `0xfff69468`. The validator at `0xfff693d8` compares the opcode and advertised length, then normal dispatch at `0xfff6968b` copies the payload out of staging buffer `0xcee1`. The first byte on the wire counts all following bytes, including the opcode and the final `ff`.

| DSP-to-main opcode | E8 length byte | E5 length byte |
|---|---:|---:|
| `00` | 22 | 14 |
| `06` | 4 | 3 |
| `08` | 9 | 8 |
| `09` | 5 | 4 |
| `41` | 8 | Rejected |
| `02/04/0b/13/19/1a/23/c0/c1/cc/ce`, respectively | 4/44/4/8/6/5/14/3/2/7/2 | Same |
| `18` | 166 | 166 |
| `51` | 3–10 | 3–10 |

E8 report `04` copies 42 bytes to `0x14179` and sets bit 5 at `0x14161`. Report `08` copies seven bytes into a 12-entry ring at `0x141a7` and advances the byte index at `0x141a5`. A port of the main-side report handler therefore needs a distinct layout for each release.

- **DSP to main.** The `a6 18` form carries 164 payload bytes. The SCI3 receive handler writes the body into the slot at `0x0704facf + 164 × write_index`. Ring metadata starts at `0x0704faca`. The 16-bit producer index at `+2` wraps at 803 and the flag at `+4` blocks writing when full. A valid `ff` at the final position publishes the slot by setting bit 0 at `0x14161` and advancing the producer index if space is available. A bad terminator can leave staged bytes in memory without publishing them.
- **Main to DSP.** The builder at `0xfff69b47` requires bit 5 at `0x140cc`. It writes `a5 17` to the short TX buffer at `0x14223`. The sender at `0xfff69cc1` selects the long path for opcode `17`. During subsequent receive clocks, `0xfff6964a` uses the index at `0x0704dac6` to source 163 body bytes from `0x0703fbec + 163 × index`. The firmware shifts the complete 166-byte packet through SCI3 TDR (`0x0008825b`), ending in `ff`.

The bounds and bytes above were checked by running the stock RX code against synthetic memory and register inputs. A validator sweep wrote every 8-bit opcode and length into `0xcee0` and `0xcf0e` and interpreted return value zero as accepted. For receive replay, the test called `0xfff69468` once per bit-reversed RDR byte with serial error bits clear, using an empty ring and a synthetic return address. It verified report `08` with its native length, the E5 length and a wrong terminator. The `18` test verified data bytes 1–164, index increment and the publish bit, then held the index and publish bit at zero with a bad terminator. The outbound test set the pending bit, seeded bytes 1–163, ran the builder and sender, supplied synthetic `ff` receive clocks and compared all 166 bit-reversed TDR writes in the frame.

### Voice recorder and playback PCM on SCI3

The E8 RX firmware connects the `a6 18` and `a5 17` messages to recorder and playback work on the main processor. The WAV header built by `0xfff7bfce`, `0xfff7aeb4` and `0xfff7bfdb` declares PCM format 1, one channel, 8,000 samples/s, 16 bits/sample, a two-byte block alignment and a 16,000-byte/s rate. Each complete copy of 160 audio bytes therefore holds 80 little-endian PCM samples, or 10 ms of WAV audio. Icom lists recorder, auto-reply and voice-message storage among the model’s SD card functions. [Icom ID-5100A product documentation](https://www.icomjapan.com/lineup/products/ID-5100A/)

| Direction | Body after the opcode | Main RX evidence |
|---|---|---|
| `18`, DSP to main | Four metadata bytes, then 160 PCM bytes. Metadata byte 1 is compared with the active recorder's stream selector. The recorder also tests bit 1 of byte 0. | Recorder consumer `0xfff875c6` reads the `0x0704facf` ring. At `0xfff877a4–0xfff877c2` it copies from body offset 4 to staging at `0x0706fd3b`. The helper `0xfff7c0b8` queues the staging pointer and byte count at `0x2e68` and `0x2e6c`, with request 4 at `0x15ba2` and task event 8. |
| `17`, main to DSP | One stream selector byte, a two-byte big-endian block counter and 160 PCM bytes. The first block starts with counter 1 after a cleared counter. | Playback refill helper `0xfff7d416` submits request 6 and task event 12 for audio staging at `0x0704daca`. The packing block at `0xfff88374–0xfff88472` writes the selector and counter, copies the staged audio to body offset 3 and advances the producer index. The dispatch at `0xfff8874f` checks the ring and GPIO input bit 7 at `0x0008c044` before setting the SCI3 send request. |

Stock RX replay fed a valid synthetic `18` through SCI3 RDR and ran the recorder consumer through the storage request. It checked that all 160 audio bytes reached the request unchanged, the consumer index advanced and a different stream selector suppressed the copy. A separate replay assembled all 44 WAV header bytes with the stock builders. The playback replay seeded the audio staging buffer and a block counter of `0x1233`, ran the packing block, then checked every TDR byte of `a5 17 46 12 34 [160 audio bytes] ff` after the send request was set. See the [ID-51 PLUS counterpart](../id51plus/firmware.md#voice-recorder-and-playback-pcm-on-sci3) for its different ring sizes and addresses.

This identifies a main-processor voice audio interface that can be tested offline. The C5517 code that produces or routes the PCM, the remaining `18` metadata and the timing and format of the raw converter streams remain open. The replays use synthetic peripherals and a storage-task boundary, with no physical card, C55x execution or RF.

## Disagreements and open points for new modes

- The ordinary FM/FM-N TX route shown in the service manual passes through the audio processor’s high-pass filter, deviation control, low-pass filter, mode switch and level conversion before RF modulation. It bypasses C5517 processing. The DV branch reaches the C5517 but still passes a switched audio path and analog filtering. Changing C55x firmware alone would not remove those external filters. A new mode that reuses the DV hardware would need measured amplitude, timing and group delay at the converter/modulator boundary and identification of the main/H8S setting that selects it. [Service manual, circuit description §4-2](https://dl-nordwest.com/wp-content/uploads/2020/05/ID-5100-Service_Manual.pdf)
- The receiver's pre-speaker discriminator/DV converter path is the candidate acquisition point. FM speaker audio already follows mode-dependent filtering and volume. For a software receiver, capture samples upstream of speaker conditioning, then independently qualify demodulation, frame sync/CRC, and the speech decoder. Use separately characterized captures for bands A/B to preserve dual-watch behavior. The package audit provides no evidence of a stock DMR, YSF or flat FM mode.
- For a transmitter, prove the waveform first as an offline file with an independent decoder, then determine whether the documented sampled DV input/output and analog TX path preserve the required symbol levels, timing and deviation. A 4FSK waveform requires a compatible stream and framing as well as a voice encoder. DMR also needs timed 30 ms slots. Icom documents D-STAR as a stock mode. This does not establish that the C5517 codec supports the voice formats used by DMR or YSF. [ETSI DMR air interface §4.2](https://www.etsi.org/deliver/etsi_ts/102300_102399/10236101/02.07.01_60/ts_10236101v020701p.pdf), [Yaesu System Fusion](https://systemfusion.yaesu.com/what-is-system-fusion/)
- Keyed DSP/PLL/AF command traces, raw DSP sample clocks and word formats, and precise identification of the new-mode source/sink are outstanding. Candidate mode hooks target the RX control task and the C5517's sample handling. The documented board has no FPGA program to patch. The analog paths are documented from Icom’s circuit description and schematic.

## Evidence

| Claim | Status and source |
|---|---|
| Current revisions, PE sections, archive hashes, every range and loaded DSP span | Confirmed by official Icom release pages and offline byte checks. Reusable bounded parser in icom-emu `19232f5:tools/icom_wired_extract.py`. |
| CPU models, signal directions, filters and converters | Confirmed for hardware documented in Icom S-15103XZ-C1. Exact later-board analog behavior needs separate verification. |
| Runtime serial handoffs, E8 report sizes and SCI3 bulk transfer | Static main/controller tracing plus stock RX validator and synthetic SCI3 replay. |
| WAV PCM, recorder and playback body fields | Stock RX builders, receive/record and pack/send replays with synthetic I/O. |
| Meaning of second DSP version and functions inside loaded DSP code ranges | Unknown. Array boundaries and version strings do not identify algorithms. |

See [ID-51 PLUS firmware](../id51plus/firmware.md) for the related cable package and the byte-level DSP comparison.
