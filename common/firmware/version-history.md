# Firmware version history: every release of the four radios

This page lists every firmware release Icom has published for the IC-7300, IC-9700, IC-705 and
IC-7610, with its date, the unit versions Icom quotes for it, the internal versions the firmware
itself carries, Icom's headline changes, and what the cross-version analyses found when the
release files were taken apart. It exists for three kinds of reader. Someone updating or
downgrading a radio needs to know which releases change the settings layout and which change
the other processors. Someone patching firmware needs to know how much moves between releases
(almost everything). And someone reading a release note wants to know whether the fix it
describes is in the main CPU's code at all, or in the DSP or FPGA image beside it.

Four things hold for the whole family. **The bootstrap almost never changes**: once on the
IC-7300 (between 1.11 and 1.12) and never on the other three in any release held. **The update
checks never tightened**: no release of any radio added a signature, a CRC or a downgrade guard.
**The CI-V command tables only grow**: no release of any radio removed a command. And **Icom's
public version numbers are not the ones the firmware checks**: each unit has an internal version
as well, and each main image carries an internal build tag that rises with every release and
is never shown to the user. The tables below give both where both are known.

See also: [container-format.md](container-format.md) (what is in each file),
[update-mechanism.md](update-mechanism.md) (what the radio checks while updating),
[boot-chain.md](boot-chain.md) (the bootstrap and slots),
[settings-eeprom.md](settings-eeprom.md) (the settings layouts summarised in one column here),
[rtos-and-tasks.md](rtos-and-tasks.md), [sd-card.md](sd-card.md),
[ui-and-graphics.md](ui-and-graphics.md) (fonts and graphics packs, which change in some
releases), [../links/multi-cpu-images.md](../links/multi-cpu-images.md) (the other processors'
images), [../civ/command-reference.md](../civ/command-reference.md) and
[../civ/civ-engine.md](../civ/civ-engine.md) (the command tables per release).

## How to read the version numbers

Each radio has three kinds of version number, and confusing them has caused errors in the
notes this page draws on.

| Kind | Where it is seen | IC-7300 | IC-9700 | IC-705 | IC-7610 |
|---|---|---|---|---|---|
| Release ("Main CPU") | the file name, Icom's page, the radio's version screen | 1.11 to 1.42 | 1.02 to 1.50, E and J builds | 1.08 to 1.40, E and J builds | 1.03 to 1.45 |
| Public unit versions | Icom's release pages and the version screen | DSP Program, DSP Data, FPGA | Sub CPU, Front CPU, FPGA Program, FPGA Data, DV DSP | Sub CPU, DSP Program, DSP Data, FPGA, DV DSP, GPS, Bluetooth, WLAN | Sub CPU, Front CPU, FPGA |
| Internal unit versions | the container header; what the main CPU compares at boot | DSP and FPGA identity records (3.09–3.11, 3.13–3.16) | `2.00-000`, `2.10-E00`, DV DSP 2.40–3.62, FPGA 3.04–3.27 | sub CPU `1.20-E00`, DV DSP 1.30–1.41, IF DSP/FPGA records 1.11–3.06 | `3.01-000`, `3.72-000`/`3.91-000`, `2.00`, `3.23`/`3.38` |
| Internal main build tag | a 16-byte `SX<model> V<x.yy>-<region>` string; never displayed | image `+0x40`, `SX3765 V4.01` to `V4.96` | the container trailer and image `+0x50`, `3.12-J00` to `5.43-E00` | header field 0 and image `+0x50`, `SX4075 V2.30` to `V4.52` | image `+0x40` and the container trailer: `V4.24` (1.30), `V4.81` (1.44), `V4.91` (1.45) |

The internal numbers change exactly when the public ones do, so either can be used to say
"this unit changed in this release"; they are simply two numbering schemes for the same images.
The IC-7300's DSP and FPGA tags encode both numbers in one 8-digit value (see
[../links/dsp-protocol.md](../links/dsp-protocol.md), "Version tags"). "E" builds are for every
market outside Japan, "J" builds for Japan; on the IC-9700 and IC-705 they are separate builds
of the same source (different main images, the same other parts), and J files carry no sub-CPU
image. The IC-7300 and IC-7610 have one build each.

## The family at a glance

| | IC-7300 | IC-9700 | IC-705 | IC-7610 |
|---|---|---|---|---|
| Releases published | 10 (1.11–1.42) | 37 files: E 1.05–1.50 (18), J 1.02–1.50 (19) | 24 files: E 1.10–1.40 (11), J 1.08–1.40 (13) | 13 (1.03–1.45; 1.40 Japan only) |
| First and latest | Feb 2016; 1.42 by May 2024 | Feb 2019 (J); Aug 2025 (E/J1.50) | Apr 2020 (J); Aug 2025 | Nov 2017; Dec 2025 |
| Release files held and analysed | all 10 | all 37 statically | all 24 | all 13 held, 9 decoded (1.10–1.45) |
| All held releases boot in an emulator | yes (1.11 with a display oddity) | original 31 tested | yes | 1.45 only, on two machines (main CPU to operate mode; the display CPU's domain 2 draws the screen); not on icom-emu main |
| Bootstrap changes | once, 1.11 → 1.12 | never | never | never (in the 9 decoded) |
| Settings signatures | 5 | 7 | 6 | `V4.21` (1.30), `V4.40` (1.44, 1.45); older `V1.90` and `V3.94` known to both |
| Settings converted on upgrade (Icom) | from 1.41 (9 Jul 2021) | from 1.31 (9 Jul 2021) | from 1.26 (9 Jul 2021) | from 1.30 (23 Apr 2021) |
| CI-V table | 137 → 143 entries | 188 → 192 | 185 → 190 | 158 → 165 (1.30 → 1.44) |
| Other units that never changed in a held file | DSP Data (since 1.11); DSP Program since 1.13; FPGA since 1.14; front MCU (not in the file) | sub CPU, front CPU, fonts, FPGA Data, AMBE library | sub CPU, fonts, FPGA bitstream, DSP Data | Front CPU changed once (1.06); FPGA and Sub CPU unchanged 1.44 → 1.45 |

## IC-7300

Icom published ten releases. Nothing older than 1.11 is on any Icom site. The Japanese site
lists 1.11 and the American site 1.12 onwards; the two lists otherwise agree. The radio has one
build for every market.

| Release | Date | Public DSP Prog / DSP Data / FPGA | Internal: build tag; DSP / FPGA checked | Settings signature | Icom's headline changes | What the analysis found |
|---|---|---|---|---|---|---|
| 1.11 | 18 Feb 2016 | 1.05 / 1.00 / 1.10 | V4.01; 3.09 / 3.13 | V3.41 | (oldest published; no notes held) | The only release with a different bootstrap. (An earlier emulator "main screen dims after FUNCTION" was the shared OpenVG model misreading 1.11's ARGB shader, not 1.11 behaviour; fixed, icom-emu `72f9dfe`.) |
| 1.12 | 14 Apr 2016 | 1.06 / 1.00 / 1.11 | V4.11; 3.10 / 3.14 | V3.41 | SSB transmit audio processing; "minor graphic update" | Bootstrap changed for the last time. DSP Program and FPGA changed |
| 1.13 | 27 May 2016 | 1.07 / 1.00 / 1.12 | V4.21; 3.11 / 3.15 | V3.41 | FM transmit audio S/N | DSP Program changed for the last time, which fits an audio fix living in DSP code |
| 1.14 | 5 Oct 2016 | 1.07 / 1.00 / 1.13 | V4.32; 3.11 / 3.16 | V3.41 | Spurious signal in the Fixed-mode scope, scope flicker; CI-V transceive-address setting; spurious OVF at end of transmit | FPGA changed for the last time; the scope fix most likely lives in FPGA logic (inferred). Main image +12 bytes |
| 1.20 | 30 Nov 2017 | unchanged | V4.42 | V4.41 | MIC+USB modulation input; Full Keyboard in English, German and French; 70 MHz band edges | Font 1 changed (new keyboard glyphs, inferred). CI-V 137 → 140 entries (`15 07`, `16 65`, `28 00`); table slots 40 → 41 |
| 1.21 | 27 Feb 2018 | unchanged | V4.51 | V4.41 | "Production process improvement"; no change for the user | Main image differs, no function examined; a rebuild is assumed |
| 1.30 | 20 Jul 2018 | unchanged | V4.61 | V4.61 | SSB-D filter defaults and transmit bandwidth (TBW); a USB SEND/Keying screen with an inhibit timer at USB connection; new `1A 05` items | `1A 05` items 195 → 197 |
| 1.40 | 26 Feb 2021 | unchanged | V4.75 | V4.71 | Settings initialised when updating from an earlier release (Icom); scope Scroll mode, SPAN/EDGE pop-ups, four FIX EDGE memories, REF level per band; FT8 preset; dial and key customisation; "CI-V USB Port" default changed to "Unlink from [REMOTE]" | Font 1 changed again. CI-V `27 20` added; `1A 05` items 197 → 216 |
| 1.41 | 9 Jul 2021 | 1.07 / 1.00 / 1.13 | V4.83 | V4.81 | Set item for detecting non-PTT microphone keying (`1A 05 0217`); REF level in Center mode during transmit; "improved, so it will not reset settings and memories" when updating from 1.40 or earlier; may reset them when reverting to 1.41 from a later release | `1A 05` items 216 → 217 |
| 1.42 | 16 May 2024 (Icom America; the file inside the zip is dated October 2023) | unchanged | V4.96 | V4.81 | Linked manual tuning with the IC-PW2; Transmitter Lockout (`16 66`, TX Inhibit); Manual All Reset at power-on | CI-V `16 66` and `2A 01` added; table slots 41 → 43. Every field of the handler flags word moved up one bit. Main image +4 bytes |

Across all ten, every release changed the main image (every hash differs, even where the length
does not). DSP Data, font 2 and the splash logo never changed, so a logo patch's target data is the
same in every release; only the code addresses that reach it move. The integrity check was traced
once (on 1.42) and has not been diffed release by release; no release note mentions a security
change. Function-level matching across releases has not been done for the IC-7300 (it has for
the IC-9700 and IC-705); the ties in the last column rest on which components changed, and on
the CI-V tables read from every release.

The menu tables that the `labels` and `logo` patch recipes edit are present in every release from
1.11 to 1.42, not only in 1.40–1.42 as earlier read, and their record counts grow with the
firmware — action catalogue / screens (from SET) / settings items: 37 / 90 / 258 in 1.11–1.14,
37 / 90 / 261 in 1.20–1.21, 37 / 92 / 264 in 1.30, 39 / 97 / 325 in 1.40, and 39 / 97 / 326 in
1.41–1.42. The consecutive "Beep Level" / "Beep Level Limit" records anchor the settings table, at
indices 29/30 in 1.11–1.21 and 31/32 in 1.30–1.42; the SD CARD registry is a separate list, seven
rows before 1.20 and eight afterwards (an independent static analysis, 24 Nov 2026; icom-emu
`docs/FWMOD-SPEC.md` §10.4; **confirmed (static)**, builds emulator-verified; see
[../modding/patch-pipeline.md](../modding/patch-pipeline.md) and
[ui-and-graphics.md](ui-and-graphics.md)).

## IC-9700

Thirty-seven files cover eighteen global E builds (1.05–1.50) and nineteen Japanese J
builds (1.02–1.50). J has the early 1.02 and 1.03 builds, and E has 1.23. The firmware
archive includes both regions for 1.32 and 1.40–1.44. [Icom Global release archive](https://www.icomjapan.com/support/firmware_driver/?business=3&class=&frm_type=Firmware&old=true&open=tab2&product=%7CIC-9700%28EUR%29%7CIC-9700%28USA%29%7C&type=5)

Icom lists Sub CPU, Front CPU and FPGA Data as 1.00 throughout. The public FPGA and DV DSP
versions come from Icom's regional release pages. The code counts come from the original
31-build function-fingerprint corpus. A step with about 20 substantive changes is
at the noise floor between E and J builds of the same version.

| Release | Date (E; J where different) | Public FPGA / DV DSP | Internal: main tag; DV DSP / FPGA | Settings signature | Icom's headline changes | What the analysis found |
|---|---|---|---|---|---|---|
| 1.02 J | 8 Feb 2019 | not recorded | 3.12; 2.40 / 3.04 | V2.92 | first release | FPGA 3.04 is a different build from every later bitstream |
| 1.03 J | 8 Mar 2019 | not recorded | 3.24; 3.03 / 3.08 | V2.92 | Weak-signal AGC; lost receive audio; DV PTT release; M-CH dial after power cycle; auto-repeater on SUB | 36 substantive changes; CI-V `0F` handlers changed (duplex on SUB, inferred) |
| 1.05 | 29 Mar 2019 | 1.02 / 1.01 | 3.43; 3.03 / 3.08 | V2.92 | Faster start-up; call-sign display; DR layout; MY CALL not sent | First E release. 162 substantive changes from J1.03 |
| 1.06 | 19 Apr 2019 | 1.03 / 1.02 | 3.55; 3.13 / 3.11 | V2.92 | Reference-frequency auto-calibration; DR display; DV receive-audio gap on an IF-filter change | Main code at the noise floor (19). The DV DSP (boot and program) and the FPGA changed: the fixes are there |
| 1.10 | 7 Jun 2019 | 1.03 / 1.02 | 3.69 | V3.62 | Sync to REF IN; UDP hole punch; Home Channel beep; settings saved in an older-readable format; CI-V `25`/`26` fixed | 566 substantive, 65 added. Graphics pack changed. Key-function table 354 → 355. The `25`/`26` entry functions are unchanged, so that fix is in a shared callee (inferred) |
| 1.11 | 14 Jun 2019 | 1.03 / 1.02 | 3.72 | V3.62 | Hang on multi-function-dial operation | 10 functions, in one cluster |
| 1.13 | 30 Aug 2019 | 1.04 / 1.03 | 3.8A; 3.21 / 3.16 | V3.62 | Settings-save prompt in the update dialog; REF tuning scale; squelch; transmit shown shifted on the scope in one band | 210 substantive; `1A 08` handler changed. DV DSP and FPGA changed |
| 1.20 | 11 Oct 2019 | 1.05 / 1.04 | 4.11; 3.31 / 3.20 | V3.91 | Share Pictures; microphone PTT-detect item; DCS/XLX reflectors | The largest addition: 918 new functions. Key table 355 → 388. CI-V `1A 0B` added. Graphics, DV DSP and FPGA changed |
| 1.21 | 13 Dec 2019 | 1.06 / 1.05 | 4.25; 3.41 / 3.24 | V3.91 | Scan not stopping; standby beep late with other makers' DV equipment | 40 substantive. DV DSP and FPGA changed |
| 1.23 E | 3 Apr 2020 | 1.06 / 1.06 | 4.41; 3.51 / 3.24 | V3.91 | Redraw after full screen; beep 2 s late; DV gateway; RTTY DECODE screen | 79 substantive. DV DSP changed |
| 1.24 | 22 May 2020; J 31 Jul 2020 | 1.07 / 1.06 | 4.51; 3.51 / 3.25 | V3.91 | Transmit quality on 1.2 GHz (J page: "overseas production circumstances") | Main image differs from 1.23 only in its version text. **An FPGA-only fix** (3.24 → 3.25), most likely compensating for a production part change on the 1.2 GHz path (inferred) |
| 1.30 | 26 Feb 2021 | 1.07 / 1.06 | 4.64 | V4.62 | Scope Scroll mode, four FIX EDGE, REF per band; presets; key and microphone customisation | 843 substantive, 264 added. CI-V `27 20` added; key table → 433. Graphics changed |
| 1.31 | 9 Jul 2021 | 1.07 / 1.06 | 4.74 | V4.72 | REF level in Center mode during transmit; no settings reset on update | 152 substantive; scope REF handler (`27 19`) changed |
| 1.32 | 5 Aug 2022 | 1.07 / 1.06 | 4.81 | V4.72 | Satellite tracking step on MAIN and SUB; forced All Reset (PBT + V/M at DC connection); rare freeze at power-off | Frequency handlers (`00`, `05`) changed |
| 1.40 | 22 Mar 2023 | 1.08 / 1.10 | 4.96; 3.62 / 3.27 | V4.92 | DV Repeater Monitor; receive route in logs; `1F 01` with UR only; gateway call sign 7th character | 915 substantive, 322 added. CI-V `1A 0C` added. Graphics, DV DSP and FPGA changed; FPGA 3.25 → 3.27 is a 12-byte relink of the system soft CPU's code — one deleted call, not a rewrite (corrected 30 Nov 2026) |
| 1.41 | 6 Apr 2023 | 1.08 / 1.10 | 5.01 | V4.92 | Satellite QSO playback missing part of the transmit frequency | 3 substantive: the playback screen |
| 1.42 | 18 May 2023 | 1.08 / 1.10 | 5.12 | V4.92 | Repeater Monitor TO switch plays the previous repeater's audio | 16 substantive |
| 1.43 | 21 Jul 2023 | 1.08 / 1.10 | 5.21 | V4.92 | [kHz/M-CH] dead in satellite memory mode | **One function**: it indexed a per-band table with band 0 and now uses the MAIN/SUB select bit (confirmed by instruction diff) |
| 1.44 | 15 Sep 2023 | 1.08 / 1.10 | 5.32 | V4.92 | Freeze on repeated standby/power-on; RS-BA1 network delay at standby | The power sequence now checks a flag before a LAN-side call |
| 1.50 | 21 Aug 2025 (E and J) | 1.08 / 1.10 | 5.43; 3.62 / 3.27 | V5.41 | Repeater-list import keeping order; near-repeater dial; Share Pictures progress; DV Fast Data beep; SDXC up to 256 GB; DR option | 742 substantive, 144 added (J1.44 → 1.50). CI-V `1A D7` (service range) added. Graphics changed. Signature bumped without a layout change |

In the original 31-build corpus, the bootstrap and loader, the front-CPU firmware inside the main
slot (`2.00-000`), both fonts, the bitmap, the sub-CPU images (identical in every E file, absent
from every J file), the "FPGA Data" block, and the DV DSP's AMBE vocoder library stayed fixed.
The updater's check and verify functions are semantically identical in that corpus. The six
additional E files reproduce the panel, bootstrap, font and sub-CPU bytes. The actual E1.44
predecessor and both 1.50 regions use the same IC331 DSP/FPGA payload.
[IC-9700 byte audit](../../ic9700/firmware.md#current-release-and-complete-file-map)

The FPGA bitstreams are open now, which is how the 3.25 → 3.27 finding is known: the open-source
Mistral project decodes 3.04, 3.25 and 3.27 completely once each byte is bit-reversed. 3.04 to
3.25 is a full rebuild; 3.25 to 3.27 has identical logic and routing and differs only in 137
memory blocks, 136 of them in the system soft CPU's code. That 136-block count is **not a rewrite**
but the signature of a **12-byte relink**: 3.27 deletes one 3-instruction call inside a per-receiver
TX/RX state routine and everything after it shifts down 12 bytes and relinks; the DSP soft CPU is
byte-identical (corrected 30 Nov 2026; see "Disagreements" and
[../links/fpga-link.md](../links/fpga-link.md)).

## IC-705

Twenty-four files: eleven E (1.10–1.40) and thirteen J (1.08–1.40). J had 1.08 and 1.09 before
the radio was sold abroad. E 1.10's page says only "This is the first release". E and J of the
same version are the same code apart from the region (their function counts reproduce each
other within a few functions). Public versions are from Icom Japan's release pages; GPS (13196),
DSP Data (1.00), FPGA (1.01) and Sub CPU (1.01) are the same in every release.

| Release | Date | Public DSP Prog / DV DSP; WLAN | Internal: field 0; DV DSP; IF DSP rec 0 | Settings signature | Icom's headline changes | What the analysis found |
|---|---|---|---|---|---|---|
| 1.08 J | 3 Apr 2020 | 1.05 / 1.02; SP 3.11.1.0 | 2.30; 1.30; 1.11 | V1.94 | first release | |
| 1.09 J | 17 Jul 2020 | 1.07 / 1.02 | 2.90; 1.30; 1.15 | V1.94 | RS-BA1 V2; opening picture; touch on GPS and battery displays; SWR plot from [KEY]; audio scope; WLAN audio | 681 substantive. The routine that copies the opening picture from the card to flash grew. IF-DSP program changed |
| 1.10 | E 31 Jul 2020; J 29 Sep 2020 | 1.08 / 1.02 | 3.01; 1.30; 3.00 | V1.94 | E: first release. J: USB charging failed with some chargers | Changes cluster in the power and battery code. FPGA bitstream and DSP Data restamped 3.00 with no other change |
| 1.11 | 28 Aug 2020 | 1.09 / 1.02 | 3.13; 1.30; 3.01 | V1.94 | Battery indicator accuracy; red battery icon; freeze at power-off | The power-source function grew. Graphics and IF-DSP program changed |
| 1.12 | 18 Sep 2020 | 1.09 / 1.02 | 3.22; 1.30; 3.01 | V1.94 | Battery-pack selection for the BP-307 | Battery ADC grading changed |
| 1.20 | 22 Jan 2021 | 1.10 / 1.02; SP 3.17.0.4 | 3.41; 1.30; 3.02 | V3.39 (settings reset) | Scope Scroll mode, four FIX EDGE; FT8 preset; AH-705 tuner; WLAN access-point mode; key customisation; four voice/keyer/RTTY memories | 1,058 substantive, 369 added. CI-V `1A D3`, `1A D7`, `1A D8`. The updater gained an AH-705 stage. WLAN service pack 3.11.1.0 → 3.17.0.4 (its only change). Graphics and IF-DSP program changed |
| 1.24 | 5 Mar 2021 | 1.10 / 1.02 | 3.81; 1.30; 3.02 | V3.39 | RS-BA1 scope; 64-digit hexadecimal WPA key | CI-V `27 20` added |
| 1.26 | 9 Jul 2021 | 1.11 / 1.02 | 4.04; 1.30; 3.03 | V4.01 (converts older) | REF level in Center mode during transmit; settings no longer reset on update; later serial numbers cannot go back to 1.24 or earlier | A boot-time settings converter appears. IF-DSP program 3.02 → 3.03, which most likely explains the serial-number limit (a later codec needs it; inferred) |
| 1.27 | 20 May 2022 | 1.11 / 1.02 | 4.11; 1.30; 3.03 | V4.01 | Forced All Reset by holding RIT and XFC while connecting power | The boot key check now also runs on the DC-connect path |
| 1.30 | 13 Oct 2022 | 1.12 / 1.10 | 4.27; 1.32; 3.06 | V4.21 | Route icons in logs; delete saved access points; `1F 01` with UR only | 961 substantive. CI-V `1A 0C`: the Repeater Monitor code is already in E 1.30. DV DSP, IF-DSP program and graphics changed |
| 1.31 | 25 Oct 2022 | 1.12 / 1.10 | 4.34; 1.32; 3.06 | V4.21 | DV receive pop-up | One GUI cluster |
| 1.32 | 22 Dec 2022 | 1.12 / 1.11 | 4.47; 1.41; 3.06 | V4.41 (signature only) | DV Repeater Monitor (DPlus); gateway call sign 7th character | 496 substantive; `1A 0C` handler changed. DV DSP and graphics changed |
| 1.40 | 21 Aug 2025 | 1.12 / 1.11; Bluetooth 1.12 or 2.01 by shipping date | 4.52; 1.41; 3.06 | V4.51 (signature only) | Repeater-list import; near-repeater dial; Share Pictures progress; DV Fast Data beep; DR option; distance units; microSDXC up to 256 GB | The font engine was rebuilt smaller (about 1,080 functions out, 945 in; the image shrank by 78 KB). The CI-V table moved. Graphics changed |

The header's sub-CPU field reads `1.20-E00` in every E file and is blank in J; the sub CPU's
report carries a second string, `1.01-E00`, which matches the public "Sub CPU 1.01" (inferred).
The Bluetooth module's firmware is not in any file, which is why its version depends on when
the radio was made (see [../links/multi-cpu-images.md](../links/multi-cpu-images.md)).

## IC-7610

All thirteen published releases are held. The four 1.03–1.06 files pass their container MD5
checks and use legacy magic `33 88 66 44`. The nine files from 1.10 onward also decode and give
component comparisons. The recovered 1.20 archive is intact. Icom's Japanese 1.40 archive
introduces DPD and reports FPGA 1.10. [IC-7610 byte audit](../../ic7610/firmware.md#current-release-and-complete-file-map), [Icom Japan 1.40](https://www.icom.co.jp/support/drivers/7601/)

| Release | Date | Public Sub / Front / FPGA | Icom's headline changes | What the analysis found |
|---|---|---|---|---|
| 1.03 | 20 Nov 2017 | 1.01 / 1.00 / 1.02 | Transmit meters with the dual scope; ACC XFC default | Container checked |
| 1.04 | 9 Jan 2018 | 1.01 / 1.00 / 1.03 | Noise after a cold start | Container checked |
| 1.05 | 31 Jan 2018 | 1.01 / 1.00 / 1.04 | FPGA: SSB suppression, AM filter, COMP meter | Container checked |
| 1.06 | 1 Mar 2018 | 1.02 / **1.01** / 1.05 | Hang-ups; external display output. A stepping stone: 1.05 or earlier must install 1.06 before 1.11 | Container checked. Icom reports the only Front CPU version change |
| 1.10 | 20 Jul 2018 | 1.03 / 1.01 / 1.05 | RS-BA1 V2; SSB-D TBW; USB inhibit timer; settings Save Form for the older format; CI-V `29`, `1A 05 0296`/`0297`, `1A 0A` | First decoded release in the corpus |
| 1.11 | 30 Jul 2018 | 1.03 / 1.01 / 1.05 | `27 00` scope format over USB | Main program changed. Icom specifies 1.11 when downgrading from 1.20 or later to 1.06 or earlier |
| 1.20 | 24 Aug 2018 | 1.04 / 1.01 / 1.06 | [USB 2] I/Q output; MAC address on the Information screen | Main and display programs and the FPGA domain changed |
| 1.30 | 23 Apr 2021 | 1.05 / 1.01 / 1.06 | Scope Scroll mode, four fixed edges, REF in tenths; keyboard; Tone Control in Data mode; scope CI-V changes; settings kept after an update, not after a downgrade | Header units `3.01-000`, `3.72-000`, `2.00`, `3.23`. Main image 2,102,600 bytes, build tag `V4.24`. Settings signature `V4.21`, with `V1.90` and `V3.94` as known older layouts |
| 1.40 | 22 Nov 2023 (Japan) | 1.06 / 1.01 / 1.10 | DPD, IC-PW2 linkage and forced reset improvements | Main and display programs, graphics, first SFNT face and FPGA domain changed. Domain 3 starts with `33601100` (internal 3.36, public 1.10) |
| 1.41 | 15 May 2024 | 1.06 / 1.01 / 1.11 | DPD; IC-PW2 linked manual tuning and Transmitter Lockout (`16 66`, `16 67`, `1A 05 0310`); Manual All Reset also on external-supply power-up | Main program and FPGA domain changed from 1.40 |
| 1.42 | 7 Jun 2024 | 1.06 / 1.01 / 1.12 | HDSDR and [USB 2] error | Main program and FPGA domain changed. Version tag `33801120` persists through 1.45 |
| 1.44 | 24 Sep 2025 | 1.07 / 1.01 / 1.12 | Network Name characters; tuner failing with DPD on | From 1.30, effectively a full rebuild of the main image (1.6 % of 64-byte windows survive). Header units `3.01-000`, `3.91-000`, `2.00`, `3.38`. Build tag `V4.81`. CI-V 158 → 165 entries over 1.30 → 1.44. Domains 2 (the display CPU's image, Icom's Sub CPU) and 3 (FPGA/DDC data, most likely the FPGA's image) both changed from 1.30; domain 3 grew from `0x4e8e2a` to `0x55efce` bytes. Settings signature `V4.40`, with `V4.21` added to the older layouts it knows |
| 1.45 | 5 Dec 2025 | 1.07 / 1.01 / 1.12 | RTTY/PSK decode text drawn in the wrong colour | Only the main image changed (build tag `V4.91`): domains 2 and 3 are byte-identical to 1.44's (an independent static analysis verified all nine per-domain MD5 seals — on the stored slots — across the three held releases and decoded domains 1 and 2 reproducibly; its first-pass *raw*-LZSS decode of domain 3 was wrong and is corrected below to autokey+LZSS at `0x7a8690` bytes, so the "reproduced all nine payloads byte for byte" claim is withdrawn for domain 3, though 1.44 == 1.45 still holds at the corrected size), and the header and Icom's unit versions are the same. No CI-V change. 40 % of the image's bytes differ, but that is relocation of a fixed-address image around one small fix. An independent static analysis, 24 Nov 2026 counts 832,658 differing byte positions, first and last at `0x2000504a` and `0x20143ea1`; and in the 434-entry settings-descriptor table every word matches 1.44's *except* the apply-callback at `+4`, which did not move by any single offset — so no uniform PC shift relocates the image or that table (see [settings-eeprom.md](settings-eeprom.md)) |

Both CPU bootstraps, the front loader and front program, and the second fallback font are
identical in the nine decoded releases. Between 1.30 and 1.44 the header's second and
fourth unit versions changed while the first and third did not, and Icom's Sub CPU and FPGA
changed while the Front CPU did not. `3.91-000` is the sub (display) CPU's: it is domain 2's own
internal version, `SX3864 V3.91` (**confirmed**, static). `3.38` **is** the RF-unit FPGA's: the main
CPU queries it over SCIF1 at boot (`e0000000` → `f0333338`, ASCII "338") and shows "FPGA firmware is
wrong version" on a mismatch (**confirmed (emulator)**, 25 Nov 2026, not yet read on a radio; `3.23`
for 1.30 inferred, not run). `3.01-000` **is** the Front CPU's: an independent static analysis (24 Nov 2026) found the
front-CPU (RX MCU IC101) image in domain 1 at flash offset `0x3f0000`, a loader plus a 64 KiB
controller program carrying `ICOM3864F` and the string `3.01-000`, present from 1.10 through 1.45 — so
there is a fourth programmable target beyond the three container domains. What `2.00` names is
unknown (**inferred** from the change pattern only).

## Patterns across the family

- **Each radio's "big" releases are the same handful of features**, issued to each radio in
  turn. The scope Scroll-mode update went to the IC-705 at 1.20 (its `27 20` marker command at
  1.24), the IC-9700 and IC-7610 at 1.30 and the IC-7300 at 1.40. DV Repeater Monitor went to
  the IC-9700 at 1.40 and the IC-705 at 1.32. The repeater-list, Share Pictures and SDXC set
  went to the IC-705 1.40 and IC-9700 1.50 on the same day, 21 August 2025.
- **Every radio gained a way out of a wedged state late in its life**: the IC-705 at 1.27
  (RIT + XFC while connecting power), the IC-9700 at 1.32 (PBT + V/M at DC connection), the
  IC-7610 at 1.41 and the IC-7300 at 1.42 (a Manual All Reset at power-on). That points to field
  radios that could no longer be switched on or off normally.
- **The IC-PW2 amplifier brought the same CI-V command, `16 66` (TX Inhibit), to the IC-7300
  (1.42) and the IC-7610 (1.41).**
- **Fixes that are not in the main CPU's code.** The IC-7300's 1.13 audio fix and 1.14 scope
  fix coincide with DSP-only and FPGA-only changes; the IC-9700's 1.24 1.2 GHz fix changed the
  FPGA and left the main code untouched; the IC-705's 1.26 serial-number limit coincides with a
  new IF-DSP program. No emulator executes any of those images, so none of these fixes can be
  seen in emulation.
- **Almost nothing keeps its address.** Under 2 % of functions (start-up code) keep their address
  between releases on the IC-9700 and IC-705, and every IC-7300 model address moves. A patch must
  find its sites per build, by function fingerprint and offset; see
  [../modding/patch-pipeline.md](../modding/patch-pipeline.md).
- **Settings resets follow the signature, not the release.** Moving between two releases with the
  same settings signature keeps settings; crossing a signature change downwards resets them on all
  three radios analysed. **Upgrades began converting old settings at one moment for three radios**:
  IC-705 1.26, IC-9700 1.31 and IC-7300 1.41 were all published on 9 July 2021, each with Icom's
  note that it "will not reset settings and memories" when updating from an earlier release;
  the IC-7610 had done the same at 1.30 in April 2021. Before those releases each radio's own
  notes warn that updates across a layout change initialise the settings (IC-7300 1.40, IC-9700
  1.10, 1.13 and 1.30). From 1.31 the IC-9700's main image carries a table of every older
  signature, as the IC-705's converter table does from 1.26; see
  [settings-eeprom.md](settings-eeprom.md).

## Disagreements and open points

- **IC-7300 settings signature at 1.14 (resolved).** The 7300 cross-version report's table gave
  1.14 as `V4.41`; the earlier boot sweep in `notes/firmware-versions.md` gives `V3.41`. Checked
  for this page in the 1.14 image itself: the string after the `V0.30` marker, which is the
  settings signature, is `V3.41`, and the emulator's 1.14 writes `V3.41` to `0x3e80`. The report
  had grouped 1.14 with 1.20 and is corrected on icom-emu main (commit `4afa906`).
- **IC-9700 E 1.50's date.** Icom Global and Icom Japan date their 1.50 releases 21 August
  2025. The Icom America page repeats the 1.31 date of 9 July 2021 and describes the changes
  from the already released 1.44. [Icom Global](https://www.icomjapan.com/support/firmware_driver/4424/), [Icom Japan](https://www.icom.co.jp/support/drivers/8599/)
- **IC-705 J 1.10's date.** Icom Japan dates J 1.10 29 September 2020, after J 1.11 (28 August)
  and J 1.12 (18 September). The file itself is the older build. The page date is probably a
  re-publication.
- **IC-705 Repeater Monitor at 1.30 or 1.32.** Icom's E notes announce it at 1.32. E 1.30 already
  contains it, `1A 0C` included, at the E/J noise floor against J 1.30.
- **IC-705 "five layouts".** The 705 report's summary says five settings layouts; its own table
  has six signatures and four block layouts (1.32 and 1.40 changed the signature only). The
  IC-9700 report's "seven layouts" likewise counts signatures (1.50 bumped it without a layout
  change). This page counts signatures.
- **IC-7300 1.41 and downgrades.** Icom's 1.41 page warns that reverting to 1.41 from a newer
  release may reset settings. 1.41 and 1.42 share the `V4.81` signature, so a 1.42 → 1.41
  downgrade should keep them (**inferred** from the signature; not tried).
- **IC-7610: what changed past the main image.** The 7610 cross-version note decoded the file
  past the main image with the main domain's parameters, found the 1.44 and 1.45 "asset regions"
  share no bytes, and rightly called that an artefact. [container-format.md](container-format.md)
  explains it: domain 2 is autokey-coded from a different starting value (136, where domain 1
  uses 137) and domain 3 is autokey too but with its own seed (`0xcc`, counter `0x40`; corrected
  24 Nov 2026 from "plain LZSS, no autokey"), so neither can be read with the main
  domain's parameters. The note's "asset-region base 0x400000, twice" is the two domain sizes.
  Compared for this page as stored (each domain's bytes between the header-given offsets, and its
  MD5 checked against the file's): domains 2 and 3 are byte-identical in 1.44 and 1.45 and differ
  between 1.30 and 1.44, which agrees with Icom's unit versions. All three domains' MD5s verify in
  all three files, so the note's "no checksum confirmed" is also superseded (see
  [update-mechanism.md](update-mechanism.md)).
- **IC-7610: which domain is which unit (superseded 24 Nov 2026, Advance 54).** Earlier versions
  of this page paired domain 2 with the FPGA (as an uncoded bitstream) and domain 3 with the
  display CPU, and so read the 1.30 → 1.44 change as FPGA in domain 2 and Sub CPU in domain 3.
  Domain 2 is the display CPU's ARM image (Icom's Sub CPU) and domain 3 is FPGA/DDC data, most
  likely the Arria V's image (plausible). The change pattern still agrees with Icom's unit
  versions, with the pairing reversed. See [../../ic7610/firmware.md](../../ic7610/firmware.md).
- **IC-7610 domain 3 codec, and the "all nine payloads byte for byte" claim (corrected 24 Nov
  2026).** The 1.45 row above cited an independent static analysis reproducing all nine domain
  payloads byte for byte. That over-claimed for domain 3: the cross-check reproduced an earlier,
  wrong *raw*-LZSS domain-3 decode. A dedicated independent static analysis, 24 Nov 2026
  verification, folded as the 7610 session's Advance 66 (icom-emu `feature/7610-fw` `8c1689d`),
  shows domain 3 is autokey (seed `0xcc`, counter `0x40`) then LZSS, decoding to `0x7a8690` =
  8,029,840 bytes (not the old ~19.9 MB raw inflate), with 1.44 and 1.45 identical (sha
  `a2784b1f…`) and 1.30 = 7,517,044 bytes (sha `cc502e21…`). What stands from the earlier pass: the
  nine per-domain MD5 seals (on the stored, still-encoded slots) verified for all three domains,
  and domains 1 and 2 decoded reproducibly. What is corrected: domain 3's decode, and the
  byte-for-byte payload claim for it — though domains 2 and 3 being byte-identical between 1.44 and
  1.45 still holds (at the corrected domain-3 size).
- **IC-7610 DPD introduction.** The Japanese release notes first list DPD at 1.40. The
  corresponding international Icom information sheet is for 1.41.
  [Icom Japan 1.40](https://www.icom.co.jp/support/drivers/7601/)
- **IC-9700 unit names in older notes.** Early notes and the emulator's model files call the
  RSPI0 unit the "sub CPU" and give it the series 3.03 → 3.62; that series is the DV DSP's. The
  firmware's own "DV DSP firmware version is different" message settled it.
- **IC-9700 FPGA 3.25 → 3.27: a relink, not a rewrite (corrected 30 Nov 2026).** An earlier
  same-index word diff reported the system soft CPU's 136 changed blocks as a near-total rewrite of
  its firmware. That misread a 12-byte shift: 3.27 deletes one 3-instruction call (3.25
  `0x010081dc`–`0x010081e7`, to helper `0x01007ca8` with argument 3) in a per-receiver TX/RX state
  routine, and the rest shifts down 12 bytes and relinks (1,019 call/jump relocations, 510 address
  constructions, 141 pointers, zero unexplained). The DSP soft CPU is byte-identical; the deleted
  call pulsed a receiver-processing control bit (reset-like, **inferred**) (OpenHamShack project,
  30 Nov 2026 (static analysis),
  and the 9700 Emulator session's re-diff, icom-emu `main` db2a808; **confirmed (disassembly, two
  independent diffs)**).
- **IC-7300 release dates.** All ten are now recorded from Icom's pages. Icom America dates 1.42
  16 May 2024 and its information sheet is of 14 May 2024, but the `.dat` inside Icom's zip carries
  a file date of October 2023 (and 1.41's of June 2021, two weeks before its release). The
  file dates are build dates, not release dates (inferred).
- **IC-705 and IC-9700 public versions for the earliest J builds.** The IC-9700 J1.02 and J1.03
  rows retain decoded internal tags. Public versions for IC-9700 E1.32 and E1.40–E1.44 are
  documented on Icom Global and are recorded above.

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| IC-7300 releases and where each is published | icom-emu `notes/firmware-versions.md`, "Booting every release in the emulator"; Icom Japan IC-7300 page (3616) and Icom America pages (2389–2394, 3248, 3339, 3944) | confirmed (official web pages; copies not held) |
| IC-7300 1.11 dated 18 Feb 2016 | icom-emu `notes/firmware-versions.md`, "Cross-check against Icom's official published release list" (Icom Japan page) | confirmed (official web page; copy not held) |
| IC-7300 1.12 date and unit versions | Icom, Service Bulletin ZSM00291, 14 April 2016 | confirmed |
| IC-7300 1.41 date and unit versions; downgrade warning | Icom America IC-7300 1.41 page (3339) | confirmed (official web page; copy not held) |
| IC-7300 dates of 1.12–1.42 and unit versions; 1.40 initialises settings from earlier releases; 1.41 keeps them | Icom America IC-7300 pages 2389 (1.12), 2390 (1.13), 2391 (1.14), 2392 (1.20), 2393 (1.21), 2394 (1.30), 3248 (1.40), 3339 (1.41), 3944 (1.42), read 22 Nov 2026 | confirmed (official web pages; copies not held) |
| IC-7300 `.dat` file dates | the file timestamps inside Icom's ten zips | confirmed (dates); build-date reading inferred |
| IC-7300 1.30, 1.40/1.41, 1.42 contents | Icom, *IC-7300 Firmware Update Information*: V1.42 sheet A7292-13EX, p. 1; V1.40/1.41 sheet A7292-10EX-2, pp. 2–11; V1.30 sheet A7292-9EX-1, pp. 12–13 | confirmed |
| IC-7300 1.40 sheet dated February 2021 | Icom, *IC-7300 Information*, V1.40 and V1.30, A7292-10EX_0a (distributor copy, February 2021) | confirmed |
| IC-7300 headline changes 1.12–1.21 | Icom America and Icom Japan IC-7300 pages, as summarised in icom-emu `machines/ic7300/notes/firmware-versions-diff.md` §3 | confirmed (official web pages; copies not held) |
| IC-7300 component hashes per release; what never changed | `machines/ic7300/notes/firmware-versions-diff.md` §1 | confirmed |
| IC-7300 bootstrap changed only at 1.11 → 1.12 | same, §2; [boot-chain.md](boot-chain.md) C5 | confirmed |
| IC-7300 public DSP/FPGA versions from the tags; checked versions per release | icom-emu `notes/firmware-versions.md` (header survey; boot table); `notes/dsp-protocol.md` (version tags) | confirmed |
| IC-7300 build tags V4.01–V4.96 at image `+0x40`; settings signature after the `V0.30` marker, 1.14 = V3.41 | read from the ten decoded main images for this page (Icom Docs session, 22 Nov 2026) | confirmed (static) |
| IC-7300 settings signatures per release | `notes/firmware-versions.md`, boot table; `machines/ic7300/notes/firmware-versions-diff.md` §4 (1.14 corrected in commit `4afa906`) | confirmed |
| IC-7300 CI-V growth, `1A 05` counts, slots, flags shift | [../../ic7300/civ-commands.md](../../ic7300/civ-commands.md); [../civ/command-reference.md](../civ/command-reference.md) | confirmed (static) |
| IC-7300 1.11 display oddity | `notes/firmware-versions.md`, "Results" | confirmed (emulator); cause unknown |
| IC-7300 fixes in DSP/FPGA | `machines/ic7300/notes/firmware-versions-diff.md` §7 | inferred |
| IC-9700 release list and dates | IC-9700 release pages, Icom America (2400–2406, 2650, 2709, 3251, 3338, 4407) and Icom Japan, read 22 Nov 2026 by the 9700 Emulator session | confirmed (official web pages; copies not held here) |
| IC-9700 public FPGA / DV DSP per release; others 1.00 | Icom America IC-9700 pages, as above | confirmed (official web pages; copies not held) |
| IC-9700 E 1.50 page: "Changes from Version 1.44", Sub/Front/FPGA Data 1.00, FPGA Program 1.08, DV DSP 1.10 | Icom America IC-9700 1.50 page (4407) | confirmed (official web page; copy not held here) |
| IC-9700 1.10–1.50 contents | Icom, *IC-9700 Firmware Update Information* (18 pp.): V1.50 A7508-17EX pp. 1–2; V1.40 A7508-15EX-0a pp. 3–5; V1.30 A7508-13EX-1 pp. 6–13; V1.20 p. 14; V1.13 p. 15; V1.10 A7508-11EX-1 pp. 16–17 | confirmed |
| IC-9700 internal main tag per release | the trailer of each of the 31 files, read for this page | confirmed (static) |
| IC-9700 parts per release, what never changed | icom-emu `machines/ic9700/notes/firmware-versions-diff.md` §1, §2 | confirmed |
| IC-9700 changed functions and ties to notes | same, §3 | confirmed (counts, named diffs); ties inferred unless stated |
| IC-9700 settings signatures | same, §4 | confirmed |
| IC-9700 CI-V additions | same, §5 | confirmed |
| IC-9700 updater checks identical in all 31 | same, §8 | confirmed (semantic diff) |
| IC-9700 FPGA 3.04/3.25/3.27 decoded; 3.25 → 3.27 system soft-CPU code only (a 12-byte relink around one deleted call, not a rewrite); DSP soft CPU and AMBE unchanged | icom-emu `machines/ic9700/notes/dsp-fpga-images.md`; two soft CPUs confirmed by OpenHamShack and the 9700 session (30 Nov 2026); relink internal analysis notes, emulator re-diff icom-emu `main` db2a808 | confirmed (decode); relink confirmed (disassembly, two independent diffs) |
| DV DSP naming | icom-emu `machines/ic9700/notes/bring-up.md`, gates 24 (`:406`, the "DV DSP firmware version is different" dialog) and 25 (`:415`, the model renamed from `ic9700_subcpu.c`) | confirmed |
| IC-705 releases, dates, public unit versions, headline changes | Icom Japan IC-705 release pages, E 3058–4422 and J (icom.co.jp) 1.08–1.40, text saved with each release | confirmed |
| IC-705 serial-number downgrade limit from 1.26 | Icom Japan IC-705 E1.26 page (3343) and later | confirmed |
| IC-705 internal header fields per release | icom-emu `machines/ic705/notes/firmware-matrix.md`, "How the releases differ" | confirmed |
| IC-705 all 24 boot | same, "Results" | confirmed (emulator) |
| IC-705 parts, function changes, settings signatures, CI-V additions, updater | icom-emu `machines/ic705/notes/firmware-versions-diff.md` §1–§8 | confirmed (static); ties inferred unless stated |
| IC-705 build tag = header field 0 | same, §1 | confirmed |
| IC-705 `1.01-E00` second sub-CPU string = public Sub CPU 1.01 | sub-CPU report bytes 9–14 (IC-705 session handover, 22 Nov 2026, §1); public versions above | inferred |
| IC-7610 release list, dates, unit versions, headlines, stepping stones | Icom Japan IC-7610 old-version list and release pages (1949–1955, 3298, 4101, 4125, 4450, 4514) | confirmed (official web pages) |
| IC-7610 1.20 and 1.40 recovered, all 13 checked and nine decoded | Icom Global 1949, Icom Japan 7601 and the private package corpus, component comparison on 29 Nov 2026 | confirmed (bytes) |
| IC-7610 1.10, 1.30, 1.41 contents | Icom, *IC-7610 Firmware Update Information*: V1.41 A7380-12EX pp. 1–5; V1.30 A7380-11EX-1 pp. 6–9; V1.10 A7380-9EX-1 p. 10 | confirmed |
| IC-7610 1.30/1.44/1.45 analysis | icom-emu branch feature/7610-fw-diff, `machines/ic7610/notes/firmware-versions-diff.md` §1–§3, §8 | confirmed (main image, header); asset-region reading superseded (above) |
| IC-7610 domain coding | [container-format.md](container-format.md), IC-7610 section | confirmed |
| IC-7610 CI-V 158 → 165 | [../../ic7610/civ-commands.md](../../ic7610/civ-commands.md) | confirmed (static) |
| IC-7610 header unit mapping | change pattern above; `3.91-000` = domain 2's `SX3864 V3.91`, icom-emu branch feature/7610-fw at fdc56d4, `notes/ic7610-emulation.md:2513-2533` (Advance 54) | `3.91-000` confirmed (static); the rest inferred |
| IC-7610 domain 2 = display CPU (Sub CPU), domain 3 = FPGA/DDC data | same; [../../ic7610/firmware.md](../../ic7610/firmware.md) | confirmed (static and emulator) for domain 2; domain 3 as the FPGA's image inferred |
| IC-7610 domains 2 and 3 identical 1.44 → 1.45, changed 1.30 → 1.44; MD5s verify in all three | the three files compared for this page by domain offsets from their headers | confirmed (static) |
| IC-7610 domain 3 codec: autokey (seed `0xcc`, counter `0x40`) then LZSS, `0x7a8690` = 8,029,840 B (1.44 == 1.45, sha `a2784b1f…`; 1.30 = 7,517,044 B, sha `cc502e21…`); the earlier "all nine payloads byte for byte" claim withdrawn for domain 3 (its raw-LZSS decode was wrong); MD5 seals still verify for all three domains, domains 1 and 2 still reproduce | an independent static analysis, 24 Nov 2026 verification, folded as the 7610 session's Advance 66 (icom-emu `feature/7610-fw` `8c1689d`) | confirmed (static, independent analysis) |
| IC-7610 build tags `V4.24`/`V4.81`/`V4.91`; settings signatures `V4.21` (1.30), `V4.40` (1.44, 1.45) and older `V1.90`, `V3.94` | read from the three decoded main images for this page (1.30 decoded with SQ6EMM's `icom_rza1_decode.py`) | confirmed (static); which string is the stored signature inferred from its use as a boot template (see [settings-eeprom.md](settings-eeprom.md)) |
| IC-7610 1.44 ↔ 1.45 main image: 832,658 differing byte positions, first/last `0x2000504a`/`0x20143ea1`; the 434 settings descriptors differ only at the apply-callback `+4`, no uniform PC shift | an independent static analysis, 24 Nov 2026 (I11, E12) | confirmed (static) |
| IC-7300 `labels`/`logo` tables in all releases 1.11–1.42; per-release catalog/screen/setting counts (37/90/258 … 39/97/326); Beep Level anchors 29/30 (1.11–1.21) vs 31/32 (1.30–1.42); SD CARD registry 7 rows before 1.20, 8 after | an independent static analysis, 24 Nov 2026; icom-emu `docs/FWMOD-SPEC.md` §10.3–10.4 | confirmed (static; builds emulator-verified) |
| IC-9700 converts older settings from 1.31; table of older signatures in every main from 1.31 | Icom America IC-9700 1.31 page (3338); older-signature strings read from all 31 mains for this page | confirmed (Icom; table present); mechanism inferred |
| Bootstrap unchanged across the 9700 (37 builds), 705 (24) and decoded 7610 (9) corpora | [boot-chain.md](boot-chain.md) C5 and the regional byte comparisons above | confirmed |
| Same-day release, IC-705 1.40 and IC-9700 J 1.50 | the two release pages above | confirmed |

Credits: the IC-7300 release survey and the component work behind it are jeskko's (icom-emu
`notes/`, MIT), extended by the 7300 Emulator session's cross-version report. The IC-9700 and
IC-705 cross-version reports, firmware matrix and FPGA decode are the 9700 and 705 Emulator
sessions', built on SQ6EMM's MIT decoder; the IC-7610 analysis is the 7610 session's. The FPGA
bitstreams were read with the open-source Mistral project. BI1BIF's comparison of the IC-705
releases first placed its DSP and WLAN domains. Release dates and notes are Icom's, summarised
and not copied.
