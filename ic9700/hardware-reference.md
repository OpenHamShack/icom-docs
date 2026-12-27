# IC-9700 hardware reference (detailed)

This is the deep hardware reference for the IC-9700: clocks and power, power-up
and power-off at the silicon level, the DV DSP and its boot flash, the FPGA device
and the transmit hardware (PA, bias, protection, meters). It expands the summary on [hardware.md](hardware.md); the
control-side contracts that drive this hardware are in
[firmware-implementation.md](firmware-implementation.md).

**Evidence marks.** Every non-obvious fact carries a mark: **confirmed** /
**inferred** / **unknown**, with a parenthetical source — **(radio)** measured or
read back on a real IC-9700, **(manual)** from the service manual, **(static)**
from study of the E1.50 firmware (its code read, or its execution traced),
**(structural)** from the FPGA fabric. A figure called *nominal* is a design
value, not a lock measurement. Where two readings disagree, both are kept and the
disagreement dated.

**Provenance.** Facts here are about the radio. Sources are given as firmware
addresses, service-manual pages, or measurements. The firmware addresses cited
are from global E1.50 MAIN, FPGA image 3.27 and SUB V2.10-E00. No firmware bytes,
coefficient payloads or per-unit calibration values are reproduced — those are a
required runtime input to any implementation, not documentation.

**What this page holds.** Reference, clocks and power (the clock tree, reference trim, the
supply and power-key hardware, the CPLD at power-up, failure behaviour and the power-off
sequence); the D-STAR DV DSP and its boot flash IC331; the FPGA device, its configuration and
wiring; and the transmit hardware (slow DAC, ALC/APC network, meter senses, PA temperature, bias
and keying lines). The GPIO map and the port-10 bus are summarised on [hardware.md](hardware.md)
and in [../common/hardware/peripheral-map.md](../common/hardware/peripheral-map.md). The
exhaustive hardware tables — the main-CPU ball map, the per-band PA line-up, and the inter-board
flat-cable connector net lists — are at the foot of this page.

## Reference, clocks and power

### The reference oscillator and clock tree

The master reference is **X8601, a CR-1080 TCXO at 49.152 MHz**, with an analogue
trim input `REFV`. A doubler chain produces the two distribution references
**98.304 MHz** and **196.608 MHz** (`DCREF`), which feed the RF clock chain
(**confirmed (manual)**, service manual sheets 9-2 and 10-13). A rear-panel
**10 MHz reference input** is conditioned to `REF10M` at ball **M9**, with its
buffer controlled by `REFINS` at ball **P7** (**confirmed (manual)**, MAIN sheet
10-11; this supersedes an earlier reading that placed these on AA9/V5 — AA9 is an
unnamed test-point net and V5 is the JTAG `ATCK`). The two controllers run from
their own crystals, not from `REFV`: the RZ/A1 main CPU from a separate 48 MHz
`USB_X1`, and the STM32 sub CPU from its internal HSI as HSI/2 × 12 = 48 MHz
(**confirmed (static)**).

**AD9518-1 clock-distribution PLL.** A writer sends a fixed startup sequence of
8-byte records (instruction high byte first, data in descending-address order) to
program the AD9518-1 from a **24.576 MHz** reference. That reference is X8601 halved: on the
clock sheet (IC-9700 Service Manual, sheet 10-13, PDF page 86) X8601 feeds IC8691 (SN74AHC1GU04)
and the first flip-flop of IC8692 (SN74AHC74), wired as ÷ 2, whose 1Q output reaches the AD9518's
`CLOCK` input through R8695 (**confirmed (manual)**). The same 24.576 MHz goes through R8694 to
IC8693 (SN65LVDS1, an LVDS driver only) as `FPCK_P/N`, so the FPGA's reference clock is also
24.576 MHz (**inferred** from the wiring). Corrected 25 Dec 2026: earlier versions recorded this
reference as disputed against [hardware.md](hardware.md)'s reading of 49.152 MHz direct from
X8601; that reading is withdrawn there. Decoded settings: R = 1, A = 0,
B = 6, P = 16, giving **N = 96** and a nominal VCO of **2359.296 MHz** (VCO ÷ 2
feeds the channel dividers). That VCO is inside the AD9518-1's 2.30–2.65 GHz range only from
24.576 MHz; the same R and N from 49.152 MHz would need 4.72 GHz (**confirmed (datasheet)**, Analog Devices AD9518-1 product page; the datasheet table is not yet checked). The six outputs (this part has six, not ten):

| Output | State | Divide | Nominal rate | Load |
|---|---|---:|---:|---|
| OUT0 | powered down | /1 (bypass) | (1179.648 path) | disabled |
| OUT1 | on | /1 (bypass) | **1179.648 MHz** | → DAC3482 `DACCLK` (OUT1/DIV2 → `DACK_P/N`, balls AL16/AK16) |
| OUT2 | on | /13 | 90.742 MHz | unresolved |
| OUT3 | on | /13 | 90.742 MHz | unresolved |
| OUT4 | on | /6 | 196.608 MHz | unresolved (the ADC-encode chain uses its own 49.152→98.304→196.608 doublers, so a matching rate does not prove an ADC join) |
| OUT5 | on | /6 | 196.608 MHz | unresolved |

The startup write order (decoded chip-register settings — not firmware bytes;
**confirmed (static)**, one source):

`000`=99, `010`=7c, `011`=01, `012`=00, `013`=00, `014`=06, `015`=00, `016`=05,
`017`=04, `018`=03, `019`=00, `01a`=00, `01b`=01, `01c`=02, `01d`=00, `0f0`=0b,
`0f1`=08, `0f2`=00, `0f3`=00, `0f4`=08, `0f5`=08, `190`=00, `191`=80, `192`=00,
`193`=65, `194`=00, `195`=00, `196`=22, `197`=00, `198`=00, `232`=01, `1e0`=00,
`1e1`=02, `230`=00, `232`=01; then cal-low `018`=02, `232`=01; cal-high `018`=03,
`232`=01. A calibration-status handshake then polls register `01f` bit 6 for
**1, 0, 1** across the three stages (≤ 100 polls each) — this is a status
handshake, not a measured PLL lock.

**LMX2581 — the 23 cm conversion PLL.** Programmed from `DCREF` (OSCin nominal
196.608 MHz, doubler disabled) over a 4-byte MSB-first serial word (low nibble =
register address) on balls `DAT12` J17, `CLK12` F22, `LE12` G22, `CE12` J22,
`ULKL12` H18; registers are written R15 → R0 with R5 sent first under reset. This settles the
block diagram's 24.576 MHz-or-196.608 MHz dispute over the LMX2581's reference in favour of
196.608 MHz ([hardware.md](hardware.md), "Disagreements"). It
uses **three fixed profiles selected by band, not per-Hz channel programming**
(**confirmed (static)**, one source):

| Profile | Use | N | Frac (num/den) | R | Out ÷ | Nominal out |
|---|---|---:|---|---:|---:|---:|
| 0 | receive / default | 56 | 2942975 / 4194303 | 3 | 4 | 928.999 999 MHz |
| 1 | transmit | 49 | 0 / 4194303 | 3 | 2 | 1 605.632 MHz |
| 2 | special TX interval | 81 | 60 / 90 | 5 | 2 | 1 605.632 MHz |

Profile 0 is used unless the common/TX frequency exceeds 500 MHz with the TX-route
bit set; the 1 244.684–1 245.684 MHz interval selects profile 2, everything else
profile 1. Dial changes on 144/430 do **not** program a per-receiver PLL; those
bands are direct-sampled and 23 cm receive uses a fixed ≈ 929 MHz analogue LO plus
digital tuning (how tuning reaches the FPGA, as the sub CPU's frequency records, is in
[signal-chain.md](signal-chain.md), "Audio between the FPGA and the CPU").

**LTC2156-14 dual ADC.** Configured over a 16-bit serial command (R/W + 7-bit
address + 8-bit data) on balls `ADCS` AB5, `ADSCLK` AB6, `ADSDIO` AB7, `ADDO`
AB8; startup selects normal `CLKOUT` polarity, two's-complement output and test
patterns disabled (the ball binding is **inferred** from the unique matching
bus). That field decode was earlier marked confirmed from the firmware, but the
write site it rests on is **not located** in current notes, and the RX ADC's
serial set-up does not live in the main ARM image: it belongs to the FPGA system
soft CPU (Nios II), the same image whose DAC3482 writer (`0x01008220`) decodes
cleanly ("DAC3482 transmit DAC", above). The main ARM's `adc_init`/`adc_start`
(`0x200fb994`) drive the RZ/A1H on-chip SAR converter that meters Vd/Id and PA
temperature only ([signal-chain.md](signal-chain.md)), not this part. So the
decoded fields are **inferred** pending the soft-CPU image, not confirmed.

*Its output interface, from the datasheet* (**confirmed (datasheet)**, Linear Technology
LTC2157-14/LTC2156-14/LTC2155-14 datasheet rev B: Pin Functions, Digital Outputs, the DDR output
timing diagram and register A2). In double-data-rate LVDS each lane carries two bits: the
**even** bit while `CLKOUT+` is low and the **odd** bit while it is high. The data is
**edge-aligned** with `CLKOUT`, not centred on it: `CLKOUT` to data skew (tSKEW) is 0.3–0.55 ns,
and the encode-to-`CLKOUT` delay is 1.3–2 ns, so a receiver has to shift its capture clock or the
data to sample mid-bit. Register A2 can delay `CLKOUT` by 0°, 45°, 90° or 135°, and invert it; the
delay needs the clock duty-cycle stabiliser on. The overflow output `OF+`/`OF−` flags over- *or*
underflow and is itself DDR: channel A's flag while `CLKOUT+` is low, channel B's while it is high,
with the same latency as the data.

*On this board.* The encode clock reaches the ADC on its own net, `ADC_ENC`, from the clock sheet
(sheet 10-13), so `ADCLK` at FPGA balls N9/P9 is the ADC's `CLKOUT`, the data clock the FPGA
captures on, not the encode clock (**inferred** from the nets). The overflow pair is `OVF_N`/`OVF_P`
on balls Y14/Y15 (IC-9700 Service Manual, sheet 10-11, PDF page 84). What value stock's start-up
gives the A2 delay field is **unknown**, and the serial set-up writer itself is unlocated (it is
in the FPGA system soft-CPU image, above); the Quartus Nios II I/O map would name the ADC
chip-select in the soft CPU's MMIO window and let its writer be traced, or a logic probe on
`ADCS`/`ADSCLK`/`ADSDIO` at power-on would read the set-up directly.

**DAC3482 transmit DAC.** Its internal clock PLL is bypassed and asleep; the part
runs 8× interpolation on the supplied 1179.648 MHz DAC clock (**confirmed
(static)**).

*Its input interface, from the datasheet* (**confirmed (datasheet)**, TI DAC3482 datasheet SLAS748G,
January 2024: §6.3.2, Table 6-2, Figures 6-3 and 6-4, §6.3.11). Word-wide or byte-wide input is
chosen by a register bit (config2, `16bit_in`). Word-wide, the samples run I0, Q0, I1, Q1… on
D[15:0], one word on each edge of `DATACLK`, I first. `FRAME` and `SYNC` are sampled on
`DATACLK`'s rising edge to reset or synchronise the FIFO pointers; the pulse must last at least
half a `DATACLK` period, and periodic syncs must come a multiple of 8 samples apart. `FRAME`
sampled on the falling edge can instead serve as a block parity bit, and the `PARITY` pins carry
word parity. The input rate is at most 625 MSPS word-wide and 312.5 MSPS byte-wide.

*On this board.* All sixteen data pairs are wired (DAD00–15), so stock runs word-wide
(**inferred**). `DATACLK`, `FRAME`, `SYNC` and `PARITY` go to FPGA balls approximately W22/Y22,
W21/Y21, M22/L22 and AB11/AB10 (read from the service manual's PDF text layer, so the pairing of
ball to net is approximate). `OSTR` is not connected, which fits the DAC's single-sync-source mode.
At 8× interpolation from 1179.648 MHz the complex sample rate is 147.456 MS/s, so `DATACLK` runs at
147.456 MHz and the word rate is 294.912 Mwords/s, well inside the word-wide limit (**inferred**,
arithmetic).

Stock's DAC set-up is now decoded (**confirmed (static)**, and **(datasheet)** for the register
meanings, TI DAC3482 datasheet SLAS748G). The FPGA system soft CPU's DAC writer (soft-CPU address
`0x01008220`) issues the serial register writes in order, and the register/value map matches the
datasheet's reset defaults save for one deliberate change: `config1` (reg 1) = `0x0060` clears
`word_parity_ena` (bit 10, which powers up on) and leaves `frame_parity_ena` (bit 9) at its default
0. So **stock disables word parity and never enables `FRAME` parity.** For `SYNC`: writing
`config8`, `config16` and `config18` triggers the DAC's internal auto-sync regardless of the value
written, and stock writes all three once at bring-up, so synchronisation is a register-triggered
auto-sync exercised once at boot, **not** a continuously pulsed external `SYNC` pin. Still open: the
full `config2` bit table (including any `SYNC`-pin mode-select bit) and whether the external `SYNC`
pin is driven independently from the fabric.

### Reference trim and 10 MHz synchronisation (the hardware path)

The reference trim reaches the oscillator as: a firmware trim value → `DAC10`/
`DAC11` (IC2851 outputs `Ao11`/`Ao12`) → IC2961 → `REFV` → X8601 pin 1
(**confirmed (static)** for the firmware end and **(manual)** for the net path,
SM 10-9/13). The identified factory calibration record holds **no temperature-vs-
frequency coefficients**: `REFV` is set from two static DAC-trim bytes, and the
10 MHz synchronisation feedback is an external-reference counter, not a
temperature sample. The service spec's ±0.5 ppm over −10…+60 °C is a module
**rating**, not a firmware compensation law, and the PA thermistors are not a
reference-correction input. (How stock acquires and tracks an external 10 MHz is not yet
documented; the user-facing Sync to REF IN setting is in [eeprom.md](eeprom.md).)

### Power rails, the power key and standby (hardware)

`POWER` is an active-low key on **`PWRK` P1_5**, independent of the front-panel
key matrix. The switched-supply domain is gated by **`PWRS` P2_2**; the always-on
side (`H4V`, `H3R3V` and the CPU domain) stays powered from the unswitched main supply. **`P8_10` is
`CPLD_SLP`**, a sleep control, **not** a latch that disconnects the DC input.
Other supply controls: `CAPONS` P9_1 (supercap), SD-card power `P5_7`.

`PWRS` is bit 2 of port 2, and its registers follow the RZ/A1H's port layout: P2 at
`0xFCFE3008` (16-bit, bit 2), PSR2 at `0xFCFE3108` (bit 2 sets or clears the output, with bit 18 as
its write enable), PM2 at `0xFCFE3308` (bit 2 is the direction; making the pin an input also
changes what it drives), PMSR2 at `0xFCFE3808` (bits 2 and 18) and PMCSR2 at `0xFCFE3908` (bits
2 and 18; hands the pin to a peripheral) (Renesas RZ/A1H hardware manual R01UH0403EJ0700
Rev. 7.00, §58.1 register addresses, **confirmed (manual)**; the net from the IC-9700
service manual).

At shutdown the firmware lowers `PWRS` P2_2, holds the front reset `FRES` P5_6
low, and drives the sub reset `SCRES` P5_10 low as a GPIO output — so the sub CPU
stays in reset even though `H3R3V` is still powered — and sets the CPLD registers
to `+0`/`+2` = `0x10`, `+4…+e` = 0 (**confirmed (static)**; and see "The power-off sequence" below). Deep sleep lowers `CPLD_SLP` P8_10 (via `PSR8 = 0x04000000`), puts
SDRAM into self-refresh and executes `WFI` with `STBCR1 = 0x80`.

Wake is armed on these interrupts (confirming the IRQ→GIC map, GIC = 32 + IRQ_n):
`POWER` IRQ5/GIC37, `VBUS` IRQ6/GIC38, `REMOTE` IRQ2/GIC34, `USB` IRQ0/GIC32
(conditional on the USB-port setting) and `PDV` IRQ3/GIC35. A wake requires `PWRK`
P1_5 low for ≈ 90 ms and is rejected if `PDV` P4_11 is low; an ordinary wake
resumes from retained main-CPU RAM with **no external-flash reload and no sub-CPU
re-flash** (**confirmed (static)**).

### The CPLD at power-up (CS2 `+0`, `+2`)

The order in which stock brings up the CPLD's two control latches (**confirmed (static)**,
observed by traced execution of E1.50, 11 Dec 2026; the bit map is in
[../common/links/fpga-link.md](../common/links/fpga-link.md)):

1. The off-state initialisation writes `+0` = `+2` = `0x10` and the other registers 0, the same
   values as at shutdown (above). The DV DSP is held in reset (`+0` bit 5 clear).
2. The FPGA is configured: `+2` toggles bit 0 (nCONFIG) and settles at `0x0b`.
3. RSPI0 and DMA channels 13 and 14 are set up for the DSP link, and only then does `+0` go
   `0x10` → `0x30`, releasing the DSP's reset. No frame is sent to the DSP at this point; it
   speaks first.
4. When the main loop starts, the band-in-use bits (0–2) are added, for example `0x39` on 2 m.
5. Once the DSP's start-up frames have been sent, bit 3 (DSP_PD) is raised and the DSP may sleep
   ([firmware-implementation.md](firmware-implementation.md), "Startup and the audio gate").

After that, stock rewrites `+0` from a RAM shadow on every 0.5 ms tick.

### Failure behaviour and emergency stop (safety)

Two consequences of this design matter for safety:

- **The front `POWER` button does nothing if the main CPU has hung.** It is an
  input (`PWRK` P1_5) read by main-CPU firmware, not a hardware power latch. The
  only reliable emergency stop is the **DC supply switch** (or removing DC). The
  path that lowers `PWRS` P2_2 to cut the switched 14 V, I5V and FPGA supplies
  runs *in firmware* — both at orderly shutdown and early in every boot's
  off-state init — so a **power cycle (or a watchdog reset, if something armed the
  watchdog) does cut the switched supplies at the next boot**, but a persistent
  wedge with no reset leaves them up.
- **Nothing in the firmware drops transmit if the main CPU dies.** The sub CPU
  has no watchdog and holds its last command; the CPLD `TRAS` latch and the
  FPGA transmit latches survive a main-CPU reset. A crashed or resetting main CPU
  can therefore leave the radio **keyed** until DC is removed.

(**confirmed (static)**; failure-mode documentation — the full transmit
keying/unkeying contract is in
[firmware-implementation.md](firmware-implementation.md).) The sub CPU's `PB2` is
`SCTXS`, a transmit-permit input from the CPLD; it is **not** proven to follow
the microphone PTT (**inferred**); the microphone PTT itself reaches the main CPU through the front MCU, not this line (see firmware-implementation.md, "Who can request transmit").

### The power-off sequence (firmware)

How stock E1.50 turns itself off (**confirmed (static)**, read in the decompiled main-CPU code, one
source, 22 Dec 2026; not yet traced on a radio).

**The key.** The poll routine at `0x20079de8` reads `PWRK` directly as bit 5 of P1's input
register, `0xfcfe3204`; no front-panel frame is involved. Hold time is counted on the main CPU,
one step every 10 ms: about 30 ms qualifies a release, and a hold of 50 steps, about 500 ms (about
100 ms in remote standby), counts as a hold. A **short press never turns the radio off**: it calls
`0x20079b0c`, which takes a screen capture if one is configured. A qualified hold, with the
"was on" flag set, calls the shutdown. With "Power OFF Setting (for Remote Control)" on, the hold
offers a choice of standby or shutdown instead. CI-V `18 00` reaches the same shutdown. The power
state lives in a byte at `0x2041039a` (0 deciding, 1 inspecting a wake, 2 on, 3 the off loop,
4 remote standby); the "was on" flag is bit 7 of `0x2041065a`, saved as bit 7 of EEPROM
`0x3fb40`.

**The shutdown,** from `0x2006c31c`, in this order:

1. **Quiesce** (`0x20068f54`): SUB is marked unavailable, recording, playback, DV and scan are
   aborted, and the code waits for SUB to go idle.
2. **Save** (`0x20052090`): pending writes drain, then the changed settings, the operating record
   (`0x2ce` bytes from `0x20482a55`, wear-levelled) and the clock backup are written, with a
   wait of about 700 ms. The calibration is not written.
3. **Board enables off** (`0x201028fc`): bits 0–4 of the port-10 select-1 word, which include
   the preamplifier enables, are cleared through the FPGA path, waiting for the DMA to finish.
4. **Teardown** (`0x20068dbc`): the front panel's LEDs and backlight go off (two output registers
   zeroed, sent over SCIF4); the "was on" flag is cleared; then audio, the bulk DMA
   (`0x2006c6cc`), the ADC, SCIF3 and SCIF4, both I²C channels, the scope DMA, RSPI0 to the DV
   DSP and the timers stop; about 200 ms later the pins and the CPLD go to their off defaults.
5. **Supplies** (`0x201002cc`, `0x20100c5c`), in this order: `PWRS` low, `FRES` and `SCRES`
   held low, `CAPONS` P9_1 cleared, SD-card power P5_7 off, then the CPLD values given above.
6. **Standby** (`0x20068aac`): SDRAM self-refresh, `CPLD_SLP` low, the wake interrupts armed,
   `STBCR1` = `0x80` and `WFI` at `0x20068c18`.

No message is sent to the sub CPU before it is held in reset. Power-on mirrors this: the cold
boot (`0x2006b70c` → `0x2006b068`) raises `CPLD_SLP`, then after 500 µs `PWRS`, releases `SCRES`,
releases `FRES` 10 ms later, opens the front-panel link, and exchanges frames with the front MCU
and the sub CPU before the FPGA, the DSP and the settings. Loss of supply (`PDV`, P4_11, low;
handler `0x2006bdf0`) is the one path that resets instead: it saves the EEPROM if it can, then
restarts by watchdog.

A replacement that takes over from stock has to supply this itself: a hold on POWER, the save,
the teardown and the supplies, or the POWER key does nothing (**confirmed (radio)**: OpenHamShack's
replacement firmware ignored it, 22 Dec 2026). Copying steps 5 and 6 in stock's order is enough
to reach standby: in the emulator, OpenHamShack's replacement, on a POWER hold, stores the supplies
in exactly the order above, then `STBCR1` = `0x80`, and sleeps with no restart (**confirmed
(emulator)**, 25 Dec 2026; the emulator does not model the rails, so that the supplies actually
fall, `CAPONS` included, is untested). A wake from its standby resumes whatever code is in
RAM, so the replacement must handle it. **On or off after a restart** (**confirmed (static)**, the boot chooser at `0x2006b70c`, one
source). A true power-on reset always comes up on. A watchdog restart (the `WOVF` bit, bit 7 of
`WRCSR` at `0xfcfe0004`, set) comes up as the "was on" bit says: set, on; clear, into the off loop
to wait for a hold on POWER. Three things force it on regardless: bit 4 of the power flags (a
forced start, as after a firmware update), the marker byte at `0x20410667` = 1, and invalid
settings, which start a session on defaults. The chooser reads the flag fresh from EEPROM `0x3fb40`
(`0x2006b6e4`) before deciding, so whatever RAM kept is ignored; and the teardown's clear is
saved there (`0x20068d24`, written only if the word changed). A firmware update's power-off
skips the clear, which is why the radio switches itself back on afterwards. Coming up on, stock sets the bit, clears the forced-start bit 4 and
saves both at once, early in its bring-up (`0x2006b068`, from `0x2006b538`), before the FPGA,
sub CPU or front panel; a wake into remote standby does not. So a radio that stock has switched
on holds the bit set in EEPROM until stock's own power-off clears it.

Two ways out avoid resuming the replacement at all, both **inferred** until tried on a radio:

- **Off, then restart on wake.** The replacement copies the sequence down to `WFI` and, when
  POWER wakes it, restarts by watchdog. Stock then cold-boots from flash. It comes up on only if
  EEPROM holds the "was on" bit set; setting it in RAM is not enough. A replacement that took
  over from a stock radio that was switched on normally inherits the bit set, so it needs no
  EEPROM write provided it never clears the bit.
- **Restart into stock's off state.** The replacement does the save and teardown, clears the
  "was on" bit in EEPROM, then restarts by watchdog, so that stock boots into its own off loop
  and handles the next press itself. This needs the replacement to write the EEPROM.

Either way, stock's EEPROM keeps what stock last saved unless the replacement performs the save
in step 2 itself; a replacement that keeps its own settings elsewhere, on the card for example,
can leave the EEPROM, and with it the "was on" bit, untouched.

## The D-STAR DV DSP (C5517) and its boot flash

The IC-9700's D-STAR processing runs on a dedicated DSP, **IC502 TMS320C5517** (TMS320C5517AZCHA20, the 200 MHz grade; MAIN unit; service manual parts list, **confirmed (manual)**)
(C55x), which boots itself from the shared serial-NOR flash **IC331**. The
control contract (RSPI0 commands, the DSP image, the D-STAR role) and a
contributor "getting started" guide are in
[firmware-implementation.md](firmware-implementation.md); this section is the
physical part.

### The TMS320C5517

A C55x v3.3-generation fixed-point DSP (**confirmed (datasheet)**, TI SPRS727C):
two 17×17 multiply-accumulate units, a 40-bit primary and a 16-bit secondary
ALU, **16-bit fixed point only (no hardware float)**. Rated 75 MHz (1.05 V core),
175 MHz (1.3 V) or 200 MHz (1.4 V). On-chip memory: **320 KiB RAM** (64 KiB
DARAM in 8×8 KiB dual-access blocks, first 192 bytes reserved for memory-mapped
registers; plus 256 KiB SARAM in 32×8 KiB single-access blocks) and **128 KiB
ROM** (the SPI/boot-mode bootloader, TI driver-library lookup tables, and an FFT
hardware-accelerator (HWAFFT) API table). One FFT hardware accelerator; no CRC,
AES or dedicated Viterbi unit. Three power domains (core CVDD, I/O DVDD, EMIF
DVDDEMIF) via integrated LDOs.

**Clock.** `CLKIN` is a dedicated **12.288 MHz** `DVCK` net, divided from the
49.152 MHz reference oscillator through two SN74AHC74 flip-flops — the DSP has no
crystal of its own (**confirmed (manual)**). The firmware then programs the
DSP's internal PLL to multiply up to its running core clock, but **that
multiplied value has not been read or measured** — 200 MHz is the part's rating,
not a measurement (**unknown** for the actual clock).

How the clock changes with the mode is now known, though the multiplier is not
(**confirmed (static)**, observed by traced execution of E1.50 with Icom's DSP
image running, 11 Dec 2026). Asleep in FM, the DSP runs with its **PLL bypassed and
nearly every peripheral clock gated** (PCGCR1 `0x7fff`, PCGCR2 `0x00ff`). On DV
entry it selects the PLL output (register `0x1C1F` goes 0 → 1, `0x1C22` goes
`0xe000` → 0), ungates I2S0, I2S2 and the SPI-class clocks (PCGCR1 `0x3cf9`, PCGCR2
`0x003d`), and clears `0x1C3A`/`0x1C3B`. DV → FM reverses all of it. A MAIN/SUB
exchange in FM did the same round trip. The PLL's multiplier, and so the DV core
clock, still needs the PLL registers decoding against TI's TRM (SPRUH16B).

**I/O map the firmware uses** (**confirmed (static)**; the rest of the part's
peripherals are present but unreached): SPI at `0x3000–0x3009` is the boot-flash
master (clock divider SPICDR = 7); McSPI at `0x3400…` is the ARM control link (the RSPI0 far end); `I2S0`
and `I2S2` are configured and used (`I2S3` unused), both with SCTRL `0x8020`:
enabled, 32-bit words, slave, as [firmware-implementation.md](firmware-implementation.md) has it (traced execution of E1.50, 11 Dec 2026); the 10-bit SAR ADC at
`0x7012…0x701A` reads four board-strap inputs (`DV_MAT1…4`). The EMIF, McBSP,
DMA, timers, USB, MMC/SD, UHPI and UART blocks exist on the silicon but are not
reached — in particular **the EMIF is unused, so the DSP has no external memory
of its own** beyond the shared IC331 it boots from (**inferred**).

**Access paths — there is only one way in.** The boot-mode pins are hard-strapped
on the PCB for SPI-flash boot (24-bit address; the loader issues SPI `0x03` read,
three address bytes, sequential, no dummy cycle), read once at the DSP's own
power-up (**confirmed (static/manual)**). UHPI is a real boot mode on this part
but is **not wired** on this board. The DSP's JTAG/emulation port **is** brought
out on the DV-DSP sheet (10-3, PDF page 76) as the nets `DV_TMS`, `DV_TCK`,
`DV_TDI`, `DV_TDO`, `DV_TRST`, `DV_EMU0` and `DV_EMU1` (**confirmed (manual)**);
whether they terminate at a pad or connector is not resolved here, but they are
named inter-sheet nets, not bare die pads. (The same is true of the sub CPU's SWD
port and the FPGA's JTAG, below; only the main CPU's JTAG reaches a populated
connector, J101.) The DSP's boot-SPI bus (`DBT_CLK/DO/DI/CS`, through CPLD IC301 pins
69/71/70/72) is a **physically separate** path from the ARM's RSPI0 control link
(`DSP_CK/STB/SO/SI` — same chip, different pins), so the ARM cannot feed the DSP
code over the boot bus; the ARM reaches IC331 only indirectly, through its own
SPIBSC1 controller and the CPLD's shared-flash arbitration. The one lever the ARM
holds over the DSP is **CS2 `+0` bit 5, the DSP reset release** (and CS2 bit 3,
which the CPLD routes to GPIO16/INT0 as a sleep/wake request) — neither is a
code-injection path. **The only way to run different code on the DSP is to write
IC331's DV-DSP region and let the chip boot it.**

### IC331 (S25FL127S) and its region map

IC331 is a **Spansion/Cypress/Infineon S25FL127S (full part `S25FL127SABMFI100`),
16 MiB** standard serial NOR (**confirmed (manual)** from the parts list; no
JEDEC-ID read is issued on the boot path, so the identity is schematic, not a
read-back). Standard SPI-NOR
command set (`0x03`/`0x0B` read, `0x02` 256-byte page program, `0x20`/`0xD8`
4 KiB/64 KiB erase, `0x06`/`0x04` WREN/WRDI, `0x05`/`0x01` RDSR/WRSR); family
endurance ~100,000 P/E cycles per sector (**datasheet rating**, not confirmed on
the fitted part). It is shared between the DSP and the FPGA at disjoint byte
ranges (**confirmed (static)**):

| Offset | Contents |
|---|---|
| `0x000000` | DSP loader (loader entry `0xF256`) |
| `0x010000` | DSP application boot table (entry `0xA9AC`) |
| `0x03FFFC` | 4-byte marker the DSP loader checks before running main — the **only** integrity check on the DSP boot path (no signature; the C5517 is a non-HS part) |
| `0x040000` | "resources" referenced by the main image |
| `[0, 0x40000)` | the **256 KiB DV-DSP partition** (loader + program + resources), identified by its own CRC32 |
| `0x0FFFF8` | 8-character FPGA version tag |
| `0x100000–0x8D455C` | FPGA configuration bitstream, **8,209,756 bytes** |

**Who writes it.** Only the ARM, over its SPIBSC1 controller (`0x3FEFB0xx`) on the
CPLD-arbitrated shared bus; the DSP only *reads* IC331 (boot-SPI, at power-up) and
the FPGA only *reads* it (configuration). The stock SD-card updater compares the
FPGA version tag and the DSP version separately and rewrites only what differs —
sectors below `0x40000` when the DSP version differs, at or above when the FPGA
version differs — streaming an LZSS container, verifying with an **unkeyed MD5**
(not a signature) and comparing each 64 KiB sector against current content before
erasing. **There is no stock-image authentication on either the DSP boot path or
the ARM updater path** (**confirmed (static)**): a same-version image is skipped,
but a correctly-tagged, differently-built image is written.

## The FPGA (IC7601, Cyclone V) — device, configuration and wiring

The signal-processing FPGA is **IC7601, an Intel/Altera Cyclone V E
`5CEFA9F23I7N`** (image version 3.27). It sits between the LTC2156-14 ADC and the
DAC3482 and carries two Nios II soft CPUs; the bitstream contents, the soft CPUs
and the ARM-side interface are in
[firmware-implementation.md](firmware-implementation.md) (and the CS1 window map
in [firmware.md](firmware.md) / [peripheral-map.md](../common/hardware/peripheral-map.md)).
This section is the physical device and how it is configured.

The part number decodes as the Cyclone V E **A9** member (about 301k logic elements), FineLine
BGA package F23, industrial temperature grade, speed grade 7 (**confirmed (datasheet)**, Intel's
Cyclone V ordering code). The A9 has 113,560 ALMs, 1,220 M10K memory blocks and 342
variable-precision DSP blocks (**confirmed (datasheet)**, Intel's Cyclone V device overview).

**JTAG.** The FPGA's dedicated JTAG port is brought out on the FPGA sheet (10-11, PDF page 84)
as the nets `ATMS` (ball P5), `ATCK` (V5), `ATDI` (W5) and `ATDO` (M5) — a Cyclone V can be
configured or debugged over JTAG as an alternative to the passive-serial path below — but, like
the DSP's and sub CPU's debug ports, they end at named nets with no connector drawn on the
schematic (**confirmed (manual)**). The Active-Serial configuration pins are wired too
(`nCSO` = `AS_CS`, `DCLK` = `AS_CK`, `AS_DATA0–3`), though this board configures in passive
serial, not active serial (below).

**Configuration path.** The FPGA is configured in **passive-serial mode**:
`MSEL[4:0]` = `10000` (**confirmed (manual)**), set by a closed copper link
**CP7903 grounding MSEL1** (an earlier reading of `10010`/active-serial missed the
link and is corrected). The handshake pins go to the CPLD (IC301): `nCONFIG` =
`RBT_CFG`, `nSTATUS` = `RBT_ST`, `CONF_DONE` = `RBT_BT`; the FPGA's `INIT_DONE`
(ball T18) is **not connected**, nor is `CRC_ERROR` (T17) (**confirmed (manual)**, IC-9700 Service
Manual, sheet 10-11, PDF page 84). Those three are the only configuration lines between the FPGA
and the CPLD; the CPLD's other FPGA lines are `HSK1`, `RTAD`, `RTBD`, `RZ_RSV1`, `RZ_RSV2` and
`CPLD_WAIT` (sheet 10-2, PDF page 75). So the "final ready" flag the firmware waits for (below,
CS2 `+0x8` bit 3) is made inside the CPLD from a source that is **unknown**, not from that pin. The clock and data lines — `DCLK` = `AS_CK` (FPGA ball V3) and `DATA0`
= `AS_D0` (ball AB4) — are the `RBT_CLK`/`RBT_DI` serial nets, which are **shared
with IC331's own serial pins through a CPLD-controlled mux** (`Cc[6]` streams
IC331 → FPGA during configuration; `Cc[7]` gives the main CPU flash access). The
**main CPU is wired to these lines on its port-2 SPI/SPIBSC pins — `DATA0` → P2_1,
`DCLK` → P2_4** (**confirmed (manual)**; this corrects an earlier reading that put
them on `P1_0`/`P1_4`, which in fact carry the EEPROM RIIC0 clock `ECK` and the
RTC IRQ `IRQ4`). Icom's `fpga_configure` sequence (main-CPU `0x20101060`,
**confirmed (static)**): clear/set CPLD `0x08000002` bit 0; one SPIBSC1
transaction `SMCMR=0x00030000`, `SMADR=0x00100000`, `SMENR=0x00004700`,
`SMCR=0x00000101` (READ `0x03`, 24-bit address `0x100000`, no data phase,
chip-select retained); hand the clock pin to GPIO and set `P2_4` to input
(`PM2[4]`); set/clear CPLD `+0xc` bit 6 and poll `+0x08` for `CONF_DONE`; the CPLD
then streams IC331 → FPGA.

Because it is passive serial and the main CPU can drive `DATA0`/`DCLK` (P2_1/P2_4),
**the main CPU could in principle configure the FPGA from its own RAM**, not only
point the CPLD at IC331 — so the earlier "the only way in is an IC331 write"
conclusion is withdrawn. What is **not proven** is whether the CPLD (IC301) can be
made to release those lines to the main CPU while keeping IC331 deselected: there
is **no proven safe mux state** for a RAM load yet (the CPLD's own MachXO logic
cannot be read).

**Reconfiguration and volatility.** Configuration is **volatile**: the FPGA holds no image of
its own and is loaded from IC331 at every power-up, so a power cycle always restores the
bitstream stored there. Because `nCONFIG` is driven, and `nSTATUS` and `CONF_DONE` are observed,
through the CPLD's registers, the main CPU can also **reconfigure the FPGA in-system after boot**,
not only at power-on (**confirmed (static)**, the stock configure sequence above). Passive-serial
configuration of a Cyclone V is fully synchronous to `DCLK`, with no maximum clock period and no
configuration time-out, so the clock may be paused or run slowly without failing
(**confirmed (datasheet)**, Intel Cyclone V device datasheet). On a real IC-9700 reloading the E1.50
bitstream, one run (**confirmed (radio)**; representative, not a tolerance): `nSTATUS` fell about
1 µs after `nCONFIG` was asserted, rose again about 405 µs after its release, and `CONF_DONE`
asserted about 2.05 s after release, for the full compressed image of about 8 MB; the CPLD's
status byte stepped cleanly through reset, `nSTATUS` and `CONF_DONE`. `CONF_DONE` is not the last
stage. Stock then waits for a separate **final-ready** bit in the same CPLD status byte, and counts
the FPGA as configured only when both are set. How the CPLD derives that bit is not known; it
follows the FPGA's entry to user mode and its soft CPU's start-up, which includes reloading its
tables from IC331, and it can lag `CONF_DONE` by a variable time. Stock treats a failed handshake
as retryable: it **re-runs the whole configuration, up to about 30 times**, before giving up, so
the worst case is about 30 × 2 s and an occasional slow start is normal (**inferred**, traced in
the firmware, one source; once on a radio a single pass timed out waiting for final-ready, which
a retry would have cleared). A replacement that reconfigures the FPGA should wait for the
final-ready bit and retry in the same way. A bare reconfiguration is
not the whole story. The fabric comes up with its registers at reset, and stock runs a
post-configuration initialisation in two parts before receive works normally (**inferred**,
traced in the firmware, one source, not yet repeated on a radio):

1. **Receive gain and AGC reference.** Each receiver's gain word in the CS1 window (MAIN and SUB
   separately) carries the radio's Total Gain calibration, chosen by band and receive chain, in
   its high byte. The system Nios turns it into the processing-gain reference that normalises the
   raw signal-meter detector. Until it is written, the detector reads a large uncorrected value
   instead of its near-zero no-signal baseline, so the S-meter is meaningless after a bare
   reconfiguration. The AGC table itself is on the FPGA side and reloads with the bitstream.
2. **Audio SSI and DMA.** The DV, recorder and monitor audio paths run over the main CPU's SSIF
   channels with the DMAC, and these must be set up again (clock and format, DMA descriptors,
   then channel enable) or they stay silent although configuration succeeded. The fabric drives
   the SSI pins unconditionally, so there is no FPGA-side enable to pair with it.

Stock configures the FPGA once per power-up and has no dedicated re-configuration routine: the
audio set-up is one reusable routine, and the gain re-seat is the cold-boot receiver set-up, a
full per-receiver recompute.

**Runtime flash read.** After configuration the FPGA is itself a full **SPI
master on IC331**: `RBT_CLK` ball H8, `RBT_CS` G6, `RBT_DO` E6, `RBT_DI` G8, in
the system soft-CPU clock domain (**confirmed (manual + structural)**, SM PDF
p85). Data it reads lands in uninitialised width-1 M10K buffers, not the code
banks — so the FPGA loads **data** (not its own program) from IC331 at run time.

**ADC/clock pins and domains** (**confirmed (structural)** from the bitstream,
matched to the schematic): `RZ_D0–15` bidirectional on one shared output enable;
`RZ_A1–A12`, `CS1`, `RD`, `WE1`, `BCLK` inputs (`WE0` unused — see the CS1-write
note in [firmware.md](firmware.md)); `FC_DREQ` (ball G12 → main-CPU P1_8) and
`CPLD_WAIT` outputs. The ADC enters on **15 LVDS pairs**, seven per channel plus the overflow,
so both channels arrive at the full 14 bits, DDR, clocked from `ADCLK` on ball N9 (≈ 196.608 MHz,
believed), which is the ADC's `CLKOUT` (the bit order and edge alignment are under "LTC2156-14
dual ADC", above). An earlier structural reading of 13 pairs (12 data plus overflow) was superseded by a
later trace of the same fabric; [hardware.md](hardware.md), "Disagreements", has the history. Internal clock domains, as PLL ratios to `MCLK`:
DSP ×2, system / soft CPU ×3, TX ×4, DAC ×6.

## Transmit hardware: PA, bias, drive, APC, protection and meters

The physical side of the transmit contracts in
[firmware-implementation.md](firmware-implementation.md), "Transmit: the control contract". The
PA units per band are in [hardware.md](hardware.md); the signal path from the FPGA to the DAC3482
is in [signal-chain.md](signal-chain.md). Nets and parts are from the service manual, MAIN sheets
10-2 and 10-8 to 10-16 (**confirmed (manual)**) unless marked; volts derived from resistor values
are nominal (**inferred**), never calibrated.

**The slow DAC, IC2851 (R2A20169SA).** Twelve 8-bit outputs on the port-10 bus (select 4: a
reversed one-based channel nibble, then eight data bits). Firmware channel n (zero-based) is pin
`Ao(n+1)`:

| Channel | Net | Role |
|---|---|---|
| 0, 1 | VFIDV, VDIDV | 2 m final and driver idle bias |
| 2, 3 | UFIDV, UDIDV | 70 cm final and driver idle bias |
| 4, 5 | 12FIDV, 12DIDV | 23 cm final and driver idle bias |
| 6 | **POCV** (Ao7) | power set-point, the reference for the forward-power ALC |
| 7 | **DRIV** (Ao8) | drive, buffered to DRIVP for the TX PIN attenuators |
| 8 | **ICCV** (Ao9) | current-limit reference for the ID APC |
| 9 | FANV (Ao10) | fan drive, through IC2861/Q2881 |
| 10, 11 | REF1V, REF2V | reference-oscillator trims (coarse, fine) |

VrefU is the 5 V supply and VrefL ground, so the nominal output is `5 × (code + 1) / 256` V:
**code 0 is about 20 mV, not 0 V** (Renesas datasheet; settling 150 µs under its test load, not
the ALC loop's response). DRIV is buffered by IC2861/Q2871 with emitter feedback: nominal
DRIVP/DRIV = 1 + 82/470 ≈ 1.174, with a 470 µs input time constant (R2871 47 kΩ, C2871 10 nF).
The PIN attenuation per volt is **unknown**.

**The ALC/APC network** (sheet 10-8). Four branches feed one control node, which drives IC2601 and
Q2601 and so the ALC line to the TX PIN attenuators (sheet 10-10):

- **Forward-power ALC**: per-band fast and slow branches (IC2501, IC2541) compare the forward
  detectors VFORLP/UFORLP/12FORLP with POCV. Select-1 bit 6 **AMS** (IC2801 Q7) switches the AM
  branches; bit 7 **NASBS** (IC2801 Q8) switches the non-SSB/AM branches, including the
  Q2561/Q2567 paths.
- **SWR APC**: the reflected detectors VREFLP/UREFLP/12REFLP through D2582–D2584, IC2541 pins
  12/13 → 14 and D2581. An analogue fold-back with no firmware set-point; its trip level is
  **unknown**. An NTCG16 element in this circuit is temperature compensation, not a PA sensor.
- **ID APC**: ICCV against the current sense IDLP at IC2541 pins 9/10 → 8 and D2571. Ignoring
  saturation, its output is nominally `28 × ICCV − 27 × IDLP` (270 kΩ feedback, 10 kΩ input).
- **External ALC**: the ACC `EALC` input through the EXT-ALC branch (Q2591), −4 to 0 V.

**Meter senses** are separate nets from the actuator. IC2621 amplifies FORL and REFL; IC2601 also
gives **ALCL**; IC2651 sums the current senses into IDL. All go to main-CPU analogue inputs:

| Net | ADC | Nominal scaling |
|---|---|---|
| VDL (supply) | AN1 | divider 4.7 kΩ / 1 kΩ: supply ≈ `count × 3.3/1023 × 5.7` V |
| IDL (current) | AN2 | `3.3 z / (4 × 1023)` ≈ `0.1649 × I_PA + 0.1633 × I_8V + 0.1347` V, z the stored ×4 count |
| FORL, REFL | AN3, AN4 | per-unit calibrated only |
| ALCL | AN6 | per-unit calibrated endpoints |

IDLP comes from PA-B's INA199A2 (IC51, gain 100) across a 2 mΩ DC-input shunt (R52), scaled by
R53/R54; DIDL from IC1261 across the 20 mΩ PA8V shunt (R1261). IDL is therefore a weighted sum,
not a single-FET current.

**PA temperature.** Each PA has an NTC divider into the sub CPU's ADC channels 3–5 (VTHML, UTHML,
12THML): on PA-A and PA-B an NTCG164LH333JT (33 kΩ at 25 °C, B25/85 4550 K) above 1.8 kΩ from the
5 V rail; PA-C uses R71/R72. The sub CPU reports the raw 10-bit counts; nothing converts them to
Celsius (**confirmed (static)**). The nominal conversion is
`R = 1800 × (5 / (3.3 × raw/1023) − 1)` Ω and `T = 1 / (1/298.15 + ln(R/33000)/4550) − 273.15` °C
(**inferred**, ±5 % resistance, ±3 % B).

**Bias.** DAC0–5 set the final and driver idle bias per band; the firmware fills only the active
band's pair, from the alignment record, and only under its transmit gate. The factory bias
adjustment finds those codes by stepping until the AN2 current reaches a stored target.

**Band switching and keying lines.**

- The sub CPU's **PF0 = TXS** and one of **PF1 = VTXS, PF6 = UTXS, PF7 = 12TXS** select the
  transmitting PA path (sheet 10-2); its input **PB2 = SCTXS** comes from the CPLD.
- The CPLD's **TRAS** drives the Q2933/Q2932 pull-down on **ACC SEND** (J2911 pin 3); **Q2931**
  returns the line as **SENI**. In firmware these appear as CS2 `+0` bit 4 and CS2 `+4` bit 1
  (**inferred** from the wiring and the keyed polarity).
- The [MIC] jack's pin 5 is the **PTT input** ([hardware.md](hardware.md), "Front panel"); the
  service manual also shows an open-collector sink on that pin (Q493 driving Q492). Front register
  `0x02` bit 0 is the front unit's **PTT-port output**, set and cleared by the main CPU in its SCIF4
  frames at key-up and unkey; it enables no RF itself (corrected 12 Dec 2026 from an earlier reading
  as the [MIC] jack's sequencer output; [front-panel.md](front-panel.md)). Which front-register bit
  carries the PTT input, and so how the main CPU reads microphone PTT, is **unknown**.

**The DAC3482 (IC7201).** Control balls from the FPGA: DASCLK J8, DACS J9, DASDIO H10, DADO J13;
reset L7, **TXENABLE K7**, sleep D6, alarm J7. Its analogue output is enabled when the serial
`sif_txenable` bit **or** the TXENABLE pin is high; disabling needs both low (TI SLAS748). Stock
leaves the serial bit clear, so the pin decides, and the FPGA logic driving K7 is **unknown**.
Silence at the DAC input is not an inhibit: the PIN attenuators, the BGA616 (IC3031), the band
switch (IC3061) and the PA bias all follow it.

**Open questions (transmit hardware).** Volts and dB per code of POCV and DRIV on a radio; the
ALC loop's gain, attack and release; the SWR APC's trip level and the ID APC's onset in amperes;
the CPLD equations from TRAS to SENI and SCTXS; the FPGA's driver for TXENABLE; real PA
temperature against count. All want a radio, a dummy load and a scope.

## The PA units: per-band RF line-up

The three power-amplifier boards share one skeleton — pre-driver MMIC → driver FET → final FET →
band low-pass filter → antenna, with a parallel forward/reflected-power detector and a bias-enable
stage — and differ in the TX/RX switch and the final device. The control side (bias, APC, meter
senses, keying) is under "Transmit hardware" above; this is the RF line-up, from the service-manual
schematics (MAIN sheets 10-14, 10-15 and 10-16, PDF pages 87–89, **confirmed (manual)** unless
marked).

| Stage | PA-A (144 MHz) | PA-B (430 MHz) | PA-C (1200 MHz) |
|---|---|---|---|
| Pre-driver MMIC | IC101 MMG3H21NT1 | IC101 MMG3H21NT1 | IC141 MMG3H21NT1 |
| Driver FET | Q201 PD85004 | Q201 PD85004 | Q101 PD85004 |
| Final FET | Q301 AFT05MP075NR1 | Q301 AFT05MP075NR1 | Q81 AFT09MS031NR1 |
| TX/RX switch | relay RL401 (EE2-3NUH) | **PIN-diode quad D401–D404** | relay RL51 (ARS14A09) |
| Antenna limiter | D601/D602 LRB751S | D601/D651/D652 LRB751S | D21/D22 LRB751S |

- The pre-driver (MMG3H21NT1) and driver (PD85004) are the **same two parts on all three bands**;
  only the final differs — AFT05MP075NR1 serves both 144 and 430 MHz (different matching),
  AFT09MS031NR1 the 1.2 GHz board.
- **TX/RX switching is not the same per band.** PA-A and PA-C use electromechanical relays (RL401,
  RL51); **PA-B switches with a PIN-diode quad (D401–D404), not a relay.** A reader expecting a
  relay on every band would be wrong on 430 MHz.
- **IC1161 on PA-A is an RF SPDT switch, not an amplifier.** It is an NJG1152KA1 (pins RFIN,
  RFOUT1, RFOUT2, VCTL, GND); despite sitting where a receive preamp would, it routes rather than
  amplifies. The 144 MHz front end's gain/attenuation is a PIN-diode attenuator (D1121–D1124,
  1SV308) switched from VEPS/VEPL, with bias transistors Q701 (2SB1201), Q702 (2SA1576AR) and
  Q703 (LDTC114EE).
- Forward/reflected power on each board is sensed by a pair of NJM2904CRB1 dual op-amps (two
  separate detector stages, one near the driver and one near the antenna/LPF), feeding the
  per-band level nets (VFORL/VREFL/VDIDV/VFIDV on PA-A, the U-prefixed set on PA-B, the 12-prefixed
  set on PA-C).
- PA-B carries the current-sense amplifier **IC51 INA199A2** across a **2 mΩ shunt R52** — the
  part named under "Transmit hardware" above, where IDLP's scaling is given, now confirmed with its
  exact suffix and shunt value. Its bias is gated by Q31 (TJ50S06M3L) and Q32 (LDTC114EE).

**PA-C (1200 MHz) extras.** The 23 cm board carries the up/down-conversion chain the other two
bands do not:

- **IC271 LMX2581** — the conversion PLL (33-pin). Its serial lines CE/LE/DATA/CLK and lock-detect
  map directly to the J9201 flat cable's CE12/LE12/DAT12/CLK12/ULCKL12 (see the connector net lists
  below), so the whole PLL programming bus is carried from the MAIN unit. The PLL's reference and
  profiles are under "The reference oscillator and clock tree" above.
- **IC231 ADL5350ACPZ-R7** — the mixer (9-pin), output net 12TIF to J251 → MAIN unit.
- **Two BGA616 MMICs** (Infineon wideband silicon), confirmed from the June-2019 addendum's PA-C
  parts list (**confirmed (manual, addendum)**); roles **inferred** from where each sits on the
  addendum's voltage-diagram sheet 10-16a:
  - **IC191** — in the receive path immediately behind the [1.2G ANT] jack, ahead of the
    mixer/synthesiser block: the 1.2 GHz RX front-end preamp.
  - **IC421** — in the receive path immediately before the 12RIF output connector to the MAIN
    unit: the IF buffer driving 12RIF. (The March schematic sheet showed only IC191; the addendum
    parts list adds IC421.)
  Both are distinct from the MAIN-unit BGA616 **IC3031** in the common VHF/UHF receive chain, which
  the addendum's block-diagram sheet 9-2a now confirms by name (**confirmed (manual, addendum)**),
  not just by designator.
- **IC301 NJM2881F33** — a 3.3 V LDO supplying the PLL/mixer section locally (3R3V rail on PA-C).
- Bias/keying transistors Q2 (2SB1201), Q1 (2SA1576AR), Q3 (LDTC143ZE) from 12EPS.

## Main-CPU ball map (IC101, RZ/A1H)

IC101 is the Renesas **R7S721001VCBG** (RZ/A1H) in a BGA; the ball coordinates below are from MAIN
sheet 10-1 (PDF page 74), read beside each pin (**confirmed (manual)** unless marked). The sheet
draws the CPU as four quadrant instances. **Ball coordinates are read on each net's own row and are
reliable.** The **port-bit labels for the control-signal nets on ports 8–10 sit one row below the
net names** (the layout artifact noted for the port-10 serial bus in [hardware.md](hardware.md),
"The port-10 serial bus"), so a port bit read from the sheet beside such a net runs one low; those
labels are therefore reproduced here only where the firmware has independently fixed the bit. The
memory bus (ports 6 to 8.5) fills its ports exactly and is read directly.

### Memory interface (SDRAM / bus controller)

The 16-bit data bus and the address/strobe bus, each through a series resistor to IC102 (the
SDRAM):

| Port | Net | Ball | Port | Net | Ball |
|---|---|---|---|---|---|
| P6_0 | RZ_D0 | B3 (R109) | P7_0 | RZ_CS3 | H1 |
| P6_1 | RZ_D1 | D6 (R110) | P7_1 | RZ_RAS | J3 |
| P6_2 | RZ_D2 | C4 (R111) | P7_2 | RZ_CAS | J2 |
| P6_3 | RZ_D3 | D5 (R112) | P7_3 | RZ_CKE | J1 |
| P6_4 | RZ_D4 | A2 (R113) | P7_4 | RZ_RD/WR | K3 |
| P6_5 | RZ_D5 | C1 (R114) | P7_5 | RZ_WE0 | K2 |
| P6_6 | RZ_D6 | D2 (R115) | P7_6 | RZ_WE1 | K4 |
| P6_7 | RZ_D7 | D1 (R116) | P7_7 | RZ_RD | K1 (R126, 22R) |
| P6_8 | RZ_D8 | E3 (R117) | P7_8 | RZ_A1 | L3 |
| P6_9 | RZ_D9 | E2 (R118) | P7_9 | RZ_A2 | L2 |
| P6_10 | RZ_D10 | F3 (R119) | P7_10 | RZ_A3 | M1 |
| P6_11 | RZ_D11 | F1 (R120) | P7_11 | RZ_A4 | N1 |
| P6_12 | RZ_D12 | G3 (R121) | P7_12 | RZ_A5 | N2 |
| P6_13 | RZ_D13 | H4 (R122) | P7_13 | RZ_A6 | N3 |
| P6_14 | RZ_D14 | H2 (R123) | P7_14 | RZ_A7 | P1 |
| P6_15 | RZ_D15 | (via R125; ball not legible in the crop — **inferred**) | P7_15 | RZ_A8 | P2 |
| | | | P8_0 | RZ_A9 | P3 |
| | | | P8_1 | RZ_A10 | R1 |
| | | | P8_2 | RZ_A11 | R2 |
| | | | P8_3 | RZ_A12 | R3 |
| | | | P8_4 | RZ_A13 | U2 |
| | | | P8_5 | RZ_A14 | U4 |

The external bus clock `CKIO` (net `RZ_BCLK`) is on ball **V1**, through R108 (22R). RZ_WE0 (CPU
ball K2) is the write-enable the FPGA ignores — the FPGA takes writes on WE1 — as described in
[firmware.md](firmware.md).

### Control, serial-flash, LAN and serial-bus nets

Keyed by net and ball (balls **confirmed (manual)**); a port bit is given only where the firmware
independently fixes it, because the sheet's raw port-bit labels for this region carry the one-row
offset noted above.

| Net | Ball | Port bit | Role |
|---|---|---|---|
| CPLD_RES | V2 | — | CPLD reset |
| CPLD_SLP | V3 | **P8_10** (firmware) | CPLD sleep control |
| DRXD | W2 | — | [DATA]-jack / debug UART receive |
| UPWS | W3 | — | USB supply switch |
| DTXD | Y1 | — | [DATA]-jack / debug UART transmit |
| DX_MIC | V4 | — | I²S/SSIF microphone-path control |
| LAN_RSTL | AA1 (via CP103) | **P9_0** (firmware) | LAN8710AI PHY reset |
| CAPONS | AB2 | **P9_1** (firmware) | supercapacitor enable |
| SFL_CK | AA3 | — | boot-flash (IC181) SPIBSC0 clock |
| SFL_SS | C8 | — | boot-flash chip-select |
| SFL_D0 | A6 | — | boot-flash data 0 |
| SFL_D1 | B6 | — | boot-flash data 1 |
| SFL_D2 | C7 | — | boot-flash data 2 |
| SFL_D3 | A5 | — | boot-flash data 3 |
| LAN_TXCLK | B5 | — | LAN transmit clock |
| MCK | E21 | **P10_12** (firmware) | port-10 serial clock |
| MDAT | F20 | **P10_13** (firmware) | port-10 serial data |
| DX_REC | D22 | **P10_14** (firmware) | record-path control |
| RZ_STB | D21 | **P10_15** (firmware) | strobe into the CPLD |

The LAN data nets occupy P10_0–P10_10: LAN_TXER (AB4), LAN_TXEN (AA5), LAN_CRS (Y6), LAN_TXD0–3
(AB5, N19, N20, N21), LAN_RXD0–3 (M22, J21, J20, H21). P8_6 (LAN_COL) and P8_7 (STBDV) are drawn
without a ball coordinate on this sheet. Three of the balls above settle readings that had been
only reported: CPLD_SLP is on ball V3 (firmware P8_10), CAPONS on AB2 (firmware P9_1), and
LAN_RSTL on **AA1** through the common-mode filter CP103 — not the ground ball an earlier reading
gave it (the manual lists that ball among the grounds below).

### Clock-crystal, USB, analogue and special-function balls

Ball locations only; the clock frequencies and tree are in [hardware.md](hardware.md), "Clocks",
and under "The reference oscillator and clock tree" above.

| Net | Ball | Net | Ball |
|---|---|---|---|
| EXTAL | AB16 | USB_X1 | AB15 |
| XTAL | AA16 | USB_X2 | AA15 |
| RTC_X1 | AB8 | RTC_X2 | AA8 (no-connect) |
| AUDIO_X1 | W22 (no-connect) | AUDIO_X2 | W21 (no-connect) |
| VIDEO_X1 | Y22 | VIDEO_X2 | Y21 (no-connect) |
| VBUS0 | Y12 | VBUS1 | Y11 |
| DM0 | AB12 | DM1 | AA11 |
| DP0 | AA12 | DP1 | AB11 |
| JP0_0 | V21 | JP0_1 | U20 |
| AVref | AB21 | REFRIN | AA13 |
| BSCANP | AA22 | REXT | C14 (no-connect) |
| LVDSREFRIN | D11 (no-connect) | VRP / VRM | D14 / C13 (no-connect) |

The RZ/A1H's internal RTC crystal pins RTC_X1/RTC_X2 (AB8/AA8) are not both populated — RTC_X2 is
a no-connect — because the radio keeps time on the external RTC chip IC251 (below), not the CPU's
internal RTC. The four analogue inputs **VIN1A/VIN1B/VIN2A/VIN2B** (balls B15/B13/A15/A13) are
**all no-connect**: the RZ/A1H's on-chip ADC is unused on this board. Power-group balls: AVcc
(W18, AA20), USBAVcc (Y13), VDAVcc (B14), PLLVcc (W14), LVDSPLLVcc (D9), LVDSAPVcc (D12, C12),
USBAPVcc (AB14).

### JTAG

| CPU net | Ball | To J101 pin |
|---|---|---|
| TRST (MTRST) | V20 | 7 |
| TCK (MTCK) | U21 | 4 |
| TMS (MTMS) | V22 | 5 |
| RES (RES1) | Y8 | 1 |
| NMI | Y9 | — |

**TDI and TDO ball locations are not shown on this sheet** and are **left open** — on the RZ/A1H
the boundary-scan TDI/TDO share the USB-boundary pins elsewhere, which this sheet does not resolve;
not guessed. The JTAG header **J101** (10FLT-SM2-TB) pinout, same sheet:

| Pin | Net | Pin | Net |
|---|---|---|---|
| 1 | RES1 | 2 | MTDO |
| 3 | (blank) | 4 | MTCK |
| 5 | MTMS | 6 | MTDI |
| 7 | MTRST | 8 | (blank) |
| 9 | NC | 10 | (blank) |

MTDO and MTDI reach the header (pins 2 and 6), so the header itself is the debug entry; the
electrical and debug-tool notes are in
[../common/hardware/debug-access.md](../common/hardware/debug-access.md).

### Power and ground balls

These carry only a rail, with no further net name:

- **Vss (ground):** AB22, AB20, AB17, AB13, AB10, AB7, AA14, AA10, Y14, Y10, W17, W16, W15, W11,
  W8, W7, W1, U22, U1, A1, A8, A12, A14 (VDAVss), A22, B2, B12, B21, C3, C9, C15, C20, D4, D10,
  D15, D19, G22, J9–J14, K9–K14, L9–L14, M9–M14, N9–N14, P9–P14, P19.
- **Vcc:** W10, W9, U19, T4, R19, R4, J19, K19, M4, C2, D3, B1, D13, E4, F4, T19.
- **PVcc:** W5, W6, W4, W12, W13, W19, L19, M19, N4, P4, Y3, Y20, AA2, AA21, AB1, D18, D17, D16,
  D8, D7, C19, B20.

### Other devices on the CPU sheet (10-1)

- **IC102 MT48LC4M16A2P** (the 8 MiB SDRAM) is drawn with its full numbered pinout, wired 1:1 to
  the RZ_D*/RZ_A*/RZ_CAS/RZ_RAS/RZ_CKE/RZ_WE1/RZ_BCLK nets above.
- **IC171 NJU7704F3** — the reset supervisor / voltage detector (pins CD, VDD, MR, VOUT); it is the
  reset source named under "Power" in [hardware.md](hardware.md).
- **IC201 S-1009N30I** — a second supervisor-class part on the reset/NMI timing (not previously
  recorded).
- **IC251 RX-8803LC** — the RTC (RIIC1 at `0x32`, 1 Hz on IRQ4, as [hardware.md](hardware.md) has
  it), here with its full pinout: N.C., FOE, VDD, FOUT, SCL, T1(CE), EVIN, INT, GND, T2(Vpp), SDA,
  N.C., driving the nets RTC_IRQ, RTC_SDA and RTC_SCL.

## Inter-board flat-cable connector net lists

Five flat-cable sockets on the MAIN board (B-8824F) carry every inter-board signal, 1:1 to the
matching header on each far board. Net lists from the board-layout sheet 7-1 (PDF page 55), checked
against PA-A J1 (sheet 7-3), PA-B J501 (7-5), PA-C J501 (7-7) and the DISPLAY J601 (7-10)
(**confirmed (manual)**). The band each PA connector serves is fixed by its net prefix (`V` =
144 MHz, `U` = 430 MHz, `12` = 1200 MHz).

### J9001 — MAIN → PA-A (144 MHz), 30-way

| Pin | Net | Pin | Net |
|---|---|---|---|
| 1 | VFORL | 16 | VREFL |
| 2 | GND | 17 | VTHML |
| 3 | GND | 18 | VEPL |
| 4 | GND | 19 | VEPS |
| 5 | GND | 20 | VPONS |
| 6 | GND | 21 | VATONS |
| 7 | GND | 22 | VRXS |
| 8 | GND | 23 | VTXS |
| 9 | GND | 24 | VFIDV |
| 10 | GND | 25 | VDIDV |
| 11 | NC | 26 | 5V |
| 12 | 5V | 27 | NC |
| 13 | 8V | 28 | 8V |
| 14 | NC | 29 | 14V |
| 15 | 14V | 30 | 14V |

### J9101 — MAIN → PA-B (430 MHz), 30-way

| Pin | Net | Pin | Net |
|---|---|---|---|
| 1 | UFORL | 16 | UREFL |
| 2 | IDLP | 17 | UTHML |
| 3 | PWRS | 18 | UEPL |
| 4 | GND | 19 | UEPS |
| 5 | GND | 20 | UPONS |
| 6 | GND | 21 | UATONS |
| 7 | GND | 22 | URXS |
| 8 | GND | 23 | UTXS |
| 9 | GND | 24 | UFIDV |
| 10 | GND | 25 | UDIDV |
| 11 | NC | 26 | 5V |
| 12 | 5V | 27 | NC |
| 13 | 8V | 28 | 8V |
| 14 | NC | 29 | 14V |
| 15 | 14V | 30 | 14V |

### J9201 — MAIN → PA-C (1200 MHz), 30-way

| Pin | Net | Pin | Net |
|---|---|---|---|
| 1 | 12FORLP | 16 | 12REFLP |
| 2 | GND | 17 | 12THML |
| 3 | GND | 18 | 12EPL |
| 4 | GND | 19 | 12EPS |
| 5 | GND | 20 | 12PONS |
| 6 | GND | 21 | 12POFS |
| 7 | 12ATONS | 22 | 12RXS |
| 8 | 12TXS | 23 | 12FIDV |
| 9 | 12DIDV | 24 | DAT12 |
| 10 | CLK12 | 25 | LE12 |
| 11 | ULCKL12 | 26 | CE12 |
| 12 | NC | 27 | A5V |
| 13 | A5V | 28 | A5V |
| 14 | NC | 29 | 14V |
| 15 | 14V | 30 | 14V |

**CLK12, DAT12, LE12, CE12 and ULCKL12 are the 1.2 GHz PLL's serial programming bus:** they reach
IC271 (LMX2581)'s CLK/DATA/LE/CE and lock-detect pins on PA-C (sheet 10-16), so this flat cable
carries the whole PLL bus from the MAIN unit to the 23 cm board.

### J9301 — MAIN → DISPLAY (J601), 40-way

| Pin | Net | Pin | Net |
|---|---|---|---|
| 1 | GND | 21 | GND |
| 2 | PWRK | 22 | FLTXD |
| 3 | FLRXD | 23 | FRES |
| 4 | STB_LEDV | 24 | GND |
| 5 | LCD_DE | 25 | LCD_VS |
| 6 | LCD_HS | 26 | LCD_ON |
| 7 | LCD_CLK | 27 | LCD_B7 |
| 8 | LCD_B6 | 28 | LCD_B5 |
| 9 | LCD_B4 | 29 | LCD_B3 |
| 10 | LCD_G7 | 30 | LCD_G6 |
| 11 | LCD_G5 | 31 | LCD_G4 |
| 12 | LCD_G3 | 32 | LCD_G2 |
| 13 | LCD_R7 | 33 | LCD_R6 |
| 14 | LCD_R5 | 34 | LCD_R4 |
| 15 | LCD_R3 | 35 | GND |
| 16 | NC | 36 | 3R3V |
| 17 | 3R3V | 37 | 3R3V |
| 18 | NC | 38 | 5V |
| 19 | NC | 39 | 8V |
| 20 | 8V | 40 | 8V |

The 40-way width carries the LCD's RGB bus (LCD_R/G/B and the timing LCD_CLK/DE/HS/VS/ON) together
with the front-panel UART FLRXD/FLTXD, the power key PWRK and the front reset FRES — confirming
this socket is the DISPLAY unit's.

### J9401 — MAIN → SD card, 12-way

The SD-card flat cable, matching the SD-UNIT wiring diagram (PDF page 91) net-for-net:

| Pin | Net | Pin | Net |
|---|---|---|---|
| 1 | GND | 7 | SDWP |
| 2 | SDCD | 8 | SDDAT1 |
| 3 | SDDAT0 | 9 | GND |
| 4 | SDCLK | 10 | 3R3V (VDD) |
| 5 | NC | 11 | SDCMD |
| 6 | SDDAT2 | 12 | SDDAT2 |

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| X8601 49.152 MHz TCXO, `REFV` trim, doublers to 98.304 and 196.608 MHz (`DCREF`); `REF10M` on M9, `REFINS` on P7 | service manual sheets 9-2, 10-11 and 10-13 | confirmed (manual) |
| Main CPU from 48 MHz `USB_X1`; sub CPU from HSI/2 × 12 = 48 MHz | E1.50 and SUB V2.10 firmware | confirmed (static) |
| AD9518-1 start-up sequence, N = 96, nominal VCO 2359.296 MHz, six outputs and their divides; OUT1 to the DAC3482 clock; OUT2–OUT5 loads unresolved | E1.50 firmware, one source; DAC clock balls from the service manual | confirmed (static); loads open |
| AD9518-1 reference 24.576 MHz: X8601 → IC8691 → IC8692 ÷ 2 → R8695 → `CLOCK`; the same 1Q through R8694 and IC8693 to `FPCK_P/N` | IC-9700 Service Manual, sheet 10-13, PDF page 86; Analog Devices AD9518-1 product page; the datasheet table is not yet checked, for the VCO range | confirmed (manual, datasheet); `FPCK` = 24.576 MHz inferred |
| LMX2581 from `DCREF` (OSCin 196.608 MHz), three fixed profiles selected by band, its serial balls | E1.50 firmware (one source); the June-2019 addendum voltage-diagram sheet 10-16a draws the OSCin as a 196.608 MHz sine (±0.95 V) | confirmed (static, manual) |
| LTC2156-14 serial set-up fields (normal `CLKOUT` polarity, two's-complement, test patterns off); its ball binding | the write site is unlocated — the RX ADC serial set-up is in the FPGA system soft-CPU image, not the main ARM (whose `adc_init 0x200fb994` is the RZ/A1H SAR metering ADC) | fields inferred (the earlier "confirmed (static)" is downgraded: its firmware source is not located); balls inferred |
| DAC3482 PLL bypassed, 8× interpolation on 1179.648 MHz | E1.50 firmware | confirmed (static) |
| LTC2156-14 DDR lanes: even bit while `CLKOUT+` low, odd while high; data edge-aligned (tSKEW 0.3–0.55 ns, ENC→`CLKOUT` 1.3–2 ns); A2 `CLKOUT` delay 0/45/90/135° and invert, needs the duty-cycle stabiliser; `OF` is over- or underflow, DDR (A low, B high), same latency as data | Linear Technology LTC2157-14/LTC2156-14/LTC2155-14 datasheet rev B | confirmed (datasheet) |
| Encode on `ADC_ENC` from sheet 10-13, so `ADCLK` (N9/P9) is the ADC's `CLKOUT`; stock's A2 delay value | IC-9700 Service Manual nets | inferred; the A2 value unknown |
| DAC3482 word-wide or byte-wide by config2 `16bit_in`; word-wide I0,Q0,I1,Q1… on both `DATACLK` edges, I first; `FRAME`/`SYNC` on the rising edge, at least ½ period, periodic syncs a multiple of 8 samples; `FRAME` falling-edge block parity, `PARITY` pins word parity; 625 MSPS word-wide, 312.5 MSPS byte-wide | TI DAC3482 datasheet SLAS748G (January 2024), §6.3.2, Table 6-2, Figures 6-3/6-4, §6.3.11 | confirmed (datasheet) |
| DAC3482 on this board: all 16 pairs wired (word-wide); `DATACLK`, `FRAME`, `SYNC`, `PARITY` at about W22/Y22, W21/Y21, M22/L22, AB11/AB10; `OSTR` not connected; `DATACLK` 147.456 MHz, 294.912 Mwords/s | IC-9700 Service Manual, PDF text layer (balls approximate); arithmetic from the firmware's 8× interpolation | inferred; stock's `SYNC`/parity register set-up is decoded (next row) |
| DAC3482 stock set-up: `config1` = `0x0060` clears `word_parity_ena` (so word parity disabled), `frame_parity_ena` left at default 0 (FRAME parity never enabled); `SYNC` is register-triggered auto-sync exercised once at boot (writes to `config8`/`config16`/`config18`), not a pulsed external pin; writer at FPGA soft-CPU `0x01008220` | E1.50 FPGA system soft-CPU image; TI DAC3482 datasheet SLAS748G | confirmed (static); the full `config2` bit table and the independent `SYNC` pin still open |
| Reference trim path firmware → IC2851 `Ao11`/`Ao12` → IC2961 → `REFV`; no temperature coefficients in the calibration record | E1.50 firmware; service manual sheets 10-9 and 10-13 | confirmed (static, manual) |
| `PWRK` P1_5, `PWRS` P2_2, `CPLD_SLP` P8_10, `CAPONS` P9_1; P2 register addresses | E1.50 firmware; RZ/A1H hardware manual R01UH0403EJ0700 Rev. 7.00, §58.1; service manual nets | confirmed (static, manual) |
| Shutdown pin and CPLD states; deep sleep; wake interrupts and the `PDV` check; wake resumes from RAM | E1.50 firmware | confirmed (static) |
| CPLD power-up order on CS2 `+0` and `+2` | traced execution of E1.50, 11 Dec 2026 | confirmed (static) |
| POWER is firmware-read; nothing drops transmit if the main CPU dies; only DC removal is a sure stop | E1.50 and SUB V2.10 firmware | confirmed (static) |
| `SCTXS` follows the microphone PTT | wiring only | inferred; the mic PTT path itself is the front MCU's register `0x10` bit 0, confirmed (static) |
| Power-off sequence: key timing, short press, power-state byte, the six shutdown steps, cold-boot order, the `PDV` path | decompiled E1.50 main-CPU code, one source, 22 Dec 2026 | confirmed (static); not traced on a radio |
| A replacement must supply the power-off itself | OpenHamShack's replacement firmware on a real IC-9700, 22 Dec 2026 | confirmed (radio) |
| The supplies step in stock's order (`PWRS`, `FRES`, `SCRES`, `CAPONS`, SD power P5_7, then the CPLD) followed by `STBCR1` and `WFI` reaches standby with no restart | OpenHamShack's replacement firmware in the emulator, 25 Dec 2026 | confirmed (emulator); the rails falling untested |
| On or off after a restart: the boot chooser, the "was on" bit read from EEPROM, the forced-start cases | E1.50 boot chooser, one source | confirmed (static) |
| Two ways for a replacement to leave standby | reasoning from the above | inferred |
| IC502 TMS320C5517 (200 MHz grade) | service manual parts list | confirmed (manual) |
| C5517 cores, memory, ROM and power domains | TI SPRS727C | confirmed (datasheet) |
| DSP `CLKIN` 12.288 MHz from the 49.152 MHz reference; running core clock | service manual; firmware not decoded | confirmed (manual); core clock unknown |
| DSP clock gating asleep and in DV; I2S0/I2S2 set-up | traced execution of E1.50 with Icom's DSP image, 11 Dec 2026 | confirmed (static) |
| DSP I/O map in use; EMIF unused | E1.50 DSP image | confirmed (static); no external memory inferred |
| SPI-flash boot only; UHPI not wired; DSP JTAG/emulation port on nets `DV_TMS`/`DV_TCK`/`DV_TDI`/`DV_TDO`/`DV_TRST`/`DV_EMU0`/`DV_EMU1` | service manual (sheet 10-3, PDF page 76); firmware | confirmed (manual); reach to a pad/connector untraced |
| IC331 S25FL127S, 16 MiB; endurance | service manual parts list; family datasheet | confirmed (manual); endurance a datasheet rating |
| IC331 region map; the updater's checks; no image authentication | E1.50 firmware | confirmed (static) |
| FPGA IC7601 `5CEFA9F23I7N`, A9 member, F23, industrial, speed grade 7 | Intel Cyclone V ordering code | confirmed (datasheet) |
| A9 resources: 113,560 ALMs, 1,220 M10K blocks, 342 DSP blocks | Intel Cyclone V device overview | confirmed (datasheet) |
| FPGA JTAG port on nets `ATMS` (P5)/`ATCK` (V5)/`ATDI` (W5)/`ATDO` (M5); Active-Serial pins `nCSO`/`AS_CK`/`AS_D0–3` wired but unused (passive serial) | IC-9700 Service Manual, sheet 10-11, PDF page 84 | confirmed (manual); no connector drawn |
| Passive-serial configuration, `MSEL` `10000` via CP7903; handshake on the CPLD; `DATA0`/`DCLK` on P2_1/P2_4 | service manual | confirmed (manual) |
| `INIT_DONE` (T18) and `CRC_ERROR` (T17) not connected; FPGA↔CPLD lines RBT_CFG/ST/BT plus HSK1, RTAD, RTBD, RZ_RSV1, RZ_RSV2, CPLD_WAIT | IC-9700 Service Manual, sheet 10-11, PDF page 84; sheet 10-2, PDF page 75 | confirmed (manual); the final-ready bit's source unknown |
| Stock `fpga_configure` sequence; in-system reconfiguration | E1.50 firmware | confirmed (static) |
| Passive serial has no time-out and no minimum clock | Intel Cyclone V device datasheet | confirmed (datasheet) |
| Configuration timings on a radio | one run on a real IC-9700 reloading the E1.50 bitstream | confirmed (radio); representative, not a tolerance |
| Final-ready wait and up to about 30 retries; post-configuration gain and audio set-up | E1.50 firmware, traced, one source | inferred |
| FPGA runtime SPI master on IC331; data lands in M10K buffers | service manual; FPGA fabric | confirmed (manual + structural) |
| FPGA ARM-bus pins; ADC on 15 LVDS pairs; clock-domain ratios | FPGA fabric matched to the schematic; LTC2156-14 datasheet (via [signal-chain.md](signal-chain.md)) | confirmed (structural) |
| IC2851 channel roles, ALC/APC network, meter senses and their ADC inputs, PA thermistors, keying lines | service manual MAIN sheets 10-2 and 10-8 to 10-16 | confirmed (manual); volts nominal (inferred) |
| IC2851 output law, code 0 ≈ 20 mV | Renesas R2A20169SA datasheet | confirmed (datasheet) |
| PA temperatures reported raw; no Celsius conversion in firmware | SUB V2.10 and E1.50 firmware | confirmed (static); the nominal conversion inferred |
| TRAS as CS2 `+0` bit 4 and SENI as CS2 `+4` bit 1 | wiring and keyed polarity | inferred |
| [MIC] pin 5 is the PTT input; front register `0x02` bit 0 is the front unit's PTT-port output | service manual §3 (PDF page 10); the front MCU's and main CPU's firmware, 12 Dec 2026 | confirmed (manual, static); the PTT input's register bit unknown |
| DAC3482 output enable is the OR of `sif_txenable` and the TXENABLE pin; the FPGA's driver for K7 | TI SLAS748; FPGA logic not recovered | confirmed (datasheet); driver unknown |
| PA line-up per band: pre-driver MMG3H21NT1 and driver PD85004 on all three bands; finals AFT05MP075NR1 (PA-A, PA-B) and AFT09MS031NR1 (PA-C); TX/RX by relay RL401 (PA-A) and RL51 (PA-C) but by PIN-diode quad D401–D404 (PA-B); IC1161 NJG1152KA1 is an RF SPDT switch, not an amplifier | IC-9700 Service Manual, MAIN sheets 10-14/10-15/10-16, PDF pages 87–89 | confirmed (manual) |
| PA-C conversion chain: IC271 LMX2581, IC231 ADL5350ACPZ-R7 (output 12TIF), IC301 NJM2881F33 (3.3 V LDO); two BGA616 MMICs, IC191 (RX front-end preamp) and IC421 (IF buffer to 12RIF) | IC-9700 Service Manual, sheet 10-16, PDF page 89; the June-2019 addendum parts list for IC421 and voltage-diagram sheet 10-16a for the two roles | confirmed (manual); IC421 confirmed (manual, addendum); both positions inferred |
| Main-CPU ball map (IC101): memory-bus balls and port bits; the control/serial balls; CKIO/RZ_BCLK on V1 via R108; crystal, USB and analogue ball locations; VIN1A–2B and several crystal pins no-connect | IC-9700 Service Manual, sheet 10-1, PDF page 74 | confirmed (manual); the control-net port bits taken from the firmware, the sheet's raw labels carrying a one-row offset; RZ_D15 ball inferred |
| LAN_RSTL on CPU ball AA1 (via CP103), not the ground ball read earlier; CPLD_SLP ball V3, CAPONS ball AB2 | IC-9700 Service Manual, sheet 10-1 | confirmed (manual) |
| J101 JTAG header pinout; CPU JTAG balls TRST V20, TCK U21, TMS V22, RES Y8, NMI Y9; TDI/TDO not shown | IC-9700 Service Manual, sheet 10-1 | confirmed (manual); TDI/TDO open |
| Devices on the CPU sheet: IC102 SDRAM wired 1:1; IC171 NJU7704F3 and IC201 S-1009N30I supervisors; IC251 RX-8803LC RTC pinout | IC-9700 Service Manual, sheet 10-1 | confirmed (manual) |
| Inter-board flat-cable net lists J9001 (→PA-A), J9101 (→PA-B), J9201 (→PA-C), J9301 (→DISPLAY), J9401 (→SD); J9201 carries the LMX2581 CLK/DAT/LE/CE/ULCKL bus | IC-9700 Service Manual, board-layout sheet 7-1, PDF page 55, checked against sheets 7-3/7-5/7-7/7-10 and the SD-UNIT diagram (PDF page 91); PLL pins on sheet 10-16 | confirmed (manual) |
