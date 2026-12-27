# The IC-9700 in the emulator

icom-emu's `icom-ic9700` machine runs Icom's own IC-9700 firmware, unmodified, on QEMU with the
shared RZ/A1H models and an IC-9700 board. Every one of the 31 builds in the original test corpus boots to a clean
main screen once the emulated units report the versions that release expects. It takes touch,
keys, both knobs and the main dial through a control socket; it saves and restores settings in
file-backed EEPROMs; it mounts an SD card; it runs Icom's SD updater end to end, with official and
SQ6EMM files; it carries receive and transmit audio on the real SSIF streams; and SQ6EMM's FT8 app
decodes and transmits in it. It does not run the FPGA or the DV DSP: their registers and links
are answered by models that say what the firmware needs to hear. CI-V works on the [REMOTE]
jack (SCIF2) and the USB (A) port (SCIF0), each on a unix socket. Since 23 Nov 2026 the LAN works
too: the RZ/A1H's Ethernet controller and the LAN8710A PHY are modelled, the firmware takes an
address by DHCP from QEMU's user-mode network, and its RS-BA1 server answers on UDP 50001–50003
to icom-emu's own client and to an unmodified wfview. There is no [DATA] path yet. This page says
how to run it and what to expect; the family view is
[../common/tools/emulators.md](../common/tools/emulators.md) and the driving tools are in
[../common/tools/web-panels.md](../common/tools/web-panels.md).

## What is modelled

The board lives in icom-emu `machines/ic9700/hw/` (main branch). Each item was added because the
firmware stopped without it; the numbered "gates" in `machines/ic9700/notes/bring-up.md` record
the evidence.

| File | Models | How faithful |
|---|---|---|
| `ic9700.c` | the board: IC181 boot flash on SPIBSC0, IC331 on SPIBSC1 (`config-flash=` image, unbacked otherwise), 8 MiB SDRAM on CS3, EEPROMs on RIIC0 (and their bit-banged reads on P1_0/P1_1), the RX-8803 RTC on RIIC1 with its 1 Hz IRQ4, the power key on P1_5/IRQ5 with P4_11 held high, the CI-V busy inputs (P3_0 with IRQ2 for [REMOTE], P4_8 with IRQ0 for USB (A)) pulsed for each byte that arrives, 576 GIC interrupt IDs (`GICD_TYPER` ITLinesNumber 17, from a real IC-9700 readback) | parts and addresses as the firmware uses them; the busy pulses stand in for line edges |
| `ic9700_cs2.c` | the CPLD on CS2: the FPGA configuration handshake (nCONFIG, nSTATUS, CONF_DONE, INIT_DONE), the DV DSP's request line | enough to configure "an FPGA"; no bitstream is run |
| `ic9700_fpga.c` | the FPGA's read window on CS1: identity "Icom", the version (`fpga-version=`), and both scope units, which produce sweeps from a noise floor plus test carriers (`scope-signals=`, `scope-floor=`, `scope-sweep-ms=`) | the scope's scaling was measured against the LCD; the signal processing is not modelled |
| `ic9700_scif3unit.c` | Icom's **sub CPU** on SCIF3: framed register blocks, the GPIO handshake, versions (`version-a=` region string, `version-b=`), TX blocks | protocol as traced; what the real unit measures is not known |
| `ic9700_dvdsp.c` | Icom's **DV DSP** on RSPI0: parses the main CPU's frames and answers status, DV-frame and queue-room requests; versions (`version=`, `version-b=`) | protocol read from both firmwares; no vocoder or modem |
| `ic9700_front.c` | the front unit on SCIF4: identify, register mirror, keys, dials, pots, touch, and the `fpctl` control socket | protocol and timing as traced; see [front-panel.md](front-panel.md) |
| `ic9700_audio.c` | the FPGA's end of the SSIF links: MAIN/SUB receive audio from tones or WAV files (`main-tone`, `main-file`, …), transmit audio captured from SSIF0 | slot layout verified against the firmware; 96 kHz framing inferred |
| `hw/rza1/ether.c` (shared) | the RZ/A1H's ETHER: E-DMAC, E-MAC and TSU registers (hardware manual §26), descriptor rings both ways, ETHERI on GIC 359, MDC/MDIO out to a separate PHY through PIR; the cable is a QEMU NIC with `model=rza1h-ether`. Created only when the board sets the SoC's `has-ether` | every register of table 26.2 with its reset value; no CAM filter, PAUSE frames, checksum engine or transmit timing |
| `hw/parts/lan8710.c` (shared) | IC1901, the LAN8710A PHY at MDIO address 0: clause-22 frames decoded from the MDC/MDIO wires, the data sheet's registers, nRST from P9_0 (LAN_RSTL); the link partner is a 100 Mb/s full-duplex auto-negotiating switch | timing as the RZ/A1 drivers bit-bang it; one fixed partner |

**Names.** The file `ic9700_scif3unit.c` is the sub CPU and `ic9700_dvdsp.c` the DV DSP. The DV DSP
model replaced an earlier scripted stand-in called `ic9700_subcpu.c` (icom-emu `dcb27c2`), whose
name came from a guess the version dialogs later reversed. Older notes and logs use the old name.

## Running it

You need the QEMU build (`qemu/setup.sh`) and your own firmware files; nothing of Icom's is in
the repository.

1. **Build a flash image** from an official file or Icom's zip:
   `machines/ic9700/tools/build_flash.py 9700E150.dat flash.bin --json`. It decodes with SQ6EMM's
   decoder, writes the same image to both slots with the marker erased (as a radio that has had one
   update), and reports the header's unit versions, the main version and whether the image carries
   SQ6EMM's ICAP runtime (`stock` or `icap`).
2. **Run it.**
   - `run_vnc.py` boots headless, presses POWER once the firmware is in standby, and serves the
     LCD on VNC bound to the workstation's private network address only (default display `:9`).
   - `panel.py serve [--flash IMG] [--eeprom-seed DIR] [--sd CARD] [--firmware-dir DIR]` does the
     same and takes commands on a unix socket: `touch`, `tap`, `key`, `press`, `hold`, `enc`,
     `pot`, `bit`, `reg`, `shot`, `save-eeprom`, `power-off`, `hmp`, and anything the front
     unit's `fpctl` socket understands (`ptt`, `power`, …). `panel.py send CMD` sends one.
     `--civ SOCK` puts the [REMOTE] jack (SCIF2) on a unix socket and `--civ-usb SOCK` the USB (A)
     port (SCIF0); a controller then talks ordinary CI-V to address `A2h` at any speed.
   - `--firmware-dir` takes a directory holding `flash.bin` and `expected.json` and sets the
     emulated units' versions to what that release expects, so any of the 31 boots without a
     version dialog.
3. **Settings.** Blank EEPROMs give factory state, in Japanese. `make_seed.py` drives a running
   radio to English and saves the EEPROMs as the seed later boots copy; `save-eeprom` makes the
   current radio's settings the seed.
4. **SD card.** `--sd` takes a raw FAT32 image (the IC-7300's `build_sdcard.py` makes one). The
   radio creates `IC-9700\` with `Setting`, `Capture`, `QsoLog`, `Voice` and the rest. Update files
   go in `IC-9700\`; ICAP apps in `IC-9700\Apps\`.
5. **LAN.** `panel.py serve --net-fwd 50001` gives the radio a NIC on QEMU's user-mode network
   and forwards host UDP 50001–50003, on 127.0.0.1 by default (`--net-bind` to change it), to the
   radio's 50001–50003; `--net user` gives the NIC without forwards. Inside, the radio is
   10.0.2.15 by DHCP and the host 10.0.2.2. No tap, bridge or root is needed, and the radio is not
   on the real LAN. Without a NIC named `model=rza1h-ether` the PHY reports no link and the radio
   behaves as before, so a plain run has no cable. With QEMU directly:
   `-nic user,model=rza1h-ether,hostfwd=udp:127.0.0.1:50001-:50001,…` for each of the three ports.
   - **The radio's own settings must have the server on.** MENU > SET (page 2/3) > Network:
     "Network Control" ON (default OFF), and a "Network User1" ID and password; DHCP stays ON.
     Every item there is "Valid after Restart", so power off and on. icom-emu keeps a private seed
     with these set (user `emu`, password `emulator`); with a seed of your own, set them once on the
     touch screen and `save-eeprom`. The menu's touch points are in gate 27.
   - **Use base 50001 for wfview or RS-BA1.** The radio tells a client its serial and audio ports
     (50002, 50003) in the status packet, so a forward on other host ports suits only a client
     that takes all three (`icomlan.py --ctl B --civ B+1 --audio B+2`).
   - **Wait for the address before connecting**: the Network menu shows "ON (10.0.2.15)", or
     about 15 s of emulated time after power-on. A client that retries from power-on can fill the
     server's two session slots (see "Disagreements").
   - **Check it:** `lan_probe.py --port 50001` (are-you-there and are-you-ready, no log-in);
     `icomlan.py 127.0.0.1 --user U --password P probe` (log-in, capabilities, streams) or
     `freq`, `civ HEX`, `rx-audio`, `tx-audio`, `scope`; `wfview_check.sh 127.0.0.1 50001 U P`
     runs the unmodified wfview 2.03 headless and passes when it logs in, is granted both streams
     and gets a CI-V reply. All three refuse a non-loopback target unless told otherwise; never
     point them at a real radio.
   - Debug output: `RZA1H_DEBUG=ether,lan8710`.
6. **Batch runs and regressions** belong on a faster host: `machines/ic9700/tools/regress_boot.sh`. The regression boots E1.50 for 110 s, checks the
   version table the firmware builds in RAM, and compares the main screen with a reference image
   kept in the private firmware directory, with the clock masked.

Exploration tools: `boot_probe.py` (boot for N seconds, sample the PC, summarise unimplemented
accesses), `watch.py` (watchpoints on RAM addresses through the gdbstub), `keymap_sweep.py`,
`front_cpu.py` (the panel protocol as a stand-in on a socket; `-M icom-ic9700,front-cpu=external`).

## What works

- **Boot**: the original 31-build corpus from E1.05–E1.50 and J1.02–J1.50 reaches the main screen (gate 24). The six later-added E builds have [static coverage](firmware.md#releases). J builds
  need the sub CPU to report `2.10-J00`.
- **Input**: touch, every key, MAIN DIAL, MULTI, both AF and RF/SQL knobs; 40 of 40 taps register.
- **Audio**: all seven SSIF streams run without overruns once P2_9 (the word-select line the
  firmware waits on) is clocked at 96 kHz; MAIN and SUB receive audio from tones or files;
  transmit audio captured.
- **Scope**: sweeps on the MAIN scope from the FPGA model, at the right scale.
- **Settings**: kept across restarts; auto power-on after the update's watchdog reset.
- **The SD updater**: E1.50 → SQ6EMM v14 (44 × 64 KiB erased, 10,490 pages programmed, slot B
  byte-exact) and back to slot A. It always writes the slot it is not running, rewrites only the
  64 KiB sectors that differ, and switches to the slot it wrote: E1.50 over E1.50 wrote no slot
  sector, rewrote the marker and still switched slots, and a slot with one flipped byte had only
  that sector redone ([../common/firmware/update-mechanism.md](../common/firmware/update-mechanism.md)).
- **Power cuts during an update**: cut during the slot-B erase, the slot-B write or the marker
  rewrite, the radio booted slot A every time (claim 21).
- **SQ6EMM's apps**: ICAP FT8 decodes and transmits; touch on app screens needed a QEMU fix this
  machine's work found (PAR attributes after a short-descriptor translation), which the IC-705
  machine then used.
- **CI-V** on [REMOTE] and USB (A) (gate 26): `03` and `19 00` answer on both ports; wake from
  standby with `18 01` (first reply 5.7 s later, emulated time); `25`/`26`, `07`, `1A 00`/`01`/`07`
  and the USB scope sweep all ran ([civ.md](civ.md); claims 9–16 in
  [open-questions.md](open-questions.md)). [REMOTE] echoes every byte, USB (A) only when "CI-V
  USB Echo Back" is on.
- **The LAN** (gate 27): link up, "DHCP ON (10.0.2.15)" in the Network menu, no unimplemented
  access from ETHER or the PHY in a full boot. `lan_probe.py` gets I-am-here and I-am-ready;
  `icomlan.py probe` logs in ("FTTH"), reads the capabilities ("IC-9700", CI-V `A2`) and is
  granted streams on 50002/50003; `icomlan.py freq` reads 145.000.000 MHz over the LAN's CI-V
  stream; the unmodified wfview 2.03 passes `wfview_check.sh` (log-in, both streams granted, its
  `19 00` answered), in about a second of wall time once the radio has its address (run for this
  page, 23 Nov 2026, icom-emu `1b724c9`). What this confirms of the protocol is marked on
  [../common/civ/rs-ba1.md](../common/civ/rs-ba1.md).
- **Mode and TX traffic** can be watched: what FM ↔ FM-D, USB ↔ FM and TX on/off send to the
  FPGA, sub CPU and port-10 bus (gate 23; [signal-chain.md](signal-chain.md)).

## Known gaps

| Gap | Why it matters | What it would take |
|---|---|---|
| No auto-baud edges on the CI-V ports | the USB speed index (`0x2041753f`) stays 0, so `27 11` (scope output) answers `FA` until 5 is written there by hand | line edges timed as the drivers expect (the auto-baud reading is inferred) |
| No CI-V on [DATA] or USB (B) | [DATA] CI-V cannot be tried. The firmware side is now known statically: [DATA] is SCIF5 and fills mailbox 2 when DATA Function is CI-V; USB (B) is SCIF1 (the firmware study, [civ.md](civ.md)) | a far end for SCIF5, and DATA Function set to CI-V |
| SUB on/off **is** modelled (gap retired 24 Nov 2026) | `07 D1` was thought accepted with SUB off, unlike the radio; in fact it was a SUB-state mismatch, and the emulator refuses `07 D1` with `FA` when SUB is driven off, like the radio (`regress_suboff` on E1.50 and v14; [civ.md](civ.md)) | — |
| LAN on QEMU's user-mode network only | no tap or bridge, so the radio is not on a real segment; ICMP echo from the host does not work (ARP and DHCP are the "ping"); packets sent before DHCP are held and then delivered in a burst, which a real network would drop | a tap or socket backend where that matters; nothing in the firmware needs it |
| ETHER model omissions | no CAM filter, PAUSE frames, checksum engine (the firmware writes CSMR 0) or transmit timing | only if a test depends on them |
| LAN transmit and real receive audio not yet run | transmit audio, receive audio with a tone injected, retransmission and claim 5 (the 48,000 bytes/s trap) are untried over the emulated LAN; a 150 s session with two token renewals, silent receive audio and a refused second client did run (runs for this documentation, 23 Nov 2026) | `icomlan.py tx-audio`, and `rx-audio` with `main-tone` set |
| No FPGA signal processing | receive audio is injected, not demodulated from RF; filters, AGC and the 1.2 GHz fix cannot be studied by running | out of reach: the bitstream decodes but nothing runs it |
| No DV DSP inside | D-STAR voice and the modem are absent; the link answers only | a C55x emulator, or a higher-level model |
| IC331, sub-CPU and front-MCU update paths not exercised | the riskiest update steps are untested; their code is now read statically ([firmware.md](firmware.md), "The order of writes") | a release pair whose IC331 versions differ, run with an IC331 image; a mismatched front-MCU version |
| Real time is fragile under load | `--icount off` (real time, for a sound card or live audio) can crash the firmware when the host starves the emulator: tasks resume with the wrong CPU mode. A clock hold of 250 µs (`rt-hold-us`) makes it rare, not impossible; `-icount shift=1` never crashed (gate 29) | a host core to spare; or the exact, paced mode below |
| CPLD `+0` bits 3 and 5 (DV DSP control) not wired | the DSP's reset and "no DV" signalling are invisible | small |
| Debug headers, P4_11, the sub CPU's measurements | not looked at | the schematic and a trace |

## Disagreements and open points

- **Speed (this page's figure was stale).** This page gave "about 0.22 of real time with audio
  running" (gate 20, 22 Nov 2026), and the USB note 0.14–0.22. After the QEMU speed patches of
  23–24 Nov, the IC-9700 with its scope and audio running measured **1.15× real time** unpaced on
  the batch runner under exact timing (`shift=1,sleep=off`; icom-emu `machines/ic7300/README.md`, commit
  `dd3d72d`, the `ic9700-std` profile of `tools/speed_bench.py`). With the now-default
  `icount-align-nosleep` patch, `--icount shift=1,sleep=off,align=on` is both exact and paced to
  real time; that is how the IC-7300's live panel runs. The IC-9700's `panel.py` still defaults to
  `shift=1` (checked at main), so pass the paced form explicitly. The "6–9 s YES" hold of claim 20
  came from the old speed.
- **Tick rate versus wall time.** The firmware's hold is 125 ticks (claim 20), which the session
  took to be Icom's 1 s; that duration is inferred. The firmware study confirms the tick as 250 µs
  at the 32 MHz clock the firmware assumes, but whether the hold counter is divided further, as
  on the IC-7300 (where the same constant is 0.5 s), is not read. In `--icount off` mode the tick
  runs at 2,200–3,800 a second rather than 4,000, because the interrupt re-arms its compare after
  the audio pump and a late re-arm waits for the counter to wrap (gate 29).
- **The [REMOTE] SCIF fault (fixed).** Under `--icount off` CI-V on [REMOTE] could go dead for
  good: the driver re-initialises SCIF2 while bytes arrive, and the shared SCIF model did not
  raise the receive interrupt for a byte already waiting when the interrupt was re-enabled, as the
  chip does. Fixed in icom-emu `f61f4cf` ([../common/civ/civ-engine.md](../common/civ/civ-engine.md)).
- **IC331 contents in the model.** Without `config-flash=` the window is unbacked, which works
  because the FPGA model does not need a bitstream; tools that read IC331 through the radio need
  the decoded aux 3 domain supplied.
- **The earlier hazard** of the shared SCIF model's IC-7300 responders writing IC-7300 RAM
  addresses (gate 10) went with the SoC split of 21 Nov 2026, which moved both responders into
  `machines/ic7300/hw/` (icom-emu `hw/rza1/scif.c`, header comment); distrust IC-9700 logs from
  before it.
- **"The audio pumps never run."** icom-emu's `audio-path.md` §4 still carries that heading. It
  describes the state before P2_9 was clocked; `bring-up.md` gate 20 records the fix, after which
  all seven streams run without overruns. The Evidence table cited §4 for working audio until
  the audit of 23 Nov 2026; it now cites gate 20, and §4 only for the cause.

- **"No emulated radio exists yet."** icom-emu's `machines/ic9700/notes/lan-protocol.md`
  (commit `9331b99`) says so in its "Checked so far", and lists the client tools as tried only
  against wfview's own server. It was committed a quarter of an hour before the ETHER model; gate 27 of
  `bring-up.md` (`dfcda2b`) records the runs against E1.50. Its "Uncertain" list is partly
  settled by them (open magic `0x04` and the token reply's byte `0x14` on E1.50; see
  [../common/civ/rs-ba1.md](../common/civ/rs-ba1.md), "Disagreements"). Resolved upstream:
  icom-emu `3d89f9d` brings `lan-protocol.md` and gate 27 up to date with the wfview 2.03 pass and
  the refused second client.
- **The two-slot wedge.** A client retrying from power-on fills both of the server's slots,
  because QEMU's user-mode network holds the packets until DHCP and then delivers them together;
  the next client was answered about 70 s of emulated time (about 12 minutes of wall time) later.
  The slot rule is the firmware's; the burst is the emulated network's (gate 27, `1b724c9`).
  Connect after the radio has its address.

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| Board contents, properties | icom-emu `machines/ic9700/hw/ic9700.c` (header comment, properties), `ic9700_cs2.c`, `ic9700_fpga.c`, `ic9700_scif3unit.c`, `ic9700_dvdsp.c`, `ic9700_front.c`, `ic9700_audio.c` | confirmed (source, main branch) |
| DV DSP model replaces the scripted "sub CPU" | icom-emu commit `dcb27c2`; `machines/ic9700/notes/bring-up.md` gate 25 | confirmed |
| All 31 boot; J region string | `bring-up.md` gate 24 | confirmed (emulator, a batch runner) |
| Tools and options | docstrings of `build_flash.py`, `run_vnc.py`, `panel.py`, `make_seed.py`, `boot_probe.py`, `watch.py`, `regress_boot.sh`, `regress_check.py` in `machines/ic9700/tools/` | confirmed |
| Input reliability, audio, SD, settings, updater round trip | `bring-up.md` gates 19–21 (audio: gate 20); `machines/ic9700/notes/front-panel.md`; `audio-path.md` §4 for the cause of the earlier stall only | confirmed (emulator) |
| Updater writes the slot not running, skips identical sectors, switches every time | IC-9700 session test results, 22 Nov 2026, follow-up on inactive-slot rewrite | confirmed (emulator) |
| Power-cut behaviour | IC-9700 session test results, 22 Nov 2026, claim 21 | confirmed (emulator) |
| YES hold explained by tick rate | IC-9700 session test results, 22 Nov 2026, claim 20 | confirmed |
| FT8 decodes and transmits; PAR fix | IC-9700 session handover, 22 Nov 2026, §5; [../common/modding/sq6emm.md](../common/modding/sq6emm.md) | confirmed (emulator) |
| CI-V on [REMOTE] (SCIF2) and USB (A) (SCIF0); busy inputs; `--civ`/`--civ-usb`; no auto-baud edges | icom-emu `machines/ic9700/notes/bring-up.md` gate 26; `machines/ic9700/hw/ic9700.c`; `machines/ic9700/tools/panel.py` | confirmed (emulator) |
| CI-V commands run on it | IC-9700 session test results, 22 Nov 2026, follow-up on CI-V claims (claims 9–16) | confirmed (emulator) |
| Speed 0.22 of real time | `bring-up.md` gate 20 | superseded (measured locally, 22 Nov 2026, before the speed patches) |
| 1.15× real time unpaced with scope and audio; `align=on` paces exact runs; IC-9700 panel default `shift=1` | icom-emu `machines/ic7300/README.md` (commit `dd3d72d`); `machines/ic9700/tools/panel.py` on main | confirmed (measured; source) |
| Real-time crashes under starvation, `rt-hold-us`, tick rate in real time; SCIF RXI fix | `bring-up.md` gate 29 (commit `d16c653`); `hw/rza1/scif.c` (commit `f61f4cf`) | confirmed (emulator) |
| `07 D1` refused (`FA`) with SUB off and accepted (`FB`) with SUB on, radio and emulator alike (the 23 Nov "divergence" was a SUB-state mismatch) | IC-9700 session real-radio LAN run, 23 Nov 2026; `machines/ic9700/tools/regress_suboff.py` (icom-emu `6fcb3c9`) | confirmed (radio, SUB off) and (emulator, both states) |
| ETHER and LAN8710A models, `has-ether`, the NIC with `model=rza1h-ether`, LAN_RSTL on P9_0 | icom-emu `hw/rza1/ether.c` (`ca9542e`), `hw/parts/lan8710.c` (`4ee9299`), `machines/ic9700/hw/ic9700.c` (`9ea1ca0`) | confirmed (source, main branch) |
| `--net`, `--net-fwd`, `--net-bind`; `lan_probe.py` | `machines/ic9700/tools/panel.py`, `lan_probe.py` (commit `7afd3d0`) | confirmed |
| Network menu, settings for the emulator, DHCP, server answering, `icomlan.py` log-in and `freq`, slot wedge | `bring-up.md` gate 27 (commits `dfcda2b`, `1b724c9`) | confirmed (emulator, E1.50) |
| wfview 2.03 passes `wfview_check.sh`; `lan_probe.py` and `icomlan.py freq` pass | runs for this page, 23 Nov 2026: icom-emu at `1b724c9`, `panel.py serve --net-fwd 50001` with the network seed, Debian wfview 2.03-2 | confirmed (emulator, E1.50) |
| `icomlan.py`, `wfview_check.sh`, the client-side protocol note | `machines/ic9700/tools/icomlan.py` (`e88d1f3`), `wfview_check.sh` (`d5e1a11`), `machines/ic9700/notes/lan-protocol.md` (`9331b99`) | confirmed (tools) |
| Gaps | [../common/tools/emulators.md](../common/tools/emulators.md) ("Known gaps"); this page | confirmed |

Credits: the IC-9700 machine and its tools are the 9700 Emulator session's, built on jeskko's
IC-7300 emulator, its QEMU patches and tools (icom-emu, MIT; QEMU itself GPL-2.0). The firmware
decoder is SQ6EMM's (MIT). The batch runner is the IC-7300 session's.
