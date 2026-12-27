# Main CPU ↔ FPGA: configuration and the runtime link

Each radio has at least one FPGA between the antenna and the main CPU. It takes the ADC
samples, mixes and filters them down, and feeds the band scope and the audio path. An FPGA
loses its configuration at power-off, so something must load it at every boot, and something
must talk to it once it runs. Both are done differently on each of the four radios, which is
why this page is mostly comparison tables. On the IC-7300 the main CPU never configures the
FPGA: the DSP does, from its own flash, and the CPU's only runtime link is a small SPI
protocol for the band scope. The IC-9700 configures its Cyclone V itself, from a second flash,
through a small Lattice CPLD, and then reads FPGA registers as memory and writes them by
bit-banging a serial bus with DMA. The IC-705 configures its Cyclone 10 by letting the FPGA
eavesdrop on the CPU's own reads of the configuration flash. The IC-7610 has two FPGAs: a
Lattice MachXO2 "COMM FPGA" that sits on the CPU's external bus and joins the two CPUs, and an
Arria V GX "RF-FPGA" that does the receivers' work and is loaded through the MachXO2. Only the
IC-9700's bitstream has been opened: it decodes completely with open-source tools, its memories
hold the radio's NCO, filter and log tables, and it carries two small soft CPUs whose code is what
the later FPGA updates changed. The other three are still closed.

See also: [dsp-protocol.md](dsp-protocol.md), [multi-cpu-images.md](multi-cpu-images.md)
(where the bitstreams come from), [../hardware/peripheral-map.md](../hardware/peripheral-map.md)
(channels, DMA, pins), [../hardware/flash-eeprom.md](../hardware/flash-eeprom.md) (the
configuration flashes), [../firmware/boot-chain.md](../firmware/boot-chain.md).

## The parts

| | IC-7300 | IC-9700 | IC-705 | IC-7610 |
|---|---|---|---|---|
| Main FPGA | IC1351 Intel Cyclone IV E `EP4CE55F23I7N` | IC7601 Intel Cyclone V E `5CEFA9F23I7N` (the bitstream is built for `5CEFA9F23I7`, the same device) | IC521 Intel Cyclone 10 LP `10CL025` | IC8901 Intel **Arria V GX** `5AGXMA3D4F27I5N` ("RF-FPGA") |
| Glue logic | none | IC301 Lattice `LCMXO256C` CPLD on CS2 | none | IC5001 Lattice **MachXO2-1200** `LCMXO21200UHC4FTG256C` ("COMM FPGA") on CS1–CS3 |
| Configuration flash | the DSP's flash IC902, from `0x100000` | IC331 S25FL127S (16 MiB) | IC553 IS25LP016D (2 MiB) | an external flash, per Icom; IC9651 S25FL127S (16 MiB), wired only to IC5001 |
| Who configures it | the DSP (C6745), at every boot | the main CPU, through the CPLD | the main CPU's flash read, passively | IC5001, serially from IC9651, at power-up (nets confirmed) |
| Configuration scheme | passive serial from the DSP, inferred from the pins: nCONFIG, nSTATUS and CONF_DONE on the DSP's `CFG`, `STAT`, `DONE`; DCLK and DATA0 on the SPI clock and data (`SPCK`, `SPDO`) the DSP shares with IC902 (service manual, PDF pages 66, 68) | Altera handshake through CPLD registers | Altera passive serial | MSEL strapped 1-0-0-0-1, nCE grounded; handshake and DCLK/DATA0 on the `RBT_*` nets to IC5001; passive serial (inferred from MSEL) |
| Runtime register path | RSPI2: a 7-byte register image and a sweep read | reads: CS1 window; writes: a serial bus bit-banged by DMA on GPIO port 10 | none direct known; the scope comes on SSIF3 right | synchronous SCIF1 (`0xe8007800`): every command word, for either receiver, from sender `0x2009e358`, the receiver picked by strobe P2_9 (MAIN) or P2_11 (SUB); MAIN's replies on SCIF1, SUB's four-byte replies on SCIF0, which sends nothing (confirmed (static); SCIF0's silence confirmed (emulator)); RSPI3 range writes |
| Band-scope data | RSPI2, 475 bytes per sweep by DMA | CS1 scope units, 475 points by DMA | SSIF3 right slot, 475 points per frame | RSPI3 (`0xe800e000`): scope control as 8 bytes per receiver (confirmed (emulator)), 689-byte rows by DMA (confirmed (static)) |
| ADC, DAC | IC1261/IC1301 "RF ADC", part not named in the service manual (no order number; drawn as a blank box); IC1331 ISL5857IAZ DAC, clocked by the FPGA's 124.032 MHz `DACLK` through crystal filter FI1221 (service manual, PDF pages 22, 60, 67) | IC7501 LTC2156-14 ADC, IC7201 DAC3482 DAC | | IC8201, IC8701 LTC2208 ADCs (two receivers), IC9101 ISL5961 DAC |
| Version checked | via the DSP (identity record 1) | CS1 `+0x7f0` ("3.27") | via the IF DSP (identity records, inferred) | SCIF1 identity reply (`f0333338`, "3.38") compared with `3.38` by `0x20044a38` at boot; four spaces also passes (confirmed (static); confirmed (emulator)) |

## IC-7300: configured by the DSP, a scope-only SPI link

**Configuration.** The bitstream is the third component of the update container (about
860 KB, compressed by Altera's own scheme). It never reaches the main CPU's flash. The DSP
writes it to its own flash IC902 at `0x100000` (an 8-byte version tag, then the bitstream), and
at every boot the DSP program reads the tag and streams the bitstream into the FPGA. The FPGA
sheet's CFG/STAT/DONE nets are the configuration handshake, and the bitstream travels on the
same SPI clock and data lines that connect the DSP to IC902 (service manual, PDF pages 66, 68).
The service manual's circuit description says the same in its own words: the FPGA's program "is
written in the external EEPROM, and loaded when the transceiver power is turned ON" (PDF
page 14). The main CPU learns the FPGA's
version only second-hand: the FPGA reports it in-band to the DSP, which answers the CPU's
identity query for record 1 (see [dsp-protocol.md](dsp-protocol.md)).

**Runtime link.** The CPU talks to the FPGA only for the band scope, on RSPI2 (nets SCPCK P8_3,
SCPSS P8_4, SCPR P8_5, SCPX P8_6; 8-bit, MSB first, mode 0, slave select active high). There are
two transactions.

*Register write.* The CPU keeps a 7-byte image of what the FPGA should be doing, rebuilt every
tick, and sends only the changed registers as one frame: `[first register index][bytes up to the
last changed register]`. Frames go out only between sweeps.

| Register | Bytes | Content |
|---|---|---|
| 0 | 1 | flags: bit 7 scope source select, bit 2 a one-shot **resync** pulse (on a mode, band or span change, or after 3 s without a sweep), bit 0 TX inhibit, others not decoded |
| 1–3 | 3 | signed 24-bit offset of the scope centre from the VFO, in Hz (+1500 in USB, −1500 in LSB in centre mode); the FPGA can reach ±1.01 MHz, and the CPU shifts the samples itself beyond that |
| 4–5 | 2 | half-span in 50 Hz units (±25 kHz is `0x01f4`) |
| 6 | 1 | a sequence number in the high nibble, bumped for every new configuration |

*Sweep read.* The CPU sends `0x90`, discards the byte clocked in with it, sends a dummy and
reads a one-byte header, then reads 475 amplitude bytes by DMA (channel 1 receive, channel 2
sending dummy bytes). **The header is the whole handshake.** Its high nibble echoes the
configuration sequence number the sweep was taken with, so sweeps from an older configuration
are rejected. Its low nibble is a free-running sweep counter that must change between accepted
sweeps; an unchanged counter means "no new sweep". There is no length and no checksum. The CPU
asks on every main-loop pass, so the sweep rate is the FPGA's choice.

Each raw sample becomes a display level by `clamp(raw + 2·ref_dB − 40, 0, 160)`: half a dB per
count, with raw 40–200 filling the display at reference level 0. Speed, averaging, hold, VBW
and edge settings never reach the FPGA; the CPU does them.

The FPGA also clocks both I²S audio links and carries the speaker and AGC audio from the DSP to
the DACs, without the CPU's involvement. Two more CPU pins run to the FPGA (FPDX P8_11, FPSX
P8_14), and DSPCK and DSPR reach FPGA pins too; no driver for FPDX or FPSX has been found.

## IC-9700: configured by the main CPU through a CPLD

**Configuration.** The bitstream lives in IC331, a second S25FL127S, together with the DV DSP's
images: an 8-byte version tag at `0xffff8`, then the image from `0x100000` to `0x8d455c` (8,209,756 bytes). It is
an ordinary compressed Raw Binary File (`.rbf`) as Quartus writes it, except that **every byte
is bit-reversed**; reversed back, it has a normal RBF header. That is the order the configuration
Altera's serial configuration takes each byte least significant bit first, so the usual reason
for storing it reversed is a path that shifts bytes out most significant bit first, which spares
the loader a per-byte swap (inferred; the loader's code has not been checked for one). What
the bitstream contains is described below, under "What the bitstreams have in common".

The IC-9700's image (FPGA 3.27) decodes with **no unknown bits, so it is not encrypted**; its only
non-default Quartus option is `JTAG_ID` `19ddaf04` (compression on, `IDCODE` 14, and both
`CRC_ERROR_DETECTION_EN` and `INTERNAL_SCRUBBING` off, so there is no background error checking).
The design uses **8 MLABs as writable RAM**, which Quartus excludes from the bitstream's EDCRC
words. The open-source Mistral project round-trips the image to a configuration-identical result,
and byte-identical once the EDCRCs are taken from a save with those 8 MLABs zeroed, so a one-word
M10K edit changes only its own frame — the image is editable and re-packable (though any fabric
change is a full image, not a partial reconfiguration — see "No partial reconfiguration" below).
No radio has been shown to accept a modified image (OpenHamShack project, 30 Nov 2026,
internal analysis notes). The main CPU reads it
through its second SPI multi-I/O controller, SPIBSC1 (`0x3fefb000`), and pushes it into the
FPGA through IC301, a Lattice MachXO CPLD on CS2 (`0x08000000`). The CPLD's registers are 8-bit,
on even addresses:

| CS2 offset | Bit | Function |
|---|---|---|
| `+0x0` | 0, 1, 2 | bands in use: one bit each for 2 m, 70 cm and 23 cm, set for every band MAIN or SUB is on (not FPGA) |
| `+0x0` | 3 | DSP_PD, the DV DSP's sleep/wake line: 1 lets the DSP sleep, a falling edge wakes it (not FPGA; see [dsp-protocol.md](dsp-protocol.md)) |
| `+0x0` | 4 | clear only while keyed |
| `+0x0` | 5 | the DV DSP's reset release (0 holds it in reset) |
| `+0x2` | 0 | nCONFIG |
| `+0x8` | 4, 5, 3 | nSTATUS, CONF_DONE, and a final-ready bit made inside the CPLD (stock's "INIT_DONE"; not the FPGA's INIT_DONE pin, below) |
| `+0xa` | 1 | the DV DSP's request line (not FPGA; see [dsp-protocol.md](dsp-protocol.md)) |
| `+0xc` | 7 | gives the main CPU access to the configuration flash IC331 |
| `+0xc` | 6 | data phase: the CPLD streams IC331 into the FPGA |
| `+0xe` | | chip select for the port-10 serial bus (below) |

The `+0x0` rows and the `+0xc` bit 7 row are **confirmed (static)**, observed by traced execution
of E1.50 (11 Dec 2026). The register idles at `0x39` on 2 m, `0x3a` on 70 cm and `0x3c` on 23 cm,
and at `0x3b` with MAIN and SUB on 2 m and 70 cm. A band change passes through a value with no
band bit (`0x38`) or with both. A real radio read `0x39` on 2 m (**confirmed (radio)**, 10 Dec
2026; [../../ic9700/signal-chain.md](../../ic9700/signal-chain.md)), which agrees. Stock rewrites
`+0x0` from a RAM shadow on every 0.5 ms tick, from several writers, one of them a
read-modify-write of the shadow. While stock runs, a value written to `+0x0` from outside is
therefore overwritten within 0.5 ms. During FPGA load stock pulses `+0xc` bit 7 and then bit 6,
which matches the CPLD mux described in
[../../ic9700/hardware-reference.md](../../ic9700/hardware-reference.md) (`Cc[7]`, `Cc[6]`). The
order in which the CPLD's registers come up at power-on is given there too.

The sequence is Altera's: wait for nSTATUS high, pull nCONFIG low, wait for nSTATUS low, release,
wait for nSTATUS high, set the data phase, stream 2,500 chunks until CONF_DONE, then wait for
the `+0x8` bit 3 final-ready flag, which stock treats as INIT_DONE. A tick counter gives up after
30. The service manual names the boot bus `RBT_*`: the CPU sheet carries RBT_CLK/CS/DI/DO, the
CPLD sheet adds RBT_CFG/ST/BT and the flash lines `RFL_*` to IC331, and the FPGA sheet takes
RBT_CFG/ST/BT/CLK/DI on its configuration pins.

That flag is not the FPGA's INIT_DONE pin. On the FPGA sheet (IC-9700 Service Manual, sheet
10-11, PDF page 84) ball T18, INIT_DONE, is a no-connect, as is T17, CRC_ERROR (**confirmed
(manual)**). On the CPLD sheet (sheet 10-2, PDF page 75) the only configuration lines between the
FPGA and the CPLD are RBT_CFG, RBT_ST and RBT_BT (nCONFIG, nSTATUS, CONF_DONE); the CPLD's other
lines to the FPGA are HSK1, RTAD, RTBD, RZ_RSV1, RZ_RSV2 and CPLD_WAIT (**confirmed (manual)**).
So bit 3 is made inside the CPLD from a source that is **unknown**: one of those user lines, a
delay after CONF_DONE, or something else in its logic, which cannot be read. That
IC331 hangs off the CPLD's `RFL_*` lines rather than the CPU's is why SQ6EMM places it "on the
DSP/CPLD side"; the CPU reaches it through the CPLD.

**Reading the FPGA.** The FPGA's 16-bit data bus is on CS1 (`0x04000000`; nets RZ_CS1 and
RZ_D0–D15 on the FPGA sheet). The firmware first reads `+0x7ec` and requires the ASCII text
"Icom"; if it is absent it marks the FPGA missing and never reads it again. `+0x7f0` holds the
version: bytes 2, 1, 0 are three ASCII digits ("3", "2", "7") and bits 24–27 a two-digit
number after them. The rest of the window:

- register blocks at `+0x400`–`+0x454`, `+0x480`–`+0x490`, `+0x500`–`+0x520`, `+0x600`,
  `+0x738`/`+0x73c` and `+0xc00`–`+0xc0c`, written at start-up; the CPU keeps a shadow refreshed
  by a job queue, reading `0x04000400 + group·0x40 + 0x340` onwards;
- `+0x738`: a **per-receiver audio gate and processing mute**, one byte per receiver: bit 0 is MAIN's audio
  gate and bit 1 MAIN's processing mute; bit 8 is SUB's audio gate and bit 9 SUB's processing mute.
  The only reader is the system Nios II, routine `0x01006e6c`, which checks the register on every pass,
  apart from the `+0x73c` commit. A change of a mute bit calls the per-receiver routine `0x01007e24`,
  which stops that receiver's signal-meter count, freezes its noise-squelch readings, clears its gains
  and resets its mode state. Nothing on that path touches the other receiver, the speaker routing
  (`+0x684`/`+0x6c4`) or the scope (**confirmed (static)**, stock code read and traced, 10 Dec 2026).
  Stock sets the gate bit from its squelch decision: across 402 traced RF/SQL settings of stock E1.50,
  every squelch opening wrote bit 0 = 1, FM included (**confirmed (static)**). A dynamic trace of stock E1.50 (10 Dec 2026)
  agrees: in FM, opening the squelch moved the register to `0x201` and closing it moved it back to
  `0x200`, twice, each about 1.7 s after the command. In the same trace, bit 9 stayed set for the whole
  run with SUB off. With dual watch on it cleared after boot, and then pulsed only on a SUB retune,
  a SUB select (CI-V `07 D0`/`07 D1`) or a SUB mode change, never on MAIN-only activity (**confirmed
  (static)**, by traced execution). On the main CPU, every `+0x738`/`+0x73c` store goes through one
  queued CS1 store helper at `0x200fc5ec`, drained from the interrupt at `0x200fc62c`. The
  per-receiver decision is made in `0x200feb78(r)` and `0x200fe67c`. On the radio, MAIN
  became audible only once bit 0 was opened (OpenHamShack, 2 Dec 2026), which agrees. Bit 8 as SUB's
  gate is traced but not yet tested on the radio. With SUB off, stock keeps bit 9 set: it writes
  `0 → 2 → 0x202 → 0x200` about 18.6 s after boot, mutes MAIN's processing (bit 1) during a
  transmission, and returns to `0x200` on unkey. (Disputed, 16 Dec 2026: transmit traces taken with
  SUB on show key-up closing only the audio gate, bit 0, and bit 1 pulsed for 7–45 ms during the
  unkey's receive restore. Which behaviour holds may depend on SUB being on or off; see
  [../ic9700/firmware-implementation.md](../../ic9700/firmware-implementation.md), "Transmit".) With dual watch on, the same boot sequence clears
  bit 9 once SUB starts, and band changes use only `0x3`/`0x1`; mode changes pulse the mute bit, as
  `0x201`/`0x203` (**confirmed (static)**). A SUB mode change pulses SUB's bit 9 the same way,
  `0x100` → `0x300` → `0x100` for SUB USB, mirroring MAIN's bit-1 pulse (**confirmed (static)**,
  observed by traced execution of E1.50, 11 Dec 2026). On a real radio (E1.50, 10 Dec 2026) the firmware's RAM
  shadow of the register held `0x200` after stock had run (**confirmed (radio)** for the shadow); the
  live register was not read in stock's state. **Corrected 10 Dec 2026:** earlier editions called this
  "mode and transmit, bit 0 set in SSB, cleared in FM". The traces behind that had the squelch closed,
  so FM's gate read 0 while unsquelched SSB read 1;
  The routine `0x01007e24` also writes shared common/TX register blocks that are not yet itemised, so
  "the mute bits touch nothing on the transmit side" is not proven. An older reading that bits 1 and
  9 "route MAIN's and SUB's transmit audio" is refuted: the routine calls no DAC, output-pin or tone
  routine, and the ARM code that sets these bits never checks TX (**confirmed (static)**, 10 Dec 2026);
- `+0x400`/`+0x500` (MAIN/SUB), the receiver state word, a parameter word committed through
  `+0x73c`: bit 23 = this receiver is transmitting, bit 22 = receive/meter enable, bit 8 = AGC. The receive
  rest value is `0x00400100`; key-up writes `0x00000100` and then `0x00800100` (**confirmed (static)**);
- `+0x404`/`+0x504` (MAIN/SUB), a parameter word committed through `+0x73c` and handled by Nios
  `0x01003f30`. Bit 19 copies the receiver's `+0x738` processing-mute bit into the receiver reset
  helper `0x01007ca8`. On a mode change that crosses between FM-type and SSB/CW-type demodulation,
  stock pulses it as a reset hold: it sets the mute, commits the new mode words, raises bit 19
  (`0x88000`), releases the mute, then drops bit 19 (`0x8000`), committing at each step. USB↔LSB,
  USB→CW and CW→USB have no pulse. With SUB off, stock leaves `+0x504` at `0x00080010`. Bit 15 is
  set when the receiver is on the operating band and not in CW, and drives an audio route, not
  keying. Bit 18 drives a physical output pin, of unknown purpose (**confirmed (static)**). A
  replacement that skips the pulse still receives SSB on the radio. On 10 Dec 2026 an OpenHamShack
  image switched MAIN from FM to USB on a real IC-9700, writing stock's mode words in stock's order
  but without the `+0x738` mute or the bit-19 pulse, and received the 2 m beacon cleanly by ear
  (**confirmed (radio)**, one switch). A stale demodulator state across FM↔SSB/CW changes is still
  possible, but did not show in that switch (**inferred**);
- spectrum-scope units at `+0x800` (MAIN) and `+0xc00` (SUB, inferred). The CPU writes a request
  at `+0xc`, waits for its echo in the status word at `+0x10`, then DMA channel 1 reads 475
  points from `+0x40`.

The 8 KB window's quarters are now mapped (OpenHamShack project, 30 Nov 2026 (inverter-aware netlist decode)): `+0x400`–`+0x7FF` is mailbox X
(the system soft CPU's parameter/status RAM, holding the register blocks above), `+0x800`–`+0xFFF`
is mailbox R2 (the DSP soft CPU's scope interface), `+0x000`–`+0x3FF` is **ARM scratch RAM**
(resolved — read back by the one-shot bulk DMA, the ARM's `+8`/`+4` writes there scratch markers
not Nios commands/acks; OpenHamShack project, 30 Nov 2026) and
`+0x1000`–`+0x1FFF` is unassigned. See [../../ic9700/firmware.md](../../ic9700/firmware.md).

**Writing the FPGA.** There are two write paths. The mailbox-X parameter words (`+0x400`–`+0x7ff`:
`+0x420`, `+0x440`, `+0x444`, `+0x448`, `+0x620`, `+0x738`, `+0x73c` and the rest) are ordinary CPU
stores over CS1, as the parameter protocol above needs; stock also stores to the scratch quarter
(`+0x008`) at boot. Traced execution of E1.50 shows stock storing to 68 distinct CS1 addresses
(**confirmed (static)**, 11 Dec 2026), and the radio reads back ARM-written mailbox values
([../../ic9700/firmware.md](../../ic9700/firmware.md)). What does not go over CS1 is the FPGA
fabric's own control registers and the other chips on the serial bus. For those the CPU queues
words, then DMA channel 10 plays a table of 32-bit words into GPIO port 10's set/reset register
(PSR10), paced by a timer: a serial bus bit-banged by DMA. The CPLD's `+0xe` selects which chip on
that bus is addressed. On the CPU sheet (IC-9700 Service Manual, sheet 10-1, PDF page 74) the
bus is `MCK` = P10_12 (ball E21) and `MDAT` = P10_13 (ball F20), with `DX_REC` on P10_14 and
`RZ_STB` on P10_15 (**confirmed (manual)**, reading the port labels as sitting one row below the
net names). `RZ_STB` goes into the CPLD IC301, which drives the three strobes `MSTB`, `PASTB` and
`DSTB` (CPLD sheet, PDF page 75), so the `+0xe` select most likely chooses which strobe `RZ_STB`
is passed to (**inferred**; the CPLD's logic cannot be read). **Corrected 11 Dec 2026:** earlier editions said "writes do not go over CS1",
an over-reading of the structural finding that the FPGA takes writes on WE1 only; that finding
stands, but it does not stop the CPU writing the mailbox.

The pacing timer is **MTU2 channel 2's compare A**, not channel 0's compare F as earlier editions
said (**resolved 11 Dec 2026**). DMARS5 gives DMA channel 10 the request value `0x004b`, which
Renesas's request table decodes as TGIA_2, MTU2 channel 2 compare A (RZ/A1H hardware manual
R01UH0403EJ0700 Rev. 7.00, Table 9.4, p. 9-35). Channel 2 is set to clear on TGRA with TGRA_2 =
12, so it fires every 13 P0φ counts (about 406 ns), with its compare-A request enabled; stock sets
TSTR bit 2 before every port-10 burst and clears it after. Channel 0 has TGRF written once and its
interrupt enables left at 0 (**confirmed (static)**, observed by traced execution of E1.50,
11 Dec 2026). The FPGA and CPLD sheets also carry a serial group FP_CLK, FP_TXD, FP_STB, but it
is not the port-10 bus: on the CPLD and sub-CPU sheet (IC-9700 Service Manual, PDF page 75) the
three leave IC311, the sub CPU, on its pins 31, 30 and 29, and run to the FPGA sheet MAIN 12/13
(**confirmed (manual)**). Corrected 25 Dec 2026: earlier versions inferred from the names that
this group was the port-10 bus. What the sub CPU sends the FPGA on it is **unknown**, as on the
IC-705. The port-10 bus reaches several chips: a transmit key-up sends words such as `0x20`, `0x2487` and `0x164`
with different chip selects. (`0x2487` is a select-1 word from the emulator's modelled speaker
and SUB state; traced stock keyed on 2 m with SUB off sends `0x208c`. See
[../../ic9700/firmware-implementation.md](../../ic9700/firmware-implementation.md), "How select-1's
low byte is built".)

**Audio.** The FPGA is the I²S master for all of SSIF0, 1, 3, 4 and 5 at 96 kHz frames. SSIF1
receive carries MAIN and SUB audio in slots 0 and 1; SSIF0 transmit slot 0 carries modulation.

**A runtime SPI master on IC331.** The service-manual net names frame the `RBT_*` balls as the
configuration/boot path above, but the structural FPGA trace adds a second use of them. After
configuration the FPGA drives H8 = RBT_CLK (an output), G6 = RBT_CS and H6 = RBT_DO, and reads
G8 = RBT_DI, as an **SPI master on IC331**, loading what it reads into otherwise uninitialised
M10K in the system clock domain. So at run time the FPGA reads the configuration flash itself, not
only the CPLD that loaded it at boot: these balls are user I/O once configuration is done, not
just the boot bus. Part of what it fetches this way is now identified: a later static read of the
system core (OpenHamShack project, 30 Nov 2026 (inverter-aware netlist
decode)) shows the system soft CPU doing SPI reads (opcode
`0x03`) of **four 1,024-byte calibration arrays** in IC331's top four 64 KiB sectors (`0xFC0000`,
`0xFD0000`, `0xFE0000`, `0xFF0000`), each with four metadata words at `+0x400`, and of an 8-byte
identification block at `0x040000` — so that space above the bitstream holds calibration, not free
data. Whether this same master also reads the indexed `ICOM2000` data out of IC331 is still open: a
plausible mechanism, but the trace does not tie the read to that block. (OpenHamShack project,
30 Nov 2026.)

## IC-705: passive serial by eavesdropping

**Configuration.** The bitstream is in the final 512 KiB record of the 2 MiB IC553 flash,
the IS25LP016D on the CPU's RSPI4. The CPU drives Altera's passive-serial control lines directly:
nCONFIG on P2_2, nSTATUS on P2_3, CONF_DONE on P2_7 (nets RBT_CFG, RBT_ST, RBT_BT). Stock E1.40
issues a flash READ (`0x03`) at `0x180008`, after the record's eight-byte tag, and
receives `0x7fff8` bytes by DMA channel 1. [E1.40 caller and replay](../../ic705/firmware-architecture.md#ic553-boot-records-and-the-fpga-source-address).
The FPGA's DATA0 and DCLK sit on the same wires, so it takes the bitstream off the bus while the
CPU discards what it reads. This is the cheapest possible design: no CPLD, no second controller,
and one flash for the FPGA and both DSPs. Configuration is skipped altogether unless P1_7 (SCEN,
on a pulled-up line) reads high.

After the FPGA, the same boot bus loads the IF DSP (see [dsp-protocol.md](dsp-protocol.md)).
The FPGA sheet shows why that works: the RBT_* lines enter the FPGA and leave again as
RBT_*_IF to the SHARC and RBT_*_DV to the DV DSP, so the configured FPGA routes the boot bus.

**Runtime.** No direct CPU-to-FPGA register path has been found. The CPU configures the band
scope with RSPI3 words to the IF DSP (`0x12` centre offset, `0x30` span and a 4-bit tag, `0x31`
sweep settings), and the spectrum comes back on **SSIF3's right slot**:

- one frame is seven 36-word DMA blocks;
- a header word: bits 31..30 = `01`, bits 19..16 the configuration tag, bits 15..8 the start
  index;
- 238 data words: bits 31..30 = `10`, two 9-bit points per word (bits 16..8 and 25..17), 475
  points used; then padding;
- zero words between frames are idle. A header with a stale tag is ignored, which is the
  IC-7300's sequence-number trick moved onto an audio channel.

The FPGA sheet also carries FP_CLK, FP_STB and FP_TXD, which run to the **sub CPU**
(STM32L051), not to the main CPU. What the sub CPU sends the FPGA is unknown.

## IC-7610: two FPGAs

The IC-7610 is the only radio with two programmable-logic parts, and both sit between the CPU
and the radio.

| | IC5001 MachXO2-1200, "COMM FPGA" | IC8901 Arria V GX, "RF-FPGA" |
|---|---|---|
| Sheet | MAIN 6/11, with the SDRAM pair IC5101/IC5151 | MAIN 9/11–11/11 (PDF pages 92–94), with IC9651 on the RF-FPGA sheet (11/11) |
| Connects | both CPUs' external buses (RZM_* from the main CPU on CS1–CS3; RZD_* from the display CPU on CS2, CS3), the SDRAM, the scope SPI from the main CPU (SCPCK, SCPSS, SCPR, SCPX) | the two LTC2208 ADCs, the DAC, the DSP and audio nets from the main CPU, the FT601Q USB 3 bridge for I/Q |
| Between the two | a 16-bit parallel bus FC_D0–D15, FC_A1–A4, FC_A7, FC_CS/RD/WE/WAIT/DREQ/BCLK; a serial group RSC_CK/CS/DI/DO; the boot group RBT_CK/DO/CFG/ST/BT; the flash group RFL_CK/CS/DI/DO | |
| Configured by | its own on-chip flash (MachXO2); no image found in the container | IC5001, serially from IC9651 at power-up (nets confirmed); IC9651 written from the update file's domain 3, FPGA/DDC data (inferred) |

**Configuration of the Arria V.** The FPGA's image is most likely the container's domain 3:
autokey (seed `0xcc`, counter `0x40`) then LZSS — corrected 24 Nov 2026 from an earlier "raw LZSS,
no autokey" reading (see "Disagreements") — holding no ARM code, which the 7610 session reads as
FPGA/DDC data (**plausible**, by elimination: domain 1 is the main CPU's and domain 2 the display
CPU's). Its decoded size is `0x7a8690` = 8,029,840 bytes (the header's `+0x30`, confirmed by the
24 Nov 2026 re-decode), which suits IC9651. The MachXO2-1200's own configuration is a few
hundred kilobits, so the image belongs to the Arria V. The nets suggest the path: IC5001 has the
`RFL_*` flash group and the `RBT_*` boot group, and IC8901 takes RBT_* on its configuration pins.
The IC-9700 uses the same `RBT_*`/`RFL_*` names for its CPLD-to-flash-to-FPGA path. The likely
design is therefore that the image is written into IC9651 through IC5001 during an update, and
IC5001 configures the Arria V from it at every boot. Icom's technical report backs the
stored-in-flash half of this: "The programs that operate the FPGA are stored in an external
Flash ROM", and its RF-FPGA block diagram draws a Flash ROM beside the FPGA. That makes a
direct, volatile load during each update unlikely, and IC9651, the only flash on the RF-FPGA's
nets, the natural home. IC5001 as the configurer is settled by the configuration pins (next
paragraph); how the image reaches IC9651 during an update is **unknown**, since the updater's
worker for domain 3 has not been re-traced and nothing has been run. The CS2 page loop to
`0x08001bc0`, which earlier versions of this page took to be the FPGA's configuration port, is
inside the dual-port RAM the two CPUs share (see "Disagreements").

Which configuration scheme the Arria V uses is set by its MSEL pins. Intel's Arria V handbook
offers active serial (the FPGA reads a serial flash itself), passive serial and fast passive
parallel, chosen by the MSEL0–MSEL4 levels at power-up, and JTAG, which works whatever the MSEL
pins say. The handbook is not held here, so this paragraph's reading of it is **inferred**. IC8901's sheet (MAIN 9/11)
settles most of it. MSEL0 and MSEL4 are pulled up to +2R5V through R8901 and MSEL1–MSEL3 are
grounded, so MSEL reads 1-0-0-0-1; nCE is grounded; nCONFIG, nSTATUS and CONF_DONE leave on the
`RBT_*` nets, and on the RF-FPGA sheet (MAIN 11/11) DCLK and DATA0 take RBT_CK and RBT_DO. All of
the `RBT_*` group runs to IC5001 and nowhere else, and IC9651 is wired only to IC5001, on the
`RFL_*` group. The Arria V therefore cannot read IC9651 itself: IC5001 holds the flash and
clocks the bitstream into the FPGA serially at power-up. That is the wiring (**confirmed**). That
1-0-0-0-1 selects passive serial is read from the shape of the circuit, not from Intel's MSEL
table, which is not held here (**inferred**). The nets are laid out like the IC-9700's CPLD,
flash and FPGA, and the result answers the IC-7610 research question whether the Arria V
configures itself in active serial from IC9651: no, IC5001 loads it. How IC5001 is told to
rewrite IC9651 during an update is still open.

**At boot** the main CPU waits for P2_0, an FPGA or companion "ready" input, before it
continues. Power-on is gated on P2_0 too: the power-up debounce confirms that input and
power-good for about 90 ms before it switches the radio on. The CS2 handshakes once read here as
the FPGA's (a status byte at `+0x54` polled for 2, small control writes from `0x08000048`) are
the boot handshake with the display CPU through the dual-port RAM at CS2; see
[../../ic7610/firmware.md](../../ic7610/firmware.md).

**Runtime.** Two serial links carry the radio's control, both traced in
[../../ic7610/firmware-implementation.md](../../ic7610/firmware-implementation.md#rf-command-words-over-scif1)
and [../../ic7610/hardware-reference.md](../../ic7610/hardware-reference.md).

- **Commands.** Every command word, for either receiver, leaves on synchronous SCIF1
  (`0xe8007800`): the sender `0x2009e358` bit-reverses a 32-bit word and sends it low byte first,
  and chooses the receiver with the port-2 strobes **P2_9 (MAIN)** and **P2_11 (SUB)**, set
  through PSR2 (**confirmed (static)**). Replies come back on SCIF1 for MAIN and on **SCIF0 for
  SUB**: SCIF0 carries only the SUB receiver's four-byte replies and sends nothing (**confirmed
  (static)**, ISR `0x2009f3f8`; **confirmed (emulator)** for its silence). Earlier versions of
  the IC-7610 pages gave SCIF1 to receiver A and SCIF0 to receiver B (corrected 25 Dec 2026).
- **Boot identity check.** `0x20044a38` compares the SCIF1 identity reply with `3.38`, the
  RF-unit FPGA's version, and then with four spaces; either passes, anything else raises "FPGA
  firmware is wrong version" (**confirmed (static)**). With the class-F reply `f0333338` boot
  reaches operate with no FPGA dialog (**confirmed (emulator)**).
- **Scope.** The scope control goes over **RSPI3** (`0xe800e000`), as 8 bytes per receiver
  (**confirmed (emulator)**), and the 689-byte scope rows come back on it by DMA (**confirmed
  (static)**). The scope-port nets `SCPCK`/`SCPSS`/`SCPR`/`SCPX` sit on P5_0–P5_3 with `SCPSEL`
  on P5_4 (**confirmed (manual)**); that they run to IC5001, which relays to the RF-FPGA over
  the FC_ or RSC_ lines, is **inferred**.

IC5001 also carries, most likely, the dual-port RAM through
which the main CPU feeds the display CPU (inferred from the wiring); the display path is
described in [front-panel.md](front-panel.md) and
[../hardware/display.md](../hardware/display.md).

## What the bitstreams have in common

Three of the four bitstreams are still unopened: the IC-7300's and the IC-705's are Intel images
compressed by Quartus, and the IC-7610's is most likely inside domain 3's LZSS (inferred) and
has not been examined as a bitstream. The IC-9700's has been decoded,
which is the first look inside any of them.

**IC-9700: decoded with open tools.** Once each byte's bits are reversed, the open-source
**Mistral** project (a free decoder for Cyclone V bitstreams) reads the internal versions 3.04,
3.25 and 3.27 completely, with no unknown bits and about 1.17 million routes each. Three things
came out of it:

- **The memories.** Cyclone V block RAMs (M10K) are initialised from the bitstream, so their
  contents can be read without Icom's design files. The bit layout of a 20-bit-wide block was
  worked out from the image itself and confirmed when one block decoded to an exact 512-point,
  full-scale sine (storage is inverted: an uninitialised block reads as ones). About 90 distinct
  tables come out, mostly in pairs, one per receiver most likely. Confirmed are a 20-bit sine
  and a 16-bit cosine (the NCO, the oscillator that tunes a digital mixer), a square-root curve
  and a linear ramp. Inferred from their shapes are log and exponential curves (for the
  S-meter and scope scaling, most likely), NCO ramps, a windowed-sinc FIR filter and packed
  banks of FIR coefficients, probably the IF filter sets. 70 of the 90 are the same in 3.04 and
  3.27. The 10-, 5- and 1-bit-wide layouts are extrapolated and the 40-bit one is doubtful, so
  those tables are less certain.
- **Two soft CPUs.** 224 one-bit-wide, dual-port, initialised blocks arranged in sets of 32 are
  32-bit memories stored one bit per block: the shape of a processor's code and data memory
  inside the FPGA. Two independent structural traces — the OpenHamShack project (30 Nov 2026,
  internal analysis notes) and the 9700 Emulator session against the 3.27 bitstream (icom-emu
  `main` f9af9de) — resolve them, correcting this page's earlier "a soft CPU", as **two** cores:
  a system-clock-domain core of 5×32 bits (160 blocks, bank mux CMUXHG.121.056.0) and a
  DSP-clock-domain core of 2×32 bits (64 blocks, bank mux CMUXVG.058.000.2) — 7×32 in all, as
  5×32 + 2×32, with 32 per-bit bank muxes per CPU. In the 3.27 dump port B is unrouted on all 224
  blocks; each block is a writable 32-bit RAM lane (twelve routed ADDRA inputs, a DATAAIN.0 write
  input with WREN, a DATAAOUT.0 read output), and grouping by write-enable gives seven banks of
  32 — five system-clock banks and two DSP-clock banks, so the 160/64 port-A split maps onto the
  CMUXHG (system) and CMUXVG (DSP) clocks. The cores are therefore writable soft-CPU RAMs with
  real write circuitry (for example `M10K.025.072`); bit-lane numbering follows the shared
  write-data sources, and whether the lanes are written at run time is unproven (this corrects an
  earlier "shared 13-bit port-B address" reading — see "Disagreements"). A further structural trace
  (OpenHamShack project, 30 Nov 2026) adds that each
  program-RAM set is **written only by its own processor's memory bus** — no direct ARM, IC331 or
  cross-CPU write port — and that, counting erased lanes too, the fabric holds **8 system-clock + 4
  DSP-clock read banks**, the initialised 5 + 2 being, by role, the system core's code sets 0/1/2
  and data sets 3/4 and the DSP core's code set 0 and data set 2; `DATAAIN.4`, shared across all
  lanes, is **very likely address bit 12** in width-1 mode (8,192 positions, inferred). Both cores
  are now **confirmed Nios II**: OpenHamShack reassembled hundreds of exact Nios II `ret`/`nop`
  encodings, and the 9700 Emulator session de-interleaved both cores through that lane map and
  disassembled them with `nios2-elf-objdump` (icom-emu `main` 4342f78) to clean, coherent Nios II,
  reproducing the counts exactly. A later inverter-aware netlist decode (OpenHamShack project,
  30 Nov 2026 (inverter-aware netlist decode),
  internal analysis notes) then pins the byte bases: the system core's sets 0–4 cover
  `0x01000000`–`0x01027fff` contiguously (set 3 holding the code tail, rodata and the `.data` load
  image, set 4 continuing it plus `.bss`, which resolves the `.data` placement), and the DSP core
  sits at reset `0x00120000`, exception `0x00120020`, startup `0x00120244`, `gp 0x0013018c`,
  `sp 0x0013ffd0`. The `0x81xx` window is the system core's own view of mailbox X (parameter words,
  not IQ). **Open still is the per-bit bank-mux order** (the owner of CS1 `+0x000`–`+0x3FF` is now
  resolved as ARM scratch RAM — "Reading the FPGA" above).
- **What the updates changed.** 3.04 to 3.25 is a full rebuild. Between 3.25 and 3.27 (the
  change from the 1.24–1.31 releases to 1.40/1.50; see
  [../firmware/version-history.md](../firmware/version-history.md)) the logic and routing are
  identical; 136 of the soft CPUs' blocks and one small constant table changed, 137 of the
  816 M10K blocks in all. The disassembly localises those 136: they are all in the **system**
  Nios II core, while the **DSP core is byte-identical** across the step. But the 136-block count is
  **not a rewrite** (FPGA 1.07→1.08): it is the signature of a **12-byte relink**. 3.27 **deletes
  one 3-instruction call** (present in 3.25 at `0x010081dc`–`0x010081e7`, a call to helper
  `0x01007ca8` with argument 3) inside the per-receiver TX/RX state-transition routine `0x01007e24`
  (reached from the `+0x738` poller), and everything after it shifts down 12 bytes and is relinked
  (1,019 call/jump relocations, 510 address constructions, 141 pointers, zero unexplained
  differences; two independent diffs agree). The deleted call pulsed a receiver-processing control
  bit, a reset-like request (**inferred**; no user-visible feature name is proved). So the FPGA
  update removed one call and relinked the system core, not the DSP core, the filters or the signal
  path (OpenHamShack project, 30 Nov 2026 (static analysis),
  internal analysis notes, and the 9700 Emulator session's re-diff, icom-emu `main` db2a808;
  **confirmed (disassembly, two independent diffs)**).

**No partial reconfiguration.** The IC-9700's FPGA is a `5CEFA9F23I7N` — a plain Cyclone V E,
not an SC-suffix part. Partial reconfiguration on Cyclone V needs an SC-suffix device, so this
FPGA **cannot be partially reconfigured**: changing its fabric means rebuilding and reloading the
whole bitstream, not reprogramming a region at run time. For modding this matters — the RF FPGA
cannot be partially reprogrammed while the radio runs; a soft-CPU code edit lives in the M10K
initialisation of a full image, not in a live partial-reconfiguration region (confirmed, from the
datasheet and part number; independent review, 30 Nov 2026 (via OpenHamShack)).

A caution for reading these `.bt` dumps: Mistral's ALM LUT storage order is documented (Mistral
`de01f8ed`, `docs/srcdoc/lab-doc.txt`, `lab-cell.svg`), and the `.bt` "i" records are **inverter
settings, not constants**, so pin-enable polarity and LUT equations must not be read straight from
them (independent review, 30 Nov 2026 (via OpenHamShack)). A decode-fidelity note, not a
radio fact: OpenHamShack's ALM model (`tools/fpga/alm_model.py`) reproduces 66 of 66
Quartus-compiled synthetic functions (LUT3–LUT6 and MLAB logic), and MLAB storage uses a folded
mask order differing from LAB; its arithmetic and flip-flop modes are not yet calibrated
(OpenHamShack project, 30 Nov 2026 (structural trace)).

The next step, waiting on a Quartus installation (which needs an Intel account and therefore
Brian), is a reference compile to confirm the narrow and wide block layouts; the two soft CPUs'
memory has since been de-interleaved and disassembled to Nios II, so what remains is the per-bit
bank-mux order and fitting passbands to the FIR banks. The intermediate internal versions
(3.08 to 3.24) have not been decoded, so the IC-9700 1.24 "1.2 GHz transmission quality" fix,
which was FPGA-only (3.24 to 3.25), has not yet been located inside the bitstream.

**Emulation.** No emulator runs a bitstream, and decoding one does not change that: Mistral
gives the netlist and the memories, not a simulation. Every emulator models the FPGA's
behaviour instead: a fake sweep generator on the IC-7300, the identity and scope units on the
IC-9700, a band of carriers on the IC-705. Where firmware release notes describe a scope or
receiver fix that coincides with an FPGA image change (the IC-7300's 1.14, where the main
image changed too; the IC-9700's 1.24, where the main image changed only in its version text),
the change most likely lives in logic no emulator executes. The IC-9700's recovered tables
are, however, the radio's real oscillator and filter constants, which a behavioural model
could use.

The IC-9700's IC331 holds the 692,572-byte `ICOM20001000` bank at `0x3fffc`, with a
756-entry directory. Its record lengths are counts of 16-bit words. The IC-7610 contains the same
directory structure with a shorter header and 624 entries. Their arrays have 148 populated
slot IDs with bit-identical payloads. The IC-9700 stock announcement scheduler emits speech
tokens to Cyclone V CS1 registers `+0x488` and `+0x588`. Instruction replay confirms that
handoff. The shared records are strong candidates for speech assets. The payload decoder,
mapping from token to record, and IC-7610 playback interface remain open.
[IC-9700 control trace](../../ic9700/firmware.md#spoken-announcements-and-the-fpga-control-path),
[IC-7610 directory](../../ic7610/firmware.md#indexed-data-shared-with-the-ic-9700)

## Disagreements and open points

- **IC-9700: does the CPU write the FPGA over CS1? (corrected 11 Dec 2026).** Earlier editions
  said writes never go over CS1, reading that from the structural finding that the FPGA takes
  writes on WE1 only. Traced execution of E1.50 shows stock storing to the mailbox-X parameter
  words and to `+0x008` over CS1, which the parameter protocol requires anyway; only the fabric's
  control registers and the serial-bus chips go over port 10. The WE1-only finding stands.
- **IC-9700 CS2 `+0x8` bit 3: INIT_DONE or not (resolved 25 Dec 2026).** This page named the bit
  INIT_DONE, after the Altera sequence stock follows, while
  [../../ic9700/hardware-reference.md](../../ic9700/hardware-reference.md) records the FPGA's
  INIT_DONE as unconnected. The service manual agrees with the second: ball T18 (INIT_DONE) and
  T17 (CRC_ERROR) are no-connects (sheet 10-11, PDF page 84), and the only configuration lines to
  the CPLD are RBT_CFG, RBT_ST and RBT_BT (sheet 10-2, PDF page 75). Corrected 25 Dec 2026: earlier
  versions said bit 3 was the FPGA's INIT_DONE; it is a final-ready flag made inside the CPLD, from
  a source that is **unknown**.
- **IC-9700 port-10 pacing timer (resolved 11 Dec 2026).** This page said MTU2 channel 0's
  compare F spaced the CPLD writes; an emulator reading said channel 2's compare A. DMA channel
  10's DMARS value, `0x004b`, is TGIA_2 in Renesas's request table, and stock starts channel 2
  around every burst, so it is channel 2's compare A ("Writing the FPGA", above).
- **IC-7610: domain 2 as the Arria V's bitstream (superseded 24 Nov 2026, Advance 54).** Earlier
  versions of this page said domain 2 is a 4 MiB finished bitstream with no Icom coding, pushed
  to a CS2 configuration port at `0x08001bc0` in IC5001, and so the Arria V's (inferred, by size
  and elimination). Domain 2 decodes with the family autokey and LZSS into the display CPU's ARM
  image, which boots in the emulator. The Arria V's image is most likely domain 3 — autokey
  (seed `0xcc`, counter `0x40`) then LZSS FPGA/DDC data (corrected 24 Nov 2026 from "plain LZSS"),
  `0x7a8690` = 8,029,840 bytes decoded, plausibly the FPGA's. See
  [../../ic7610/firmware.md](../../ic7610/firmware.md). The part itself stands: IC8901 is an
  Arria V GX.
- **IC-7610: domain 3 codec "plain LZSS, no autokey, ~19.9 MB" (superseded 24 Nov 2026).** An
  earlier version of this page described domain 3 as raw LZSS with no autokey. An independent
  static analysis, 24 Nov 2026 verification, folded as the 7610 session's Advance 66
  (icom-emu `feature/7610-fw` `8c1689d`), shows it is autokey (seed `0xcc`, counter `0x40`) then
  streaming LZSS, decoding to `0x7a8690` = 8,029,840 bytes (1.44 == 1.45, sha `a2784b1f…`; 1.30 =
  7,517,044 B, sha `cc502e21…`), and that it is programmed to serial flash through RSPI3; the old
  ~19.9 MB raw-inflate figure was wrong. The FPGA / IC9651 destination is plausible, not newly
  proven.
- **IC-7610: `0x08001bc0` as the FPGA's port and a flash window (superseded 24 Nov 2026,
  Advances 54 and 60).** Earlier versions of this page read the CS2 page loop as the FPGA's
  configuration port, and the font metrics read from the same address as a sign that it is a
  window on IC9651. `0x08001bc0` is inside the dual-port RAM at CS2 `0x08000000` that the two
  CPUs share; the font widths there are the main CPU's debug-console metrics, and the pages may
  be a hand-over to the display CPU (inferred). The `+0x54` "FPGA ready" byte is the display
  CPU's readiness.
- **IC-7610: direct configuration or via flash.** Icom's technical report (Vol. 3) says the
  FPGA's programs are kept in an external flash ROM, which favours the flash reading. The 7610
  updater note reads the CS2 page loop as passive-parallel configuration of the FPGA itself; that
  reading is withdrawn with the reading of `0x08001bc0` (above). The nets (above) favour IC5001
  writing IC9651, and the configuration pins (above) settle the boot half: IC5001 loads the
  Arria V serially from IC9651 at power-up. A volatile FPGA loaded only during an update would
  come up blank after the next power cycle, which also argues for the flash. Stock replay now identifies domain 3 worker `0x2003bca8` and its
  compare-before-write sequence over RSPI3. [IC-7610 firmware audit](../../ic7610/firmware.md#disagreements-and-open-points)
- **IC-7610 research claim 10** ("the Arria V configures in active serial from IC9651; the CPU
  only rewrites that flash"; [../../ic7610/open-questions.md](../../ic7610/open-questions.md))
  is answered **no** for the first half: nCE is grounded and IC9651 is not on the FPGA's pins, so
  IC5001 loads it. The second half, the CPU rewriting the flash through IC5001, stands as
  inferred.
- **IC-7610 `0xfcfe3000`.** Called an FPGA configuration controller in the updater note; it is
  the RZ/A1H's GPIO block, so the strobe is a bit-banged pin (already noted in
  [../firmware/update-mechanism.md](../firmware/update-mechanism.md)).
- **IC-7610 "FPGA on RSPI3".** `ic7610-hardware.md` calls RSPI3 the FPGA link from literal
  counts alone. The service manual puts the scope SPI on IC5001, not on the Arria V. The 24 Nov
  2026 verification (Advance 66) adds weight to the flash reading: it found the domain-3 updater
  path programming a serial flash through RSPI3 (write-enable, status, page-program, sector-erase
  opcodes), consistent with RSPI3 driving IC9651 rather than the FPGA directly. The exact chip on
  RSPI3 is still not traced to a net. RSPI3 also carries the scope control at run time (8 bytes
  per receiver) and the scope rows, while the command words go on SCIF1; see "Runtime" above.
- **IC-7300: who configures the FPGA.** Earlier pages said "most likely the DSP". The DSP
  program's code that reads the FPGA tag at `0x100000` and streams the bitstream from `0x100008`
  makes this confirmed statically, and the schematic's wiring agrees (service manual, PDF pages
  66, 68).
- **IC-7300 "SPCMD2".** Old notes call RSPI2 `+0x20` "SPCMD2"; it is SPBFCR, the buffer control
  register.
- **IC-9700 IC301's family.** The notes call it MachXO2-256; the part number `LCMXO256C` is a
  first-generation MachXO. Nothing depends on the difference.
- **IC-9700 big-domain names.** [../firmware/container-format.md](../firmware/container-format.md)
  called the IC331 regions "FPGA data at `0x3fffc`, FPGA program at `0xffff8`". The later
  version-diff names the `0x3fffc` block "FPGA Data" (the `ICOM2000` table) and puts the FPGA
  version tag at `0xffff8` with the bitstream from `0x100564`. The two agree once read this way.
- **IC-9700 scope unit 1 = SUB** is inferred from the layout; only MAIN has been driven.
- **IC-9700: where the bitstream starts.** The image analysis puts the RBF at IC331 `0x100000`;
  the cross-version report gives `0x100564`. Both are right: the bitstream region starts at
  `0x100000`, its first `0x564` bytes are a preamble, and the configuration data proper begins at
  `0x100564`. In the decoded E1.50 big domain (FPGA 3.27) the preamble is `0xff` apart from one
  `0xa8`-byte block at `0x100080`–`0x100127` that starts `56 56 56 56`, which has the look of
  Altera's option-bit header (**confirmed** bytes; that reading of the block **inferred**). Which
  of the two addresses the loader starts its SPIBSC1 read from has not been checked.
- **IC-9700 "FPGA Data" played by the FPGA.** Earlier versions of this page said so by analogy
  with the IC-7300. The FPGA's block RAM is 816 M10K blocks of 10 Kbit, about 1 MB of bits or
  100 KB, far too small to hold the 692 KB block, and the decoded memories hold tables, not
  clips. The Main CPU hands announcement tokens to the FPGA. The reader that fetches the
  indexed data from IC331 remains open — though the FPGA's own runtime SPI master on IC331
  (above, 30 Nov 2026) is now a candidate for it.
- **IC-705 and IC-9700 FP_* bus from the sub CPU**: purpose unknown on both. On the IC-9700 it was
  once taken for the port-10 bus (corrected 25 Dec 2026; it leaves IC311 on pins 31/30/29, PDF
  page 75).
- **Arria V configuration schemes (audit, 23 Nov 2026).** Earlier versions of this page listed
  JTAG among the schemes "chosen by the MSEL levels" and marked the list confirmed from Intel's
  handbook. The handbook is not held here, and on Intel's FPGAs JTAG configuration is available
  whatever MSEL selects. The page now lists AS, PS and FPP as MSEL-selected and marks the
  reading inferred until a copy is obtained.
- **"Coincides with only an FPGA change" (audit, 23 Nov 2026).** Earlier versions of this page
  said the IC-7300's 1.14 scope fix coincided with only an FPGA version change. The IC-7300
  version comparison shows the main image's content changed at every release, 1.14 included,
  so only the IC-9700's 1.24 (main changed in its version text alone) is an FPGA-only release.
  The 1.14 fix is still most likely in the FPGA, but the main image cannot be ruled out.
- **IC-9700 one soft CPU or two (corrected 30 Nov 2026).** This page described the FPGA's 224
  width-one M10K blocks as a single soft processor. Two independent structural traces — the
  OpenHamShack project (30 Nov 2026) and the 9700 Emulator session
  against the 3.27 bitstream (icom-emu `main` f9af9de) — resolve them as **two** soft CPUs: a
  system-clock-domain core of 5×32 bits (160 blocks, bank mux CMUXHG.121.056.0) and a
  DSP-clock-domain core of 2×32 bits (64 blocks, bank mux CMUXVG.058.000.2), 7×32 in all with 32
  per-bit bank muxes per CPU. The 3.25→3.27 change rewrote 136 of the 224 blocks, all in the system
  core (the DSP core byte-identical; next point). The organisation is understood, and both cores
  have since been **disassembled as Nios II** (confirmed — next point).
- **IC-9700 soft-CPU port B, not a shared 13-bit address (corrected 30 Nov 2026).** The first
  two-core write-up (above, before this correction) described the 224 blocks as sharing one routed
  13-bit port-B address while port A split 160/64. An independent review, 30 Nov 2026 (via
  OpenHamShack), and independently the 9700 Emulator session (icom-emu `main` 3523643, retracting
  its own earlier claim), find that in the 3.27 dump **port B is unrouted on all 224 blocks**. Each
  block is a writable 32-bit RAM lane (twelve routed ADDRA inputs, a DATAAIN.0 write input with
  WREN, a DATAAOUT.0 read output); grouping by write-enable gives seven banks of 32 — five
  system-clock banks and two DSP-clock banks, so the 160/64 port-A split maps onto the CMUXHG
  (system) and CMUXVG (DSP) clocks. The two cores are thus writable soft-CPU RAMs, 5×32 + 2×32,
  with real write circuitry (for example `M10K.025.072`), not one wide program word read over a
  shared B port; bit-lane numbering follows the shared write-data sources. A further structural
  trace (OpenHamShack project, 30 Nov 2026) adds that each
  program-RAM set is **written only by its own processor's memory bus** (no direct ARM, IC331 or
  cross-CPU write port); that, counting erased lanes, the fabric holds **8 system-clock + 4
  DSP-clock read banks**, the initialised 5 + 2 being, by role, the system core's code sets 0/1/2
  and data sets 3/4 and the DSP core's code set 0 and data set 2; and that `DATAAIN.4`, shared
  across all lanes, is **very likely address bit 12** in width-1 mode (8,192 positions, inferred).
  The 5×32 + 2×32 organisation and the 160/64 clock split are confirmed (structural, two
  independent traces), and the ISA is **confirmed Nios II** (OpenHamShack's exact `ret`/`nop`
  reassembly and the Emulator session's `nios2-elf-objdump` disassembly of both de-interleaved
  cores, icom-emu `main` 4342f78); **whether the lanes are written at run time is unproven**, and the
  per-bit bank-mux order is still open. The loaded `.data` placement and the `0x81xx` mailbox
  identities have since been resolved (30 Nov 2026, next point).
- **IC-9700 soft-CPU byte bases and the CS1 window (resolved 30 Nov 2026).** An inverter-aware
  netlist decode (OpenHamShack project, 30 Nov 2026 (inverter-aware netlist
  decode)) pins the system core's sets 0–4 at
  `0x01000000`–`0x01027fff` contiguously (set 3 holds the code tail, rodata and the `.data` load
  image, set 4 continues it plus `.bss` — resolving the `.data` placement) and the DSP core (reset
  `0x00120000`, exception `0x00120020`, startup `0x00120244`, `gp 0x0013018c`, `sp 0x0013ffd0`). It
  also maps the ARM-side CS1 window: `+0x400`–`+0x7FF` mailbox X (= the system core's `0x81xx` view,
  parameter words not IQ), `+0x800`–`+0xFFF` mailbox R2 (the DSP core's scope interface),
  `+0x000`–`+0x3FF` ARM scratch RAM (resolved — next entry) and `+0x1000`–`+0x1FFF` unassigned.
  Remaining open: the per-bit bank-mux order.
- **IC-9700 CS1 `+0x000`–`+0x3FF` is ARM scratch RAM (resolved 30 Nov 2026).** The owner of this
  quarter, left open by the window map above, is read as **ARM scratch RAM** (`M10K.072.114` +
  `M10K.087.113`, 512 halfwords, both ports ARM-facing — written from `RZ_D`, addressed by
  `RZ_A1`–`RZ_A9`, clocked by `RZ_BCLK`, selected when `A12`–`A10` = 0); nothing else writes it, no
  soft CPU or sample producer. The ARM's one-shot bulk DMA reads these scratch halfwords back, and
  the ARM's `+8`/`+4` writes here are scratch markers, not Nios commands or acks (OpenHamShack
  project, 30 Nov 2026 (static analysis); **confirmed
  (structural)**).
- **IC-9700 FPGA 3.25 → 3.27: a relink, not a rewrite (corrected 30 Nov 2026).** This page (above)
  called the 3.25→3.27 system-core change a near-total rewrite of its firmware. That misread a
  12-byte shift: 3.27 deletes one 3-instruction call (3.25 `0x010081dc`–`0x010081e7`, to helper
  `0x01007ca8` with argument 3) inside the per-receiver TX/RX state-transition routine `0x01007e24`
  (off the `+0x738` poller), and the rest shifts down 12 bytes and relinks (1,019 call/jump
  relocations, 510 address constructions, 141 pointers, zero unexplained). The DSP core is
  byte-identical; the deleted call pulsed a receiver-processing control bit (reset-like,
  **inferred**) (OpenHamShack project, 30 Nov 2026 (static analysis),
  internal analysis notes, and the 9700 Emulator session's
  re-diff, icom-emu `main` db2a808; **confirmed (disassembly, two independent diffs)**).

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| IC-7300 FPGA part, FPGA pins of SCP*, FPDX, FPSX, DSPCK, DSPR; configuration pins on the DSP's lines | IC-7300 Service Manual (S-15218XZ-C1), PDF pages 22, 66, 68 (first read by jeskko, icom-emu `notes/ic7300-signal-chain.md:104-128`) | confirmed |
| IC-7300 bitstream in the DSP's flash, streamed by the DSP | icom-emu `notes/dsp-protocol.md:174-201` | confirmed (static) |
| IC-7300 FPGA version via the DSP's identity record 1 | `notes/dsp-protocol.md:156-172`, `:336-340` | confirmed (DSP code) |
| IC-7300 RSPI2 set-up, register image, sweep read, header handshake, scaling, timing | icom-emu `notes/fpga-link.md:13-131` | confirmed (static + emulator) |
| IC-7300 frames per CI-V change | icom-emu `notes/civ-dsp-fpga-catalogue.md`; `notes/dsp-protocol.md:423-447` | confirmed (emulator) |
| IC-9700 parts IC7601, IC301, IC331, IC7501, IC7201 | IC-9700 Service Manual, March 2019, parts list (PDF page 22); icom-emu `notes/ic9700-hardware.md:18-30` | confirmed |
| IC-9700 CPLD registers and configuration sequence | IC-9700 session handover, 22 Nov 2026, §1; icom-emu `machines/ic9700/notes/bring-up.md:81-96`, `:115-120` | confirmed (code + emulator) |
| IC-9700 FPGA balls T18 (INIT_DONE) and T17 (CRC_ERROR) not connected; FPGA↔CPLD configuration lines only RBT_CFG/ST/BT; other CPLD↔FPGA lines HSK1, RTAD, RTBD, RZ_RSV1, RZ_RSV2, CPLD_WAIT; so CS2 `+0x8` bit 3 is made in the CPLD | IC-9700 Service Manual, sheet 10-11, PDF page 84; sheet 10-2, PDF page 75 | confirmed (manual); the bit's source in the CPLD unknown |
| IC-9700 FP_CLK, FP_TXD, FP_STB leave IC311 (sub CPU) pins 31/30/29 for the FPGA sheet MAIN 12/13; not the port-10 bus | IC-9700 Service Manual, PDF page 75 | confirmed (manual); what the sub CPU sends unknown |
| IC-9700 RBT_*, RFL_*, FP_*, RZ_CS1/RZ_D* nets | IC-9700 SM, block diagram (PDF page 71), CPU sheet (PDF page 74), CPLD and sub-CPU sheet (PDF page 75), FPGA sheets (PDF pages 84, 85) | confirmed |
| IC-9700 CS1 identity, version, register blocks, scope units | handover §1; `machines/ic9700/notes/bring-up.md:266-276`, `:389-402` | confirmed (code + emulator); unit 1 = SUB inferred |
| IC-9700 port-10 pins `MCK` P10_12 (E21), `MDAT` P10_13 (F20), `DX_REC` P10_14, `RZ_STB` P10_15; `RZ_STB` into IC301, which drives `MSTB`/`PASTB`/`DSTB` | IC-9700 Service Manual, sheet 10-1, PDF page 74; CPLD sheet, PDF page 75 | confirmed (manual), with the port labels read one row below the net names; `+0xe` choosing the strobe inferred |
| IC-9700 writes by DMA on port 10, CPLD chip select, MTU2 spacing | handover §1; `machines/ic9700/notes/bring-up.md:60-74`, `:283-288` | confirmed |
| IC-9700 CS2 `+0x0`: bits 0–2 bands in use (MAIN or SUB), bit 3 DSP_PD, bit 4 clear only while keyed, bit 5 DSP reset release; rewritten from a shadow every 0.5 ms; `+0xc` bit 7 then bit 6 pulsed during FPGA load | traced execution of E1.50, 11 Dec 2026; `0x39` on 2 m read on a real IC-9700 (E1.50), 10 Dec 2026 (OpenHamShack) | confirmed (static); `0x39` on 2 m confirmed (radio) |
| IC-9700 mailbox X (`+0x400`–`+0x7ff`) and `+0x008` written by CPU stores over CS1 (68 addresses); fabric and serial-bus chips written over port 10 | traced execution of E1.50, 11 Dec 2026 | confirmed (static) |
| IC-9700 port-10 DMA (ch10) paced by MTU2 ch2 compare A: DMARS5 ch10 = `0x004b` (TGIA_2), TGRA_2 = 12 with clear on TGRA, TSTR bit 2 set and cleared around each burst | traced execution of E1.50, 11 Dec 2026; Renesas RZ/A1H hardware manual R01UH0403EJ0700 Rev. 7.00, Table 9.4, p. 9-35 | confirmed (static + chip manual) |
| IC-9700 SUB mode change pulses `+0x738` bit 9 (`0x100` → `0x300` → `0x100` for SUB USB) | traced execution of E1.50, 11 Dec 2026 | confirmed (static) |
| IC-9700 `+0x738` and port-10 words at mode and TX changes | `machines/ic9700/notes/bring-up.md:357-368` | confirmed (emulator) |
| IC-9700 IC331 contents, "FPGA Data" block, bitstream offset | icom-emu `machines/ic9700/notes/firmware-versions-diff.md:50-60`; internal reverse-engineering notes; icom-emu `machines/ic9700/notes/dsp-fpga-images.md:33-34`, `:60-63` | confirmed (decode); ADPCM reading inferred |
| IC-9700 bitstream region from `0x100000`, `0x564`-byte preamble (`0xff` with an `0xa8`-byte block at `0x100080`), data from `0x100564` | the decoded big domain of the IC-9700 E1.50 update file (FPGA 3.27), read for this page | confirmed (bytes); option-bit reading inferred |
| IC-9700 bitstream built for `5CEFA9F23I7`; compressed RBF, bit-reversed per byte | icom-emu `machines/ic9700/notes/dsp-fpga-images.md:32-34` (commit 2cdc6f6) | confirmed |
| IC-9700 bitstream decoded fully by Mistral (3.04, 3.25, 3.27; 0 unknowns) | `machines/ic9700/notes/dsp-fpga-images.md:35-36` | confirmed |
| IC-9700 M10K layout; sine, cosine, square-root and ramp tables | `machines/ic9700/notes/dsp-fpga-images.md:40-51` (commit 74c29b1) | confirmed (20-bit layout and those tables); other widths and table purposes inferred |
| IC-9700 FPGA has two Nios II soft CPUs (system-domain 5×32, DSP-domain 2×32 initialised, of 8 system + 4 DSP read banks); 3.25→3.27 changes the system core only (DSP core byte-identical) — a 12-byte relink around one deleted call, not a rewrite | OpenHamShack project, 30 Nov 2026, relink internal analysis notes, and the 9700 Emulator session (icom-emu `main` f9af9de; disassembly `main` 4342f78; relink re-diff `main` db2a808) | split and Nios II ISA confirmed (structural + disassembly); relink confirmed (disassembly, two independent diffs) |
| IC-9700 soft-CPU blocks are writable 32-bit RAM lanes (port B unrouted; 12 ADDRA + DATAAIN.0/WREN write + DATAAOUT.0 read each; written only by their own CPU's bus, no ARM/IC331/cross-CPU port); 7 initialised banks of 32 by write-enable (system code 0/1/2 + data 3/4, DSP code 0 + data 2) within 8 system + 4 DSP read banks; `DATAAIN.4` likely address bit 12 (width-1, 8,192 positions) | independent review, 30 Nov 2026 (via OpenHamShack), and the 9700 Emulator session (icom-emu `main` 3523643, retracting its earlier "shared 13-bit port-B" reading) | confirmed (structural, two independent traces); run-time write and per-bit bank-mux order open; code bases, vectors and `.data` placement confirmed and `0x81xx` resolved as mailbox X (30 Nov 2026, below); `DATAAIN.4` = addr bit 12 inferred |
| IC-9700 system core sets 0–4 cover `0x01000000`–`0x01027fff` contiguously (set 3 code tail/rodata/`.data` image, set 4 `.bss`); DSP core reset `0x00120000`, exception `0x00120020`, startup `0x00120244`, `gp 0x0013018c`, `sp 0x0013ffd0`; CS1 window mapped (`+0x400`–`+0x7FF` mailbox X, `+0x800`–`+0xFFF` mailbox R2, `+0x000`–`+0x3FF` ARM scratch RAM, `+0x1000`–`+0x1FFF` unassigned) | OpenHamShack project, 30 Nov 2026 (inverter-aware netlist decode); `+0x000` owner internal analysis notes | confirmed (structural); per-bit bank-mux order open |
| IC-9700 CS1 `+0x000`–`+0x3FF` is ARM scratch RAM (`M10K.072.114` + `M10K.087.113`, 512 halfwords ARM-facing), read back by the one-shot bulk DMA; ARM `+8`/`+4` writes are scratch markers, not Nios commands/acks | OpenHamShack project, 30 Nov 2026 (static analysis) | confirmed (structural) |
| IC-9700 FPGA `5CEFA9F23I7N` cannot be partially reconfigured (Cyclone V PR needs an SC-suffix device); any fabric change is a full bitstream rebuild and reload | Cyclone V device handbook (configuration / SC restriction); independent review, 30 Nov 2026 (via OpenHamShack) | confirmed (datasheet / part number) |
| IC-9700 FPGA is a runtime SPI master on IC331 (H8 RBT_CLK out, G6 RBT_CS, H6 RBT_DO, G8 RBT_DI in), reading into system-domain M10K after configuration; the system soft CPU SPI-reads (opcode `0x03`) four 1,024-byte calibration arrays at `0xFC0000`–`0xFF0000` (four metadata words each at `+0x400`) and an 8-byte id block at `0x040000` | OpenHamShack project, 30 Nov 2026 (FPGA-load trace); calibration reads internal analysis notes | confirmed (structural/static); whether it also reads the `ICOM2000` block not identified |
| IC-9700 3.25 → 3.27 changed only the system Nios II core (DSP core byte-identical) — and that change is a 12-byte relink around one deleted call (3.25 `0x010081dc`–`0x010081e7`, to helper `0x01007ca8` arg 3, in TX/RX state routine `0x01007e24`), not a rewrite; deleted call pulsed a receiver-processing control bit (reset-like, inferred) | `machines/ic9700/notes/dsp-fpga-images.md:37-39`, `:52-54`; relink by OpenHamShack project, 30 Nov 2026 and the 9700 Emulator session's re-diff (icom-emu `main` db2a808) | confirmed (block comparison + disassembly, two independent diffs); control-bit meaning inferred |
| IC-9700 FPGA internal version per release (3.24 → 3.25 at 1.24; 3.27 from 1.40/1.50) | `machines/ic9700/notes/firmware-versions-diff.md:68-95` | confirmed (headers) |
| SQ6EMM: IC331 "on the DSP/CPLD side" | SQ6EMM, ic705-ic9700-ic905-bring-your-own-firmware, `IC9700_FLASH_LAYOUT.md` (Flash device) | confirmed (SQ6EMM's statement) |
| IC-705 passive serial by eavesdropping, P1_7 gate, payload at IC553 `0x180008` | IC-705 session handover, 22 Nov 2026, §1. [Stock E1.40 caller and command replay](../../ic705/firmware-architecture.md#ic553-boot-records-and-the-fpga-source-address) | confirmed (stock code and bounded emulation) |
| IC-705 RBT_*, RBT_*_IF, RBT_*_DV, FP_* nets | IC-705 Service Manual, May 2021 addendum, FPGA sheet (PDF page 43), CPU sheet (PDF page 45), sub-CPU sheet (PDF page 46), block diagram (PDF page 167) | confirmed |
| IC-705 scope words on RSPI3, spectrum on SSIF3 right | `machines/ic705/notes/bring-up.md:241-250`; `machines/ic705/hw/dspfpga.c:26-45` | confirmed (emulator) |
| IC-7610 FPGA programs stored in an external flash ROM; Flash ROM in the RF-FPGA block diagram | Icom, *IC-7610 Technical Report* Vol. 3 (Jul 2018), §02 "About FPGA" and Fig. 02-04, p. 6 | confirmed |
| Arria V configuration schemes AS, PS, FPP selected by MSEL; JTAG independent of MSEL | Intel, *Arria V Device Handbook*, Vol. 1 (document 683213), configuration chapter; source not found at time of audit, 23 Nov 2026 | inferred (Intel's document, not held here; was marked confirmed, and listed JTAG among the MSEL-selected schemes) |
| IC-7610 MSEL 1-0-0-0-1 (MSEL0, MSEL4 to +2R5V via R8901; MSEL1–3 grounded); nCE grounded; nCONFIG, nSTATUS, CONF_DONE on `RBT_*` | IC-7610 Service Manual, MAIN 9/11 (PDF page 92), rendered | confirmed |
| IC-7610 DCLK, DATA0 on RBT_CK, RBT_DO; IC9651 only on `RFL_*` to IC5001 | IC-7610 Service Manual, MAIN 11/11 (RF-FPGA sheet, PDF page 94) | confirmed (nets) |
| IC-7610 IC5001 loads the Arria V serially from IC9651 at power-up | the two rows above | confirmed (wiring) |
| MSEL 1-0-0-0-1 selects passive serial | Intel, *Arria V Device Handbook*, Vol. 1 (document 683213), MSEL table, not held | inferred |
| IC-7610 parts IC8901, IC5001, IC9651, LTC2208 ×2, ISL5961, FT601Q | IC-7610 Service Manual, parts list, MAIN unit (PDF page 19) | confirmed |
| IC-7610 FC_, RSC_, RBT_, RFL_, SCP* nets and sheets | IC-7610 SM, block diagram (PDF page 77), MAIN 5/11 (PDF page 88), MAIN 6/11 (PDF page 89), MAIN 9/11 (PDF page 92), RF-FPGA sheet (PDF page 94) | confirmed (nets); roles inferred |
| IC-7610 updater pushes pages to CS2 `0x08001bc0` | icom-emu feature/7610-fw `notes/ic7610-updater.md:18-46` | confirmed (static) that the loop exists; its pairing with domain 2 disputed (Advance 54) |
| IC-7610 domain 2 is the display CPU's image; domain 3 is FPGA/DDC data | icom-emu branch feature/7610-fw at fdc56d4, `notes/ic7610-emulation.md:2513-2533` (Advance 54); [../../ic7610/firmware.md](../../ic7610/firmware.md) | confirmed (static and emulator); domain 3 as the Arria V's image plausible |
| IC-7610 domain 3 codec: autokey (seed `0xcc`, counter `0x40`) then LZSS, `0x7a8690` = 8,029,840 B; programmed to serial flash via RSPI3 — supersedes "no autokey, raw LZSS, ~19.9 MB" | an independent static analysis, 24 Nov 2026 verification, folded as the 7610 session's Advance 66 (icom-emu `feature/7610-fw` `8c1689d`) | confirmed (static, independent analysis); FPGA/IC9651 destination plausible |
| IC-7610 `0x08001bc0`, `+0x54` inside the CS2 dual-port RAM | same, `:3017-3038` (Advance 60) | confirmed (emulator) |
| IC-7610 P2_0 ready, CS2 `+0x54` handshake, control writes | feature/7610-fw `notes/ic7610-emulation.md:32-49`, `:78-106`; `machines/ic7610/hw/cs2_fpga.c:1-17` | confirmed (emulator); the CS2 part reread as the display-CPU handshake (Advance 60) |
| IC-7610 command words for both receivers on SCIF1 from `0x2009e358`, receiver strobe P2_9/P2_11; SUB's replies on SCIF0, which sends nothing; identity check `0x20044a38` against `3.38`; scope control 8 bytes per receiver on RSPI3 | [../../ic7610/firmware-implementation.md](../../ic7610/firmware-implementation.md) section 2; [../../ic7610/hardware-reference.md](../../ic7610/hardware-reference.md), "Main CPU to the Arria"; [../../ic7610/firmware.md](../../ic7610/firmware.md) | confirmed (static) for the sender, strobes, reply ISR and gate; confirmed (emulator) for SCIF0's silence, the gate passing and the scope bytes; IC5001's relay inferred |
| IC-7610 RSPI3 the only RSPI base referenced | feature/7610-fw `notes/ic7610-hardware.md:20-36` | confirmed (literal counts) |
| Fixes that coincide with FPGA changes (IC-7300 1.14: FPGA and main both changed; IC-9700 1.24: FPGA 3.24 → 3.25, main only version text) | icom-emu `machines/ic7300/notes/firmware-versions-diff.md:26-41`, `:263-266`; `machines/ic9700/notes/firmware-versions-diff.md:29`, `:155` (first relayed by the 7300 Emulator session, 22 Nov 2026) | inferred (that the fix is in the FPGA); confirmed (static) for which images changed |

Credits: the IC-7300 FPGA link is jeskko's work and the 7300 Emulator session's (icom-emu
`notes/`, MIT). The IC-9700 and IC-705 configuration paths were traced by their Emulator
sessions, and the IC-9700 bitstream was decoded by the 9700 Emulator session with the
open-source Mistral project; the IC-7610's updater by the 7610 session. SQ6EMM's flash notes
placed IC331. Chip references and nets are from Icom's service manuals, cited by page.
