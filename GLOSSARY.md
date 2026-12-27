# Glossary

The terms a reader meets in this set, one or two lines each, with a link to the page that
explains the term properly. The definitions are for orientation; where a term carries a fact
(an address, a part, a date), the linked page carries the evidence for it. Terms are grouped by
where they come from, and alphabetical within each group.

One correction applies throughout: on the **IC-9700**, Icom's **sub CPU** is the unit on SCIF3
(most likely the STM32), and the unit on RSPI0 (the TI C5517) is the **DV DSP**. The earliest
emulator notes and some model files in icom-emu have the two names the other way round. These
pages use Icom's names, which the firmware's own "version is different" dialogs settle; see
[common/hardware/peripheral-map.md](common/hardware/peripheral-map.md#a-naming-correction-for-the-ic-9700).

## The Renesas RZ/A1H and its peripherals

- **RZ/A1H** (R7S721000, R7S721001): Renesas's Cortex-A9 SoC with 10 MB of on-chip RAM and no
  internal flash; the main CPU of all four radios, and the IC-7610's display CPU too.
  [common/hardware/rza1h.md](common/hardware/rza1h.md)
- **Boot mode 3**: the RZ/A1H boot mode that starts from serial flash; all four radios are
  strapped to it. [common/hardware/debug-access.md](common/hardware/debug-access.md#boot-mode-straps)
- **CS1, CS2, CS3**: chip selects of the RZ/A1H's external bus, mapped at `0x04000000`,
  `0x08000000` and `0x0c000000`; used for FPGA and CPLD windows, mailboxes (on the IC-7610, a
  dual-port RAM between its two CPUs) and SDRAM.
  [common/firmware/memory-map.md](common/firmware/memory-map.md)
- **DMAC**: the 16-channel DMA controller; it moves audio, SPI and display data without the CPU.
  [common/hardware/peripheral-map.md](common/hardware/peripheral-map.md#audio-ssif-and-dma)
- **GIC**: ARM's Generic Interrupt Controller; interrupt numbers in these pages ("GIC 154") are
  its IDs. [common/firmware/rtos-and-tasks.md](common/firmware/rtos-and-tasks.md#interrupts)
- **MTU2**: Multi-Function Timer Pulse Unit 2; the fast hardware tick on every radio, and the
  IC-705's main dial in phase-counting mode.
  [common/hardware/peripheral-map.md](common/hardware/peripheral-map.md#timers)
- **OpenVG**: the RZ/A1H's vector graphics processor; the IC-7300 draws its UI, glyphs included,
  through it. [common/hardware/display.md](common/hardware/display.md#openvg)
- **OSTM**: the OS timers; OSTM0 is the IC-7300's 1 kHz RTX tick, OSTM1 a free-running counter
  for short waits. [common/firmware/rtos-and-tasks.md](common/firmware/rtos-and-tasks.md#ticks-and-timers)
- **PL310** (CoreLink L2C-310): ARM's L2 cache controller, at `0x3ffff000`; homebrew code and
  emulators must respect its set-up.
  [common/hardware/rza1h.md](common/hardware/rza1h.md#caches-mmu-and-the-l2-controller)
- **RIIC**: the I²C controllers; they carry the settings EEPROMs, the RTC and the IC-705's
  charger. [common/hardware/peripheral-map.md](common/hardware/peripheral-map.md#i²c-riic)
- **RSPI**: the five SPI channels; the DSP, DV DSP, FPGA and WLAN links on various radios.
  [common/hardware/peripheral-map.md](common/hardware/peripheral-map.md)
- **SCIF** (and **SCI**): the serial ports, asynchronous or clock-synchronous; panel MCUs, sub
  CPUs, the IC-7300's DSP, CI-V and GPS hang on them.
  [common/hardware/peripheral-map.md](common/hardware/peripheral-map.md#serial-ports-scif-sci)
- **SDHI**: the SD host interface that drives the card slot.
  [common/firmware/sd-card.md](common/firmware/sd-card.md#how-the-firmware-drives-the-card)
- **SPIBSC**: the SPI multi-I/O bus controller; it maps quad-SPI flash into the address space
  for execute-in-place (SPIBSC0 at `0x18000000`, SPIBSC1 at `0x1c000000`).
  [common/hardware/flash-eeprom.md](common/hardware/flash-eeprom.md)
- **SSIF**: the serial sound interfaces (I²S-style); the audio streams between the CPU, codecs,
  DSP and FPGA. [common/hardware/peripheral-map.md](common/hardware/peripheral-map.md#audio-ssif-and-dma)
- **VDC5**: the RZ/A1H's display controller, sending parallel RGB to the panel; used on the
  IC-7300, IC-9700 and IC-705, and by the IC-7610's display CPU.
  [common/hardware/display.md](common/hardware/display.md)
- **XIP** (execute in place): running code straight from flash through SPIBSC; the bootstrap does,
  the main image does not (it is copied to RAM). [common/firmware/boot-chain.md](common/firmware/boot-chain.md)

## Icom terms

- **A/B slots**: the two copies of the main firmware in the boot flash; the updater writes the
  one not running, so an interrupted update leaves the old one bootable.
  [common/firmware/boot-chain.md](common/firmware/boot-chain.md#the-slots)
- **Adjust mode**: the factory alignment mode ("SX-3765 Adjust" on the IC-7300), reached by key
  combinations or service CI-V commands; it writes calibration to EEPROM.
  [ic7300/eeprom.md](ic7300/eeprom.md#service-and-adjust-modes),
  [common/civ/undocumented.md](common/civ/undocumented.md)
- **All Reset, Partial Reset**: Icom's menu resets. All Reset returns every setting and memory
  to defaults; Partial Reset keeps memories, MY CALL and a few trims. Each radio also has a
  forced reset by key combination at power-on. None is known to touch calibration.
  [common/firmware/settings-eeprom.md](common/firmware/settings-eeprom.md#resets-that-erase-settings)
- **Autokey**: the reversible byte-scrambling layer over each generation-2 domain, with a
  per-radio key byte; it exists only in the file, not in flash.
  [common/firmware/container-format.md](common/firmware/container-format.md#generation-2-ic-9700-ic-705-ic-7610)
- **Bootstrap**: the single-copy 64 KiB block at the start of the boot flash that reads the slot
  marker, decompresses a slot into RAM and jumps to it. Damage to it leaves the radio dark.
  [common/firmware/boot-chain.md](common/firmware/boot-chain.md)
- **CI-V**: Icom's remote-control protocol: `FE FE` framed binary commands with BCD data, over
  the [REMOTE] jack, USB, LAN, Bluetooth or WLAN. [common/civ/overview.md](common/civ/overview.md)
- **Chunk** (IC-7300): the fixed-size data regions beside the main image in a generation-1
  container (two fonts and the logo masks).
  [common/firmware/container-format.md](common/firmware/container-format.md#generation-1-the-ic-7300)
- **Container, `.dat`**: the firmware update file Icom publishes (usually inside a `.zip`); it
  carries every processor's image and its own MD5s. Two generations exist.
  [common/firmware/container-format.md](common/firmware/container-format.md)
- **D-STAR, DV, DD**: the JARL digital amateur standard on the IC-9700 and IC-705. DV is digital
  voice (AMBE vocoder over GMSK); DD is 128 kbit/s data on 1200 MHz (IC-9700 only).
  [ic9700/signal-chain.md](ic9700/signal-chain.md#d-star-dv-and-dd)
- **Display CPU** (IC-7610, Icom's "SUB CPU"): the second RZ/A1H, IC6001, which draws the whole
  screen from its own image (container domain 2) and sends it to the LCD and DVI; the main CPU
  feeds it through a dual-port RAM on CS2. [common/hardware/display.md](common/hardware/display.md)
- **Domain**: one independently scrambled, compressed and MD5-sealed section of a generation-2
  container (main flash image, other processors' images, and so on).
  [common/firmware/container-format.md](common/firmware/container-format.md#generation-2-ic-9700-ic-705-ic-7610)
- **DSP Program, DSP Data**: Icom's names for the IF DSP's code and its data (on the IC-7300,
  the voice announcer's ADPCM clips), each with its own version.
  [common/links/multi-cpu-images.md](common/links/multi-cpu-images.md)
- **DV DSP**: the TI TMS320C5517 that runs D-STAR's vocoder and GMSK modem on the IC-9700 (on
  RSPI0) and IC-705. [common/links/dsp-protocol.md](common/links/dsp-protocol.md#the-dv-dsp-link-ic-9700-and-ic-705)
- **E and J builds**: export and Japanese firmware of one version (IC-9700, IC-705), separate
  builds of the same code. [common/firmware/version-history.md](common/firmware/version-history.md)
- **Front CPU**: Icom's name in version dialogs for the front-panel MCU (an RL78 or RX part).
  [common/links/front-panel.md](common/links/front-panel.md)
- **IF DSP**: the processor that demodulates and filters: a TI C6745 on the IC-7300, an ADSP-21478
  SHARC on the IC-705, the FPGA itself on the IC-9700 and IC-7610.
  [common/links/dsp-protocol.md](common/links/dsp-protocol.md)
- **Internal version**: the main image's own version tag (`SX3765 V4.96-000`), a different
  numbering from the public release number (1.42).
  [common/firmware/container-format.md](common/firmware/container-format.md#at-a-glance)
- **LZSS**: the Okumura LZSS compression used in every container, for the main image and most
  other images. [common/firmware/container-format.md](common/firmware/container-format.md)
- **Main CPU**: the RZ/A1H running the radio's firmware: menus, CI-V, display, updater.
  [common/hardware/rza1h.md](common/hardware/rza1h.md)
- **Main/Sub**: the two receivers of the IC-9700 (bands) and IC-7610 (identical receivers); on
  the IC-7610 a CI-V `29` prefix directs the next command to one of them.
  [common/civ/command-reference.md](common/civ/command-reference.md)
- **MD5** (of a container): the only integrity check, unkeyed, with the expected value in the same
  file, so anyone who builds a file can re-seal it.
  [common/firmware/update-mechanism.md](common/firmware/update-mechanism.md#integrity-what-is-checked-and-what-is-not)
- **[REMOTE]**: the 3.5 mm CI-V jack (IC-7300, IC-9700, IC-7610; the IC-705 has none).
  [common/civ/overview.md](common/civ/overview.md#transports)
- **RS-BA1**: Icom's remote-control software, which reaches the IC-9700 and IC-7610 (and the
  IC-705 over WLAN) on the LAN; also the name used for the UDP protocol the radios speak to it
  (ports 50001–50003, scrambled log-in, CI-V and audio streams).
  [common/civ/rs-ba1.md](common/civ/rs-ba1.md)
- **Settings descriptor** (IC-7610): one of the 434 40-byte records at `0x2011e248` in Main 1.45
  that describe each setting: its RAM address, length and kind, default, limits, callback and
  label. [ic7610/firmware-implementation.md](ic7610/firmware-implementation.md#8-settings-eeprom-sd-and-update)
- **Settings signature**: the 16-byte `SX<model> V<x.yy>-<rrr>` string in EEPROM naming the
  settings layout; compared at boot, it decides load, convert or All Reset.
  [common/firmware/settings-eeprom.md](common/firmware/settings-eeprom.md#how-the-firmware-decides-what-the-eeprom-holds)
- **Settings converter**: code in newer firmware that rewrites an older layout instead of
  resetting; present on all four radios from releases of 2021.
  [common/firmware/settings-eeprom.md](common/firmware/settings-eeprom.md)
- **SFNT face** (IC-7610): a font face in the SFNT container that TrueType and OpenType fonts use;
  the update file carries two fallback faces for the display CPU.
  [ic7610/backup-and-recovery.md](ic7610/backup-and-recovery.md#what-there-is-to-lose)
- **Slot marker**: the 16 bytes in boot flash that tell the bootstrap which slot to start; the
  updater flips it after writing the new slot. [common/firmware/boot-chain.md](common/firmware/boot-chain.md)
- **Sub CPU**: on the IC-9700 and IC-705, the STM32 on SCIF3 that handles housekeeping (and on
  the IC-705 the keys); see the correction at the top of this page.
  [common/links/multi-cpu-images.md](common/links/multi-cpu-images.md)
- **SX numbers**: Icom's internal project codes (SX-3765 IC-7300, SX-3913 IC-9700, SX-4075
  IC-705, SX-3864 IC-7610), found in version tags, trailers, signatures and passwords.
  [common/firmware/container-format.md](common/firmware/container-format.md#at-a-glance)
- **Transceive**: the radio's unsolicited broadcast of its changes (frequency, mode) to CI-V
  address `00`, so software follows the front panel. [common/civ/overview.md](common/civ/overview.md#transceive)
- **Unit versions**: the per-processor versions Icom quote for a release (Main, DSP, FPGA, sub
  CPU, front CPU), checked at boot against what the main image expects.
  [common/links/multi-cpu-images.md](common/links/multi-cpu-images.md)

## FPGA, DSP and radio terms

- **ADPCM**: the compressed audio format of the IC-7300's voice-announcer clips (DSP Data).
  [common/links/multi-cpu-images.md](common/links/multi-cpu-images.md)
- **AFONS, HTRAS, SPS, USQLS** (IC-7300): with `UMODS` and `ASQLS`, the six used outputs of the
  main unit's IC141 595 latch, loaded by `MSTB2`: audio routing, squelch, modulation switching and
  one transmit-related line (`HTRAS`). They are net names, so the byte is built bit by bit. On the
  IC-7300, `NASBS` and `AMS` sit on the RF unit's IC1303 and are also analogue limiter controls.
  [ic7300/hardware-reference.md](ic7300/hardware-reference.md#control-latches-and-dac)
- **APC** (automatic power control): the transmitter's power loop. On the IC-705 the RF POWER
  setting reaches the PA as the APC channel of the first serial DAC (channel 1 in the frame;
  Open705 numbers it "DAC 1 channel 0"). [ic705/signal-chain.md](ic705/signal-chain.md#transmit)
- **AMBE**: DVSI's proprietary D-STAR vocoder, run on the DV DSP (an "AMBE library" unit on the
  IC-9700). [common/links/dsp-protocol.md](common/links/dsp-protocol.md)
- **AMS, ASQLS, NASBS, UMODS** (IC-9700): bits 6, 5, 7 and 8 of the port-10 select-1 word: AMS
  switches the AM branches of the transmit ALC network, ASQLS is the ACC squelch output, NASBS
  switches the branches for every class but SSB and AM, and UMODS switches USB modulation into the
  codec. [ic9700/firmware-implementation.md](ic9700/firmware-implementation.md#key-up-and-unkey)
- **Band profile** (IC-7300): one of 35 24-byte records that classify a frequency into its band
  filter, PA filter and receive mask; several calibration bytes are indexed by the profile's band
  group. [ic7300/firmware-implementation.md](ic7300/firmware-implementation.md#3-receive-chain-control)
- **BQ25703A, GSU-141A, HRM1016, RX8130CE, UC6528** (IC-705): the charger (PA-A), the GNSS module
  (DISPLAY IC181), the Bluetooth module (Hosiden, on SCIF4), the RTC (IC751) and the touch
  controller (DISPLAY IC41). Open705 calls the charger a BQ25713 and the RTC an RX-8803; the parts
  list stands. [ic705/hardware.md](ic705/hardware.md#main-chips)
- **BU2092** (IC-7300): Rohm's BU2092FV, a 12-bit serial-in, open-drain driver; four of them, on
  SCIF7, pulse the tuner's 24 latching relays. [ic7300/hardware.md](ic7300/hardware.md#the-internal-tuner)
- **CC3120, SimpleLink, NWP** (IC-705): TI's CC3120MOD WLAN network processor (IC1101), which runs
  the Wi-Fi and IP stacks itself; SimpleLink is TI's host driver and SPI protocol that the main
  CPU uses to drive it over RSPI1; NWP is the module's network-processor firmware, whose version
  the main image checks. [ic705/hardware.md](ic705/hardware.md#the-wlan-module-and-ti-simplelink)
- **Bitstream**: an FPGA's configuration image, loaded at every power-up because the FPGA keeps
  nothing when off. [common/links/fpga-link.md](common/links/fpga-link.md)
- **Class-0 reply** (IC-7300): one of the DSP's reply slots on the SCIF5 link; class 0 carries
  status bits (speech busy, VOX), class 1 the S-meter.
  [common/links/dsp-protocol.md](common/links/dsp-protocol.md)
- **Commit** (IC-9700): the low nibble at CS1 `+0x73c` that the main CPU raises after a batch of
  mailbox-X words; the system Nios II then scans its 206 parameter words and echoes the nibble at
  `+0x7e8`. The echo means the Nios has read the batch, not that the hardware has settled.
  [ic9700/firmware.md](ic9700/firmware.md)
- **COMM FPGA, RF-FPGA** (IC-7610): the radio's two FPGAs. The COMM FPGA is IC5001, a MachXO2-1200
  that carries both CPUs' bus nets and most likely holds the CS2 dual-port RAM (inferred). The
  RF-FPGA is the Arria V IC8901, configured from serial flash IC9651, and does the receivers' and
  transmitter's signal processing.
  [ic7610/hardware-reference.md](ic7610/hardware-reference.md#comm-fpga-ic5001-and-rf-fpga-configuration)
- **CPLD**: a small non-volatile programmable logic part; the IC-9700's Lattice LCMXO256C
  configures its FPGA. [common/links/fpga-link.md](common/links/fpga-link.md#ic-9700-configured-by-the-main-cpu-through-a-cpld)
- **Cyclone IV, V and 10; Arria V; MachXO2**: the FPGA families in the four radios (Intel's,
  and Lattice's for the MachXO2). [common/links/fpga-link.md](common/links/fpga-link.md#the-parts)
- **DCREF** (IC-9700): the 196.608 MHz distribution reference made by doubling the 49.152 MHz
  reference oscillator; it feeds the RF clock chain and is the LMX2581's reference.
  [ic9700/hardware-reference.md](ic9700/hardware-reference.md#the-reference-oscillator-and-clock-tree)
- **Direct sampling**: digitising the antenna signal straight after filtering, without analogue
  mixing; all four radios do it on their main bands.
  [ic7300/signal-chain.md](ic7300/signal-chain.md)
- **Digi-Sel** (IC-7610): the tracking preselector at the front of each receiver, one DIGISEL
  unit per receiver, each with its own EEPROM holding its LC settings.
  [ic7610/signal-chain.md](ic7610/signal-chain.md)
- **Dirty bit**: a flag the firmware sets when a desired control image (a latch, a DAC channel, a
  scope register) differs from what was last sent, so that only changed destinations are
  re-sent. [ic7300/firmware-implementation.md](ic7300/firmware-implementation.md#3-receive-chain-control)
- **DPD**: digital predistortion of the transmitter, added to the IC-7610 at 1.41.
  [ic7610/signal-chain.md](ic7610/signal-chain.md)
- **DR_DVTX, DX_DVRX** (with DX_DVTX, DR_DVRX; IC-9700): the I²S nets between the FPGA and the DV
  DSP; `DX_` nets come out of the FPGA and `DR_` nets go into it. `DR_DVTX` carries the DSP's 16-bit
  instantaneous-frequency samples, the D-STAR transmit drive; what the receive nets carry is not
  yet known. [ic9700/signal-chain.md](ic9700/signal-chain.md#audio-between-the-fpga-and-the-cpu)
- **DRESD** (IC-7300): P2_6, the C6745 DSP's reset; it also write-protects the DSP's flash IC902,
  so the flash is protected while the DSP is held in reset.
  [ic7300/hardware-reference.md](ic7300/hardware-reference.md#c6745-if-dsp-ic901-and-its-flash-ic902)
- **DRESH** (IC-7300): P2_7, the shared output enable of every 595 control latch: high disables
  the outputs, low enables the values already held. It never clears them (`SCLR` is tied high),
  and it is not the DSP's reset. [ic7300/hardware.md](ic7300/hardware.md)
- **DSP_PD, DSP_DEMP** (IC-9700): CPLD lines to the DV DSP. DSP_PD (CS2 `+0` bit 3) lets the DSP
  sleep while high; DSP_DEMP (CS2 `+0xa` bit 0) is the DSP's signal that paces slow data in
  transmit. [ic9700/firmware-implementation.md](ic9700/firmware-implementation.md#startup-and-the-audio-gate)
- **DSTB, MSTB1, MSTB2, PSTB** (IC-7300): the strobes on the `MDAT`/`MCK` control bus: `MSTB1`
  latches the RF unit's three chained 595s (24 bits), `MSTB2` the main unit's IC141, `PSTB` the
  PA's IC751, and `DSTB` loads the IC121 DAC. [ic7300/hardware.md](ic7300/hardware.md#the-latches)
- **DX_REC, DX_FMT, DR_AF** (IC-7300): lanes on the C6745's McASP audio port: `DX_REC` feeds the
  recorder, `DX_FMT` the RTTY scope and CTCSS detector, and `DR_AF` carries the main CPU's own
  transmit audio into the DSP. [ic7300/firmware-audit.md](ic7300/firmware-audit.md)
- **FRES** (IC-7300): the main CPU's P1_0, which holds the front-panel RL78 in reset until the
  firmware releases it at boot. [ic7300/front-panel.md](ic7300/front-panel.md#hardware)
- **FTRAS** (IC-7300): an RL78 pin (P77) fed back from the microphone PTT conditioner Q491–Q493;
  its meaning is unknown. [ic7300/hardware-reference.md](ic7300/hardware-reference.md#front-rl78-pins-all-64-documented)
- **GMSK**: the modulation D-STAR uses, generated and demodulated by the DV DSP.
  [common/links/dsp-protocol.md](common/links/dsp-protocol.md)
- **HSENI** (IC-7300): P2_15, the [SEND] jack input, from the `HSENT` net on the RF board. P6_8,
  once read as SEND, is USB VBUS sense. [ic7300/hardware.md](ic7300/hardware.md)
- **I/Q**: complex baseband samples; the IC-7610 can send them over USB 3 for SDR software.
  [ic7610/signal-chain.md](ic7610/signal-chain.md)
- **IP+** (IP Plus): Icom's receive function switched by CI-V `16 65` (and `1A 07`); in the
  IC-7300's 1.42 it is bit 3 of `0x203902f9`. [ic7300/civ.md](ic7300/civ.md)
- **IREFV** (IC-7300): IC121's Ao4, the threshold for the tuner's impedance comparator `IMPI`,
  written during a tune. [ic7300/hardware.md](ic7300/hardware.md#ic121-the-control-voltage-dac)
- **K[...]** (IC-9700): a byte of the 206-byte alignment record (EEPROM `0x3fd00`, used from a
  working copy in RAM) at the offset given, as in `K[0x3f]`, the thermal power-reduction factor.
  [ic9700/firmware-implementation.md](ic9700/firmware-implementation.md#rf-power), [ic9700/eeprom.md](ic9700/eeprom.md)
- **Kind 0, kind 1** (IC-7300 `1A 05`): the two kinds of entry in the `1A 05` item table: kind 0
  items are stored settings handled by one routine, kind 1 items have code of their own; any other
  kind is answered NG. [ic7300/civ-commands.md](ic7300/civ-commands.md)
- **M10K**: the Cyclone V's embedded block RAM, initialised from the bitstream; on the IC-9700 it
  holds the two soft CPUs' code and the CS1 mailboxes.
  [common/links/fpga-link.md](common/links/fpga-link.md)
- **Mailbox X, mailbox R2** (IC-9700): the two dual-port RAMs in the FPGA's CS1 window. X, at
  `+0x400`–`+0x7FF` (512×16), holds the system Nios II's parameter and status words; R2, at
  `+0x800`–`+0xFFF` (1024×16), is the DSP Nios II's scope interface. Neither is a FIFO.
  [ic9700/firmware.md](ic9700/firmware.md#the-cs1-window-structure-and-the-fpga-bulk-dma-path)
- **McASP**: TI's multichannel audio serial port on the C6745. On the IC-7300 McASP0 carries the
  FPGA's 36 kHz IF and the audio lanes, McASP1 the command words from the main CPU's SCIF5.
  [ic7300/signal-chain.md](ic7300/signal-chain.md#rates-and-formats-at-each-boundary)
- **MSEL, passive serial**: an Intel FPGA's configuration-mode pins, and the mode in which a host
  clocks the bitstream in; the IC-705 uses passive serial, and the IC-7610 does by its MSEL
  strapping (inferred).
  [common/links/fpga-link.md](common/links/fpga-link.md)
- **Nios II**: Intel's soft CPU core, built in FPGA fabric. The IC-9700's FPGA carries two, a
  system core and a DSP core, both disassembled. [ic9700/firmware.md](ic9700/firmware.md)
- **PDV, PWRS, PWRK** (IC-9700): main-CPU pins of the power path. PWRK (P1_5) is the POWER key,
  active low and read by firmware; PWRS (P2_2) gates the switched supplies; PDV (P4_11) is the
  supply-detect input, which blocks a wake while low and starts the loss-of-supply save.
  [ic9700/hardware-reference.md](ic9700/hardware-reference.md#power-rails-the-power-key-and-standby-hardware)
- **POCV, DRIV, ICCV, FANV** (IC-9700): outputs Ao7–Ao10 of the IC2851 slow DAC: the forward-power
  set-point for the ALC, the drive to the transmit PIN attenuators, the current-limit reference for
  the ID APC, and the fan drive.
  [ic9700/hardware-reference.md](ic9700/hardware-reference.md#transmit-hardware-pa-bias-drive-apc-protection-and-meters)
- **R2A20169SA** (IC-7300): Renesas's twelve-output 8-bit serial DAC, IC121, loaded by `DSTB`
  with a 12-bit frame; it sets the PA bias, `POCV`, `ICCV`, `FANV`, `IREFV`, `REFV` and `DRIV`.
  [ic7300/hardware.md](ic7300/hardware.md#ic121-the-control-voltage-dac)
- **REFV** (IC-705): the TCXO trim, a PWM output on P8_14 whose low-passed level tunes the
  reference oscillator X411; REF Adjust sets it. Where its setting is stored is not known.
  [ic705/hardware-reference.md](ic705/hardware-reference.md#clocks)
- **RTD** (IC-7300): P8_7, the DSP's demodulated RTTY mark/space on a GPIO wire, sampled at 1 kHz
  by MTU2 channel 1 for the firmware's own decoder. [ic7300/signal-chain.md](ic7300/signal-chain.md)
- **SCTXS** (IC-9700): the sub CPU's PB2, a transmit-permit input from the CPLD; the sub CPU's
  transmit gate needs it. [ic9700/firmware-implementation.md](ic9700/firmware-implementation.md#timers-recovery-and-failure-behaviour)
- **Select-1, select-2, select-4** (IC-9700): words on the port-10 serial bus. Select-1 carries RF
  routing, front-end, speaker and mode-class bits (bits 9–15 follow the band); select-2 the
  preamp, external-preamp and ATT bits; select-4 writes one channel of the IC2851 slow DAC.
  [ic9700/hardware.md](ic9700/hardware.md#the-port-10-serial-bus),
  [ic9700/signal-chain.md](ic9700/signal-chain.md#transmit)
- **Serial-latch bus; RFSTB, PASTB, DMSTB, DPSTB** (IC-705): the bit-banged bus (`MDAT` P6_0,
  `MCK` P6_1) that DMA channel 10 drives to set band, filter, preamplifier, attenuator and T/R
  latches, with one strobe per destination: the RF latches, the PA-A latches, and the two serial
  DACs. [ic705/hardware-reference.md](ic705/hardware-reference.md#the-serial-latch-control-bus)
  On the IC-7610 the SUB CPU (display CPU) drives the equivalent bus, `MDAT`/`MCK` with one
  strobe per latch group (`MSTB`, `PSTB`, `RSTB1`–`RSTB5`), and the tuner has a separate one.
  [ic7610/hardware-reference.md](ic7610/hardware-reference.md#the-control-latches-and-who-drives-them)
- **Range write** (IC-7610): the main CPU's write of `n` bytes at an offset into one receiver's
  side of the FPGA over RSPI3 (`0x200a8944` in 1.45), the receiver chosen by a GPIO select.
  [ic7610/firmware-implementation.md](ic7610/firmware-implementation.md#rspi3-range-writes)
- **SHARC**: Analog Devices' floating-point DSP family; the IC-705's IF DSP is an ADSP-21478.
  [common/links/dsp-protocol.md](common/links/dsp-protocol.md#the-ic-705-the-same-protocol-on-rspi3)
- **TCON** (IC-7300): P0_4, the [TUNER] jack's `START` line inverted; it idles high, and low means
  an external tuner (an AH-4) is connected, which disables the internal one.
  [ic7300/hardware.md](ic7300/hardware.md#the-tuner-jack-and-tcon)
- **TOT** (time-out timer): the transmit time limit, 3 to 30 minutes or off. On the IC-7300 its
  expiry clears only the panel/CI-V request, so it is not a SEND, CW or VOX timeout.
  [ic7300/firmware-implementation.md](ic7300/firmware-implementation.md#4-transmit-sequence-gates-and-protection)
- **TRAS, SENI** (IC-9700): TRAS is the CPLD output that pulls ACC SEND low to key an external
  device (low is keyed); SENI is the same line read back through Q2931. In the firmware they
  appear as CS2 `+0` bit 4 and CS2 `+4` bit 1 (inferred from the wiring).
  [ic9700/firmware-implementation.md](ic9700/firmware-implementation.md#tx-delay-and-send-for-external-sequencers)
- **UCLKS, UDBSY, CBSY** (IC-7300): `UCLKS` (P6_11) closes analogue switch IC691, joining the
  USB CP2102 to the [REMOTE] bus (CI-V USB Port "Link"); `UDBSY` (P7_12) and `CBSY` (P7_11) are
  the busy inputs that USB and [REMOTE] replies wait on. [ic7300/civ.md](ic7300/civ.md)
- **USSENI, USKI** (IC-7300): P6_4 and P6_5, inputs from the CP2102's RTS and DTR, active high:
  USB SEND and USB keying. [ic7300/civ.md](ic7300/civ.md)
- **YGR** (IC-7300): Icom's label for the transmit amplifier IC1031 (a BGA2866), between the PIN
  ALC attenuators and the PA. [ic7300/hardware-reference.md](ic7300/hardware-reference.md#transmit-driver-pa-and-pa-filters)

## Project terms

- **Advance NN** (IC-7610): a numbered entry in the icom-emu IC-7610 working notes
  (`notes/ic7610-emulation.md` on the `feature/7610-fw` branch); the IC-7610 pages cite findings
  by it, and a later Advance may supersede an earlier one. [ic7610/README.md](ic7610/README.md)
- **BI1BIF**: author of the IC-705-Firmware notes (board map, J1.40 traces) and of a community
  patch to the IC-705's 1.40 firmware. [ic705/bi1bif-firmware.md](ic705/bi1bif-firmware.md)
- **Claims, claim tests**: specific statements from outside sources (Hamlib, wfview, SQ6EMM's
  notes) sent to the Emulator sessions to confirm or refute; results are in each radio's
  `open-questions.md`. [ic9700/open-questions.md](ic9700/open-questions.md)
- **confirmed, inferred, unknown**: the evidence marks used on every page.
  [README.md](README.md#the-evidence-marks)
- **Emulator sessions**: the four Claude sessions (7300, 9700, 705, 7610 Emulator) that built the
  icom-emu machines and sent this project their handovers. [README.md](README.md#credits-and-licences)
- **Firmware study of Main 1.45** (IC-7610): the static study of the 1.45 main image (internal
  `SX3864 V4.91-000`) with its display image and RF image, behind
  [ic7610/firmware-implementation.md](ic7610/firmware-implementation.md) and the corrections of
  8 Dec 2026.
- **fpctl**: the front-panel control socket inside each icom-emu machine; it takes key, knob,
  touch and PTT commands by name, the same verbs on every radio.
  [common/tools/web-panels.md](common/tools/web-panels.md#fpctl-the-shared-control-socket)
- **fwmod** (IC-7300): icom-emu's recipe engine for building patched IC-7300 images, one data
  format and one set of checks in place of a script per change; emulator only.
  [common/modding/patch-pipeline.md](common/modding/patch-pipeline.md#fwmod-recipes-instead-of-one-off-scripts-ic-7300)
- **Ghidra**: the NSA's open-source disassembler and decompiler, used for the static reading.
  [common/tools/re-workflow.md](common/tools/re-workflow.md#ghidra)
- **GM4BRI logo patch**: the worked example of a modified IC-7300 image, replacing the start-up
  logo. [common/modding/patch-pipeline.md](common/modding/patch-pipeline.md)
- **HB-7300**: VK3TR's public IC-7300 notes (container, boot chain, updater, flash driver, CI-V
  table, recovery); its claims are numbered H1 onwards on the IC-7300 pages. [SOURCES.md](SOURCES.md)
- **Homebrew SDK, loader firmware**: jeskko's way to run C apps on the IC-7300 from the SD card.
  [common/modding/homebrew-sdk.md](common/modding/homebrew-sdk.md)
- **ICAP**: SQ6EMM's app platform for patched IC-9700 and IC-705 firmware (FT8, WSPR, APRS and
  others; also SYSINFO, which lists the RTX tasks). [common/modding/sq6emm.md](common/modding/sq6emm.md#icap-apps)
- **icom-emu**: the QEMU-based emulator repository, with shared RZ/A1H models (`hw/rza1/`) and one
  machine per radio. [common/tools/emulators.md](common/tools/emulators.md)
- **Independent static analysis**: a separate study of the IC-7610 firmware, working from
  the firmware alone, made on 24 Nov 2026 to check the emulator readings; its findings are marked
  **confirmed (static)** or **inferred**, never from the emulator.
  [ic7610/open-questions.md](ic7610/open-questions.md)
- **Mistral**: a free decoder for Intel Cyclone V bitstreams; it decoded the IC-9700's FPGA
  images. [common/links/fpga-link.md](common/links/fpga-link.md)
- **Nightly**: the job that rebuilds icom-emu `main` on a faster host and runs every boot regression,
  the recovery rehearsal and the audio checks.
- **Open705**: va3bpf's replacement firmware for the IC-705 (MIT), run by its author on a real
  radio; the source of the only radio measurements in the IC-705 pages, each marked as its.
  [ic705/hardware-reference.md](ic705/hardware-reference.md)
- **batch runner**: a wrapper script that runs a commit's emulator tests on the project's Dell batch runner
  and returns the result.
- **Regression boot** (`regress_boot.sh`): boots each release in an emulator and checks the
  screen against a reference. [common/tools/emulators.md](common/tools/emulators.md)
- **Web panel**: the browser front end to an emulated radio, built on fpctl and QEMU's screen
  dump. [common/tools/web-panels.md](common/tools/web-panels.md#the-web-panels)
- **zarthur**: author of the public `ic-7300_firmware` repository (on-device FT8 research,
  container and updater routines run in Unicorn, an owner's display-only modified install).
  [SOURCES.md](SOURCES.md)
