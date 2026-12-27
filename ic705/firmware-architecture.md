# IC-705 1.40 firmware architecture and mode boundaries

This follows the complete official export and Japanese update containers to the
processors or devices that consume each region. The media layout is **confirmed
by decoding**, and the ARM link instructions below are **confirmed by static
reading and bounded emulation**. Internal DSP sample roles and the FPGA's
signal-processing design have gaps where the available evidence ends. For the
community patch, byte comparisons and the demonstrated software hooks, see
[BI1BIF firmware audit](bi1bif-firmware.md).

## Package layout and ownership

The DAT uses little-endian lengths in a `0x64`-byte header. Each MD5 protects
its stored byte domain before decoding. The two STM32 streams share a digest.
There are four digest positions in both regions, with a zero auxiliary digest
in J140. The DAT ends with a two-byte footer after the WLAN digest. These
ranges are half-open and use **DAT file offsets**, before unscrambling or
expanding. The tests recalculated all four positions, digests and lengths for
both regions using `parse` in `icom-emu`'s
`machines/ic705/tools/byof/extract_streams.py` (`8f39253`). [Icom E140][icom-e],
[Icom J140][icom-j].

| Region | E140 DAT offsets | J140 DAT offsets | Expanded content and owner |
|---|---|---|---|
| Header | `0x000000`–`0x000064` | same | Model, version fields, lengths and WLAN component versions, read by the update code |
| Main domain | `0x000064`–`0x9c0064` | same | 10,223,616 bytes after unscrambling, IC704 bootstrap/loader, compressed ARM application and resources |
| Main MD5 | `0x9c0064`–`0x9c0074` | same | Digest of stored main domain |
| Aux 1 | `0x9c0074`–`0x9c041f` | absent | 896 bytes, Thumb stub for STM32L051 RAM at `0x20000008` |
| Aux 2 | `0x9c041f`–`0x9c4e52` | absent | 65,536 bytes, STM32L051 internal flash image at `0x08000000` |
| Auxiliary MD5 | `0x9c4e52`–`0x9c4e62` | `0x9c0074`–`0x9c0084` | Digest of both aux streams in E140, zero placeholder in J140 |
| DSP domain | `0x9c4e62`–`0xb27768` | `0x9c0084`–`0xb2298a` | 2 MiB, IC553 configuration flash for the C5517, SHARC and FPGA |
| DSP MD5 | `0xb27768`–`0xb27778` | `0xb2298a`–`0xb2299a` | Digest of the stored IC553 domain |
| WLAN domain | `0xb27778`–`0xbb5cda` | `0xb2299a`–`0xbb0efc` | 4,188,200 bytes, TI SimpleLink service pack for CC3120MOD |
| WLAN MD5 | `0xbb5cda`–`0xbb5cea` | `0xbb0efc`–`0xbb0f0c` | Digest of the stored WLAN domain |
| Footer | `0xbb5cea`–`0xbb5cec` | `0xbb0f0c`–`0xbb0f0e` | Two-byte container trailer |

The decoded IC704 main domain has the 64 KiB bootstrap/loader, the LZSS
application stream at `0x10000`, the E-only copy of the STM32 streams at
`0x262000`, stock graphics from `0x26b000` and the shared font/constant
region at `0x600000`–`0x9c0000`. The export aux bytes embedded in the main
body match the separate auxiliary domain after unscrambling. The bootstrap
executes in place from `0x18000000`, copies the loader to `0x20004000`,
then the loader expands the selected application to `0x20005000`. The main
application runs the UI, settings, CI-V, SD, peripheral controls and the RTX
tasks. IC704 contains both main application slots. The codec-side DSPs run
their own binaries from the shared configuration flash. The GPS and Bluetooth
module programs are absent from both DATs. [Decoder][decode],
[IC704 layout and slots](firmware.md#the-boot-flash-ic704-16-mib),
[E1.40 version fields](firmware.md#the-headers-version-fields).

In E1.40 the slot header is `csz` `0x1f9da8`, `osz` `0x364ddc`, and the LZSS stream
ends at `slot+0x1f9db0`; stock data resumes at `slot+0x252000`, so the slot is not
densely packed — erased (`0xff`) runs sit at `0x1f9daf`–`0x252000`, `0x257a33`–`0x25b000`
and `0x5dfa58`–`0x5f0000` (**read**, 26 Dec 2026). The marker tag `SX4075 V0.10-000`
appears twice in sector 0, at `0x4f00` and `0x47e8`; the constant region carries a
different string, `SX4075 V1.00-000` at `0xfbfff0`, which is not the marker. The stock
E1.40 first sector (bootstrap) is MD5 `9f97d0004c205a5d5bb247578098e153`.

| Device | What executes there | Runtime interfaces relevant to modes |
|---|---|---|
| IC701, RZ/A1H Cortex-A9 | The ARM application and RTX. Candidate location for a menu, software framing, a decoder worker or a PCM hook. | RSPI3 controls the IF DSP. RSPI0 exchanges commands and status with the DV DSP. SSIF0/3/5 carry PCM or scope data. SDHI0 reads the microSD. |
| IC901, STM32L051 sub CPU | The sub CPU's own Thumb program. Keeps housekeeping, sensor, key and radio-side status. E140 can update it using the bundled stub and image. J140 still expects a Japanese sub-CPU identity. | Clock-synchronous SCIF3 from the ARM side. Board schematic also connects FPGA serial nets (FP_CLK/FP_STB/FP_TXD); Open705 reports the STM32 sending the operating frequency in Hz on them, which is not confirmed here ([front-panel.md](front-panel.md#the-sub-cpu-report)). |
| IC202, ADSP-21478 IF DSP | SHARC DSP instructions loaded via its SPI slave boot kernel. Expected boundary for FM discriminator, receive audio shaping and transmit modulation. | RSPI3 command/reply and P7_6 flow control on the ARM side. Serial sample buses connect DSP, converters/FPGA and codecs. Exact internal assignment of every SPORT buffer to a board net is unknown. |
| IC602, TMS320C5517 DV DSP | C55x boot images and the factory D-STAR DV program. Vendor boot-table headers and section ranges are readable. | RSPI0 with P3_8 request line, 45-byte ARM DMA transactions. DDX_DVI/DDR_DVO link its audio with the IF DSP. The exact division of modem and audio functions within the executable remains open. |
| IC521, Cyclone 10 LP 10CL025 FPGA | A configuration bitstream programs logic. There is no ARM application running from that record. | Shared RSPI4 boot wires, converter timing and sampled data, DSP data connections and scope samples. ARM sees frequency/scope setting words on RSPI3 and scope output on SSIF3's right slot. A separate runtime ARM-to-FPGA register interface has not been found. |
| IC1101, TI CC3120MOD | The network coprocessor runs Wi-Fi and IP. The DAT carries its service pack separately from the ARM-side SimpleLink host driver. | Host driver uses RSPI1 and `WI_IRQ` on P2_5. The updater drives the module flash over RSPI2 with power and reset controlled by the ARM. WLAN audio passes through the radio-side serial audio path. |

The device responsibilities follow Icom's MAIN schematics and signal paths.
The ports and control roles come from [buses and WLAN host driver](hardware.md),
[signal chain](signal-chain.md), [DSP control][dsp-link] and [FPGA configuration][fpga-link].

## IC553 boot records and the FPGA source address

These are **decoded IC553 offsets**. Stock and BI1BIF E140 and J140 all yield
identical 2 MiB IC553 contents. The following table accounts for each interval
of the flash, including occupied bytes whose function remains unresolved.

| Interval, half-open | What the bytes or ARM reads establish | Confidence |
|---|---|---|
| `0x000000`–`0x010000` | First C5517-format boot table. The entry is byte address `0x00f256`, with nine register-setup pairs and five load sections. The table ends at `0x0014b0` and the remainder of this interval is erased-valued. | Confirmed format and bounds. The board's exact first-stage boot handoff has not been traced. |
| `0x010000`–`0x040000` | Second C5517-format boot table. Entry `0x00a9ac`, no register-setup pairs, eleven load sections, table end `0x029998`. Four non-erased bytes near `0x03fffc` remain unattributed. | Confirmed format and bounds. Identified as the DV DSP's application in the version history. |
| `0x040000`–`0x080000` | Tagged IF-DSP record. Stock ARM code sends READ at `0x040008`, after the eight-byte header, to stream the SHARC image. The payload includes the slave boot kernel and subsequent program/data load records. | Confirmed transport and destination. A full map of algorithm, coefficient and board-endpoint roles is unavailable. |
| `0x080000`–`0x14d046` | DSP Data tag `30001000`, then an indexed voice-announcement directory and payload. | Confirmed entire directory, contiguous ranges and exact clip matches with IC-7300 DSP Data. |
| `0x14d046`–`0x180000` | Erased-value fill (`ff`). | Confirmed all bytes. |
| `0x180000`–`0x200000` | Tagged region read by the ARM's FPGA configuration state machine. The target read begins at `0x180008`, with a programmed DMA length of `0x7fff8`. | Confirmed stock E140 ARM read and length. The configured logic remains opaque. |

The two C5517 tables were walked to their zero terminators using TI's
big-endian word format and documented padding. This identifies register
setup and loadable sections. It does not recover the vocoder or establish
which device drives the physical boot wires during every stage.
[TI SPRABP1A §3.1][c55boot], [DV link][dsp-link].

An earlier flash map assigned the FPGA payload to `0x080000`. Stock E1.40
contains stronger evidence. The configuration state machine at `0x2011d1d4`
waits on nSTATUS and uses literal `0x2011d868` (`0x180008`) at the call to
`0x2011cf84`, then arms a `0x7fff8`-byte receive transfer through
`0x2011d01c` and tests CONF_DONE. The SHARC startup at `0x2011d3e0` uses the
same READ constructor with literal `0x2011d87c` (`0x040008`). A bounded
Unicorn replay ran the unchanged constructor with each caller's arguments
and a modeled ready response. It produced `03 18 00 08` in byte writes for
FPGA configuration and `0x03040008` as one 32-bit write for the SHARC, both
at RSPI4 SPDR `0xe800e804`. The replay proves the command construction. It
does not execute the receiving FPGA or SHARC. [FPGA boot state and board
wiring][bringup], [Intel passive serial configuration][intel],
[ADI ADSP-214xx hardware reference][adi].

### DSP Data voice-announcement directory

The eight-byte tag at IC553 offset `0x080000` is `30001000`. The directory
at `0x080008` holds 776 little-endian pairs of relative byte offset and
16-bit-word count. The first populated record starts at relative `0x1840`.
The 324 populated records tile the 833,534 bytes from `0x081848` through
`0x14d046` exclusive. The remaining 452 entries have zero length.
The directory plus clip data, excluding the tag, have SHA-256
`d5b4a52d41153424cb2955c95b227e6b6e29363acba60b6baec4620bf536bc60`.

All 279 populated slots in the IC-7300 DSP Data table contain byte-identical
clips at the same slot numbers in this IC-705 table. There are also 276
same-slot matches with IC-9700 1.50 and 116 with IC-7610 1.45. The IC-7300
replay identifies its clips as lower-nibble-first 8 kHz IMA ADPCM. That
comparison identifies the shared IC-705 material as announcement audio,
and accounts for the apparent continuation past `0x100000`. The meanings
of the 45 additional IC-705 slots and the SHARC's clip reader are still open.
[IC-7300 DSP Data format](../common/links/dsp-protocol.md#what-dsp-data-holds) ·
[IC-9700 complete file map](../ic9700/firmware.md#current-release-and-complete-file-map) ·
[IC-7610 complete file map](../ic7610/firmware.md#current-release-and-complete-file-map)

### Inside the SHARC loader stream

The stock E140 payload is bit-reversed within each byte on the flash side.
Reversing those bits yields a 256-word, 48-bit boot kernel at
`0x040008`–`0x040608`, then ADI's 12-byte record headers. Walking the
headers and applying the length and padding rules in the loader manual
gives 231 records.

| Tag | Purpose | Count |
|---|---|---:|
| 1 | Zero-initialised data or short-word storage | 113 |
| 2 | Zero-initialised 48-bit program storage | 1 |
| 3 | Initialised 16-bit short-word storage | 19 |
| 4 | Initialised 32-bit data storage | 95 |
| 5 | Initialised 48-bit program storage | 2 |
| 0 | Final vector-table restore | 1 |

The final header is at IC553 `0x062dd8` with its vector payload at
`0x062de4`–`0x0633e4`. Every byte from there to the next record at
`0x080000` is erased-valued. This establishes how to load and inspect
the SHARC memory image. Identifying code entry points and SPORT parameters
is the next step in tracing the samples to a specific mode. The record
types and memory widths alone do not identify code versus lookup data or
prove how the running DSP handles a signal.
[ADI Loader and Utilities Manual, chapter 6 tables 6-14–6-17][adi-loader],
[ADI programming and hardware references][adi].

### SHARC control and DMA landmarks

Reconstructing the initial 32-bit data memory gives fourteen consecutive
four-word structures in DM `0x0b86f2`–`0x0b872a`. Each has a transfer count
of eight, with a buffer in the internal DMA alias window. The indices run
from `0x0387aa` through `0x038822`, corresponding to core addresses
`0x0b87aa` through `0x0b8822`. These are static DMA descriptors. A count
of eight establishes the initial transfer length in each descriptor.
The isolated stock setup routine at `0x12d670` installed those
descriptors. It calls the DAI signal routing setup at `0x12d949`, then
writes the SPORT controls and chain-pointer registers. Recorded
assignments include the following. These are core DM addresses for
descriptors and buffers, and I/O addresses for chain registers.

| SPORT | Direction set by the setup code | Chain register | Descriptor end | Buffer |
|---|---|---|---|---|
| 0A / 1A | Into / out of DSP | `0x0c43` / `0x0c4b` | `0x0b86f5` / `0x0b86f9` | `0x0b87aa` / `0x0b87ea` |
| 2A / 2B | Out of DSP | `0x0443` / `0x0447` | `0x0b86fd` / `0x0b8701` | `0x0b87fa` / `0x0b8802` |
| 3A / 3B | Into DSP | `0x044b` / `0x044f` | `0x0b8705` / `0x0b8709` | `0x0b87ba` / `0x0b87c2` |
| 4A / 4B | Into DSP | `0x0843` / `0x0847` | `0x0b870d` / `0x0b8711` | `0x0b87ca` / `0x0b87d2` |
| 5A / 5B | Into DSP | `0x084b` / `0x084f` | `0x0b8715` / `0x0b8719` | `0x0b87da` / `0x0b87e2` |
| 6A / 6B | Out of DSP | `0x4843` / `0x4847` | `0x0b871d` / `0x0b8721` | `0x0b880a` / `0x0b8812` |
| 7A / 7B | Out of DSP | `0x484b` / `0x484f` | `0x0b8725` / `0x0b8729` | `0x0b881a` / `0x0b8822` |

The service manual shows separate serial conductors on the SHARC pins.
The FPGA IF conductors are `DFR_RXIF` on `DAI_P01` and
`DFX_TXIF` on `P03`. The main CPU's `DCX_REC`, `DCR_PLAY`,
`DCX_FMT` and `DCX_LAN` reach `P02`, `P09`, `P10` and `P05`.
The first codec uses `P13`/`P19` and the second uses `P12`/`P11`.
The DV DSP uses `P08` (`DDR_DVO`) and `P20` (`DDX_DVI`). These
are schematic routes. Linking the DAI configuration fields to each DMA
channel and confirming the individual sample slots remains open. [ADI hardware reference, SPORT and DMA
registers][adi-hw], Icom IC-705 Service Manual Addendum S-15707XZ-C1,
MAIN 2/8 (PDF page 41).

The populated pointer table at DM `0x0b2afa` provides DSP-side entry
candidates for ARM commands already observed on RSPI3. These are SHARC
logical word addresses, whereas the offsets above identify bytes on flash.

| RSPI3 class | Stock ARM-side meaning | Candidate SHARC entry |
|---|---|---|
| `0x01` | Output routing, including the AF/IF selection bit | `0x125c2c` |
| `0x21` | Receive FM filter preset | `0x1264b9` |
| `0x22` | Demodulator mode | `0x126502` |
| `0x50` | AF-level control | `0x125b75` |

The actual dispatcher at `0x125c41` reads DM `0x0b2afa + opcode`
at `0x125c49` and enters the handler through the indirect branch at
`0x125c4f`. Bounded execution reproduced dispatch for `0x01`, `0x21`
and `0x22`. At `0x126eb4` the stock program reads the SPIB DMA count
register `0x002882`. The DMA-arming routine `0x12cccc` writes the
same register group. The schematic connects the CPU control nets
`DSPCK`/`DSPCS`/`DSPX`/`DSPR` to SHARC `DPI_P05`–`P08`, respectively.
The experiment isolates the command dispatcher
and records read and write events in DSP memory. It leaves SPIB timing
and serial sample processing unexercised.
[ARM command evidence](signal-chain.md#the-fm-data-question-sq6emm-issue-6),
[ADI hardware reference, SPI and DMA registers][adi-hw].

### FM mode callbacks, filter width and IF output

The stock `0x22` handler selects two callback tables. The wide and
narrow FM words observed on RSPI3 use adjacent table entries and
select the same two callback addresses. `22000013` is the USB —
**upper-sideband** — mode word, carried here only for comparison: it is a
phone mode word, not the USB sound card and not a "control" case.

| ARM mode word | Primary lookup at `0x12658f` | Saved primary at DM `0x0b490c` | Second lookup at `0x126532` | Mode callback at DM `0x0b8cfe` |
|---|---|---|---|---|
| `220c0c13` (FM wide) | `0x0b2cbe` | `0x12ba10` | `0x0b2cd7` | `0x12ee75` |
| `220b0b13` (FM narrow) | `0x0b2cbd` | `0x12ba10` | `0x0b2cd6` | `0x12ee75` |
| `22000013` (USB, upper sideband) | `0x0b2cb2` | `0x12bedc` | `0x0b2ccb` | `0x12f270` |

The 705 Emulator session's reading of the SHARC 3.06 program (27 Dec 2026)
names the two FM callbacks: the saved primary `0x12ba10` is the **FM
receive** path, and the mode callback `0x12ee75` is the **transmit FM
modulation** callback — a phase accumulator with quadrature output — which
feeds the transmit baseband on SPORT2A (see
[signal-chain.md](signal-chain.md#the-sharc-serial-ports-sport-to-dai-map)).

In the partial startup state the active primary slot DM `0x0b490b`
held the clear-path handler during mode setup. The DSP's block
processing coordinator at `0x1256c5` calls `0x12eb51` at
`0x1256df`. The mode stage reads the second callback at `0x12ebcd`
and calls it indirectly at `0x12ebdd`. This gives a specific path into
the FM-dependent sample processing. The arithmetic and output-buffer
assignments beyond that call remain open.

The `0x21` handler stores the filter word at `0x1264c0` in DM
`0x0b2c0b`. A filter routine reads it at `0x12833c`, extracts the
low six bits and stores a derived width at `0x12835f` in DM
`0x0b3d96`. Separate executions of this instruction range with the
three stock FM presets `0x27`, `0x1d` and `0x17` wrote
`15000`, `10000` and `7000` respectively. These are programmed
bandwidth values that agree with the nominal filter widths. The
passband shape and transmit deviation were not measured.

The `0x01` handler at `0x125c2c` stores the current route word at
`0x125c2f` in DM `0x0b2c03` and retains the previous word in DM
`0x0b2ab9`. The output-processing code loads the current word at
`0x1292e0` and extracts bit 13 at `0x1292f4`. An isolated comparison
with `01845e50` (AF) and `01847e50` (IF) produced extracted values
0 and 1, respectively. With IF selected, `0x1292f9` writes 1 to output
state at DM `0x0b3f4c`. With AF selected, the same store writes
the pre-existing value held in the test register. This confirms a
SHARC-side consumer of the known receive selector. A separate
post-voice-processing transmit injection point remains to be located.
[ADI programming reference, data moves and field extraction][adi-pgr],
[Stock ARM receive and transmit traces](signal-chain.md#the-fm-data-question-sq6emm-issue-6).

The bounded runs rebuilt SRAM from the stock E140 loader records and
advanced the reset path to the first reciprocal-seed instruction at
`0x1243dc`, after 6,062,469 completed instructions. Each test then
entered one short stock routine using that state, with the command or
DMA arguments supplied locally. The filter and AF/IF tests each stop
at an explicit observation point. The mode-dispatch tests reach the
callback writes before a later unmodelled reciprocal-seed instruction
at `0x124449`. This is instruction and state evidence through those
boundaries. The DSP's steady-state foreground and real sample path
remain unverified.

## Where to investigate new modes

- **ARM and SSIF0 receive.** BI1BIF shows that a main-CPU worker can take
  the firmware's existing FM PCM and return audio through native playback.
  This is a concrete option for additional receive modes with tolerable
  input distortion. The hook identifies a known CPU PCM boundary, with no
  evidence that it is a flat discriminator output. See
  [The receive hook's boundary](bi1bif-firmware.md#the-receive-hooks-boundary).
- **ARM to SHARC control.** RSPI3 uses 32-bit command words and P7_6 for
  replies. Stock receive traces distinguish FM filter/demodulator selection
  through classes `0x21`/`0x22` and route selection through opcode `0x01`.
  Bit 13 of `0x01` selects the receive IF route, upstream of AF processing.
  In the same tests switching FM to FM-D changed no DSP/FPGA traffic.
  Wide and narrow FM select the same two DSP callbacks. Fixed-MIC FM
  and FM-D also give the same ARM-side transmit words in the tested case.
  The transmit waveform remains unmeasured.
  See [the FM-data trace](signal-chain.md#the-fm-data-question-sq6emm-issue-6).
- **ARM modulation stream and SHARC.** `SSIF0 TDR` is a proved 48 kHz modulation
  audio seam. The author's APRS uses it with the existing transmit grant and
  an audio-rate AFSK waveform. A flat 4FSK path needs a proven DSP tap before
  receive de-emphasis and AF shaping and a transmit injection point after
  voice processing, with an explicit selection and gain law. The factory
  program's receive and transmit transfer functions, interrupt timing and
  codec/FPGA endpoint assignments need independent measurement before a
  specific SHARC patch can be proposed at instruction level. See
  [APRS transmit proof](bi1bif-firmware.md#what-the-aprs-transmit-proof-establishes).
- **FPGA.** Preserve stock configuration while using the demonstrated ARM
  and SSIF paths. Consider FPGA changes only if measurements show that the
  DSP boundary cannot provide the required channel bandwidth, sample format
  or timing. Configuration bytes establish the load boundary. They do not
  identify FPGA nets or recover the data converter and sample-routing logic.
- **DV DSP, STM32 and WLAN.** The C5517's stock D-STAR implementation can
  coexist with a separate software decoder. The audited patch leaves the
  C5517, STM32 update payload and WLAN service pack untouched. LAN carries
  host audio/control and is a possible data transport. Its presence does not
  establish a flat path through the IF-DSP modulator or the USB codec.

## Evidence and limitations

The stock archives were obtained from Icom, both DATs were decoded with the
existing SQ6EMM/icom-emu tools, and the package integrity fields and flash
ranges were checked independently. The C55x and SHARC table walks and bounded
ARM helper replay used stock E140. The separate BI1BIF package comparison is in
[the release audit](bi1bif-firmware.md#package-comparison). No RF test or
hardware update was performed for this audit. None of the firmware,
relocatable module, recordings or raw flash data are included in these docs.

| Claims | Source | Confidence |
|---|---|---|
| The E140 and J140 containers, their regions and which processor consumes each | Icom's official 1.40 archives, decoded with SQ6EMM's decoder and the icom-emu flash builder; integrity fields and ranges checked independently | confirmed (static, by decoding) |
| IC553 intervals: the two C5517 boot tables, the IF-DSP record at `0x040000`, the DSP Data directory, the FPGA region read from `0x180008` | the decoded IC553 image; TI SPRABP1A for the C55x table format; stock E140's ARM configuration code and a bounded replay of its READ constructor | confirmed (static); the replay proves command construction only, not what the FPGA or SHARC do with it |
| The SHARC loader stream, its DMA landmarks and the FM callbacks, filter width and AF/IF output | the IF-DSP record walked with ADI's loader and programming references; bounded runs of short stock routines from the rebuilt reset state | confirmed (static, bounded emulation) through the stated observation points; steady-state foreground and real sample path unknown |
| Where new modes could be added | the sections above and [signal-chain.md](signal-chain.md) | inferred; no RF test |

## Disagreements and open points

- **The FPGA payload's address.** An earlier flash map put it at `0x080000`; the stock
  configuration code reads from `0x180008` (above), and `0x080000` is the DSP Data directory.
  Open705's radio count of 348,928 bytes to CONF_DONE agrees that `0x080000` is no second FPGA
  image ([hardware-reference.md](hardware-reference.md#8-open-questions)).
- **The FP_* nets to the sub CPU.** Their content is Open705's reading only (the device table
  above).
- The open questions on DSP and FPGA mode changes are on
  [open-questions.md](open-questions.md#dsp-and-fpga-mode-changes).

## Credits

The container decoding rests on SQ6EMM's decoder (MIT) and the icom-emu flash builder (MIT). The
C55x, SHARC and FPGA formats are TI's, Analog Devices' and Intel's, from the public manuals
linked. Open705 (va3bpf, MIT) readings are restated, not copied.

[icom-e]: https://www.icomjapan.com/support/firmware_driver/4422/
[icom-j]: https://www.icom.co.jp/support/drivers/8603/
[decode]: firmware.md#the-containers-parts
[dsp-link]: ../common/links/dsp-protocol.md#the-ic-705-the-same-protocol-on-rspi3
[fpga-link]: ../common/links/fpga-link.md#ic-705-passive-serial-by-eavesdropping
[bringup]: firmware.md#the-fpgadsp-domain-mapped
[c55boot]: https://www.ti.com/lit/an/sprabp1a/sprabp1a.pdf
[intel]: https://www.intel.com/programmable/technical-pdfs/683777.pdf
[adi]: https://www.analog.com/en/lp/001/sharc-manuals.html
[adi-hw]: https://www.analog.com/media/en/dsp-documentation/processor-manuals/ADSP-214xx_hwr_rev1.1.pdf
[adi-pgr]: https://www.analog.com/media/en/dsp-documentation/processor-manuals/ADSP-2136x_2137x_214xx_pgr_rev2.4.pdf
[adi-loader]: https://www.analog.com/media/en/dsp-documentation/software-manuals/50_ldr_mn_rev_2.5.pdf
