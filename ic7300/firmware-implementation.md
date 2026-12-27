# IC-7300 firmware implementation reference

This is the control-contract reference for the original IC-7300 (not the
IC-7300MK2): what the firmware writes and reads to run the radio, at register,
bit, field, timing and ordering level, one contract per subsystem, detailed
enough to reason about a replacement firmware. Parts are in
[hardware-reference.md](hardware-reference.md); container, flash and releases in
[firmware.md](firmware.md); the 1.42 byte map and FM traces in
[firmware-audit.md](firmware-audit.md); the RF and audio chain in
[signal-chain.md](signal-chain.md); CI-V in [civ.md](civ.md) and
[civ-commands.md](civ-commands.md); EEPROM layouts in [eeprom.md](eeprom.md); the
panel in [front-panel.md](front-panel.md). This page links to those rather than
repeating them.

**Evidence marks.** Every non-obvious fact carries a mark: **confirmed** /
**inferred** / **unknown**, with a parenthetical source — **(manual)** from the
service manual or the operating manuals, **(static)** from study of the E1.43
firmware (its code read, or its execution traced in isolation on synthetic
inputs). **There is no IC-7300 on hand: nothing on this page has been measured on
a radio**, so there are no **(radio)** marks. A traced routine is not a measured
response, wire timing or proof that it runs at boot. A later per-field definition
or explicit correction wins over an earlier reading; where two readings disagree,
both are kept (see the last section).

**Provenance.** Facts here are about the radio. Sources are firmware addresses in
the global **E1.43** MAIN image, whose DSP-side components (DSP Program internal
3.11 / public 1.07, DSP Data 2.00 / 1.00, FPGA 3.16 / 1.13) are byte-identical to
1.42's; the IC-7300 Service Manual S-15218XZ-C1 (March 2016), cited by printed
sheet (SM 10-3) where the other IC-7300 pages cite the PDF page. To convert: sheets
10-1…10-12 are PDF 62–73, 9-1…9-3 PDF 59–61, 8-1/8-2 PDF 57/58, 4-1…4-6 PDF 16–21,
3-1…3-6 PDF 10–15 and 5-1…5-19 PDF 22–40; the Basic and Full operating manuals, by section; and Renesas
R01UH0403EJ0700. No firmware bytes, instruction listings, coefficient payloads,
per-unit calibration values, passwords or keys are reproduced; a source address
is a citation, not a value to copy out of the firmware.

**Transmit material.** This reference includes the transmit control contracts
(request sequence, modulation sources, power reference, gates and protection). It
documents how a type-accepted amateur transceiver's firmware controls its own
transmitter, for understanding and for licensed experimental firmware on hardware
you own. It is **not** a guide to transmitting outside the bands or limits the
radio is type-accepted for; nothing here is written to defeat band or region
restriction, and the transmit-band tables, region and mode exceptions and their
override paths are deliberately left out. Operate only within your licence.

**Addressing conventions.** Addresses and register offsets are hexadecimal unless
marked decimal; counts, times, Hz and SET item numbers are decimal. Bare
`0x2xxxxxxx` addresses are ARM addresses in the decoded E1.43 MAIN image, loaded
at `0x20005000` and ending at `0x20395b18`, valid for E1.43 only. Against the
1.42 addresses on older pages, E1.43 code moves by `+0x1c` (scope, DSP-link and
SSIF drivers), `+0x24` (front link, early boot) and `+0x20` (constant tables
above `0x20184f38`); RAM and peripheral addresses do not move. `NOR+o` is an
offset in boot flash IC391 (at `0x18000000`), `IC902+o` in the DSP's flash;
EEPROM offsets are direct bytes in the 16 KiB IC351; `DSP 0x118…` is a C6745
address. SET item `0071` is decimal, sent as two BCD bytes. DSP words are given
after the link's bit reversal. Shorthand: `S` = `0x203def00` (working block),
`E` = `0x203de4cc` (SET block), `K` = `0x203dee04` (calibration copy), `F` =
`0x2039077e` (TX/RX flag byte), `Q` = `S+0x30c+56·r` (VFO r record). Division
truncates. Times assume P0 = 32 MHz, P1 = 64 MHz. Nothing from the IC-9700's CS1
window, CPLD, Nios cores or sub-CPU applies.

---

## 1. Boot and hand-over

Family chain: [../common/firmware/boot-chain.md](../common/firmware/boot-chain.md).

**Straps and clock** (**confirmed (manual)**, SM 10-3). Serial boot mode 3
(MD_BOOT = `101`: R313, R312, R304); MD_CLK high selects the 48 MHz crystal X301:
PLL **384 MHz**; Iφ 384, Gφ 256, Bφ 128, P1φ 64, P0φ 32 MHz. Fitted strap levels
**unknown**.

**Bootstrap** (**confirmed (static)**). The ROM reads the flash with `03`, no
dummy, and enters `0x18000000` in SVC. Reset target `0x1800008c`: PL310 power
`0x3fffff80` = 1, FRQCR `0xfcfe0010` = `0x1035`, FRQCR2 = `0x0001`, STBCR3
`0xfcfe0408` = `0x0f`; clear SCTLR I/C/M/Z; SP `0x2080d000`; copy `0x650` bytes
from `0x18004000` to `0x20004000`; enter `0x200045d0`. The loader builds a
temporary section table at `0x20000000`, switches SPIBSC0 (`0x3fefa000`) to
quad reads with opcode `EB` (`0x20004168`, `0x200041bc`; PHYCNT `0xa508`,
PHYOFFSET1 `0xa5006363`), decompresses a slot to `0x20005000`, disables MMU and
caches and branches there. Do not reprogram SPIBSC0 while executing from flash.

**Slots** (**confirmed (static)**, every single-byte corruption traced). NOR
`0x000000` bootstrap (one copy), `0x010000` slot A, `0x400000` slot B,
`0x7f0000` 16-byte marker. `0x20004374` picks B only if all 16 bytes equal
`SX3765 V1.00-003` + NUL; decompressor `0x2000425c` (r0 destination, r1 slot+4,
r2 length word). **No CRC, version check or fallback**; corrupt-length behaviour
**unknown**. A replacement loader should validate and keep a bootable fallback
(**inferred**).

**MAIN start** (**confirmed (static)**). Vector → **`0x20005050`**: banked stacks
(UND `0x205dcf60`, ABT `0x205dce60`, FIQ/IRQ `0x205dcd60`, SYS `0x205dcc60`),
`0x200b8d48`, supply check `0x2002b89c` (PDV PPR1 bit 6, up to 700 ms), GIC
`0x200b9500`, C runtime `0x20005290`. `0x2002b2c0` reads the watchdog status and
picks an off or powered session (truth table **unknown**). Cold boot then runs
`cold_boot_mode_dispatch` (`0x2002b1c8`), which sets lifecycle byte `0x2039030f`
= 1 (0 deciding, 2 off-loop, 3 wake service), runs `cold_boot_hw_init` and loops
at `0x2002b1ec` until `0x20390311` is set, switching on the mode byte
`0x203902de` (**confirmed (static)**): 1 → the service loop (`0x20053154`), 4 →
`0x20053270` (a test loop, **inferred**), 5 → `0x20053418`, anything else (the
normal case) → the main loop (`0x20052e30`). The cold-boot key checks set that
mode byte, first match winning — MENU+FUNCTION with the CI-V receive pin P6_10
held low → 1 (this is ADJUST MODE, [open-questions.md](open-questions.md)),
MENU+EXIT → 5 — and at run time `0x2002a6b8` rewrites it from request byte
`0x20390310`, mapping 1/10 → 1, 2/3 → 0 and 6–9 → 4. Correction: `0x2002b1ec` is
not a function entry, it is the loop inside `0x2002b1c8`. All code and data live
in the 10 MiB on-chip RAM; there is no SDRAM.

**Power-on** (`0x2002afe4`, **confirmed (static)**):

1. `0x200293c8`; was-on bit 7 of `0x20390303`; front control block.
2. On GPIO image `0x200b44b0` (PWRS P6.14 high); 10 ms; PSR1 `0x00010001`
   releases FRES P1.0; 30 ms; front handshake (section 9); POWER lamp.
3. Workers, storage, RTC; wait for counter `0x2039076c` ≥ 50 (tick **unknown**).
4. PSR2 `0x00800000`: **DRESH P2.7 low** (595 outputs enabled); PSR2
   `0x00400040`: **DRESD P2.6 high** (DSP out of reset, IC902 WP off); 100 µs;
   DSP link `0x200b2bcc`, HSK1 P8.9 poll (bound 30) `0x200b4900`, identity
   `0x200b155c`, settings `0x200b26d0/0x200b280c/0x200b2948`.
5. Scope `0x200b6678`/`0x200b703c`, audio `0x20060618`, mode setup.

**Timers.** OSTM0 `0xfcfec000` (GIC 134): CMP 32000, tick 1.00003 ms. OSTM1 is the
elapsed counter (`0x20005d78` start, `0x20005d88` compare µs × 32, `0x20005dd8`
wait).

**GPIO images** (base `0xfcfe3000`: P `+0`, PSR `+0x100` = `mask<<16 | value`,
PPR `+0x200`, PM `+0x300` 1 = input, PMC `+0x400`; **confirmed (static)**):

| Port | Off P / PM / PMC | On P / PM / PMC / PIBC |
|---|---|---|
| 1 | `0010 ffee 0000` | `001c fff2 0070 ffc2` |
| 2 | `0000 ff80 0000` | `0080 f700 0000 f700` |
| 3 / 4 / 5 | `0000`, PM `00f0`/`ef00`/`0700` | PM `0070`/`ef00`/`0700` |
| 6 | `8000 3f7d 0600` | `520a 3d35 0600 2d35` |
| 7 | `0000 ff81 1800` | `0080 ff01 1800 ff00` |
| 8 | `0000 ffff 0000` | `0010 0bc4 0000 0bc4` |
| 9 | `0000 00ff 00fc` | `0000 00fc 00fc 0000` |

P6 is conditional: off `0x8000` only if PPR6.8 (USB VBUS sense) is low; on
`0xd20a` if UPWS (bit 15) was set. Alternate-function registers are inherited,
not zeroed.

**Rails** (**confirmed (manual)**, SM 10-2/10-11). PWRS P6.14 switches the 14 V
supply and 3R3V; UPWS P6.15 USB 3.3 V; SDPWS P6.6 SD; TXS P9.0 the T5V/T9V
transmit branches. Core and hold rails stay up. **The PA drain feed branches ahead
of the PWRS switch**, so PWRS low does not remove it.

**Shutdown and wake** (**confirmed (static)**). Quiescence `0x20029de8`, then
`0x20029ca4`: clear POWER lamp and backlight, stop storage `0x2005ddd0`, mask
IRQs, stop SSIF, SCIF0/1/7/5, front, RSPI2, OSTM0, wait 200 ms (not a flush
guarantee), off image `0x200b433c`, off loop `0x20029914`. Wake: POWER IRQ7
(`0x20029774` needs PWRK low 90 ms and PDV high), REMOTE IRQ3, USB IRQ4, VBUS
IRQ0, supply IRQ6. Standby `0x20029ad8` ends STBCR1 `0xfcfe0020` = `0x80`, WFI.
Deliberate reset `0x2002938c`: WRCSR `0x5a5f`, WTCNT `0x5afe`, WTCSR `0xa57f`
(overflow ≈ 1.024 ms), preceded by masking GIC 38 and clearing IRQRR
(`0xfcfef804`) bit 6, which is read-modify-written to keep other sources.
Standby writes WTCSR `0xa518`, WTCNT `0x5ab1`, WTCSR `0xa51e`, the counter
serving as the standby-exit settling timer (**inferred**). The POWER-key helper `0x20035cfc` acts on a 50-count hold
of unknown period.

**Hand-over** (**inferred**; no stock quiesce entry exists). A live takeover keeps
the configured DSP and FPGA, cancels RSPI2 with DMA 1/2 together, drains SCIF5,
audio DMA and display, cleans caches before changing ownership, never leaves an
EEPROM/SD/NOR transaction half done, and never re-runs the cold-boot sequence for
familiar GPIO values: DRESD and DRESH are shared with transmit.

**Open questions.** Corrupt-slot behaviour; the power decision table; the tick
behind 50-count waits; post-boot IRQ/DMA/MMU census (GIC handler table
`0x204201d0`, limit `0x203907dc`; all 16 DMA channels and descriptors; cache and
barrier order before buffer hand-over); reset-cause handling and any periodic
watchdog feed; flush guarantees; rail and wake timing. Register-family init values
are tabled in [hardware-reference.md](hardware-reference.md#peripheral-register-contracts-summary).

---

## 2. FPGA/DSP links and protocols

| Peer | MAIN port and sidebands | Format |
|---|---|---|
| IC901 C6745 IF DSP | SCIF5 `0xe8009800`; P8.0–P8.2 clock/data; P8.12 DCSX reply frame, P8.13 DCSR command frame; HSK0/HSK1/FRWT P8.8–P8.10; DRESD P2.6 | 32-bit words |
| IC1351 EP4CE55 FPGA | RSPI2 `0xe800d800`, P8.3–P8.6 | scope (section 5) |
| FPGA alternate reply | P8.11 FPDX, P8.14 FPSX | no caller found |
| DSP audio / RTTY bit | SSIF0/1; RTD P8.7 | section 6 |
| RL78 front / tuner | SCIF3 / SCIF7 | sections 9 / 4 |

No external-bus FPGA window, sub-CPU or identified softcore exists (**confirmed
(static)**; a softcore is not disproved).

**DSP and FPGA boot** (**confirmed (static)**, **(manual)** SM 10-5/10-7). The
C6745 boots itself from IC902 over its own SPI0. AIS loads seven sections
(134,152 bytes) to L2 and enters `DSP 0x118177a0` → main `0x118160b0` → init
`0x11813560` → foreground `0x11812668`. Core **368.64 MHz** (12.288 MHz × 30). The
DSP configures the FPGA (CFG/STAT/DONE on GP5[8]/[9]/[5] to
nCONFIG/nSTATUS/CONF_DONE) by streaming `IC902+0x100008`, which the FPGA takes
from the shared data and clock. IC902: Program `0x0`, CPU-writable store
`0x28000`–`0x50000` (role **unknown**; no release writes it, below), announcer
Data `0x50000`, FPGA `0x100000`.

**SCIF5 wire** (**confirmed (static)**, writer `0x200b245c`). Word
`W = op<<24 | payload`; the ARM writes the four bytes of RBIT32(W), low first, to
`0xe800980c`. SMR `0x80`, BRR 7: **2 Mbit/s** synchronous, 16 µs a word; the DSP
never sends unprompted. A read (`0x200b0cf0`) switches P8.0 to GPIO for three
clocks, pulses P8.12, restores the mux and clocks four bytes in (ISR
`0x200b296c`).

**Queueing** (**confirmed (static)**). Desired words `0x20414c88`, shadows
`0x20414ce8`; the diff `0x200b11dc` sends only changes, in the order `00 01 20/21
22 23 24 25 27 40 41 42 43 44 49 4a 4b 4c 4d 4e 4f 61 62`. The DSP dispatches
through 256 cells at `DSP 0x11818100`: **64 live slots** in 34 handler groups,
the rest no-ops. `43` has an ISR fast path; `20`/`21` and `25` are parked, newest
wins. Sending is not acknowledgement.

| Op | Payload | Op | Payload |
|---|---|---|---|
| `00` | operating bits (below) | `41` | byte 1 CW pitch `300+5b` Hz; bit 7 twin peak; bits 3:0 rise |
| `01` | mode flags; bit 7 clears on PTT | `42` | byte 0 AF 0–255; bytes 1–2 other levels |
| `10` | frequency halves (section 3) | `43` | beep: byte 2 × 10 Hz, byte 1 on |
| `20` / `21` | wide / narrow-FM filter | `48` | speech (section 6) |
| `22` | byte 1 mode; byte 0 SSB TX bandwidth | `49` `4a` `4b` | VOX gain, MIC gain, modulation level |
| `23` | byte 0 AGC index, byte 1 RF gain | `4c` / `4d` | NR level / byte 0 a setting (`0x203de739`, below) |
| `24` / `25` | NB / manual notch | `e0` | identity |
| `27` | receive levels; byte 1 = 0 mutes AF and REC | `a0`–`bf`, `e1`–`e3` | DSP-flash store and update |
| `40` | byte 0 RX bass/treble, byte 1 TX bass/treble, byte 2 COMP level (slot table below) | `44` `4e` `4f` / `61 62 6b 80 81` | beep & side-tone levels / CW pitch / RX HPF-LPF; `61` tone squelch, `62` a fixed boot word, `6b` total-gain service adjust, `80`/`81` **dead** (below) |

`00`: bit 23 transmitting, 22 receive enable, 21 CW element/sidetone, 16 CW RF
key, 15 RTTY space, 14 NB, 13 NR, 12 auto notch, 10 audio open (CPU squelch), 9
one-shot (**unknown**), 8 AGC on, 6 manual notch, 5 **unknown**, 2/1 source
admission.

**CPU sources of several opcodes** (the source read in code, **confirmed
(static)**; the names **inferred** except where noted). `27` byte 1 is cal
`0x8c` (P.AMP off) or `0x8d` (P.AMP on); byte 0 is cal `0x8e` + band group (0 HF,
1 6 m, 2 4 m) — the service manual's "Total Gain" PRE OFF/PRE1 (**inferred**;
the per-band byte-0 law is open). `43` byte 2 is the beep sequencer's current
tone step, so beep pitch. `44` byte 2 is Beep Level and byte 1 Side Tone Level,
both read from their menu records (default 128, range 0–255) — correction: the
Side Tone Level that an earlier reading put on `4d` is here on `44`. `4b` byte 1
(`0x203df208`) takes the byte at `0x203de1c9` only in transmit with bit 12 of
`0x203903f6` set, otherwise 0; the DSP never reads `4b`, and what it controls is
**unknown**. `4d` byte 0 is an
unnamed setting (`0x203de739`, default 128, 0–255), sent only under a flag set
and 0 otherwise. `4e` byte 0 = (`0x203def34` − 300)/5, the same value as `41`
byte 1 → CW pitch. `4f` carries the per-mode RX HPF (bits 9..5) and LPF (bits
4..0) from the SSB/AM/FM/CW/RTTY RX HPF/LPF records, selected through table
`0x2018b530`. VOX trip: the DSP reports it in **C0 byte 0 bit 5** (bit 4 is
anti-VOX), **not** in the reply-word `+7` bit 7 → `0x203df1ce` flag. That flag is
the **ADC overflow** status that CI-V `15 07` reads — raising it in the emulator
answers `15 07` = `01` and shows a red OVF on screen (**confirmed (emulator)**;
correction). The trip path is `0x203def54` → `0x2006c698` → `0x203904c8` bit 5 →
`0x20065580` (the TX request): VOX on keys (`1C 00 01`) and unkeys when the flag
drops, anti-VOX blocks, VOX off keys nothing (**confirmed (static + emulator)**).

**Slot-to-control map** (**confirmed (emulator)**, 1.42, except the rows and
fields marked **(static)**). The desired-words table `0x20414c88` holds **24
slots**, not 25: an earlier reading counted `0x21` (which shares slot 2 with
`0x20`, newest wins) and `0x10` (frequency, sent outside the table) as extra
slots. The table is built by `0x200b1540`, synced to the shadow by `0x200b11c0`
(slot 0 has a fast path at `0x200b1140`) and rebuilt from the settings by
`0x200b18c0`, whose tail is `b 0x200b11c0` at `0x200b2328`; the rebuild writes
slots 0–21 only, so `0x62` is set once at init and never rebuilt, and `0x6b` is
sent not by the rebuild but by the Total Gain adjust items (`0x200b14e0`, below).
HB-7300's 25-entry table at `0x20199fb0` (setter `0x20046bf0`) is a **separate ROM
table of level-setting records** — target, type, low and high limits, 28 bytes
each — **not** a DSP command table; the link words it ultimately drives are these
`0x20414c88` slots (**confirmed (static + emulator)**). The map
below was read by moving one control at a time — every mode, filter, level,
function, `1A 03`/`1A 04`/`1A 05` item, PTT and front-panel key, in USB, CW and
RTTY — and comparing the whole table and its link words before and after each
change. Byte 3 is the opcode; b2/b1/b0 are bytes 2…0.

| Slot | Op | Control(s) that move it | Encoding |
|---|---|---|---|
| 0 | `00` | `16 22` NB, `16 40` NR, `16 41` ANF, `16 48` notch, SQL state, RTTY, PTT | bit 14 NB, 13 NR, 12 auto notch, 6 manual notch, 11 set in RTTY/RTTY-R, 10 squelch open (cleared by SQL 192 with no signal); PTT sets bit 23 TX / clears bit 22 RX (SSB `…0110`, CW `…0116`, RTTY `…0916`) |
| 1 | `01` | `1A 05` 0057/0059/0062, tone 0002/0003, PTT, `16 45` in TX | RX `0x89`: bit 5 calibration marker (0057), 4 ACC/USB output = IF (0059), 6 beep/speech to ACC/USB (0062), 3 cleared once RX bass or treble is off-centre; TX `0x08`, bit 7 monitor-in-TX; bit 8 = IP+ (**static**, `0x200b1c30`; not toggled here) |
| 2 | `20` | mode, filter, `1A 03` width, `14 07`/`14 08` PBT, `16 56` shape, `1A 05` 0053 CW side, data mode | bits 17..9 = `(lo+8000)/25`, bits 8..0 = `hi/25` (Hz rel. carrier, **static** `0x200b1d14`); bit 23 filter shape SHARP; bit 22 lower sideband (LSB, CW normal, RTTY normal; cleared by CW-R, RTTY-R, 0053 = USB) |
| 2 | `21` | narrow filters (CW/RTTY FIL2–3, data D3), FM | replaces `0x20` in the slot. b0 = width/50; bits 23..10 = passband centre in 2.5 Hz units (CW 600 Hz, RTTY mark + shift/2, D3 1500 Hz); bit 9 sideband as `0x20`; FM FIL1/2/3 = `0x21000027`/`1d`/`17`. **Open:** b0's meaning in FM |
| 3 | `22` | mode/filter, `16 58` TX BW, `1A 05` 0014/0162, `1A 05` 0036 (RTTY) | b2 = b1 = DSP mode (LSB 01, USB 00, AM 0a, CW 02, CW-R 03, RTTY 04, RTTY-R 05, FM 0c/0b); b0 bits 1..0 TX low-cut index, 3..2 TX high-cut index, 5..4 rise time (0162) |
| 4 | `23` | `14 02` RF gain, `16 12` AGC, `1A 04` AGC time, `1A 05` 0025 RF/SQL, mode | b1 RF gain 0–255 (0025 forces `0xff`); b0 AGC time constant of the selected speed (`1A 04` value n → n−1); mode defaults SSB 7, CW/RTTY 3, AM 0x0b, FM 0 |
| 5 | `24` | `14 12` NB level, `1A 05` 0190 NB width, 0189 NB depth | b0 level, b1 width 0–255, b2 depth 0–9 |
| 6 | `25` | `16 48` manual notch on, `14 0d` notch position | 0 when off; on, b2 bits = notch width; bit 23 sign (flips on lower-sideband modes); low 10 bits ≈ 4·pos − 212 magnitude (units Hz, **inferred**) |
| 7 | `27` | no CI-V control (**static**, `0x200b1f20`) | b1 total-gain cal (`0x8c` preamp off, `0x8d` P.AMP on); b0 = cal `0x8e` + band group (HF/6 m/4 m); service "Total Gain" (**inferred**). Boot `0x27000000` from the uncalibrated emulator EEPROM |
| 8 | `40` | `1A 05` 0002/0003 RX bass/treble, 0012/0013 TX bass/treble, `16 44` COMP, `14 0e` COMP level | **b0 low/high nibble = RX bass/treble**, **b1 low/high nibble = TX bass/treble** (0..10, 5 = flat); b2 = COMP level 0..10 when COMP on, 0 off. The nibbles come from the current mode's own items (correction: the static read put RX in b1) |
| 9 | `41` | `14 09` CW pitch, `1A 05` 0036/0037 RTTY mark/shift, `16 4f` twin peak | b1 = `(pitch−300)/5`; b0 bits 3..2 RTTY mark index, 1..0 shift index, bit 7 twin-peak filter; b2 = `0x08` (**static**, control **open**). **Open:** b2 |
| 10 | `42` | `14 01` AF, `1A 05` 0022 beep limit, 0159 sidetone limit | b0 AF; b2 beep attenuation that follows AF while beep-level-limit on (`0x80` off); b1 the same for CW sidetone (0159) |
| 11 | `43` | every key beep (link only, too brief to catch in the table) | `0x43640000` then `0x43000000` per key press; b2 = current beep tone step (**static**, `0x2000a248`/`0x2000a0f0`); beep tone on/pitch (**inferred**) |
| 12 | `44` | `1A 05` 0021 beep level, 0158 sidetone level | b2 beep level, b1 sidetone level |
| 13 | `48` | SPEECH key | voice announcer. Idle `0x48800000`; while speaking bit 22 set, bits 21..8 phrase/word index, b0 `0x80` speech level (**static**, `r4+0x2dc`) |
| 14 | `49` | `14 16` VOX gain, `14 17` anti-VOX, `1A 05` 0192 VOX voice delay | b2 VOX threshold from VOX gain, b1 from anti-VOX; one inverse curve (0→`0xff`, 255→`0x06`); b0 = VOX voice delay 0..3 (`1A 05` 0192; correction: `0192` is VOX *voice* delay, not VOX delay) |
| 15 | `4a` | PTT, `14 0b` mic gain (TX) | RX `0x4a006400`; TX `0x4a6464xx` with b0 mic gain; b1/b2 = `0x64` (**static**, `r4+14/15`). **Open:** b1/b2 meaning |
| 16 | `4b` | no control found (**static**, `0x2001fe68`) | b1 = `0x203de1c9` only in TX with `0x203903f6` bit 12 set, else 0. The DSP never reads `4b` (**static**); function **open** |
| 17 | `4c` | `16 40` NR, `14 06` NR level | b0 NR level 0..15 while NR on (`raw/17` rounded), 0 off |
| 18 | `4d` | `16 45` monitor, in TX only | b0 = `0x80` monitor level (`0x203de739`, **static**) while transmitting with monitor on, else 0 |
| 19 | `4e` | no control found (**static**) | b0 = `(CW pitch−300)/5`, written only under a gate (bit 1 of `0x01` b0 plus r6 bit 7); not reached in any sweep |
| 20 | `4f` | `1A 05` 0001/0010/0011 RX HPF/LPF (per mode) | bits 4..0 LPF index (25 off sent as 0); bits 9..5 HPF index (**static**) |
| 21 | `61` | no control found (**static**) | **tone squelch** (**inferred**): b2 indexes a 52-tone table (CTCSS 67.0–254.1 Hz plus 1750 Hz); bits 8..0 the DCS code (Golay, poly `0xC75`), bit 9 the polarity. Read-modify-write in some mode-4 (FM) cases; b2 from `0x200b1790`. Not yet swept in FM |
| 22 | `62` | none — init only (**static**) | a constant bare opcode sent once at boot; the CPU only ever sends this one fixed value and the rebuild never writes it. What the DSP does with it is **open** |
| 23 | `6b` | adjust items 68–71 (**static**) | the Total Gain PRE OFF / PRE1 **service adjustment** sent from `0x200b14e0` while those adjust items key TX — **not** constant or init-only (corrects the earlier "as `0x62`" reading) |

Controls with no table effect in any mode tried (**confirmed (emulator)**): `14
0a` RF power, `14 0c` key speed, `14 0f` break-in delay, `14 15` monitor gain,
`16 02` preamp, `16 46` VOX, `16 47` break-in, `16 50` dial lock, RIT, ΔTX,
`1A 05` 0024 and `1A 05` 0191 VOX delay (the CPU applies VOX delay itself, as hang
time) — they take FPGA or CPU-keyer paths. Slots `0x27`, `0x4b`, `0x4e`, `0x61`
and the init-only `0x62` are driven by no normal control, while `0x6b` is driven
only by the Total Gain adjust items (68–71); their CPU sources are read in code
(**static**) and tabulated above and under "CPU sources of several opcodes".
`0x80` and `0x81` are **dead** — no release sends them and the DSP dispatch has no
live slot for them (**confirmed (static + emulator)**). Still **open** at field
level: `0x21` b0 in FM, `0x41` b2, and `0x4a` b1/b2.

**Replies** (**confirmed (static)**). The DSP sends one of seven slots by
priority: C0 on a changed word or stamp, then C3, C6 on a changed stamp, then C5
in an update session, C4 in its burst, else C1 (receive) or C2 (`00` bit 23).
C0 class 0: bit 8 speech busy, bits 5/4 VOX. C1 class 1/9: bits 25:16 receive
level, bit 31 FPGA status. C2 class 2: byte 2 COMP. C3 class 7
(written at `DSP 0x1180ddac`, CW/CW-R only) carries the **AUTO TUNE tone offset** —
signed Hz in bits 9..0, level flag bit 15 (**confirmed (static + emulator)**; in
the emulator AUTO TUNE sends `0x01` bit 1 and `0x4e` = `0x3c`, then gives up after
about 1 s, the model DSP never answering C3). C4 class 8 (`DSP 0x118185d0`) is the
`0x6b` gain-measurement **state** word, not a counter (the `0x6b` handler sets it
1 or 8, `DSP 0x11803b08` sets it 7 or 8; corrects the earlier "C4 counter"
reading). C5 class E: update state. C6 class F: identity. MAIN classifies through
`0x20414c48`.

**Identity.** Send `0xe0000000 | record<<1 | half` (0 Program, 1 FPGA, 2 Data);
discard two reads, accept class F within 18 more: three ASCII characters in bits
23:0, fourth digit in 27:24; half 0 internal, half 1 public. No answer gives "DSP
not working"; a mismatch the version message
([firmware.md](firmware.md#versions-three-numbering-schemes)).

**DSP-flash commands** (described only, never run). `e2` opens, `b0`–`bf` send
three bytes a word into 256-byte pages with class-E checks, `e3` closes;
`a0`–`af` store bytes and commit at index `ff` to `IC902+0x28000+page·256`; `e1`
erases `0x28000`–`0x50000`. Error handling **unknown**: not a ready flash writer.
No release from 1.11 to 1.43 ever sends these opcodes, and nothing reads the store
back over the link: the DSP reads its own flash at `0x28000` only for the two
version tags (**confirmed (static + emulator)**). Its original purpose is
**inferred** unknown; what a real board holds there is **open** (hardware).

The DSP-side handlers for this link (McASP1 setup `DSP 0x1181422c`, command ISR
`DSP 0x11811f60`/`0x11812098`, reply `DSP 0x11814ae8`) and the rest of the C6745
map are in [hardware-reference.md](hardware-reference.md#mmio-interrupts-and-dma).

**Open questions.** Across the DSP, FPGA, front and tuner links, 141 of 394
partitioned fields still have no meaning (the 192 no-op DSP decoder slots are
counted apart); unknown opcode fields (`0x62`, `0x4b`); HSK and FRWT; the alternate
reply; malformed, late, wrong-class and absent-peer handling; FPGA load failure;
IC1401 SRAM use. (The tuner's SCIF7 packing against the BU2092 bits is settled:
[hardware.md](hardware.md#the-internal-tuner).)

---

## 3. Receive chain control

Direct sampling: RX mute D1001 → ATT D1081–D1083 (0/20 dB) → band filters →
P.AMP1/P.AMP2/bypass → D1231 → AGC PIN D1251 (from IC971) → RF ADC (part not
printed) → FPGA to a **36 kHz real IF** → C6745 (**confirmed (manual)**, SM §3;
[signal-chain.md](signal-chain.md#receive)).

**Latch bus** (MDAT P2.0, MCK P2.1; wiring **confirmed (manual)**, sender
**confirmed (static)**):

| Strobe | Destination | Bits |
|---|---|---|
| MSTB1 P2.2 | RF IC1301–IC1303 | 24 |
| MSTB2 P2.3 | MAIN IC141: AFONS SPS UMODS USQLS ASQLS HTRAS | 8 |
| DSTB P2.4 | MAIN IC121 12-output DAC | 12 per channel |
| PSTB P2.5 | PA IC751 low-pass relays | 8 |
| DRESH P2.7 | 595 output enable; high disables, never clears | — |

`0x200b5cf8` sends dirty bit 0 (RF), 1 (MAIN), 2 (PA), then 16–27 (DAC channels
0–11); `0x200b5c7c` emits per bit data/clock-low then clock-high, MSB first, plus
three closing words (`2N + 3` PSR words); `0x200b5ddc` runs **DMAC 0** to PSR2
`0xfcfe3108`. Images: desired `0x20390700`, sent `0x20390708`, dirty
`0x203906f8`. These latches carry receive and transmit functions.

MSTB1: bits 0–10/11/13 RX segments B0S–B10S, B11S (50 MHz), B12S (70 MHz); 12/14
TX-only segments; 16/17 NASBS/AMS (also APC/ALC controls); 18/19/20 P.AMP2,
P.AMP1, bypass; 21/22 ATT on, ATT bypass; 15/23 unassigned.

**Preamp/ATT** (`0x200b63d4`, all cases traced). `Q+0x1b` 0/1/2 → bit 20/19/18;
`Q+0x1c` 0/1/2 → bit 22/21/none; bypass/bypass = `0x500000`. Ready bit
`0x2039077e` bit 6 clear forces preamp 0, ATT 2 (not ordinary attenuation). The per-band
choice is one byte at `0x203de22e + index` (bits 0–1 preamp 0/1/2, bit 2 ATT), copied at
`0x2039d906 + index`; the values are per-unit settings, not a fixed rule (**confirmed
(emulator)**, 1.42).

**Band profiles.** 35 × 24-byte records at `0x2019ba08` (`+0` lower inclusive
Hz, `+4` PA filter, `+c` RX mask); the classifier takes the last boundary ≤ F.
Segments follow the drawn filters, but switch points are the firmware's (54,000,001
Hz, not 54.01 MHz; PA filters change at 7,300,001, 14,350,001, 21,450,001 Hz — the
`+1` keeps 7.3, 14.35 and 21.45 MHz exactly in the lower filter). The ACC band
voltage `BANV` (DAC `Ao8`) is the low byte of the fifth word of each record, so it
is a fixed firmware table, not a per-unit value: `192, 157, 131, 0, 105, 82, 57, 48`
from `30 kHz, 2, 4, 8, 11, 15, 22, 30 MHz` (**read**, matched to the emulator,
27 Dec 2026). A separate per-band settings index (0–12) selects the stored preamp/ATT.

**Ordering** (`0x200b5140`, call order only): `0x200b5a7c` frequency/filter/PA;
`0x200b18dc` DSP words; `0x200b63d4` preamp/ATT; `0x200b3644` MAIN byte;
`0x200b601c` compare and request muting (counter `(100 − 2·arg) & 255`, arg 5 RF,
15 PA; PA staged by `0x200b61dc`); `0x200b78cc` scope. Counters, not ms; settling
**unknown**. Mute, apply analogue then DSP, wait, unmute (**inferred**). Each latch is
written only when its value changes, so a band-pass-only move writes `MSTB1` alone and
a low-pass-only move only the `PSTB` pair, and crossing a settings-index edge whose
selection is unchanged writes nothing (**confirmed (emulator)**, 1.42).

**Frequency words** (`0x200b56cc`, **confirmed (static)**):

```
high = 0x10000000 | ((F_link >> 16) & 0x7ff)     # sent first; may be omitted if unchanged
low  = 0x10800000 | (F_link & 0xffff)
F_link = u32(0x20390710) + i16(0x20390746 + 4r) + 36000     # + CW pitch u16(0x2039073c), or +2125 Hz RTTY mark, else 0
```

A 27-bit integer Hz latch (14.100 MHz USB → 14.136 MHz), not an NCO increment;
the FPGA's use is **unknown**.

**Modes** (VFO byte → `22` byte 1, reverse predicate): LSB 0→1 (rev), USB 1→0, CW
2→2 (rev), CW-R 3→3, RTTY 4→4 (rev), RTTY-R 5→5, AM 6→10, FM 7→12 (11 with
variant). ARM, DSP and CI-V numbers differ.

**Record Q:** `+0x10` NR level, `+0x11–13` NB level/width/depth, `+0x14` notch,
`+0x15` AGC (0 OFF, else index + 1), `+0x16/17` NB/NR on, `+0x18` notch
off/AN/MN, `+0x19` notch width, `+0x1b/1c` preamp/ATT, `+0x24/26` edges,
`+0x2a` 2 × centre, `+0x2e` SHARP/SOFT.

**Filters** (`0x200b1d30`, **confirmed (static)**):

```
word20 = 0x20000000 | soft<<23 | rev<<22 | l<<9 | h
         l = ((max(lo,-8000)+8000)/25) & 511,  h = (min(hi,8000)/25) & 511
word21 = 0x21000000 | c<<11 | soft<<10 | rev<<9 | k     # ≤ 500 Hz: k = width/50, c = (2·centre/5) & 8191
FM: width index (width-500)/500 + 10 → 39/29/23 for 15/10/7 kHz
```

The width index per filter lives in the working settings at `0x203de1e0` (copy at
`0x2039d8b8`, `0x4e` below the per-band preamp/ATT bytes), 3 bytes each in the order
SSB, SSB-data, CW, RTTY, AM; LSB and USB share the SSB set, and FM rejects `1A 03` with
`FA`. Defaults `34,28,22 / 34,16,9 / 16,9,4 / 28,9,4 / 44,29,14`; the CI-V `1A 03` ranges
are SSB and CW 0–40 (50 Hz steps to 500 Hz, then 100 Hz to 3600), RTTY 0–31, AM 0–49
(200 Hz to 10 kHz). Selecting a filter re-sends the DSP word for its stored width
(**confirmed (emulator)**, 1.42).

AGC is stored the same way: the FAST/MID/SLOW time constants are 3 bytes each at
`0x203de21a` in the order SSB, CW, RTTY, AM (defaults SSB `3/8/13`, CW `1/4/6`, RTTY
`1/4/6`, AM `8/10/12`), and the one in use (0 FAST, 1 MID, 2 SLOW) is one byte each at
`0x203de229`, defaulting to MID; LSB and USB share the SSB entries. CI-V `1A 04` sets the
time constant of the one in use (0–13) and `16 12` selects which one; the value reaches
the DSP on `0x23` byte 0 (**confirmed (emulator)**, 1.42).

The PBT-to-edge producer is `0x20027b2c` (**confirmed (static)**), on struct
`0x203deec8`. With centre C, width W, step S (50 Hz, or 200 Hz for mode index 4)
and edge offsets `a, b = (inner/outer + off)·S`, it sets `lo = max(C+a, C+b) −
W/2` and `hi = min(C+a, C+b) + W/2`. DSP word `20` is packed at `0x200b1d14`:
bits 17..9 = `(lo+8000)/25`, bits 8..0 = `hi/25`, both clamped to ±8000; narrow
filters and FM use word `21` instead. Correction: `0x2002986c` is a DSP **word
value**, the USB FIL2 default (300–2700 Hz), not a code address.

**AGC, RF/SQL.** `23` byte 1 RF gain, byte 0 AGC index (labels 0.1 … 8 s for
0–14); OFF is `00` bit 8 clear. Knob v (`0x2001fe88`): RF = `(max(v,1)−1)·255/101`
below 102 else 255; SQL = `(min(v,254)−102)·255/152` from 102 else 0; SET 0025
picks Auto/SQL/RF+SQL.

**Notch, NB, NR.** NB `00` b14 + `24`; NR `00` b13 + `4c`; auto notch b12; manual
b6 + `25` (`0x200b17d0`, 5 Hz units): `p = max(pos,1)`, base 300 (SSB/RTTY),
pitch/5 (CW), 4 (AM); `n = base ± (AM ? 8 : 4)·(p−128)`; `25 = sign<<23 |
(2−width)<<16 | |n|`. No CW APF. IP+ is bit 3 of `0x203902f9` (in the same byte
bits 1..0 are P.AMP and bit 2 ATT, per band). Its CPU path is `0x203902f9` bit 3
→ `0x203def41` → `0x200b1c30`, which sets bit 8 of DSP word `01` (**confirmed
(static)**); no GPIO, FPGA or ADC write was found, so how IP+ reaches the
hardware beyond that bit stays **unknown**.

**NB and NR settings** (**confirmed (static)**, all 256 levels and invalid inputs
run; menu meaning **confirmed (manual)** Full 4-8/4-9):

| Control | Storage / default | Range and behaviour |
|---|---|---|
| NB depth, SET 0189 | `0x203de740` u8 / 7 | raw 0–9, menu 1–10 |
| NB width, SET 0190 | `0x203de741` u8 / 128 | raw 0–255 (the manual's default is 50) |
| NB level, `14 12` | `0x203de73f` u8 / 128 | 0–255 kept as sent |
| NR level, `14 06` | `0x203de742` u8 / 4 | stores `floor(level/16)`; reads back `8 + 16·stored` (0 → 8, 255 → 248) |
| NB / NR on, `16 22` / `16 40` | `0x203de176` / `0x203de177` | 0/1, via `0x2002ffa8` / `0x2002ff8c` |

SET 0189/0190 are bank-1 dynamic selectors 13/14, not descriptor indices: setter
`0x2000d3f0` → `0x20046c14`, dispatch `0x20045f88`. Their callbacks (`0x20045eec`)
return at once; the dispatcher sets dirty bit 6 of `0x203902d7` and the next
working-state build refreshes the DSP. NR's apply `0x2006c8a0` skips an unchanged
bin. A loaded operating context may replace the on/off flags, so there is no single
power-on default. NR readback is a bin centre, not the value written.

**RX audio HPF/LPF and tone** (**confirmed (static)**, every group and endpoint
run; units **confirmed (manual)** Full 12-3). SET 0001/0004/0007/0010/0011 are the
SSB/AM/FM/CW/RTTY HPF/LPF pairs: setter `0x2000d9d4` takes two BCD bytes, HPF
0–20 and LPF 5–25 in 100 Hz steps, **HPF 0 and LPF 25 meaning "through"**, and
requires HPF < LPF before storing either (five HPFs at `E+0`, five LPFs at
`E+5`; all default 0/25). Bass/treble SET 0002/0003 (SSB), 0005/0006 (AM),
0008/0009 (FM) are 0–10, default 5, shown as raw − 5. **The two are coupled**:
for SSB/AM/FM a non-through filter pair resets bass and treble to 5 (`0x2005f26c`
→ `0x2005f204`), and a non-flat tone resets the pair to 0/25 (`0x2005f238`), so
one write can change three other fields. Applies go through `0x2003ec4c`, which
sets dirty bit 6. A rejected request leaves both values unchanged. DSP
coefficients and response are **unknown**.

**Squelch** (`0x20044270`). Threshold 0 below q = 85, else `(q−85)·16383/170`;
q < 42 opens; from 85 the meter must exceed the threshold (+364 when closed); FM
also needs a per-filter noise limit (`0x2004416c`); three suppressors force
closed. Result → `00` bit 10; FM's FMT lane stays live.

**S-meter** (all counts traced). C1 bits 25:16 → `0x203df100+0xcc`; one triplet
s0/s9/s60 at K+0/2/4: below s0 → 0; below s9 → `8191·(m−s0)/(s9−s0)`; else
`8191 + 8192·(m−s9)/(s60−s9)`; the y-knots `0, 0x1fff, 0x3fff` are a fixed table at
`0x20199b42` and the else branch is not clamped at `0x3fff`. The caller `0x2004424c`
caps the result at 17,293 (`0x438d`) and stores it at `0x2039023a`, the value the
squelch reads, and forces it to 0 when bit 6 of `0x203903f1` is set or the byte at
`0x203df1f8` is non-zero (see **Squelch**). Non-increasing knots are **not** refused: with all three cal
points zero the zero-width divide (`0x2017c618`, which returns `0xffffffff` on
divide-by-zero) leaves `0x1ffe` after the 16-bit cut — just below S9, not exactly it
(correction, 27 Dec 2026; the earlier refusal was **inferred** and wrong).
`0x20006c74` loads EEPROM `0x3ec0` (180 bytes) via
`0x20390b50` into K. `27` byte 1 ← K+0x8c (no preamp) or K+0x8d; byte 0 ←
K+0x8e+g (g by profile ≤ 25, 26–31, ≥ 32). Service: 14.1515 MHz, S9 −73 dBm,
S9+60 **−17 dBm** (**confirmed (manual)** SM 4-2).

**Squelch** (`0x2004424c`; **R** read in code, **E** emulator). Inputs: the SQL level
byte `0x203902e3` (0–255, written unscaled by CI-V `14 03`), the meter value `0x2039023a`, the S-meter threshold
`0x2039023c`, and a noise reading — a u16 at `0x2039024c` compared after `>>6`
(`0x20044124` copies it from `0x203df1d2` when the byte at `0x203df1d4` is 0); the
open/shut result is the flag `0x203902d9` (**R**). By SQL level: below 42 open in every
mode; 42–84 an FM-only noise squelch, every other mode open; 85 and up the S-meter
squelch — open while the meter is above the threshold, opening from shut needs
threshold + 364 (hysteresis), and in FM the noise test must also pass (**R**). Threshold
`= trunc((SQL−85)·16383/170)` (0 below 85), measured for every SQL 80–255 (**E**); the
16-point table at `0x20199c56` (`0, 728, 1638, … 16383`) is probably the same map
(**inferred**). The noise test uses a table at `0x20199c38`,
three rows of 5 × u16 (`212,12,32,28,4`; `192,10,32,28,4`; `122,10,32,24,4`), the row taken
at `0x20199c38 + 10·nibble`, the nibble being the low nibble of operating-record 1 byte 1
(`0x203deebe`): 0/1/2 = FIL1/FIL2/FIL3, so the FIL1/2/3 labels are now **confirmed (static)**,
not inferred; the CI-V reply sends nibble + 1. Over 42–84 the
limit runs from `p0` (212 in the first row) at SQL 42 down to `p1` (12) by the top of the band and
holds at `p1` from 85 up, with `p2` (32) added as hysteresis while the squelch is open,
and it opens when `noise>>6 ≤ limit` (**R**, decoded in code). Forced shut: bit 6 of
`0x203903f1` (whose writer is **unknown**) or a non-zero byte at `0x203df1f8` (which also zero
the meter), bit 7 of `0x20390400`, or a non-zero result from `0x2002c588` or `0x20066720`.
Correction (**confirmed (static)**): these last three are tune states, not transmit or scan as
earlier guessed — `0x2002c588` is internal-tuner tuning in progress (`0x203d9d26`), `0x20066720`
is the CI-V `2A` state byte (`0x20390405`), and bit 7 of `0x20390400` is the external
[TUNER]-jack (AH-4) tune sequence; all three also force the mode nibbles of records 0 and 2 to
CW, which looks like the tune carrier (**inferred**). The noise reading comes from the
DSP: a class-1 answer word with bits 27..26 = 2 carries a noise sample in byte 0 (byte 1
a sequence number); with the enable flag `0x203906eb` set it is pushed into a 10-byte
ring at `0x20414d91` and low-pass filtered by `0x200b53b8` (`new = (min(s,64)·0xa7feb +
old·1003·64) >> 16`, steady state ≈ `511·s`) while in FM (`0x200b1740`: bit 6 of
`0x20414cea` set and the FM mode code at `0x20414cf5`), else the u16 at `0x203df1b4` is
used; the result lands at `0x203df1d2` (or `0x203df1d6` if the byte at `0x203df1d4` is
non-zero), which `0x20044124` copies to `0x2039024c` (**R**). Resolved (27 Dec 2026,
**confirmed (emulator)** with the write chain read in the disassembly): `0x428f` is the
frozen last-non-FM pass, not an anomaly. The settings rebuild `0x200522b0` stores `0x428f`
into `0x203df1b4` at `0x20052654` on every rebuild; in a non-FM mode the noise filter copies
it (`0x200b5444`) to `0x203df1d2`, and `0x20044124` copies that to `0x2039024c` (at
`0x20044140`). The full chain is `0x2002b220` → main tick `0x20052e30` → `0x20052fa0` →
`0x2004424c` → `0x20044124`. A boot that comes up in FM shows `0x7fff` (`0x20414d9e` preset by
`0x200b5314`), because the filter takes the FM branch; `0x428f` is seen in FM only after a
non-FM boot, and holds until the first noise sample arrives. With no samples (the emulator
before its fake-DSP model) the FM value therefore stays at whatever the last non-FM pass left
— `0x428f` after a non-FM boot, `0x7fff` after an FM boot. The earlier "not a DSP answer"
reading was right that `0x20052654`, not the `movw` at `0x20044100`, is the source; the
remaining question (how it reaches `0x2039024c`) is now answered.

**Open questions.** ADC identity and rate; FPGA down-conversion; every DSP
filter, AGC, NB, NR and notch law; what IP+'s DSP word `01` bit 8 does in the
DSP; the per-band law of the `27` byte-0 Total Gain cal (`K+0x8e+g`); retune and
commit order.

---

## 4. Transmit sequence, gates and protection

**Chain** (**confirmed (manual)**): audio → C6745 36 kHz IF → FPGA → ISL5857
IC1331 → LPF → PIN D1021/D1041 around IC1031 → PA Q101, Q111, Q121, Q131/Q132 →
low-pass bank (PSTB 0–6) → coupler D961/D962 → tuner.

**Sources** (**confirmed (manual)** SM 3-6; **(static)** `0x2001fca8`). MIC →
PCM1802 left; ACC pin 11 or USB codec output via IC1003 (IC141 UMODS) → right. No
LAN. SET 0066/0067 select 0 MIC `01`, 1 ACC `02`, 2 MIC+ACC `03`, 3 USB `04`,
4 MIC+USB `05`. Routing writes `S+0x3c` mask, `S+0x2a`/`0x37` levels,
`S+0x3d/0x3e` → `00` bits 2/1. `40` is `0x40005555` with compressor in 23:16 and
TX tone in 15:8. Processing laws **unknown**.

**Request inputs** (**confirmed (static)**; nets **(manual)** SM 10-3/10-8):
KEY P2.13 → `S+0x4e`, P2.12 → `S+0x4f`, active low. SEND jack → HSENI P2.15
(consumer not traced). USB keying `0x200b819c`: 1 = PPR6 bit 5 (DTR), 2 = bit 4
(RTS), active high. PPR6 bit 8 is **USB VBUS sense**, read inverted into request
mirrors `0x20390780/782`. Panel TRANSMIT is front bit `0d`.0; CI-V `1C 00`; MIC
PTT route **unknown**. A PC opening its port with DTR/RTS set keys the radio when
USB keying is on.

**Sequence** (**confirmed (static)**, all transitions traced). Service order
`0x20052e4c`: sampling, CW, TOT, arbitration `0x200653e4`, sequence
`0x2006583c`, driver. State `0x203903f0` (`0` in receive, `3` keyed, **confirmed (emulator)**), timer t `0x203903c8` (reset on change),
b = `S+0x5b` (0/1/2 from DSP status), table `0x2019e570 + 8q + 4r`:

| q | F template | released | held |
|---|---|---|---|
| 0 | `40` | stay | → 1 |
| 1 | `80` | → 7 | t ≥ 7 → 2 |
| 2 | `b0` | → 7 | t ≥ 7+d → 3 |
| 3 | `be` TX | b 0→6, 2→4, else →5 | stay |
| 4 | `bc` | b 0→6, 1→5, 2: t ≥ 40 →5 | → 3 |
| 5 / 6 | `b0` | t ≥ 4 / 10 → 7 | → 3 |
| 7 | `00` | t ≥ 7 → 0 | → 1 |

d (`0x2019e560`, per band E+0x24/0x25/0x26, SET 0026–0028) = 0/6/16/26/36/46 for
OFF … 30 ms; states 1 + 2 last 14–60 counts, matching the labels at 0.5 ms a
count (**inferred**).

Alongside the sequencer state is a separate transmit-status byte `0x203902d4`, `0x00`
in receive and `0xa0` keyed (**confirmed (emulator)**). About 35 sites load it, mostly
testing bits 7/6, and it sits in the PTT arbiter's literal pool; bit 7 tracks
transmitting and bit 5 the TX request or latch (**inferred**, the same two-bit pattern as
the IC-7610's `0x202014b5`).

**Driver** (`0x200b7d80`). If template bit 5 and work pending (`0x203906ef`),
clear bits 4/2/1 first. On an F change: **P9.0 TXS ← F bit 4** (PSR9 `0xfcfe3124 =
0x00010000 | bit`); F bits 4/6 → `00` bits 23/22; bit 7 calls the SCIF7 helper
`0x200b3c10`; **P9.1 RXS ← F bit 6** after the handshake (`0x200b7fac`). The red
lamp follows `S+0x5a` bit 4. Key-up is not key-down reversed. Physical order
**unknown**.

**IC121 DAC** (**confirmed (manual)** SM 10-2): Ao1/Ao2 HFID1V/HFID2V (bias), Ao3
DIDV, Ao4 IREFV (tuner), Ao5 **POCV** (APC set point), Ao6 ICCV (current APC),
Ao7 FANV, Ao8 BANV, Ao9 REFV, Ao10 DRIV, Ao11/12 test points. Wire word
(**confirmed (static)**, all 12 × 256 cases of `0x200b5cf8`/`0x200b5c7c` run
RAM-side): `reverse4(channel + 1) << 8 | value`, 27 PSR words per channel.
With the datasheet's D11-least-significant channel field, software channel *n* is
Ao(*n* + 1) (**confirmed (datasheet, static)**; table in
[hardware.md](hardware.md#ic121-the-control-voltage-dac)). Code laws and the state
before the first write **unknown**.

**IC121 refresh** (**confirmed (static + emulator)**). No channel is written per
event. Every main-loop pass (`0x20052e30`) recomputes the twelve codes
(`0x20052b08` → `0x200522b0`); the refresh (`0x200b517c` → `0x200b5124` →
`dac_set 0x200b31b4`) then sends only the channels whose code changed. At boot all
twelve are zeroed, then ICCV, BANV, POCV and DRIV are set. A band change moves
BANV and ICCV; DRIV drops to 0 and returns. On TX key-down HFID1V, HFID2V and DIDV
take the adjust bytes `+0x94`–`+0x96` (`0x20052698`) and return to 0 on key-up. RF
POWER sets POCV, and DRIV from the DRIVE row interpolated by power (`0x20020720`).
REF Adjust (`1A 05 0058`) is written to REFV at once (`0x20052630`); in ADJUST MODE
REFV instead follows REF OSC (`+0x91`, `0x200526b4`). The bias channels and DRIV
move only while an adjust item keys TX; dial-stepping the FINAL1/FINAL2/DRIVER IDV
items is still **open**.

**Power reference** (`0x2002044c`). Raw `0x203902e0` interpolates over
`K+0x24+5p` at knots **0, 3, 26, 128, 255** → `S+0x2b`. TUNE uses `K+0x33+p`;
thermal reduction × `K[0x36]/255`; slew one code a pass; AM × `K[0xa0+p]/255`;
service cap 128. Raw 0 is a calibrated minimum, not off.

**Supply.** `0x200203c8` holds a fall at once, a rise only beyond +20.
`0x200203fc` folds drive back between band endpoints built from `K+0x9a/0x9b` as
`floor(1023·floor((c+Kbyte)·1754/100)/3300)`.

**Sensors** (ADC `0xe8005800`; init `0x200b0694`, ADCSR `0x20bf`): AN0 VDL, AN1
IDL, AN2 THML (always read); AN3 FORL, AN4 REFL, AN5 ALCL (only with F bit 5, else
0); AN6 TPWRL, AN7 SWRL (tuner). The converter is **12-bit** (bits 15:4, low four
zero; **confirmed (manual)**, RZ/A1H §27.3.1); `0x200b4e68` shifts right by 6 and
keeps the top 10 bits, so all thresholds below are 10-bit counts. *Corrected 8 Dec
2026: "10-bit << 6" described the firmware's reduction, not the hardware.* Unit
laws **unknown**.

**Thermal** (`0x2001f9b8`, every value traced). i = rising thresholds ≤ raw; if
the old index was higher and raw > fall[i], keep i + 1.

| Step | Rise | Fall | Fan |
|---|---|---|---|
| 0→1 / 1→2 / 2→3 | 209 / 299 / 351 | 171 / 252 / 325 | 76 / 114 / 158 |
| 3→4 | 679 | 645 | 158, **reduce** (`0x203902d5` b5) |
| 4→5 | 761 | 731 | 158, reduce + **inhibit** (b3) |

ADC counts, not Celsius. An AN4 comparator (`0x200b42c4`) holds at ≥ 186 and sets
`0x2039071e` bit 7 at ≥ 217; consumer **unknown**.

**Eligibility** (`0x2001344c`). Refuses `0x203902d5 & 0x48`,
`0x203902d8 & 0x20` (CI-V `16 66`), a blank VFO, then requires the transmit
frequency to lie in the radio's transmit-band table (not documented here).

**TOT** (`0x20065aec`). With SET 0029 set and the panel/CI-V request latched
(`0x203902d4` bit 5): 180/300/600/1200/1800 s on `u16 0x203fc648 / 10`; expiry
clears only that bit. Not a SEND, CW or VOX timeout.

**CW and VOX.** `0x2001f090` packs KEY, the second contact (non-straight key
types), USB key; E+0x24f swaps (paddle polarity); key type E+0x250 (SET 0164).
Keyer `0x203900cc`, element service `0x2001e784`. Break-in selector 2 is full.
Sidetone (`4d`) is gated apart from RF (**confirmed (manual)** practice mode).
VOX: the DSP's C0 bits 5/4 → `S+0x54/55` → `0x2006c6b4`; bit 5 is VOX, bit 4
anti-VOX, and the trip keys TX through `0x2006c698` → `0x203904c8` bit 5 →
`0x20065580` (section 2, Replies). VOX thresholds **unknown**.

**Key speed** (**confirmed (static)**, every speed run). CI-V `14 0C` takes 0–255
(one or two BCD bytes) into `0x203de73a`, default 85; the operating manual's range
is 6–48 wpm (Full 4-15). Setter `0x2000c804` → `0x2006c850` → dynamic selector 9,
whose callback `0x20045f48` runs only when the byte changes (the dirty bit is set
either way); reader `0x2000f828` returns the stored byte.

| Derived u16 | Law | Destination / producer |
|---|---|---|
| dot | `floor(102000 / (255 + 7·speed))` | `0x203900e2` / `0x2001f640` |
| dash | `floor(ratio·dot / 10)`, ratio raw 28–45 (default 30, tenths) | `0x203900e4` / `0x2001f668` |
| break-in delay | `floor(delay·dot / 20)`, delay raw 20–130 (default 75) | `0x203900de` / `0x2001f690` |

The dot spans 400 to 50 counts across 0–255, i.e. 200 to 25 ms at 0.5 ms a count,
matching 6–48 wpm (**inferred**; the tick is not qualified). *Corrected 8 Dec
2026: WPM and weight were listed unknown; the speed and ratio laws are above.*
Keyer memories, repeat and contest numbering are separate and still open.

**Tuner** (**confirmed (manual)** SM 10-9/10-10). SCIF7 (444,444 bit/s,
`0x200b3a4c`) to four BU2092FV: TCLK P7.3, TDAT P7.4, TSTB1–4 P7.1/2/5/6, TOE
P7.7. Lifecycle `0x20390400`; checks `0x20066218/0x20066258`; retune
`0x20066b7c`. Matching 16.7–150 Ω to below 1.5:1 (Full Manual §11) is not an SWR
trip. The framing (two bytes per chip, LSB first, output 2k the set coil and 2k + 1
the reset coil of relay k, 10 ms pulses) is **confirmed (static)** and drives the
emulator's model through a whole tune ([hardware.md](hardware.md#the-internal-tuner));
what no radio has shown is the coil values, detector scaling and comparator
polarities (**inferred**).

**If MAIN dies** (**unknown**). Latches hold; DRESH only disables; analogue
APC/ALC is not shown to drop TX. A replacement needs a default-off TX permission
withdrawn on stale sensors or peer loss, with a fail-closed dekey (**inferred**).

**Open questions.** TX sample units; source priority; HSENI and P6.8 consumers;
tick period; latch/DSP transaction order; keyer and VOX laws; sensor laws; the
AN4 effect; a real tuner's coil values and detector laws; CPU-death drop.

---

## 5. Scope and I/Q

**Registers** (RSPI2 byte indices; image `0x20390753`, shadow `0x2039075a`,
builder `0x200b6f54`; **confirmed (static)**): 0 — bit 7 source, bit 2 one-shot
resync, bit 1 gate, **bit 0 scope inhibit during TX (not PTT)**, bits 6/4:3 from
settings, bit 5 cleared; 1–3 signed 24-bit BE acquisition offset, Hz; 4–5 BE
half-span / 50 Hz (±2.5 … ±500 kHz → 50 … 10000); 6 tag in bits 7:4.

**Writes** (`0x200b6dec`): widen the changed span to {0}, {1–3}, {4–5}, {6}; send
`[first][bytes]` with select held, only in sweep state 0 or 4; clear bit 2 in the
shadow afterwards. A tag change aborts a sweep (`0x200b6d7c`).

**Controller.** SPCR `+00` (`08`/`c8`/`e8`), SSLP active high, SPBR 1, SPCMD0
`+10` (16-bit) `e78c`, SPBFCR `+20` `f0` (FIFO reset) then `30`: **2 Mbit/s**, mode 0. DMA 1 receives
475 bytes from SPDR `0xe800d804` to `0x20415a20` (CHCFG `0x00100261`, DMARS
`0x012a`); DMA 2 clocks 475 dummies (`0x0030026a`, `0x0129`).

**Sweep** (state `0x20390751`; ISR `0x200b651c`): write `90`; discard the
simultaneous byte; read header H, require `H>>4` = tag and `H & 15` ≠ the last
counter (`0x20390752`), else retry; DMA 475 bytes; scale and deliver. A 4-bit
counter cannot tell 0 from 16 missed sweeps. ≈ 1.9 ms on the wire. Watchdog
`0x2039077c` (30 × 100 ms) sets resync after ≈ 3 s without rows.

**Level** (`0x200b742c`, all inputs traced): `clamp(raw + floor(REF/5) − 80, 0,
160)`, REF 0–400 = −20…+20 dB, 0.5 dB per count of reference shift; dBm per
count **unknown**. Delivery `0x200b77a4` → `0x203defb1`; UI row `0x203fa1a0`.

**Coordinates** (`0x200b71f0`, state `0x204159e0`: `+08` window centre, `+0c`
VFO, `+10` half-span, `+14` acquisition offset). Centre mode acquires LSB −1500,
USB +1500 Hz, CW by pitch. **Display offset = window centre − dial**; the raw
offset puts a carrier 1 kHz below an LSB dial at +0.5 kHz.

**Waterfall.** Speed, hold, averaging and VBW send no register writes; the CPU's
waterfall algorithms are **unknown**.

**Fixed edges** (**confirmed (static)**, every pair run through both routes). 13
bands × 4 slots = 52 pairs, 104 u32 descriptors; lower descriptor index
`143 + 8(band−1) + 2(slot−1)`, RAM `0x203de560 + 32(band−1) + 8(slot−1)`, upper at
+4. The fourth slot is an E1.43 addition beyond the older Full manual. SET items
0112–0150 and 0204–0216 take two little-endian BCD3 values in 100 Hz (setter
`0x2000d884`, reader `0x2000fd48`); CI-V `27 1E` takes BCD band 1–13, slot 1–4 and
two little-endian BCD5 frequencies in Hz, exactly 12 data bytes (`0x2000edb0`).
Both round each edge **down** to 1 kHz, check the descriptor range, require lower
< upper and a span of 5,000–1,000,000 Hz, and store only after all checks pass, so
a failed request keeps the old pair. The callback `0x2005f68c` always invalidates
the scope cache (`0x200545fc`); in fixed mode, editing the current band and slot
clears hold (bit 6 of `0x2039032e`); in scroll mode it calls `0x20056df8`. Editing
an edge never retunes the radio. Active and scroll rendering is not yet traced.

**CI-V scope controls** (**confirmed (static)**). `27 11` (data output,
`0x2000e970`) is accepted only if enable ≤ 1, the request arrived on the **USB**
queue (transport `0x20390036` = 2; REMOTE is 0) and the USB baud byte
`0x203de52a` is 5 (**115,200**), or 6 (Auto) with `0x20396cbb` = 5. It then stores
enable at `0x20396cb8` and copies the requester identity `0x20396cbc` to
`0x20396cb9`; no UART transfer happens in the setter. The transport is the
runtime queue, not the saved USB Serial Function byte. `27 12`/`27 13` accept only
receiver `00` and change nothing; `27 17` (receiver `00`, BCD 0/1) replaces only
hold bit 6 of `0x2039032e`; `27 1B` (during TX, `0x2000ed14`) stores 0/1 at
`0x203de54b`, default 1; `27 1D` (VBW, receiver `00`, `0x2000ed7c`) stores 0/1 at
`0x203de55c`, default 0. The last two store without the callback or dirty bit. The
stream producer, queue drain and reconnect cancellation are **unknown**.

**I/Q** (**confirmed (static)**; a hidden path **unknown**). No stock continuous
complex I/Q reaches the ARM: rows have no phase, DX_REC/DX_FMT are audio, `10` is
a latch. The FPGA → DSP lane carries a **real** 36 kHz IF, decimated to 48 kS/s
and so aliased to 12 kHz, inverted. A new DSP program could carry I/Q in the
audio lanes (48 k × 2 × 24 bit fits 6.144 Mbit/s) (**inferred**).

**Open questions.** FPGA FFT, window and cadence; register 0 bits 1/3/4/6; far
windows; CI-V `27` stream packets and drain; the producer of `0x20396cbb`; active
centre/fixed/scroll interactions and touch retune; waterfall.

---

## 6. USB and audio

**USB** (**confirmed (manual)** SM 10-4). J601 → TUSB2046B → CP2102 (CI-V COM
port) and PCM2901E codec. No ARM USB stack. USB capture is **analogue**, from
IC991's DETAF output; playback becomes UMOD. Descriptors and formats **unknown**.

**Converters** (parts: [hardware-reference.md](hardware-reference.md)): IC991
PCM1754 (speaker; DETAF → ACC 12 and USB), IC971 PCM1754 (AGC voltage), IC1001
PCM1802 (MIC; USB/ACC). ACC 11: 100 mV rms, 10 kΩ; ACC 12: AF or 12 kHz IF,
100–300 mV rms, 4.7 kΩ (Full Manual §18).

**Lanes** (McASP0, two 32-bit slots, signed 24-bit left-justified, nominal **96
kframe/s**, BCLK 6.144 MHz): AXR0 AGC → IC971; AXR2 speaker → IC991; AXR3 FPGA
real IF (slot 0, low byte FPGA status); AXR4 DX_REC → SSIF0 RX (RX audio after
squelch, before AF; second slot mic); AXR5 DR_AF ← SSIF0 TX; AXR6 DX_FMT → SSIF1
RX (FM/tone/RTTY scope); AXR7 unused.

**SSIF** (`0xe820b000 + 0x800n`). SSICR reset `0x002b0030`, start `0x3c2b0033` /
`0x0c2b0031`; SSIFCR `0xc3` → `0xcc`/`0xc4`. `0x2005fdd0` muxes and resets;
`0x20060058` starts SSIF0, primes a zero (shifting DR_AF slot phase), waits for
word-select edges, starts SSIF1. DMAC 3 (DX_REC, `0x203faf40`/`0x203fb180`), 4
(DR_AF, `0x203fb3c0`/`0x203fb600`), 5 (DX_FMT, `0x203fb840`/`0x203fba80`); halves
of `0x240` bytes = 750 µs, polled on the 250 µs tick.

**Extraction and packing** (**confirmed (static)**). `0x200606ac` keeps the top
16 bits of `w[4n]`, `w[4n+1]`, **dropping alternate frames**: 48 kS/s. DX_REC
feeds the audio scope and the recorder `0x20067270` (1 in 6 → 8 kHz mono WAV);
DX_FMT feeds the RTTY scope and CTCSS. DR_AF (`0x20060800`) sends each 8 kHz pair
as L R L R then **20 zero words**. Frame repetition in the DSP **unknown**.

**Settings.** SET 0059–0065 (AF/IF select, levels 128, SQL, beep) via
`0x2005f39c/3a0/3a4`; their DSP mix is **unknown**.

**Speech.** `48 = 0x48<<24 | variant<<22 | phrase<<8 | level`; phrases 1–189 →
DSP Data slot `32·(phrase−1) + 8·variant` (8 kHz ADPCM); 0 cancels, 17 pauses;
variant 2 → 3; busy phrases ignored (C0 bit 8).

**RTTY decode.** RTD P8.7 sampled at 1 ms (MTU2 TGI1A); `0x200b0944`: start
edge, 33 ticks to the first bit, 22 per bit, 5 bits (45.45 Bd ITA2); ring
`0x203df1e2`.

**Open questions.** USB descriptors; frame phase; DSP mix; sidetone and playback
gains; analogue levels.

---

## 7. Settings, EEPROM, SD and update

Layouts: [eeprom.md](eeprom.md); backup: [backup-and-recovery.md](backup-and-recovery.md).

**EEPROM** (IC351 GT24C128B, RIIC2, `0x50`, two-byte address; **confirmed
(static)**). Reads `0x2001e510` in ≤ 32-byte chunks; writes `0x2001e484` in
`min(rem, 32 − (off & 31))` chunks; keep the 32-byte quantum (page 64). The ID
page (`0x58`) is never addressed. RTC RX-8803LC on RIIC1, `0x32`.

| EEPROM | Content (V4.81, mapper `0x20071208`) |
|---|---|
| `0x0020` +`0x400` | `0x203dcad6` operating records |
| `0x0420` +`0x129c` | `0x203dced8` memories |
| `0x16c0` +`0x358` | `0x203de174` scope settings |
| `0x1a20` +`0x5e0` | E, SET block |
| `0x2000` + 8 × `0x40` | operating-state slots, selected by `0x3e40` (0–7) |
| `0x3df0` / `0x3e00` / `0x3e44` | stamp `V0.9H` / power flags / diode-matrix scan result (the cached destination code) |
| `0x3e80` / `0x3fc0` | signature `SX3765 V4.81-000` / tag `V0.30` |
| `0x3ec0` +`0xb4` | factory alignment → K, **per unit** |

Layouts V3.41, V4.41, V4.61, V4.71, V4.81 (1.41–1.43); descriptors `0x2018d1e0`,
chain `0x200244f8`.

**Memories.** 99 + P1/P2 (100/101), 32 bytes at `0x203dced8 + 32·(ch−1)`: flags
(bit 1 split), two 8-byte tuples (LE32 Hz; mode/filter; DATA/tone type; two tone
indices), 10-byte name. Empty bitmap `0x203ddb78`; SELECT codes `0x203ddb85`.
Internal modes 0–7 → wire `00 01 03 07 04 08 02 05`.

**SET map** (**confirmed (static)**). Items 0001–0217 → table `0x2018a6b8` → 326
descriptors at `0x20190eec` (64 bytes: RAM pointer, width, default, min, max,
callback `+0x14`). Setter `0x2000d470`, reader `0x2000fd48`. Twelve wire cases
(byte; BCD 0–255; u16; time; UTC ±168 × 5 min; date; split offset; TBW nibbles;
text; HPF/LPF; scope edges quantised to 1 kHz, span 5–1000 kHz; RGB). 0189–0192
are runtime parameters. CI-V may not write USB Link; USB CW/RTTY keying may not
equal USB SEND. `0x2003ec4c` applies, `0x2003fee4` schedules saving. Item
numbers are not descriptor numbers.

**SD settings file** (`IC-7300/Setting/SetYYYYMMDD_NN.dat`, 8,224 bytes):
signature, 4 unknown bytes, blocks `0x0020`, `0x0420`, `0x16c0`, `0x1a20`, the
selected slot and `0x3e44` from `0x14`, then LE16 `(−Σ bytes[0x14,0x201c)) &
0xffff` at `0x201c`, 2 unknown bytes. **Calibration is not in it.**

**SD card.** SDHI0 `0xe804e000`, P4.8 detect, P4.9 write protect, DMAC 7; FAT32,
SD ≤ 2 GB, SDHC ≤ 32 GB. File requests (open `0f` … seek `13`) complete
asynchronously. The request primitives are open `0x200bc5f4`, read `0x200bc6a4`
(32 KiB per request), close `0x200bc64c`, each awaited by `0x200214b0` (request
id, code `0x46`), which returns 0 on success with no deadline. The wait itself is
unbounded, but the card driver beneath it is not in every case: a command that
never completes, or a response timeout, makes the read return `-19` about 3 s after
the stall (**confirmed (emulator)**); only a data phase that is merely slow — about
100 ms per block — slips past the driver's limit, and then the unbounded wait does
hold. A path outside the `IC-7300\` update folder opens as readily as one inside it
(**confirmed (emulator)**).

**Update** (**confirmed (static)**, never run). Container
([firmware.md](firmware.md#what-is-in-a-release)): `0x200247e4` checks magic and
trailer, `0x200253f4` versions against the DSP, `0x20025650` every MD5 after YES
(integrity, not authentication). `0x20025ae4` writes the inactive slot,
bootstrap first, skipping equal 64 KiB blocks (erase `0x20024bb8`: WREN, WRSR
`00`, `D8`; program `0x20024a60`, 256-byte pages). The marker (from bootstrap
`+0x4f00`) is published after the DSP-side stage, or before it if the bootstrap
changed; then a warm-reset marker and watchdog reset. No signature, no
downgrade guard; an interruption can leave IC902 part-programmed.

**Open questions.** Field owners; reset and migration extents; file header and
tail; SD errors; DSP-side update framing; IC902 recovery.

---

## 8. CI-V notes adding to civ.md

[civ.md](civ.md) covers transports, address `94` and service commands;
[civ-commands.md](civ-commands.md) lists commands. Dispatcher (**confirmed
(static)**, every route's lengths traced):

- Staging `0x2000b258`, lookup `0x2000b03c`. Table `0x2018aa4c`: 43 slots
  `00`–`2A`, selector lists ending `FD`; a leading `FE` is a **fallback** that
  leaves the byte as data.
- Descriptors `0x2018aba4 + 16·i`: bits 8:7 read length, 13:9/20:14 set
  min/max, bit 0 normal, bit 1 service; setter, reader, precheck. A reader at its
  exact length wins; setter result 0 → `FB`, 1 → alternate, else `FA`. 143 routes.
- `19 00` returns `94` whatever the configured address.
- `1A 00` writes exactly 3 bytes (clear) or 41 (channel, flags
  `split<<4 | select`, 14 + 14 tuple bytes, 10 name); empty reads channel + `FF`.
- `1A E1`–`E6` need the service state; `1A D0/D1/D3/E0` are accepted in the
  normal state (`D0` resets settings, `E0` enters alignment; `D1`/`D3`
  **unknown**). Never send them to a radio you care about.
- Transmit-capable: `1C 00`, `1C 01`/`2A 01` (tuner, keys a carrier), `17`,
  `28 00`; plus USB DTR/RTS.

**Serial** (`0x200b0788`: `64 MHz / (32·4^CKS·(BRR+1))`). Indices 0–5 =
4800/9600/19200/38400/57600/115200 with BRR 103 (CKS 1)/207/103/51/34/16, actual
4807.7 … 117647.1 baud. REMOTE takes 0–2 (3 Auto); USB 0–5 (6 Auto, starting at
9600). Link `0x20011bb8`: PSR6 `0x08000800` (UCLKS P6.11 high, SCIF1 off) or
`0x08000000`. Echo Back is firmware (`0x200119bc`). Saved bytes E+0x58–0x65:
REMOTE baud, address, transceive, USB→REMOTE address, ANT, link, USB baud, echo,
serial function, decode baud, USB SEND/CW/RTTY (0 off, 1 DTR, 2 RTS), inhibit
timer.

**Scan** (**confirmed (static)**, all 256 prior flag bytes run). `0E 00`
(`0x2000c368` → `0x20053638`): if bit 7 of `0x20390329` is set, clear only that
bit, call `0x200535e4` then `0x200098e4` and set dirty bit 6; otherwise change
nothing. Either way the reply is `FB`. Dwell and the next tune are not traced.
`0E B2` (`0x2000c4fc`) takes binary 0–3 into `0x203de1c7` (0 all classes, 1–3 one
SELECT class) and sets dirty; any other byte is rejected unchanged.

**Located, not yet complete** (**confirmed (static)** entry points; full state
machines open):

| Feature | Entry points |
|---|---|
| VFO mode/select, A=B, exchange | `0x2000c084` → `0x2003db1c`; `0x2000c0cc`; `0x2000c13c`; state bits `0x203902d6` |
| Scan start, ΔF span | `0x2000c378` → `0x20053aac`; `0x2000c434` → `0x20053d2c` |
| Memory write / copy / clear | `0x2000c16c`; shared `0x2000c21c`, then `0x2003d7f8` / `0x2003d988` / `0x2003d8ec` |
| Split, quick split | `0x2000c568` → `0x200627ac`; `0x20062840`; descriptors 41–44 (signed bounds) |
| PBT, AGC, notch, filter width | `0x2000c8b4` → `0x20027a50`/`0x20027b2c`; `0x2000c9b4` → `0x20030058`; `0x2000cac0`; `0x2000cc4c` |
| MULTI edits, keyer memories | `0x20018ed0`; dynamic control `0x20046c14`; keyer builder `0x2004354c` |
| Scope mode, span, edge, reference, speed | `0x2005537c`, `0x2005460c`, `0x20054780`, `0x20055618`, `0x200554e0` |
| Tone frequency, tone/TSQL | `0x2000dfd8` → `0x20062a3c`; `0x2000cb20` |
| USB/CI-V settings changes | callbacks `0x2005f400/410/440/470/474` |

The IC-7300 has USB and REMOTE CI-V and PC-side RS-BA1; it has no LAN, DHCP or
NTP server, no DTCS command and no second receiver, and the single-scope `00`
receiver selectors are real, validated commands (**confirmed (static)**).

**Open.** Callback formats; `27` stream packets; `2A 01`; `27 1C`; wire collisions;
the state machines in the table above.

---

## 9. Front controls and display

Hardware: [front-panel.md](front-panel.md). The RL78 IC501 runs its own
firmware, absent from every release.

**Link** (SCIF3, `0x20036f0c`; **confirmed (static)**). 38,461.5 baud 8N1: the
nearest the 64 MHz P1φ divides to 38,400 (BRR 51), so it is the same nominal rate
that a real IC-9700's panel link was measured at
([../common/links/front-panel.md](../common/links/front-panel.md)), not a different one.
`FE type payload FD`; bytes ≥ `FD` (type included) go as `FF` + low nibble. Type
< `0x20` is an offset; `F0` identity, `F1` keepalive. Receiver `0x20036c8c`:
errors and `FF FF` abort; dispatch only at `FD` with no pending escape; data past
offset `0x1f` drops the frame. Input mirror 32 bytes `0x203dcab6`; output 33
bytes `0x203dca54` (shadow `0x203dca75`); flags `0x203902d3`. Handshake
`0x20037448`: F0 until answered (bound 75 UI ticks), full output, report within
12 ticks (≈ 300/48 ms at 250 Hz, **inferred**). `0x200373d0` sends F1, F0 retry,
full file, changed span (`0x200372b8`), type `21` status text.

| Offset | Content |
|---|---|
| `01`–`0c` | version ASCII |
| `0d`–`11` | keys, 1 = held |
| `13` / `14`–`17` | touch tag (0 pixels, 1 raw) / X, Y BE |
| `18`–`19` | dial counter BE16 |
| `1b` `1c` `1d` | PBT inner, outer, MULTI counters |
| `1e` / `1f` | AF / RF-SQL pot |

| Byte | b0 | b1 | b2 | b3 | b4 | b5 | b6 | b7 |
|---|---|---|---|---|---|---|---|---|
| `0d` | TRANSMIT | TUNER | VOX/BK-IN | MENU | FUNCTION | M.SCOPE | QUICK | XFC |
| `0e` | P.AMP/ATT | NOTCH | NB | NR | EXIT | AUTO TUNE | SPEECH/LOCK | MPAD |
| `0f` | A/B | V/M | M-CH UP | M-CH DN | RIT | ΔTX | CLEAR | SPLIT |
| `10` | — | — | MULTI | PBT CLR | — | — | — | — |
| `11` | — | — | EXT4 | EXT3 | EXT2 | EXT1 | MIC DN | MIC UP |

Which contacts reach `0f`.2/.3 versus `11`.6/.7 is **unknown**; POWER is P1.7.

**Counters** (**confirmed (static)**). Dial delta clamped ±255 (`0x20017720`);
PBT `min(|s8 Δ|, 15)` (`0x200195dc`); MULTI `min(|Δ|·accel, 100)`. Pots need ≥ 10
codes of movement after a software change (`0x2006c96c`).

**Touch.** `0x200640e4` returns 9999 if the tag differs, no clamp; hit test
`0x2006413c` takes the first matching rectangle. Calibration is in the RL78;
record **unknown**.

**Outputs** (`0x20020068`). Byte 1: b0 POWER, b1 green RX
(`0x203df1da & 1`, not `0x203df1f8 & 1`, `0x203903f1 & 0x40`), b2 red TX
(`0x203def5a` b4). Byte 3 backlight = saver ? 0 : `min(SET 0081 + 1, 255)`.
Saver timeouts 9000/18000/36000 (100 ms, **inferred**). The outlined TX badge
shows eligibility, not transmission.

**Display.** VDC5 `0xfcff7400`, GR2 at `+0x300` (`+0x0c` base, stride 960, 479 ×
271 extents, start HS 35/VS 12); VLINE `+0x680`/`+0x68c` bit 12, GIC 78. RGB565,
480 × 272; 16 panel wires (**manual**). OpenVG at `0xe8102000`. Follow the base
register; wait for VLINE before reusing a buffer (**inferred**).

**Menus and manual.** Action catalogue `0x2018ed68` (39), screens `0x2018fe44`
(97), builder `0x20042f60`. The manual inventory is **875 source entries** (171
Basic, 318 Full bookmarks, 358 CI-V entries, 28 formats): 314 **confirmed** (243
with a firmware address, 69 needing no distinct behaviour, 2 connector facts),
561 **unknown** as behaviour. *Updated 8 Dec 2026:* 83 CI-V entries (four of them
data formats) now have closed setting contracts (sections 3, 4, 5, 8), 18 of
them previously unknown, giving **332 / 543**; another 144 have located paths
but incomplete state machines. Newer Basic/Full editions differ from the
bookmarked ones and still need a body-text pass.

**Open questions.** RL78 program and defaults; touch calibration; key actions
and repeat; dial acceleration; display start-up; front timing.

---

## 10. Getting started: replacement-firmware work on the IC-7300

**Everything here documents the stock radio; it is not a modification recipe.
Writing anything to a radio is the last step and needs the owner's sign-off and a
rehearsed recovery path.**

**What you replace.** The ARM MAIN image. The DSP program, announcer data and FPGA
stay in IC902 and load themselves; the RL78 keeps its own firmware. A replacement
ARM image can drive them through sections 2–6; their algorithms are unknown.
Existing modified builds patch the stock image
([firmware.md](firmware.md#identifying-a-release-and-what-can-be-changed-in-each)).

**Toolchain.** Cortex-A9 (RZ/A1H R7S721000VCFP, 10 MiB RAM, no SDRAM): GCC, any
RTOS (stock uses Keil RTX). References: Renesas R01UH0403EJ0700; TI C6745 and AIS
(SPRAB41F); Cyclone IV; RL78/G14; PCM1754/PCM1802/PCM2901.

**Order of work** (**inferred**): validating loader with an untouched fallback;
clocks, GPIO and power-on order with TX authorisation false; DRESD and the SCIF5
identity exchange; receive latches, DSP words, audio and scope; front link,
display, touch; storage behind your own journal with `0x3ec0` read-only; CI-V, SD
and migration; transmit last, with a fail-closed dekey.

**Things that bite.** One bootstrap copy and a marker with no fallback. DRESD,
DRESH, the 595 latches, IC121 and DSP words `00 01 22 40 27` mix receive and
transmit: build field by field, never re-send a captured word. P6.8 is VBUS, not
SEND; USB DTR/RTS key the radio. Calibration is per unit and outside the SD
backup. Scope offsets include acquisition bias. Addresses are E1.43 only.

**Recovery.** A radio that boots can be reflashed from SD; a bad bootstrap or
selected slot needs IC391 off-board; a part-written IC902 is **unknown**
([backup-and-recovery.md](backup-and-recovery.md)).

---

## Corrections and disagreements

- **P6.8 is USB VBUS sense, not SEND**; the jack reaches HSENI P2.15 (SM
  10-3/10-4/10-8). Older names for the inverted-P6.8 "request" mirrors are wrong.
- **DRESH is an output enable** (SCLR tied high), not a latch clear or DSP line;
  DSP reset is DRESD. It proves no PA isolation.
- **Latches:** MSTB2 = MAIN IC141, PSTB = PA IC751 (one board map had them
  reversed). IC121 has **twelve** outputs, no DRESH pin.
- **USB connector** J601; J751 is EXT-SP.
- **NASBS/AMS** also feed APC/ALC networks; not filter bits. **AN6/AN7** are the
  tuner detectors.
- **DSP clock** 368.64 MHz, superseding 393.216 MHz. **AF gain** is `42` byte 0,
  not byte 1.
- **S9+60** stimulus −17 dBm (SM 4-2); a −13 dBm modelling anchor is not the
  manual's.
- **Rails:** IC221 from H3R3V; IC216 from H4V, CE = PWRS. LCD: 16 wires, not 18.
- **RX gain stage** Q1411 (Q1412/Q1413) supersedes the circuit description's
  Q1211–Q1213 block labels.
- **Service-manual conflicts kept:** SD J2 numbering (SM 8-2 vs 10-2); SWR2 load
  50 Ω vs 100 Ω listed; D1201 (prose) vs D1021 (drawing); 124.033 vs 124.032 MHz.
- **Band switch points** are the firmware's (54,000,001 Hz), not the drawing's.
- **Counter units:** the 50-count waits and `(100 − 2·arg)` mute counters are not
  milliseconds.
- **K+0x8e–0x90:** [eeprom.md](eeprom.md) labels them DSP TX total gain; the
  receive builder feeds K+0x8e+g into `27` byte 0. Both kept; the law is unknown.
- **Frame buffers:** [firmware.md](firmware.md) says one uncached GR2 buffer;
  tracing saw two frames and a changing base. Follow the register.
- **Manual counts:** 312/563 earlier; 314/561 after closing two MIC entries;
  332/543 on 8 Dec 2026 (section 9).
- **ADC width** (corrected 8 Dec 2026): the RZ/A1H ADC is 12-bit; "ten-bit" was
  the firmware's `>> 6` reduction. Thresholds stay 10-bit counts.
- **CW keying** (corrected 8 Dec 2026): WPM and dash ratio are no longer
  unknown (section 4).

## Evidence

Built from the marks and citations in the sections above; a row's confidence is the page's own.
Addresses are E1.43 MAIN unless prefixed `DSP`; "traced" means the routine's code was read or run
in isolation on synthetic inputs, which is **(static)** evidence, not a measurement. No row rests
on a radio.

| Claim | Source | Confidence |
|---|---|---|
| Boot mode 3, 48 MHz crystal, clock mode 1 | SM 10-3 (PDF 64) | confirmed (manual) |
| Bootstrap reads, relocates and enters the loader; slot choice by the 16-byte marker with no CRC, version check or fallback | E1.43 `0x20004374`, decompressor `0x2000425c`; every single-byte marker corruption traced | confirmed (static) |
| MAIN start at `0x20005050`; power-on order (`DRESH` low before `DRESD` high) and GPIO images | E1.43 `0x2002afe4` | confirmed (static) |
| OSTM0 tick 1.00003 ms; OSTM1 the elapsed counter | E1.43 `0x20005d78`, `0x20005d88`, `0x20005dd8` | confirmed (static) |
| `PWRS` switches the 14 V operating supplies | SM 10-2, 10-11 | confirmed (manual) |
| Shutdown, quiescence and wake | E1.43 `0x20029de8` | confirmed (static) |
| A live takeover's hand-over rules | no stock quiesce entry exists | inferred |
| DSP and FPGA boot order | SM 10-5, 10-7; E1.43 | confirmed (manual, static) |
| SCIF5 command-word format, queueing, the seven reply slots and the identity exchange | E1.43 writer `0x200b245c`, desired words `0x20414c88`; reply `DSP 0x11814ae8` | confirmed (static) |
| DSP-flash commands `e2`, `b0`–`bf` | E1.43, described from the code, never run | confirmed (static); behaviour on a radio unknown |
| 141 of 394 link fields without a meaning | E1.43 field partition | unknown |
| Latch bus framing, MSTB1 bit map, preamp/ATT bits | SM 10-2, 10-8 wiring; E1.43 `0x200b5ddc`, `0x200b63d4` (all cases traced) | confirmed (manual, static) |
| Band profiles, 35 × 24-byte records | E1.43 `0x2019ba08` | confirmed (static) |
| Frequency words, mode mapping, filter edges | E1.43 `0x200b56cc`, `0x200b1d30` | confirmed (static) |
| NB and NR laws; RX audio HPF/LPF and tone | E1.43, every level and endpoint traced | confirmed (static) |
| Squelch thresholds and the FM noise limit | E1.43 `0x20044270`, `0x2004416c` | confirmed (static) |
| S-meter interpolation over the s0/s9/s60 knots from the `0x3ec0` block | E1.43, all counts traced; `0x20006c74` | confirmed (static); refusing non-increasing knots inferred |
| Transmit chain and modulation sources | SM 3-6; E1.43 `0x2001fca8` | confirmed (manual, static) |
| Request inputs (panel, CI-V, SEND on `HSENI`, USB RTS/DTR) and the transmit sequence | SM 10-3, 10-8 nets; E1.43, all transitions traced | confirmed (manual, static); MIC PTT route and `HSENI` consumer unknown |
| IC121 outputs; wire word; software channel *n* = Ao(*n* + 1) | SM 10-2; E1.43 `0x200b5cf8`, `0x200b5c7c` (all 12 × 256 cases); R2A20169SA datasheet | confirmed (manual, datasheet, static); voltage laws unknown |
| Power reference interpolation over five knots; TUNE, thermal and AM scaling | E1.43 `0x2002044c` | confirmed (static) |
| ADC 12-bit, firmware keeps ten bits; AN3–AN5 only with F bit 5 | RZ/A1H manual §27.3.1; E1.43 `0x200b0694`, `0x200b4e68` | confirmed (manual, static) |
| Thermal steps and thresholds; eligibility; TOT clears only the panel/CI-V request | E1.43 `0x2001f9b8` (every value traced), `0x2001344c`, `0x20065aec` | confirmed (static) |
| Key speed and weight laws | E1.43, every speed run | confirmed (static); the tick period inferred |
| Tuner: SCIF7 at 444,444 bit/s to four BU2092FV; framing and relay order | SM 10-9, 10-10; E1.43 `0x200b3a4c`; [hardware.md](hardware.md#the-internal-tuner) | confirmed (manual, static); coil values and detector laws inferred |
| What drops transmit if MAIN dies | — | unknown |
| Scope register image, writes, sweep, level formula, coordinates, fixed edges | E1.43 `0x200b6dec`, `0x200b651c`, `0x200b742c`, `0x200b71f0` | confirmed (static); FPGA FFT, window and cadence unknown |
| No continuous complex I/Q reaches the ARM; the FPGA → DSP lane is a real 36 kHz IF | E1.43 lane and reply formats | confirmed (static); a hidden path unknown; I/Q in a new DSP program inferred |
| USB topology J601 → TUSB2046B → CP2102 and PCM2901 | SM 10-4 | confirmed (manual); descriptors unknown |
| McASP lane format, SSIF set-up, extraction and packing | E1.43 `0x200606ac` | confirmed (static) |
| EEPROM regions, memories, SET map, SD settings file | E1.43 mapper `0x20071208`, SET table `0x2018a6b8` | confirmed (static) |
| Updater checks and write order; no signature or downgrade guard | E1.43 `0x200247e4`, `0x200253f4`, `0x20025650`, `0x20025ae4`, `0x20024bb8`, `0x20024a60` | confirmed (static), never run here; the emulator run is on [../common/firmware/update-mechanism.md](../common/firmware/update-mechanism.md) |
| CI-V serial divisors, scan, located feature entry points | E1.43 `0x200b0788`; entry points as tabled | confirmed (static); full state machines open |
| Front link 38,461.5 baud 8N1, escape and dispatch rules; counters and touch | E1.43 `0x20036f0c`, `0x20036c8c`, `0x20017720`, `0x200640e4` | confirmed (static) |
| Display: VDC5 GR2 plane, stride and base | E1.43 | confirmed (static); single or double buffering disputed with [firmware.md](firmware.md) |
| Order of work for a replacement firmware | the contracts above | inferred |
