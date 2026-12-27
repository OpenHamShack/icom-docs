# Testing on real radios: a plan

Almost every fact marked **confirmed** in this set was established without a radio: read from
Icom's documents, read from the firmware (**static**), or seen when stock firmware runs in
icom-emu (**emulator**). The emulators are good, but they are models. They do not run the DSP or
FPGA code, they have no charger, no Ethernet (IC-9700, IC-7610) and no WLAN networking (IC-705),
their clocks do not run at the radio's speed, and the IC-7610's display is only partly modelled. Where the
model is wrong, a fact can be "confirmed (emulator)" and false on a radio. This page is a list of
tests that GM4BRI can run on his own radios, over time and in any order, to turn such facts into
**confirmed (radio)**, settle open questions only a radio can settle, and catch the places where
the emulators are wrong. Each test says which page and which open point it settles, what to use,
what to do step by step, what the pages lead you to expect, and what to write down.

The tests are grouped by risk. **Tier 0** leaves the radio as it was: it is off, or only read.
**Tier 1** uses the radio as any owner does, with no writes beyond normal operation (one test in
it runs an update of the release already installed). **Tier 2** uses functions Icom provides that
do write to the radio: an official firmware update, a reset, a settings load. **Tier 3** is
bench work on a spare IC-7300 main unit, never the station radio: it clips a programmer to the
boot flash, which nothing in Tiers 0–2 allows. Nothing in Tiers 0–2 goes beyond what Icom
supports, apart from opening the IC-7300's case to look and to meter, which is optional and
marked so.

See also: [../../README.md](../../README.md) (the evidence marks),
[../modding/risks.md](../modding/risks.md) (what can brick each radio),
[../firmware/update-mechanism.md](../firmware/update-mechanism.md), each radio's
`open-questions.md` and `backup-and-recovery.md`, [emulators.md](emulators.md), and
[../civ/rs-ba1.md](../civ/rs-ba1.md), the one page that already carries radio measurements.

## Safety rules

These come first because they decide what is in the plan at all. If a step seems to need
breaking one of them, stop; the test is not worth it.

**Out of scope, always.** None of the following is part of any test here, and none should be
done "while the radio is open anyway":

- **Any write to flash** other than an official Icom update file, for this radio's own model and
  region, installed through the radio's own SD Card > Firmware Update. No repacked, patched or
  cross-region file; no JTAG probe connected to J491 or J101 (metering a socket with the power off
  is the only contact allowed); no programmer, clip or desoldering on any chip. The one exception
  is Tier 3, on a spare IC-7300 main unit that can be lost, run only as a separate, deliberate
  exercise.
- **The bootstrap.** No official file changes it between the releases held (IC-7300 from 1.12,
  every release held of the others), so an official update does not write it. Do not cross the
  IC-7300's 1.11 boundary, which does ([../../ic7300/backup-and-recovery.md](../../ic7300/backup-and-recovery.md)).
- **The EEPROM's calibration and identity.** No adjust mode (the shorted plug in [REMOTE] at
  power-on, on any radio), not even to photograph the values, because every action in that mode
  writes alignment. No `1A D0`–`1A E7` service command, no `1A E0`/`E5` alignment write, no
  `1A D7` (the MAC address), and no undocumented CI-V command of any kind
  ([../civ/undocumented.md](../civ/undocumented.md)). `1A D0` erases every setting with no
  password.
- **The region and band plan.** No diode removed, no destination byte changed, no cross-region
  file. Photographing the IC-7300's diode matrix is in the plan; touching it is not.
- **SQ6EMM's firmware.** No install, rollback or slot-switch gesture, unless Brian decides to do
  one as a separate exercise with the warnings on [../modding/sq6emm.md](../modding/sq6emm.md)
  and [../modding/risks.md](../modding/risks.md) read first. It writes the bootstrap both ways.
- **Transmitting** outside an amateur band, above the radio's lowest power setting, or into
  anything but a dummy load. Only one test keys a radio (7300-T1-03, and 705-T1-04 if run), and
  both use SSB with no audio so that almost nothing comes out even when keyed.
- **Downgrades.** An older release resets settings across a layout change and may or may not keep
  the alignment (disputed, [../modding/risks.md](../modding/risks.md)). On some IC-705 serial
  ranges audio fails below 1.26. Tier 2 updates are upgrades or the same release only.

**Before any Tier 1 or Tier 2 test:**

1. **Save Setting to SD** (SET > SD Card > Save Setting; on the IC-7610 also to a USB drive), and
   copy the file off the card to two places. On the IC-7610 this also carries REF and DPD.
2. **Note the versions** from SET > Others > Information (test ALL-T0-01 records them).
3. Use a **stable DC supply** (a fully charged battery on the IC-705) for anything that updates.
4. **One controller per port.** Close logging and rig-control programs before sending CI-V by
   hand; two programs on one port make collisions that look like radio faults.

**Sending CI-V.** Only the frames listed in each test are sent, to the radio's own address
(IC-7300 `94`, IC-9700 `A2`, IC-705 `A4`, IC-7610 `98`) from controller `E0`. They are reads, or
sets that change nothing an owner would not change from the front panel (frequency, mode, VFO,
scope display). The cleanest way to keep to that is one small script that refuses any frame not
on an allow-list copied from this page and refuses `1A D0`–`1A E7` outright, logs every byte with
a timestamp, and waits for each reply before sending the next. It is worth writing once and
keeping beside the clients that already talk to these radios, rather than typing frames by hand.

**Stop rule.** If anything happens that the "Expected" line does not describe (an error dialog,
a reset, a setting changed that should not have), stop, photograph the screen, record it, and do
not try to put it right with more steps until the result has been read against the pages.
Recovery for each radio is on its `backup-and-recovery.md`.

**Opening a case** (7300-T0-02 and the optional photograph tests) is warranty-relevant on any
radio still under warranty, needs ESD precautions, and is done with DC disconnected and the
radio left for a minute. Use a digital meter whose resistance ranges put less than 3.3 V across
the probes (most do; check the manual or measure it), because the parts under test are 3.3 V
logic.

## Recording results

### The results log

Every run of a test, including an abandoned one, gets one row in the log below. Evidence files
(photographs, videos, captures, saved settings files) are kept privately, named so the row can
find them; the log gives their names, never their contents. A serial number is recorded only as
the range or prefix that matters (for example "IC-705 #32", "IC-7610 1200xxxx"), and the
region as the radio's version label (E, J, USA and so on).

| Field | Contents |
|---|---|
| Date | ISO date of the run |
| Radio | IC-7300, IC-9700, IC-705 or IC-7610 |
| Serial range / region | prefix or range only, and the version label |
| Firmware | the public release, and any unit versions the test depends on |
| Test | the id from this page (for example `9700-T1-02`) |
| Outcome | **as expected**, **differs**, **inconclusive** or **abandoned**, and one line saying what was seen |
| Evidence | the private file names (for example `2026-12-03_9700-T1-02_capture.log`, `…_screen.mp4`) |

| Date | Radio | Serial range / region | Firmware | Test | Outcome | Evidence |
|---|---|---|---|---|---|---|
| | | | | | *no runs recorded yet* | |

### How a result changes a page

The mark this page adds is the one [../civ/rs-ba1.md](../civ/rs-ba1.md) already uses:
**confirmed (radio)**, meaning measured on GM4BRI's own radio. When a run is logged, the same
change updates the page that carries the fact, the radio's `open-questions.md` row, and the log
row, in one commit, so the history shows them together.

- **As expected.** The fact's mark gains the radio qualifier beside the old one, and the evidence
  row names the test, radio, firmware and date: "confirmed (emulator); confirmed (radio), IC-9700
  E1.50, 9700-T1-02, 3 Dec 2026". An **inferred** fact becomes **confirmed (radio)**. An
  **unknown** becomes the measured value, marked **confirmed (radio)**. The open question is
  closed with a pointer to the log row.
- **Differs.** Nothing is overwritten silently. The page states both results in its
  "Disagreements and open points", follows the radio for that firmware version, and the earlier
  claim is marked refuted (radio). The emulator session concerned is told, because a radio that
  disagrees with the emulator means a bug in the model.
- **Inconclusive or abandoned.** No mark changes. The open question gains a line saying what was
  tried and why it did not decide.
- **Scope of a result.** It holds for the radio, release and (where it matters) serial range
  tested. It does not carry to a sister radio or another release: those keep their own marks,
  and at most gain an **inferred** by analogy.

## Equipment

Not every test needs all of this; each test lists its own.

| Item | Used for |
|---|---|
| Linux PC with Python 3 and pyserial, `lsusb`, `udevadm`, `dmesg`; tcpdump or Wireshark | CI-V, USB and LAN captures |
| USB cables for each radio; for the IC-7610's [USB 2], a USB 3 port and FTDI's D3XX driver | enumeration, CI-V, I/Q |
| A CI-V interface for the 3.5 mm [REMOTE] jack (a CT-17 or any open-collector USB CI-V lead) | [REMOTE] tests |
| Phone or camera that films at 60 frames a second, with a stopwatch app or a clock in shot | timing key holds and update stages |
| Spare SD cards (and a microSD for the IC-705), 2–32 GB | settings files, card format tests; never the card holding the only backup |
| 50 Ω dummy load rated for the radio's full power; an in-line power meter if to hand | the two keying tests |
| Digital multimeter (low test voltage on the resistance ranges) | 7300-T0-02, power-off only |
| 0.5 mm-pitch 10-way FFC and a matching breakout board (the J491 part, JST 10FLT-SM2-TB, takes it) | 7300-T0-02 |
| Antistatic mat and wrist strap; the service manual's disassembly pages | anything with the case open |
| GM4BRI's RS-BA1 client and a second client (wfview) | LAN tests |
| SOIC-8 test clip; a 3.3 V SPI programmer (a CH341A with 3.3 V I/O, or an FT2232H board) and flashrom; a second meter for current in series; a short jumper wire | 7300-T3-01 only, on a spare main unit |

## Tier 0: radio off, or read only

Nothing in this tier changes the radio. Saving settings to a card writes only the card.

### ALL-T0-01 Version and information screens

**Radios:** all four.

**Settles:** which unit versions a real radio reports, against the release tables.
IC-7300: whether a "Front CPU" version is shown and whether it differs between units
([../../ic7300/open-questions.md](../../ic7300/open-questions.md), Firmware, "The front-panel MCU's
firmware: is it ever updated?"). IC-9700: claim 22, that the public Sub CPU and Front CPU "1.00"
are labels ([../../ic9700/open-questions.md](../../ic9700/open-questions.md)). IC-705: the GPS
"13196" and the Bluetooth module's version (1.12 or 2.01), neither of which is in any update file
(claim 13 and the backup table in [../../ic705/backup-and-recovery.md](../../ic705/backup-and-recovery.md)).
IC-7610: the four public unit versions against the container's domains
([../../ic7610/open-questions.md](../../ic7610/open-questions.md), "Which header unit string is which
unit?" and claim 12); the MAC address shown from 1.20.

**Equipment:** camera.

**Procedure:**

1. Switch on. Photograph the opening screen.
2. SET > Others > Information > Version (and every other page under Information). Photograph each.
3. On the IC-7610 and IC-9700, photograph the network page too (MAC address). Keep the MAC
   private; record only that it was shown.

**Expected:** IC-7300 1.42: DSP Program 1.07, DSP Data 1.00, FPGA 1.13
([../../ic7300/firmware.md](../../ic7300/firmware.md)). IC-9700 1.50: Sub CPU, Front CPU and FPGA
Data 1.00 ([../../ic9700/firmware.md](../../ic9700/firmware.md)). IC-705: sub CPU 1.01, FPGA
1.01, DSP Data 1.00, GPS 13196 ([../../ic705/firmware.md](../../ic705/firmware.md)). IC-7610 1.45:
Main 1.45, Sub CPU 1.07, Front CPU 1.01, FPGA 1.12 ([../../ic7610/firmware.md](../../ic7610/firmware.md)).

**Record:** every version string exactly as shown, the release, and the photographs' names.

### ALL-T0-02 Labels and the outside of the radio

**Radios:** all four.

**Settles:** the serial range and version label each later result belongs to. For the IC-705,
whether the radio falls under Icom's "no return below 1.24" rule (#31 J from 31001001, #32, #33,
#36, #37; [../../ic705/backup-and-recovery.md](../../ic705/backup-and-recovery.md)). For the
IC-7610, whether it is in the range of the loose-ADC-heat-sink report, 12001000–12003470
([../../ic7610/open-questions.md](../../ic7610/open-questions.md), claim 23).

**Equipment:** camera.

**Procedure:** photograph the serial-number and rating labels and the rear panel. Read the
version label (E, J, USA and so on).

**Expected:** nothing to compare; this fixes the context for every other row.

**Record:** the serial prefix or range only, the version label, the photographs' names.

### ALL-T0-03 Save Setting, then read the file on a PC

**Radios:** all four.

**Settles:** the settings file's format on a real radio, against what the emulators wrote
([../firmware/sd-card.md](../firmware/sd-card.md), "Settings files"). IC-9700 claim 26 (the
`.icf` is Icom Cloning Format; [../../ic9700/open-questions.md](../../ic9700/open-questions.md)).
What `#CD` is (open point on [../firmware/sd-card.md](../firmware/sd-card.md)): two saves of the
same settings show whether it is a pure function of the data. Whether the IC-7300's `.dat`
carries the layout signature (helps "Whether Save Setting includes any calibration",
[../../ic7300/open-questions.md](../../ic7300/open-questions.md), Settings).

**Equipment:** a spare card, a PC.

**Procedure:**

1. SET > SD Card > Save Setting > New File. Note the name the radio gives.
2. Without touching anything else, save a second file at once.
3. Change one harmless setting (beep level, say), save a third, then put the setting back.
4. Unmount the card (SD Card > Unmount) and copy the whole model folder to the PC.
5. On the PC: file sizes; `file`, `head` and `tail` for the `.icf` files; `strings` and a hex
   dump for the `.dat` files; `cmp` or `diff` between the first and second save, and between the
   second and third.

**Expected:**

- IC-7300 and IC-7610: `Setyyyymmdd_xx.dat`, binary. The emulated IC-7300 (1.42) wrote 8,224
  bytes; layout undecoded.
- IC-9700 and IC-705: `.icf`, ASCII, CRLF line ends; a first line with the model code (`4075`
  then `0001` on the IC-705; the IC-9700's by analogy `3913`, **inferred**); `#Comment=`,
  `#MapRev=`, `#EtcData=`; records of an 8-digit hex address, length `20` and 32 data bytes in
  hex; a final `#CD=` line of 32 hex digits. The emulated IC-705 file was 589,697 bytes, records
  covering `0x00000`–`0x3c9bf` without gaps.
- Saves 1 and 2 identical except, possibly, a date or comment line; save 3 differs in a few bytes.

**Record:** sizes, the header lines, the address range covered, whether `#CD` changes between
saves 1 and 2, the offsets that differ between saves 2 and 3, and whether a `SX…` signature
string appears in the `.dat`. Keep the files privately; they hold call signs and memories.

### 7300-T0-01 Board photographs (case open, optional)

**Radio:** IC-7300. Optional; warranty-relevant; best combined with 7300-T0-02 in one opening.

**Settles:** claim 6, the RF ADC part and why two positions (IC1261, IC1301) are listed as "RF
ADC" ([../../ic7300/open-questions.md](../../ic7300/open-questions.md)); the IC391 footprint for
the desolder fallback; the region diode population against the parts list ("The region code to
country mapping" in the same page, and [../../ic7300/hardware.md](../../ic7300/hardware.md), "The
region diode matrix"); J491's pin 1 marking.

**Equipment:** screwdrivers, ESD protection, camera with a macro setting or a loupe, the service
manual's layout pages (PDF page 53 for the main unit).

**Procedure:**

1. DC disconnected; open the case as the service manual describes.
2. Photograph, square on and in good light: IC1261, IC1301 and IC1315 (read every line of
   marking; a torch at a low angle helps on laser-etched tops); IC391 and its footprint; the area
   D401–D423 with the designators legible; J491 with the board's triangle mark in shot, and IC351
   beside it.
3. Touch nothing on the board. Close up unless 7300-T0-02 follows.

**Expected:** an LTC2208-14 with an LTC6401-20 driver is the community claim, not confirmed. The
manual draws the ADC as an unlabelled box. Pin 1 of J491 is the triangle end, towards IC351.
Both D419 and D422 fitted on a stock radio.

**Record:** each marking as read, which diode positions are populated, the region label from
ALL-T0-02, and the photographs' names.

### 7300-T0-02 J491 metered with the power off (case open, optional)

**Radio:** IC-7300. Optional; warranty-relevant.

**Settles:** the J491 pin-out and pull values on a real radio, the last gap in claim 4
("settled (manual); not metered", [../../ic7300/open-questions.md](../../ic7300/open-questions.md));
the check that [../../ic7300/backup-and-recovery.md](../../ic7300/backup-and-recovery.md) step 4
and [../modding/risks.md](../modding/risks.md) ("IC-7300: JTAG through J491", step 1) require
before any probe. It also proves the FFC and breakout's orientation for the day a JTAG session is
planned. This test does not connect a probe; that remains out of scope.

**Equipment:** multimeter; 0.5 mm 10-way FFC and breakout; ESD protection.

**Procedure:**

1. DC disconnected for at least a minute; case open as in 7300-T0-01.
2. Fit the FFC to J491 and the breakout, contacts the right way up for the socket.
3. **Find ground first.** Meter each end pin of the breakout to the chassis (or the DC socket's
   negative). The one at about 0 Ω is pin 10. If it is breakout pin 1, the cable reverses the
   numbering: note it and read every pin below as 11 minus the breakout number.
4. Meter each pin to pin 10, then pins 2, 3, 6 and 7 to pin 1. Read each pair in both meter
   polarities, because the board's semiconductors conduct one way.
5. Remove the FFC and close up.

**Expected** (MAIN-2, PDF page 64; parts list, PDF page 23): to pin 10, pins 4 and 5 about
10 kΩ (R491, R493) and pin 8 about **100 kΩ** (R492); to pin 1, pins 3, 6 and 7 about 10 kΩ
(R491); pin 2 held up through IC371's 10 kΩ (R371), so about 10 kΩ to pin 1 if R371 returns to
the same rail (not checked); pin 9 open. In-circuit readings may come out lower than the
resistor where other paths are in parallel; a reading of the right order is a pass.

**Record:** a 10 × 2 table of readings in both polarities, whether the cable reversed, the
meter's model and range.

### 9700-T0-01, 705-T0-01, 7610-T0-01 Board photographs (case open, optional)

**Radios:** IC-9700, IC-705, IC-7610, each on its own. Optional and lower priority: these cases
are harder to open than the IC-7300's, and the questions are less urgent.

**Settles:** IC-9700: X1611's marking (6 MHz in the parts list, 24 MHz in the block diagram);
whether IC311 is the STM32F030 the SCIF3 reading suggests; the ADC's marking
([../../ic9700/open-questions.md](../../ic9700/open-questions.md), Hardware). IC-705: H1 (the
receive ADC and transmit DAC markings) and H12 (which MAIN board) in
[../../ic705/open-questions.md](../../ic705/open-questions.md). IC-7610: the ADC heat sinks
(claim 23), pads for the two CPUs' JTAG and trace nets, and whether IC9601/IC9602 are fitted
([../../ic7610/open-questions.md](../../ic7610/open-questions.md), Hardware).

**Procedure and record:** as 7300-T0-01: power off, open, photograph the named parts square on,
touch nothing, close. Record each marking and whether each named position is populated. No
metering on these radios in this plan.

## Tier 1: radio on, normal use

The radio is used as an owner uses it. Settings may be changed from the front panel and put back;
CI-V traffic keeps to the listed frames. ALL-T1-06 is the exception noted above: it runs Icom's
updater with the release already installed, which writes the boot flash as any update does. It
is in this tier because it is an ordinary owner's action with an official file, and it carries its
own warning.

### ALL-T1-01 USB enumeration

**Radios:** all four.

**Settles:** IC-7300: "The USB IDs the CP2102 and the PCM2901 enumerate with"
([../../ic7300/open-questions.md](../../ic7300/open-questions.md), Interfaces). IC-705: the
enumeration the emulator gives (VID `0C26` PID `0036`, two CDC-ACM functions) was built with
placeholder descriptors; the real descriptors, the hub and the audio codec are not known
([../../ic705/civ.md](../../ic705/civ.md), Evidence). IC-9700: the two CP2102N bridges and which
virtual port is USB (A). IC-7610: claim 1, that the I/Q bridge on [USB 2] is `0c26:0029`, FT601,
"IC-7610 SuperSpeed-FIFO Bridge"; claim 5, whether it exposes a HID interface; claim 7, whether
it drops off the bus ([../../ic7610/open-questions.md](../../ic7610/open-questions.md)).

**Equipment:** Linux PC, USB cable (and a USB 3 cable and port for the IC-7610's [USB 2]).

**Procedure:**

1. Start `udevadm monitor --udev` and `dmesg -w` in two terminals.
2. Connect the radio, switched on. Save both terminals' output.
3. `lsusb -t`, then `lsusb -v -d <vid>:<pid>` for every device that appeared. Save the output.
4. List `/dev/serial/by-id/`. On radios with two virtual COM ports, send `19 00` (read
   transceiver ID) on each at the radio's USB CI-V speed; the one that answers is the CI-V port.
5. IC-7610 only: connect [USB 2] as well and repeat steps 2–3. Leave it connected for an hour
   with the radio idle and keep `dmesg -w` running (claim 7).

**Expected:** IC-705 `0C26:0036` with two CDC-ACM functions (emulator). IC-7610 [USB 2]
`0c26:0029` (DF7CB's lsusb, unconfirmed). The others are not known.

**Record:** the saved outputs, the CI-V port's `/dev/serial/by-id/` name, and any disconnect seen.

### ALL-T1-02 Screen captures and photographs of reference states

**Radios:** all four; the IC-7610 is the reason for it.

**Settles:** gives the emulators real pixels to compare against. The IC-7610 emulator draws
nothing yet, so a set of real screens at known states is the target its display work needs
([../../ic7610/emulator.md](../../ic7610/emulator.md)). It also bears on the IC-7610's open
question "Does the sub CPU composite the scope and waterfall over the main CPU's frame?"
([../../ic7610/open-questions.md](../../ic7610/open-questions.md), Display and panel;
[../hardware/display.md](../hardware/display.md)): if the radio's own screen capture lacks the
scope or the waterfall that a photograph of the panel shows, the capture comes from a frame that
the scope is composited onto later.

**Equipment:** a spare card; camera.

**Procedure:**

1. In the SET menu, set Screen Capture [POWER] Switch ON and Screen Capture File Type to PNG.
2. Put the radio into each of these states, and in each one press POWER briefly to capture and
   also photograph the panel square on:
   a. 14.100.000 MHz, USB, FIL2, scope off (or the scope area at its smallest);
   b. the same with the scope on, centre mode, the default span;
   c. on the IC-7610 and IC-9700, the dual-scope view;
   d. the SET menu's top page;
   e. on the IC-705 and IC-9700, a D-STAR (DV) screen on a quiet channel, receive only.
3. Copy `Capture\` to the PC.

**Expected:** PNG files at the panel's resolution (800 × 480 on the IC-7610, 480 × 272 on the
IC-7300 and IC-705; check each). Nothing documented about whether the IC-7610's capture includes
the scope.

**Record:** each file's name and size, and whether each capture matches its photograph,
especially the scope and waterfall areas.

### ALL-T1-03 A card formatted by the radio; long file names on the IC-7300

**Radios:** all four (formatting); IC-7300 (long names).

**Settles:** what the radio's own Format writes, which no emulator has run (filesystem type,
partition offset, cluster size; [../firmware/sd-card.md](../firmware/sd-card.md), "Cards and
formatting"). On the IC-7300, whether the firmware handles long file names, which rests on a
working assumption (same page, "Disagreements and open points").

**Equipment:** a spare card whose contents can be lost; a PC.

**Procedure:**

1. In the radio: SET > SD Card > Format. Unmount, take the card out.
2. On the PC: `fdisk -l`, `fsck.fat -n -v` on the partition, and a listing of the folder tree the
   radio made. Do not write to the card.
3. IC-7300 only: copy one of the radio's own settings files (from ALL-T0-03) into the
   `IC-7300\Setting` folder twice, once under an 8.3 name (`TEST1.DAT`) and once under a long
   mixed-case name (`Long name test file.dat`). Put the card in the radio, open SET > SD Card >
   Load Setting, and look at the list. **Do not load either file**; press back.

**Expected:** not documented. The emulators used a PC-made MBR FAT32 card. The IC-705 is known to
write long names; jeskko's reading is that the IC-7300 does not handle them.

**Record:** card size; partition type and start sector; FAT type; cluster size; the tree; on the
IC-7300, how each test file appeared in the list (full name, truncated, an 8.3 alias, or not at
all).

### ALL-T1-04 Waking from standby over CI-V

**Radios:** IC-9700 first; then IC-7300, IC-7610 and IC-705.

**Settles:** IC-9700 claim 11 (about 5.5 s from power-on to the first CI-V reply, Hamlib; 5.7 s
in emulated time, [../../ic9700/open-questions.md](../../ic9700/open-questions.md)); how many
`FE` bytes a real radio needs, which the emulator cannot say because it woke with none
([../civ/overview.md](../civ/overview.md), "Waking a radio that is off"); that a radio in standby
answers `FA` to everything except `18 01`.

**Equipment:** PC on the USB CI-V port (unlinked from [REMOTE], at 115200).

**Procedure:**

1. Where the radio has "Power OFF Setting (for Remote Control)" (the IC-7610's default is
   "Shutdown only"), note its value and set it so that `18 00` leaves the radio in standby.
2. Send `18 00`. Wait 30 s.
3. Send `03` (read frequency) once. Note the reply.
4. Send N × `FE` immediately followed by `FE FE <addr> E0 18 01 FD`. Time-stamp the `FB`.
   Then send `03` every 100 ms and time-stamp the first correct reply.
5. Repeat steps 2–4 with N = 150, 119, 60, 20, 5 and 0; at least three runs each at 150 and 0.
   Not more than about fifteen cycles in a session (IC-9700 1.44 fixed a freeze on repeated
   standby and on; there is no need to look for others).
6. Put the Power OFF setting back.

**Expected:** IC-9700 `FA` to `03` in standby (emulator; also seen over LAN on the radio,
[../civ/rs-ba1.md](../civ/rs-ba1.md), "Limits, busy radios and errors"); `FB` to `18 01`; first
reply about 5.5–5.7 s later. Icom's counts at 115200: 119 on the IC-9700, about 150 on the
IC-7300 and IC-7610. Below some N the radio should not wake (inferred: bytes are lost while the
receiver restarts).

**Record:** for each N and run, whether it woke, the time from `FB` to first reply, and the reply
to `03` in standby.

### ALL-T1-05 The [YES] hold

**Radios:** all four. Run it only at the start of an update you have already decided to do
(ALL-T1-06, ALL-T2-01 or 7610-T2-01), because the final hold starts that update.

**Settles:** the hold time on a real radio. Icom says 1 s on all four
([../firmware/update-mechanism.md](../firmware/update-mechanism.md), "What the user does"). On the
IC-9700 the firmware counts 125 ticks, read as 1 s; an early emulator run needed 6–9 s because
the emulator ran slow (claim 20, [../../ic9700/open-questions.md](../../ic9700/open-questions.md)).
The tick rate is itself open ("The RTX tick source and the hold counter's divider", same page,
Firmware). Nothing has been measured on the other three.

**Equipment:** camera at 60 frames a second, framing the finger and the screen.

**Procedure:**

1. Reach the final confirmation of the update. Start filming.
2. Tap [YES] for about 0.3 s, then 0.6 s, then 0.9 s, with a pause between. Note whether
   anything happens.
3. Hold [YES] until the screen changes, and keep the finger there a moment longer.

**Expected:** the taps do nothing; the update starts at about 1.0 s of hold.

**Record:** from the video, frame counts from touch to screen change for the final hold, and for
each tap whether anything changed.

### ALL-T1-06 Updating to the release already installed: duration, slot and restart

**Radios:** IC-7300, IC-9700, IC-705. (The IC-7610 is in Tier 2, 7610-T2-01, because an update
there may rewrite single-copy flashes on every run.)

> **Warning.** This runs Icom's updater. With an official file of the installed release the
> bootstrap is not written (identical in every release held), and a power cut during the slot
> or marker write leaves a bootable radio (emulator), but it is still an update: use a stable
> supply, do not touch the radio until it has restarted, and have ALL-T0-03's settings file
> safe first. On the IC-9700 and IC-705, the second install of a release overwrites whatever
> older release the other slot held; on a stock radio nothing can boot that slot anyway.

**Settles:** IC-705 F10, the self-restart after an update ("a real update watched for the restart
would add hardware confirmation only", [../../ic705/open-questions.md](../../ic705/open-questions.md));
the IC-9700's "the radio restarts and powers itself on" ([../../ic9700/backup-and-recovery.md](../../ic9700/backup-and-recovery.md));
the slot rule shared by the three traced radios, by timing: the updater writes the slot it is
not running, skips sectors that already match, and switches the marker every time
([../firmware/update-mechanism.md](../firmware/update-mechanism.md), "Disagreements and open
points", "The IC-705 and IC-9700 behave the same"). The updater's stages are only observed; no
flash is read.

**Equipment:** camera filming the screen for the whole update; stopwatch.

**Procedure:**

1. Download the installed release from Icom; check its size against Icom's page; record its
   SHA-256. Put it alone in the model folder of a card formatted in the radio.
2. SET > SD Card > Firmware Update; accept the settings backup; pick the file; run ALL-T1-05;
   hold [YES].
3. Film until the main screen is back. Do not press anything.
4. Check a few settings and a memory are as before.
5. Optionally, at once, repeat steps 2–3 a second time.

**Expected:** stages "Checking the file", "Updating MAIN CPU firmware" and "Firmware updating
has completed", with no DSP/FPGA stage on the IC-7300 (the DSP-side images have not changed since
1.13 and 1.14). The radio restarts by itself with no key press (IC-705: watchdog reset, confirmed
in the emulator; IC-7300: a short power-LED blink, seen on video of a real update). Settings
unchanged. The main-CPU stage of the first run takes about as long as an ordinary update if the
other slot held an older release; the second run, with both slots now equal, should write only
the marker and be noticeably shorter.

**Record:** the file's SHA-256; each stage's text and duration from the video; whether a key was
needed to come back; time from "completed" to the main screen; whether settings survived; the
same for the optional second run.

### ALL-T1-07 Collisions on [REMOTE] and the `FC` jam

**Radios:** IC-7300 and IC-9700 (the two whose drivers were read); the others optional.

**Settles:** that the radio checks its own echo, jams the bus with `FC` on a collision and
retries up to five times (IC-7300, [../../ic7300/civ.md](../../ic7300/civ.md), "Things that catch
programs out"; IC-9700 [REMOTE] on SCIF2, [../../ic9700/civ.md](../../ic9700/civ.md), "Ports and
settings"; [../civ/overview.md](../civ/overview.md)). Seen only in the emulator and in code.

**Equipment:** CI-V interface on [REMOTE]; PC.

**Procedure:**

1. CI-V USB Port set to Unlink from [REMOTE] (so USB stays out of it); CI-V Transceive ON; note
   the [REMOTE] baud rate and set the interface to match (19200 if Auto).
2. Start logging every byte the interface sees, with a timestamp per byte.
3. Send `FE FE <addr> E0 03 FD` every 20 ms, without waiting for answers, for 30 s, while
   turning the main dial briskly (each step makes a transceive broadcast).
4. Stop. Then send the same frame once a second for 30 s, waiting for each answer, while turning
   the dial, as a well-behaved controller would.

**Expected:** in step 3, the controller's own frames echoed; runs of `FC` where frames collided;
the radio repeating a broadcast or reply after a jam, not more than five times; some replies
garbled (the emulator saw 14.1 MHz read as 141 kHz, one read in four, before frames were
serialised). In step 4, few or no `FC`.

**Record:** the byte log; the number of `FC` runs and their lengths; the largest number of
repeats of one frame; any replies that decode to a wrong frequency.

### 7300-T1-01 CI-V: the emulator's results, on the radio

**Radio:** IC-7300 (`94`).

**Settles:** IC-7300 CI-V behaviour that is confirmed only in the emulator or open:
`27 11 01` refused on [REMOTE] ([../civ/overview.md](../civ/overview.md), "Waveform output needs
115200"); `27 1C` answering "not a command" in the emulator though it is in the manual and the
1.42 table ([../../ic7300/open-questions.md](../../ic7300/open-questions.md), Firmware); `06`
without a filter byte selecting FIL2, which Hamlib reports for the IC-7300 as well as the
IC-9700 (claim 13 in [../../ic9700/open-questions.md](../../ic9700/open-questions.md)); the CI-V
USB Port setting as `1A 05 0074` reports it.

**Equipment:** PC on USB (unlinked, 115200) and the [REMOTE] interface.

**Procedure** (each frame `FE FE 94 E0 … FD`; wait for each reply):

| Step | Port | Send | Expected |
|---|---|---|---|
| 1 | USB | `19 00` | `19 00 94` |
| 2 | USB | `1A 05 00 74` | `00` linked or `01` unlinked; matches the menu |
| 3 | USB | `06 01 01` (USB, FIL1), then `06 01`, then `04` | `04` answers `01 02` (USB, FIL2) if Hamlib is right |
| 4 | USB | `27 1C` with the scope off, then on | the manual says a reply; the emulator said `FA` |
| 5 | [REMOTE] | `27 11` (read), then `27 11 01` | `FA` (NG) for the set (emulator) |
| 6 | USB | `27 11` (read) | a reply; nothing is turned on |

Put the filter back afterwards.

**Record:** each reply as bytes.

### 7300-T1-02 Scope waveform over USB: format and rate

**Radio:** IC-7300.

**Settles:** the `27 00` output, which the emulator cannot produce because its CI-V is on
[REMOTE] ([../../ic7300/emulator.md](../../ic7300/emulator.md), "Fixed-edge scope mode … `27 00`
waveform output cannot be checked"); the documented 475 points, amplitude 0–160, in 11 USB
divisions ([../civ/command-reference.md](../civ/command-reference.md), "`27 00`: scope waveform
data by port"); and the sweep rate at each Sweep Speed, which no page gives and the emulators
guess.

**Equipment:** PC on USB, unlinked, 115200.

**Procedure:**

1. `27 10 01` (scope on), `27 11 01` (data output on). Log every `27 00` frame with a timestamp
   for 60 s.
2. Change Sweep Speed on the radio's scope menu to each of its settings in turn, 30 s each.
3. `27 11 00` to stop.

**Expected:** each sweep in 11 frames, division 1 a header, 475 points in all, values 0–160.
Rates not documented.

**Record:** the log; frames per sweep; points per sweep; the highest value seen; sweeps per
second at each Sweep Speed.

### 7300-T1-03 USB SEND and USB Keying: which level keys the radio

**Radio:** IC-7300.

> **Warning.** This test keys the transmitter. Dummy load on the antenna socket, RF POWER at its
> minimum, SSB with no audio on the USB or microphone input, an amateur band, and a second way
> to unkey ready (the front-panel TRANSMIT key, and pulling the USB cable). Key for a few seconds
> at a time.

**Settles:** claim 13 on a real radio: RTS reaches P6_4 (`USSENI`) and DTR P6_5 (`USKI`), inputs
read without inversion and polled ([../../ic7300/open-questions.md](../../ic7300/open-questions.md);
[../../ic7300/civ.md](../../ic7300/civ.md), "USB SEND, USB Keying"). Also the practical point
every owner meets: whether simply opening the port on Linux, which raises DTR and RTS by default,
keys the radio.

**Equipment:** PC on USB; dummy load; the radio's own Po meter (or an in-line meter).

**Procedure:**

1. Dummy load fitted. 14.200 MHz, USB, RF POWER minimum, MOD input set so no audio reaches the
   transmitter (DATA OFF MOD = MIC with the microphone unplugged, or USB with nothing playing). Record the
   original USB SEND and USB Keying settings.
2. USB SEND = OFF. Open the CI-V port with pyserial, both lines first set false on the unopened
   port object, then toggle `rts` and `dtr` true and false, 2 s each. Expected: no keying.
3. USB SEND = RTS. Repeat step 2. Watch the TX indicator and send `1C 00` (read TX state) on the
   CI-V port each time.
4. USB SEND = DTR. Repeat.
5. With USB SEND = DTR, close the port, then open it with `cat` or `stty` (which raise DTR):
   note whether the radio keys. Unkey at once.
6. Put the settings back.

**Expected:** the radio keys when the selected line is asserted from the host and unkeys when
it is released (Icom's USB note, as cited on [../../ic7300/civ.md](../../ic7300/civ.md)). Po close
to zero throughout, because nothing modulates the SSB transmitter.

**Record:** for each setting, the host-side state (`rts`/`dtr` true or false) that keyed, the
`1C 00` replies, whether step 5 keyed, and the largest Po seen.

### 9700-T1-01 CI-V: the emulator's results, on the radio

**Radio:** IC-9700 (`A2`).

**Settles:** claims 9, 10, 12, 13, 14 and 16 in
[../../ic9700/open-questions.md](../../ic9700/open-questions.md), all **confirmed (emulator)** or
refuted only there; the "Things a controller has to allow for" list on
[../../ic9700/civ.md](../../ic9700/civ.md).

**Equipment:** PC on USB (A).

**Procedure** (each frame `FE FE A2 E0 … FD`; wait for each reply). Start with MAIN on
145.500 MHz FM and SUB on 433.500 MHz FM; record the starting state to put it back.

| Step | Claim | Send | Expected (emulator) |
|---|---|---|---|
| 1 | — | `19 00` | `19 00 A2` |
| 2 | 9 | `25 00` | MAIN's frequency |
| 3 | 9 | `16 5A 01` (satellite mode on), then `25 00`, `26 00`, `07 01` | `FB`, then `FA` to each |
| 4 | 9 | `16 5A 00` (satellite mode off) | `FB` |
| 5 | 10 | `07 D1` (select SUB), then `05` 146.500.000 | `FA`; SUB stays on 433.5 MHz |
| 6 | 10 | `07 D0` (select MAIN), then `05` 433.500.000 | `FA`; then `05` 1295.000.000 accepted |
| 7 | 14 | `07 D2` | `00` (MAIN) or `01` (SUB) |
| 8 | 13 | `06 01 01` (USB, FIL1), then `06 01`, then `04` | `01 02`: FIL2 |
| 9 | 12 | `1A 01 01 01`; then `1A 01 00 01` and `1A 01 04 01` | a 47-byte band-stack record; `FA`, `FA` |
| 10 | 16 | `1A 00 01 00 01`; `1A 00 01 00 00`; `1A 00 01 01 08` | a 67-byte record (or `FF` select byte if blank); `FA`; `FA` |
| 11 | 16 | `1A 07 00 01`; `1A 07 01 00` | a satellite-memory reply; `FA` |

Put MAIN, SUB and the filter back.

**Record:** each reply as bytes, and the radio's screen after steps 3–6.

### 9700-T1-02 Scope waveform over USB: format, speed setting and rate

**Radio:** IC-9700.

**Settles:** claim 15 (475 points in 11 divisions, emulator); that `27 11` answers `FA` on USB
unless the USB speed is 115200, and how "Auto" behaves, which the emulator cannot show because it
makes no line edges ("How 'Auto' baud is measured", [../../ic9700/open-questions.md](../../ic9700/open-questions.md),
CI-V and LAN); the sweep rate at each Sweep Speed.

**Equipment:** PC on USB (A).

**Procedure:**

1. CI-V USB Port = Unlink from [REMOTE]; CI-V USB Baud Rate = 9600. Host at 9600. `27 10 01`,
   then `27 11 01`. Note the reply.
2. CI-V USB Baud Rate = 115200, host at 115200: `27 11 01`; log `27 00` for 60 s; then each Sweep
   Speed for 30 s.
3. CI-V USB Baud Rate = Auto, host at 115200. Send `19 00` a few times, then `27 11 01`. Note the
   reply and whether data flows.
4. `27 11 00`. Put the baud setting back.

**Expected:** step 1 `FA`; step 2 `FB`, sweeps of 11 frames (a 12-byte header, nine of 50 points
and one of 25), values 0–160; step 3 `FB` if "Auto" settles on 115200 from the controller's
traffic (**inferred**).

**Record:** replies; the log; frames and points per sweep; sweeps per second at each speed.

### 9700-T1-03 RS-BA1: the second client, and the 48,000 B/s case

**Radio:** IC-9700 (Ethernet).

**Settles:** "One client at a time" on [../civ/rs-ba1.md](../civ/rs-ba1.md), confirmed (radio) from
design notes but with "no capture of the second client"; what the second of the firmware's two
connection slots is for ("Two slots against one client", [../../ic9700/civ.md](../../ic9700/civ.md));
claim 5, no audio when rate × channels × bytes is exactly 48,000 B/s
([../../ic9700/open-questions.md](../../ic9700/open-questions.md)).

**Equipment:** two PCs or two clients on one PC (GM4BRI's client and wfview); tcpdump on the PC
side, filtered to the radio's address and UDP 50001–50003.

**Procedure:**

1. Start the capture. Connect client 1 and let it open audio and CI-V.
2. Connect client 2 with the same credentials. Watch what it is told; leave it 30 s.
3. Disconnect client 2 cleanly, then client 1 cleanly.
4. Connect client 1 asking for receive audio at 24 kHz, 16-bit, mono (48,000 B/s). Then 24 kHz
   8-bit mono (24,000 B/s), then 48 kHz 16-bit mono (96,000 B/s), 30 s each, disconnecting
   cleanly between.
5. Do not try wrong passwords (whether the radio locks an account is not known).

**Expected:** client 2 logs in and receives the capability record, then a connection-info packet
with busy = 1 and client 1's name and address, and no stream ports (reported by GM4BRI's client
and kappanhang). At 48,000 B/s, no audio (Hamlib, measured on an IC-7610 and an IC-9700); at the
other two rates, audio.

**Record:** the capture files; client 2's screen; for each rate, whether audio arrived and the
packet sizes.

### 705-T1-01 Switched off with USB or DC connected

**Radio:** IC-705.

**Settles:** gap F11 on hardware: what a switched-off radio does with a charger or USB attached.
The emulator first restarted by watchdog every 4.1 s with USB in; that was two missing board
inputs, and with them modelled the radio charges while off and POWER switches it on
([../../ic705/emulator.md](../../ic705/emulator.md), "The charger-attached off state"). This
test checks that on a real radio, and so the reasoning behind forum claim 1, that SQ6EMM's slot
switch cannot work with USB connected ([../../ic705/open-questions.md](../../ic705/open-questions.md)). Nothing here tries the
slot switch.

**Equipment:** PC with `udevadm monitor` and `dmesg -w`; a USB charger with no data lines (a
plain wall charger); the DC supply, ideally one that shows current; camera.

**Procedure:** for each of the cases below, switch the radio off, watch for two minutes, then
press POWER once briefly and note what happens.

| Case | Connected |
|---|---|
| a | battery only |
| b | battery and USB to the PC |
| c | battery and the USB wall charger |
| d | battery and DC, battery not full (charging) |
| e | battery and DC, battery full |

During the two minutes film the LEDs, keep the host logs, and note the supply's current.

**Expected:** no periodic restart in any case (the corrected emulator); the old 4.1 s cycle, if
a real radio did show it, would appear as the USB device appearing and disappearing on the host,
or a current pulse on the supply, every few seconds in case b. Pages say
"a real radio charges while off and switches on from there"; nothing more is known.

**Record:** per case, LED behaviour, any periodic USB events (and their period), any periodic
current change, and what the POWER press did.

### 705-T1-02 CI-V over USB: the emulator's results, on the radio

**Radio:** IC-705 (`A4`).

**Settles:** C5 and claim 6, that `26 00`, `26 01` and `06` all set WFM (refuting a Hamlib commit;
[../../ic705/open-questions.md](../../ic705/open-questions.md)); the basic replies the emulator's
21 checks cover, apart from its service-block reads, which are not sent here.

**Equipment:** PC on USB Serial Port A.

**Procedure** (each frame `FE FE A4 E0 … FD`; wait for each reply):

| Step | Send | Expected (emulator, E1.40) |
|---|---|---|
| 1 | `19 00` | `19 00 A4` |
| 2 | `05` 98.000.000, then `06 06 01` (WFM), then `04` | `FB`, `FB`, WFM |
| 3 | `26 00 06 00 01` (selected VFO: WFM, data off, FIL1) | `FB` |
| 4 | `26 01 06 00 01` (unselected VFO) | `FB` |
| 5 | `05` 14.100.000, then `06 06 01` | `FB` (WFM accepted at 14.1 MHz too) |
| 6 | `03`, `04` | the frequency and mode just set |

Put the frequency and mode back.

**Record:** replies as bytes; the release.

### 705-T1-03 RS-BA1 over WLAN: identity and one client

**Radio:** IC-705.

**Settles:** claim 4 on GM4BRI's own radio: that an IC-705 identifies itself with "IC-705",
"ICOM_VAUDIO", CI-V `A4` and a GUID whose last six bytes are the MAC
([../../ic705/open-questions.md](../../ic705/open-questions.md)); on
[../civ/rs-ba1.md](../civ/rs-ba1.md) the IC-705 rows are "reported" (GM0OTB's radio and
kappanhang's captures), and a capture here makes them confirmed (radio). Also whether the
IC-705 gives its streams to one client at a time, as the IC-9700 does.

**Equipment:** as 9700-T1-03, with the radio on the station Wi-Fi (or its AP mode).

**Procedure:** as 9700-T1-03 steps 1–3. Then from the capture, decode the capability record.

**Expected:** name "IC-705", CI-V `A4`, "ICOM_VAUDIO", a 16-byte GUID ending in the MAC's six
bytes; a second client told busy.

**Record:** the capture; the decoded fields (MAC kept private: record only whether it matches).

### 705-T1-04 Transmitting with the USB CI-V port open (optional)

**Radio:** IC-705.

> **Warning.** This keys the transmitter. As 7300-T1-03: dummy load, lowest RF POWER, SSB with
> no audio, an amateur band, a few seconds at a time.

**Settles:** gap X5, whether the emulator's refusal to transmit once USB CI-V has enumerated is
the firmware's behaviour or the model's ([../../ic705/open-questions.md](../../ic705/open-questions.md),
"The emulator"). Owners transmit with USB connected every day, so a pass here says the emulator
is wrong.

**Procedure:** battery fitted, USB to the PC and the CI-V port open. Key with PTT, then with
`1C 00 01` and unkey with `1C 00 00`. Repeat with the battery fitted but USB disconnected, and,
separately, with USB as the only power (no battery, no DC) if the radio allows it.

**Expected:** keys with USB connected and a battery or DC (common experience). On USB power alone
the radio refuses to transmit (stated on [../../ic705/emulator.md](../../ic705/emulator.md)).

**Record:** per case, whether the TX indicator lit, the `1C 00` replies, any message shown.

### 7610-T1-01 CI-V: guide against firmware table

**Radio:** IC-7610 (`98`).

**Settles:** "`15 07` and the `29` prefix: guide or table?" (the guide says `15 07` accepts the
Main/Sub prefix; the 1.44 and 1.45 tables do not mark it,
[../../ic7610/civ.md](../../ic7610/civ.md), "Radio-specific notes"); that `1A 0B` is accepted only
on [USB 2] ([../../ic7610/civ.md](../../ic7610/civ.md), "[USB 2]: the I/Q port's own CI-V").

**Equipment:** PC on USB (A) or (B), whichever ALL-T1-01 found answering; the [REMOTE] interface.

**Procedure** (each frame `FE FE 98 E0 … FD`; wait for each reply):

| Step | Port | Send | Expected |
|---|---|---|---|
| 1 | USB | `19 00` | `19 00 98` |
| 2 | USB | `15 07` | overflow status |
| 3 | USB | `29 00 15 07`, then `29 01 15 07` | the guide: Main's and Sub's status; the table: `FA` |
| 4 | USB | `1A 0B` (read) | `FA`: [USB 2] only |
| 5 | USB | `16 5E` (read Main/Sub tracking) | a reply (in the guide and the table) |
| 6 | [REMOTE] | `27 11` (read) | `FA` or a read; waveform output is never on [REMOTE] |

**Record:** replies as bytes.

### 7610-T1-02 Scope waveform over USB and LAN

**Radio:** IC-7610.

**Settles:** the documented 689 points, values 0–200, fifteen USB divisions (header of length 15,
13 of 53, a last of 42) and one LAN division of length 704
([../civ/command-reference.md](../civ/command-reference.md)), none of which any emulator produces;
the sweep rate at each Sweep Speed; the dual-scope output.

**Equipment:** PC on USB (unlinked, 115200); for LAN, GM4BRI's client with a capture.

**Procedure:** as 7300-T1-02, then the same over LAN with the client's scope stream, and once with
the dual scope shown.

**Expected:** as above; rates not documented.

**Record:** as 7300-T1-02, for each port.

### 7610-T1-03 RS-BA1 on the IC-7610

**Radio:** IC-7610 (Ethernet).

**Settles:** claims 8, 9 and 19 in [../../ic7610/open-questions.md](../../ic7610/open-questions.md):
the 16-byte header, packet types, 500 ms ping and log-in; the capability record (`0x073F`
Ethernet, receive rate bitmap `0x8B01`); no audio at exactly 48,000 B/s. Also one client at a
time. Nothing about the protocol has been measured on an IC-7610 ([../../ic7610/civ.md](../../ic7610/civ.md),
"Disagreements and open points").

**Procedure:** as 9700-T1-03, all steps. Set "Network Radio Name" and note it.

**Expected:** the same protocol as the IC-9700's, with name "IC-7610" (the default) and CI-V `98`.

**Record:** as 9700-T1-03, plus the decoded capability record.

### 7610-T1-04 I/Q on [USB 2] (optional)

**Radio:** IC-7610 (firmware 1.20 or later).

**Settles:** claim 3, that enabling I/Q is just `1A 0B 01` and replies are padded with `FF` to a
multiple of four bytes ([../../ic7610/open-questions.md](../../ic7610/open-questions.md)); with
ALL-T1-01, claims 1 and 2. Receive only.

**Equipment:** USB 3 port; FTDI D3XX library; a small program or HDSDR with Icom's plug-in.

**Procedure:** send `FE FE 98 E0 1A 0B 01 FD` (already eight bytes, so no padding) on endpoint `0x02`;
read the reply on `0x82`; read I/Q on `0x84` for 10 s; then `1A 0B 00`.

**Expected:** reply `FE FE E0 98 FB FD FF FF`; a steady I/Q stream; it stops after `1A 0B 00`.

**Record:** the reply bytes; the data rate; whether the stream stopped.

### 7610-T1-05 The [EXT KEYPAD] mute (optional)

**Radio:** IC-7610.

**Settles:** claim 24, that shorting ring to sleeve on [EXT KEYPAD] mutes transmit and receive
(AB4OJ/NN1C; the service manual describes a mute switch on this jack,
[../../ic7610/open-questions.md](../../ic7610/open-questions.md)). Receive only.

**Procedure:** receive a steady signal at a normal volume. Insert a 3.5 mm stereo plug wired
ring to sleeve through a push switch; press it; release it.

**Expected:** receive audio mutes while pressed.

**Record:** whether audio muted, any icon shown.

## Tier 2: writes that Icom supports

> **Warning for the whole tier.** Each test here writes to the radio through a function Icom
> documents for owners: the SD-card firmware updater, the reset menu, Load Setting. None touches
> the bootstrap or the alignment as far as the code shows, but each can lose settings, and an
> update interrupted at the wrong moment can need a factory repair (Icom's wording) or a
> desolder (these pages). Before each: ALL-T0-03's settings file saved and copied off the card,
> versions noted, stable supply, and time to finish without being called away.

### ALL-T2-01 An official upgrade

**Radios:** any, when it is behind Icom's latest release. Upgrades only: no downgrade, no
cross-region file, no IC-7300 crossing of 1.11. On the IC-7610, respect Icom's stepping stones
([../firmware/update-mechanism.md](../firmware/update-mechanism.md), "Version steps and
downgrade limits"). If a radio is already current, the test waits for Icom's next release.

**Settles:** IC-9700: the settings conversion from 1.31 on, so far run only in the emulator
(1.30 → 1.31, 1.24 → 1.31), and "1.31 → 1.50 should convert the same way (not run)"
([../../ic9700/eeprom.md](../../ic9700/eeprom.md), "Settings layouts and what a version change
does"; [../firmware/settings-eeprom.md](../firmware/settings-eeprom.md)). A radio on 1.31–1.44
going to 1.50 crosses V4.72 or V4.92 to V5.41. IC-7300: 1.42's conversion from older signatures
(confirmed in the emulator from 1.14, 1.30, 1.40). IC-705: conversion from 1.26 on. For all:
the stages and restart as in ALL-T1-06, on a real version change; on the IC-9700 and IC-705,
whether a DSP, FPGA or DV-DSP stage appears when those versions change.

**Equipment:** as ALL-T1-06.

**Procedure:**

1. Before: set and photograph a handful of distinctive settings (a frequency and mode on each
   VFO, display type, backlight, language, MY CALL, a named memory, a CI-V setting). Save Setting
   in the current form, and copy it off the card.
2. Run the update as ALL-T1-06 steps 1–3, with ALL-T1-05 at the start.
3. After the restart, check each setting from step 1 and photograph the version page.

**Expected:** an upgrade across a signature change keeps the settings (IC-9700 from 1.31,
IC-7300 1.42, IC-705 from 1.26); stages as ALL-T1-06, plus a unit stage when a unit's version
changes; restart without a key press.

**Record:** from and to releases; the file's SHA-256; stage texts and durations; each setting
kept or reset; the new version page.

### 7610-T2-01 An IC-7610 update: what it writes

**Radio:** IC-7610. The same release or an upgrade, as Brian chooses.

> **Extra warning.** Whether every IC-7610 update rewrites the RF-FPGA flash (IC9651) and the
> display CPU's flash (IC6211), or only on a version change, is not known; both are single
> copies, and what a power cut during either does is unknown
> ([../../ic7610/backup-and-recovery.md](../../ic7610/backup-and-recovery.md)). The bootstrap
> is identical from 1.30 to 1.45, so it is not written. Treat this as a full update.

**Settles:** "Does every update rewrite IC9651 and IC6211, or only on a version change?" and the
four update targets against three container domains
([../../ic7610/open-questions.md](../../ic7610/open-questions.md), Firmware and images;
[../firmware/update-mechanism.md](../firmware/update-mechanism.md), "IC-7610: four update targets
or three domains"); the YES hold (ALL-T1-05) and the restart on this radio.

**Procedure:** as ALL-T2-01, filming every stage message. If it is the same release, the stage
list is the answer: a stage for the FPGA or Sub CPU when nothing changed means it is rewritten
every time.

**Expected:** Icom's manual names four targets (main CPU, sub CPU, front CPU, FPGA). Which stages
appear on a same-release update is not known.

**Record:** each stage's text and duration; whether a front-CPU stage appeared; the version page
afterwards.

### 7300-T2-01 Partial reset and All reset, with a settings backup

**Radio:** IC-7300.

**Settles:** two disagreements between the manual and the code
([../../ic7300/eeprom.md](../../ic7300/eeprom.md), "Resets"; "Settings and calibration" in
[../../ic7300/open-questions.md](../../ic7300/open-questions.md)): which reset keeps MY CALL (the
code's "All" keeps it and its "Partial" clears it, the reverse of the manual), and whether a
Partial reset wipes the User Band Edges (the code wipes them in both); and on a radio, the
emulator's finding that 1.40 and later's All reset sets CI-V USB Port to Unlink (the last row of
the claims table there).

> **Warning.** All reset returns every setting to default, including REF Adjust (the user
> frequency trim; not the factory alignment). Write down REF Adjust's value first. The radio is
> put back with Load Setting ALL from the file saved in step 1.

**Procedure:**

1. Save Setting; copy it off the card. Note REF Adjust, CI-V USB Port, and the User Band Edge
   settings.
2. Set MY CALL to something distinctive; enter one User Band Edge; set one fixed scope edge; store
   one memory. Save Setting again (file 2).
3. SET > Others > Reset > Partial reset. Record each item from step 2 and `1A 05 0074`.
4. Load Setting > ALL from file 2. Restart. Confirm step 2's items are back.
5. SET > Others > Reset > All reset. Record each item from step 2, REF Adjust and CI-V USB Port.
6. Load Setting > ALL from file 1. Restart. Check REF Adjust and CI-V USB Port are as in step 1.

**Expected:** by the manual (Full Manual p. 14-4), Partial keeps memories, MY CALL, the keyer and
RTTY memories, User Band Edge, REF Adjust, fixed edges and presets; All keeps nothing. By the
code, User Band Edges are wiped in both, and MY CALL survives the reset the code calls "All".
After All reset, CI-V USB Port reads Unlink from [REMOTE] (`01`).

**Record:** a table of each item after each reset; the `1A 05 0074` replies.

### 7610-T2-02 Partial Reset on the IC-7610

**Radio:** IC-7610.

**Settles:** "What Partial Reset keeps" ([../../ic7610/open-questions.md](../../ic7610/open-questions.md),
EEPROM and calibration), untraced in the code.

**Procedure:** as 7300-T2-01 steps 1–4, with the Partial Reset only, and with the IC-7610's own
items added to step 2 (antenna memory, a REF Adjust note, DPD state if used). Restore with Load
Setting > ALL.

**Expected:** the list in the IC-7610 manual's reset section; nothing in the code to compare yet.

**Record:** each item kept or reset.

### 7300-T2-02 "DSP/FPGA firmware is wrong version": power cycles before re-updating (only if it happens)

**Radio:** IC-7300, and only one that already shows the message after an update. Nobody should
create that state to run this test.

**Settles:** H4 in [../../ic7300/open-questions.md](../../ic7300/open-questions.md), HB-7300's
report from a forum thread that the message can clear by itself after a few full power cycles.
The emulator cannot decide it, because its DSP is a model. The code says what to expect: the
boot check (`0x2002a3c0`) runs on every boot against versions the DSP and FPGA have just
reported, so a power cycle can clear the message only if what they report changes
([../../ic7300/firmware.md](../../ic7300/firmware.md), "Version checks against the DSP").

> **Warning.** Step 3 is an official update on a radio whose DSP-side images may be
> part-written. It is what Icom's own message asks for and what the emulator shows still works
> (claim 7), but take ALL-T0-03's settings file first, and use a stable supply.

**Equipment:** camera; ALL-T0-01's version record from before the update, if there is one.

**Procedure:**

1. Photograph the message. Close it, then SET > Others > Information > Version: photograph all
   five versions (Main CPU, Front CPU, DSP Program, DSP Data, FPGA).
2. Remove the SD card. Switch off with POWER, remove DC for 30 s, reconnect and power on.
   Repeat five times, noting each time whether the message appears, and photographing the
   Version page.
3. Only then, put a stock `.dat` of the main release on the card and run SET > SD Card >
   Firmware Update; note the stages shown (a DSP/FPGA stage is expected) and the versions
   afterwards.

**Expected:** by the code, the message appears on every boot in step 2 and the DSP/FPGA
versions stay the same, and step 3 clears it. If the message clears while the versions shown stay
the same, the version read was transient and HB-7300's report is confirmed. If the versions
change, a pending DSP/FPGA write completed. If nothing changes until step 3, the report is
refuted for this radio.

**Record:** the five versions before, at each cycle and after; whether the message appeared at
each boot; the stage texts in step 3; how the radio came to be in this state (which update,
interrupted or not).

### ALL-T2-02 Load Setting: a round trip

**Radios:** all four.

**Settles:** that a radio restores what it saved, including the options Load Setting offers
([../firmware/sd-card.md](../firmware/sd-card.md), "Settings files"; on the IC-7610, "REF IN, REF
Adjust" and "DPD Adjust" as separate options, [../modding/risks.md](../modding/risks.md), the
EEPROM row). It also checks that the backup every other test relies on actually works, which is
worth knowing before it is needed.

> **Warning.** Load only a file this radio saved, on this release, unedited. Never a file from
> another radio (it would carry that radio's settings and, on the IC-7610, its REF and DPD
> adjustments), never a file edited on a PC.

**Procedure:**

1. Save Setting (file A).
2. Change three or four visible settings and one memory.
3. Load Setting > Select: photograph the list of options, then back out. Load Setting > ALL from
   file A. Restart when asked.
4. Check the changed items are back, and save file B; compare A and B on the PC as in ALL-T0-03.

**Expected:** everything back; A and B equal apart from any date or comment line.

**Record:** the option list; each item restored or not; the A/B comparison.

## Tier 3: bench work on a spare board

> **Warning for the whole tier.** This tier connects a programmer to a flash chip. It is outside
> the safety rules for every other tier and is never done on the station radio. Use a spare
> IC-7300 main unit (or a spare radio) whose loss is acceptable. A mistake here can leave the
> board dark, and the only ways back are the programmer itself, JTAG through J491, or
> desoldering IC391.

### 7300-T3-01 IC391 read in circuit with a clip, the CPU held in reset

**Radio:** a spare IC-7300 main unit, unpowered. Bench only.

**Settles:** H5 in [../../ic7300/open-questions.md](../../ic7300/open-questions.md), HB-7300's
in-circuit route for backing up the boot flash. The parts that make the reset half safe are on
the schematic: J491 pin 2 is `RESET`, driven by IC371 (NJU7704, open-drain, pulled up by R371,
10 kΩ) and by S371, which shorts it to ground, so grounding pin 2 to pin 10 does what S371 does.
IC371 also holds `RESET` low by itself while the 3.3 V rail is below about 2.8–3.0 V
([../../ic7300/hardware.md](../../ic7300/hardware.md), "Power"). The open point is the
programmer having to power the whole 3.3 V (`H3R3V`) rail through the chip's supply pin, which
is why clips fail on the IC-705.

**Equipment:** as the Equipment table, 7300-T3-01 row; multimeter.

**Procedure:**

1. With the board unpowered, meter J491 pin 1 to pin 10 and pin 2 to pin 10, and note both
   (as 7300-T0-02).
2. Ground J491 pin 2 to pin 10 with a jumper.
3. Clip IC391 with the SOIC-8 clip on a 3.3 V programmer. Put the second meter in series with
   the programmer's 3.3 V line; note the current drawn, and the rail voltage at J491 pin 1.
4. Identify the chip: `flashrom -p ch341a_spi` (or the FT2232H programmer's name) must report
   `EN25Q64`, ID `1C 70 17`. Stop if it does not.
5. Read twice: `flashrom -p ch341a_spi -c EN25Q64 -r a.bin`, then the same to `b.bin`.
   `sha256sum a.bin b.bin` must match, and each file must be 8,388,608 bytes.
6. Check the dump: `0x0` onward is not all `ff`, and the 16 bytes at `0x7f0000` are the slot tag
   `SX3765 V1.00-003` or all `ff`.
7. **Write test, only with two matching reads:** `flashrom -p ch341a_spi -c EN25Q64 -w a.bin`, a
   write of what is already there. Then read `c.bin` and compare it with `a.bin`. This is the
   riskiest step: a fault during it can leave the board dark.
8. Remove the jumper and the clip, power the board (or the radio it is in) and check that it
   boots.

**If the rail sags below about 3.0 V, or the two reads differ:** stop. The fallback is to power
the board from its own supply with `RESET` held low through the jumper, and connect only the
programmer's data lines and ground (no 3.3 V wire), so the programmer no longer feeds the rail.

**Expected:** unknown; this is what the test finds out. The ID and dump checks in steps 4–6 are
what the pages predict for an IC-7300.

**Record:** the meter readings of step 1; the programmer's current and the rail voltage; the ID
reported; the two (or three) SHA-256 values and sizes; the checks of step 6; whether the board
booted; whether the fallback was needed.

## Not in this plan, and why

| Wanted for | Why not here |
|---|---|
| The IC-7300 EEPROM's Identification Page (`0x58`), claim 9; a full EEPROM image | needs a probe or programmer on the EEPROM bus; clipping it has already lifted a pad on one radio ([../../ic7300/backup-and-recovery.md](../../ic7300/backup-and-recovery.md)) |
| The first JTAG session on J491; the CPU clock (FRQCR); the EN25Q64's protection | connects a probe; a separate, deliberate exercise after 7300-T0-02 has passed (the clip route is 7300-T3-01, on a spare board only) |
| The IC-7610 adjust-mode photographs suggested on its backup page | every action in adjust mode writes alignment |
| The RF ADC's clock, the IC-705's converter clocks (H2), the IC-9700's X1611 frequency | probing a powered, open board |
| `2A 00`, `1C 05` on the IC-7610, `27 13` on the IC-9700, `1A 05 0351` | in no Icom document; the rule above sends only documented frames |
| IC-9700 claim 17 (REF IN) and the drift claims | needs an external reference and long runs; low value for the risk-free tiers |
| SQ6EMM's slot switch timing on a real IC-9700 or IC-705 | only if Brian installs his firmware, as a separate exercise |
| A power cut during an update | the one thing the emulators are for |

## Disagreements and open points

- **"Confirmed (radio)" outside the LAN page.** The README's marks table describes it only for
  [../civ/rs-ba1.md](../civ/rs-ba1.md). This plan uses it set-wide in the same sense; the README
  should say so when the first result from this page lands.
- **The IC-9700's half-open session.** Claim 8 in [../../ic9700/open-questions.md](../../ic9700/open-questions.md)
  is "not tested", while [../civ/rs-ba1.md](../civ/rs-ba1.md) already records a stale session
  holding the radio for 35–81 s (confirmed (radio)). No test is listed for it here; the open
  question's row is behind the LAN page.
- **Timing instead of reading.** ALL-T1-06 and 7610-T2-01 infer what the updater wrote from how
  long each stage takes and which stages appear. That is evidence about the writes, not a read
  of the flash; a result there confirms the slot rule only as far as the timing can.
- **USB SEND polarity.** The pages call the CPU inputs "active high" and the CP2102's modem lines
  are conventionally active low; 7300-T1-03 records the host-side state that keys, which is what
  a program needs, and leaves the board-level polarity to the schematic.
- **Which radios GM4BRI has to hand** decides which tests can run; the IC-9700 is the one already
  measured over LAN.

## Evidence

| Item | Source | Confidence |
|---|---|---|
| The facts each test checks | the pages linked in each test's "Settles", and their Evidence tables | as marked there |
| The "confirmed (radio)" mark and its use | [../../README.md](../../README.md), "The evidence marks"; [../civ/rs-ba1.md](../civ/rs-ba1.md), "How this page grades its evidence" | confirmed |
| Out-of-scope writes and their consequences | [../modding/risks.md](../modding/risks.md); each radio's `backup-and-recovery.md` | as marked there |
| Update procedure, 1 s [YES], power-loss warnings | [../firmware/update-mechanism.md](../firmware/update-mechanism.md), "What the user does" (Icom's manuals as cited there) | confirmed |
| 7300-T2-02 and 7300-T3-01 procedures; the boot check's behaviour; J491 pin 2, IC371, S371 and IC391's ID | IC-7300 session test results, 23 Nov 2026, H4 and H5 (procedures written there; static reading of `0x2002a3c0`); IC-7300 Service Manual (S-15218XZ-C1), PDF pages 22, 64 | procedures untried; facts as marked on the linked pages |
| CI-V frames and expected replies | each radio's `civ.md` and `open-questions.md`; [../civ/command-reference.md](../civ/command-reference.md); Icom's CI-V reference guides as cited there | as marked per claim |

## Summary of tests

| Id | Radio | Tier | Settles | Time |
|---|---|---|---|---|
| ALL-T0-01 | all | 0 | unit versions shown; IC-9700 claim 22; IC-705 GPS and BT versions; IC-7610 unit mapping | 10 min each |
| ALL-T0-02 | all | 0 | serial range and version label for every result; IC-705 downgrade rule; IC-7610 claim 23 range | 5 min each |
| ALL-T0-03 | all | 0 | settings file format; IC-9700 claim 26; what `#CD` depends on | 30 min each |
| 7300-T0-01 | IC-7300 | 0 (case open, optional) | RF ADC marking (claim 6); IC391 footprint; diode population; J491 pin 1 | 1 h |
| 7300-T0-02 | IC-7300 | 0 (case open, optional) | J491 pulls metered (claim 4); cable orientation for a future JTAG session | 30 min (with 7300-T0-01) |
| 9700-T0-01 | IC-9700 | 0 (case open, optional) | X1611, IC311 and ADC markings | 1 h |
| 705-T0-01 | IC-705 | 0 (case open, optional) | H1 converter markings; H12 board | 1.5 h |
| 7610-T0-01 | IC-7610 | 0 (case open, optional) | ADC heat sinks; JTAG pads; IC9601/IC9602 fitted | 1.5 h |
| ALL-T1-01 | all | 1 | USB IDs and descriptors; IC-7610 claims 1, 5, 7 | 20 min each (+1 h idle on the IC-7610) |
| ALL-T1-02 | all | 1 | reference screens for the emulators; IC-7610 scope compositing | 30 min each |
| ALL-T1-03 | all | 1 | what the radio's Format writes; IC-7300 long file names | 20 min each |
| ALL-T1-04 | IC-9700, then all | 1 | wake time (IC-9700 claim 11); `FE` preamble needed; `FA` in standby | 45 min each |
| ALL-T1-05 | all | 1 (starts an update) | [YES] hold time (IC-9700 claim 20 and the others) | 5 min, within an update |
| ALL-T1-06 | IC-7300, IC-9700, IC-705 | 1 (runs the updater) | self-restart (IC-705 F10); slot rule by timing; same-release stages | 30 min each (1 h with the second run) |
| ALL-T1-07 | IC-7300, IC-9700 | 1 | `FC` jam and retries on [REMOTE] | 30 min each |
| 7300-T1-01 | IC-7300 | 1 | `27 1C`; `27 11` on [REMOTE]; `06` and FIL2; `1A 05 0074` | 20 min |
| 7300-T1-02 | IC-7300 | 1 | `27 00` USB format; sweep rates | 20 min |
| 7300-T1-03 | IC-7300 | 1 (keys into a dummy load) | USB SEND/Keying line levels (claim 13); keying on port open | 30 min |
| 9700-T1-01 | IC-9700 | 1 | claims 9, 10, 12, 13, 14, 16 | 30 min |
| 9700-T1-02 | IC-9700 | 1 | claim 15; `27 11` and baud; Auto baud; sweep rates | 30 min |
| 9700-T1-03 | IC-9700 | 1 | second client captured; claim 5 (48,000 B/s) | 45 min |
| 705-T1-01 | IC-705 | 1 | off state with USB or DC (F11; forum claim 1) | 30 min |
| 705-T1-02 | IC-705 | 1 | WFM by `26` and `06` (C5, claim 6) | 15 min |
| 705-T1-03 | IC-705 | 1 | RS-BA1 identity (claim 4); one client | 45 min |
| 705-T1-04 | IC-705 | 1 (keys into a dummy load, optional) | TX with USB CI-V open (X5) | 20 min |
| 7610-T1-01 | IC-7610 | 1 | `29` prefix with `15 07`; `1A 0B` only on [USB 2] | 15 min |
| 7610-T1-02 | IC-7610 | 1 | `27 00` USB and LAN format; sweep rates; dual scope | 30 min |
| 7610-T1-03 | IC-7610 | 1 | RS-BA1 claims 8, 9, 19; one client | 1 h |
| 7610-T1-04 | IC-7610 | 1 (optional) | I/Q enable and padding (claim 3) | 45 min |
| 7610-T1-05 | IC-7610 | 1 (optional) | [EXT KEYPAD] mute (claim 24) | 10 min |
| ALL-T2-01 | any behind the latest release | 2 | settings conversion on a real upgrade (IC-9700 1.31+ converters); unit stages | 45 min each |
| 7610-T2-01 | IC-7610 | 2 | which units an update rewrites; four targets against three domains | 45 min |
| 7300-T2-01 | IC-7300 | 2 | reset labels and MY CALL; User Band Edges; CI-V USB Port after All reset | 45 min |
| 7610-T2-02 | IC-7610 | 2 | what Partial Reset keeps | 30 min |
| 7300-T2-02 | IC-7300, only one already showing the message | 2 (ends with an official update) | H4: does "DSP/FPGA firmware is wrong version" clear with power cycles | 30 min |
| ALL-T2-02 | all | 2 | Load Setting restores what was saved; the backup works | 20 min each |
| 7300-T3-01 | a spare IC-7300 main unit | 3 (bench; clips a programmer to IC391) | H5: in-circuit read of the boot flash with the CPU held in reset | 2 h |
