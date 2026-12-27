# IC-7610 firmware implementation reference

This is the control-contract reference for the IC-7610: what the firmware writes
and reads to run the radio, at register, bit, field, timing and ordering level.
It is organised one contract per subsystem and is detailed enough to reason about
a replacement firmware. The physical parts these contracts drive are in
[hardware-reference.md](hardware-reference.md) and [hardware.md](hardware.md); the
update container, image domains and release history in [firmware.md](firmware.md);
the RF and audio chain in [signal-chain.md](signal-chain.md); CI-V transports in
[civ.md](civ.md) and every command in [civ-commands.md](civ-commands.md); the
EEPROM, adjust mode and settings file in [eeprom.md](eeprom.md); the panel hardware
in [front-panel.md](front-panel.md). This page links to those rather than
repeating them.

**Evidence marks.** Every non-obvious fact carries a mark: **confirmed** /
**inferred** / **unknown**, with a parenthetical source — **(radio)** measured or
read back on a real IC-7610, **(manual)** from the service manual, Technical
Reports or operating manuals, **(static)** from study of the Main 1.45 firmware
and the matching display-CPU image (code read, or a routine's execution traced in
isolation against synthetic memory). **Nothing on this page has yet been measured
on a radio**, so there are no **(radio)** marks; a traced routine is not a
measured response, a wire timing or proof that the routine runs in that order at
boot. A later per-field definition or explicit correction wins over an earlier
reading; where two readings disagree, both are kept (see the last section).

**Provenance.** Facts here are about the radio. Sources are firmware addresses
(Main 1.45, internal `SX3864 V4.91-000`; the display application `SX3864
V3.91-000`, identical in 1.44 and 1.45; Front program 3.01-000; RF-FPGA identity
3.38), the *IC-7610 Service Manual* S-15418XZ-C1 (December 2017, by printed sheet
such as 10-8), Technical Reports Vol. 1–3, the Basic (edition 10) and Advanced
(edition 6a) manuals by printed page, the CI-V Reference Guide and the I/Q Output
Reference Guide A7380-10EX. No firmware bytes, instruction listings, coefficient
payloads, per-unit calibration values, passwords, keys or obfuscation tables are
reproduced; a source address is a citation, not a value to copy out of the
firmware.

**Transmit material.** This reference includes the transmit control contracts
(request gate, keying sequence, modulation sources, power reference and
protection). It documents how a type-accepted amateur transceiver's firmware
controls its own transmitter, for understanding and for licensed experimental
firmware on hardware you own. It is **not** a guide to transmitting outside the
bands or limits the radio is type-accepted for; nothing here is written to defeat
band or region restriction, and the transmit-band tables, regional exceptions and
their override paths are deliberately left out. Operate only within your licence.

**Addressing conventions.** Addresses and register offsets are hexadecimal unless
marked decimal; counts, times, lengths and SET item numbers are decimal. Bare
`0x2xxxxxxx` addresses are ARM addresses in the decoded Main 1.45 application,
which loads at `0x20005000` (2,102,636 bytes, entry `0x20005050`); they are valid
for 1.45 only. `SUB:` marks an address in the display CPU's own image (IC6001),
which also loads at `0x20005000` in its **own** RAM: equal numbers on the two CPUs
are never the same memory. `CS2+o` is ARM address `0x08000000+o`, the aperture
both CPUs share. `flash+o` is an offset in Main's boot flash IC4201, mapped at
`0x18000000`. `D3+o` is an offset in the expanded RF domain (8,029,840 bytes).
EEPROM offsets are physical offsets `0x0000`–`0x3fff` in the 16 KiB IC4211. RF
command words are **logical 32-bit words before wire bit reversal**, selector in
bits 31:24; they are not memory-mapped registers. The IC-7610 has no DSP chip,
STM32 or Nios mailbox: nothing from the IC-9700 or IC-705 maps applies. A SET item
such as 0082 is decimal, sent as two BCD bytes. Integer division truncates toward zero. Timings derived from
clocks assume the firmware's own constants P0 = 32 MHz and P1 = 64 MHz; the
service manual labels a 48 MHz source for each CPU, and a 10 MHz RF reference (X2401);
no rate has been measured.

---

## 1. Boot and hand-over

The family boot chain is in
[../common/firmware/boot-chain.md](../common/firmware/boot-chain.md); the flash
layout and container in [firmware.md](firmware.md).

**Bootstrap** (**confirmed (static)**, the first steps traced). The XIP vector at
`0x18000000` selects reset `0x1800008c`. In order it writes PL310 power control
`0x3fffff80 = 1` (32-bit), FRQCR `0xfcfe0010 = 0x5035` (16-bit), FRQCR2 `= 0x0001`,
SYSCR3 `0xfcfe0408 = 0x0f` (8-bit), reading each back; clears SCTLR V/I/C/M/Z, sets
VBAR `0x18000000` and SVC SP `0x209ff000`; copies exactly `0x650` bytes from
`0x18004000` to `0x20004000`; and branches through `0x18000130` to the RAM loader
`0x200045d0`. The loader builds a temporary table at `0x20000000` (TTBR0
`0x20000009`, domain 0 client), enables MMU/caches, waits for SPIBSC0 CMNSR
(`0x3fefa048`) bit 0, muxes P9_2–P9_7 for the boot flash, selects a slot, expands
it, sets VBAR `0x20005000`, cleans L1, clears SCTLR I/C/M/Z and branches to
`0x20005000`, whose vector selects `0x20005050`. The image head is eight
`ldr pc,[pc,#24]` vectors with literals at `0x20005020`–`0x2000503c`: reset
`0x20005050`, undefined `0x200050d0`, SVC `0x20005764`, prefetch-abort
`0x20005144`, data-abort `0x2000517c`, reserved `0x200051b8`, IRQ `0x200051bc`,
FIQ `0x2000527c` (1.45, **confirmed (static)**). FRQCR `0x5035` (at register
`0xfcfe0010`; `0x1800008c` is the bootstrap code that writes it, not the register)
alone does not fix the core clock; that also needs the mode straps (`0101` in the
service manual = clock mode 1) and the 48 MHz input. With both now settled, Renesas
R01UH0403EJ0700 Table 6.3 — the mode-1 PLL×32 row at the 48.00 MHz `USB_X1` input —
pins the rates at Iφ 384, Gφ 256, Bφ 128, P1φ 64 and P0φ 32 MHz (**confirmed
(datasheet)**, upgrading the earlier static-only reading; the SUB CPU runs the
byte-identical bootstrap, so its rates match).

**Slot selection** (**confirmed (static)**, traced including a one-bit change at
each of the 16 positions). The loader compares all 16 bytes at `flash+0x7f0000`
with the identity `SX3864 V0.10-000`: equal selects slot B at `flash+0x400000`,
anything else (erased included) slot A at `flash+0x10000`. Each slot is a u32
expanded length then an LZSS stream to `0x20005000`. LZSS: 4096-byte history
zeroed below the initial write index `0xfee`, LSB-first flag bits, 12-bit match
positions, match length = low nibble + 3; decoding stops on the expanded count and
never bounds input reads. There is **no validation and no fallback** to the other
slot. This loader is the SUB (display) CPU's own, in the domain-2 image, at
`SUB:0x20004000`–`0x2000464c`: it reads the marker through `SUB:0x20004334`
(called from `SUB:0x20004374`), decodes through `SUB:0x2000425c` and `bx`es into
the decoded image, with no checksum or signature step anywhere in it — the only
CRC-32 table in the image, at `SUB:0x201af95c`, is the zlib/libpng polynomial,
not a boot check (**confirmed (static)**, 27 Dec 2026). A replacement loader
should bound input and output independently and keep
an untouched bootable image (**inferred**).

**MAIN start** (**confirmed (static)**). Reset sets the mode stacks (SYS
`0x20906700`), then calls bus setup `0x200a1f90`, the translation builder
`0x200ab3f8` (64 MiB apertures at CS1/CS2/CS3 and `0x18000000`, 1 MiB sections at
`0x20000000`, small pages from `0x20900000`; the nine 1 MiB sections over
`0x20000000`–`0x20900000` are Normal memory, inner-and-outer write-back
write-allocate (TEX `101`, C 0, B 1; section loop `0x200ab880`, encoders
`0x200ab0d8`/`0x200aaed0`, **confirmed (static)**, 27 Dec 2026), while the 255
small pages `0x20900000`–`0x209ff000` (built by `0x200ab3a4`) take their
attribute from RAM word `0x20200754` (built by `0x200ab204`, OR'd in at
`0x200ab3d4`), whose value is still **unknown** (read `0x20200754` before the
call to `0x200ab3a4`); SDRAM at
`0x0c2xxxxx` is mapped execute-never and the small page at `0x209f0000` executable,
**confirmed (emulator)**), a bounded
P2_0 (net PDV) wait `0x200471ec` that returns on `PPR2 & 1` or after **700 ms**
of OSTM1, GIC set-up `0x200abb88` and the Thumb scatter loader `0x200052bd`.
Scatter copies 5,484 bytes from `0x201428b8` to `0x20200000` and zeroes
`0x2020156c`–`0x20906a00`, `0x209ff000`–`0x209ff20c` and Main's SDRAM
`0x0c000000`–`0x0c1d4a2c`. The gap between those zeroed blocks is left as found: in
the emulator the sub-range `0x209f8000`–`0x209f9fff` kept its contents across a Main
watchdog reset and the bootstrap's re-expansion of the image (tested to 27 resets in
15 s, **confirmed (emulator)**; the board's behaviour is **unknown**). BSC (traced): CMNCR `0x101b`; CS1BCR/WCR
`0x14890c00`/`0x00040241`; CS2 `0x12490c00`/`0x200`; CS3 `0x4c00`/`0x2492`; SDCR
`0x808`; RTCOR/RTCNT/RTCSR `0xa55a00fa`/`0xa55a0000`/`0xa55a0008`; then an SDRAM
initialisation access at `0x3fffe040`.

**Power-on session** `0x20045b70` (**confirmed (static)**):

1. Arm the P2_0 wake path; in the power flags at `0x202014f0` clear bit 4 and
   set bit 7, and persist them to EEPROM `0x3d80` only if changed (`0x20043e08`)
   (the bits: an independent static analysis, 25 Dec 2026).
2. Install the on GPIO masks (`0x200a2614`); write COMM control
   `CS2+0x2002 = 0x8000`.
3. Wait 10 ms, drive **P1_5 (FRES) high**, wait 30 ms, start the Front handshake
   `0x20055d38` (section 10).
4. At shared counter `0x2020070b` = 42 and 50, run the RF set-up workers
   (`0x200a64cc` … `0x200a6a7c`; counter units **unknown** — no increment site of
   `0x2020070b` was found, and the only caller of `0x20045b70` is `0x20045fc8` in
   state machine `0x20045f7c`, so a write-watch on `0x2020070b` across power-on
   would settle the rate, 27 Dec 2026).
5. Drive **P4_2 (DRESD) high**, wait 100 µs, then wait P0_4 (HSK1) high or a
   counter of 30.

**GPIO lifecycle** (**confirmed (static)**, traced). On `0x200a2614` and off
`0x200a22b8` apply masked `new = (old & keep) | set` updates to P, PIBC, PBDC,
PM, PMC, PIPC of ports 0–11, leaving the mux planes and the external-bus pins
(port 6, parts of 7/8) alone; zeroing ports at a takeover would disturb the live
bus (**inferred**). Named endpoints (**confirmed (manual)**, SM 10-8): P1_5 FRES
(ball C16), P1_6 PWRK (A17), P0_4 HSK1 (AB9), P2_0 PDV (L21), P4_2 DRESD (P21),
P11_0 RZM_IRQO (A4), P8_10 UCLKS (W2). None is proved to be a rail enable.

**Off and reset** (**confirmed (static)**). POWER is active-low P1_6,
**IRQ6 / GIC 38** (handler `0x200439d8`, 90 ms qualification). The off root
`0x20043e4c` notifies Front, persists the power flags, calls seven owner
shutdowns (`0x2004ad20` … `0x200a8860`), installs the off GPIO masks, clears
`CS2+0x2002` and enters the off loop `0x20043b74` (P11_0 low, wake sources armed,
WDT interval mode, STBCR1 `0x80`, WFI). Remote standby `0x20044854` (lifecycle
state 4) never executes WFI and keeps servicing CI-V. The forced restart `0x200434c8` writes WRCSR
`0x5a5f`, WTCNT `0x5afe`, WTCSR `0xa55f` then `0xa57f` (overflow after
**1.024 ms**) and spins. No periodically fed watchdog has been found.

**Other processors at boot.** The display CPU boots from its own flash IC6211 and
loads its resources (`SUB:0x20009008`, bank chosen by the identity at its
`0x187f0000`, detail in [firmware.md](firmware.md#display-resource-banks)); Main
releases its UI with the CS2 startup exchange (section 2). The Front controller
runs its own flash; Main only resets and signs it on. The COMM MachXO2 (IC5001)
self-configures and supplies the Arria V's configuration from IC9651 over the
`RFL_*`/`RBT_*` nets (**confirmed (manual)** nets; passive-serial mode
**inferred**); no normal-boot read address, nCONFIG delay or CONF_DONE timeout is
known, and `D3+0x100000` is only the configuration **candidate**. Main does not
configure the FPGA at boot; it checks the FPGA's identity (section 2).

**Takeover** (**inferred**). Taking over from running stock code means draining a
complete peer transaction and stopping producers and DMA before touching mux,
rails or reset; a readiness byte or paint acknowledgement is not quiescence.

**Coprocessor state at hand-over** (**confirmed (emulator)**). By the time the
operate loop runs (its input pump `0x2004c86c`), stock has left `CPACR` with
CP10/CP11 at full access and `FPEXC.EN` set, so the VFP/NEON unit is enabled;
code taking over inherits it ready. What `FPSCR` stock leaves (rounding,
flush-to-zero) and whether stock itself issues VFP instructions are both
unchecked.

**Open questions.** Whether boot reads bit 7 of the stored power flags to switch
itself on (a was-on rule like the IC-9700's), and what 1.41's All Reset on
external-supply power-up changed in this path; boot ROM and strap behaviour; full physical flash layout and
any factory-only content; cache/DMA attribute map; COMM configuration logic and
ready/reset truth table; units of the start-up counters; Front loader RAM
destination; what drains safely at a warm takeover.

---

## 2. FPGA/DSP interface and protocols

**Processors** (parts in [hardware-reference.md](hardware-reference.md)). Main
IC4001 controls the radio; display CPU IC6001 renders everything; Front IC101
scans the panel; COMM IC5001 arbitrates communication and configuration; the
Arria V IC8901 does all RF filtering, conversion, (de)modulation and the scope
FFT (**confirmed (static)** roles). **No separate DSP image exists in the
update**; whether the fabric holds a soft CPU is **unknown**.

| Link | Main endpoint | Peer and framing |
|---|---|---|
| RF command words, both receivers; MAIN's replies | SCIF1 `0xe8007800`; strobe P2_9 (MAIN) or P2_11 (SUB); P2_8 / P2_10 read select | 32-bit bit-reversed command/status words |
| SUB's replies | SCIF0 `0xe8007000` | receive only: the SUB receiver's four reply bytes; sends nothing |
| Third synchronous SCIF | SCIF2 `0xe8008000` | accepted by the same initialiser; peer still **open** — its pins are not identified on the schematic. (The TxD2/RxD2 option on P3_1/P3_2 is not it: those pins carry the SCI front link `LTXD`/`LRXD` to IC101, below) |
| RF scope and control bytes | RSPI3 `0xe800e000`, SPDR `+4` | byte range writes, scope rows, RF-flash updates |
| Front IC101 | SCI `0xe800b800`, GIC 351/352/353 | `FE … FD`, `FF` escape (section 10) |
| Display CPU | CS2 `0x08000000` | shared memory, byte strobes and acks |
| RF audio/data | SSIF0/1/3/4/5 | section 7 |
| External CI-V | SCIF3 `0xe8008800` (REMOTE), SCIF6 `0xe800a000` (USB) | section 9; **not** internal links |

### RF command words over SCIF1

**Line set-up** `0x2009f774` (**confirmed (static)**, traced, channels 0/1/2):
SCSMR `0x80` (clock-synchronous), SCBRR 7 → **2 MHz, 16 µs per word** if
P1 = 64 MHz; SCFCR 6 then `0x70`; errors and ORER cleared per transaction. SCIF0 is
also set up at a second boot site, `0x2009f9d4`, and cleared at shut-down by `0x2009fb54`
(**confirmed (static)**). The sender `0x2009e358` applies a full 32-bit bit reversal and sends
the result low byte first: logical `e0000001` goes out as `07 00 00 80`. No start
bits or CI-V framing are added.

**One channel for both receivers** (corrected 25 Dec 2026). The sender writes to
SCIF1 for MAIN and SUB alike and chooses the receiver with port-2 strobes set
through PSR2: **P2_9 for MAIN, P2_11 for SUB**, with P2_4 clocked as well
(**confirmed (static)**). In the emulator SCIF0 sent no bytes at all across boot,
set-up and keying, while SCIF1 carried about 21 KB while keying SSB
(**confirmed (emulator)**). Earlier versions of this page gave SCIF1 to receiver A
and SCIF0 to receiver B; that rested on the line set-up routine, which programs
channels 0, 1 and 2 alike, not on the sender. The nets on P2_9 and P2_11 are not
joined here.

**The receiver select is a pulse, not a held level** (**confirmed (emulator)**;
corrected 26 Dec 2026). Each word carries its own receiver select as a pulse sent
*before* its four SCIF1 bytes, not a level held across them. One word goes out as:
the select pin rises while P2_4 is low; P2_4 rises; the select pin falls; then the
four SCIF1 bytes; and then P2_4 is clocked again — four more clocks after a write,
three after a read. The write selects are **P2_9 (MAIN)** and **P2_11 (SUB)**; the
read selects **P2_8 (MAIN)** and **P2_10 (SUB)** (the read sequence below).
Earlier versions of this page treated the select as a level held over the bytes,
which is why earlier readings logged every word as receiver 0: nothing distinguished
a MAIN word from a SUB one once the level was taken to span the whole transaction.
The per-word pulse is the only thing that tells the two receivers' words apart on
the one SCIF1 line.

**Replies: SCIF1 for MAIN, SCIF0 for SUB** (**confirmed (static)**; answered
25 Dec 2026, formerly "whether SCIF0 receives anything is unknown"). SCIF0's only
job is to receive the SUB receiver's reply. The collect ISR `0x2009f3f8` reads the
four reply bytes from SCIF1 (FIFO count SCFDR `0xe800781c`, data SCFRDR
`0xe8007814`) when the pending receiver is MAIN and from SCIF0 when it is SUB,
switching SCIF0's receiver on (SCSCR.RE) before it reads. It does not hold SCIF0's
address as a literal but derives it from SCIF1's SCSCR address `0xe8007808`:
clearing bit 11 gives SCIF0's SCSCR `0xe8007008`, and ANDing the address with
itself shifted right arithmetically by 17 gives the base `0xe8007000`. That is why
a search for `0xe8007000` misses this path. It then reads up to four bytes while
SCFDR's receive count is non-zero. SCIF0 transmitted nothing in any
emulator run (**confirmed (emulator)**).

**The read sequence** `0x2009db94` (**confirmed (static)**):

1. A select pulse on port 2, set through PSR2: `0x01100100` then `0x01000000`
   pulses **P2_8** for MAIN, `0x04100400` then `0x04000000` pulses **P2_10** for
   SUB, with P2_4 as the clock.
2. Four `FF` bytes sent; that they are dummies whose clock carries the reply in
   is **inferred**.
3. MTU2 channel 4 armed with two compares: a collect compare at the count plus
   `0x200` (TGI4C, GIC 161, handler `0x2009f1d4`, which also sends queued writes,
   below) and a long timeout (TGI4A, GIC 159, handler `0x2009f708`). The timeout
   handler waits for SCIF1's transmit-end flag and, while the link is still busy,
   restarts the read through `0x2009f554` (the arming **confirmed (emulator)**).

The collect path is timer-driven: no use of either SCIF's receive interrupt (RXI)
was found, so whether one is ever enabled is **unknown**. The link's state is a
small block at `0x20200660`: `+0` busy, `+1` the pending receiver (1 MAIN, 2 SUB),
`+3` the number of reply bytes collected (**confirmed (static)**; **confirmed
(emulator)**). The ISR reverses the four bytes into a reply word. Several busy and
error-clear waits have **no timeout**.

**Command cache** (**confirmed (static)**). Desired words at `0x206d5d60`, sent
shadow at `0x206d5e78`, receiver stride `0x8c` (35 words). The selector lives in
each word, not in its cache offset; payloads mix receive, transmit and shared
fields, so a whole word is never a receive-only write. Cache selectors, in offset
order: `00 01 14 15 20/21 22 23 24 25 27 28 29 2a 2b 2c 2d 40 41 42 43 44 45 46 48 49
4a 4c 4d 4e 4f 50 51 52 61 62`. Outside the cache, the delta writer also emits
`10` (two halves from `0x206d65b4+0x10·rx`, bit 23 distinguishing them), `13`
(low 24 bits), and gated `6b`/`6d` records (section 3 gives the receive fields;
section 4 the transmit ones). The identity request is
`e0000000 | (selector&1)<<1 | (field&1)`.

**Queue** (**confirmed (static)**, every slot traced). Ring `0x206d6000`, 88 × 16
bytes (word +0, kind +0xc), producer/consumer `0x206d6580/81`. Kinds 0/2 write
MAIN/SUB (sent from IRQ161 handler `0x2009f1d4`), 1/3 read, 4/5 RSPI3 range write.
**Enqueue never tests for a full ring.**

**Replies** `0x2009f248` (**confirmed (static)**). `class = word >> 28` (9 treated
as 1), each cached at `0x206d5ccc + 0x44·rx + 4·class`. Class 1: type bits 27:26,
raw measurement bits 25:16; type 2 carries an event and a sequence byte. A class-1,
type-0 reply, `0x1LLL0000` with the level in b25:16, is the S-meter: its level is
stored as a u16 at `0x20866d74 + 0x6f8 + 0xa0·rx` (written R′+`0x6f8` below, with
R′ = `0x20866d74 + 0xa0·rx`); levels `0x040`–`0x3ff` read back exactly, and a
type-1 reply (`0x14…`) leaves it alone. Class 9 is class 1 with b31 set, the
overload: it sets R′+`0x6fa`, and the next class-1 reply clears it (**confirmed
(emulator)**, replies injected, 25 Dec 2026; section 3). Class 8
loads an auxiliary record; class F is identity. Completion (record+0x40) is set
only after the parser accepts.

**Identity and version gate** (**confirmed (static)**, traced). `0x2009eae8`
sends the query, discards two reads and searches up to 18 more for class F; the
formatter writes six bytes per field (byte 16, dot, byte 8, byte 0, tens/ones of
bits 27:24). `0x20044a38` compares the four bytes at `0x20866d94` with `3.38` and
then with **four spaces**; either passes, anything else calls `0x200254c0(0)`
("FPGA firmware is wrong version"). The spaces branch is the stock no-reply
sentinel, not a recommendation. With the class-F reply `f0333338` ("3.38") the gate
passes and boot reaches operate with no FPGA dialog (**confirmed (emulator)**,
25 Dec 2026), which agrees with the 25 Nov reading on [firmware.md](firmware.md).

### RSPI3 range writes

**Set-up** `0x200a862c` (**confirmed (static)**): SPBR 1, SPDCR `0x20`, SPCMD0
`0xe78c`, SPBFCR `0xf0` then `0x30`; SPCR 8 idle, `0x48` sending, `0xc8` scope
request, `0xe8` data phase. DMA1 RX SPDR → `0x206d7fe0` (CHCFG `0x00100261`),
DMA2 dummy TX (CHCFG `0x0030026a`), 689 bytes each; GIC 280 RSPI, 42/43 DMA,
162 timer. Bit rate **unknown**.

**Range write** `0x200a8944(rx, offset, data, n)` (**confirmed (static)**): wait
SPSR bit 6; select the receiver with `0xfcfe3114 = 0x00100000 + (rx<<4)`; pulse
SPBFCR bit 7; SPCR `0x48`; send the offset byte then `n` data bytes; no length or
checksum; arm a timer for `160·(n+1)` MTU counts. An eight-byte control cache
(desired `0x206d7f60+8·rx`, sent `0x206d7f70+8·rx`) is diffed by `0x200a8af8`;
fields group bytes {0}, {1,2,3}, {4,5}, {6}, {7}, and a change anywhere in a field
resends the whole field (first changed field to last, inclusive). A change in the
high nibble of byte 6 cancels an active acquisition; if acquisition is mid-way the
write is deferred without updating the shadow. After enqueue, sent byte 0 bit 2
is cleared (a one-shot). Byte 6's high nibble is the scope generation tag
(section 5); the other bytes' meanings, from the emulator, are below.

**Scope control bytes** (**confirmed (emulator)**, one CI-V scope command at a
time; per receiver):

| Byte | Meaning |
|---|---|
| 0 | flags: `03` scope off, `00` on; b1 set for the receiver whose scope is not displayed; `0x10` sweep speed 2; `0x40` VBW wide |
| 1–3 | signed 24-bit offset in Hz from the dial: in centre mode ±1500 by sideband (+ USB, − LSB); in fixed mode the lower edge minus the dial |
| 4–5 | big-endian half-span in 50 Hz units: ±2.5 kHz `0x0032`, ±25 kHz `0x01f4`, ±100 kHz `0x07d0` |
| 6 | b7:5 generation counter, +`0x20` on every geometry change |
| 7 | RBW; its coding is **unknown** |

Reference level and HOLD change no byte: both are applied on the CPU side,
not in the FPGA (the reference in the main CPU's normaliser, section 5; HOLD
travels to the display CPU in its CS2 scope record).

### Main ↔ display CPU over CS2

Each CPU runs its own MTU2 compare-A tick (GIC 154, compare advances 8000) and
polls; there is no byte stream, checksum or established doorbell for paint
(**confirmed (static)**). The one notification found is for frame **requests**,
not paint: in operate mode Main raises `+0x2002` bit 14 with each `+0x4c`/`+0x4d`
request, and the display CPU takes it as GIC 497 (**confirmed (emulator)**;
wiring **inferred**; the rows below, and [firmware.md](firmware.md#the-cs2-mailbox-between-the-two-cpus)). Main writes `CS2+0x48 = 1` and waits, with **no
timeout**, for the display CPU to clear it (`0x2004619c`); the other fields are
in the table below. Rule: payload first, request byte last, never reuse the
record until the owner clears it. Whether CS2 is a RAM inside IC5001 is
**inferred**. Display fields are in section 10; scope fields in section 5; the
fan word in section 4; the update channel `+0x1ac0/+0x1bc0` in section 8.

**Control and status fields** (**confirmed (static)**; widths from the
instructions themselves, values are software initial states, not silicon
resets; COMM decode, atomicity and arbitration **unknown**):

| CS2 | Owner and ordered operation |
|---|---|
| `+0x48` u8 | start-up phase: the display CPU waits for 1 and clears it, then requires **2** and clears again; one repeated value cannot satisfy both (`SUB:0x20009064`, `0x20046170`) |
| `+0x4a`/`+0x4b` u8 | Main writes a command at `+0x4a` and sets busy `+0x4b` = 1 (writer `0x200a4a7c`), then waits while `+0x4b` != 0 (no time limit); the display CPU reads 16 bits at `+0x4a` and clears **only** `+0x4b`. Two wait entries: `0x200a4ab4` (`r1` = 0) calls `0x2008e1a8` on each wait turn, `0x200a4abc` (`r1` = 1) spins. Main sends the command **values 0–8** (corrected 27 Dec 2026 from "1/4/5/6"): via the `…ab4` entry, 0 from `0x20043e54` and `0x200448b8`, 1 from `0x20045bd0` (power-on `0x20045b70`), 2 from `0x20044898`/`0x200470bc`/`0x200470e4`, 3 from `0x200448b0`/`0x20046b24`/`0x200470c8` (just after the update gate `0x200465e8`)/`0x200470fc`, 4 from `0x20046b2c`, 7 from `0x20046058`, 8 from `0x2004606c`; via the spinning `…abc` entry, 6 from `0x20043520`, 4 from `0x20043b80` and `0x200449ac`, 5 from `0x20043df0` and `0x200449e4` (**confirmed (static)** on the Main side). The display-side per-value behaviour is now traced (27 Dec 2026, Main+display pair). On **power-on** Main writes 1 (LR `0x20045bd4`); the display reads it at `0x200090e8` and goes to `0x20008f14`. With **POWER held** Main writes 2 (`0x200470e8`); the display only stores it. On **POWER released** Main writes 3 (`0x20047100`) then 0 (`0x20043e58`); the display takes 3 to `0x200092c0`, then the standby path `0x20008ccc`, which polls at `0x20008cfc` until a 4 arrives. Main then writes 4 (`0x20043b84`) and the display enters the sleep loop `0x20008be0`; a later POWER press makes Main write 5 (`0x20043df4`), a wake attempt — the display did **not** leave WFI in the emulator (**confirmed (emulator)** for values 1–5). From static, value 6 (`0x2004351c`, just before `0x200434c8`) is a Main watchdog reset, and 7 then 8 (`0x20046054`/`0x20046068`) are a power-down then network teardown (`0x200f8250`, `0x200f76e8`); on the display, 8 sets `[0x201e301d]` and exits to `0x20027354`; values 0/2/7 are stored only (**confirmed (static)** for the meaning of 6/7/8). The residual is **restart-from-standby** and the WFI-wake interrupt that the emulator did not raise — probably the CS2 doorbell `RZD_IRQI` (**inferred**) |
| `+0x4c`/`+0x4d` u8 | asynchronous command, then flag 1 (Main initialises 0/1); the display CPU reads both at start-up and clears the flag. In operate mode this is the explicit frame request: Main writes command 1 and flag 1 and raises `+0x2002` bit 14 (`0x2008e22c` → `0x200a4ac4`); the display CPU's GIC 497 handler (`0x2000b504`) snapshots the halfword, clears `+0x4d` and posts its control signal 2 (**confirmed (emulator)**, added 25 Dec 2026) |
| `+0x4e` u8 | Main's admission gate for the display CPU's local service work; Main sets it to 1 at operate entry (`0x20074814` → `0x200a4ad8`), so the display CPU stops serving frames on its own and draws only on request (**confirmed (emulator)**) |
| `+0x54` u8 | **status packet**: the display CPU writes only when 0 and publishes 2 last; Main imports only on 2 and clears to 0 **after** copying (`SUB:0x20009de8`, `0x200a4c10`). Contract for a replacement Main: if it imports on 2 but never writes the clear-to-0, the input block freezes, because the display refills it only while `+0x54` is 0 (**confirmed (static/emulator)**) |
| `+0x56`–`+0x66` / `+0x68`–`+0x76` | 17 display-CPU pin levels / eight u16 values, copied to `0x206d7f1c…` / `0x206d7f2e…` (pins in [hardware-reference.md](hardware-reference.md#6-gpio-mmio-dma-and-cable-highlights)); `+0x67` is padding. The eight values are the display CPU's ADC results (**confirmed (static)**, the display CPU's firmware, version 1.45): its ADC scan `SUB:0x2005e728` fills `0x20261de8[0..7]`, and the input-record builder `SUB:0x20009de8` copies them in order at `SUB:0x20009ed0`, a site inside the builder rather than a function of its own (the routine just before it, `SUB:0x20009da4`…`0x20009de4`, is the record initialiser, which clears `+0x54`). `+0x68`/`+0x6a`/`+0x6c`/`+0x6e` are channels 0–3 (ADDRA–ADDRD), read every scan; `+0x70`/`+0x72` are channels 4 and 6 (ADDRE, ADDRG) in mux phase 0, `+0x74`/`+0x76` the same two channels in phase 1. So forward, reflected and ALC (section 4) are channels 0–2, the thermal value (`+0x70`) is channel 4 in phase 0, and the ladder keys (section 10) are phase 1 |
| `+0x78` u8 | Main writes selected fields `+0x7a…+0x88` only when 0, then 2; the display CPU applies GPIO and PWM (`+0x82…+0x88` → its PWM words) and clears it |
| `+0x7a`–`+0x80` u8 | **display-CPU output pins**, not display state (corrected 25 Dec 2026). Main fills them from `0x206d7f0c` bits 0, 2, 3, 4, 6 and from `0x20866d74+0x68d`/`+0x68c` (`0x200a4b20`); `SUB:0x20009f28` writes `+0x7a` → P3_4, `+0x7b` → P3_5, `+0x7c` → P3_13 `TRVTS`, `+0x7d` → P4_10 `EXRL1S`, `+0x7e` → P4_11 `EXRL2S`, `+0x7f` → P8_9, `+0x80` → P3_1 `ESTA`. With no transverter, neither `TRVTS` nor `EXRL1S` moves in transmit (**confirmed (emulator)**; corrected 25 Dec 2026: an earlier run saw both rise while keyed, but its transverter sense `CS2+0x60` read 0, which is "transverter connected", `0x202014bf` per receiver, section 3). `EXRL1S`/`EXRL2S` come from `0x2009fcb8`: both 0 while bit 6 of `0x20200724` is set, otherwise `EXRL1S` = (`0x20866d74+0x686` == 0) and `EXRL2S` = `0x20866d74+0x686`. What the two relays switch is read from the service manual (IC-7610 Service Manual, sheet 10-18, PDF page 98; the nets reach the RF unit over cable W304): `EXRL1S` drives Q4001 (DTC143ZU), which energises the mechanical relay **RL4001** (EDR0011A0900Z) in the rear-jack block and switches the **[ALC]** line at connector J4001; `EXRL2S` drives Q4002 (DTC143ZU), which drives the **photoMOS relay IC4003 (AQV253A)** on the **[RELAY]** output (J4001), a contact that closes on key-down — so `EXRL2S` is the external keying/relay line, matching its per-key behaviour (**confirmed (manual)**). `TRVTS` (`+0x7c`, P3_13) drives Q1183/Q1184 (DTC143ZU) in the DIGISEL-B area (sheet 10-15, PDF page 95), switching the transverter-enable supply ("TRV ON", about 5.1 V in transmit and 13.4 V in receive) toward the ACC(2) TRV pin and the [X-VERTER] path (**confirmed (manual)**). `EXRL2S` is **not** a transverter-only line (corrected 26 Dec 2026, which had grouped it with the transverter relays): with the transverter off its source `+0x686` goes non-zero on every key-down, so `EXRL2S` rises on each key-down and falls about 8 ms after unkey, in all modes (**confirmed (emulator)**). Its complement `EXRL1S` was the one an earlier run saw stay put in transmit, so whether `EXRL1S` also moves on the key, as the static formula would have it, is not settled (**unknown**) |
| `+0x8a` u8 | **the latch-service bracket**: Main opens it with 1 and closes it with 2, and the display CPU applies the latch block *only* inside that window — its service routine `0x20009f20` copies `+0x8c`, the fourteen `+0x9c` DAC bytes and ten bytes at `+0xaa`, clears `+0x8c` and the `+0x9c` mask, then writes `+0x8a` = 3 (queued work) or 0 (done); a block Main publishes between that clear and the 3/0 store is lost unless it is offered again. So both CPUs write this byte: Main 1/2, the display 3/0 (**confirmed (emulator)**, 26 Dec 2026). A Main that writes `+0x90…+0x9a` and `+0x8c` without opening the 1→2 bracket gets nothing applied. Not completion of the serial output |
| `+0x8c` u32 | dirty bits 0–6 for `+0x90…+0x9a`, written **last as one 32-bit store** (upper half cleared); imported and cleared as 32 bits. The seven fields are the latch groups RSTB1–RSTB5, then PSTB, then MSTB (section 3); the display applies them only inside the `+0x8a` bracket (above) |
| `+0x9c` u16, `+0x9e`–`+0xa9` | 12-channel dirty mask and data for the control DAC: Main writes data bytes, then the mask, then `+0x8c`; the display CPU copies 14 bytes from `+0x9c` and clears the mask. Channel 10 (`+0xa8`) is a per-band value; channel 8 (`+0xa6`) moves as MAIN crosses 30 MHz, its source **unknown** (**confirmed (emulator)**; [hardware-reference.md](hardware-reference.md#the-control-latches-and-who-drives-them)) |
| `+0xb5`/`+0xb6` u8 | one auxiliary byte, then flag 1; the display CPU sends it out of its SCIF5 and clears the flag (**confirmed (static)**). Main queues the byte at `0x20866d74+0x67c` with pending flag `+0x67d` (`0x2001cd30`, reached through `0x2001cd68` from `0x2001d024` and `0x20072418`), and `0x200a4b94` copies both here and clears `+0x67d`. In the display image `SUB:0x2000a134` tests `+0xb6`, reads `+0xb5`, clears the flag and sends the byte through `SUB:0x200072f0`, which waits for TDFE and writes SCIF5's SCFTDR; nothing else there reads `+0xb5`, so the display does not draw from it. SCIF5's peer is the **second USB bridge**: the SUB CPU's P8_14/P8_15 carry `UDTXD2`/`UDRXD2`, the serial lines of the second CP2102 (IC7071), so this aux byte is the radio's transmit toward the second USB CI-V/serial port (service manual, sheets 10-10/10-11, PDF pages 90/91; **confirmed (manual)** for the net routing, the SCIF5-to-P8_14 pin identity consistent with the firmware) |
| `+0x2002` u16 | lifecycle control, 0 or `0x8000` (`0x200a2998`); bit 14 is the frame-request notify, raised with `+0x4d` and lowered at frame admission (`0x2008e1f8`) (**confirmed (emulator)**; its route to GIC 497 **inferred**) |

The display CPU serialises the `+0x8c` fields one per call (lowest bit first)
and then the twelve channels as 12-bit address-plus-datum words on the analogue
latch bus; it must not merge a mixed mask into one record. Bit timing is in
[hardware-reference.md](hardware-reference.md#the-control-latches-and-who-drives-them).
A missing acknowledgement stalls Main without returning (**confirmed
(static)**, traced to an instruction bound); no handshake here has a wall-time
deadline. (corrected 8 Dec 2026: `+0x4a/+0x4b`, `+0x8c` and `+0x9c` are the
running command/busy pair and dirty masks, not start-up events, and `+0x54` is
a status-packet handshake rather than a plain readiness byte.)

**Start-up ordering and steady state** (**confirmed (emulator)**, from stock's
own run, 27 Dec 2026; the absolute timings are model virtual time and are not
reproduced). The fields above are exercised in a fixed order at boot: Main
writes its identity header, then drives the `+0x48` handshake (1, then 2); sets
the `+0x4a`/`+0x4b` command word to 1/1; makes two complete latch/DAC publishes
through `+0x8c`/`+0x9c`; performs the `+0x54` status import and clear; and sets
`+0x50` = 1 to release the display CPU's readiness wait ([firmware.md](firmware.md#the-cs2-mailbox-between-the-two-cpus)).
The first paint follows — `+0xa20` 1→2 with the screen select at `+0xa24` — and
display start-up is complete at that point. Operate entry (`+0x4e` = 1,
`+0x4c`/`+0x4d` = 1/1) comes substantially later; in the gap Main continues its
own bring-up while the display CPU runs its own auto-frame service, which
`+0x4e` then gates (section 10). In steady state Main issues a continuous
`+0x4d` frame-request heartbeat (not rate-locked) alongside a per-cycle block
that touches `+0xb8`, `+0x54`, the `+0x78`/`+0x8a` brackets, and two fields not
otherwise in the table above — `+0x384` and `+0x8a4`. Their writers and cadence are
traced (**confirmed (static)**, 27 Dec 2026): `+0x384` (literal `0x08000384`) is written
every pass by `0x2000a128` from `0x2007498c`, a record of at least `0x51e` bytes (code
`+0`/`+1`, flags `+2`/`+3`, counters `+0x15a`/`+0x51e`); `+0x8a4` (literal `0x080008a4`) is
written by `0x20036400` from `0x20074990`, a one-shot message mailbox — its busy byte `+0`
is skipped while the last message is unread, and the writer tests `0x2001d1cc()` for 6 or 9 —
so it looks like a popup/alert channel (**inferred**). What `+0x384` carries is still
**unknown**.

**Open questions.** Fabric equations, clocks and any embedded CPU; every field of
the 35 words and the eight control bytes; RF-side acceptance and error recovery;
SCIF2's peer; physical phase between SCIF clock, sync lines and MTU timing; the
CS2 command dispatcher (values 1/4/5/6 and the rest), its recovery, and the
display CPU's SCIF5 peer. (The field-level handshakes are now above.)

---

## 3. Receive chain control (dual receiver)

Main and Sub are independent receivers from antenna to audio, each with DIGI-SEL,
band-pass filter, its own 16-bit LTC2208 ADC and FPGA processing; conversion is
digital, with no analogue first mixer (**confirmed (manual)**, Advanced p. 87,
TR3 printed 5). Chain and parts: [signal-chain.md](signal-chain.md#receive).

**User controls** (**confirmed (manual)**, Basic 4-1/4-6): P.AMP OFF/1/2; ATT
0–45 dB in 3 dB steps from 3/6/12/24 dB pads per receiver (SM 8-2); DIGI-SEL
(not 50 MHz, forces P.AMP off); IP+; ANT1/2 and RX-ANT per receiver. The pads
are one latch bit each, set together for the other steps (**confirmed
(emulator)**); relay polarity is **unknown**; antenna and filter latches are
shared with the transmitter.

**Antenna selection gates** (**confirmed (static)**, CI-V `12` handler
`0x2001099c`). The handler refuses the request when `0x202014bf[rx]` is non-zero,
when settings byte `0x20868d1c+0x393` is non-zero, when `+0xbe` is 0 and the
argument is non-zero (ANT2 asked with no second antenna configured), or when
`+0xbf` is 1 and RX-ANT is asked; otherwise it applies the choice through
`0x2000ab18`, `0x2000b2e8(rx, bits)` and `0x2000e004`.

The three settings bytes are ordinary user settings with All Reset defaults, not
factory data (**confirmed (static)**, descriptor table `0x2011e248`): `+0xbe` is
ID 432, default 2; `+0xbf` is ID 418, default 0; `+0x393` is ID 51, default 0.
[civ-set-items.md](civ-set-items.md) gives their menu items (antenna selection
mode OFF/Manual/Auto, RX-ANT Connectors, IC-PW2 Dual Connection Mode).

**The first gate is the transverter interlock** (**confirmed (static)**, with
emulator watchpoints). `0x202014bf[rx]` is "transverter active": `0x2000bc48`
sets it to 1 when the Transverter Function setting `+0xc1` (ID 49, default 0,
Auto) is on, and otherwise copies the transverter sense, `0x208673cf`. That sense
is active-low: `0x200a4568` stores 1 when byte `+0x0a` of the input record
`0x206d7f1c` is 0, and `0x200a4c10` refreshes that record from `CS2+0x56…`
whenever `CS2+0x54` is 2. The byte read is therefore `CS2+0x60`, which the display
CPU fills with its `TRVI` pin: at `SUB:0x20009e7c`, inside its input-record
builder `SUB:0x20009de8`, it reads PPR3 (`0xfcfe3200+0xc`), takes bit 12 (P3_12)
and stores it there (**confirmed (static)**; [hardware-reference.md](hardware-reference.md#6-gpio-mmio-dma-and-cable-highlights)).
This is the operating manual's rule that antenna selection is disabled while the
transverter is on. The Transverter Offset is ID 50 at `+0xc4`, default 16,000,000,
the manual's 16.000 MHz. The emulator refused ANT2 and RX-ANT for this reason, not
because of `+0xbe`: its `CS2+0x60` read 0, which is "transverter connected". With
the transverter sense idle and `+0xbe` at its default of 2, a later emulator run
accepted every selection, ANT1, ANT2, ANT2 with RX-ANT, ANT1 with RX-ANT and ANT2 on
SUB, each answered `FB` (**confirmed (emulator)**, 25 Dec 2026).

**Transverter on** (**confirmed (emulator)**, with the state injected). Turning the
transverter on sets `0x202014bf` and `0x202014c0` (MAIN's and SUB's entries) to 1
and `0x202014b5` bit 2; on the latches it sets `CS2+0x92` b1 and takes `CS2+0x9a`
b4 low. Turning it off reverses all of these. By the latch rule `+0x92` b1 is IC1203
Q2 `TRVRAS` (**inferred**), and `+0x9a` b4 low is the same `ANTS` level as ANT2
([hardware-reference.md](hardware-reference.md#the-control-latches-and-who-drives-them)).

**The latch bits** (**confirmed (emulator)**; first read with the interlock
bypassed in the emulator's copy of the firmware, since seen with the transverter
sense idle and no bypass, 25 Dec 2026). ANT2 clears b4 of `CS2+0x9a`, the IC411 field
(`0x17` → `0x07`), and sets receiver byte `R+0x41`; ANT1 restores it. (With the
bypass the field rests at `0x17`; the `0x07` resting value seen elsewhere was
read with the interlock active.) RX-ANT is the
second data byte of `12` (`12 01 01`) and sets b0 of `CS2+0x92`, the IC1203
field (`0x04` → `0x05`), with `R+0x42`. By the latch rule these are IC411 Q5
`ANTS` and IC1203 Q1 `RANTAS`, the nets the drawing names, so code, emulator and
schematic agree ([hardware-reference.md](hardware-reference.md#the-control-latches-and-who-drives-them)).
`16 53 01` is refused even with the bypass; the gate is **not** the interlock but an earlier one — the setter `0x20011248` tests bit 0 of the addressed receiver's display-VFO record (`0x208693dc + 16·rx`, the blank/invalid-VFO flag) and refuses if it is set, before reaching the interlock settings bytes (**confirmed (static)**, 27 Dec 2026; the `29`-prefix receiver-index extract is **inferred**, its opcode undecoded).

**Frequency classes** (**confirmed (static)**, every boundary ±1 traced).
`0x2008c9e8` classifies integer Hz against 20-byte descriptors at `0x2012add8`
into 31 classes from 30 kHz to a sentinel at 54,000,001 Hz; it does not validate
a tunable frequency. `0x200a59e8` writes one-hot receive masks (`0x0004`…`0x4000`)
into the RAM record `L = 0x206d6584`: Main at `L+0x0a` (keeping bits `0x0003`),
Sub at `L+0x08` (keeping `0x8003`), plus descriptor flags in `L+4` and `L+0x0d`.
The masks select the band-pass sections one-hot, bit k+2 = BAk (**confirmed
(emulator)**). Each descriptor carries two masks: `+8`, the receive mask, which
both receivers take, and `+6`, which Main's field takes instead only while
transmitting (`0x200a5a24`, keyed on `0x202006d7` b6, which `0x200a2e80` copies
from the transmit export `0x20866de6`; **confirmed (static)**). They differ only
at 50–54 MHz: `+8` is `0x4000` (b14, `BA12AS`) and `+6` is `0x8000` (b15,
`BA12TXS`), so Main's dedicated 6 m section is switched on its own transmit net
when keyed. On receive at 50.313 MHz Main's field reads `0x4000` (**confirmed
(emulator)**); the b15 case is static only, as nothing was keyed. The export `0x200a68e4` copies the record to the seven CS2 latch
fields in the order RSTB1–RSTB5 (`+0x90`…`+0x98`), PSTB (`+0x99`, PA low-pass),
MSTB (`+0x9a`, IC411), then the DAC channels (**confirmed (static)**, **confirmed
(emulator)**); which bit drives which relay, and the break-before-make sequence
on band and preamp changes, are in
[hardware-reference.md](hardware-reference.md#the-control-latches-and-who-drives-them).
The rest of the transmit branch is not documented here.

**Dual watch** (**confirmed (emulator)**, 26 Dec 2026). Turning dual watch on sends the RF
command words `00400006 10000000 10802ee0 13000000 44100064 45100064 00400406` (SUB brought up
as an active receiver, word `00` b22; words `44`/`45` taking their dual-watch routing form),
and the front-end latch arrives in **two** publications over `CS2+0x8c` (section 2), not one:
first dirty-bits `0x11` (`RSTB1` b3 `SPLTRS` set and the preamp byte's b7 cleared), then `0x08`
(MAIN band-pass b1 set). Turning it off sends `00400006 00000006 44180064 45180064` and again
splits into two publications: `0x09` (`RSTB1` and MAIN band-pass b1) then `0x10` (the preamp
byte). A single combined `0x19` publication was seen once but is **not** the normal path; whether
the real display CPU would accept a combined publication is **unknown**. The latch bits themselves
are the `SPLTRS`/`SPLONS`/`SPLOFS` set documented in
[hardware-reference.md](hardware-reference.md#the-control-latches-and-who-drives-them).

**Receiver record** (**confirmed (static)**). `R(r) = 0x20866d74 + 0x6e8 + 0xa0·r`
(exported by `0x20073f54`) holds dial Hz (+4), mode/FIL/data (+8–0xa), AF, RF
gain, AGC code (+0x28–0x2a), NB, NR, APF and notch fields (+0x2d–0x3c), filter
edges and width/shift (+0x4a–0x50) and shape (+0x54). `r` is a logical receiver;
split, monitor and swap can map it to either ADC.

**Word fields** (**confirmed (static)**; formulas traced over their ranges):

| Word | Receive fields |
|---|---|
| `00` | b14 NB, b13 NR, b12 auto notch, b6 manual notch (mode-gated); b8 AGC on; b9 one-shot retune; b10 kept; b22 receiver active (set for SUB when dual watch goes on, **confirmed (emulator)**) |
| `01` | b14 APF; b8 IP+, b11 DIGI-SEL (meanings **confirmed (emulator)**); b9 USB IF and b4 ACC IF, the companions of words `44` and `45` (**confirmed (emulator)**) |
| `10`/`13` | NCO coordinate high/low and `floor(dial/100)` (below) |
| `15` | signed low-24 complement of correction and mode shift (shared) |
| `20` | `0x20000000 | q<<23 | v<<22 | ((max(lo,−8000)+8000)/25 & 0x1ff)<<9 | (min(hi,8000)/25 & 0x1ff)` |
| `21` | compact: `0x21000000 | q<<10 | v<<9 | (width/50 & 0x3f) | ((shift/5) & 0x1fff)<<11`; FM: width `((width−500)/500+10) & 0x3f` |
| `22` | MAIN `0x22000013 \| c<<16 \| c<<8` (the mode code c in b15:8 and again in b23:16); SUB `0x22000003 \| c<<8` (only b15:8, base low byte `0x03` not `0x13`) (**confirmed (emulator)**; the mode-change forms below) |
| `23` | RF gain b15:8; low 4 = `(AGC−1) & 15`; AGC 0 clears `00` b8 |
| `24` | NB depth b19:16 (4 bits), width b15:8, level b7:0 |
| `25` | manual notch: sign b23, `(2−width)&3` b17:16, `|z|` low 10 |
| `28` | the DIGI-SEL tracking frequency: kHz in the low 16 bits (`0x3779` = 14,201 at 14.2 MHz), receiver byte `R+0x8d` − 5 in b23:20; built by `0x2009d34c` only when `0x20866d74+0x3c` is 1, class `0x202006ea` is 20, 23 or 24, or `R+0x8c` is non-zero, and never while transmitting (`0x202006d7` b6) (**confirmed (static)**; the kHz field also **confirmed (emulator)**) |
| `29` | b23 when both `0x20866d74+0x65a` and the transverter sense `+0x65b` are set; b22 from `+0x65c`; b20/b21 from `+0x65d`; low 16 from `0x208673b0+0x5e` (`0x2009d380`, **confirmed (static)**); b21 is pulsed (`29200000` then `29000000`) on an antenna or transverter change, and on a MAIN band change only when the PA low-pass group changes, coinciding with the low-pass break and about 2 ms into it (the sequence is in [hardware-reference.md](hardware-reference.md#the-control-latches-and-who-drives-them)); on nothing else (**confirmed (emulator)**, 26 Dec 2026); meaning **unknown**, a front-end relay change being the likely reading (**inferred**) |
| `41` | CW pitch `(pitch−300)/5` b14:8; tone-filter b7; PSK selector b21:20 |
| `42` | AF code in the low 8 bits: `0x42500000 \| knob`, per receiver (the AF level words in section 7) |
| `44` | USB output: low byte the USB level `+0x4d`, from settings `+0x2e`–`+0x30` through the three-knot curve `0x20006524`; b19–21 from the routing decision `0x2009ec40` (dual watch, swap); companion bit `01` b9. With VBUS high (PPR2 b14, P2_14) `0x200a0e60` sets b20 and `01` b9 for both receivers (`0x2009ef48`) |
| `45` | ACC output: low byte the ACC level `+0x4c`, from settings `+0x28`–`+0x2a` through the same curve; b23/b22 from `0x20866d74+0x58`/`+0x57`; b19–21 from `0x2009ec40`; companion bit `01` b4 (`0x2009ede8`) |
| `4c` | NR level low 4 |
| `4e` | APF level b21:19, type b18, `(2−width)&3` b17:16, `(position−50)/5` low 8 |

Words `44` and `45` are **confirmed (static)** as built, and **confirmed
(emulator)** as the USB and ACC outputs: word `45` is the ACC output and `44` the
USB output, b20 selecting AF and b19 IF, with the level in the low byte (`0x64` at
the defaults); the companions are word `01` b4 (ACC IF) and b9 (USB IF) (25 Dec
2026; earlier versions of this page held the stream names as **inferred**, from the
settings the words read: `+0x2e` (`0x20868d4a`) is USB AF/IF and `+0x28`
(`0x20868d44`) is ACC AF/IF in the routing fields of section 7, and VBUS touches
only `44`). SUB's b19 clears when dual watch goes on (**confirmed (emulator)**).

q = shape (0/1, otherwise 0), v = 1 when the mode equals the descriptor's
canonical mode. Examples: edges −1500/+1500, q 0, v 1 → `2042083c`; compact 250 Hz,
shift −5 → `21fff805`; FM 15 kHz → `21000027`. The width fields are selectors, not
coefficients. Notch: `p = max(pos,1)`, centre (5 Hz units) 300 SSB/RTTY, pitch/5
CW, tone/5 PSK, 4 AM; step 8 AM else 4, negated when v = 1;
`z = centre + step·(p−128)`; SSB p 128 → `2502012c`.

**Modes** (**confirmed (static)**). Internal 0–10 map to word `22` codes
1,0,2,3,4,5,6,7,10,10,12 (LSB, USB, CW, CW-R, RTTY, RTTY-R, PSK, PSK-R, AM,
internal 9, FM); PSK uses 8/9 when a common flag is set; FM with a non-zero filter
argument uses 11. Internal 9's user meaning is **unknown**. NB/NR in all groups
except NB in FM; auto notch SSB/AM/FM; manual notch SSB/CW/RTTY/PSK/AM.

**Retune and order** (**confirmed (static)**). `F = dial + route correction +
increment + mode shift + 12000` (ARM32 wrap; corrections from `0x206d7f3e +
0xc·r`); staging splits `high = (F>>16) & 0x7ff`, `low = F & 0xffff`,
`coarse = floor(dial/100)` with dirty flags 1/2/4, moving only when the previous
staging is clear. The 12 kHz term is an ARM coordinate, not proof of an IF. The
service `0x200a4d04` stages the front end (`0x200a6480`) before rebuilding words
(`0x2009daf8`). The delta writer `0x2009ba04` sends changed words in cache order,
`00` first (retune notification `0x200a1490(5,rx)` when b9 is set, b9 then cleared
in the shadow), then `01`, `10` high, `10` low, `13` and onwards; `48` and `62` go
only on their flags. Relay and mute ordering against this are **unknown**.

**The words as sent** (**confirmed (emulator)**: the main CPU alone, driven over
CI-V, words read from its own sent shadow). Word `10` high is `0x10000000 | high`
(b23 0) and low `0x10800000 | low` (b23 1); word `13` is `0x13000000 | dial/100`.
14.074 MHz USB sends `100000d6`, `1080ef70`, `130225c4` (F = 14,086,000). CW adds
600 Hz to F and RTTY 1275 Hz, and word `15` carries their negation (`15fffda8`,
`15fffb05`); the other modes add nothing.

A second emulator study, 25 Dec 2026, found the same words from stock 1.45 (**confirmed
(emulator)**): F = dial + 12,000 + shift (CW 600, RTTY 1275), word `10` high
`(F >> 16) & 0x7ff` and low `0x10800000 | (F & 0xffff)`, word `13` dial/100, word `15`
the 24-bit −shift, word `22` the mode code twice (USB 0, LSB 1, CW 2, RTTY 4, AM `0x0a`,
FM `0x0c`), word `00` b22 receiver active and b8 AGC, and the 14.074 MHz USB example
above. The word `22` codes are **not** the mode numbers in the CS2 VFO records
(section 10), which keep the main CPU's internal order (LSB 0, USB 1, AM 8, FM `0x0a`):
LSB and USB are swapped between the two, and AM and FM differ. None of these words has
been read off a radio's link.

**The words on the wire** (**confirmed (emulator)**, 25 Dec 2026). With an RF-FPGA
stand-in logging SCIF1, 102 CI-V steps produced 310 command words, and each step's
words were exactly the entries that changed in the sent shadow `0x206d5e78`:
the selectors `00`–`61`, plus the NCO words `10 00hhhhhh`, `10 80llllll` and
`13 0xxxxx` built from the two halves of word `10` and the dial. Nothing else was
sent, so the word tables in this section and section 3 stand as the wire format.
Every word leaves from one store instruction, at `0x2009ea14`. **The words carry no
receiver field**: which receiver a word is for is said only by the P2_9 (MAIN) or
P2_11 (SUB) select pulse that precedes it, not by any level held across it (above).

**A mode change (CI-V `06`)** sends, in order (**confirmed (emulator)**, 26 Dec 2026): word `00`
(carrying the old b10 when b10 changes), the frequency words, `15`, `20`, `21`, `22`, then a
closing `00`. Word `00` is `0x00400006` plus b10 (set in every mode but FM), b8 (FM) or b11
(RTTY); `0x00000006` means the receiver is off (b22 clear). Its b14 and b13 toggle with panel
keys 6 and 7 (the NB and NR controls), meaning **unknown**. The fixed per-mode words at FIL1:

| Mode | `21` (FIL1) | `20` |
|---|---|---|
| LSB | `21096201` | `2002986c` |
| USB | `21096001` | `2002986c` |
| CW | `2103c201` | not sent |
| RTTY | `210dd201` | not sent |
| AM | — | `20027804` |
| FM | `21000027` (FIL2 `2100001d`, FIL3 `21000017`; word `22` filter code `0x0b`) | not sent |

Word `20` is sent only in SSB and AM. Word `22` is `0x22000013 | c<<16 | c<<8` for MAIN and
`0x22000003 | c<<8` for SUB (so SUB sets only the b15:8 code, not the b23:16 repeat), with mode
code c = LSB `01`, USB `00`, CW `02`, RTTY `04`, AM `0a`, FM `0c`. These are fixed command words,
not per-unit values. **Unknown:** FIL2 and FIL3 in SSB, CW, AM and RTTY send no RF FPGA word.

**RIT and PBT** (**confirmed (emulator)**). RIT +500 Hz enters as a correction:
F moves by 500 and word `15` becomes `15fffe0c`; switching RIT on with a zero
offset sends nothing. **PBT has no word of its own**: it moves word `20`'s edges.
At 3.6 kHz width, PBT inner at 100 moved the upper edge by −400 Hz, and PBT outer
at 160 the lower edge by +450 Hz.

**The PBT law** (**confirmed (static)**, `0x20010e08`, `0x200413a0`). For
`14 07`/`14 08` the main CPU computes `p = ((v·(2n+1)) >> 8) − n − b` from the
CI-V level v and stores p as a step count. `0x200413a0` sets the per-receiver
terms from the filter width W: step h = 50 Hz (200 Hz in the AM group),
n = W/(2h), and in CW with W ≥ 600 Hz also b = (W−600)/(2h), otherwise b = 0. It
reproduces the emulator's points (W 3600, v 100 → p = −8 → −400 Hz). This is the
IC-9700's Twin-PBT law term for term, including the wide-CW offset b
([../ic9700/firmware.md](../ic9700/firmware.md), "Twin PBT": h, n = floor(W/2h)
and b = floor((W−600)/2h) as there). Corrected 25 Dec 2026 from "fits the IC-9700
law from two points (inferred)".

**AGC** (**confirmed (static)**). Mapper `0x2000a868`: time indices 0–13 → codes
0–13; AM 0 → 0, 1–13 → 3–15; FM always 1. Codes order the published times; they
are not milliseconds. NB width has no µs law; NR level 0 differs from off. The
FAST/MID/SLOW preset (`16 12`) sends nothing to the FPGA by itself; only the time
constant it selects (`1A 04`) changes words `23` and `00` b8 (**confirmed
(emulator)**).

**RF/SQL** (**confirmed (static)**, every byte traced). Menu byte `0x20868dcc`:
0 Auto, 1 SQL, 2 RF+SQL; knob k 0–255 from the Front pots. `raw_rf = 255` for
k ≥ 102, else `floor((max(k,1)−1)·255/101)`; `raw_sql = 0` for k < 102, else
`floor((min(k,254)−102)·255/152)`. Auto gives AM/FM RF 255 plus SQL, other modes
RF only; SQL mode fixes RF 255. Accepted bytes `0x202014cb+r` (RF) and
`0x202014cd+r` (SQL). Threshold `T = 0` below SQL 85, else
`floor((SQL−85)·16383/170)` (LE16 at `0x2020037e+2r`).

**Squelch decision** `0x20066cbc` (**confirmed (static)**), the same routine that
publishes the S-meter for `15 02` (below): calibrated signal capped at 17,293; SQL < 85 opens subject to state gates; SQL ≥ 85 needs signal
**strictly** above T, plus 364 counts when the previous gate (`0x202014ba+r`) was
closed. In FM, a 10-byte noise descriptor (`0x20066a04`) interpolates a threshold
over SQL 42–84 and the noise value (`0x202003aa+2r` >> 6) must not exceed it. The
normalised open bit is bit 1 of `0x20200045+r`. The full speaker gate (tone
squelch, availability) is **unknown**. Changing SQL sends no word and no latch
to the FPGA (**confirmed (emulator)**): the decision is wholly the main CPU's.

**S-meter** (**confirmed (static)**). Restore `0x200072d8` copies EEPROM
`0x3ec0`–`0x3f57` (`0x98` bytes) to RAM `0x202015f0` and from there to
`0x20869a64`, the calibration record called C on this page (C+*n* =
`0x20869a64` + *n*); it copies `0x3480`–`0x3541` (194 bytes) to `0x20869afc`. The
first 12 bytes of C are LE16 knots `x0, x9, x60` (the raw levels of S0, S9 and
S9+60): MAIN's at C+`0x00`/`0x02`/`0x04`, SUB's at C+`0x06`/`0x08`/`0x0a`. The
next bytes are the transmit power knots (section 4, "Transmit meters"). The raw
level is 10 bits, so a real knot lies below `0x400`. The knots are per-unit
calibration; only the layout is given here. Corrected 25 Dec 2026: earlier
versions left C+`0x0c`…`0x16` as "copied, meaning unknown" and had the record
copied unchanged; the restore overwrites one field (C+`0x16`, section 4).

The mapper is `0x20066b24` (restored 25 Dec 2026; an earlier correction that day
withdrew it, and the note that its address was unknown is withdrawn in turn). Its
first half, which that correction took for the whole routine, picks the source
receiver from the dual-watch and MAIN/SUB state (`0x208686c4` bits 5 and 6,
`0x202014b5` bits 6 and 7, R+`0x729`/`0x72a`/`0x7c9`/`0x7ca`). It then reads the
raw level through `0x20066b0c` and interpolates with `0x20006524(x, X, Y, n)` over
u16 tables: below X[0] it returns Y[0], between knots it is linear, and above
X[n−1] it extrapolates from the last two knots. For the S-meter n = 3,
Y = {0, 8191, 16383} (at `0x20128752`) and X = `0x20869a64 + 6·rx`. That gives
`r < x0 → 0`; `r < x9 → floor(8191(r−x0)/(x9−x0))`; else
`(8191 + floor(8192(r−x9)/(x60−x9))) & 0xffff`, extrapolating. The mapper does
no smoothing; that belongs to the meter bar (below). Counts are not dBm. A replacement should refuse non-increasing
knots rather than invent calibration (**inferred**). The reply parser
`0x2009f248` discards the raw level while the sent word `00` has b22 (receiver
active) clear (**confirmed (static)**), so a receiver that is not running reads 0.

**`15 02` and `15 07`.** The `15 02` handler `0x20014d64` calls `0x20068abc(0, rx)`,
which returns the u16 at `0x2020037a[rx]` capped at 17,293 (**confirmed
(static)**). That value is published by `0x20066cbc`, which runs every pass
(**confirmed (emulator)**) and for each receiver stores
min(`0x20066b24(rx)`, 17,293) there, but stores 0 unless all four hold: bit 6 of
`0x20200569` (the transmit sequencer's flag byte, set only in sequencer state 0,
section 4) is set; R′+`0x6ff` is 0;
`0x202014b9` bit 2, the stuck-key flag of the ladder keys (section 10), is clear;
and `0x20128908[state][rx]` is 1, the table allowing the dual-watch state
(**confirmed (static)**). At idle in the emulator MAIN passes every gate, and
SUB, with dual watch off, takes the 0 path (**confirmed (emulator)**). So `15 02` reads 0 while keyed or in the release tail, and before the
sequencer's first pass; in the emulator the bit read `0x40` idle, `0xbe` keyed and
`0x40` after unkey (**confirmed (emulator)**). In the receive-chain runs those
conditions were not met, so `15 02` read `0000`
at every injected level and the knots at `0x20869a64` read zero as well
(**confirmed (emulator)**); the emulator's synthetic EEPROM record has no usable
S-meter knots, so `15 02` reads `0000` there until the record is fixed.

**Two stages after the mapper** (**confirmed (static)**; corrected 25 Dec 2026,
when earlier versions, here and on the memory map, ran the two together and took
`0x2020037a` for one element of the display-bar array).

1. **The published value, what CI-V reads.** The publisher `0x20066cbc` stores
   min(`0x20066b24(rx)`, 17,293) at `0x2020037a[rx]`, unscaled; the cap comes right
   after the mapper call (`0x20066d5c`…`0x20066d78`). `15 02` reads this value
   (`0x20068abc` case 1, below).
2. **The meter bar** (`0x20067e94`…`0x20067f3c`). For bar *i* the code picks its
   source by flags: `0x2020037a[i]`, the larger of that and `0x2020037e[i]`, or
   `0x20067a64()`. It caps the value at 17,293 and smooths it into
   `0x20200382[i]` with `0x20067c3c`: new = (old·(65536 − k) + x·k) >> 16, k being
   the u16 `0x20128776[m]`, m the Meter Response setting (settings byte
   `0x20868d1c+0x4a`); the three weights read earlier, 1298, 1618 and 2570, are
   values of k. It
   then scales the smoothed value by 380/17,293 into `0x20200362[i]` (`0x20067f14`),
   the bar as drawn, 0–380.

So `0x2020037a` is the capped value CI-V reads, `0x20200382` the smoothed one and
`0x20200362` the display bar.

**The needle on the screen** (**confirmed (emulator)**, 25 Dec 2026, stock Main and
display 1.45; not seen on a radio). The display CPU draws the S-meter needle from a
position in the CS2 meter record (`+0x9d8`, published through `+0x9cc`; section 10).
A position of `min(v·360/16384, 380)`, v being the published level, put the needle
where stock Main's own put it at five levels. That is the bar scaling above by
another route: 17,293·360/16,384 is 379.98, so the two agree at 0 and at the cap
and differ by at most one count between (over all 17,294 levels they differ by one
at 231). The exact arithmetic is the static one at `0x20067f14`, and that the
position is the smoothed bar `0x20200362` is **inferred**; the five levels were
steady, so smoothing could not show. As a worked example in symbols: with a unit's
MAIN knots `x0 < x9 < x60` at C+`0x00`/`0x02`/`0x04`, a raw level r between `x9`
and `x60` gives `v = 8191 + floor(8192(r−x9)/(x60−x9))`, `15 02` reads
`floor(255·v/17,293)`, and the needle sits at `floor(v·380/17,293)`; at r = x9
that is v = 8191, `15 02` = `0120` and the needle at 179 of 380. The knots
themselves are per unit and are not given here, and the emulator's are not a
radio's. Meter Response changes the bar, not `15 02`
(**inferred** from the two paths; not tried).

**The `15 02` scale.** `15 02` = floor(255·v / 17,293), v being the published
level. So S0 reads `0000`, S9 (v = 8191) `0120`, S9+60 (v = 16,383) `0241`, and the
17,293 cap `0255`. The scale was checked at three points in the emulator with test
knots (**confirmed (emulator)** at those points; **inferred** between them), and
the PC of the conversion is not traced. A second emulator study, 25 Dec 2026, with
knots in the calibration record ran the whole chain: a class-1, type-0 reply
(class 9 for overload) carrying the 10-bit level in b25:16, the three LE16 knots per
receiver at C+`0x00` (MAIN) and C+`0x06` (SUB) in the RAM copy at `0x20869a64`,
Y = {0, 8191, 16383} capped at 17,293, and `15 02` = 255·v/17,293, all as above
(**confirmed (emulator)** and **confirmed (static)**; no radio has been read). What a
radio's knots are is per unit, and the emulator's are not a radio's. `15 07` (`0x20014d88`) answers from the overload flag: `01`
after a class-9 reply, `00` again after the next class-1 reply (**confirmed
(emulator)**).

The receive word layout (`00`'s NB, NR, notch and AGC bits, `23` as
`RF<<8 | (T−1)`, NR level >>4) and the S-meter knot scale are those of the
IC-9700; the transports differ (comparison of the two radios' pages).

AF is accepted at `0x202014c7+r` and reaches word `42` as a code, not a volume law.

**NB, NR and notch controls** (**confirmed (static)**, each setter and reader
run against synthetic memory over its whole input range). The selected receiver
`r` is `0x202014b7` **bit 6**.

| Control | Store | Contract |
|---|---|---|
| NR level, CI-V `14 06` | `0x208690a0+r` | stores `floor(value/16)`, 0–15, default 4; the reader returns `16·raw+8`, so writing 0 reads back `0008` and 255 reads `0248` |
| NB level, `14 12` | `0x2086909c+r` | full byte 0–255, default 128, read back unchanged |
| NB depth, SET 0290 | `0x2086909e` | raw 0–9 (shown 1–10), default 7 (shown 8) |
| NB width, SET 0291 | `0x2086909f` | 0–255, default 128 |
| NB / NR on, `16 22` / `16 40` | `0x208686c8+r` / `0x208686ca+r` | accept `00`/`01`, refuse `02`–`FF`; touch only the selected receiver; set no dirty bit themselves |
| Notch width, `16 57` | `0x20869095…99` | `00` WIDE, `01` MID, `02` NAR, one byte per mode group (SSB, CW, RTTY, PSK, AM); FM and `03`–`FF` refused, FM reads `00` |

NR and NB level setters run through `0x2006a344`; SET 0290/0291 are two of the
six direct `1A 05` entries (28-byte descriptors at `0x20128dd8`), with callbacks
`0x20069854` (returns) and `0x200698b0` (marks dirty `0x40`). The notch setter
`0x2001138c` takes the group from the receiver's mode nibble (`0x20869bd1+3·r`)
through `0x2001c508`. With word `25`'s `(2−width)&3`, WIDE is sent as 2 and NAR
as 0, which settles which width label is which code. NB
time units, the NR recurrence and notch Hz widths remain **unknown**.

**Scan speed and resume** (**confirmed (static)**). SCAN Speed (SET 0261,
`0x20869080`) and SCAN Resume (SET 0262, `0x20869081`) are 0–1, default 1 (Fast,
ON). `0x2007b55c` takes slow/fast dwell counts from a per-family table
(`0x201296b2`): 20/10, 50/25, 40/20 and 50/25 for the first four scan families.
In `0x2007bf18`, a signal with Resume OFF cancels the scan (`0x2007b4c4`); with
Resume ON it sets `0x2020046f` bit `0x40`, resets the pause and loss counters
(`0x202cc770/71`), and the scan moves on after **100 pause counts**, or **20
counts after squelch closes**. The Advanced manual gives 10 s on a signal and 2 s
after it drops (p. 76), so one count is nominally 0.1 s (**inferred**). Families
4 and 5 use a deadline path instead; a second scan worker (`0x200922c0`) reads
the same Resume setting. Memory traversal, scan edges, priority and fine scan
are **unknown**.

**Open questions.** Front-end relay polarity; DIGI-SEL actuator law
(each unit has its own CAT24C256 and BU2099 expanders); ADC clock, IP+ bit and NCO
width; every FPGA law; FM-noise units; the 194-byte
block's fields.

---

## 4. Transmit sequence, gates and protection

### State and request gate

State (**confirmed (static)**): `0x202014b5` bit 5 request latch, bit 7
sequenced TX (but in one emulator run it was set while the sequencer never
reached a keyed state, **confirmed (emulator)**, so it is not proof of transmit; `0x20200569` bit 4 is, below); `0x202014b6` bit 3 thermal inhibit, bit 5 reduction request, bit 4
reduction applied; `0x202014b9` bit 5 explicit inhibit; sequencer state, flags
and ticks at `0x20200568/69/44`; exports at `0x20866de6` (TX), `de8` (inhibit),
`df5` (state), `df7` (RF release status 0–2). Request routine `0x2004cb54(on, source)` changes only
latch bit 5 and returns 1 when `on = 0` or when both `b6` bit 3 and `b9` bit 5 are
clear; otherwise it returns 0 and leaves the latch alone (**traced**). **Unkey
always succeeds**, and a refused request does not clear an already-set latch;
protection must clear it with `(0, 0xff)`. The routine records the source in
`0x202014c1`: 0 the panel TRANSMIT key (key code `0x03`, event `0x07`; section 10), 1 key code `0xea` (which key
is **unknown**), 2 CI-V `1C 00` (`0x2001323c`). A refusal shows a popup for every
source except CI-V, which gets `FA` instead (**confirmed (static)**; `FA` while
inhibited **confirmed (emulator)**). `16 66` (`0x20011514`) sets `b9` bit 5 and
unkeys immediately.

**A LAN session end clears the TX latch.** `0x200fabac` runs on every operate-loop
pass (called at `0x20074918`) and clears the request latch when the flag
`0x20201504` is set; `0x200f98a8` sets the flag on a LAN logout or a connection
close, and on a LAN client timeout the expiry loop (`0x200fab68`) calls that same
setter. `0x200fd178` is only the getter for the renewal counter `0x20200548`, not
a flag writer (corrected 26 Dec 2026). So a remote client that
keyed over CI-V and then drops, logs out or times out does not leave the radio
keyed (**confirmed (static)**; the clear on session end was traced in code but not
reproduced in an emulator run, so that part is **unproven** there). The session
this guards is the one whose session byte `0x2075c8d8+0x40` section 6 describes.

**Eligibility** `0x2001ca28` (1 = ineligible; **traced**) refuses `b6 & 0x48`,
`b9 & 0x20` or a blank transmit VFO (MAIN at `0x208693dc`, SUB at `+0x10` when
`0x208686c4 & 0x40`), then requires the transmit frequency to lie in the radio's
runtime transmit-band table built from its hardware identity. Table contents,
regional and mode exceptions and alternative edge sources are not documented here.
Internal mode groups (`0x2001c508`): 0/1 SSB, 2/3 CW, 4/5 RTTY, 6/7 PSK, 8/9 AM,
10 FM; data index `0x20869bde & 3`.

### Key and unkey

MTU2 IRQ154 (handler `0x20005c0c`, which adds 8000 to TGRA_3) runs every 250 µs and calls the sequencer
on alternate interrupts: **0.5 ms per tick**; the u8 counter wraps and resets on
a state change (**confirmed (static)**). Table `0x2012efe0` holds a callback per
[state][request]; n = ticks, a = RF release status, D = TX-delay ticks (all
combinations traced):

| State / flags | No request | Request |
|---|---|---|
| 0 / `40` idle | stay | → 1 |
| 1 / `80` | → 7 | → 2 at n ≥ 7 |
| 2 / `b0` | → 7 | → 3 at n ≥ 7 + D |
| 3 / `be` TX | a 0 → 6, a 2 → 4, else → 5 | stay |
| 4 / `bc` | a 0 → 6; a 1 or n ≥ 40 → 5 | → 3 |
| 5 / `b0` | → 7 at n ≥ 4 | → 3 |
| 6 / `b0` | → 7 at n ≥ 10 | → 3 |
| 7 / `00` | → 0 at n ≥ 7 | → 1 |

TX Delay HF (SET 0029, used below band index 23) and 50 MHz (SET 0030) select D =
0/6/16/26/36/46 (`0x2012efd0`): states 1 + 2 wait **7/10/15/20/25/30 ms**. The
dispatcher `0x20091a10` forms `new = (table & 0xe9) | (old & 0x16)`, calls one
callback per pass and changes `b5` bit 7 only when the table's bit 7 changes.
Entering TX runs about seventeen service calls (`0x2004c95c(0)` … `0x20105b64`)
and then a common join (`0x2000dfe4`, `0x2008d6c8(rx,2)`, `0x2008ca40(0)`,
`0x2008c948`); exit runs a shorter set ending in the same join. They are software
calls, not proven relay or bias order.

**Flag bit 6 marks idle** (**confirmed (static)**). The flags column above comes
from a per-state table at `0x2012efd6`, which the dispatcher applies at
`0x20091b94`…`0x20091bc0`; the update keeps the old bits 1, 2 and 4 and stores the
byte only when it changes. Bit 6 is set in state 0 (idle, receiving) and in no
other state, so it is clear from the key request (state 1) to the end of the
release tail (state 7). In the emulator `0x20200569` read `0x40` idle, `0xbe`
keyed and `0x40` again after unkey (**confirmed (emulator)**). The idle `0x40`
needs nothing injected once these inputs read as released: `KEYI_`
(`CS2+0x5e`, active low), `TRVI` (`CS2+0x60`) and the two ladder lines
(`CS2+0x74`/`+0x76` at `0x3ff`) (**confirmed (emulator)**). That supports the
bit-6 condition for `15 02` (section 3). The S-meter
publisher waits on this bit, which is why `15 02` reads 0 in transmit (section 3).

**Reasons** (collector `0x200915a4`, which runs to its one return at `0x200919c4` and is called from the operate loop at `0x20074944`; between TOT `0x20091cec` and the dispatcher
in foreground `0x200747fc`; **confirmed (static)**). Held sources have no latch;
the collector samples them every pass. The collector requests in `0x2020056c`; the
sequencer publishes the accepted set in `0x2020056e` (below, "The request and the
published set"). Two
static readings of 25 Dec 2026 were made independently. They disagreed on
`0x0800`, `0x0400`, `0x0020` and the VOX routine; a later static trace, checked in
the emulator with each input injected, settled all four, and the rows below now
give its answer. A further static trace settled `0x1000` the same day.

| Bit | Source | Agreement |
|---|---|---|
| `0x8000` | the request latch (panel TRANSMIT, CI-V `1C 00`) | both readings |
| `0x4000` | VOX, held by the counter at `0x202cc73f`. Both routines the two readings named are right, for different jobs: `0x2009873c` updates the VOX state and `0x20098808` is the getter the collector calls (at `0x2009176c`) to raise this bit (below) | **confirmed (static)**; settled 25 Dec 2026 |
| `0x2000` | CW break-in, with its hold (`0x202cc6f4`). The collector reads bit 4 of `0x202014b5`, which `0x20200162`/`163` set; `0x20034058` forms those from the CW key input `KEYI_` (`CS2+0x5e`, the display CPU's P3_6, active low) folded with `0x20866d74+0x75`/`+0x76`. It is not `0x20866d74+0x77`, as an earlier reading had it. The fold `0x20034058` stores its result at `0x20200162` (= `0x20200154+0x0e`): front report byte 19 bit 0 → key bit 7; report byte 19 bit 1 → bit 6, the paddle, but only while the paddle setting `0x20868d1c+0x332` is set, and the MIC up/down keyer (SET item `0232`) adds report bits 19.6/19.7 when `0x20868d1c+0x333` is set; bit 5 is the straight key, `0x20866d74+0x75 | +0x76` (`+0x75` fed from `0x200a453c`, i.e. the rear `KEYI_` jack above). Report byte 19 is byte 19 of the 40-byte front-panel report shadow `0x208675ea`. The [KEY] jack (J102, a ¼-inch TRS jack labelled "ELEC-KEY") carries the two paddle lines explicitly named **DOT** and **DASH** on the service manual (sheet 10-2, PDF page 82), each active-low: a paddle contact pressed pulls its line to 0 V, released it rests at 3.2 V; the internal connector order is PHNI/PHE/GND/DASH/DOT/GND. Which physical contact (tip or ring) is dot and which dash is not labelled on the jack symbol; by the usual paddle convention tip is dot and ring dash (**confirmed (manual)** for the net names and the active-low sense) | both; the key input **confirmed (static)** and **confirmed (emulator)**, 25 Dec 2026 |
| `0x1000` | the TX voice-memory player. CI-V `28 00 nn` (nn 1–8, handler `0x200140e0`) starts it through `0x2006f428`/`0x2006f43c`, which fill the player block `0x20200455` (+0 slot, +1 kind, +2 active) and copy the TX mode; `28 00 00` stops it (`0x2006f450` clears +2 and +3). The collector raises the bit (at `0x20091664`) only while block byte +3 is non-zero, the TX mode class is 0, 4 or 5, data mode is off, and `0x20034d78` allows it: bit 0 of table `0x20118e7a` for a per-mode setting at `0x20868d1c+0x39` plus the data index (menu name **unknown**). `0x2006f2b8`, which an earlier reading took for a "voice/mic" source, only returns byte +3. What writes +3 non-zero is **unknown**, and the player was not seen live: with an empty voice memory `28 00 01` was refused | **confirmed (static)**; settled 25 Dec 2026 |
| `0x0800` | rear SEND, `SENI` (P8_12): bit 0 of `0x20091414`'s result, the sense byte `0x20866df1`. At the rear [SEND] jack (and the parallel ACC SEND pins) a **low (ground) keys the radio** — RX idle sits high (2.0–20 V tolerated), the TX input region is −0.5…+0.8 V (service manual Section 3, PDF page 10); `SENI` reaches the CPU active-high after the input buffer inverts it (**confirmed (manual)**) | **confirmed (static)** and **confirmed (emulator)**; settled 25 Dec 2026 |
| `0x0400` | front SEND, `FSENI` (P10_12): bit 1 of `0x20091414`'s result, the sense byte `0x20866df3`. It is the microphone PTT: the MIC unit's PTT contact reaches the display unit as `MSEND`, and transistor Q571 turns it into `FSENI`, high while PTT is pressed (**confirmed (static)**, service manual sheets 10-1 and 10-2) | **confirmed (static)** and **confirmed (emulator)**; settled 25 Dec 2026 |
| `0x0080` / `0x0040` | RTTY / PSK internal transmit ready | both |
| `0x0200` | internal tuner tune, from `1C 01 02`; written by the tuner's carrier steps, not the collector (below) | **confirmed (static)** and **confirmed (emulator)** |
| `0x0010` | external tuner's `EKEY` asking for a carrier; written by the external-tuner code, not the collector (below) | **confirmed (static)** and **confirmed (emulator)** |
| `0x0020` | USB SEND: the byte `0x20866df4`, which the I/O refresh rewrites every pass from one of four display-CPU input pins, chosen by the USB SEND setting (below). `0x20091828` is the collector's read of it, not its writer | **confirmed (static)** and **confirmed (emulator)**; settled 25 Dec 2026 |
| `0x0004` | set/cleared outside the collector by `0x20092e14`, called each operate pass from `0x20074a00` (struct `0x2020057c`), from the struct's byte 1; it self-cancels once the counter `0x202cc73f+23` ≥ 110. Byte 1 is written only by `0x20092d8c(1)`, whose caller `0x20014240` is the `2A 01` setter (sub 1/2) behind the tuner-ready test `0x20092830`, so `2A 01` is the owner (**inferred**; narrowed 27 Dec 2026) | **confirmed (static)** for the chain; owner inferred |
| `0x0008` | bit 3 of `0x2020149b+3` (= `0x2020149e`), consumed by `0x20091850` and gated by settings byte `0x20868e1a` (= `0x20868d1c+0xfe`), which the independent analysis identifies as the SET item "USB DIAL [TRANSMIT] Switch". The three literal refs to `0x2020149b` (`0x20026480`, `0x2004c53c`, `0x20091f38`) are all **reads** (27 Dec 2026), so what sets the bit is **unknown** | **confirmed (static)** for the consumer and gate; setter open |

**`0x0800` and `0x0400`: the SEND jacks** (**confirmed (static)**). The collector
calls `0x20091414` (at `0x20091874`), and only when every reason gathered
before `0x20091864` is zero (USB SEND, `0x0008`, VOX, break-in and the rest), so
the jacks rank below those sources. That routine first checks the MTU2
compare-done flags `0x20200003`/`0x20200004` (with TSR `0xfcff0305` bit 3 and
`0xfcff0325` bit 0); these are the re-sample windows that follow the radio's own
`TRAS`/`FTRAS` drive (the SEND gate, below), not separate external-timing
reasons. It then returns bit 0 = the `SENI` sense byte `0x20866df1` and bit 1 =
the `FSENI` sense byte `0x20866df3`, and the collector maps bit 0 to `0x0800` and
bit 1 to `0x0400`. A sense byte is the raw PPR bit, so 1 is the pin high, which
is "asserted" at the CPU. At the front this matches the schematic: PTT pressed
gives `FSENI` high (3.0 V against 0 V released, sheet 10-1). The same sheet has
`FTRAS`, asserted low, pull `MSEND` low through Q573 and Q572, so keying from any
other source also raises `FSENI`; that is why the jack read waits for the MTU2
window after stock's own drive. The polarity at the rear [SEND] jack is
**unknown**. In the
emulator, with each input injected (**confirmed (emulator)**): `SENI` high gave
reason `0x0800` and keyed, with `FTRAS` asserted and `TRAS` not; `FSENI` high
gave `0x0400`, with `TRAS` asserted and `FTRAS` not; each unkeyed on release. The
earlier reading of these as external-timing reasons was partly right: the timing
checks are there, but they gate the jack reads rather than being reasons of their
own.

**The keying sources are equivalent on the wire** (**confirmed (emulator)**, each
source driven in turn). CI-V `1C 00`, the front PTT (`FSENI`), the rear [SEND]
(`SENI`) and USB SEND all produce the same RF command words, in the same pin order
and with the same timing; they differ only in which of the two SEND lines they
drive. CI-V and USB SEND pull both `TRAS` and `FTRAS`; the front PTT pulls `TRAS`
only; the rear [SEND] pulls `FTRAS` only. This is the jack rule above seen from the
source side (`TRAS` for any reason except `SENI`'s `0x0800`, `FTRAS` for any except
`FSENI`'s `0x0400`), so no source drives the line it was keyed from.

**`0x0020`: USB SEND** (**confirmed (static)**). `0x20866df4` is `X+0x80` in the
export block `X` = `0x20866d74`. The I/O refresh `0x200a42a0` writes it on every
pass (at `0x200a42cc`), and `0x200a4178` zeroes it. Its value comes from
`0x200aa804(X+0x691)`, where `X+0x691` is copied every pass from the user setting
`0x20868d1c+0xf3` (at `0x20073d68`), the USB SEND item
([civ-set-items.md](civ-set-items.md), `0095`). The choice picks one byte of the
display CPU's input record at `0x206d7f1c`:

| USB SEND | Input byte | Display-CPU pin | Gate |
|---|---|---|---|
| 1 | `0x206d7f1c+3` (`CS2+0x59`) | P3_3 | `0x2020072a` bit 0 |
| 2 | `+2` (`CS2+0x58`) | P3_0 | `0x2020072a` bit 0 |
| 3 | `+6` (`CS2+0x5c`) | P10_13 | `0x2020072a` bit 1 |
| 4 | `+5` (`CS2+0x5b`) | P10_12 | `0x2020072a` bit 1 |

So the source is four display-CPU input pins, two per USB port. That they are
the bridges' RTS and DTR lines is now read on the service manual (sheet 10-11,
PDF page 91): the two USB bridges are the CP2102s **IC7051** and **IC7071**, and
each one's **RTS** and **DTR** handshake outputs are buffered (a dual digital
transistor Q7051/Q7052, LDTA114EE, with a 22 Ω series resistor) into that
bridge's pair of display-CPU input nets — IC7051 → `USKI1`/`USSENI1`, IC7071 →
`USKI2`/`USSENI2`. So the four pins are the two bridges' RTS and DTR lines
(**confirmed (manual)**); which of RTS/DTR is the keying line `USKI` and which
the SEND line `USSENI` within a bridge was not read cleanly off the dense
routing and stays **inferred** (the only two drivers are the bridge's RTS and
DTR). In the emulator with the
setting at 1, `CS2+0x59` high gave `X+0x80` = 1, reason `0x0020` and transmit, and
low unkeyed; `CS2+0x58` did nothing under choice 1 (**confirmed (emulator)**).

**VOX** (**confirmed (static)**). Two routines, both named by earlier readings,
do different jobs. `0x2009873c`, called from the operate loop at `0x2007492c`, is
the state updater: it sets bit 5 of `0x20200648` from the display CPU's VOX trip
`X+0x7a`; it latches the anti-VOX flag `X+0x7b` into bit 6 only while the
sequencer is idle, and clears it once `0x202cc740` reaches 20; and it holds bit 7
off until `0x2020053e` reaches 500. `0x20098808` is the bit-5 getter, which the
collector calls to raise `0x4000`.

When the set is already non-zero the current reason keeps priority.

**The collector and the tuners** (**confirmed (static)**; consistent with the
emulator's tune runs). The collector first ORs four busy tests: `0x20047fb8` (the
internal tuner), bits 6 and 7 of `0x20200578` (the external tuner),
`0x20092830` and `0x200292fc`. If any is set it returns at once **without**
writing the request word `0x2020056c`; when all are clear it writes its scan
there (`0x200919ac`). A tuner that holds the radio writes `0x2020056c` itself:
the internal tuner sets `0x0200` in its carrier steps (`0x2004a7a0`) and clears
it (`0x2004a7b0`); the external-tuner code writes `0x0010` while `EKEY` asks for a
carrier (`0x20092604`, `0x20092674`, `0x20092758`, `0x200927b8`); and
`0x20092e14`/`0x20092e38` set `0x0004` from the struct `0x2020057c` byte 1, whose only
writer is the `2A 01` setter (`0x20092d8c(1)` ← `0x20014240`) behind the tuner-ready test
`0x20092830`, so `2A 01` is the owner (**inferred**, 27 Dec 2026). The dispatcher
`0x20091b14` reads the word whoever wrote it. So the collector stands aside
during a tune, and the tune's reasons in the table above come from the tuner
code, not from the collector. Three of these routines (`0x20047fb8`,
`0x20092830`, `0x200292fc`) are also among the main dial's gates (section 10),
so those gates most likely mean "a tune is in progress" (**inferred**).

**The request and the published set** (**confirmed (static)**; corrected 25 Dec
2026, when the page gave both halfwords as the collector's output and left them
unreconciled). `0x2020056c` and `0x2020056e` are two u16s, the halves of the
aligned u32 at `0x2020056c`:

- `0x2020056c` is the **request** set. The collector reads `0x2020056e` first
  (`0x200915d8`) and writes its new scan to `0x2020056c` (`0x200919ac`) only when
  the scan differs from it. The tuner code writes the same halfword while the
  collector stands aside (above). When the collector's request goes from 0 to
  non-zero it also calls the PTT tuner start `0x20092ca4`.
- `0x2020056e` is the **published** (latched) set, and only the dispatcher writes
  it: `0x20091b14` reads `0x2020056c` and, if it differs, copies it to
  `0x2020056e` (`0x20091b3c`). When the published set goes from 0 to non-zero it
  records the first reason at `0x20200572` (`0x20091b38`); any non-zero value also
  goes to `0x20200570` (`0x20091b4c`).

Readers elsewhere (`0x20024994`, `0x20034ec4`, `0x2006ba28`, `0x2006c854`,
`0x20073a28`) all read `0x2020056e`. `0x200919c8` clears `0x20200568`…`0x20200575`
together and sets `0x20200569` to `0x40`.

The PTT tuner start `0x20092ca4` that the request's 0 → non-zero edge calls is SET 0038. Explicit
inhibit turns any reason into a popup and publishes zero. VOX holds while a 10 ms
counter is below `10·delay + 2 + extra`. The keyer FSM and the VOX detector
itself, which runs on the display CPU's side of `X+0x7a`, are **unknown**, as is
whether ACC SEND reaches software as an input (an independent static analysis
found no consumer).

### Modulation sources

Source per data index from `0x20868d55` (`0x20118e7a`): 0 MIC `1`, 1 ACC `2`,
2 MIC+ACC `3`, 3 USB `4`, 4 MIC+USB `5`, 5 LAN `8` (**confirmed (static)**).
ACC level knots 0/128/255 → 50/100/200, USB → 0/100/150 (linear between). Words:
`4a = 0x4a000000 | ACC/USB<<16 | LAN<<8 | MIC` (LAN forces MIC `0xff`); `49`
carries the VOX thresholds and the voice delay (b1:0); `40` carries TX bass and
treble in b15:8, and probably the compressor level in b23:16 (**unknown** — the source selectors `0x20034dc0`/`0x20034d78` do not pack word `40`, so b23:16's writer is still open, 27 Dec 2026; the word is built from template `0x40005555` (literal `0x2009c71c`) in `0x2009d488` and stored at `0x2009d550` to `0x206d5e78+0x100`, and the two BFIs at `0x2009d540`/`0x2009d548` insert `[r5,#0x87]`/`[r5,#0x88]` whose bit positions did not decode; a write-watch on `0x206d5e78+0x100` while stepping COMP level then bass/treble would settle it); `00`
b2/b1 mutes, b16/b15 CW/RTTY key. The source bits (1 MIC, 2 ACC, 4 USB, 8 LAN) are
chosen by `0x20034dc0`, which gives no source in CW, RTTY or PSK (**confirmed
(static)**). The source for the current data index is the MOD Input setting (SET
`0091`/`0092` for DATA OFF/DATA1 and so on, [civ-set-items.md](civ-set-items.md)):
MIC, ACC, USB and LAN each select different `00` low bits and `4a` forms, and USB
additionally sets `CS2+0x7a` (**confirmed (emulator)**, each source selected in
turn; the LAN form is as above).
Modulation, compressor and TBW filters are in the FPGA and **unknown**. The
compressor switch (V+1 bit 5, under "Power, supply and drive") also picks the
SSB TBW slot: `16 58` reads and writes `0x20868d1c+0x390` with the compressor off
and `+0x391` with it on (`0x2004d860`, `0x20015490`; **confirmed (static)** and
**confirmed (emulator)**). The data modes have their own TBW pair, separate from
`+0x390`/`+0x391` (**confirmed (static)**). CW, the RTTY FSK tones and the AM
carrier are formed in the RF FPGA from the `00` keying bits (b21 CW, b15 RTTY) and
these words, not from CPU audio: `DR_MOD` (the CPU's SSIF0 TX modulation stream,
section 7) stays silent when no audio source is selected (**inferred**;
[open-questions.md](open-questions.md#hardware)).

### Transmit words

What the main CPU sends when it keys (**confirmed (emulator)**, the main CPU driven
over CI-V with its sent words captured, unless marked).

**Word `00` per receiver.** Each receiver gets its own `00`, told apart by the
port-2 strobe that goes with it (P2_9 MAIN, P2_11 SUB, one pulse a word; logged
in the emulator). On the first pass of a key, bit 22 moves from MAIN to SUB: in
SSB MAIN goes `00400006` → `00000000` and SUB gets `00400006` (or the mode's
equivalent). MAIN gains b23 with `TXS` and b4 at the end of the TX delay; on
unkey SUB returns to `00000006` and MAIN to `00400006`. The full timed trace is
in the next subsection. What b22, b23 and b4 each enable is **unknown**. Word
`00` keyed, by mode, MAIN's three steps and SUB's word (**confirmed (emulator)**):

| Mode | First TX word | At `TXS` | End of TX delay | SUB |
|---|---|---|---|---|
| USB, LSB, AM | `00000000` | `00800000` | `00800010` | `00400006` |
| USB-D | `00000004` | `00800004` | `00800014` | |
| FM | `00000100` | `00800100` | `00800110` | `00400106` |
| RTTY | `00000806` | `00800806` | `00800816` | `00400806` |
| CW (`1C 00 01`) | `00200006` | `00a00006` | `00a10016` | |

The CW row matches the break-in trace below. A blank SUB cell was not recorded.
Corrected 25 Dec 2026: earlier versions gave a MAIN-only capture in which SSB went
to `00000002` (FM `00000102`), with a per-mode "MAIN `00` in TX" column from the
same runs. Those runs stalled before `TXS` because the emulator's inputs were
wrong (`REFULK` low, a ladder key read as held, wrong `TRVI` and `KEYI_` levels);
with correct inputs `00000002` occurs on neither receiver, and that column is
superseded by the table above.

b2 is MIC mute and b1 ACC/USB mute (**confirmed (static)**, the export map); b21 is
set in CW, b11 in RTTY and b8 in FM. Word `22` carries the transmit mode in b23:16
beside the receive mode in b15:8 (codes USB 00, LSB 01, CW 02, RTTY 04, AM 0a,
FM 0c; **confirmed (static)** and emulator).

**CW** (**confirmed (emulator)**). The Main firmware times the CW elements itself
and sends MAIN `00` bit 21 once per element. A paddle, a straight key (CW-KEY Key
Type, SET `0231`), the rear `KEYI_` input and USB CW keying (SET `0096`) all reach
it. With break-in OFF bit 21 still toggles with the key, for sidetone monitoring
only — nothing keys (the break-in trace below). **RTTY FSK** (**confirmed
(emulator)**): the mark/space is MAIN `00` bit 15, updated on each change of the
`RTKI` input (or USB DTR when USB Keying (RTTY), SET `0097`, selects it) and
inverted by RTTY Keying Polarity (SET `0043`). The FSK key reaches `00` b15
from export `0x20866d74+0x681`. The CW key is the display CPU's `KEYI_` input,
read through reason `0x2000` (above); export `+0x77`, which an earlier reading took
as the CW key, is not what the break-in reads (corrected 25 Dec 2026). With the
key driven in the emulator, `00` b21 follows the key and b16 rises with the keyed
carrier (next subsection). VOX detection runs off the main CPU, and where the
keyer's timing lives is **unknown**.

**XIT.** At key time XIT is applied on the wire, not in the dial frequency: with
XIT +1000 Hz, MAIN word `10` low rises by 1000 and word `15` becomes `fffc18`
(−1000, signed 24-bit); both are restored at unkey. `1C 03` reports the transmit
VFO without XIT. CW receive uses the same pair for the pitch offset (`10` +600,
`15` −600), and CW transmit returns `10` to the dial frequency. In split, `1C 03`
reads the SUB frequency and transmit uses the SUB receiver's words.

**Word `14`, the raw power request.** `14 0A` goes out at once, in receive and
transmit alike, as `140000`*rr*: requests 0, 3, 26, 128, 255 sent `00`, `03`,
`1a`, `80`, `ff`. It is the operator's request, not the calibrated power reference
and drive below, which travel separately to `CS2+0xa4`/`+0xa5`.

### The T/R sequence on the wire

What the main CPU sends, and when, as it keys and unkeys (**confirmed
(emulator)**: stock Main 1.45, settings seeded from All Reset, nothing
transmitted, times in emulated time; SSB, TX Delay OFF; t = 0 at `SEND`, the
first pass that asserts `TRAS`/`FTRAS`). Words are RF-FPGA command words: the
selector, then the payload; `00` is given as the whole word. The receiver is the
one whose strobe pulsed with the word (P2_9 MAIN, P2_11 SUB).

**The order, measured from the key edge with TX Delay OFF** (**confirmed
(emulator)**, a second run 26 Dec 2026 agreeing with the capture below): `TRAS`
and `FTRAS` go low; `RXS` goes low and MAIN word `00` moves to a transition form
at about 0.1 ms; then the `CS2` drive and latch bytes and the mod-source word `4a`
go out; `TXS` goes high with the MAIN `00` TX bit at about 3.3 ms (about 3.8 ms
when the key followed a mode change); and MAIN `00` bit 4 is set at about 7 ms. On
unkey the pins are released and bit 4 is cleared; `TXS` goes low and the words
return to receive at about 5.1 ms (about 2.1 ms in CW); and `RXS` goes high with
drive 0 at about 8.3–8.8 ms. Word `4a` is the mod-source word (below, "Modulation
sources"). The exact word-by-word capture:

| t (ms) | Lines | Words and stores |
|---:|---|---|
| 0 | `TRAS` and `FTRAS` asserted | |
| 0.08 | `RXS` off | MAIN `00` `00400006`; in the same pass `CS2+0x98` → `0x80`, `+0xa5` (drive) written, `+0xaf` `0f` → `0d`, `+0xb0` bit 27 cleared |
| 0.19 | | MAIN `00` `00000000` |
| 0.30 | | MAIN `4a` `640000` |
| 0.41 | | SUB `00` `00400006` |
| 0.52 | | MAIN `01` `008008` |
| 3.77 | `TXS` on | MAIN `00` `00800000`, `44`/`45` `180064`; SUB `21` `096001`, `22` `000003` |
| 5.3 | | `01` `000008` |
| 7.29 | | MAIN `00` `00800010`: the end of the TX delay |

With TX Delay at 20 and 30 ms only that last word moved, to 20.0 and 30.0 ms;
`TXS` still came on about 3.5 ms after `SEND`. So the TX Delay setting is the
whole time from `SEND` to the keyed word, not an addition to 7 ms. That `TXS`
comes on as state 1's seven ticks end is **inferred** from the timing.

| t (ms) from unkey | Lines | Words and stores |
|---:|---|---|
| 0 | `TRAS` and `FTRAS` released | MAIN `00` `00800000` |
| 5.07 | `TXS` off | MAIN `00` `00000006`, `44`/`45` `100064`, `4a` `000000`; SUB `00` `00000006`, `21` `096201`, `22` `000103` |
| 6.4 / 8.5 | | MAIN `01` `008008` / `008009` |
| 8.6 | `RXS` on | MAIN `00` `00400006`; drive 0 |
| 9.3 | | MAIN `00` `00400406`; `CS2+0x98` `0x80` → `0xc0` → `0xc9` |

Two more latch stores ride these transitions (**confirmed (emulator)**, 26 Dec
2026). As `TXS` comes on, stock rewrites DAC channels 0–4 together (the `+0x9c`
mask set to `0x1f`). At unkey it forces the latch dirty word `CS2+0x8c` to `0x12`
(`+0x92` and `+0x9a`), the pair cleared at key-down being `+0xaf` bit 1 and
`+0xb0` bit 27; what those two bits drive is **unknown**.

Words `44` and `45` are the USB and ACC outputs (section 3; b20 AF, b19 IF), so
their top byte `0x18` in transmit has both bits set and `0x10` after unkey has
AF alone. The sequencer's tick is 0.5 ms of MTU2 time; MTU2 channels 0, 3 and 4
run at P0φ/1 (TCR = 0, **confirmed (static)**), and stock computes all its timing against a
hardcoded **P0φ = 32 MHz**: the microsecond comparator `0x20005e54` divides by a baked-in double
`32000000.0` (at `0x2000606c`), not by a runtime `FRQCR`→EXTAL calculation
([hardware-reference.md](hardware-reference.md#clocks)). So every time here is quoted at 32 MHz.
EXTAL is not independently pinned, but stock's other timed waits (the OSTM1 10/30/90/200/700 ms
delays, the 90 ms standby-key qualification) use the same 32 MHz constant and behave correctly, so
a materially different real rate would break those too; an earlier note put the board near
33.33 MHz, which the firmware does not support and is withdrawn.

**CW and break-in** (**confirmed (emulator)**). With break-in off, key down sends
only `00` `00600406` (b21 is the key) and key up `00400406`; nothing keys. With
semi or full break-in:

| t (ms) from the key edge | Key down | Key up |
|---:|---|---|
| 0 | `SEND`, `RXS` off; `00` `00400006`, `00200006`; `10` `80dba0` | `00` `00810016` |
| +2.0 | | `SEND` released; `00` `00800006` |
| +3.5 | `TXS` on; `00` `00a00006` | |
| +4.1 | | `TXS` off |
| +7.0 | `00` `00a10016`, the keyed carrier | |
| +7.6 | | `RXS` on; `00` `00400006`, then `00400406` |

Semi break-in holds for `0x20200166` ticks after key up. The hold is the **BK-IN
delay setting**: the hold computation `0x20034680` reads settings byte
`0x20868d1c+0x38e`, which is the same byte CI-V `14 0F` (BK-IN delay) reads
through `0x20015034` (**confirmed (static)**, 27 Dec 2026). With the seeded
settings the hold was too short to see. The direct store into `0x20200166` is
still open — both references to it (`0x20091700` and the display routine
`0x200249ac`) are reads, so it is probably written by a table-driven SET-apply
(**inferred**); a write-watch on `0x20200166` across a key-up would settle it.

The unkey is mode-dependent, and the difference is real and reproducible
(**confirmed (emulator)**, two independent emulators): `TXS` drops about 3 ms
sooner in CW than in SSB — about +2.1 ms after `SEND` releases in CW (the `+4.1`
row above, with `SEND` gone at `+2.0`) against +5.07 ms in SSB (the unkey table
above). A second signal agrees at matched phase: the sequencer's flag byte
`0x20200569` steps `0xb0` → `0x10` at about +1.5 ms in CW against +4.5 ms in SSB.

### Power, supply and drive

**Reference** `0x20035b18` (**confirmed (static)**): request `0x202014d8`, capped
at 128 while bit 2 of V+1 is set (V = `0x208686c4`, so EEPROM `0x1101`); the same bit
stops the tuner storing presets (**confirmed (static)**). It matches the tuner's
Emergency mode (50 W, section 4's tuner note), but that name is **unknown** in the
code; thermal inhibit → 0; otherwise per-band
calibration bank (index from `0x2012ade6`) with five knots at request 0, 3, 26,
128, 255; below 3 a linear extension clipped at 0; supply limiter; thermal
reduction cap; target `0x20200195`, slewed **one code per pass** to `0x20200194`;
AM multiplies by a per-bank byte /255; publish `0x20866db6`. Output channels 6
(power) and 7 (drive) reach **`CS2+0xa4`/`+0xa5`** with dirty mask `CS2+0x9c`.
Codes, not watts; rated 1–100 W, AM 1–25 W (**confirmed (manual)**, Basic 11-1).
Below, C+*n* is offset *n* in the calibration record at `0x20869a64`, restored
from EEPROM `0x3ec0` (section 3).

**Drive** `0x20035e60` (**confirmed (static)**; corrected 25 Dec 2026, when the
earlier summary gave "three frequency-dependent knots") interpolates over the
current power code `0x20200194`, not over the request. Its knots are at x = 0,
C[0x23 + 5·bank] and C[0x24 + 5·bank], with three y bytes per drive group, and it
is flat above the top knot. It then adds the drive trim, settings byte
`0x20868d1c+0x392` less 128, and clamps the sum to 0–255. Whether the trim is
added is decided at `0x2003607c`…`0x200360ac` (**confirmed (static)**):

- in SSB, only with the speech compressor on **and** data mode off (bits 0–1 of
  the transmit record's byte 14 both 0);
- in every other mode, always;
- never while bit 7 of `0x20200578` (the external tuner), `0x20047fb8`,
  `0x20092830` or `0x20029454` is active.

The compressor switch is bit 5 of V+1, V being the live receiver settings block
`0x208686c4` (EEPROM `0x1100`): SPEECH COMPRESSOR ON, CI-V `16 44`, set by
`0x2004d83c` and read by `0x200152d4` (**confirmed (static)**); in the emulator
`16 44 01` set the bit and `16 44 00` cleared it (**confirmed (emulator)**).
Corrected 25 Dec 2026: earlier versions left V and the bit's meaning unknown.
The trim's menu name is **unknown**. The drive has its own slew and publishes
`0x20866db7`.

**In the emulator** (**confirmed (emulator)**; the laws were checked against a
synthetic calibration record, so no code they produced is a radio's and none is
given). Request 0 still gave a small non-zero power code. The power code
(`CS2+0xa4`) and the drive slewed one step per 0.5 ms pass, 123 codes in 61 ms,
and the channel mask `CS2+0x9c` changed while they moved. All six modes and eight
HF bands keyed with the same codes when every drive group had the same
calibration knots.

**Supply** (**traced**). Two raw thresholds per band class from calibration bytes
and a board profile; raw supply from ADC channel 3 (`0xe8005806` >> 6), filtered
so falls pass at once and rises only beyond +20 counts. The limiter interpolates
power between the thresholds: a fold-back, not an on/off trip. The fold-back
`0x20035acc` derives its knots at start-up into `0x202001a0`; in the emulator it
did not move the power code, and the condition under which it is called is
**unknown**.

**Thermal** `0x20034a84` (raw from `0x206d7f36`; all 1,024 values traced,
**confirmed (static)**):

| Action | Rising | Clears |
|---|---:|---:|
| reduction (`b6` bit 5) | ≥ 706 | ≤ 639 |
| inhibit (`b6` bit 3) | ≥ 772 | ≤ 706 |
| fan latch | ≥ 157 | < 138 |

The thresholds come from a 14-row ROM table at `0x20118e8e`, which the evaluator `0x20034a84`
reads through a literal pointer at `0x200358a4` (**confirmed (static)**). Each row is a raw u16, a
fan u16, a fan-hold byte, a pad byte and a flags byte whose bits 0–1 are the reduction and bits
2–3 the inhibit, a field of 1 meaning "set" and 2 meaning "keep". The routine uses the highest row
whose raw value is at or below the reading; a reading that falls exactly onto a row's raw value
from above takes its flags from the row below, and that is the hysteresis in the table above. Both
inhibit transitions unkey the latch; cooling does not re-key.

It runs when the counter `0x202cc773` reaches 10, and at once whenever bit 4 of
`0x20200569` (transmit) changes. The counter block is advanced by the tick code
`0x2008e378` once every 200 of its passes (`0x2008eb44`), and the tick code runs
on every second MTU2 channel 3 compare, whose ISR `0x20005c0c` adds 8000 to
TGRA_3 (250 µs at the firmware's 32 MHz, §4). So the block advances every
100 ms, and the thermal check runs about once a second and on every T/R edge
(**confirmed (static)**). Corrected 25 Dec 2026: an earlier version gave four
sensor values as thermal stages; they were values injected to cross the
thresholds, not thresholds.

In the emulator (**confirmed (emulator)**), sensor values injected at
`CS2+0x70` on either side of each threshold set and cleared the reduction
(`b6` bit 5) and the inhibit (`b6` bit 3) as the table predicts. The inhibit
unkeyed the radio, set the power code to 0 and refused a new key.

The fan command `X+0x52` is interpolated between the rows, from 162 at raw 157
to 346 at raw 508 and above; rows 0 and 1 (raw below 157) give 0, or 162 while
the fan-hold byte `0x2020019d+1` is set (**confirmed (static)**). It is copied
to `CS2+0x84` only while `CS2+0x78 == 0`, then `+0x78 = 2`:
a stalled display CPU delays fan updates. The display CPU writes it to its
second PWM word (`0xfcff50ea`, `SUB:0x2005ea9c`). The thermal raw value is the
fifth display-CPU u16 (`CS2+0x70`, section 2). No Celsius law is known.

**DPD** (**confirmed (static)** unless marked; locations and contract only, no
values). Available outside CW, RTTY, FM, PSK and the data modes, on the 15 DPD
bands of the band descriptor, or while the adjust runs. `16 67` (`0x200115a4`) is
refused in transmit. While DPD is active the power reference is pinned to knot 4
(the source's numbering) and a separate five-knot digital gain (`0x20029520`) carries the power
setting instead.

| What | Where |
|---|---|
| User DPD tables | receiver settings block (`0x208686c4`) from `+0x2fa`, EEPROM `0x13fa` onward |
| Their valid bits | `+0x464`, EEPROM `0x1564` |
| Factory fallback | RAM `0x20869afc`, EEPROM `0x3480`, 194 bytes, valid bits at `+0xb6` |

The user tables sit inside the receiver block that Save Setting copies byte for
byte, which fits the settings file's separate "DPD Adjust" load option
([eeprom.md](eeprom.md#what-the-settings-file-carries); the tie is **inferred**).
The 194-byte factory span is the whole of what [eeprom.md](eeprom.md) calls
calibration block 2.

**The DPD adjust is a firmware transmit sequence.** The runner `0x2002a280` keys
the radio itself through `0x2020056c` bit 8, steps the power request through a
table (`0x20117a14`), measures the RF reply of class 10 at each step, and aborts if
SWR exceeds 2.0 or 1.5 (by step) or on a timeout; results are saved per value. It
transmits at power: never run it on a radio without a proper load.

What `16 67` stores is read two ways. The IC-7610 Emulator session has it store
`0x208686d5` (EEPROM `0x1111`), the byte the 24 Nov 2026 analysis also gave as the
DPD enable. An independent static analysis, 25 Dec 2026, takes "enable" only as
an inference and leaves open what `0x200115a4` writes and whether `0x208686d5` is
one value or one per band. That `16 66` is the TX inhibit, used with the IC-PW2,
setting bit 5 of `0x202014b9` and unkeying at once (`0x20011514`), is confirmed by
both readings.

**Transmit meters** (**confirmed (static)**; each law also **confirmed
(emulator)** with its inputs injected, against a synthetic calibration record, so
the laws, offsets and published points are given here and no unit's values). The
ADC copy `0x200a4d04` gathers the inputs into `0x20867374`. The CI-V meter kinds
(`0x20068abc`: 1 Po, 2 SWR, 3 ALC, 4 COMP, 5 Id, 6 Vd) scale each law's result,
on a full scale of 17293 (knot table `0x20128978`), by 255/17293:

| CI-V | Input | Law |
|---|---|---|
| `15 11` Po | forward, `CS2+0x68` (transmit only) | five calibration knots per bank, x at C+0x0c…0x14 (HF) or C+0x16…0x1e (50 MHz), y at C+0x20…0x24 or C+0x25…0x29 (layout below); the top knot gives 213, which is 100 % |
| `15 12` SWR | forward F and reflected R, `CS2+0x68`/`+0x6a` | G = 1023·(R − c1·F/c0)·g / (256·F), and 0 for F ≤ 20. G = 204 and 341 are SWR 1.5 and 2.0 (3.0 is 511), which reach CI-V as 48 and 80, Icom's published scale |
| `15 13` ALC | `CS2+0x6c` (transmit only) | linear through two knots C+0x2e/+0x30 (+4 per bank), which map to 0 and 8191 (CI-V 120, the top of the ALC zone), extrapolated above |
| `15 14` COMP | RF reply class 2, bits 23:16 | knots at 0/42/85/127/170/255; stored at `0x200a4958` only when `0x2009c278` and a DSP-mode test pass. `0x2009c278` tests the sent-word shadow `0x206d5e78` (bit 23, then its `+0x14` and `+0x40` fields), not the compressor switch (**confirmed (static)**), so the meter stayed 0 in the emulator even with `16 44 01`. The gate passes only when `0x206d5e78+0` b23 is set, the `+0x14` field is 0 or 1 and `+0x40` b23:16 is non-zero; the siblings `0x2009c2b8`/`0x2009c2ec`/`0x2009c330` test the same `+0x14` field for `{2,3}`/`{4,5}`/`{4,5}`, so it is a **mode-class selector** (the width of the `+0x14` extract is **inferred** — its opcode `0x2009c290` did not decode) |
| `15 15` Vd | main ADC channel 3 | fixed law, not calibrated: handler `0x20067250` (kind 6) feeds the generic four-knot interpolator `0x20006524`; x-knots at `0x2012878e` are {0, 543, 706, 869}, y-knots at `0x20128796` are {0, 10284, 12241, 14335}, both in ROM |
| `15 16` Id | main ADC channel 4 (finals; driver Id is channel 6) | fixed law, not calibrated: handler `0x200672d0` (kind 5), peak-held at `0x20200334+20`/`+22`, feeds the same interpolator; x-knots at `0x2012879e` are {0, 297, 595, 892}, y-knots at `0x201287a6` are {0, 5233, 11195, 16383}, both in ROM |

So the two supply meters read their knots from ROM and reference no calibration
record — literal-pool pointers to ROM data words, which is why "not calibrated"
holds. Po, SWR and ALC, by contrast, load their knot pointers from C
(`0x20869a64`, literal pool `0x20067930`); that is what makes those three
per-unit, and only their layout and offsets are given here, never a radio's
values. COMP's law table is in ROM too, near `0x201287f0` (**confirmed
(static)**; the COMP address approximate). Source of the Vd/Id and COMP tables
and the Po/SWR/ALC cal-record dependence added 26 Dec 2026.

**The Po knots in C** (**confirmed (static)** for the layout; C is
`0x20869a64`, section 3). Each bank has five u16 x-values and five byte y-values:

| Bank | x (u16) | y (byte) |
|---|---|---|
| 0, HF | C+0x0c, 0x0e, 0x10, 0x12, 0x14 | C+0x20, 0x21, 0x22, 0x23, 0x24 |
| 1, 50 MHz | C+0x16, 0x18, 0x1a, 0x1c, 0x1e | C+0x25, 0x26, 0x27, 0x28, 0x29 |

The pairing comes from the calibration-item descriptors around
`0x20124d2c`…`0x20124fa0`, which pair the bytes C+0x21…0x24 with the u16s
C+0x0e…0x14 and C+0x26…0x29 with C+0x18…0x1e. Knot 0 of each bank (C+0x0c,
C+0x16, C+0x20, C+0x25) has no adjust item, and `0x200072d8` copies C+0x0c over
C+0x16 at every restore, so bank 1's first x always equals bank 0's. That these
are the Po knots is **inferred**, from the transmit-side reading that has the Po
law read C+0x0c and C+0x16. The drive law's knots C+0x23/+0x24 (+5 per bank,
above) fall on y-values 3 and 4 of each bank; whether the drive law reads the Po
y-values or the two readings differ on an offset is **unknown**. Per-unit
values are not given.

Po, SWR, ALC and COMP read 0 unless output-phase bit `0x10` is set, which is one
of the bits the output stage drops (below); with `REFULK` low, the emulator's
default, every transmit meter reads 0. Tuner power and tuner SWR (`TPWRL`,
`SWRL`) are main ADC channels 1 and 2.

**The SWR gain** g is derived once, into `0x20200376`, at start-up (`0x20068a2c`)
and after a service adjustment, not on each reading: g = 85·c2 / (c3 − c1·c2/c0),
from the four constants at C+0x3a (bank 0) and C+0x42 (bank 1). With an all-zero
calibration record SWR always reads 0 and ALC sits at full scale (**confirmed
(emulator)**).

The inputs were placed in the emulator (**confirmed (emulator)**, values injected
at each offset; an independent static analysis, 25 Dec 2026, could not establish
the mapping from static evidence). `CS2+0x68`, `+0x6a` and `+0x6c` appear at
`0x20867374+0x5c`, `+0x5e` and `+0x60` (forward, reflected, ALC) only while keyed,
reading 0 in receive, and follow a change made while keyed. They do not move when
the RF power request is set to 0 or 255, so they are sensor inputs, not values the
main CPU derives. So the power and meter laws are known, and what a radio reads
depends on its own calibration (answered 25 Dec 2026; formerly "the power codes
and CI-V meter values are unknown",
[open-questions.md](open-questions.md#answered-since-the-last-version-of-this-page)).

**RF output stage** `0x200aa228` (**confirmed (static)**) indexes table
`0x2012fe5d` by exported state; it writes **P8_15** (PSR8 mask `0x8000`) from phase
bit 4 and **P11_12** (PSR11 mask `0x1000`) from two routed enables, forced low by
`0x202006ee` bit 1. These pins are not yet joined to PA nets. It also drops the
sequencer's output bits `0x16` when **either** **P0_5 `REFULK`** reads low **or**
`0x202006ee` bit 1 is set, so in transmit the flags read `0xa8` instead of `0xbe`,
`TXS` (P8_15) is never driven and the transmit meters never come on (**confirmed
(static)** and **confirmed (emulator)**; the emulator leaves `REFULK` low unless it
is held high). `0x202006ee` bit 1 is the ladder keys' held-key flag: when the key
line at `CS2+0x76` reads as a held key, the ladder decoder `0x2004b0ec` sets `0x202014b9` bit 2,
and the boot-time apply-mode path (`0x20045b70`) sets `0x202006ee` bit 1 from it (section 10). The
decoder is not boot-only: it is reached periodically through its caller chain (`0x20045140` →
`0x2004c870` → `0x2004b0ec`, the period itself **inferred**). It does not read `CS2` directly but a
Main-RAM mirror of the two ladder lines (base `0x20867374`, line 2 at `+0x7a`) that mirrors the
display-CPU-filled `CS2+0x74`/`+0x76` (the mirror and its copier are **inferred** — the copier is
not located); it trips the flag when line 2 reads low or held (`value >> 2 ≤ 78`, distinct from the
`79..229` window of the ordinary key decode) and rewrites `0x202014b9` bit 2 on each pass,
debounced by a counter at `0x202cc710+0xc` that must reach 10 before it acts and is cleared when it
does — which accounts for the roughly 1.5 s seen below, the per-count rate being unread so the
1.5 s ⇒ 10 counts mapping is **inferred**.
The key-sense field at `CS2+0x76` is itself live: the display CPU re-samples and
republishes it at about 2 kHz, so a momentary drop to 0 is restored within about
200 µs and nothing here is latched at power-on (**confirmed (emulator)**). The
inhibit follows that line at runtime, not only at boot (**confirmed (emulator)**, resolved 26 Dec
2026): with `CS2+0x76` held at 0 after boot, within about 1.5 s stock sets `0x202014b9` bit 2 and
`0x202006ee` bit 1, and TRANSMIT then gives `0x20200569` = `0xa8` (inhibited), not the keyed
`0xbe`; letting the line go clears both bits within about 1.5 s and TRANSMIT gives `0xbe`. So the
check is re-run continuously, the inhibit tracking the line each way. The runtime rewrite of `0x202014b9`
bit 2 is thus accounted for (the decoder above); what a static caller-scan still does not find is
the runtime copy *from* `0x202014b9` bit 2 *into* `0x202006ee` bit 1 — only the boot apply-mode
path does that directly — so that last hop is proven to exist at runtime but is not yet located (an
earlier reading had taken the flag for latched at boot; corrected 26 Dec 2026). Released, the ladder reads full scale. That a
locked reference reads high on a radio is **inferred**.
**SEND gate**
`0x200aa1a4` (**confirmed (static)**, requests 0/1/255 and four sense patterns
traced): request bytes `0x20866df0`/`df2` drive **P8_13 `TRAS`** and **P10_13
`FTRAS`** through PSR8/PSR10 with mask bit 13 only, zero → pin high, non-zero →
pin low; P8_12 `SENI` and P10_12 `FSENI` (PPR bit 12) are read into
`0x20866df1`/`df3`, independently of the request. Electrical polarity at the
jacks is **unknown**. **When they assert** (**confirmed (static)**, and in the
emulator while keying SSB): `TRAS` for any reason except `0x0800`, `FTRAS` for any reason
except `0x0400`, both at once on the first pass with a reason, **before** the TX
delay; the keyed word follows 7 ms later with TX Delay OFF, or after the TX Delay
itself when one is set (the T/R sequence above). Since `0x0800` is `SENI` and `0x0400`
is `FSENI` (above), a jack never drives the line it was keyed from: keyed from
`SENI`, the emulator showed `FTRAS` asserted and `TRAS` not, and keyed from `FSENI`
the reverse (**confirmed (emulator)**). Because each jack is one
wire used both ways, `0x200aa130` (front) and `0x200aa0bc` (rear) re-read the
input with the radio's own drive released, after an MTU2 channel 0 compare of
`0xc80` counts. Channel 0 counts at P0φ/1 (TCR = 0, **confirmed (static)**), so
that is 100 µs at the firmware's 32 MHz (§4). These
re-sample windows are the compare-done flags `0x20091414` checks before it
reports the jacks (above). **TOT** (`0x20091cec`, SET 0031 at settings byte `0x20868d1c+0xb3`): a 100 ms counter with a
limit table chosen by that byte, which indexes {off, 3, 5, 10, 20, 30 min} =
{0, 180, 300, 600, 1200, 1800 s} through table `0x2012f020`; at the
limit it clears the request latch **only**, so it governs the panel TRANSMIT and
CI-V latch and leaves a held PTT, [SEND] or key running (**confirmed (static)**). In
an emulator run the state byte armed and the counter ran, but the limit was not
reached, so the limit behaviour itself is static-only. **Tuner:** PTT Start (SET 0038, settings byte `0x20868d1c+0xbd`) can start the internal tuner
`0x20048124` or an external one `0x20092610` on the first request; emergency mode
limits 50 W (**confirmed (manual)**, Basic 7-4).

**Internal tuner** (**confirmed (emulator)**). Its state machine is `0x2004a4b8`;
`0x20048124` above is only the PTT-start entry into it. The machine holds the radio
in transmit by writing `0x0200` to the request word `0x2020056c` in its carrier
steps, while the collector stands aside (**confirmed (static)**). Its per-antenna
linked preset lists are in the block at `0x20869414` (section 8; **confirmed
(static)**). `1C 01 02` sets the tune power
reference and keys with reason `0x0200`. The radio unkeyed after `SWRL` (main ADC
channel 2) was stepped down to `0x10`, and the tuner stayed on. Whether the tune
ends on the SWR level or on its 266-step limit is **unknown**.

**External tuner lines** (**confirmed (static)**; corrected 25 Dec 2026: earlier
readings had `ESTA` and `EKEY` the wrong way round and put `ESTA` at input byte
`+0xf`). The main CPU **drives** `ESTA`: bit 6 of `0x206d7f0c` goes out through
`CS2+0x80` to the display CPU's P3_1, held low while tuning (`0x2009245c`). It
**reads** `EKEY`, the display CPU's P3_2, at `0x206d7f1c+0x10` (`CS2+0x66`) into
bit 0 of `0x20200578` (`0x20092a6c`); in the emulator, `CS2+0x66` = 1 cleared
that bit (**confirmed (emulator)**). Input byte `+0xf` (`CS2+0x65`) is a P0_4,
but the display CPU's P0_4 (PPR0 bit 4, `SUB:0x20009ec0`), not the main CPU's
`HSK1`. The tuner code uses it as a second input (`0x200923a4`, `0x20092900`):
only while it reads 0 does it set bit 7 of `0x20200579` and bit 5 of
`0x2020057a`, and in the emulator `CS2+0x65` = 1 cleared both (**confirmed
(emulator)**).

**An external tune cycle** (AH-type tuner; **confirmed (emulator)**). While
`CS2+0x65` reads 0, ATU commands go to the external tuner, and `ESTA`
(`CS2+0x80`) drops at once. `EKEY` (`CS2+0x66`) = 1 keys a carrier at tune power,
reason `0x0010`, and `EKEY` = 0 stops it. With no `EKEY` the cycle ends with code
`0xf1` and `ESTA` returns to 1. So the display CPU's P0_4 acts as the
external-tuner-present sense; its net is **TCON** (SUB CPU ball AB9, pulled up
10 kΩ to 3.3 V — the tuner-connected sense; service manual, sheet 10-10, PDF
page 90). The [TUNER] jack itself carries GND, `EKEY`, +14 V and `ESTA` (Section
3, PDF page 9; **confirmed (manual)**). The tuner's transmit
request, `0x2020056c` = `0x0010` while it holds `EKEY`, is bounded by two timeouts
(**confirmed (static)**); their lengths were not read, and a full tune cycle against
a tuner that answers has not been run.

**Protection: what the main CPU enforces, and what it does not** (**confirmed
(static)**, by cross-references across the image). It enforces explicit inhibit
(`16 66`), thermal inhibit and reduction, the supply foldback, the `REFULK`
output-stage gate, zero drive in the idle phase, TOT (latch only), the busy-tuner
and busy-DPD holds, the emergency cap of the request at 128, and the clear of the TX
latch on a LAN session end (`0x200fabac`, run every operate-loop pass, gated by the flag
`0x20201504`; corrected 26 Dec 2026 from "a LAN client timeout (`0x200fab38` →
`0x200fabac`; units unknown)" — see "Key and unkey"). It does **not** run an
ALC loop: the ALC sample feeds only the meter and the display. There is **no SWR
trip or SWR foldback** outside the DPD adjust (which aborts on SWR, below), **no
drain-current (Id) trip**, and the supply limit is a linear foldback, never a trip.
So a mismatched or failing load is not dekeyed by firmware; whatever protects the
PA against it is in the analogue ALC/APC network or the FPGA (**inferred**;
[hardware-reference.md](hardware-reference.md#protection-sensors)). Two
independent static readings agree that there is no software SWR trip or foldback
(the IC-7610 Emulator session's and an independent static analysis, 25 Dec 2026),
and the emulator confirms it: keyed into SWR 2.0 and into infinite SWR, the radio
neither tripped nor folded back (**confirmed (emulator)**).

**If Main dies** (**unknown**). Every timeout above runs on Main; the last power
code stays in CS2 and no independent dekey has been found. A Main watchdog reset is
a power-on reset that tristates Main's own `TXS`, `RXS`, `TRAS` and `FTRAS`
drivers, so the T/R lines then sit at their board pull levels and it is the pulls,
not a held driver, that decide whether a reset leaves the radio keyed
([hardware-reference.md](hardware-reference.md#7-failure-behaviour-and-emergency-stop)).
A replacement must hold
transmit authorisation false through start-up, missing calibration, stale
sensors, invalid frequency, fault and peer failure, with a bounded dekey that
fails closed (**inferred**, requirement). ACC SEND is a bidirectional low-to-TX
line (output sink ≤ 200 mA; **confirmed (manual)**, Basic 13-2).

**Open questions.** Keyer, VOX and tuner algorithms (the tune's end condition;
the semi break-in hold's source setting is the BK-IN delay, above, but the direct
store into `0x20200166` is still open); when the supply fold-back is called;
COMP's gate (what `0x2009c278` needs in the sent-word shadow); PA/bias/relay nets and reset levels; the analogue ALC/APC loop's limits and any hardware SWR or current
protection (the firmware has none, above); sensor scales; any independent
CPU-loss path.

---

## 5. Scope and I/Q

**Acquisition** (**confirmed (static)**). `0x200a8a0c(rx, ctx)` acts only with
SPSR bit 6 high: select the receiver, SPCR `0xc8`, send `0x90`, state 1. State 1
sends one dummy byte; state 2 reads a header whose **high nibble must equal sent
control byte 6's high nibble** and whose **low nibble must differ** from the last
accepted tag (`0x202006fb+5+rx`), else stop (SPCR 8, state 0). Data phase:
invalidate `0x206d7fe0`–`0x206d8291`, start DMA1/DMA2, SPCR `0xe8`; DMA1 completion
stops and sets state 4. Cancel `0x200a8a7c` stops without inventing a row. A row is
**689 magnitude bytes**, not complex samples.

**Normaliser** `0x200a9c6c` (**traced**): reference u16 at `0x20866d74+0x2c8·rx+0xdc`;
`out[k] = clamp(raw[k] + reference/5 − 80, 0, 200)`, k = 0–688, no clamp of the
reference. UI reference −30…+10 dB is codes 0–400, `dB = (code−300)/10`; one count
is 0.5 dB relative, with no dBm origin. Main's mode centre `0x2007cb00` offsets
USB +1500 Hz and LSB −1500 Hz in centre mode; rows are corrected by `0x200a95c0`.

**Export to the display CPU** (`0x2007e518`, **traced**). If `CS2+0xb8` is non-zero,
return. Otherwise pick at most one pending row (MAIN first), copy it to
`CS2+0xba`, write metadata and selector `CS2+0xb9` (0 none, 1 MAIN, 2 SUB), then
`CS2+0xb8 = 1` **last**. `SUB:0x2000af24` imports, resets history on a geometry
change and clears `+0xb8`/`+0xb9`.

| CS2 | Content |
|---|---|
| `+0xb8` / `+0xb9` | ready / selector |
| `+0xba`–`+0x36a` | 689 levels, legal 0–200 |
| `+0x36b`–`+0x372` | MAIN: enable, centre/fixed, HOLD (`+0x36d`), five geometry bytes |
| `+0x373`–`+0x37a` | SUB, same layout (HOLD at `+0x375`) |
| `+0x37b`–`+0x382` | two settings bytes, MAIN and SUB speed selectors (two each), one setting, one Main flag |

The display CPU's height and colour lookups (`SUB:0x2000a518`, `SUB:0x2000a50c`)
each have 201 entries and do not clamp, so levels above 200 read past the tables
(**traced**). History is 212 rows × 689 bytes, owned by the display CPU. Centre
spans ±2.5…±500 kHz; averaging, max hold, scroll, palette and dual layout
arithmetic are **unknown**. CI-V `27 00` output formats are in [civ.md](civ.md).

**HOLD** (**confirmed (static)**, `0x20013d2c`, `0x2007e5b4`, `0x20058244`,
`0x2000f888`). `27 17` sets b6 of `0x20200476[rx]`. It reaches the display CPU
twice, and both copies are written:

- `0x2007e5b4` copies it to byte 2 of the receiver's row header at
  `CS2+0x36b + 8·rx` (table above): `+0x36d` MAIN, `+0x375` SUB. `+0x373` is
  SUB's header base, not its HOLD byte.
- `0x200582dc`, in `0x20058244`, copies it to byte `+0x24` of the receiver's
  settings record at `CS2+0x1880 + 0x34·rx`: `+0x18a4` MAIN, `+0x18d8` SUB.

The main CPU also stops passing that receiver's new rows on: `0x2000f888` skips
setting the row-refresh flag `0x20202992+0xe0+rx` while the bit is set. Changing
sweep speed, VBW or RBW clears the bit (`0x20051168`, `0x2007e9a8` and others).

In the emulator (**confirmed (emulator)**): MAIN `27 17 00 01` took `+0x36d` and
`+0x18a4` from 00 to 01, and `27 17 00 00` reversed both. SUB `27 17 01 01`, with
the dual scope on, took `+0x375` and `+0x18d8` from 00 to 01, and turning it off
reversed both. SUB's settings record is written only once the dual scope is on:
in single-scope mode SUB HOLD changes no CS2 byte at all. In the same pass MAIN
HOLD also moved `+0x18a8` from 02 to 01 and `+0x1894` from 0 to `0x05f5db24`, and
SUB HOLD moved `+0x18cc`; what those fields mean is **unknown**. HOLD never goes
out on RSPI3, so the FPGA keeps computing.

**Scope controls over CI-V** (**confirmed (static)**, setters and readers run
against synthetic memory). Each refuses out-of-range values; the three
per-receiver controls take a receiver byte `00`/`01` first, echo receiver then
value on read, and do nothing when the value is unchanged.

| Command | Store | Side effect on change |
|---|---|---|
| `27 13` dual scope | `0x208686ed` bool | reset `0x200687b4`, then repaint `0x2007f5a0` |
| `27 1B` scope during TX | `0x20868e9a` bool (also SET 0166, default 1) | none at once |
| `27 1A` sweep speed | `0x2086870b+r`, `00`–`02` | clear `0x20200476[r]` bit `0x40`; `0x2007c7e4`, then `0x2007de94` |
| `27 1D` VBW | `0x2086870f+r`, `00`/`01` | clear the same bit; `0x2007c7e4`; dirty `0x40` in `0x202014b8` |
| `27 1F` RBW | `0x2086870d+r`, `00`–`02` | as `27 1D` |

**The scope in transmit** (**confirmed (static)**, **confirmed (emulator)**).
Transmit sets bit 7 of `0x202014b5`. With scope during TX on (`0x20868e9a`, the
seeded default), `0x20073c10` writes 300 into the transmitting receiver's
normaliser reference (`0x20866d74+0x2c8·rx+0xdc`, above): 300 while keyed, 0 in
receive. 300 is the 0 dB code of the reference law above (**inferred**).
`0x2007e60c` passes the scope settings at `0x20868d1c+0x17e`, `+0x17f` and `+0x18f`
and the transmit bit to the scope engine. What the display draws in transmit is
**unknown**.

**Scope output subscription, `27 11`** (`0x20013a3c`, reader `0x20016104`;
**confirmed (static)**) accepts only `00`/`01` and is local to the port it
arrived on. From LAN (context 1) it sets `0x20202a71` and the destination
`0x20200068`; from USB (context 2) it additionally requires `0x20202991 == 5`
and sets `0x2020298d` and destination `0x2020298e`; from REMOTE or [USB 2] it is
refused. The destination is the controller address of the incoming frame, not
the radio's own address setting. No other port's subscription changes, and the
command itself sends no scope data. The reader returns the port's enable (`00`
for REMOTE and [USB 2]) and does not recheck the USB condition. What value 5 of
`0x20202991` names is **unknown**; the byte itself is now placed (**confirmed
(static)**, 27 Dec 2026) — it is `0x20202871 + 0x120`, the last byte of the USB
port's ~`0x12e`-byte per-port record, cleared at that offset by the resets
`0x20018584`/`0x2001979c`.

**I/Q** (**confirmed (manual)**, I/Q guide; framing in [civ.md](civ.md)): bulk IN
`0x84` signed LE `I16, Q16` at **1,920,000 complex samples/s**, one receiver at a
time, no header or timestamp. The internal tap, its clock and the FT601Q session
are **unknown**; neither scope rows nor any SSIF stream is the source.

**What `1A 0B` does in the main CPU** (**confirmed (static)**, `0x20012fa8`,
`0x2004a9d4`, `0x2004a7e8`). The handler stores the state and receiver at
`0x202002c2`/`+1` and sets `0x202014b8` b6; `0x2004a7e8` then writes one mailbox
word at CS1 `0x04000000+0x0a`, and only when it changes: `0xfe00` for off,
`0xfe40 | rx<<7` for on, where rx is the receiver after dual-watch and swap state
are applied. That is all: **the main CPU never drives the FT601Q**. The word goes
into the CS1 window, which is IC5001's (the COMM FPGA), not to the display CPU: the
display CPU's image never accesses `0x04000000` (**confirmed (static)**, a search
of domain 2). So FPGA logic receives it. Which FPGA then sets up the FT601Q,
IC5001 or the RF FPGA on whose FIFO bus it sits, is **unknown**. (Corrected 25 Dec
2026: an earlier version of this paragraph, following the emulator session's first
reading, said the display CPU reads the word.)

**Open questions.** FFT, window and log law; row cadence; averaging and hold;
the internal I/Q producer, and which FPGA acts on the CS1 `1A 0B` word and sets up
the FT601Q; FT601 enumeration.

---

## 6. LAN

Main runs an RS-BA1-family UDP server on its own Ethernet MAC; the family protocol
is on [../common/civ/rs-ba1.md](../common/civ/rs-ba1.md). IC-7610 facts
(**confirmed (static)**, builders traced with synthetic sessions):

**Configuration.** Settings `0x20868d1c+0x124/0x126/0x128` hold the control,
serial and audio UDP ports (defaults 50001/50002/50003); two configured users;
radio name 16 bytes. Network Control is off by default and port changes need a
restart (**confirmed (manual)**, Basic 8-7).

**Envelope** (16 bytes): LE32 total length, LE16 type, LE16 sequence (wraps),
LE32 sender and receiver session IDs. Dispatch `0x200fb61c` checks peer IPv4 and
both IDs: type 3 discovery (mints an ID, replies type 4), 6 ready (resets receive
sequence), 5 disconnect, 7 ping, 0/1/2 data, retransmit, sequence initialisation.
Control, audio and serial contexts are independent.

**Control body** (wire `0x10`): BE32 body length, class (1 client, 2 reply,
3 notify), selector (0 login, 1 remove, 2 capability, 3 stream, 4 disconnect,
5 renew), inner sequence, BE32 request ID, BE32 token, 16-byte rig ID. Login
(`0x200fa6a8`) requires wire length `0x80`; user and password at `0x40`/`0x50`
are **obfuscated** with a position-dependent substitution over printable
characters (not encryption). The transform is `0x200fd184` (table literal
`0x200fd248` → `0x2013a6f4`, a **95-entry** permutation of printable ASCII — not a
128-byte table), called for the user (`0x200fa778`) and the password (`0x200fa788`):
for each byte `c` in `0x20`–`0x7e`, `out = (index of c in the table − byte position)
mod 95 + 0x20`, and bytes outside that range pass through (**confirmed (static)**,
27 Dec 2026; mechanism only — the 95-byte permutation itself is not reproduced).
Computer name at `0x60`.
Results at `0x30`: 0 OK, `fffffffe` bad credentials, `fffffff7` wrong length,
`ffffffff` bad token. Login reply 96 bytes. Only two user sessions exist. Sessions
expire when the counter `0x20200548` advances **more than 90,000** counts (`0x15F90`) past the
last renewal, a periodic sweep freeing the slot a few per cent past that; at the firmware's
32 MHz clock that is **≈ 90.0 s** (the firm figure is the 90,000-tick threshold — detailed below). The two-session
slot table at `0x20804ef4` and the expiry task that enforces this are detailed below ("The
two-session login table").

**Capability** reply (168 bytes): one radio, MAC-derived rig ID, radio name 32 B,
audio name 32 B, RX codec mask `3f`, TX mask `07`, CI-V address, rate bitmaps
`018b`, CI-V baud BE32 from the REMOTE setting (the record is built by `0x200f7ee4`
at base `0x20804dd8`: `+0x52` = `0x3f` RX codec mask, `+0x53` = `0x07` TX mask — the
LE16 reads `0x073F` — and `+0x54`/`+0x56` = `0x018b` = `8B 01` on the wire; these are
the Hamlib "`0x073F`"/"`0x8B01`" fields, not Ethernet types; see
[open-questions.md](open-questions.md), claim 9). A 144-byte conninfo follows (busy
flags, busy computer name, peer IPv4). **Stream** request (144 bytes): RX/TX enable
`0x70/0x71`, codecs `0x72/0x73`, BE32 rates; reply (80 bytes) result 0, `fffffffd`
busy, `fffffffc` unsupported, `fffffff8` unavailable, then **serial port BE32,
audio port BE32**.

**Audio** (RX path traced). Codecs `01` µ-law, `02` PCM8, `04` PCM16 LE mono;
`08`, `10`, `20` the stereo forms; rates 8/12/16/24/48 kHz (11.025–44.1 kHz
refused). The producer `0x200f8d64` takes 960 stereo frames (20 ms at 48 kHz),
resamples, encodes and splits at 1,364 sample bytes. Packet: `0x10` = `81` first /
`80` later fragment, `0x11` = rate index | flags (`10` narrow, `80` µ-law, `20`
stereo), BE16 inner sequence, zero, BE16 byte count, samples. Maximum datagram
**1,388 bytes**. Serial packets carry CI-V into the shared dispatcher (section 9).

**Ethernet** (**confirmed (static)**): E-DMAC `0xe8203000`, IRQ 359; 16 + 16
descriptors, 1,600-byte buffers, bit 31 owner, bit 30 end of ring; cache lines
invalidated before RX copy and cleaned after TX fill; frames padded to 60 bytes.

**Running in the emulator** (**confirmed (emulator)**, stock 1.45, a client with no RAM
written by hand):
- **PHY and MAC bring-up:** as on the IC-9700. The PHY is at MDIO address 0. The firmware
  powers it down for 0.08 s, then resets the controller and E-DMAC at 4.1 s, sets the PHY to
  reset then auto-negotiate, and polls the link for 20 ms. It then enables the interrupts,
  receive and transmit, and the receive ring, and starts DHCP.
- **Session state:** a login, a capability reply naming "IC-7610" with CI-V `0x98`, and a
  stream grant set the session byte `0x2075c8d8+0x40` to 1 while the client holds the
  streams. It goes back to 0 on the disconnect token, and the receive-audio gate follows it
  (section 7). A session end also clears the TX latch, so a remote client that keyed and then
  dropped cannot leave the radio keyed: `0x200f98a8` sets the flag `0x20201504` on logout or
  close, and on a client timeout the expiry loop (`0x200fab68`) calls that same setter
  (`0x200fd178` is only the getter for the renewal counter `0x20200548`, not a flag writer),
  and `0x200fabac` clears the latch on the
  next operate-loop pass (section 4, "Key and unkey"; **confirmed (static)**, **unproven** in an
  emulator run).
- **Audio:** a 1 kHz tone fed to SSIF0 word 0 arrived at the client as 1 kHz stereo PCM16 at
  48 kHz, codec `0x26`, in packets of 1,364, 1,364 and 1,112 sample bytes. Between the two
  ends, the SSIF0 pump queues 36 pairs per DMA half through `0x200f8480` into a lock-free
  ring at `0x20804f84` (28,800 pairs, indices at `+0x1c200`). The producer takes 960 frames
  every 20 ms and skips a cycle when the ring runs short.

**Users** (**confirmed (emulator)**):
- **Settings:** descriptors 166–168 are User1's ID, password and admin flag (`S+0x12b`,
  `+0x13b`, 16 bytes each; `+0x14b`), and 169–171 are User2's.
- **Login table:** `0x200f7dc0` builds a five-entry table at `0x2075c804`, 34 bytes per
  entry: name, password, admin at `+0x20`, enabled at `+0x21`.
- **Password rule:** an entry is enabled only when its name is non-empty and its password
  passes `0x2002d9e0`, which requires at least eight characters, not all the same.
- **Login and ports:** the login routine `0x200fa624` walks that table. With Network
  Control (`S+0x122`) off there is no server. The ports are little-endian halfwords.

**When the server binds** (S = `0x20868d1c`, the global settings; **confirmed (emulator)**
unless marked). The server's sockets are set up by `0x200f8030`, the socket-config builder,
ahead of the session code above (login handler `0x200fa6a8`, dispatcher `0x200fa88c`, reply
sender `0x200fcb1c`):
- **What it reads:** Network Control at `S+0x122`; then the control, serial (CI-V) and audio
  ports at `S+0x124`, `+0x126` and `+0x128` (defaults 50001, 50002, 50003), copied into the
  bind configuration. It then tail-calls `0x201117d8`, which opens the sockets and listens.
- **Address:** it binds to INADDR_ANY. No IP address is written into the configuration, so the
  server answers on whatever address the stack holds.
- **Gates and timing:** the listen is set up **once**. The builder's only caller is
  `0x200f81bc`, inside `0x200f81b4`, which the network and boot set-up calls from `0x20045628`
  and `0x20045f6c`. It is not gated on DHCP finishing, and the firmware never binds again
  (**confirmed (static)**). Network Control is the only switch; there is no other enable flag
  and no timer. Under emulation the ports are read about 25 s into boot, around the time link
  and DHCP come up, whether or not the operate screen is up. Corrected 25 Dec 2026: an earlier
  version of this section listed DHCP completing as a gate.
- **Why an early packet is lost:** the socket carries no address, so it serves whatever address
  DHCP assigns later. Until the interface holds that address, the IP layer's destination check
  drops a unicast datagram before any socket sees it. After that, the INADDR_ANY socket
  receives it whatever the order of bind and DHCP (**inferred** from the code path).
- **Receive path** (**confirmed (emulator)**, a full boot with DHCP and a login, unless marked):
  - **Interrupt.** ETHERI is GIC 359; `0x20711600` is the whole GIC handler table (587 entries of
    4 bytes, count `0x24b` at `0x20200784`, registered through `0x200abb34`), not an Ethernet-only
    table, and its entry 359 is the ISR `0x200f4c00`, reached from the vector's `blx` at `0x20005248`. The ISR reads EESR, masks it
    with EESIPR and writes it back to clear it. The TX bits (`0x34380000`) go to an empty routine
    `0x200f4bfc`. The RX bits (`0x0b07009f`, frame received = bit 18) go to `0x200f4b5c`, which
    reads RDFXR, turns the change into a frame count (÷ 16) and posts it with `0x200d8bfc` to the
    interface `0x2073c3e8` (held at `0x20201264`), at `+0xb8`. ECI clears ECSR. Live values:
    EESIPR `0x3f7f009f`; RDLAR `0x209ff100`, 16 descriptors.
  - **Receive task** `0x200f5cb4`: waits at `0x200d8d00`, then takes one frame a wake through
    `0x200d848c`. The driver callback at interface `+0x1c` is `0x200f53bc`, which reads the
    descriptor in `0x200f5118`.
  - **Up the stack.** Link input is `0x200d90bc` (called at `0x200d857c`). Ethertype `0x0800`
    goes to IP input `0x200db050` (at `0x200d91f4`), ARP to `0x200d61e4`.
  - **IP input** `0x200db050`: the `0xffff` it builds with a `movw` is the class-B netmask, not a
    free-slot marker. It checks the header and checksum (`0x200dc944` / `0x200da624`, at
    `0x200db0a8`–`0x200db170`), then runs its **source**-address checks over `0x200db174`–`0x200db1d4`
    on the source field (IP header +12): a broadcast source is dropped at `0x200db19c`, and a
    127/8 source at `0x200db1d4` unless it arrived on the loopback netif (`0x200db1cc` loads that
    interface, `[0x2073b92c+0x3ac]`, no hits; it is not a release) (**confirmed (static)**; corrects
    an earlier 26 Dec reading that called `0x200db174`–`0x200db1d4` a destination-class and
    loopback test). The **destination**-not-ours drop is separate, at `0x200db440`, where the
    destination is compared with `[netif+0xac]` (**confirmed (static)**). It switches at `0x200db408`:
    UDP to `0x200e89b8` (at `0x200db490`), ICMP to `0x200d9758`, TCP to `0x200e6d78`. UDP then looks
    up the socket at `0x200e122c` and delivers at `0x200dfaf8` (both roles **inferred**).
  - **Fragments.** The flags-and-offset test at `0x200db3e0` sends a fragment to reassembly
    `0x200db750` (called at `0x200db3ec`). The reassembly state is at `0x2073b92c`: `+0x258` the
    list head, `+0x4b3` the count, `+0x4b2` the maximum of 5, `+0x4b6` the 64-tick age start.
    Entries are 28 bytes, allocated at `0x200db810`, aged at `0x200db6d8`, and freed on timeout at
    `0x200db740`.
  - **Measured in one login:** ISR 1047 (about 870 of them TX), frame-received path 174, task
    wakes 208, link 202, 218 IP frames, 217 of them delivered to UDP and on to `0x200dfaf8`, with
    no reassembly and no drop branch taken. Injected frames showed more: a source that had not
    been ARPed and a source whose MAC changed every frame were both accepted (10 of 10); the radio
    ARPs the sender, and its own reply waits on that ARP; ten more-fragments frames filled the
    table to 5 of 5 and the next left through `0x200db470`; no entry was freed after 20 s
    (**confirmed (emulator)**). A source of `192.0.2.1` sent to the radio's own IP was delivered
    10 of 10 and the radio replied via the gateway, so there is no TEST-NET or martian source
    filter; a datagram to `192.0.2.2`, not the radio's IP, was dropped 10 of 10 at `0x200db440`
    (**confirmed (emulator)**).
  - **The LAN server.** The are-you-there → I-am-here code at `0x200f8860` (receive primitive
    `0x200fcef4`, called at `0x200f8898`; length at `sp+0x1c`, payload at `sp+0x20`, **confirmed
    (static)**) sits inside the LAN-server task `0x200f8808`, behind a check that session byte
    `0x2075c8d8+0x40` is 1. It is not a per-packet handler: no hits before login, 1681 during
    one. After the handshake, the control and login dispatcher `0x200fa88c` takes over.
  - **Interface set-up, not receive.** `0x200d8ba4` is a configuration or DHCP-wait wrapper
    (**inferred**; five hits in all, none during login). Its three callers are `0x200f5f68`
    (no hits with a link up; the static-IP path, **inferred**), `0x200f62a4` (four hits while
    waiting for DHCP; wait or retry, **inferred**) and `0x200f63d4` (one hit at start; DHCP start,
    **inferred**). `0x200f6374` sets the interface up (initialised from `0x200455ec` and
    `0x20045f4c`, **confirmed (static)**). Corrected 26 Dec 2026: an earlier version of this
    section called `0x200d8ba4` the frame input, its three callers receive-poll routines, and
    `0x200f8860` the control port's datagram handler.
- **Connection type** (**confirmed (static)**): when the flag at `S+0x12a` is set, a 32-byte
  connection-type string (`ADSL/CATV`) is copied to configuration `+8`. It does not gate the
  bind.
- **First packets:** once bound, a correct type-3 packet is answered on the first packet
  delivered, and type 4 within one 0.5 s poll. A client that sends before the bind
  is ignored, not blacklisted, so it only has to try again. A sequence that worked: wait for the
  operate screen, then 8 s, then the handshake.

**DHCP** (**confirmed (emulator)** unless marked; all netif offsets are network byte order). The
interface structure holds the IP at `+0xac`, the netmask at `+0xb0` and the broadcast at `+0xb4`
(**confirmed (static/emulator)**). The DHCP client state machine is `0x200efc08` (state byte at
client `+0x112`, lease block at `[client+0x24]`). On an ACK it runs the apply routine `0x200ef60c`;
the store at `0x200ef698` is the only writer of netif `+0xac`, taking the address from the lease's
yiaddr and the netmask from DHCP option 1 (**confirmed (static)**). Requirements, each measured by
changing one thing per boot: the full DISCOVER/OFFER/REQUEST/ACK exchange, with xid and chaddr
matching; the OFFER and the ACK each need DHCP options 53, 54 and 51, and the ACK's option 54 must
equal the OFFER's; options 1 and 3 are optional, the mask then falling back to classful
(**inferred**); unicast and broadcast replies both work; an ACK with no preceding OFFER, and a NAK,
both left the address unset. After applying, the radio sends an ARP probe for its own address, then
an ARP for the server. This is what a DHCP server must satisfy for the radio to take an address and
open its LAN server (section 6's bind reads the address the stack holds, not a configured one).

**MAC.** The LAN record builder `0x200f7fac` copies the address from `0x2020150c`, which in
the emulator is filled from a placeholder template in ROM, `0x2011b2c0` (**confirmed
(emulator)**, write watch). An address seeded at EEPROM `0x3e40` did not reach it, so where
a radio's own MAC is stored is **unknown** (corrected 25 Dec 2026: an earlier reading had it
loaded from `0x3e40`). The address cannot be carried in the controller across a reset either:
the E-DMAC software reset (`EDMR` = 3), which stock issues at 4.1 s, clears `MAHR`/`MALR`
(**confirmed (emulator)**, agreeing with the RZ/A1H hardware manual), so the firmware must write
it after that reset from wherever it keeps it, and code that resets the controller after stock
must put it back ([../common/hardware/peripheral-map.md](../common/hardware/peripheral-map.md)).

**LAN CI-V and the stream object.** How a client's CI-V reaches the engine, and how a reply leaves,
over the LAN (the receive audio side is the AF gate and the LAN stream in
[section 7](#7-usb-and-audio)):
- The **LAN CI-V task** `0x200facd4` receives at `0x200fad6c` from the stream object `0x2075a7bc`.
  `0x200fad6c` is reached for every dequeued packet, idles included (**confirmed (static/emulator)**).
- It handles a packet only while the session byte `0x2075c8d8+0x40` == 1, `0x2020130c` bit 4 is
  clear, the ready byte `0x20202992` == 0, the kind byte's bit 0 is set, and the length is non-zero
  (**confirmed (static)**).
- **CI-V payload tests** (**confirmed (static)**): total length > 16; byte 16 bit 0 set; the LE16
  length at bytes 17–18 non-zero and capped at 256; the counter at bytes 19–20 ignored; the frame
  runs from byte 21 as `FE FE` … `FD`.
- It builds the **echo** itself at `0x200faf60`, before the address filter (**confirmed (static)**).
- **Address filter:** the CI-V address `S+0xec` (`0x98`), or `00` when `S+0xed` != 0
  (**confirmed (static/emulator)**; `S` = `0x20868d1c`).
- **Hand-off:** the frame goes to `0x20202993` with the ready byte `0x20202992` set to 1 at
  `0x200fafec`; the pull routine `0x2000ec3c` consumes it at `0x2000ece8`, called from the operate
  main loop at `0x20074968` (**confirmed (emulator)**).
- The LAN reply does **not** wait on the [REMOTE] CBSY line: the REMOTE status byte `0x20200070`
  stayed at `0x82` and `P4_11` was low throughout (**confirmed (emulator)**). This corrects an
  earlier relay that had the reply gated on CBSY.

**Stream object** (**confirmed (static/emulator)**). There are four, `0x2048` bytes each —
`0x207546e4`, `0x2075672c`, `0x20758774` and `0x2075a7bc` (the CI-V stream) — with the same header:
`+4` client IP; `+8` radio port (LE16); `+10` client port; `+12` client id; `+16` radio id; `+20`
the TX history ring; `+24` the RX reorder ring. The reorder ring is 128 slots of 16 bytes (`+0`
sequence u16, `+4` payload pointer, `+10` length at most 1500, `+12` valid, `+13` flag), then
`+0x800` write index, `+0x802` read index, `+0x804` a new-data byte and `+0x808` a lock handle
(created by `0x20111770`, taken by `0x20111830`, released by `0x201117d8`). The
inbound match is on the source IP plus header bytes 8–11 and 12–15 against `+12`/`+16`; no port or
token compare was seen (**confirmed (static)**, `0x200fb738`–`0x200fb920`). The ready (type 6)
resets the reorder ring to its sequence. The data-put `0x200fccd0` accepts only a sequence newer
than the last, dropping duplicates silently; idles share the sequence space (**confirmed
(emulator)**). The operate main loop `0x20074868`, which drives both the CI-V pull above and the AF
gate of section 7, runs when `0x20201500` >= 2 or `0x20201501` != 0, and when `0x20200698` == 0
(**confirmed (static)**).

**The control dispatcher and the connection-info notice.** The dispatcher `0x200fa88c` maps
`(class << 8 | selector) − 0x100` to a handler: 0 login `0x200fa6a8`, 1 the selector-1 release
`0x200fa3f4`, 2 the capability handler `0x200fa15c`, 3 the stream handler `0x200f9abc`, 4 the
selector-4 disconnect `0x200f98b8`, 5 renew `0x200f935c` (**confirmed (static)**). The notice that
the wire section of [civ.md](civ.md) calls the `0x90` connection-info packet is built by
`0x200f955c`: it writes a `0x80`-byte body (the wire `0x90` after the 16-byte envelope) carrying
class 3, the request id and token from the session slot, the rig id and radio name from the session
record, a flags word, and — only for a client whose user name sits in the network-user table
`0x2075c804` at an administrator level (**inferred** for the "administrator" meaning) — the holder's
computer name and IPv4. Its flags mark the radio in use when the session byte is 1 or 2. It is sent
to the requester after the capability reply, and broadcast to both active session slots after every
grant, release, disconnect and session expiry, so each logged-in client learns whether the radio is
in use and, if it is an admin, by whom (**confirmed (emulator)** for the format and the send order,
**confirmed (static)** for the flags and the admin gate). It carries no credential content.

**The two-session login table.** Behind "only two user sessions" is a fixed two-slot table at
`0x20804ef4`, stride `0x48` (72 bytes), indexed 0..1 with a hard `cmp #2` bound; a login takes a
slot and holds that client's tokens and renewal time (**confirmed (static)**). Per slot: the
in-use flag at slot `+0x44`; the two token words, id1 at `+0x20` and id2 at `+0x24`; and the
last-renew timestamp at `+0x2c`, written when the slot is allocated (by `0x200fa5fc`) and
refreshed by the renew handler (`0x200f9460`). The routines over the table are the table-clear
`0x200fa9f8`, the token lookup `0x200f92f0`, the slot allocator `0x200fa584`, the expiry scan
`0x200fab00` and the broadcast-notice loop `0x200f96e4` (**confirmed (static)**). This login/token
table is a **different, wider structure** from the single network-remote session byte
`0x2075c8d8+0x40` of [section 7](#7-usb-and-audio): that one byte is the narrower audio-busy/in-use
flag the receive-audio gate and the `0x90` notice follow, whereas the slot table holds the two
clients' login tokens and renewal timestamps. The two are set and cleared on different events (below),
so a client can hold a slot while the audio-busy byte is 0, and clearing one does not clear the other.

**Release, disconnect and expiry free different things** (**confirmed (static)**). A RELEASE
(selector 1, handler `0x200fa3f4` → `0x200fa3e8`) clears the slot's `+0x44` in-use flag once both
token words in the packet match the slot's `+0x20`/`+0x24`; the expiry scan frees a slot through
that same `0x200fa3e8`. A DISCONNECT (selector 4, handler `0x200f98b8`) does **not** touch `+0x44`:
it clears only the single audio-busy byte `0x2075c8d8+0x40`, gated on that byte reading 1 and the
peer IPv4 matching, or on an administrator-name override through `0x200f94fc`. So a disconnect
frees the audio-busy flag, not the login slot — a client that disconnects without first sending a
release leaves its slot occupied, to be reclaimed only by a later release or by the expiry scan, which
does run at runtime (see below). This reconciles with and
sharpens [section 7](#7-usb-and-audio), where `0x200f99f4` (disconnect) and `0x200fa4d4` (release)
clear `0x2075c8d8+0x40`: those two clear the one audio-busy byte, and only release and expiry also
clear the slot's `+0x44`.

**The expiry task** (**confirmed (static)**, with the inferences noted). The age-out scan runs in
an RTOS thread, the task `0x200faa68`, at priority −1 (BelowNormal) in the IC-7610 catalogue
([../common/firmware/rtos-and-tasks.md](../common/firmware/rtos-and-tasks.md#ic-7610-145-42-threads-43-slots)).
It waits with no timeout (the wait helper `0x200faa4c`, an svc-gated kernel trap) on a kernel
object whose handle sits at `0x20201364+0x0c`, not a timed sleep. The signalers of that object are
now traced (**confirmed (emulator)** for the run-time path, **confirmed (static)** for the ISR
release chain, 27 Dec 2026). The give at `0x200f7bd4` is **not** a boot-only call, as an earlier
static read had it: it sits inside the **network task** `0x200f7b84`'s run loop
(`0x200f7bd0`–`0x200f7bf8`), and its give `0x200faa5c` re-signals the expiry wait on **every pass**
(975 vs 974 hits at `0x200f7bd4` and at the wait `0x200faa7c` over 6 s). The loop is itself released
by the 10-tick ISR path `0x20005cb0` → `0x200f776c`. The other give, `0x200f7c20`, is the
**shutdown** give, made once after the loop exits — not a second boot-time signaler. The object is
created at `0x200faa20` (semaphore `0x2020135c`, `cb_type` 2; waiter TCB `0x206d88bc`). So the wake
path is the network-task loop give, no longer open; stock accordingly ages out an abandoned session
— in a long emulator run with a client that stopped renewing, a slot's in-use flag went from 1 to 0
once its age since the last renewal passed the threshold and stayed free afterwards (**confirmed
(emulator)**). When it runs it is gated by a byte at `[0x202cc770+5]`: below 10 the scan is
skipped, and at 10 or more the byte resets to 0 and the scan runs (**confirmed (static)**); that
counter's cadence is **unknown**, and because the sweep is periodic rather than exact the slot is
freed roughly 2–3 % past the threshold, not precisely at it (**confirmed (emulator)**). For each in-use slot the
elapsed time is the current tick (from the getter `0x200fd178`, which returns the word at
`0x20200548`) minus the slot's `+0x2c` renewal timestamp, compared **unsigned** against the literal
`0x15F90` = 90,000 loaded at `0x200fac70`; past that the slot is freed (through `0x200fa3e8`, above)
and the `0x90` connection-info notice is re-broadcast to any slots still in use. The
90,000-tick threshold is itself a read fact (the literal `0x15F90`, which the expiry compare
`0x200fab38` tests as a plain 32-bit compare). The tick itself is traced (**confirmed (static)**):
the MTU2 channel-3 compare ISR `0x20005c0c` (GIC 154) runs at P0φ/1 with no prescale (TCR3 = 0) and
reloads TGRA_3 by 8000 on each fire, and two half-rate gates divide that down — its byte counter
`0x20006046` bit 0 calls the sweep `0x2008e378` on every second fire, and the sweep's own byte
counter `0x20200534` bit 0 runs the rest on every second call, so `0x2008e664` advances the tick
`0x20200548` once per four ISR fires. At the firmware's hardcoded P0φ = 32 MHz (§4) that is 250 µs
per ISR and 1.000 ms per tick, so the 90,000-tick threshold is **≈ 90.0 s** on the radio
(**inferred** from the firmware's own clock constant; EXTAL is not independently pinned, but stock's
other timed waits use the same 32 MHz and behave correctly). The firm figure is the 90,000-tick
threshold; any emulator-measured wall-clock is a property
of the emulator clock, not silicon, and is not used here. The getter `0x200fd178` only reads
this tick; the transmit-inhibit flag a timeout sets goes through the expiry loop `0x200fab68` →
setter `0x200f98a8` (section 4, "Key and unkey"), not through `0x200fd178`.

**A repeat login neither reuses nor evicts** (**confirmed (static)**). The slot allocator
`0x200fa584` scans only for a free slot (`+0x44` == 0); it makes no IP comparison against occupied
slots, so a second LOGIN from an IP that already holds a slot neither reuses nor evicts that slot.
If both slots are occupied the allocator's failure return is **silently ignored** by the login
handler `0x200fa6a8`, which still replies success — with no real slot behind the reply. Whether the
lower-level stream-object IP/id match (`0x200fb738`–`0x200fb920`, the stream object above)
reassociates an existing object for a repeat IP has **not** been traced
([open-questions.md](open-questions.md#ci-v-and-network)).

**Open questions.** Retransmission and reconnect; timer units; rate bitmap bits;
DNS/NTP; serial queueing; the MAC's home; the unexplained type-0 `0xC1` burst
([open-questions.md](open-questions.md#ci-v-and-network)).

---

## 7. USB and audio

**SSIF set-up** (**confirmed (static)**, traced). `0x2008a45c` initialises buffers,
then pins/controllers `0x20089ad0`, DMA `0x20089d28`, then start `0x2008a15c`.
Only SSIF0/1/3/4/5 are used (STBCR11 clear mask `0x37`); SSIF2 is not. SSICR
`0x002b0030` (two 32-bit slots, 24-bit data, clock and word select inputs), SSISR
0, SSIFCR `0xc3` (`0xc0` on stop); SCUX `0xe8209700 = 1` and `0xe820975c = 0x4501`.
SSICR decodes as DWL = 5 (24-bit data), SWL = 3 (32-bit slots), CHNL = 0, both
clock-direction bits clear (clock and word select inputs); the stop value is
`0x022b0030` (**confirmed (static)**, `0x20089ad0`). The first SCUX write takes
the block out of software reset (level 0 → 1) and the second is a pin/routing
register (**confirmed (static)**, `0x20089c64`); the field meanings of `0x4501`
and the SRC/mixer set-up are **unknown**. Start enables both directions on SSIF0/3 and RX on 1/4/5,
waits for edges on P4_5 and then enables the seven DMA channels.
In detail (**confirmed (static)**):
1. The start routine `0x2008a15c`, called from `0x2008a45c` and `0x2008a618`, arms MTU2
   channel 0 to compare 32,000 counts ahead (`0x20005ec8`).
2. It waits for ten alternating levels of `FRM` (P4_5). Each wait ends on the edge, or on
   the compare flag.
3. It enables transmit and receive on SSIF0/1/3/4/5.
4. It sets the engine byte `0x20200500` to 1 only if `0x20200000` is non-zero and the
   compare has not fired.

So with no frame clock the engine stays off. In a running emulator SSICR reads
`0x3c2b0033` on SSIF0/3 and `0x0c2b0031` on SSIF1/4/5 (**confirmed (emulator)**).

| DMAC ch | SSIF | Buffers A / B (576 B each) | CPU consumer |
|---|---|---|---|
| 3 | 0 RX | `0x202c9180` / `93c0` | LAN AF source |
| 4 | 0 TX | `0x202c9600` / `9840` | modulation (`DR_MOD`, SSITxD0) |
| 5 | 1 RX | `0x202c9a80` / `9cc0` | recorder |
| 8 | 3 RX | `0x202c9f00` / `a140` | LAN IF source |
| 9 | 3 TX | `0x202ca380` / `a5c0` | receive playback |
| 11 | 4 RX | `0x202ca800` / `aa40` | mono analysis |
| 12 | 5 RX | `0x202cac80` / `aec0` | two consumers; net `DX_FMT`, content **unknown** |

A half is 144 words = 72 stereo frames = 0.75 ms at the nominal 96 kframe/s;
pumps keep two words of every four and shift right 16, giving 48 kHz PCM16
(**confirmed (static)**; rate **inferred**). DMA is polled via CHSTAT bits 0/6/7.

**Keeping the receive stream running** (channel 3, SSIF0 RX; **confirmed (static)** and
**confirmed (emulator)**, a study of stock 1.45 on 25 Dec 2026). Stock re-arms the
channel on every 750 µs half from its tick, writing CHCFG with REN and DEM set; if the
re-arm stops, the stream stops after one half. With DEM set the END interrupt is
masked, so a finished half shows only as TC in CHSTAT; code or a model that waits for
END sees nothing (that this is why stock polls CHSTAT is **inferred**). Each half is 144 words, 36 groups of four; word 0 is MAIN
AF and word 1 SUB AF, PCM16 in the top half of the word. That agrees with the receive
slots below: 36 groups per 750 µs is 48 kHz, and the MAIN/SUB order is the same. The
750 µs is the emulator's frame clock, so the rate on a radio stays **inferred**.

**The transmit stream** (channel 4, SSIF0 TX / `DR_MOD`; **confirmed (emulator)** and
**confirmed (static)**, a study of stock 1.45 on 27 Dec 2026). The modulation channel is
re-armed the same way as the receive stream: the DMAC clears `REN`|`DEM` on each continuation
(CHCFG `0x6122226c` → `0x2022226c`) and the service re-sets them at `0x2008b404` every half —
about 90 re-arms per sample-second — so the re-arm that an earlier reading marked **inferred** is
now confirmed. If a DMA grant is late while the holdoff counter `0x2020052f` is 0, the channel
stops (CHSTAT `0x1` → `0xe0`, `EN` 0 with `END`/`TC`/`SR` set) and the next service tail-calls the
full re-init `0x2008a5f8` (CHCFG at `0x20089dc0`, holdoff reset to 100 at `0x2008a620`), recovering
within a few services at a cost of one half plus the re-init. If the grant is late while the
holdoff is still counting, `0x2008a5f8` returns without re-initialising, so the channel stays
stopped (CHSTAT `0x60`) and recovers only once the holdoff (decremented at `0x2008e9c0`) reaches 0
— two late grants inside that window can mean up to 100 holdoff counts of silence. On **unkey**
`EN` does **not** clear: ch4 keeps running and re-arming, and the refill state `[0x20200501]`
picks the source (0 = zeros). The mechanism does not depend on the source — the engine bytes
`0x20200500`/`01` stayed `01 00` across a key, so no TX source was seen, but that does not change
the DMA behaviour (**confirmed (static)** for the source-independence).

**Pins and clocks** (**confirmed (static)**, `0x20089ad0`; the emulator's read-back of the
pin-function registers agrees):
- P4_4 is SSISCK0 (`BCLK`) and P4_5 is SSIWS0 (`FRM`).
- P4_6 is SSIRxD0 (`DX_AF`) and P4_7 is SSITxD0 (`DR_MOD`).
- P4_10 is SSIRxD5 (`DX_FMT`).
- P4_14 is SSIRxD3 and P4_15 is SSITxD3.
- P10_14 is SSIRxD1, and P8_14 is SSIDATA4 (`DX_MIC`), used as a receive line.

No other SSI clock or word-select pin is set up; P4_12 and P4_13 are left as they are.
SCUX `0xe820975c = 0x4501` is the SSI pin-mode register: SSIF1 and SSIF3 take SSIF0's
clocks, and SSIF4 and SSIF5 take SSIF3's. The field decode comes from the IC-9700's
identical controller; that only `BCLK` and `FRM` carry clocks fits it. Every SSIF is a
clock slave, and the RF FPGA drives `BCLK` and `FRM` (pins and the schematic in
[hardware-reference.md](hardware-reference.md#5-interface-hardware)).

**Receive slots** (**confirmed (static)**). The SSIF0 RX pump `0x2008b208` and the SSIF3 RX
pump share their code. From each four words they take words 0 and 1 (top 16 bits) and drop
2 and 3, giving 48 kHz PCM16 stereo.
- **MAIN and SUB:** with route code 0, left is word 0, gated by receiver 0 (MAIN), and right
  is word 1, gated by receiver 1 (SUB). The code is 0 with dualwatch on or off and with
  MAIN or SUB selected (`0x208686c4` bits 5 and 7, **confirmed (emulator)**). So word 0 is
  MAIN and word 1 is SUB on both `DX_AF` and the IF line. That the FPGA's slot order never
  changes is **inferred**.
- **Route codes:** the chooser `0x2008acec` returns a three-byte entry from `0x2012aae4`:
  the normal route, and the route used while `0x200f8f70()` is true. Codes 1 and 3 swap
  left and right; codes 2 and 3 swap the gates. A non-zero code needs `0x208686c4` bit 6
  (meaning **unknown**, setter `0x2008cfb0`) together with dualwatch, and then receive
  gives `01 01 01` and transmit `02 02 00`. This was established by evaluating the chooser
  over all 1,024 input combinations.

**What the per-port AF/IF settings change.**
- **LAN:** LAN Output Select (`0x20868d1c+0x34`) makes the CPU pump SSIF0 (AF) only when 0
  and SSIF3 (IF) only when 1 (**confirmed (static)**). It also sends FPGA word `43`: `43640000`
  for IF, `43000000` for AF (**confirmed (emulator)**); what that field does is **unknown**.
- **LAN gate:** the CPU's per-receiver LAN audio gate is the byte `0x2020019b[rx]`, one byte a
  receiver, `[0]` = MAIN and `[1]` = SUB (so SUB is `0x2020019c`). It is written by `0x20035740(rx)`,
  called from the operate main loop at `0x20074980`; no FPGA word is sent (**confirmed (static)**;
  the MAIN/SUB values **confirmed (emulator)**. Corrected 26 Dec 2026: an earlier reading gave the
  writer as `0x200357d0`…`0x20035884`, read at `0x20035960`). `S` = `0x20868d1c` below.
  1. The gate is 0 unless the LAN session flag `0x202014c4` == 1 **and** the byte at
     `0x20866d74+0x6e6` == 0 (corrected 26 Dec 2026: that byte is at `0x20866d74+0x6e6`, not
     `0x2075c8d8+0x6e6`; and `0x20200500`, the SSIF engine byte below, is **not** read by the gate).
  2. Otherwise, with LAN Output Select `S+0x34` == 0 (AF, against 1 = IF) and LAN AF SQL `S+0x35`
     == 1 (the default, on), the gate copies the receiver's squelch-open byte `R'(rx)+0x705`.
  3. With IF selected or LAN AF SQL off, the gate comes from `0x20035650(rx)` instead. That routine
     returns 0 when bit 0 of the receiver record `0x208693dc + 16·rx` is set, or while transmitting
     (`0x202014b5` bit 7) with `0x202014be` = 0. It also depends on `0x208686c4` bit 6 and the
     squelch routine `0x200354b8`.

  The squelch-open byte `R'(rx)+0x705` (writer `0x200a0be8`) is computed in `0x20035740` from
  per-receiver state, with **no LAN input**: it is open if `0x200354b8(rx)` returns 1, or if
  `0x202014ba[rx]` != 0 and the mode byte `D(rx)+85` != 1, or if `D+85` == 1 and `D+97` == 1, where
  `D(rx)` = `0x202cc828 + 100·rx` (**confirmed (static)**). `0x202014ba[rx]`, written by
  `0x20066ea8`, idles at 1 and goes 1 → 0 on key and 0 → 1 on unkey, so its term holds while that
  receiver is not transmitting (**confirmed (emulator)**).

  `0x202014c4` is copied by `0x20074658` from `0x200f8230()`, which is true while the
  network remote session byte `0x2075c8d8+0x40` is 1 or 2 (both count as "in use").
  Corrected 26 Dec 2026: an earlier reading had `0x200f99f4` and `0x200fa4d4` setting the byte.
  The writer of 1 is `0x200fa014`, in the stream handler `0x200f9abc`, which also stores the
  peer's IPv4 at `0x2075c8d8+0x99` and the client's computer name at `+0x79` (**confirmed
  (static)**; the byte reads 1 during streams, **confirmed (emulator)**). `0x200f99f4` (the
  selector-4 disconnect) and `0x200fa4d4` (the selector-1 release) instead write 0, once the
  peer IPv4 matches `+0x99` and the byte was 1 (**confirmed (static)**). This byte is the narrower
  audio-busy flag: the login/token slot's own in-use flag (`+0x44` in the two-session table of
  [section 6](#6-lan)) is cleared only by a release or by the expiry scan, not by a disconnect. The session record at
  `0x2075c8d8` runs: `+0` radio name, `+0x40` session byte, `+0x41` rig id, `+0x78` an unknown
  byte, `+0x79` the holder's computer name, `+0x99` the holder's IPv4. **Stock sends receive
  audio to the LAN only while a remote client is connected.** In an emulator run with that byte set by hand, MAIN's gate read 1 (its
  squelch byte is 1, open in LSB regardless of tone) and SUB's read 0 (its squelch byte is 0,
  because `0x202014ba[1]` = 0); the MAIN tone then appeared in the pump's output
  (**confirmed (emulator)**).

  The gate and the SSIF0 engine are two separate preconditions for LAN audio: the engine (the
  10-edge wait on `P4_5`, engine byte `0x20200500` = 1, the RF FPGA driving `BCLK`/`FRM`, above)
  has to be running for any sample to move at all, and the gate then decides, per receiver, whether
  that sample reaches the LAN stream. Neither byte reads the other.

  The SSIF0 pump writes 36 PCM16 pairs per half to `0x202cc284` (MAIN at +0, SUB at +2),
  through the mute ramp, with ramp state at `0x20200502` (MAIN) and `0x20200506` (SUB).
  `0x200f8480` then hands the block to the LAN stream.
- **USB and ACC:** chosen and squelched in the FPGA (**confirmed (emulator)**), through MAIN
  `44` (USB) and `45` (ACC). Bit 20 is AF, bit 19 IF, bit 23 AF squelch on, and the low byte
  is the level, e.g. `44900064`/`45900064`.
- **Consequences:** `DX_AF` is therefore very likely unsquelched at the FPGA (**inferred**).
  The CPU applies no level or AF gain to it. Whether the FPGA takes it before or after AF
  gain is **unknown**.

**The speaker is fed by the FPGA, not the CPU** (**confirmed (static)** by elimination, and
**confirmed (manual)**: the AK4621 takes its speaker data from the FPGA on `FPX_SPK`). The CPU's only audio outputs are SSIF0 TX (`DR_MOD`, above) and
SSIF3 TX. SSIF3 TX carries only the recorder's playback (queue `0x202cb100`, filled by
`0x20093da8`; the pump `0x2008b810` is below). Receive audio therefore reaches the AK4621
directly from the FPGA, and the CPU only adds playback to it. `DR_PLY` (SSIF3 TX) is that
recorder playback alone, nothing else.

**The AF level words** (**confirmed (emulator)**, 26 Dec 2026). The main CPU sets the speaker
level in the FPGA, not in the audio stream: receive AF passes FPGA → AK4621 with no CPU sample
path, and the CPU only tells the FPGA what level to apply. Two RF command words carry it. Word
`42` = `0x42500000 | knob`, sent per receiver (MAIN's select on P2_9, SUB's on P2_11). Word `50`
carries a level code, `0x80` meaning silent: the MAIN word packs `L(main)<<16 | L(main)<<8` and
the SUB word `L(sub)<<16 | L(main)<<8`. The code changes only as the AF knob moves, and the word
is sent only when it changes (the knob-to-code mapping is a per-build table and is not reproduced
here — only the word format is). The AF pots are panel report bytes 34 (MAIN AF), 35 (MAIN
RF/SQL), 36 (SUB AF) and 37 (SUB RF/SQL). This FPGA-side AF level control is the behavioural
confirmation of the schematic's `FPX_SPK` path: the AK4621 sits on the FPGA's own nets, so the
CPU can only reach the speaker level through a command word. Words `44`/`45` carry the USB and ACC
routing and take a dual-watch-on versus dual-watch-off form (**inferred**; section 3).

For a replacement firmware, FT8 receive audio is SSIF0 RX word 0 (MAIN) or word 1 (SUB),
48 kHz, unsquelched, with LAN Output Select's FPGA word at AF (**inferred** from the above;
in the emulator, a tone fed to word 0 passes the pump once a LAN session is faked; the
gate is stock's, and a replacement firmware need not keep it).

**Transmit audio from the CPU (SSIF0 TX, `DR_MOD`).** The only digital path from the
CPU to the modulator (**confirmed (static)** unless marked):
- **Port set-up** (`0x20089ab4`): clock and word select are inputs, with an I²S-style
  one-bit delay. Each 32-bit system word carries 24-bit data, one channel per word.
- **DMA:** channel 4 ping-pongs over the two 576-byte halves with its end interrupt
  masked. The 250 µs tick `0x20005c0c` polls the service `0x2008b3b8` while
  `0x20200500` = 1, and the service refills whichever half is idle.
- **Samples:** a half is 36 groups of four words, and one group is one 48 kHz sample. The
  same sample goes into words 0 and 2, and words 1 and 3 stay zero.
- **Level:** each word is the int16 sample times a Q16 gain (`0x10000` = unity), with no
  saturation, which puts PCM16 in bits 31–16. That this is left-aligned 24-bit data is
  **inferred** from the scaling. No source's gain exceeds unity.

`0x20200501`, set through `0x2008aca8` from `0x20034dc0`, chooses what the service
sends. It follows `0x202014b5` bit 7 (sequenced transmit); its exact timing against
`TXS` is **unknown**.
- **0:** zeros. The engine keeps running, so idle sends silence.
- **1:** the voice-memory player. A 16 kHz ring at `0x202cb5b4`, each sample followed by
  two zeros, at gain 1/2.
- **2:** a network stream. A 48 kHz ring at `0x202cb372` (8 × 36 samples), filled every
  tick by `0x2008bad4` through `0x200f84bc`. Its gain is 1, 2/3, 1/2, 1/3 or 1/6, picked
  by `0x200f8fa4` from the stream's format byte; which format gets which gain is
  **unknown**. The stream is **inferred** to be LAN remote audio (a per-format decoder,
  a rate field, 960-byte blocks); it has not been traced to the socket.

An empty ring sends zeros, never a repeat.

USB transmit audio does not use this path. It arrives through the PCM2901 codec as
analogue audio, like ACC: the two give identical MAIN `00` and `4a` words, and differ only
in `CS2+0x7a` (1 USB, 0 ACC), which the display CPU receives (`0x2009fe0c` →
`0x206d7f0c` → `CS2+0x7a`; **confirmed (emulator)**). The USB source bit is honoured
only while the USB-present flag `0x20200729` is set; it is copied to the mailbox at
`+0x6e3`, and its writer is **unknown**.

How the FPGA chooses its input (**confirmed (emulator)**; section 4 has the source
mask):
- **Path enables:** MAIN `00` bits 1 and 2 are active-low, with bit 2 turning MIC off
  and bit 1 turning ACC/USB off. The keyed low nibble is 2 for MIC, 4 for ACC or USB, 0
  for MIC+ACC or MIC+USB, and 6 for LAN, which turns off both analogue paths. Receive
  also carries 6.
- **LAN level:** with LAN as the source the FPGA takes `DR_MOD` at the LAN level in
  word `4a`. Setting `S+0x38` to 128, 64 and 32 gave `4a` = `0080ff`, `0040ff` and
  `0020ff`, and a change while keyed re-sent `4a` at once. The CPU's gain table did not
  change, so the FPGA applies the level, not the CPU.
- **Mixing:** whether the FPGA mixes `DR_MOD` in for the other sources is **unknown**;
  the CPU sends zeros then.
- **Timing:** the source bits and `4a` go out 0.2–0.5 ms after SEND, with the `00`
  word that drops `RXS`, about 3.3 ms before `TXS`; nothing changes at `TXS` on. They
  return to `00` = 6 and `4a` = 0 in the pass that drops `TXS`, about 5 ms after
  release.

The applied modulation input levels sit in live RAM, one per input: MIC gain at `0x2020018e`,
ACC MOD level at `0x20200191` and USB MOD level at `0x20200193` (the last **inferred**); the LAN
MOD level is the setting `S+0x38` the FPGA applies in `4a`, above (**confirmed (static)** except
as marked).

The menu byte is `S+0x39` for DATA OFF MOD and `S+0x3a`–`+0x3c` for DATA1–3 MOD when data
is on and the mode allows it (DATA1 **confirmed (emulator)**).

For a replacement firmware this means:
1. Select LAN.
2. Feed 48 kHz PCM16 into SSIF0 TX words 0 and 2.
3. Set the level in `4a`.

The recipe is **inferred** from the above: no CPU-fed transmit audio has been seen leaving the FPGA.

**Mute ramp** `0x2008ac10` (**traced** over every counter value): counter c,
0–480; open `c = min(c+1, 480)`, closed `c = max(c−2, 0)`; c = 480 passes,
c = 0 mutes, otherwise `trunc(floor((8c+7)/15)·s/256)`. At 48 kHz: 10 ms open,
5 ms close. **Playback** `0x2008b810` writes twelve stereo pairs per half as
`L,R,L,R` then skips eight words (16 kHz zero-stuffed).

**Routing fields** (descriptor IDs; **confirmed (static)**): ACC AF/IF 85
(`0x20868d44`), ACC levels 87/90, USB AF/IF 91 (`0x20868d4a`, SET 0080), USB AF
level 93 (SET 0082, 0–255, 50 % = 128), USB AF SQL 94, USB IF level 96, LAN AF/IF
97, LAN SQL 98; dualwatch `0x208686c4` bit 5. Ratings (**confirmed (manual)**,
Basic 13-2/13-5): ACC1 pin 5 AF or 12 kHz real IF, 4.7 kΩ, about 200 mV rms IF at
default; phones tip MAIN, ring SUB; USB1 and LAN carry AF or 12 kHz real IF,
never the [USB 2] I/Q.

**USB1** is board hardware: TUSB2046 hub (IC7101), PCM2901E codec (IC7031) and two
CP2102 bridges (IC7051/IC7071) (**confirmed (manual)**, SM 5-1/10-11). Main's RZ
USB controllers are not the CI-V or audio device; one bridge reaches SCIF6. On the
service manual (sheet 10-11, PDF page 91) the two CP2102s' D+/D- (pins 4/5) connect
to the TUSB2046 hub IC7101's downstream ports, the hub's upstream pair going to the
rear [USB 1] B connector (**confirmed (manual)**); the bridges' VID/PID and string
descriptors are programmed into the CP2102s themselves and are **not given in the
service manual**. **[USB 2]** is the FT601Q with its own
BR24L16 EEPROM (IC9481), fed from the FPGA side (section 5).

**Open questions.** SRC/mixer use; what `DX_FMT` (SSIF5) carries; `0x208686c4` bit 6;
whether `DX_AF` is before or after the FPGA's AF gain; the meaning of word `43`; PCM2901
analogue levels.

---

## 8. Settings, EEPROM, SD and update

Layout history, the adjust mode and the settings file's user view are in
[eeprom.md](eeprom.md); backup in [backup-and-recovery.md](backup-and-recovery.md).

**EEPROM map** (IC4211 GT24C128B, 16 KiB, RIIC0 7-bit `0x50`; **confirmed
(static)** unless marked):

| Span | Content |
|---|---|
| `0x0040`–`0x10ef` | memories and messages (live `0x20867614`) |
| `0x1100`–`0x1757` | receiver settings (`0x208686c4`) |
| `0x1760`–`0x1e1f` | global settings (`0x20868d1c`) |
| `0x1e20`–`0x201f` | eight 64-byte operating slots |
| `0x3480`–`0x3541` | calibration block 2 (includes the tuner adjustment; the DPD adjust's factory fallback reads all 194 bytes, section 4) |
| `0x36c0`–`0x3d0f` | further user state (`0x20869414`), holding the internal tuner's per-antenna linked preset lists; not in the SD file |
| `0x3d80`–`0x3d81` | power/operate flags |
| `0x3dc0` | operating-slot selector 0–7 |
| `0x3dc4`–`0x3dc7` | hardware/region profile |
| `0x3e00`–`0x3e0f` | user-settings layout marker |
| `0x3ec0`–`0x3f57` | calibration block 1 (S-meter knots, power, supply, reference) |
| `0x3fc0`–`0x3fcf` | boot-family marker |

**The four user blocks** are described by four records at `0x20117b7c`, each a
live RAM address, a shadow RAM address and one word holding the length in its
upper half and the EEPROM base in its lower (**confirmed (static)**). The live
addresses, bases and lengths agree with the map above:

| Live RAM | EEPROM base | Length | Span |
|---|---|---|---|
| `0x20867614` | `0x0040` | `0x10b0` | memories and messages |
| `0x208686c4` | `0x1100` | `0x658` | receiver settings |
| `0x20868d1c` | `0x1760` | `0x6c0` | global settings |
| `0x20869414` | `0x36c0` | `0x650` | further user state (the tuner's linked preset lists) |

In the emulator, an EEPROM seeded by applying the All Reset defaults of the
descriptor table (`0x2011e248`, below) through these four records gave 417 scalar-width
settings (the 410 in the blocks and 7 volatile ones, below), and after boot none of them differed from its default; with it the
operate screen gained its UTC clock line (**confirmed (emulator)**, 25 Dec 2026).

Unlisted spans must be preserved. The writer `0x200335d4` splits at 32-byte
boundaries (start 31, length 66 → (31,1), (32,32), (64,32), (96,1)) and the reader
uses ≤ 32-byte chunks. `0x2002b238` writes only changed spans of the four user
blocks: wear reduction, not atomicity.

**Operating state** (**traced**). Slot `0x1e20 + 64·slot`: 56 data bytes (MAIN VFO
`0x208693dc`, SUB `+0x10`: flags, LE32 Hz at +4, mode/filter nibbles at +8), LE16
counter at +0x38; 60 bytes written. Restore clamps a bad selector to 0 and has no
checksum. Save increments the counter; on wrap to 0 it moves to the next slot and
writes the selector **last**.

**Memories.** 101 records of 20 bytes at `0x40 + 20·i` (99 channels, two scan
edges): LE32 Hz, mode/filter, flags, parameters, ten-character name.

**SD file** (`IC-7610/Setting/*.dat`, 7,708 bytes): 16-byte tag XORed with `0x55`;
LE32 length; memories, receiver and global blocks (byte-for-byte with the EEPROM
spans); 56 operating bytes; profile; LE16 `(−Σ file[0x14:0x1e18]) & 0xffff`;
two pad bytes. Save `0x200383f8`; load `0x2003aa54`, validator `0x2003a8dc`,
restore `0x20038540`, four-entry migration table `0x2011af88`. It excludes the two
calibration blocks but carries 182 bytes of tuner-adjustment data and reference
state, and the source profile (a mismatched profile can force a reset on the next
boot). SD ≤ 2 GB and SDHC ≤ 32 GB on SDHI0 `0xe804e000`, Main only (**confirmed
(manual)**, Basic 6-1).

**File calls** (**confirmed (static)**). Open `0x200af138`, read `0x200af1e8`
and close `0x200af190` are asynchronous: each returns a request id, and
`0x200ac214(id, 0)` polls it, waiting at most 10 ticks and returning > 0 while
pending, otherwise the result (0 = OK). Stock's own waiter `0x200372bc` is
unbounded. A missing file reads back `0xffffb9f3` (**confirmed (emulator)**).
Detail on [../common/firmware/sd-card.md](../common/firmware/sd-card.md#the-file-calls-ic-7610).

**Reset** (**confirmed (static)**). All Reset `0x20044e44`: invalidate marker,
initialise `0x20044bb8(0)`, flush user blocks and operating slot, publish marker.
The defaults come from the descriptors: `0x20044e44` → `0x2005f984`, which applies
`0x2005f730` to each descriptor. At boot, `0x20045d64` runs All Reset only when the
`0x3e00` layout marker does not match (the compare is `0x20043268`), so a valid
marker over other contents is taken as initialised settings.
Partial Reset `0x20044e24` uses argument 1 and preserves descriptor IDs 140–172,
187 and 223–318 (network, scope edges and others) and the reference adjust
(field 81). Neither touches the calibration blocks. A valid marker over zero
settings is not a factory image: regional bands and memory templates must be built
first.

**Schema.** 434 descriptors at `0x2011e248`, stride 40 (+0 RAM, +4 length/kind,
+0x08 default, +0xc/+0x10 limits, +0x14 callback, +0x20 label; **confirmed
(static)**; section 9 lists defaults). They divide as 434 = 419 + 7 + 8:

- **419 lie in the four saved blocks** (`0x20117b7c`, above). Of these, 410 have
  a scalar width of 1, 2 or 4 bytes with the default inline, and 9 are wider with
  a pointer default into `0x2013ee00`…`0x201402cc`: IDs 159 (15 bytes), 166, 167,
  169, 170 and 172 (16 bytes each), 187 (10), 196 (64) and 200 (3). Their width
  is in the second byte of the size word, and the seed copies them as blocks. The
  emulator seeding's 417 is every scalar-width descriptor with a non-zero address:
  these 410 plus the 7 volatile ones below (an earlier "417 in the blocks plus two
  wider" was a miscount).
- **7 are volatile scalars outside the blocks**, IDs 409, 410, 412 and 414–417,
  at `0x20203738`…`0x20203741`: not saved, default 0.
- **8 are address-0 placeholders**, IDs 190–194, 408, 411 and 413.

The 15 outside the saved ranges are the last two groups.

**Update** (**confirmed (static)**; container in [firmware.md](firmware.md)).
Each domain is sealed by an unkeyed MD5 over stored bytes; there is no signature
or rollback check. A bad stored domain-1 digest is refused with "Illegal Data." about
4 s after YES, before any flash block changes (**confirmed (emulator)**, 26 Dec 2026);
whether a corrupted data byte is caught before writing is **unknown**. Writers compare
sectors before programming:

| Target | Path |
|---|---|
| Main IC4201 | `0x2003e6a4` → `0x2003b284` (own SPIBSC0) |
| Display IC6211 | `0x2003b4e0` decodes domain 2, pages of 1,024 bytes via `CS2+0x1bc0` (request `+0x1ac0`, GPIO handshake on port 11); `SUB:0x20059f34` compares, erases, programs its own flash |
| RF flash IC9651 | `0x2003bca8`: autokey `0x2003b240`, streaming LZSS `0x2003b744`, compare `0x2003b95c`, write `0x2003bc7c` over RSPI3, from offset 0 |
| Front IC101 | `0x2003c578`: package at `flash+0x3f0000` (alternate `0x7e0000`), loader and program expanded and sent in addressed blocks over SCI; run only when the front's six reported version digits, as `d.dd-ddd`, differ from `3.01-000` (`0x2003c170`, also `0x2003d280`; 26 Dec 2026) |

D3 holds the 3.38 tag at 0, a separate 3.01-tagged indexed block at `0x40000`, and
the configuration candidate at `0x100000` (sync after per-byte bit reversal at
`0x100080`). For the main CPU the update writes the inactive slot and switches the
marker at flash `0x7f0000` last, so the old image stays in the other slot; a power cut
while the Main slot was written (8 of its 64 KiB blocks done) left the marker
untouched and the old slot booted, and stock 1.45 installed over a different main
image gave a stock slot that booted after a power cycle (**confirmed (emulator)**,
26 Dec 2026; [../common/firmware/update-mechanism.md](../common/firmware/update-mechanism.md#ic-7610)).
Interrupted-update recovery for the display CPU, the RF flash and the front CPU is
**unknown**.

**Starting an update** (**confirmed (static)**; corrected 26 Dec 2026: earlier versions
said the final YES ran `0x2008749c`, which started an update only when an
"update-file count" at `0x202004c8` was above 0, and that the update never starts
under emulation). The update screens' state byte `0x202004bc` (states `0x27`–`0x2d`,
dispatcher `0x2008406c`) is the first byte of the update operation struct. The start
from the SD card is one chain, and the final YES has to be held. Touching it calls
`0x2004b430`, which stores a 200-tick target at `0x202c34c4`+1 and zeroes the
elapsed-tick byte `0x202cc72e`; the tick task `0x2008ea4c` counts it up, and the runner
at `0x2004b3d8`–`0x2004b3ec` fires the callback `0x200529ec` when it reaches the
target. The runner `0x2004b3d8` has no direct `bl` callers — it is reached through
a pointer and its callback runs via `BLX r4` — so breaking at `0x2004b3d8` is the
way to time the hold (27 Dec 2026). A release before then cancels the start, so a tap does nothing. The callback
sets state `0x29`, and the dispatcher steps `0x29` → `0x2a` → `0x2b`. The operate loop
then runs `0x20074a7c`, which, when `0x202014fb` and `0x202002b1` are both 0, calls
`0x20074630`; that dispatches on `0x202004bc` (`0x18` is its stop case) and at `0x2b`
branches to `0x200470b0`, which calls `0x200465e8`. `0x200465e8` sets the start gate
`0x202014f7` to 1 at `0x2004678c`, its only store of 1 (`0x200464a8` clears it). With
the gate at 1, state `0x2b` posts file-task command 11 (`0x2003917c` →
`[0x202001c8]+0x4c`), and the file task `0x20040ad0` runs the orchestrator
`0x2003e6a4`, its only caller. So the gate is set by the update's own operate-loop
sequence once the held YES has fired, not at power-on: `0x200465e8` and the power-on
session `0x20045b70` (called from `0x20045fc8`, in the power state machine; section 1)
are separate and neither calls the other (corrected 25 Dec 2026: earlier versions said
`0x202014f7` was set at the end of power-on). The 200 ticks are the manual's 1 s hold;
the real tick rate is **unknown**.

A second, direct route reaches `0x2b`: the menu entry `0x2011d1f8` (set `0x20087538`,
get `0x2008751c`) leads to `0x2008749c`, which posts `0x2b` at `0x200874bc` only when the
signed count `0x202004c8` (struct `+0x0c`) is above 0 and saves its row at
`0x202c8c28`. That count sits beside the SD file count at `+0x10` (`0x202004cc`), and
`0x200879a0` resets it to −1. The SD path does not use it. Which screen or source the
direct route serves is **unknown**.

In the emulator (**confirmed (emulator)**, stock Main 1.45 and file, 26 Dec 2026) the
menu lists the card's file; a 0.15 s press never starts an update, while 2.5 s and 5 s
holds start it every time, about 1.7 s after the touch by the host's clock, with
`0x202004c8` still 0. The earlier dead-YES run was a 0.15 s tap. The menu path and the
reasoning are on
[../common/firmware/update-mechanism.md](../common/firmware/update-mechanism.md#ic-7610).

**Open questions.** Unsaved user-block records; memory flag bits; old-layout
migrations; EEPROM ACK/error paths; the field layout inside the DPD tables (their
spans are known, section 4; no DPD-named descriptor exists among the 434); Front
loader protocol; the failure order of the display and RF stages (the front stage runs
after Main's slot and marker are written: in the emulator a failed front stage, "Failed to
update FRONT CPU firmware", left Main already switched, **confirmed (emulator)**, 26 Dec 2026).

---

## 9. CI-V notes adding to civ.md

[civ.md](civ.md) covers transports and quirks; [civ-commands.md](civ-commands.md)
lists the table. Firmware contract (**confirmed (static)**):

**Ports.** REMOTE is **SCIF3** `0xe8008800` (init `0x20016cc4`, refresh
`0x20016eac`); USB CI-V is **SCIF6** `0xe800a000` (init `0x20018594`, baud
`0x20017d24`). Settings at `0x20868d1c+`: `0xeb` REMOTE baud (0 = 4800, 1 = 9600,
2 = 19200, 3 = Auto), `0xec` address (default `98`), `0xed` transceive, `0xee`
USB/LAN→REMOTE transceive address, `0xef` output for ANT, `0xf0` Link/Unlink,
`0xf1` USB baud (4800…115200, 6 = Auto), `0xf2` USB echo. Auto starts at 9600.
SMR/BRR: 4800 `0001/67`, 9600 `0000/cf`, 19200 `0000/67`, 38400 `0000/33`, 57600
`0000/22`, 115200 `0000/10`. Link drives **P8_10 high** (PSR8 `0x04000400`) and
disables SCIF6 TE/RE; Unlink drives it low and enables SCIF6. REMOTE busy/receive
wakes on IRQ3 (very likely P4_11, **inferred**; there is no P0_7 on this package), USB on
P1_7/IRQ7.

**Ingress** `0x2000ec3c` polls REMOTE (`0x20202750`), USB (`0x20202871`), [USB 2]
(`0x20202fd8`) and LAN (`0x20202992`) queues in that order, copies up to 100
bytes to `0x202030a3`, records the context (0 REMOTE, 2 USB, 3 [USB 2], 1 LAN),
dispatches and returns the reply to the originating queue.

**Dispatcher** `0x2000e924`: reject commands ≥ `0x2b`; unwrap `29 00/01` (receiver
select) and require the route's wrapper bit; command entry `0x20115f00 + 8·cmd`
(43 slots), selector list ending `FD`, a leading `FE` meaning fallback (the
unmatched byte stays as data); route record `0x20116058 + 16·index`. Flags: bits
0/1 operating context, **bit 3 external ports, bit 4 [USB 2]**, bit 8 start-up,
bit 9 `29` wrapper, bit 12 apply class, bits 14:13 reader length, 19:15 / 26:20
setter min/max. A reader wins when the length after the selector equals its
length exactly; else a setter needs `min ≤ len ≤ max`. Setter return 0 → `FB`,
1 → read reply, other → `FA`. **165 entries, 164 routes** (`1C 05` and `1E 00`
share one reader). Route flags include transmit commands; they are not an
allowlist.

**`16 xx`**: the subcommands' handlers are a block at `0x20116504`, in the order of
the subcommand list at `0x20116aee`; `16 44`, for example, is entry 8 (setter
`0x2004d83c`, reader `0x200152d4`) (**confirmed (static)**).

**`1A 05`** (`0x20011c08`): items 1–310, entry `0x201159dc + 4·(id−1)` = wire kind,
owner (0 descriptor, 1 direct receiver path), LE16 field. Owner 0 also checks
regional availability (`0x2005fb0c`). SET 0290–0295 are the six direct entries.
Wire kinds: 0/1 one BCD byte; 3 one or two BCD bytes within limits; 4 LE16 as
two BCD; 7 signed time offset (hours, minutes, sign); 8 date; 11 frequency edges;
12 nibble pair; 13 RGB; 15 padded text; others dedicated. SET 0310 (IC-PW2 dual
connection) is firmware-only.

**Scalar `1A 05` set and read** (**confirmed (static)**, run against synthetic
memory for 133 items, with refusals). The family setter `0x20012d84` decodes the
two-byte item with `0x20011c08`, checks availability (`0x2005fb0c`) and sends
kinds 0 and 3 through `0x20011d08`. Item `0000` or `0311`, a bad BCD nibble, a
value over 255, a wrong length or a value outside the descriptor's limits is
refused **without a store**. Otherwise exactly one byte is written to the
descriptor's RAM field; the apply step `0x20060880` calls the descriptor's
callback and ORs `0x40` into `0x202014b8`, even when the value is unchanged.
The reader `0x20015c34` echoes the two item bytes and serialises the value
(`0x2001574c`). For the 133 items below the callback is a plain return
(`0x20088838`), so the command's own effect ends at the store; whatever uses the
setting reads it later. Items with active callbacks, and items 35, 131 and 189,
are special cases not covered here. Selected rows (decimal codes; the default is
descriptor +0x08, not a user's saved value):

| SET | Setting | RAM | Range / default |
|---|---|---|---|
| 0013/0014, 0018/0019, 0020/0021 | SSB, AM, FM TX bass / treble | `0x20868d1c…d21` | 0–10 / 5 |
| 0024 / 0026, 0027 | Beep (confirmation) / beep level MAIN, SUB | `0x20868dc8` / `dca`, `dcb` | 0–1 / 1; 50–200 / 100 |
| 0029 / 0030 | TX Delay HF / 50 MHz | `0x20868dcd` / `dce` | 0–5 / 0 |
| 0038 | Tuner (PTT Start) | `0x20868dd9` | 0–1 / 0 |
| 0043 | RTTY keying polarity | `0x20868de6` | 0–1 / 0 |
| 0071 | Phones level | `0x20868d41` | 0–30 / 15 |
| 0086 / 0087 | LAN output select / LAN AF SQL | `0x20868d50` / `d51` | 0–1 / 0; 0–1 / 1 |
| 0090 | LAN MOD level | `0x20868d54` | 0–255 / 128 |
| 0091–0094 | DATA OFF, DATA1, DATA2, DATA3 MOD | `0x20868d55…d58` | 0–5 / 2, 1, 3, 4 (MIC+ACC, ACC, USB, MIC+USB by the source list in section 4) |
| 0113 | CI-V USB/LAN→REMOTE transceive address | `0x20868e0a` | 0–223 / 0 |
| 0117, 0118 / 0119, 0120 | external meter output / level, MAIN, SUB | `0x20868d5b…d5e` | 0–7 / 0; 0–255 / 128 |
| 0122 / 0123 | SEND relay type / ACC BAND voltage output | `0x20868d5a` / `d59` | 0–1 / 1; 0–2 / 2 |
| 0125 | REF IN | `0x20868d5f` | 0–1 / 1 (see the last section) |
| 0126 / 0134 / 0135 / 0139 | DHCP / Network Control / Power OFF setting (remote) / Internet access line | `0x20868e1d` / `e3e` / `e06` / `e46` | 0–1 / 1, 0, 0, 0 |
| 0145 | meter response | `0x20868d66` | 0–2 / 1 |
| 0166 / 0170 / 0176 / 0178 | scope during TX / averaging / waterfall speed / peak colour level | `0x20868e9a` / `eab` / `e9f` / `e9e` | 0–1 / 1; 0–3 / 0; 0–2 / 1; 0–9 / 9 |
| 0227 / 0229 / 0230 / 0231 | keyer repeat time / rise time / paddle polarity / key type | `0x2086904a…4e` | 1–60 / 2; 0–3 / 1; 0–1 / 0; 0–2 / 2 |
| 0261 / 0262 | SCAN speed / resume | `0x20869080` / `81` | 0–1 / 1 (section 3) |
| 0265 / 0271 / 0273 / 0274 | voice repeat time / PRE-REC / REC time / play time | `0x20869039` / `42` / `3c` / `3b` | 1–15 / 5; 0–3 / 2; 5–30 / 15; 3–10 / 5 |
| 0297 | inhibit timer at USB connection | `0x20868e12` | 0–1 / 1 |

The other scalar items (speech, screen capture, keyboard and mouse, display,
waterfall, RTTY/PSK decode and log, recorder) follow the same contract.

**Specifics.** `19 00` returns `98` from a constant (`0x2011f5d8`), whatever the
configured address. `27 13` stores and reads `0x208686c4+0x29` (not a no-op).
`1C 00` with a value keys the transmitter through the latch (section 4); `16 66`
inhibits. The service routes `1A D0 D1 D3 D5 D6 D7 E0`–`E6` exist (13 codes) and
include settings erase and MAC/adjust writes; do not exercise them.

**Open questions.** Non-scalar codecs and active callbacks (the scalar
no-callback items are now settled above); items 35, 131 and 189; what consumes
each stored setting; Auto baud and collision timing; [USB 2] routing.

---

## 10. Front controls and display

Panel hardware is on [front-panel.md](front-panel.md).

**SCI** (**confirmed (static)**, parser traced over all 1,681 offset/length pairs).
Main SCI `0xe800b800`: SMR +0, BRR +1, SCR +2 (b7 TIE, b6 RIE, b5 TE, b4 RE), TDR +3,
SSR +4, RDR +5; ISRs `0x200554ac` (RX), `0x2005560c` (TX). Frame `FE payload FD`;
payload `FD/FE/FF` sent as `FF 0D/0E/0F`; a bad or dangling escape or overflow
discards the frame; `FE` resynchronises; no checksum. Payload `[offset, data…]`
updates the **40-byte report** at `0x208675ea` when `offset + n ≤ 40` and n ≥ 1,
then sets `0x202014b0` bit 2 (the shared span-dirty word; the sequencer also touches it once
per step, from `0x200354ac`, `0x20055640`, `0x200558a4` and `0x200559a4`). The receive code (`0x200554e0` on) counts the frame
in `0x202002f0`: `FE` sets it to 1 and each byte after it adds one, so on `FD` the
count is the payload length plus one, and a frame of at least the offset byte
(count ≥ 2) goes to the dispatcher `0x200553fc`. That takes payload byte 0 as the
report offset and copies the count − 2 data bytes to `0x208675ea + offset` if they
fit within the 40 bytes; an offset-only frame (no data bytes) is dropped without
setting bit 2 (**confirmed (static)**). In an emulator run, injected dial,
touch and key bytes landed in the report this way (**confirmed (emulator)**). A
full report is 43 wire bytes unescaped. `F0`
(identify) and `F1` (request a full report) are single-byte payloads; in an
emulator study the main CPU's `F1` control frame drew the full 40-byte report
(**confirmed (emulator)**, 25 Dec 2026). Service
priority `0x20055aa8`: wait while sending; bit 6 → F1, bit 7 → identify retry,
bit 5 → full 19-byte configuration, bit 4 → changed configuration span (shadows
`0x2086759c`/`0x208675af`), bit 3 → service block. The baud is now settled
(**confirmed (static)** for the register values, **confirmed (datasheet)** for the clock):
`0x2009ad98(0,1,3)`, called at `0x2005572c`, loads channel 1 (SMR at `0xe800b800`) from the
`(SMR, BRR)` table `0x2012f4bc`, whose rows are `(1,0x67)`, `(1,0x33)`, `(0,0x67)`, `(0,0x33)`.
At P0φ = 32 MHz (now datasheet-confirmed, section 1) these give 2404, 4808, 9615 and 19231 baud —
a 2400/4800/9600/19200 table — and the front link uses **row 3: SMR `0x00`, BRR `0x33` (51) =
19,231 baud (19200 nominal)**. (This supersedes the earlier "BRR = calibration byte + 116" reading
of `0x20055d78`.) The scan period has no timer of its own: it runs at the operate-loop rate
(`0x20046fd4`), so its wall-clock period is still open.

**Sign-on** (**confirmed (static)**). `0x20055b20` sends F0 and retries every five
counter steps up to 75; the configuration phase allows 12. `0x20055d38` copies
**registers 1–12** to `0x208675c2` once; a late report cannot repair it. Registers
1–6 are the public identity; 7–12 are formatted `r7.r8r9-r10r11r12` and compared
over eight bytes with Main's expected value (`0x2003c16c`); mismatch sets
`0x202001d9` and raises a Front version warning. The SD updater compares the same six
digits with the string `3.01-000` at `0x2003c170` (a second copy at `0x2003d280`) and
reprograms the front only on a difference (section 8); whether `0x2003c16c` is a
literal pointing at that string, or a separate value, is not settled.

**Report registers** (decimal): 0 status; 1–12 identity; 13–21 key bits (41
keys, TRANSMIT at 13.7); 22 touch tag (0 down); 23–24 / 25–26 X / Y big-endian,
calibrated 0–799 / 0–479; 27–28 main dial, a big-endian u16
modulo 65536 (two counts per detent; **confirmed (static)** and **confirmed
(emulator)**); 29 unassigned; 30 MULTI, 31 RIT/∂TX, 32/33
inner/outer PBT, each modulo 256; 34/35 MAIN AF / RF-SQL, 36/37 SUB AF / RF-SQL,
38/39 key speed / pitch, 0–255 absolute. POWER is not in the report (P1_6).
Counters should be differenced as
`((new − old + 2^(w−1)) mod 2^w) − 2^(w−1)` (**inferred**). Main owns hit testing
(`0x2008fb74`) and key handling (below); the display CPU never sees input.

**Keys** (**confirmed (static)**, an independent static analysis, 25 Dec 2026).
That analysis tied a label table at `0x20126299` (40 labels, 39-byte stride) and a
key map at `0x2012f2cd` to `0x2004b338`; a later trace found neither address in
that routine (below), so which code reads them for keys is **unknown**. Registers
13–18 hold 40 of the 41 key bits; those named in the analysis, with the key code
each bit gives (from the code table below):

| Key | Register.bit | Key code |
|---|---|---|
| TRANSMIT | 13.7 | `0x03` |
| MENU | 14.7 | `0x08` |
| TUNER | 14.1 | `0x04` |
| AUTO TUNE | 15.2 | `0x0e` |

**TRANSMIT is at 13.7** (**confirmed (static)** and **confirmed (emulator)**;
corrected 25 Dec 2026, when earlier versions held it as a static reading only).
Key code `0x03` becomes event `0x07` (event table below), whose handler
`0x2004cbf0` toggles transmit: it calls the keying entry `0x2004cb54` with the
inverse of latch bit 5 and source 0, the front key. In an emulator run with the
report bytes written directly, pressing 13.7 took the sequencer to state 3 with
flags `0xbe` and request = published set = `0x8000` (section 4); holding it kept
the radio keyed, and releasing it and pressing again unkeyed it (state 0, flags
`0x40`), so the key is a toggle. Pressing 14.5 or 14.7 did not transmit. A
reading that gave TRANSMIT as key code `0x07` (14.5) took the event code for the
key code. An earlier emulator configuration, in which injecting 13.7, 13.4 or 13.1
changed nothing visible, is not a contradiction; why it saw nothing is
**unknown**, and the likely reasons are these:

- the scanner acts only on a change, so a bit already set at start-up never makes
  a press;
- the scan is skipped while bit 7 of `0x202002ca` is set or `0x2000cf0c(0)`/`(1)`
  is non-zero (below);
- a later display-CPU packet can overwrite an injected byte;
- `0x2004cb54` refuses a request while transmit is inhibited (section 4).

A refused press can look like a press followed by an unkey, because the thermal
routine runs straight afterwards (**confirmed (static)** and **confirmed
(emulator)**). `0x20034a84` runs once a second, and at once when the sequencer's
keyed bit `0x20200569` bit 4 changes. It takes the thermal row's flags from `0x20118e8e + 8·row +
6`. Rows 0–9 (below 639 raw) carry neither. Row 10 (raw 639, flags `0x02`) holds the reduction and
clears the inhibit; row 11 (706, flags `0x09`) sets the reduction and holds the inhibit; rows 12
and 13 (772 and 1023, flags `0x05`) set both. It writes the reduction field into `0x202014b6` bit 5
(`0x20034bc4`). When the inhibit field disagrees with `b6` bit 3, it calls
`0x2004cb54(0, 0xff)` from `0x20034c00`, which is a protection unkey. The
temperature comes from `0x20867374+0x6e`, a copy of `CS2+0x70`. In an emulator
run with `b6 = 0x28` set at idle, the press reached `0x2004cb54(1, 0)` (return
address `0x2004cc0c`) and was refused without a popup. The thermal pass then
unkeyed and cleared `b6`, and the next press keyed: `b5 = 0xa0`, state 3, flags
`0xbe`, request `0x8000`. An emulator whose `CS2+0x70` sits hot therefore never
transmits from the panel. The cause is the same as the stuck ladder keys later in
this section: an ADC slot whose idle value is wrong.

**The TX badge follows the sequencer, not the request latch** (**confirmed
(static)** and **confirmed (emulator)**). `0x2005a068` is called only from the
operate-screen refresh (`0x2005aaac`). It stores one state byte at
`0x2005a184`, into `CS2+0xbda`, or into `CS2+0xc9e` when `0x208686c4` bit 6 is
set. The byte is 3 when `b6 & 0x48`, else 2 when `0x20200569` bit 4 (keyed) is
set, else 4 when `S+0xad` is non-zero and `0x2001c6c4` agrees, else 1. An
emulator run read 1 at idle, 2 keyed and 3 with the sensor at 800.
- **When it is written:** only on the operate-page branch of the page builder (`CS2+0xa24` =
  2). The branch is skipped while `0x202014c6` is 4 or 5, or while `0x20200558` or
  `0x202014e5` is non-zero.
- **What `0x20200569` bit 4 means:** it comes from the output stage, not from the
  sequencer's flag table. The dispatcher's write at `0x20091bc0` keeps bits 4, 2 and 1
  from the old value. `0x200aa228` builds `0x20200724` from the per-state table
  `0x2012fe5d`, `0x200a42a0` copies it to the mailbox at `+0x82`, and `0x20074568`
  copies it into `0x20200569`. In table order bit 4 is set in states 2–6, but the output
  stage clears it while `REFULK` (P0_5) reads 0, while `0x202006ee` bit 1 (stuck key) is
  set, or while `0x2020069c` is non-zero (a separate live condition the stage samples at
  `0x200aa278`; `0x2020069c`/`9d` is written by `0x200a51d8` and the adjacent `0x2020069e`/`9f`
  by `0x200a51e0`). At key and unkey edges `0x200a51d8` re-stores an already-0 value rather
  than changing it — `0x2020069c` moves only during start-up settling (seconds into bring-up),
  so it read 0 at every key and unkey edge and this gate stayed open through keying
  (**confirmed (emulator)**). So bit 4 shows transmit actually reaching the
  output stage, and a request that passes every gate in this section can still leave it
  clear. Keyed in an emulator run, the state was 3 and `0x20200724` read `0xbe`
  (**confirmed (emulator)**).
- **Value 4** is chosen over 1 by a four-call readiness chain (RF, PA, ALC); it does not
  gate transmit.
- **`CS2+0x98` is not a transmit sign:** it already reads `0x80` in state 1, so it does not
  show that transmit happened.
- **Drawing it:** the display CPU keeps its own copy of each receiver's record
  (`0x2002f490`, at `0x20240f4c + 0x138 + 0xc4·n`) and redraws the badge through
  `0x20027234` only when `+0x7e` changes, or on a full redraw (**confirmed (static)**). The
  drawer `0x20035040` maps the value through `0x201945f0` to one of four sprites:

  | Value | Badge | Meaning |
  |---|---|---|
  | 0 | nothing | |
  | 1 | red outline | receive |
  | 2 | solid red | transmit |
  | 3 | grey | the thermal transmit-inhibit (`b6` bit 3, the thermal protection of section 4), or another inhibit; `0x2005a068` picks it on `b6 & 0x48` |
  | 4 | **unknown** | the readiness case |

  The appearances are **confirmed (emulator)**, from screenshots of the stock display
  firmware.

**A red outline at idle is normal**: it is value 1, receive. In an emulator run, `CS2+0xbda`
went 1 → 2 → 1 across a key-up and `0x202006ee` stayed 0 (**confirmed (emulator)**). An
earlier note here said the screen froze after its first repaint. That came from a capture
reading the back buffer, and it is withdrawn (corrected 25 Dec 2026): the firmware repainted
within 80 ms of each change.

Two other readers of register 13 are live: `0x20052880` compares bit 4 (with a
bit of another register) against a status bit and, when they differ, runs the
settings-apply sweep `0x2004c95c` and a redraw `0x20041694` (via `0x200255d8`), and
fired on injection; and `0x20036128` snapshots bit 1 to `0x20035890+0x68f`, which
`0x20045c60` passes to `0x200a6b28` in init (read once at start-up) (**confirmed
(static)**, routines confirmed 27 Dec 2026; **confirmed (emulator)** for the firing).
What bits 4 and 1 **mean** physically is still **unknown**; bit 1 has no key code.

**Register 14** (**confirmed (static)**). The key scanner reads it by index, as it
reads registers 13–20, and two routines read it at fixed offsets. The draw gate
`0x200530f8` tests bit 0 only. Bit 7 (key code `0x08`) is read at a fixed offset
only by the power-on held-key checks: `0x200458c0` (with register 17 bit 4),
`0x2004590c` (with register 13 bit 6) and `0x20045a88` (with register 13 bit 5).
What a real front unit reports in register 14 is **unknown**. The emulator's model
writes `0x01`; in one emulator configuration the register read `0x81` at idle,
which with the all-zero polarity table makes 14.0 and 14.7 read as held. Whether
`0x81` is a real idle value is **unknown**.

POWER is a direct line (P1_6), not a report bit. Not yet placed: the 41st key,
each key's handler beyond the three events below, and the individual LED bits.

**Key codes** (**confirmed (static)**). Key handling is a chain of three stages.
The input pump `0x2004c86c` runs the scanners only while two per-receiver bytes
(`0x202026bc + 12·rx`, read through `0x2000cf0c`) are both 0 and bit 7 of
`0x202002ca` is clear. The key scanner `0x2004c70c` (called only from the pump, at
`0x2004c8e8`) scans registers 13–20 in rotation, one a call, through the accessor
`0x2004c6ec`. It compares each with its previous copy, using the idle-polarity
table `0x2011b4e2`, which is all zero, so a set bit means pressed; it takes the
lowest newly changed bit. A ninth slot, register 21, is reached by another path
(through `0x202002d7`).
A hit from it or from the pump's three other scanners (`0x2004c5ac`, `0x2004c530`,
`0x2004c474`, for input classes not yet identified) is posted through `0x2004b54c`,
which skips codes 50–61, drops codes 1, 2, 62 and 63 while setting `0x20868d1c+0x333` is
non-zero, and `0x200550e8` (front-link housekeeping that diffs 12 mirror fields — **not** a key
re-armer, corrected 27 Dec 2026). Codes 50–61 (`0x32`–`0x3d`) are exactly register 19
bits 2–5 and the register-21 slot (table below); that they are dial and encoder
direction codes rather than keys is **unknown** (it would explain why the post
skips them). When bit 7 of `0x202002ca` is set, the
dispatcher `0x2004b3a0` takes the code from `0x202c34c4`, passes it to
`0x2004b338` (which rejects `0xff`/`0xfe` and does a table lookup through
`0x20006330`), calls the handler pointer stored with it, and clears bit 7. So
`0x2004b338` is the per-code dispatch stage, downstream of the scanner, not a
scanner itself. The dispatcher has one caller (`0x2004b3c0`). Bit 7 of `0x202002ca` is
set from the loaded image at start-up — the byte lies in the bootstrap LZSS
decompressor's output range, and `0x200042b8` is that decompressor's literal-byte
store (function `0x2000425c`, filling `0x20005000`–`0x20206e6c`), so the `0xff` is
decompressed image content, not a deliberate flag write — and, in an emulator run,
cleared once about 1.6 s in (`0x2004b2c4`) and not set again, so the dispatcher did not
run there. What re-arms the gate is now identified (corrected 27 Dec 2026): bit 7 of
`0x202002ca` is written by `0x2004b430` (literal `0x2004bcf8`), the generic "arm pending UI
action" with many callers, and the key path's call into it is `0x2004c46c` — `0x200550e8` is
**not** the re-armer. Ordinary keys do not pass that gate at all (they go `0x2004b54c` →
`0x2004b048` → the pair table `0x2011b774`), so the 1.6 s gate-clear under emulation did not block
keys (**inferred**). In a different emulator configuration codes
did reach their handlers (above), so the gate is not stuck in every case. The label table `0x20126299` is referenced only from
`0x2005a89c`/`0x2005a8c0` (28-byte records) and the map `0x2012f2cd` only from
`0x200993a8` inside `0x2009939c`; there are no `movw`/`movt` pairs reaching either elsewhere, and
`0x20006330` is a generic bit primitive on the unrelated table `0x20006bdc`, so it does **not**
reach them indirectly (**confirmed (static)**, 27 Dec 2026).

As on the rest of the family, the scanner numbers the bit
`raw = (register − 13) · 8 + bit` and looks the code up in a byte table at
`0x2011b4eb` (reached through `0x2004d284`): `code = 0x2011b4eb[raw]`. It stores
the raw number at `0x202002c6+7` and the code at `+8`. The table, as key codes in
**hexadecimal** by register and bit ("—" = no key):

| Register | bit 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|---|
| 13 | `11` | — | — | `1d` | `14` | `09` | `0a` | `03` |
| 14 | `05` | `04` | `25` | — | `06` | `07` | `26` | `08` |
| 15 | `0b` | `0c` | `0e` | — | `27` | `2a` | `2d` | `31` |
| 16 | `28` | `2b` | `2e` | `30` | `29` | `2c` | `2f` | `1c` |
| 17 | `12` | `13` | — | — | `0d` | `0f` | `10` | `1b` |
| 18 | `15` | `16` | `17` | — | `18` | `19` | `1a` | — |
| 19 | — | — | `35` | `34` | `33` | `32` | `02` | `01` |
| 20 | — | — | — | — | — | — | — | — |
| 21 (ninth slot, `0x202002d7` path) | `39` | `38` | `37` | `36` | `3d` | `3c` | `3b` | `3a` |

Registers 13–18 carry 40 codes, which agrees with the 40 key bits placed there
above. Two codes are gated before they act: `0x11` (decimal 17, at 13.0) by
`0x200280a0`, and `0x15` (decimal 21, at 18.0) by `0x20027b2c`; the same two codes
whether written in decimal or hexadecimal. In an emulator run, a key byte giving
raw 55 (register 19, bit 7) produced code 1 (**confirmed (emulator)**), which is
`0x01`, the table's entry for 19.7. How this table relates to the key map at
`0x2012f2cd` is not established.

**Key codes to events** (**confirmed (static)**). `0x2004b54c` turns key codes
1–29 into an event code through the u16 table `0x2011b54c[code − 1]`; codes 30 and up
use their own range tables (`0x2004bce8`, `0x2004bd0c`–`bd18`), and codes 50–61 are
dropped (`0x2004b584`–`0x2004b5a4`). Events are dispatched through the 349-entry
{event, handler} pair table at `0x2011b774`…`0x2011c25c`. The full code → handler map
for codes 1–29 is now traced (27 Dec 2026, **confirmed (static)**): `01`→`0x20050878`,
`02`→`0x20050880`, `03`→`0x2004cbf0`, `04`→`0x2004d1a0`, `05`→`0x2004d2e0`,
`06`→`0x2004cf1c`, `07`→`0x2004cd9c`, `08`→`0x200510b8`, `09`→`0x20054b80`,
`0a`→`0x200511e0`, `0b`→`0x200504f0`, `0c`→`0x20050634`, `0d`→`0x20051ea8`,
`0e`→`0x2000cc2c`, `0f`→`0x2004f4c8`, `10`→`0x2004f588`, `11`→`0x2004fcbc`,
`12`→`0x2004fc20`, `13`→`0x2004fa54`, `14`→`0x2004b040` (a return-0 stub, so code
`0x14`/20 is a deliberate no-op), `15`→`0x2004e8a4`, `16`→`0x200417c8`,
`17`→`0x2004f0ec`, `18`→`0x2004f350`, `19`→`0x2004f3e0`, `1a`→`0x2004f418`,
`1b`→`0x2004e740`, `1c`→`0x2004f7d4`, `1d`→`0x2004fa18`. What codes 30–49 map to,
through the range tables, is still open. Three of the handlers are detailed below:

| Key code | Bit | Event | Handler | What it does |
|---|---|---|---|---|
| `0x03` | 13.7 | `0x07` | `0x2004cbf0` | toggles transmit through `0x2004cb54` (source 0, front key); TRANSMIT (above) |
| `0x07` | 14.5 | `0x2a` | `0x2004cd9c` | tests bit 0 of the transmit-VFO record `0x208693dc` and V+6+receiver, and may start a 125-tick timer; not TRANSMIT; which key it is is **unknown** (it looks VFO- or split-related, **inferred**) |
| `0x08` | 14.7 | `0x26` | `0x200510b8` | if `0x200805f4` is set, calls `0x2008128c`; otherwise `0x200817f8(7)`, which looks like opening screen 7. **MENU**: code 8 opens the MENU screen (**confirmed (emulator)**, 25 Dec 2026; formerly a static reading only) |

**What the key codes do** (**confirmed (emulator)**, 25 Dec 2026, each code tapped
once in an emulator run with the operate screen up). The codes in this table, and
in the emulator notes, are **decimal**; the hexadecimal code and the bit it comes
from are given beside each:

| Code (decimal) | Hex | Bit | Effect on the operate screen |
|---:|---|---|---|
| 1 | `0x01` | — | a +50 Hz frequency step (UP, **inferred**) |
| 2 | `0x02` | — | a −50 Hz frequency step (DOWN, **inferred**) |
| 9 | `0x09` | — | opens the QUICK MENU (VFO/MEMORY, Meter Select, Drive Gain, REC Start) |
| 10 | `0x0a` | — | opens the S/Po meter and SPECTRUM SCOPE pane; a re-tap closes it (scope toggle, **inferred**) |
| 17 | `0x11` | 13.0 | opens the MULTI menu (RF POWER, MIC GAIN, DIGI-SEL, NOTCH, NOTCH WIDTH, MONITOR) |
| 18 | `0x12` | 17.0 | SPLIT badge |
| 19 | `0x13` | 17.1 | DUAL-W badge |
| 22 | `0x16` | — | steps the receive filter FIL1→FIL2, re-tap →FIL3 (FILTER, **inferred**); no RF command word, so DSP-side (**inferred**) |
| 24 | `0x18` | 18.4 | RIT |
| 25 | `0x19` | 18.5 | ∂TX |
| 26 | `0x1a` | 18.6 | acts in the RIT area, as 25 does, but only with RIT ON (RIT-on only, **uncertain**) |
| 27 | `0x1b` | 17.7 | acts in the RIT area, as 25 does, but only with RIT ON (RIT-on only, **uncertain**) |
| 28 | `0x1c` | 16.7 | moves the MAIN/SUB focus, with no frequency change — **not** a VFO swap |
| 29 | `0x1d` | — | swaps the MAIN and SUB frequency, mode and BPF; focus stays on MAIN (CHANGE, **inferred**) |

Extended by a fuller survey (27 Dec 2026, Main+display pair): codes 1, 2, 9, 10,
22 and 29 added above; the bit each new code comes from was not read in this run
(`—`). Corrections (27 Dec 2026): code 28 moves the MAIN/SUB focus and does **not**
swap the VFOs — the swap is code 29; this reverts a 25 Dec edit that had taken 28
for a VFO swap. Code 22 **does** change the receive filter on screen, so the earlier
"no surveyed code changes a mode, filter or band" no longer holds; it carries no RF
command word, so the change is DSP-side (**inferred**). Codes 26 and 27 act in the
RIT area only with RIT ON — with RIT off they showed nothing — so that reading is
RIT-on-only (**uncertain**); the 25 Dec run did not note the RIT state. Which
RIT-area function codes 26 and 27 are is still **unknown**. Code 17 being the MULTI
menu fits its guard `0x200280a0` (above), which is why 13.0 is gated. The remaining
codes 3–8, 11–16, 20, 21, 23 and 30–61 changed nothing visible in this run, so what
most of them are is **unknown**; code 8 among them is MENU,
which opened the MENU screen in a later emulator run (**confirmed (emulator)**,
25 Dec 2026). Why the tap showed nothing here: a single 120 ms tap opens MENU (**confirmed (emulator)**, 25 Dec 2026), the same press length as the earlier run, so press length is not the difference. The likely cause is screen state (**inferred**): in the run that opened MENU the operate screen was fully composed, a frequency having been set over CI-V, while the earlier runs had not finished operate. Timing is less likely); code 3 among them is
TRANSMIT, which keys the radio without changing the operate screen at receive,
and a key whose effect is off the operate screen, or needs a second press, would
look the same. Which physical key carries each of these codes follows from the
code table only through the register bit, which no radio has confirmed
(**inferred**). TRANSMIT is no exception: keying confirms that 13.7 is the
firmware's transmit toggle, but that the physical key sets 13.7 comes from the
emulator's key map and is **inferred** (corrected 25 Dec 2026: earlier versions
called its bit confirmed by keying).
**Touch** (**confirmed (emulator)**). A touch reaches the dispatcher through the
same block `0x202c34c4` as a key, with code `0xff`, a zone id, and handler
pointers at `+4` and `+8`; the hit test (`0x2008fb74`) supplies the zone. Two zones
seen: zone 37, handler `0x2004de50`, at the mode button (185,170); zone 200,
handlers `0x2004d514` and `0x2004d4cc`, at the ATT soft key (40,180).

**Where panel input goes.** Keys and touch reach their handlers through
`0x202c34c4` and the dispatcher (above). The main dial takes its own path, from
the report count to the frequency (**confirmed (static)**; the step and the
frequency change also **confirmed (emulator)**):

- **Count.** `0x2002572c`, called with r0 = 0, compares the count in registers
  27–28 with its shadow at `0x208675c2+0x1b`, stores the sign in bit 7 of
  `0x2020013c` and the size of the change, capped at 255, in `0x20200138`, and
  returns 1 when the count has changed. Its wrapper `0x20027178` is called every
  third pass of the operate loop from `0x20046fd4`, and also from `0x200748d8` and
  `0x20074bf0`. Called with r0 = 1, the same routine does this for the hardware
  encoder words `0x2020149b`/`0x202014b1` (wrapper `0x20027364`).
- **Gates.** `0x20026d00` then tests a set of gates and, if any is set, goes to
  `0x20026d84` without tuning: `0x2000cf0c(0)` and `0x2000cf0c(1)`, the same
  per-receiver bytes that gate the input pump; bit 7 of `0x202002ca`, the
  key-dispatch pending bit (above); bit 6 of `0x202cc900` (`0x20090b74`);
  `0x202b97b0+14` (`0x20047fb8`); `0x2020057c` (`0x20092830`); `0x202868b3`
  (`0x200292fc`); and `0x20200558` (`0x200913a4`). What each gate means, other
  than the dispatch bit, is **unknown**. `0x20047fb8` (the internal tuner),
  `0x20092830` and `0x200292fc` are also the transmit reason collector's busy
  tests (section 4), so those gates most likely hold the dial still while a tune
  is in progress (**inferred**). With all clear, `0x20026f7c` switches on
  the screen byte `0x208686c4+21` (0 = operate) and, on the operate screen,
  reaches `0x20027108`.
- **Step** (**confirmed (static)**; corrected 25 Dec 2026, twice: earlier
  versions read settings byte `+0xd3` as the tuning-step index, and then as the
  selector of the divisor row). `0x20027108` takes the receiver from `0x20025814`.
  It reads MAIN DIAL Auto TS (CI-V `1A 05 0053`; OFF, Low, High; default 2 = High)
  from `0x20868d1c+0xd3` at `0x20027170`, or uses `0xff` instead when the
  step-state byte `0x2020013b` is non-zero (`0x20027120`). It gives up if
  `0x2000cbe8(rx)` or `0x20106c60()` is non-zero; otherwise it passes the value to
  `0x20025bc4`, which accumulates clicks in `0x200255e8`.
- **Step index.** `0x20025ac0` chooses the row. If bit 0 of the VFO record byte
  `0x20869bcc` is set, the index is the settings byte `0x20868d1c+0xec+class+2`,
  class being `0x2001c508` of the mode byte `0x20869bc8` >> 4: a tuning step per
  mode class held in the settings block, whose SET item is **unknown**. Otherwise
  the index is 0 when bit 2 of `0x208686c4` is set and 1 when it is clear; what
  those two bits mean is **unknown**.
- **Divisor row and Auto TS.** Each step index has a 4-byte row in
  `0x2011702e`. Auto TS is used only as the column within it,
  `0x2011702e + 4·index + AutoTS + 1`, and only while the fast-turn flag
  `0x20200139` is non-zero; otherwise `0x20025ca8` forces column 0. So Auto TS is
  the dial's acceleration selector, not the step. The row entry indexes the Hz
  table `0x20117058` = 1, 2, 5, 10, 20, 50, 100, 200 Hz, and `0x2002598c` adds
  clicks × that step (`0x2002571c`) to the working VFO word `0x20869bc4`
  (`0x2001c5c8`). The new frequency is range-checked (`0x2001c784` →
  `0x2001c6f4`) before it is accepted, and `0x2007c6a8` increments the receiver's
  redraw counter.

In an emulator run, after 14.074 MHz had been set, count changes of +2, +2, +20
and −6 gave 14.074010, 14.074020, 14.074120 and 14.074090 MHz: 10 Hz a detent
(**confirmed (emulator)**). The trace took the else path, index 1, with the
fast-turn flag clear: row `0x2011702e+4` holds 02 03 04 05, and column 0 gives
entry 3, `0x20117058[3]` = 10 Hz per two counts, one detent, which matches the
screen. Auto TS played no part in that step. Corrected 25 Dec 2026: earlier versions said the
dial did not move the VFO in the emulator. That was the emulator's CI-V stand-in
sending "set frequency" again with every panel frame, which undid each step; the
firmware was not at fault.

**Resistor-ladder keys** (**confirmed (static)**, Main 1.45 and the display CPU's
firmware, version 1.45). Two analogue key lines, four keys each, reach the main
CPU as ADC readings that the display CPU publishes among its eight u16 values at
`CS2+0x68`…`+0x76` (which ADC channel fills which slot is in section 2).
`0x2004b0ec` on the main CPU decodes the ladder keys from the last two values,
`CS2+0x74` and `+0x76` (channels 4 and 6 in mux phase 1), counting a key as pressed
when the value shifted right by 2 lies in 79–229. The two lines are the mux IC501
(TC74HC4052) phase-1 outputs `EPAD1L` (channel 4) and `EPAD2L` (channel 6), which
leave the RF unit through beads EP4006/EP4007 to the **[EXT KEYPAD] jack J4002**
(service manual, sheet 10-4 PDF page 84 and sheet 10-18 PDF page 98). The jack
carries four switches on each line through a resistor ladder (1.5 kΩ/1.5 kΩ/2.2 kΩ/
4.7 kΩ — S1–S4 on one line, S5–S8 on the other; Section 3, PDF page 9), so the
jacks and the ladder are settled (**confirmed (manual)**). Which key each value
band is remains a property of the external keypad's own resistors and is still
**unknown**. With both lines at 0 from power-on in an emulator
run, `0x202014b9` bit 2 was set and `0x202006ee` bit 1 with it (through the
boot-time apply-mode path, section 4), and the badge stayed 1. With both at `0x3ff` the bits clear (**confirmed (emulator)**). The idle
screen is identical either way, with the red-outline receive badge: a stuck key sets its flags
but draws nothing at idle. Corrected 25 Dec 2026. An earlier reading had the badge red with the
lines at 0 and grey at `0x3ff`. The grey was a thermal inhibit (value 3), from an ADC model
that also put channel 4's `0x3ff` into the thermal slot `CS2+0x70`, and the difference was read
from the back buffer. The flag is a stuck-key indication, not keying: the
transmit request word `0x20200568` reads `0x4000` either way. It does block
transmit, though: `0x202006ee` bit 1 makes the output stage drop its transmit bits
(section 4), so a line held at 0 stops the radio keying (**confirmed (static)**,
**confirmed (emulator)**, for the line at `CS2+0x76`).

**Lamps** (**traced**, all 256 inputs). LCD Backlight (`0x20868d62`) → Front
config +4 = `26 + floor(229v/255)`, 0 when blanked; LED Bright → +5 =
`116 + floor(139v/255)`; then `0x202014b0` bit 4 sends the changed span. The
config block is Main → Front at `0x2086759c`; its +12 bit 1 is the blank flag
(**confirmed (static)**, an independent static analysis, 25 Dec 2026).

**Display** (**confirmed (static)**). Main builds a full presentation record
(`0x2005a92c`) only when `CS2+0xa20 == 0` and `0x202014b8` bit 6 is set, then
writes `CS2+0xa20 = 2`; the display CPU clears it (`SUB:0x20009bb0`). Publishing
is not drawing: the display CPU draws a published paint only on a frame Main
requests afterwards (`CS2+0x4c = 1`, `+0x4d = 1`, `+0x2002 |= 0x4000`; section 2),
and a paint with no request after it is never drawn (**confirmed (emulator)**;
corrected 25 Dec 2026: earlier versions said writing `+0xa20 = 2` was enough). The
display CPU can take a request without drawing a pending paint; the paint is then
drawn on a later one, so the first request after a paint does not prove it was
drawn (**confirmed (emulator)**, a second study, 25 Dec 2026). Fields:
`+0x9cc` meter transaction (own acknowledgement; published with `+0x9cc = 2`
after `+0x9d0 = 1`, the u32 needle position at `+0x9d8`, `+0x9fc = 0`, `+0xa00 = 1`
and a u16 copy of the position at `+0xb88`, **confirmed (emulator)**, below and
section 3); `+0xa28` page; `+0xa35` (7 × 31) and `+0xb0f` (7 × 11) soft-key
text; `+0xbe6/7` and `+0xcaa/b` VFO flags with characters from `+0xbe8`/`+0xcac`
(the frequency in Hz/10, right-aligned in seven characters, then a space), and in the
same two records, `0xc4` apart, the state byte `+0xbf0`/`+0xcb4` (b0 not focused, b1
the SUB record), the mode `+0xbf4`/`+0xcb8` (internal numbers: LSB 0, USB 1, CW 2, CW-R 3,
RTTY 4, RTTY-R 5, AM 8, FM `0x0a`, unlike word `22`'s codes in section 3), the filter
number `+0xc07`/`+0xccb` (FM 1, the other modes 2, as seen) and the TX badge
`+0xbda`/`+0xc9e` (above) (these record fields **confirmed (emulator)**, 25 Dec 2026);
`+0x1868/9`, `+0x187d` scope display controls; `+0x1882 + 0x34·rx` scope range
state. The display CPU renders RGB565 800 × 480 on VDC5 GR2 over CLUT8 layers;
external DVI is 800 × 480 or 800 × 600 (LCD at (0,60) unscaled).

**The soft-key text records** (**confirmed (emulator)**). The left column is the seven
`+0xa35 + 31·n` records (n = 0…6), each holding three 9-byte text lines at record offsets 0, 9 and
18; a line whose first byte is NUL is not drawn, and bytes 27–30 are **unknown**. The bottom row is
the seven `+0xb0f + 11·n` records, nine characters of text each, with bytes 9–10 **unknown**. The
highlight is the byte `+0xd06`: 0 is no highlight, otherwise the highlighted cell's index plus 13.
The font is proportional and each line is centred, so nine characters can be wider than the cell
(about eight fit); when shorter text later replaces a longer line, the overhang outside the cell is
not cleared. The Sub CPU redraws these only when Main offers the latch block again through the
`+0x8a`/`+0x8c` hand-off (the mailbox table above) — writing the text alone does not change the
screen.

**Open questions.** Front scan, debounce and baud; touch calibration program;
report registers 19–21 and the 41st key; every key's short/hold callback; LED bit map; full CS2 meter and page schemas;
DPD screens.

---

## 11. Getting started: replacement-firmware work on the IC-7610

**Everything here documents the stock radio; it is not a modification recipe.
Writing anything to a radio is the last step and needs the owner's sign-off and a
rehearsed recovery path.**

**What you replace.** Realistically the Main application: settings, CI-V, LAN,
SD, audio plumbing, RF word producers and the transmit sequencer. The display CPU,
Front controller, COMM and RF FPGA keep their images; a replacement Main must speak
CS2, SCI, SCIF1 (and SCIF0, the SUB receiver's reply channel) and RSPI3. All radio DSP stays in the Arria V.

**Toolchain.** Cortex-A9 (RZ/A1H, 10 MiB on-chip RAM, 8 MiB SDRAM per CPU), GCC,
any bare-metal or RTOS stack; Renesas R01UH0403EJ0700.

**Order of work** (**inferred**):

1. Boot with a validating loader that leaves the stock slot untouched.
2. GPIO lifecycle and BSC exactly as above; CS2 start-up with the stock display
   CPU; Front sign-on with the correct retained identity.
3. RF identity query, then receive words, queue and replies; scope rows.
4. SSIF audio, mute ramps, USB1 routing; EEPROM read with your own write journal.
5. CI-V on SCIF3/SCIF6, then LAN.
6. Transmit last, with an independent fail-closed dekey.

**The stock boot's safe state** (**confirmed (emulator)**, timed from reset). Stock
reaches a transmit-safe state in stages: `TRAS` released and `TXS` low about 84 ms
after reset; the PA low-pass, the APC and the drive all at 0 about 248 ms after
reset; and the first RF command word not sent until about 948 ms. So stock holds
the T/R lines unkeyed and the drive at zero well before it emits any RF word, and a
replacement should reach the same state — T/R released, drive and APC zero — before
it sends its first word (the emergency-stop discussion is in
[hardware-reference.md](hardware-reference.md#7-failure-behaviour-and-emergency-stop)).

**Things that bite.** The slot selector never falls back. The RF queue and several
SCIF/CS2 waits have no bound. RF words, latch masks, GPIO masks and CS2 output
channels mix receive and transmit. `CS2+0x48` blocks Main until the display CPU
answers. A paint (`CS2+0xa20 = 2`) is not drawn until a frame is requested
after it. A late Front report cannot repair the retained identity. Calibration is
per unit and lives in two EEPROM blocks plus tuner data that only the SD file
partly carries: preserve it, never default it. Opening USB serial with DTR or RTS
asserted can key the radio if USB keying is enabled. Every address is 1.45 only.

**Recovery.** The stock updater rewrites flash by comparison and can be run from
SD if the radio boots far enough; a bad bootstrap or selected slot needs external
access to IC4201. The Front controller has a factory programming header (J101,
see [front-panel.md](front-panel.md)). How COMM and the Arria react to a bad RF
image is **unknown**.

---

## Corrections and disagreements

Decisions recorded here, with the losing reading kept for reference:

- **POWER interrupt:** IRQ6 / GIC 38 on P1_6 (net PWRK, ball A17), not IRQ5.
- **SCIF3:** the REMOTE jack's CI-V UART owned by Main, not an internal "operate
  feed" from another CPU. Main has no internal CI-V link; the display CPU talks
  through CS2 and the panel through SCI.
- **RF version check:** `3.38` **or four spaces** passes; not "any mismatch
  errors".
- **Domain 3:** autokey (feedback `0xcc`, counter `0x40`) then one streaming LZSS,
  8,029,840 bytes; the raw-LZSS ~19.9 MB reading is wrong.
- **Fitted parts:** Main and display boot flashes are EN25QH64A, 8 MiB, not
  IS25LP128; each CPU's SDRAM is 8 MiB; the Front controller is R5F52103BDFM
  (exact, not inferred); the Arria V, ADCs and USB bridge are on the MAIN unit.
- **Boot-flash D0:** a text reading of SM 10-8 left the data-0 crossing open; the
  drawing places RZM_SFLD0 on P9_4, ball B6.
- **Front package offset:** `flash+0x3f0000` in domain 1, not slot-A + `0x3f0000`.
- **Scope levels:** legal 0–200; feeding 0–255 overruns the display CPU's lookups.
  `CS2+0xb9` is a receiver selector, not a two-row bitmask or "valid" flag.
- **`*` versus `FE`** in route tables are the same fallback sentinel.
- **Display CPU readiness:** `CS2+0x54` belongs to the display CPU, not "RF
  FPGA ready"; corrected 8 Dec 2026: it is the display CPU's status-packet
  handshake (0 free, 2 published), not a plain readiness byte (section 2).
- **Superheterodyne wording** in the Basic manual does not imply an analogue first
  mixer.
- **CI-V edition 4** fields newer than 1.45 (DPD, TX limits) are not assumed
  present in 1.45.
- **`TRVTS`/`EXRL1S` in transmit** (25 Dec 2026): they do not move when keyed
  with no transverter; the reading that both rise came from a run whose
  transverter sense read "connected" (section 2).
- **`EXRL2S` is not transverter-only** (26 Dec 2026): with the transverter off it
  rises on every key-down and falls about 8 ms after unkey, in all modes, so it is
  a keying line and not one of the transverter relays it had been grouped with
  (section 2).
- **The CW key** (25 Dec 2026): the break-in reason reads `KEYI_` (`CS2+0x5e`)
  through `0x20200162`/`163`, not export `0x20866d74+0x77` (section 4).
- **The drive law** (25 Dec 2026): it interpolates over the current power code,
  not over frequency or the request (section 4).
- **The output-stage drop** (25 Dec 2026): bits `0x16` go on `REFULK` low **or**
  `0x202006ee` bit 1, not on `REFULK` alone (section 4).
- **`SUB:0x20009ed0`** (25 Dec 2026): a copy site inside the input-record builder
  `SUB:0x20009de8`, not a builder of its own (section 2).

Reconciled since earlier versions of this page: the soft-key text records, once
given as `+0xa33`/`+0xb0d` on [firmware.md](firmware.md), are `+0xa35`/`+0xb0f`
there too (corrected 8 Dec 2026); and the settings driver addresses EEPROM device
`0x50` only, the `0x58` reading being not supported ([eeprom.md](eeprom.md)).

Unreconciled: REF IN (SET 0125), whose
descriptor default is code 1 while the operating manual gives the default as
OFF ([hardware-reference.md](hardware-reference.md#clocks)): the code-to-label
order for this item is not settled.

## Evidence

Every fact above carries its own mark and source in place; this table gathers them by section so
the provenance of each part can be seen at once. The sources are the Main 1.45 and display images
studied statically (code read, or a routine traced in isolation against synthetic memory), the
service manual and Icom's manuals. Nothing on this page is from a radio. Emulator results are
marked as such: the CS2 frame-request rows of section 2, and the receive-chain observations of
sections 2 and 3 (the main CPU alone, driven over CI-V).

| Claims | Source | Confidence |
|---|---|---|
| CS2 frame request in operate mode: `+0x4c`/`+0x4d`, `+0x4e` = 1 at operate entry, `+0x2002` bit 14, display-CPU GIC 497 handler `0x2000b504` (section 2) | the IC-7610 Emulator session, icom-emu `notes/ic7610-emulation.md` at `f75b252`, `:3396-3431` (Advance 67) | confirmed (emulator); the bit-14-to-GIC-497 wiring inferred |
| Bootstrap order, RAM loader, slot choice, start-up ordering (section 1) | Main 1.45 reset `0x1800008c`, loader `0x200045d0` | confirmed (static); takeover from running stock code inferred |
| Named reset and enable endpoints; the RF FPGA's configuration nets | SM sheet 10-8 and the `RFL_*`/`RBT_*` nets | confirmed (manual); passive-serial mode inferred |
| RF command words, RSPI3 range writes, the CS2 handshakes (section 2); SCIF0 set up by `0x2009f774` and the second boot site `0x2009f9d4`, cleared at shut-down by `0x2009fb54` | the RF and CS2 routines cited there | confirmed (static); RSPI3 bit rate, COMM decode and arbitration unknown; SCIF2's peer unknown |
| Command words for both receivers sent on SCIF1 by `0x2009e358`, the receiver chosen by P2_9/P2_11; SCIF0 sends nothing (section 2; corrects "SCIF1 receiver A, SCIF0 receiver B") | Main 1.45 sender `0x2009e358`; the IC-7610 Emulator session, icom-emu `machines/ic7610/notes/ic7610-tx.md` at `c6b0245`, §2 and §10 (`:99`, `:367-369`) | confirmed (static) for the sender and strobes; confirmed (emulator) that SCIF0 sent nothing; SCIF0's receive role answered by the next row |
| Replies read from SCIF1 for MAIN and SCIF0 for SUB by ISR `0x2009f3f8`; read sequence `0x2009db94` (P2_8/P2_10 select pulse, P2_4 clock, four `FF`, MTU2 ch4 TGI4C collect at +`0x200` and TGI4A timeout, restart `0x2009f554`); link block `0x20200660` (section 2) | Main 1.45 `0x2009f3f8`, `0x2009db94`, `0x2009f1d4`, `0x2009f708`, `0x2009f554`; an emulator run, 25 Dec 2026 | confirmed (static); confirmed (emulator) for the MTU2 arming, the link block and SCIF0's silence; RXI use unknown |
| The receiver select is a per-word pulse, not a level: the select pin pulses high with P2_4 low, P2_4 rises, the pin falls, the four SCIF1 bytes go out, then P2_4 clocks four more times after a write and three after a read; P2_9 MAIN write, P2_11 SUB write, P2_8/P2_10 reads. Corrects the held-level reading, which logged every word as receiver 0 (section 2) | an emulator run, 26 Dec 2026, stock Main 1.45 | confirmed (emulator) |
| Class-F `f0333338` passes `0x20044a38` and boot reaches operate with no FPGA dialog (section 2) | an emulator run, 25 Dec 2026 | confirmed (emulator) |
| Receive control: preamp, attenuator, filter masks, AGC, NB/NR, meters (section 3) | Basic manual 4-1/4-6, Advanced p. 87; the receive routines cited there | confirmed (manual) for the controls; confirmed (static) for the routines; relay polarity, NR recurrence unknown |
| Word shapes as sent (`10`, `13`, `15`, `22` with the mode twice, `00` b22, `01` b8/b11, `28`); RIT as a correction; PBT moving word `20`'s edges with no word of its own; AGC preset and SQL sending nothing (section 3) | the IC-7610 Emulator session, icom-emu `notes/ic7610-rx.md` at `102def4`, §2–4 (`:51-142`) | confirmed (emulator) |
| The PBT law `p = ((v·(2n+1)) >> 8) − n − b`, h = 50 Hz (200 in AM), n = W/(2h), b = (W−600)/(2h) in CW with W ≥ 600: the IC-9700's Twin-PBT law (section 3) | `0x20010e08`, `0x200413a0`; the IC-7610 Emulator session, icom-emu `notes/ic7610-rx.md` at `a825b46`, §3 (`:115-121`); [../ic9700/firmware.md](../ic9700/firmware.md), "Twin PBT" | confirmed (static) |
| S-meter raw discarded while `00` b22 is clear (section 3) | `0x2009f248` | confirmed (static) |
| S-meter reply class 1 type 0 → u16 at R′+`0x6f8` (`0x040`–`0x3ff` exact; type 1 ignored); class 9 sets R′+`0x6fa`, `15 07` then `01`, cleared by the next class 1 (section 2) | an emulator run with replies injected, 25 Dec 2026 | confirmed (emulator) |
| `15 02`: `0x20014d64` → `0x20068abc(0, rx)` → `0x2020037a[rx]` capped at 17,293; publisher `0x20066cbc` runs every pass but stores 0 unless `0x20200569` b6, R′+`0x6ff` = 0, `0x202014b9` b2 clear and table `0x20128908`; read `0000` in the emulator (section 3) | Main 1.45; an emulator run, 25 Dec 2026 | confirmed (static); confirmed (emulator); the scaled value unknown |
| The S-meter mapper is `0x20066b24`: receiver choice from `0x208686c4` b5/b6, `0x202014b5` b6/b7, R+`0x729`/`0x72a`/`0x7c9`/`0x7ca`, raw through `0x20066b0c`, then `0x20006524(x, X, Y, n)` with n = 3, Y = {0, 8191, 16383} at `0x20128752`, X = `0x20869a64 + 6·rx`; knots MAIN `+0x00`/`+0x02`/`+0x04`, SUB `+0x06`/`+0x08`/`+0x0a`, copied from EEPROM `0x3ec0` (via `0x202015f0`) by `0x200072d8`. Supersedes the same day's "mapper not at `0x20066b24`, address unknown" (section 3) | Main 1.45, 25 Dec 2026 | confirmed (static) |
| `15 02` = floor(255·v / 17,293): S0 `0000`, S9 `0120`, S9+60 `0241`, cap `0255`; at idle MAIN passes the publisher's gates and SUB, dual watch off, stores 0; the synthetic EEPROM record has no usable knots, so `15 02` reads `0000` (section 3) | an emulator run with test knots, 25 Dec 2026 | confirmed (emulator) at three points, inferred between; the conversion's PC not traced |
| Power-on clears bit 4 and sets bit 7 of `0x202014f0`; remote standby is lifecycle state 4; on, off, off-loop, standby and wake addresses (section 1) | an independent static analysis, 25 Dec 2026; agrees with the 8 Dec 2026 firmware study for every address | confirmed (static), two independent static readings for the addresses |
| Label table `0x20126299` and key map `0x2012f2cd` (first tied to `0x2004b338`; corrected 25 Dec 2026: that routine is the per-code dispatch stage and references neither); 40 key bits in registers 13–18; four keys placed; Front config +12 bit 1 = blank (section 10) | an independent static analysis, 25 Dec 2026 | confirmed (static); TRANSMIT at 13.7 agrees with the 8 Dec 2026 study |
| Panel receiver: count `0x202002f0`, dispatch on `FD` at count ≥ 2, copy of count − 2 bytes (at least one) to `0x208675ea + offset` within 40, `0x202014b0` bit 2; key chain pump `0x2004c86c` → scanner `0x2004c70c` → post `0x2004b54c` → dispatcher `0x2004b3a0` → `0x2004b338`; key codes `raw = (register − 13)·8 + bit`, `code = 0x2011b4eb[raw]` in `0x2004c70c` (table via `0x2004d284`), stored at `0x202002c6+7`/`+8`, codes `0x11` and `0x15` (decimal 17 and 21) gated by `0x200280a0`/`0x20027b2c` (section 10) | Main 1.45 `0x200554e0`, `0x200553fc`, `0x2004c70c`; an emulator run, 25 Dec 2026 | confirmed (static); confirmed (emulator) that dial, touch and key bytes land and raw 55 gives code 1; the key for each code and the input's consumer unknown |
| Key codes 1/2 ±50 Hz step, 9 QUICK MENU, 10 S/Po+scope pane toggle, 17 MULTI menu, 18 SPLIT, 19 DUAL-W, 22 filter FIL1→FIL2→FIL3 (DSP-side, no RF word), 24 RIT, 25 ∂TX, 26 and 27 in the RIT area (RIT-on only), 28 moves the MAIN/SUB focus (no freq change, not a VFO swap), 29 swaps the MAIN and SUB (freq/mode/BPF); the rest show nothing; touch through `0x202c34c4` (code `0xff`, zone id, handler at `+4`/`+8`; zone 37 `0x2004de50` at the mode button, zone 200 `0x2004d514`/`0x2004d4cc` at ATT) (section 10). Corrected 27 Dec 2026: 28 is focus not a VFO swap (29 is the swap), 18 is SPLIT not "MAIN/SUB", 22 does change the filter | an emulator run, 25 Dec 2026, extended 27 Dec 2026, each code tapped once | confirmed (emulator); key names inferred; which RIT-area functions 26 and 27 are, unknown |
| Code 8 (`0x08`, 14.7) is MENU: it opens the MENU screen, from which SET > SD Card > Firmware Update was reached (section 10); the earlier single-tap run had listed it among the codes that changed nothing | an emulator run, 25 Dec 2026, stock Main 1.45 | confirmed (emulator); why the earlier tap showed nothing superseded (next row) |
| A single 120 ms tap of code 8 opens MENU, the same press length as the run in which it showed nothing, so press length is not the cause; screen state (operate fully composed after a CI-V frequency set, against runs that had not finished operate) is the likely cause, timing less likely | an emulator run, 25 Dec 2026, stock Main 1.45 | confirmed (emulator) for the tap; the cause inferred |
| A published paint is drawn only on a later frame request (`CS2+0x4c`, `+0x4d`, `+0x2002` bit 14); a paint with none after it is never drawn (section 10; corrects "writing `+0xa20 = 2` is enough") | an emulator run, 25 Dec 2026, stock Main and display images 1.45 | confirmed (emulator) |
| Front SCI: Main's `F1` control frame requests the full 40-byte report; two dial counts a detent; TRANSMIT 13.7 by the emulator's key map (section 10) | an emulator study, 25 Dec 2026, stock Main 1.45 | confirmed (emulator); the physical key's bit inferred |
| SSIF0 TX (`DR_MOD`, the CPU's only transmit-audio stream): its two DMA buffer halves are `0x202c9600` and `0x202c9840` (DMAC channel 4) (section 7) | a static reading of Main 1.45; an emulator run, 26 Dec 2026, stock Main 1.45 | confirmed (static) for the addresses; the buffers carrying the stream confirmed (emulator) |
| SSIF0 RX (DMA channel 3): CHCFG re-armed with REN\|DEM every 750 µs half from the tick, the stream stopping one half after the re-arm stops; END masked by DEM, so a half ends as TC only; 144 words a half, 36 groups of four, word 0 MAIN AF, word 1 SUB AF, PCM16 in the top half (section 7) | a second emulator study, 25 Dec 2026, stock Main 1.45, and a static reading of the same | confirmed (emulator); confirmed (static); the radio's rate inferred |
| RF words reproduced: F = dial + 12,000 + shift, `10` high/low, `13` dial/100, `15` −shift, `22` codes USB 0 LSB 1 CW 2 RTTY 4 AM `0x0a` FM `0x0c` (unlike the CS2 VFO mode byte), `00` b22/b8; 14.074 MHz USB `100000d6`/`1080ef70`/`130225c4` (section 3) | a second emulator study, 25 Dec 2026, stock Main 1.45; agrees with the earlier run and the static formulas | confirmed (emulator) |
| Mode change (CI-V `06`) send order `00`, frequency, `15`, `20`, `21`, `22`, `00`; word `00` = `0x00400006` + b10 (not FM) / b8 (FM) / b11 (RTTY), `0x00000006` = receiver off; `21` FIL1 LSB `21096201` USB `21096001` CW `2103c201` RTTY `210dd201` FM `21000027`; `20` SSB `2002986c` AM `20027804`, else not sent; `22` MAIN `0x22000013\|c<<16\|c<<8`, SUB `0x22000003\|c<<8` (section 3) | an emulator run, 26 Dec 2026, stock Main 1.45 | confirmed (emulator); `00` b14/b13 (panel keys 6/7, NB/NR) and whether FIL2/FIL3 send any RF word in SSB/CW/AM/RTTY unknown |
| S-meter chain end to end: class-1 type-0 level reply (b27:26 type, b25:16 level; class 9 overload), knots LE16 ×3 at `0x20869a64` + 6·rx, Y = {0, 8191, 16383} capped at 17,293, `15 02` = 255·v/17,293 (section 3) | a second emulator study, 25 Dec 2026, stock Main 1.45 with knots in the record (values not given: per unit); agrees with the static reading | confirmed (emulator); confirmed (static) |
| CS2 meter record: `+0x9d0` = 1, u32 needle position `+0x9d8`, `+0x9fc` = 0, `+0xa00` = 1, u16 copy `+0xb88`, published with `+0x9cc` = 2; position `min(v·360/16384, 380)` matched stock's needle at five levels, within one count of the static 380/17,293 bar (sections 3, 10) | an emulator study, 25 Dec 2026, stock Main and display images 1.45 | confirmed (emulator); position = smoothed bar inferred |
| A frame request can pass a pending paint by; the paint is drawn on a later request (section 10; refines the row above) | an emulator study, 25 Dec 2026, stock Main and display images 1.45 | confirmed (emulator) |
| CS2 VFO records: characters `+0xbe8`/`+0xcac` (Hz/10, right-aligned in seven, then a space), state `+0xbf0`/`+0xcb4`, mode `+0xbf4`/`+0xcb8` (internal mode numbers, not word `22` codes), filter `+0xc07`/`+0xccb`, badge `+0xbda`/`+0xc9e` (section 10) | an emulator study, 25 Dec 2026, stock Main and display images 1.45 | confirmed (emulator); not seen on a radio |
| Main dial: registers 27–28 a big-endian u16, two counts per detent; `0x2002572c(0)` against the shadow `0x208675c2+0x1b` → sign `0x2020013c` b7, size (≤ 255) `0x20200138`; wrapper `0x20027178` every third operate-loop pass from `0x20046fd4` (also `0x200748d8`, `0x20074bf0`); `0x2002572c(1)` for the encoder words `0x2020149b`/`0x202014b1` (wrapper `0x20027364`); gates in `0x20026d00` (`0x2000cf0c(0)`/`(1)`, `0x202002ca` b7, `0x202cc900` b6, `0x202b97b0+14`, `0x2020057c`, `0x202868b3`, `0x20200558`) → `0x20026d84`; screen switch `0x20026f7c` on `0x208686c4+21` → `0x20027108` (Auto TS `0x20868d1c+0xd3`, or `0xff` while `0x2020013b` is non-zero) → `0x20025bc4`, row from the step index of `0x20025ac0` (`0x20868d1c+0xec+class+2` when `0x20869bcc` b0, else 0 or 1 by `0x208686c4` b2), column Auto TS + 1 only while `0x20200139` is set, else column 0 (`0x20025ca8`), in `0x2011702e` → `0x2002598c`, step `0x2002571c` from `0x20117058` (1–200 Hz) into `0x20869bc4` (`0x2001c5c8`), range check `0x2001c784` → `0x2001c6f4`, redraw `0x2007c6a8` (section 10) | Main 1.45; an emulator run, 25 Dec 2026 (+2, +2, +20, −6 counts → 14.074010, .074020, .074120, .074090 MHz, index 1, column 0, entry 3 = 10 Hz) | confirmed (static); the step confirmed (emulator); the gates' meanings, the per-mode-class step's SET item and the meaning of `0x208686c4` b2 unknown. Supersedes "the dial does not move the VFO", which was the emulator's CI-V stand-in undoing each step |
| Register 14: draw gate `0x200530f8` tests bit 0 only; the key scanner reads it by index; bit 7 read at a fixed offset only by the power-on held-key checks `0x200458c0` (with 17 b4), `0x2004590c` (13 b6), `0x20045a88` (13 b5) (section 10) | Main 1.45 | confirmed (static); a real front unit's value unknown (the emulator writes `0x01`; `0x81` at idle in one configuration) |
| Key scanner `0x2004c70c`: registers 13–20 in rotation, one a call, through `0x2004c6ec`; previous-copy compare with the all-zero idle-polarity table `0x2011b4e2`; lowest newly changed bit; `code = 0x2011b4eb[(reg − 13)·8 + bit]` (table in section 10); register 21 as a ninth slot through `0x202002d7` | Main 1.45 | confirmed (static) |
| Key codes 1–29 → events through the u16 table `0x2011b54c[code − 1]`; {event, handler} pairs at `0x2011b774`…`0x2011c25c`; `0x03` → event `0x07` → `0x2004cbf0` (toggles transmit, source 0); `0x07` → `0x2a` → `0x2004cd9c`; `0x08` → `0x26` → `0x200510b8` (section 10) | Main 1.45 | confirmed (static); the key for `0x07` unknown; MENU for `0x08` not proven |
| TRANSMIT at 13.7: pressed, sequencer state 3, flags `0xbe`, request = published = `0x8000`; held, stays keyed; released and pressed again, unkeys (state 0, flags `0x40`); 14.5 and 14.7 do not transmit. Supersedes "TRANSMIT at 13.7 is static only" and the reading of TRANSMIT as code `0x07`, an event code (section 10) | Main 1.45; an emulator run with the report bytes written directly, 25 Dec 2026 | confirmed (static); confirmed (emulator); why an earlier configuration saw nothing unknown |
| MAIN DIAL Auto TS at `0x20868d1c+0xd3` (CI-V `1A 05 0053`) is the column in the step's divisor row, used only while the fast-turn flag `0x20200139` is set: the dial acceleration, not the step; the step index comes from `0x20025ac0`. Supersedes "step index at `+0xd3`" and "Auto TS chooses the row" (section 10) | Main 1.45; settings descriptor 64; an emulator trace, 25 Dec 2026 (index 1, column 0) | confirmed (static); confirmed (emulator) for the traced path |
| Calibration record C = `0x20869a64`: EEPROM `0x3ec0` (`0x98` bytes) → `0x202015f0` → C by `0x200072d8`; S-meter knots C+0x00…0x0a; Po knot banks x C+0x0c…0x14 / C+0x16…0x1e, y C+0x20…0x24 / C+0x25…0x29, paired by the calibration-item descriptors around `0x20124d2c`…`0x20124fa0`; knot 0 has no adjust item and C+0x0c is copied over C+0x16 at every restore (sections 3 and 4) | Main 1.45 | confirmed (static) for the layout; that the banks are Po inferred |
| S-meter after the mapper: `0x20066cbc` stores min(v, 17,293) at `0x2020037a[rx]` (`0x20066d5c`…`0x20066d78`), which `15 02` reads (`0x20068abc` case 1); the bar (`0x20067e94`…`0x20067f3c`) picks `0x2020037a[i]`, max with `0x2020037e[i]` or `0x20067a64()`, caps, smooths into `0x20200382[i]` (`0x20067c3c`, k = `0x20128776[Meter Response]`) and scales 380/17,293 into `0x20200362[i]` (`0x20067f14`). Supersedes "`0x2020037a` is element 12 of `0x20200362`" (section 3) | Main 1.45 | confirmed (static) |
| `0x20200569` reads `0x40` idle with nothing injected once `KEYI_` (`CS2+0x5e`, active low), `TRVI` (`+0x60`) and the ladder lines (`+0x74`/`+0x76` = `0x3ff`) read as released (sections 3, 4) | an emulator run, 25 Dec 2026 | confirmed (emulator) |
| `0x2004b54c` drops codes 1, 2, 62 and 63 while `0x20868d1c+0x333` is set and does not post 50–61 (section 10) | Main 1.45 | confirmed (static); 50–61 as dial or encoder codes unknown |
| Ladder keys: `0x2004b0ec` decodes two lines × four keys from `CS2+0x74`/`+0x76`, pressed at value>>2 in 79–229; a line at 0 sets `0x202014b9` b2 → `0x202006ee` b1 and a red idle TX badge, `0x20200568` unchanged at `0x4000` (section 10) | Main 1.45; the display CPU's firmware, version 1.45; an emulator run with both lines at 0 and at `0x3ff`, 25 Dec 2026 | confirmed (static); the badge and flags confirmed (emulator) |
| `CS2+0x68…+0x76` are the display CPU's ADC results: scan `SUB:0x2005e728` into `0x20261de8[0..7]`, channels 0–3 every scan, 4 and 6 by mux phase; copied by the input-record builder `SUB:0x20009de8` at `SUB:0x20009ed0`, after the initialiser `SUB:0x20009da4` (section 2) | the display CPU's firmware, version 1.45 | confirmed (static) |
| Transmit meter sources and laws; CI-V meter kinds read 0 unless output-phase bit `0x10` is set (section 4) | the IC-7610 Emulator session, icom-emu `machines/ic7610/notes/ic7610-tx.md` at `c6b0245`, §6 (`:292-322`) | confirmed (static); the CS2 per-offset mapping not established by an independent static analysis, 25 Dec 2026; the `15 11`–`16` mapping and each law confirmed (emulator) against a synthetic calibration record; COMP's path not reached |
| `CS2+0x68`/`+0x6a`/`+0x6c` → `0x20867374+0x5c`/`+0x5e`/`+0x60` (forward, reflected, ALC), present only while keyed and independent of the power request (section 4) | an emulator run with the values injected, 25 Dec 2026 | confirmed (emulator); the values a radio gives depend on its calibration |
| DPD availability, power pinned to knot 4 with a separate digital gain, user tables at EEPROM `0x13fa` with valid bits at `0x1564`, factory fallback at `0x3480`, the adjust as a firmware TX sequence with SWR and timeout aborts (section 4) | the IC-7610 Emulator session, icom-emu `machines/ic7610/notes/ic7610-tx.md` at `c6b0245`, §4 (`:201-212`) | confirmed (static) |
| `16 66` TX inhibit (`0x20011514`, `0x202014b9` bit 5, unkeys at once); `16 67` refused in TX | the same, §4 (`:229`); an independent static analysis, 25 Dec 2026 | confirmed (static) by two independent static readings |
| What `16 67` writes: `0x208686d5` in one reading; open in the other, whose "DPD enable" is inferred | the same two sources | disputed; per-band storage unknown |
| Protection: the interlocks enforced; no firmware ALC loop, no SWR trip or foldback outside DPD, no Id trip; `REFULK` low drops output bits `0x16` (section 4) | the IC-7610 Emulator session, icom-emu `machines/ic7610/notes/ic7610-tx.md` at `c6b0245`, §2, §4 (`:84-89`, `:197-245`); an independent static analysis, 25 Dec 2026 (SWR) | confirmed (static); no software SWR trip or foldback by two independent static readings; the `REFULK` drop also seen in the emulator; hardware protection unknown |
| Transmit words: `00` per mode and its key/unkey order, `22`'s transmit mode, XIT as word `10` + offset and `15` = −offset, word `14` = the raw power request (section 4) | the IC-7610 Emulator session, icom-emu `machines/ic7610/notes/ic7610-tx.md` at `c6b0245`, §2–§5 (`:99-102`, `:135-139`, `:176-177`, `:249-262`); Main 1.45 export map | confirmed (emulator); b2/b1 meanings and the mode codes confirmed (static); bit 22's meaning and the keyer split unknown |
| Latch source byte `0x202014c1`; reason bits and their priority; `TRAS`/`FTRAS` asserting before the TX delay, each except on its own reason; the SEND re-sample (section 4) | the IC-7610 Emulator session, icom-emu `machines/ic7610/notes/ic7610-tx.md` at `c6b0245`, §1–§2 (`:30-110`); an independent static analysis, 25 Dec 2026 | confirmed (static); the SEND timing also confirmed (emulator); `0x8000`, `0x4000`, `0x2000`, `0x1000`, `0x0080`/`0x0040` by two independent static readings; `0x0008`'s gate by both, its setter unknown |
| A LAN session end clears the TX latch: `0x200fabac` runs every operate-loop pass (called at `0x20074918`) and clears the latch when the flag `0x20201504` is set; `0x200f98a8` sets the flag on logout or close, `0x200fd178` on a client timeout; corrects the earlier "LAN client timeout (`0x200fab38` → `0x200fabac`; units unknown)" (sections 4, 6) | a static reading of Main 1.45, 26 Dec 2026 | confirmed (static); the clear on session end traced in code but unproven in an emulator run |
| `0x0800` = `SENI` and `0x0400` = `FSENI` through `0x20091414` (bits 0 and 1, after the MTU2 re-sample flags); `0x0020` = USB SEND from `0x20866df4`, written by `0x200a42a0` from one of four display-CPU pins chosen by setting `0x20868d1c+0xf3`; VOX state `0x2009873c` and getter `0x20098808` (section 4) | `0x20091414`, `0x200a42a0`, `0x200aa804`, `0x20073d68`, `0x2009873c`, `0x20098808`; an emulator run with each input injected, 25 Dec 2026 | confirmed (static); keying from `SENI`, `FSENI` and `CS2+0x59` confirmed (emulator); jack polarity and the pins' RTS/DTR identity unknown |
| External tuner: `ESTA` driven (`0x206d7f0c` bit 6 → `CS2+0x80` → display P3_1, low while tuning), `EKEY` read (`CS2+0x66` → `0x20200578` bit 0); the display CPU's P0_4 (`CS2+0x65`) as a second tuner input (section 4) | `0x2009245c`, `0x20092a6c`, `0x200923a4`, `0x20092900`, `SUB:0x20009ec0`, `SUB:0x20009f28`; an emulator run with the inputs injected | confirmed (static); the two inputs' effects and an AH-type tune cycle (`ESTA` drop, `EKEY` carrier with reason `0x0010`, end code `0xf1`) confirmed (emulator); the P0_4 net unknown |
| Sequencer flag `0x20200569`: per-state table `0x2012efd6` applied at `0x20091b94`…`0x20091bc0`, keeping bits 1, 2 and 4, writing on change; bit 6 set only in state 0, so `15 02` pauses from the key request to the end of the release tail (sections 3, 4) | Main 1.45; an emulator run, 25 Dec 2026 (`0x40` idle, `0xbe` keyed, `0x40` after unkey) | confirmed (static); confirmed (emulator) |
| T/R sequence on the wire: key and unkey timings, `TRAS`/`FTRAS`, `RXS`, `TXS` and the RF command words in order; TX Delay 20/30 ms moving only the keyed word; CW with break-in off, semi and full (section 4) | an emulator run, stock Main 1.45, settings seeded from All Reset, nothing transmitted, 25 Dec 2026 | confirmed (emulator); times in emulated time at a P0φ of 32 MHz; the semi hold's source setting unknown |
| T/R order from the key edge, TX Delay OFF: `RXS` low and MAIN `00` to a transition form at about 0.1 ms, drive/latch bytes and the mod-source word `4a`, then `TXS` high with the `00` TX bit at about 3.3 ms (about 3.8 ms after a mode change) and `00` bit 4 at about 7 ms; on unkey `TXS` low and the words back to RX at about 5.1 ms (about 2.1 ms in CW) and `RXS` high with drive 0 at about 8.3–8.8 ms; agrees with the 25 Dec capture (section 4) | an emulator run, 26 Dec 2026, stock Main 1.45 | confirmed (emulator); times in emulated time at a P0φ of 32 MHz |
| Boot safe state, timed from reset: `TRAS` released and `TXS` low at about 84 ms; PA low-pass, APC and drive 0 at about 248 ms; the first RF command word at about 948 ms (sections 4, 11) | an emulator run, 26 Dec 2026, stock Main 1.45 | confirmed (emulator); times in emulated time at a P0φ of 32 MHz |
| MTU2 channels 0, 3 and 4 at P0φ/1 (TCR = 0); the `SEND` re-sample compare `0xc80` (section 4) | Main 1.45 | confirmed (static); the radio's P0φ unknown |
| Break-in reads `0x202014b5` bit 4 from `0x20200162`/`163`, formed by `0x20034058` from `KEYI_` (`CS2+0x5e`, display P3_6, active low) and `0x20866d74+0x75`/`+0x76`; not `+0x77` (section 4) | Main 1.45; an emulator run with the key driven, 25 Dec 2026 | confirmed (static); confirmed (emulator) |
| The key fold `0x20034058` (result `0x20200162` = `0x20200154+0x0e`): front report byte 19 bit 0 → key bit 7; byte 19 bit 1 → bit 6 (paddle) only while `0x20868d1c+0x332` is set; the MIC up/down keyer (SET `0232`) adds bits 19.6/19.7 when `0x20868d1c+0x333` is set; bit 5 the straight key `0x20866d74+0x75 | +0x76` (`+0x75` from `0x200a453c`); report shadow `0x208675ea`; dot vs dash unknown (section 4) | a static reading of Main 1.45, 26 Dec 2026 | confirmed (static); dot vs dash unknown |
| The keying sources are equivalent on the wire: CI-V `1C 00`, front PTT (`FSENI`), rear [SEND] (`SENI`) and USB SEND give the same RF words, pin order and timing; CI-V and USB SEND pull both `TRAS` and `FTRAS`, front PTT `TRAS` only, rear [SEND] `FTRAS` only (section 4) | an emulator run with each source driven, 26 Dec 2026, stock Main 1.45 | confirmed (emulator) |
| Time-out timer `0x20091cec`: a 100 ms counter with a limit table chosen by SET 0031 (settings byte `0x20868d1c+0xb3`), which indexes {off, 3, 5, 10, 20, 30 min} = {0, 180, 300, 600, 1200, 1800 s} through table `0x2012f020`; at the limit it clears the request latch only, so a held PTT, [SEND] or key is not cut (section 4) | a static reading of Main 1.45, 26 Dec 2026; an emulator run, 26 Dec 2026, stock Main 1.45 | confirmed (static); the counter armed and ran in the emulator but the limit was not reached, so the limit behaviour is static-only |
| Modulation input levels in live RAM: MIC gain `0x2020018e`, ACC MOD `0x20200191`, USB MOD `0x20200193`, LAN MOD the setting `S+0x38` (= `0x20868d54`) the FPGA applies in `4a` (section 7) | a static reading of Main 1.45, 26 Dec 2026 | confirmed (static); USB MOD inferred |
| Drive law `0x20035e60` over the power code `0x20200194` with knots at 0, C[0x23 + 5·bank], C[0x24 + 5·bank], flat above, trim `0x20868d1c+0x392` − 128 (in SSB only with COMP on and data off; never while a tuner or `0x20029454` is busy); power and drive slewing one step per pass with `CS2+0x9c` changing (section 4) | Main 1.45; an emulator run with a synthetic calibration record, 25 Dec 2026 | confirmed (static); confirmed (emulator) for the law, not for any value; the trim's menu name unknown |
| SWR gain g derived once into `0x20200376` at start-up (`0x20068a2c`) and after service adjustment, from C+0x3a/C+0x42; zero calibration gives SWR 0 and ALC at full scale (section 4) | Main 1.45; an emulator run, 25 Dec 2026 | confirmed (static); confirmed (emulator) |
| Output stage drops bits `0x16` on `REFULK` low or `0x202006ee` bit 1, set by a held ladder key at `CS2+0x76` through `0x2004b0ec` and `0x202014b9` bit 2 (sections 4, 10) | `0x200aa228`, `0x2004b0ec`; an emulator run, 25 Dec 2026 | confirmed (static); confirmed (emulator) |
| Thermal thresholds crossed by values injected at `CS2+0x70` (the values are not thresholds), inhibit unkeying, zeroing the power code and refusing a new key; no trip or fold-back at SWR 2.0 or infinity; the supply fold-back not moving the power code (section 4) | an emulator run, 25 Dec 2026 | confirmed (emulator); the fold-back's call condition unknown |
| Thermal: ROM table `0x20118e8e`, 14 rows (raw, fan, fan-hold byte, pad, flags: reduction b0–1, inhibit b2–3, 2 = keep); highest row with raw ≤ reading, the row below when falling onto a row; fan `X+0x52` 162 at 157 to 346 at ≥ 508, rows 0–1 give 0 or 162 with `0x2020019d+1`; run when `0x202cc773` reaches 10 or `0x20200569` b4 changes; counter block by `0x2008e378` every 200 passes (`0x2008eb44`), tick on every second MTU2 ch3 compare (ISR `0x20005c0c`, TGRA_3 += 8000); evaluator `0x20034a84` reaches the table through the literal at `0x200358a4`, rows 10/11/12/13 = 639/706/772/1023 with flags `0x02`/`0x09`/`0x05`/`0x05` (section 4) | Main 1.45 | confirmed (static) |
| Speech compressor = V+1 bit 5 (V = `0x208686c4`, EEPROM `0x1100`; `16 44` via `0x2004d83c`/`0x200152d4`); it picks the SSB TBW slot `0x20868d1c+0x390`/`+0x391` for `16 58` (`0x2004d860`, `0x20015490`); COMP meter test `0x2009c278` reads `0x206d5e78`, not the switch (section 4) | Main 1.45; an emulator run, 25 Dec 2026 | confirmed (static); confirmed (emulator) for `16 44` and `16 58`; why the COMP meter stays 0 unknown |
| Collector `0x200915a4` returns without writing `0x2020056c` while `0x20047fb8`, `0x20200578` b6/b7, `0x20092830` or `0x200292fc` is busy, else writes it at `0x200919ac`; the internal tuner writes `0x0200` (`0x2004a7a0`/`0x2004a7b0`), the external-tuner code `0x0010` (`0x20092604`, `0x20092674`, `0x20092758`, `0x200927b8`), `0x20092e38` `0x0004`; dispatcher `0x20091b14` reads the word (section 4) | Main 1.45; consistent with the emulator's tune runs, 25 Dec 2026 | confirmed (static); the `0x0004` owner inferred as `2A 01` (27 Dec 2026) |
| `0x2020056c` request and `0x2020056e` published set, the halves of one aligned u32: the collector compares with `0x2020056e` (`0x200915d8`) and writes `0x2020056c` on a change (`0x200919ac`), calling `0x20092ca4` on its 0 → non-zero edge; only `0x20091b14` copies the request to `0x2020056e` (`0x20091b3c`), first reason to `0x20200572` (`0x20091b38`), non-zero values to `0x20200570` (`0x20091b4c`); readers `0x20024994`, `0x20034ec4`, `0x2006ba28`, `0x2006c854`, `0x20073a28` read `0x2020056e`; `0x200919c8` clears `0x20200568`…`75` and sets `0x20200569` = `0x40` (section 4) | Main 1.45 | confirmed (static) |
| Word `00` per receiver by strobe (P2_9 MAIN, P2_11 SUB): b22 moves from MAIN to SUB on the first pass; MAIN gains b23 at `TXS` and b4 at the end of the TX delay; per-mode words for USB/LSB/AM, USB-D, FM, RTTY, CW. Supersedes the `00000002` capture and the "MAIN `00` in TX" column, from runs that stalled before `TXS` on wrong emulator inputs (section 4) | an emulator run with the port-2 strobes logged, 25 Dec 2026 | confirmed (emulator); what b22, b23 and b4 enable unknown |
| CW: Main times the elements and sends MAIN `00` b21 per element; paddle, straight key (SET `0231`), rear `KEYI_` and USB CW keying (SET `0096`) all reach it; with break-in OFF b21 still toggles (monitor only). RTTY FSK: mark/space is MAIN `00` b15, updated on each `RTKI` change (or USB DTR with SET `0097`), inverted by SET `0043` (section 4) | an emulator run, 26 Dec 2026, stock Main 1.45 | confirmed (emulator) |
| Mod source: SET `0091`/`0092`… (MOD Input) select MIC/ACC/USB/LAN; each picks different `00` low bits and `4a` forms, and USB also sets `CS2+0x7a` (section 4) | an emulator run with each source selected, 26 Dec 2026, stock Main 1.45 | confirmed (emulator) |
| CW, the RTTY FSK tones and the AM carrier are formed in the RF FPGA from the `00` keying bits and the source words, `DR_MOD` silent with no audio source (section 4) | the words and `DR_MOD` behaviour above; the FPGA side is in no CPU image | inferred |
| Emergency cap: V+1 bit 2 (EEPROM `0x1101`) caps the power request at 128 and stops the tuner storing presets; internal tuner state machine `0x2004a4b8`, holding transmit through `0x2020056c` = `0x0200`; its per-antenna linked preset lists at `0x20869414`; the external tuner's `0x0010` request bounded by two timeouts; source bits from `0x20034dc0`, none in CW, RTTY or PSK; word `49` VOX thresholds, word `40` TX bass/treble b15:8; data modes' own TBW pair; the `16 xx` handler block `0x20116504` in the order of the list at `0x20116aee` (sections 4, 8, 9) | Main 1.45 | confirmed (static); Emergency as the bit's name unknown; word `40` b23:16 as the compressor level unknown; the timeouts' lengths not read |
| Internal tuner: `1C 01 02` keys with reason `0x0200` at the tune power reference and unkeys once `SWRL` falls to `0x10` (section 4) | an emulator run, 25 Dec 2026 | confirmed (emulator); the end condition unknown |
| Scope in transmit: `0x202014b5` bit 7; `0x20073c10` writes 300 to the transmitting receiver's reference when scope during TX is on; `0x2007e60c` passes `0x20868d1c+0x17e`/`17f`/`18f` and the TX bit to the scope engine (section 5) | Main 1.45; an emulator run, 25 Dec 2026 | confirmed (static); confirmed (emulator); what the display draws unknown |
| With no transverter, `TRVTS` and `EXRL1S` stay put in transmit; an earlier "rise while keyed" came from `CS2+0x60` reading 0 (section 2) | an emulator run, 25 Dec 2026 | confirmed (emulator) |
| `EXRL2S` (`CS2+0x7e`) is a keying line, not a transverter relay: with the transverter off its source `0x20866d74+0x686` goes non-zero on every key-down, so it rises on each key-down and falls about 8 ms after unkey, in all modes; corrects the earlier grouping with the transverter relays (section 2) | an emulator run, 26 Dec 2026, stock Main 1.45 | confirmed (emulator); whether `EXRL1S` also moves on the key unknown |
| Antenna-selection gates in the `12` handler `0x2001099c` (section 3) | the handler's code; the IC-7610 Emulator session, icom-emu `notes/ic7610-rx.md` at `102def4`, §5 (`:213-227`) | confirmed (static) |
| The first gate is the transverter interlock (Transverter Function `+0xc1`, or the active-low sense at `CS2+0x60`); settings IDs 432, 418, 51, 49 and 50 and their defaults; ANT2 = `CS2+0x9a` b4 low, RX-ANT = `CS2+0x92` b0; `16 53 01` refused (section 3) | `0x2000bc48`, `0x200a4568`, `0x200a4c10`, descriptor table `0x2011e248`; the IC-7610 Emulator session, icom-emu `notes/ic7610-rx.md` at `a825b46`, §5 (`:235-279`) | confirmed (static) for the gates and defaults; confirmed (emulator) for the latch bits, with the interlock bypassed |
| Latch export order RSTB1–5, PSTB, MSTB (`0x200a68e4`); band-pass masks one-hot; pads one bit each (section 3) | the export's code; the IC-7610 Emulator session, icom-emu `notes/ic7610-rx.md` at `102def4`, §5 (`:144-211`) | confirmed (static); confirmed (emulator) |
| Dual watch on: words `00400006 10000000 10802ee0 13000000 44100064 45100064 00400406`, latch in two publications `0x11` (`RSTB1` b3, preamp b7 clear) then `0x08` (MAIN band-pass b1); off: `00400006 00000006 44180064 45180064`, publications `0x09` then `0x10` (section 3) | an emulator run, 26 Dec 2026, stock Main 1.45 | confirmed (emulator); a one-off combined `0x19` publication seen, not the normal path; whether a real display CPU accepts a combined publication unknown |
| Transmit request gate, key and unkey, power and drive, timeouts (section 4) | the transmit routines cited there; Basic 7-4, 11-1, 13-2 | confirmed (static); confirmed (manual) for ratings; modulation in the FPGA unknown; behaviour if Main dies unknown |
| RSPI3 scope control bytes 0–7; reference level and HOLD not sent (section 2) | the IC-7610 Emulator session, icom-emu `notes/ic7610-rx.md` at `102def4`, §7 (`:248-266`) | confirmed (emulator); byte 7's coding unknown |
| `1A 0B` ends in one CS1 mailbox word (`+0x0a`: `0xfe00` off, `0xfe40 \| rx<<7` on, sent on change); the main CPU never drives the FT601Q (section 5) | `0x20012fa8`, `0x2004a7e8`; the IC-7610 Emulator session, icom-emu `notes/ic7610-rx.md` at `102def4`, §8 (`:281-288`) | confirmed (static) |
| Scope HOLD: `27 17` sets `0x20200476[rx]` b6, copied to CS2 `0x08001880+0x34·rx` `+0x24` for the display CPU and stopping Main's row refresh; never on RSPI3; speed, VBW and RBW clear it (section 5) | `0x20013d2c`, `0x20058244`, `0x2000f888`, `0x20051168`, `0x2007e9a8`; the IC-7610 Emulator session, icom-emu `notes/ic7610-rx.md` at `a825b46`, §7 (`:313-322`) | confirmed (static); not on RSPI3 confirmed (emulator) |
| HOLD also copied to byte 2 of the row header `CS2+0x36b+8·rx` (`+0x36d`/`+0x375`) by `0x2007e5b4`; both copies change with `27 17` and reverse on release; SUB's settings record written only with the dual scope on (section 5) | `0x2007e5b4`, `0x200582dc`; an emulator run with `27 17` sent for each receiver, 25 Dec 2026 | confirmed (static); confirmed (emulator); the side effects on `+0x18a8`, `+0x1894`, `+0x18cc` unknown |
| Transverter sense: the display CPU stores its PPR3 bit 12 (P3_12, `TRVI`) to `CS2+0x60` (section 3) | `SUB:0x20009e7c` in `SUB:0x20009de8` | confirmed (static) |
| Word `28` = DIGI-SEL tracking frequency, not sent on TX; word `29`'s field sources; words `44`/`45` built from the USB and ACC level settings, routing and VBUS (section 3) | `0x2009d34c`, `0x2009d380`, `0x2009ef48`, `0x2009ede8`, `0x200a0e60`; the IC-7610 Emulator session, icom-emu `notes/ic7610-rx.md` at `a825b46`, §4 (`:135-139`) | confirmed (static); `28`'s kHz field, `29`'s b21 pulse and the SUB b19 of `44`/`45` also confirmed (emulator); the USB/ACC labels inferred; `29`'s meaning unknown |
| Words `45` = ACC output and `44` = USB output, b20 AF, b19 IF, level in the low byte; companions `01` b4 and b9; `29` b21 pulses only on band, antenna or transverter changes (section 3; upgrades the labels in the row above) | an emulator run, 25 Dec 2026 | confirmed (emulator); `29`'s meaning unknown, a front-end relay change inferred |
| Wire trace: 310 words over 102 CI-V steps equal the changes in the sent shadow `0x206d5e78` (selectors `00`–`61` and the `10`/`13` NCO words); one store at `0x2009ea14`; no receiver field in the words (section 2) | an emulator run with an RF-FPGA stand-in logging SCIF1, 25 Dec 2026 | confirmed (emulator) |
| Antenna selections all `FB` with the transverter sense idle and `+0xbe` = 2; transverter on sets `0x202014bf`/`c0`, `0x202014b5` b2, `CS2+0x92` b1, clears `+0x9a` b4, and off reverses them (section 3) | an emulator run, 25 Dec 2026, the transverter state injected | confirmed (emulator) |
| All Reset applies each descriptor's default (`0x20044e44` → `0x2005f984` → `0x2005f730`); boot runs it only on a `0x3e00` marker mismatch (`0x20045d64`, compare `0x20043268`) (section 8) | the IC-7610 Emulator session, icom-emu `notes/ic7610-rx.md` at `a825b46`, §5 (`:269-278`) | confirmed (static) |
| Block table `0x20117b7c`: four records of live RAM, shadow RAM and length<<16 \| EEPROM base, matching the four user spans; descriptor-seeded EEPROM keeps 417 settings and adds the UTC line (section 8) | Main 1.45; an emulator run, 25 Dec 2026 | confirmed (static); confirmed (emulator) |
| The 434 descriptors as 419 in the saved blocks (410 scalar-width; nine wider with pointer defaults into `0x2013ee00`…`0x201402cc`), 7 volatile scalars at `0x20203738`…`0x20203741` and 8 address-0 placeholders (section 8) | descriptor table `0x2011e248` and block table `0x20117b7c`, Main 1.45 | confirmed (static) |
| Band descriptors carry a receive mask (`+8`, both receivers) and a Main transmit mask (`+6`); at 50–54 MHz b14 `BA12AS` on receive, b15 `BA12TXS` keyed (section 3) | `0x200a5a24`, `0x200a2e80`, table `0x2012add8`; the IC-7610 Emulator session, icom-emu `notes/ic7610-rx.md` at `a825b46`, §5 (`:211-227`) | confirmed (static); the receive case also confirmed (emulator) |
| The CS1 word goes to IC5001's window, not to the display CPU, whose image never accesses `0x04000000`; which FPGA sets up the FT601Q is open (section 5) | a search of the display CPU's image (domain 2); the IC-7610 Emulator session, icom-emu `notes/ic7610-rx.md` at `a825b46`, §8 (`:342-352`) | confirmed (static); corrects the earlier "read by the display CPU" (inferred) |
| Scope ingest and CS2 scope fields; I/Q output (section 5) | the scope routines cited there; *I/Q Output Reference Guide* A7380-10EX | confirmed (static); confirmed (manual) for I/Q; parts of the arithmetic unknown |
| RS-BA1-family LAN server (section 6) | builders traced with synthetic sessions; Basic 8-7 | confirmed (static); confirmed (manual) for the settings |
| SSIF and DMA channel use, USB ports (section 7) | the audio routines cited there; SM 5-1, 10-11 | confirmed (static); rates inferred; some sources unknown |
| AF level set in the FPGA, not the stream: word `42` = `0x42500000 \| knob` per receiver; word `50` a level code (`0x80` silent) packing MAIN `L(main)<<16\|L(main)<<8` and SUB `L(sub)<<16\|L(main)<<8`, sent only when the code changes; AF pots at panel report bytes 34/35/36/37; `DR_PLY` is recorder playback only (section 7) | an emulator run, 26 Dec 2026, stock Main 1.45 | confirmed (emulator); the knob-to-code table is a per-build table, not reproduced |
| LAN AF gate byte `0x2020019b[rx]` (`[0]` MAIN, `[1]` SUB = `0x2020019c`), written by `0x20035740(rx)` from the operate loop at `0x20074980`: 0 unless session flag `0x202014c4` == 1 and `0x20866d74+0x6e6` == 0; else, with LAN Output Select `S+0x34` = 0 (AF) and LAN AF SQL `S+0x35` = 1, it copies the squelch byte `R'(rx)+0x705` (writer `0x200a0be8`, computed in `0x20035740` with no LAN input: open on `0x200354b8(rx)`, or `0x202014ba[rx]` != 0 with `D+85` != 1, or `D+85` = `D+97` = 1, `D` = `0x202cc828+100·rx`), otherwise `0x20035650(rx)`; MAIN read 1 (squelch open) and SUB 0 (`0x202014ba[1]` = 0) with the session byte forced; `0x20200500` is not read by the gate, which is a separate precondition from the SSIF engine (section 7; corrected 26 Dec 2026 from `0x2075c8d8+0x6e6` and the writer `0x200357d0`…`0x20035884`) | a static reading of Main 1.45, 26 Dec 2026; an emulator run with the session byte set, 26 Dec 2026, stock Main 1.45 | confirmed (static); the MAIN/SUB gate values confirmed (emulator) |
| Settings schema, EEPROM, SD and the update writers (section 8) | descriptors at `0x2011e248`; writers `0x2003e6a4`, `0x2003b4e0`, `0x2003bca8`, `0x2003c578`; Basic 6-1 | confirmed (static); interrupted-update recovery unknown |
| Main slot: inactive slot written, marker at `0x7f0000` switched last, old image kept; a power cut after 8 of 64 KiB blocks left the marker untouched and the old slot booted; stock 1.45 over a different main image restores a stock slot (section 8) | an emulator run, 26 Dec 2026, the stock 1.45 file | confirmed (emulator); the other targets' recovery unknown |
| A bad stored domain-1 MD5 is refused ("Illegal Data.", about 4 s after YES) with no flash block changed (section 8) | an emulator run, 26 Dec 2026, stock Main 1.45 | confirmed (emulator); a corrupted data byte unknown |
| Front IC101 reprogrammed only when its reported version, as `d.dd-ddd`, differs from `3.01-000` (`0x2003c170`, also `0x2003d280`); the front stage runs after Main's slot and marker: in the emulator it failed ("Failed to update FRONT CPU firmware") with Main already switched (sections 8, 10) | a static reading of Main 1.45, 26 Dec 2026; an emulator run, 26 Dec 2026, the stock 1.45 file | confirmed (static); confirmed (emulator) for the order |
| Update start: state byte `0x202004bc` (states `0x27`–`0x2d`, dispatcher `0x2008406c`), command 11 from state `0x2b` only when `0x202014f7` = 1, via `0x2003917c` to `[0x202001c8]+0x4c`; file task `0x20040ad0` runs `0x2003e6a4`; `0x202014f7` set at the end of `0x200465e8` (section 8) | a static reading of Main 1.45, 25 Dec 2026; an emulator run, 25 Dec 2026, for the byte at operate | confirmed (static); the byte reading 0 and the dead final YES confirmed (emulator); the "power-on" cause superseded (next row) |
| `0x200465e8` is reached from the operate loop (`0x20074a7c`, guarded by `0x202014fb` = 0 and `0x202002b1` = 0, → `0x20074630` at update state `0x2b` → `0x200470b0` → `0x200465e8`), not from power-on; it and `0x20045b70` (called from `0x20045fc8`) are separate; under emulation `0x202004bc` reads 0 after the final YES (section 8) | a static reading of Main 1.45, 25 Dec 2026; an emulator run, 25 Dec 2026 | confirmed (static); confirmed (emulator) for the state byte; "drops out" superseded (next rows): `0x2b` is never posted |
| Start chain: YES → `0x2008749c` (wrapper `0x2008751c`) → `0x2b` posted at `0x200874bc` only if the signed count `0x202004c8` (`0x202004bc` + `0x0c`) > 0, else `0x20087514` "not started" → operate loop `0x20074630` (stop case `0x18`) → `0x200470b0` → `0x200465e8` → `0x202014f7` = 1 at `0x2004678c` (cleared only by `0x200464a8`) → command 11 → `0x2003e6a4`; the only direct store to `0x202004c8` writes **−1** (`0xFFFFFFFF`: `mvn r0,#0` at `0x200879b8`, `str [r1,#12]` at `0x200879c0`, `r1` = `0x202004bc` via `0x20086d68`) — i.e. the `0x200879a0` reset-to-−1 below, not a write of 0 (corrected 27 Dec 2026) (section 8) | a static reading of Main 1.45, 25 Dec 2026; the −1 correction 27 Dec 2026 | confirmed (static) from `0x20074630` on; the YES → `0x2008749c` link and the count's role superseded for the SD path (rows below) |
| Under emulation the menu enumerates the card and lists the file; YES reaches `0x2008749c` with `0x202004c8` = 0, so `0x2b` is never posted and `0x202004bc`, `0x202004c8`, `0x202014f7` stay 0 (section 8) | an emulator run, 25 Dec 2026, stock Main 1.45 | confirmed (emulator) for a 0.15 s tap; the count as the cause superseded (next rows) |
| The final YES must be held: `0x2004b430` arms a 200-tick start (target `0x202c34c4`+1, elapsed `0x202cc72e`, counted by `0x2008ea4c`); the runner `0x2004b3d8`–`0x2004b3ec` fires `0x200529ec` at the target, a release cancels it; the callback sets `0x29` and `0x2008406c` steps to `0x2b`. `0x2008749c` is a second route (menu entry `0x2011d1f8`, set `0x20087538`, get `0x2008751c`) gated by `0x202004c8` (struct `+0x0c`, beside the SD file count `+0x10`), reset to −1 by `0x200879a0`, row saved at `0x202c8c28` (section 8) | a static reading of Main 1.45, 26 Dec 2026 | confirmed (static); the tick rate and the direct route's user unknown |
| Under emulation a 0.15 s YES never starts an update; 2.5 s and 5 s holds start it every time, about 1.7 s after the touch (host clock), `0x202004c8` staying 0; the earlier run was a 0.15 s tap (section 8) | an emulator run, 26 Dec 2026, stock Main 1.45 and the stock 1.45 file | confirmed (emulator) |
| LAN server start: socket-config builder `0x200f8030` reads Network Control `S+0x122` and the ports `S+0x124`/`+0x126`/`+0x128` (defaults 50001–50003), tail-calls `0x201117d8` to open and listen; binds INADDR_ANY; no flag or timer beyond Network Control; ports read about 25 s into boot; type 3 answered on the first delivered packet, type 4 within one 0.5 s poll; an early sender ignored, not blacklisted (section 6) | an emulator run, 25 Dec 2026, stock Main 1.45 | confirmed (emulator) |
| LAN listen is one-shot: sole caller `0x200f81bc` in `0x200f81b4`, from `0x20045628` / `0x20045f6c`; not gated on DHCP; never re-bound; receive chain as first read (superseded by the next row) (section 6) | a static reading of Main 1.45, 25 Dec 2026 | confirmed (static) for the one-shot bind; the early-packet drop inferred; the receive chain superseded |
| LAN receive path: ETHERI GIC 359 → ISR `0x200f4c00` (table `0x20711600`) → RX `0x200f4b5c` posts a frame count to interface `0x2073c3e8` +`0xb8`; task `0x200f5cb4`; link `0x200d90bc` → IP `0x200db050` → UDP `0x200e89b8`; `0x200f8860` inside server task `0x200f8808`; `0x200d8ba4` and its three callers are interface/DHCP set-up (section 6) | an emulator run with DHCP and a login, 26 Dec 2026, stock Main 1.45 | confirmed (emulator); the UDP lookup/deliver roles and the DHCP-path roles inferred; supersedes the receive chain in the row above |
| IP input `0x200db050` (class-B netmask, header/checksum `0x200dc944`/`0x200da624`, destination-class and 127/8 checks, `0x200db1cc` loads the loopback netif); fragments test `0x200db3e0` → reassembly `0x200db750`, state at `0x2073b92c` (+`0x258` list, +`0x4b3` count, +`0x4b2` max 5, +`0x4b6` 64-tick age; 28-byte entries alloc `0x200db810`/age `0x200db6d8`/free `0x200db740`); 218 IP frames, 217 to UDP, no reassembly; injected un-ARPed and MAC-changing sources accepted, table filled 5/5, nothing freed after 20 s (section 6; the destination-class reading refined in the next row) | an emulator run with login and injected frames, 26 Dec 2026, stock Main 1.45 | confirmed (emulator) |
| IP input checks refined: `0x200db174`–`0x200db1d4` are **source**-address checks (broadcast drop `0x200db19c`, 127/8 drop `0x200db1d4` unless on the loopback netif), while the destination-not-ours drop is separate at `0x200db440` against `[netif+0xac]`; a source `192.0.2.1` to the radio's own IP was delivered 10/10 (replied via the gateway, so no TEST-NET or martian source filter) and a datagram to `192.0.2.2` was dropped 10/10 at `0x200db440` (section 6; refines the destination-class reading in the row above) | a static reading of Main 1.45, 26 Dec 2026; an emulator run with injected frames, 26 Dec 2026, stock Main 1.45 | confirmed (static); confirmed (emulator) |
| `S+0x12a` set copies a 32-byte connection-type string (`ADSL/CATV`) to the bind configuration `+8`; not a bind gate (section 6) | a static reading of Main 1.45, 25 Dec 2026 | confirmed (static) |
| DHCP client `0x200efc08` (state `+0x112`, lease `[client+0x24]`): netif holds IP `+0xac`, mask `+0xb0`, broadcast `+0xb4`, all network byte order; ACK runs apply `0x200ef60c`, whose store `0x200ef698` is the sole writer of netif `+0xac` from the lease yiaddr and sets the mask from option 1; a full DISCOVER/OFFER/REQUEST/ACK with matching xid/chaddr and options 53/54/51 (ACK option 54 = OFFER's) is required, options 1/3 optional, unicast or broadcast replies both work, and an ACK with no OFFER or a NAK leaves the address unset; the radio then ARPs its own address and the server (section 6) | a static reading of Main 1.45, 26 Dec 2026; an emulator run changing one field per boot, 26 Dec 2026, stock Main 1.45 | confirmed (static) for the writer and options; confirmed (emulator) for the requirements; the classful mask fallback inferred |
| LAN CI-V task `0x200facd4` receives at `0x200fad6c` from stream object `0x2075a7bc` for every dequeued packet (idles included); handled only while `0x2075c8d8+0x40` == 1, `0x2020130c` b4 clear, ready `0x20202992` == 0, kind b0 set, length non-zero; payload tests (length > 16, byte 16 b0, LE16 length 17–18 capped at 256, counter 19–20 ignored, frame `FE FE`…`FD` from byte 21); echo built at `0x200faf60` before the address filter (`S+0xec` = `0x98`, or `00` when `S+0xed` != 0); hand-off to `0x20202993` with `0x20202992` = 1 at `0x200fafec`, pulled by `0x2000ec3c` at `0x2000ece8` from the operate loop at `0x20074968`; the reply does not wait on [REMOTE] CBSY (`0x20200070` stayed `0x82`, `P4_11` low) (section 6) | a static reading of Main 1.45, 26 Dec 2026; an emulator run with a login and CI-V, 26 Dec 2026, stock Main 1.45 | confirmed (static); the hand-off and the no-CBSY result confirmed (emulator) |
| LAN stream object `0x2075a7bc` header (`+4` client IP, `+8` radio port LE16, `+10` client port, `+12` client id, `+16` radio id, `+20` TX history ring, `+24` RX reorder ring of 128×16-byte slots, write index `+0x800`, read index `+0x802`); inbound match on source IP and header bytes 8–11/12–15 against `+12`/`+16`, no port or token compare (`0x200fb738`–`0x200fb920`); type 6 resets the reorder ring to its sequence; data-put `0x200fccd0` takes only a newer sequence, dropping duplicates, idles sharing the sequence space; operate main loop `0x20074868` runs when `0x20201500` >= 2 or `0x20201501` != 0 and `0x20200698` == 0 (section 6) | a static reading of Main 1.45, 26 Dec 2026; an emulator run, 26 Dec 2026, stock Main 1.45 | confirmed (static); the duplicate-drop and idle sequence confirmed (emulator) |
| Control dispatcher `0x200fa88c` selector map ((class<<8\|sel)−0x100: 0 login `0x200fa6a8`, 1 release `0x200fa3f4`, 2 capability `0x200fa15c`, 3 stream `0x200f9abc`, 4 disconnect `0x200f98b8`, 5 renew `0x200f935c`); the session byte `0x2075c8d8+0x40` is set to 1 by `0x200fa014` in the stream handler (which also stores the holder's name `+0x79` and IPv4 `+0x99`), cleared to 0 by the release/disconnect handlers, 1 or 2 meaning in use; the `0x90` connection-info notice built by `0x200f955c` carries the in-use flag and (admin users only) the holder's name and IPv4, sent after capability and broadcast after every grant/release/disconnect/expiry (section 6) | a static reading of Main 1.45, 26 Dec 2026; an emulator run with a login and streams, 26 Dec 2026, stock Main 1.45 | confirmed (static); the format and send order confirmed (emulator); the "administrator" meaning inferred |
| The two-session login table `0x20804ef4`, stride `0x48`, slots 0..1 (hard `cmp #2`): per slot in-use flag `+0x44`, token words id1 `+0x20`/id2 `+0x24`, last-renew timestamp `+0x2c` (set at login by `0x200fa5fc`, refreshed by renew `0x200f9460`); routines table-clear `0x200fa9f8`, token lookup `0x200f92f0`, allocator `0x200fa584`, expiry scan `0x200fab00`, broadcast-notice loop `0x200f96e4`; a different, wider structure from the single audio-busy byte `0x2075c8d8+0x40` (section 6) | a static reading of Main 1.45, 26 Dec 2026 | confirmed (static) |
| Release (selector 1, `0x200fa3f4` → `0x200fa3e8`) clears slot `+0x44` when both packet tokens match slot `+0x20`/`+0x24`; expiry frees through the same `0x200fa3e8`; disconnect (selector 4, `0x200f98b8`) does not touch `+0x44` but clears only the audio-busy byte `0x2075c8d8+0x40`, gated on byte == 1 and a peer-IPv4 match or an admin-name override via `0x200f94fc`; so a disconnect without a release leaves the slot occupied until expiry (sections 6, 7) | a static reading of Main 1.45, 26 Dec 2026 | confirmed (static) |
| LAN session expiry task `0x200faa68`, an RTOS thread at priority −1/BelowNormal ([../common/firmware/rtos-and-tasks.md](../common/firmware/rtos-and-tasks.md#ic-7610-145-42-threads-43-slots)); waits with no timeout on a kernel object (handle `0x20201364+0x0c`, creation `0x200faa20`, semaphore `0x2020135c` `cb_type` 2, waiter TCB `0x206d88bc`); the re-signal is the network-task loop give `0x200faa5c` inside `0x200f7b84`'s loop `0x200f7bd0`–`0x200f7bf8`, made every pass (confirmed emulator, 27 Dec 2026) and kicked by the 10-tick ISR path `0x20005cb0` → `0x200f776c` (confirmed static) — `0x200f7bd4` is that run-time loop give, not a boot-only call, and `0x200f7c20` is the shutdown give (this corrects the earlier "two boot-time signalers, wake path not located" reading); stock ages out an abandoned slot once its age passes the threshold, the periodic sweep freeing it ~2–3 % past that (confirmed emulator); scan gated by `[0x202cc770+5]` (< 10 skip, ≥ 10 reset-to-0 and run); per slot elapsed = tick `0x200fd178` (= software counter `0x20200548`, advanced in sweep `0x2008e378`) − slot `+0x2c`, compared unsigned to `0x15F90` = 90,000 at `0x200fac70`; re-broadcasts the `0x90` notice to slots still in use (section 6) | a static reading of Main 1.45, 26 Dec 2026, including the tick chain; an emulator run that observed the age-out and its ~2–3 % overshoot | confirmed (static) for the chain and the 90,000-tick threshold, confirmed (emulator) for the freeing; the chain gives ≈ 90.0 s at the firmware's hardcoded P0φ = 32 MHz (inferred from the firmware constant, EXTAL not independently pinned), emulator-measured seconds excluded as a clock artefact; the post-boot wake path is now the network-task loop give (above) |
| Slot allocator `0x200fa584` scans only for a free slot (`+0x44` == 0), no IP compare, so a repeat login from a bound IP neither reuses nor evicts; with both slots full the allocator's failure return is silently ignored by the login handler `0x200fa6a8`, which replies success with no slot behind it. The stream-object layer (`0x200fb738`–`0x200fb920`) is **one fixed object per port**, now traced (27 Dec 2026): a type 1/5/6 packet whose stored IP (`+4`), sender (`+0x0c`) or receiver (`+0x10`) does not match is dropped; a discovery (type 3, `0x200fb7a8`) from the same IP+id is a no-op, but one from a different IP or id unconditionally overwrites `+4`/`+0x0c`/`+0x10` and mints a fresh id via `0x200fd20c` (stored `0x200fb7dc`–`0x200fb7f0`), silently evicting the bound client with no collision check (section 6) | a static reading of Main 1.45, 26–27 Dec 2026 | confirmed (static); the stream-object reassociation now traced |
| Translation table at operate: SDRAM `0x0c2xxxxx` execute-never, the small page at `0x209f0000` executable (section 1) | an emulator run, 25 Dec 2026, stock Main 1.45 | confirmed (emulator) |
| E-DMAC software reset (`EDMR` = 3) clears `MAHR`/`MALR`, so the MAC is written after each controller reset (section 6) | an emulator run, 25 Dec 2026; the RZ/A1H hardware manual (R01UH0403EJ0700) | confirmed (emulator); agrees with the manual |
| File calls asynchronous: open `0x200af138`, read `0x200af1e8`, close `0x200af190` return a request id; poll `0x200ac214(id, 0)` bounded at 10 ticks; stock's waiter `0x200372bc` unbounded; a missing file gives `0xffffb9f3` (section 8) | a static reading of Main 1.45, 25 Dec 2026; an emulator run, 25 Dec 2026, for the missing-file result | confirmed (static); the result code confirmed (emulator) |
| CI-V ports and settings: [REMOTE] on SCIF3, USB on SCIF6 (section 9) | `0x20016cc4`, `0x20018594`, `0x20017d24` | confirmed (static) |
| Front SCI protocol and the display fields (section 10) | SCI parser traced over all offset and length pairs; ISRs `0x200554ac`, `0x2005560c` | confirmed (static); the encoder delta law inferred |
| Order of work for replacement firmware (section 11) | the sections above | inferred |
