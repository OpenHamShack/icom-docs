# Driving an emulated radio: web panels, fpctl, CI-V, USB, rigctld and live RF

An emulated radio is only useful if something can press its keys, read its screen and talk to
it the way ham software talks to a real one. icom-emu does this in layers. At the bottom, inside
QEMU, each machine has a **front-panel control socket (fpctl)** that takes key, knob, touch and
PTT commands by name. These are the same verbs on all three radios, so one driver works for
each. Above that, small Python servers turn the socket and QEMU's screendump into a **web
panel** that can be used from a phone, since that is how Brian drives the sessions. The IC-7300
goes further. Its CI-V bus is shared over TCP for hamlib and `rigctld`. A USB serial port and
sound card let WSJT-X and fldigi use it as they would a real radio. And a **live receiver**
(a KiwiSDR or the workstation's SDRplay) can stand in for its missing front end. This page describes
each layer, how to start it, and what has been checked. Everything here binds to a private network or
localhost, because none of it has authentication.

See also: [emulators.md](emulators.md) (the machines themselves),
[../civ/overview.md](../civ/overview.md) (CI-V framing and transports),
[../modding/homebrew-sdk.md](../modding/homebrew-sdk.md) (apps in the IC-7300 panel).

## What exists per radio

| | IC-7300 | IC-9700 | IC-705 | IC-7610 |
|---|---|---|---|---|
| fpctl socket (name-level verbs) | yes | yes (`power auto`, four pots) | yes (no pots) | no |
| Browser panel | `webpanel.py`, port 8799, whole front panel | none; LCD on VNC (`run_vnc.py`, port 5909) and `panel.py` socket | `webpanel.py`, port 8805 | no |
| Screen to other programs | QMP screendump; the Mac app's bridge | VNC; the bridge | HTTP `/screen.png`; the bridge | — |
| Speaker audio out | `GET /audio.pcm` (s16le mono 48 kHz) | transmit capture in tools | tones and files in, not served | — |
| Microphone and transmit audio | `POST /mic.pcm`, `GET /txaudio.pcm`, PA meters | — | PTT line only | — |
| CI-V | REMOTE bus over TCP (`civ_hub.py`), rigctld | [REMOTE] and USB (A) on unix sockets (`panel.py serve --civ SOCK`, `--civ-usb SOCK`) | USB Serial Port A on a unix socket (`--civ SOCK`) | — |
| LAN (RS-BA1) | — (no network interface) | the radio's own server on UDP 50001–50003, forwarded from the host (`panel.py serve --net-fwd 50001`); clients `icomlan.py`, `lan_probe.py`, wfview (`wfview_check.sh`) | — | — |
| USB as ham software sees it | serial port + ALSA sound card (`usb_link.py`) | — | — | — |
| Live RF receiver | `--rf kiwi:` / `sdrconnect` / `file:` | — | — | — |
| Running as a service locally (22 Nov 2026) | `ic7300-webpanel`, `ic7300-rigctld` | — | `ic705-webpanel` | — |

## fpctl: the shared control socket

Every machine can take
`-chardev socket,id=fpctl,path=SOCK,server=on,wait=off`. That gives an ASCII line protocol with
one reply per command, `ok ...` or `err <reason>`. The socket is the shared `hw/parts/fpctl.c`,
with each radio's names in its own board file. The verbs were agreed across the IC-7300, IC-9700,
IC-705 and the Mac app:

| Verb | Does |
|---|---|
| `list` | the radio's key, encoder and pot names |
| `key NAME 1\|0` | key down or up |
| `press NAME [MS]` | down, then up MS guest milliseconds later (default 300) |
| `hold NAME` | a long press (1500 guest ms on the IC-7300, comfortably past both the manual's 1 s and M.SCOPE's 125-tick, 0.5 s threshold in the firmware) |
| `enc NAME ±N [exact]` | turn an encoder N detents, + clockwise; paced so no count is lost |
| `pot NAME 0..255` | set AF or RF/SQL |
| `touch X Y`, `release`, `tap X Y` | finger down or moved at LCD pixel X,Y (480 × 272), up, or a 150 ms tap |
| `power 1\|0` | POWER held or released |
| `ptt 1\|0` | transmit or receive, as a **state**: the TRANSMIT toggle is pushed only while the radio's own state differs |
| `status` | `radio=… power-led=… ptt=… transmitting=… keys=… touch=… vms=<guest ms>` |

Names are case-insensitive, with `.`, `/`, `-` and space folded to `_`, so `M.SCOPE` and
`m_scope` are the same key. **Holds and taps are timed on the guest's clock**, not the host's. The
firmware counts its own ticks (250 per second on the IC-7300; a long press of M.SCOPE is 125 ticks),
and on a loaded host a hold timed in wall time arrives too short. That is how the IC-7300's
"scope renders mini" bug turned out to be no bug at all: the long press had never reached the
firmware. The IC-7300 socket also keeps jeskko's byte-level verbs (`get`, `w`, `bit` and others)
on the front CPU's 32-byte report. `tools/fpctl_check.py` uses every verb and reads each effect
back from the radio.

## The web panels

### IC-7300 (`machines/ic7300/tools/webpanel.py`)

```
emu/.venv/bin/python3 machines/ic7300/tools/webpanel.py [--bind BIND-ADDR] [--port 8799] \
    [--sd IMG] [--eeprom FILE] [--civ-tcp HOST:PORT] [--audio] [--usb] [--rf SOURCE] \
    [--icount SPEC] [--flash IMG] [--tls-cert C --tls-key K]
```

The page is the radio's whole front panel. It has every key (held as long as a finger is down),
AF and RF/SQL, TWIN PBT, MULTI and MAIN DIAL as knobs to drag, POWER, a held PTT, a microphone,
the RF source picker, and a status bar showing the emulator's own clock speed. It boots QEMU with
`-display none`, takes the LCD by QMP `screendump`, and sends input over fpctl.

| Option | Adds | Why it is built this way |
|---|---|---|
| `--audio` | `GET /audio.pcm` (the speaker), a Sound button and AF slider; `POST /mic.pcm`, `GET /txaudio.pcm`, `POST /ptt`, `GET /tx` (Po, SWR, ALC, COMP, Id, Vd, temperature), `POST /swr` | The speaker is the fake DSP's mix: receive audio times the AF gain, plus key beeps (which the firmware sends as DSP tone commands, not audio) |
| PTT lease | the page's PTT is a lease it renews while held | a page that vanishes mid-transmission stops transmitting |
| `--eeprom FILE` | keeps settings across restarts; quitting switches the radio off first, including on SIGTERM/SIGINT (icom-emu `ed7f135`), so frequency and mode survive a restart | the radio writes its operating state (frequency, mode) only at power-off; menu settings as they change |
| `--tls-cert/--tls-key` | HTTPS | browsers give a page the microphone only over HTTPS or on localhost |
| Private sockets | every run's sockets in a private temporary directory | several emulators can run side by side; jeskko's tools used fixed `/tmp` paths and GDB port 1234 |

**Virtual time is not always wall time.** Under `-icount` the guest clock follows instructions,
not the host. Since the QEMU speed patches of 23 Nov 2026 an exact run (`shift=1,sleep=off`)
is faster than real time, 2.6–2.8× on an idle IC-7300 locally, and with `align=on`, now the
default and what the IC-7300 panel uses, it is paced to the wall clock (icom-emu
`machines/ic7300/README.md`, known issue 6, commit `dd3d72d`). The earlier figure here, 0.3 to
1.0 of real time, was from before the patches. A busy host can still fall behind, so a listener
should still buffer (150–300 ms is suggested) and tolerate gaps; when a listener lags, the IC-705's
speaker and web-panel audio now keep only the newest 40 ms rather than letting a backlog build
(icom-emu `205f29c`). For other programs, `/audio.pcm` is a plain stream of little-endian int16 at 48 kHz,
one channel, with no header. Chunk boundaries can fall inside a sample.

### IC-705 (`machines/ic705/tools/webpanel.py`)

Port 8805. Every control goes through QOM properties on the machine: touch, the 16 front keys in
the sub CPU's report, MAIN DIAL, the PBT, AF/RF-SQL and MULTI knobs, POWER, the mic PTT (P5_5) and
the receive-audio source. The HTTP API is `GET /screen.png`, `GET /controls`, and `POST` to
`/touch`, `/press` (with `long` for a 1500 ms hold), `/dial`, `/knob`, `/power`, `/af` and `/ptt`
(with a lease, as on the IC-7300).

`--civ SOCK` adds the radio's USB "Serial Port A (CI-V)" as a unix socket at SOCK: the bytes go
through the firmware's own USB stack ([../../ic705/civ.md](../../ic705/civ.md)), address `A4`.
Hamlib needs a tty, so put socat between them
(`socat pty,link=/tmp/ic705,raw,echo=0 unix-connect:SOCK`, then `rigctl -m 3085 -r /tmp/ic705`).
There is no CI-V hub or rigctld service for the 705 yet, so one client at a time.

### IC-9700 (`machines/ic9700/tools/run_vnc.py`, `panel.py`)

The LCD is served on VNC, bound to the workstation's private network address only. `panel.py serve` boots the radio,
presses POWER once the firmware is in standby, and takes commands on a unix socket: `touch`,
`tap`, `key`, `press`, `hold`, `enc`, `pot`, raw front-register writes, `shot`, `save-eeprom` and
`power-off`. Anything else goes through to the fpctl socket unchanged.

**The LAN.** `--net-fwd BASE` gives the radio's Ethernet a NIC on QEMU's user-mode network and
forwards host UDP BASE..BASE+2 (on `--net-bind`, default 127.0.0.1) to the radio's 50001–50003.
Loopback is the default on purpose: the radio's server accepts log-ins, and exposing it on a private network is a choice to make, not a default. The radio's Network Control must be on and a network
user set (see [../../ic9700/emulator.md](../../ic9700/emulator.md), "Running it"). Three clients
in `machines/ic9700/tools/`, all refusing a non-loopback target unless told otherwise:

- `lan_probe.py [--port 50001]` sends are-you-there and are-you-ready to the control port. No
  log-in; an answer proves the forward, the user-mode network, ETHER, the firmware's IP stack
  and its server.
- `icomlan.py HOST --user U --password P CMD`, a stdlib-Python RS-BA1 client: `probe`, `freq`,
  `civ HEX`, `rx-audio SECS OUT.wav`, `tx-audio IN.wav [--ptt]`, `scope N`; `--dump` hex-logs every
  packet, `--ctl/--civ/--audio` set the ports, `--open-magic 5` is kappanhang's CI-V open byte.
  `--selftest` runs offline against kappanhang's recorded IC-705 replies and the published
  scramble table. Exit 0 ok, 1 no answer, 2 protocol error or timeout.
- `wfview_check.sh HOST 50001 U P [SECS]` runs the unmodified Debian wfview 2.03 headless
  (`QT_QPA_PLATFORM=offscreen`, settings and home in a throwaway directory) and passes when its log
  shows the token accepted, both streams granted and a CI-V reply (the rig ID from `19 00`).
  It hides every audio device from wfview, because ALSA "default" locally is another session's
  emulator loopback card; wfview then carries on with CI-V, and its audio stream is still
  requested and granted.

wfview and RS-BA1 need base 50001: the radio tells clients its serial and audio port numbers, so
only a client that takes all three ports works through other forwards.

## CI-V over TCP and rigctld (IC-7300)

The machine's CI-V is the [REMOTE] jack's single-wire bus on SCIF0, bus echo included.
`tools/civ_hub.py` shares it with any number of TCP clients, as a real CI-V bus would, and
`webpanel.py --civ-tcp HOST:PORT` starts one:

```
rigctl -m 3073 -r HOST:PORT f                          # hamlib straight to the hub
rigctld -m 3073 -r HOST:PORT -t 4573                   # for flrig, WSJT-X, loggers
```

The hub sends each client's frames one at a time, each after the previous one's answer. On a
single-wire bus a frame arriving during an answer collides (the radio jams with `FC`). Without
that pacing, about one read in four was misread (14.1 MHz as 141 kHz). Checked: get and set
frequency, mode and RF power, PTT state, three clients at once, and 40 of 40 `03` reads
answered once the SCIF receive was paced at the byte time. `27 11 01` (scope output) answers NG
on [REMOTE], as Icom's manual says it should: waveform output is USB-only at 115200 baud.

## USB: the radio as ham software sees it (IC-7300)

A real IC-7300's USB socket is a CP2102 serial bridge (CI-V) and a PCM2901 sound card.
`tools/usb_link.py` makes the same pair on the host for a running panel (`webpanel.py --audio
--usb`, or beside one):

| Part | What it is | Use |
|---|---|---|
| Serial port | `$XDG_RUNTIME_DIR/icom-emu/ic7300-cat`, a pseudo-terminal joined to the CI-V hub; any baud rate | `rigctl -m 3073 -r /run/user/1000/icom-emu/ic7300-cat f`; one program at a time, or put `rigctld` on it |
| Sound card | ALSA `snd-aloop` card `IC7300`; programs use `plughw:CARD=IC7300,DEV=1` both ways | capture is the radio's audio; playback is the modulation input, which reaches the transmitter only when SET > Connectors > MOD Input selects USB (DATA MOD = USB for USB-D, as on a real radio) |
| Keying | CAT (CI-V `1C 00`) | WSJT-X "PTT Method: CAT" |

`snd-aloop` was chosen over a PipeWire session (the workstation runs neither PipeWire nor Pulse, and a
session daemon could take the real sound cards) and over a pure-ALSA route (alsa-lib cannot loop
one program's playback into another's capture without a server). It is one kernel module and no
daemon, loaded at boot by `/etc/modules-load.d/icom-emu-aloop.conf`. **DTR/RTS keying is not
available**: a Linux pseudo-terminal has no modem lines, so hamlib's DTR/RTS PTT fails. The card's
capture is the speaker, after AF gain and with beeps, where the real codec takes the receiver
before AF. Keep AF up.

Checked 22 Nov 2026 on live 20 m FT8 through a KiwiSDR: `usb_link_check.py` tunes 14.074 USB-D
with rigctl through the port, decodes 82–94 signals in two periods from the card's capture with
`jt9`, transmits an `ft8sim` message under CAT PTT and decodes it back from `/txaudio.pcm` (Po
32 W at -10 dBFS), and checks that nothing reaches the transmitter with DATA MOD = ACC. WSJT-X 2.7
itself ran against it, decoding live and keying the emulator to 96 W on Tune. From a Mac: CAT
over that rigctld, and audio through a virtual device (BlackHole) piped with `curl` and `sox`
(described in the IC-7300 README, not tried).

## Live RF: a real receiver behind the radio (IC-7300)

`webpanel.py --rf SOURCE` puts a real receiver behind the emulated radio, tuned wherever the
radio is tuned. Its audio is what the radio hears (speaker, audio scope, RTTY decoder), its
spectrum becomes the band scope and waterfall, and its passband level drives the S-meter.

| Source | Meaning |
|---|---|
| `kiwi:HOST[:PORT]` | a public KiwiSDR (`kiwi:` alone uses one on North Uist) |
| `sdrconnect` | the RSPdx locally through SDRconnect_headless (port 5454) |
| `file:IQ.wav` | a two-channel I/Q recording, offline |
| `off` | synthetic carriers and the tone again |

`GET /rf` gives the status and presets; `POST /rf {"source": ...}` switches. The bridge
(`rf_bridge.py`) follows the radio over CI-V: transceive broadcasts, plus a 20 s fallback poll,
because a faster poll collides with other programs on the single-wire bus. The scope's span and
centre come back from the FPGA model. The S-meter is the DSP's class-1 word mapped through the
calibration block. That block is zero in the emulator's EEPROM, so the bridge fills it (8 counts
per dB, S9 = -73 dBm) while a source is live, and only if it is empty. Measured locally: the
scope updates 20–70 ms after a retune. The bridge costs 1–2 % of a core on a KiwiSDR and about 9 %
on SDRconnect.

**Manners on shared receivers.** One KiwiSDR channel, identified as "icom-emu GM4BRI". The bridge
reads the Kiwi's `/status` first and stays away from one whose owner allows only browsers. It
backs off from 5 s to 5 min, waits 10 min when a Kiwi is full, and lets go after 10 min with
nobody using the emulator. On SDRconnect it records every setting it changes and restores them
on stop.

`tools/rf_bridge_test.py` (offline, about 4 minutes) checks the scope peak, the S-meter and the
fallback from a generated I/Q file. On 22 Nov the RTTY decode through it came out garbled on a
heavily loaded host, though the bridge's audio matched exactly. Live audio then needed
`--icount off`, which costs the firmware its timing; since 24 Nov the paced exact mode
(`align=on`) gives real-time audio without that cost on a host that can keep up, and the RTTY run
has not been repeated under it.

## Disagreements and open points

- **CI-V `27 00` scope output** cannot be checked from [REMOTE], and fixed-edge scope mode is not
  validated (the emulator's EEPROM has no fixed edges stored).
- **IC-9700 CI-V** runs in the machine on [REMOTE] (SCIF2) and USB (A) (SCIF0) (icom-emu
  `machines/ic9700/notes/bring-up.md` gate 26). `panel.py serve` exposes each as a raw unix
  socket (`--civ`, `--civ-usb`; commit `430b62c`), but there is no hub, TCP port or rigctld
  service as on the IC-7300. The IC-705's is a single USB serial socket (above). Its LAN is
  reachable instead, through the radio's own RS-BA1 server, by anything that speaks that
  protocol; Hamlib's network backend has not been tried against it.
- **The LAN's first minutes.** The emulated network holds every UDP packet for the radio until
  DHCP has given it an address, then delivers them at once, so a client retrying from power-on
  can fill the server's two session slots (icom-emu `machines/ic9700/notes/bring-up.md` gate 27,
  `1b724c9`). Connect after the address is up.
- **M.SCOPE hold: manual against firmware.** The Basic Manual (p. 5-3) says to hold M.SCOPE for
  1 second; the firmware queues a threshold of 125 UI ticks, 0.5 s at 250 ticks per second
  (icom-emu `notes/ui-menu.md`, "Push-or-hold dispatch"). Not timed on a radio. icom-emu's
  `machines/ic7300/README.md` fpctl table still calls the firmware's threshold 1 s.
- **The Mac route for audio** is documented but untried.

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| fpctl verbs, name folding, guest-clock holds | icom-emu `machines/ic7300/README.md` ("The front-panel control socket"); `hw/parts/fpctl.c` | confirmed (`fpctl_check.py`) |
| Exact mode faster than real time; `align=on` paces it; the panel's setting | icom-emu `machines/ic7300/README.md`, known issue 6 and the audio section (commit `dd3d72d`) | confirmed (measured locally, 24 Nov 2026) |
| Shared verbs across 7300, 9700, 705, Mac app | IC-705 session handover, 22 Nov 2026, §5; `~/icom-emu-mac/notes-radios.md` | confirmed |
| Scope "mini" was a hold not reaching the firmware; 250 ticks/s, 125-tick threshold | IC-7300 session handover, 22 Nov 2026, §1; icom-emu `notes/ui-menu.md` ("Push-or-hold dispatch", "UI tick counters"); IC-7300 Basic Manual p. 5-3 (PDF page 52) for the documented 1 s hold | confirmed |
| IC-7300 web panel options and API | `machines/ic7300/tools/webpanel.py` (docstring and options) | confirmed |
| IC-705 web panel API | `machines/ic705/tools/webpanel.py` (docstring) | confirmed |
| IC-705 `--civ SOCK`, socat and rigctl recipe | `machines/ic705/tools/webpanel.py` (docstring; commit `7bbaed3`) | confirmed (option); no Hamlib run recorded |
| IC-9700 VNC, panel socket and CI-V sockets | `machines/ic9700/tools/run_vnc.py`, `panel.py` (docstrings; `--civ`/`--civ-usb` added in `430b62c`) | confirmed |
| IC-9700 `--net`/`--net-fwd`/`--net-bind`, `lan_probe.py` | icom-emu `machines/ic9700/tools/panel.py`, `lan_probe.py` (docstrings; commit `7afd3d0`) | confirmed |
| `icomlan.py` commands and self-test; `wfview_check.sh` method, pass lines and audio isolation | icom-emu `machines/ic9700/tools/icomlan.py` (`e88d1f3`), `wfview_check.sh` (`d5e1a11`), `machines/ic9700/notes/lan-protocol.md` (`9331b99`) | confirmed (tools) |
| Unmodified wfview 2.03 connects to the emulated IC-9700 (`wfview_check.sh` passes) | run for this documentation, 23 Nov 2026: icom-emu at `1b724c9`, `panel.py serve --net-fwd 50001`, Debian wfview 2.03-2 | confirmed (emulator, E1.50) |
| Server answers `lan_probe.py`; `icomlan.py` log-in and CI-V; slots fill if a client connects before DHCP | `machines/ic9700/notes/bring-up.md` gate 27 (`dfcda2b`, `1b724c9`) | confirmed (emulator, E1.50) |
| CI-V hub, collision pacing, 1-in-4 misreads | `machines/ic7300/README.md` (Status, CI-V over TCP); IC-7300 handover §2 | confirmed (emulator) |
| `27 11 01` NG on REMOTE | IC-7300 handover §2; `machines/ic7300/README.md` (live RF, Open) | confirmed |
| USB link, snd-aloop choice, DTR/RTS absent, checks | `machines/ic7300/README.md` ("USB: the radio as ham software sees it") | confirmed (22 Nov 2026 run) |
| Live RF sources, behaviour, measurements, manners | `machines/ic7300/README.md` ("Real HF") | confirmed |
| Services running locally | `systemctl --user list-units`, 22 Nov 2026 | confirmed |

Credits: jeskko wrote the original GTK front panel and the byte-level front-panel tools
(icom-emu, MIT). The web panels, fpctl verbs, CI-V hub, USB link and live RF bridge are the
IC-7300, IC-9700 and IC-705 Emulator sessions' work.
