# Main CPU ↔ DSP: transport, commands and loading

Every one of these radios leaves the signal processing to something other than the main CPU.
The main CPU runs the menus, the CI-V engine and the screen, and tells the signal processor
what to do: the mode, the passband, the AGC, the noise blanker, whether to transmit. How it
does that is the subject of this page. The family has one command protocol, first decoded on
the IC-7300 and found again, word for word, on the IC-705. Commands are 32-bit words whose top
byte is an opcode. Replies are 32-bit words whose top nibble is a "class", and they come back
in later transfers rather than as answers to particular commands. What carries the words
differs. On the IC-7300 it is a clock-synchronous SCIF5 link to a TI C6745 DSP. On the IC-705
it is RSPI3 to an Analog Devices SHARC. On the IC-9700 there is no separate IF DSP at all: the
Cyclone V FPGA does the work. On the IC-7610 the "DSP" nets run to the Arria V FPGA. The two
radios with D-STAR also carry a second, unrelated link to a TI C5517 "DV DSP", and that link is
the same on both. This page is the reference for anyone writing a DSP model, reading a driver
or decoding a capture.

See also: [../hardware/peripheral-map.md](../hardware/peripheral-map.md) (channels and pins),
[fpga-link.md](fpga-link.md), [multi-cpu-images.md](multi-cpu-images.md) (where each DSP image
comes from), [../firmware/update-mechanism.md](../firmware/update-mechanism.md) (the update
session that sends DSP images), [../hardware/flash-eeprom.md](../hardware/flash-eeprom.md).

## Which processor is "the DSP"

| | IC-7300 | IC-9700 | IC-705 | IC-7610 |
|---|---|---|---|---|
| IF / main DSP | IC901 TMS320C6745 (C674x, floating point) | none: the Cyclone V FPGA IC7601 does the demodulation and modulation | IC202 ADSP-21478 (SHARC) | none in the parts list: the "DSP" nets run to IC8901, the Arria V GX "RF-FPGA" |
| Command link | SCIF5, clock-synchronous, 32-bit words | (FPGA registers; see [fpga-link.md](fpga-link.md)) | RSPI3, 32-bit words by PIO | not traced |
| Reply-waiting line | none: one word each way per frame | | P7_6 | |
| Audio to the CPU | SSIF0/1, I²S, 96 kHz frames | SSIF0/1/3/4/5 from the FPGA | SSIF0/3/5, 48 kHz | SSIF referenced; nets DX_REC, DX_FMT, DX_AF, DX_IF, DX_MIC in; DR_MOD, DR_PLY out |
| DSP boots from | its own flash IC902 (TI AIS), released by P2_6 `DRESD` | | slave boot from IC553 through the main CPU (RSPI4) | |
| DV (D-STAR) DSP | none | IC502 TMS320C5517 on RSPI0 | IC602 TMS320C5517 on RSPI0 | none (no DV mode) |

The table is the main surprise in the family. The IC-7300 and IC-705 have a classic
"main CPU plus IF DSP" design, with different DSP vendors but the same protocol. The IC-9700
and IC-7610 move the IF processing into a large FPGA, and the IC-7610 keeps the IC-7300's
net names for it.

## The IC-7300 link: the reference

The IC-7300 link is the only one decoded from both ends: the main CPU's driver and the DSP's
own program (disassembled from the DSP Program image with TI's `dis6x`). Everything else on this
page is compared with it.

### Physical layer

| Net | CPU pin | DSP pin | Direction |
|---|---|---|---|
| DSPCK | P8_0 (SCIF5 clock) | 162, ACLKX1 (McASP1 bit clock); through R905 (22 Ω) | CPU drives |
| DSPR | P8_1 | 175, AXR1[2] (McASP1 serializer 2, receive); through R908 | CPU → DSP |
| DSPX | P8_2 | 176, AXR1[1] (McASP1 serializer 1, transmit); through R909 | DSP → CPU |
| DRESD | P2_6 (plain GPIO) | 146, RESET (active low), through R902 (1 kΩ); the same net drives IC902's write-protect pin | CPU drives |

The naming rule is the DSP's point of view: **R** is what the DSP receives, **X** what it
transmits. The audio nets follow the same rule (DR_AF into the DSP, DX_REC and DX_FMT out of
it), and the rule holds on the IC-705 and IC-7610 schematics too.

The DSP end is not a UART. It is the C6745's McASP1 audio port, run as a clock slave with
external frame sync, so the main CPU clocks every frame. The CPU end is SCIF5 in
clock-synchronous mode. That mode sends LSB first while the McASP sends MSB first, so the CPU's
driver bit-reverses each word in software (`rbit`). Both ends therefore see the same 32-bit
value. Every frame carries one word in each direction: the DSP always sends something. A
"reply" is therefore just the next DSP word with the class the CPU is waiting for.

The receive side turns the line round before each read (a pin-mux change on P8_2 and P8_11)
and reads one word per arm of a retry timer. Each arm is one DSP frame.

The transmit routine (`0x200b2440`) and the receive arm (`0x200b0cd4`, with the one-word read at
`0x200b237c`) frame each word by hand: they take the `P8_0` clock pin as a GPIO (clearing `PMC8`
bit 0) and pulse it through `PSR8` — `P8_13`/`P8_15` toggled for a transmit frame, `P8_12`/`P8_14`
selecting the receive data pin — then restore `P8_0` to its SCIF function to clock the four data
bytes through `FTDR`. So the clock-synchronous SCIF5 carries the data while the frame timing the
McASP needs is software-toggled GPIO (**confirmed (static)**). `SCIF6` (`0xE800A800`, routine
`0x200b3844`) is a separate link whose use is **undetermined**.

DSPCK and DSPR also land on the Cyclone IV FPGA's pins (Y1, AA1), so the FPGA can see the
command stream. Nothing is known to depend on that.

### Words and reply classes

A CPU command is `opcode << 24 | payload`. Unknown opcodes are ignored by the DSP's dispatch
table, whose default handler simply returns. The CPU sends a word only when its value changes:
a 150-second boot carries about 2,000 frames but only 42 command words, from 25 opcodes.

The DSP's reply is chosen fresh on every frame from seven slots, by priority:

| Slot | Class (top nibble) | What it carries | Priority |
|---|---|---|---|
| C0 | 0 | flags and a slewed level; bit 8 "announcer speaking" | sent whenever it changes |
| C3 | 7 | a signed 10-bit value with a flag in bit 15 (the CPU files bit 15 and the low 10 bits); on the IC-7300 this is the AUTO TUNE tone offset (signed Hz), written in CW/CW-R only (writer `0x1180ddac`) | when its stamp changes |
| C6 | F | identity reply (below) | when its stamp changes |
| C5 | E | flash-page verify during an update | while a flash write is open |
| C4 | 8 | a byte plus a 2-bit stage field; on the IC-7300 it is the gain-measurement state word for the `0x6b` Total Gain service adjust (`0x118185d0`), not a free-running counter | while a gain measurement runs |
| C1 | 1 (9 with bit 31 set) | the S-meter: bits 25..16 | in receive (command `0x00` bit 23 clear) |
| C1 | 1, bits 27..26 = 2 | an FM noise sample: byte 0 the sample, byte 1 a sequence number; low-pass filtered into the squelch's noise reading | in FM receive |
| C2 | 2 | byte 2 is the COMP meter | in transmit (`0x00` bit 23 set) |

The CPU files every received word in a 16-entry table by class and unpacks it from there. Two
details matter for anyone modelling the DSP:

- **Latency.** The identity query discards the next two words, then accepts class F within 18
  more. A model that answers in the first or second frame produces "DSP is not working
  correctly". The emulator applies commands two frames after they arrive.
- **Coalescing.** Opcodes `0x20`, `0x21` and `0x25` are parked by the DSP and only the newest is
  applied, at one point in its main loop. Sending them faster than the loop runs is harmless.

### Command set

Meanings marked † were fitted to the radio's own numbers at every point of a full sweep of the
controls over CI-V; the rest are from the transmit trace or the DSP's code.

| Opcode | Field | Meaning |
|---|---|---|
| `0x00` | bit 23 | really transmitting (an inhibited PTT never sets it) |
| | bit 21 / bit 16 | CW keyer element down (sidetone) / CW RF key, about 46 ms longer |
| | bit 15 | RTTY transmit space bit, from the CPU's 45.45 Bd engine |
| | bits 14, 13, 12, 6 | NB on, NR on, auto notch on, manual notch on † |
| | bit 10 | receive audio open (cleared when the CPU's squelch shuts, and for all of TX); the shut word is `00400106` (`00400906` in RTTY), and the CPU clears `ASQLS` on the MAIN byte at the same time (`MSTB2` `3b`→`2b`); opening reverses both, and the shut word persists across mode changes |
| | bit 8 | AGC on † |
| `0x01` | bit 7 | cleared at every PTT; in receive stock polls with this opcode, two values alternating (`01000088`/`01000089`) at about 1,700 words/s |
| `0x10` | two words | receive frequency including the 36 kHz IF: high half (bits 10..0 → bits 26..16), then low half |
| `0x20` | bits 8..0, 17..9; 22; 23 | passband edges in 25 Hz, twin PBT and IF shift included; inverted sideband; SOFT † |
| `0x21` | bits 5..0, 23..12, 9 | narrow filters (50–500 Hz) and FM widths, instead of `0x20`; passband centre in 10 Hz; sideband † |
| `0x22` | byte 1; byte 0 | **operating mode** (USB 00, LSB 01, CW 02, RTTY 04, RTTY-R 05, AM 0a, FM 0c); SSB TX bandwidth † |
| `0x23` | byte 0; byte 1 | AGC time constant in byte 0: SSB/CW/RTTY send `tc−1`, AM `tc+1` (e.g. USB FAST/MID/SLOW `02/07/0c`, CW/RTTY `00/03/05`, AM `09/0b/0d`); `tc` 0 (AGC off) sends 0 and clears `0x00` bit 8, `tc` 1 in SSB sends 0 but keeps bit 8, FM sends 0 with bit 8 kept. RF gain is byte 1 (USB `23000007` at 0, `2300ff07` at 255; stock default `0xef`) † |
| `0x24` | byte 0, byte 1, bits 19..16 | NB level, width, depth † |
| `0x25` | bits 9..0, 23, 17..16 | manual notch frequency in 5 Hz, sign, width † |
| `0x40` | byte 0; bits 19..16 | RX tone (bass, treble); COMP level |
| `0x41` | byte 1; bit 7 | CW pitch, (pitch − 300) / 5; RTTY twin peak filter |
| `0x42` | byte 0; bytes 1, 2 | AF gain; the beep level (bytes 1 and 2 equal: `0x80` up to AF 96, then falling — `0x65` at 128, `0x2f` at 192, `0x28` at 255) |
| `0x48` | bits 21..8, 22, 23, byte 0 | voice announcer: phrase (0 = stop), fast, other language, level |
| `0x49` | byte 0 | VOX voice delay (`1A 05 0192`) — correcting an earlier "VOX GAIN" reading; a VOX trip is reported back in C0 byte 0 bit 5 (bit 4 anti-VOX) |
| `0x4a` | byte 0 | MIC gain |
| `0x4c` | bits 3..0 | NR level |
| `0xA0`–`0xAF` | | byte writes into a 256-byte page, committed to the DSP flash at `0x28000 + n·256` |
| `0xB0`–`0xBF` | | firmware page data, three bytes per word, with a running checksum into class E |
| `0xE0` | | identity query (below) |
| `0xE1` | | erase the `0x28000`–`0x4ffff` store |
| `0xE2` / `0xE3` | | open / close a flash write session |

At their default widths the `0x20`/`0x21` passband words for FIL1/FIL2/FIL3 are:

| Mode | FIL1 | FIL2 | FIL3 |
|---|---|---|---|
| LSB | `20c28078` | `20c2986c` | `20c2b060` |
| USB | `20828078` | `2082986c` | `2082b060` |
| CW | `2042983c` | `2103c20a` | `2103c205` |
| RTTY | `2042d088` | `210dd20a` | `210dd205` |
| AM | `200118b4` | `20019078` | `2002083c` |
| FM | `21000027` | `2100001d` | `21000017` |

In FM, FIL2 and FIL3 also send the mode word `220b0b13` (FIL1 sends `220c0c13`); in the other
modes the `0x22` mode word does not change with the filter (**confirmed (emulator)**, 1.42).
These are each filter's words at its default width: selecting a filter sends the word for its
current stored width (adjustable over CI-V `1A 03`), not a fixed per-filter value — the
width-to-word rule is the `word20`/`word21` build in the IC-7300 filters note.

Opcodes the DSP accepts but whose meaning is still open: `0x27`, `0x43` (a tone generator,
probably), `0x44`, `0x4b`, `0x4d`–`0x4f`, `0x61`, `0x62`, `0x6b`, `0x80`, `0x81`. Settings that
never reach the DSP: preamp and attenuator (front-end latches), RF power (`POCV`, the APC's set
point, a control voltage from IC121, the serial DAC that `DSTB` loads; see
[../../ic7300/signal-chain.md](../../ic7300/signal-chain.md), "Transmit power control"), and every band-scope setting, which goes to the FPGA instead
([fpga-link.md](fpga-link.md)). The scope the user sees on the RTTY decode screen and the CTCSS
detector are fed from the DX_FMT audio, not from the link. RTTY receive is a special case: the
DSP demodulates the FSK and drives the bit onto a GPIO wire (`RTD`, P8_7), which the CPU samples
at 1 kHz and decodes as a UART.

### Identity and version

`0xE0000000 | record << 1 | half` asks for half of a version record; the DSP answers in class
F with three ASCII characters in bytes 2..0 and the fourth digit in the low nibble of byte 3.

| Record | What | Source of the answer (v1.42) |
|---|---|---|
| 0 | DSP Program | compiled into the DSP program ("311", then "107") |
| 1 | FPGA | read by the DSP from the FPGA at run time (in-band, on the FPGA's audio data) |
| 2 | DSP Data | the 8-byte tag at the end of the DSP Data region of the DSP's flash |

The main CPU checks the result at boot against the versions it was built for (3.11 for the
DSP Program in v1.42; releases 1.11–1.13 expect 3.09 and FPGA 3.13) and also uses it to decide
whether a stored factory calibration file matches. See "Version tags" below for how the
digits are formed.

### Boot and loading

The IC-7300 DSP is self-booting. Its own SPI flash, IC902, sits on its SPI0 port, whose pins
double as the C6745's boot-mode straps. The flash starts with a TI **AIS** boot script, which
the C6745's ROM executes: a clock set-up call, seven section loads into L2 RAM, and a jump to
the C entry point. The main CPU's only part in a normal boot is to release reset: it drives
P2_6 (`DRESD`) high during start-up, after first clearing P2_7 (`DRESH`, which the schematic
shows is the output enable of the relay shift registers, not a DSP line). The main CPU has no
bus to IC902, but `DRESD` also drives IC902's write-protect pin through 22 Ω, so the DSP's flash is
protected whenever the DSP is held in reset (service manual, PDF page 66). The DSP's flash map:

| DSP flash | Content |
|---|---|
| `0x000000`–`0x027f08` | DSP Program (the AIS script), ending in its version tag |
| `0x028000`–`0x04ffff` | a store the CPU writes through `0xA0`–`0xAF` and erases with `0xE1` (settings or calibration, probably) |
| `0x050000`–`0x0fff08` | DSP Data, ending in its tag |
| `0x100000`– | FPGA: an 8-byte tag, then the bitstream, which the DSP streams into the FPGA at boot |

Updates reach this flash only through the link. The main CPU sends each changed component in
256-byte pages over SCIF5 (`0xE2`, then `0xB0`–`0xBF` words, verified page by page through the
class-E checksum and an address echo, then `0xE3`), and the DSP programs its own flash. The
update session is described in [../firmware/update-mechanism.md](../firmware/update-mechanism.md).

### What "DSP Data" holds

DSP Data is not executed. The DSP program reads only its version tag, at boot, and reads the
rest on demand for the voice announcer. It opens with a 776-entry directory of (offset,
16-bit-word length) pairs, four entries per phrase, and the blobs it points at are IMA-ADPCM
clips at 8 kHz. Digits are phrases `0x14`–`0x1d`. Opcode `0x48` names the phrase, and C0 bit 8
tells the CPU when the DSP has finished speaking. That makes DSP Data the announcer's voice,
which explains why Icom has never changed it (version 1.00 in every release held).

### Audio

The command link carries no audio. Audio travels on two I²S links whose clocks come from the
FPGA, at 96 kHz frames with 24-bit samples; the payloads are effectively 48 kHz, and the
recorder and voice memory run at 8 kHz inside them. DX_REC left is receive audio (or the CW
sidetone in TX), DX_REC right the microphone; DX_FMT left the per-mode demodulator output; DR_AF
left is playback to the speaker and right is audio to the transmitter. Speaker and AGC audio go
DSP → FPGA → DAC and never touch the CPU. Channels and DMA are in
[../hardware/peripheral-map.md](../hardware/peripheral-map.md).

On the CPU side, the firmware reads each frame as two 32-bit slots, with the 24-bit sample
left-justified, and its consumer takes 36 samples per 750 µs, which is 48 kHz. The audio scope
and the QSO recorder read the same DX_REC words. DX_FMT left feeds the RTTY tuning scope and the
CTCSS detector. Whether the real DSP repeats or interpolates samples within the 96 kHz frames,
and whether DX_REC is gated by the squelch, needs real hardware to settle. The emulator's DSP
model makes its own choice on both, so it is no evidence either way.

**Real-radio captures (zarthur).** zarthur's `ic-7300_firmware` has captured this path on a real
IC-7300 running a modified 1.42, with a hook that copies the CPU's receive samples into a
recording on the card (`research/native-receive-interface.md`,
`native-receive-target-capture.md`, `native-receive-v2-target-capture.md`, commit `2a29126`;
captures of 29 Sep and 1 Oct 2026, 7.074 MHz USB-D). They add four things, all **reported
(zarthur, radio)** except where marked:

- The CPU's extraction keeps the upper 16 bits of two 32-bit words from every other stereo
  frame of a DMA bank (words `+0` and `+4` of each 16-byte group), so it throws away alternate
  96 kHz frames and the low eight bits of each sample. That is how 96 kHz frames become a 48 kHz
  stream (static, from the firmware; it agrees with the 36 samples per 750 µs above).
- On the radio the extracted stream ran at about 48,000 samples a second, measured against the
  firmware's own 32 MHz timer, not an independent clock.
- The recorder took exactly every sixth sample of the first stream (A) at unity gain over 3,024
  consecutive samples; the second stream (B) was all zero in that receive-only capture. A comes
  from the first word of each kept frame and B from the second, so with this page's slot
  assignment A is DX_REC left (receive audio) and B the microphone, which fits B being silent.
  zarthur leaves the frame phase unqualified and does not name the streams (**inferred** here).
- Stream A stayed non-zero with AF volume at minimum (owner-reported setting), which suggests the
  tap is ahead of the AF gain; zarthur draws no gain curve from it.

**Neither open question is settled by them.** Because the CPU discards alternate frames before
the capture point, the captures cannot show whether the DSP repeats or interpolates within the
96 kHz frames; zarthur says so, and names what would: a high-impedance capture of DX_REC on the
wire with its bit and word clocks. Squelch gating was not varied in either capture and is
listed by zarthur as unresolved.

**The emulator against those captures (23 Nov 2026).** The 7300 Emulator session compared its
SSIF0 model with zarthur's captures and measured the emulator over QMP (icom-emu
`notes/dsp-protocol.md:525-554`, commit `128e004`). The model already agreed on every point the
captures cover: the same frame layout (the firmware's own extraction code runs in both), receive
audio on A, B all zero in receive, and the recorder taking every sixth sample of A. The gap was
downstream of the SSIF link: the emulator's USB sound card used to carry the speaker audio,
after the AF gain and with the key beeps, and it now carries A's content before AF
(`dsp.c` `usbaf_frame`). This is **confirmed (emulator)** as a description of the emulator, and
it is not new evidence about the radio: a model checked against the one real-radio source
shows only that the emulator is consistent with that source. In
particular, A's level on the emulator was unchanged at AF 0, 128 and 255 (peaks 8483, 8450 and
8489 with a 1 kHz test tone), but that is the model's behaviour. On the radio only AF at minimum
has been captured. That A is taken ahead of the AF gain is still **reported (zarthur, radio)**
from that one setting, and nothing on this page is upgraded on the strength of the emulator.

Still open, on the radio and therefore in the model:

- **Squelch, RF gain, AGC and other modes against A.** zarthur's captures are USB-D with the
  squelch open only. The emulator ignores the squelch on the USB codec by choice, not from a
  measurement (icom-emu `machines/ic7300/README.md`, commit `0ee6d99`).
- **Whether the DSP repeats or interpolates** each 48 kHz sample across the two 96 kHz frames.
  The CPU reads every other frame, so either gives the same A and B. zarthur's DSP contexts at
  384–447 hold duplicated adjacent words, which would fit repetition (**reported (zarthur)**, as
  relayed in icom-emu's note; not checked here); the emulator makes a fresh sample for each
  frame.
- **B with the microphone live, or while a TX voice memory is recorded.** The CPU's T-REC
  reads the B ring (`0x203fc002`), so the DSP must send the microphone then (**inferred**); the
  command that tells it to is not known. The emulator puts its panel's microphone on B whenever
  one is open.
- **How ACC/USB AF Output Level scales the USB codec's audio, and what the codec carries in
  transmit.** The emulator takes 50 % as unity and sends silence in transmit; neither is
  evidence.

Is that path good enough for an FT8 decoder inside the firmware? In one emulator trial
(14.074 MHz USB, 2.4 kHz filter, fed a real over-the-air 20 m signal), a general-purpose FT8
decoder running outside the firmware decoded 16 genuine messages from just under 30 s of the
DX_REC audio as the firmware reads it. One of those messages was also decoded at the same time
slot from the source receiver's own audio. A second trial, with the same settings, decoded
nothing; its stream held a single steady tone near 1.7 kHz, and the cause is open. Both trials
depend on the emulator's DSP model and its input, so they are emulator results, not properties of
the radio (**confirmed (emulator)** for trial 1; trial 2 **unknown**).

## The IC-705: the same protocol on RSPI3

The IC-705's IF DSP is a SHARC, not a C6745, but the main CPU speaks to it in the IC-7300's
words. The transport is different and so is the flow control.

- **Transport.** RSPI3 (`0xe800e000`), four bytes per word, MSB first, written by programmed
  I/O. Nets DSPCK, DSPCS, DSPR (CPU → DSP) and DSPX (DSP → CPU) on the CPU sheet.
- **Flow control.** Replies are not clocked out with commands. The DSP raises **P7_6** while
  it has words queued. The CPU's poll state machine then clocks out `FF FF FF FF` and parses only
  the word read during that transfer, reading again while P7_6 stays high. With P7_6 low the
  CPU sends `0x80000000` idle polls, about 1,000 a second.
- **Classes.** As on the IC-7300: class 1 (or 9) bits 25..16 are the S-meter; class 0 bit 15 is
  transmit feedback used in CW; class 2 bits 23..16 are probably ALC or COMP; class F is the
  identity reply. Replies are filed in a table indexed by class.
- **Identity.** The same `0xE0000000 | record << 1 | half` query. The boot check needs record 0
  = "3.06" (the IF DSP program), and records 1 and 2 = "3.00". By analogy with the IC-7300,
  records 1 and 2 are the FPGA and the DSP's data image; that is **inferred**.
- **Opcodes seen.** `0x00` bit 23 is "transmitting", as on the IC-7300. `0x13` carries the
  receive frequency in 100 Hz units. `0x12` is the band scope's centre offset in Hz, and `0x30`
  and `0x31` configure the scope (span in kHz, a 4-bit configuration tag, mode flags). `0x58`
  bits 7..0 are the live RF POWER setting, 0–255. `0x01` bit 0 toggles at PTT. `0x11` carries the
  CW pitch.

The opcode numbers are not all shared with the IC-7300 (frequency is `0x13` with 100 Hz units
rather than `0x10` with Hz in two halves), so the command *set* is per radio while the word
format, the class scheme and the identity query are common.

Which chip answers on RSPI3 is not settled by the firmware. The service manual's nets point at
the SHARC: DSPX appears on the IF-DSP sheet and the CPU sheet but not on the FPGA's sheet, while
DSPCK, DSPCS and DSPR also reach the FPGA (as on the IC-7300).

**Boot.** The IF DSP is slave-booted by the main CPU, after the FPGA is configured (see
[fpga-link.md](fpga-link.md)). The CPU opens a READ on the configuration flash IC553 over RSPI4,
releases the DSP with P7_5, then clocks `0x40000` bytes, one 32-bit word per RSPI4 receive
interrupt, while the DSP takes them off the data line. P7_6 doubles as flow control here: low
pauses the stream and arms its pin interrupt (IRQ 521), which resumes it. P7_7 reads high while
the DSP's loader runs, low when the load is complete, then high again when the program runs.
The service manual's block diagram labels these lines "IF-DSP BOOT UP"; the boot bus nets
(`RBT_*`) leave the CPU, pass the FPGA, and fan out as `RBT_*_IF` to the SHARC and `RBT_*_DV` to
the DV DSP.

**Audio.** SSIF0 left is receive audio (DCX_REC), SSIF3 left the RTTY/decoder audio (DCX_FMT),
SSIF5 the LAN audio (DCX_LAN). SSIF3 right carries the FPGA's band-scope stream, described in
[fpga-link.md](fpga-link.md).

## The DV DSP link (IC-9700 and IC-705)

Both D-STAR radios carry a TMS320C5517 for the AMBE vocoder and the GMSK modem, on RSPI0, with
one protocol. It shares nothing with the IF-DSP words above.

| | IC-9700 (IC502) | IC-705 (IC602) |
|---|---|---|
| Nets | DSP_CK, DSP_SI, DSP_SO, DSP_STB, DSP_REQ, DSP_PD, DSP_DEMP | the same names |
| Transport | RSPI0, byte mode, DMA ch14 TX / ch13 RX | RSPI0, DMA ch13 TX / ch5 RX |
| "Data waiting" line | DSP_REQ through the CPLD: CS2 `+0xa` bit 1 | P3_8 |
| Idle byte | `0xFF` | `0xFF` |
| Status frame | opcode `0x00`, length `0x16`; data bytes 8–11 are the version ("3.62") | type 0, 22 bytes; data bytes 8–11 are the version ("1.41") |

A frame is a length byte L, then L bytes: an opcode, its payload and a `0xFF` terminator. L
must equal the opcode's entry in a fixed length table (on the IC-9700: `0x01`:22, `0x03`:4,
`0x05`:44, `0x07`:4, `0x09`:9, `0x0c`:4, `0x41`:8, `0x60`:16, `0x71`:3, `0x73`:3, `0x75`:44),
so the longest frame is 45 bytes. On the IC-705 every DMA transaction is sized for that longest
frame. **On the IC-9700 it is not (corrected 12 Dec 2026):** stock E1.50 sets each transfer's count
to the frame's own length, `0x16` for the status frame, 9 for op `0x01`, `0x13` for op `0x30`,
`0x0d` for op `0x31` and 4 for a reply body (**confirmed (static)**, observed by traced execution
of E1.50 with Icom's DSP image, 12 Dec 2026). A bad length or terminator sets an error flag that
only a later `0xFF` clears. In byte mode the CPU writes dummy `0xFF`s and takes one receive
interrupt per byte; a length byte hands the rest of the frame to DMA. Every dummy byte the IC-9700
clocks is `0xFF`.

**Caution on the table's keys (11 Dec 2026).** The DSP's replies observed by traced execution of
E1.50 are opcode `0x00` with L = 22 (the status frame) and opcode `0x02` with L = 4, which the
table above lists under `0x01` and `0x03`. Its other odd keys fit the same shift: `0x05`:44 is a
42-byte header (reply `0x04`) plus opcode and terminator. The keys `0x0c`, `0x60` and `0x71`
appear to be the opcodes themselves. So either the table is indexed by opcode + 1 for the even
replies, or it is mislabelled; check it against the code before implementing from it. See
"Disagreements".

**Transfers on the IC-9700** (**confirmed (static)**, observed by traced execution of E1.50,
11 Dec 2026). Every frame body, and every frame the CPU sends, goes by DMA, full duplex: channel 13
receives from RSPI0's SPDR and channel 14 transmits to it. Per transfer stock sets DMARS6's upper
half to `0x0122` (SPRI0) for channel 13, preserving the lower half, which is channel 12's; DMARS7's
channel-14 half to `0x0121` (SPTI0); resets each channel (SWRST) and enables it (SETEN); and
writes SPCR `0xe8`. It stops with CHCTRL `0x62` on both channels, SPCR `0x08`, and clears DMARS6's
upper half again. Programmed I/O is used only for the one or two dummy `0xFF` clocks that fetch the
length of a frame the DSP has started; when the CPU has a frame of its own it sends it by DMA
straight away and reads whatever the DSP returns on MISO in the same transfer. Traced again on
12 Dec 2026: the CPU writes SPDR = `0xFF` only for that length read of a DSP-initiated frame (two
`0xFF` clocks return `ff` and the length, then DMA moves exactly that many bytes; code at
`0x2020bd38`), never before one of its own frames (the path at `0x2020c594`; op `0x01` starts with
its own length byte, `08`) (**confirmed (static)**).

**An operating command is not always answered (12 Dec 2026).** Sending op `0x01` (FM) to a DSP
that is already in FM gets no reply at all: the operating command can lead the DSP to send its
status reply, but it is not an unconditional acknowledgement. This is read from the DSP's code
and has not been replayed against Icom's DSP image, so it is **inferred**. Traced execution of
E1.50 shows stock waiting 9.27 ms after it lowers DSP_PD before it clocks the DSP (**confirmed
(static)**; the time is the model's). Stock's DV → FM exit order is on
[../../ic9700/firmware.md](../../ic9700/firmware.md), "DV mode change".

At power-up the IC-9700 does not open with a request. **Revised 11 Dec 2026:** earlier editions
said "its first exchange is four bytes, and reply byte 2 must be `0xFF` or the CPU decides the DSP
needs updating", from emulator notes. Traced execution of E1.50 with Icom's DSP image running
shows the CPU releasing the DSP's reset (CS2 `+0x0` bit 5), waiting for the request line, clocking
two PIO dummies and then reading the DSP's unprompted **22-byte status frame** (opcode `0x00`) by
DMA; the DSP's second unprompted frame, the 4-byte operating report `04 02 00 00`, follows
(**confirmed (static)**). Whether a check on a reply byte belongs to that second frame is not
settled. The DSP is then configured and put to sleep with DSP_PD; the sequence, and the
request-and-wait fallback, are in
[../../ic9700/firmware-implementation.md](../../ic9700/firmware-implementation.md), "Startup and
the audio gate". The IC-705 listens for two seconds for the DSP to announce itself, then sends a
type-0 request. On both, a version that does not match the update file's header brings up Icom's
"DV DSP firmware" dialog.

**Boot.** The C5517's images (a short C55x boot image and the DV-DSP program) are in the
IC-9700's configuration flash IC331, and on the IC-705 very probably in IC553, whose `RBT_*_DV`
nets run to the DV DSP. How the C5517 loads them (its own SPI boot from those lines, or a
slave boot driven by the CPU) has not been traced on either radio. TI's datasheet narrows the
choice: the C5517's ROM boot loader latches a 4-bit boot mode from EM_A[18:15] or GP[24:21] at
reset and can boot from NOR, NAND, SPI or McSPI serial flash (24-bit address), I²C EEPROM,
SD/MMC, UART, UHPI or USB, or poll several of these in turn. The straps on the IC-9700 and
IC-705 DV-DSP sheets would settle which; they have not been read. See
[multi-cpu-images.md](multi-cpu-images.md).

**Public and internal versions.** Icom's release pages quote the DV DSP by a public number
(IC-9700: 1.01 at release 1.05, rising to 1.10 at 1.50), while the status frame reports the
internal one (3.62 at 1.50). The DV-DSP image carries its internal version as a dotted string
(`3.62-000`), not as an 8-digit tag like the FPGA's (**refuted** for the tag form, IC-9700 session
test results, 22 Nov 2026, claim 24), but the pairing is the same as below; the IC-9700's full
release-by-release list is in [multi-cpu-images.md](multi-cpu-images.md).

## The IC-9700: no IF DSP

The IC-9700 parts list has no IF DSP. The IC-9700 DMR desk study (decoding the official file and
SQ6EMM's patched one) places all modulation, demodulation and voice filtering inside the Cyclone V
FPGA, with the main CPU exchanging 48 kHz audio streams with it. The emulator agrees from the CPU side: mode and transmit changes produce FPGA register
writes (CS1 `+0x738`), a sub-CPU block and serial words on the port-10 bus, and no traffic of the
IC-7300 kind. The FPGA side is covered in [fpga-link.md](fpga-link.md). One consequence for
anyone hoping for a flat 9600 bit/s data path: switching FM to FM-D sends nothing to the FPGA,
the sub CPU or the DV DSP, so the data path is fixed inside the FPGA's logic.

The audio streams' frame-word usage was read on a real IC-9700 (E1.50), 2 Dec 2026 (OpenHamShack):
within the 96 kHz I²S frame **SSIF1 and SSIF3 take the odd words only, SSIF5 the even words only,
and SSIF3's frame rate is 96 kHz** ([../../ic9700/signal-chain.md](../../ic9700/signal-chain.md))
(**confirmed (radio)**).

## The IC-7610: the DSP inside the RF FPGA

Icom's own technical reports say it plainly: the FPGA "carries out highly complex signal
processing operations in one device", and "the IC-7610 performs DSP processing within the FPGA
as well", with the detector ("DET") "in the DSP block configured in the FPGA". Their block
diagram of the RF-FPGA runs each receiver as A/D, I/Q mixer with its own DDS, filter and
detector, both receivers sharing one master clock, with noise reduction, noise blanker, notch,
PBT, squelch and the scope's FFT inside the same device. So there is no separate DSP to find:
the "DSP" link is a link to the FPGA.

The IC-7610's parts list has no DSP chip, but its main CPU sheet keeps the IC-7300's DSP names,
and those nets run to IC8901, the Arria V GX that the block diagram calls the "RF-FPGA":

| Group | Nets | IC-7300 counterpart |
|---|---|---|
| Command link | DSPCK1 (plus DSPCK2, DSPCK3 on the CPU sheet), DSPR, DSPAX, DSPBX | DSPCK, DSPR, DSPX |
| Other serial pairs to the RF-FPGA | DCSAX/DCSAR, DCSBX/DCSBR, FPSX | DCSX/DCSR, FPSX (no driver found on the IC-7300) |
| Audio from the FPGA | DX_REC, DX_FMT, DX_AF, DX_IF, DX_MIC | DX_REC, DX_FMT |
| Audio to the FPGA | DR_MOD, DR_PLY | DR_AF |

Two transmit lines (DSPAX, DSPBX) where the IC-7300 has one fits a radio with two identical
receivers, A and B, but that is a reading of the names, not of any trace. The firmware side of
this link is now traced statically: the main CPU sends 32-bit RF command words for both
receivers on SCIF1, choosing the receiver with a port-2 strobe, and makes range writes and reads
the scope over RSPI3 (**confirmed (static)**; that SCIF0 sends nothing, **confirmed (emulator)**;
replies come back on SCIF1 for MAIN and on SCIF0 for SUB, **confirmed (static)**;
corrected 25 Dec 2026 from "on SCIF0 and SCIF1, one per receiver"; [../../ic7610/firmware-implementation.md](../../ic7610/firmware-implementation.md#2-fpgadsp-interface-and-protocols)).
Earlier versions of this page said the firmware side had not been looked at and took SCIF5, as
on the IC-7300, for the obvious candidate; the SCIF5 in use on this radio is the display
CPU's own, a bridge whose peer is unknown ([../../ic7610/hardware-reference.md](../../ic7610/hardware-reference.md#5-interface-hardware)). That the DSP functions live in the FPGA is
**confirmed** by Icom; the net-level reading of the link is **inferred from the schematic**.

## Version tags: one format across the family

Each IF-DSP and FPGA image ends (or begins) in an 8-digit ASCII tag (the DV DSP's does not;
above), and the tags decode the same
way on every radio examined: the first three digits are the internal version that the main CPU
checks, the next three are the public version shown on the radio's version screen, and a
trailing digit follows.

| Tag | Radio, image | Internal (checked) | Public (shown) |
|---|---|---|---|
| `31101070` | IC-7300 DSP Program (v1.42) | 3.11 | 1.07 |
| `20001000` | IC-7300 DSP Data | 2.00 | 1.00 |
| `31601130` | IC-7300 FPGA | 3.16 | 1.13 |
| `32701080` | IC-9700 FPGA Program (E1.50) | 3.27 | 1.08 |

The two numbering schemes explain several puzzles in the notes. The IC-7300 container header's
three unit versions (`3.11`, `2.00`, `3.16`) are the internal versions of DSP Program, DSP Data
and FPGA, so the "`2.00` that never changes" names DSP Data. Icom's release notes quote the
public numbers (DSP Program 1.07, FPGA 1.13), which is why they never match the header. The rule
is **confirmed** on these four tags; that it holds for the IC-705 and IC-7610 images is
**inferred**.

## Disagreements and open points

- **What DSP Data is (IC-7300).** `notes/multi-cpu-images.md` and
  [../firmware/container-format.md](../firmware/container-format.md) called it "real C674x object
  code". The later `notes/dsp-protocol.md` shows that reading came from disassembling the raw
  file at the wrong alignment, and decodes the contents as a directory of IMA-ADPCM announcer
  clips. This page follows the later note, and container-format.md has been corrected to match.
- **IC-7300 DSP pin numbers (resolved).** jeskko's notes give DSPCK, DSPR, DSPX and DRESD as
  C6745 pins 162, 175, 176 and 146. An earlier version of this page doubted them: reading the
  MAIN-4 sheet as MAIN-2 is read, with each pin number just above its line, puts the four nets on
  161, 174, 175 and 145 (IC-7300 Service Manual (S-15218XZ-C1), PDF page 66; the sheet prints no
  pin names for the DSP). That doubt was wrong. TI's pin table gives ACLKX1 on 162, AXR1[2] on
  175, AXR1[1] on 176 and RESET on 146, while 145 is OSCOUT, 161 a core supply (CVDD) and 174
  AXR1[3] (TI TMS320C6745 datasheet SPRS377F, PTP package pin table). The functions match the
  McASP1 roles both ends' code uses, so the DSP sheet prints each number just *below* its line,
  and jeskko's numbers stand (icom-emu `notes/ic7300-signal-chain.md:130-135`, commit
  `75524bf`).
- **IC-7300 FPGA configuration** was described as "most likely by the DSP" in earlier versions of
  [../firmware/boot-chain.md](../firmware/boot-chain.md) and
  [../firmware/update-mechanism.md](../firmware/update-mechanism.md). The DSP program's code that
  reads the tag at flash `0x100000` and streams the bitstream from `0x100008` has been found, so
  this is confirmed statically, and the schematic shows the FPGA's configuration pins on the DSP's
  `CFG`/`STAT`/`DONE` lines and its SPI clock and data (service manual, PDF pages 66, 68). It has
  not been watched on hardware.
- **IC-705 RSPI3 peer.** The emulator models "the IF DSP and/or the FPGA" because the firmware
  does not say. The schematic nets favour the SHARC (above). Unresolved.
- **IC-705 identity records 1 and 2.** Both answer "3.00"; which images they name is inferred
  from the IC-7300.
- **IC-9700 DV DSP: the length table's keys and the first exchange (11 Dec 2026).** The length
  table and the "first exchange is four bytes, reply byte 2 must be `0xFF`" reading came from
  emulator notes. Traced execution of E1.50 with Icom's DSP image observes replies `0x00` (L = 22)
  and `0x02` (L = 4), one below the table's keys `0x01` and `0x03`, and a first exchange that is
  the DSP's unprompted 22-byte status, not a four-byte frame. The start-up description has been
  revised; the table is kept as it was, with a caution, until its keys are checked against the
  code.
- **IC-9700 naming.** The RSPI0 unit is Icom's **DV DSP**, and the unit on SCIF3 is Icom's
  **sub CPU**. The early notes and the model files have them the other way round
  (`ic9700_subcpu.c` models the DV DSP). The version dialogs settle it: a wrong version from the
  RSPI0 unit raises "DV DSP firmware version is different".
- **VOX feedback (IC-7300) — resolved.** The DSP reports a VOX trip in **C0 byte 0 bit 5** (bit 4
  is anti-VOX), keying TX through `0x203def54 → 0x2006c698 → 0x203904c8 → 0x20065580`. An earlier
  lead (reply word `+7` bit 7 → `0x203df1ce`) turned out to be the ADC overflow status read by
  CI-V `15 07`, not VOX (**confirmed (static + emulator)**).
- **IC-7300 slots C3 and C4 — resolved.** C3 is written at `0x1180ddac` in CW/CW-R only and carries
  the AUTO TUNE tone offset (signed Hz in bits 9..0, a level flag in bit 15); C4 is the
  gain-measurement state word for the `0x6b` Total Gain service adjust (`0x118185d0`), not a
  counter (**confirmed (static + emulator)**).
- **IC-7610 (narrowed).** Earlier versions of this page said channel, framing and command set
  were unknown. The channels and word framing are traced statically (SCIF1 and RSPI3, above);
  what each command word does inside the FPGA is still unknown.
- **A CPU-side parameter table (IC-7300, HB-7300; table confirmed, opcodes open, 23 Nov
  2026).** VK3TR's HB-7300 (`docs/dsp-interface.md`) describes, in 1.42, a setter
  (`0x20046bf0`) that looks a parameter up in a 25-entry table at `0x20199fb0`, stores the value
  in a block of shadow bytes at `0x203de732`–`0x203de74c` and queues a DSP command. The 7300
  Emulator session has confirmed the table and the setter statically (IC-7300 session test
  results, 23 Nov 2026, H8). The setter maps the command through `0x200463d4` and refuses an
  index of `0x1a` or more: 26 slots with slot 0 unused, so 25 entries. Entry *n* is at
  `0x20199fb0 + n × 0x1c`, 28 bytes: the target address at `+0`, the type at `+4` (byte or
  half-word), the lower limit at `+0xc` and the upper at `+0x10`. On success it calls
  `0x20045f64` to queue the command. The targets are the shadow bytes `0x203de732`–`0x203de74c`,
  as HB-7300 says. HB-7300's "apply routine" is not among the fields the session read; the
  queueing call is common to all entries. In 1.41 the table is elsewhere. **No entry carries a
  link opcode**, so which opcode in the table above each entry ends up sending can only be
  inferred, not read off; settling it needs the one-control-at-a-time emulator sweep, which has
  not been run. HB-7300's first conclusion, that no audio reaches the main CPU, it has itself
  withdrawn in favour of the DX_REC and DX_FMT streams above (`docs/rx-signal-access.md`).
- **Is the IC-7300's USB receive audio squelched? (resolved 23 Nov 2026.)** icom-emu's README
  described the emulated USB codec as following "neither the AF knob nor the squelch, as on the
  radio" (`machines/ic7300/README.md:525-528`, commit `128e004`), while its own DSP note lists
  squelch against stream A as open. The README was corrected at `0ee6d99`: the AF independence
  rests on zarthur's capture, and ignoring the squelch is the emulator's choice, not a
  measurement. So there is no disagreement left; whether stream A is ahead of the squelch on a
  real radio is still **unknown**.

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| IC-7300 firmware reads DX_REC as 2 × 32-bit slots, 24-bit left-justified, 36 samples per 750 µs (48 kHz); audio scope and recorder use the same words; DX_FMT left feeds the RTTY tuning scope and CTCSS detector | IC-7300 emulator run, 23 Nov 2026 (relayed to this project) | confirmed (emulator) |
| An outside FT8 decoder decoded 16 real messages from DX_REC audio in one emulator trial; a second trial decoded none (cause open) | IC-7300 emulator run, 23 Nov 2026 (relayed to this project) | confirmed (emulator) for trial 1; trial 2 unknown |
| C5517 boot modes latched from EM_A[18:15] or GP[24:21] | Texas Instruments, *TMS320C5517 Fixed-Point Digital Signal Processor* datasheet, SPRS727C (Apr 2014), Table 6-33, pp. 183–184 | confirmed |
| IC-9700 public DV DSP versions (1.01 → 1.10) | Icom America IC-9700 firmware pages | confirmed (official web pages; copies not held) |
| IC-9700 DV-DSP image carries dotted version strings, not an 8-digit tag | IC-9700 session test results, 22 Nov 2026, claim 24 | confirmed (static) |
| IC-7610 DSP processing inside the FPGA; RF-FPGA block diagram | Icom, *IC-7610 Technical Report* Vol. 3 (Jul 2018), Fig. 02-04, p. 6; Vol. 2 (May 2018), Fig. 01-06 | confirmed |
| IC-7300 CPU pins, DSPCK/DSPR on FPGA pins Y1/AA1, series resistors | IC-7300 Service Manual (S-15218XZ-C1), PDF pages 64, 66, 68 | confirmed |
| IC-7300 DSP pin numbers 162, 175, 176, 146 | icom-emu `notes/ic7300-signal-chain.md:104-135` (jeskko; checked in commit `75524bf`); TI TMS320C6745 datasheet SPRS377F, PTP package pin table; IC-7300 Service Manual (S-15218XZ-C1), PDF page 66 | confirmed |
| McASP1 as clock slave, bit reversal, one word per frame | icom-emu `notes/dsp-protocol.md:51-62` (bit reversal, one word per frame), `:253-256` (clock slave); `machines/ic7300/hw/dsp.c:50-110` | confirmed (both ends' code) |
| Reply slots and priorities, coalescing, default handler | `notes/dsp-protocol.md:64-104`, `:105-155` | confirmed (DSP code) |
| Two-frame latency; 42 command words per boot | `notes/dsp-protocol.md:203-233` | confirmed (CPU code + emulator) |
| Receive-setting fields (†) | `notes/dsp-protocol.md:484-508`; IC-7300 session handover, 22 Nov 2026, §2 | confirmed (CI-V sweep against the radio's numbers) |
| Transmit, keying, announcer fields | `notes/dsp-protocol.md:460-483` | confirmed (live trace) |
| Mode codes on `0x22`; frequency words | `notes/dsp-protocol.md:423-459`; `notes/civ-dsp-fpga-catalogue.md` | confirmed (emulator) |
| Identity query and records | `notes/dsp-protocol.md:156-172` | confirmed (DSP code); record 1 half 1 inferred |
| AIS boot, flash map, flash commands, FPGA streamed by the DSP | `notes/dsp-protocol.md:28-50`, `:174-201` | confirmed (static) |
| IC902 on the DSP's SPI0/boot pins; `DRESD` release at boot | `notes/multi-cpu-images.md:88-96`, `:132-139`; `notes/ic7300-signal-chain.md:186-196` | confirmed |
| Updates sent over SCIF5 in verified pages | `notes/multi-cpu-images.md:98-106`; `notes/firmware-update.md:41-60` | confirmed (static + Icom's dialogs) |
| DSP Data is the announcer's ADPCM | `notes/dsp-protocol.md:174-201`, `:460-483` | confirmed (DSP code + emulator) |
| Audio framing and channels | `notes/dsp-protocol.md:283-366` | confirmed (both ends) |
| RTTY bit on `RTD`, decoded by the CPU | `notes/dsp-protocol.md:367-422` | confirmed (static + emulator) |
| IC-705 RSPI3 transport, P7_6, identity, classes | icom-emu `machines/ic705/notes/bring-up.md:133-139`, `:241-261`; `machines/ic705/hw/dspfpga.c:1-25` | confirmed (emulator) |
| IC-705 opcodes `0x00`, `0x13`, `0x12`, `0x30`, `0x58`, `0x11` | `machines/ic705/notes/bring-up.md:241-250`, `:350-366`; IC-705 session handover, 22 Nov 2026, §5 | confirmed (emulator) |
| IC-705 IF-DSP slave boot | `machines/ic705/notes/bring-up.md:186-193`; IC-705 session handover, 22 Nov 2026, §1 | confirmed (emulator) |
| IC-705 nets DSPCK/DSPCS/DSPR/DSPX, RBT_*_IF, RBT_*_DV, DSP_* | IC-705 Service Manual, May 2021 addendum, IF-DSP sheet (PDF page 41), FPGA sheet (PDF page 43), DV-DSP sheet (PDF page 44), CPU sheet (PDF page 45), block diagram (PDF page 167) | confirmed |
| IC-705 IF DSP is a SHARC, DV DSP a C5517 | IC-705 SM, PDF pages 41, 44 | confirmed |
| DV DSP framing, length table, request line (IC-9700) | icom-emu `machines/ic9700/notes/bring-up.md:153-218`; IC-9700 session handover, 22 Nov 2026, §1 | confirmed (emulator) |
| IC-9700 DV DSP start-up: reset release, unprompted 22-byte status (op `0x00`) then `04 02 00 00`; no request frame; DMA recipe (ch13 RX, ch14 TX, DMARS6 upper `0x0122`, DMARS7 `0x0121`, SPCR `0xe8`, stop CHCTRL `0x62`); PIO only for length dummies | traced execution of E1.50 with Icom's DSP image, 11 Dec 2026; request values decoded with Renesas RZ/A1H hardware manual R01UH0403EJ0700 Rev. 7.00, Table 9.4, p. 9-39 | confirmed (static) |
| IC-9700 RSPI0 DMA count = each frame's own length (`0x16`, 9, `0x13`, `0x0d`, 4), not 45; dummies always `0xFF`; SPDR = `0xFF` only for the PIO length read of a DSP-initiated frame (`0x2020bd38`), never before the CPU's own frames (`0x2020c594`) | traced execution of E1.50 with Icom's DSP image, 12 Dec 2026 | confirmed (static) |
| Op `0x01` FM to a DSP already in FM gets no reply | a reading of the DSP's code, 12 Dec 2026; not replayed | inferred |
| Stock waits 9.27 ms after DSP_PD falls before clocking the DSP | traced execution of E1.50, 12 Dec 2026 | confirmed (static); the time is the model's |
| DV DSP framing (IC-705) | `machines/ic705/notes/bring-up.md:148-151`; IC-705 session handover, 22 Nov 2026, §1 | confirmed (emulator) |
| IC-9700 DV DSP nets | IC-9700 Service Manual, March 2019, main CPU sheet (PDF page 74), DV-DSP sheet (PDF page 76) | confirmed |
| IC-9700 unit naming | IC-9700 session handover, 22 Nov 2026, §5; `machines/ic9700/notes/bring-up.md:369-388` | confirmed |
| IC-9700 has no IF DSP; processing in the Cyclone V | IC-9700 SM, parts list (PDF page 22); internal reverse-engineering notes | confirmed (parts); inferred (where the processing is) |
| IC-9700 FM→FM-D sends nothing | `machines/ic9700/notes/bring-up.md:357-368` | confirmed (emulator) |
| IC-9700 audio: within the 96 kHz I²S frame, SSIF1/SSIF3 use odd words only, SSIF5 even words only; SSIF3 frame rate 96 kHz | a real IC-9700 (E1.50), 2 Dec 2026 (OpenHamShack) | confirmed (radio) |
| IC-7610 has no DSP chip; DSP nets to IC8901 | IC-7610 Service Manual, parts list, MAIN unit (PDF page 19); block diagram (PDF page 77); MAIN 5/11 CPU sheet (PDF page 88); RF-FPGA sheets (PDF pages 93, 94) | confirmed (nets); inferred (protocol) |
| IC-7300 RF POWER reaches the PA as `POCV` on IC121, not over the DSP link | IC-7300 Service Manual (S-15218XZ-C1), PDF pages 63, 69; icom-emu `machines/ic7300/hw/dsp.c` (commit `6d949f6`) | confirmed (schematic + emulator) |
| IC-7300 DCSX/DCSR/FPSX nets | IC-7300 Service Manual (S-15218XZ-C1), PDF pages 64 (P8_12, P8_13, P8_14), 66 (DSP side, through R906/R907), 68 (FPGA side) | confirmed |
| Version-tag format | the four tags above: `notes/dsp-protocol.md:156-201`; `machines/ic9700/notes/firmware-versions-diff.md:58-60`; public versions from `notes/multi-cpu-images.md:54-60` and internal reverse-engineering notes | confirmed for these four; inferred elsewhere |
| IC-7300 CPU-side DSP parameter table (`0x20046bf0`, `0x20199fb0`, shadow bytes `0x203de732`–`0x203de74c`) | HB-7300 `docs/dsp-interface.md` | reported (HB-7300); since confirmed (next row) |
| The table: 25 entries of 28 bytes (target, type, low, high), index refused from `0x1a`, queued through `0x20045f64`; targets `0x203de732`–`0x203de74c`; no opcode per entry | IC-7300 session test results, 23 Nov 2026, H8 | confirmed (static); the opcode for each entry unknown |
| CPU extraction keeps alternate 96 kHz frames (upper 16 bits); about 48,000 samples/s on a real radio; recorder takes every sixth sample of stream A at unity gain; stream B zero in receive; stream A non-zero at minimum AF | zarthur `research/native-receive-interface.md`, `native-receive-target-capture.md`, `native-receive-v2-target-capture.md` (commit `2a29126`; captures 29 Sep and 1 Oct 2026) | reported (zarthur, radio); the extraction reported (zarthur), static |
| Emulator's SSIF0 model agrees with zarthur's captures (layout, A receive, B zero, recorder); emulated USB codec now a pre-AF tap of A; A unchanged at AF 0/128/255 on the emulator | icom-emu `notes/dsp-protocol.md:525-554` (commit `128e004`); `machines/ic7300/README.md:494-496`, `:525-528` | confirmed (emulator), about the emulator only; no new evidence about the radio |
| Squelch, RF gain, AGC against A; repeat or interpolate; B with a live mic or T-REC; ACC/USB AF Output Level scaling and the codec in TX | the same note, "Still open" | unknown |

Credits: the CPU-side parameter table is reported from VK3TR's HB-7300 (no licence; paraphrased
only; see [../../SOURCES.md](../../SOURCES.md)), and confirmed by the 7300 Emulator session. The
real-radio receive captures are zarthur's (`ic-7300_firmware`, MIT); the comparison of the
emulator's model with them is the 7300 Emulator session's. The IC-7300 link, from both ends, is jeskko's work and the 7300 Emulator session's
(icom-emu `notes/`, MIT). The IC-705 and IC-9700 links are the 705 and 9700 Emulator sessions'.
The IC-9700 FPGA-centred reading comes from the IC-9700 DMR desk study, built on SQ6EMM's
decoder. The IC-705 board identification
follows BI1BIF's `HARDWARE.md`. Chip references and nets are from Icom's service manuals, cited
by page.
