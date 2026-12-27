# Building a patched firmware image, end to end

A modified Icom firmware is built from the official update file, never from scratch. The
pipeline is the same on all four radios: decode the official `.dat`, change bytes in the
decompressed main image (and, only when there is no other way, in the data that sits beside
it), recompress, recompute the MD5, and re-encode. The result is installed with Icom's own SD-card
updater, because that updater checks nothing that its author cannot recompute (see
[../firmware/update-mechanism.md](../firmware/update-mechanism.md), "Integrity"). What differs
between the radios is the tooling and how far each step has been proved. On the IC-7300,
jeskko's `tools/icom_fw` and the GM4BRI start-up logo patch have run through every step,
including the stock updater, in the emulator but not on a radio. On the IC-9700 and IC-705,
SQ6EMM's patcher produces files that many people have installed on real radios. On the IC-7610
only an identity re-pack exists. This page walks the pipeline with the logo patch as the worked
example. It says which step is risky and why, and gives the tools for each radio.

See also: [../firmware/container-format.md](../firmware/container-format.md) (the byte layout
this pipeline edits), [../firmware/boot-chain.md](../firmware/boot-chain.md) (slots, marker, the
single-copy bootstrap), [sq6emm.md](sq6emm.md), [homebrew-sdk.md](homebrew-sdk.md),
[risks.md](risks.md), [../tools/emulators.md](../tools/emulators.md).

## The pipeline in one picture

```mermaid
flowchart LR
  A[Official .dat<br/>MD5 checked] --> B[Decode<br/>gen 1: LZSS<br/>gen 2: autokey + LZSS]
  B --> C[Decompressed main image<br/>+ bootstrap + data]
  C --> D[Patch<br/>byte edits, appended code,<br/>data in slack space]
  D --> E[Recompress body<br/>own LZSS encoder]
  E --> F[Recompute MD5<br/>re-encode autokey]
  F --> G[Emulator: boot,<br/>regression hash,<br/>stock updater rehearsal]
  G --> H[Back up the radio<br/>flash and EEPROM]
  H --> I[Install with Icom's<br/>SD updater]
  I --> J[Return path:<br/>official .dat or dump]
```

## The steps, and why each is done this way

| Step | What happens | Why it is done this way |
|---|---|---|
| 1. Start from the official file | Download the `.dat` from Icom and check its MD5 against the value the tool expects | Every address a patch touches belongs to one release. A tool that patches the wrong release writes code into the wrong place. Both the logo tool and SQ6EMM's patcher refuse any other input |
| 2. Decode | IC-7300: the body is LZSS-compressed in a fixed slot. IC-9700, IC-705, IC-7610: an autokey byte transform over each MD5 domain, then LZSS | Patching compressed bytes is impossible in practice: one changed byte alters everything after it in the stream |
| 3. Patch | Edit the decompressed image: data words, `mov` immediates, branch hooks, appended code | The base loader decompresses the body at every boot without verifying anything, so a patched body runs exactly as written (see [../firmware/boot-chain.md](../firmware/boot-chain.md)) |
| 4. Leave the bootstrap alone | The first 64 KiB of flash is copied unchanged from the official file | It is the one region with a single copy. The updater rewrites it only when it differs, so a patch that keeps it identical never puts it at risk (see "The bootstrap rule" below) |
| 5. Recompress | The tools use their own LZSS encoders, not Icom's | The output is a valid stream for Icom's decompressor but not byte-identical to Icom's. That does not matter: the radio checks the decompressed length, not the compressed bytes. jeskko's and SQ6EMM's encoders both compress a little better than Icom's, so a body that grows slightly still fits |
| 6. Fit the slot | The packer refuses a body whose compressed size exceeds its fixed slot | On the IC-7300 the body has a fixed slot ending where the fonts begin; on the IC-9700 the graphics pack follows the body and moves with it (SQ6EMM's v14 still leaves 1.38 MB free) |
| 7. Re-seal | Recompute the update MD5 over the domain; on generation-2 radios re-apply the autokey transform | The MD5 is unkeyed and its expected value is in the same file. It is a transfer check, not a signature |
| 8. Prove it in an emulator | Boot the patched image; compare the main-screen hash with stock; on the IC-7300, run the stock updater from an emulated SD card | The emulator runs Icom's own updater and boot code, so it catches a container the updater would refuse or a body that does not boot. It cannot catch timing differences on real flash, or behaviour of DSP and FPGA code it does not run |
| 9. Back up the radio | IC-7300: a JTAG dump, twice. IC-9700, IC-705: none possible without desoldering | The dump is the only way back if the update stops part-way through the one dangerous write (see [risks.md](risks.md)) |
| 10. Install | Icom's normal SD-card procedure | The updater writes the inactive slot and flips the marker only after the slot is complete, so the previous firmware stays in the other slot, until the next update: on the IC-705 the same file installed twice overwrites it (emulator; IC-705 session test results, 22 Nov 2026, claim 7) |
| 11. Return path | Install the official `.dat` again, or write the dump back | Installing stock is itself an update, with the same risks as step 10 |

## Worked example: the GM4BRI start-up logo (IC-7300)

This is the first patch built for a real radio in this project: the red-ring "ICOM" wordmark on
the IC-7300's power-on splash is replaced with "GM4BRI", installed through the radio's own SD
update. It is built for v1.42 only and refuses any other version. Everything below comes from
icom-emu `docs/PATCH-LOGO-IC7300.md` and the tools beside it in `machines/ic7300/patches/`.

### Finding the logo

The splash is not vector paths and not one of the 708 icons. It is three 8-bit alpha masks in
the container's "chunk3", the 11,244-byte region the container notes had listed as of unknown
purpose:

| Mask | Size | Drawn at | Colour (from code) |
|---|---|---|---|
| red ring | 34 × 33 | (150, 64) | red |
| "ICOM" | 154 × 44 | (163, 99) | white |
| "IC-7300" | 150 × 21 | (165, 165) | white, fading in |

The three fill chunk3 exactly (1,188 + 6,864 + 3,192 bytes). The route to them: the splash
renderer at `0x2009060c` calls a mask-drawing routine three times with index 0, 1, 2. That
routine indexes a three-entry pointer table at `0x20335228` (just before the icon table) to
six-word image headers holding width, height and a flash pointer. It then draws each mask as an
OpenVG `VG_A_8` image multiplied by a solid paint. The colour therefore comes from code, not from
the image. Whatever image is supplied becomes a one-colour mask. The masks were confirmed by
decoding them from chunk3 and matching them, pixel for pixel, against an emulator frame of the
held splash.

### What the patch changes

For `--text GM4BRI --keep-ring` (a 235 × 44 mask):

| Where | Stock | Patched | Why |
|---|---|---|---|
| Wordmark header: width | 154 | 235 | the new mask's size |
| Wordmark header: pointer | flash `0x2504a4` | flash `0x2464fc` | data now lives in font2's slack (below) |
| `mov r0, #x` for the wordmark | 163 | 123 | centred where "ICOM" was centred |
| `mov r0, #x` for the ring | 150 | 110 | the ring keeps its offset from the wordmark |
| Flash `0x246500`–`0x248d90` | zeros | the 10,384-byte mask | room the mask could not have in chunk3 |

Six bytes of code and data change in a 3.7 MB body, and 10,384 bytes are added.

**How room was made.** Chunk3 is full, and the "ICOM" slot (6,864 bytes) is too small for six
characters at the same height. The container gives font2 a fixed 64 KiB slot. The font uses
25,636 bytes of it, and the remaining 39,896 bytes are zeros that the updater writes and the MD5
covers, but that nothing reads (fonts are opened by their size prefix). The new mask goes there,
aligned to 256 bytes. The tool checks that the slack is still all zero first. The stock "ICOM"
bytes stay where they were, unreferenced, so nothing else moves. To support this, `icom_fw`'s
`pack()` gained a `slot_edits` argument that writes raw bytes into the fonts and chunk3 region
before the checksum is computed. It refuses edits anywhere else, because the body has its own
path (recompression), and the DSP and FPGA components after the checksummed region are not
covered by the MD5.

**Options rejected.** Redrawing in place does not fit. Making the code draw a colour (RGBA)
image would change the routine all three masks share, which is far more code to get wrong on a
radio, for a feature nobody asked for. Changing the text is what MY CALL already does, and it is
not a logo.

### Building it

```
emu/.venv/bin/python3 machines/ic7300/patches/make_logo_patch.py --text GM4BRI --keep-ring
emu/.venv/bin/python3 machines/ic7300/patches/make_logo_patch.py --image mylogo.png \
    [--invert] [--height 44] [--max-width 440] [--pos X,Y] [--preview preview.png]
```

The input is your own `private/ic7300/7300_142.dat`. The output is
`private/ic7300/patched/7300_142-<name>.dat`. The tool prints every edit, address by address. It
refuses stock files other than v1.42, an image that would not fit the screen or the free space
(about 39 KB, for example 440 × 88), and a ring that would land off screen.
`test_make_logo_patch.py` checks the result by following the firmware's own pointers through the
patched container. No Icom bytes enter the repository: the tools, the test and the rendered
`gm4bri.png` are original. The firmware, the patched file and every screenshot stay in
`private/`.

### Proving it in the emulator

| Step | Tool | What it shows |
|---|---|---|
| Fast path | `build_flash.py` the patched file, then `capture_splash.py` | The held splash frame matches stock outside the logo band (x 110–358, y 64–143). `regress_boot.sh` on the patched flash gives the stock main-screen hash, so nothing after the splash changed |
| The real-radio route | `rehearse_logo_update.py` | The whole procedure on the emulated radio, with QEMU's gdbstub as the JTAG probe and a persisted flash file as the chip (results below) |

The rehearsal, run 22 Nov 2026 with `--text GM4BRI --keep-ring`:

| Step | Result |
|---|---|
| Boot stock v1.42 | stock ICOM splash |
| `jtag_flash.py dump`, reboot | the 8 MiB dump is byte-identical to the chip that booted |
| SET > SD Card > Firmware Update, hold YES | "Checking the file", then "Updating MAIN CPU firmware" |
| The update and the watchdog restart | GM4BRI splash, then the main screen |
| The chip afterwards | slot B equals the container's blob; marker `SX3765 V1.00-003` set; slot A and the bootstrap unchanged; **no erase below `0x400000`** (38 erases: 37 × 64 KiB for slot B plus the marker sector) |
| Power cycle from the saved chip | GM4BRI splash again |
| `jtag_flash.py write` the dump, `verify`, reboot | stock splash; chip equal to the dump |

The slot-B boot also proves the logo patch works from either slot. The firmware adds `0x3f0000`
to the header pointer when slot B is active, and reads the mask from there.

### Installing it on a radio

Not yet done on a real radio. The procedure the rehearsal followed is:

1. **Dump first.** Take two JTAG dumps of the flash as in icom-emu `docs/RECOVERY-IC7300.md`
   and keep them with their `.sha256` files. *Risk:* opening the radio and connecting a probe
   to a 0.5 mm socket. *Recovery:* none needed, because a dump writes nothing. A dump that
   fails tells you the JTAG route does not work on this radio, and you should stop before
   writing anything.
2. **Copy the file** to the card as `IC-7300\7300_142.dat`, with no other `.dat` beside it, so
   the wrong file cannot be chosen.
3. **MENU > SET > SD Card > Firmware Update** (IC-7300 Full Manual §15, pp. 15-2–15-5). Agree,
   pick the file, and hold YES until "Checking the file" appears. *Risk:* a power cut while the
   inactive slot is written. *Recovery:* none needed, because the marker has not moved and the
   old slot boots.
4. **Leave it alone** until the frequency screen returns, about a minute on a radio (five
   minutes in the emulator, which writes flash at about 8 KiB/s). *Risk:* if the bootstrap were
   rewritten, a power cut would leave the radio dark. This patch leaves the bootstrap
   identical to v1.42's, and the updater skips unchanged blocks, so on a radio already running
   v1.42 no bootstrap byte should be erased. That is confirmed in the emulator, not on a
   radio. *Recovery:* write the dump back over JTAG (RECOVERY-IC7300.md, step 3).
5. **To go back**, run the same update with Icom's own `7300_142.dat`, or write the dump back.

The patch is version-locked. Every address is v1.42's. On another release the same
investigation would have to be repeated.

## fwmod: recipes instead of one-off scripts (IC-7300)

The logo tool above, the homebrew loader's `build.py` and every later IC-7300 change were each
their own script with their own checks. **fwmod** replaces them with one engine and one data
format, so that a change is described once, checked the same way, and can be combined with
others in a single build. It is the engine behind a planned firmware customisation wizard, and
its specification is written so that a port can reproduce the reference output byte for byte
(icom-emu `docs/FWMOD-SPEC.md`, commit `d70bbe6`; the Python reference is `tools/fwmod/`,
`406bddc`–`0fbb58f`). Like everything else on this page for the IC-7300, it has run in the
emulator and **never on a real radio**.

### The rules it is built on

- **No Icom firmware is shipped, fetched or sent.** The engine reads only a stock `.dat` the
  user supplies, and its output stays on the user's machine. Why: the firmware is Icom's, and a
  tool that carried it would be distributing it.
- **Recipes carry patch bytes only.** A recipe holds the small bytes it writes and the original
  bytes it expects to find there, at most 256 per write; anything larger (a mask the recipe
  zeroes) is named by its MD5, never quoted. Fonts, images and whole chunks never appear.
- **Fail closed.** Every write states what it expects first, so a recipe made for one release
  cannot land on another: the first mismatch stops the build and nothing is written. An unknown
  key in a recipe is refused, not ignored, because a newer writer may have meant something by it.
  Two recipes may not write the same byte; the second is refused and the first is named.
- **Transmit outside the amateur bands is gated** (below).
- **Receive needs no patch.** Every IC-7300 already receives 0.03–74.8 MHz, so there is no
  "widen receive" recipe.

### Identity and profiles

A firmware is identified by the triple *model*, *version* and the **MD5 of the whole stock
file**. The version is read from the body's own `IC-7300 Ver` string, not from the container's
version field, because that field stopped changing after 1.14. Recipes match on the MD5.

Each release the engine knows has a **profile**: the only places where a recipe may put new
bytes, with the evidence that they are free. A region is either **padding** (inside the stock
image, and every byte must be zero in the stock file; the engine re-checks this on every build)
or **free RAM** (beyond the end of the stock body and below `0x20800000`; writing there extends
the body with zeros). The 1.42 profile has four:

| Region | Space | Range (1.42) | Size | Why it is believed free |
|---|---|---|---|---|
| `registry-gap` | body | `0x20199758`–`0x201998cc` | 372 B | zeros after the settings registry's `0x4a` entries, cut at the first address any word in the image points at; categories `0x4a` and above are never used. The homebrew loader's menu row has lived here since September |
| `font2-slack` | flash | `0x246428`–`0x250000` | 39,896 B | zeros after font 2, up to chunk3; flashed and covered by the MD5 but never read, because fonts are opened by their size prefix. The logo patch's space |
| `fwmod-ram` | body | `0x205f0000`–`0x20600000` | 64 KiB | above the firmware's RAM: every mode stack is set downward from `0x205dcf60`, no literal in the image loads an address in `0x205dd000`–`0x2080afff`, and a RAM-marker sweep through boot and a full feature tour found no write there (a batch runner run `1123-181533-b67697`; the SD save-and-load step was not covered) |
| `homebrew-loader` | body | `0x20600000`–`0x20610000` | 64 KiB | the SDK loader's block ([homebrew-sdk.md](homebrew-sdk.md)) |

The specification also records what was rejected, and why: a run of zeros that nothing points at
is **not** proof of free space. 1.42's largest such run, `0x20360b84`–`0x20361040`, is part of
the C runtime's initialised-data image, which start-up copies to `0x20390000`, so bytes written
there become the starting values of live variables. Others are unused slots in fixed-width
string tables, or transparent pixels in icons. That is why new text goes to RAM above the
firmware's rather than into the image.

### The operations and the build

There are four operations: replace bytes that must match, replace a larger range whose MD5 must
match, write into a declared free region, and repoint a word that must hold its stock value. The
build applies the recipes in order, recompresses the body with the project's own LZSS encoder (`tools/icom_fw/lzss.py`), writes the
update MD5 over the flashed region, and writes a manifest (stock and output MD5s, every changed
range, the budget) and a human-readable diff. The engine detail is the specification's §5–§7
(operations, the build, LZSS) and §11 (golden vectors a port must reproduce); it is not repeated
here.

### The budget

Every build is measured against four limits and refused if it does not fit (FWMOD-SPEC §8,
commit `33eb65d`). The figures are for the largest combination tested: a band plan, the
restricted transmit recipe, menu labels and a logo, plus the ABI v6 homebrew loader.

| Limit | Rule | That build |
|---|---|---|
| Body slot | compressed body ≤ `0x1ffffc` (2,097,148) bytes | 1,772,235 used, 324,913 free |
| Flash slot | fixed by the container's `size1`; no recipe changes it | 1,758,224 bytes of headroom, unused by design |
| Body RAM | `0x20005000` + body length ≤ `0x20800000` | ends `0x20604fcc` |
| Each region | bytes written ≤ the region's size | registry-gap 352 of 372; font2-slack 10,384 of 39,896; fwmod-ram 12 of 65,536; homebrew-loader 22,908 of 65,536 |
| Loader | the loader image, code, data and bss, ≤ 64 KiB | **22,908 bytes (ABI v6)** (was 20,428 at ABI v5) |

Extending the body into free RAM costs compressed space: the zeros up to `0x205f0000` add about
300 KB to the compressed body. That is why a build that only renames menu items has a larger body
than stock.

### The recipes

| Recipe | What it does | Releases | Emulator-verified | Where described |
|---|---|---|---|---|
| `region-*` | replaces the diode-matrix scan with the diodes one market version has fitted, so the radio takes that version's band plan | 1.11–1.42 (the signature is found in all ten) | 1.42, all eight regions | [../../ic7300/hardware.md](../../ic7300/hardware.md), "The region diode matrix" |
| `gc-tx` | general-coverage transmit: **restricted, off by default** (below) | 1.11–1.42 | 1.42 | below |
| `logo-*` | the start-up logo from any image | 1.11–1.42 | 1.42 (SD-card update rehearsed); built and booted on the older releases | [../firmware/ui-and-graphics.md](../firmware/ui-and-graphics.md), "The start-up screen" |
| `labels` | renames menu items | 1.11–1.42 | 1.42; built and booted on the older releases | [../firmware/ui-and-graphics.md](../firmware/ui-and-graphics.md), "Renaming menu items" |
| `homebrew-loader` | the SDK loader, as generated data (FUNCTION tiles included) | 1.40–1.42 | 1.40–1.42 (17-test SDK suite per release on a faster host, under exact timing) | [homebrew-sdk.md](homebrew-sdk.md) |

The recipes above are the **IC-7300**'s. The `fwmod` tool also handles the **IC-705**, but only as
far as a stock repack so far: all 24 IC-705 releases (E1.10–E1.40 and J1.08–J1.40) are recognised
from table facts, and each one's `fwmod build --repack` is boot-proved — the repack boots to its
own stock screen with its MD5 pinned (icom-emu `machines/ic705/notes/fwmod.md`, FWMOD-SPEC §12,
commit `0cb1e06`; `--repack` is refused outside a private or scratch tree). No IC-705 customisation
recipe exists yet: region, `gc-tx`, labels, logo, loader, menu-tiles and fonts are each listed as
unavailable with a reason, and only E1.40 declares any free RAM — so the wizard shows the IC-705 as
"recognised, nothing to customise". The IC-9700 and IC-7610 are not yet in the `fwmod` tool (the
patch-and-repack flows for them are SQ6EMM's and the 7610 session's, in the table below).

**The region recipe** is an ordinary choice, but it still carries a warning that transmitting
outside your licence is illegal and the operator's responsibility, and a front end must show it
before building. The recipe makes the radio behave as that market version does whatever board it
runs on; the emulator test checks exactly that, by comparing a build on one board with stock
firmware on a board fitted as the chosen version.

**General-coverage transmit.** fwmod includes a recipe that does in firmware what removing D422
does on the board: it makes the transmitter accept frequencies outside the amateur bands. It is
marked **restricted** and **off by default**. The engine refuses it unless the caller states that
the operator passed a separate gate, a front end must never pre-select it, and its warning must
be shown before the build. This page documents that the recipe exists and how it is guarded, not
the bytes that make it work.

> **Licence warning.** Transmitting outside the frequencies your licence covers is illegal, and
> responsibility rests with the operator, not with the tool. An open transmitter also bypasses
> the band-edge protection the radio's own market version provides. Do not enable this unless
> you hold a licence or authority that covers where you will transmit.

The firmware still applies every protection it has after either recipe: TX inhibit, the time-out
timer, power limits, SWR and temperature protection.

## Tools per radio

| Radio | Decode | Patch and repack | Emulator check | Proven on a real radio |
|---|---|---|---|---|
| IC-7300 | icom-emu `tools/icom_fw` (`python3 -m icom_fw.cli unpack`): body, fonts, chunk3, DSP components, `manifest.json` | `tools/fwmod` (`fwmod build`, `recipe`, `inspect`, `verify`): recipes for band plan, logo, menu labels and the loader, checked and combined in one build; the older single-purpose `icom_fw.cli pack`, `make_logo_patch.py` and `sdk/loader/build.py` remain | `machines/ic7300/tools/build_flash.py`, `regress_boot.sh`, the stock updater from an emulated SD card | **no** |
| IC-9700 | SQ6EMM `icom_rza1_decode.py` (icom-emu carries a copy in `machines/ic705/tools/byof/`) | SQ6EMM `icom_patch.py` (JSON byte edits, MD5-checked at every stage) and `ic_rza1_repack.py` | `machines/ic9700/tools/build_flash.py` (reports `stock` or `icap`), `regress_boot.sh`; the stock updater installed v14 and went back to E1.50 byte-exact | **yes**, SQ6EMM's releases, by many users |
| IC-705 | the same decoder | the same patcher | `machines/ic705/tools/build_flash.py` (accepts SQ6EMM's patched `.dat`), `regress_boot.sh`, `app_demo.sh` | **yes**, SQ6EMM's releases |
| IC-705 (Open705) | SQ6EMM's decoder, reduced (in Open705's `decoder/`) | Open705 `hook/make_dat.py`: three bootstrap edits plus the hook, MD5-guarded, decoded back to check | Open705's own emulator | **yes**, by Open705's report (E 1.40) |
| IC-7610 | SQ6EMM's `ic7610-bring-your-own-firmware` decoder; icom-emu feature/7610-fw `build_flash.py` | `ic_rza1_repack.py`: identity re-pack only (valid MD5, decodes back to the same image) | boots to operate mode but draws no operate screen yet (see [../tools/emulators.md](../tools/emulators.md)) | **no**; no modified file has been offered to a radio or to an emulated updater |

`tools/verify_all.py` and `tools/verify_pack.py` check the IC-7300 unpacker and the
compressor-packer round trip against all ten IC-7300 releases. SQ6EMM's patcher checks six MD5s
in turn (input file, decoded stock main, patched main, decoded stock bootstrap, patched
bootstrap, whole output) and writes nothing if any of them fails. The reproduction for this
project produced his published output MD5 for the IC-9700 and the IC-705 (see [sq6emm.md](sq6emm.md)).

## The bootstrap rule

The single most important design rule for any patch: **leave the 64 KiB bootstrap
byte-identical to the release it is built on.** Icom's updaters compare each 64 KiB block with
flash and skip unchanged ones. This is traced on the IC-7300 and seen in the IC-7300 and IC-9700
emulators. A patch that keeps the bootstrap unchanged therefore never writes the one region
whose loss leaves the radio dark. The bootstrap has been identical across every release held
since IC-7300 v1.12 and across all releases held of the other three radios (see
[../firmware/boot-chain.md](../firmware/boot-chain.md), "Stability of the bootstrap"). SQ6EMM's
releases break this rule on purpose, because his A/B loader lives in the bootstrap: installing
one, and going back to stock afterwards, each rewrite it once. That is the whole of his
single-copy risk (see [sq6emm.md](sq6emm.md)). Open705's IC-705 SD-boot hook (va3bpf, MIT,
commit 4fc97be) breaks it the same way and for the same reason, with three small bootstrap edits
and its code in the bootstrap's erased space from `0x5000`; it changes nothing else in the
package and refuses any bootstrap that is not the stock 1.40/1.41 one by MD5 (Open705's claim;
not independently checked; see [sq6emm.md](sq6emm.md#the-same-hook-point-used-differently-open705-ic-705)).

A second, IC-7300-only reason exists, and the emulator has now shown it (IC-7300 session test
results, 23 Nov 2026, H2). When the bootstrap changes, the IC-7300's updater erases and writes
sector 0 first, then commits the slot marker as soon as the new slot is written: before its
in-write MD5 compare and before the DSP/FPGA stage. When the bootstrap does not change, the
marker is written last, after both. A re-sealed 1.42 differing from stock in one bootstrap
padding byte, with a header version digit also changed so that the DSP/FPGA stage ran, had its
marker committed while "Updating DSP/FPGA firmware" was still on the screen; a power cycle there
booted the new main image with the old DSP and FPGA images. A patch that changes the bootstrap,
or a custom loader in the style of SQ6EMM's, therefore carries two risks on the IC-7300 that a
bootstrap-preserving patch does not: the dark-radio window while sector 0 is written, and a
mismatched DSP/FPGA if the update stops after the marker. The second is recoverable by running
the update again, because the update menu still works in that state, but it should be planned
for. A patch should also leave the header's version fields as the release has them, unless it
means to reflash the DSP side: they decide which components the update sends (H1; see
[../firmware/container-format.md](../firmware/container-format.md), "Checked by the updater").
See [risks.md](risks.md) and [../firmware/update-mechanism.md](../firmware/update-mechanism.md),
"The order problem".

A file whose MD5 is wrong never gets this far. The IC-7300 checks every MD5 before the first
flash write ("Checking the file.") and shows "Illegal Data." with nothing written (H1), as the
IC-705 and IC-7610 do. Step 7's re-seal is what the updater checks; step 8's emulator run is what
shows a re-sealed file is accepted.

## Disagreements and open points

- **Does an ordinary IC-7300 update rewrite the bootstrap?** icom-emu
  `docs/PATCH-LOGO-IC7300.md` ("Risks, plainly") says Icom's updates between versions "do
  rewrite it, because it differs between releases", and `docs/RECOVERY-IC7300.md`'s flash table
  says it is "rewritten by every update". The IC-7300 cross-version report found one bootstrap
  for v1.12 to v1.42 and a different one only for v1.11, and the traced writer skips unchanged
  blocks. Updates between v1.12 and later therefore do not rewrite it. This page follows the
  cross-version report. The two icom-emu documents should be corrected.
- **"Untested on hardware".** No IC-7300 patched image, and no IC-7300 JTAG dump, has yet been
  made on a real radio. Everything in the worked example is emulator evidence.
- **IC-7610.** Whether a real IC-7610 accepts a re-sealed image is unknown (SQ6EMM's README says
  so). Its updater checks the MD5 *before* writing
  ([../firmware/update-mechanism.md](../firmware/update-mechanism.md)).
- **The IC-7300's MD5 check (corrected, 23 Nov 2026).** Earlier versions of this page said the
  IC-7610 checks the MD5 before writing "unlike the IC-7300's", and that the IC-7300 writes the
  marker before it compares the MD5 whenever the bootstrap changes. The IC-7300 also checks
  every MD5 before writing (IC-7300 session test results, 23 Nov 2026, H1); the early marker
  applies to valid files with a changed bootstrap, and comes before the *in-write* compare only
  (H2).
- **What a patch may not touch.** The IC-7300's DSP and FPGA components lie outside the MD5
  region that the main-CPU write covers, and their compression is only partly understood. No tool
  here edits them, on any radio. fwmod makes the same rule explicit: only the body and flash
  offsets `0x210000` up to `size1` (fonts, chunk3 and their slack) can be written; the base loader
  and the DSP/FPGA components never.
- **The loader's size.** FWMOD-SPEC §8 gives the ABI v6 loader image as 22,908 bytes (20,428 at ABI v5, before the FUNCTION page-two tiles merged), counting
  code, data and bss. icom-emu `sdk/loader/README.md` says "4.5 KB today" and
  `sdk/docs/ADDING-TO-MENUS.md` "4.6 KB", both apparently code only and written before the
  transmit path was added. This page follows the specification, which is measured on every build.
- **The registry gap's use.** FWMOD-SPEC §8 has the loader build using 352 of the gap's 372 bytes;
  `ADDING-TO-MENUS.md` says 350. Two bytes, probably alignment of a later record; not checked.
- **Which releases the logo and labels recipes reach (corrected, 24 Nov 2026).** This page's
  recipe table previously gave the `logo-*` recipe as available on 1.42 only and `labels` on
  1.40–1.42 (with "1.30 and earlier lay MENU out differently"). An independent static analysis, 24 Nov 2026 located both the label and the logo tables in every release from 1.11 to
  1.42, and built and booted both recipes on the older releases in the emulator (icom-emu
  `docs/FWMOD-SPEC.md` §10.3–10.4). The availability is now 1.11–1.42 for both; the older reading
  is superseded. The older layouts' tables are found by `radios/ic7300/discover_ui.py` rather than
  the 1.42 anchors, and their record counts differ (see
  [../firmware/ui-and-graphics.md](../firmware/ui-and-graphics.md), "Renaming menu items", and
  [../firmware/version-history.md](../firmware/version-history.md)).
- **Not on a radio.** fwmod's builds have been booted and, for the logo, installed through the
  stock updater, in the emulator only. The specification ends with the same warning.

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| Logo is three alpha masks in chunk3; addresses, sizes, positions | icom-emu `docs/PATCH-LOGO-IC7300.md` ("Where the logo lives") | confirmed (static + emulator frame match) |
| Six bytes changed, mask in font2 slack, slack unread | `docs/PATCH-LOGO-IC7300.md` ("What the patch changes") | confirmed (static + emulator) |
| `pack()` `slot_edits`, range-limited; slot-fit check | icom-emu `tools/icom_fw/container.py:276-338` (commit 1faf1d2) | confirmed (code) |
| Own LZSS encoder, valid but not byte-identical | icom-emu `tools/README.md` | confirmed |
| Rehearsal results, 22 Nov 2026 | `docs/PATCH-LOGO-IC7300.md` ("Rehearsed on the emulator"); commit 5c79559 | confirmed (emulator) |
| Stock updater installs a repacked body (`9.99`) in the emulator | icom-emu `machines/ic7300/README.md` (Status, SD updater); commit ee51c16 (25 Sep 2026) | confirmed (emulator) |
| Not yet done on a real IC-7300 | icom-emu `README.md` (Scope warning); `sdk/README.md` | confirmed |
| Update procedure and menu path | IC-7300 Full Manual (English) §15, pp. 15-2–15-5 | confirmed |
| IC-7300 pre-write MD5 check; header fields choose the components to reflash | IC-7300 session test results, 23 Nov 2026, H1 | confirmed (emulator) |
| IC-7300 changed bootstrap: sector 0 first, marker before the in-write MD5 compare and the DSP/FPGA stage | IC-7300 session test results, 23 Nov 2026, H2; icom-emu `notes/firmware-update.md` (commit `cb58640`) | confirmed (emulator) |
| Bootstrap identical v1.12–v1.42 | icom-emu `machines/ic7300/notes/firmware-versions-diff.md` §2 | confirmed (hashes) |
| SQ6EMM patcher's six MD5 checks; v14 output reproduced | internal reverse-engineering notes | confirmed (reproduced) |
| IC-9700 v14 to E1.50 round trip byte-exact in the emulator | IC-9700 session handover, 22 Nov 2026, §2 | confirmed (emulator) |
| IC-7610 identity re-pack only | SQ6EMM `ic7610-bring-your-own-firmware` README (Re-packing; Scope and limits) | confirmed (SQ6EMM) |
| fwmod's ground rules, identity, profile regions and their evidence | icom-emu `docs/FWMOD-SPEC.md` §1, §3 (commit `d70bbe6`); `tools/fwmod/` (`406bddc`–`0fbb58f`) | confirmed (code); regions confirmed (static + emulator marker sweep, 1.42) |
| Rejected free space (initialised-data image at `0x20360b84`) | FWMOD-SPEC §3, "What was rejected" | confirmed (static) |
| Operations, build, LZSS, MD5, golden vectors | FWMOD-SPEC §5–§7, §11 (cited, not reproduced) | confirmed (code) |
| Budget figures; ABI v6 loader 22,908 bytes (20,428 at v5) | FWMOD-SPEC §8 (commit `33eb65d`; v6/FUNCTION tiles merged `efde0ff`) | confirmed (measured build) |
| Recipes and the releases each supports; emulator verification | FWMOD-SPEC §10, §12 | confirmed (static for the release range; emulator for 1.42) |
| General-coverage TX recipe restricted, off by default, gated | FWMOD-SPEC §1, §10.2 | confirmed (code) |
| Open705's bootstrap-only patch for the IC-705 and its MD5 guard | Open705 (MIT), va3bpf, `hook/make_dat.py`, `hook/README.md`, commit 4fc97be | Open705's claim; not independently checked |

Credits: `tools/icom_fw`, the container format and the updater trace are jeskko's (icom-emu,
MIT). The logo patch and its rehearsal, and fwmod with its specification, are the 7300 Emulator
session's, for GM4BRI. The
generation-2 decoder, patcher and re-packer are SQ6EMM's (MIT), described here and not copied. The tests of the IC-7300's file checks and write order are the 7300 Emulator
session's, made to check claims from VK3TR's HB-7300.
