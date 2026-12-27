# SQ6EMM's custom firmware: bootloader, patches and ICAP apps

Dawid SQ6EMM publishes the only custom firmware for these radios that people run on real
hardware. It exists for the IC-9700 and the IC-705 and has three parts. The first is a **patch**
to Icom's main image, which adds transverter support, a scope dB/div setting and a menu for apps.
The second is an **A/B bootloader** written into the bootstrap, which keeps the previous firmware
in the radio and lets the owner switch back. The third is **ICAP**, an app platform: apps are
native ARM programs that the patched firmware loads from the SD card, and the shipped ones decode
and transmit FT8, Q65, JT4, PI4, WSPR and APRS. He does not distribute Icom's firmware. You
download the official file and his patcher applies byte edits to it, checking MD5s on the way in
and out. This page says what each part does, for which radios, how it is installed and removed,
and what this project has tested in the emulators. It describes his work and credits it; it does
not copy his code. His IC-7610 repository holds decoding tools and CI-V research only, and there
is nothing of his for the IC-7300.

See also: [patch-pipeline.md](patch-pipeline.md), [risks.md](risks.md),
[../firmware/boot-chain.md](../firmware/boot-chain.md) ("SQ6EMM's custom loader"),
[../firmware/update-mechanism.md](../firmware/update-mechanism.md),
[../firmware/container-format.md](../firmware/container-format.md) (generation 2),
[../civ/undocumented.md](../civ/undocumented.md) (his `1A` service-block research),
[homebrew-sdk.md](homebrew-sdk.md) (jeskko's separate IC-7300 platform).

## What he publishes

| Repository (GitHub `sq6emm/`) | Commit read here | Licence | What it holds |
|---|---|---|---|
| `icom-custom-firmware` | `d890902` (20 Nov 2026) | MIT | the web patcher (runs in the browser), `icom_patch.py`, the decoder and re-packer, one JSON patch per official file and release, and the SD-card app bundles |
| `ic705-ic9700-ic905-bring-your-own-firmware` | `a91231f` | MIT | the reverse-engineering tools and format documents: `IC705_DAT_FORMAT.md`, `IC705_FLASH_LAYOUT.md`, `IC9700_FLASH_LAYOUT.md`, `UNDOCUMENTED_CIV.md`, a Ghidra export script |
| `ic7610-bring-your-own-firmware` | `f950094` | MIT | the IC-7610 decoder and re-packer (main image only), `UNDOCUMENTED_CIV.md`, band plans |
| `icap-sdk` | `3e3af4c` | MIT for `icap.h` and the documentation; each app has its own licence (the decoders are GPL-3.0-or-later, derived from WSJT-X) | the app API, build tools, an example, and the reference apps' sources |

The ICAP runtime files (`ICAPRT.BIN`, `ICAPTX.BIN`, `ICAPSPOT.BIN`, `ICAPCOLD.BIN`), the
bootloader's source, `SYSINFO.APP` and `APRS.APP` are published as binaries only.

## Which radios, which releases

| Radio | Official input | Current release | What the release adds |
|---|---|---|---|
| IC-9700 | `9700E150.dat` (E 1.50) | 20261119v14 | transverters TRV1–TRV8 (RF shown up to 122 GHz; MAIN and SUB each with their own; per-transverter power cap, TX delay, PTT inhibit, ATT and P.AMP; CI-V frequencies in RF terms), scope dB/div, the A/B loader, ICAP decoders, beacon, QSO mode, APRS GPS TX mode, PSKReporter spotting |
| IC-705 | `705E140.dat` (E 1.40) | 20261119v14 | the same, plus **extended TX ranges beyond the amateur bands** |
| IC-705 | `705J140.dat` (J 1.40) | 20261119v14 | the same as E; HF TX unlocked; 2 m and 70 cm TX stay within the Japanese band plan, which he reports as a hardware limit |
| IC-7610 | — | none | decoding only; an identity re-pack produces a valid container. Nothing is patched |
| IC-7300 | — | none | not covered by his work |
| IC-905 | — | none | its updater checks an RSA-2048 signature, so a modified file cannot be made acceptable |

Each official file has exactly one current patch; older releases (v1, v3, v4, v6, v8, v13) stay
in the repository's `patches/` folder. The opening screen of a patched radio reads
"customized by Dawid SQ6EMM - 20261119v14", while the version shown under SET stays Icom's.

**IC-9700 transverters and TX delay, as tested** (emulator, v14 E; IC-9700 session test
results (forum claims), 22 Nov 2026, claims 19 and 20):

- **TRV on MAIN or SUB, and in satellite mode** (SP1JMF, mikrofale.cafe thread 1296, #44):
  **confirmed.** SET page 4 > Transverter has separate MAIN Active and SUB Active settings over
  the eight slots, and a slot applies only while that band is tuned to the slot's IF band. With
  TRV1 (10.368 GHz, IF 432 MHz) on SUB, the screen showed 10369.000 and CI-V `03` returned the RF
  frequency; `1A 01` (band stacking) holds the IF, not the RF. In satellite mode with a
  transverter on both bands, both show their RF frequencies, `03` reports them, Doppler tracking
  (NOR and REV) works through both offsets, and PTT keys SUB. `25` answers `FA` there, as on
  stock.
- **TX delay beyond 20 ms** (SO3Z #34, SQ6EMM #35): **confirmed.** Stock E1.50 already offers
  OFF, 10, 15, 20, 25 and 30 ms per band (CI-V `1A 05 00 38`, values `00`–`05`). Icom makes the
  delay with a line stepped in 2 ms; v14 redirects it to its own, longer buffer, so a
  transverter's TX delay goes up to 300 ms. The time from PTT to RF was not measured edge to
  edge: the emulator's timing is not good enough for that.

## The patch

A release is a JSON file of byte edits against the **decoded** stock images, not a firmware
file:

| | IC-9700 E1.50 v14 | IC-705 E1.40 v14 |
|---|---|---|
| Edits to the main image | 484 in place (15.4 KB), mostly 3- and 4-byte branch hooks; a run of 25-byte UI table entries (menus) | 882 in place, concentrated in the menu tables around `0x202f0000`–`0x2030ffff`, plus branch hooks |
| New code appended | 23 KB at `0x2040a334`–`0x2040fe10` | `0x20369ddc`–`0x2037fc00` (the image grows from `0x364ddc` to `0x37ac00` bytes) |
| Bootstrap edits | the loader (1,401 bytes changed) | 55 edits, the loader |
| Other domains (DSP, FPGA, sub CPU, front CPU, WLAN) | unchanged | unchanged |
| Output MD5 | `348d1d61…` | `70af0dea…` |

The patcher decodes the official file, applies the edits, recompresses with its own LZSS
encoder, recomputes the domain MD5 and re-encodes. It checks six MD5s in turn: the input file,
the decoded stock main image, the patched main image, the decoded stock bootstrap, the patched
bootstrap and the whole output. If any one fails, it writes nothing. A release is therefore
offered only if it is byte-identical to the build he tested. The web patcher was checked for
privacy: it loads no third-party scripts and makes only same-origin requests, and the file stays
in the browser.

The patched code reaches hardware only through stock routines. On the IC-705, a full boot of v14
logs the same unimplemented-device accesses, with the same counts, as stock. The ICAP decoders
take their audio from two stock receive rings through the firmware's own reader helpers. The
patch adds no peripheral access of its own.

## The A/B bootloader

The stock loader boots whichever slot the 16-byte marker names and has no fallback (see
[../firmware/boot-chain.md](../firmware/boot-chain.md)). SQ6EMM's loader replaces the stock
"select slot" call with new code. The loader copy grows from `0x890` to `0xf00` bytes on the
IC-9700. The tag at bootstrap `+0x4f00`, which the updater copies into the marker, is kept, and
his re-packer refuses a bootstrap that changes it. As disassembled for the IC-9700 (the same
loader binary in v3, v4, v6, v13 and v14):

1. read the marker as stock does;
2. poll POWER for about 3 s, timed with the cycle counter;
3. if POWER is not held, check the selected slot's structure (compressed and decompressed
   sizes in range, the graphics-pack header where it should be, both LZSS streams decoding to
   the right length), and boot it if it passes;
4. if POWER is held or the slot fails, check the other slot; only if that one passes, erase the
   marker sector and write the marker for it, then boot it;
5. if both fail, boot the selected slot anyway.

The structural check is not a checksum, so a corrupted slot that still parses will boot.

**How the owner switches slots:**

| Radio | Action (SQ6EMM's README) |
|---|---|
| IC-9700 | hold POWER while connecting the DC supply, about 5 s |
| IC-705 | hold POWER at power-on until the LED blinks, about 3 s; the loader then waits up to 10 s for release before switching |

Users on his forum thread reported on 17 Nov 2026 that the switch "didn't work" on both radios.
A corrected procedure followed. Practise it once after installing, while everything works.

**On the IC-705, unplug USB and DC first** (emulator; IC-705 session test results (forum claims),
22 Nov 2026, claims 1 and 2; mikrofale.cafe thread 1296, #71, #72). The first thing his POWER
check does is give up if the watchdog reset the chip. This page used to say that with a USB
cable connected, switching off never reaches deep standby, so every power-on is a watchdog boot
and the loader never looks at POWER. **That is withdrawn:** the endless watchdog restart was two
board inputs missing from the emulator (the MAX14656 charger-detect and PWRK's IRQ5 path), not
firmware, and with them modelled a charger-attached radio charges while off and a held POWER
takes the switch (gap F11 in [../../ic705/open-questions.md](../../ic705/open-questions.md)).
Why users' attempts on USB failed is **unknown**, so battery only is still the safe way. Then
hold POWER until the LED starts flashing:
about 3 s on a real radio, followed by up to 9.6 s of flashing at about five a second. Releasing
at the first flash, after three, or not at all all switch slots. Releasing before the flashing
starts boots the same slot, with nothing to say so.

**On the IC-9700, unplug DC, and hold POWER while reconnecting it** (emulator and disassembly;
IC-9700 session test results (forum claims), 22 Nov 2026, claim 18). Switched "off" on DC, the
IC-9700 is not off: the firmware parks the CPU in software standby, and the regulators that feed
the CPU are not switched, so they stay up whenever DC is present. Pressing POWER then wakes the
same firmware with no reset, and the loader never runs. His loader runs only after a real
power-on reset, and it skips the POWER check after a watchdog reset, such as the one at the end
of an update. It reads POWER directly on the CPU's pin P1_5, not through the front-panel MCU, so
the key must already be down when power returns, and it must stay down for the whole check:
300 samples, about 3 s on a real radio (computed from the code, not timed on a radio). Any
release during the check aborts it and boots the same slot. Nothing flashes or appears on the
screen to say the switch has happened. The procedure, then:

1. Switch the radio off.
2. Unplug the DC supply and leave it unplugged. Users waited 30 s (mikrofale.cafe thread 1296,
   #67, #71); presumably that lets the always-on rails fall far enough for a true power-on reset
   (inferred).
3. Press and hold POWER, reconnect DC, and keep holding for more than 3 s; his README's 5 s
   gives a margin. Holding longer does no harm (8 s switched in the emulator).
4. Release. The radio boots the other slot and may stay in standby; press POWER to switch it on
   (inferred from the code, which waits for the release and leaves the radio off).

In the emulator, with E1.50 in slot A and v14 in slot B and POWER down from reset, releasing at
1 s booted A, and releasing at 3, 5 or 8 s booted B; the emulated check lasts 1.17 s, against
about 3 s on a real radio, so these times do not carry over directly. Held for 8 s from standby,
with no reset, it stayed on A. The emulator does not model the supply dropping out, the brown-out timing or the
supercapacitor, so the length of the wait in step 2 is not settled here.

### The same hook point, used differently: Open705 (IC-705)

Open705 (va3bpf, MIT; commit 4fc97be read 13 Dec 2026) builds on SQ6EMM's MIT decoder and
re-sealing work and puts a much smaller hook at, by its own account, **the same call site and the
same free space after the loader** (Open705's claim; not independently checked against his
loader). The full contract is on
[../../ic705/firmware-implementation.md](../../ic705/firmware-implementation.md#1-boot-and-hand-over).
Compared with the A/B loader:

| | SQ6EMM's A/B loader | Open705's SD-boot hook |
|---|---|---|
| Bootstrap change | the loader's slot-select is replaced; the loader copy grows (on the IC-9700 from `0x890` to `0xf00`) | three small edits: loader length `0x9BC` → `0x9C4`, the `bl 0x200045F4` at `0x4944` redirected to an 8-byte stub at `0x49BC` that jumps to the hook at `0x18005000`; stock slot logic untouched |
| What it chooses between | two firmware images in flash slots A and B | the stock image in flash, or a program read from `\IC-705\BOOT.BIN` on the card |
| Integrity check | structural check of the slot, no checksum | magic, version, header CRC-32, load range and an image CRC-32 |
| POWER gesture | hold about 3 s to switch slot | hold 0.5 s to skip the card and start stock at once |
| After a watchdog restart | skips the POWER check | skips the card (it acts only on a POWER wake, `DSFR` bit 10) |
| Failure inside it | — | every wait bounded; its own exception vectors put the hardware back and start stock |
| Main image | patched | untouched (the replacement runs from RAM) |

Both rewrite the bootstrap once to install and once to go back, the single-copy risk described
under "Installing and removing" below and in [patch-pipeline.md](patch-pipeline.md#the-bootstrap-rule).
Open705's builder refuses any bootstrap other than the stock 1.40/1.41 one, so it cannot be
stacked on SQ6EMM's loader (Open705's claim; source: Open705 (MIT), va3bpf, `hook/README.md`,
`hook/make_dat.py`, commit 4fc97be). On a real radio Open705 reports the hook installed through the
stock updater, its card program running, and the POWER escape working (**confirmed (radio)**,
measured on a radio by the Open705 project). Like his loader, it is defeated by the watchdog
restart that stock firmware does instead of deep standby while USB or DC is connected: Open705's
instructions say to unplug both before a short press.

## Installing and removing

1. **Patch the official file**: either with the web patcher (sq6emm.github.io/icom-custom-firmware)
   or `python3 icom_patch.py patches/<release>.json <official>.dat <out>.dat`. *Risk:* none to
   the radio; the patcher refuses any input that is not the expected official file.
2. **Install with Icom's normal SD update** (IC-705 Advanced Manual §17, pp. 17-1–17-3; IC-9700
   Basic Manual p. 8-18). *Risk:* coming from stock, this writes the bootstrap, because his
   differs from Icom's. Going from one of his builds to another does not (below). The bootstrap has a single copy, and a power cut during that write leaves the radio
   dark. *Recovery:* desolder the boot flash and reprogram it at 3.3 V (see [risks.md](risks.md)
   and [../hardware/flash-eeprom.md](../hardware/flash-eeprom.md)). Use a stable supply, ideally
   battery-backed, and do not touch the radio during the update. A power cut while the slot is
   written, or while the marker is flipped, is survivable.
3. **Copy the app bundle of the same release** to `\IC-9700\Apps\` or `\IC-705\Apps\`
   (IC-9700: power-cycle afterwards). The runtime files and the firmware must come from one
   release; a mismatched set is refused and its features are absent.
4. **Back to the previous firmware without reinstalling**: the POWER slot switch above (on the
   IC-705 with USB and DC unplugged, holding POWER until the LED flashes; on the IC-9700 with DC
   unplugged, holding POWER while reconnecting it, about 3 s, with no flash). This
   boots the other slot, which holds stock on a first install; his loader stays in place. Do not
   install the same file twice to "make sure": the stock updater writes the slot it is not
   running from on every update, so a second application copies the new build over the previous
   firmware in the other slot (IC-705: emulator, IC-705 session test results, 22 Nov 2026,
   claim 7; IC-9700: the same rule in the emulator, IC-9700 session test results, 22 Nov 2026,
   follow-up on inactive-slot rewrite).
5. **Back to fully stock**: install Icom's official file. It restores Icom's bootstrap, which
   is again a single-copy write with the same risk as step 2.

The bootstrap is written only when crossing between stock and custom, in either direction:
each install over stock, and each return to stock. A radio taken stock, custom, stock, custom
has had four bootstrap writes. Going from one of his builds to another writes none. The stock
updater erases sector 0 only when it differs from the file's. All 31 official IC-9700 releases
carry the same bootstrap; in the IC-9700 emulator, E1.50 to E1.50 erased only the marker, while
E1.50 to v14 erased sector 0 and installed his loader, and v14 back to E1.50 erased it again and
put Icom's back (icom-emu `machines/ic9700/notes/bring-up.md`, gate 21, commit `5357e8a`, which
corrects that note's earlier "the bootstrap sector is never touched"). On the IC-705 every one of his builds
held here carries one and the same bootstrap (E `trv14d`, v1, v4, v8, v13 and v14; J
`trv14d_wb` and v14), different from stock E1.40 and J1.40, and his patch files give the same
bootstrap for every 705 release. The emulated IC-705 updates (IC-705 session test results
(forum claims), 22 Nov 2026, claim 3):

| Update | Sector 0 (bootstrap) | What else was written |
|---|---|---|
| stock E1.40 to v14 | erased and rewritten | 32 sectors of slot B, the marker |
| v14 to stock E1.40 | erased and rewritten | 32 sectors of slot B, the marker |
| v8 to v14 | not touched | 26 sectors of slot B, the marker |
| v14 to v14 (reinstall) | not touched | only the marker (the slot flips; the other slot's blocks already matched, so none was erased) |

So a power cut during an update from one of his builds to another cannot reach the bootstrap.

## ICAP apps

| | |
|---|---|
| What an app is | a single `*.APP` file: a relocatable ARM image with a CRC-checked header (ABI 3) and relocations, packed by the SDK's `mkapp.py`. The header starts with the magic `ICAP`; its word 9 is the standard CRC-32 of everything after the header, which is `0x40` bytes long for header type 4 and `0x60` for type 6 (all eight v14 apps checked) |
| Where | `\IC-9700\Apps\` or `\IC-705\Apps\`; started from MENU > SET > Apps; autostart by naming it on the first line of `AUTORUN.CFG` (starts about 15 s after boot) |
| How it runs | on the main CPU, as the lowest-priority RTX task, in a fixed window (on the IC-9700, image plus bss up to `0x13000` bytes; on the IC-705, the app from its offset `0x60` on is placed at `0x20831000`, in a window of `0x14000` bytes) |
| API (`icap.h`) | an 8-line text window and popups, SD file I/O, radio state and clock as read-only virtual files, 8 kHz receive audio, output to the native DECODE screen, decoder-mode registration (the RTTY button cycles through them), gated transmit, network sockets (IC-705 WLAN, IC-9700 wired LAN; no TLS on the 9700), PSKReporter spotting |
| Runtime | not in the firmware image: loaded from the card (`ICAPRT.BIN` at `0x207f1800` on the 9700, `ICAPTX.BIN`, `ICAPSPOT.BIN`, `ICAPCOLD.BIN`). The patched image's loader checks magic, build, size and CRC, then wires 14 exports into a hook table. In the IC-705 v14 image, `ICAP`, the firmware ID `0x07051405` and the load address `0x20831000` sit as consecutive words in the appended loader's literal pool; the same ID is in APRS.APP |
| Toolchain | freestanding C, hard-float (`-mcpu=cortex-a9 -marm -mfpu=neon-vfpv3 -mfloat-abi=hard`); Rust `no_std` works (the Q65 decoder). Cortex-A9 is the RZ/A1H's core, so a build for `-mcpu=cortex-a5`, as in IU2FRL's applet repository, targets the wrong core |

**Shipped apps** (bundle 20261119v14):

| App | Does | Source | Status (SQ6EMM) |
|---|---|---|---|
| FT8, Q65, JT4, PI4, WSPR | decoder modes on the DECODE screen; period-aligned beacons; QSO mode for FT8, Q65 and JT4 | `icap-sdk/apps/`, GPL-3.0-or-later | decode on both radios; QSO mode verified on hardware in v14 |
| APRS | 1200 Bd AFSK position beacon and receive into RX History and `Apps\APRS.LOG`; started by the firmware when GPS TX Mode = APRS | binary only (the README says MIT) | confirmed on IC-705 E and IC-9700 |
| CLOCK, SPEED | small examples | MIT | runs |
| SYSINFO | platform information | binary only | runs |
| FETCH (not in the bundle) | downloads files, including `.dat` firmware, into the update folder | MIT | do not install; it fetches over unauthenticated HTTP on the 9700 |
| SAT.app (third party, Podly27, MIT) | satellite tracking with Doppler correction | `sat-tracker-for-icom` | IC-705 |

**Transmit controls.** A beacon is armed by a long press of the mode tile (red frame), CQ by a
longer one (green frame). QSO mode sends one message per tap. PTT, EXIT or TRANSMIT abort, and
the abort latches. The radio's own protections (time-out timer, band limits, per-transverter PTT
inhibit) still apply.

**What an IC-9700 app cannot do** (v14 runtime, read statically; IC-9700 session test results
(forum claims), 22 Nov 2026, claim 22; asked for by G7LWT, mikrofale.cafe thread 1296, #86, #91):

- **No TLS.** A socket opened with TLS requested fails with "not implemented"; plain TCP and UDP
  over the wired LAN work.
- **No FM, squelch, MAIN/SUB or CI-V.** The runtime's table of calls has nothing to set the mode,
  the squelch or the MAIN/SUB selection, and nothing to send CI-V. The radio state and the `@`
  files are read-only, apart from `@SPOT` (post a PSKReporter spot) and `@QTXn` (ask for one
  transmission). The only mode an app can ask for is USB-D, and the transmit gate refuses any
  other mode.
- **Audio is not always MAIN.** An app hears whichever receiver was selected when its decoder
  mode started. Apps started from the Apps list (APRS, SYSINFO) hear MAIN; the FT8, JT4, PI4, Q65
  and WSPR decoder modes hear whichever band was being operated when the mode was chosen (the
  receiver flag is confirmed; when it is set is inferred).

"Hello-world and APRS receive ran first time on a 9700" (G7LWT) needs real RF and was not tested.

**Not a sandbox.** The SDK's rules say apps must not call firmware directly, disable interrupts
or touch peripherals, and a fault inside the API kills only the app. But apps are native code in
the radio's address space, running privileged. SAT.app disables interrupts and writes the
firmware's CI-V request mailbox directly. Any `.APP` on the card can therefore bypass the
transmit gate, and the gate itself is in closed runtime code. Read the source of any app before
installing it, leave FETCH and `AUTORUN.CFG` out unless you mean them, keep PSKREPORT off unless
you want spots, and make the first transmissions into a dummy load, as SQ6EMM advises.

## What this project has tested (emulators only)

No SQ6EMM build has been installed on a radio by this project.

| Radio | What ran | Result |
|---|---|---|
| IC-9700 | v14 built locally from the official E1.50 file | output MD5 equals his published one; web patcher under Node gives a byte-identical file |
| IC-9700 | the stock SD updater with v14, and back to E1.50 | byte-exact round trip on the emulated flash (44 × 64 KiB erases, 10,490 page programs); sector 0 erased only when it differed |
| IC-9700 | ICAP FT8 | decodes and transmits in the emulator (IC-9700 session) |
| IC-9700 | his loader's POWER check, with POWER down from reset and released at 1, 3, 5 and 8 s, and from standby | released at 1 s: same slot; at 3 s or later: the other slot; from standby the loader never runs (claim 18) |
| IC-9700 | transverters on MAIN and SUB, satellite mode, TX delay | per-band TRV and satellite mode work; TRV TX delay up to 300 ms (claims 19 and 20) |
| IC-9700 | the v14 ICAP runtime's calls (static) | no TLS; no mode, squelch, MAIN/SUB or CI-V calls; audio follows the receiver chosen when the decoder mode started (claim 22) |
| IC-705 | v14 built locally from the official E1.40 file | output MD5 equals his published one; `build_flash.py` builds a bootable flash image from it |
| IC-705 | boot | opening screen, SET page 4 gains Transverter and Apps; hardware access log identical to stock |
| IC-705 | his loader's POWER handling | traced: with POWER held from power-on (the machine's old default) it polls 3 s, blinks, waits for release, then switches slot; released early, v14 boots as fast as stock |
| IC-705 | CLOCK, SYSINFO | run |
| IC-705 | FT8 (v14) | decodes all four signals of a test recording, every period, at -3 to -15 dB |
| IC-705 | APRS (v14) | decodes every packet of a 1200 Bd recording; RX History and `APRS.LOG` filled |
| IC-705 | SAT.app 0.36 (v8) | tracks the ISS; azimuth, elevation and range match an independent SGP4 calculation to the displayed digit, Doppler within about 60 Hz |
| IC-705 | **app touch** (`ICAPCOLD.BIN`) | **works**: a tap on an FT8 decode row reaches the app (`app_demo.sh ft8tap`, a batch runner, 22 Nov 2026). It needed a QEMU fix found by the IC-9700 session (PAR attributes after a short-descriptor address translation); before it, `ICAPCOLD.BIN` silently never loaded |
| IC-705 | his loader's POWER check under each power source | battery and DC alone: the switch works; USB connected: first traced as every boot a watchdog boot, so the check never polls POWER, but that loop was the missing charger-detect and PWRK inputs (F11); with them modelled the switch is taken |
| IC-705 | the stock SD updater between stock and his builds, and between his builds | sector 0 rewritten from stock to custom and back; never between his builds (table above) |
| IC-705 | transverter mode (v14 E): CI-V, the screen, settings across cold starts | the CI-V and display faults and the persistence result under "Field reports" below |
| IC-705 | not tried | transmit from apps, network sockets and `@SPOT`, `AUTORUN.CFG` on stock paths, hot-plug; transmit at 70 MHz or above 146 MHz (the emulated radio would not key once USB CI-V had enumerated) |

**Issue #6 (a flat FM data path).** A request on his repository asks for an FM-D mode without
de-emphasis or audio filters, for 9600 bd packet and 4FSK. The emulators show why no ARM-side
patch can deliver it. Switching FM to FM-D sends nothing at all to the DSP or FPGA, on the IC-705
or the IC-9700, and the main CPU's receive ring is a bit-exact copy of what the DSP sends. Every
change to the signal lies in the DSP's own program: the SHARC on the IC-705, and most likely the
FPGA on the IC-9700, where the Cyclone V does the demodulation (inferred). Nobody here has tooling for either yet.

## Field reports from users, and what the tests found

The Polish forum thread where SQ6EMM released the work (mikrofale.cafe, "IC-705 IC-9700 custom
firmware", thread 1296, 101 posts, 11–22 Nov 2026) carries first-hand reports from users. They are
reports, not facts. The 705 Emulator session tested the IC-705 ones on 22 Nov 2026 against his
builds made locally from Icom's files (E `trv14d`, v1, v4, v8, v13, v14; J `trv14d_wb`, v14), in
QEMU on copies of flash and EEPROM images and by reading the code, never on a radio (IC-705 session
test results (forum claims), 22 Nov 2026, claims 1–17; the mechanisms are in icom-emu
`machines/ic705/notes/forum-claims.md`, commit `d7ab8c8` on main). The emulator models what the
main CPU decides; it does not model the charger, the analogue RF path or the DSP program. The
9700 Emulator session tested the IC-9700 ones the same day, on E1.50 and v14, the same way
(IC-9700 session test results (forum claims), 22 Nov 2026, claims 18–22). Every claim and its
outcome is tabled in [../../ic705/open-questions.md](../../ic705/open-questions.md) and
[../../ic9700/open-questions.md](../../ic9700/open-questions.md).

**Not tested:**

- **No user bricks** were reported up to 22 Nov. SQ6EMM says his own IC-705 and IC-9700 each
  needed a physical flash once during development (#1).
- **After two custom installs, stock was in neither slot** (#72), as the "same release twice"
  rule predicts.
- **No way to back up calibration**, in SQ6EMM's words "Pictures or paper" (#101).
- **IC-905:** SQ6EMM says the *bootloader* validates the signature, so going further would need
  the flash written by hand first (#1). The repository says the updater checks; both are
  recorded under Disagreements.

**Tested on the IC-705:**

- **The slot switch works only on battery** (#71, #72): **not confirmed.** The first emulator
  result, that with USB connected switching off becomes a watchdog restart loop in which his
  check skips the POWER poll, was two missing board inputs (gap F11); with them modelled the
  switch is taken on USB, and on DC alone it always was (claim 1). Why it failed for users on
  real radios is **unknown**. **Do a rollback with USB and DC unplugged.**
- **How long to hold POWER** (#58, #66, #71): **confirmed** that "hold until three blinks",
  "release when blinking starts" and "hold until it starts" all work. Releasing before the
  flashing starts (about 3 s) silently boots the same slot (claim 2).
- **"The bootloader is also written every time"** a custom build is installed (#58): **partly.**
  It is written going from stock to custom and from custom to stock, never from one of his
  builds to another (claim 3; the table under "Installing and removing").
- **The display carry error** (#67, #70): **confirmed**, display only. A 100 Hz step from
  2400.040.90 to 2400.041.00 MHz shows "2400.041.90": the kHz digit moves and the last two keep
  their old value. 10 Hz dial steps across the same boundary draw correctly. CI-V has the right
  frequency (claim 4).
- **CI-V `05` does nothing in transverter terms** (#85): **confirmed**, and more exactly
  **refused**: `05` in RF terms gets FA in both 5- and 6-byte form, and works only in IF terms,
  as on stock (claim 5).
- **Transverter mode breaks HRD and WSJT-X** (#39, #40, #41): **confirmed.** `03` answers in RF
  terms but always in 6 bytes (the IC-905 form) and truncated to 100 Hz; the unsolicited
  broadcasts stay in IF terms, 5 bytes. See [../../ic705/civ.md](../../ic705/civ.md) (claim 6).
- **The leading "1" lost at 122 GHz** (#98, #99): **confirmed** on the screen. From 100 GHz up
  the readout drops to 9 digits at 100 Hz, so it always loses its first digit; CI-V `03` returns
  all 12 digits. Also seen: 10368 and 24048 MHz shown as "10268" and "20048", one digit left
  from the previous frequency, after the frequency was changed in RAM rather than through the
  menu (claim 7).
- **Transverter settings lost over a power cycle**, perhaps only on the first build (#71, #93,
  #94, #96): **refuted in the emulator**, for the first build (`trv14d`) and v14. TRV1–8 live in
  one record of their own in the EEPROM, clear of Icom's settings, loaded and saved through hooks
  on Icom's own settings code; it survived a switch-off and a kill 300 ms after the change. The
  emulated EEPROM never fails a write, so a real fault is not ruled out. Read statically, All
  Reset and Partial Reset reload the record rather than clear it, so SQ6EMM's suggested full
  reset would not wipe transverter settings (claim 8; not run).
- **Stray "10" and "144" on the transverter screen** (#74, #93, #94): **confirmed**: constant
  text in the value column of the TRV menu's RF and IF rows, whatever the settings; the real
  values are in the row titles. "Latitude" was not reproduced (claim 9).
- **70 MHz** (#5, #7, #8, #23, #54, #97): **partly**, static only. E1.40 already has 4 m entries
  in some transmit-edge tables (70–70.5 MHz, 70.15–70.25 MHz, 68–74.8 MHz); J1.40 has none. His
  E v8 and v14 do not switch those on: they widen the 6 m edge from 50–54 to 50–70.5 MHz. 70 MHz
  going out through the same path as 6 m fits the service manual, which has no switched 50 MHz
  low-pass filter. The PA and drive tables were not found, and transmit was not tested
  (claims 10 and 11).
- **No receive from 200 to 400 MHz** (#43, #45): **partly.** The firmware's receive tables stop
  at 200 and start again at 400 MHz, and no build changes them; the hardware half cannot be
  judged in an emulator (claim 12).
- **J differs from E mainly in band ranges, and in SD settings saving** (#3): **untestable**
  here. The settings signatures differ only in their `-E00`/`-J00` suffix, which the boot check
  compares in full, so an E settings file probably fails on a J radio (claim 13).
- **J builds transmit only to 146 MHz** (#74, #78, #90): **partly**, static. His J builds' TX
  table allows 118–174 MHz, and J v14 accepts `05` to 146.001 MHz where stock J1.40 refuses it,
  so a stop at 146 MHz is not in the firmware's tables. Keying was not tested (claim 14).
- **The transverter TX delay counts from the end of key debounce** (#49): **untestable** in this
  pass. His per-transverter delay feeds longer values into Icom's own per-band TX-delay logic,
  so its timing is Icom's (claim 15).
- **ICAP decoders stop after hours on VHF** (#96): **untestable** in this pass; a run of several
  hours of guest time was too slow to finish (claim 16).
- **Apps can read CI-V** (#5, #94): **partly.** CI-V reads give RF terms, but `05` and the
  broadcasts do not, and the public `icap.h` has no CI-V call. SAT.app reports CI-V states by a
  route not identified (claim 17).

**Tested on the IC-9700:**

- **The slot switch needs DC unplugged, 30 s, and POWER held through reconnection** (#63, #66,
  #67, #71): **confirmed and explained.** "Off" on DC is software standby with the CPU's rails up,
  so only removing DC gives the power-on reset his loader needs; it reads POWER on P1_5 at once
  and needs it held about 3 s, with no flash to show it worked. Held through the window in the
  emulator, the radio booted the other slot; held from standby, the loader never ran. The 30 s
  wait is presumably for the always-on rails to fall (inferred). Procedure under "The A/B
  bootloader" (claim 18).
- **TX delay beyond 20 ms** (#34, #35): **confirmed**: stock goes to 30 ms, v14's transverter
  delay to 300 ms (claim 19; "Which radios, which releases").
- **Transverters on MAIN and SUB separately, and in satellite mode** (#44): **confirmed** on v14
  (claim 20).
- **"Frequency unlock on the 9700 can't be pushed much"** (#29, #48, #52, #91, #96): **refuted
  for transmit edges, confirmed for receive gaps.** Icom's E1.50 already holds nine band plans,
  the USA one (144–148 and 430–450 MHz) among them, and a destination byte in the EEPROM picks
  one; in the emulator, with that byte changed, E1.50 keyed at 147.000 and
  445.000 MHz. Every plan has the same three bands, so edges can move but no band can be added,
  and the gaps in receive (200–400 MHz, for example) are set by the hardware's band modules and
  filters, not by a table (inferred). Changing the destination is an identity change, done only
  in the emulator here; see [risks.md](risks.md) (claim 21).
- **ICAP on the 9700: no TLS, no FM, squelch, MAIN/SUB or CI-V** (#86, #91): **confirmed**
  statically; an app's audio follows the receiver chosen when its decoder mode started, not
  always MAIN ("ICAP apps"; claim 22). "Ran first time on a 9700" was not tested.

## Disagreements and open points

- **Where the IC-905 checks its signature.** The repository says its updater checks an RSA-2048
  signature; SQ6EMM's forum post says the bootloader validates it too (mikrofale.cafe thread
  1296, #1). Not checked here.
- **Bootstrap writes per custom install (resolved).** This page said "only two bootstrap writes";
  SQ6EMM wrote "the bootloader is also written every time" (mikrofale.cafe thread 1296, #58).
  Neither is quite right. In the IC-705 emulator the bootstrap was rewritten going from stock to
  custom and from custom back to stock, and never from one of his builds to another, all of
  which carry the same bootstrap (IC-705 session test results (forum claims), 22 Nov 2026,
  claim 3). His README's "rewrite the radio's bootloader once" holds for each install over stock.
  The IC-9700 result above agrees as far as it goes; custom-to-custom has not been run there.
  icom-emu's own IC-9700 note said for a while that the updater never touches the bootstrap
  sector; it was corrected in commit `5357e8a` (`machines/ic9700/notes/bring-up.md`, gate 21).
- **Transverter settings lost on the IC-705.** Users report it (#71, #93, #96); the emulator
  could not reproduce it on the first build or v14, and nothing in the firmware explains it
  (claim 8). Unexplained; a real EEPROM write fault, or power lost within milliseconds of a
  change, is not covered by the emulator.
- **"RF shown up to 122 GHz"** (his release notes) against the IC-705 screen, which loses the
  leading digit from 100 GHz up (#98; SQ6EMM, #99: "known bug"; confirmed in the emulator,
  claim 7). CI-V `03` is correct there.

- **Stale "untested" for IC-705 app touch.** The IC-705 handover (22 Nov 2026, §3) calls ICAP
  touch untested on the 705. It has since been shown working (icom-emu commit 7b6f52e,
  `machines/ic705/notes/apps.md`, "App touch"), and this page follows the later note.
- **QSO mode on hardware.** `icap-sdk/apps/README.md` (describing release v13) says QSO mode
  "has not yet been run on hardware"; the SDK's top README and the v14 release notes say it is
  verified on the IC-705 E and the IC-9700. The apps README is out of date.
- **"Sandboxed".** The ICAP README calls the app task sandboxed and says apps never touch raw
  memory. Nothing enforces that: there is no MMU separation, and SAT.app disables interrupts and
  writes firmware memory. "Sandboxed" describes a convention plus the loader's abort handlers.
- **Recovery by clip.** His patcher page says a damaged loader can be recovered with the flash
  chip "desoldered or clipped"; his own IC-705 flash-layout document says in-circuit reads fail
  (RDID reads `0x00`). Desoldering is the method to plan for.
- **IC-9700 JTAG.** The safety review says there is no software, USB or service-port recovery
  for the IC-9700. The IC-9700's main CPU does have a populated JTAG socket, J101 (see
  [../hardware/debug-access.md](../hardware/debug-access.md)). A JTAG flasher like the IC-7300's
  could in principle reach IC181 in circuit. Nobody has tried it, and the IC-7300 flasher is
  written for a different flash part.
- **Slot-switch gesture.** [../firmware/update-mechanism.md](../firmware/update-mechanism.md)
  gives "hold POWER while connecting DC" for both radios. SQ6EMM's README gives that for the
  IC-9700 only, and "hold POWER at power-on until the LED blinks" for the IC-705. The IC-705
  emulator follows his README, with a condition neither states: no USB cable connected (claims 1
  and 2). On the IC-9700 his README's gesture is right, with a condition it does not state: DC
  must be unplugged first, because pressing POWER on a radio that is "off" on DC wakes it from
  standby without a reset. His "about 5 s" is longer than the loader needs (about 3 s), which does
  no harm (IC-9700 session test results (forum claims), 22 Nov 2026, claim 18).
- **APRS.APP licence.** His README says MIT, but no source is published.
- **IU2FRL's ICAP notes.** IU2FRL's blog and applet repository give the IC-705 app load address,
  size limit, header and firmware ID; those were confirmed on SQ6EMM's v14 in the emulator. Not
  checked: his API v2 table size (`0xC8` bytes), PTT read from port 5 bit 5 (P5_5 is the mic PTT,
  MICPTT, so the pin is plausible), and his RS-BA1 client app, which is not held (IC-705 session
  test results, 22 Nov 2026, claim 11).
- **Process.** The project is days old (repository created 13 Nov 2026, 14 releases by 20 Nov),
  developed largely with AI agents by his own account. Both of his radios needed programmer
  recovery during development. No user bricks were reported on his forum or issue tracker as of
  21 Nov.

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| Repositories, commits, licences | internal reverse-engineering notes (Sources table); each repo's `LICENSE` | confirmed |
| Releases, features, output MD5s, slot-switch gestures | SQ6EMM `icom-custom-firmware/README.md`; `releases.json` | confirmed (SQ6EMM) |
| IC-9700 v14 edit counts, appended code, loader size change, other domains unchanged | `SQ6EMM-REVIEW.md` §1–§2 | confirmed (byte comparison) |
| IC-705 v14 edit counts, image growth, address ranges | icom-emu `machines/ic705/notes/sq6emm.md` ("What he ships") | confirmed |
| Six-stage MD5 checks; reproduction; web patcher privacy | `SQ6EMM-REVIEW.md` §1 | confirmed (reproduced) |
| Loader behaviour, steps 1–5 | `SQ6EMM-REVIEW.md` §2 (disassembly); [../firmware/boot-chain.md](../firmware/boot-chain.md) | confirmed (disassembly) |
| IC-705 loader's POWER poll and LED; boot timing | `machines/ic705/notes/sq6emm.md` ("The slow boot", "Boot timing") | confirmed (emulator) |
| Bootstrap written only when it differs; 31 identical IC-9700 bootstraps | `SQ6EMM-REVIEW.md` §2 (22 Nov addendum); icom-emu `machines/ic9700/notes/firmware-versions-diff.md` | confirmed (emulator erase logs, hashes) |
| IC-9700 round trip, erase and program counts | IC-9700 session handover, 22 Nov 2026, §2 | confirmed (emulator) |
| ICAP framework, API, runtime files, loader checks, no sandbox | `CUSTOM-FW.md` §2.1; SQ6EMM `icap-sdk/README.md` | confirmed (disassembly, SQ6EMM docs) |
| App sources, licences, statuses | SQ6EMM `icap-sdk/apps/README.md` (sources, licences; statuses as of v13); `icap-sdk/README.md` (v14 status: QSO mode and APRS verified on hardware) at commit `3e3af4c`; `SQ6EMM-REVIEW.md` §3 | confirmed (sources and licences, from the files); statuses confirmed (SQ6EMM) |
| FETCH, PSKReporter endpoint, TX gate behaviour | `SQ6EMM-REVIEW.md` §3 | confirmed (strings, docs) |
| IC-705 emulator app results | icom-emu `machines/ic705/notes/apps.md` (Results); `notes/sdcard.md` ("ICAP apps") | confirmed (emulator) |
| IC-705 app touch works | icom-emu commit 7b6f52e; `machines/ic705/notes/apps.md` ("App touch") | confirmed (emulator, a batch runner) |
| IC-705 app at `0x20831000`, `0x14000` window, `ICAP` header and CRC-32, firmware ID `0x07051405`; Cortex-A9 | IC-705 session test results, 22 Nov 2026, claim 11; icom-emu `machines/ic705/tools/app_demo.sh icap` (commit `a5ed23f`) | confirmed (emulator, on v14) |
| Same release twice rewrites the other slot (IC-705) | IC-705 session test results, 22 Nov 2026, claim 7 | confirmed (emulator) |
| IC-9700 FT8 decodes and transmits in the emulator | IC-9700 session handover, 22 Nov 2026, §5 | confirmed (emulator) |
| FM-D sends nothing to the signal path | `machines/ic705/notes/sq6emm.md` (issue #6); IC-9700 handover §3 | confirmed (emulator) |
| User field reports (no bricks, calibration backup, IC-905 signature, both slots custom) | mikrofale.cafe thread 1296, #1, #72, #101 (11–22 Nov 2026) | reported, unconfirmed |
| IC-705 field reports as tested (claims 1–17, outcomes as stated against each) | mikrofale.cafe thread 1296, #3–#99 as cited; IC-705 session test results (forum claims), 22 Nov 2026, claims 1–17 | confirmed, refuted, partly or untestable (emulator and static; no radio) |
| IC-705 slot switch skipped on any watchdog boot; USB keeps the radio in a watchdog restart loop (superseded: missing emulator inputs, F11); DC alone switched; hold and flash timings | IC-705 session test results (forum claims), 22 Nov 2026, claims 1 and 2; icom-emu `machines/ic705/notes/forum-claims.md` ("The A/B loader's POWER check"), commit `d7ab8c8`; `machines/ic705/tools/slot_switch_trace.sh` (commit `ad6ed3b`) | confirmed (emulator, disassembly); DC while charging inferred open |
| IC-705 bootstrap written stock↔custom only; one bootstrap in all eight builds held | IC-705 session test results (forum claims), 22 Nov 2026, claim 3; icom-emu `machines/ic705/tools/sd_update.sh` (commit `f82dcb1`) | confirmed (emulator, hashes) |
| IC-705 transverter record at EEPROM `0x3E000`; persistence across cold starts | IC-705 session test results (forum claims), 22 Nov 2026, claim 8; icom-emu `machines/ic705/notes/forum-claims.md` ("Transverter settings"), commit `d7ab8c8` | confirmed (emulator); resets inferred (static) |
| IC-9700 "off" is software standby with the CPU's rails up on DC; his loader reads POWER on P1_5, 300 samples (about 3 s), no flash, skipped after a watchdog reset, runs only after a power-on reset; emulated gesture results | IC-9700 session test results (forum claims), 22 Nov 2026, claim 18; IC-9700 Service Manual, MAIN unit (pp. 72, 78); mikrofale.cafe thread 1296, #63, #66, #67, #71 | confirmed (disassembly, emulator); the 3 s on a radio and the reason for the 30 s wait inferred |
| IC-9700 updater installs his loader going to v14 and restores Icom's going back | icom-emu `machines/ic9700/notes/bring-up.md`, gate 21, commit `5357e8a`; IC-9700 session test results (forum claims), 22 Nov 2026, claim 18 | confirmed (emulator erase logs) |
| IC-9700 stock TX Delay to 30 ms; v14 transverter delay to 300 ms; TRV per band and in satellite mode | IC-9700 session test results (forum claims), 22 Nov 2026, claims 19 and 20; mikrofale.cafe thread 1296, #34, #35, #44 | confirmed (emulator, static); PTT-to-RF time not measured |
| IC-9700 band plans selected by the EEPROM destination byte; TX at 147 and 445 MHz with it changed; three bands in every plan | IC-9700 session test results (forum claims), 22 Nov 2026, claim 21; mikrofale.cafe thread 1296, #29, #48, #52, #91, #96 | confirmed (static, emulator with the byte changed in RAM); receive gaps from hardware inferred |
| IC-9700 ICAP: no TLS, no mode, squelch, MAIN/SUB or CI-V calls; audio follows the receiver chosen at decoder start | IC-9700 session test results (forum claims), 22 Nov 2026, claim 22; mikrofale.cafe thread 1296, #86, #91 | confirmed (static); when the receiver flag is set inferred; "ran first time" unknown |
| IC-905 signed | SQ6EMM `ic705-ic9700-ic905-bring-your-own-firmware/README.md` | confirmed (SQ6EMM) |
| Open705's SD-boot hook: offsets, header, gating, comparison | Open705 (MIT), va3bpf, `hook/README.md`, `hook/hook.c`, `hook/make_dat.py`, `tools/mkboot.py`, commit 4fc97be | Open705's claim; not independently checked; its radio install confirmed (radio), measured by the Open705 project |
| Forum and issue-tracker reports | `SQ6EMM-REVIEW.md` §4 | confirmed (reported, 21 Nov 2026) |

Credits: everything described here is Dawid SQ6EMM's work (MIT; the decoders GPL-3.0-or-later),
described and cited, not copied. SAT.app is Podly27's (MIT). The safety review and the IC-9700
reproduction were done for Brian on 21 Nov 2026. The emulator tests are the IC-9700 and IC-705
Emulator sessions'.
