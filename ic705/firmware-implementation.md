# IC-705 firmware implementation reference

This is the control-contract reference for the IC-705: what the firmware writes
and reads to run the radio, at register, bit, field, timing and ordering level.
It is organised one contract per subsystem and is detailed enough to reason about
a replacement firmware. The physical parts these contracts drive are in
[hardware-reference.md](hardware-reference.md); the container, flash layout and
releases in [firmware.md](firmware.md); the image-by-processor map and SHARC
internals in [firmware-architecture.md](firmware-architecture.md); the RF and
audio chain in [signal-chain.md](signal-chain.md); CI-V transports and quirks in
[civ.md](civ.md). This page links to those rather than repeating them.

**Evidence marks.** Every non-obvious fact carries a mark: **confirmed** /
**inferred** / **unknown**, with a parenthetical source — **(radio)** measured or
read back on a real IC-705, **(manual)** from the service manual or the operating
manuals, **(static)** from study of the 705E140 firmware (its code read, or its
execution traced in isolation). This project has measured nothing on a radio
itself; the only **(radio)** marks are measurements that the **Open705** project
(replacement firmware for the IC-705, MIT, by va3bpf) reports making on its own
radio, and each says so. Other Open705 facts carry its own tag ([FW] read from
stock firmware, [SM], [VM] its emulator, [HW] its radio) and "(Open705's claim;
not independently checked)", cited as "source: Open705 (MIT), va3bpf, *file*,
commit 4fc97be". A traced routine is not a measured
response, wire timing or proof that the routine runs at boot. A later per-field
definition or explicit correction wins over an earlier reading; where two
readings disagree, both are kept (see the last section).

**Provenance.** Facts here are about the radio. Sources are firmware addresses
(global 705E140 MAIN image; the IC553 configuration flash and the STM32 sub-CPU
image shipped with it), service-manual sheets (IC-705 Service Manual Addendum
S-15707XZ-C1, May 2021), the operating manuals (Basic edition 9, Advanced edition
5, by printed page), or measurements. No firmware bytes, instruction listings,
coefficient payloads, per-unit calibration values, passwords or keys are
reproduced; a source address is a citation, not a value to copy out of the
firmware.

**Transmit material.** This reference includes the transmit control contracts
(request gate, keying sequence, modulation sources, power reference and
protection). It documents how a type-accepted amateur transceiver's firmware
controls its own transmitter, for understanding and for licensed experimental
firmware on hardware you own. It is **not** a guide to transmitting outside the
bands or limits the radio is type-accepted for; nothing here is written to defeat
band or region restriction, and the transmit-band tables and their override paths
are deliberately left out. Operate only within your licence.

**Addressing conventions.** Addresses and register offsets are hexadecimal
unless marked decimal; counts, times, lengths and SET item numbers are decimal.
Bare `0x2xxxxxxx` addresses are ARM addresses in the decoded 705E140 MAIN image,
which runs from on-chip RAM at `0x20005000` (3,558,876 bytes); they are not
offsets in the compressed slot and are valid for E1.40 only (code drifts between
releases). `flash+o` is an offset in the boot NOR IC704 (mapped at `0x18000000`);
`IC553+o` an offset in the 2 MiB configuration flash on RSPI4. SHARC, C5517
(B = byte, W = 16-bit word) and STM32 (`SUB:0x0800xxxx`) addresses are their own
domains. The IC-705 has **no** CS1/CS2 FPGA register window and no Nios mailbox:
nothing from the IC-9700's mailbox map applies. A SET item such as 0136 is
decimal, sent as two BCD bytes. Integer division truncates toward zero. Timings
derived from clocks assume the nominal P0 = 32 MHz and P1 = 64 MHz.

---

## 1. Boot and hand-over

The family boot chain is in
[../common/firmware/boot-chain.md](../common/firmware/boot-chain.md); the IC704
map in [firmware.md](firmware.md#the-boot-flash-ic704-16-mib).

**Bootstrap and loader** (**confirmed (static)**). The boot ROM (serial-flash
mode 3, READ `03`, 16 MHz flash clock) enters `0x18000000`. The bootstrap enables
PL310 standby, writes FRQCR `0x7035`, FRQCR2 `0x0001`, SYSCR3 `0x0f`, RRAMKP
`0x02`, clears SCTLR I/C/M/Z, copies `0x9bc` bytes from `flash+0x4000` to
`0x20004000`, sets SP `0x2084b000` and enters the loader at `0x20004840`. The
loader saves and clears IOKEEP (DSFR bit 15); on a POWER-key wake (DSFR bit 10) it
polls P8_7 and, if held, drives P10_3 high; it waits for flash ready, configures
SPIBSC, selects and decompresses MAIN, cleans caches, disables the MMU and
branches to MAIN reset **`0x20005060`**.

**Slot selection.** The 16 bytes at `flash+0xbf0000` equal to a fixed tag select
slot B (`flash+0x600000`); anything else selects slot A (`flash+0x10000`). Each
slot is u32 LE compressed length, u32 LE output length, LZSS. The output length
goes to the decoder unchecked: **no validation and no fallback** to the other
slot (**confirmed (static)**, traced). A replacement loader should validate and
keep an independently bootable image (**inferred**).

**MAIN start.** `0x20005060` sets stacks and AXI attributes, builds the
translation table at `0x20000000`, then the C runtime copies 8,004 bytes of
initialised data to `0x20380000` and zeroes `0x20381f44`–`0x20830e40` and
`0x2084c000`–`0x209f3380` before RTX starts (**confirmed (static)**, traced).
The on-chip RAM just above that cleared range, `0x209f4000`–`0x209fffff`, is
left untouched through at least 45 s of a card-less run and appears free
(**inferred**, emulator, 26 Dec 2026).
Everything runs in the 10 MiB on-chip RAM; there is no SDRAM.

**Radio start-up order** (`0x2007b168`, **confirmed (static)**):

1. Power flags and pins; sub-CPU driver init; set driver-enabled `0x203e1da0`;
   send the sub-CPU start token.
2. Other peers; **10 ms** of waits; drive **P10_6 (RESL, peripheral-latch reset)
   high**.
3. Sub-CPU power/control write, wait **20 ms**, collect versions (`0x201211b4`).
4. If PPR1 bit 7 (SCEN) is high: FPGA configuration `0x2011d1d4`, then SHARC boot
   `0x2011d3e0`.
5. Display/audio start and the version check `0x200799d8`; a mismatch enters
   `0x20043150` and clears `0x203e1da0`, stopping sub-CPU traffic (messages in
   [firmware.md](firmware.md#the-headers-version-fields)).

**FPGA configuration** (passive serial; **confirmed (static)**): nCONFIG P2_2
high, wait nSTATUS P2_3 high; nCONFIG low, wait nSTATUS low; RSPI4 byte mode, READ
from **`IC553+0x180008`**, nCONFIG high, wait nSTATUS high; clock 8 dummy bytes and
arm **DMAC channel 1** (registers at DMAC base `+0x40/+0x44/+0x48`) for `0x7fff8`
bytes into a discard word; poll CONF_DONE P2_7; on success stop and wait
**100 ms**. DMA finishing without CONF_DONE is failure; a software counter
(`0x20380bce`, tick unknown) also ends the loop at 30. Cleanup waits on a
background worker with no timeout.

**SHARC boot** (**confirmed (static)**): IF word `02`, 1 ms, RSPI4 32-bit mode,
READ from **`IC553+0x040008`**, release P7_5 (IF reset), 500 µs; RX ISR
`0x2011d378` (interrupt 283) and P7_6 pin ISR (interrupt 521). Each RX interrupt
writes one dummy word while P7_6 is high and the count is below `0x40000`; P7_6 low
pauses. Uninterrupted, **65,537 words = 262,148 bytes** are clocked. P7_7 is the
boot-phase flag. The stream contents are mapped in
[firmware-architecture.md](firmware-architecture.md#inside-the-sharc-loader-stream).
The C5517 boots itself from IC553; MAIN's wait for it is bounded (section 9).

**The C5517's boot mode** (**confirmed (manual)** + datasheet; mechanism **confirmed
(radio)** by the Open705 project). The DV DSP is left to boot on its own: at reset its ROM
bootloader latches the six pins **EM_A[20:15]/GP[26:21]** into BootMode[5:0] (TI TMS320C5517
data sheet SPRS727C, Table 6-33). MAIN 5/8 leaves the whole parallel EMIF bus unused — every
`EM_A`/`EM_D`/`EM_CS` pin is a no-connect — and pulls the straps through 100 kΩ: **GP[23]/EM_A[17]
and GP[25]/EM_A[19] high** (R637, R639 to 3R3V), **GP[22]/EM_A[16] and GP[24]/EM_A[18] low**
(R636, R638 to ground). GP[24] (bit 3) low rules out McSPI and the polling modes, GP[22] (bit 1)
low rules out the < 10 MHz SPI mode, so of the modes left only **BootMode[3:0] = 0101 — SPI
16-/24-bit-address serial-flash boot, SPI_CLK < 1 MHz, clock generator at input × 3** is a
working boot (the alternative with those four pins, 0100, is UART), which fixes GP[21]/EM_A[15]
(bit 0) high. BootMode[5:4] = 01 is the **12.288 MHz CLKIN group**, consistent with CLK_SEL tied
for the CLKIN source — A8 driven by the FPGA's MCLK, which Open705 measured at 12.288 MHz
(hardware-reference). In this mode the C5517 is the **SPI master**: its `RBT_CK/CS/DO/DI_DV` lines
run to the FPGA (MAIN 4/8), which bridges them to IC553's two boot tables at `IC553+0` and
`IC553+0x10000` (section 9), so the DV DSP reaches its image through the FPGA. This is the
mechanism Open705 reports (the SHARC's `DSP_PD` precondition **confirmed (radio)**, below);
what the straps select is read here from the sheet and decoded from the data sheet (IC-705
Service Manual, MAIN 5/8, PDF page 44).

**The same start-up from replacement code, on a radio** (Open705, 9–12 Dec 2026; source:
Open705 (MIT), va3bpf, `docs/ic705/DSP_BOOT.md`, `src/drivers/dsp.c`, commit 4fc97be). Open705
reproduced the sequence above step by step from its own ARM firmware, and its notes agree with
it on every register value this page gives (RSPI3 SPCMD `E70C`, SPBFCR `F2 → 32`; the READs at
`0x180008` and `0x040008`; boot word `0x02000000 | b<<7 | n<<4` with `02000030`, `02000090`,
`020000A0`). What it adds:

1. Order: pins and RSPI3 (SHARC held in reset, RESL and PSVS high) → FPGA → `02000030`, then
   **P7_14 (`DSP_PD`) low** → SHARC load → run word → the first command block → version
   requests. Without P7_14 low the SHARC never raises P7_7 after the run word (**confirmed
   (radio)**, measured on a radio by the Open705 project).
2. RSPI4 pins in function 7, RSPI3 in function 8; the wrong function on RSPI4 reads `00` and
   CONF_DONE never comes (**confirmed (radio)**, as above). CONF_DONE after 348,928 bytes; Open705
   then clocks 64 more bytes and waits 100 ms.
3. The SHARC load: P7_6 shows about 16 short low pauses, all in the first 35 KB; P7_7 falls
   about 172–174 ms after the FPGA step, after about 188 KB, long before the 262,148-byte ceiling;
   after the run word P7_7 rises within 0.4 ms. Steps 2–6 take well under a second (**confirmed
   (radio)**, as above).
4. The SHARC answers the version requests only after the first command block. Each request is
   `E000000k`, `80000000`, a pause of 0.15–0.2 ms, then two `FFFFFFFF` reads (the version, then
   the filler `10000000`), and 2 ms before the next; k in the order 2, 3, 0, 1, 4, 5. Other
   spacing lets the 32-bit frames slip by whole bytes, after which the link stays out of step.
   Replies on the radio: FPGA `30001010`, SHARC program `30601120`, data region `30001000`
   (**confirmed (radio)**, as above), agreeing with the identity records below.
5. Open705 reads stock's polling counter `0x20380bce` as a 100 ms tick, giving the 2 s SHARC
   time-out and a 3 s FPGA time-out (Open705's claim; not independently checked). That would
   make the "software counter … at 30" above 3 s.
6. A program loaded through the SHARC's own SPI (Open705's own kernel, through RSPI3 to the
   SHARC's SPIB) arrived one bit late on every word unless RSPI3 was already clocking before the
   SHARC left reset (**confirmed (radio)**, as above).

**Open705's SD-boot hook** (source: Open705 (MIT), va3bpf, `hook/README.md`, `hook/hook.S`,
`hook/hook.c`, `hook/sd.c`, `hook/fat.c`, `hook/link.ld`, `hook/make_dat.py`, `tools/mkboot.py`,
commit 4fc97be). Open705 starts a replacement program from the microSD card by patching **only
the 64 KiB bootstrap**, installed through the stock updater from a re-sealed official package
(it distributes no Icom code). The patch, which this project has not reproduced (Open705's claim;
not independently checked), but whose offsets fit the loader map above:

| Bootstrap offset | Stock | Patched |
|---|---|---|
| `0x0088` | loader copy length `0x9BC` | `0x9C4`, so 8 more bytes of loader reach RAM |
| `0x4944` (RAM `0x20004944`) | `bl 0x200045F4`, the loader's slot-select-and-decompress call | `bl 0x200049BC` |
| `0x49BC` (RAM `0x200049BC`) | erased | an 8-byte stub that loads PC with `0x18005000` |
| `0x5000`–`0xFF00` | erased | the hook (about 8 KB), run in place from flash; its variables in RAM at `0x20900000` |

The builder accepts only the stock bootstrap (by MD5; the source says "1.40/1.41", but no main
release 1.41 exists, 1.41 being the DV DSP program's version, and the bootstrap is the same in
all 24 releases, [firmware.md](firmware.md)), checks every byte it overwrites,
leaves the `0x4F00` tag and the erased tail alone, re-seals the domain MD5 and decodes the result
back to check it. The hook runs inside the loader after clocks, flash fast-read and the
deep-standby wake are handled, with interrupts masked and the loader's MMU and caches on. In
order:

1. **Only a POWER wake.** If `DSFR` bit 10 is clear (a watchdog restart after an update, or the
   restart stock does instead of deep standby while DC or USB is connected; "Shutdown and
   restart" below), it returns at once to the stock path. Open705's install notes report the
   consequence: after stock has run, a switch-on with DC or USB connected starts stock again
   even with a short press, until both are unplugged (Open705's claim; it agrees with the wake
   predicate traced here).
2. **POWER-hold escape.** It enables P8_7's input buffer (`PIBC8`) and, if POWER stays down for
   0.5 s, returns to stock. The stock loader's own wait for release is short, so after a short
   press the key is still down when the hook looks. Timing uses only the Cortex-A9 PMU cycle
   counter (divided by 64, 6,000 counts a millisecond at 384 MHz), no peripheral clock.
3. **Card detect by GPIO.** It drives P11_3 (`SDPWS`) high, waits 20 ms and samples P11_4
   (`SD_CD`) five times 1 ms apart; never low means no card and back to stock. Only then does it
   ungate SDHI0 (`STBCR12` bits 3:2), put P11_4–P11_11 in function 2 as stock does, and wait up to
   1 s for SDHI0's own card detect (the `CTOP` time is about 262 ms).
4. **Temporary MMU entry.** The loader's identity map covers flash, RAM, the SPI-flash controller
   and the `0xFCF00000` megabyte only; SDHI0 (`0xE804E000`) faults. The hook saves the translation
   table entry for `0xE8000000`, writes a 1 MiB section descriptor with the loader's peripheral
   attributes (`0xC12`: strongly ordered, execute-never), cleans the entry and invalidates the
   TLB, and puts the old entry back before leaving.
5. **SD and FAT.** Identification at 250 kHz, then 4-bit (ACMD6), high speed (CMD6) and SD_CLK
   32 MHz, as stock (falling back to 1-bit or 16 MHz); FAT16/FAT32 read-only; multi-block CMD18
   reads by programmed I/O; the file `\IC-705\BOOT.BIN`.
6. **Header.** 512 bytes, little-endian: magic `IC705SDB` (8 bytes), version 1, load address,
   image size, entry, CRC-32 (zlib polynomial) of the image, CRC-32 of the preceding 28 bytes,
   then padding. Accepted only if the size matches the file, the load address is 512-aligned and
   the image lies within `0x20010200`–`0x20800000` (above the loader, below its stack at
   `0x2084B000`), and the entry is word-aligned inside the image. The whole file is read to
   load − 512 and the image CRC checked.
7. **Hand-over.** Bootstrap vectors restored, data cache cleaned with the loader's own set/way
   routine (`0x20004730`), MMU, caches and branch prediction off, instruction cache invalidated,
   branch to the entry in ARM state with IRQ and FIQ masked. The slot stays powered and SDHI0
   initialised; every other module clock is still stopped and nothing has set up the LCD, `PWRS`
   or the backlight.
8. **Failure.** Every wait ends on a time limit and a loop count; any failure restores slot power,
   the SDHI0 clock, port 11, the MMU entry and the PMU, then tail-calls `0x200045F4` exactly as the
   loader would. While it runs, `VBAR` points at the hook's own vectors: an exception returns to
   the loader's mode and stack, cleans up and starts stock; a second exception during clean-up
   starts stock at once. A diagnostic build blinks a failure code on the POWER LED (P10_3, which
   the hook makes an output itself, because the loader drives it only while POWER is held).

On a real radio (E 1.40) a card program started, ran and switched off and on with POWER, and the
escape worked; slot power, card detect and the 20 ms settle were measured there (**confirmed
(radio)**, measured on a radio by the Open705 project). Open705's later stages keep two rules
that matter to anyone porting: its programs never use the chip watchdog, because any reset
brings up stock firmware (the hook takes the card only on a POWER wake), and they restart
themselves by copying a small trampoline to high RAM instead. Install-time risk is the
bootstrap write itself; [../common/modding/sq6emm.md](../common/modding/sq6emm.md) compares this
hook with SQ6EMM's A/B loader, which uses the same call site.

**Shutdown and restart** (**confirmed (static)**). Save transition records at
`0x20004f20/0x20004ff0`; clear `0x203e1da0`; sub-CPU teardown (idle poll, power
write, 1 ms, stop token, 10 ms, release P7_9/P7_11); stop workers. Then, if the
restart byte `0x20380736` (set by the updater) or a wake predicate is set, pulse
**P10_7 (SCRES, sub-CPU reset) low for 10 ms** and force a watchdog reset
(WRCSR `0x5a5f`, WTCNT `0x5afe`, WTCSR `0xa55f`/`0xa57f`: P0/16384, overflow
after ≈ **1.024 ms**); otherwise enter deep standby. The wake predicate samples
P7_8 (DCIN) low and P5_9 (BTDET) low; P3_9 (USB VBUS) is armed as a wake source.
RESL and SCRES are separate from the CPU supervisor's RES (**confirmed (manual)**,
MAIN 6/8 11-8b).

**Open questions.** Boot-strap package joins; full cache/DMA-coherency map; the
FPGA counter tick and bitstream length (Open705: 100 ms and 348,812 bytes, the latter
consistent with its radio's CONF_DONE count; not checked here); each component's update path; what a warm
takeover from running stock code must drain.

---

## 2. Inter-processor links

| Peer | MAIN port and sidebands | Framing |
|---|---|---|
| IC901 STM32L051 sub CPU | SCIF3 `0xe8008800` synchronous; request P7_11, ack P7_9, data-ready P5_4 | escaped `FC off data FE`, `FB` tokens |
| IC202 ADSP-21478 IF DSP / FPGA control | RSPI3 `0xe800e000`; reply-ready P7_6 | 32-bit words, MSB first |
| IC553 configuration flash | RSPI4 `0xe800e800`; P2_2/3/7, P7_5/6/7 | READ `03` + dummy clocks |
| IC602 C5517 DV DSP | RSPI0 `0xe800c800`; pending P3_8 | `L op payload FF` (section 9) |
| CC3120MOD WLAN | RSPI1 `0xe800d000`; P2_0/1/4/5 | SimpleLink (section 11) |
| HRM1016 Bluetooth | SCIF4 `0xe8009000`; P4_10/11 | `FE F1 op args FD` (section 11) |
| GSU-141A GNSS | SCIF2 `0xe8008000`; P4_14/15 | ASCII (section 10) |

There is no front-panel CPU or Nios core; keys come through the STM32, touch and
encoders straight to MAIN (**confirmed (static)**).

### MAIN ↔ sub CPU (SCIF3)

Synchronous, MAIN-clocked, nominal 2 Mbit/s = **4 µs per byte**, DMA channel 15
to FTDR; no length, checksum, sequence or reply matching (**confirmed (static)**,
MAIN `0x20120874/0x20120960/0x20120cac`, SUB `0x080040fa/0x080033c4`).

| Frame | Meaning |
|---|---|
| `FB A1 A1 FE` | start |
| `FB A2 A2 FE` | "stop" to MAIN; with its state zero the STM32 **enters its resident download receiver** (`SUB:0x080007bc`), which can hand control to SRAM |
| `FB A3 A3 FE` / `FB A4 A4 FE` | set STM32 state 1 / 2 (A3 has no E1.40 caller) |
| `FC offset data… FE` | control write, `offset + n ≤ 22` |

A data byte `≥ 0xFB` is sent as `FF, b & 0x0F`; all other bytes are literal
(**confirmed (static)**, every value traced). Status returns in the same envelope
into a **54-byte mirror** at `0x20499553`, committed only at `FE` and only for a
complete, in-range slice; anything malformed leaves the mirror unchanged, and a
partial update can leave other bytes stale.

| Mirror (decimal) | Content |
|---|---|
| 0 | status (`0x39` seen, an observation, not a bit schema or reset value) |
| 1–2, 15–30 | unknown, each byte separately |
| 3–8, 9–14 | six version/region characters each, formatted by `0x201211b4` into "1.20-E00", "1.01-E00" and checked at boot; formatting cached RAM does not prove the bytes are fresh |
| 31–50 | ten readings, `(hi & 0x7f) << 7 | (lo & 0x7f)` (10-bit ADC samples from `SUB:0x080045f4`; the 14-bit width is transport only). In report order the nets are `KI0`–`KI3` (key ladders, 31–38), `ALCL` (39/40), `VDL` (41/42, supply), `THML` (43/44, PA thermistor / policy temperature), `BTSENC_` (45/46), `VIN_` (47/48, DC-vs-battery) and `TEMP` (49/50), from `CHSELR 0xC3F3` (sections 4, 10) |
| 51, 52 bits 0–6 | fifteen key bits (section 12); 52 bit 7 = XFC, a dedicated **active-low** input on STM32 PC15 (`SUB:0x0800481c`) |
| 53 bits 0/1 | STM32 PC14 / PD2, unnamed |

The 22-byte control block (`0x20499589`) carries the backlight compare (bytes 0–1,
one big-endian u16 written by `0x201217e8`–`0x201217fc` and consumed at
`SUB:0x080049c6`, not two unrelated 8-bit channels), lamp requests in byte 2
(bit 0 green, bit 1 red, to STM32 PA11/PA12; bits 2–4 other output requests,
unresolved, so not a lamp-only byte) and eight unsigned key-ladder thresholds
(bytes 14–21, copied to STM32 RAM `0x200001a7`–`0x200001ae`). Bytes 3–13 are
**unknown** one by one; their producers are `0x201215b4`–`0x201219b0` and
`0x20121c88` (**confirmed (static)**). ACK proves the handshake only: not that all
54 status bytes are fresh, nor that any RF action completed.

| Wait (MTU0 2 MHz; MTU4 32 MHz) | Bound | On expiry |
|---|---|---|
| SCACK high before starting | 200 µs | clean up and fail |
| SCACK low after request | 16 ms start/stop, else 200 µs | clean up and fail |
| DMA/TEND | serviced at 4 µs × bytes | **no timeout**; a stuck TEND hangs |
| P5_4 low after a request | 2 ms | skip the read, keep cache |
| RX re-arm | 50 µs | re-enables reception; not an abort |

**Open705 on the same link** (13 Dec 2026; source: Open705 (MIT), va3bpf,
`docs/ic705/IO_MAP.md`, `docs/ic705/DSP.md`, `src/drivers/sublink.c`, `src/drivers/lcd.c`,
commit 4fc97be; [FW] from the STM32 image's `FC` handler `SUB:0x08003a80`, and [VM]; Open705's
claim; not independently checked unless marked):

- **Control bytes 3–13**, unknown above: 3 duplex (bit 1 shift on, bit 2 minus), 4–5 the shift in
  BCD, **6–10 the operating frequency in BCD** (the STM32 picks the band from it,
  `SUB:0x08004938`), 11 bit 0 follows transmit (stock `FC 0B 01 1F FE` on TX, `FC 0B 00 10 FE`
  back), 12–13 one-shot requests for readings: each bit asks once (`SUB:0x08003c58`), so the ALC
  reading must be re-requested; Open705 writes `1F` every 100 ms while transmitting. Byte 2's
  bits 2–4 are `TEMP_PWS` (PB2), `BT_TEST` (PH0) and `BTHOP` (PH1); clearing bit 4 switches the
  Bluetooth module off (**confirmed (radio)**, measured on a radio by the Open705 project).
- After each frequency change the STM32 sends four big-endian bytes on USART1 (`FP_CLK`/`FP_TXD`,
  synchronous, 2 Mbaud 8N1) to the FPGA (IC521) and pulses `FP_STB` (a GPIO strobe on PA10, not
  USART1_RX). Below 25 MHz the four bytes are the operating frequency in Hz (14.100 MHz →
  `00 D7 26 20`); at and above 25 MHz they split into an FPGA word `25,162,000 + (f mod 1 MHz)` and
  a PLL word `39,350,000 + f − (f mod 1 MHz)`. The DSP word `13` carries only 100 Hz units
  (section 3), so the 10 Hz and 1 Hz part reaches the hardware this way. Reading pair 39/40 is
  `ALCL`. (Open705 first reported the Hz-on-`FP_*` behaviour [VM]; the destination, framing and the
  ≥ 25 MHz split are the 705 Emulator session's reading, 27 Dec 2026 — **confirmed (static)**, with
  the example word read in the emulator.)
- **Stock's power-on frames** [VM]: `FB A4`, byte 2 = `04`, byte 12 = `3F`, `FB A3`, `FB A1`,
  byte 2 = `04`, then bytes 0–21 as one block with thresholds `E6 CC B9 8D 74 48 35 19`; at
  power-off bytes 0–2 zeroed, then `FB A3`. The STM32 starts the backlight PWM only after these
  (**confirmed (radio)**, as above). This conflicts with "A3 has no E1.40 caller" above; see the
  last section.
- **Escape** (Open705's reading of the STM32 side): `FF x` decodes as `0xF0 | x`, and Open705's
  own encoder escapes every byte ≥ `0xF0`; this page traces stock's encoder escaping only
  `0xFB`–`0xFF`. Both are consistent with the STM32 decoder; see the last section.
- **Timing on a radio:** SCIF3's TEND reads 1 until software clears it, so a sender that does not
  clear it first sends nothing; and after dropping `SCTXD` to fetch, waiting 1 ms before clocking
  was needed, clocking at once lost bits (**confirmed (radio)**, as above).

There is no inter-byte timeout: a truncated status frame can block a reader
forever (**confirmed (static)**). The four bounds above are separate waits, not
one long timeout. The idle wait in warm shutdown is unbounded, and a status
request that fails still returns the cached mirror. The data escape is encoded by
`0x2012081c`/`0x20120874`; `FC` starts (or restarts) collection and the offset
byte is literal.

### MAIN ↔ IF DSP (RSPI3)

Four bytes MSB first per word, SPE (`SPCR 0xe8 → 0x08`) framing the word; when
P7_6 is set MAIN clocks `FF FF FF FF` to read one; `0x80000000` is the idle poll.
A completed write is not an acknowledgement (**confirmed (static)**, `0x20118e00`).
The SHARC dispatches on bits 31:24 through a 256-entry table (DM
`0x0b2afa`–`0x0b2bfa`): **38 opcodes** live, served by 37 distinct handlers, and
218 entries return at once (**confirmed (static)**); handler addresses are in
[firmware-architecture.md](firmware-architecture.md#sharc-control-and-dma-landmarks).

| Op | Role | Op | Role |
|---|---|---|---|
| `00` | state; bit 23 = transmitting (mutes RX) | `24`/`25` | NB / manual notch |
| `01` | RX route; bit 11 speaker gate, bit 13 AF/IF | `30`/`31` | scope control / compensation |
| `02` | boot control | `40`–`43` | tone, cut, RTTY, CW pitch |
| `11` | mode offset | `46` | NR level |
| `12` | scope displacement (signed Hz) | `50` | AF (three bytes) |
| `13` | RX frequency / 100 Hz | `58` | microphone-gain drive |
| `20`/`21` | filter edges / width | `80` | idle poll |
| `22`/`23` | demodulator mode / RF gain + AGC | `E0` | identity request |

Fields of `10 27 44 45 47 48 51 52 57 59 61 62 6B 70 71` are **unknown**. Word
`02` bits 5:4 are a two-bit selector and bit 7 a flag (`0x20119520`); `12`'s
24-bit displacement must be sign-extended before arithmetic; `13` is unsigned
(**confirmed (static)**).

MAIN keeps 27 cached words (desired `0x204987c0`, shadow `+0x6c`; opcodes `00 01
02 11 13 20 22 23 24 25 27 40 41 42 43 44 45 46 50 51 52 57 58 59 61 62 71`) and
sends a word only when it differs from the shadow, in that order; `45` goes on a
pending flag, `00` has a bit-9 special case, `22` may be preceded by a family
notice. Words enter a **74-entry ring** at `0x204988e0` with no full-ring check
(**confirmed (static)**). The cache is filled by `0x2011af08` before anything is
sent; the initial payloads of `01`, `02`, `23` and `40` are non-zero, so a
replacement that starts from an all-zero cache loses the stock start state. These
are software start values, not SHARC reset values or operating defaults
(**confirmed (static)**). Replies: identity `E0000000 | (record&3)<<1 | half` →
three ASCII digits ("306", "300", "300" in E1.40), polled up to 18 times with no
time bound (each attempt contains busy spins with no bound, so 18 attempts is not
a wall-time limit); meter class `0x10000000 | raw10 << 16`, published by
`0x2011e024`, in counts that are not dBm without band calibration. Other reply
classes, queue overflow and late-reply handling are **unknown**; they join MAIN
`0x201195b0` with the SHARC reply code.

**Reading the IF DSP on a radio** (Open705, 10 Dec 2026; source: Open705 (MIT), va3bpf,
`docs/ic705/DSP.md` "Status", `src/drivers/radio.c`, commit 4fc97be). Open705 decodes stock's
RSPI3 state machine (`0x20118E68`, paced by MTU2 channel 4 at P0φ: 160, 960 and 5,344 ticks,
about 5, 29 and 160 µs) [FW]: a queued command is **dropped** if P7_6 is high when its turn comes;
a word is read only after an `80000000` poll or while a frame continues; types 1, 2, 8 and F end
a frame; and after a frame's last word, if P7_6 is still high, stock leaves the SHARC alone for
about 160 µs. On the radio, reading whenever P7_6 was high shifted replies by whole bytes and then
**stopped the SHARC** (and its audio) after anywhere from 17 to about 12,600 words; following
stock's rules exactly gave 10,490 words in 100 s with none missed, and nine warm restarts in a
row with every version tag (**confirmed (radio)**, measured on a radio by the Open705 project).
The S-meter rides in bits 25..16 of type 1/9 words; about `0x100` is S9 (Open705's claim).
More word meanings from Open705's emulator runs (each [VM], Open705's claim; not independently
checked), adding to the role table above: `27` is a gain correction that follows "preamp in"
(`37` HF preamp, `4A` preamp off or ATT, `41` on 430 MHz), not the switch itself; `44` carries the
key beep (`44640000` then `44000000`, 36 ms apart); `51` and `52` are the USB AF output level and
the Bluetooth-headset AF level, laid out like `50`; `40` bits `0x50` of its second byte follow the
speech compressor; `01 84 xx 51` / `…50` bracket a reconfiguration as an audio mute; `23` carries
RF gain in its third byte and AGC in its fourth, and the SHARC turns the RF gain into a 6-bit
0.5 dB attenuator on its own SPI plus a 30 dB pad. The filter, frequency, mode, NB and NR
encodings Open705 gives agree with section 3.

**Open questions.** The STM32 application (control bytes 3–13 (see Open705 above), status bytes 1–2
and 15–30, RF/PA outputs, watchdog, link-loss behaviour) and the sensor-to-net map
of readings 0–4; most SHARC payloads and latencies; reply classes and queue
overflow; measured link timing.

---

## 3. Receive chain control words

Below 25 MHz the radio samples RF directly; 25–200 and 400–470 MHz are converted
to a 38.85 MHz IF (**confirmed (manual)**, Basic 11-2; chain in
[signal-chain.md](signal-chain.md#receive)).

**RF profile.** `0x2011f708` chooses one of six profiles from frontend descriptor
d, preamp p (`0x203e1ec9`), an eligibility bit and a bypass flag: profile 0
(d ≤ 24) or 3 (d ≥ 25) when the preamp is off or ineligible; otherwise p (1 or 2)
for d ≤ 24, 4 for d = 25–27, 5 for d = 28. Each profile sets latch L
(`0x20380b7c`) byte 0 bits 7:4 to `00/c0/a0/10/10/10`, byte 1 bit 0 and byte 5
bits 4:3, preserving the rest (**confirmed (static)**, traced). `0x203e1eca` is the
likely attenuator flag (polarity **unknown**). Descriptors are 24-byte records at
`0x20307a9c`; `+0x14` picks one of four meter groups (lower bounds 0, 25.0, 74.8,
400 MHz).

**Descriptor choice** (`0x20102ba0`, **confirmed (static)**, traced at every
boundary ±1 Hz and at 0 and `0xffffffff`). There are **29 descriptors (0–28)**.
The classifier returns the last descriptor whose lower bound is ≤ the unsigned
frequency in Hz, saturating at 0 and 28. It is a classifier, **not** a frequency
validator: the 200–400 MHz gap, frequencies below 30 kHz and above 470 MHz all
classify to some descriptor.

**Latch composition** (`0x2011b1a4`, **confirmed (static)**, traced over both
active slots, all 29 descriptors, every combination of the three flags and
all-zero/all-ones latch starting states). D is the active descriptor (selected by
`0x20380b98` from `0x203e1b30 + 16·slot + 0x2e3`), O the descriptor selected by
`0x20380b97`, W byte 11 of the active working-slot record at `0x20498ec0`; T is
`0x20380b95` bit 4, B is `0x203e1e29 ≠ 0`, A is `0x203e1eca ≠ 0`; R[x,k] is byte k
of descriptor x.

| Latch byte | Contribution |
|---|---|
| 4 | T = 0: R[D,0b]; T = 1: (R[D,0b] & `39`) \| R[D,0a] |
| 3 | (R[O,0e] & `3f`) \| (R[D,0d] bit 0 → bit 6) \| (R[W,0c] bit 0 → bit 7) |
| 2 | start from R[D,10]; B clears bits 7:6; otherwise T or A replaces bit 6 from R[D,0f], and T also bit 7 |
| 1 | keep bit 0, OR R[D,11] |
| 5 | keep bits 4:0, OR R[D,12] if T, else R[D,13] |
| 0, 6, 7 | untouched here; other builders own them |

T's physical meaning is not established, and the byte values identify no relay
or polarity.

**Latch serializer.** `0x2011ec88` emits DMA words for GPIO **PSR6**
(`0xfcfe3118`), bits **LSB first** per byte: per bit `0x00030000 | bit` then
`0x00020002`; after the bits `0x00030000` and the group strobe pulse on P6 pin
2/5/3/6 for groups 0–3. A transfer is `2N + 3` words; group 0 is 40 bits (L+0),
group 1 24 bits (L+5), groups 2/3 12-bit records (**confirmed (static)**). The
strobes are RFSTB, PASTB, DMSTB, DPSTB with shared MDAT/MCK and output-enable RESL;
the PASTB chain (three MC74HC4094 on PA-A) drives filter, preamp **and transmit**
switches (**confirmed (manual)**, MAIN 6/8, PA-A 1/3). The latches therefore also
control transmit state; writing them is never receive-only.

**What the latch bits do, and the relay pulses** (Open705, 9–10 Dec 2026; source: Open705
(MIT), va3bpf, `docs/ic705/DSP.md` "Port 6 serial outputs", `src/drivers/radio.c`,
`src/drivers/rf.c`, commit 4fc97be). Open705 confirms the serializer above at the pins (LSB first,
byte 0 first; a DAC strobe held low as a chip select for its 12-bit record, the latch strobes
pulsed after their frame; queue of 74 entries) and reads the bits from every band record and
front-end state in its emulator [VM]; the meanings are on
[hardware-reference.md](hardware-reference.md#the-serial-latch-control-bus). The point a
replacement must not miss: **the 24-bit PA-A frame drives latching relays, and stock pulses their
set and reset coils on top of the resting value at every filter change** (old reset 4.5 ms, old
reset plus new set 7 ms, new set 4.5 ms; longer sequences when crossing between HF and V/UHF; at
power-on `02 55 55` then zero 30 ms later). Writing only the resting values leaves no HF low-pass
filter in circuit, so HF receive is dead (**confirmed (radio)**, measured on a radio by the
Open705 project). Transmit uses one more latching relay, pulsed from byte 1 ([VM]). The DAC frames
carry channel + 1 in their address field, so stock's "channel 1" on the wire is the first channel
(transmit drive). V/UHF tracking-filter voltages (DAC 2 ch2/ch3) and PA bias (DAC 2 ch0/ch1) come
from per-radio EEPROM calibration (section 4), and a value far from the radio's own leaves the
receiver deaf (**confirmed (radio)**, as above).

**Frequency split.** Word `13` tunes the DSP in 100 Hz steps, and a dial step inside the same
100 Hz sends nothing to the DSP or the latches; the full frequency goes to the STM32 as BCD
(control bytes 6–10), which passes it in Hz on its `FP_*` USART (section 2) ([VM], [FW
`0x2011A294`]; Open705's claim; not independently checked). The `REFV` TCXO trim is **PWM1G** on
P8_14 (function 6; correcting Open705's "PWM2G") from a per-radio EEPROM value; driven as a fixed
GPIO level the radio is off by −9 or +6 ppm (**confirmed (radio)**, as above; register details on
[hardware-reference.md](hardware-reference.md#clocks)).

**Retune.** `0x2011d8c8` compares the request with working slots at `0x20498ec0`
and sets dirty bits (`0x8000` Hz, `0x2000` descriptor, `0x4000` mode/data, `0x1000`
RIT, `0x0800`/`0x0400` RTTY shift/mark); `0x2011b074` rebuilds DSP words and
`0x2011b538` the latches. Ordering against mute, lock and relay settling is
**unknown**.

**Modes.** Internal MAIN numbers and SHARC cases (word `22` bits 15:8)
(**confirmed (static)**): LSB 0/1, USB 1/0, CW 2/2, CW-R 3/3, RTTY 4/4, RTTY-R
5/5, AM 6/10, FM 7/12 (FIL2/3: 11), WFM 8/15 (receive-only), DV 9/16. NB and notch
apply to SSB/CW/RTTY/AM, AN to SSB/AM/FM, NR to all.

**Words** (R = `0x203e1ea6` receive record, A = `0x203e1e54`; **confirmed
(static)**, formulas traced over their ranges):

| Word | Construction |
|---|---|
| `00` | bit 14 NB, 13 NR, 12 AN, 6 MN, 8 AGC on; other bits shared |
| `11` | low 13 bits: CW +pitch, CW-R −pitch, RTTY +mark, RTTY-R −(mark+shift) |
| `13` | `0x13000000 | floor(Hz/100)` (24 bits); 14,100,099 and 14,100,000 Hz both give `130226c8` |
| `20` | `a = trunc((max(lo,−8000)+8000)/25) & 511`, `b = trunc(min(hi,8000)/25) & 511`; `0x20000000 | shape<<23 | canon<<22 | a<<9 | b` |
| `21` | SSB/CW/RTTY: `floor(width/50) & 63 | shape<<10 | canon<<9 | (trunc(shift/5) & 8191)<<11`; FM/DV: width field `(trunc((width−500)/500)+10) & 63` |
| `23` | `g<<8 | (a ? (a−1) & 15 : 0)`, g = RF index, a = AGC index; AGC OFF is `00` bit 8 clear, not a zero nibble |
| `24` | NB: low byte `R+1a`, middle `R+1b`, bits 19:16 `R+1c` |
| `25` | centre 300 (SSB/RTTY), pitch/5 (CW) or 4; step ±4 (±8 AM); `q = centre + step·(max(p,1)−128)`; sign bit 23, width `(2−w)` bits 17:16, `|q|` bits 9:0 |
| `43` | bits 14:8 = `trunc((pitch−300)/5)` |
| `46` | NR level, low 4 bits (kept when NR is disabled) |
| `50` | `R[0x49]<<16 | A[0x45]<<8 | AF index`: three independent bytes |

Twin PBT and width reach `R+2c/2e/30/32`; that mapping is **unknown**. The width
fields are selectors, not coefficients.

**IF width index** (`1A 03`, `0x200200e0`, **confirmed (static)**, every mode
family, FIL slot and DATA group). Groups: SSB 0 (DATA 1), CW 2, RTTY 3, AM 4;
maximum index 40, 40, 31, 49 for SSB, CW, RTTY, AM. Index 0–9 is
`50·(index+1)` Hz, higher SSB/CW/RTTY indices `100·(index−4)` Hz, AM
`200·(index+1)` Hz. The index is stored at `0x203e84bf + 0xd0 + 3·group + FIL`,
both PBT bytes (`+0xe7 + 6·group + 2·FIL` and the next) are zeroed through
`0x20072174`, the derived width is rebuilt at `0x203e213e + 44·context`
(`0x20072378`), and a rebuild and redraw follow. Writes and reads need width
capability exactly 1; FM, WFM and DV normally have capability 0 and are fixed.

**Receive controls over CI-V** (**confirmed (static)**, every value traced; all
set rebuild and redraw flags on acceptance; "state 2" is a selected-context
state that refuses):

| Command | Store and contract |
|---|---|
| `14 06` NR level | 0–255 to `0x203eb12d` via `0x20115c1c`, kept as `v>>4` (0–15); the reader `0x200251a8` returns `8 + 16·(v>>4)`, so 8…248, not an exact echo |
| `14 12` NB level | 0–255 to `0x203eb12a` (the same byte as SET 0356), round-trips unchanged |
| `14 0D` notch position | 0–255 to `0x203eb12f`, round-trips; knob codes, not calibrated Hz |
| `16 22` NB on | 0/1 to `0x203e84c1`; refused in state 2; level kept |
| `16 40` NR on | 0/1; **not** gated by state 2. Ordinary byte `0x203e84c2`; where `0x203ebc2b + context ≠ 0` the per-context byte `0x203ea5c6 + context` is used instead, and the reader follows the same choice |
| `16 41` AN / `16 48` MN | one shared selector `0x203eb12e`: 0 off, 1 AN, 2 MN. ON replaces the other type; OFF clears only the type named; > 1 or state 2 refuses |
| `16 57` MN width | wide/mid/narrow 0/1/2 at `0x203eb130 + group`, SSB/CW/RTTY/AM only; > 2 refuses |
| `16 12` AGC preset | wire 1/2/3 stored 0/1/2 at `0x2038071a + context`; modes 7–10 accept FAST only; 0 and > 3 refuse |
| `1A 04` AGC time | BCD index 0–13 at `0x203e84bf + 0x10f + 3·group + preset`; fixed groups 4–7 refuse. Index 0 is OFF but does not replace word `00`'s AGC-enable bit; the index is not seconds |

AGC labels and defaults are in the Basic manual (4-3), filter defaults 4-5
(**confirmed (manual)**). No attack, hang or decay law follows from the index.

**S-meter.** `0x200b45cc` interpolates the 10-bit detector against three knots
`s0 < s9 < s60` from calibration base `0x203ebd97 + 6·group` onto 0 / 8191 / 16383
(S0 / S9 / S9+60): below s0 → 0; then linear in two segments, with **no upper
clamp**; presentation caps at 17,293 (**confirmed (static)**). These are not CI-V
`15 02` values or dBm. A replacement should refuse non-increasing knots rather than
invent calibration (**inferred**).

**Squelch.** 30–50 % of the control is noise squelch (FM/DV/air AM), 50–100 %
S-meter squelch (**confirmed (manual)**, Basic 3-8); the gate decision is
`0x2011b5dc`, thresholds **unknown**.

**Open questions.** The individual descriptor bounds and the
descriptor → filter map (frequency → descriptor is answered above); latch
polarities and bit-to-pin truth; retune ordering against mute, lock and settling; ADC and FPGA rates; every SHARC law (filters, AGC, NB, NR, notch,
AF, squelch); calibration storage and defaults.

---

## 4. Transmit sequence, gates and protection

### Request gate and eligibility

`0x2007f448(on, origin)` changes only request bit 5 of `0x203806f4` (operating TX
is bit 7) and returns 1 if accepted; OFF always succeeds. ON passes `0x201093d8`,
which refuses in order (**confirmed (static)**, traced): thermal inhibit
(`0x203806f5` bit 3), sensor fault (`0x203806f6` bit 0) or the source/power-state
predicate — a special DV state skips this first group (policy **unknown**); PTT
Lock (`0x203eaa93`); time-out expired (`0x203809a8 = 2`); auxiliary inhibit
(`0x2038077c`); busy byte `0x203ebc2c`; DV readiness. Acceptance is not proof of
sequencing, bias or modulation.

Eligibility `0x2002eae8` (1 = inhibited), rechecked while keying, refuses a blank
channel, protection bits (`0x203806f5 & 0x48`, `0x203806f6 & 1`), source/power,
other-operation and **tuner-busy** states, and WFM. It then resolves the **actual
transmit frequency** (`0x201032c0`: operating record `0x203ebc2e + 73·context`,
split and duplex applied) and requires it to lie in the radio's transmit-band
table for its destination; the table contents and exceptions are not documented
here (**confirmed (static)**).

### Key and unkey

Merger `0x201095f8`, time-out `0x2010a904`, dispatcher `0x20109f58` choosing an
OFF or ON callback per phase (table `0x2030bb34`). Phase `0x203809a0`, flags
`0x203809a1`, timer `0x20401f70` (reset on each phase change), ready latch
`0x203809a4`. B = inhibited or `0x203e1eaf ≠ 0`; t = ticks; D = TX-delay addition;
S = DSP release selector `0x203e1e6d` (0/1/2 from DSP status, **not** the BK-IN
menu value). Traced for all modes, delays and selectors (**confirmed (static)**):

| Phase / flags | Request released | Request held |
|---|---|---|
| 0 / `40` | stay | → 1 |
| 1 / `80` | → 7 | latch at t ≥ 7; latched and !B → 2 |
| 2 / `b0` | → 7 | B → 1; t ≥ 7 + D → 3 |
| 3 / `be` (TX) | B → 7; S 0/1/2 → 6/5/4 | B → 1 |
| 4 / `bc` | B → 7; S 0 → 6, 1 → 5, 2 and t ≥ 40 → 5 | B → 1, else 3 |
| 5 / `b0` | B or t ≥ 4 → 7 | B → 1, else 3 |
| 6 / `b0` | B or t ≥ 10 → 7 | B → 1, else 3 |
| 7 / `00` | t ≥ 7 → 0 | → 1 |

A change in flag bit 7 sets operating bit 7 and refreshes UI/audio; hardware
service `0x2011e22c` then rebuilds latches, DSP words, sub-CPU deltas and the power
reference. Release is not key-down reversed, and re-keying in 4–6 returns to 3.
**Tick:** MTU4 interrupts every 250 µs and the timer advances every second one,
so **500 µs per tick**; the u8 timer does not saturate. TX Delay (SET 0038–0042)
adds D = 0/6/16/26/36/46 ticks, giving phase 1 + 2 waits of 7/10/15/20/25/30 ms,
matching the menu labels. These are scheduled waits, not a guaranteed SEND-to-RF
delay.

### Sources

Inputs are MIC, USB audio (PCM2901E), WLAN and Bluetooth; there is no ACC socket.
DATA OFF MOD (SET 0118, default MIC+USB) and DATA MOD (SET 0119, default USB)
select masks `01/04/05/08` (MIC bit 0, USB bit 2, LAN bit 3; see
[signal-chain.md](signal-chain.md#transmit) for the Bluetooth substitution)
(**confirmed (static)**). USB and WLAN MOD level (SET 0116/0117) use the same knot
table as USB output level (section 6). Microphone gain drives DSP word `58`; in CW
no `58` is sent.

### Thermal, supply and power

Of the ten sub-CPU readings, `0x203e1dce` is the supply input and `0x203e1dd0` the
temperature input; MAIN caches them with **no age check**. Thermal policy
`0x20060788` runs about once a second (**confirmed (static)**, traced): raw ≥ 531
sets **reduced power** (`0x203806f5` bit 5, cleared on cooling at ≤ 371); raw ≥ 598
sets **TX inhibit** (bit 3, cleared at ≤ 531); raw ≤ 6 or ≥ 983 sets **sensor
fault** (cleared only while not transmitting). At an exact threshold while cooling
the previous grade applies. A new inhibit or fault forces the request off. No
Celsius law is known; an output at `0x203e1e5d` (0–124) has an unknown consumer.

**Ceiling.** Max TX Power on battery (SET 0036) and DC (SET 0037) select 5 / 10 /
25 / 50 / 100 % of 10 W, codes `ceil(255·pct/100)` = 13 / 26 / 64 / 128 / 255
(100 % on DC only); an unknown source picks the lowest (**confirmed (static)**).
Rated output is 10 W on 13.8 V DC, 5 W on battery, AM 2.5 / 1.25 W
(**confirmed (manual)**, Basic 12-2).

**Reference** `0x200626f4` (**confirmed (static)**): start from the supply-limited
working byte `0x20380709` (request `0x203e1e55`, see
[firmware.md](firmware.md#memory-map-fragments-e140)); force zero on
inhibit/fault/source; tuner branches substitute a per-group value; scale on thermal
reduction; interpolate seven per-group calibration knots at 0, 3, 13, 26, 64, 128,
255; limit; apply supply foldback (`0x200625a8`; the supply filter accepts falls at
once and rises only beyond +20 counts); slew one code per call; scale AM; store
`0x203e1b7e` for `0x2011b974`. A second parameter comes from `0x20062a18`. These
are codes, not watts; RF POWER reaches the PA through serial DAC channel 1 (APC).
The service manual shows ICCV/DAIV/DRIV/POCV DAC outputs, a TLV9002 network
joining FORL/REFL/IOP to ALC/APC, detectors, THML and the BQ25703A
(**confirmed (manual)**, MAIN 1/8, 7/8, PA-A). The firmware gate does not compare
SWR or drain current; whether any software trip exists elsewhere is **unknown**.

### Timers, CW, VOX, tuner

**TOT** (SET 0043): off, 180/300/600/1200/1800 s (default 300); elapsed =
`u16[0x20402076]/10` s; warnings in the last 10 s; expiry forces the request off
and blocks ON until released (**confirmed (static)**). **CW:** element
`T = floor(102000/(255 + 7·speed))`, WPM `floor(2400/T)` (6–48), dash
`floor(weight·T/10)`, weight 28–45 (**confirmed (static)**); T behaves as half
milliseconds (**inferred**). BK-IN off gives sidetone without RF; semi break-in
holds TX for its delay; full break-in returns between elements (**confirmed
(manual)**). **Keyer settings** (**confirmed (static)**): `0x2006037c` writes the
dash length `0x2038024c = floor(dot·ratio/10) mod 65536` from the dot length at
`0x2038024a` (ratio SET 0252, 28–45, default 30); `0x2005fc10` compares the repeat
counter with 10 × the saved seconds (SET 0251, 1–60 s, default 2); `0x2005fc30`
swaps paddle bits 6/7 for reversed paddles (SET 0254) and branches on key type
(SET 0255: 0–2, default 2, Paddle); `0x2005fd50`/`0x2005fd68` select key type and
microphone-key handling (SET 0256, default off). Rise time SET 0253 (0–3, default
1 = 4 ms) applies through `0x200fd60c`. Sidetone level SET 0249 (0–255, default
128 = 50 %) and limit SET 0250 (default on) apply through `0x200fd748`, which
calls `0x2000e9d8` and requests a receive rebuild (`0x203e1b78 = 1`); the mixer
arithmetic is **unknown**. Contest number style SET 0246 (0–4) and counter
trigger SET 0247 (1–8, default 2) are stored for later use. VOX thresholds, the
keyer truth table and memory expansion are **unknown**. **Tuner:**
the AH-705 tunes at 5 W; PTT Start retunes after > 0.5 % (1.8–10 MHz) or > 1 %
(14–50 MHz) moves (**confirmed (manual)**, Basic 14-1); state machine
`0x2010c5c4`–`0x2010cfb8`, protocol **unknown**. SEND goes low on TX per band
(SET 0120–0124).

### If MAIN dies

**Unknown.** Gate, TOT, thermal policy and queued OFF all need MAIN; sub-CPU
transfers can hang; a watchdog reset does not by itself prove PA bias, drive or the
port-6 latches go inactive. A replacement must hold transmit authorisation false
during start-up, missing calibration, stale sensors, invalid band, fault and peer
failure, with an independent bounded dekey that fails closed (**inferred**,
requirement).

**Calibration records and transmit from replacement code** (Open705, 11–13 Dec 2026; source:
Open705 (MIT), va3bpf, `docs/ic705/DSP.md` "Transmit meters" and "Transmit from our SHARC
program", `src/drivers/radio.c`, commit 4fc97be). Open705 locates the calibration this page left
**unknown** ([FW], read back on its radio; Open705's claim; not independently checked), all in
the EEPROM's top kilobyte and copied to RAM at `0x203EBD97`, per band group (HF, 50, 70, VHF,
UHF): `0x3FD00` S-meter knots (agreeing with the S-meter base above), `0x3FD18` a Po table,
`0x3FD5E` eight drive values per group for DAC 1 ch0, `0x3FD87` two ALC words per group (meter =
(ALCL − A) · 8191 / (B − A)), `0x3FDA5` four SWR words per group (forward and reflected on 50 Ω and
on a 2:1 load, from which stock computes |Γ|), `0x3FE0C` receive gain, `0x3FE24` PA bias (`FIDV`
×5 then `DIDV` ×5), `0x3FE7E` tracking-filter points. Meter routines: jump table `0x200B5C08`
(SWR index 3, ALC 4). With its own SHARC program, stock's PA set-up and these values, Open705
measured 1.15 W and 0.62 A drain current at RF POWER 10 % in FM on 438.5 MHz into a dummy load,
the same as stock's SHARC; the RF follows the transmit I/Q level linearly to about 0.03 of full
scale and the radio's ALC holds it above that (**confirmed (radio)**, measured on a radio by the
Open705 project). Microphone PTT P5_5 is high while pressed ([SM], [HW]). Stock's own transmit word sequence, from its emulator
[VM]: `02` word + bit 12; 35 ms; P5_0 `TRAS` high; 4 ms; `RXS`/`VRXS`/`URXS` low; `00` with RX off;
`45800000`; STM32 byte 11; the transmit latch frame; P4_9 `SCTXS` high; 2 ms; `00` with the TX bit.
Off is the reverse.

**Open questions.** The source-merger truth table; SHARC transmit processing and
ALC; all calibration groups and units (located by Open705, above; units still open); thermistor law; tuner protocol;
independent dekey.

---

## 5. Scope, audio streams and I/Q

**CPU audio.** SSIF0/3/5 are slaves to the DSP clocks: two 32-bit slots, signed
24-bit data in bits 31:8, nominal **48 kframe/s** (SSIWS0 on P2_9). Read
`signed32(slot) >> 8`; scope words carry class bits and are not audio. Reset
`0x200feda8` writes SSICR `0x002b0030`, SSIFCR `0xc3`; `0x200ff160` waits up to
1 ms for P2_9 edges before starting DMA (**confirmed (static)**).

| DMAC | Register | Use | Halves (288 B = 36 frames = 750 µs) |
|---|---|---|---|
| 3 | SSIF0 RDR `0xe820b01c` | receive / recorder AF | `0x20400800`, `0x20400920` |
| 4 | SSIF0 TDR `0xe820b018` | MAIN → DSP modulation/playback | `0x20400a40`, `0x20400b60` |
| 8 | SSIF3 RDR `0xe820c81c` | L: RTTY/audio spectrum; R: RF scope | `0x20400c80`, `0x20400da0` |
| 12 | SSIF5 RDR `0xe820d81c` | LAN AF or IF | `0x20400ec0`, `0x20400fe0` |

**Scope transport** (`0x201204d8`, **confirmed (static)**, traced). 36 right-slot
words per DMA block; only word 0 is classified. Header: bits 31:30 `01`, 19:16
configuration tag (must match the low nibble of `0x204994ce`), 15:8 first data
index. Data: bits 31:30 `10`, two unsigned 9-bit levels at 16:8 and 25:17. A row is
238 words → 475 pixels, normally seven blocks (counts 35, 71 … 238); a wrong class
aborts it. Completion converts the row and bumps the high nibble of `0x204994ce`.
**Level:** `pixel = clamp(v + floor(R/5) − 80, 0, 160)` with REF R = 0–400
(−20…+20 dB); relative counts, no dBm origin.

**Scope commands** `12`, `30`, `31`, sent in that order by `0x2011f8e8`:

| Field | Meaning |
|---|---|
| `12` [23:0] | signed displacement in Hz (CENTER ±1500 Hz for LSB/USB; FIXED: centre − dial − correction) |
| `30` [23:20] / [17:8] | tag / full width W kHz, **10 bits**, `W = floor(2H/1000)` |
| `30` [7] [6] [4:3] [2] [1] [0] | route flag, VBW bit, speed FAST/MID/SLOW, restart, off, HOLD |
| `31` [8:0] / [15:9] / [16] | `D = floor(1536/W)` / 7-bit compensation / D = 1 |

Spans ±2.5…±500 kHz give W = 5…1000 and D = 307…1. Averaging, hold and waterfall
are computed on the ARM; their algorithms are **unknown**.

**Scope settings** (**confirmed (static)**; default is the descriptor's UI
Default value). Stored for a later consumer, with only a redraw request: VBW SET
0177 (0–1, default 0), averaging 0178 (0–3, 0), trace style 0179 (0–1, 0),
waterfall on 0183 (default 1), expanded height 0185 (0–2, 1), peak contrast 0186
(0–7, 7), auto-hide marker 0187 (default 1), audio-FFT trace 0239 and waterfall
0241 (default 1). With a callback: CENTER style 0175 (0–2, `0x200fd644`; when
`0x200e9d2c` selects CENTER it clears `0x203807ae` bit 6 and calls `0x200e9e1c`);
fixed-mode marker 0176 (`0x200fd670` → `0x200ea66c` in FIX); waterfall speed 0184
(0–2, default 1; `0x200fd68c` clears both history counters `0x203ed94f` and
`0x203fab0f`). Rendering, timebase and marker geometry remain **unknown**.

**Remote scope subscription `27 11`** (`0x2002353c`, **confirmed (static)**):
accepts 0/1 only outside state 2 and only from parser source class
`0x203800c9` = 1 or 2. Class 1 stores the requesting controller `0x203892d8` to
`0x20388778` and the enable at `0x20388777`; class 2 the controller at
`0x203800cb` and enable at `0x20388984`. The reader `0x200280d4` returns that
class's flag, otherwise 0; a refusal leaves both subscriptions untouched. Which
USB and LAN paths map to which class, and the pacing of delivery, are **unknown**.
**`27 12` / `27 13`** (`0x200235b8`/`0x200235f4`) accept only 0, and their
readers always return 0 (Main, Single): there is no dual scope.

**I/Q.** **No continuous CPU-readable stock complex-I/Q interface has been
found**: SSIF0/5 carry audio or a 12 kHz real IF, SSIF3 right carries display
levels without phase, and USB IF is mono real through an analogue codec
(**confirmed (static)** per stream; a hidden path is **unknown**).

**Behind the SHARC there is I/Q** (Open705, 10–13 Dec 2026; source: Open705 (MIT), va3bpf,
`docs/ic705/DSP.md` "The main receiver's IQ", "Band scope", "Links between the ARM and the
SHARC", `src/dsp/scope.c`, `src/drivers/scope_rx.c`, commit 4fc97be). With its own SHARC program
Open705 captured what the FPGA delivers (**confirmed (radio)**, measured on a radio by the Open705
project):

- **SPORT4A: the main receiver as complex baseband**, 48,000 samples a second, slot 0 I and slot 1
  Q, 24-bit left-justified, centred on the tuned frequency and about ±12 kHz flat. **The spectrum
  is mirrored**: I + jQ puts a station above the tuned frequency at a negative frequency, so
  I − jQ is the true baseband. Noise was about −62 dBFS on 40 m.
- **SPORT4B in WFM**: slot 0 the FPGA's own wide-FM demodulation at 48 kHz, flat to about 15 kHz
  with the 19 kHz pilot and nothing above 20 kHz (mono only, no RDS); slot 1 bursts.
- **SPORT3A: the band-scope samples**, blocks of 1,024 complex samples every 1,600 frames
  (33.3 ms), decimated to 1,536 kHz / f with f = 1536 / span, as this page's `31` word says.
- **SPORT2A, transmit**: the same complex 48 kHz format to the FPGA, also mirrored (send the
  conjugate).

So stock does not forward I/Q to the CPU, but a replacement SHARC program can: Open705 copies
SPORT4A to SPORT6A, which reaches the CPU's SSIF5 (`DCX_LAN`) at 96,000 words a second, and
feeds audio back on SSIF0 transmit (`DCR_PLAY`, DAI P09 → SPORT5B); the round trip through the
SHARC measured 4.78 ms, almost all of it the SHARC program's own output buffering. Stock's SRU
already routes DAI P09 to SPORT5B.

**Scope on the radio** (**confirmed (radio)**, as above, unless tagged): the header and data
layout above are right (36 header words counting down, 238 data words of two 9-bit bins, 475 bins
lowest frequency first), at 30 sweeps a second; the first sweep of a new span arrives about 60 ms
after the words (175 ms at ±5 kHz, 260 ms at ±2.5 kHz); a `30` span field above 1,023 kHz spills
into the tag and the SHARC sends no sweeps until it is restarted. SSIF3 needs SCUX `SSICTRL =
0x4101` (shared clocks), and the DMAC clears `REN` at each half switch, so the handler must set it
again ([FW `0x20100030`]). RSPI2 is not the scope: stock uses it only for SPI-flash reset commands
(`66`, `99`), unlike the IC-7300 ([FW]).

**Open questions.** FPGA FFT/log law and row cadence; SPORT-to-codec joins; ARM
averaging; rendering behind the scope SET items; which USB and LAN callers map to
the two `27 11` source classes.

---

## 6. USB, audio, WLAN and serial interfaces

**USB.** The connector feeds a MAX14656 charger detector and TUSB2046 hub; one hub
port goes to the RZ/A1H USB0 (CDC), another to the PCM2901E audio codec, a separate
device (**confirmed (manual)**, MAIN 8/8). USB0 (`0xe8010000`, interrupt 73) offers
two CDC-ACM functions: A (notification `0x83`, bulk `0x01`/`0x82`) for CI-V; B
(`0x86`, `0x04`/`0x85`) for RTTY decode, DV data or weather (SET 0133) and GPS out
(SET 0134) (**confirmed (static)**). The image's template IDs are `0f68:1001`; the
radio enumerates as `0C26:0036` (see [civ.md](civ.md#ci-v-over-usb-port-a), which
also has enumeration and the lost-reply path). FIFO tails must use byte/halfword
strobes or zeros are inserted, and the answer writer `0x2002aa0c` never retries.
SET 0125–0127 map SEND/CW/RTTY keying to DTR/RTS (default off): with saved keying
settings, opening a port with DTR or RTS asserted can key the radio.

**A replacement USB0 driver, on a radio** (Open705; source: Open705 (MIT), va3bpf, `docs/card.md`
"USB0", `src/drivers/usb.c`, commit 4fc97be). Open705 runs its own polled CDC-ACM function on USB0
(under its own test VID/PID, not Icom's) and lists what a real host needed that its first
emulator-passing version lacked (**confirmed (radio)**, measured on a radio by the Open705 project
with Windows 11):

- start-up as stock (`STBCR7` bit 1 clear, `BUSWAIT = 3`, `SUSPMODE = 0`, `SYSCFG0.UPLLE`, 1 ms,
  `SUSM`, `USBE`); `P7_13` (`UPWS`) high only while `P3_9` shows a cable;
- **FIFO tails by byte lane**: with `CFIFOSEL.MBW` 32-bit, two trailing bytes go as one 16-bit
  write at `CFIFO + 2` and one byte as an 8-bit write at `CFIFO + 3`; three bytes needed the port
  switched to 8-bit mode for them. This is the same rule as above, found independently;
- after a SETUP the data stage must start with DATA1, set by the driver (`DCPCTR.SQSET` with
  `PID = BUF`), or the host drops the first packet as a repeat (Windows reported "Code 43");
- after each packet wait for the pipe's BEMP or BRDY, clear it and re-select the pipe in
  `CFIFOSEL` before the next access; the status bits appear only while enabled in
  `BRDYENB`/`BEMPENB`;
- buffers 0–3 belong to the default pipe; stock puts pipe 6 (the interrupt endpoint) in buffer 4.

**Charger detection.** Open705 reads stock's use of the MAX14656 (`0x35`): register 3, low four
bits, mapped through a 16-entry table to six source kinds that set the charger's input limit and
charge current ([FW `0x2001a344`]; Open705's claim; values on
[hardware-reference.md](hardware-reference.md#charger-battery-and-rtc-backup)), which agrees with
the detect routine named on [hardware.md](hardware.md#power).

**Output levels.** SET 0107 SP jack, 0108 phones level (0–30 shown −15…+15),
0109/0114 USB/WLAN output AF or 12 kHz IF, 0110/0113 USB AF/IF level, 0111/0115
AF SQL (USB default open, WLAN follows SQL). USB level x maps to
`floor(100x/128)` below 128 and `100 + floor(50(x−128)/127)` above
(`0x20060a84`, traced) — an internal index, not dB.

**Serial.** SCIF2 GNSS, SCIF3 sub CPU, SCIF4 Bluetooth; no wired CI-V UART. The
programmed rows give **117,647 baud (GNSS, BRR 16)** and **76,923 baud
(Bluetooth, BRR 25)** at the stock 64 MHz P1 (**confirmed (static)**; not
measured).

**WLAN remote.** On the CC3120's sockets MAIN runs an RS-BA1 server: UDP 50001
control, 50002 serial, 50003 audio, Network Control off by default; it also binds
UDP 137/12302 and TCP 60000. The protocol family is in
[../common/civ/rs-ba1.md](../common/civ/rs-ba1.md); IC-705 layouts
(**confirmed (static)**, constructors traced):

- **Header:** LE32 length, LE16 type, LE16 sequence, LE32 sender and receiver
  session IDs (16 bytes).
- **Control:** BE32 length, class (1 request, 2 reply, 3 notify), selector
  (0 login, 1 remove, 2 capability, 3 stream, 4 disconnect, 5 renew), sequence,
  request ID, token, 16-byte rig ID. Login is 128 bytes with 16-byte **obfuscated**
  (not encrypted) user and password fields; replies are 96 (login), 168
  (capability), 144 (connection), 80 (stream); result at UDP `0x30` (0 OK,
  `fffffffe` bad credentials).
- **Serial:** `C1`, LE16 count, BE16 sequence, complete CI-V frames.
- **Audio:** `81`/`80` first/later fragment, rate index (`|10` 8-bit, `|80` µ-law,
  `|20` stereo), BE16 sequence, BE16 byte count, PCM16 LE samples; 8–48 kHz from
  960-frame blocks; fragments split at 1,364 bytes.

**Open questions.** PCM2901E rates; charging and standby with P3_9; RS-BA1 token
expiry and loss handling.

---

## 7. Settings, memory, EEPROM, SD and update

Layouts are in [eeprom.md](eeprom.md), backup in
[backup-and-recovery.md](backup-and-recovery.md); this adds the access contracts.

**Logical EEPROM.** 256 KiB over two 128 KiB devices; 64-byte pages alternate
(`0x2005c32c`, **confirmed (static)**): `chip = (L>>6)&1`,
`chip_byte = ((L>>7)<<6) | (L&0x3f)`. Accesses split at 64-byte boundaries; the
writer `0x2005e464` sets a per-chip busy count (`0x20380910+chip`). Five settings
blocks (descriptor table `0x202de924`):

| Block | RAM | Logical base | Bytes |
|---|---|---|---|
| 0 | `0x203e632f` | `0x355c0` | `0x2190` |
| 1 | `0x203e84bf` | `0x37780` | `0x90b` |
| 2 | `0x203eaa49` | `0x392c0` | `0x1099` |
| 3 | `0x203ebae2` | `0x3a780` | `0x14c` |
| 4 | `0x203e8dca` | `0x3ab80` | `0x1c7f` |

The save worker `0x2004e730` walks 32-byte pieces, trims unchanged bytes, updates
the shadow and queues only changed spans; the shadow is updated before the write
completes, so it is not power-fail atomic. **Operating state**: selector at
`0x3fc80` (0–7), slots of `0x16b` bytes at `0x3c800 + 0x180·slot`, with a LE16
counter that moves to the next slot on wrap (wear levelling, no checksum).
**Memories**: up to 500 records in 100 groups; RAM map
`0x206c0e24 + 200·group + 2·channel` (`FFFF` empty); record at logical `83·slot`
(flags, two 33-byte VFO halves with LE32 Hz at `+1 + 0x21·v`, name 16 B at
`+0x43`); call channels at `0xa21c + 83·n`. **DV RX history**: `0x309f5`,
50 × 48 bytes, saved after header acceptance. **Touch calibration**: `0x3ff30`,
marker `0x3ff40` (**confirmed (static)**). Tone/DV memory fields and allocation are
**unknown**; do not write raw records.

**The tagged blocks at the top of the EEPROM** (Open705; source: Open705 (MIT), va3bpf,
`docs/ic705/BOARD.md` "Settings EEPROM", commit 4fc97be; [FW] with [HW] reads of one E 1.40
radio; Open705's claim; not independently checked). The last kilobyte holds blocks marked with
16-byte `SX4075 V…` tags: `0x3FF80` (`V1.91-000` plus `Chip2`, `Chip1`, 128 bytes) is the
"formatted" mark compared with a copy in the firmware at start-up (`0x20077ce0`); `0x3FCC0`
(`V4.51-E00`) the settings version, checked at start-up (`0x20077d30`) and possibly replaced by
`Partial` or `VFO Rst` by the reset routines; `0x3FC70` factory data at `0x3FC80` (5 bytes, read
widely; this page's operating-state selector address); `0x3FCE0` (`V0.00-000`) 404 bytes at
`0x3FD00`, probably factory adjustment (read early, `0x20006910`); `0x3FF40` touch calibration at
`0x3FF30`; `0x3FF70` 30 bytes at `0x3FF50`, model name and serial number in ASCII. **If the
128-byte mark at `0x3FF80` does not match, stock formats the EEPROM** (`0x2007b3b4`): it rewrites
the settings version and overwrites the tags at `0x3FC70`, `0x3FCE0`, `0x3FF40` and `0x3FF70` with
`FF`, after which the factory adjustment and touch calibration behind them are no longer used. A
blank or foreign EEPROM image therefore costs a radio its calibration. On Open705's radio
everything below `0x3AC00` was written and `0x3AC00`–`0x3FB3F` mostly blank. The chip addressing
it gives (address bit 6 selects the chip; `(addr >> 7) << 6 | (addr & 0x3F)`, writes through RIIC0,
reads bit-banged) agrees with this page.

**SET map.** 386 records `(kind, bank, selector)` at `0x202da39e`; bank 0 uses
60-byte descriptors at `0x202ee7b8` (field, type, bounds, callback `+20`), bank 1
28-byte scalar descriptors at `0x203032cc` (items 0356–0360). Index by selector,
not kind. Setter `0x20021c74`, reader `0x200261e8`, apply `0x200a2888`; success
means accepted, not applied or saved (**confirmed (static)**). Kinds: BCD scalars
(`00/02/03`), time/date (`04/06`), UTC offset (`05`), signed split (`07`),
reversed-BCD scope edges in 100 Hz units (`08`), nibble pairs (`09`), RGB (`0a`),
text (`0f/10`), HPF/LPF (`13`), unit-converted (`14`), region-dependent repeater
offset (`15`), position (`16/17`), GPS sentence bits (`18`, refuses all-zero).
Ranges: tone/passband 0001–0028, beeps/speech, power, TX delay, TOT, split
(to 0049), controls and mode enables, reference trim 0089, DV 0090–0106,
connectors 0107–0135, display/units/time/logging to 0172, scope 0173–0187, fixed
edges 0188–0238 and 0369–0385, recorder/keyer/scan, GPS and position 0281–0354,
NB/VOX scalars 0356–0360, battery/tuner/buttons 0361–0368, 0386. The printed CI-V
guide lists 360; 0040, 0122 and 0363–0386 are firmware-only. Item 0321's wire range
is 0–1 although it stores 1–2.

**Selected SET contracts** (37 items, **confirmed (static)**: each accepted value
reaches the apply callback once; out-of-range and malformed BCD are refused
without touching the target). Defaults are the descriptor's UI Default value
(normal descriptor `+8`, used by `0x200a5aa0` and `0x200c8fe0`; scalar
`0x200b6c7c`), not a full-reset guarantee. Many items apply through `0x200fd4d0`,
which does nothing: `0x200a2888` sets redraw bit 6 of `0x203806f7` and the value
waits for a later consumer, so a successful SET is not an immediate retune.

| SET | Control | Range / default | Consumer |
|---|---|---|---|
| 0045 / 0047 | quick split / split lock | 0–1 / 1, 0 | `0x200830b4`; dial admission (section 8) |
| 0046 | split offset | signed, see below | `0x20082f70` → `0x20082f00` (kHz × 1000) → `0x2002e61c` |
| 0067 / 0068 | SSB / AM notch choices | 0–2 / 2 | stored |
| 0275 / 0276 | scan speed / auto resume | 0–1 / 1, 1 | `0x200e6210` picks one of two pacing bytes into scan work +25; resume `0x200e75e0` |
| 0277 / 0278 | scan pause / resume timer | 0–10 / 4 (10 s); 0–6 / 2 (2 s) | section 8 |
| 0279 | temporary skip time | 0–4 / 0 | `0x200fe100` |
| 0280 | dial during scan | 0–1 / 1 | read at `0x20043d98`/`0x20043f38` |
| 0355 | DTMF digit duration | 0–3 / 0 | stored |
| 0356–0358 | NB level / depth / width | 0–255 / 128; 0–9 / 7; 0–255 / 128 | scalar `0x200b6b78`, receive rebuild |

Keyer (0246–0256) and scope (0175–0187, 0239, 0241) items are in sections 4 and 5.
Bytes are at `0x203eaa94`–`0x203eb17d` (one per item). The manual defaults agree:
quick split on, offset 0, split lock off; scan fast, resume on, pause 10 s, resume
2 s, temporary skip 5 min, dial up/down (**confirmed (manual)**, Basic 8-4;
Advanced 2-7, 8-4). Index-to-label mappings are as listed; intermediate percent
rounding is not established. What Partial and All Reset keep for these items is
**unknown**.

**Split offset SET 0046** (`0x20020af8`–`0x20020bb8`, **confirmed (static)**):
four bytes, three BCD pairs least-significant first in 100 Hz units, then
direction `00` plus / `01` minus; maximum 99,990 units (9.999 MHz). The magnitude
is divided by 10 toward zero and stored as signed **kHz** in the halfword
`0x203eaa95`, so 100 Hz remainders are lost (+1,100 Hz reads back as +1,000 Hz)
and minus zero reads as plus zero.

**SD and ICF.** Paths under `IC-705/` (Capture, Setting, Voice, VoiceTx, Csv,
Decode, Gps, QsoLog, RxLog, OpeningPicture, Picture, RptMoni, AH-705;
**confirmed (manual)**, Advanced 4-6). ICF records are `BE32 offset, u8 count,
bytes`, hex per line (`0x2002d710`/`0x2002d798`; version check `0x20068b8c`).

**Update.** The 12,279,020-byte E1.40 file is checked by `0x2006c708` (magic/
footer, −14) and `0x2006cd38` (MD5, −19) before writing; `0x2006dab0` and
`0x20069af0` compare before writing bootstrap, inactive slot, constants, then the
marker, and set the restart byte (**confirmed (static)**). No signature or
rollback check; the WLAN manager (`0x20380afa`) must be idle first. Partial Reset
keeps memories, lists, WLAN, REF, band edges, pairings and pictures; All Reset
clears user data (**confirmed (manual)**, Basic 10-1).

**Open questions.** Every EEPROM region and its owner; write failure paths;
memory fields; ICF sections and migration; per-region defaults; what Partial and
All Reset keep and in what order; operating-state per-band filter, AGC, tone and
DTCS defaults; SUB/IC553/WLAN update failure order.

---

## 8. CI-V notes adding to civ.md

[civ.md](civ.md) covers transports, address `A4`, quirks and the service block;
[civ-commands.md](civ-commands.md) lists every command. Dispatcher contract
(`0x2001b648`, **confirmed (static)**):

- Commands ≥ `0x29` are refused. 41 primary records at `0x202daa00` give a base
  route, selector width (0/1/2; `20` and `24` take two bytes) and a list ending at
  `FD`. A leading `FE` is an internal **fallback route** that takes an unmatched
  selector without consuming it.
- 190 sixteen-byte route descriptors at `0x202dab48`: bits 6:0 admission flags,
  9:7 exact read-request length, 15:10 / 22:16 min / max set length; then setter,
  reader and read-precheck addresses. Lengths count bytes after the selector.
- Order: match (or fall back); admission gates (normal versus service operating
  state; flag bit 4 for two source classes; refused during a DV activity state); if
  a reader exists and the length **exactly** equals its read length, read — the
  reader wins over an overlapping setter range; else require a setter and
  `min ≤ length ≤ max`.
- Flags: most routes `01`; `0E 01`–`24`, `1A 09`, `27 10` are `21`; `18 00` `51`,
  `18 01` `11`; `1A D0/D1/E0` `41`, `1A E1` `42`, `1A E2`–`E6` `02`, `1A D5/D6` `03`;
  `1C 01` `05`. A present callback is not permission; the setter validates.
- `19 00` returns `A4` from `0x202f0674` whatever the configured address; it is not
  a version or serial. Wire modes `00` LSB, `01` USB, `02` AM, `03` CW, `04` RTTY,
  `05` FM, `07` CW-R, `08` RTTY-R, `17` DV differ from internal modes (section 3).
  `14 19` clears auto-brightness before setting; SET 0136 does not. `1C 00` with a
  value keys the transmitter.
- The level routes take canonical two-byte requests; the shared parser also admits
  one-byte scalar requests. Receive-control routes are tabled in section 3.

**Operating controls** (**confirmed (static)**, traced over their full value
ranges in the ordinary operating context only; memory, DR, scan, transmit and
split interleavings are not covered):

- **Split lock** (`0x200433d4`): returns allow when the dial is unlocked. With the
  dial lock on (`0x203e84c4 ≠ 0`) and the screen saver byte `0x20380723 = 0`, it
  refuses dial changes unless **all** of SET 0047 on, split active (`0x203ebc2e`
  bit 1) and the XFC context (`0x203806f4` bit 6) hold (predicates `0x2002ea18`,
  `0x2002f04c`; all 16 combinations).
- **VFO A/B** callbacks `0x2001ddb4`/`0x2001ddc8` select a VFO, tracked in
  `0x203ebc78` bit 2. **Equalise** (`0x2001dddc`) copies the selected VFO to the
  other and **exchange** (`0x2001de94`) swaps them, both through copy `0x20102f80`,
  swap `0x20102f14`, load `0x20102d40` and apply `0x20103620` (cache rebuild,
  `0x203e1b78`, redraw). The VFO records are 36 bytes at `0x203ebc2f` and
  `0x203ebc53`; the swap also exchanges the 12-byte areas `0x203ebcc9`/`0x203ebcd5`
  and toggles the selected-VFO bit. These are working records, not EEPROM memories.
- **Scan cancel** (`0x2001e738` → `0x200e6710`, refused in state 2): clears only
  bit 0 of `0x203e84bf + 0x87 + 2·context`, runs cleanup `0x200e5e84`,
  `0x200e66d8`, `0x200e661c`, and leaves the other context's flag alone;
  cancelling an idle scan succeeds.
- **Scan timers**: resume `0x200e6e00` compares the byte `0x20402050 + context`
  with 0/10/20/30/40/50 (choice 6 = HOLD never expires); pause `0x200e6e38`
  compares `0x20402063 + context` with 20, 40 … 200 (choice 10 = HOLD). Against the
  manual's 0–5 s and 2–20 s labels (Advanced 8-4) the counters tick at a nominal
  100 ms (**inferred**, not measured).
- **Tone** (`1B 00`/`1B 01`, setters `0x20022348`/`0x20022350`): a three-byte
  decimal value in tenths of Hz, or two bytes without the leading zero, checked by
  `0x2001cd70` against a 51-entry table, index stored at `0x203e2103`/`0x203e2104`,
  applied by `0x20103f5c`. Indices 0–49 are the manual's 50 tones (Advanced 2-14,
  2-17); **E1.40 also accepts 150.0 Hz as index 50**, which the manual does not
  list. This is stored state, not proof of CTCSS encode or decode.
- **DTCS** (setter `0x20022358`, check `0x2001cdf4`): TX and RX polarity nibbles
  each 0/1, three octal digits, and one of the 104 standard codes; index at
  `0x203e2105`, TX polarity `0x203e2102` bit 1, RX bit 0 (neighbours kept); reader
  `0x20026490`.

**Open.** Overflow/collision handling, binary escaping in scope payloads, the
reply format of every callback not covered above; short and partial SET merge
rules; guarded re-entry of the VFO, memory-to-VFO and `25`/`26` commands; scan
traversal, squelch races and DR/memory skip policy.

---

## 9. DV transport and routing

D-STAR runs on the C5517 (IC602); MAIN never handles GMSK or AMBE, and the
licensed AMBE vocoder stays opaque.

**Image** (**confirmed (static)**; layout in
[firmware-architecture.md](firmware-architecture.md#ic553-boot-records-and-the-fpga-source-address)):
loader at `IC553+0` (entry B `0xf256`, nine register records, five sections,
5,200 bytes), program at `IC553+0x10000` (entry B `0xa9ac`, eleven sections,
104,750 bytes). They differ from the IC-9700's; which sections are vocoder or modem
is **unknown**.

**RSPI0** (init `0x20200368`, **confirmed (static)**): SPCR active `0xe8`, SPBR
`0x03`, SPDCR `0x20`, SPCMD0 `0xe78c` (8-bit, MSB first, SSL held, BRDV 3, mode 0),
SPBFCR `0xf0 → 0x30`; RSPCK = P1/64 → 1 MHz, 8 µs per byte (**inferred** rate).
Frame `L, op, payload, FF`, L counting op, payload and `FF`; counted, so `FF` in a
payload is data. P3_8 high = reports pending; MAIN clocks `FF` for the length (`FF`
idle; 0 or > 45 resync), DMA reads exactly L bytes into `0x205da160`, then checks
the final `FF` and the opcode's L (`0x201ffe0c`) before dispatch (`0x201ffc0c`).
A frame is L + 1 wire bytes. Admission (`0x201ffe0c`), reassembly (`0x201fff08`)
and dispatch are separate steps; the `09` copy keeps the validated final `FF`
after its three payload bytes, and report `75` is stored over the slow-data area,
so the two are not independent buffers (**confirmed (static)**).
Exactly these replies are accepted (all 256 opcodes traced):

| Op | L | Meaning | Op | L | Meaning |
|---|---|---|---|---|---|
| `00` | 22 | identity ("1.41") | `0C` | 4 | end of reception |
| `02` | 4 | receive/carrier status | `41` | 8 | unknown |
| `04` | 44 | header (39 bytes + 3) | `60` | 16 | frame: seq, reserved, 9 B AMBE, 3 B slow data |
| `06` | 4 | unknown | `71/73/78` | 3 | transmit acks (inferred) |
| `08` | 9 | paired slow data (12-slot ring) | `75` | 44 | unknown |
| `09` | 5 | unknown | | | |

**Commands** (cache `0x205d9dc0`, dirty `0x203812b2`, every builder traced):
`00` (L 3) status, `01` (8) six operating-flag bytes, `03` (41) header record,
`05` (3), `07` (9), `30` (18), `31` (12), `40` (4), `70` (16) TX frame, `72` (2)
queue room, `74`/`76` (41) TX headers, `77` (16) TX frame. The sender
`0x20201f4c` sends priority status first, then one dirty record per pass. Several
`01` bits are one-shots: publish before clearing, and re-sending an old record
repeats them. `01` and the `7x` records also drive transmit state.

**Startup** `0x201fb8e8`: wait up to **2 s** for ready, else request status and
wait **400 ms** more, then return; no reset loop (**confirmed (static)**). A dead
DSP most likely costs only DV (**inferred**).

**Routing.** D-STAR is 4,800 bit/s GMSK with a 41-byte FEC-coded header and 20 ms
frames of 72 AMBE + 24 slow-data bits (public specification). MAIN owns session,
display, history and slow-data assembly. DR (FROM/TO, GPS nearby repeaters),
terminal mode and access-point mode (which relays another station, so is
transmit-capable) are application state; the internal gateway uses WLAN and UDP
40000 (**confirmed (manual)**, Advanced 13–15).

**Open questions.** What `DDX_DVI`/`DDR_DVO` carry; reports `06/09/41/75` and the
six `01` operating-flag bytes; every other outgoing record; C5517 queue, error and
codec state; resync and stuck-DMA exits; gateway protocol.

---

## 10. GNSS, battery and power-save

**GNSS.** IC181 GSU-141A on DISPLAY (UART0, X_RST, two backup inputs; GPSPWS
switches supply; **confirmed (manual)**, DISPLAY 11-1b). SCIF2: SCSMR `0`, SCBRR
`0x10`, 8N1; RX ring 200 bytes at `0x204995c6`. Commands are `@text` CRLF
(`0x201232d4`), acknowledged `[word] Done` (`PSPM` accepts a bare `Done`). Startup
sends `GSTP GVI GSOP 1 1000 0`, `GSBA 1`, `BSSL 0x000040EF`, `ABPT 60`, `ABUP 1`,
`AEPS 1`, `PSPM 0x1`, `GNS`, `GSP`; shutdown `GSTP BUP`; `GTIM` (RTC aiding) and
`GCD` also exist (**confirmed (static)**). GNS =
`0x09 | GLONASS<<1 | (P ? 0x20 : SBAS<<2)` (P unidentified). Command meanings in
the module are **unknown**. GGA/RMC/GSA/VTG feed position, time, DR, logger and DV.
Open705 reads stock's start table (`0x2030C0B0`) in a slightly different order (`GSOP 1 1000 0`,
`GSBA 1`, `GNS 0x0B`, `BSSL 0x000040EF`, `ABPT 60`, `ABUP 1`, `AEPS 1`, `PSPM 0x1`, then `GSP`
hot or `GCD` cold), with `GSTP` then `BUP` at switch-off, each waited for up to 5 s; `BSSL
0x40EF` selects GGA, GLL, GSA, GSV, RMC, VTG and ZDA plus bit 14; GNS bit 0 GPS, 1 GLONASS,
3 QZSS ([FW]; Open705's claim; not independently checked; source: Open705 (MIT), va3bpf,
`src/drivers/gps.c`, commit 4fc97be). `GNS 0x0B` is this page's formula with GLONASS on.

**Battery.** The ten readings land at `0x203e1dc4`–`0x203e1dd6`: Vd at
`0x203e1dce`, temperature at `0x203e1dd0`, charging inputs at `0x203e1dd6`,
`0x203e1dd2`, `0x203e1dd4` (the last three permuted), five unidentified
(**confirmed (static)**). Vd conversion (`0x200b4d4c`) maps raw 0 / 264 / 847 to
0 / 5120 / 16383 (millivolt-like, **inferred**), extrapolating above. Deadband
followers (width 10 and 50) hold temperature and Vd. **Level** `0x2000b984`:
states 1–4, bank 0 falling 785/809/848, rising 790/820/868; bank 1 falling
736/762/835, rising 741/773/855; equality never crosses (**confirmed (static)**).
Two banks fit two pack types, and release 1.12 added a BP-307 battery selection while retuning
this cluster of battery code ([firmware.md](firmware.md#releases)), so the banks are probably
chosen by that selection (**inferred**; the selection's reader is not traced). Which bank is
BP-272 (7.4 V, 1880 mAh) and which BP-307 (7.2 V, 3050 mAh) is **unknown**.
The charger is BQ25703A on PA-A with an S-80845C detector, CHG_OK and PROCHOT
(**confirmed (manual)**, PA-A 3/3); its programming is **unknown**.

**Power saving** (**confirmed (manual)**, Basic 8-3, 8-21): receiver power save
(FM/DV on battery after 5 s idle: 30 ms on, off 270 ms FM / 60 ms DV, stepping to
620 or 920 ms; disabled by external supply, scan, scope, RTTY decode, gateway, VOX);
GPS power save (after 5 min without satellites, sleep 1–8 min); VS-3 Bluetooth
(120 s idle); WLAN AP off (default 20 min). The RX8130 RTC's VBLF/VLF flags decide
whether the calendar is reset at startup (`0x200e4334`).

**Open questions.** Module semantics and MAIN's NMEA validation; sensor scales;
charger control and low-voltage shutdown; power-save tick units.

---

## 11. Bluetooth and WLAN remote

**Bluetooth** (HRM1016/CSR8670; stack in the module). SCIF4 SCSMR `0`, SCBRR
`0x19`, FIFO reset `0x06`, FCR `0x30`. Frames `FE F1 op args FD`; a data byte `Fx`
is sent `FF x`; no length, checksum or CI-V address pair. The RX ISR keeps only the
last FIFO byte, so bytes must arrive at character pace (**confirmed (static)**).
(Open705's driver escapes `FA`–`FF` rather than every `Fx`, and adds operations seen on its
radio: `07` connect, `08` disconnect, `1A`/`1B` audio link open/close, `1E` headset PTT, `21`
volume, `16`/`17` link up/lost; Open705's claim; source: Open705 (MIT), va3bpf,
`src/drivers/bt.c`, commit 4fc97be.)
Operations: `00` init, `01` enable, `02`/`03`/`04` inquiry start/complete/stop,
`0C` paired list, `0E` connection slot, `0F` startup version, `10` connection
status, `12` local information, `13` local name, `15` ready event, `18`
configuration, `80`/`85` data mode / profile mask. With Bluetooth on: reset, power,
release, wait for ready and configuration (timer fallbacks), configure, version,
local information, two slots, paired list, enable. A silent module reaches idle
with no pairings; Bluetooth is outside the boot version check. P5_8 is BT_DEMP,
P5_9 BTDET (power-source detect), P5_10 USB_INT (**confirmed (manual)**, MAIN 6/8).
Phone CI-V routing is in [civ.md](civ.md#ci-v-over-bluetooth-scif4).

**WLAN** (CC3120MOD). P2_0 supply, P2_1 nHIB (start lowers it, installs the IRQ,
raises it), P2_4 reset (held low while the updater uses the module flash on RSPI2),
P2_5 IRQ 445; RSPI1 SPBR `0x01`, SPCMD0 `0x0700` (mode 0, SSL not held, P1/4)
(**confirmed (static)**). Host frames: LE32 sync `21 43 34 12`, LE16 opcode with
bit 15, LE16 padded length, body padded to 4; read request `65 87 78 56`; NWP sync
`BA DC CD AB`, length including an 8-byte status header. Expected versions
2.0.0.0 / 2.2.0.7 / 3.17.0.4. If the module never starts, manager byte
`0x20380afa` stays busy and blocks saving, shutdown and updating.
Open705 gives the delays of the power sequence ([FW `0x2024EE5C`]; Open705's claim; not
independently checked): reset low, supply high, 5 ms, reset high, 25 ms, `nHIB` high; off is
`nHIB` and reset low, 200 ms, supply low; enable/disable by `nHIB` alone with 50 ms after raising
and 10 ms after lowering. On its radio the module reported a failed calibration when powered off
too soon after start (**confirmed (radio)**, measured on a radio by the Open705 project). It runs
TI's SimpleLink host driver on RSPI1 and has to stop the module's own web server to use port 80
(source: Open705 (MIT), va3bpf, `src/wifi/nwp.c`, `src/wifi/wifi.c`, commit 4fc97be).

| Operation | Opcode |
|---|---|
| role (0 station, 2 AP; after restart) | `8cb4` |
| scan / results / join | `8c86` / `8c8c` / `8c80` |
| profile get / delete / add | `8c84` / `8c85` / `8c83` |
| IP configuration (station id 7, AP id 8) | `8432` |
| connected / IP acquired / disconnected | `0880` / `1825` / `0881` |
| AP settings (SSID, WPA2, channel; TX power, country) | `8cb5` |
| accept / recv / DNS | `1003` / `100a` / `9c20` → `1820` |

Station order: scan, results, scan off, policy off, IP config, restart, connect. AP
order: mode 2, restart, settings, restart. IPv4 in configuration and DNS replies is
host-order numeric; socket peer addresses are network order.

**Open questions.** Profiles, pairing and headset audio; reconnect and error
handling; physical timing.

---

## 12. Front controls, touch and display

Hardware view: [front-panel.md](front-panel.md).

**Key ladders** (on the STM32, `SUB:0x08004714`, **confirmed (static)**, traced).
Each ladder sample becomes `q = (sample & 1023) >> 2` and is classified against
thresholds t0–t7 from control bytes 14–21: q ≥ t0 → none; else q ≥ t2 → class 4
(valid if q ≤ t1); q ≥ t4 → 3 (≤ t3); q ≥ t6 → 2 (≤ t5); else 1 (≤ t7). Only **two
consecutive equal valid samples** change the key; an invalid sample keeps the old
key. Bits 0–14 are PBT push, MULTI push, RIT/∂TX, MENU, AF/RF-SQL push, CALL/DR,
VOX/BK-IN, FUNCTION, M.SCOPE, QUICK, EXIT, SPEECH/LOCK, AUTO TUNE, SCAN, MPAD; XFC
is a separate pin. POWER (P8_7) and microphone PTT (P5_5) go to MAIN. **Encoders**
go to MAIN: dial on MTU2 channel 1; PBT P8_0/1, AF/RF-SQL P8_8/9, MULTI P8_10/11
(quadrature); counts per turn **unknown**. **Lock** state `0x203e84c4` = 0 or
1 + SET 0063.

**Touch** (IC41 UC6528, **confirmed (manual)**): bit-banged on P3_4 DCLK, P3_5
DIN, P3_6 DOUT, P3_10 CS, P3_11 BUSY, P3_12 PENIRQ; control bytes `D0` (X) and
`90` (Y), 12-bit; MAIN waits for BUSY high, so a controller that never raises it
hangs touch (**confirmed (static)**). No touch reads 9999; a first touch needs two
readings within 32 codes, then an 8-code deadband applies. Calibration is eight
ADC codes a–h at `0x3ff30` (stored as `[b,f,d,e,a,h,c,g]`), used only if the marker
matches and a,b,e,f ∈ 2048–4095, c,d,g,h ∈ 0–2047, otherwise built-in defaults.
Transform (`0x2008d4f8/0x2008d5b0`):

```
left = Lclamp(rawY; h,f; a,b)   right  = Lclamp(rawY; g,e; c,d)
top  = Lclamp(rawX; d,b; e,f)   bottom = Lclamp(rawX; c,a; g,h)
X = 479 − min(479, Lextrap(rawX; right,left; 25,454))
Y = 271 − min(271, Lextrap(rawY; bottom,top; 25,246))
```

L (`0x20126ec0`) is two-point integer interpolation that, below range, steps back
whole spans before dividing (one code different from signed division).

**Display.** Two RGB565 480 × 272 framebuffers at `0x208ae000` and `0x208edc00`,
flipped by `0x2013d464`, stride 960 bytes; VDC5 channel 0 plane GR2, pop-ups on GR3 (plane blocks at
`0xfcff7400 + 0x300/0x380`: `+0x0c` address, `+0x10` stride, `+0x18/+0x1c`
size/format) (**confirmed (static)**). **Backlight:** SET 0136 (or auto, SET 0137)
→ compare `max(1,v)` to 128, `2v−128` to 222, `3v−350` above (255 → 415);
screen-off gives 0. The STM32 runs TIM2 CH1 with period 416 and treats ≥ 415 as
full on. **Lamps:** POWER on P10_2/P10_3 (green, orange screen-off, blinking in
saver/standby); TX/RX lamps from control byte 2 bits 0/1 to STM32 PA11/PA12.

**From Open705** (13 Dec 2026; source: Open705 (MIT), va3bpf, `docs/ic705/BOARD.md`,
`docs/ic705/IO_MAP.md`, `src/drivers/lcd.c`, `src/drivers/keys.c`, `src/drivers/touch.c`,
`hook/README.md`, commit 4fc97be; Open705's claim; not independently checked unless marked):

- **Backlight curve agrees**: Open705's 256-step curve (1–128, then every second value to 316,
  then every third to 415) is the compare law above. **Automatic backlight** (`0x20061bfc`): AN0
  read in scan mode (`0x2011df28`), mapped through knots 0/50/800/1023 → 0/400/1150/3000, filtered
  with k = 97/1024 when brightening and 10/1024 when dimming, one step every 0.1 s, then mapped to
  25–768 from calibration (`0x203e8dc5`), capped at 415 and rounded up to the curve [FW, VM]. This
  answers "ambient brightness" above. The **MAIN** CPU reads `PHOTOL` (AN0) and computes the final
  backlight compare; the STM32 does **not** read the photo-sensor — it only receives that compare
  into its TIM2 CH1 (period 416) (**confirmed (static)**, the 705 Emulator session, 27 Dec 2026,
  correcting any reading that has the STM32 sampling the light sensor).
- **Bringing the panel up from bare metal** needs `PWRS`, `LCD_PWS` (P8_15) and `LCD_ON` (P6_7),
  the VDC5 clock (`STBCR9` bit 1 with its bus request), the panel clock and timing, then the STM32
  power-on frames for the backlight; the hook leaves all of it to the program (**confirmed
  (radio)** for `LCD_PWS` and the backlight, measured on a radio by the Open705 project).
- **Key thresholds**: stock writes `E6 CC B9 8D 74 48 35 19` to control bytes 14–21; key ladders on
  the STM32 sit at about `0x0C0`, `0x400`, `0x800`, `0xC00` (12-bit), open `0xFFF`. The microphone
  ladder on AN6 (`MUDL`) has four 10-bit windows (about 56–124, 160–236, 312–397, 509–597; none
  ≥ 836), not yet checked on a radio; Open705's notes and code disagree on which key is which window.
- **Touch** on a radio: interleaving X and Y conversions gave bad readings near the top right, so
  each axis needs settling conversions first (**confirmed (radio)**, as above).
- **Adjust (service) mode** is entered at power-on when ARM ADC channel 6 reads 721–802 and two
  front-panel status bits are set [FW]; an emulator idling every ladder at mid-scale falls into it.
- Main dial: one MTU2 count is 10 Hz at the default step [VM].

**Open questions.** Navigation dispatch and compositor; ambient brightness (see Open705 above);
ladder resistor values.

---

## 13. Getting started: replacement-firmware work on the IC-705

**Everything here documents the stock radio; it is not a modification recipe.
Writing anything to a radio is the last step and needs the owner's sign-off and a
rehearsed recovery path.**

**What you replace.** The ARM image: UI, settings, CI-V, SD, RTX threads and every
contract above. The SHARC program, FPGA bitstream and C5517 program stay in IC553
and are loaded by MAIN (FPGA, SHARC) or boot themselves (C5517); the STM32,
Bluetooth, WLAN and GNSS modules run their own firmware. Existing modified builds
patch the stock image (see [firmware.md](firmware.md#modified-firmware),
[bi1bif-firmware.md](bi1bif-firmware.md)).

**A worked example exists.** Open705 (MIT, va3bpf; commit 4fc97be read 13 Dec 2026) is a
replacement ARM firmware (FreeRTOS, LVGL) started from the microSD card by the bootstrap hook in
section 1, with its **own SHARC program** loaded through the SHARC's SPI from the card, and
**Icom's FPGA bitstream** cut by the user from the official package and loaded from the card as
stock loads it from IC553. It never writes the radio's flash after the hook is installed, and
never writes the EEPROM. Its own digital-mode code is outside this page. It shows that the order
below can be followed on a real radio: its notes report the sub-CPU link, FPGA and SHARC start,
receive (WFM and the main receiver's I/Q, demodulated by its own SHARC code), scope, display,
touch, USB, WLAN, GNSS and FM transmit into a dummy load working on its author's radio (Open705's
claims). The facts it established are tagged through this page.

**Toolchain.** Cortex-A9 (RZ/A1H, 10 MiB on-chip RAM): GCC and any bare-metal or
RTOS stack (stock uses CMSIS-RTOS RTX, FreeType, zlib, libpng, IJG). References:
Renesas R01UH0403EJ0700; ADI ADSP-214xx; TI C5517 and CC3120; ST STM32L051.

**Order of work** (**inferred**):

1. Boot with a validating loader and an untouched fallback slot.
2. Sub-CPU link: bounded parser, cached status, start token, versions — no keys,
   lamps or sensors without it.
3. FPGA then SHARC loading; identity query.
4. Receive words, audio and scope; the stock DSP follows the stock words, but the
   laws behind them are unknown.
5. Display, touch, encoders; storage behind your own write journal.
6. USB CDC, RS-BA1, Bluetooth, GNSS, then DV.
7. Transmit last, with an independent fail-closed dekey.

**Things that bite on a real radio** (Open705's findings, each **confirmed (radio)**, measured on
a radio by the Open705 project; details in the sections cited): RSPI4 pins in function 7, not 8
(section 1); P7_14 low before the SHARC run word (section 1); stock's version-request spacing and
status-read rules, or the SHARC stalls (sections 1, 2); latching-relay pulses, or HF is deaf
(section 3); per-radio tracking and bias calibration (sections 3, 4); `LCD_PWS` and the STM32
power-on frames before the screen lights (section 12); SCIF3 TEND cleared by software (section 2);
SSIF3's borrowed clocks (section 5); USB0 byte lanes and DATA1 (section 6); any chip reset returns
to stock firmware when booting through the hook (section 1); a wrong deep-standby register leaves
a radio that wakes only after the battery is removed
([hardware-reference.md](hardware-reference.md#deep-standby-and-wake)).

**Things that bite.** The slot selector never falls back and the bootstrap has one
copy. The sub-CPU parser and several waits have no timeout; `FB A2 A2 FE` puts the
STM32 into its download receiver. Latch words, DSP word `00`, DV operating flags
and sub-CPU control byte 2 mix receive and transmit functions. EEPROM addresses
interleave two chips, and calibration is per unit: preserve it, never default it.
USB DTR/RTS can key the radio. Every address here is E1.40 only.

**Peripheral programming order** (RZ/A1H hardware manual, **confirmed
(manual)**; applied to the stock link set-up in
[hardware-reference.md](hardware-reference.md#register-reset-values-widths-and-field-meanings)):

- **SCIF:** stop TE/RE and requests; reset FIFOs; clear serviced errors and drain
  old data; program mode, baud, pins, interrupts; release resets; enable receive;
  enable transmit requests only while output is pending. A FIFO count is not a
  sub-CPU frame end.
- **RSPI:** ungate; clear SPE; set pins, width, command and delays; reset the
  buffers; move the exact byte count; wait for TEND before dropping a held select
  or changing width. An IF word is four byte transfers inside one SPE frame.
- **RIIC:** free bus; START and address; repeated START for pointer-write then
  read; dummy read to start receiving; NACK before the last byte; STOP and wait.
  NACK or timeout is failure, not a received `FF`.
- **Interrupts and DMA:** configure while disabled, clear source and pending
  latch, then enable; keep the IAR value for EOIR. For DMA, stop the source,
  disable and wait inactive, program both register sets, count and DMARS half,
  maintain the cache, enable DMA, then the source last.
- **Clocks and display:** wait for STBACK before gating in STBCR, ungate before
  withdrawing the request; PL310 standby enable precedes divider changes. Write
  shadow display state before UPDATE and wait for the VLINE boundary.

Cold start and warm takeover are different contracts; never rewrite whole RF,
DMA, audio, clock or reset words just because they appear in a register list
(**inferred**).

**Recovery.** The stock updater rewrites the inactive slot and flips the marker,
so a radio that boots far enough can be reflashed from SD; a bad selected slot or
bootstrap needs external access to IC704 (see
[backup-and-recovery.md](backup-and-recovery.md)). Whether the STM32 receiver is a
usable recovery path, and how the SHARC and C5517 react to a bad image, are
**unknown**.

---

## Corrections and disagreements

- **Sub-CPU escaping:** one reading said bytes `≥ 0xF0` are escaped; the traced
  encoder and parser escape only `0xFB`–`0xFF`.
- **Bluetooth operations:** [civ.md](civ.md#ci-v-over-bluetooth-scif4) lists `0F` as
  local name and `12` as identity; the operand audit here reads `0F` as startup
  version, `12` local information, `13` local name.
- **P5_8:** civ.md calls it the module's send-ready line; the service manual names
  it BT_DEMP. P5_9 is BTDET, a power-source detect.
- **USB IDs:** template `0f68:1001` in the image; enumerated `0C26:0036`.
- **EEPROM device address:** one source gives `0x50 + chip`; with 17-bit chip
  offsets A16 also goes in the address, as [eeprom.md](eeprom.md#two-address-conventions) has it.
- **Codecs:** IC251 and IC301 are AK4951AEN on the MAIN #12–#17 set (SM page 41) and
  TLV320AIC3105 on the #32–#37 set (SM page 49), **confirmed (manual)**; one parts inventory
  listing AK4951AEN for both sets is wrong. See
  [hardware-reference.md](hardware-reference.md).
- **Sensors:** ten sub-CPU readings, not nine. **FPGA DMA:** channel 1, not 0.
  **IC41 / IC181:** touch controller / GNSS module.

**Disagreements with Open705, recorded 13 Dec 2026** (source: Open705 (MIT), va3bpf, commit
4fc97be; both sides kept):

- **`FB A3` has a caller.** Section 2 says `A3` has no E1.40 caller. Open705 sees stock send
  `FB A3` at power-on (between `FB A4` and `FB A1`) and again at power-off, in its emulator
  running unmodified E1.40, and reads it as switching the STM32's backlight PWM on ([FW], [VM]).
  Not rechecked here.
- **Sub-CPU escaping.** This page's traced stock encoder escapes `0xFB`–`0xFF` only. Open705's
  notes say values `0xF0`–`0xFF` never appear bare, and its own encoder escapes from `0xF0`; the
  STM32's decoder (`FF x` → `0xF0 | x`) accepts both. For stock's wire the static trace here
  stands; a replacement may escape the wider range safely.
- **Bluetooth escaping.** Section 11 says a data byte `Fx` is sent `FF x`; Open705's driver
  escapes `FA`–`FF` only. Not rechecked.
- **Control byte 2 at power-on.** [front-panel.md](front-panel.md#the-sub-cpu-report) reads
  `FC 02 xx FE` as the main CPU reporting its power state (`04`, `05`, `15`, `06` at key-up);
  Open705 reads byte 2 as output bits (RX LED, TX LED, `TEMP_PWS`, `BT_TEST`, `BTHOP`), which
  explains the same values as `TEMP_PWS` on, plus the RX LED, plus `BTHOP`, and the TX LED at
  key-up. This page's own reading (lamps in bits 0–1, bits 2–4 unresolved) fits Open705's.
- **The FPGA-to-DSP stream.** [signal-chain.md](signal-chain.md#the-converters-and-their-clocks)
  quotes a secondary 12 kHz at 36 kHz; Open705 measured 48,000 complex samples a second on a radio
  (section 5).
- **Clock rates in Open705's DSP notes** (66.67/33.3 MHz) differ from this page's P1φ 64 MHz /
  P0φ 32 MHz; Open705's hook and SD code use 64/32 MHz, and its own radio timing is consistent
  with 64 MHz. See [hardware-reference.md](hardware-reference.md#8-open-questions).

## Evidence

Every fact above carries its own mark and source in place; this table gathers them by section.
"Static" means study of 705E140 (MAIN, the IC553 configuration flash and the STM32 image shipped
with it); Open705 is cited as in the body. Disagreements are in the section above.

| Claims | Source | Confidence |
|---|---|---|
| Boot and hand-over: bootstrap, slot choice, peripheral bring-up, the DSP and FPGA start, the C5517's `DSP_PD` condition, Open705's SD-boot hook (section 1) | 705E140; the service manual for nets; Open705 `hook/` and `docs/ic705/*.md` | confirmed (static); `DSP_PD` and the SHARC start confirmed (radio) by the Open705 project; the hook Open705's claim, not reproduced |
| Inter-processor links: the sub-CPU frames and status mirror, the RSPI3 command words (section 2) | 705E140 and the STM32 image; Open705's reading of both | confirmed (static); several fields confirmed (radio) by the Open705 project; the rest Open705's claim |
| Receive chain control words (section 3) | 705E140's RSPI3 and latch writers; the service manual; Open705's relay and receive tests | confirmed (static) and (manual); named effects confirmed (radio) by the Open705 project |
| Transmit request gate, key and unkey, sources, thermal and supply limits, timers, behaviour if MAIN dies; the calibration records (section 4) | 705E140's transmit paths; the service manual; Open705's meter, calibration and transmit notes | confirmed (static); Open705's ALC behaviour confirmed (radio); calibration addresses Open705's claim; no SWR or over-current trip found; independent dekey unknown |
| Scope, audio streams and I/Q (section 5) | 705E140's SSIF and DMA set-up; Open705's 48 kS/s I/Q measurement | confirmed (static); the I/Q rate confirmed (radio) by the Open705 project |
| USB, audio, WLAN and serial interfaces (section 6) | 705E140's USB, CDC and SimpleLink drivers; the operating manuals; Open705's own USB0 driver on a radio and its charger-detect reading | confirmed (static) and (manual); what a real host needs from USB0 confirmed (radio) by the Open705 project; the charger values Open705's claim |
| Settings, memory, EEPROM, SD and update: the five blocks and save worker, operating-state slots, memories, DV history, touch calibration, the tagged top blocks (section 7) | 705E140's EEPROM driver and save paths; Open705 `docs/ic705/BOARD.md` for the tags and format-on-mismatch | confirmed (static); the tags Open705's claim |
| CI-V notes: lookup function and flag fields (section 8) | 705E140's dispatcher | confirmed (static) |
| DV transport and routing (section 9) | 705E140's RSPI0 driver; the public D-STAR specification | confirmed (static); the audio split between the DSPs unknown |
| GNSS, battery and power-save (section 10) | 705E140; the service manual; Open705's GNSS start-up sequence | confirmed (static) and (manual); the GNSS command set Open705's claim; the battery's counts-to-volts law unknown |
| Bluetooth and WLAN remote (section 11) | 705E140's SCIF4 and WLAN-manager code; Open705's WLAN power sequence and its radio test of it | confirmed (static); the WLAN module's failed calibration when powered off too soon confirmed (radio) by the Open705 project; the delays Open705's claim |
| Front controls, touch and display: the STM32 key ladders, encoders, touch (section 12) | the STM32 image and 705E140; Open705's touch measurements | confirmed (static); touch behaviour confirmed (radio) by the Open705 project |
| Getting started (section 13) | the sections above | as there; the replacement requirements inferred |

## Credits

The static study of 705E140 is this project's, with an independent static analysis checking
several readings and the 705 Emulator session's (icom-emu, MIT) traces behind it. Nets and parts
are Icom's, from the service manual, cited by page. The radio measurements and the readings marked
as Open705's are va3bpf's (Open705, MIT), restated, not copied.
