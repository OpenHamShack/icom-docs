# IC-7300: open questions

Everything known to be unknown about the IC-7300, in one place, with what would settle each. The
first section lists claims found by web research on 22 November 2026 and sent to the 7300
Emulator session for testing, with the results it has returned. They are listed by the research
file's numbers so that results can be matched to them. The rest are grouped by subject. "Owner"
says who is best placed to settle each: the emulator session, someone with a real radio, someone
with the service manual, or static analysis.

The *IC-7300 Service Manual* (S-15218XZ-C1, March 2016) has been held since 23 November 2026
(a third-party copy; Icom offers no download; see [../SOURCES.md](../SOURCES.md)). It settled the
claims below that needed it and most of the hardware questions; what it could not settle is
marked so. The biggest remaining gap is a real radio: the RF ADC's markings, the metered J491, and
everything in "Real hardware, not yet done".

**Addresses.** Firmware code addresses on this page are release 1.42 unless the sentence or row
says E1.43. E1.43's code sits `+0x1c`, `+0x24` or `+0x20` higher, depending on the region (see
[firmware.md](firmware.md#memory-map-deltas-from-the-family-skeleton)); RAM, EEPROM and peripheral addresses are the same in both.

## Claims tested (research of 22 Nov 2026)

Status words: **confirmed**, **refuted** and **partly** are the session's results, from static
analysis of 1.42 and the emulator, never a real radio; **untestable** means the firmware and the
emulator cannot decide it, and the last column says what would. Results are from the IC-7300
session test results, 22 Nov 2026, claim n, and, for the claims the service manual settled, from
*IC-7300 Service Manual* (S-15218XZ-C1), cited by PDF page. Confirmed facts are carried on the pages
named.

| # | Claim | Status | Result, or what would settle it | Owner |
|---|---|---|---|---|
| 1 | Adjust mode: a shorted plug in [REMOTE] plus MENU + FUNCTION held at power-on; leave by removing the plug and power-cycling (from an unofficial service-manual extract) | **confirmed** | The service manual gives exactly this ("shunt plug" in [REMOTE], hold [MENU] and [FUNCTION], power on; to quit, remove the plug and power-cycle; PDF pages 16–17). The key check (`0x2002ae18`) runs on a POWER-key power-on and also needs P6_10 (`CRXD/CBSY`, the CI-V receive pin) low. It sets the same power-on mode byte (`0x203902de` = 1) that `1A E0` reaches through a restart, so both give a pixel-identical ADJUST MODE screen in the emulator; without the plug the start is normal. Nothing persists. See [eeprom.md](eeprom.md) | settled |
| 2 | Adjustment item names (RX total gain, HF S9 and S9+60 levels, idling-current and power steps, ALC/drive/SWR per band, "REF OSC" 50.100000 MHz ±1.2 Hz) | **confirmed** (was partly) | The manual's procedure (PDF pages 17–21) uses these names: Total Gain PRE OFF/PRE1 ref and set; HF S9 Level, HF S9+60 Level; VDL IDL Set, FINAL ID SET, FINAL1/FINAL2 IDV, DRIVER ID SET, DRIVER IDV; TX POWER SET, TX Total Gain, POWER 1 %/10 %/TUNE/50 %/100 % and AM Ratio per band, POWER 50M/70M SET; ALC, DRIVE, SWR2 per band, ID-APC; Tune IREFV HF 50M and HF 70M; REF OSC at 50.100000 MHz ±1.2 Hz. All are in 1.42's table, with small spelling differences. "FIL2" is only in the manual's screen pictures (the normal screen's filter label). 1.42 has more items than the procedure uses: POWER DOWN, ID REF, ID APC REF, VD APC, DSP TX TotalGain and four checks. Every stored item maps into the `0x3ec0` block ([eeprom.md](eeprom.md)); `+0xaf`–`+0xb3` is **spare** — read only by the whole-block copy, the tuner IREFV bytes ending at `+0xae` (**inferred**, read + emulator) | settled |
| 3 | Display-unit parts: LCD RFE430H-AZH-DNS-000, IC101 TPS61161, IC152 UC6528, IC501 "SX-3765C-1", an "EX-2500 SENSOR" | **confirmed**, with one correction | All five are in the parts list (PDF page 36), but the LCD (DS1) and EP1 are on the FRONT unit, not the display unit. EP1 "EX-2500 SENSOR" is the **main-dial encoder**: the front unit's exploded view draws it behind the main dial (PDF page 45), as the firmware suggested (no ambient-light field in the panel report). IC501 is "SX-3765C-1" in the parts list and "SX-3765C" on the schematic (PDF page 62). The LCD's timing has still not been compared with a datasheet (none held) | settled; LCD timing open |
| 4 | J491 pulls: R491 4 × 10 kΩ array, R492 100 kΩ, R493 10 kΩ; R311 10 kΩ | **confirmed** | Parts list, read on the rendered page (PDF page 23): R491 EXB28V103JX (4 × 10 kΩ), **R492 100 kΩ**, R493 10 kΩ, R311 10 kΩ. MAIN-2 (PDF page 64): pin 1 H3R3V; 2 `RESET` (pulled up by IC371's R371, 10 kΩ, not at the socket); 3 TDO, 6 TMS, 7 TDI up 10 kΩ (R491); 4 down 10 kΩ (R491); 5 TCK down 10 kΩ (R493); 8 TRST down 100 kΩ (R492); 9 not connected; 10 ground. BSCANP down through R311. Pin 1 is the end marked with a triangle on the top-view layout, towards IC351 (PDF page 53). jeskko's 10 kΩ on pin 8 (taken from the IC-9700 reading) was wrong. Metering a radio's socket remains the check before connecting a probe | settled (manual); not metered |
| 5 | Boot-strap resistors: R302–R304, R311–R313, R315 10 kΩ; R305, R308–R310 47 kΩ | **confirmed** | Values from the parts list (PDF page 23), wiring from MAIN-2 (PDF page 64): P0_0 (MD_BOOT0) up through R313; P0_1 (MD_BOOT1) down through R312; P7_0 (MD_BOOT2) up through R304; P0_2 (MD_CLK) up through R302; P0_3 (MD_CLKS) up through R303; NMI up through R315; BSCANP down through R311; R305, R308, R309 and R310 (47 kΩ) pull the unused P7_10, P7_13, P7_14 and P7_15 down. MD_BOOT2/1/0 = 1/0/1 is boot mode 3 (Renesas R01UH0403EJ0700, Table 3.1, p. 3-1); MD_CLK = 1 selects the USB_X1 crystal and MD_CLKS = 1 turns the spread-spectrum clock on (Tables 6.4 and 6.5, p. 6-6) | settled |
| 6 | RF ADC is an LTC2208-14 with an LTC6401-20 driver, at 124.032 MS/s | **untestable** (the manual does not say) | The parts list gives IC1261 and IC1301 as "RF ADC" with no part or order number (PDF page 22), and MAIN-5 draws "RX-ADC" as an unlabelled box (PDF page 67). IC1315, an LVDS driver (SN65LVDS1DBVR), is listed and placed on the board but drawn on **no** sheet — only IC1212, its twin, is drawn (parts list and layout, PDF pages 22, 53; corrected 27 Dec 2026, reverting an 8 Dec note that had read IC1212 as IC1315; [hardware-reference.md](hardware-reference.md#ic-census)). 124.032 MHz is confirmed as `DACLK`, which the FPGA sends through the crystal filter FI1221 and IC1221 to the **TX DAC** (PDF pages 22, 60, 67); the ADC's clock is not drawn. The firmware holds no form of 124.032 or 41.344 MHz. Read the markings of IC1261/IC1301; probe the ADC's clock pin | radio |
| 7 | A failed update shows "DSP/FPGA firmware is wrong version. Retry updating the firmware." | **confirmed** | The three lines are message record 38 of the table at `0x2032c91c`. In the emulator, 1.42 main with 1.11's DSP/FPGA identity shows exactly that dialog; after CLOSE the radio runs and SET > SD Card > Firmware Update can still be selected. A full re-update from that state was not run. See [backup-and-recovery.md](backup-and-recovery.md) | settled |
| 8 | The service manual (p. 14) says the FPGA's "program resides in an external EEPROM and loads during power-on" | **confirmed** | The circuit description says the FPGA's program "is written in the external EEPROM, and loaded when the transceiver power is turned ON" (PDF page 14; printed page 3-5). The schematic shows which: the FPGA's nCONFIG, nSTATUS, CONF_DONE, DCLK and DATA0 go to the DSP's `CFG`, `STAT`, `DONE` lines and the SPI clock and data (`SPCK`, `SPDO`) that the DSP shares with IC902 (PDF pages 66, 68). So the "EEPROM" is IC902, and the DSP loads the FPGA, as the firmware analysis had it | settled |
| 9 | Is the GT24C128B's Identification Page (`0x58`) used? | **refuted** (by the firmware) | All 19 RIIC2 references in 1.42 use only device bytes `0xa0`/`0xa1`; nothing writes `0xb0`/`0xb1`, so the firmware neither reads nor locks the page. Whether the factory wrote it is unknown: read 7-bit address `0x58` on a radio (harmless). See [../common/hardware/flash-eeprom.md](../common/hardware/flash-eeprom.md) | radio, for the factory contents |
| 10 | SD recovery through boot mode 4 (eSD) | **refuted** (unlikely on real silicon) | Renesas mark eSD and eMMC boot "not currently supported" (R01UH0403EJ0700, §3, note 1, p. 3-1), and the loader format is unpublished. The earlier second reason, that the slot is not on mode 4's pins, is **wrong**: the schematic puts the slot on SDHI0, P4_8–P4_15 (PDF page 64), which includes mode 4's P4_10–P4_15. A booted 1.42 drives the slot as a 4-bit SD bus once it initialises a present card (PMC4 = `0xffff`, `SD_OPTION` 4-bit; the prior `0x3bff`, from which one data line was inferred, is the pre-init / no-card state), which in any case describes the firmware's use of the card, not the boot ROM's pins. Mode 4 was not modelled | settled, on Renesas's word |
| 11 | IC-7300MK2 `1A 05` renumbering beyond Transceive (beep, backlight, screensaver, time, VOX delay, keyer), from Hamlib | **confirmed**, and wider | Every number Hamlib gives matches the MK2 CI-V Reference Guide. USB SEND (`0078` → `0096`, now 0–4 across two virtual ports), USB Keying CW/RTTY (`0097`/`0098`) and PTT Port Function (`0217` → `0099`) also move, and a LAN block is new. Table on [civ.md](civ.md) | settled |
| 12 | The MK2 keeps the RZ/A1H, C6745 and Cyclone IV | **untestable** | No MK2 `.dat` or MK2 service manual is held. Unpack one with `tools/icom_fw`: if it parses as the first-generation container (`0x2c` header, packed SX number), the CPU family very likely carries over. Or read the CPU marking on an MK2 | static, radio |
| 13 | P6_4/P6_5 (`USSENI`/`USKI`) are **inputs** from the CP2102's RTS/DTR, active high, not undriven outputs | **confirmed** | RTS is P6_4 and DTR P6_5, plain GPIO inputs (PM6 = `0x3535`), read without inversion and polled from the meter scan. Driving them in the emulator keyed the radio for USB SEND = RTS and = DTR. The handover's "outputs" was wrong. See [civ.md](civ.md) | settled |
| 14 | "Removing D422 alone opens TX 0.1–74.8 MHz" | **confirmed** | D419 and D422 form a two-bit selector over four tables (`0x2003bd34`, `0x2003be94`). The selector is bit 7 + 2 × bit 6, remapped 3 to 0 and n to n + 1, and a fitted diode reads 1: removing D422 alone gives 0.1–74.8 MHz, D419 alone 1.6–54 MHz, both 1.6–30 plus 50–54 MHz; stock gets the region's table. The session's first result read the selector without the remap and reported this claim refuted; icom-emu `notes/diode-matrix.md` (commit `69ab778`) corrects it, and jeskko's D419 row stands. See [hardware.md](hardware.md) | settled |
| — | From 1.40, All Reset sets CI-V USB Port to "Unlink from [REMOTE]" (Icom) | **confirmed** | On 1.42's own All Reset output, `1A 05 0074` reads `01` (Unlink) and the menu shows "CI-V USB Port: Unlink from [REMOTE]" | settled |

## Claims from HB-7300 and zarthur (23 Nov 2026)

Read from VK3TR's HB-7300 (commit `e2414e3`, 20 Nov 2026; no licence, so paraphrased) and
zarthur's `ic-7300_firmware` (commit `2a29126`, MIT); see [../SOURCES.md](../SOURCES.md). They are
numbered H1 onwards so as not to collide with the research claims above. The 7300 Emulator
session tested them on 23 November 2026 against 1.42 (1.41 where stated), with the stock updater
driven from an emulated SD card on a faster host and static reading of the decoded body; no real
radio was involved. Results are cited as "IC-7300 session test results, 23 Nov 2026, H*n*"; the tools it used are icom-emu
`machines/ic7300/tools/sd_update.py` and `flash_update_summary.py`, and its notes are icom-emu
`notes/firmware-update.md`, "Tested in the emulator" (icom-emu commits `69d22a9` to `cb58640`).
Status words as in the table above.

### Settled

| # | Claim | Source | Status | Result | Pages |
|---|---|---|---|---|---|
| H1 | Before writing anything, the updater reads the magic and the component identifiers (header `0x04`–`0x0f`) at `0x200253f4`, then the 2-byte trailer, and `0x200247e4` refuses a file whose magic or trailer `37 65` differs | zarthur `research/updater-emulation.md`, `research/container.md`; HB-7300 `docs/modding-feasibility.md`, `docs/container-format.md` | **partly**: the three refusals confirmed; "the identifiers must match" refuted | On touching the file, before the YES page, a changed magic byte, trailer byte, or a letter in a header field each gives "Illegal Data." with no flash command. A header field changed to another **digit** is accepted: it only marks that component for reflashing. The MD5s are also checked before any write, at "Checking the file." (`0x20025650`). Header and trailer lie outside every MD5 | [../common/firmware/update-mechanism.md](../common/firmware/update-mechanism.md), [../common/firmware/container-format.md](../common/firmware/container-format.md) |
| H2 | The single-copy bootstrap (`0x0`–`0xffff`) is rewritten first on every update, and in the common case the marker is written before the MD5 is compared | HB-7300 `docs/recovery.md`, following `notes/firmware-update.md` | **refuted** for stock updates; the mechanism **confirmed** for a changed bootstrap | Stock 1.41 → 1.42: 28 erases, none in sector 0; marker erased and programmed last, after the compare and the DSP/FPGA phase. The bootstrap is identical from 1.12 to 1.42. A re-sealed file whose bootstrap differs has sector 0 written first and the marker committed before the in-write MD5 compare and before the DSP/FPGA phase; a power cut there boots the new main image with the old DSP/FPGA | [../common/firmware/update-mechanism.md](../common/firmware/update-mechanism.md), [../common/firmware/boot-chain.md](../common/firmware/boot-chain.md), [../common/modding/risks.md](../common/modding/risks.md) |
| H3 | The updater's flash driver sends write-enable and writes the status register as zero before its first erase, erases 64 KiB blocks (`D8`) and programs 256-byte pages, skipping words already `0xffffffff` | HB-7300 `docs/flash-driver.md` | **confirmed** | Write-enable, then a status write of `0x00`, before **each** 64 KiB erase (`0x20024bb8`); 256-byte pages skipping all-`ff` words (`0x20024a60`). In the log, the first event is the status write with the latch set, just before the first erase; 28 status writes for 28 erases | [../common/hardware/flash-eeprom.md](../common/hardware/flash-eeprom.md), [../common/firmware/update-mechanism.md](../common/firmware/update-mechanism.md) |
| H6 | A committed bad update can be undone by rewriting only the marker block at `0x7f0000`, the old image still being in the other slot | HB-7300 `docs/flash-backup-restore.md`, "Partial restore" | **confirmed** | After 1.41 → 1.42 into slot B, erasing the 4 KiB sector at `0x7f0000` with `jtag_flash.py` booted 1.41 from slot A; writing the sector back (tag, then `ff`) booted 1.42 and the chip equalled the dump. `jtag_flash.py` writes whole 4 KiB sectors only | [backup-and-recovery.md](backup-and-recovery.md), [../common/firmware/boot-chain.md](../common/firmware/boot-chain.md) |
| H7 | In 1.42 every CI-V entry runs through one 143-case (or 144-case) switch at `0x201114c8`; each port's frame buffer holds about 100 bytes; `16 65` is bit 3 of `0x203902f9` and `16 66` bit 5 of `0x203902d8` | HB-7300 `docs/IC-7300_firmware_analysis.md` §11, §13; `docs/CI-V_command_table.md` | **partly** | The 144-case switch exists but is not on the CI-V path (referenced only as a function-pointer literal); the dispatcher is `0x2000b03c` with its command and handler tables. Buffer: three 100-byte copies per port; frames of 10–140 bytes answered `FA` without harm. `16 65` and `16 66` bits **confirmed**, live | [civ.md](civ.md), [../common/civ/civ-engine.md](../common/civ/civ-engine.md); what the switch serves is now settled — a static read identifies it as FreeType's TrueType hinting interpreter (`TT_RunIns`), font rendering, not radio logic |
| H8 | A DSP parameter setter at `0x20046bf0` uses a 25-entry table at `0x20199fb0` and shadow bytes `0x203de732`–`0x203de74c`, queuing commands to the DSP | HB-7300 `docs/dsp-interface.md` | **confirmed** (table and setter); **partly** (the opcode match) | 25 entries of 28 bytes (target, type, low and high limits), index refused from `0x1a`, queued through `0x20045f64`; targets as HB-7300 says. No entry carries a link opcode: `0x20199fb0` is a ROM table of level-setting records, not a DSP command table, so the opcode match needed the one-control sweep — now done (27 Dec 2026) | [../common/links/dsp-protocol.md](../common/links/dsp-protocol.md); the DSP link words live in `0x20414c88` and the opcode each control moves is mapped in [firmware-implementation.md](firmware-implementation.md#2-fpgadsp-links-and-protocols) (**confirmed (static + emulator)**) |
| H9 | 262 labelled menu records with English at `+0x10`, a marker word `0x20359e5c` at `+0x14`, Japanese at `+0x1c`, value strings at `+0x24` | HB-7300 `docs/menu_labels.md`, `docs/IC-7300_firmware_analysis.md` §12 | **partly** | 262 reproduces, but counts distinct label strings from several tables, not records. On the 64-byte settings items (record = item `+0x18`): English, Japanese and values agree; the "marker" is a second short label; the "runtime pointer" and "flags" are the next item's. Same counts in 1.41 | [../common/firmware/ui-and-graphics.md](../common/firmware/ui-and-graphics.md) |

### Still open

| # | Claim | Source | Status | What would settle it | Owner |
|---|---|---|---|---|---|
| H4 | "DSP/FPGA firmware is wrong version" after an update can clear by itself after a few full power cycles | HB-7300 `docs/recovery.md`, citing a RadioReference forum thread | **untestable** here (the emulator's DSP is a model); static: **partly** | The boot check is `0x2002a3c0` (not `0x200a94c8`, which is the VERSION screen's). It compares freshly queried DSP/FPGA versions on every boot, so a power cycle clears the message only if what they *report* changes; a DSP that really holds other versions cannot pass ([firmware.md](firmware.md)). Settle with a radio already in that state: test 7300-T2-02 in [../common/tools/real-radio-tests.md](../common/tools/real-radio-tests.md) | radio |
| H5 | IC391 can be read and written in circuit with an SOIC-8 clip, a 3.3 V programmer and flashrom, if the CPU is held in reset by grounding J491 pin 2 to pin 10 | HB-7300 `docs/flash-backup-restore.md`, Route A | **untestable** here (no flash bench) | Facts that bear on it: IC391 is an Eon EN25Q64 (JEDEC `1C 70 17`; flashrom `EN25Q64`), not a Winbond W25Q64; J491 pin 2 is `RESET`, driven by IC371 (NJU7704, open-drain, R371 10 kΩ) and S371, so grounding it is safe; IC371 holds `RESET` low below about 2.8–3.0 V ([hardware.md](hardware.md), "Power"). Open: whether the programmer can feed the 3.3 V rail. Bench test 7300-T3-01, spare main unit only | radio (bench) |
| — | A display-only modified 1.42, re-sealed, installed through the stock updater on a real radio, restarted and ran; no return to stock tried | zarthur `research/first-custom-boot.md`; HB-7300 `docs/related-work.md` | reported (zarthur, via HB-7300 related-work.md) | nothing to test in the emulator (already shown there); a return to stock on a real radio is the open half | radio |

## Hardware

Settled by the service manual on 23 November 2026, and no longer open: J491's pin-out and pin 1
(claim 4); the RF-unit shift-register designators (IC1301–IC1303; there is no IC1101); what
each strobe drives (`MSTB1` the RF unit, `MSTB2` the main unit's IC141, `PSTB` the PA, `DSTB` the
serial DAC IC121); the reset detector (IC371, driving the CPU's RES pin; there is no IC373); `DRESH`
(the 595s' output enable); `UCLKS` (IC691's switch control) and `USSPD` (the CP2102's SUSPEND);
that `DACLK` clocks the TX DAC; the LCD part (claim 3); the MD_CLKS level (high: SSCG on); the RTC
crystal (none external) and backup cell (BT381, ML414H); P2_12 `DSHK` and P2_13 `SKYS`, the
[KEY] jack's two contacts (the keyer's dash and dot). See [hardware.md](hardware.md).

Settled on 23 November 2026 by the service manual, the 7300 Emulator session's tuner and DAC
models and the datasheets they cite (icom-emu `machines/ic7300/hw/sr595.c`, `tuner.c`, `dsp.c`
and `README.md`, commits `470ef15` to `8cea657`): how RF POWER reaches the PA (`POCV`, IC121's
Ao5, the APC's set point; PDF pages 63, 69); IC121's frame, channel order and every output's net;
every latch bit's name on all five 595s; the tuner's relay drivers, relays, capacitor values and
detector lines, and that 1.42 drives them over SCIF7; `TCON` (P0_4) idling high, low meaning an
AH-4 on the [TUNER] jack (PDF page 65). See [hardware.md](hardware.md) and
[signal-chain.md](signal-chain.md).

Settled on 8 December 2026 by the service manual and the firmware study of E1.43, and no longer
open (details on [hardware-reference.md](hardware-reference.md)): P2_15 `HSENI`
is the [SEND] jack input, P6_14 `PWRS` the operating-supply switch, P9_0/P9_1 `TXS`/`RXS` the
TX/RX state lines with `TXS` gating the T5V/T9V transmit supplies, and P8_12/P8_13 `DCSX`/`DCSR`
the DSP link's reply and command frames; P6_8 is USB VBUS sense, not SEND; the CPU clock is
384 MHz (**confirmed (static)**, `FRQCR = 0x1035`); the DSP core runs at 368.64 MHz, not
393.216 MHz; the receive gain stage is Q1411 with Q1412/Q1413; receive passes the PA's RL801 path
and 76 MHz low-pass, not the TX filters; `B11TXS`/`B12TXS` are on the RF schematic.

| Question | What would settle it |
|---|---|
| The RF ADC part, and why two "RF ADC" positions (IC1261, IC1301) are listed; the ADC's clock | the chips' markings on a board (claim 6); the manual leaves the block undrawn |
| The tuner's coil values (L2011–L2091): the manual gives only part numbers; the emulator assumes a binary ladder from 0.05 µH to 12.8 µH (**inferred**) | measure the coils on a tuner unit, or find the parts' data |
| The tuner detectors' scaling: `TPWRL` against power, `SWRL` against reflection, and the polarities of `PHASEI` and `IMPI`; the emulator derives them from 1.42's threshold tables (**inferred**) | probe AN6, AN7, P7_8 and P7_9 on a radio during a tune into known loads |
| The tune carrier's power: the firmware sets `POCV` to 0 with `NASBS` on, and the floor that leaves is not printed (the emulator guesses 10 W, **inferred**). *Schematic half settled 27 Dec 2026* (PDF page 69): `NASBS` drives Q1512, which switches R1511 (270 kΩ, via Q1511) and C1511 + C1513 (1 µF each, via Q1513) onto the ID-APC amplifier node, shifting both its set-point and its time constant (**confirmed (manual)**; [hardware.md](hardware.md)). What floor in watts that leaves still needs | a wattmeter on a radio during a tune |
| ~~The pad `NATT1`/`NATT2` insert (6 dB in the emulator) and which side `NCRED`'s 28 pF loads~~ | **Settled 27 Dec 2026** (**confirmed (manual)**, PDF pages 70–71): `NATT1`/`NATT2` are RL1011/RL1021 on TUNER-1, bracketing a symmetric π-pad in the PA-to-network line — input shunt ≈100 Ω (three 150 + 150 Ω legs), series ≈73 Ω (three 120 + 100 Ω branches), output shunt ≈102 Ω (330 ∥ 330 ∥ 270) — whose loss is **≈10 dB**, not 6 dB. `NCRED` (RL2261) hangs C2281 + C2282 (28 pF) off the **antenna-side** node. See [hardware.md](hardware.md) |
| The law between `POCV` and output power (the emulator uses its square, **inferred**) and the `POCV` codes a factory calibration gives | read the adjustment block `+0x24` of a real radio's EEPROM and meter its power at a few settings |
| ~~When the firmware writes IC121's bias (`HFID1V`, `HFID2V`, `DIDV`), `REFV` and `DRIV` channels~~ | **Settled 27 Dec 2026** (**confirmed (static + emulator)**): no channel is written per event. Every main-loop pass recomputes all twelve codes (`0x20052e30` → `0x20052b08` → `0x200522b0`) and the refresh (`0x200b517c` → `dac_set 0x200b31b4`) sends only the channels that changed. Boot sets ICCV/BANV/POCV/DRIV; a band change moves BANV/ICCV and bounces DRIV through 0; key-down loads HFID1V/HFID2V/DIDV from adjust `+0x94`–`+0x96` (`0x20052698`); RF POWER sets POCV and interpolates DRIV by power (`0x20020720`); REF Adjust (`1A 05 0058`) writes REFV at once (`0x20052630`), and in ADJUST MODE REFV follows REF OSC (`+0x91`). The bias channels and DRIV move only while an adjust item keys TX. See [firmware-implementation.md](firmware-implementation.md#4-transmit-sequence-gates-and-protection). **Still open:** dial-stepping the FINAL1/FINAL2/DRIVER IDV adjust items |
| ~~Whether the [ACC] socket's pin 4 `START` is the same net as the [TUNER] jack's `START`~~ | **Settled 27 Dec 2026**: yes, one net. On MAIN-3 (PDF page 65) `ESTA` drives it through Q851/Q852, and it reaches the [TUNER] jack, [ACC] J771 pin 4 (via EP774) and PA connector J1 pin 35 (via R13), with `TCON` reading it back through IC701 (**confirmed (manual)**; [hardware.md](hardware.md)) |
| Roles of P2_14 `RTKI` and `FPSR`, and the caller (if any) of the alternate FPGA reply on `FPDX`/`FPSX`; the consumer of `HSENI` in firmware. *`RTKI`'s net is traced* (27 Dec 2026): CPU pin 195, buffered on MAIN-3 by Q821 (2SC4081, R821 4.7 kΩ pull-up, R822 15 kΩ, base via R823 33 kΩ/D821/R824) in the [ACC]/keying area (**confirmed (manual)**, PDF pages 63–65); its external source and firmware role stay open | a reachability search for the P8.11/P8.14 selector, the `HSENI` reader, and the `RTKI` consumer |
| ~~J901's pins 6 and 7~~, and whether J901 can read IC902 with the DSP held off the bus. *Pins settled 27 Dec 2026* (MAIN-4, PDF page 66, **confirmed (manual)**): pin 6 = the DSP-section 3.3 V supply (C902/C903 bulk + EP904/EP905 ferrites, feeds IC902 VCC), pin 7 = the DSP reset line (`DRESD` via R902, into the R901/R910/X901 block). The bench half — can a programmer power pin 6 and read IC902 with the DSP in reset — stays | a bench test on a spare board |
| The LCD's timing against its datasheet | a RFE430H-AZH-DNS datasheet (claim 3) |
| ~~IC1315's exact endpoints~~ | **Settled 27 Dec 2026** (corrects the 8 Dec note): IC1315 is **not drawn** on any sheet. MAIN-5, MAIN-6 and the block diagram (PDF pages 67, 68, 60) draw only IC1212, the other SN65LVDS1DBVR; IC1315 appears solely in the parts list and board layout (PDF pages 22, 53, top side grid 76.7/130.4, by the 124 MHz DAC-clock filter FI1221). Its endpoints are therefore **not** readable from the manual (**confirmed (manual)**; [hardware.md](hardware.md), [hardware-reference.md](hardware-reference.md)) |
| ~~The [REMOTE] jack's designator: J691 or J611~~ | **Settled 27 Dec 2026**: it is **J691** (MAIN-3, PDF page 65, where the CI-V bus runs through EP691/C693/Q691/Q711); there is no J611 (**confirmed (manual)**; [hardware.md](hardware.md)) |
| The EN25Q64's sector protection and status register on a shipped radio (the updater clears it before every erase anyway, H3) | read it over JTAG (`jtag_flash.py`) |
| ~~IC371's reset threshold on the 3.3 V rail~~ | **Settled 27 Dec 2026** (MAIN-2, PDF page 64, **confirmed (manual)**): IC371's sense pin sits on a divider — R373 5.6 kΩ from the rail to the pin, R372 68 kΩ pin-to-ground — so the pin reaches the part's 2.8 V detect point when the rail is 2.8 × (5.6 + 68)/68 ≈ **3.0 V**. The rail threshold is ≈3.0 V, not the 2.8 V of the H5 figure (which took the detect voltage as applying to the rail directly). [hardware.md](hardware.md) |
| ~~The IC391 footprint, for the desolder fallback~~ | **Settled 27 Dec 2026**: EN25Q64-104HIP is an **8-pin SOP (SOIC-8)**, placed on the **top** side at board grid 106.7/43.6, near the CPU (parts list PDF page 22, layout PDF page 53) — so the SOIC-8 clip of H5 is the right footprint (**confirmed (manual)**; [hardware-reference.md](hardware-reference.md)) |
| D408, D411, D414, D417: no consumer in any release | a JTAG watch on the scan word, or a wider static search |
| The region code to country mapping (largely settled, 24 Nov 2026). This row said USA and EXP come out as 0 and 9, outside the valid 1–7. Those are the raw 4-bit indices; the lookup table at `0x20198a40` maps them to region codes 0 and 7, and fwmod's per-version table (icom-emu `docs/FWMOD-SPEC.md` §10.1) gives all eight versions a region code from 0 to 7 whose band plan matches that country in the emulator (1.42). What remains is the population itself, read from the parts list and never from a board | read the diode scan on a known radio of each version |
| Whether 1.42 really runs the SD card on one data line (**answered**: no — once stock initialises a present card PMC4 reads `0xffff` and `SD_OPTION` a 4-bit bus; the earlier `0x3bff`/one-line reading is the pre-init / no-card state; **confirmed (emulator)**, real hardware unverified) | — |

## Firmware

The stock [FM/FM-D transmit trace](firmware-audit.md#fm-and-fm-d-transmit-on-142)
settles the ARM command and source-switch difference for the tested inputs.
Tracing the C6745 from the FM mode callback through modulation to the
36 kHz transmit IF would locate candidate bypass points. A conducted RF
measurement would then establish usable bandwidth, deviation and symbol
shape.

Settled, and no longer open: what changed in the bootstrap at 1.11 → 1.12 is an initial stack
relocation and the stock copy into `0x20004000`
([firmware-audit.md](firmware-audit.md#main-cpu-loader-and-application), static).

| Question | What would settle it |
|---|---|
| Why the bootstrap's initial stack moved at 1.11 → 1.12 | the 1.11 and 1.12 bootstraps' start-up code, side by side |
| Why the IC-7300's slot tag is `V1.00-003` and the others' `V0.10-000` | probably unanswerable; harmless |
| Function-level changes per release, against Icom's notes | per-release Ghidra projects and a function diff (multi-hour per boundary) |
| `27 1C`: in the manual and the 1.42 table, refused in an emulator sweep | send it with the scope open and over an unlinked USB port |
| The remaining DSP opcodes, mostly settled 27 Dec 2026 (**confirmed (static + emulator)** except as noted): `0x61` tone squelch (**inferred**: 52-tone CTCSS table + 1750 Hz, DCS Golay poly `0xC75`; not yet swept in FM), `0x6b` the Total Gain PRE OFF/PRE1 service adjustment (adjust items 68–71, `0x200b14e0`), `0x80`/`0x81` **dead** (never sent, never read); **open**: what `0x62` (one fixed boot word) does at the DSP and what `0x4b` byte 1 (`0x203df208`, taken only in TX with `0x203903f6` bit 12 set; the DSP never reads it) is for. Reply slot C3 (`DSP 0x1180ddac`, CW/CW-R) is settled as the AUTO TUNE tone offset (signed Hz bits 9..0, level bit 15) and C4 (`DSP 0x118185d0`) as the `0x6b` gain-measurement state word, not a counter (27 Dec 2026, **confirmed (static + emulator)**). How the DSP reports a VOX trip is **settled 27 Dec 2026** (**confirmed (static + emulator)**): it is C0 byte 0 bit 5 (bit 4 anti-VOX), path `0x203def54` → `0x2006c698` → `0x203904c8` bit 5 → `0x20065580`; the old reply-word `+7` bit 7 → `0x203df1ce` lead was wrong — that flag is the ADC overflow status CI-V `15 07` reads, not VOX. A static read read the CPU sources of `0x27`, `0x43`, `0x44`, `0x4d`, `0x4e` (CW pitch) and `0x4f` (per-mode RX HPF/LPF) | the DSP program's dispatch table and a CI-V sweep of the remaining controls |
| The FPGA's undecoded register-0 bits; `FPDX`/`FPSX` (an alternate FPGA reply select with no known caller, firmware study of E1.43) | sweep the scope controls and watch RSPI2; a reachability search for the P8.11/P8.14 selector |
| The GR2 frame buffer: one uncached buffer ([firmware.md](firmware.md)) or two frames with a changing base (firmware study of E1.43) | trace the VDC5 base-register writes through a screen change |
| How the DSP recovers from an interrupted flash write | the DSP program's page-write and reload code |
| What the `C:\IC-7300\IC-7300_factory` path string is used for. The two routines once called its loader and MD5 check (`0x200253f4`, `0x20025650`) are the update file's own checks (H1), so only the string and the third routine (`0x20025300`) remain | trace the references to the string and `0x20025300` |
| ~~Which DSP link opcode each of the 25 parameter-table entries (`0x20199fb0`) ends up sending (H8)~~ | **Settled 27 Dec 2026** (**confirmed (static + emulator)**): `0x20199fb0` is a ROM table of 25 level-setting records (target, type, limits), not a DSP command table, and sends no opcodes; the DSP link words are the `0x20414c88` slots, and the opcode each control moves is the slot-to-control map in [firmware-implementation.md](firmware-implementation.md#2-fpgadsp-links-and-protocols) |
| ~~HB-7300's transceive fast path for `00`, `01`, `1C 00`, `1C 03` in the frame assembler~~ | **Settled 27 Dec 2026** (**confirmed (static + emulator)**): producer `0x2000b588` queues once per loop, sender `0x200110a8` emits in priority `1C 00`/`01`/`1C 03`/`00`; `00`/`01` gated by CI-V Transceive (`1A 05 0071`), `1C 00`/`1C 03` by CI-V Output for ANT (`1A 05 0073`), the last two to [REMOTE] address `01` only; `0x2001099c` re-queues a collided frame from its echo. See [civ.md](civ.md). Open: the destination-`01` writer (`0x20396cbc`) and real-bus timing |
| Where the CI-V receive interrupt truncates an over-long frame (frames to 140 bytes are refused harmlessly; H7) | read the SCIF0/SCIF1 receive paths for the length cap |
| The front-panel MCU's firmware: is it ever updated? | a radio's "Front CPU" version compared across units; a read of IC501 is not possible over its programming port. One data point: zarthur's owner reports Front CPU 1.01 on the version screen, unchanged by a 1.41 → 1.42 update (zarthur `research/stock-update.md`; **reported (zarthur)**) |
| Registers `0x00`, `0x12` and the `0x10` flags of the panel report; MIC UP/DOWN order; the real "no touch" tag | a capture on the panel cable of a real radio |

## Settings and calibration

Settled on 8 December 2026 (static, E1.43), and no longer open: regions 0, 1 and 3 of the
settings region table are `0x0020` (operating records), `0x0420` (memories) and `0x16c0` (scope
settings), and `0x3e40` selects one of the eight operating-state slots at `0x2000`
([firmware-implementation.md](firmware-implementation.md#7-settings-eeprom-sd-and-update)).

Settled on 27 December 2026 (**confirmed (emulator)**, 1.42), by running each reset through the
touch screen with a value planted in every item and diffing the EEPROM before and after: the
reset-type labels were read reversed — **All Reset is request 3 = `reset_type` 0** and clears
everything, **Partial Reset is request 5 = `reset_type` 1** and keeps MY CALL, the memory channels
and keyer, the REF Adjust, the Fixed Edges and the User Band Edges, which matches the manual's
keep-list (p. 14-4). **Partial does not wipe the User Band Edges**: the routine once blamed for it
(`0x20045800`) clears eleven eight-byte slots at `0x203ddcbc` that look like the memo pad, not the
band edges at `0x203de24c`. RTTY memory and PRESET memory could not be tested (no CI-V route to
plant them). See [eeprom.md](eeprom.md#resets).

| Question | What would settle it |
|---|---|
| Whether the DSP flash store at `0x28000` holds alignment beyond the `0x3ec0` block (claim 2 places every stored adjust item in that block). Narrowed 27 Dec 2026: no release from 1.11 to 1.43 ever sends the `0xA0`–`0xAF`/`0xE1` opcodes, so the CPU never writes the store, and the DSP reads its flash there only for the two version tags (**confirmed (static + emulator)**); what a real board holds stays open (hardware). ~~What `+0xaf`–`+0xb3` of the block is~~ is **settled 27 Dec 2026**: it is spare (read only by the whole-block copy; **inferred**, read + emulator; [eeprom.md](eeprom.md#the-meter-adjustment-block-0x3ec0)) | a real board's DSP flash dump |
| Whether a real radio's downgrade keeps the meter block, and whether the older release reads it as the newer one wrote it (the emulator keeps it byte-identical, 1.42 to 1.14 and to 1.30; see [eeprom.md](eeprom.md)) | the same check on a radio with a backed-up EEPROM; static comparison of the block's readers |
| Whether Save Setting includes any calibration | diff a settings file against the EEPROM it came from |
| The `0x1a78`–`0x1a81` run; field owners inside the four blocks; what `+0x8e`–`+0x90` of the adjustment block feeds (labelled DSP TX TotalGain, but loaded into receive word `27`; see [eeprom.md](eeprom.md)) | static, from the region readers and every reader of `K+0x8e` |
| The purpose of `0x3df0` (`V0.9H`) and `0x3fc0` (`V0.30`) | static |
| Whether the factory wrote the Identification Page (the firmware never addresses it) | read `0x58` on a radio (claim 9) |

## Interfaces

Settled on 23 November 2026, and no longer open: the firmware drives `UCLKS` (P6_11) from "CI-V
USB Port" through `0x20011bb8`, high for Link and low for Unlink, and turns SCIF1 off when
linked; SCIF1 is the unlinked USB CI-V port; USB replies wait on `UDBSY` (P7_12, IRQ4); and the
USB settings occupy `+0x5d`–`+0x61` of the settings block, one byte earlier than zarthur labels
them (icom-emu `notes/kernel-rtos.md:609-634`, commit `128e004`; static, 1.42, and emulator).
See [civ.md](civ.md). The USB codec's receive feed is settled too: it is an analogue copy of the
DETAF filter's output from IC991's `VOUTR`, not the CPU's sample stream (sheet 10-5, PDF page 66;
[hardware-reference.md](hardware-reference.md#5-interface-hardware)).

| Question | What would settle it |
|---|---|
| ~~The boot/kernel-RTOS history of the mode-byte (`0x203902de`) loops still lists only loops 0/1/5~~ | **Settled here 27 Dec 2026**: mode 4 (loop `0x20053270`, reached by request-byte values 6–9) is folded into [firmware-implementation.md](firmware-implementation.md) (MAIN start), which carries the full 1/4/5/else mapping (**confirmed (static)**). No file in this repo still lists only 0/1/5; the outdated 0/1/5 list is the external icom-emu `notes/kernel-rtos.md` history table, which still needs its mode-4 row (out of scope for the ic7300 docs) |
| What the factory service mode does over SCIF1, and how it is entered | read `svc_mode_idle_loop` and what calls it |
| How ACC/USB AF Output Level scales the USB codec's receive audio, and what the codec carries while transmitting | a loop-back recording from a real radio's USB sound card at several settings, in receive and in transmit |
| ~~The USB IDs the CP2102 and the PCM2901 enumerate with~~ | **Settled 27 Dec 2026**: the CP2102 (IC641) enumerates as `10c4:ea60` ("CP210x UART Bridge") and the PCM2901 (IC661) as `08bb:2901` ("USB Audio CODEC"), both the stock SiLabs/TI IDs, uncustomised, behind the IC621 TUSB2046 hub (**confirmed (third-party)**, publicly posted `lsusb`/`dmesg`; [hardware.md](hardware.md)). A board dump would still confirm there is no custom descriptor set |

## The emulator

Settled on 24 November 2026: an emulator mode that is both exact and real time. The QEMU speed
patches brought the overhead down by more than the fourfold needed; unpaced exact runs reach
2.6–2.8× real time, and `align=on`, now the default, paces them to real time. See
[emulator.md](emulator.md).

| Question | What would settle it |
|---|---|
| Does a real radio drop SSIF audio blocks as the emulated firmware does? | JTAG, or a long-running decode on a radio |
| The SD drop-out during Save + Load Setting, and the one-off hang after a band change | reproduce first |
| The RTTY decode garbling through the live bridge on a loaded host | rerun on an idle host |

## Real hardware, not yet done

- **Phase 0:** installing a repacked `.dat` through Icom's updater on a real radio. Not yet done by
  this project; zarthur reports that an owner has done it once with a display-only change
  (table above), so what remains is a return to stock and this project's own run.
- **The first JTAG session** on a real IC-7300 (claim 4 first).
- **An in-circuit clip read of IC391** with the CPU held in reset (H5), on a spare main unit
  only: test 7300-T3-01.
- **A full EEPROM image** of a real radio, for comparison with the emulator's factory image.

## Evidence

| Item | Source |
|---|---|
| Claims 1–14 | the Icom Docs project's web research on the IC-7300, 22 Nov 2026, claims sent to the 7300 Emulator session for testing; their sources are unofficial service-manual extracts, the AB4OJ pages, forum posts and Hamlib |
| Claims H1–H9 | VK3TR HB-7300, commit `e2414e3` (20 Nov 2026), files as given in each row; zarthur `ic-7300_firmware`, commit `2a29126` (8 Oct 2026) |
| Results of H1–H9 | IC-7300 session test results, 23 Nov 2026, H1–H9; static analysis of 1.42 (1.41 where stated) and the stock updater in the emulator; tools icom-emu `machines/ic7300/tools/sd_update.py` (commit `a85c765`) and `flash_update_summary.py` (`69d22a9`); notes icom-emu `notes/firmware-update.md`, "Tested in the emulator" (commits `2af59fd`, `cb58640`) |
| Claim results | IC-7300 session test results, 22 Nov 2026 (claims 1–14, and the 1.40 All Reset check), static analysis of 1.42 and the emulator; confidence as in the Status column |
| Claims 1–6, 8, 10 against the manual; hardware questions closed | IC-7300 Service Manual (S-15218XZ-C1), PDF pages as given in each row; Renesas R01UH0403EJ0700 Rev. 7.00, Tables 3.1, 6.4, 6.5 |
| Claim 14, corrected from refuted to confirmed | icom-emu `notes/diode-matrix.md`, under `FUN_2003bd34` (commit `69ab778`) |
| Hardware questions | [hardware.md](hardware.md), "Disagreements" |
| Items resolved 8 Dec 2026 | IC-7300 Service Manual (S-15218XZ-C1), sheets 8-1, 10-2, 10-3, 10-6–10-8, 10-11; firmware study of E1.43; [hardware-reference.md](hardware-reference.md), [firmware-implementation.md](firmware-implementation.md) |
| `UCLKS`, SCIF1, `UDBSY` and the USB settings bytes settled | icom-emu `notes/kernel-rtos.md:609-634` (commit `128e004`); the 7300 Emulator session |
| RF POWER path, IC121, latches, tuner and `TCON` settled; tuner and power items left inferred | IC-7300 Service Manual (S-15218XZ-C1), PDF pages 63, 64, 65, 67, 69, 70, 71; icom-emu `machines/ic7300/hw/sr595.c` (commit `470ef15`), `dsp.c` (`6d949f6`), `tuner.c` (`61eb60d`), `ic7300.c` (`f6d2079`), `README.md` (`6c02d60`, `8cea657`); Renesas R2A20169SA datasheet R03DS0020EJ0300 and Rohm BU2092 datasheet, as cited there |
| Firmware questions | [firmware.md](firmware.md); icom-emu `machines/ic7300/notes/firmware-versions-diff.md`, "Open items"; [../common/links/dsp-protocol.md](../common/links/dsp-protocol.md) |
| Settings questions | [eeprom.md](eeprom.md); icom-emu `notes/diode-matrix.md`; `notes/eeprom-catalogue.md` |
| Emulator questions | icom-emu `machines/ic7300/README.md`, "Extension roadmap" |

Credits: the open questions inherited from jeskko's notes are his (icom-emu, MIT). Claims H1–H9
are VK3TR's HB-7300 (no licence; paraphrased) and zarthur's (`ic-7300_firmware`, MIT). The claims were
collected by this project's web research; the results, of both sets, are the 7300 Emulator
session's (icom-emu, MIT).
