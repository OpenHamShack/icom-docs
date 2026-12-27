# How the reverse engineering is done: Ghidra, scripts and method

Almost everything in this documentation set was found by reading Icom's firmware and checking
the reading by running it. Two kinds of tool are used. **Static tools** (Ghidra, disassemblers,
and scripts that search the decompressed image) find code, tables and strings. **Execution**
(the QEMU machines, the older Unicorn emulator, breakpoint tracers) turns a reading into a
confirmed fact or refutes it. The IC-7300 work, jeskko's, began in Ghidra with the RZ/A1H
register map loaded. The IC-9700, IC-705 and IC-7610 work began from SQ6EMM's decoder and is
done mostly by bringing up an emulator: boot, see what the firmware waits on, read the code
around that point, model it, boot again. This page records the setup, the scripts and the
method, so that a claim marked "confirmed (static)" or "confirmed (emulator)" elsewhere can be
reproduced. None of it is needed to run the emulators.

See also: [emulators.md](emulators.md), [../modding/patch-pipeline.md](../modding/patch-pipeline.md),
[../firmware/container-format.md](../firmware/container-format.md) (getting the images out),
[../firmware/memory-map.md](../firmware/memory-map.md).

## What you need, and where it comes from

| Material | Source | Rule |
|---|---|---|
| Official firmware `.dat` files | Icom's download pages (per radio: 10 IC-7300, 31 IC-9700, 24 IC-705 and 3 IC-7610 releases are held) | kept in `private/`, never committed or published |
| Decoded images | IC-7300: icom-emu `tools/icom_fw` (`python3 -m icom_fw.cli unpack`); others: SQ6EMM's `icom_rza1_decode.py` | the same; the main image of every radio loads at `0x20005000` |
| Icom manuals and service manuals | owners' copies | cited by title and page, not redistributed |
| Renesas RZ/A1H hardware manual and SVD | Renesas | the SVD gives Ghidra real register names |

## Ghidra

| Setting | Value | Why |
|---|---|---|
| Image | the decompressed main image (`body.bin` on the IC-7300, `main.bin` elsewhere) | the flash holds it compressed |
| Base address | **`0x20005000`** (address = file offset + `0x20005000`) | where the bootstrap decompresses it; any raw pointer scan must use the same base, not `0x20000000` |
| Also imported (IC-7300) | `base.dat` (the bootstrap), and both slots' fonts and chunk3 | so references into flash (`0x18000000` onwards) resolve |
| Peripherals | the RZ/A1H SVD (70 peripherals with register names and structures) | turns `0xe8008000` into SCIF2's registers at a glance |
| Project database | regenerated locally, git-ignored | it is derived from Icom's bytes |

**Ghidra MCP (optional).** Part of jeskko's analysis was driven by an agent through
themixednuts/GhidraMCP v0.8.0, registered as an MCP server at a local HTTP endpoint. It is a
convenience; the notes can all be reproduced in the GUI. An earlier MCP server
(bethington/ghidra-mcp) was abandoned as unreliable.

**ARM and Thumb.** The image has no mode markers, and Ghidra sometimes guesses the wrong mode
for a region. jeskko built two locators for that, and one Ghidra script:

| Tool (icom-emu `tools/`) | Does |
|---|---|
| `arm_thumb_scan.py` | classifies fixed windows as ARM, Thumb or ambiguous by objdump's bad-instruction count in each mode (about 16 s for the whole image) |
| `superset_disasm.py` | decodes every address in both modes and stores every attempt, with resolved literal-pool targets, in SQLite (about 30 s), so "who references `0x2035a010`" is one query |
| `ghidra_scripts/FixArmThumbMode.java` | clears, sets the Thumb register and re-disassembles a list of ranges read from a request file, logging each result |

A single instruction's validity is a weak mode signal (most 4-byte words decode as *some* ARM
instruction). Low-entropy data tables fool the window heuristic too. An exhaustive check of the
IC-7300 v1.42 image in September 2026 found no live mode errors in Ghidra's analysis. So treat a
flagged boundary as a lead, and check it against Ghidra's own state before acting on it.

## The scripts

| Tool | Where | Use |
|---|---|---|
| `icom_fw` | icom-emu `tools/icom_fw/` | IC-7300 unpack and pack; `verify_all.py` and `verify_pack.py` check all ten releases |
| `sjis_string_scan.py` | icom-emu `tools/` | a whole-image Shift-JIS and ASCII sweep into SQLite. It flags Japanese text with no adjacent English, which is how a Japan-only feature (a 4630 kHz emergency mode) was found. The pairing test is valid only in small interleaved tables; it was calibrated with known hits (`--check`) |
| `extract_icons.py`, `label_icons.py` | icom-emu `tools/` | the 708-entry icon table (BGRA, 16-byte row stride) as labelled contact sheets |
| `tools/dsp/` (`ais2elf.py`, `c6x_consts.py`, `c6x_xref.py`, `cinit.py`) | icom-emu | the IC-7300 IF DSP: a TI AIS boot script turned into an ELF for TI's `dis6x`, constant recovery from `MVKL`/`MVKH` pairs, a small call graph, and the C runtime's init table |
| `fw_profile.py` | icom-emu `machines/ic7300/tools/` | carries an address found in v1.42 to every other release by matching the code around its literal pool, ignoring what a rebuild changes; it generated the machine's per-version address table |
| `trace_breaks.py`, `probe_boot.py` | icom-emu `machines/ic705/tools/` | boot under the gdbstub and log every hit on a set of breakpoints with registers and memory; boot for N seconds sampling the PC and keeping QEMU's unimplemented-device log |
| `gdbrsp.py` | icom-emu `machines/ic7300/tools/` | a raw GDB remote-protocol client to inspect and drive the IC-7300 machine; many `trace_*.py` scripts are worked examples |
| `disarm.py`, `litref.py`, `litref_main.py`, `blcallers.py` | internal reverse-engineering notes | small capstone helpers: disassemble at an address, find literal-pool references to a value, find `BL` callers |
| `ExportRecovered.java` | SQ6EMM, `ghidra_scripts/` in his firmware-tool repositories | a headless Ghidra post-script that writes every analysed function as decompiled C |
| `emu/` | icom-emu | jeskko's Unicorn emulator: runs the real bootstrap and body without interrupts; still the fast tool for anything that does not need them |

## The method

**1. Static first, then prove by running.** A reading from Ghidra is "inferred" until something
executes it. jeskko's Unicorn emulator was built for exactly that. It hit a wall at the first
timer interrupt, which is why the QEMU machine exists. The notes mark each claim with how it
was checked: a listing, a live run, a version correlation, or Icom's own documentation.

**2. Bring-up by "what is it waiting for".** Each new machine was brought up the same way. Boot
headless, sample the PC once a second, and keep QEMU's log of accesses to unmodelled devices.
Read the code at the place it stops, model whatever it was polling, and boot again. The IC-9700's
26 numbered "gates" (`machines/ic9700/notes/bring-up.md`, as of 23 Nov 2026) and the IC-7610's numbered "advances"
are this loop, written down step by step. Each entry says what the firmware did, how it is known,
and what the machine now does about it.

**3. Correlate with versions.** A component whose version string changes exactly when Icom's
release notes say "DSP improved" is the DSP's image. That is how the IC-7300's container
components were identified, and how the IC-705's header fields were matched to units. Every radio
now has a cross-version report (`machines/<radio>/notes/firmware-versions-diff.md`) that hashes
every component in every release.

**4. Use Icom's own words.** Error dialogs ("sub CPU not operating normally", "DSP/FPGA firmware
is wrong version"), menu text and the manuals pin down names. The IC-9700's "sub CPU" and "DV DSP"
were swapped in the early notes until the version-dialog matrix settled which unit Icom calls
which.

**5. Check against the hardware where it exists.** Net names from the service-manual schematics
(read from the PDF's text layer) tie a GPIO or channel to a part. Until the IC-7300 service
manual was obtained on 23 Nov 2026, IC-7300 facts taken from jeskko's reading of it, or from the
IC-9700's manual by analogy, were marked as such; those not yet re-read keep that mark.

**6. Keep Icom's bytes out.** Traces, screendumps and RAM dumps contain firmware-derived bytes,
so tools write them under `private/` (for example `private/ic705/runs/<stamp>/`). Regression
checks store a hash of the main screen, not the image. The IC-9700's reference image lives in
`private/`.

## Deterministic debugging under QEMU

This applies to all four machines, IC-7300, IC-9700, IC-705 and IC-7610, because the cause lies
in the shared RZ/A1H timer models and in QEMU, not in any one board. It was learnt on the IC-7610,
where it cost several days of wrong conclusions (IC-7610 session handover, 23 Nov 2026, §3).

**The problem.** The firmware's RTOS runs on a hardware tick (OSTM0, GIC 134, on the IC-7610; an
MTU2 or OSTM channel on the others). Without `-icount`, QEMU raises that tick on host time while
the CPU runs at whatever speed translation gives it, so the number of instructions between ticks
changes from run to run, and so does the order in which tasks sleep and are woken. A GDB
breakpoint stops the CPU while host time runs on, which moves the race again. An input injected
over QMP a fixed wall-clock time after start lands at a different point in initialisation on every
run. The result is a firmware that behaves differently each time, and a debugger that changes
the behaviour it is watching.

**The rules.**

1. Run under **`-icount shift=1`** (or the radio's documented shift). Instruction count, not
   host time, then drives every timer interrupt and context switch. This no longer costs real
   time: since the QEMU speed patches of 23 Nov 2026, an exact run (`shift=1,sleep=off`) is
   faster than real time unpaced (IC-7300 2.6–2.8×, IC-705 1.8–2.0× on an idle main screen on
   the workstation; the IC-9700 with scope and audio 1.15× on a faster host), and `align=on`, now the default,
   paces it to real time (icom-emu `machines/ic7300/README.md`, known issue 6, commit `dd3d72d`).
   So there is no longer a trade between a deterministic clock and a usable speed.
2. **Assert start-up inputs while frozen.** Start QEMU with `-S`, set the input over QMP (for the
   power key, `qom-set /machine pwrk-pressed true`), then `cont`. The key is then held from
   instruction 0, the same on every run. Never press it after a `sleep`.
3. **For liveness questions** ("does this task wake?", "does this function ever run?") prefer
   **GDB-free QMP polling**: read the RAM a function writes, at intervals, with no breakpoints.
   It cannot disturb the run.
4. **Breakpoints only under `-icount`.** There they are trustworthy, because stopping the CPU
   no longer moves the tick. A breakpoint result from a run without `-icount` is not evidence
   that something does or does not run.
5. Say in the note which harness produced each result, so a later reader can tell which ones
   need re-measuring.

**What it cost on the IC-7610.** Advances 35–40 concluded that the main application task slept
at start-up and never woke, built a patch to skip its sleep, and then read the CI-V panel feed as
an artefact of GDB. Advance 41 re-ran the same machine with `-icount` and a frozen power-on: the
firmware woke its own task on every run, and the CI-V feed delivered the frequency every time.
Those conclusions were withdrawn ([../../ic7610/emulator.md](../../ic7610/emulator.md)).
`machines/ic7610/tools/verify_wake.py` on the branch `feature/7610-fw` is a worked example of rules
1–3: it powers on at `-S`, runs, and checks two RAM bytes over QMP.

The other machines already default to `-icount` ([emulators.md](emulators.md)), and the IC-705's
sub-CPU handshake was already known to be flaky without it, which fits. That the same false
readings would appear on them is inferred from the shared mechanism, not observed.

## Seeing RTX threads in the emulator

All four radios run RTX 4.74 ([../firmware/rtos-and-tasks.md](../firmware/rtos-and-tasks.md)),
so a running machine's threads can be listed from guest memory: the TCB table `os_active_TCB`,
`os_tsk` (running and next thread) and each 52-byte TCB. Two helpers in this repository's
`tools/` do it, with one decoder between them:

| Tool | How it reads memory | Use it for |
|---|---|---|
| `rtx_qmp.py` | QMP `human-monitor-command` with `xp`; no GDB, no breakpoints, read-only | "what is every thread waiting on now", and polling a run without disturbing it (rule 3 above) |
| `rtx_gdb.py` | GDB Python commands over the gdbstub: `rtx-load`, `rtx-threads`, `rtx-current`, `rtx-thread ID` | the same list while stopped at a breakpoint (under `-icount`, rule 4), plus one thread's saved registers |

Per thread they show the task ID, RTX state (ready, running, delay, wait-or/wait-and for event
flags, wait-sem, wait-mbx, wait-mut), kernel priority with the `osPriority` name on the IC-7300
and IC-7610 or Icom's own byte on the IC-9700 and IC-705, entry point (named where the docs name
it), saved SP, stack used and an approximate high-water mark, whether the magic word at the
stack's bottom is intact, and **what it waits on**: the event-flag mask (and which flags are
pending), or the semaphore, mailbox (CMSIS message and mail queues are mailboxes) or mutex
control block it is queued on, by address, with the mailbox's fill and direction or the mutex's
owner, and the ticks left before a time-out. The object is found by walking the thread's
`p_rlnk` back along RTX's wait list to the control block that heads it, so the address is the
object's own, which is what to look for in the code that should signal it. `rtx-thread` adds the
thread's saved registers (honouring `stack_frame` for the VFP block) and a heuristic backtrace
(PC, LR, then return addresses found on its stack).

The kernel addresses are never typed in: they come from `rtx_tasks.py` for the release the
machine runs, either from its JSON or by passing the decoded image (`body.bin`, `main.bin` or
`main.elf`) directly.

```
python3 tools/rtx_tasks.py dump --radio ic7300 body.bin --format json > rtx-1.42.json
python3 tools/rtx_qmp.py --qmp unix:/path/q.sock --rtx rtx-1.42.json            # one list
python3 tools/rtx_qmp.py --qmp unix:/path/q.sock --rtx rtx-1.42.json --thread 3 # one thread
python3 tools/rtx_qmp.py ... --every 1 --changes [--pause]                      # state changes only

gdb-multiarch -ex 'set architecture armv7' -ex 'target remote :PORT' \
    -ex 'source tools/rtx_gdb.py' -ex 'rtx-load rtx-1.42.json' -ex rtx-threads
```

The output's shape (IC-7300 1.42 on its main screen, under `-icount shift=1`; columns trimmed):

```
RTX 4.74: 12 threads, 11 of 11 slots, run=0x20478f18 new=0x20478f18
 id tcb        state     prio            entry      sp         stack used/size  waits on / name
  1 0x20415c2c wait-mbx  6 (High)        0x201871f0 0x20416468 88/800 hw152     mailbox @0x20415c00 (receive, empty, 0/4), no time-out  [osTimerThread (RTX)]
  3 0x20415c94 wait-sem  6 (High)        0x2007ef5c 0x20418498 56/6144 hw1728   semaphore @0x20390624 (0 tokens), no time-out  [ui_graphics_lifecycle_task]
 10 0x20415e00 delay     4 (Normal)      0x20014384 0x2041e100 8/2048 hw88      osDelay, 0 ticks left  [rtty_decode_log_poll_task]
 11 0x20415e34 wait-and  5 (AboveNormal) 0x2001745c 0x204200b8 88/8192 hw152    event flags all of 0x0003 (pending 0x0000), no time-out  [voice_recording_file_task]
255 0x20478f18 running   0 idle          0x200b939c 0x20416198 0/800 hw8        -  [idle demon]
```

Things to know when reading it:

- **A QMP socket serves one client.** If a panel or test already holds the machine's `-qmp`,
  start QEMU with a second `-qmp unix:...` for this tool; it gives up after 10 s rather than hang.
- **Without `--pause` a list can be torn**, because the kernel runs between reads; the tool says
  when `os_tsk` moved during the read. `--pause` brackets the reads with `stop` and `cont`, which
  under `-icount` costs the guest nothing.
- **High-water is a floor.** These builds do not fill stacks (RTX's `OS_STKINIT` is off), so the
  mark is the deepest non-zero word of a zero-initialised stack. Stack overflow is not checked by
  RTX either (`OS_STKCHECK` 0); a damaged magic word shows as `MAGIC!`.
- **The running thread's registers are the CPU's.** Its SP is shown only when the CPU is in
  System mode; stopped inside an interrupt, the thread's own SP is banked away.
- **The backtrace is a scan, not an unwind**: it lists return addresses left on the stack,
  stale ones included. The images are stripped, so GDB's own unwinder has nothing to work with.
- **The IC-7300 does not take a power key held from `-S`.** With the factory EEPROM (power bit
  clear) the hold ends before the firmware parks in standby; press (`pwrk-hold-ms`) once the PC
  sits after its single `WFI`, as `fw_smoke.py` does. The press is then tied to a guest state,
  not to a wall-clock delay.

## Note-keeping conventions

jeskko's conventions, kept by the sessions that followed:

- one topic per file, linked with `[[wiki-links]]`;
- `X.md` holds the current state (facts, living tables, open questions), and the session
  narrative goes in a sibling `X-history.md`. Only the delta is folded into `X.md`, and text is
  moved into the history rather than deleted;
- verify a claim against a listing or a live run before recording it as confirmed.

## Disagreements and open points

- **Which manual a citation means.** jeskko's notes cite Icom and Renesas PDFs by repo-relative
  placeholders (`docs/<file>.pdf`, `rza1.svd`). The IC-7300 service manual they quote was not held
  until 23 Nov 2026; a copy is now, so those citations can be rechecked, and the hardware pages
  are being re-read against it. Until a citation has been re-read it keeps its earlier mark.
- **Mode heuristics.** `arm_thumb_scan.py` mislabels some data (the `0x2018e000`–`0x2035d000`
  string and glyph pools) as code. Its labels over that range should not be reused without an
  independent check.

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| Ghidra base, imports, SVD, MCP | icom-emu `notes/re-workflow.md`; the abandoned earlier MCP server: `tools/README.md` (Ghidra MCP paragraph) | confirmed |
| ARM/Thumb tools, Ghidra script, exhaustive check result | icom-emu `tools/README.md` (ARM/Thumb section) | confirmed |
| Shift-JIS sweep and its limits | icom-emu `tools/README.md` (Shift-JIS section) | confirmed |
| Icon extraction format | icom-emu `tools/extract_icons.py` (docstring) | confirmed |
| DSP tools | icom-emu `tools/dsp/*.py` (docstrings) | confirmed |
| Exact mode faster than real time unpaced, paced by `align=on` (default) | icom-emu `machines/ic7300/README.md`, known issue 6 (commit `dd3d72d`), `tools/speed_bench.py`, 24 Nov 2026 | confirmed (measured) |
| `fw_profile.py` method | icom-emu `machines/ic7300/tools/fw_profile.py` (docstring) | confirmed |
| IC-705 trace tools | `machines/ic705/tools/trace_breaks.py`, `probe_boot.py` (docstrings) | confirmed |
| Unicorn wall, why QEMU | icom-emu `machines/ic7300/README.md` (opening) | confirmed |
| Bring-up gates and advances | `machines/ic9700/notes/bring-up.md` (gates 1–26); feature/7610-fw `notes/ic7610-emulation.md` | confirmed |
| Deterministic-debugging rules; withdrawn IC-7610 readings | IC-7610 session handover, 23 Nov 2026, §3; icom-emu `feature/7610-fw:notes/ic7610-emulation.md` Advance 41; `feature/7610-fw:machines/ic7610/tools/verify_wake.py` (docstring) | confirmed (IC-7610 emulator) |
| The same applies to the IC-7300, IC-9700 and IC-705 machines | handover §3 ("applies to ALL RZ/A1-under-QEMU RE"); shared `hw/rza1/ostm.c`, `mtu2.c` | inferred |
| RTX thread helpers: wait objects, saved frame layout, thread list on a running IC-7300 1.42 | `tools/rtx_gdb.py`, `tools/rtx_qmp.py` (docstrings); the frame read from the IC-7300 1.42 and IC-7610 1.45 SVC handlers (identical in shape); run 23 Nov 2026 under `-icount shift=1` | confirmed (IC-7300 emulator); IC-7610 addresses checked statically only |
| Unit-naming correction | IC-9700 session handover, 22 Nov 2026, §5 | confirmed |
| Capstone helpers | internal reverse-engineering notes (Sources table) | confirmed |
| SQ6EMM's export script | SQ6EMM `ic705-ic9700-ic905-bring-your-own-firmware/ghidra_scripts/ExportRecovered.java` | confirmed |
| Note conventions | `notes/re-workflow.md` | confirmed |

Credits: the Ghidra setup, the ARM/Thumb and string tooling, `emu/` and the note conventions are
jeskko's (icom-emu, MIT). The DSP tools, `fw_profile.py` and the bring-up tracers are the
Emulator sessions'. The decoder and the export script are SQ6EMM's (MIT).
