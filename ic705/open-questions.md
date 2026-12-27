# IC-705 open questions

Everything about the IC-705 that is unknown or only inferred, with what would settle each. The
first part collects the gaps from the other pages in this directory; the second and third list the
claims from outside sources that were passed to the 705 Emulator session for testing, with the
results it returned on 22 Nov 2026: fourteen from web research, and seventeen from users' reports
on SQ6EMM's firmware in a forum thread. Only the confirmed parts of those claims are used as fact on other pages;
a refuted claim appears nowhere else except as a correction.

## Gaps

### Hardware

| # | Question | What is known | What would settle it |
|---|---|---|---|
| H1 | What are the receive ADC and transmit DAC? | **narrowed by Open705** (see "What Open705 settles or narrows" below); the service manual draws them as empty blocks (MAIN 3/8) | a photograph of the MAIN unit's converter area, or the parts' markings |
| H2 | What do the converters sample at, and at what resolution? | **narrowed by Open705** (see "What Open705 settles or narrows" below); the TCXO (64.512 MHz) feeds DACCLK and the ADC clock through buffers only; 64.512 MS/s is inferred | a frequency measurement on the clock lines, or the part numbers (H1) |
| H4 | Which socket is the main CPU's JTAG, and is it usable? | nets end at R728–R730 (R727, once listed with them, is NMI's pull-up); six undrawn 10-way sockets; J701 by numbering | continuity from R728–R730 on a board; then a probe |
| H5 | Are the sub CPU's SWD, BOOT0 and UART reachable? | nets on MAIN 7/8 | the same, on J901 |
| H6 | Boot-mode strap levels | **settled (manual)**: MAIN 6/8 (SM page 45) shows all five fitted — MD_BOOT2/1/0 = 1/0/1 (boot mode 3, serial flash from IC704) and MD_CLK/MD_CLKS = 1/0 (clock mode 1, SSCG off); mode decode inferred from the RZ/A1H tables ([hardware-reference.md](hardware-reference.md#2-processors-and-memories)) | a meter on a board would add hardware confirmation |
| H7 | What are SCIF0, SCIF1 and SCIF5 for, and what is on the external bus (CS1, CS2)? | **SCIF settled** (**static**): SCIF0 unused; SCIF1 = the external AH-705 tuner link (P4_12/P4_13, 1200 8N1); SCIF5 = a DV-check diagnostic output through the microSD pins (TX-only, gated on `SX-4075 DV Check`), its 6 bytes' meaning [open]. See [hardware.md](hardware.md#buses-at-a-glance) and [hardware-reference.md](hardware-reference.md#5-interface-hardware). **External bus**: CS1 (P3_7 `DSP_DEMP`) and CS2 (P5_8 `BT_DEMP`) are unused — no BSC writes anywhere and no access to their windows in a boot or UI run — and stay GPIO ([inferred, strong]); only CS3 is still unaccounted for | the SCIF5 byte meaning (trace the DV-check consumer); whether CS3 is ever reached |
| H8 | What is the seventh sub-CPU reading (≤ 6 or ≥ 983 inhibits transmit)? | **settled (static)**: it is `THML`, the PA-A thermistor on STM32 PB1, read as pair 6 of the ten ADC readings (`CHSELR 0xC3F3` report order); the ≤ 6 / ≥ 983 inhibit is its open/short test. `THML` and `TEMP` (PA5, pair 9) are distinct inputs ([hardware-reference.md](hardware-reference.md#sub-cpu-ic901-stm32l051r8h6), [front-panel.md](front-panel.md#the-sub-cpu-report)) | — |
| H9 | Which keys are on the ADC ladders (channels E, F, G)? | **narrowed by Open705** (see "What Open705 settles or narrows" below); three ladders; mid-scale reads as held | the key-code tables behind `0x2008de40`/`0x2008dc10`, or the FRONT unit's wiring |
| H10 | What do PHOTOL (P1_8), the accelerometer IC753, FRONT EP1 and EP2 (GNBA-960A) do? | **narrowed by Open705** (see "What Open705 settles or narrows" below); nets and parts only | trace the code that reads them |
| H11 | What travels on FP_CLK/FP_STB/FP_TXD between the FPGA and the sub CPU? | **settled (static)**: synchronous USART1 at 2 Mbaud 8N1 from the STM32 to the FPGA (IC521), four big-endian bytes on each frequency change then the PA10 strobe `FP_STB` (a GPIO strobe, not USART1_RX); below 25 MHz the bytes are the frequency in Hz, at/above 25 MHz an FPGA word `25,162,000 + (f mod 1 MHz)` and a PLL word `39,350,000 + f − (f mod 1 MHz)` ([front-panel.md](front-panel.md#the-sub-cpu-report)) | — |
| H12 | Which MAIN board does each Japanese version have, and is B-9913A a successor of B-8984K? | export versions only in the addendum; photographs of three boards | a Japanese service document or board photographs with serials |

### Firmware and the update

| # | Question | What is known | What would settle it |
|---|---|---|---|
| F1 | Does a real IC-705's IC704 hold anything above `0x600000` other than slot B, the marker, the fonts at `0xc00000` and the opening picture at `0xfc0000`? | the stock updater, run in the emulator, writes nothing else there: slot B, the marker, and the constant region only if it differs (claims 7 and 8). SQ6EMM's "other images at other offsets" is not written by any update; whether the factory put anything there is not known | a dump of a real radio above `0x600000` |
| F2 | How are IC553, the sub CPU and the CC3120 written by an update, and what does a power cut there do? | single copies. For the CC3120 the updater powers the module and holds it in reset while it drives RSPI2 (claim 12); the bytes were not seen. IC553 and the sub CPU not traced | a byte log on RSPI2 and RSPI4 during an emulated E1.12 → E1.40 update (a serial-flash model behind RSPI2) |
| F3 | What does the updater's second branch (writing a fixed marker, then rewriting from flash 0) mean? | taken when a 16-byte value differs from a constant | trace the condition |
| F4 | Does the updater refuse the other region's file? | each image holds a region code and E1.40 compares it with a fixed code | trace `0x2002f318`'s caller; offer a J file to an emulated E radio |
| F6 | Is the downgrade audio failure a codec handled in DSP code? | **mechanism settled (static)**: the SHARC program chooses each codec at reset from `FLAG11`/`FLAG12` (on `PDN_CODEC1`/`PDN_CODEC2`), independently per codec, and drives it over the SHARC's own TWI master, with the main CPU not involved ([signal-chain.md](signal-chain.md#how-the-sharc-chooses-each-codec), [hardware-reference.md](hardware-reference.md#sharc-if-dsp-ic202-and-dv-dsp-ic602)). **Settled** (705 Emulator, 3.02/3.03 diff): DSP 3.02 (1.24) has AK4951A-only start-up with no identification (never samples `FLAG11`/`FLAG12`, one `TWIMADDR` = `0x12`, no TI list); 3.03 (1.26) adds the FLAG sampling and the TLV320AIC3105 paths, so a board fitted with the TI codec needs 1.26 or later — the downgrade floor (**confirmed (static)**; the causal link to Icom's below-1.26 rule **inferred**). Not established: which boards carry the TI part, the electrical origin of the sampled levels | the 3.02/3.03/3.06 SHARC codec set-up diff |
| F8 | Why do Japanese files omit the sub-CPU image? | J radios still check `-J00` | Icom, or a J radio's sub-CPU flash |

### DSP and FPGA mode changes

| Question | What is known | What would settle it |
|---|---|---|
| Which SHARC SPORTs and buffers carry FM discriminator, AF and TX baseband? | **largely settled (static)**: the SPORT-to-DAI map is traced ([signal-chain.md](signal-chain.md#the-sharc-serial-ports-sport-to-dai-map)) — TX baseband on SPORT2A (`DFX_TXIF`, fed by the TX FM modulation callback `0x12ee75`), the FM discriminator to the DV DSP on SPORT7A, speaker AF on SPORT2B, RX IF I/Q on SPORT4A; the per-carrier payloads of 6A/6B remain mixer-dependent [inferred]. [DSP instruction evidence](firmware-architecture.md#fm-mode-callbacks-filter-width-and-if-output) | step the mixer selections in the emulator to pin the 6A/6B payloads and the TX injection point. |
| Can a stock FM input pass 4FSK with the needed deviation and timing? | E1.40 fixed-MIC FM and FM-D FIL1 traces have identical RSPI3 words. The factory input selectors differ. APRS sends two verified audio tones through the stock CPU bus. | Trace the input through the actual SHARC program and measure deviation and symbol response on a conducted setup. |
| Does the FPGA limit the available sample rate or bandwidth for a proposed new mode? | The ARM configures it from IC553 `0x180008`. The firmware can select an existing 12 kHz RX IF. | Map the configured DSP/FPGA sample interfaces and measure their format and clock rates. |
| How well does BI1BIF's added receive work on both regional radios? | BI1BIF reports recorded-signal replay only. The two DATs contain the same stock DSP and FPGA bytes. | Test controlled RF fixtures on physical E and J radios, with the matching SD module. |

See [firmware architecture](firmware-architecture.md#where-to-investigate-new-modes)
and the [BI1BIF audit](bi1bif-firmware.md).

### Settings and calibration

| # | Question | What is known | What would settle it |
|---|---|---|---|
| E1 | Where are the power, ALC, SWR, APC, touch and reference calibration stored? | **settled (static + emulator)**: the 705 Emulator session traced the single boot read (`0x200068f8`) and mapped the whole 404-byte block at `0x3fd00` field by field (power, drive, ALC, ALC mid-ref, SWR, drive correction, receive gain, factory REF OSC, PA bias and references, full-power drive/FORL, VHF/UHF tuned band-pass, IF trap, battery APC); the reference trim is the user value at `0x39330`, seeded from factory REF OSC `0x3fe18`; touch at `0x3ff30` ([eeprom.md](eeprom.md#the-factory-adjustment-block-field-by-field)) | — |
| E2 | What does the 30-byte boot record hold, and what does the version-record mismatch rewrite? | BI1BIF stopped before the write; Open705 reads the 30 bytes at `0x3ff50` as model name and serial (below), possibly this record | let the J1.40 replay run past it in the emulator with EEPROM logging |
| E3 | Does All Reset or `1A D0` touch the calibration? | calibration lies outside the settings blocks | trace `0x2007a1b0` and the `1A D0` handler |
| E4 | Where is the destination (region) stored, and is it read from hardware? | `1A D5` returns three bytes copied to and from the settings, not a pin read (claim 9) | whether the factory derives them from a diode matrix: a real radio's EEPROM, or the factory's procedure |

### CI-V and connectivity

| # | Question | What is known | What would settle it |
|---|---|---|---|
| C1 | How do WLAN frames reach the dispatcher, and does anything besides Bluetooth post to `0x20388b62`? | **USB settled** (emulator, E1.40): PIPE1 → D0FIFO → the CDC packet at `0x20403424` → ring `0x203899ec` → per-port frame assembler `0x20029ea0` → dispatcher `0x2001b648` (entry; `0x2001b688`, given earlier, is inside it), never through `0x20388b62` (icom-emu commit `e3b8028`; [civ.md](civ.md)). Bluetooth: SCIF4 frames not addressed to `F1` or `EE` go whole to `0x20388b62` (claim 1). WLAN not traced, though it now runs in the emulator ([emulator.md](emulator.md)) | trace from the WLAN manager's serial port (50002) handler; see which ports index the frame assembler |
| C2 | What does `1A 05 0386` set, and what is `EX-4255`? | present from 1.30 and 1.20 | read the handlers; compare with the IC-9700's extra item |
| C3 | What does the WLAN's own flash port (RSPI2) carry? | used only by the updater, with the module held in reset (claim 12) | a byte log on RSPI2 during an update with a WLAN change |
| C4 | Whether the LAN carries I/Q (codec `0x20`) | **settled: no I/Q** (**confirmed (static)** on the ARM side, **inferred** on the SHARC side, 27 Dec 2026). The ARM LAN server has no I/Q negotiation, endpoint or producer — stream control `0x201f8344` handles only requests `0100`–`0105`, stream handler `0x201f78c4` has no stream-type selector; the "WLAN AF/IF Output" menu (`0x202f0258`) switches the one audio stream to the 12 kHz IF, not I/Q; the unadvertised stereo codec mode is two audio channels, not I and Q. The SHARC side (D1) is now read too: the receive IF arrives at the SHARC as I/Q on SPORT4A, but nothing forwards raw IF I/Q to the ARM unconditionally — the SPORT6A/6B links to the ARM are mixer-dependent — so there is no raw-IF-over-LAN path ([signal-chain.md](signal-chain.md#what-the-wlan-stream-carries-no-iq-on-the-arm-side)) | a client such as wfview/kappanhang against the emulator's WLAN would add a behavioural check ([emulator.md](emulator.md)) |
| C6 | Which settings record holds DATA MOD, and does a BT headset change the source mask? | the source table and the Bluetooth bit `0x02` (claim 3); the record table lies past the decoded image | trace the settings records 117/118 in RAM |
| C7 | Does the dropped USB reply happen on a real radio, and in releases other than 705E140? | in 705E140 the CDC write refuses a reply while the previous one is still being sent, and the output routine (`0x2002aa0c`) does not retry: confirmed (static) and (emulator), IC-705 static reading, 24 Nov 2026 | two frames back to back from a PC to a real radio, counting replies; the same reading of the CDC write in other releases |
| C8 | Does the radio answer USB string-descriptor requests, and does it send a zero-length packet after a reply that is a multiple of 64 bytes? | neither was exercised in the emulator; Windows and Linux hosts normally ask for strings | a USB capture from a real radio, or a host stand-in that asks |
### The emulator

| # | Question | What would settle it |
|---|---|---|
| X3 | What should the sub CPU's second version string be? **Answered (static):** `1.01-E00` (bytes `101E00`), read from the STM32 image by the 705 Emulator session; what the string names is still open | — |
| X4 | Bluetooth "on" in the emulator | a SCIF4 responder model at 76,923 baud 8N1; the handlers' reading of what it must send is in the claim 1 result, unverified until built |
### Settled

Questions from the tables above that now have an answer. They keep their numbers, which other
pages cite; the last column says what further evidence would add, where anything would.

| # | Question | Answer | What would add confirmation |
|---|---|---|---|
| H14 | Is the switch-off sequence's third wake source BTDET or USB_INT? | **settled (manual, static)**: BTDET. The firmware reads P5_9, and the CPU sheet (MAIN 6/8, rendered) labels P5_9 BTDET and P5_10 USB_INT, so the wake source is BTDET as drawn. The emulator notes called P5_9 USB_INT until icom-emu commit `69a76c2` (22 Nov 2026) corrected them | a continuity check on a board would add hardware confirmation; whether anything reads P5_10 is not traced |
| F7 | The RTOS task list | **settled (static)** for E1.40: all 56 thread entries, with priorities, stacks and roles, are catalogued on [../common/firmware/rtos-and-tasks.md](../common/firmware/rtos-and-tasks.md#ic-705-e140-56-threads-56-slots); SQ6EMM's SYSINFO shows 25 of the 56 in use on his build | a walk of RTX's task control blocks in a radio's RAM dump would add a radio reading |
| F9 | Does the stock bootstrap ever erase sector 0 on a real radio? | **settled in the emulator** (claim 7): sector 0 is compared like any block and erased and rewritten only when it differs from the file's, so never between official releases on a stock radio | an SPI log of a real update would add hardware confirmation only |
| F10 | Does a real radio restart by itself after an update? | **settled in the emulator**: yes. The updater sets a restart request (`0x20380736`) after the marker and switches off; with the request set the switch-off sequence (`0x20078644`) pulses SCRES and resets by watchdog instead of entering deep standby, and E1.32 to E1.40 came up on E1.40's main screen with no key pressed (icom-emu commit `9865d8e`). The earlier result, that the emulated radio switched off, came from a board model that treated PWRDS (the POWER LED) as a power hold | a real update watched for the restart would add hardware confirmation only; the progress (`0xA0`) and done (`0xA6`) states BI1BIF describes were still not reproduced |
| F11 | How does a radio on a charger switch on from off? | **settled in the emulator** (an independent static analysis, 24 Nov 2026, confirmed in the emulator; icom-emu). The earlier cycle-every-4.1 s behaviour was two missing board inputs, not firmware: (a) the MAX14656 charger-detect at `0x2001a344` was never fed, so a settled DCP result (charger class 3) now keeps the firmware in its off-state charge monitor instead of taking the watchdog branch; (b) PWRK (`P8_7`) is also IRQ5 — off-state code at `0x20079674` installs a handler (`0x200795f4`) on GIC 37 that polls for a held press to leave the charge-only state. With both modelled, a switched-off radio charges with a black LCD and the CHARGE LED on, no resets, and a held POWER returns it to the same main screen. This resolves forum claim 1's mechanism: on a stock radio the slot switch does work from a charger-attached off state once the detector and the key interrupt are present | a real radio on a charger watched switching on would add hardware confirmation only |
| E6 | How does the EEPROM driver map logical addresses onto the two GT24C1024s? | **settled (static, emulator)**: bit 6 of the logical address picks the chip and the bits above it shift down by one (`0x2005c32c`; I²C device `0x50`–`0x53` from the chip bit and A16, `0x2005d660`), so consecutive 64-byte pages alternate between the chips and a logical address lands at about half its value in each chip; SQ6EMM's record at logical `0x3E000` at `0x1F000` (forum claim 8) fits. See [eeprom.md](eeprom.md) and icom-emu `machines/ic705/notes/bring-up.md` ("S-meter calibration and the bit-banged EEPROM bus") | — |
| C5 | Does `26` refuse WFM where `06` accepts it? | **settled** for E1.40 (emulator): no. Over USB, `26 00`, `26 01` and `06` all set WFM at 98 MHz and 14.1 MHz (claim 6; icom-emu commit `0f011a8`) | a real radio, or other releases, would only add confirmation |
| X1 | Why does RF POWER not change from the MULTI menu? | **settled** (an independent static analysis, 24 Nov 2026, confirmed in the emulator; icom-emu): it does change. The apparent failure was two things at once — the battery's 50 % display ceiling (the worked value `0x20380709` is capped near 128 on battery even when the request `0x203e1e55` is higher), and watching the microphone-gain byte `0x20380268` rather than RF POWER (see the correction in [firmware.md](firmware.md)). To change it: press MULTI, tap RF POWER, then turn MULTI; CI-V `14 0A` reads the requested value back | — |
| X2 | What is the red dot left of the SD icon after the first PTT? (it looks like the QSO recorder) | **settled** (an independent static analysis, 24 Nov 2026, confirmed in the emulator; icom-emu): it is the QSO recorder's indicator, not an SD error. PTT Auto REC (setting `0x203eb0f2`) is on with a blank EEPROM, so the first transmit starts recording and it continues after PTT release; the indicator flag `0x20380638` is 0 hidden / 1 red disc / 2 pause, and it writes a valid WAV. See [eeprom.md](eeprom.md) | — |
| C9 | Does access-point mode start the network server, and in which byte order does the firmware take IP addresses from the WLAN module? | **settled (emulator)**, 27 Dec 2026: yes. Once the module is set to AP with a static address and reports an IPv4 address, the firmware opens the same sockets as station mode — UDP 50001/50003/50002 with Network Control on, plus 12302, TCP 60000 and UDP 137 — and then polls them every 200 ms; without the "IPv4 acquired" event it loops on module restarts. So the server start depends only on an IPv4 address and Network Control, not on which mode raised it. Byte order: the module's fields are little-endian except socket ports (big-endian), and an IPv4 address is taken as a u32 (`a<<24 \| b<<16 \| c<<8 \| d`), so it goes low byte first on the wire — 192.168.50.23 as `17 32 a8 c0`. See [hardware.md](hardware.md) | a client driven through AP mode end to end (only station mode is exercised client-to-radio so far), or a real radio in AP mode |
| X5 | Why will the emulated radio not transmit once the USB CI-V port has enumerated? | **settled (emulator; cause inferred)**, 27 Dec 2026: it does transmit. A later pass keyed on stock E1.40 with CI-V alone and with a USB cable (TX state reached 3), and the transmit check passes on battery, USB cable and USB CI-V alike with both the socket and the FIFO control backend, so neither backend blocks TX. The earlier state-1/`0x80` stall matches the low-battery inhibit signature (battery ADC ≈ 600 → grade 1), independent of USB, so a pack reading low in that first launch is the likely cause. Permission path: debounce `0x201095f8` → request `0x400` at `0x203809b0` → `0x2002eae8`, which checks grade `0x20387190`, inhibit `0x20387176` and keying state `0x203809d6` | a real radio keyed on USB CI-V with a full battery would add hardware confirmation |
| H3 | What does the FPGA hand the SHARC? | **settled (radio, via Open705)**: on SPORT4A, 48,000 complex (I/Q, 24-bit) samples a second, centred on the tuned frequency, flat to about ±12 kHz and spectrum-mirrored; the FPGA demodulates wide FM itself (SPORT4B, 48 kHz) and sends the band scope on SPORT3A (**confirmed (radio)** by the Open705 project). See [signal-chain.md](signal-chain.md#the-converters-and-their-clocks) | the FPGA's own DDC/decimation chain, and the bitstream behind it, are reachable only by static bitstream analysis, as done for the IC-9700's; the 64.512 MS/s converter rate is still unmeasured |
| H13 | Which DIAL unit carries which knob, and what is the MAIN DIAL's encoder? | **settled (manual)**: on the CPU sheet the three small encoders reach port 8 as DIAL-A → P8_0/P8_1 (**PBT**), DIAL-B → P8_8/P8_9 (**AF/RF-SQL**), DIAL-C → P8_10/P8_11 (**MULTI**); DIAL-A and DIAL-B are B-9152A with RE1107CM1-V03-5391, DIAL-C is B-9154B with RE1107CM1-V03-4673. The MAIN DIAL is the **EX-3956** unit on the FRONT, a powered quadrature encoder (5V, MAINDAK, MAINDBK, GND) whose phases are counted by MTU2 ch1 on P10_0/P10_1. See [front-panel.md](front-panel.md#encoders) (IC-705 Service Manual, Section 9 wiring diagram PDF page 37, MAIN 6/8 PDF page 45, unit parts PDF page 16) | a board would confirm the encoder parts |
| F5 | How does the C5517 load its images from IC553? | **settled (manual, datasheet; mechanism radio, via Open705)**: the C5517 boots itself as SPI master. Its boot-mode straps on MAIN 5/8 — EM_A[20:15]/GP[26:21], pulled by 100 kΩ (GP[23]/GP[25] high, GP[22]/GP[24] low, the parallel EMIF bus unused) — latch BootMode[3:0] = 0101, SPI 16-/24-bit-address serial-flash boot at SPI_CLK < 1 MHz (TI TMS320C5517 data sheet SPRS727C, Table 6-33), with BootMode[5:4] = 01 the 12.288 MHz CLKIN group. Its `RBT_*_DV` SPI runs through the FPGA to IC553's boot tables at `0x0`/`0x10000`. See [firmware-implementation.md](firmware-implementation.md#1-boot-and-hand-over) (straps **confirmed (manual)** + datasheet; the `DSP_PD` precondition **confirmed (radio)**) | a meter on the straps would add hardware confirmation |
| E5 | What does the `V1.91` version record version? | **settled**: the 128-byte `V1.91-000` block at `0x3FF80` is the EEPROM "formatted" mark — stock compares it with a copy held in the firmware at start-up and, on a mismatch, reformats the EEPROM and stops using the factory adjustment and touch calibration behind the other tags. It is used only as a present/correct mark; what the literal `V1.91` string versions, if anything, is not needed to use it. See [firmware-implementation.md](firmware-implementation.md#7-settings-memory-eeprom-sd-and-update) | — |

### What Open705 settles or narrows (13 Dec 2026)

Open705 (va3bpf, MIT; commit 4fc97be) is replacement firmware that its author runs on a real
IC-705. Its notes bear on these gaps. Each item is Open705's claim unless marked **confirmed
(radio)**, which means measured on a radio by the Open705 project; nothing here was rechecked by
this project. Source: Open705 (MIT), va3bpf, `docs/ic705/*.md`, `hook/`, `src/`, commit 4fc97be.

| Gap | What Open705 adds | Where |
|---|---|---|
| H1, H2 | the ADC and DAC are programmed by the SHARC over its SPI (FLAG7, FLAG6); parts and rates still unknown | [hardware-reference.md](hardware-reference.md#sharc-if-dsp-ic202-and-dv-dsp-ic602) |
| H3 | the FPGA hands the SHARC 48 kS/s complex I/Q, mirrored, flat to about ±12 kHz, and demodulates wide FM itself (**confirmed (radio)**) | [signal-chain.md](signal-chain.md#the-converters-and-their-clocks) |
| H8 | STM32 control byte 2 bit 2 powers the thermistor (`TEMP_PWS`, PB2); the sensor behind the seventh reading is `THML` (PB1), the PA-A thermistor (named by the 705 Emulator session, 27 Dec 2026) | [front-panel.md](front-panel.md#the-sub-cpu-report) |
| H9 | AN4/AN5/AN6 are nets `SKYS`, `DSHK`, `MUDL`; four AN6 windows, key order unsettled | [front-panel.md](front-panel.md#the-sub-cpu-report) |
| H10 | `PHOTOL` feeds stock's automatic backlight; its law is given. The MAIN CPU reads `PHOTOL` (AN0) and computes the compare; the STM32 only receives it into TIM2 CH1 — it does not sample the sensor (**confirmed (static)**, 705 Emulator session) | [firmware-implementation.md](firmware-implementation.md#12-front-controls-touch-and-display) |
| H11 | `FP_*` carries four big-endian bytes from the STM32 to the FPGA (IC521) after each change — the frequency in Hz below 25 MHz, an FPGA/PLL split above — on synchronous USART1 (2 Mbaud 8N1) with the PA10 strobe (Open705 saw the Hz [VM]; framing, destination and split added by the 705 Emulator session) | [front-panel.md](front-panel.md#the-sub-cpu-report) |
| F5 | the C5517 boots as SPI master through the FPGA ([SM]); P7_14 (`DSP_PD`, its GP16/INT0) must be low before the SHARC runs (**confirmed (radio)**) | [firmware-implementation.md](firmware-implementation.md#1-boot-and-hand-over) |
| F6 | the stock SHARC program sets up either codec type, chosen per codec at start from FLAG11/FLAG12: the codec is handled in DSP code (mechanism confirmed (static) by the 705 Emulator session) | [hardware-reference.md](hardware-reference.md#sharc-if-dsp-ic202-and-dv-dsp-ic602) |
| E1 | calibration located: `0x3FD00` S-meter, `0x3FD18` Po, `0x3FD5E` drive, `0x3FD87` ALC, `0x3FDA5` SWR, `0x3FE0C` RX gain, `0x3FE24` PA bias, `0x3FE7A` VHF tuned band-pass (not "tracking filters at `0x3FE7E`"; `0x3FE7E` is its 3rd VHF point), `0x3FF30` touch; the `REFV` trim is the user value `0x39330` seeded from factory REF OSC `0x3FE18`. The session's own whole-block field map (**confirmed (static + emulator)**) supersedes this list | [eeprom.md](eeprom.md#the-factory-adjustment-block-field-by-field) |
| E2 | `0x3FF50`, 30 bytes behind a `V0.00-000` tag, is the model name and serial number in ASCII (possibly the "30-byte boot record") | [firmware-implementation.md](firmware-implementation.md#7-settings-memory-eeprom-sd-and-update) |
| E5 | the 128-byte `V1.91-000` block at `0x3FF80` is the "formatted" mark; a mismatch makes stock format the EEPROM and stop using the factory adjustment and touch calibration | [firmware-implementation.md](firmware-implementation.md#7-settings-memory-eeprom-sd-and-update) |

New questions it raises: which hub port is USB0; whether stock sends `FB A3`; what the SHARC's FLAG8
device is; what P1_7 `SCEN` means to the FPGA; and how stock's RF POWER maps to DAC 1 channel 0 (Open705's numbering; the frame's address 1,
which [signal-chain.md](signal-chain.md#transmit) calls channel 1, see
[hardware-reference.md](hardware-reference.md)) at settings other than 50 %.

## Claims tested (research of 22 Nov 2026)

Fourteen claims from outside sources (web research by the Icom Docs session, 22 Nov 2026) were sent
to the 705 Emulator session for testing, numbered as here. Status words: **confirmed**, **refuted**
and **partly** are the session's results, from the QEMU IC-705 machine and static analysis of the
decoded E1.40 main image, never a real radio; **untestable** means neither could decide it. Every
result is cited as "IC-705 session test results, 22 Nov 2026, claim n". "Emulator only" marks the
tests that would be risky on a real radio; none was run on one.

| # | Claim | Source as given | Status | Outcome |
|---|---|---|---|---|
| 1 | The Bluetooth stack runs in the module, driven over SCIF4 by a host protocol; claim 2's service UUID is in no update component | inferred from the module and wiring | **confirmed** | After toggling BTRST and BTPWS the host sends vendor frames `FE F1 <cmd> … FD` at 76,923 baud 8N1 on SCIF4 (not HCI or BCSP), and the UUID is in none of the images; see [../common/hardware/peripheral-map.md](../common/hardware/peripheral-map.md) |
| 2 | Bluetooth LE service and characteristic UUIDs, and a pairing exchange to CI-V address `F1` (commands `61`–`64`) | K7MDL2, IC-705-BLE-Serial-Example | **partly** | `F1` is real, the module's control address on the host link, but the host firmware has no `61`–`64` handling: if those frames exist, the module handles them itself; see [civ.md](civ.md) |
| 3 | DATA MOD sources are a bit mask with Bluetooth = `0x02` | iqw1345 in SQ6EMM's issue #5 | **partly** | The mask table (MIC `01`, USB `04`, MIC+USB `05`, LAN `08`) and Bluetooth = `0x02` are right, but Bluetooth is not a DATA MOD choice: `0x02` replaces the MIC bit when transmit comes from Bluetooth; see [signal-chain.md](signal-chain.md) |
| 4 | RS-BA1 packet layouts; an IC-705 identifies itself with "IC-705", "ICOM_VAUDIO", CI-V `A4` and a GUID rather than its MAC | wfview, kappanhang, Hamlib | **partly** | Ports, "ICOM_VAUDIO", the "FTTH"/"ADSL/CATV" type, a 16-byte UUID-form GUID ending in the "MAC Address" field's six bytes, the baud table and several packet lengths confirmed statically; full field maps not; see [../common/civ/overview.md](../common/civ/overview.md) |
| 5 | I/Q over the LAN as stereo 16-bit LPCM | Hamlib's IC-705 network backend | **refuted** (first returned untestable) | The ARM LAN server has no I/Q path (stream control `0x201f8344`, handler `0x201f78c4`); an unadvertised stereo codec mode does exist, but stereo ≠ I/Q, and the "WLAN AF/IF Output" menu only switches the audio stream to the 12 kHz IF. The SHARC side (D1) has since been read: the receive IF reaches the SHARC as I/Q but nothing forwards it raw to the ARM, so there is no raw-IF-over-LAN path and gap C4 is now closed; see [signal-chain.md](signal-chain.md#what-the-wlan-stream-carries-no-iq-on-the-arm-side) |
| 6 | WFM cannot be set with `26`; `06` with WFM is accepted | a Hamlib commit | **refuted** (first returned as untestable) | `06` and `26` end in one mode setter with no `26`-specific WFM refusal before it. Once the emulator had CI-V over USB, `26 00`, `26 01` (the unselected VFO) and `06` all set WFM on E1.40, at 98 MHz and at 14.1 MHz; see [civ.md](civ.md) |
| 7 | **Emulator only.** BI1BIF's trace of the stock updater on J1.40 | BI1BIF, `SAFETY_AND_RECOVERY.md` | **confirmed**, with one correction | WRSR `0x42`, 82 erases and 20,633 page programs into the inactive slot, marker last, bootstrap rewritten only if it differs; but the marker is flipped on *every* update, so the same release applied twice rewrites the other slot; see [../common/firmware/update-mechanism.md](../common/firmware/update-mechanism.md) |
| 8 | Flash above `0x600000` holds only the shared tail; the first font lands at `0x18c00004` | BI1BIF, `MAIN_CPU_ANALYSIS.md`, `IC705_LANGUAGE_FONT.md` | **refuted** | Slot B occupies `0x600000`–`0xbeffff` and is what an update writes; the tail is at `0xc00000`–`0xfbffff`, compared and left alone. The font address and the empty `0xbf0010`–`0xc00000` are right; see [firmware.md](firmware.md) |
| 9 | **Emulator only / hardware.** A diode matrix sets the destination; J radios block 146–148 and 440–450 MHz in hardware | a RadioReference thread; SQ6EMM issues #4 and #7 | **partly** | `1A D5` does not read pins: its three bytes are copied to and from the settings. A factory matrix and J radios' RF limits cannot be seen in firmware; see [eeprom.md](eeprom.md) |
| 10 | **Emulator only.** Is the downgrade block enforced in firmware, and is it the codec change? | Icom's rule; BI1BIF `IC705_BOARD_MATCH.md` | **partly** | No firmware gate: an emulated E1.40 installed E1.24 without a word. Neither codec address is ever used on the main CPU's I²C, so the codec belongs to the DSP side; that it causes the rule stays inferred; see [firmware.md](firmware.md) |
| 11 | ICAP facts: load address, size limit, header ("ICAP", a firmware ID, CRC-32), API table, PTT from port 5 bit 5; an RS-BA1 client on the radio | IU2FRL's blog and applet repository | **partly** | Load at `0x20831000`, a `0x14000` window, the `ICAP` magic, firmware ID `0x07051405`, a standard CRC-32 and the Cortex-A9 core confirmed on SQ6EMM's v14; the API table size, the PTT bit and the RS-BA1 app not checked; see [../common/modding/sq6emm.md](../common/modding/sq6emm.md) |
| 12 | **Emulator only.** The `wlan` component is written over RSPI2 while the CC3120 is held in reset | inferred from the RSPI2 wiring and the package's paths | **partly** | RSPI2 is used only by the updater, and the firmware powers the module and holds it in reset while "Updating WLAN firmware." shows; the bytes, and so the SimpleLink file format, were not seen; see [firmware.md](firmware.md) |
| 13 | The GPS is a Sony CXD5603GF-class receiver, firmware 13196 | the command set; Icom's version list | **partly** | The command set is Sony's CXD56xx one, but there is no `@VER` (the version query is `@GVI`) and 13196 is not in the image, so it comes from the module; see [hardware.md](hardware.md) |
| 14 | SQ6EMM's v14 on a J radio gives no 2 m output above 146 MHz even patched | SQ6EMM's release notes | **untestable** | RF output; the emulator's PA model reports only what the firmware commands. Folded into claim 9 |

## Forum claims tested (mikrofale.cafe thread 1296, 22 Nov 2026)

Seventeen IC-705 claims from users' posts in the Polish forum thread where SQ6EMM released his
firmware (mikrofale.cafe thread 1296, 11–22 Nov 2026) were sent to the 705 Emulator session,
numbered as here. They are about SQ6EMM's builds, which were made locally from Icom's files with
his patcher (E `trv14d`, v1, v4, v8, v13, v14; J `trv14d_wb`, v14). Everything ran in QEMU on
copies of flash and EEPROM images, or was read from the code; no radio was used. Each result is
cited as "IC-705 session test results (forum claims), 22 Nov 2026, claim n"; the mechanisms
behind them are in icom-emu `machines/ic705/notes/forum-claims.md` (commit `d7ab8c8` on main).
Status words as above. The reports themselves, with these outcomes and advice, are on
[../common/modding/sq6emm.md](../common/modding/sq6emm.md), "Field reports".

| # | Claim | Posts | Status | Outcome |
|---|---|---|---|---|
| 1 | The slot switch works only on battery | #71, #72 | **partly** | The emulator first showed a watchdog cycle with a USB cable connected, in which the loader skipped its POWER check and the switch never took. That cycle was later found to be two missing board inputs (the MAX14656 charger-detect and PWRK's IRQ5 path), not firmware: with both modelled, a charger-attached radio charges while off and a held POWER switches it on and takes the slot switch (gap F11, now settled; an independent static analysis, 24 Nov 2026, icom-emu). The users' own "only on battery" observation on real radios is untested here. See [backup-and-recovery.md](backup-and-recovery.md) |
| 2 | Three wordings of the gesture | #58, #66, #71 | **confirmed** | All three switch. Releasing before the LED flashes (about 3 s) silently boots the same slot |
| 3 | "The bootloader is written every time" | #58 | **partly** | Written going stock to custom and custom to stock; never between his builds, which all carry one bootstrap |
| 4 | Transverter display carry error (2400.041.90 shown for 2400.041.00) | #67, #70 | **confirmed** | Display only, on 100 Hz steps across a kHz boundary; 10 Hz dial steps draw correctly; CI-V right. See [civ.md](civ.md) |
| 5 | `05` in transverter terms does nothing | #85 | **confirmed** | Refused with FA in 5- and 6-byte form; IF terms work |
| 6 | Transverter mode breaks HRD and WSJT-X | #39, #40, #41 | **confirmed** | `03` 6-byte RF truncated to 100 Hz; broadcasts in IF terms, 5 bytes |
| 7 | The leading "1" lost at 122 GHz | #98, #99 | **confirmed** | From 100 GHz up on the screen; `03` correct. Wrong digits also seen at 10 and 24 GHz after RAM changes |
| 8 | Transverter settings lost over a power cycle (first build?) | #71, #93, #94, #96 | **refuted** (emulator) | Own EEPROM record at logical `0x3E000`, clear of Icom's blocks; survived switch-off and a kill 300 ms after a change on `trv14d` and v14. Resets reload it (static). Real EEPROM faults not covered (gap E6) |
| 9 | Stray "10", "144", "Latitude" on the transverter screen | #74, #93, #94 | **confirmed** for 10 and 144 | Constant text in the TRV menu's value column; "Latitude" not reproduced |
| 10 | Icom's firmware already provides for 70 MHz | #5, #23 | **partly** (static) | E1.40 has 4 m TX-edge entries; J1.40 none. His E v8 and v14 widen 6 m to 50–70.5 MHz instead |
| 11 | 70 MHz needs PA and drive currents; shares the 6 m filter; v1 TX with no RF | #7, #8, #54, #97 | **partly** (static) | 6 m and 70 MHz both go through the filter unit's through path; PA and drive tables not found; transmit not tested (gap X5) |
| 12 | No receive from 200 to 400 MHz in hardware | #43, #45 | **partly** (static) | The firmware's RX tables stop at 200 and resume at 400 MHz in every build; hardware not assessable |
| 13 | J differs from E mainly in band ranges and SD settings saving | #3 | **untestable** | Static hint only: settings signatures differ by `-E00`/`-J00`, so cross-loading probably fails |
| 14 | J builds transmit only to 146 MHz | #74, #78, #90 | **partly** (static) | His J TX table allows 118–174 MHz and J v14 accepts `05` to 146.001 MHz, so the stop is not in those tables; keying not tested (gap X5) |
| 15 | The transverter TX delay counts from the end of key debounce | #49 | **untestable** | His delay feeds Icom's own per-band TX-delay logic (static); timing not measured |
| 16 | ICAP decoders stop after hours on VHF | #96 | **untestable** | A run of hours of guest time was too slow to finish; `app_demo.sh ft8long` is there to run it |
| 17 | CI-V returns transverter terms; apps can use CI-V | #5, #94 | **partly** | Reads only (claims 5, 6); no CI-V call in `icap.h`; SAT.app's route not identified |

The IC-9700 claims from the same thread are with the 9700 Emulator session and not recorded here.

## Disagreements and open points

This page is the list. The disagreements between sources are recorded on the page each belongs
to: flash beyond `0x600000` and SQ6EMM's `output_size` in [firmware.md](firmware.md), the stale
notes in [emulator.md](emulator.md), the service manual's stray IC-7610 page in
[hardware.md](hardware.md). Two came out of the tests themselves:

- **"The marker only if a block changed."** icom-emu `machines/ic705/notes/firmware-versions-diff.md`
  §2 read the update routine that way; the emulated update flips the marker every time, and the
  note was corrected (commit `2dc22fc`). BI1BIF's "no marker write" for a matching file is not
  contradicted: his fixture stopped at the digest compare, before the marker step.
- **Restart after an update (resolved).** Icom says the radio restarts; the emulated one at first
  switched itself off (claim 7). That came from reading PWRDS as a power hold, as the IC-705
  session handover of 22 Nov 2026 did. The service manual's block diagram (PDF page 167) draws
  PWRDS into Q81, "POWER LED", and the CPU's regulators are always enabled (MAIN 1/8, PDF page
  40), so the reading is superseded; with the board modelled that way the emulated radio
  restarts by itself (gap F10).
- **Disagreements with Open705 (13 Dec 2026)** are recorded where they belong: the microSD pins
  (resolved 27 Dec 2026 in favour of the schematic, agreeing with Open705), the hub ports, the RTC
  and charger part names, and Open705's clock figures in
  [hardware-reference.md](hardware-reference.md#8-open-questions) and [hardware.md](hardware.md);
  `FB A3`, the sub-CPU and Bluetooth escape ranges and control byte 2 in
  [firmware-implementation.md](firmware-implementation.md#corrections-and-disagreements) and
  [front-panel.md](front-panel.md); IC553 `0x080000` in [firmware.md](firmware.md); the
  FPGA-to-DSP rate in [signal-chain.md](signal-chain.md).
- **Claim 6 changed status.** It was returned as untestable on 22 Nov 2026 and decided later the
  same day, when CI-V over USB reached the emulator. The Hamlib
  commit may describe another release or a real radio's behaviour; only E1.40 in the emulator
  was tried.

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| Each gap | the page and evidence table it comes from in this directory | as there |
| The fourteen claims | the Icom Docs session's web research of 22 Nov 2026, as sent to the 705 Emulator session; the sources named in the table | as stated by those sources |
| Claim results | IC-705 session test results, 22 Nov 2026, claims 1–14 (emulator and static analysis of E1.40; no real radio) | as in the Status column |
| The seventeen forum claims | mikrofale.cafe thread 1296, posts as given in the table (11–22 Nov 2026) | reported by users |
| Forum claim results; gaps E6 and X5; the F11 addition | IC-705 session test results (forum claims), 22 Nov 2026, claims 1–17; icom-emu `machines/ic705/notes/forum-claims.md`, commit `d7ab8c8` on main | as in the Status column (emulator and static; no radio) |
| Emulated update, the marker correction | icom-emu `machines/ic705/notes/firmware-versions-diff.md` §2 (commit `2dc22fc`); tools `machines/ic705/tools/sd_update.sh` and `flash_update_summary.py` (commit `49f6727`); SPIBSC logging, `hw/rza1/spibsc.c` (commit `fb6078b`) | confirmed (emulator) |
| C7–C9: the dropped USB reply, string descriptors and zero-length packets, the WLAN server's start | IC-705 static reading, 705E140, 24 Nov 2026 (relayed by the 705 Emulator session) | confirmed (static), the quirk also (emulator); the questions as stated |
| Claim 6 rerun, the USB fan-in (C1, C5) | icom-emu commits `e3b8028` and `0f011a8`; `machines/ic705/notes/bring-up.md` ("CI-V over USB"); `machines/ic705/tools/civ_check.py` (21/21) | confirmed (emulator, E1.40) |
| Emulated radio switched off after an update (F10, first result) | IC-705 session test results, 22 Nov 2026, claim 7 | superseded |
| Restart after an update; deep standby otherwise; charger-attached off state not modelled (F10, F11) | icom-emu `machines/ic705/notes/bring-up.md` ("POWER key and power-off"), commit `9865d8e` | confirmed (emulator, E1.40) |
| PWRDS is the POWER LED; CPU regulators always enabled; P5_9 BTDET, P5_10 USB_INT (H14) | IC-705 Service Manual Addendum S-15707XZ-C1, block diagram (PDF page 167), MAIN UNIT (1/8) (PDF page 40), MAIN 6/8 (PDF page 45) | confirmed |
| H13 settled: DIAL-A/B/C → PBT/AF-RF-SQL/MULTI (port-8 pairs on the CPU sheet), their encoder parts, and the MAIN DIAL as the EX-3956 unit | IC-705 Service Manual Addendum S-15707XZ-C1, Section 9 wiring diagram (PDF page 37), MAIN 6/8 (PDF page 45), unit parts (PDF page 16) | confirmed (manual) |
| F5 settled: the C5517 boot-mode straps (EM_A[20:15]/GP[26:21]) select SPI serial-flash master boot and the 12.288 MHz CLKIN group | IC-705 Service Manual Addendum S-15707XZ-C1, MAIN 5/8 (PDF page 44); TI TMS320C5517 data sheet SPRS727C, Table 6-33 | confirmed (manual, datasheet) |
| F11 settled; forum claim 1 mechanism revised (charger-attached off state, MAX14656 detect, PWRK IRQ5) | an independent static analysis, 24 Nov 2026 (icom-emu) | confirmed (emulator, E1.40) |
| X1 settled (RF POWER does change from MULTI; the 50 % battery ceiling and the mic-gain/RF-POWER address mix-up) | an independent static analysis, 24 Nov 2026 (icom-emu) | confirmed (emulator) |
| X2 settled (the red dot is the QSO recorder, PTT Auto REC) | an independent static analysis, 24 Nov 2026 (icom-emu) | confirmed (emulator) |
| What Open705 settles or narrows (H1–H3, H8–H11, F5, F6, E1, E2, E5) | Open705 (MIT), va3bpf, `docs/ic705/BOARD.md`, `IO_MAP.md`, `DSP.md`, `DSP_BOOT.md`, `src/`, commit 4fc97be | Open705's claim; not independently checked, except items marked confirmed (radio), measured on a radio by the Open705 project |
| X5 caveat: the USB-TX stall was not reproduced on stock E140, and the state-1 signature traced to low battery; the socket path was not retested | an independent static analysis, 24 Nov 2026 (icom-emu) | the stall stays open |

## Credits

The gaps come from the pages in this directory and their sources. The claims were gathered from
the public work of K7MDL2, iqw1345, the wfview, kappanhang and Hamlib projects, IU2FRL, BI1BIF and
SQ6EMM; listing them here is not an endorsement of the parts that were not confirmed. The forum claims are
the reports of SQ6EMM's users on mikrofale.cafe, about SQ6EMM's (MIT) firmware. The tests are
the 705 Emulator session's (icom-emu, MIT).
