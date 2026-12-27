# Debug access: JTAG, SWD, consoles and boot straps

A dead radio can only be reached through hardware, and it is reached in one of two ways. The
first is the main CPU's JTAG port, which lets a probe halt the RZ/A1H, read and write RAM, and
load a flasher that rewrites the boot flash with the chip still on the board. The second is
desoldering the flash and reprogramming it on a bench programmer (see
[flash-eeprom.md](flash-eeprom.md)). This page records what each radio offers for the first
way. It lists the JTAG headers and their pin-outs, the other processors' debug ports, whether
any serial console exists, and the boot-mode straps. The short version: the IC-7300 and
IC-9700 have a populated 10-way JST FLT socket wired to the main CPU's JTAG, and nothing in
hardware or firmware disables it. The IC-705 has the JTAG nets, and its parts list carries six
of the same sockets, but which of them reaches the CPU is not traced. The IC-7610 has the JTAG
and trace nets on both of its CPUs, and no matching socket in the main unit's parts list. No
radio has a firmware debug console. All four boot in the RZ/A1H's boot mode 3 (serial flash),
and Renesas's own boot-mode table now confirms that the IC-7300's strap levels encode exactly
that.

See also: [rza1h.md](rza1h.md), [flash-eeprom.md](flash-eeprom.md),
[../firmware/boot-chain.md](../firmware/boot-chain.md), icom-emu `docs/RECOVERY-IC7300.md`
(the IC-7300 JTAG recovery procedure).

## Main-CPU JTAG, side by side

| | IC-7300 | IC-9700 | IC-705 | IC-7610 |
|---|---|---|---|---|
| Connector | **J491**, JST 10FLT-SM2-TB (Icom 6510025142): 10-way, 0.5 mm FFC socket, populated | **J101**, the same part, populated | none drawn: the JTAG nets end at R728–R730 on the CPU sheet and appear on no other sheet; the parts list has six 10FLT-SM2-TB (J201, J551, J552, J601, J701, J901), none of them on a schematic page | none in the main-unit parts list; nets end at pull resistors near each CPU |
| JTAG nets | TCK, TMS, TDI, TDO, TRST, plus RESET (the IC-7300 sheet drops the M prefix) | MTCK, MTMS, MTDI, MTDO, MTRST, plus RES1 | the same, plus RES | main: MTCK, MTMS, MTDI, MTDO, MNTRST, MNSRST; display CPU: DTCK, DTMS, DTDI, DTDO, DNTRST, DNSRST |
| Trace port | not recorded | not recorded | not recorded | **yes**: MTRCLK, MTRCTL, MTRD0–3 (main); DTRCLK, DTRCTL, DTRD0–3 (display) |
| BSCANP | tied low by R311 (10 kΩ), no other connection (service manual, PDF pages 23, 64) | net present | net present | net present on both CPUs |
| Usable? | yes, by hardware and firmware analysis; not yet tried on a radio | same connector and pin-out; not tried | unknown | unknown (pads, if any, not identified) |

### The 10FLT pin-out (IC-9700 J101, read from the schematic)

| Pin | Signal | Termination on the IC-9700 sheet |
|---|---|---|
| 1 | 3.3 V | supply (reference for the probe; never power the radio from it) |
| 2 | RES1 (system reset) | pull-up |
| 3 | MTDO | 10 kΩ pull-up (R158) |
| 4 | — | 10 kΩ to GND only (R161) |
| 5 | MTCK | 10 kΩ to GND (R162) |
| 6 | MTMS | 10 kΩ pull-up (R159) |
| 7 | MTDI | 10 kΩ pull-up (R160) |
| 8 | MTRST | **100 kΩ** to GND (R163) |
| 9 | NC | |
| 10 | GND | |

jeskko's notes record the same pin-out as "similar on IC-7300", and the IC-7300 session's
recovery guide took it from the IC-9700 for J491, flagged as unverified. The IC-7300's own sheet
now **confirms** it pin for pin (*IC-7300 Service Manual*, S-15218XZ-C1, MAIN-2, PDF page 64;
values from the parts list, PDF page 23):

| Pin | IC-7300 J491 net | Termination |
|---|---|---|
| 1 | H3R3V | supply |
| 2 | RESET | no pull at the socket; the reset generator IC371's 10 kΩ pull-up (R371) holds it high, and S371 shorts it to ground, so a probe must drive it open-drain (below) |
| 3 | TDO | 10 kΩ pull-up (R491, a 4 × 10 kΩ array) |
| 4 | — | 10 kΩ to GND only (R491) |
| 5 | TCK | 10 kΩ to GND (R493) |
| 6 | TMS | 10 kΩ pull-up (R491) |
| 7 | TDI | 10 kΩ pull-up (R491) |
| 8 | TRST | **100 kΩ** to GND (R492) |
| 9 | NC | |
| 10 | GND | |

Pin 1 is the end marked with a triangle on the main unit's top-view layout, the end towards
IC351 (PDF page 53). The values match the IC-9700's, including 100 kΩ on TRST, and the IC-705's
R729. Nothing has yet been metered on a real IC-7300. The guide's continuity test originally
expected about 10 kΩ to ground on pins 4, 5 and 8, then for a day asked only whether each pin was
pulled up or down. Since icom-emu `2a8516b` (23 Nov 2026) the recovery guide carries this
table itself, pulls included, and its meter check expects the values: powered, about 3.3 V from
pin 1 to pin 10; unpowered, about 10 kΩ from pins 4 and 5 to pin 10 and about 100 kΩ from pin 8,
and about 10 kΩ from pins 3, 6 and 7 and from pin 2 (through R371) to pin 1. **Checked against
this page on 24 Nov 2026: the guide's pin-out, pulls and pin-1 orientation agree in every row**,
and so does [../../ic7300/backup-and-recovery.md](../../ic7300/backup-and-recovery.md). The only
difference is wording: the guide calls R491's fourth resistor on pin 4 "10k down", this page
"10 kΩ to GND only".

### Why JTAG is live with no unlock

The reasoning is jeskko's, from the IC-7300, and it rests on three facts:

1. **TDI and TDO** are on the RZ/A1H's JTAG port 0 (JP0_0, JP0_1), a pin group separate from
   general port 0. Its mode register JPMC0 resets to "alternative function", which is JTAG.
   TCK, TMS and TRST are dedicated pins with no GPIO function at all.
2. **Neither boot stage** contains a reference to the JTAG port registers (`0xfcfe7b00`
   block) or the ICE debug-control registers (`0xfc00f000` block). The power-on defaults hold
   for the life of the firmware.
3. **BSCANP** decides between normal CoreSight debug (low) and boundary-scan only (high). On
   the IC-7300 it is tied low by R311 and connected to nothing else, so invasive debug (halt,
   breakpoints, memory access) is permanently enabled.

The same argument almost certainly holds for the IC-9700, IC-705 and IC-7610, but only the
IC-7300 firmware was searched for those register addresses, and BSCANP's resistor has been
read only on the IC-7300 schematic. Treat it as inferred for the other three.

OpenOCD ships a target file for the RZ/A1H (`renesas_r7s72100.cfg`). The IC-7300 recovery
guide gives a working probe set-up (an FT2232H-based adapter, a 10-way 0.5 mm FFC and a
breakout) and loads a small flasher into RAM to read and write IC391.

**The probe's nSRST must be open-drain on the IC-7300.** J491 pin 2 is the CPU's `RESET`, pulled
up by R371 and shorted to ground by S371 (PDF page 64). A probe that drives nSRST high push-pull
fights both, and pressing S371 with the probe attached would short its output. The adapter should
only ever pull the line low and otherwise let it float. The guide's bare FT2232H configuration
now does this: nSRST's data bit stays 0 and only its output enable switches (`ftdi layout_signal
nSRST -oe 0x0020`, with `ftdi layout_init 0x0018 0x001b` in place of the earlier `0x0038 0x003b`
and `-data 0x0020`). OpenOCD's stock Olimex ARM-USB-TINY-H and J-Link configurations already
drive reset this way and need no change (icom-emu `docs/RECOVERY-IC7300.md`, "OpenOCD", commit
`2a8516b`).

## The other processors' debug ports

| Radio | Processor | Debug interface | Status |
|---|---|---|---|
| IC-7300 | front-panel MCU IC501 R5F104LCAFB (RL78) | TOOL0, Renesas single-wire on-chip debug and programming, on J301, a 6-way FFC socket on the display unit labelled "JTAG" (VDD, RESET_IN, RESET_OUT, TOOL0, VSS) | socket populated (service manual, PDF pages 37, 62); not pursued |
| IC-7300 | IF-DSP's flash IC902 | J901, a 10-way FFC socket on its SPI bus (`SPDO`, `SPDI`, `SPCK`, `SPCS`, ground), the same part as J491 (JST 10FLT-SM2-TB, Icom 6510025142). `DRESD`, the DSP's reset, also drives IC902's write-protect pin, so with the DSP held off the bus the flash can be read but not written | socket populated (service manual, PDF pages 22, 66); a flash-programming port rather than a debug port; not pursued |
| IC-7300 | IF-DSP IC901 TMS320C6745 | DSP JTAG (not recorded) | unknown |
| IC-7300 | FPGA IC1351 EP4CE55 | FPGA JTAG (not recorded) | unknown |
| IC-9700 | front-unit MCU IC501 R5F104LCAFB (RL78) | TOOL0 net on the display-unit sheet | net present |
| IC-9700 | sub CPU IC311 STM32F030 | SWD expected; not recorded | unknown |
| IC-705 | sub CPU IC901 STM32L051 | SWDIO, SWCLK, BOOT0, and a SUBTXD/SUBRXD UART (100 kΩ pulls on the sheet) | nets present; usability unknown |
| IC-705 | FPGA IC521 10CL025 | JTAG nets | present |
| IC-705 | IF DSP, DV DSP | J201 (IF DSP area), J601 (DV DSP area) by numbering | inferred from reference numbers only |
| IC-7610 | display CPU IC6001 | its own JTAG and trace nets (above) | nets present |
| IC-7610 | front MCU on the display unit, IC101 R5F52103BDFM (Renesas RX) | not recorded | unknown |

The IC-705's six 10FLT sockets are numbered in step with the circuit blocks: 2xx IF DSP,
5xx FPGA, 6xx DV DSP, 7xx main CPU, 9xx sub CPU. That makes J701 the natural candidate for the
main CPU's JTAG and J901 for the STM32's SWD. No socket is drawn on any schematic sheet of the
May 2021 addendum: MTCK, MTMS, MTDI, MTDO and MTRST occur only on the CPU sheet (MAIN 6/8,
PDF page 45, and its amended copies for later serial ranges on PDF pages 53 and 175), and on
each they end at R728–R730 (R727 beside them is the NMI pull-up). J701 is linked to the CPU by
its reference number alone, so the connection is **inferred** from numbering. Finding the socket's nets needs the board or the
layout pages.

## Serial consoles

No radio has a firmware debug console. jeskko searched the IC-7300 main image for "debug" and
"console" (no hits) and for "monitor" (four hits, all the transmit-audio monitor feature). The
two USB COM ports carry CI-V and the radio's own data, not a shell. No console is known on the
IC-705 either. The IC-9700 and IC-7610 have not been searched, but nothing suggests one.

The other door Icom built is the **adjust mode**, the factory alignment menu, which the
service manuals enter from the front panel with a plug in the CI-V jack:

| | IC-7300 | IC-9700 | IC-7610 |
|---|---|---|---|
| Plug | a shorted plug in [REMOTE] (confirmed in the firmware and the emulator) | a shorted ("shunt") 3.5 mm mono plug in [REMOTE], power off | the same |
| Keys held while switching on | [MENU] + [FUNCTION], with POWER (not on first connecting DC) | [MENU] + [FUNCTION] | [MENU] + [M.SCOPE] |
| Menus | FRONT, Preset, TX/ID, TUNER/REF, RX | FRONT (panel check), TX/ID, RX, REF | adjust-mode main menu (items not tabulated here) |

The shorted plug holds the CI-V line low. On the IC-7300 this is now traced: the power-on key
check (`0x2002ae18` in 1.42) reads P6_10, SCIF0's receive pin (CRXD), as a raw port bit, and
enters adjust mode only if MENU and FUNCTION are held **and** that pin is low. It sets the same
power-on mode byte that CI-V `1A E0` sets through a restart, so the two routes reach the same
state and the same ADJUST MODE screen (**confirmed**, static and emulator; IC-7300 session test
results, 22 Nov 2026, claim 1). Nothing persists: without the plug the next power-on is normal.
The item names an unofficial service-manual extract gives are partly right (claim 2; see
[../../ic7300/eeprom.md](../../ic7300/eeprom.md)). On the IC-9700 and IC-7610 the same
mechanism is **inferred** from the procedure; their boot-time checks have not been traced.
Everything in adjust mode writes alignment values; see [../modding/risks.md](../modding/risks.md).
The IC-705 has no [REMOTE] jack.

The nearest thing to a service port is CI-V itself: the hidden `1A D0`–`1A EF` service
commands (SQ6EMM's research). Some of them reset the radio with no password, so they are a
hazard rather than a debug tool. See the CI-V pages.

## Boot-mode straps

The RZ/A1H reads three boot-mode pins and two clock-mode pins while RES is held low. P0_0,
P0_1, P0_2 and P0_3 act as MD_BOOT0, MD_BOOT1, MD_CLK and MD_CLKS during reset and are input
ports afterwards; MD_BOOT2 is P7_0. Renesas's Table 3.1 gives the encoding, and it is **not** a
binary number:

| MD_BOOT2 | MD_BOOT1 | MD_BOOT0 | Boot mode | Boots from |
|---|---|---|---|---|
| any | 0 | 0 | 0 | memory on CS0, 16-bit bus |
| any | 1 | 0 | 1 | memory on CS0, 32-bit bus |
| 1 | 0 | 1 | **3** | serial flash on SPI multi-I/O bus channel 0 (P9_2–P9_5) |
| 0 | 1 | 1 | 4 | eSD on SD host interface channel 0 (P4_10–P4_15) |
| 1 | 1 | 1 | 5 | eMMC on the MMC host interface (P3_10–P3_15) |

There is no mode 2, and the clock pins are separate:

| Pin | Level 0 | Level 1 |
|---|---|---|
| MD_CLK (P0_2) | clock mode 0: crystal or clock on EXTAL, PLL ×30, CKIO = input × 5 | clock mode 1: 48 MHz on USB_X1, divide by 4, PLL ×32, CKIO = input × 4/3 (64 MHz) |
| MD_CLKS (P0_3) | spread-spectrum clock generator (SSCG) **off** | SSCG **on** |

| | IC-7300 | IC-9700 | IC-705 | IC-7610 |
|---|---|---|---|---|
| Straps read | 10 kΩ each: MD_BOOT0 (P0_0) up (R313), MD_BOOT1 (P0_1) down (R312), MD_BOOT2 (P7_0) up (R304), MD_CLK (P0_2) up (R302), MD_CLKS (P0_3) up (R303) (service manual, PDF pages 23, 64) | R101–R104, 10 kΩ; P0_1 to ground, the others to a supply net (sheet hard to read) | R701, R702, R707, R708, 10 kΩ on P0_n; R709, 10 kΩ, on MD_BOOT2 (P7_0); levels read (SM page 45): MD_BOOT2/1/0 (R709/R701/R708) = 1/0/1, MD_CLK/MD_CLKS (R707/R702) = 1/0 | R4001–R4004, 10 kΩ: **P0_0 and P0_2 up** to 3.3 V, **P0_1 and P0_3 down**; P7_0 not read |
| Decoded | MD_BOOT2/1/0 = 1/0/1 = **boot mode 3**; clock mode 1; SSCG **on** | consistent with mode 3 and clock mode 1 if read correctly | MD_BOOT2/1/0 = 1/0/1 = **boot mode 3**; clock mode 1; SSCG off (**confirmed (manual)**, SM page 45) | MD_BOOT0 = 1, MD_BOOT1 = 0, clock mode 1, SSCG off |
| Boot mode in use | serial-flash boot (the chip runs the bootstrap from `0x18000000`) | same | same | same, on both CPUs |

All four boot in mode 3, serial-flash boot. The earlier doubt on this page (jeskko's reading
"is 5 in binary") came from treating the three pins as a binary number; Table 3.1 assigns
1/1/1 to mode 5 and 1/0/1 to mode 3, so jeskko's reading and his conclusion agree. The IC-7610's
up-down-up-down pattern is MD_BOOT0 high, MD_BOOT1 low, MD_CLK high (the 48 MHz crystal on
USB_X1, as every radio here has) and MD_CLKS low, so the spread-spectrum modulator is off. With
MD_BOOT1 low, the IC-7610 can only be in mode 0 or mode 3, and the boot from `0x18000000`
settles it as mode 3 even without reading P7_0.

What the boot ROM does in mode 3 is described in
[../firmware/boot-chain.md](../firmware/boot-chain.md). Two of its properties matter here. Any
exception other than reset taken while the vectors are still in the ROM leaves the chip looping
in place, and a reset that lands while the flash is busy erasing can stop the chip booting (see
[../firmware/update-mechanism.md](../firmware/update-mechanism.md)).

No radio has a jumper or switch on these straps. Changing the boot mode would mean moving a
resistor. The IC-7610 has an unfitted reset switch position, S4231, on its reset network; the
IC-7300 has a fitted one, S371, a push switch from the CPU's `RESET` net to ground (service
manual, PDF pages 22, 64).

The IC-7300's MD_CLKS is high, so its CPU runs with the spread-spectrum clock generator on
(Renesas R01UH0403EJ0700, Table 6.5, p. 6-6); the IC-7610's is low, and the IC-9700's is high if
its sheet has been read correctly. Renesas say the setting does not change the PLL ratios, so
the firmware's clock arithmetic is unaffected. Why Icom chose it on one radio and not another is
not recorded.

### Boot mode 4 (eSD) as a recovery route: untested

Mode 4 is the only other boot mode that starts from the chip's own ROM, so it is the only one
that could in principle bring up a radio whose serial flash is bad without JTAG or desoldering.
In mode 4 the boot ROM copies a fixed 28 KB **loader** from an eSD device on SD host interface
channel 0 (pins P4_10–P4_15) to on-chip RAM at `0x20024000`–`0x2002afff`, uses
`0x20020000`–`0x20023fff` as its work area, and jumps to `0x20024000` in supervisor mode with
IRQ and FIQ masked. The loader would then have to bring in a flasher and rewrite the serial
flash.

It is a long way from usable, for four reasons:

- **Renesas do not support it on this part.** A note at the head of the boot-mode chapter says
  booting from "NAND flash memory with an SD controller" (eSD) and with an MMC controller is
  "not currently supported", although the same chapter goes on to describe both modes.
- **The loader's storage format is not published.** The manual says to ask a Renesas sales office. Without it nobody can write a card the ROM will accept.
- **It needs two strap changes**: MD_BOOT2 from 1 to 0 and MD_BOOT1 from 0 to 1, on resistors
  with no jumper.
- **It needs the card on P4_10–P4_15.** The IC-7300's slot is wired to exactly those pins: the
  schematic puts it on SDHI0, P4_8–P4_15, with card detect and write protect on P4_8 and P4_9
  (service manual, PDF page 64). That a booted 1.42 sets all of P4_8–P4_15 to
  their SDHI0 alternate function once it initialises a present card (a live register dump of stock
  1.42 reads PMC4 = `0xffff`, a 4-bit bus by `SD_OPTION`; the earlier `0x3bff` is the pre-init /
  no-card state) says how the firmware runs the card, not how the boot ROM would. An earlier reading here, that
  the slot's pin set differs from mode 4's, was wrong. The IC-9700's and IC-7610's have not been traced. On the IC-705 those pins are already taken: P4_10 BTPWS, P4_11 BTRST, P4_13 EKEY,
  P4_14/P4_15 the GPS UART (IC-705 SM, PDF page 45), so mode 4 is not available there without
  rewiring.

Mode 4 is also an *embedded* SD boot (the SD Part 1 eSD addendum); whether the ROM accepts an
ordinary removable card is unknown. Treat this as a direction to investigate on a spare RZ/A1H
board, not as a recovery method: **untested** on any radio and on any RZ/A1H here.

## Disagreements and open points

- **J491 pin-out on the IC-7300** (resolved): confirmed from the IC-7300's own schematic and
  layout (PDF pages 53, 64); not yet metered on a board.
- **MTRST pull-down value** (resolved, 100 kΩ on all three): `notes/hardware-debug-access.md`
  gave 10 kΩ, read from the IC-9700 schematic and assumed for the IC-7300. The IC-9700 sheet
  shows R163 at 100 kΩ, the IC-705 sheet R729 at 100 kΩ, and the IC-7300's parts list R492 at
  100 kΩ (PDF page 23, read on the rendered page).
- **Which IC-705 socket is the main CPU's JTAG**: J701 by numbering; not traced. No socket is
  drawn on any schematic sheet, and the JTAG nets end at R728–R730.
- **IC-7610**: no 10FLT socket in the main-unit parts list. Whether unpopulated pads exist for
  the JTAG and trace nets has not been checked on the board-layout pages.
- **Boot straps: "mode 5 or mode 3" (resolved).** Earlier versions of this page, of
  [rza1h.md](rza1h.md) and of [../firmware/boot-chain.md](../firmware/boot-chain.md) read
  jeskko's 1/0/1 as binary 5 and called the strap reading disputed. Renesas's Table 3.1 is not
  binary: 1/0/1 is mode 3 and mode 5 is 1/1/1. jeskko was right.
- **Boot mode 4 for recovery**: described by Renesas, marked "not currently supported" in the
  same chapter, with an unpublished loader format. Untested.
- **Firmware disabling JTAG on the IC-9700, IC-705 and IC-7610**: not searched.

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| IC-7300 J491 part, populated, BSCANP via R311 | IC-7300 Service Manual (S-15218XZ-C1), PDF pages 22–23, 64 | confirmed |
| IC-7300 firmware never touches JTAG/ICE registers | icom-emu `notes/hardware-debug-access.md:174-222` (jeskko, a literal search) | confirmed (static) |
| IC-7300 J491 pin-out, values, pin 1 | IC-7300 Service Manual (S-15218XZ-C1), PDF pages 23, 53, 64 | confirmed (manual); not metered on a board |
| icom-emu's recovery guide carries the same J491 table and meter values; checked row by row, no difference | icom-emu `docs/RECOVERY-IC7300.md`, "J491 pinout" (commit `2a8516b`), against this page, 24 Nov 2026 | confirmed (two readings of the manual agree); not metered on a board |
| IC-7300 J301 (RL78) and J901 (IC902) sockets; S371 | IC-7300 Service Manual (S-15218XZ-C1), PDF pages 22, 37, 62, 64, 66 | confirmed |
| IC-9700 J101 part | IC-9700 Service Manual, parts list (PDF page 32) | confirmed |
| IC-9700 J101 pin-out and pulls | IC-9700 SM, main CPU sheet (PDF page 74), rendered | confirmed |
| IC-705 JTAG nets, MTRST/MTCK pulls | IC-705 Service Manual, May 2021 addendum, MAIN 6/8 (PDF page 45) | confirmed |
| IC-705 sub-CPU SWD, BOOT0, SUBTXD/SUBRXD | IC-705 SM (PDF page 46); BI1BIF `docs/HARDWARE.md` (boot and debug section) | confirmed (nets) |
| IC-705 six 10FLT sockets | IC-705 SM, mechanical parts (PDF page 15) | confirmed (listed); role inferred |
| IC-7610 JTAG and trace nets, IC4231 reset network, S4231 | IC-7610 Service Manual, MAIN 5/11 and the display-CPU sheet (PDF pages 88, 90), rendered | confirmed |
| IC-7610 main-unit connector list (no 10FLT) | IC-7610 SM, parts list (PDF page 29) | confirmed |
| IC-7300 and IC-9700 RL78 TOOL0 | `notes/hardware-debug-access.md:30-46`; IC-9700 SM, display-unit sheet (PDF page 90) | confirmed (nets) |
| IC-9700 adjust-mode entry and menus | IC-9700 Service Manual S-15513XZ-C1 (March 2019), §4-1, "Entering the adjust mode" (PDF pages 14-15) | confirmed |
| IC-7610 adjust-mode entry | IC-7610 Service Manual, "Entering the adjust mode" (PDF page 13) | confirmed |
| IC-7300 adjust mode: P6_10 (CRXD) low plus MENU + FUNCTION at a POWER-key power-on; same mode byte as `1A E0` | IC-7300 session test results, 22 Nov 2026, claim 1 | confirmed (static + emulator) |
| IC-7300 SD slot pins | IC-7300 Service Manual (S-15218XZ-C1), PDF page 64 | confirmed |
| PMC4 in a booted 1.42 | IC-7300 session test results, 22 Nov 2026, claim 10 | confirmed (emulator read-back) |
| Adjust mode samples the [REMOTE] line at boot (IC-9700, IC-7610) | the entry procedure; the IC-7300's traced check | inferred |
| No firmware console (IC-7300) | `notes/hardware-debug-access.md:13-18` | confirmed |
| No console known (IC-705) | IC-705 session handover, 22 Nov 2026, §1 (marked unknown there; no search recorded) | unknown (none found) |
| IC-705 JTAG nets only on the CPU sheet, ending at R728–R730; no socket drawn | IC-705 SM, May 2021 addendum, MAIN 6/8 (PDF pages 45, 53, 175); mechanical parts (PDF page 15) | confirmed |
| Strap readings | IC-7300 SM (PDF pages 23, 64); IC-9700 SM (PDF page 74); IC-705 SM (PDF page 45); IC-7610 SM (PDF page 88) | 7300 and 7610 confirmed; others partial |
| Boot-mode encoding (Table 3.1); 1/0/1 = mode 3, 1/1/1 = mode 5 | Renesas, *RZ/A1H Group, RZ/A1M Group User's Manual: Hardware*, R01UH0403EJ0700 Rev. 7.00 (Sep 2024), §3.2, Table 3.1, p. 3-1 | confirmed |
| P0_0–P0_3 = MD_BOOT0, MD_BOOT1, MD_CLK, MD_CLKS while RES is low; P7_0 = MD_BOOT2 | R01UH0403EJ0700, §54.6 Table 54.11 note 2, p. 54-15; P7 note, p. 54-23 | confirmed |
| MD_CLK selects EXTAL (0) or USB_X1 (1); clock-mode multipliers | R01UH0403EJ0700, §6.3, Tables 6.2 and 6.4, pp. 6-5, 6-6 | confirmed |
| MD_CLKS 0 = SSCG off, 1 = on | R01UH0403EJ0700, §6.3, Table 6.5, p. 6-6 | confirmed |
| IC-7610 decoded as mode 3, clock mode 1, SSCG off | IC-7610 SM (PDF page 88) with the tables above | confirmed (P7_0 not read) |
| Serial-flash boot is boot mode 3 | R01UH0403EJ0700, §3.1, Table 3.1; Renesas application note R01AN5545EJ0100, *RZ/A1H Group: Example of Booting from Serial Flash Memory* | confirmed |
| Mode 4: 28 KB loader from SDHI ch0 (P4_10–P4_15) to `0x20024000`, work RAM `0x20020000`–`0x20023fff`; storage format from Renesas sales only | R01UH0403EJ0700, §3.5.3, Tables 3.1 and 3.2, pp. 3-1, 3-2, 3-5 | confirmed (as documented) |
| eSD and eMMC boot "not currently supported" | R01UH0403EJ0700, §3, note 1, p. 3-1 | confirmed |
| Mode 4 as a recovery route for these radios | this page | untested |
| IC-705 P4_10–P4_15 carry BTPWS, BTRST, EKEY and the GPS UART | IC-705 SM (PDF page 45) | confirmed |
| OpenOCD target file, probe set-up | `docs/RECOVERY-IC7300.md:32-111` | confirmed (emulator rehearsal) |
| IC-7300 `RESET` pulled up by R371 and shorted by S371, so nSRST open-drain; bare FT2232H config `-oe 0x0020`, init `0x0018 0x001b`; Olimex and J-Link configs unchanged | icom-emu `docs/RECOVERY-IC7300.md`, "OpenOCD" (commit `2a8516b`); IC-7300 Service Manual (S-15218XZ-C1), PDF page 64 | confirmed (schematic); not tried on a radio |
| IC-7300 J901 the same part as J491; IC902 WP on `DRESD` | icom-emu `notes/hardware-debug-access.md`, "A second 10-way socket on the DSP's boot flash: J901" (commit `14a7107`); IC-7300 Service Manual (S-15218XZ-C1), PDF page 66 | confirmed |

Credits: the JTAG analysis (connector identification, the JPMC0/ICE register search and the
BSCANP argument) is jeskko's (icom-emu `notes/hardware-debug-access.md`, MIT). The recovery
procedure is the 7300 Emulator session's. The IC-705 debug nets were first listed by BI1BIF.
The `1A` service commands mentioned under "Serial consoles" are SQ6EMM's finding (MIT).
Pin-outs and nets are from Icom's service manuals, cited by page.
