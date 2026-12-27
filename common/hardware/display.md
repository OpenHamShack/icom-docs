# Display: VDC5, panels, touch and OpenVG

Three of the radios drive their colour LCD straight from the main CPU. The RZ/A1H's VDC5
display controller sends 16-bit parallel RGB to a 4.3-inch, 480×272 panel, and the firmware
draws the UI with the chip's OpenVG graphics processor into a frame buffer in on-chip RAM. The
IC-7610 is built differently. No display rendering was found in its main CPU's image: a static
search of domain 1 found no VDC5 or OpenVG access at all (confirmed, static). The screen is drawn
by a **second** RZ/A1H, the display CPU (IC6001, a separate chip in the service manual's parts
list), which runs its own firmware and does the whole job the IC-7300's main CPU does, OpenVG,
FreeType and VDC5 included, into an 800×480 frame buffer in its own on-chip RAM, sent to the
7-inch panel over LVDS and to the DVI port. (That this is a second *physical* CPU is confirmed by
the parts list; from firmware alone it is an inference from two separately bootable images sharing
one address space.) The main CPU tells it what to show through a dual-port RAM. Touch is a resistive panel on every radio,
read by the same small controller, the UC6528. What differs is who reads it. On the IC-7300,
IC-9700 and IC-7610 the front-panel MCU reads it and sends calibrated pixel positions to the
main CPU. On the IC-705 the main CPU bit-bangs the controller itself. These choices decide
where a screenshot can be taken and how homebrew code can draw. They also decide what an
emulator must model before the radio will finish booting: the IC-7300 and IC-9700 firmware
waits on VDC5 frame interrupts and on OpenVG completion interrupts.

See also: [peripheral-map.md](peripheral-map.md), [rza1h.md](rza1h.md),
[../firmware/memory-map.md](../firmware/memory-map.md).

## The four radios side by side

| | IC-7300 | IC-9700 | IC-705 | IC-7610 |
|---|---|---|---|---|
| Panel | 4.3", 480×272; DS1 RFE430H-AZH-DNS-000 (on the FRONT unit) | 4.3", 480×272 (inferred); DS1 RFE430H-AZH-DNS-001 | 4.3", 480×272; DS1 M9-2367TXW-1 | 7", 800×480; DS1 LVCG9ZA04YS |
| Driven by | main CPU VDC5 ch0 | main CPU VDC5 | main CPU VDC5 | **display CPU** IC6001's VDC5 |
| Link to the panel | parallel RGB (LCD_R3–R7, G2–G7, B3–B7, CLK, HS, VS, DE), CPU pins direct to the display unit's 40-way J601 and through 22 Ω series resistors to the panel (P3_0–P3_3 timing, P3_8–P4_7 data), LCD_ON P6_7 | parallel RGB (LCD_R3–R7, G2–G7, B3–B7, CLK, HS, VS, DE) from the CPU sheet to the display unit | parallel RGB (LCD_R/G/B, CLK, HS, VS, DE) | LVDS: IC6301 DS90CF363B (main unit) to IC453 DS90CF364A (display unit) |
| Pixel format | RGB565 | RGB565: the two GR2 surfaces are RGB565 (**confirmed (static)**, traced execution of E1.50, 12 Dec 2026) | RGB565 (inferred) | RGB565 |
| External monitor | none | none | none | DVI-D through IC6201 TFP410 (J6201), fed by VDC5 channel 1 (`ELCD_*`, RGB565); 800×480 (default) or 800×600; no DDC or hot-plug wired; the hardware ceiling is about 1280×800 at 60 Hz, set by the VDC5's 87 MHz pixel clock ([../../ic7610/hardware-reference.md](../../ic7610/hardware-reference.md#the-external-display-ext-display-and-its-limits)) |
| Frame buffer | on-chip RAM `0x20974fe0` (uncached), GR2 plane, single-buffered (emulator) | on-chip RAM, **double-buffered**: two 480×272 RGB565 surfaces at `0x2086f000` and `0x208aec00` (`0x3fc00` bytes each), shown alternately on GR2 by rewriting GR2_FLM2; no overlay plane carries the UI (**confirmed (static)**, traced execution of E1.50, 12 Dec 2026) | not traced | display CPU's on-chip RAM: `0x205b8000` (GR2), with `0x20673800` and `0x2072f000`, three buffers, stride 1,600 |
| Drawing | OpenVG GPU (R-GPVG), 40–100 ms per frame | Renesas R-GPVG 2.6.2 (OpenVG 1.1) and EGL on the VDC5; text by FreeType 2 under Renesas's TxtRender, as OpenVG paths or images; images by libpng 1.6.12 (static); register-level use traced (below) | VDC5 confirmed; OpenVG not traced | the display CPU: EGL/OpenVG and FreeType in its own image (container domain 2); the main image has no VDC5 or OpenVG reference |
| Fed by | — | — | — | the main CPU, through a dual-port RAM at CS2 `0x08000000` |
| Touch controller | IC152 UC6528 (display unit) | IC152 UC6528 (display unit) | IC181 UC6528 (display unit) | IC251 UC6528 (display unit) |
| Touch read by | front MCU IC501 (RL78) over the TW* lines (TWCS, TWDCLC, TWDTX, TWDRX, TWBUSY, TWPIRQ); reported on SCIF3 | front-unit MCU IC501 (RL78), TW* nets; reported on SCIF4 | **main CPU**, bit-banged on P3_4–P3_6, P3_10–P3_12 | the display unit's MCU IC101 (R5F52103, Renesas RX), inferred |
| Backlight driver | IC101 TPS61161ADRVR (display unit) | TPS61161 (display-unit sheet) | TPS61160 (display-unit sheet) | not recorded |

## VDC5 on the IC-7300 (the mapped case)

The VDC5 channel 0 registers are at `0xfcff7400`. It has four graphics planes stacked in a
fixed order, GR0 at the bottom up to GR3 at the top. Each plane shows the background colour,
lets the layers below through, shows itself, or alpha-blends itself over the layers below.
After boot:

| Plane | Register block | State |
|---|---|---|
| GR0 | `+0x200` | off |
| GR1 | `+0x900` | off |
| GR2 | `+0x300` | **the UI**: on, blended, RGB565, 480 wide, stride 960, 272 lines, active area from line 12 and pixel 35; frame buffer `0x20974fe0`, single-buffered (sampled 40 times over 2 s, never changed) |
| GR3 | `+0x380` | configured but transparent |

The firmware writes plane registers with the "update at next vsync" mechanism. New values take
effect at the next frame, and the update bits read 1 until then.

GR3 is the free plane. jeskko's homebrew SDK claims it for apps: it copies GR2's geometry,
points GR3 at its own frame buffer, makes it opaque and flips by rewriting the base address.
On exit it restores GR3 exactly. That way an app draws over the radio's UI without touching
the radio's frame buffer.

Two interrupts are on the boot path, and an emulator must provide both:

- **VDC5 VLINE.** After drawing a frame, the UI task waits for "the panel picked up the new
  buffer". That wait is released only by the VDC5 line interrupt (GIC 78, GR3 VLINE). Without
  it the boot splash never advances. (On the IC-9700, traced on 12 Dec 2026, the flip itself is
  not tied to vsync; what waits for the line interrupt is the reuse of the old buffer. See
  "VDC5 and OpenVG on the IC-9700" below.)
- **OpenVG completion.** The graphics start-up waits on an event flag set only by the OpenVG
  processor's interrupt handler (GIC 130–133).

## OpenVG

The RZ/A1H carries Renesas's OpenVG graphics processor (the IC-7300 README identifies the
driver as R-GPVG 2.6.2) in the `0xe8100000` I/O window, registers at `+0x4000`, tessellator at
`+0x2000`, interrupts GIC 130–133. On the IC-7300 the UI task (`ui_graphics_lifecycle_task`)
starts EGL and OpenVG, builds command lists (fills, blits, affine image draws, path covers)
and lets the GPU render them into GR2's buffer. The GPU's working memory is in the uncached
region from `0x2080d000`. The emulator now rasterises those command lists itself, which is why
it can show the real UI.

The IC-9700 uses the same stack as the IC-7300: its image links Renesas's R-GPVG 2.6.2 (OpenVG
1.1) with EGL, and Renesas's TxtRender draws each glyph from FreeType 2 either as an OpenVG path
or as an OpenVG image (`TxtRender_VG_Glyph`, `TxtRender_VG_GlyphImg`; icom-emu
`machines/ic9700/notes/firmware/03-ui-screens-strings.md`, **confirmed (static)**). Whether the
IC-705 uses OpenVG has **not been traced**; its emulator boots to a drawn UI, but that does not
show which path drew it. On the IC-7610 OpenVG is used, by the
display CPU: its image carries an EGL/OpenVG stack, and the main image has no reference to the
OpenVG base.

## VDC5 and OpenVG on the IC-9700 (traced, 12 Dec 2026)

The IC-9700's use of the display hardware is now known at register level, not only from the
library strings above. Unless marked otherwise, everything in this section is **confirmed
(static)**, observed by traced execution of stock E1.50 (12 Dec 2026). The panel, sub CPU and FPGA
around the CPU were models in that run, so the order of events is real, but timings and the
values read back from them are the models'.

**Two surfaces, flipped on GR2.** The UI is drawn into two full-screen RGB565 480×272 surfaces in
on-chip RAM, at `0x2086f000` and `0x208aec00` (`0x3fc00` bytes each), and the firmware shows them
alternately by writing GR2_FLM2 (`0xfcff770c`). So the IC-9700 is **double-buffered**; the
IC-7300's single buffer (above) is an IC-7300 fact from its emulator and does not carry over.
The graphics engine addresses each surface from its last row upwards: base `0x208ae840` and
`0x208ee440`, stride −960 (the values are traced; that this means a bottom-left origin is
**inferred**). No hardware overlay plane is used for the UI. Stock writes GR3 only at
initialisation: GR3_UPDATE (`0xfcff7780`) and **GR3_AB1 (`0xfcff77a0`) from 0 to 1**, that is
DISP_SEL = lower layer, the pass-through setting, and it never gives GR3 a frame base. That
differs from a radio reading of `AB1 = 0` taken after OpenHamShack's code had run; both are
recorded, with their conditions, on [../../ic9700/signal-chain.md](../../ic9700/signal-chain.md).
The VDC5 channel 0 GR3 register block starts at `0xfcff7780`; `0xfcff9xxx` is channel 1, which
stock never touches.

**The engine.** It is Renesas's R-GPVG (OpenVG 1.1), as the library strings say. Renesas's
hardware manual gives it one paragraph (chapter 44) and no registers, and no public RZ/A1H
document gives its registers or command formats. The manual does give the surroundings
(**confirmed (manual)**):

- the I/O window at `0xe8100000`, on bus slave SLV5; an access to it while the engine is in module
  standby returns a slave error;
- its clock gate, MSTP100 (STBCR10 bit 0), and its standby handshake, STBRQ20/STBAK20 (STBREQ2 and
  STBACK2 bit 0); the neighbouring bits serve the other image engines (21 the display image
  renderer, 22/23 image renderer channels 1 and 0, 24/25 VDC5 channels 1 and 0, 26 the Ethernet
  controller, 27 the media local bus); the STBCR registers reset to `0xFF`, all clocks off;
- interrupts GIC 130–133, the engine's INT0–INT3, with no meaning published for each line; and the
  VDC5 line interrupts GIC 78 (GR3_VLINE0), 94 (OIR_VLINE0), 102 (GR3_VLINE1) and 118 (OIR_VLINE1).

**Bring-up.** About 1.8 s after reset stock clears STBCR10, which starts the engine's clock;
STBRQ20 stays 0 throughout. (STBRQ26, the Ethernet controller's, is set at about 1.73 s.) Before
the first frame it writes engine `+0x4004` = 0, two FIFO thresholds (`0xe8120064` = `0x1ff`,
`0xe8120068` = `0xfb`; the names are **inferred**), INTCLR = 0, sets GIC 130–133 to priority
`0x30` and enables them one at a time, writes INTEN = `0x74f` and `+0x4024` = `0x80000000`, and
then performs a program upload into the engine. Its contents are third-party microcode and are not
recorded here. The tessellator is started by writing a RAM list address to its `+0x070`,
`+0x4020` = `0x20000000`, then tessellator `+0x000` = 7. Path covers also write `+0x400c` = 2
directly. No store ever lands in `0xe8100000`–`0xe8101fff`.

**Commands and completion.** The driver streams 32-bit words into the engine's command FIFO
without waiting after each command, and waits for completion only before a flip. Completion is
interrupt-driven. Every INT0 (GIC 130) runs one handler, in SVC mode, which reads INTSTS
(`+0x4018`) and writes the same value to INTCLR (`+0x401c`); no task polls INTSTS. INT1–INT3 are
enabled but never fire. INTEN (`+0x4014`) is written once, `0x74f`. The command words follow a
small grammar (**inferred**; it is a reading of the words, though every word captured parses
under it with nothing left over):

- an `A0nn` header writes the next nn + 1 words to engine registers from the offset in its low
  half;
- `0xD8000000` and two operands draw (an image, or a path cover), the operands being an inclusive
  bounding box as `x << 16 | y`;
- `0xDA000000` runs a 2D fill or blit;
- `0x00000000` ends the batch.

The format codes seen in the surface slots are `0x03` for RGB565, `0x0b` for A8 and `0x41` for
32-bit ARGB. The tessellator reads its own lists from RAM, made of register writes, path segments
carrying OpenVG's segment codes, and an end word.

**A frame, and the flip.** An idle screen is 14 commands in 34 words: one full-screen fill and one
480×149 blit of a pre-composed layer (from `0x2098ff80`), about 4 flips a second. Spinning the
MAIN dial raises that to a median of 38 commands (84 at most) and about 22 flips a second, as the
changed frequency digits are redrawn into the layer with path covers and glyph images. Every frame
then flips the same way:

1. the batch ends with `0x00000000`; INT0 fires and its handler clears the status;
2. 24–900 µs after the clear, GR2_FLM2 is written with the other surface's address;
3. GR2_FLM6 (`0xfcff771c`) is read and written twice with `0x01df1800`;
4. GR2_UPDATE (`0xfcff7700`) is written `0x11`;
5. at the next GR3_VLINE0 (GIC 78, priority `0x20`, line set in SYSCNT_INT4 = `0x1000`) the
   handler reads SYSCNT_INT4 and SYSCNT_INT1, writes INT1 = 0 and then `0x1000`, and reads
   GR2_UPDATE, which reads 0 once the new address has been latched;
6. the next frame's first command word follows at least about 437 µs after that line interrupt.

So **the flip is not aligned to vsync**: the GR2_FLM2 store lands anywhere in the 16.7 ms frame.
What waits for the line interrupt is the reuse of the buffer just retired. Only GR3_VLINE0 is
used; GIC 94, 102 and 118 are never enabled.

**Working memory.** Ten off-screen layers at `0x2090fb00`–`0x209accc0`; glyph scratch at
`0x20824xxx`–`0x2082cbc0`; two coverage buffers at `0x20832000` and `0x20850800`, used alternately
by successive tessellator runs; tessellator lists at `0x20829b60` (first run) and `0x2082cc00`
(every later run); and the icon images, 32-bit ARGB, in CS3 SDRAM at `0x0c04xxxx` and
`0x0c2xxxxx`.

**What OpenHamShack's loader leaves behind.** After stock has run and OpenHamShack's loader has
taken over (traced the same way, with the standby acknowledge modelled), the engine is clock-gated
(STBCR10 = `0x01`), standby is requested and acknowledged (STBREQ2 = STBACK2 = `0x01`), the engine
is idle and INTSTS reads 0, but **INTEN still holds `0x74f` inside the engine**; GIC 130–133 are
disabled and not pending, at priority `0x30`. Any later owner that wants the engine should write
INTCLR and INTEN first, and only then ungate MSTP100, clear STBRQ20 and enable GIC 130; otherwise a
latched status interrupts at once (**inferred** from that state).

## Touch

The UC6528 is a 4-wire resistive touch controller (XR/YD/XL/YU analog inputs and a serial
interface). The IC-705 emulator reads it with the TSC2046 protocol, and the firmware accepts
the replies, so it is TSC2046-compatible in practice. No public datasheet for the UC6528 has
been found.

- **IC-7300 and IC-9700.** The RL78 front MCU reads the controller over its TW* lines (TWCS,
  TWDCLC, TWDTX, TWDRX, TWBUSY, TWPIRQ on the IC-9700 display-unit sheet). It sends the
  position in its register report, as big-endian pixels: X at offsets `0x14`–`0x15` and Y at
  `0x16`–`0x17`, with 9999 meaning "not touching". On the IC-7300 a tag byte at `0x13`
  selects calibrated (0) or raw 12-bit (1) coordinates. **Calibration is done in the RL78**
  (inferred: jeskko's report gives it as a strong inference, not a reading). The main CPU's
  calibration screen collects four raw points and sends them to the RL78, which applies them.
- **IC-705.** The main CPU drives the controller directly by bit-banging: P3_4 DCLK, P3_5 DIN,
  P3_6 DOUT, P3_10 CS, P3_11 BUSY, P3_12 PENIRQ. The touch position lives at `0x20380460`.
  P3_12 must idle high, or the firmware sees a permanent touch.
- **IC-7610.** The display unit carries the UC6528 and a Renesas RX MCU (IC101 R5F52103BDFM).
  The MCU reads the touch controller, and its serial lines (FLTXD/FLRXD) run to the main CPU
  sheet as LTXD/LRXD, the IC-7300's front-panel nets. The touch path therefore most likely runs
  through IC101 to the main CPU's SCI at `0xe800b800`, as on the IC-9700 (inferred; see
  [../links/front-panel.md](../links/front-panel.md)). Earlier versions of this page added that the operate-screen
  data (frequency, mode, which screen to show) reaches the main CPU as CI-V command frames over
  SCIF3 from another processor, first taken to be the display CPU. Both are withdrawn: the
  display CPU talks over CS2, and SCIF3 is the [REMOTE] jack's CI-V port (corrected 8 Dec 2026,
  [../../ic7610/civ.md](../../ic7610/civ.md)).

## The IC-7610's screen: the display CPU draws it

The IC-7610 splits the IC-7300's single-CPU arrangement across two RZ/A1Hs. The main CPU (IC4001)
keeps the radio's state and decides what the screen should show; the display CPU (IC6001,
Icom's "Sub CPU") draws it. Its firmware is container domain 2 (`SX3864 V3.91`), a 1.9 MB ARM image
that carries VDC5 drivers, an EGL/OpenVG stack, FreeType, libpng and an 800 × 480 screen, and it
has been booted and made to draw in icom-emu ([../../ic7610/emulator.md](../../ic7610/emulator.md)).

| | IC-7610 display CPU (emulator, 1.44/1.45 image) |
|---|---|
| Scan-out | VDC5 channel 0 (`0xfcff7400`), graphics plane 2, RGB565, 800 × 480, stride 1,600 |
| Frame buffers | `0x205b8000` (active), `0x20673800`, `0x2072f000`, in on-chip RAM; layer table `0x20192280` |
| Text | two fonts inside the image (the large VFO digits and the scope labels); FreeType for every other label, from SFNT faces the update container carries (a fallback pair at `0x18320004`/`0x18370004`) and the display CPU may also read from flash IC6211 (the "match" pair) |
| Images | mode, filter and meter icons from the resource package — a fallback copy is in the update container, appended in the domain-2 slot |
| Scope and waterfall | drawn here: 689 magnitude bytes a frame, coloured through ten RGB565 palettes at `0x20195b80`; the waterfall planes are in CS3 |
| Working memory | CS3 SDRAM from `0x0c000000` |

**What feeds it.** The two CPUs share a dual-port RAM at `0x08000000` on chip select CS2, most
likely inside the COMM FPGA IC5001 that both buses run to (inferred). The main CPU writes and
the display CPU reads, with a write-then-poll-until-cleared handshake; the display CPU services
the event blocks in a busy-poll loop (the GIC 41 "doorbell" once given here is its latch-bus DMA's
end, corrected 25 Dec 2026). Publishing a paint is not enough to change the screen: the display
CPU draws a published paint only on a frame the main CPU requests after it, and a paint with no
such request is never drawn (**confirmed (emulator)**; corrected 25 Dec 2026: earlier versions
said the paint request alone was enough). It need not be the first request after the paint: the
display CPU can take a request without drawing a pending paint and draw it on a later one
(**confirmed (emulator)**, 25 Dec 2026). The main fields, from the IC-7610 firmware page's full map:

| Offset | Field |
|---|---|
| `+0x48`, `+0x4a`/`+0x4b`, `+0x54` | boot handshake; start command; display CPU's readiness |
| `+0x8c`, `+0x9c` | event blocks the display CPU waits for before starting its UI |
| `+0xa20` | paint request (display clears it when done); drawn only on a frame requested after it (`+0x4c`/`+0x4d`, `+0x2002` bit 14) |
| `+0xa24`, `+0xa25` | screen (2 = operate) and secondary pane (3 = scope) |
| `+0xbe8`, `+0xcac` | VFO-A and VFO-B frequency, as characters: Hz/10 right-aligned in seven, then a space (behind separator flags at `+0xbe6`/`+0xcaa`) |
| `+0xbda`, `+0xbf0`, `+0xbf4`, `+0xc07` (VFO-B each `+0xc4`) | TX badge, record state (b0 not focused, b1 SUB), mode, filter number |
| `+0xb8`, `+0xb9`, `+0xba` | scope frame: ready, valid, 689 magnitudes |
| `+0x36b`, `+0x373`; `+0x37b` | two per-receiver scope records (one each at `+0x36b` and `+0x373`); shared scope flags at `+0x37b` |
| `+0x384`, `+0x388` | audio FFT export: ready flag, then a 342-byte spectrum block (the audio-scope display, separate from the RF scope above) |
| `+0x187d`, `+0x1882` | waterfall palette; "Scope Out of Range" |
| `+0x1bc0` | 1,024-byte update/bulk staging area (the display-image page buffer; see below) |

All of these are confirmed in the emulator, most of them by watching the main CPU's own firmware
write them; the full table, with each field's evidence, is on
[../../ic7610/firmware.md](../../ic7610/firmware.md). This settles Icom's "FFT → DRAW → SUB CPU →
LCD": the sub CPU does draw the scope, as it draws everything else.

**Two further uses of the CS2 window** have been read statically (an independent static analysis, 24 Nov 2026, **confirmed (static)**). First, the *audio* FFT reaches the screen through
it, separately from the RF scope of the `+0xb8` block: the main CPU copies a 512-byte block from
`0x2028b500` to `0x20202438`, then writes a 342-byte spectrum into CS2 `+0x388` behind a ready flag
at `+0x384` (`0x2000a2f8` and `0x2000a128`) — this is the audio-scope display, downstream of the
serial-audio FFT, not the RF spectrum. Second, the display-CPU update hand-over uses a
**1,024-byte staging area at CS2 `+0x1bc0`**, filled by the software writer `0x2003b6c8` and by DMA
(writers `0x2008dd28`/`0x2008dd4c`); it sits in the shared dual-port RAM rather than the FPGA
configuration-register side of CS2, and is the page buffer the updater pushes the re-coded display
image through (see [update-mechanism.md](../firmware/update-mechanism.md)).

**A fallback set of fonts, icons and logo is in the update file (corrected 24 Nov 2026).** An
earlier version of this page said the display CPU's label typeface and icons are in no domain of
any update and live only on flash IC6211, so the IC-7610 differed from the IC-7300 (which ships
its fonts in every update). That was wrong: an independent static analysis, 24 Nov 2026
verification, folded as the 7610 session's Advance 66 (icom-emu `feature/7610-fw` `8c1689d`),
re-ran the display CPU's own resource loader and recovered a **fallback** graphics package (OEM
logo, menu tiles, two SFNT faces) appended in the domain-2 slot of the update (prefix word
`0x18010000`, resource stream `0x180f4648`, 4,770,804 bytes, sha-256 `4dfac9d1…`, loaded to CS3 at
`0x0c000000`). The old negative was an extraction artifact — the decoder had read only the
display image and missed the package in the same slot. The display CPU checks an identity at
`0x187f0000` and selects between this fallback set and an identity-matched "match" set
(`0x18400000`, faces `0x18710000`/`0x18760000`). The stock updater writes the same official
body to either IC6211 bank. [Display flash and resource trace](../../ic7610/firmware.md#display-resource-banks) In the emulator a substitute
typeface made every label appear, which showed the mechanism. See
[../../ic7610/hardware.md](../../ic7610/hardware.md).

## Disagreements and open points

- **IC-7610: "the main CPU draws the UI into CS3" (superseded 24 Nov 2026, Advance 54).**
  Earlier versions of this page described two layers: the main CPU rendering the UI into a back
  buffer at `0x202ccc80` and copying it by DMA channel 6 to a frame buffer on CS3 at
  `0x0c000000`, and the sub CPU only scanning that SDRAM out (and perhaps compositing the
  scope). The DMA path exists, but it is the main CPU's 30-second audio recorder; the main image
  holds no 800 × 480 frame and no VDC5 or OpenVG access. The display CPU draws the whole screen
  from its own image (domain 2), and the emulator has it drawing, including the scope. Three
  independent analyses agree (icom-emu, Advance 54), and a further independent static analysis, 24 Nov 2026, reconfirms the chain from the main image alone: the ring writer
  `0x200932ec` fills `0x202ccc80`, DMA channel 6 (`0x20093ab4`) copies 48-byte records to
  `0x0c000000`, the duration-to-records factor is 1,333 (~30.5 s), and playback is `0x20093da8`.
- **IC-7610: "no rendered frame yet" (superseded).** The display CPU's firmware has drawn the
  operate screen, labels and a live waterfall in the emulator (Advances 56–59), and has done so
  driven by the main CPU's firmware (Advance 60).
- **IC-7610 VDC5 in the main image (resolved).** An earlier lead (Advance 45 addendum 2) named a
  VDC5 present path in the main image as a suspect, while literal counts found no VDC5 base. A
  full static search for Advance 54 found no access to VDC5 or to its address range in the main
  image; VDC5 is driven by the display CPU. An independent static analysis, 24 Nov 2026
  adds a corroborating footnote: the main image's VDC pointer tables at `0x2011d840`–`0x2011e624`
  (802 words, 796 distinct addresses) are table *entries*, not live register accesses, so even
  those are not a VDC5 set-up path in the main image (**confirmed (static)**).
- **IC-7610 scan-out.** The firmware-only IC-7610 hardware note once concluded that the frame
  buffer is scanned out by "the FPGA, likely … not a separate display CPU". The service manual
  shows the display CPU's LCD nets going to the LVDS and DVI transmitters, and the display CPU's
  image drives VDC5. The display CPU it is.
- **IC-7610 touch path.** Earlier versions of this page sent the touch path through IC101 to
  the display CPU. The service manual's nets run IC101's serial link to the main CPU instead, so
  the reading above is preferred; neither has been traced in the firmware.
- **IC-7610 "Front CPU" (settled 24 Nov 2026).** The display CPU is the Sub CPU, IC6001; the
  Front CPU is IC101, as Icom's service manual labels them (PDF pages 7, 77, 78). Agreed with the
  7610 session, Advance 63 (`275d714`); only its verbal update of 24 Nov used "Front CPU". See
  [../../ic7610/firmware.md](../../ic7610/firmware.md).
- **IC-7610: the dual-port RAM's location.** That it is inside IC5001 is inferred from the
  wiring; IC5001's logic is not available.
- **IC-7610: menus and meters** have not been drawn in the emulator yet, and the redraw stops
  after the first frame for want of the inter-CPU doorbell interrupt
  ([../../ic7610/open-questions.md](../../ic7610/open-questions.md)).
- **IC-7300 panel part** (resolved): RFE430H-AZH-DNS-000, on the FRONT unit (service manual,
  PDF page 36). The IC-9700's is RFE430H-AZH-DNS-001, a sibling part number. The panel's timing
  has not been compared with a datasheet (none held).
- **IC-9700 resolution** is inferred from its class and its touch coordinates; not read from a
  register dump. The two GR2 surfaces are 480×272 under traced execution of E1.50 (12 Dec 2026,
  **confirmed (static)**), which agrees; the panel's timing registers have not been read on a radio.
- **IC-9700 frame buffer: "not traced" (resolved 12 Dec 2026).** Earlier versions of this page
  left the IC-9700's frame buffer untraced, and an 11 Dec note asked whether the IC-7300's single
  buffer also held for the IC-9700. It does not: traced execution of E1.50 shows two surfaces
  flipped through GR2_FLM2 (above). The two addresses were already known statically
  ([../../ic9700/firmware.md](../../ic9700/firmware.md)); the flip is new. The single buffer stays
  an IC-7300 emulator fact.
- **IC-9700 graphics engine: R-GPVG, not TES D/AVE 2D (12 Dec 2026).** An earlier OpenHamShack
  research note named the engine as TES's D/AVE 2D. That was wrong. Renesas's manual names the
  block "Renesas Graphics Processor for OpenVG" (chapter 44), and TES's own Guiliani SDK lists its
  RZ/A1H kit as software rendering only, with D/AVE offered on other Renesas parts (RZ/A2M, RA6M3,
  RA8D1) (**confirmed (manual)** for the chapter; the reading of TES's list is **inferred**; the
  SDK itself was not studied, because its licence forbids reverse engineering).
- **OpenVG use on the IC-9700 (superseded 24 Nov 2026).** Earlier versions of this page listed it
  as unknown. The IC-9700 firmware study finds R-GPVG 2.6.2, EGL and TxtRender's OpenVG glyph
  paths in the image (above). The IC-705's remains unknown. Since 12 Dec 2026 the IC-9700's register-level use is traced as
  well (above), so its use of OpenVG no longer rests on strings alone.
- **"No touch" tag value on the IC-7300**: the emulator uses `0xff`, not confirmed on
  hardware.

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| IC-7300 VDC5 planes, GR2 geometry, frame buffer, no double buffering | icom-emu `notes/display-vdc5.md:9-27` (live register read in the emulator) | confirmed (emulator) |
| GR3 for apps | `notes/display-vdc5.md:29-34`; jeskko's SDK `sdk/runtime/gfx.c` | confirmed |
| VLINE wait on the boot path | `hw/rza1/vdc5.c:6-43` | confirmed (emulator) |
| OpenVG base, IDs, start-up wait | `hw/rza1/openvg.c:1-40`; `hw/rza1/rz_a1h.h` (OpenVG block) | confirmed |
| R-GPVG 2.6.2 | `machines/ic7300/README.md:280` | confirmed (secondary) |
| Uncached GPU memory, frame buffer region | icom-emu `notes/memory-map.md:274-289` | confirmed |
| IC-7300 LCD pins direct to the display unit; panel part; TW* lines; backlight driver | IC-7300 Service Manual (S-15218XZ-C1), PDF pages 36, 62 (front and display), 64 (MAIN-2) | confirmed |
| IC-7300 UC6528, RL78 calibration, touch offsets | `notes/front-panel-report.md:30-40`, `:124-141`; `notes/ic7300-hardware.md:57-66` | confirmed (offsets, tag byte, UC6528 part); RL78 calibration inferred (the report's "strong inference") |
| IC-9700 LCD nets, TW* nets, TPS61161 | IC-9700 Service Manual, main CPU sheet (PDF page 74) and display-unit sheet (PDF page 90) | confirmed |
| IC-9700 UC6528, RL78 | IC-9700 SM, display-unit parts list (PDF page 41) | confirmed |
| IC-9700 LCD part | IC-9700 SM, parts list (PDF page 50) | confirmed |
| IC-9700 touch register offsets | icom-emu `machines/ic9700/notes/front-panel.md:18-19` | confirmed (emulator) |
| IC-9700 R-GPVG 2.6.2, EGL, TxtRender over FreeType 2, libpng 1.6.12 | icom-emu `machines/ic9700/notes/firmware/03-ui-screens-strings.md` (library list and address map), `14-misc-protection-power.md` §8 (study `97d124a`) | confirmed (static, strings) |
| IC-9700 GR2 double-buffered: two RGB565 480×272 surfaces at `0x2086f000`/`0x208aec00` (`0x3fc00` bytes each), flipped through GR2_FLM2 `0xfcff770c`; bottom-up addressing (bases `0x208ae840`/`0x208ee440`, stride −960); no overlay plane for the UI; GR3 written only at init (GR3_UPDATE, AB1 0 → 1), no GR3 frame base | traced execution of E1.50, 12 Dec 2026 | confirmed (static); bottom-left origin inferred |
| IC-9700 OpenVG bring-up order, INTEN `0x74f`, INT0-only completion (INTSTS `+0x4018` → INTCLR `+0x401c`), a program upload at init (contents not recorded), tessellator start; no store in `0xe8100000`–`0xe8101fff`; STBRQ20 stays 0, STBRQ26 set at ~1.73 s | traced execution of E1.50, 12 Dec 2026 | confirmed (static); FIFO threshold names inferred |
| IC-9700 command-word grammar (`A0nn` register writes, `D8` draw, `DA` fill/blit, `0` batch end; format codes `0x03`/`0x0b`/`0x41`) | the same run's command words, all of which parse under it | inferred |
| IC-9700 frame anatomy (idle 14 commands, ~4 flips/s; dial spin median 38, ~22 flips/s); flip sequence (FLM2, FLM6 ×2, UPDATE `0x11`, GR3_VLINE0 handler); flip not vsync-aligned, buffer reuse waits ≥ ~437 µs after the line interrupt; only GIC 78 enabled of 78/94/102/118 | traced execution of E1.50, 12 Dec 2026 | confirmed (static); rates and timings are the model's |
| IC-9700 OpenVG working memory: layers `0x2090fb00`–`0x209accc0`, glyph scratch, coverage buffers `0x20832000`/`0x20850800`, tessellator lists `0x20829b60`/`0x2082cc00`, ARGB icons in CS3 | traced execution of E1.50, 12 Dec 2026 | confirmed (static) |
| OpenVG state after OpenHamShack's loader: gated, standby acknowledged, INTEN still `0x74f`, GIC 130–133 disabled; the safe re-enable order | traced execution of E1.50 then OpenHamShack's loader, 12 Dec 2026 (standby acknowledge modelled) | confirmed (static) for the state; the order inferred |
| OpenVG window `0xe8100000` on SLV5, slave error in module standby; MSTP100 = STBCR10 bit 0; STBRQ20/STBAK20 and sibling bits; GIC 130–133 = INT0–INT3; VDC5 GIC 78/94/102/118; STBCR reset `0xFF`; chapter 44 gives no registers | Renesas RZ/A1H hardware manual R01UH0403EJ0700 Rev. 7.00, §5.4 (address map, note 5), §55.2.10, §55.2.22, chapter 7 interrupt table, chapter 44 | confirmed (manual) |
| Engine is R-GPVG, not TES D/AVE 2D | the same manual, chapter 44; TES's Guiliani SDK platform list (read 11 Dec 2026, by Brian) | confirmed (manual); the D/AVE exclusion inferred |
| IC-705 panel part, size | IC-705 Service Manual, May 2021 addendum (PDF page 16); IC-705 session handover, 22 Nov 2026, §1 | confirmed |
| IC-705 UC6528, TPS61160 on the display unit | IC-705 SM, display unit (PDF page 38) | confirmed |
| IC-705 touch pins, TSC2046 protocol | IC-705 session handover, 22 Nov 2026, §1; IC-705 SM (PDF page 45) | confirmed (emulator) |
| IC-7610 names Main/Sub/Front CPU; scope FFT in the FPGA, "DRAW → SUB CPU → LCD" | Icom, *IC-7610 Technical Report* Vol. 2 (May 2018), Fig. 01-06 and "Scope signal generation"; Vol. 3 (Jul 2018), Fig. 02-04, p. 6 | confirmed (diagram); that the sub CPU draws, confirmed (emulator) |
| IC-7610 scope up to 29.3–29.4 screens/s, FFT technique | Vol. 3, Table 02-01 and Fig. 02-07, p. 7 | confirmed |
| IC-7610 two CPUs, LVDS and DVI parts | IC-7610 Service Manual, parts list (PDF page 19); display-CPU sheet (PDF page 90) | confirmed |
| IC-7610 display-unit parts (RX MCU, UC6528, LVDS receiver) | IC-7610 SM, display-unit parts list (PDF page 45) | confirmed |
| IC-7610 IC101's FLTXD/FLRXD reach the main CPU as LTXD/LRXD | IC-7610 SM, front and display unit sheets (PDF pages 80, 81), MAIN 5/11 (PDF page 88) | confirmed (nets); touch path inferred |
| IC-7610 LCD part | IC-7610 SM, mechanical parts (PDF page 54) | confirmed |
| IC-7610 7-inch display, DVI-D, default external 800×480 | IC-7610 Basic Manual (PDF pages 2 and 61) | confirmed |
| IC-7610 main CPU: back buffer, DMA ch6 to CS3 as the screen; render path; CS3 stores as a frame-buffer clear; "main CPU draws, sub CPU scans out" | `feature/7610-fw:notes/ic7610-emulation.md:429-451`, `:60-66`; handover §4; Advances 38, 45; the 7610 session via the coordinator, 23 Nov 2026 | superseded (Advance 54): the path is the audio recorder |
| IC-7610 operate data as CI-V over SCIF3 | handover §5 | withdrawn 8 Dec 2026: SCIF3 is the [REMOTE] port (firmware study of Main 1.45, via [../../ic7610/civ.md](../../ic7610/civ.md); confirmed (static)) |
| IC-7610 main image: no frame buffer, VDC5 or OpenVG; CS3 is the audio recorder | icom-emu branch feature/7610-fw at fdc56d4, `notes/ic7610-emulation.md:2496-2512` (Advance 54); `notes/ic7610-hardware.md:26-63` | confirmed (static, three analyses) |
| IC-7610 audio chain reconfirmed (`0x200932ec` → `0x202ccc80`, DMA ch6 `0x20093ab4` → `0x0c000000`, ~30.5 s); CS2 field map (VFO characters `+0xbe8`/`+0xcac`; receiver-2 record `+0x373`) | an independent static analysis, 24 Nov 2026 (A2, A3) | confirmed (static) |
| IC-7610 display CPU image: VDC5, EGL/OpenVG, FreeType, libpng, 800×480 | same, `:2518-2528` (Advance 54) | confirmed (static) |
| IC-7610 display CPU frame buffers, layer table, VDC5 plane | same, `:2600-2602`, `:2684-2700` (Advances 55–56) | confirmed (emulator) |
| IC-7610 internal VFO and scope fonts; external label faces and icons | same, `:2731-2768`, `:2815-2881` (Advances 57–58) | confirmed (emulator) |
| IC-7610 scope and waterfall drawn by the display CPU; palettes | same, `:2906-3002` (Advance 59) | confirmed (emulator) |
| IC-7610 dual-port RAM at CS2; fields written by the main CPU | same, `:3017-3038` (Advance 60) | confirmed (emulator); inside IC5001 inferred |
| IC-7610 redraw stops for want of the doorbell | same, `:3163-3238` (Advance 62) | confirmed (emulator) for the stop; the cause is the session's conclusion |
| IC-7610 display CPU = Sub CPU (IC6001), agreed | icom-emu branch feature/7610-fw at 275d714, `notes/ic7610-emulation.md:3245-3254` (Advance 63) | inferred (from Icom's documents and the nets); agreed by the session |
| IC-7610 a fallback fonts/icons/logo package is carried in the domain-2 slot (`0x18010000`/`0x180f4648`, 4,770,804 B, sha `4dfac9d1…`; faces `0x18320004`/`0x18370004`); no chip dump needed — supersedes "in no update file, IC6211 only" | an independent static analysis, 24 Nov 2026 verification, folded as the 7610 session's Advance 66 (icom-emu `feature/7610-fw` `8c1689d`) | confirmed (static, independent analysis); bank-selection policy confirmed by the display updater replay |
| IC-7610 upper display resource bank receives the same domain-2 body as the lower bank | [Display flash and resource trace](../../ic7610/firmware.md#display-resource-banks) | confirmed (stock instructions and synthetic flash replay) |
| IC-7610 IC6001 "SUB CPU", IC101 "FRONT CPU" | IC-7610 SM, MAIN unit inside view (PDF page 7), block diagram (PDF pages 77, 78) | confirmed (Icom's labels) |
| IC-7610 audio FFT CS2 export (`0x2000a2f8` 512 B → `0x20202438`; `0x2000a128` tests `+0x384`, 342 B → `+0x388`), separate from the RF scope | an independent static analysis, 24 Nov 2026 (A08, C06) | confirmed (static) |
| IC-7610 1,024-byte update/bulk staging at CS2 `+0x1bc0`; writer `0x2003b6c8`, DMA writers `0x2008dd28`/`0x2008dd4c` | same (C08); corroborated by the domain-2 updater worker (D05) | confirmed (static); physical FPGA not identified |
| IC-7610 main-image VDC pointer tables `0x2011d840`–`0x2011e624` (802 words) are table entries, not VDC5 register accesses | same (I03) | confirmed (static) |
| IC-7610 a published paint (`+0xa20` = 2) is drawn only on a frame requested after it; one with no later request is never drawn (corrects "the paint request is enough") | an emulator run, 25 Dec 2026, stock Main and display images 1.45 | confirmed (emulator) |
| IC-7610 a frame request can pass a pending paint by; the paint is drawn on a later request | an emulator study, 25 Dec 2026, stock Main and display images 1.45 | confirmed (emulator) |
| IC-7610 VFO record fields in CS2: character format, state, mode, filter, badge, records `0xc4` apart | an emulator study, 25 Dec 2026, stock Main and display images 1.45 ([../../ic7610/firmware.md](../../ic7610/firmware.md#the-cs2-mailbox-between-the-two-cpus)) | confirmed (emulator) |

Credits: the IC-7300 VDC5, OpenVG and touch work is jeskko's and the 7300 Emulator session's
(icom-emu, MIT). The IC-7610 display-CPU findings are the 7610 Emulator session's (icom-emu branch
`feature/7610-fw`, MIT). The IC-9700, IC-705 and IC-7610 display facts come from their Emulator sessions
and from Icom's service manuals, cited by page.
