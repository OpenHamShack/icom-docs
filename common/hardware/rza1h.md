# The Renesas RZ/A1H as Icom uses it

All four radios run their main firmware on a Renesas RZ/A1H: an ARM Cortex-A9 with 10 MB of
on-chip RAM, no internal flash, and a large set of on-chip peripherals (eight SCIF UARTs, five
RSPI SPI channels, several RIIC I²C channels, six SSIF audio ports, a 16-channel DMA controller,
the VDC5 display controller and an OpenVG graphics processor). Icom fits it the same way every
time: a 48 MHz crystal on the USB clock pins, a quad-SPI NOR flash on the SPI multi-I/O bus
that the chip executes in place, and the firmware copied into on-chip RAM to run. The IC-7610
is the exception that proves the rule: it carries **two** RZ/A1H chips, one running the radio
and one drawing the whole screen, each with its own image in the update file. Knowing the chip matters because the clock tree sets every baud
rate and timer period in the firmware, because the cache set-up decides what homebrew code must
do before it runs, and because the boot mode and debug pins decide how a dead radio can be
reached at all. This page covers the chip-level facts: parts, clocks, RAM, caches, boot, the
watchdog and the
IC-7610's two CPUs. Which peripheral channel carries what is on
[peripheral-map.md](peripheral-map.md).

See also: [peripheral-map.md](peripheral-map.md), [flash-eeprom.md](flash-eeprom.md),
[debug-access.md](debug-access.md), [display.md](display.md),
[../firmware/memory-map.md](../firmware/memory-map.md),
[../firmware/boot-chain.md](../firmware/boot-chain.md).

## The parts

| | IC-7300 | IC-9700 | IC-705 | IC-7610 |
|---|---|---|---|---|
| Main CPU | IC301 R7S721000VCFP | IC101 R7S721001VCBG | IC701 R7S721001VCBG | IC4001 R7S721001VCBG |
| Second RZ/A1H | none | none | none | IC6001 R7S721001VCBG, the display ("SUB") CPU |
| Package (from the suffix) | QFP ("FP") | BGA ("BG") | BGA | BGA, both |
| Clock crystal | X301 CR-1017, 48.000 MHz on USB_X1/USB_X2 | X101 CR-1017, 48.000 MHz | X701 CR-1017, 48.000 MHz | X4021 and X6021, CR-1017, 48.000 MHz, one per CPU |
| External SDRAM | none | IC102 MT48LC4M16A2P, 64 Mbit (8 MiB) on CS3 | none known | IC5101, IC5151 MT48LC4M16A2P, 64 Mbit (8 MiB) each |

The R7S721000 and R7S721001 are the same die in different packages as far as these radios are
concerned: the same register map, the same 10 MB of RAM, and the IC-7300 firmware's peripheral
addresses are the ones the other three use. Nothing found so far depends on the difference.

## Clocks

The RZ/A1H can take its clock from a 10–13.33 MHz crystal on EXTAL (clock mode 0) or from a
48 MHz crystal on USB_X1 (clock mode 1). Every one of these radios has a 48 MHz crystal, which
fixes the peripheral clocks of clock mode 1:

| Clock | Value in clock mode 1 | What uses it | Evidence |
|---|---|---|---|
| P0φ | 32.00 MHz | OSTM, MTU2, WDT | 7300: OSTM0 compare 32000 is exactly 1 ms. 9700: MTU2 ch3 compare step 8000 is exactly 250 µs. 705: MTU2 ch4 step 8000, the same |
| P1φ | 64 MHz | RSPI, RIIC, **SCIF** (the baud-rate generator) | fixed in clock mode 1 for every FRQCR setting (Renesas Table 6.3); confirmed by the SCIF baud rates — IC-9700 SCIF4 38400 baud at BRR `0x33` and SCIF3 clock-synchronous 2.0 Mbit/s at BRR `0x07` both compute only at P1φ = 64 MHz |
| Bφ | 128 MHz | internal bus | the same table; also sets the boot ROM's serial-flash clock (Bφ/8 = 16 MHz) |
| CKIO | 64 MHz | external bus clock | Table 6.2: USB_X1 × 4/3 |
| CPU (Iφ) | ≈ 383–384 MHz (**radio**) | the Cortex-A9 | 384, 256 or 128 MHz depending on FRQCR; the reset values (FRQCR `H'0335`, FRQCR2 `H'0003`) give 128 MHz, so the firmware raises it. A real radio measured SCIF0 at −140 ppm with P1φ = 64 MHz, giving ≈ 383–384 MHz. The IC-9700's bootstrap writes FRQCR = `0x5035` and FRQCR2 = `0x0001` as its first peripheral stores, which selects Iφ = PLL × 1/1, so 384 MHz (**confirmed (static)**, traced execution of E1.50, 11 Dec 2026). The "400 MHz" figure in some notes is the clock-mode-0 maximum |

The timer arithmetic is the strongest evidence. Three different firmware images program their
system ticks with round numbers that only come out exact at 32 MHz. The OS tick is OSTM0 on the
IC-7300 (1 ms). The fast tick is MTU2 ch3 on the IC-9700 (250 µs) and MTU2 ch4 on the IC-705. On real silicon
(IC-9700 captures, 3 Dec 2026) OSTM0 in interval mode **counts down from CMP and reloads each
tick** — it is not a free-running up-counter; `TT` freezes `CNT` and `STBCR5` gates its clock. (The
free-running counter used for microsecond busy waits is OSTM1.) The shared emulator now has a
firmware-free qtest for this and for the DMAC `CHCFG.REN` consume, SPIBSC XIP-SSL retention, ETHER
`EDRRR.RR` set-only and the VDC5 `DISP_SEL=LOWER` pass-through behaviours, in `hw/rza1/tests/` — the
LOWER case was fixed to match the radio (which treats LOWER as pass-through; confirmed (radio), see
[../../ic9700/signal-chain.md](../../ic9700/signal-chain.md)) in icom-emu `bbdeb74`. One VDC5
behaviour is still being reconciled: on `BACK`, the real radio fills the whole display, and the
emulator is to be changed to match (fix pending).
Renesas's clock table fixes P0φ, P1φ and Bφ in clock mode 1 whatever FRQCR holds; only the CPU
and image-processing clocks depend on it. On the IC-9700 the radio's ≈ 384 MHz now has its
register to match: the bootstrap's FRQCR write of `0x5035` (above). FRQCR itself has still not
been read back on a running radio.

The clock mode is set by the MD_CLK strap (P0_2) during reset, and the spread-spectrum clock
generator by MD_CLKS (P0_3, 1 = on). The SSCG modulates every peripheral clock except a fixed
list that includes the SCIF, OSTM, MTU2, CAN and SCI. On the IC-7610 MD_CLKS is pulled low, so
it is off there; the other radios' MD_CLKS levels have not been read.

Both IC-7610 CPUs have their own 48 MHz crystal, so they run from independent clocks. Anything
timed across the two (the mailbox, the serial handshake) cannot assume a shared clock.

## On-chip RAM

The RZ/A1H has 10 MB of on-chip RAM at `0x20000000`–`0x209fffff` and no internal flash. All four
radios load the main image into it at `0x20005000`. On the IC-7300 the image, its `.bss`, heap
and stacks reach `0x205dcf5f`, the region `0x205dd000`–`0x2080afff` is never written by the
firmware, and the top of RAM holds page tables, GPU/DMA memory and the frame buffer (all three
uncached). The full maps are in [../firmware/memory-map.md](../firmware/memory-map.md).

The RAM is fast and close, which is why Icom gets away without SDRAM on the IC-7300 and IC-705.
The two radios with SDRAM use it for bulk data the CPU does not execute: the IC-9700
decompresses its graphics pack (about 6 MiB) to SDRAM at `0x0c000000`, and on the IC-7610 the
main CPU keeps its 30-second audio recorder on CS3 while the display CPU uses CS3 as working
memory (its frame buffers are in its own on-chip RAM).

## Caches, MMU and the L2 controller

The Cortex-A9 has its own L1 instruction and data caches. Behind them the RZ/A1H has an Arm
PL310 (CoreLink L2C-310) L2 cache controller at `0x3ffff000`: revision r3p2, 128 KB, 8 ways,
two master and two slave ports, lockdown by line but not by master, no speculative read. The
geometry is a property of the chip, so it holds for all four radios. The IC-7300 firmware brings it up in the textbook
order: it reads the cache ID, configures the auxiliary control register, invalidates by way
(`REG7_INV_WAY`, `0x3ffff77c`) and polls until the hardware clears the bits, then enables the
cache. An emulator that does not self-clear `REG7_INV_WAY` hangs there for ever. That was the
first hang the IC-7300 emulator ever hit.

The MMU is used for attributes, not translation. The bootstrap builds a flat table at
`0x20000000` and turns on the MMU and caches. It turns them off again before jumping to the
main image. The main image then builds its own tables, still identity-mapped. On the IC-7300,
RAM up to `0x207fffff` is cached and executable, `0x20800000` and above is execute-never, and
`0x2080d000` and above is uncached (the OpenVG and DMA memory and the frame buffer). Two
practical consequences follow:

- code loaded into the free region (homebrew, a patch's appended code) needs a D-cache clean
  and an I-cache invalidate before it runs;
- any buffer a DMA channel or the VDC5 reads from cached RAM needs a D-cache clean first. The
  IC-7300 firmware does exactly this before arming a DMA transfer (`mcr p15,0,r0,c7,c10,1`
  and `dmb` over the buffer).

The IC-7610's and IC-705's cache and MMU set-up has not been traced. The emulators run them with
the same model and they boot, which says only that nothing they do contradicts it.

**The IC-9700's L2 (12 Dec 2026).** Stock E1.50 enables the PL310 as well: it reads the auxiliary
control register for the way count (at `0x20106c3c`) before enabling the cache (**confirmed
(static)**, read from the code). On a real radio the auxiliary control register reads
`0x02020000` (2 Dec 2026; **confirmed (radio)**). After OpenHamShack's hook has run, the L2 is
off: its control register (`0x3ffff100`) read **0** on silicon, ten times over, on 11 Dec 2026
(**confirmed (radio)**). The hook cleans and invalidates by way (writes `0xff` to `0x3ffff7fc` and
polls it back to 0), syncs (`+0x730`), then writes the control register 0 and issues a DSB
(**confirmed (static)**, read from the hook). An earlier run's read of `ffffffff` there was a
placeholder value that was never overwritten, not a hardware reading.

**The CPU with the MMU off (IC-9700).** An image that writes SCTLR = `0x00c50078` (MMU, D-cache,
I-cache and branch prediction all off) reads it back on the radio as **`0x08c50078`**: bit 27,
NMFI (non-maskable FIQ), reads 1 on this chip whatever is written (**confirmed (radio)** for the
read-back; the meaning of the bit is from Arm's architecture manual, **inferred** as applying
here). With the MMU off, every data access is Strongly-ordered: nothing is allocated in L1 or L2
and stores are not merged. LDREX and STREX on Strongly-ordered memory are implementation-defined
on the Cortex-A9, so code that runs with the MMU off should not rely on exclusive accesses
(**inferred**, from the Arm Architecture Reference Manual §B3.2 and the Cortex-A9 TRM).

## The interrupt controller (GIC)

The GIC's distributor is at `0xe8201000` and its CPU interface at `0xe8202000`. Two properties
matter to anyone taking interrupts over from stock firmware (Renesas RZ/A1H hardware manual
R01UH0403EJ0700 Rev. 7.00, §7.3, §7.6.1 and Table 7.4; **confirmed (manual)**):

- **The target registers are writable.** ICDIPTR0–7 (IDs 0–31) are read-only, but ICDIPTR8–146
  (IDs 32 and up) are read/write, reset to 0, and the manual's initial-settings procedure says to
  write `H'01` into the field of every ID used. A model that treats ICDIPTR as read-as-zero (the
  generic uniprocessor GIC rule) is wrong for this chip. Not yet read back on a radio.
- **Some configuration registers have a required value.** ICDICFR14 (`0xe8201c38`, IDs 224–239)
  is read/write and must hold `H'55555555`, all level-sensitive.

**What stock IC-9700 firmware sets** (**confirmed (static)**, observed by traced execution of
E1.50, 12 Dec 2026). The bring-up (called from `0x20105c20`) writes ICDIPTR = `0x0f` to every
shared interrupt byte by byte, then `0x01` to the 53 IDs it uses (32, 34, 35 and 237–240 among
them). IDs it does not re-target keep `0x0f`, among them ETHERI (359). Priorities default to
`0x7c`; then 237–240 (SCIF4) get `0x10`; 56 (DMAINT15), 235 (RXI3) and 359 (ETHERI) `0x18`; 78
(GR3_VLINE0) `0x20`; and 130–133 (OpenVG) `0x30`. Stock writes ICDICFR14 as exactly
`H'55555555`, and the word for IDs 128–143 as `0x5555f555` (130–133 level, 134 and 135 edge).

**The CPU interface ignores a binary-point write below its minimum** (**confirmed (radio)**,
measured on an IC-9700, 15 Dec 2026). With five priority bits the Secure minimum for ICCBPR is 2.
Writing 0 left the register at its previous value, even after a DSB; writing 2 took effect. The GICv2
architecture would clamp such a write to the minimum, but this part discards it. Replacement firmware
should write ICCBPR = 2, never 0. FreeRTOS's Cortex-A9 port, for one, checks for BPR ≤ 2.

**CPU-interface state after stock E1.50 hands over** (**confirmed (radio)**, read on an IC-9700 after
stock E1.50 and an SD-card loader, 15 Dec 2026): ICCICR 1 (enabled), from a register census taken before the
successor's first GIC write. (Corrected 15 Dec 2026: an earlier reading of 0 was the successor's own state
after it disabled the interface.) ICCPMR `0xF8`, ICCBPR 3, ICCABPR 3,
ICCRPR `0xFF`, ICCIIDR `0x3901043B`, ICDICTR `0xFC31` (Security Extensions present), CPSR
`0x60000193`, SCR 0. The processor is still in Secure state.

**Stock never leaves Secure state** (**confirmed (static)**, IC-9700 E1.50): there is no write to SCR,
SDER or NSACR, no SMC and no entry to monitor mode anywhere in the bootstrap or the main image.
Stock's CPU-interface bring-up, in order: ICCICR off; a priority-bit probe (`0xFF` reads back
`0xF8`, five bits; IDs 0–31 set to `0x7C`); ICCICR on; ICCBPR 3; ICCPMR `0xFF`. Its 1 MB section for
`0xE8200000` is Device, execute-never, NS = 0.

## Boot

The boot ROM samples the boot-mode pins at reset. In serial-flash boot (Renesas's "boot mode
3") it executes from the on-chip ROM at `0xffff0000` (high vectors), sets the SPI multi-I/O bus
controller to external-address read mode with a plain read command (opcode `03h`, 3-byte
address, no dummy cycles, clock Bφ/8), uses `0x20020000`–`0x20023fff` as work RAM, and branches
to `0x18000000` in supervisor mode, Arm state, with IRQ and FIQ masked. That is how all four
radios start: a 64 KiB bootstrap at flash offset 0, then the A/B slot logic described in
[../firmware/boot-chain.md](../firmware/boot-chain.md). Each IC-7610 CPU boots from its own
flash in the same way: IC4201 is on the main CPU's SPI flash pins (RZM_SFL*), IC6211 on the
display CPU's (RZD_SFL*).

The boot-mode pins are MD_BOOT0 (P0_0), MD_BOOT1 (P0_1) and MD_BOOT2 (P7_0), and their encoding
is not binary: 1/0/1 (MD_BOOT2/1/0) is mode 3 and 1/1/1 is mode 5. The IC-7300's straps (P0_0
up, P0_1 down, P7_0 up, each 10 kΩ; confirmed from its service manual, PDF pages 23 and 64, as
jeskko first read them) are therefore mode 3, as he said. P0_2 and P0_3 are the clock-mode pins
MD_CLK and MD_CLKS; on the IC-7300 both are pulled up, so clock mode 1 with the spread-spectrum
clock on. The IC-7610's up-down-up-down pattern on P0_0–P0_3 reads as MD_BOOT0
high, MD_BOOT1 low, clock mode 1 and SSCG off. The full tables, and the eSD boot mode that
might one day offer a recovery route, are in [debug-access.md](debug-access.md).

Two properties of mode 3 matter beyond the first instruction. While the vectors are still high,
any exception other than reset leaves the PC looping at its vector in the ROM, so the bootstrap
must clear SCTLR.V before anything can fault. And because the ROM only ever sends a plain
`03h` read, a reset that arrives while the flash is busy (mid-erase) can leave the chip unable
to boot; see [../firmware/update-mechanism.md](../firmware/update-mechanism.md).

## Low-power states

The RZ/A1H has a software standby, in which WFI stops the clocks and only an external IRQ, NMI
or the RTC alarm can wake the chip, and a deep standby, which keeps I/O states and records the
wake cause. The radios use both for their "off" state:

- **IC-7610.** "Off" is the loop `0x20043b74`: it sets STBCR1, executes WFI and waits for the
  POWER key, which is P1_6, **IRQ6** (GIC 38, handler `0x200439d8`, a 90 ms qualification while
  `PDV` on P2_0 is high). Remote standby keeps the CPU running and never executes WFI
  ([../../ic7610/hardware-reference.md](../../ic7610/hardware-reference.md#power-key-off-and-remote-standby)).
  Corrected 25 Dec 2026: earlier versions put the key on IRQ5, armed in the INTC but never
  enabled in the GIC; the 7610 pages had already moved it to IRQ6.
- **IC-9700.** "Off" is software standby: switching off sets STBCR1 and parks the CPU on
  `wfi`, and the POWER key (P1_5, IRQ5) resumes it with no reset. As on the IC-705, the CPU's
  regulators are not switched, so it stays powered whenever DC is present; a power-on reset
  needs DC removed. The only software reset is the updater's deliberate watchdog restart
  (IC-9700 session test results (forum claims), 22 Nov 2026, claim 18). **This is now confirmed
  on a real IC-9700 (E1.50), 2 Dec 2026:** a POWER off/on keeps the main CPU running and resumes
  it without a reset; only a DC cycle or the watchdog resets the CPU. The RZ/A1H's own on-chip
  RTC was observed **not running** on this radio (2 Dec 2026, OpenHamShack), so its RTC-alarm
  standby wake is not in use; the IC-9700 carries a separate RX-8803LC RTC on RIIC1
  ([peripheral-map.md](peripheral-map.md)) (**confirmed (radio)**).
- **IC-705.** Its CPU is never unpowered: the regulators that feed it have their enable pins
  tied to their inputs, so it runs whenever a battery or DC supply is there. Switching off
  (E1.40, the sequence at `0x20078644`) ends in deep standby, woken by the POWER key (PWRK),
  and the chip records the wake cause in DSFR (`0xfcff1808`); `0x8400` means a PWRK wake with
  IOKEEP set. At the end of an SD-card update, or when a wake source (DCIN, VBUS or P5_9) is
  already asserted, the same sequence pulses the sub CPU's reset (SCRES) and resets the chip by
  watchdog instead, so the radio restarts without a key press. PWRDS (P10_3), once read as a
  power-hold line, drives the POWER LED.
- **IC-7300.** The emulator still burns host CPU in this state, which is how its use of
  software standby was noticed. The register sequence has not been traced.

## The watchdog

The watchdog's reset control register, WRCSR (`0xfcfe0004`), carries WOVF in bit 7: set when the
counter overflows in watchdog mode. The flag survives the internal reset it causes, and **while
WOVF is still set, a further overflow does not reset the chip** (Renesas RZ/A1H hardware manual
R01UH0403EJ0700, chapter 12, **confirmed (manual)**). Clearing it takes a read of WRCSR that
returns the flag set, then the keyed write the manual gives. Two consequences for anything that
runs between the bootstrap and stock:

- Code that starts after a watchdog restart and arms the watchdog again, to recover from its own
  hangs, must clear WOVF first, or its first hang stops the CPU instead of resetting it.
- Stock reads WOVF to tell a watchdog restart from a power-on (on the IC-9700, "On or off after a
  restart" in [../../ic9700/hardware-reference.md](../../ic9700/hardware-reference.md)). Code
  that clears the flag before stock runs therefore makes a watchdog restart look like a power-on
  to stock (**inferred**). Whether Icom's own bootstrap clears it before the main image runs is
  **unknown**: it has not been read on a radio.

## The IC-7610's two CPUs

The IC-7610 service manual's parts list gives two R7S721001VCBG on the main unit: IC4001 and
IC6001. The block diagram labels IC6001 "SUB CPU". Each has its own 48 MHz crystal, its own
8 MiB EN25QH64A boot flash and its own JTAG and trace nets (M-prefixed for IC4001, D-prefixed
for IC6001). One NJU7704F3 voltage detector, IC4231, drives both CPUs' system reset and TRST
through diodes.

| | IC4001 (main) | IC6001 (display / "SUB CPU") |
|---|---|---|
| Boot flash | IC4201 EN25QH64A | IC6211 EN25QH64A |
| Crystal | X4021 48 MHz | X6021 48 MHz |
| External bus | RZM_* (CS1, CS2, CS3) to IC5001 | RZD_* (CS2, CS3) to IC5001 |
| Display | none: the main image has no VDC5 or OpenVG reference | VDC5 channel 0, `LCD_*` parallel RGB565 to IC6301 (LVDS); VDC5 channel 1, `ELCD_*` parallel RGB565 to IC6201 (DVI); draws with OpenVG and FreeType |
| Other nets on its sheet | CI-V, LAN, SD, USB, scope SPI, DSP/FPGA control, EEPROM, RTC | tuner (TSTB1–4, TCLK, TDAT), meters, fan, keys, the DVI and LVDS links |
| Firmware | domain 1 of the `.dat`, decoded | domain 2 of the `.dat` (`SX3864 V3.91`), decoded and booted in the emulator |

The two CPUs meet in IC5001, a Lattice MachXO2-1200 that the block diagram calls the "COMM
FPGA". Both CPUs' address and data buses, the SDRAM pair and a separate "FC_" bus all run to
it. The two CPUs talk through a dual-port RAM that both see at `0x08000000` on CS2, most likely
inside IC5001 (inferred): the main CPU writes what the screen should show, a paint request and
then a frame request, and the display CPU reads it and draws, with a write-then-poll handshake (confirmed in the emulator;
see [../../ic7610/firmware.md](../../ic7610/firmware.md)). The "doorbell interrupt alongside" that
this page once added is the display CPU's GIC 41, DMAINT0, the end of its latch-bus DMA, not a
mailbox interrupt (confirmed (static), 25 Dec 2026).
The main CPU itself draws nothing. It is the source of the operate data, and passes it to the
display CPU through the CS2 dual-port RAM, on the bus both CPUs run to IC5001; there is no internal CI-V feed. (Corrected
25 Dec 2026: this page still said the main CPU received the operate data as CI-V frames on
SCIF3 from an unidentified "sub CPU". SCIF3 is the [REMOTE] jack's CI-V port, corrected on the
7610 pages on 8 Dec 2026; see [../../ic7610/civ.md](../../ic7610/civ.md).) A 16-bit mailbox on
CS1, once read as the CPUs' link, is not used for that; its one known use is the [USB 2] I/Q
state word from CI-V `1A 0B`, which goes to IC5001's logic
([../../ic7610/firmware-implementation.md](../../ic7610/firmware-implementation.md#5-scope-and-iq)). The serial handshake on the SCI at `0xe800b800`, which the 7610 notes
also give to the display CPU, more likely goes to the display unit's front-panel MCU IC101 (see
[../links/front-panel.md](../links/front-panel.md)). That IC5001
arbitrates the shared SDRAM and holds the dual-port RAM is **inferred** from the nets. Its
logic has not been seen.

The display CPU's firmware is the `.dat`'s domain 2: autokey (starting value 136) and LZSS,
decoding to a 1,908,076-byte ARM image loaded at `0x20005000` with its entry at `0x20005040`,
which boots in the emulator. A fallback set of the display fonts, icons and logo is appended in
that domain-2 slot (corrected 24 Nov 2026), so no chip dump is needed for a working set. The
stock updater maps the same body into either IC6211 bank. Domain 3 is autokey (seed
`0xcc`, counter `0x40`) then LZSS (corrected 24 Nov 2026 from "plain LZSS"), no ARM code, decoding
to `0x7a8690` = 8,029,840 bytes, most likely the Arria V's image (plausible). Both corrections are
from an independent static analysis, 24 Nov 2026 verification, folded as the 7610
session's Advance 66 (icom-emu `feature/7610-fw` `8c1689d`). See
[../../ic7610/firmware.md](../../ic7610/firmware.md) and
[../links/multi-cpu-images.md](../links/multi-cpu-images.md).

## Disagreements and open points

- **P0φ: 32 MHz or 33.33 MHz.** The emulator's `ostm.c` and `mtu2.c` use 32 MHz (P0φ),
  from the 48 MHz crystal and clock mode 1. (`scif.c` previously also used 32 MHz; it now uses
  P1φ = 64 MHz — the SCIF baud-rate generator runs on P1φ, not P0φ, corrected in the emulator.)
  Its `wdt.c` comment says 33.33 MHz and `rspi_v2.c` assumes P1φ = 66.67 MHz. Those two are the
  clock-mode-0 figures from a 13.33 MHz crystal, which no radio here has. The firmware's own timer
  constants back 32 MHz. The WDT and RSPI comments are very likely wrong; RSPI bit rates computed
  from them are about 4% high.
- **CPU clock "400 MHz".** The IC-7300 README picks its emulator `-icount` setting to match
  "the real 400 MHz". With a 48 MHz crystal the CPU runs at about 384 MHz — now borne out on a real radio, where SCIF0 measured −140 ppm at P1φ = 64 MHz (so ≈ 383–384 MHz).
- **IC-7300 MTU2 tick: 250 µs (resolved).** The IC-7300 README's peripheral table called it
  "the 500 µs system tick". The IC-7300 session confirmed 250 µs: TGRA_3 steps by 8000 at
  32 MHz, and measured UI tick rates agree. The README was corrected on icom-emu main on
  22 Nov 2026.
- **Boot straps: mode 5 or mode 3 (resolved).** Earlier versions of this page read jeskko's
  1/0/1 as binary 5. Renesas's Table 3.1 assigns 1/0/1 to mode 3; the strap levels and the
  observed boot agree. P0_2 and P0_3 are MD_CLK and MD_CLKS, not boot-mode pins.
- **IC-7610 "no separate display CPU".** The firmware-only IC-7610 hardware note concluded that
  the display is scanned out "by an external device (the FPGA, likely) … and not a separate
  display CPU". The service manual settles it the other way: IC6001 is a second RZ/A1H and
  drives the LCD. The note's own later sections and `memory-map.md` already follow the manual.
- **IC-7610 SCI peer.** The 7610 notes give the SCI at `0xe800b800` to the display CPU, and
  earlier versions of this page followed them. The service manual runs its nets (LTXD/LRXD/FRES)
  to the display unit's RX MCU IC101, and the traffic is the family front-panel protocol, so
  [../links/front-panel.md](../links/front-panel.md) reads the peer as IC101 (inferred). The display
  CPU's own link, once read as the CS1 mailbox and then as SCIF3, is the CS2 dual-port RAM
  (below).
- **IC-7610: the display CPU's image, its link and the CS3 frame buffer (superseded 24 Nov 2026,
  Advances 54 and 60).** Earlier versions of this page said the display CPU's firmware was not
  identified, that domain 2 is the Arria V's bitstream and domain 3 the display image by size,
  that the main CPU writes a rendered screen by DMA to CS3 for the display CPU to scan out, and
  that the display CPU is most likely the SCIF3 peer. Domain 2 is the display CPU's image and
  boots in the emulator; the CS3 DMA path is the main CPU's 30-second audio recorder; the display
  CPU draws the screen itself; and the two CPUs talk through the CS2 dual-port RAM. SCIF3 has no
  internal peer: it is the [REMOTE] CI-V port (corrected 8 Dec 2026,
  [../../ic7610/civ.md](../../ic7610/civ.md)). See [../../ic7610/firmware.md](../../ic7610/firmware.md).
- **IC-705 power hold (superseded).** The IC-705 session handover of 22 Nov 2026 read PWRDS
  (P10_3) as a hold line that keeps the supply on, and earlier versions of this page said the
  firmware powers off by dropping it. The service manual's block diagram draws PWRDS into Q81,
  "POWER LED", and MAIN 1/8 has no switch on the CPU's supplies; icom-emu commit `9865d8e`
  corrects the reading, and the emulator, built that way, restarts after an update with no key
  pressed.
- **L2 cache on the other radios.** The IC-7300's L2 bring-up has been traced, and since
  12 Dec 2026 the IC-9700's enable is read from its code too (above); the IC-705's and IC-7610's
  have not. The geometry (r3p2, 128 KB, 8 ways) is now settled from Renesas's manual for all four;
  the emulator's cache-type value, which it describes as "plausible", should be checked against it.
- **GIC target registers (12 Dec 2026).** Some emulator models, and code written against them,
  treated ICDIPTR as read-as-zero, write-ignored, the generic uniprocessor GIC rule. Renesas's
  manual makes ICDIPTR8–146 read/write on the RZ/A1H, and stock IC-9700 firmware writes them.
  A radio read-back is still to do.

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| CPU part numbers, IC-9700 | IC-9700 Service Manual, parts list (PDF page 22) | confirmed |
| CPU part numbers, IC-7610 (two) | IC-7610 Service Manual, parts list (PDF page 19); MAIN unit inside view (PDF page 7); block diagram (PDF page 77) | confirmed |
| CPU part number, IC-705 | IC-705 Service Manual, May 2021 addendum, MAIN 6/8 (PDF page 45); IC-705 session handover, 22 Nov 2026, §1 | confirmed |
| CPU part number, IC-7300 | IC-7300 Service Manual (S-15218XZ-C1), parts list, PDF page 22 | confirmed |
| 48 MHz crystals | IC-9700 SM parts list (PDF page 23, X101); IC-705 SM (PDF page 45, X701); IC-7610 SM parts list (PDF page 20, X4021, X6021); IC-7300 SM parts list (PDF page 22, X301 CR-1017) and MAIN-2 (PDF page 64, on USB_X1/X2) | confirmed |
| P0φ = 32 MHz | `hw/rza1/ostm.c:75-91` (OSTM0 CMP 32000 = 1 ms); IC-7300 session, message of 22 Nov 2026 (TGRA_3 += 8000, 250 µs); IC-9700 session handover, 22 Nov 2026, §1 (MTU2 ch3 TGRA += 8000, 250 µs); IC-705 session handover, 22 Nov 2026, §1 (TGRA_4 = 8000) | confirmed |
| P1φ 64 MHz, Bφ 128 MHz, CKIO 64 MHz in clock mode 1 | Renesas, *RZ/A1H Group, RZ/A1M Group User's Manual: Hardware*, R01UH0403EJ0700 Rev. 7.00 (Sep 2024), §6.3, Tables 6.2 and 6.3, pp. 6-5, 6-6; the SCIF baud rates (IC-9700 SCIF4 38400 at BRR `0x33`, SCIF3 2.0 Mbit/s at BRR `0x07`) and SCIF0 −140 ppm on a real IC-9700 | confirmed (chip); P1φ = 64 MHz now backed on a radio through the SCIF baud generator |
| CPU ≈ 383–384 MHz | the FRQCR table highest setting; a real IC-9700 measured SCIF0 −140 ppm at P1φ = 64 MHz; the IC-9700 bootstrap writes FRQCR `0x5035`, FRQCR2 `0x0001` (traced execution of E1.50, 11 Dec 2026) | confirmed (radio) for the clock; the FRQCR write confirmed (static) |
| GIC implements 576 interrupt lines (`GICD_TYPER` ITLinesNumber 17); no source above ID 575 is wired | `GICD_TYPER` read back on a real IC-9700 | confirmed (radio) |
| MD_CLK / MD_CLKS on P0_2 / P0_3; MD_CLKS 1 = SSCG on; non-modulated peripherals | R01UH0403EJ0700, §6.1(7), §6.3 Tables 6.4 and 6.5, pp. 6-3, 6-6; §54.6 Table 54.11 note 2, p. 54-15 | confirmed |
| PL310 r3p2, 128 KB, 8 ways, 2 master and 2 slave ports, lockdown by line | R01UH0403EJ0700, §4 and §4.1, p. 4-1 | confirmed |
| Conflicting clock comments | `hw/rza1/wdt.c:9`; `hw/rza1/rspi_v2.c:50-51`; `machines/ic7300/README.md:356` | confirmed (that they conflict) |
| SDRAM parts | IC-9700 SM (PDF page 22); IC-7610 SM (PDF page 19) | confirmed |
| 10 MB RAM at `0x20000000`, image at `0x20005000` | `hw/rza1/rz_a1h.h:22-24`; [../firmware/memory-map.md](../firmware/memory-map.md) | confirmed |
| IC-9700 E1.50 enables the PL310 (AUX read for the way count at `0x20106c3c`); OpenHamShack's hook cleans and invalidates by way, syncs and writes CTRL = 0 | E1.50 code and the hook's code, read 12 Dec 2026 | confirmed (static) |
| IC-9700 PL310 AUX = `0x02020000`; CTRL (`0x3ffff100`) = 0 after OpenHamShack's hook (10 reads) | a real IC-9700 (E1.50), 2 Dec 2026 (AUX) and 11 Dec 2026 (CTRL) (OpenHamShack) | confirmed (radio) |
| SCTLR written `0x00c50078` reads back `0x08c50078` (bit 27, NMFI, reads 1) | a real IC-9700, 12 Dec 2026 (OpenHamShack image) | confirmed (radio); NMFI meaning and the exclusive-access hazard with the MMU off inferred (Arm ARM §B3.2, Cortex-A9 TRM) |
| ICDIPTR0–7 read-only, ICDIPTR8–146 read/write (reset 0), set `H'01` for used IDs; ICDICFR14 required `H'55555555` | R01UH0403EJ0700 Rev. 7.00, §7.3, §7.6.1, Table 7.4 | confirmed (manual); not read back on a radio |
| IC-9700 GIC bring-up: ICDIPTR `0x0f` to all SPIs, `0x01` to 53 used IDs (ETHERI 359 left `0x0f`); priorities `0x7c` default, 237–240 `0x10`, 56/235/359 `0x18`, 78 `0x20`, 130–133 `0x30`; ICDICFR14 `0x55555555`, IDs 128–143 `0x5555f555` | traced execution of E1.50, 12 Dec 2026 | confirmed (static) |
| PL310 at `0x3ffff000`, INV_WAY bring-up and poll | `hw/rza1/l2c.c:1-16`; jeskko's `ic7300-homebrew` `emu/peripherals/l2c.py` docstring | confirmed (IC-7300) |
| MMU attributes, cache maintenance before DMA | icom-emu `notes/memory-map.md:274-289`; `machines/ic7300/README-history.md:925-940` | confirmed (IC-7300) |
| Serial-flash boot is Renesas "boot mode 3"; 1/0/1 encoding | R01UH0403EJ0700, §3.2 Table 3.1, p. 3-1; Renesas application note R01AN5545EJ0100, *RZ/A1H Group: Example of Booting from Serial Flash Memory* | confirmed |
| Mode-3 ROM behaviour: high vectors, `03h` read, work RAM `0x20020000`–`0x20023fff`, branch to `0x18000000` in SVC with IRQ/FIQ masked; non-reset exceptions loop in ROM | R01UH0403EJ0700, §3.4, §3.5.2, §3.6.2, pp. 3-3, 3-4, 3-9 | confirmed |
| IC-7610 P0_0–P0_3 strap levels | IC-7610 SM, MAIN 5/11 (PDF page 88), R4001–R4004 | confirmed |
| IC-9700, IC-705 P0_0–P0_3 straps present | IC-9700 SM (PDF page 74, R101–R104); IC-705 SM (PDF page 45, R701, R702, R707, R708) | confirmed (present); levels not read |
| IC-7300 strap reading | IC-7300 Service Manual (S-15218XZ-C1), PDF pages 23, 64; first read in icom-emu `notes/memory-map.md:39-42` | confirmed; decodes to mode 3, clock mode 1, SSCG on |
| IC-7610 software standby wake | `hw/rza1/rza1_soc.c:220-238` | confirmed (emulator) |
| IC-7610 POWER key on IRQ6/GIC 38, wake handler `0x200439d8`, off loop `0x20043b74` (corrects IRQ5) | Main 1.45; an independent static analysis, 25 Dec 2026; [../../ic7610/hardware-reference.md](../../ic7610/hardware-reference.md) | confirmed (static) |
| IC-705 DSFR `0x8400` on a PWRK wake | IC-705 session handover, 22 Nov 2026, §1 and §5 | confirmed (emulator) |
| IC-705 CPU always powered: IC1 TPS62110, IC2/IC3 ADP2370 with EN tied to their inputs | IC-705 Service Manual Addendum S-15707XZ-C1, MAIN UNIT (1/8) (PDF page 40) | confirmed |
| IC-705 PWRDS (P10_3) is the POWER LED, via Q81 | IC-705 Service Manual Addendum S-15707XZ-C1, block diagram (PDF page 167) | confirmed |
| IC-9700 switch-off: software standby (STBCR1, `wfi`), POWER resumes with no reset; CPU rails unswitched on DC; only software reset is the updater's watchdog restart | IC-9700 session test results (forum claims), 22 Nov 2026, claim 18; IC-9700 Service Manual, MAIN unit (pp. 72, 78); POWER off/on keeps the CPU running, a real IC-9700 (E1.50), 2 Dec 2026 | confirmed (disassembly, schematic, radio) |
| IC-9700 RZ/A1H on-chip RTC observed not running (RTC-alarm standby wake not in use); external RX-8803LC RTC present on RIIC1 | a real IC-9700 (E1.50), 2 Dec 2026 (OpenHamShack) | confirmed (radio) |
| A retained WOVF (WRCSR bit 7) stops the next overflow from resetting the chip; cleared by a read then the keyed write | R01UH0403EJ0700, chapter 12 | confirmed (manual); whether Icom's bootstrap clears it unknown |
| IC-705 switch-off: deep standby, or SCRES pulse and watchdog reset after an update or with a wake source asserted | icom-emu `machines/ic705/notes/bring-up.md` ("POWER key and power-off"), commit `9865d8e` | confirmed (emulator, E1.40) |
| IC-705 PWRDS as a power-hold line | IC-705 session handover, 22 Nov 2026, §1 and §5 | superseded |
| IC-7610 per-CPU flash, crystal, JTAG nets, shared reset IC4231 | IC-7610 SM, MAIN 5/11 and the sub-CPU sheet (PDF pages 88, 90) | confirmed |
| IC5001 joins both CPU buses and the SDRAM | IC-7610 SM, MachXO2/SDRAM sheet (PDF page 89) | confirmed (nets); role inferred |
| CS1 mailbox, SCI handshake | icom-emu `feature/7610-fw:notes/ic7610-emulation.md:731-748` | confirmed (emulator) |
| CS3 frame buffer written by the main CPU | same, `:429-451` | superseded (Advance 54): the audio recorder |
| Display CPU image is domain 2 and draws; CS2 dual-port RAM between the CPUs | icom-emu branch feature/7610-fw at fdc56d4, `notes/ic7610-emulation.md:2513-2533` (Advance 54), `:3017-3038` (Advance 60) | confirmed (static and emulator); inside IC5001 inferred |
| IC-7610 a published paint is drawn only on a frame the main CPU requests after it | an emulator run, 25 Dec 2026, stock Main and display images 1.45 ([../../ic7610/firmware.md](../../ic7610/firmware.md#the-cs2-mailbox-between-the-two-cpus)) | confirmed (emulator) |
| SCI peer is IC101, not IC6001 | IC-7610 SM, MAIN 5/11 (PDF page 88), front and display unit sheets (PDF pages 80, 81) | inferred |
| No VDC5 reference in the IC-7610 main image | icom-emu `feature/7610-fw:notes/ic7610-hardware.md:26-36` | confirmed (literal counts) |
| Domain 2 is an FPGA bitstream | `feature/7610-fw:notes/ic7610-updater.md:18-56` | superseded (Advance 54) |
| Domain 3 is autokey (seed `0xcc`, counter `0x40`) then LZSS, `0x7a8690` = 8,029,840 B decoded, no ARM code — supersedes "plain LZSS" (Advance 54) | an independent static analysis, 24 Nov 2026 verification, folded as the 7610 session's Advance 66 (icom-emu `feature/7610-fw` `8c1689d`); the 8.0 MB is header field `0x30`, see [container-format.md](../firmware/container-format.md) | confirmed (static, independent analysis) |
| Domain 3 = display CPU's image | size only | inferred |

Credits: the RZ/A1H register facts, the IC-7300 clock derivation and the L2/MMU findings are
jeskko's (icom-emu `notes/` and `hw/rza1/`, MIT). The IC-9700, IC-705 and IC-7610 timer and
standby facts come from the respective Emulator sessions. Part numbers and nets are from Icom's
service manuals, cited by page.
