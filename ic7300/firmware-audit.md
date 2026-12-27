# IC-7300 firmware 1.42 byte map and signal-processing code

This page maps release 1.42. A later release, E1.43, now exists (added 8 Dec 2026): its DSP
Program, DSP Data and FPGA components are byte-identical to 1.42's, so the DSP-side maps below
hold for it unchanged, while its main image differs and its addresses move; main-image addresses
on this page are 1.42 unless marked E1.43 (see
[firmware.md](firmware.md#the-releases) and
[firmware-implementation.md](firmware-implementation.md)). When this page was written, the
original IC-7300's current official release was 1.42. The global and Japanese
pages list different publication dates, 15 May 2024 and 22 November 2023. Both
served the same ZIP when checked on 29 November 2026. The archive and its only
firmware member also match the copy this project already held. The original IC-7300 and
the IC-7300MK2 have separate firmware releases. [Icom global release](https://www.icomjapan.com/support/firmware_driver/4102/) · [Icom Japan release](https://www.icom.co.jp/support/drivers/7600/) · [IC-7300MK2 release](https://www.icom.co.jp/support/drivers/9010/)

| File | Bytes | SHA-256 |
|---|---:|---|
| `7300_142.zip` | 2,868,098 | `6b4a5910555c5736ecacd954a88ee5df8afd996a8a89aa4888e85b1cc533606e` |
| `7300_142.dat` | 3,954,089 | `8cf5324a126f105cd2307c30b191b9dd8183f86b2c8bf229e61bf9a6a8c32f32` |

The release `.dat` has whole-file MD5 `ea3684aab258ad2fe72318f71e0a1977`.
The version screen release number is 1.42, the decompressed main CPU build tag is
`SX3765 V4.96-000`, and the DSP Program/DSP Data/FPGA header IDs are `3.11`,
`2.00`, `3.16`. DSP-side tags give public versions `1.07`, `1.00`, `1.13`
respectively. The ZIP contains only the file examined below.
[Version numbering and history](firmware.md#versions-three-numbering-schemes)

## Complete DAT partition

Ranges are byte offsets from the beginning of `7300_142.dat`. End offsets are
exclusive. Recomputed MD5s matched all four stored checksums. These checksums
cover the stored bytes and do not authenticate the issuer. The LZSS decoder
consumed the full three DSP-side streams independently. The same checks were
repeated across all ten retained versions from 1.11 to 1.42. The adjacent
1.41 and 1.42 decoded payloads differ only in the main CPU image. See
[container convention](../common/firmware/container-format.md#generation-1-the-ic-7300)
and [updater checks](../common/firmware/update-mechanism.md).

| Start | End | Contents in 1.42 |
|---:|---:|---|
| `0x000000` | `0x00002c` | 44-byte header with magic, three internal versions and seven little-endian sizes |
| `0x00002c` | `0x01002c` | Single-copy 64 KiB main CPU bootstrap |
| `0x01002c` | `0x010030` | Main image's 3,738,392-byte decoded length |
| `0x010030` | `0x1a9595` | 1,676,645 stored bytes of main CPU LZSS |
| `0x1a9595` | `0x21002c` | Erased-value (`ff`) main slot fill |
| `0x21002c` | `0x23b26c` | Four-byte length and 176,700-byte Font 1 |
| `0x23b26c` | `0x24002c` | Zero fill |
| `0x24002c` | `0x246454` | Four-byte length and 25,636-byte Font 2 |
| `0x246454` | `0x25002c` | Zero fill |
| `0x25002c` | `0x252c1c` | Four-byte length and 11,244 bytes of splash masks |
| `0x252c1c` | `0x252c2c` | MD5 of `[0x2c, 0x252c1c)` |
| `0x252c2c` | `0x26aa72` | 97,862 stored bytes of DSP Program LZSS, 163,592 decoded |
| `0x26aa72` | `0x26aa82` | DSP Program MD5 |
| `0x26aa82` | `0x31ae2e` | 721,836 stored bytes of DSP Data LZSS, 720,648 decoded |
| `0x31ae2e` | `0x31ae3e` | DSP Data MD5 |
| `0x31ae3e` | `0x3c5597` | 698,201 stored bytes of FPGA LZSS, 859,412 decoded |
| `0x3c5597` | `0x3c55a7` | FPGA component MD5 |
| `0x3c55a7` | `0x3c55a9` | Project marker `37 65` |

The updater writes the main payload to its alternate boot flash slot. It
transfers the three DSP-side components over SCIF5 for the C6745 to write
into its own SPI flash, IC902. The update carries no RL78 front-panel program.
[Flash slots](firmware.md#flash-layout-and-slots) · [DSP-side updates](../common/links/dsp-protocol.md)

## Main CPU loader and application

The two bytes changed in the entire 64 KiB bootstrap from 1.11 to 1.12 are
at bootstrap offsets `0x111` and `0x112`, within the word at `+0x110`. The
ARM `ldr sp` at XIP address `0x180000f0` loads that word. The initial stack
moves from `0x206ef000` to `0x2080d000`. The bootstrap is byte-identical
from 1.12 to 1.42. The reason for moving the stack is unknown.

The stock ARM code at `0x1800004c` copies `0x650` bytes from flash address
`0x18004000` to RAM `0x20004000`, then the literal jump at `0x18000130`
loads `0x200045d0`. This is the entry to the relocated stage. The selected
slot's main LZSS image expands at `0x20005000` and ends at `0x20395b18` in
1.42. It contains the panel, CI-V, settings, update and signal-control code.
The RF input reaches the signal processors independently of that CPU.
[Family boot trace](../common/firmware/boot-chain.md) · [IC-7300 signal chain](signal-chain.md)

## C6745 DSP Program and DSP Data

The decoded DSP Program starts with the TI AIS magic and records. It has one
initial command `0x58535963` whose semantics remain unconfirmed, a
FunctionExec record with index 5, and seven Section Load records. The last
record is Jump & Close at file offset `0x20c78`, with entry `0x118177a0`.
The rest of the component is `ff` fill from `0x20c80` to `0x27f00`
(29,312 bytes), followed by the eight-byte version `31101070`.
[TI AIS format, SPRAB41F §4](https://www.ti.com/lit/an/sprab41f/sprab41f.pdf)

| Source offset in decoded DSP Program | Destination | Bytes |
|---:|---:|---:|
| `0x00028` | `0x11800000` | `0x17b20` |
| `0x17b54` | `0x1181ee30` | `0x064c8` |
| `0x1e028` | `0x1182f2f8` | `0x0281c` |
| `0x20850` | `0x11832158` | `0x001a0` |
| `0x209fc` | `0x118322f8` | `0x00098` |
| `0x20aa0` | `0x11832390` | `0x0002c` |
| `0x20ad8` | `0x11832400` | `0x001a0` |

The DSP Data directory occupies `[0, 0x1840)` of its decoded component.
Its 776 little-endian pairs give a byte offset and a 16-bit-word length per
entry. There are 279 non-empty entries and 497 zero-length entries. The
non-empty entries form one contiguous 653,930-byte clip region
`[0x1840, 0xa12aa)`. There are 60,502 bytes of `ff` fill to `0xaff00`, then
the eight-byte `20001000` version. The clips are lower-nibble-first 8 kHz
IMA ADPCM for the announcer. DSP opcode `0x48` selects playback and the
DSP's class-0 reply bit 8 reports when it is speaking. This component's
contents account for voice announcements rather than modem or filter code.
The decoder and command analysis are in
[the DSP protocol reference](../common/links/dsp-protocol.md#what-dsp-data-holds).

| Decoded component | SHA-256, including the version tag where present |
|---|---|
| Main CPU image | `4686728c9d1f7249b6278a29686a40b8fa5e527bd2428a76a33cd9395178c9a4` |
| DSP Program | `3093818ec5716abb00c16dd686a980c00812c88e73d0753b3c19e9f1d15429a1` |
| DSP Data | `c27f381f0355c731dacd6b4d6f27adce925900ce82efbef923329bd0f889a2cc` |
| FPGA | `1f007133672d8c3eb038ef4ed98ad99815b371fa464422b0e6e8259d06150147` |

## FPGA and digital-mode boundaries

The decoded FPGA image contains the eight-byte tag `31601130` followed by
859,404 configuration bytes. The C6745 sends the configuration from its
own flash at each boot. The Cyclone IV handles RF conversion, the scope
and audio clocking. Its main runtime connection to the main CPU is the RSPI2
scope interface, but not its only one: the main CPU also has an alternate
FPGA reply-select path on P8.11 (`FPDX`) and P8.14 (`FPSX`), for which no
caller has been found (**confirmed (static)**, firmware study of E1.43;
corrected 8 Dec 2026). The configuration bytes are extracted and identified.
Their internal logic remains opaque. The FPGA-to-DSP lane is now known to carry
a real 36 kHz IF in slot 0 at a nominal 96 kframe/s, of which the DSP keeps
48 kS/s ([firmware-implementation.md](firmware-implementation.md#6-usb-and-audio)).
[FPGA configuration and scope interface](../common/links/fpga-link.md#ic-7300-configured-by-the-dsp-a-scope-only-spi-link)

The C6745's 36 kHz digital IF is the processing point for changes before
voice filtering or for a new native modulator. The ARM sets the mode with
SCIF5 opcode `0x22`, the passband with `0x20` or `0x21`, and transmit/key
gating with `0x00`. Those words control the DSP. They carry no PCM or I/Q.
On the sample side, DX_FMT left already supplies the RTTY scope and CTCSS
detector. DR_AF right carries CPU-generated transmit audio into the DSP.
The ARM's 45.45 Bd RTTY key data via `0x00` bit 15 is a separate, existing
low-rate modem control. These are useful places to study audio-band modes.
A raw FM deviation input or arbitrary RF I/Q port has not been demonstrated.
The original IC-7300 has no stock D-STAR mode and this package supplies no
DV vocoder component. [DSP command and sample paths](../common/links/dsp-protocol.md#the-ic-7300-link-the-reference) · [Icom operating modes](https://www.icomjapan.com/lineup/products/IC-7300EUR/)

## FM and FM-D transmit on 1.42

Stock ARM firmware, rebuilt from the verified 1.42 DAT, was run in the
`icom-ic7300` emulator at a fixed 51 MHz. Both modulation menus were set
to USB. CI-V `1A 06` read back the data state and each PTT cycle was driven
by `1C 00`. The SCIF5 and IC141 traces were collected across PTT entry
and return to receive for all three FM filters.

| Filter | Receive filter word on entry | DSP mode word in force | C6745 mode-table entry |
|---|---|---|---|
| FIL1 | `21000027` | `220c0c13` | `0x118079f0` |
| FIL2 | `2100001d` | `220b0b13` | `0x11807a54` |
| FIL3 | `21000017` | `220b0b13` | `0x11807a54` |

Enabling or disabling DATA at the same filter produced no changed DSP
word. For each filter the changed command sequence at both PTT edges
matched between FM and FM-D, as did the IC141 latch sequence. With USB
selected, the DSP sequence was the same across the three filters.

| Event | Changed SCIF5 words in order | Changed IC141 values |
|---|---|---|
| PTT on | `00400106 01000009 00000104 4a646400 01000008 00800104 00800114` | `1f 0f` |
| PTT off | `00800104 01000088 00000106 4a006400 01000089 00400106 00400506` | `2f 3f` |

With **DATA OFF MOD = MIC** and **DATA MOD = USB**, enabling DATA in
receive changed IC141 from `0x3b` to `0x3f`. With PTT active, MIC gave
`0x0b` and USB gave `0x0f`. The `0x04` difference is IC141 QC,
`UMODS`, which selects USB modulation on the board. MIC also used
`00000102`, `4a006480`, `00800102` and `00800112` at the four matching
positions in the PTT-on sequence. With **DATA MOD = ACC**, the DSP words
matched USB at the tested levels while the latch returned to the
`0x0b` family. Source settings therefore affect both the analogue switch
and, for MIC versus external modulation, the source-related DSP fields.
The trace is of changed commands, with repeated polling words suppressed.
[Icom Full Manual, pp. 12-10 and 19-10](https://www.icomjapan.com/support/manual/2271/)
· [IC141 latch and TX audio path](signal-chain.md#transmit)

The stock C6745 AIS sections independently place the `0x22` jump table at
`0x11832270`. Its entries for mode byte `0x0b` and `0x0c` are at
`0x1183229c` and `0x118322a0`. The dispatch handler at `0x11807378`
extracts and compares that byte at `0x118073b0` and `0x118073b4`.
This ties the observed FM and FM-D words to the same two filter-dependent
C6745 branches. The test closes the stock ARM-side mode-selection
question for these paths. It does not establish the C6745 FM modulator's
frequency response or a 4FSK injection point. On the schematic, the
external modulation input to the PCM1802 is AC-coupled through C1011.
The ARM's voice-memory PCM stream enters the DSP separately, where the
existing DR_AF modulation path applies low-pass filtering and level
control. A mode that needs a flat baseband route needs a measured
response or a separately identified injection point.
[Sample paths](../common/links/dsp-protocol.md#the-ic-7300-link-the-reference)

## FM sample tap in the running C6745

The stock 1.42 C6745 program was run against generated IF, with the unchanged
ARM settings builder and SCIF5 serializer supplying its commands. The input
was a 20%-full-scale real 12 kHz IF on McASP0 AXR3 slot 0 at 96,000 frames/s,
with 2.5 kHz peak FM deviation. The 12 kHz fixture is the lower image of the
36 kHz IF after the firmware selects alternate frames. It isolates the DSP
from any assumptions about the physical FPGA. The ARM builder received an
explicit RX level of 128 and AF 128 with wide FM. The RX-level fixture value
does not identify its production UI setting or default.

The DSP's output objects separate the two candidate software receive paths.
The speaker output is AXR2 right. DX_REC on AXR4 left feeds the recorder and
scope path. DX_FMT on AXR6 left goes to the ARM scope/CTCSS consumers.
The DX_FMT branch begins at `0x118117f4`, checks TX bit 23 and selects the
mode-specific source at `0x11811828`–`0x11811854`. The receive coordinator
loads the active detector callback from `0x11831e04` before the call at
`0x1180ee62`. The FM detector target is `0x11803128`.

| Modulating tone | Open-squelch DX_REC coherent amplitude, Q23 | Open-squelch DX_FMT coherent amplitude, Q23 | Closed-squelch result |
|---:|---:|---:|---|
| 100 Hz | 22 | 5,160,803 | DX_REC and speaker zero. Every DX_FMT frame matches the open trace. |
| 300 Hz | 1,990,207 | 28,077 | Open case only. |
| 1,000 Hz | 1,373,964 | 49,274 | DX_REC and speaker zero. Every DX_FMT frame matches the open trace. |
| 2,500 Hz | 224,810 | 68,618 | Open case only. |
| 4,800 Hz | < 1 | 45,732 | DX_REC and speaker zero. Every DX_FMT frame matches the open trace. |
| 6,000 Hz | < 1 | 381 | Open case only. |

Each run produced 48,000 frames. The amplitude is the sine/cosine projection
over 250–450 ms, after removing DC. Repeating 100, 300, 1,000 and 4,800 Hz at
250 Hz deviation reduced the observed amplitudes by about tenfold in the
populated lanes. The 100 Hz DX_FMT tone was still about 40 dB higher than
the 1 kHz tone. This reduces the likelihood that the level ratio came from
large-deviation overload in the original fixture.

DX_FMT is a separate, squelch-independent FM path in this **receive-only
digital fixture**, with response outside the recorder's voice passband and
strong frequency-dependent gain. It is a candidate for further receiver
work that explicitly measures and accounts for that response. These measurements exercise
Icom's DSP instructions. Converter response, FPGA input scaling, different
filters and the transmitter require separate validation.
[ARM audio consumers and the physical link](../common/links/dsp-protocol.md#audio)

## Evidence and limits

The complete partition, all ten packages' checksums and component comparisons,
firmware hashes, C6745 load records, DSP Data directory and ARM loader literals
were rechecked on 29 November 2026. Decoding used icom-emu `4a65e9e`,
`tools/icom_fw/lzss.py`, `tools/icom_fw/dsp_chunks.py`,
`tools/dsp/ais2elf.py`, and Capstone 5.0.7 for the ARM instructions. The
signal-path interpretation comes from the IC-7300 service manual and the
DSP disassembly linked above. The byte map accounts for executable code,
resources and padding. It records known routines and opaque regions without
claiming every loaded instruction or FPGA routing element is understood.

The FM/DATA replay used the same official DAT with `build_flash.py` and
the CI-V wrapper in `machines/ic7300/tools/civ_dsp_sweep.py` (icom-emu
`4a65e9e`), with `RZA1H_DEBUG=dsp,sr595` and a private EEPROM copy.
The stock DSP table was located from the AIS load records and checked
with Capstone 5.0.7. The C6745 and the Cyclone IV did not execute in the
replay. Hardware transmit and receive response were not measured.
