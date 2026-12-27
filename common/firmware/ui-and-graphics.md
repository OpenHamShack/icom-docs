# Menus, screens and graphics in the firmware

Everything the owner sees on the screen is drawn by the main firmware from data it carries in
the update file: menu tables, message tables in English and Japanese, two or more TrueType
fonts, an icon set and the start-up logo. This page says where each of those lives, how the
firmware holds the menu tree and the screens, what decides the band plan a radio enforces, and
what the band scope keeps in memory. It matters to three groups. Anyone modifying firmware
needs to know which tables are plain data (cheap and safe to change) and which are code. Anyone
building an emulator needs to know what the UI waits for before it draws. And an owner gets an
explanation of some behaviour that otherwise looks arbitrary: why the callsign field can
refuse typing after a reset, why a USA IC-7300's band-edge beep follows the Japanese band plan, and why the
IC-705 can show a picture of your own at power-on and the IC-7300 cannot.

The IC-7300 is mapped far more completely than the others, almost all of it from jeskko's
reverse engineering of v1.42 and the IC-7300 emulator. For the IC-9700, IC-705 and IC-7610 the
facts come from container decoding, version diffs and their emulators' bring-up, and much is
marked inferred or unknown.

See also: [../hardware/display.md](../hardware/display.md) (the panel, VDC5, OpenVG and touch),
[container-format.md](container-format.md) (where fonts and graphics sit in the file),
[memory-map.md](memory-map.md), [rtos-and-tasks.md](rtos-and-tasks.md) (the graphics task),
[sd-card.md](sd-card.md) (screen captures and the IC-705's opening picture on the card),
[../modding/patch-pipeline.md](../modding/patch-pipeline.md) (the GM4BRI logo patch).

## The four radios side by side

| | IC-7300 | IC-9700 | IC-705 | IC-7610 |
|---|---|---|---|---|
| Screen | 4.3", 480×272 | 4.3", 480×272 | 4.3", 480×272 | 7", 800×480, plus DVI |
| Who draws | main CPU, OpenVG GPU into VDC5 plane GR2 | main CPU: Renesas R-GPVG 2.6.2 (OpenVG 1.1) and EGL on the VDC5; text by FreeType 2 under Renesas's TxtRender; PNG by libpng 1.6.12, JPEG by libjpeg 9c | main CPU (OpenVG not traced) | the display CPU, a second RZ/A1H (IC6001, Icom's Sub CPU), with EGL/OpenVG and FreeType from its own image (container domain 2); the main CPU draws nothing |
| Fonts | two TrueType fonts in fixed container slots (chunk1 about 175 KB, chunk2 25,636 B) | a TrueType font of `0x3a2584` bytes (about 3.6 MB) at slot `+0x3f0000` and a small one at `+0x7e0000`; never changed in 31 releases | two TrueType fonts at main-domain `0x600000` and `0x9a2588` (flash `0xc00000` up), rendered by FreeType; never changed in 24 releases | two fonts inside the display CPU's image (the VFO digits and the scope labels); every other label from an SFNT face — a fallback pair is carried in the update container's domain-2 slot (`0x18320004`/`0x18370004`), and the "match" pair may be on flash IC6211 (corrected 24 Nov 2026; no chip dump needed for the fallback set) |
| Icons | 708-slot pointer table, 319 distinct BGRA8888 images, inside the main image | in the graphics pack (decompressed to SDRAM at `0x0c000000`; 541 images by the firmware study), not decoded | in a graphics region of the main domain (`0x26b000`–`0x5effff`), not decoded | mode, filter and meter icons in a resource package — a fallback copy is carried in the update container's domain-2 slot (`0x18010000`/`0x180f4648`, 4,770,804 B); the "match" package may be on IC6211 (corrected 24 Nov 2026) |
| Start-up logo | three 8-bit alpha masks in chunk3, coloured by code | a bitmap at slot `+0x7ec000` is the candidate (not confirmed) | Icom's logo, or the owner's own picture from the card | not traced |
| Menu tables | traced in detail (below) | not traced; System Language is on SET > Display, page 6 | not traced | not traced |
| Band plan by region | eight variants chosen by four diodes, ROM tables per region | E and J builds; the destination code is checked at update | E and J builds | not traced |
| Scope data | 512-point FFT on the main CPU; frequency-axis state traced | 475-point sweeps from two FPGA units on CS1 | 238-word blocks of 9-bit points from the IF DSP | FFT in the RF FPGA, drawn by the display CPU (Icom's diagram) |

## What the owner can change

The manuals describe the same small set of appearance settings on all four radios, which is a
fair sign the UI code is shared:

| Setting | IC-7300 | IC-9700 | IC-705 | IC-7610 |
|---|---|---|---|---|
| SET's top-level categories | Tone Control, Function, Connectors, Display, Time Set, SD Card, Others | Tone Control/TBW, Function, My Station, DV/DD Set, QSO/RX Log, Connectors, Network, Display, Time Set, SD Card, Others | as the IC-9700 plus GPS, Bluetooth Set and WLAN Set (from the manual's menu paths) | Tone Control, Function, Connectors, Network, Display, Time Set, SD Card, USB Flash Drive, Others |
| Display Type (background) | A black, B blue | A black, B blue | none found | A black, B blue |
| Display Font (frequency readout) | Basic or Round | Basic or Round | none found | Basic or Round |
| Display Language | English or Japanese | yes (SET > Display) | yes | not checked |
| Opening screen | Opening Message on/off, MY CALL (10 characters) | Opening Message on/off | Opening Message, and an Opening Picture from the card | Opening Message on/off, MY CALL |
| On-screen keyboard | Ten-key or Full; Full layout English, German or French (from 1.20) | the same | the same | the same, plus the language of a USB keyboard |
| Scope colours | waveform current, line and max-hold colours as RGB; waterfall peak level | audio-scope and RTTY-scope colours as RGB | the same set as the IC-7300 | the same set |

Sources: IC-7300 Full Manual A7292-4EX-11, pp. 12-1, 12-12, 5-7, 5-9; IC-9700 Basic Manual
A7508H-1EX, p. vi, pp. 5-3, 8-5, 8-16, Advanced Manual A7508-2EX, p. 6-1; IC-705 Basic Manual
A7560D-1EX-6, pp. 8-7, 8-17, Advanced Manual A7560-7EX, pp. 3-2, 3-3, 9-8; IC-7610 Basic Manual
A7380D-1EX, p. vii, pp. 8-4, 8-9, Advanced Manual A7380-2EX-6a, p. 91.

## The menu tree as the firmware holds it (IC-7300)

What the owner sees is a tree: MENU opens a grid of tiles (SET, SCOPE, VOICE and so on), SET
opens a list of categories, each category a list of rows, each row a value, a sub-list or an
action. The firmware builds that from three plain tables and two per-screen tables, all of them
ordinary data in RAM. That one fact explains why patching the menus has proved easy, and why
SQ6EMM's patches and jeskko's SDK both add menu rows without touching any drawing code.

### Screens

Every screen has a one-byte id, `0x00`–`0x73`. Ids below `0x13` are operating screens (the main
screen and its variants); `0x13` and up are menu screens. Two tables, both indexed by
`id − 0x13` and both with `0x61` entries of 24 bytes, describe them:

| Table | Address (v1.42) | Holds |
|---|---|---|
| `g_screen_descriptor_table` | `0x2018fe24` | the render callback, the English title, the English label a parent list shows for this screen (prefixed with an icon byte, e.g. `"\x06SD Card"`), and the Japanese title and label (Shift-JIS) |
| `operating_mode_table` | `0x2019add4` | the list category (`0xff` if the screen is not a list), the enter callback, and a flag word the dispatcher tests bit by bit |

`operating_mode_change_dispatch` (`0x2005807c`) switches screens. The current screen id is the
byte at `0x203de17f`. Going from one menu screen to another pushes the old id on a small
navigation stack beside it, which is how EXIT returns to the screen you came from. Both tables
sit hard against other data, so a new screen cannot be appended; jeskko's app loader instead
borrows an existing screen (PLAYER SET, `0x63`), retitles and refills it, and restores it on exit.

### SET-style lists

Most of SET, the SD CARD menu, LOAD OPTION and the firmware-update file list are drawn by one
list engine (render callback `settings_list_page_fill`, `0x20042f3c`), four rows to a page. It
reads three levels of data:

1. **The category registry** (`0x201993e0`): `0x4a` categories, each `{count, list pointer,
   flags}`, the flags saying whether the cursor and the pages wrap. Each list entry is
   `{type, value}`: type 1 opens screen *value*, type 2 is settings item *value*, type 3 is
   catalogue action *value*. The SD CARD menu, for instance, is category `0x18` with eight entries.
2. **The settings items** (`0x20190ecc`): 326 records of 64 bytes, one per setting, each with a
   pointer to the live value, a type and the factory default. This is the same table the factory
   reset walks, so a menu value and its default always travel together.
3. **The action catalogue** (`0x2018ed48`): 39 records of 20 bytes, `{action, query, flags,
   English label, Japanese label}`, for rows that *do* something (Save Setting, Format, Firmware
   Update). A tap calls the action with no arguments; the query decides whether the row is
   selectable.

The item count shown is simply the registry's count less the rows a visibility filter hides
(some depend on the region diodes, below). There is no terminator and no hard-coded count, so
extending a list means pointing the registry at a longer copy: this is how the SDK's "Homebrew
Apps" row was added to SD CARD, proved in the emulator (see
[../modding/homebrew-sdk.md](../modding/homebrew-sdk.md)). One side effect is worth knowing: each
list's cursor position is kept in the EEPROM-backed settings block, so it survives a reflash back
to stock. Stock clamps it to the list length, so that is harmless.

A tap on a row arrives as system command `0xca`; a push of MULTI as command `0x40`. Both end in
`settings_list_activate_row` (`0x2003f184`), which dispatches on the entry type.

### Other menu machinery

- **QUICK MENU and the tile screens** use a different, older widget (records of 72 bytes at
  `0x2018f0ec`), which shows up to four entries at a time and commits in one of three ways:
  write a value directly, call a setter, or confirm in a dialog and step a state.
- **Text fields** (MY CALL, file names, memory names, fixed edges and others, ten in all) have
  their own table (`0x201998cc`) and a shared on-screen keyboard. The keyboard inserts a
  character only if the field's last character is a space. A field full of zero bytes, as MY CALL
  is in an EEPROM whose reset skipped it, therefore cannot be typed into until a reset that
  fills it with spaces (see "Disagreements" for which reset is which).
- **Dialogs.** Every pop-up, from "Format OK?" to the firmware-update progress messages, is one
  of `0x69` dialog items (`0x2018b8f0`) pointing at a message record (`0x2032c91c`) with up to six
  lines and two button labels in each of English and Japanese. One dialog is live at a time.
- **Keys.** A key press becomes a key code, then a command id through a 279-entry system command
  table (`0x2018d9e0`), then a handler. Push-or-hold is decided in the UI tick, 250 per second,
  which is the 250 µs MTU2 interrupt divided by 16 (the stage at `0x200631ec` increments the UI
  counters), not the 1 kHz RTX tick on OSTM0 (see
  [rtos-and-tasks.md](rtos-and-tasks.md#ticks-and-timers)). M.SCOPE's hold threshold is 125 ticks
  (0.5 s); a touch counts as held at 250 ticks (1 s).
- **Function screens.** The scope's soft-key rows (`<1> SPAN HOLD CENT/FIX EXPD/SET` and so on) are
  five string pointers per row in a table at `0x2019dc3c`, chosen by the current function-screen
  id (8 = spectrum scope, 9 = audio scope).
- **Factory screens.** A "FRONT CHECK MODE" screen walks a technician through the thirteen
  physical keys; six sibling factory screens are not yet identified.

The final step from a MENU key press to the switch of the visible screen is still unresolved in
the IC-7300 notes, although the switch function itself is known.

**An independent scan of the labels (HB-7300), and what it found.** VK3TR's HB-7300 lists the
menu items of 1.42 by scanning for records that carry an English label pointer at `+0x10`, a
shared marker word (`0x20359e5c`) at `+0x14`, a Japanese label at `+0x1c`, a list of value
strings at `+0x24`, a pointer filled in at run time at `+0x28` and flags at `+0x2c`, about 48
bytes in all. It finds 262 labelled items, 102 of them with value lists, and publishes the label
list (`docs/menu_labels.md`; layout in `docs/IC-7300_firmware_analysis.md`, §12). The 7300
Emulator session has compared its scan with the tables above (IC-7300 session test results,
23 Nov 2026, H9; **confirmed (static)**):

- **262 is a count of distinct label strings, not of menu records.** `0x20359e5c` is a shared
  empty string (a zero word). It occurs 2,151 times in the image, and 432 of those places have an
  ASCII pointer 16 bytes before them, carrying 270 distinct labels; HB-7300's 262 are those less
  eight one-character ones. They come from several tables: 154 dialog message records
  (`0x2032c910`–`0x2032e678`), 155 of the settings items at `0x20190ecc`, 45 QUICK MENU records,
  34 screen names, 28 entries in tables not yet identified and 16 scattered.
- **Where its records fall on the settings items, they are the 64-byte items read 0x18 bytes
  in.** HB-7300's `+0x10` (English) is item `+0x28`, its `+0x1c` (Japanese) item `+0x34`, its
  `+0x24` (value strings) item `+0x3c`: all three agree. Its "marker" at `+0x14` is item `+0x2c`,
  a **second, short label**: a pointer, often to the shared empty string, but real text in 100 of
  the 249 items checked (item 0, at `0x20190ecc`, has "SSB RX HPF/LPF" and "RX HPF/LPF"). Its
  "runtime pointer" at `+0x28` and "flags" at `+0x2c` belong to the **next** item: they are that
  item's pointer to its live value (`0x203de4xx`) and its type word (`0x0064ccTT`). The record is
  64 bytes, as this page has it, not 48.
- 1.41 gives the same counts, with the settings table at `0x201906e0`.

So the label list is sound as a list of strings, and its value lists did help HB-7300 name
`16 57` and `16 58` before it found the manual's names ([../../ic7300/civ.md](../../ic7300/civ.md));
but it is not a count or a layout of the menu.

### The tile screens: MENU and FUNCTION

MENU and FUNCTION are not screens in the sense above: the current-screen byte stays 0 while
they are up, so code that waits for "the screen changed" never sees them open. They are also
built quite differently from the SET lists (icom-emu `sdk/docs/ADDING-TO-MENUS.md`, commit
`6ffbf39`; `notes/ui-menu.md`, "Tile screens"; 1.42, **confirmed (static and emulator)**):

- **Touch is all tables.** A finger lands in a zone from a zone list (MENU's at `0x2019e2b4`,
  zones `0xe8`–`0xf4`), the zone maps to a command in `g_touch_zone_command_table` (`0x2019d530`),
  and the command to a handler in the 279-entry system command table. All ten MENU tiles are one
  command, `0x37`, with a slot number; the handler reads the page and slot from two RAM bytes
  and arms push-or-hold, which is why every tile acts when the finger lifts. Page 2 has eight
  empty tiles, whose taps do nothing.
- **Drawing is code.** `menu_screen_draw` (`0x20083568`) draws each tile with straight-line code
  whose part and picture ids are instruction immediates, and the tile labels are part of Icom's
  90 × 90 artwork. There is no table of tiles, the empty tiles share one picture, and every icon
  slot is in use, so a new label cannot be data: it has to be text drawn by a hook after the
  stock draw, and only when the stock code has just redrawn the tile, or anti-aliased edges
  thicken. That drawing runs on the graphics task, not the UI thread.
- **FUNCTION** is the same machinery one level down, with ten tiles, each its own command
  (`0x4d` P.AMP/ATT through `0x0b` MONI; these are touch-only commands, distinct from the
  physical keys'), and "tap toggles, hold opens settings" is two function pointers and a
  200-tick threshold (0.8 s). All ten tiles are used and there is one page, so nothing can be
  added without either taking a function away or building a second page.

How the homebrew loader puts an APPS tile and per-app tiles on MENU page 2, and a row in SD
CARD, is on [../modding/homebrew-sdk.md](../modding/homebrew-sdk.md).

### Renaming menu items

Because the labels of the SET lists and screens are plain strings reached through tables, they
can be renamed without touching code. fwmod's `labels` recipe does this for 1.11–1.42 (icom-emu
`docs/FWMOD-SPEC.md` §10.4; the tables are found in each release from anchors that do not move,
by `sdk/tools/find_menu_tables.py`, and in the older layouts by `radios/ic7300/discover_ui.py`).
It edits four tables, each through its English text field:

| Table | Base (1.42) | Record | Count | Longest existing text |
|---|---|---|---|---|
| Action catalogue (SET rows that *do* something) | `0x2018ed48` | 20 B | 39 | 24 |
| Screen titles | `0x2018fe24` | 24 B | `0x61` | 27 (shared with labels) |
| Screen labels (as a parent list shows them; a first byte below `0x20` is an icon and is kept) | the same | 24 B | `0x61` | |
| Settings items | `0x20190ecc` | 64 B | 326 | 38 |

A new label may be no longer than the longest text its table already holds, because the list
widgets were laid out for those. A shorter label is written in place when no other pointer
points into the middle of the old string; otherwise the new text goes to the free RAM at
`0x205f0000` and every field that used the old string is repointed. Two rules exist for safety
rather than layout. Labels are printable ASCII only. And a rename that touches a transmit- or
safety-related item (any whole word such as TX, POWER, TUNER, VOX, SPLIT, PTT, TIME-OUT, ANT,
ALC, KEY, BK-IN or TRANSMIT, or BAND EDGE) is refused unless the user overrides it, because a
label that misdescribes such an item could lead an operator to transmit when they did not mean
to. All four tables are present in every release from 1.11 to 1.42, not only in 1.40–1.42 as this
page first read them (corrected 24 Nov 2026; see the recipe table in
[../modding/patch-pipeline.md](../modding/patch-pipeline.md)). Their record counts grow with the
firmware — action catalogue / screens (from SET) / settings items: 37 / 90 / 258 in 1.11–1.14,
37 / 90 / 261 in 1.20–1.21, 37 / 92 / 264 in 1.30, 39 / 97 / 325 in 1.40, and 39 / 97 / 326 in
1.41–1.42. The consecutive "Beep Level" / "Beep Level Limit" records anchor the settings table,
at indices 29/30 in 1.11–1.21 and 31/32 in 1.30–1.42. The SD CARD registry is found separately
(seven rows before 1.20, eight afterwards), because subtracting 1.42's SD CARD index would take in
unrelated records in an older release. The recipe was written against 1.42, and its builds for the
older releases boot in the emulator (an independent static analysis, 24 Nov 2026; icom-emu
`docs/FWMOD-SPEC.md` §10.4; **confirmed (static + emulator)**). The MENU *tile* screens still
differ across releases (1.30 has no PRESET tile and numbers the tile command differently), but that
is the homebrew loader's concern, not these label tables.

### The other radios

None of the other three has had its menu tables traced. What is known is behavioural: on the
IC-9700 MENU, QUICK, M.SCOPE (push for the mini scope, hold for the full scope) and EXIT act as
on the IC-7300, and System Language is under SET > Display. On the IC-705 the home screen has
no permanent soft-key row; MENU and FUNCTION are touch grids, and SQ6EMM's patch adds
Transverter and Apps after Others on SET's fourth page. On the IC-7610 the main CPU takes the
operate data as CI-V frames over SCIF3 from a peer not yet identified (not, as first read, as
"panel pages" through a CS1 mailbox), keeps it in its own state, and writes what the screen
needs into the dual-port RAM at CS2 `0x08000000`, from which the display CPU draws. In the
emulator the display CPU has drawn the operate screen, its labels and a live waterfall from the
main CPU's own data; the redraw stops after one frame for want of the inter-CPU paint doorbell
(see [../hardware/display.md](../hardware/display.md) and
[../../ic7610/emulator.md](../../ic7610/emulator.md)). Both
the IC-9700 and IC-705 firmware choose a language from a factory record, so an emulator with a
blank EEPROM comes up in Japanese until a language is set.

## Fonts

Text is drawn from TrueType fonts carried in the update file, not from bitmap fonts. On the
IC-7300 the OpenVG GPU draws every glyph as a vector path, which is why the emulator could only
show readable text once its OpenVG model rasterised paths.

- **IC-7300.** Two fonts sit in fixed 64 KiB-aligned slots of the container (chunk1 and chunk2),
  each a size prefix and a raw `.ttf`. Font 2 (25,636 bytes) is byte-identical in every release
  from 1.11 to 1.42; font 1 changed size at 1.20 and 1.40. Icom's 1.20 notes add English,
  German and French layouts to the Full Keyboard, and 1.40 added new indicator and customisation
  text, which fits new glyphs; that link is a correlation, not a traced cause. The firmware opens
  each font by its size prefix, so the zero padding after font 2 (39,896 bytes) is flashed and
  covered by the MD5 but never read. That is the space the logo patch uses. Font 1 is Icom's
  proportional `ICOMp_UD_Medium_JP` (635 code points: printable ASCII, a few symbols, and the
  kana and kanji of the Japanese menus; all digits the same width), and font 2 Iwata's
  half-width "IWA-UD Gothic display M" (163 code points: ASCII and half-width katakana). The
  names and coverage were read by the SDK's TrueType work, which opens both fonts in place with
  the firmware's own FreeType (icom-emu `sdk/include/hb/ttf.h`, `sdk/api/display.md`, commits
  `a3c4eff`, `73c0cc8`; **confirmed (static + emulator)**), and agree with HB-7300's reading of
  the name tables (`ICOMp_UD_Medium_JP`, Iwata, version 001.02, 2015; font 2's PostScript name
  `SUDGoDspIWA-HW-Md`; `docs/IC-7300_firmware_analysis.md`, §7a). Both are Iwata's copyright.
  HB-7300's sizes, 176,700 and 25,634 bytes in 1.42, differ from this page's 25,636 for font 2
  by two bytes, which may be how each counts the prefix or trailing bytes; not checked.

  **How the IC-7300 draws text.** The chain is font file → FreeType 2.4.4 outline → OpenVG path
  → GPU. The glue layer names itself in its error strings (`TxtRender_FT2_*` around
  `0x2007ab98`–`0x2007b24c`, `TxtRender_cv_getTrueTypePath` for outline to path,
  `TxtRender_VG_*` for the OpenVG objects), and each error string names the FreeType call it
  follows, which is how the entry points were identified. The version comes from
  `FT_New_Library` (2.4.4). The fonts' base and size are two `{base, size}` pairs at
  `0x2039039c`, pointing into XIP flash at `0x18210004` and `0x18240004` in 1.42, and the loader at
  `0x200ae284` passes them to `FT_New_Memory_Face`. The firmware loads glyphs with hinting and
  embedded bitmaps off. There is no glyph cache to borrow: glyphs become OpenVG paths and images
  inside the GPU driver (all 1.42; **confirmed (static)**, with the SDK's own use of the same
  FreeType **confirmed (emulator)**). An app can now draw in these fonts; see
  [../modding/homebrew-sdk.md](../modding/homebrew-sdk.md).
- **IC-9700.** A large TrueType font (`0x3a2584` bytes) at slot `+0x3f0000` and a small one at
  `+0x7e0000`; both are byte-identical in all 31 releases. The size suggests the large one
  carries the Japanese glyphs (inferred). Renesas's TxtRender opens them with FreeType 2
  (`FT_New_Memory_Face`, from `TxtRender_FT2_Create`, E1.50 `0x2017d404`) and draws each glyph as
  an OpenVG path or an OpenVG image, through R-GPVG 2.6.2 and EGL (**confirmed (static)**). Since
  12 Dec 2026 the engine's register-level use, the two flipped frame buffers and the command
  stream are traced too; see [../hardware/display.md](../hardware/display.md). The
  image also carries libpng 1.6.12, for screen captures and Share Pictures, with zlib, and
  libjpeg 9c (14 January 2018) for picture decoding. See
  [../../ic9700/firmware.md](../../ic9700/firmware.md).
- **IC-705.** Two TrueType fonts in the constant region the firmware reads at `0x18c00000` and
  `0x18fa2588`; never changed in 24 releases. The large one is the same file as the IC-9700's
  large font: both are 3,810,692 bytes after their length prefix and have the same SHA-256. The
  renderer is FreeType: release 1.40 rebuilt it as
  a smaller build (the `pshinter` and `type1` module names disappeared and the image shrank by
  78 KB).
- **IC-7610.** The display CPU's ARM image contains the large VFO font and the
  scope-label font. Its complete domain-2 slot also contains the fallback OEM
  logo, menu-tile graphics and two SFNT faces. They were recovered by rerunning
  the display CPU's loader (Advance 66, icom-emu `8c1689d`) and rechecked
  against the fresh 1.45 package. The graphics prefix is at `0x18010000`
  and the stream begins at `0x180f4648`, expanding to 4,770,804 bytes at
  `0x0c000000`, SHA-256 `4dfac9d1…`. The fallback faces start at
  `0x18320004` and `0x18370004`. The first extraction stopped at the
  compressed ARM program and missed these adjacent assets. The identity
  selector at `0x187f0000` also knows an alternate bank at `0x18400000`
  with faces at `0x18710000`/`0x18760000`. The source of that bank remains
  open. The display CPU's image also carries 28
  numeric-font table pointers at `0x201926f0`, separate from the SFNT faces above (the large VFO
  and scope digits are drawn from these), and a compiled UI catalogue — 97 lists, 53 actions and
  1,864 widgets of 14-byte geometry — indexed from `0x2002bc9c` (an independent static analysis, 24 Nov 2026, **confirmed (static)**). The main CPU has its own
  256-entry width table, copied from CS2 `0x08001bc0` into RAM, for its debug console; that
  address is inside the dual-port RAM the two CPUs share. Its RAM address moved between 1.30 and
  1.44, and when the table reads as zeros, as it did in the first emulator, the main CPU's text
  routine wraps for ever and the radio never finishes booting. See
  [../../ic7610/hardware.md](../../ic7610/hardware.md).

## Icons and bitmaps (IC-7300)

The touch-screen icons are a table of 708 pointers at `0x20335234` (`g_icon_table`). Each points
to a 32-byte header (width at `+0x0c`, height at `+0x0e`, data offset `0x20` at `+0x04`) followed
directly by the pixels, BGRA8888 with each row padded to a multiple of four pixels. Two routines
draw them, both refusing an id of 708 or more.

The 708 slots hold only 319 distinct images. 299 come in pairs (`i` and `i + 354` point at the
same header, perhaps one bank per drawing context), 18 small tick marks are shared four to eight
ways, and two 47×43 singletons are unidentified. About 150 distinct icons have been named: the
MENU tiles (SET, SCOPE, VOICE, KEYER, DECODE, RECORD, MEMORY, METER, MPAD, SCAN, SWR), meter
labels (Po, SWR, ALC, COMP, Vd, Id and their S/x pairs), TX, TUNE and E-TUN in their states,
ATT steps, filter shapes, transport controls, the SD card icon and status badges. The full list,
with addresses and sizes, is icom-emu `notes/icon_table.csv`; jeskko's `tools/extract_icons.py`
decodes them from your own `body.bin`. The icons are Icom's artwork, so no extracted image is
kept in either repository.

The icons are part of the main image, so they change with it. On the IC-9700 they are most
likely in the graphics pack, decompressed to SDRAM at boot; on the IC-705 in the graphics region
of the main domain. Neither has been decoded.

## The start-up screen

### IC-7300

The splash has two parts. The text (MY CALL and the version) is set up by
`opening_screen_build_frame` (`0x20037c10`), which fills a small parameter block; the drawing is
done by the splash renderer at `0x2009060c`. The logo is three 8-bit alpha masks in the
container's chunk3: the red ring (34×33), "ICOM" (154×44) and "IC-7300" (150×21), filling the
11,244-byte chunk exactly. They are reached through a three-entry table just before the icon
table and drawn as OpenVG `VG_A_8` images multiplied by a solid paint, so **the colours are in
the code**, not the image: any replacement image becomes a one-colour mask. The code reads the
masks through the XIP window at `0x18000000`, using slot A's addresses; when slot B is running it
adds `0x3f0000` to the pointer itself, so one pointer serves both slots. Chunk3 is
byte-identical in every release from 1.11 to 1.42.

**The logo format, as a patch must produce it** (1.42; icom-emu `docs/FWMOD-SPEC.md` §10.3).
fwmod turns any picture into a replacement for the "ICOM" mask with integer arithmetic only, so
that every implementation produces the same bytes:

1. **Opacity.** Each pixel's luminance, `(299 R + 587 G + 114 B + 500) // 1000`, optionally
   inverted, times its alpha, scaled back to 0–255.
2. **Crop** to the pixels with opacity above 8.
3. **Size.** Scale to a height of 44 pixels (the stock wordmark's) unless that makes it wider than
   440, in which case scale to 440 wide.
4. **Resize** with an exact box filter: each output pixel is the area-weighted sum of the source
   pixels it covers, rounded once. Floating point is avoided on purpose, because a float resize
   would not reproduce the reference bytes.
5. **Rows** of one byte per pixel, each padded with zeros to a multiple of four bytes, which is the
   stride the OpenVG `VG_A_8` image expects.

The mask is placed by default where "ICOM" was centred, at x = 240 − width/2,
y = 121 − height/2, and must fit the screen and end above y = 165, the top of "IC-7300". Its bytes
go into font 2's slack, aligned to 256 bytes. The patch then changes the wordmark header's
width, height and pointer, and the two `mov` immediates that give the drawing position. The red
ring either moves with the wordmark (it keeps its offset of 13 left and 35 up) or is removed by
zeroing its mask. The GM4BRI patch is this format with "GM4BRI" rendered as text: a 235 × 44 mask
at (123, 99). The format has been rehearsed through an emulated SD-card update and has not been
on a radio.

SET > Display > Opening Message switches the whole splash off or on (item `0x70`, default ON,
EEPROM `0x1a8f`); with it off there is no splash at all, not just no message. MY CALL is ten
ASCII bytes at RAM `0x203de53c`, EEPROM `0x1a90`. The GM4BRI logo patch, which replaces the
"ICOM" mask, is described step by step in
[../modding/patch-pipeline.md](../modding/patch-pipeline.md).

### IC-705

The IC-705 is the only one of the four that lets the owner replace the start-up picture. The
manual asks for a 24-bit BMP of 480×272 pixels, named in 23 characters or fewer, in
`IC-705\OpeningPicture\` on the card; SET > SD Card > Opening Picture selects it and the radio
restarts to show it. The manual adds that the picture then shows with no card in the slot and
after a Partial or an All Reset (Advanced Manual A7560-7EX, p. 9-8; Basic Manual p. 8-27). The
firmware explains why: the routine at `0x200693b0` (E1.40) copies the picture from the card
into flash at `0xfc0000`, just above the constant region of fonts and resources, where neither
reset touches it. The routine arrived with the feature at J1.09. The space is tight: from `0xfc0000` to the end of the
16 MiB flash is 256 KiB, too small for the 24-bit picture (382.5 KiB) but just enough for the
same picture at 16 bits per pixel (255 KiB), the panel's own format. So the firmware most
likely converts it to RGB565 as it copies (inferred from sizes only; the flash map above
`0xc00000` is itself disputed, see [../hardware/flash-eeprom.md](../hardware/flash-eeprom.md)).
SQ6EMM's patched images write "customized by Dawid SQ6EMM - 20261119v14" over Icom's logo.

### IC-9700 and IC-7610

The manuals offer only the text Opening Message (and on the IC-7610 MY CALL); no picture can be
loaded. The firmware is not traced. The IC-9700 slot holds a bitmap at `+0x7ec000`, byte-identical in all 31 releases;
it is the obvious candidate for the logo, but nothing ties it to the splash yet. SQ6EMM's
patched IC-9700 image shows his text on the opening screen as on the IC-705.

## Band plans and band edges

### IC-7300: four diodes choose the region

The IC-7300's main unit carries a matrix of diodes that are fitted or left out per market. Four
of them (D404, D407, D410, D413) form an index that a table at `0x20198a40` turns into a
`region_code` from 0 to 7. The region code picks one of eight TX band tables (pointer array
`0x20198a20`) and one of eight RX tables (`0x20198a00`). The tables are 32-bit hertz pairs
ending in `0xffffffff`.

| region_code | Variant (service-manual version number) | What sets it apart |
|---|---|---|
| 0 | USA (#02) and Japan (#01) | 160 m 1.800–2.000, 80 m 3.5–4.0, 40 m 7.0–7.3, 6 m 50–54 |
| 1 | none known | a byte-for-byte copy of region 0 |
| 2 | EUR (#03) | 160 m from 1.810, 80 m to 3.8, 40 m to 7.2, 6 m to 52, **4 m 70.0–70.5** |
| 3 | Italy (#05, inferred name) | as EUR but 160 m from 1.830 |
| 4 | Spain (#06) | as EUR but 160 m 1.810–1.850 and 4 m 70.150–70.250 |
| 5 | Taiwan (#07, inferred name) | channelised slices on 80 m and 6 m, 30 m from 10.130 |
| 6 | Korea (#08) | 160 m 1.800–1.825, 80 m in two pieces |
| 7 | EXP (#12) | as region 0 but 160 m from 1.810 |

Five more diodes then adjust the tables (D401 enables everything above 30 MHz, and without it the tables stop at 30 MHz; D402 widens
40 m to 7.3 MHz in regions 5 and 6, as shipped; D416 gives regions 5 and 6 general-coverage
receive, 0.03–74.8 MHz; D419 and D422 form a two-bit selector over four transmit tables, and
removing D422 alone gives continuous TX from 0.1 to 74.8 MHz, the well-known "open TX" diode mod;
removing D419 alone gives 1.6–54 MHz, and removing both 1.6–30 plus 50–54 MHz. See
[../../ic7300/hardware.md](../../ic7300/hardware.md)). The
full tables and the per-diode derivation are in icom-emu `notes/band-plans.md` and
`notes/diode-matrix.md`; the external checks against the Spanish, Italian and Korean band plans
are exact matches, the Taiwanese one has not been checked.

**Band Edge Beep.** The firmware also holds Japan's JARL band plan as a separate table
(`0x20198940`: six 80 m segments, no 60 m, 40 m to 7.2 MHz). Only the Band Edge Beep uses it,
and only when its setting is above 1. The setting's options are, in order, OFF, ON (Default),
ON (User) and ON (User) & TX Limit, the last of which also stops transmission outside the user
edges (IC-705 Basic Manual p. 8-2 gives the same four), and the factory reset forces it to 3 whenever
`region_code` is 0, for USA and Japanese radios alike. jeskko's reading is that by default
both beep at the Japanese segment edges. The owner can change the setting; it is a default,
not a lock. Read literally, value 3 is "ON (User) & TX Limit", which sits awkwardly with the
next paragraph (see "Disagreements").

**User band edges.** The firmware has eleven user band-edge slots, which it sets to `0xffffffff`
from the User Band Edge screen's "Reset All Edges" and from *both* kinds of reset (see
"Disagreements"). A Band Edge setting of "User & TX limit" with an empty table inhibits every transmission, and the TX
indicator shows dotted: this is what made the IC-7300 emulator refuse to transmit until its
EEPROM image was corrected.

### The other radios

Not traced in the same depth. The IC-9700 and IC-705 have E (export) and J (Japan) builds, and
each main image carries a 16-byte destination code. The IC-9700's updater compares it with the
running image's and refuses a cross-region file (inferred from disassembly, not run); see
[update-mechanism.md](update-mechanism.md). Where their band tables live, and whether hardware
straps choose among them as on the IC-7300, is unknown.

## The band scope's state

- **IC-7300.** The scope's frequency axis is computed into a large live UI-state structure
  (`g_radio_ui_state_base`, `0x2040376c`): a mode byte (0–4) at `+0xe04` and the low and high
  edges (centre ∓ half-span) at `+0xe18` and `+0xe1c`, recomputed by `scope_state_recompute`
  from a source structure at `0x203fa170` that holds the user's settings. A span-class byte
  switches at a half-span of 50 kHz. `scope_freq_to_position` maps a frequency to a screen
  position, returning −1 or −2 when it falls off either edge. The bar heights come from a separate
  task, `spectrum_scope_fft_task`, a 512-point FFT producing dB-scaled bytes. The exact meaning
  of the five modes, and the drawing code, have not been followed.
- **IC-9700.** Two spectrum units in the FPGA's CS1 window (`0x04000800` MAIN, `0x04000c00` SUB)
  deliver sweeps that DMA channel 1 copies out. The firmware takes 475 points, adds the
  reference-level offset and clamps each to 0–160, exactly the range of the CI-V scope waveform
  output (inferred as scope data, strongly).
- **IC-705.** The IF DSP sends the scope over RSPI3 in blocks of a header and 238 words, each
  word carrying two 9-bit points; the firmware scales them to 0–160. The CPU tells the DSP the
  centre offset (`12xxxxxx` words) and the span in kHz (`30xxxxxx` words).
- **IC-7610.** Icom's block diagram has the RF FPGA compute the FFT and hand it to the display
  (sub) CPU. The emulator agrees: the main CPU passes 689 magnitude bytes a frame through the
  CS2 dual-port RAM, and the display CPU draws the scope and the waterfall, coloured through ten
  RGB565 palettes in its image; see [../hardware/display.md](../hardware/display.md). Before those
  bytes are written the main CPU normalises each magnitude to an internal range of 0..200 by
  `clamp(x + floor(R/5) − 80)` (R the reference-level setting), wider than the IC-9700's and
  IC-705's 0–160; the normaliser is at `0x200a9c6c` (an independent static analysis,
  24 Nov 2026, **confirmed (emulator)**; the absolute dB calibration stays plausible).

On all four the CI-V `27` commands read and set the same scope state; see
[../civ/command-reference.md](../civ/command-reference.md).

## Disagreements and open points

- **The slot-B offset for the splash masks (corrected, 24 Nov 2026).** This page said the mask
  pointers are offset by `+0x3f0004` when slot B runs. The fwmod specification (§2), which the
  logo rehearsal's slot-B boot exercised, gives the offset the code adds as `0x3f0000`, the
  distance between the slots; the stored pointers themselves point four bytes before each mask.
  This page now follows the specification.
- **The fonts' names (settled).** They were reported from HB-7300 only; the SDK's TrueType work
  now opens both fonts with the firmware's own FreeType, and the names and coverage agree.
- **HB-7300's OpenVG reading of the blobs after the fonts.** HB-7300's analysis
  (`docs/IC-7300_firmware_analysis.md`, §7a–§7d) concludes that the large high-entropy blobs
  after the fonts, at flash addresses it gives as `0x18285000` to `0x183xxxxx`, are OpenVG path
  data for the UI. This page does not follow it. HB-7300 maps file offsets to flash by
  subtracting the header, and on that mapping those addresses fall in the DSP Data and FPGA
  components of the file (file `0x26aa82`–`0x31ae2d` and `0x31ae3e`–`0x3c5596` in 1.42), which
  are not flashed by the main CPU at all but sent to the DSP; the flashed region ends at
  `size1` (`0x252bf0`). HB-7300's own later container notes (`docs/container-format.md`)
  identify the same bytes as those two components, which supersedes the earlier reading. That
  the UI draws text through OpenVG paths stands, from both projects. Its two small 8-bit masks
  at flash `0x18250000` (36 × 33) and `0x182504a4` (156 × 44) lie in chunk3, the chunk that holds
  the splash masks described above; whether they are two of those three masks is not checked.

- **Which reset is which.** The factory-reset routine skips item `0x71` (MY CALL) and items
  `0x90`–`0xf6` when its reset type is 1, which jeskko's notes label All Reset; read that way,
  an All Reset keeps the callsign and a Partial Reset clears it. Icom's manual says the
  opposite: a Partial Reset keeps MY Call, the keyer and RTTY memories, User Band Edge, REF
  Adjust, Fixed Edges and the preset memories, and an All Reset clears everything (IC-7300 Full
  Manual A7292-4EX-11, p. 14-4). The emulator agrees with the code, not with the labels: an
  EEPROM captured after the reset the tools called "All" still had MY CALL as zero bytes, and
  the one they called "Partial" filled it with spaces. The simplest explanation is that the
  labels are swapped (type 1 is Partial Reset, type 0 All Reset), and the manual's list of
  kept items then suggests what `0x90`–`0xf6` hold. This page uses the manual's meaning where
  it describes behaviour; the notes' labels are not yet corrected.
- **User band edges and resets.** Both reset types call the routine that writes `0xffffffff` to
  the user band-edge slots, yet the manual says a Partial Reset keeps User Band Edge (p. 14-4).
  The manual also says the edges start filled in ("Initially, all band edges are entered", p.
  3-7, up to 30 of them), where the firmware has 11 slots it resets to `0xffffffff`. A slot of
  all ones may simply mean "use the regional edge", which would reconcile both; not checked.
- **Band Edge Beep's forced default.** If value 3 means "ON (User) & TX Limit", a reset on a
  region-0 radio would select the user edges with a TX limit, and the same reset wipes the user
  edges; that combination is exactly what stopped the emulated IC-7300 transmitting. Real USA
  radios are not known to go deaf to PTT after a reset. Either the option order is not the
  value order, or region 0's "user" edges are filled from the Japanese table rather than left
  empty; the manual's "initially, all band edges are entered" (p. 3-7) points to the second.
  Not resolved; it needs a reset on a real region-0 radio, or the setting's value table read
  from the firmware.
- **The UI tick's rate (resolved).** Earlier notes treated the 250 µs MTU2 interrupt as the UI
  tick, which made every hold threshold sixteen times too short, and an earlier reading took
  M.SCOPE's 125 ticks as 1 s. They are different clocks: the interrupt (`0x20005b98`, 4000/s)
  divides by 16 through `0x20062d74` to the stage at `0x200631ec`, which increments the UI counters
  every 4 ms, 250 a second; the RTX tick is a third clock, OSTM0 at 1 kHz (icom-emu
  `machines/ic7300/README.md`, open issue 6, and `notes/ui-menu.md`, commit `4843b56`). The
  touch-and-hold threshold (250 ticks) is the manual's 1 second.
- **M.SCOPE's hold time (open).** Icom's Basic Manual says "Hold down M.SCOPE for 1 second" for
  the full scope; the firmware queues `0x7d`, 125 UI ticks, 0.5 s, and the same constant sits at
  about 28 other call sites in 1.42. Either the manual rounds up or its figure is loose; nobody
  has timed a real radio.
- **MENU and QUICK key codes.** The first trace of the key path labelled two handlers as MENU and
  QUICK from the FRONT CHECK MODE list's numbering. The real key codes show those handlers are
  A/B and SPLIT; the mechanism traced is right, the labels were not.
- **HB-7300's menu records (resolved, 23 Nov 2026).** Earlier versions of this page left open
  whether HB-7300's 262 labelled records were the 64-byte settings items read from another
  offset, and reasoned that "326 settings items against 262 labels" would fit items sharing or
  lacking labels; they also repeated HB-7300's "pointer filled in at run time" at `+0x28`. The
  comparison has been made (H9, above). Where the records fall on the settings items they are
  those items, read `0x18` bytes in; but 262 counts distinct label strings drawn from several
  tables, so the 326-against-262 reasoning does not hold; the "marker" is a second short label;
  and the "runtime pointer" and "flags" are the next item's live-value pointer and type word.
- **The settings catalogue's record layout.** `notes/kernel-rtos.md` first read it as
  `{English, Japanese, action, query, flags}` from about `0x2018eebc`; `notes/ui-menu.md`
  corrects this to `{action, query, flags, English, Japanese}` from `0x2018ed48`. The later
  reading is used here. One consumer truncates a catalogue index to 8 bits, so an index above
  `0xff` is version-dependent.
- **Icon pairs.** That the paired banks serve two drawing contexts (MAIN and SUB strips, say) is
  a hypothesis; nothing has tested it.
- **IC-7610: "the main CPU draws the screen" (superseded 24 Nov 2026, Advance 54).** Earlier
  versions of this page said the IC-7610's main CPU draws the UI in software and a second RZ/A1H
  only scans it out, and gave the main CPU's width table at `0x08001bc0` as the radio's font
  source. The main image holds no 800 × 480 frame and no VDC5 or OpenVG access, and the path once
  read as its back buffer (`0x202ccc80`, copied to CS3) is its 30-second audio recorder. The
  display CPU draws everything from its own image (domain 2); its label typefaces and icons come
  from a resource package, a fallback copy of which is carried in the update container's domain-2
  slot (corrected 24 Nov 2026 — no chip dump needed; the identity-matched "match" banks may be on
  IC6211, provenance open). See [../../ic7610/firmware.md](../../ic7610/firmware.md).
- **IC-7610: "the field serializer never runs, so the screen stays blank" (superseded 24 Nov
  2026, Advance 60).** That reading looked for the screen in the main CPU. Joined to the display
  CPU through a shared CS2, the main CPU's firmware writes the operate fields and the display CPU
  draws them; the emulator now stops at the paint doorbell instead
  ([../../ic7610/emulator.md](../../ic7610/emulator.md)).
- **IC-7610: what answers at `0x08001bc0`.** Earlier versions of this page left open whether it
  is an FPGA configuration port or a window on a flash. It is inside the CS2 dual-port RAM
  (`0x08000000` up); what supplies the width table there, and what the updater's page loop to the
  same address feeds, are unknown. See [update-mechanism.md](update-mechanism.md).
- **IC-7610: the SCIF3 peer (withdrawn).** The emulator session calls it "the sub CPU", but the
  display CPU, Icom's Sub CPU, talks to the main CPU over CS2, and SCIF3 is the [REMOTE] jack's
  CI-V port, so there is no internal peer (corrected 8 Dec 2026,
  [../../ic7610/civ.md](../../ic7610/civ.md)).
- **IC-9700 bitmap at `+0x7ec000`.** Assumed to be the logo by analogy; not confirmed.
- **IC-9700 "OpenVG not traced" (superseded 24 Nov 2026).** Earlier versions of this page said
  the IC-9700's drawing path was not traced. The firmware study names the libraries from their
  strings and follows TxtRender's glyph calls into OpenVG (icom-emu
  `machines/ic9700/notes/firmware/03-ui-screens-strings.md`; `14-misc-protection-power.md` §8);
  the IC-9700 draws as the IC-7300 does. The IC-705's path is still not traced.
- **Taiwan and region code 1.** The Taiwanese table is identified by elimination only, and no
  known variant uses region code 1.

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| Screen ids, two per-screen tables, navigation stack, current screen byte | icom-emu `notes/ui-menu.md:270-300` | confirmed (static and live) |
| Category registry, settings items, action catalogue; tap and MULTI paths | `notes/ui-menu.md:108-189` | confirmed (static and live) |
| "Homebrew Apps" row added by data alone | `notes/ui-menu.md:191-215`; `sdk/examples/homebrew-apps-menu/` | confirmed (emulator) |
| List cursor state persists in EEPROM | `notes/ui-menu.md:217-226` | confirmed (static) |
| QUICK MENU list widget and commit patterns | `notes/ui-menu.md:34-106` | confirmed (static) |
| Text-entry fields, MY CALL address and EEPROM offset, keyboard needs a trailing space | `notes/ui-menu.md:375-436`, `:450` | confirmed (static and live) |
| Dialog items and message records | `notes/ui-menu.md:228-268` | confirmed (live) |
| Key-to-command path; MENU/QUICK label correction | `notes/ui-menu.md:321-373` | confirmed (mechanism); labels corrected |
| UI tick 250/s, M.SCOPE 125 ticks, touch hold 250 ticks, soft-key rows | `notes/ui-menu.md:438-450` | confirmed (live) |
| UI tick is the 250 µs interrupt divided by 16 (stage `0x200631ec`); RTX tick separate; M.SCOPE 0.5 s against the manual's 1 s | icom-emu `machines/ic7300/README.md`, open issue 6; `notes/ui-menu.md`, "UI tick counters" (commit `4843b56`) | confirmed (disassembly + emulator); the discrepancy open |
| FRONT CHECK MODE list | `notes/ui-menu.md:14-32` | confirmed (strings) |
| 262 labelled menu records, layout `+0x10`/`+0x14`/`+0x1c`/`+0x24`/`+0x2c` | HB-7300 `docs/menu_labels.md`; `docs/IC-7300_firmware_analysis.md` §12 | partly: the count reproduces but is of label strings; layout corrected (next row) |
| 262 = distinct labels (270 less eight one-character); sources by table; on the 64-byte settings items: English, Japanese, values agree, `+0x14` a second short label, `+0x28`/`+0x2c` the next item's pointer and type | IC-7300 session test results, 23 Nov 2026, H9; icom-emu `notes/ui-menu.md:247` (the shared empty string) | confirmed (static) |
| Font names `ICOMp_UD_Medium_JP`, `SUDGoDspIWA-HW-Md` (Iwata) | HB-7300 `docs/IC-7300_firmware_analysis.md` §7a | reported (HB-7300) |
| Blobs at flash `0x18285000` up are OpenVG path data | HB-7300 `docs/IC-7300_firmware_analysis.md` §7d | contradicted (they are the DSP Data and FPGA components) |
| Opening Message gates the splash | `notes/ui-menu.md:12` | confirmed (emulator) |
| Splash masks, positions, colours by code, slot-B offset | icom-emu `docs/PATCH-LOGO-IC7300.md:17-60` | confirmed (static and emulator frame) |
| Chunk3, font 2 unchanged 1.11–1.42; font 1 changes at 1.20 and 1.40 | `machines/ic7300/notes/firmware-versions-diff.md:13-49` | confirmed (hashes); glyph reason inferred |
| Fonts opened by size prefix; font 2 slack unread | `docs/PATCH-LOGO-IC7300.md:84-94` | confirmed |
| OpenVG draws all text as vector paths | `machines/ic7300/README.md:281` (the `openvg.c` model) | confirmed (emulator) |
| Icon table format, 708 slots, 319 images, BGRA8888, padded stride | icom-emu `notes/bitmaps.md:11-41` | confirmed |
| About 150 icons named; labels | `notes/bitmaps.md:51-58`; `notes/icon_table.csv` | confirmed (visual identification) |
| VDC5 GR2 plane and frame buffer | `notes/display-vdc5.md:78-96`; [../hardware/display.md](../hardware/display.md) | confirmed (live registers) |
| IC-9700 libraries: R-GPVG 2.6.2 and EGL, TxtRender over FreeType 2, libpng 1.6.12; 541 images in the graphics pack | icom-emu `machines/ic9700/notes/firmware/03-ui-screens-strings.md`; `14-misc-protection-power.md` §8 (study `97d124a`) | confirmed (static, strings) |
| IC-9700 libjpeg 9c | its version string in the E1.50 image; [../../ic9700/firmware.md](../../ic9700/firmware.md) | confirmed (bytes) |
| IC-9700 fonts and bitmap in the slot, unchanged in 31 releases | `machines/ic9700/notes/firmware-versions-diff.md:50-66` | confirmed (decode); bitmap's purpose unknown |
| IC-705 fonts, FreeType rebuilt at 1.40, graphics region | `machines/ic705/notes/firmware-versions-diff.md:23-50`, `:136` (commit `fc8e190`; `:156` on main) | confirmed (strings, layout); "smaller build" inferred |
| IC-9700 and IC-705 large fonts identical (SHA-256 `f879b359…40d9`) | IC-9700 session (9700 hash), 22 Nov 2026; IC-705 E1.40 hash by this project the same day | confirmed |
| IC-705 fonts read at `0x18c00000` / `0x18fa2588` | IC-705 Emulator session handover, 22 Nov 2026, §2 | inferred (BI1BIF trace; boots on it) |
| IC-705 opening picture copied to flash `0xfc0000` | `machines/ic705/notes/firmware-versions-diff.md:125` (commit `fc8e190`; `:145` on main) | confirmed (routine and its growth); destination address from the routine |
| SQ6EMM opening-screen text, SET page 4 | `machines/ic705/notes/sq6emm.md:38-40` | confirmed (emulator) |
| IC-7610 main CPU's debug-console width table from `0x08001bc0`, RAM target moved at 1.44, boot hang when zero | icom-emu feature/7610-fw `notes/ic7610-emulation.md:634-697`; feature/7610-fw-diff `machines/ic7610/notes/firmware-versions-diff.md:115-118`, `:174-178` | confirmed (live, static) |
| IC-7610 panel pages over the CS1 mailbox | feature/7610-fw `notes/ic7610-emulation.md:700-760` | superseded |
| IC-7610 operate data as CI-V over SCIF3 | IC-7610 session handover, 23 Nov 2026, §5 | confirmed (emulator) |
| IC-7610 serializer dormant, screen blank | feature/7610-fw `notes/ic7610-emulation.md` Advance 45 | superseded (Advance 60) |
| IC-7610 main CPU draws in software; `0x202ccc80` a back buffer | feature/7610-fw `notes/ic7610-emulation.md` Advances 38, 45 | superseded (Advance 54): the audio recorder |
| IC-7610 display CPU draws; two fonts inside its image | icom-emu branch feature/7610-fw at fdc56d4, `notes/ic7610-emulation.md` Advances 54–59 (`:2496-3002`); [../../ic7610/firmware.md](../../ic7610/firmware.md) | confirmed (static and emulator) |
| IC-7610 a fallback fonts/icons/logo package is carried in the domain-2 slot (`0x18010000`/`0x180f4648`, 4,770,804 B, sha `4dfac9d1…`; faces `0x18320004`/`0x18370004`); no chip dump needed — supersedes "label typeface and icons in flash, in no update" | an independent static analysis, 24 Nov 2026 verification, folded as the 7610 session's Advance 66 (icom-emu `feature/7610-fw` `8c1689d`) | confirmed (static, independent analysis); bank-selection policy confirmed by the display updater replay |
| IC-7610 upper display resource bank receives the same domain-2 body as the lower bank | [Display flash and resource trace](../../ic7610/firmware.md#display-resource-banks) | confirmed (stock instructions and synthetic flash replay) |
| IC-7610 main CPU drives the display CPU through CS2; stops at the paint doorbell | same, Advances 60–62 (`:3017-3238`) | confirmed (emulator) |
| IC-9700 language under SET > Display; blank EEPROM gives Japanese | `machines/ic9700/notes/bring-up.md:150`, `:300-302` | confirmed (emulator) |
| IC-705 language from a factory record | `machines/ic705/notes/bring-up.md:94`, `:131` | confirmed (emulator) |
| IC-705 home screen has no soft-key row; MENU and FUNCTION are grids | IC-705 Basic Manual pp. 2-4–2-7; IC-705 session handover | confirmed |
| IC-9700 keys MENU, QUICK, M.SCOPE, EXIT | `machines/ic9700/notes/front-panel.md:60-69` | confirmed (emulator) |
| Region code from D404/D407/D410/D413 and the lookup table | icom-emu `notes/band-plans.md:36-84` | confirmed (ROM) |
| Per-region TX/RX tables | `notes/band-plans.md:86-120` | confirmed (ROM); names of ITR and TPE inferred |
| Diode overlays D401, D402, D416, D419/D422 | `notes/band-plans.md:122-136`; `notes/diode-matrix.md:21-75` | confirmed (code); real-hardware states from the service manual's parts list |
| External check of ESP, ITR, KOR | `notes/band-plans.md:220-248` | confirmed (web sources, not primary documents) |
| JP narrow table used only by Band Edge Beep, forced default when region 0 | `notes/band-plans.md:169-218`; `notes/diode-matrix.md:390-410` | confirmed (code) |
| User band edges wiped by both resets; MY CALL and `0x90`–`0xf6` skipped by reset type 1 | `notes/diode-matrix.md:390-445` | confirmed (code); which reset is type 1 disputed |
| Partial Reset keeps MY Call, keyer and RTTY memories, User Band Edge, REF Adjust, Fixed Edges, presets | Icom, *IC-7300 Full Manual* A7292-4EX-11, p. 14-4 | confirmed |
| User band edges start filled; up to 30 | IC-7300 Full Manual p. 3-7 | confirmed |
| IC-705 opening picture: 24-bit BMP 480×272, kept with no card and through resets | Icom, *IC-705 Advanced Manual* A7560-7EX, p. 9-8; *IC-705 Basic Manual* A7560D-1EX-6, p. 8-27 | confirmed |
| Owner-visible display settings per radio | the manual pages listed under "What the owner can change" | confirmed |
| Factory EEPROM: the reset the tools called All left MY CALL zero; Band Edge "User & TX limit" inhibited PTT | IC-7300 Emulator session handover, 22 Nov 2026 | confirmed (emulator) |
| IC-9700 destination lock | `machines/ic9700/notes/firmware-versions-diff.md:303-306` | inferred (disassembly, not run) |
| IC-705 region code in each image | `machines/ic705/notes/firmware-versions-diff.md:258-260` | confirmed (strings); refusal not traced |
| IC-7300 scope state structure and functions | icom-emu `notes/band-scope-state.md:14-62` | confirmed (static); meanings of modes inferred |
| IC-7300 512-point scope FFT task | `notes/band-scope-state.md:79-86`; `notes/kernel-rtos.md` | confirmed (static) |
| IC-9700 475-point scope units | `machines/ic9700/notes/audio-path.md:65-73` | confirmed (code); identity inferred |
| IC-705 scope stream and control words | `machines/ic705/notes/bring-up.md:232-247` | confirmed (emulator) |
| IC-7300 text stack: FreeType 2.4.4, `TxtRender_*` glue, font pointers at `0x2039039c`, `FT_New_Memory_Face` caller `0x200ae284`; font names and coverage | icom-emu `sdk/api/display.md` (commit `73c0cc8`), `sdk/include/hb/ttf.h` (`a3c4eff`) | confirmed (static); the fonts rendered by the same FreeType confirmed (emulator) |
| Splash masks read through XIP `0x18000000`, slot B adds `0x3f0000` | icom-emu `docs/FWMOD-SPEC.md` §2 (commit `d70bbe6`); `docs/PATCH-LOGO-IC7300.md` | confirmed (static + emulator, slot-B boot) |
| Logo format: opacity, crop, integer box filter, stride, placement, ring | FWMOD-SPEC §10.3 | confirmed (code; emulator rehearsal, 1.42) |
| MENU and FUNCTION built from zone, command and handler tables, drawn by code; FUNCTION's commands and hold threshold | icom-emu `sdk/docs/ADDING-TO-MENUS.md` (commit `6ffbf39`); `notes/ui-menu.md`, "Tile screens" | confirmed (static and emulator, 1.42) |
| Label and logo tables present in all releases 1.11–1.42, with per-release record counts (catalog/screen/setting 37/90/258 … 39/97/326) and the Beep Level anchor shift; length limits, in-place or relocated, transmit-word refusal | FWMOD-SPEC §10.3–10.4, §12; an independent static analysis, 24 Nov 2026; `ADDING-TO-MENUS.md`, "Finding the addresses in another release" | confirmed (static + emulator; builds booted on the older releases) |
| IC-7610 scope magnitudes normalised to an internal 0..200 by `clamp(x+floor(R/5)−80)`; normaliser `0x200a9c6c` | an independent static analysis, 24 Nov 2026 (S05) | confirmed (static); absolute dB calibration plausible |
| IC-7610 display CPU: 28 numeric-font table pointers `0x201926f0` (distinct from the SFNT faces); UI catalogue 97 lists / 53 actions / 1,864 widgets (14-byte geometry) indexed from `0x2002bc9c` | an independent static analysis, 24 Nov 2026 (U06, U09) | confirmed (static) |

Credits: the tile-screen trace, the TrueType route, the logo format and the label recipe are
the 7300 Emulator session's (icom-emu, MIT). The independent label scan and the first reading of the font names are VK3TR's HB-7300 (no licence; cited
and paraphrased, the label list not copied), and the comparison of the scan with the settings
tables is the 7300 Emulator session's; see [../../SOURCES.md](../../SOURCES.md). The IC-7300 menu, dialog, icon, splash, band-plan and scope findings are jeskko's
(icom-emu `notes/`, MIT) with the IC-7300 Emulator session's live checks. The IC-9700, IC-705
and IC-7610 facts come from the 9700, 705 and 7610 Emulator sessions; the IC-705 font addresses
rest on BI1BIF's traces; the patched opening screens and the Apps menu are SQ6EMM's work.
