# IC-705 hardware: boards, chips, buses, connectors, clocks and power

The IC-705 packs a four-processor radio onto one large MAIN unit with a handful of satellites:
a DISPLAY unit (LCD, touch, GPS), three small DIAL units for the encoders, a FRONT unit, an RF
unit (preselection, mixer and synthesiser for the bands above 25 MHz), a PA-A unit and a FILTER
unit (transmit low-pass filters), and a CONNECT unit carrying the side-panel jacks. Almost all
the digital design is on the MAIN unit around the RZ/A1H. Two production generations of the
MAIN unit exist, and they differ in one way that matters to firmware: the audio codec. That
change is why later serial numbers cannot go back to firmware 1.24 or earlier.

This page lists what the service manual shows about the boards and parts, and what the firmware
work has added. Which RZ/A1H channel carries which chip is tabulated for all four radios in
[../common/hardware/peripheral-map.md](../common/hardware/peripheral-map.md); this page
summarises the IC-705 column and adds the pins and parts that page does not carry.

Abbreviations: **SM** is Icom, *IC-705 Service Manual Addendum*, S-15707XZ-C1 (May 2021); page
numbers are PDF pages of the held copy, as on the common pages. The schematics appear three
times in it: the MAIN unit for versions #12–#17 on pages 40–47, for #32–#37 on pages 48–55, and an
older set from page 147. **BM** is the *IC-705 Basic Manual*, A7560D-1EX-6, by printed page.

## Versions and boards

Icom identifies each radio by a version number, the first two digits of its serial number
(SM page 1). The May 2021 addendum lists eight:

| Version | Market | Notes |
|---|---|---|
| #12 | USA | 5 MHz (60 m) operation; airband receive |
| #13 | EUR | |
| #16 | THA (IC-705-T) | |
| #17 | UK | added in this addendum |
| #32 | USA-01 | added; later MAIN board |
| #33 | EUR-01 | added; later MAIN board |
| #36 | THA-01 (IC-705-T) | added; later MAIN board |
| #37 | UK-01 | added; later MAIN board |

The Japanese versions (#31 and others) are not in the export addendum. Icom's firmware pages
name #31 (J) alongside #32, #33, #36 and #37 in the downgrade warning.

| Unit | Board numbers in the addendum | Applies to |
|---|---|---|
| MAIN | B-8984G, B-8984H (older set), B-8984I (#12, #13, #16), B-8984J (#12, #13, #16, #17), **B-8984K (#32, #33, #36, #37)** | SM pages 24–29, 150–155 |
| DISPLAY | B-9127E (#12, #13, #16), B-9127F (all eight) | SM pages 19–22 |
| DIAL-A, DIAL-B | B-9152A | SM page 23 |
| DIAL-C | B-9154B | SM page 23 |
| CONNECT | B-9128B | SM page 30 |
| RF | B-9131G | SM page 31 |
| FILTER | B-9132C | SM page 32 |
| PA-A | B-9003G, B-9003H (older), B-9328/B-9328B (#12, #13, #16), B-9328A (all eight) | SM pages 33–36, 159–164 |
| FRONT | (no board number given) | SM page 39 |

**The codec change.** The MAIN unit's sheet 2/8 shows the audio codec as an **AKM AK4951AEN**
for #12–#17 (SM page 41) and a **TI TLV320AIC3105** for #32–#37 (SM page 49). Photographs of
retail boards agree: B-8984F and B-8984H boards carry AK4951s, and a later B-9913A MAIN-A board
carries TLV320AIC3105s (BI1BIF, `IC705_BOARD_MATCH.md`). The codec hangs off the IF DSP, not the
main CPU, so the DSP program has to know which codec it drives. Icom's warning that #32, #33, #36,
#37 and Japanese #31 radios lose audio if taken back to 1.24 or earlier, and the IF-DSP program
change at 1.26, fit a codec change handled in DSP code (**inferred**; see
[firmware.md](firmware.md)). The main CPU's side supports that: in an emulated boot it never
addresses either codec's I²C address (`0x12`, `0x18`), and the updater has no downgrade gate
(IC-705 session test results, 22 Nov 2026, claim 10). Which board number a given Japanese radio
has is not established.

## Main chips

| Ref | Part | Role | Sheet (SM page) | Confidence |
|---|---|---|---|---|
| IC701 | Renesas R7S721001VCBG (RZ/A1H) | main CPU | MAIN 6/8 (45) | confirmed |
| IC704 | ISSI IS25LP128F, 16 MiB QSPI NOR | boot flash, XIP at `0x18000000` | MAIN 6/8 (45) | confirmed |
| IC705, IC706 | Giantec GT24C1024, 128 KiB I²C EEPROM each | settings and calibration | MAIN 6/8 (45) | confirmed |
| IC751 | Epson RX8130CE | real-time clock, I²C `0x32` | MAIN 6/8 (45) | confirmed (Open705's notes say RX-8803; see "Disagreements") |
| BT751 | ML414HIV01E | rechargeable lithium cell, most likely the RTC backup | mechanical parts (15) | part confirmed; role inferred |
| IC753 | tri-axis accelerometer | (use not traced) | MAIN (45), block diagram (167) | present |
| IC521 | Intel Cyclone 10 LP 10CL025 | FPGA | MAIN 4/8 (43) | confirmed |
| IC553 | ISSI IS25LP016D, 2 MiB | FPGA bitstream and DSP images | MAIN 4/8 (43) | confirmed |
| IC202 | Analog Devices ADSP-21478 (SHARC) | IF DSP | MAIN 2/8 (41) | confirmed |
| — | AK4951AEN or TLV320AIC3105 | audio codec on the IF DSP | MAIN 2/8 (41, 49) | confirmed |
| IC602 | TI TMS320C5517 | DV (D-STAR) DSP | MAIN 5/8 (44) | confirmed |
| IC901 | ST STM32L051R8H6 (Cortex-M0+, 64 KiB flash, 8 KiB RAM) | sub CPU | MAIN 7/8 (46) | confirmed |
| IC1221 | TI TUSB2046 | USB hub | MAIN 8/8 (47) | confirmed |
| IC1191 | TI PCM2901E | USB audio codec (analog in and out) | MAIN 8/8 (47) | confirmed |
| — | MAX14656 | USB charger detection, I²C `0x35` | MAIN 8/8 (47) | confirmed |
| — | TI BQ25703A | battery charger, I²C `0x6b` | PA-A unit (62) | confirmed (Open705's driver says BQ25713; see "Disagreements") |
| IC1101 | TI CC3120MOD | WLAN, with its own 4 MiB flash | MAIN 8/8 (47) | confirmed |
| EP1101 | AH316M245001 | 2.4 GHz chip antenna for the WLAN module | mechanical parts (15) | part confirmed; role inferred |
| IC1131 | Hosiden HRM1016 (CSR8670 inside) | Bluetooth; runs the whole Bluetooth stack itself, controlled by the main CPU over SCIF4 | MAIN 8/8 (47) | confirmed |
| IC181 | GSU-141A (Sony CXD56xx command set) | GPS module, under a shield on the DISPLAY unit | DISPLAY (38), inside view (98) | confirmed (manual) |
| DS1 | M9-2367TXW-1 | 4.3-inch 480×272 TFT | mechanical parts (16) | confirmed |
| IC41 | UC6528XBNQ4G | resistive touch controller (TSC2046-compatible) | DISPLAY (38) | confirmed (manual); earlier editions of this page gave it as IC181, which is the GPS module |
| — | TPS61160 | backlight driver | DISPLAY (38) | confirmed |
| X411 | 64.512 MHz TCXO | reference for the ADC, DAC, FPGA and synthesiser | MAIN 3/8 (42), block diagram (167) | confirmed |
| — | not named | receive ADC, transmit DAC | MAIN 3/8 (42, 50): drawn as empty "RX ADC BLOCK" and "TX DAC BLOCK" boxes | **unknown** |

The ADC and DAC are the one gap in the parts picture, and it is deliberate on Icom's part: both
copies of MAIN 3/8 draw the converter blocks as labelled empty rectangles, with only the
connections to the RF switches, the TCXO buffers and the FPGA shown. See
[signal-chain.md](signal-chain.md) for what the surrounding circuitry implies.

The IC-705 has **no external SDRAM**: no memory part appears on the CPU sheet, and the firmware
runs entirely in the RZ/A1H's 10 MiB of on-chip RAM, as the IC-7300 does (see
[../common/hardware/rza1h.md](../common/hardware/rza1h.md)).

## Buses at a glance

The full per-channel table, with DMA channels and timers, is in
[../common/hardware/peripheral-map.md](../common/hardware/peripheral-map.md). In one line each:

| RZ/A1H channel | IC-705 peer |
|---|---|
| SPIBSC0 | boot flash IC704 (XIP) |
| RSPI0 | DV DSP (45-byte frames by DMA) |
| RSPI1 | CC3120 WLAN host interface, TI SimpleLink over SPI (below) |
| RSPI2 | the CC3120 module's own flash port, used only by the updater |
| RSPI3 | IF DSP/FPGA command words |
| RSPI4 | IC553, read while the FPGA and IF DSP take their images off the same wires |
| SCIF2 | GPS receiver |
| SCIF3 | sub CPU, clock-synchronous |
| SCIF4 | Bluetooth module (a vendor control protocol in CI-V framing, programmed `BRR = 25` at P1φ = 64 MHz, i.e. **76,923 baud** 8N1, **confirmed (static)**; not yet measured on the wire; see "Disagreements") |
| SCIF0 | unused: no init and no callers, only a channel-table entry; its candidate pads are muxed to RSPI0, GPIO or the LCD |
| SCIF1 | external antenna-tuner (AH-705) serial link on the [TUNER] jack: P4_12 TxD1 (`ESTA`), P4_13 RxD1 (`EKEY`), 1200 8N1, a CI-V-like frame set; initialised on demand, never at boot; see [hardware-reference.md](hardware-reference.md#5-interface-hardware) |
| SCIF5 | a DV-check diagnostic output through the microSD socket pins (SCK5 P11_9, TxD5 P11_10), clock-synchronous, ~4.8 kbit/s, transmit only; enabled only on the `SX-4075 DV Check` identifier; see [hardware-reference.md](hardware-reference.md#5-interface-hardware) |
| RIIC0 | the two EEPROMs (also bit-banged on the same pins) |
| RIIC1 | RTC, charger, charger detect |
| SSIF0/3/5 | receive audio, decoder audio and band scope, WLAN audio (48 kHz) |
| SDHI0 | microSD |
| USB0 | USB function behind the hub (base `0xE8010000`, USBI0 = GIC 73, programmed I/O only): two CDC-ACM functions, A = CI-V (bulk EP1 OUT / EP2 IN), B = data; enumerates as VID `0C26` PID `0036`, full speed; see [civ.md](civ.md) |
| VDC5 | the LCD |

### The WLAN module and TI SimpleLink

The CC3120MOD (IC1101) is a network processor: it runs the Wi-Fi and IP stacks itself, and the
main CPU drives it over **RSPI1** with TI's **SimpleLink** host driver, linked into the main image
with Icom's glue around it (705E140: the driver at roughly `0x2024e000`–`0x2025a000`, a WLAN
manager at `0x20115e00`–`0x20117100` that queues commands to a host task). What the firmware does,
read statically from 705E140 and partly run against a stand-in module in the emulator (IC-705
static reading, 705E140, 24 Nov 2026, relayed by the 705 Emulator session):

| Item | IC-705 | Evidence |
|---|---|---|
| Bus | RSPI1 master on P4_4–P4_7 (`WI_SCK`, `WI_SS`, `WI_MOSI`, `WI_MISO`): 8-bit words, SPI mode 0, MSB first, chip select from the RSPI's own SSL line; transfers up to 8 bytes by programmed I/O, longer ones by DMA | confirmed (static; pins from the service manual) |
| Clock | bit-rate register 1, which gives 16 MHz at P1φ = 64 MHz (earlier editions gave about 16.7 MHz, from an assumed 66.67 MHz P1φ; the 64 MHz figure is settled in [hardware-reference.md](hardware-reference.md)); TI allow up to 20 MHz | inferred (rate computed, not measured) |
| Handshake | `WI_IRQ` on P2_5, registered as GIC 445 (TINT29), edge-triggered; nHIB on P2_1 wakes and hibernates the module (`sl_DeviceEnable`/`Disable`); P2_0 switches its supply and P2_4 is its reset | confirmed (static); P2_0/P2_4 roles from the service manual |
| Framing | TI's SimpleLink SPI protocol: the host's short sync word and a 4-byte opcode-and-length header; the module answers after its interrupt, behind its own sync word, with an 8-byte header whose transmit-pool count is the host's flow-control credit | confirmed (static) against TI's published host driver; seen in the emulator |
| Start | `sl_Start` raises nHIB and waits for the module's INIT_COMPLETE; the firmware loops until the module reports station role, then sets country code, network configuration, internal services and policies, and restarts it | confirmed (emulator, against a stand-in) |
| Version check | the module's firmware, PHY and NWP versions are compared with a table (`0x20116b58`); 705E140 expects FW 2.0.0.0, PHY 2.2.0.7, NWP 3.17.0.4 (releases up to 1.12: PHY 2.2.0.6, NWP 3.11.1.0), the same 12 bytes the `.dat` header carries. A mismatch shows "WLAN firmware is wrong version" | confirmed (static + emulator) |
| A module that does not answer | the WLAN manager stays busy for ever, and Save Setting and power-off then hang | confirmed (emulator) |
| Station and access-point set-up, sockets | through SimpleLink's own calls (connect, network configuration, socket, bind, select, recvfrom, sendto); never exercised, because the emulator's module never connects | confirmed (static) only |

**The network server** runs on top. It starts only when two things are true: the module has
reported an IP address, and **Network Control** is on. Then one UDP task binds the Control,
Serial and Audio ports from the settings (defaults 50001–50003, each "valid after restart"),
serves at most **two clients**, and answers a client's first "are you there" with a fresh random
32-bit radio ID. The serial port's handler checks for CI-V frames inside the RS-BA1 serial
packets. The other sockets are now identified (the 705 Emulator session's reading of 705E140,
27 Dec 2026, **confirmed (static)**):

- **UDP 12302** is the **SimpleLink driver's own** `select`-wake-up socket (`0x20257f18`), used to
  break the driver out of a blocking `select` with 4-byte wake-ups; it is not a client-facing
  listener.
- **UDP 137** is a **NetBIOS name service** (task `0x201f2f2c`): it answers only a type-`0020` name
  query, with a 62-byte reply built at `0x201f2e80`. (This settles the earlier "probably NetBIOS,
  inferred".)
- **TCP 60000** has an accept task (`0x201f3ff0`) that reads an 8-byte header and sends no reply to
  a bare probe, so its protocol is **[open]**.

An NTP client (UDP 123) also exists. The RS-BA1 protocol itself is on
[../common/civ/rs-ba1.md](../common/civ/rs-ba1.md).

**Access-point mode uses the same path** (**confirmed (emulator)**, 27 Dec 2026): once the
module is set to AP with a static address and reports an IPv4 address, the firmware opens the
same sockets — UDP 50001/50003/50002 with Network Control on, plus 12302, TCP 60000 and
UDP 137 — and then polls them every 200 ms; without the "IPv4 acquired" event it just loops on
module restarts. **The server start thus depends only on an IPv4 address and Network Control,
not on which mode brought the address up.** (Station mode is exercised client-to-radio end to
end; AP mode is confirmed to the socket-open point.)

**IP-address byte order** (**confirmed (emulator)**, 27 Dec 2026): the module's fields are
little-endian except socket ports, which are big-endian. The firmware takes an IPv4 address as a
u32 (`a.b.c.d` = `a<<24 | b<<16 | c<<8 | d`), which therefore appears low byte first on the
wire — 192.168.50.23 as `17 32 a8 c0`.

Still unknown: the real module's interrupt timing, and several WLAN-manager commands.

### Pins not on the common pages

The common pages list the GPIO pins the firmware depends on. These are the remaining IC-705 pin
assignments known from the service manual's CPU sheet (MAIN 6/8, SM page 45) and the firmware:

| Pin | Net | What it does | Confidence |
|---|---|---|---|
| P1_8 (AN0) | PHOTOL | an analogue light-sensor input, probably for the backlight | net confirmed; use inferred |
| P1_9 (AN1) | IDL (`IDL_` at the CPU; `IDP` at the MAIN 7/8 connector, via R821 1 kΩ) | drain-current sense: the Id meter (512 counts read 2.35 A) | confirmed (emulator); net confirmed (manual) |
| P1_10 (AN2) | FORL | forward power, sampled only while transmitting | confirmed (emulator) |
| P1_11 (AN3) | REFL | reflected power, for SWR | confirmed (emulator) |
| AN4 (ADC E) | [KEY] jack tip | the CW key's DOT contact: `0x2008de40` reads ≤ 372 as grounded, ≥ 920 as released | confirmed (emulator; SM jack table) |
| AN5 (ADC F) | [KEY] jack ring | the CW key's DASH contact, decoded alongside DOT by `0x2008de40` | confirmed (emulator; SM jack table) |
| AN6 (ADC G) | MUDL (`MUDL_` at the CPU, P1_14) | the HM-243 speaker-microphone's key ladder, a different channel, decoded at `0x2008dc10` | role confirmed (emulator); net confirmed (manual), MAIN 6/8 |
| AN7 (ADC H) | BTVIN (`BTVIN_` at the CPU, P1_15) | battery voltage, graded 0 (below 534 counts), 1 (below 651) or 2; on battery the radio transmits only at grade 2 | role confirmed (emulator); net confirmed (manual), MAIN 6/8 |
| P3_8 | — | DV DSP "data waiting" | confirmed (emulator) |
| P11_3 | SDPWS | microSD slot power: drives Q801/Q802 to make the slot's 3.3 V (high = powered) | confirmed (manual), MAIN 6/8 (SM page 45) |
| P11_4 | SD_CD | card detect (22 Ω series, 47 kΩ pull-up to the slot supply; low = card in) | confirmed (manual) |
| P11_5 | — | no net: a 100 kΩ pull-down holds the SDHI0 SD_WP function low | net none (manual); SD_WP use inferred |
| P11_6–P11_11 | SD_D1, SD_D0, SD_CLK, SD_CMD, SD_D3, SD_D2 | SDHI0 data and command, each through 22 Ω | confirmed (manual) |
| P11_12–P11_15 | LCD_DE, LCD_HS, LCD_VS, LCD_CLK | the LCD's data-enable and sync/clock lines | confirmed (manual) |

The AN numbering follows the RZ/A1H pin table (AN0–AN7 on P1_8–P1_15); the IC-705 emulator
calls the last four "ADC E–H" by channel.

## Connectors

Side panel (BM p. 2-3):

| Jack | Use |
|---|---|
| [ANT] | 50 Ω BNC (J1, BNC-R4066, on the chassis) |
| [DC 13.8 V] | external supply; 10 W output |
| [microUSB] | USB 2.0 type B: PC (two virtual COM ports, USB audio) and USB power/charging. Behind the TUSB2046 hub the COM ports are the CPU's own USB0 (one composite device, two CDC-ACM functions) and the audio is the PCM2901E, a separate USB device; see [civ.md](civ.md) |
| [SP/MIC] | speaker-microphone or headset |
| [KEY] | 3.5 mm stereo: straight key, paddle, external keyer or keypad. Its DOT (tip) and DASH (ring) contacts reach the CPU as analogue inputs AN4/AN5, not as digital lines; KEY TYPE (Straight 0 / Bug 1 / Paddle 2) is at `0x2005fc30` |
| [SEND/ALC] | transmit control and ALC to non-Icom amplifiers |
| [TUNER] | 3.5 mm stereo control cable to an external tuner (the AH-705) |

The 3.5 mm jacks for [SEND/ALC], [TUNER] and [KEY] are on the CONNECT unit (three HSJ4456
sockets) beside its USB and DC connectors (SM page 16). **P1_6 TCON and P4_13 EKEY both serve the
[TUNER] jack, not [KEY]** (**confirmed**). The service manual's jack table names the [TUNER] pins
"Start" and "Key" as the external antenna-tuner control signals; on the MAIN unit the tuner's
START/KEY pass through IC161 (SN74LVC3G04 inverters) to TCON and EKEY. The firmware fits: the
plug-detect state machine at `0x2010b3dc` checks TCON then EKEY and runs an external-tuner keying
sequence (`0x2010ba2c` → `0x2010cdc8`), it does not key CW. The CW key is on the [KEY] jack's
analogue contacts AN4/AN5 (see the ADC table above). The tuner control itself is a serial link, not
plain GPIO keying: P4_12 (`ESTA`) and P4_13 (`EKEY`) are muxed on demand to **SCIF1** TxD1/RxD1 and
carry a 1200 8N1 CI-V-like protocol to the AH-705 ([inferred]; see
[hardware-reference.md](hardware-reference.md#5-interface-hardware)). This corrects earlier versions of this page,
which named P4_13 EKEY as the key jack and P1_6 TCON only "probably" the tuner line; see
"Disagreements".

Inside, the MAIN unit carries (SM page 15): four FFC sockets to the other units (J51, J71, J81
40-way, J52 14-way), the microSD socket J831, five miniature coaxial receptacles for the RF
paths, and **six 10-way FFC sockets (J201, J551, J552, J601, J701, J901)** (10FLT-SM2-TB; the
manual gives no pitch for them, and the "0.5 mm" quoted in earlier editions of this page is not
stated anywhere in the service manual). Their connectors appear on no schematic page, but the
debug nets and pull resistors that would land on them are on the block sheets (SM pages 41, 43,
44, 45, 46) and sit beside the sockets on the board layout (SM page 150); see "Debug access"
below.

## Clocks

| Source | Frequency | Feeds | Evidence |
|---|---|---|---|
| X701 | 48 MHz crystal | RZ/A1H (USB_X1); P0φ 32 MHz, RTOS tick on MTU2 ch4 | SM page 45; [../common/hardware/rza1h.md](../common/hardware/rza1h.md) |
| X411 | 64.512 MHz TCXO | buffered four ways: DACCLK (IC413), the FPGA (IC412), the ADC (IC414, IC416), and REF_CLK to the RF unit's PLL (IC415 and a low-pass filter) | block diagram, SM page 167 |
| REFV | control voltage | trims X411 through buffer IC781; this is what the user's "REF Adjust" setting moves. P8_14 in function 6 drives it as the PWM timer's **PWM1G** output (correcting Open705's "PWM2G"); the user value is a 0–511 trim at EEPROM `0x39330`, seeded on reset from the factory REF OSC word at `0x3fe18`. A fixed GPIO level put Open705's radio −9 or +6 ppm off (measured on a radio by the Open705 project) | SM page 167; BM p. 8-7; the 705 Emulator session's reading of 705E140, 27 Dec 2026 (channel and EEPROM values); Open705 (MIT), va3bpf for the ppm effect |
| X1191 | 12.00 MHz | PCM2901E USB codec | SM page 167 |
| X1221 | 6.00 MHz | TUSB2046 hub | SM page 167 |
| RTC | (internal to the RX8130CE) | 1 Hz update interrupt on P8_2 (IRQ0); the firmware keeps time from it | icom-emu `machines/ic705/notes/apps.md` |

The single TCXO is the radio's frequency standard: the converters, the FPGA's processing clock
and the RF unit's local oscillator all derive from it, so one "REF Adjust" value calibrates every
band at once.

## Power

| Item | What is known | Evidence |
|---|---|---|
| Supplies | 13.8 V DC on [DC 13.8 V]; 7.4 V Li-ion pack (BP-272); USB power on [microUSB] | BM p. 2-3; SM page 3 |
| Output | 0.1–10 W on external DC, 0.1–5 W on the battery (AM: a quarter of those) | SM page 3 |
| How the firmware decides | the sub CPU's ninth packed reading (power-source sense, bytes 47/48, `0x203e1dd2`): 528 or more means external DC, 484 or less battery; on battery RF POWER 100 % is 5 W | icom-emu `machines/ic705/notes/bring-up.md` ("Power source") |
| Charger | BQ25703A set up for a 2-cell pack: maximum charge voltage 8.384 V, minimum system voltage 6.144 V. Its ADC is read at `0x2001a194`: ICHG at registers `0x28`/`0x29` (64 mA/LSB), VBAT/VSYS at `0x2c`/`0x2d` | the same, gate 6; an independent static analysis, 24 Nov 2026 (icom-emu) |
| Charger detection | MAX14656 on I²C `0x35`, read at `0x2001a344`: a settled DCP result (charger class 3) tells the firmware a charger is present | SM page 47; the same static analysis |
| CPU supplies | never switched: IC1 (TPS62110) has EN tied to VCC and IC2/IC3 (ADP2370) to their inputs, so the main and sub CPUs run whenever a battery or DC is present. The firmware switches only PWRS, the radio's 5 V and 3.3 V rails (IC31, IC351) | SM page 40 (MAIN 1/8) |
| POWER LED | PWRDS (P10_3) drives Q81, "POWER LED"; STBYDS drives Q82 (standby LED), BATTDS (P10_5) drives Q111, the CHARGE LED, from the firmware's `0x200613c0` (PSR10 bit 5) | SM page 167 (block diagram); an independent static analysis, 24 Nov 2026 (icom-emu) |
| Power key and switching off | PWRK on P8_7, active low; it is read at PPR8 (`0xfcfe3220`) bit 7, but only with the input buffer enabled — PIBC8 (`0xfcfe7020`) bit 7 must be set first or the pin reads 0, which looks like a held key (**confirmed (emulator)**, 26 Dec 2026). Switching off (E1.40, `0x20078644`) records which wake sources are already low (DCIN P7_8, VBUS P3_9, and P5_9; see "Disagreements"), puts the LED out and shuts the subsystems down, then enters deep standby, woken by PWRK. If a wake source is already low, or an update has asked for a restart, it pulses SCRES (P10_7, the sub CPU's reset) and resets by watchdog instead; the next boot either services the wake reason and stays off, or starts normally | icom-emu `machines/ic705/notes/bring-up.md` ("POWER key and power-off"), commit `9865d8e` |
| Charging while switched off | with a charger present the firmware stays in an off-state charge monitor rather than taking the watchdog branch: the MAX14656 detection at `0x2001a344` (a settled DCP → class 3) keeps it there, and PWRK (`P8_7`) is also IRQ5, so off-state code at `0x20079674` installs a handler (`0x200795f4`) on GIC 37 that polls for a held press to leave the charge-only state. The LCD stays black and the CHARGE LED is lit while charging; a held POWER switches the radio on | an independent static analysis, 24 Nov 2026 (icom-emu), confirmed in the emulator |
| Wake cause | DSFR `0xfcff1808`; `0x8400` is a POWER-key wake | [../common/hardware/rza1h.md](../common/hardware/rza1h.md) |
| Protection | over-voltage and reverse-connection protection on the DC input; a reverse-power protector on the HF transmit path | block diagram, SM page 166 |

Three releases (J1.10, 1.11, 1.12) retuned the battery and charger thresholds, and 1.27 added an
All Reset reachable without the POWER key; see [firmware.md](firmware.md).

## Debug access

The CPU sheet carries the JTAG nets (MTCK, MTMS, MTDI, MTDO, MTRST, plus RES) but they end at
resistors R728–R730 (R728, a 10 kΩ array, pulls MTDI, MTDO and MTMS up; R729, 100 kΩ, and R730, 10
kΩ, pull MTRST and MTCK down; R727 is NMI's pull-up); no connector is drawn for them on any page.
The sub CPU has SWDIO, SWCLK, BOOT0 and a SUBTXD/SUBRXD UART; the FPGA has its JTAG nets. No serial
console is known. The six undrawn 10-way sockets are the candidates, and each now rests on more
than its number: every debug interface ends in pull resistors with no connector drawn, and on the
board layout (SM page 150) those resistors sit beside one socket. That ties **J701** to the
RZ/A1H's JTAG (R728–R730), **J901** to the STM32's SWD/UART/BOOT0 (R910–R914), **J601** to the
C5517's JTAG (R647–R649) and **J551** to the FPGA's JTAG buffered through IC551/IC552 (R551–R556)
— all strong; **J552** to a programming header for the IC553 config flash and **J201** to the
SHARC's JTAG are weaker (**inferred**). On the amended B-8984I/J/K boards (SM pages 24, 26, 28)
these footprints are bare pads with no refdes, so later production may leave them unfitted
(**inferred**). The boot-mode straps R701, R702, R707, R708 and R709 are all fitted and now read
from MAIN 6/8: MD_BOOT2/1/0 = 1/0/1 and MD_CLK/MD_CLKS = 1/0, i.e. boot mode 3 (serial flash,
IC704) and clock mode 1 with the spread-spectrum generator off (**confirmed (manual)**, SM page 45;
the mode decode **inferred** from the RZ/A1H tables). The eSD boot pins (P4_10–P4_15) are
already used for Bluetooth control, EKEY and the GPS, so boot mode 4 is not available without
rewiring. All of this is set out, with the other radios, in
[../common/hardware/debug-access.md](../common/hardware/debug-access.md).

## Disagreements and open points

- **The WLAN module in the emulator (updated).** The SimpleLink framing, start, stop and version
  check run against icom-emu's stand-in (`cc3120.c`). Earlier versions of this page said no
  network, socket or RS-BA1 session had been run; since then, with the model bridged to the host,
  a full RS-BA1 session (log-in, a CI-V round trip, audio) completes, so those are **confirmed
  (emulator)**; the rest above the version check is still static reading only. See
  [emulator.md](emulator.md) and [../common/civ/rs-ba1.md](../common/civ/rs-ba1.md).
- **The Bluetooth baud rate (corrected 8 Dec 2026).** Earlier editions gave SCIF4 as 38,400
  baud, which assumed a 32 MHz P1φ. The firmware programs `BRR = 25` at the stock 64 MHz P1φ, which
  is 76,923 baud ([hardware-reference.md](hardware-reference.md)).
- **The JTAG resistors (corrected 23 Nov 2026).** This page used to say the JTAG nets end at
  R727–R730. Rendered, MAIN 6/8 (PDF page 45) shows R727 as the 10 kΩ pull-up on NMI; the JTAG
  nets end at R728–R730.
- **The ADC and DAC parts** are not in the service manual (empty blocks on MAIN 3/8). Settling
  them needs a board photograph or the part markings.
- **Page 2 of the held service manual is the IC-7610's.** The addendum's second PDF page is the
  IC-7610 service manual's introduction page (it names the IC-7610 and its #12/#13/#18 versions).
  It is a mistake in the PDF as held, not a fact about the IC-705; specifications start on page 3.
- **"128 MB FLASH MEMORY".** The board view (SM page 100) calls IC704 "128 MB". The part is
  128 Mbit, 16 MiB; see [../common/hardware/flash-eeprom.md](../common/hardware/flash-eeprom.md).
- **The RTC "not yet seen".** An early line of `machines/ic705/notes/bring-up.md` (board map)
  says so; the same note's gate 7 and `apps.md` show it on RIIC1 at `0x32`. The board-map line is
  stale.
- **Board numbers and Japanese radios.** The addendum covers export versions only. Which MAIN
  board a #31 (or later Japanese) radio has, and whether B-9913A is a successor of B-8984K, is not
  known.
- **The GPS part.** "CXD5603GF-class" rests on the command set: the image's command table holds
  Sony's commands (`@GSOP`, `@ABPT 60`, `@GSBA`, `@ABUP`, `@AEPS`, `@BSSL`, `@GNS` and others) and
  expects "[CMD] Done" replies, and in the emulator the firmware sends `@GNS 0x09` (GPS and QZSS
  L1-C/A). There is no `@VER`: the version query is `@GVI`, and Icom's "13196" is not in the image,
  so it is whatever the module replies and cannot be checked without one (IC-705 session test
  results, 22 Nov 2026, claim 13). The exact chip stays inferred.
- **PWRDS as a power hold (superseded).** The IC-705 session handover of 22 Nov 2026, and earlier
  versions of this page, said PWRK switches the supply on in hardware, the loader holds it on by
  driving PWRDS high, and power-off drops PWRDS. The block diagram (SM page 167) draws PWRDS
  into Q81, "POWER LED", and MAIN 1/8 (SM page 40) has no switch on the CPU's supplies. The
  loader lights the LED once the key has stayed down long enough, which is what made PWRDS look
  like a latch. With that model removed the emulated radio restarts by itself after an update,
  as Icom says (icom-emu commit `9865d8e`).
- **P5_9: BTDET, not USB_INT (resolved).** The emulator notes named the switch-off sequence's third
  wake source "USB_INT (P5_9)". The CPU sheet (SM page 45) labels P5_9 BTDET and P5_10 USB_INT, and
  firmware study of 705E140 treats P5_9 as a power-source detector: it is **BTDET** (battery detect),
  confirmed (manual + static). This closes [open-questions.md](open-questions.md) H14 (8 Dec 2026).
- **P4_13 EKEY: the [KEY] jack or the tuner (resolved).** Earlier versions of this page named
  P4_13 EKEY as the [KEY] jack ("confirmed", from the block diagram) and P1_6 TCON "probably" the
  tuner control line. An independent static analysis, 24 Nov 2026 (icom-emu), traced EKEY/TCON to an external-tuner keying sequence
  (`0x2010b3dc`, `0x2010ba2c` → `0x2010cdc8`) that does not key CW, and found the CW key on the
  analogue inputs AN4 (DOT) and AN5 (DASH), decoded by `0x2008de40`. The 705 Emulator session
  adjudicated it with the service manual (24 Nov 2026): the SM jack table names the [TUNER] pins
  "Start" and "Key" as external antenna-tuner control signals, and on the MAIN unit the tuner's
  START/KEY pass through IC161 (SN74LVC3G04 inverters) to TCON and EKEY. So **both P1_6 TCON and
  P4_13 EKEY serve [TUNER]** (both now confirmed), and the [KEY] jack's contacts reach the CPU as
  AN4/AN5. The old net-name reading of "EKEY = [KEY] jack" was our inference, not the manual, and
  is wrong.
- **PHOTOL, the accelerometer, EP2.** What the light sensor and accelerometer are used for has
  not been traced. The FRONT unit's EP2 (GNBA-960A, SM page 16) is unidentified.
- **Open705's readings (recorded 13 Dec 2026).** Open705 (va3bpf, MIT; commit 4fc97be) read the
  same service manual and worked on a real radio. Where it differs from this page, both sides are
  kept (source: Open705 (MIT), va3bpf, `docs/ic705/IO_MAP.md`, `docs/card.md`,
  `src/drivers/charger.c`, `hook/hook.c`, commit 4fc97be):
  - *microSD pins (resolved 27 Dec 2026).* A fresh label-by-label transcription of MAIN 6/8
    (SM page 45, cross-read against the #32–#37 copy at SM page 53 and the original sheet at
    SM page 175) confirms Open705's reading: P11_3 `SDPWS`, P11_4 `SD_CD`, P11_5 no net (a 100 kΩ
    pull-down holding the `SD_WP` function low — inferred), P11_6–P11_11 the data/clock/command
    lines and P11_12–P11_15 the LCD's DE/HS/VS/CLK. The earlier P11_4 `SDPWS` / P11_5 `SD_CD`
    reading (data from P11_7) was one pin high: on the sheet the net labels sit above their wire
    and the pin labels on it, so pairing each net with its nearest pin shifted every SD line up by
    one. The table above is corrected to the schematic. Open705's radio measurement agrees — P11_3
    high powers the slot and P11_4 reads low only with a card in (5 of 5, against 0 of 5)
    (**confirmed (radio)**, measured on a radio by the Open705 project).
  - *RTC and charger parts.* Open705 calls them an RX-8803 and a BQ25713; the service manual's
    parts lists give RX8130CE and BQ25703A, which this page keeps (**confirmed (manual)**).
  - *USB hub ports.* Open705 reads SM page 47 (its p87) as port 2 to the CPU's USB0 and port 4
    to the PCM2901; [hardware-reference.md](hardware-reference.md#5-interface-hardware) has port 4
    and port 1. Not measured by either.
  - *Agreements.* Open705's pins for the LEDs, POWER, PTT, encoders, touch, EEPROMs, sub-CPU link,
    DSP and FPGA control, WLAN and Bluetooth match this page and
    [hardware-reference.md](hardware-reference.md); its MAX14656 reading agrees with the charger
    detection above; its charger settings (8.384 V, two cells) agree; its GPS module is the
    GSU-141A IC181, with a CXD5603-style command set and no 1PPS path ([SM]).
- **The seventh sub-CPU reading** (the one that greys the TX icon when ≤ 6 or ≥ 983) is a sensor
  of unknown identity. The PA-A unit has a heat sensor (THMP, SM page 166), and an open/short test
  on a thermistor would look exactly like those limits; that is a guess (see
  [open-questions.md](open-questions.md)).

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| Version list, serial prefixes | SM page 1 | confirmed |
| Board numbers and their versions | SM pages 19–36 (board layouts), 147–164 (older set) | confirmed |
| AK4951AEN on #12–#17, TLV320AIC3105 on #32–#37 | SM pages 41, 49 | confirmed |
| Retail boards B-8984F/H with AK4951, B-9913A with TLV320AIC3105 | BI1BIF, `docs/IC705_BOARD_MATCH.md` (photographs) | confirmed by BI1BIF |
| Part numbers of the chips | SM pages 38, 41–47, 62; mechanical parts pages 15–16 | confirmed |
| ADC and DAC drawn as empty blocks | SM pages 42, 50 (MAIN 3/8), 167 (block diagram) | confirmed |
| CC3120MOD 4 MiB flash | TI CC3120MOD datasheet as cited by BI1BIF `docs/HARDWARE.md` (datasheet not held; see SOURCES.md) | confirmed (secondary) |
| HRM1016 built on CSR8670 | Hosiden HRM1016 FCC installation manual and internal photographs (FCC ID VIYHRM1016) | confirmed |
| Bluetooth stack in the module, host control over SCIF4 | IC-705 session test results, 22 Nov 2026, claim 1 | confirmed (static and emulator) |
| GPS commands are Sony's (`@GSOP`, `@GNS`, `@GVI` …, replies "[CMD] Done"); no `@VER`; 13196 not in the image | IC-705 session test results, 22 Nov 2026, claim 13 | confirmed (static and emulator); exact part inferred |
| Main CPU does not address `0x12` or `0x18` on I²C during a 40 s emulated boot (only `0x50`–`0x53` on RIIC0; `0x32`, `0x35`, `0x6B` on RIIC1) | IC-705 session test results, 22 Nov 2026, claim 10 | confirmed (emulator, boot only); that it never does so is inferred |
| Channel map | [../common/hardware/peripheral-map.md](../common/hardware/peripheral-map.md) and its evidence | as there |
| PHOTOL, IDL, FORL, REFL on P1_8–P1_11 | SM page 45 (`pdftotext -bbox` alignment); icom-emu `machines/ic705/notes/bring-up.md` ("Transmit", "Meters") | confirmed |
| ADC E–H roles and thresholds | `bring-up.md` ("Inputs that must idle correctly", "Transmit") | confirmed (emulator) |
| [KEY] jack CW contacts on AN4 (DOT) / AN5 (DASH), decoded `0x2008de40`, KEY TYPE `0x2005fc30`; the HM-243 mic key ladder on AN6 (ADC G), `0x2008dc10`; P1_6 TCON and P4_13 EKEY both serve [TUNER], via IC161 | an independent static analysis, 24 Nov 2026 (icom-emu), adjudicated against the IC-705 service manual by the 705 Emulator session, 24 Nov 2026 | confirmed (emulator; SM jack table) |
| Charger-attached off state; MAX14656 detect `0x2001a344`; PWRK IRQ5 `0x20079674`/`0x200795f4` on GIC 37; BQ25703A ADC `0x2001a194`; CHARGE LED BATTDS `P10_5` via `0x200613c0` | an independent static analysis, 24 Nov 2026 (icom-emu) | confirmed (emulator) |
| SD pins: P11_3 `SDPWS`, P11_4 `SD_CD`, P11_5 `SD_WP` (held low), P11_6–P11_11 data, P11_12–P11_15 LCD | MAIN 6/8 (SM pages 45, 53, 175), label-by-label transcription | confirmed (manual) |
| Side-panel jacks | BM p. 2-3 | confirmed |
| USB0 enumeration (VID, PID, two CDC-ACM functions, endpoints) | icom-emu `machines/ic705/notes/bring-up.md` ("CI-V over USB"), commit `e3b8028` | confirmed (emulator, E1.40) |
| Internal connectors, BT751, EP1101 | SM pages 15–16 | confirmed (parts); roles inferred |
| TCXO 64.512 MHz and its four outputs; REFV | SM page 167 | confirmed |
| REF Adjust trims the TCXO | BM p. 8-7 ("adjusts the internal reference frequency") with the REFV net | inferred |
| Power limits | SM page 3 | confirmed |
| CPU regulators always enabled; firmware switches PWRS only | SM page 40 (MAIN 1/8) | confirmed |
| PWRDS → Q81 POWER LED; STBYDS → Q82; BATTDS → Q111 | SM page 167 | confirmed |
| DCIN P7_8, VBUS P3_9, SCRES P10_7, PWRDS P10_3; P5_9 BTDET, P5_10 USB_INT | SM page 45, rendered | confirmed (wiring) |
| Switch-off: deep standby, or SCRES pulse and watchdog reset; restart after an update | icom-emu `machines/ic705/notes/bring-up.md` ("POWER key and power-off"), commit `9865d8e` | confirmed (emulator, E1.40) |
| PWRDS as a power hold | IC-705 session handover, 22 Nov 2026, §1 | superseded |
| DC/battery decision, charger settings | `bring-up.md` (gate 6, "Power source") | confirmed (emulator) |
| No external SDRAM | CPU sheet SM page 45; [../common/firmware/memory-map.md](../common/firmware/memory-map.md) | none known |
| CC3120 on RSPI1 via TI SimpleLink: bus settings, pins, GIC 445, framing, start sequence, version table and expected versions, driver and manager address ranges | IC-705 static reading, 705E140, 24 Nov 2026 (relayed by the 705 Emulator session); TI SimpleLink host driver (BSD-3) and TI SWRU455 for the protocol; IC-705 Service Manual Addendum S-15707XZ-C1, PDF pages 45, 47, for the nets | confirmed (static); start and version check confirmed (emulator, stand-in module); SPI clock inferred |
| Network server: start conditions, three UDP ports from settings, two client slots, random radio ID, other sockets | the same | confirmed (static); not run |
| The other sockets: UDP 12302 = SimpleLink's own `select` wake-up (`0x20257f18`); UDP 137 = NetBIOS name service (task `0x201f2f2c`, type `0020`, reply `0x201f2e80`); TCP 60000 = accept task `0x201f3ff0`, 8-byte header, no probe reply | the 705 Emulator session's reading of 705E140, 27 Dec 2026 | confirmed (static); TCP 60000 protocol open |
| USB0 base, USBI0 = GIC 73, programmed I/O | the same; Renesas R01UH0403EJ0700 Rev. 7.00, chapter 29, Table 7.3 | confirmed (static + emulator) |
| Open705: microSD on P11_3 (SDPWS) / P11_4 (SD_CD); REFV on P8_14 and its ppm effect (the PWM channel is PWM1G, corrected from Open705's "PWM2G" by the 705 Emulator session); RTC and charger part names; hub port numbers | Open705 (MIT), va3bpf, `hook/README.md`, `hook/hook.c`, `docs/ic705/IO_MAP.md`, `docs/ic705/DSP.md`, `src/drivers/charger.c`, commit 4fc97be | SD pins and REFV effect confirmed (radio), measured on a radio by the Open705 project; the rest Open705's claim; not independently checked |

## Credits

Board identification first came from BI1BIF's `HARDWARE.md` and board-match notes (no licence;
facts used with credit). The pin roles and thresholds are the 705 Emulator session's (icom-emu,
MIT), as is the relay of the 705E140 WLAN and USB reading. Part numbers and nets are Icom's, from the service manual, cited by page.
The Open705 readings and radio measurements are va3bpf's (Open705, MIT), restated, not copied.
