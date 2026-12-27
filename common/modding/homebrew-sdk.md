# jeskko's homebrew SDK: C apps on the IC-7300

jeskko (Jarkko Vääräniemi) built a way to run your own programs on the IC-7300 without
reflashing the radio for each one. It is a one-time **loader firmware**: stock v1.42 with a
loader of about 20 KB (code, data and buffers) appended and nine small patches wired in. It is
installed once through Icom's own SD update, and it adds a "Homebrew Apps" row to MENU > SET > SD
Card and an APPS tile to MENU. After that, installing an app means copying a `.BIN` file to
`\homebrew\` on the card. Apps are plain C, built with the ARM GNU toolchain against a small
runtime. They get a full-screen double-buffered canvas over the radio's display, text in the
radio's own TrueType fonts, touch and key input, a millisecond clock, a heap, a tap on the
receive audio, a tile of their own on the MENU screen and, since ABI v5, a guarded way to
transmit audio through the firmware's own voice-memory keyer. The examples include a spinning 3D
cube, Minesweeper, an SSTV receiver and a two-tone transmit test. All of this has run **in the
emulator only**. No loader has been installed on a real radio, and the
SDK supports v1.42 alone, because every firmware address it uses belongs to that release. It is
the IC-7300 counterpart of SQ6EMM's ICAP platform for the IC-9700 and IC-705 ([sq6emm.md](sq6emm.md)),
built independently and to a different design.

See also: [patch-pipeline.md](patch-pipeline.md) (how the loader firmware is built and
installed), [risks.md](risks.md), [../tools/emulators.md](../tools/emulators.md),
[../tools/web-panels.md](../tools/web-panels.md) (running the apps from a browser).

## Where it lives

| | |
|---|---|
| Upstream | github.com/jeskko/ic7300-homebrew, MIT (copyright Jarkko Vääräniemi). A shallow clone is in internal reverse-engineering notes (commit `84fb65b`, 2 Oct 2026) |
| Working copy | icom-emu `sdk/`, the shared emulator repository, which is a fork of jeskko's and keeps his SDK with paths updated |
| Licence exceptions | `qemu/patches/` is GPL-2.0-or-later; Icom's firmware, icons and screenshots are not the project's to licence (icom-emu `NOTICE`) |

## Why a loader, not a firmware per app

jeskko's roadmap (icom-emu `sdk/roadmap.md`, 30 Aug 2026) starts from two findings. The SD
updater's only integrity check is an unkeyed MD5 whose expected value is in the file. And the
boot chain decompresses and runs the body with no verification at all (see
[../firmware/update-mechanism.md](../firmware/update-mechanism.md) and
[../firmware/boot-chain.md](../firmware/boot-chain.md)). Custom firmware is therefore possible,
but a whole firmware per app would mean a risky flash every time something changed. So the
design flashes once: a body containing a small loader that reads apps from the card at run
time. That gives the convenience of "drop a file on the card" on a foundation the updater
already accepts. The bootstrap is never touched, so the flash keeps the safety properties
described in [patch-pipeline.md](patch-pipeline.md), "The bootstrap rule".

## The loader firmware

`sdk/loader/build.py` takes a stock v1.42 container and writes `scratch/hb_loader_142.dat`;
fwmod can also emit the same changes as a recipe and combine them with others
([patch-pipeline.md](patch-pipeline.md), "fwmod"). Each patch is checked against the stock
bytes before it is applied:

| # | Hook | Stock | Becomes | Why |
|---|---|---|---|---|
| 1 | Idle tick | `main_idle_loop`'s call to `civ_tx_pump` (`0x20052f64`) | `hb_idle_hook`, which still calls `civ_tx_pump` | gives a resident app a slice of the UI thread on every pass of the main loop |
| 2 | Input grab | `main_idle_loop`'s call to `ui_input_poll_tick` (`0x20052f24`) | `hb_input_hook`, which skips the stock call while an app grabs input | so taps and keys reach the app, not the screen underneath |
| 3 | Menu row | the SD CARD menu's registry (8 items) | 9 items, the new record's action is `hb_menu_action` | the "Homebrew Apps" row; the list, label and record sit in a padding gap confirmed unused |
| 4 | RX audio (ABI v4) | `ssif0_rx_pump_dx_rec`'s ring push (`0x200606d8`) | `hb_audio_hook`, which queues the block for the firmware as before, then passes it to the app | the audio tap, from the 250 µs tick interrupt |
| 5 | MENU tile labels | the screen switch's call to `menu_screen_draw` (`0x2008068c`) | `hb_menu_draw`, which draws MENU as before and then labels page 2's empty tiles | MENU's tiles are drawn by code, so a label needs a hook (below) |
| 6 | MENU tile taps | the handler pointer for command `0x37` (`0x2018db9c`) | `hb_menu_cmd`, which takes taps on the loader's tiles and passes all others to the stock handler | data only |
| 7 | TX audio (ABI v5) | `voice_play_to_dsp_tick`'s push to the transmit ring (`0x20067514`) | `hb_txr_hook`, which swaps the voice-memory keyer's silent frames for the app's samples | the transmit path (below) |
| 8 | Power ceiling (ABI v5) | the PA set-point computation's load of RF POWER (`0x20020450`) | a call returning the lower of RF POWER and the app's ceiling | caps power where the firmware turns RF POWER into the PA's set point |
| 9 | Crash guard (ABI v5) | the data- and prefetch-abort vectors' literals (`0x20005030`, `0x2000502c`) | the loader's fault handler | a fault in an app returns to the loader, which unkeys and tears the app down; any other fault goes to the stock handler |

The loader itself is linked at `0x20600000`; its image is 22,908 bytes with ABI v6 (code, data
and bss, FWMOD-SPEC §8; it was 20,428 bytes at ABI v5, before the FUNCTION page-two tiles), inside its 64 KiB block. Tapping Homebrew Apps lists `\homebrew\*.BIN` (up
to 14, by 8.3 short name), borrowing the PLAYER SET screen to draw the list. Tapping one loads it.

## How an app runs

| | |
|---|---|
| File | `NAME.BIN` with a 16-byte header: magic `HB01`, ABI version, entry, image end; the loader bounds-checks all of it and refuses the file otherwise |
| Memory | all inside `0x20600000`–`0x207fffff`, RAM the firmware never uses (whole-range marker sweep, static trace and MMU map): loader 64 KB, app region 1 MB (code, data, bss and a 16 KB stack), two 255 KB framebuffers, a 448 KB heap |
| Loading | read into the app region in 64 KB chunks through the firmware's own file service; cache maintenance; then `entry(&api)` on the UI thread |
| Threading | `main()` runs as a **coroutine** on the UI thread, on its own stack. A blocking call (`ui_message_box()`, `hb_wait_until()`, `hb_yield()`) switches back to the firmware, which carries on, and resumes the app on a later pass. A loop that never yields freezes the radio's UI |
| Exit | when `main()` returns, the runtime restores the screen, input and audio hook |
| ABI | v6 (`sdk/include/hb/abi.h`): v4 added the receive-audio hook, v5 the loader-owned transmit calls, **v6 the FUNCTION page-two tiles** (`HB_FUNC_TILE`). The loader accepts only its own version and the runtime refuses an older loader, so apps are rebuilt when the loader changes. The optional MENU-tile record needed no bump |

### The API

| Header | Gives |
|---|---|
| `hb/app.h` | `main()` conventions, `hb_yield()`, `hb_wait_until()`, `ui_message_box()` (the radio's own dialog, up to 6 lines and OK) |
| `hb/gfx.h` | a full-screen 480 × 272 RGB565 double-buffered canvas over the radio's UI (the VDC5's GR3 overlay layer): rectangles, lines, triangles, a built-in 5 × 7 font at any integer scale |
| `hb/ttf.h` | text in the radio's own two TrueType fonts, anti-aliased, 6–200 px, any colour, drawn into the canvas (below) |
| `hb/tx.h` | transmit: arm, begin, write 8 kHz samples, end, abort, status (ABI v5; below) |
| `hb/input.h` | touch in screen pixels, front-panel keys, a millisecond clock |
| `hb/heap.h` | `hb_malloc`, `hb_calloc`, `hb_realloc`, `hb_free` |
| `hb/audio.h` | receive audio, 12 kHz mono int16, with lost blocks detected and filled |
| `hb/math.h` | `hb_sinf`, `hb_cosf` (there is no libm) |
| `hb/firmware.h` | the stock v1.42 addresses the runtime uses |

`sdk/api/` documents the firmware subsystems an app could build on (task model, CI-V, display,
input, file system, audio, settings), each backed by the reverse-engineering notes.

### The examples

| Example | Shows |
|---|---|
| `hello-gui` | the smallest app: one firmware dialog |
| `about-box` | two blocking dialogs in a row |
| `cube` | the canvas and touch: a spinning shaded cube, 30 frames/s in the emulator; a tap toggles wireframe |
| `minesweeper` | a full touch game drawn as raw raster, with text and keys |
| `sstv-rx` | the audio tap: a Scottie and Martin SSTV receiver (mode timings and VIS codes after Oona Räisänen's slowrx, ISC; the decoder is original) |
| `ttf-hello` | five lines in the radio's own fonts |
| `tx-tone` | one and two tones on air through the transmit path, and every interlock |

`civ-hello-world`, `sd-card-app` and `homebrew-apps-menu` are the earlier proofs of concept,
in hand-written assembly, that the loader replaced.

## Text in the radio's own fonts

`hb_ttf_open(font, px)`, `hb_ttf_text()`, `hb_ttf_width()` and `hb_ttf_close()` draw UTF-8 text
in either of the radio's fonts, `HB_TTF_UD` (Icom's proportional UI font, 635 code points
including the Japanese menus' kana and kanji) or `HB_TTF_UD_HALF` (Iwata's half-width font, 163
code points), at any size from 6 to 200 pixels (icom-emu `sdk/include/hb/ttf.h`, commit
`a3c4eff`; `sdk/api/display.md`, `73c0cc8`). **The SDK holds no font data.** It uses the
firmware's own FreeType 2.4.4 and its smooth rasteriser, reading the fonts in place in flash at
run time.

Four routes were considered; the reasons decide what is safe:

| Route | Taken? | Why |
|---|---|---|
| FreeType's outlines rasterised into the app's canvas | **yes** | the runtime builds a **private** FreeType library over the app's own heap and opens the fonts as memory faces. FreeType keeps its state in the library and faces, so nothing mutable is shared with the firmware's renderer; the convenience initialiser is deliberately not used, because it would call the firmware's allocator; and a scan of FreeType's code for pointers into RAM finds only one, a constant table that is only read |
| Ask the firmware to draw | no | its string drawing ends in OpenVG on the graphics task's EGL context, which an app does not own |
| Borrow a glyph cache | no | there is none: glyphs become OpenVG paths inside the GPU driver. The SDK keeps its own small cache, ASCII only |
| Call OpenVG from the app | no | whether the context can be shared with a second task is not established (below) |

Costs, measured in the emulator: the first font opened takes about 29 KB of heap, each further
one 6–9 KB, each cached glyph about px²/2 bytes, all returned on close (the test checks the heap
comes back exactly). Five lines take 25 ms with every glyph rendered and 5 ms from the cache; the
example redraws at about 27 frames a second. Those are emulator figures on the guest clock, not
hardware ones. No kerning, no hinting (as the firmware), no bold or italic; a missing character
draws the font's empty box. How the firmware itself draws text is on
[../firmware/ui-and-graphics.md](../firmware/ui-and-graphics.md), "Fonts".

## The display API, in layers

`sdk/api/display.md` (commit `73c0cc8`) sets out what an app can draw with, from the safest:

| Layer | State | What it is |
|---|---|---|
| The canvas (`hb/gfx.h`) | available | the GR3 overlay plane over the firmware's GR2 UI (`0x20974fe0`), double-buffered; 30 frames a second in the emulator |
| TrueType text (`hb/ttf.h`) | available | above |
| Firmware popup dialogs (`ui_message_box()`) | available | the radio's own dialog with up to six lines and OK, borrowing stock dialog item `0x66`; YES/NO uses the same machinery and is how the transmit consent is asked |
| Icon blitting | traced, not wrapped | `icon_blit_by_id_v1`/`v2` (`0x200ae4d4`, `0x200b0294`) draw any of the 708 icon slots, or a hand-built bitmap in the same format; which buffer the blit writes into is **unknown**, and is the most useful next fact for drawing *into* the radio's own UI |
| EGL and OpenVG | traced, not usable | `graphics_stack_startup_egl_openvg` (`0x20079240`) makes a 480 × 272 window surface and a 960 × 552 off-screen pixmap at boot, from the graphics task. Whether a second task may use that context is **not established**: EGL's current context is per-thread in the Khronos model, and no lock around the firmware's OpenVG use has been looked for |

All addresses are 1.42's.

## Tiles in the radio's own menus

The loader adds to two of the radio's three kinds of menu (icom-emu `sdk/docs/ADDING-TO-MENUS.md`,
commit `6ffbf39`): a **row** in SET > SD Card (data only: a new catalogue record in the proven-free
gap after the settings registry, a copied list with one more entry, and the registry entry's count
and pointer), and **tiles** on MENU page 2. MENU's touch side is tables and its drawing is code
([../firmware/ui-and-graphics.md](../firmware/ui-and-graphics.md), "The tile screens"), so a tile
costs one data patch (the tap handler pointer, which passes every tap that is not on a loader
tile to the stock handler) and one code hook (the draw call, which runs the stock draw first and
then writes the label with the firmware's own text call, in FUNCTION's tile-name style). The tile
list, labels and code are in the loader, not in padding.

An app asks for a tile with one line, `HB_MENU_TILE("MINES")`, which puts a 16-byte record
(`HBT1` and a label of up to 11 characters) straight after the app's header. The loader reads
the first 32 bytes of every app on the card shortly after start-up and gives the first seven that
carry the record a tile each, after APPS. The record needed no ABI change: in an app without it,
offset 16 is the first instruction of the start-up code, which can never read `HBT1`.

Three design rules carry the safety argument: change data before code, and code only by
retargeting a single call whose replacement does the stock work first; check every word before
writing it, so a patch for one release refuses another; and prove padding free three ways (zero,
nothing points into it, not inside a table that happens to hold zeros: 1.42's gap after the
registry runs eight bytes into the next table, which only the pointer check catches). The draw
hook runs on the graphics task, so it does no file I/O and reads only a tile list the UI thread
publishes by swapping one pointer.

FUNCTION originally had no free tile and one page; adding to it meant a second page. **This is now
built** (ABI v6, icom-emu main `efde0ff`): an app declares up to ten toggles on a second FUNCTION
page with `HB_FUNC_TILE` records, and its tap and hold callbacks run on the app's UI coroutine. It
is the reason the loader grew from 20,428 to 22,908 bytes. There is an example,
`sdk/examples/function-lamp`, and an API page, `sdk/api/function-tiles.md`; `ADDING-TO-MENUS.md`
section 3 is marked done. The loader and every hook, FUNCTION tiles included, now cover **1.40,
1.41 and 1.42** (still ABI v6): each release has a profile of 160 anchored addresses in
`sdk/loader/profiles/`, and an app is built per release with `--fw` / `HB_FW`. The batch runner ran the
SDK suite (now 17 tests, under exact timing, `-icount`) on each release, passing on 1.40, 1.41 and
1.42; 1.42's container is byte-identical (icom-emu `532bff0`). The SDK also gains a monotonic 32 MHz
clock, `hb_clock32()` (`sdk/api/clock.md`), built from the firmware's millisecond tick plus OSTM0's
down-count — correcting an earlier SDK assumption that OSTM0 was a free-running up-counter, which is
wrong on a real radio; the audio gap detector and the probe now use it.
1.30 and earlier still need the manual route.

## Transmitting from an app (ABI v5)

An app can put audio on the air (FT8, WSPR, a two-tone test), but **it never keys the radio
itself** (icom-emu `sdk/api/tx.md`, commit `d161e3c`). It hands audio to the loader, and the loader
feeds it to the **firmware's own voice-memory keyer**, the code behind T1–T8 on the VOICE screen
and CI-V `28 00 0n`. The firmware therefore does all the keying, and every protection it has stays
in force: band edges and the market version's transmit ranges, TX inhibit, the time-out timer,
power limits, SWR and temperature protection, and the TX/RX switching sequence.

**The route** (1.42). The keyer's check (`0x2004b638`) is where the firmware refuses: outside the
transmit ranges, an inhibit flag, a DATA mode, or a missing file. A firmware task steps the keyer
through check, open, raise the PTT request, wait for transmit, play and end; the PTT arbiter
(`0x200653c8`) accepts the voice-memory request only in a voice mode with DATA off. The audio
player decodes the WAV into a frame ring, and `voice_play_to_dsp_tick` moves one 36-sample frame
at a time to the transmit ring while the keyer is busy. The loader borrows slot T8 for one
transmission, pointing it at a silent 22-second carrier file it writes at arming (the operator's
own T8 file is never opened), and swaps each silent frame for the app's samples once the radio is
on air. Samples are 8 kHz mono, usable up to about 3.6 kHz; the loader queues up to 512 ms.

**Why this route.** Keying PTT from the app's code is exactly what the design rules out, and
skips the keyer's sequencing. The USB MOD input goes from the USB codec into the DSP without
passing through the main CPU, so there is nothing to write to. The mic path runs from the DSP to
the CPU, not the other way. RTTY and CW transmit are FSK and carrier keying, with no audio.
Writing a real WAV for T8 is fully stock but cannot stream, would overwrite the operator's T8, and
waits on the SD card. Writing into the player's own frame ring would compete with it for cursors.

**What it costs.** No DATA modes: the keyer refuses them, so FT8 goes out in plain USB with COMP
off and a wide TBW. The UI loop pumps the audio and the transmit ring holds only 6 ms, so an app
that holds the UI thread for tens of milliseconds makes the modulator go silent for that long. And
the keyer reads the carrier file from the card as it plays, so a stalled card stops the audio.

**The interlocks**, all in the loader rather than the app's runtime:

| # | Interlock | What it does | Tested in the emulator |
|---|---|---|---|
| 1 | Arming | nothing transmits until the operator taps YES on the radio's own popup, which names the app and its limits; the loader hides the app's canvas and releases its input grab while the question is up, so the app cannot draw over it or answer it. Consent covers those limits only, and ends when the app exits, returns or crashes | a request before arming never keys; NO leaves it disarmed; a new app asks again |
| 2 | Duration and watchdog | the app's own limit (at most 20 s) counted in samples sent; that limit plus 1 s of the firmware's clock; the 22 s carrier file, at whose end the firmware unkeys by itself. A queue empty for 500 ms of air time ends the transmission, so a hung app is off the air within about a second | endless audio ended by the limit; stalled audio ended by the watchdog |
| 3 | Power | the app's ceiling is applied where the firmware turns RF POWER into the PA set point, so the firmware's own limits still apply afterwards, and never above the operator's setting, which is never written. Writing the setting's RAM copy was tried first and does not hold: the firmware reloads it at key-up | at RF POWER 100 % and a 10 % ceiling, POCV 78 and no more than 10 W; at RF POWER 5 % the operator's 5 % holds |
| 4 | Frequency | none of the loader's own: the firmware's check decides, with the market version's ranges from the diode matrix | at 14.400 MHz the firmware refuses (code 3) and the radio never keys |
| 5 | Abort | any front-panel key or touch stops at once, through the firmware's own cancel; app exit ends the transmission; a data or prefetch abort in the app is caught by the loader, which unkeys and tears the app down. Not caught: undefined instructions, faults in the receive-audio hook, and an app that spins without yielding (the firmware runs no hardware watchdog) | key and touch mid-transmission; a deliberate data abort unkeys, a popup says why, CI-V still answers |
| 6 | Nothing at boot or load | only a begin call after a YES in this app session starts the keyer | no key-up while an app loads and idles |

The loader's memory is not protected from an app (there is no MMU separation), so these guard
against bugs, not against an app written to defeat them. Mic PTT during an app's transmission is
**untested** (the emulator models no mic PTT line). On a real radio, the DSP must pass the
transmit ring to the modulator as it does for the stock voice memories, and the right audio level
for full power is unmeasured; `tx-tone` uses 0.7 of full scale. Every result above is from
`sdk/examples/tx-tone/test_emu.py` in exact emulator time; **nothing here has keyed a real
radio**.

## Building and running it

In the emulator, from the icom-emu root, with your own `7300_142.dat` in place:

```
python3 sdk/loader/build.py                                         # scratch/hb_loader_142.dat
python3 sdk/tools/build_app.py -o HELLO.BIN sdk/examples/hello-gui/main.c   # needs arm-none-eabi-gcc
emu/.venv/bin/python3 machines/ic7300/tools/homebrew_setup.py       # loader flash + 128 MB card with every example
emu/.venv/bin/python3 machines/ic7300/tools/webpanel.py \
    --flash machines/ic7300/flash-homebrew.bin --sd machines/ic7300/sdcard-homebrew.img
```

`sdk/loader/test_emu.py` is the scripted end-to-end test. Its scenarios all passed on 25 Sep
2026: the picker's rows and sorting, each example's behaviour, an app of 789 KB and one of 1 MB
plus one byte (refused), 16 apps (14 listed), no folder, junk files, long names, and no card.
SSTV passes its own test (`sdk/examples/sstv-rx/test_emu.py`) under `-icount shift=1,sleep=off`.
It reached a PSNR of 34.4 dB against the host decoder, with no lost blocks.

On a real radio the loader would be installed like any patched image ([patch-pipeline.md](patch-pipeline.md),
"Installing it on a radio"), after the JTAG dump in icom-emu `docs/RECOVERY-IC7300.md`.
*Risk:* the same as any IC-7300 patched update: the bootstrap is unchanged, so only a crash of
the new image at run time could stop the radio. *Recovery:* write the dump back over JTAG, or,
if the radio still reaches its menus, reinstall Icom's `7300_142.dat`. An app that hangs
freezes the UI until the radio is power-cycled. It does not survive a restart, because nothing
autostarts.

## Limits and open items

- **1.40–1.42.** The loader and runtime carry a profile of 160 anchored addresses per release
  (`sdk/loader/profiles/`), built per release with `--fw`/`HB_FW`; 1.30 and earlier are not covered
  (icom-emu `532bff0`).
- **At most 14 apps**, listed by upper-case 8.3 names (`SnakeGame.BIN` shows as `SNAKEG~1`).
- **The dials are not grabbed.** While an app is up, turning them still tunes the radio.
- **Real hardware unknowns:** cache maintenance before jumping into a freshly loaded app (QEMU
  models no cache incoherency), the overlay's frame rate and tearing, resistive-touch slop, and
  audio block loss. The emulated firmware itself misses about 0.1–0.4 % of its 0.75 ms audio
  blocks even under `-icount`. The runtime fills the gaps, but whether a radio drops any is unknown.
- **The coroutine stack.** While an app runs, the UI task's stack pointer is outside the stack
  the RTOS gave it. This worked in every emulator run, and the kernel does not check: RTX's stack
  check (`rt_stk_check`) is compiled out of the IC-7300's build, so nothing would notice either
  this or a real overrun. Worth re-checking if the UI ever dies on a radio while an app is up.
- **A borrowed dialog and screen.** The loader reuses one stock dialog record and the PLAYER SET
  screen, including its EEPROM-backed cursor. If the firmware wanted either while an app was up,
  it would briefly see the app's text or cursor.

## Disagreements and open points

- **The loader's size.** `sdk/loader/README.md` gives the loader as "4.5 KB today" and
  `ADDING-TO-MENUS.md` as 4.6 KB; FWMOD-SPEC §8 measures the ABI v6 image at 22,908 bytes (20,428 at v5),
  counting data and bss (the transmit queue among them). The README figures read as code only
  and predate the transmit path. This page uses the measured figure.
- **The real-time remark in `sdk/api/tx.md`.** It explains low tones in real-time runs by citing
  the IC-7300 README's "No run mode is both real time and right". That known issue was rewritten
  on 24 Nov 2026 (icom-emu `dd3d72d`): exact mode now runs ahead of real time and can be paced to
  it ([../tools/emulators.md](../tools/emulators.md)). The test's own figures, taken in exact mode,
  stand; the remark's reason is out of date. Its other point, that an app which starves the UI loop
  would do the same on a radio, still holds.
- **`-icount` and the SD card.** `sdk/README.md` says to use `--icount off` for anything touching
  the SD card, because "heavy mounts stall under `-icount`". The IC-7300 machine's README (22 Nov
  2026) records that the stall no longer reproduces (92 of 92 mounts on current code, 24 of 24 on
  the commit that reported it), and the web panel now runs everything except SSTV under
  `shift=1`. The SDK README is out of date.
- **Which RTOS (resolved).** The IC-7300 kernel is Keil CMSIS-RTOS RTX, as Icom's licence
  notice says, confirmed by disassembly of the SVC handler (see
  [../firmware/boot-chain.md](../firmware/boot-chain.md)). jeskko's earlier FreeRTOS
  identification is superseded on icom-emu main, and the SDK's notes have been recast in RTX
  terms from the disassembly (commit `dbc5900`). The outcome: the loader README's stack question
  is answered, because the task switch calls `rt_stk_check` (`bl 0x200b9400` at `0x20005828`) and
  `0x200b9400` is a bare `bx lr`, so the check is compiled out and nothing checks; tasks are
  created in privileged System mode, not as the unprivileged user-mode tasks the SDK once
  described; and higher RTX priority numbers are more urgent, the reverse of what the task-model
  note used to say. See [../firmware/rtos-and-tasks.md](../firmware/rtos-and-tasks.md).
- **Two app platforms.** jeskko's apps (C, coroutine on the UI thread, overlay graphics, 12 kHz
  audio) and SQ6EMM's ICAP apps (an RTX task, a text window and the native DECODE screen, 8 kHz
  audio, gated TX and network) are not compatible. Neither runs on the other's radios. Their
  binaries differ too: an ICAP app carries an `ICAP` header with a firmware ID (`0x07051405` on
  the IC-705) and a CRC-32, and is placed at a fixed address (`0x20831000` on the IC-705,
  `0x14000` bytes); both target the Cortex-A9 (IC-705 session test results, 22 Nov 2026,
  claim 11; see [sq6emm.md](sq6emm.md)).

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| Loader concept, menu row, `\homebrew\`, examples | icom-emu `sdk/README.md`; top-level `README.md` | confirmed (emulator) |
| Why a one-time loader | icom-emu `sdk/roadmap.md` ("The key reframing") | confirmed (design record) |
| The nine patches and their addresses | icom-emu `sdk/loader/README.md` ("Patches") | confirmed (code) |
| Memory map, header checks, ABI version history | `sdk/loader/README.md` ("ABI v6"; v5 history) | confirmed (code + emulator sweep) |
| Test scenarios, all passing 25 Sep 2026 | `sdk/loader/README.md` ("Build and test") | confirmed (emulator) |
| SSTV under `shift=1,sleep=off`, PSNR 34.4 dB | icom-emu `machines/ic7300/README.md` ("Homebrew apps in the web panel") | confirmed (emulator) |
| Audio-block loss 0.1–0.4 % | `machines/ic7300/README.md` (Status, known issue) | confirmed (emulator) |
| Open items | `sdk/loader/README.md` ("Open items") | confirmed (as recorded) |
| SD stall no longer reproduces | `machines/ic7300/README.md` (Status, SD card); IC-7300 session handover, 22 Nov 2026, §1 | confirmed (emulator) |
| ITRON-shaped kernel | icom-emu `notes/kernel-rtos.md` (opening section) | confirmed (static) |
| RTX task model: priorities, System mode, stack check compiled out | icom-emu `sdk/api/task-model.md`, `sdk/loader/README.md`, `sdk/app-requirements.md` (commit `dbc5900`) | confirmed (disassembly) |
| Upstream and licence | icom-emu `README.md`, `LICENSE`, `NOTICE`; an internal clone | confirmed |
| Not run on a real radio | `sdk/README.md`; `sdk/loader/README.md` | confirmed |
| ABI v6 (current; v5 before the FUNCTION tiles); patches 5–9; loader image 22,908 bytes (20,428 at v5) | icom-emu `sdk/include/hb/abi.h`, `sdk/loader/README.md` ("Patches", "ABI v6"); `docs/FWMOD-SPEC.md` §8 (commit `efde0ff`) | confirmed (code; size measured) |
| TrueType text: API, fonts, the route taken and why, costs | icom-emu `sdk/include/hb/ttf.h` (commit `a3c4eff`); `sdk/api/display.md` (`73c0cc8`); `sdk/examples/ttf-hello/test_emu.py` | confirmed (static + emulator); speeds are emulator figures |
| Display layers, icon blit, EGL/OpenVG start-up and its open questions | `sdk/api/display.md` | confirmed (static) where marked; open as stated |
| SET row and MENU tiles: tables, hooks, `HB_MENU_TILE`, rules | icom-emu `sdk/docs/ADDING-TO-MENUS.md` (commit `6ffbf39`); `sdk/loader/test_menu_tiles.py` | confirmed (emulator, 1.42) |
| FUNCTION page-two tiles (`HB_FUNC_TILE`, up to ten toggles, tap/hold on the app UI coroutine), ABI v6, 1.42 | icom-emu `sdk/api/function-tiles.md`, `sdk/examples/function-lamp`, `sdk/docs/ADDING-TO-MENUS.md` §3 (merged `efde0ff`) | confirmed (emulator, 1.42) |
| Transmit route through the voice-memory keyer; alternatives rejected; costs | icom-emu `sdk/api/tx.md` (commit `d161e3c`); `sdk/loader/tx.c` | confirmed (static + emulator, 1.42) |
| The six interlocks and their tests | `sdk/api/tx.md`, "Interlocks"; `sdk/examples/tx-tone/test_emu.py` | confirmed (emulator); mic PTT untested; nothing on a radio |
| ICAP header, firmware ID and load window on the IC-705 | IC-705 session test results, 22 Nov 2026, claim 11 | confirmed (emulator, on SQ6EMM's v14) |

Credits: the SDK, loader, runtime and first examples are jeskko's (Jarkko Vääräniemi; MIT). The
web panel and `homebrew_setup.py` route, the TrueType text, the MENU tiles, the transmit path and
its interlocks, and the crash guard are the 7300 Emulator session's. The transmit trace confirms
zarthur's mapping of the playback rings (`ic-7300_firmware`, MIT) and settles which ring the
keyer owns. The SSTV mode tables
follow slowrx by Oona Räisänen (ISC).
