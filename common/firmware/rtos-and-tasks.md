# The RTOS: kernel, tasks, inter-task communication and interrupts

All four radios run their main-CPU firmware on Keil's **CMSIS-RTOS RTX, version 4.74**, the small
preemptive kernel ARM ships for Cortex-A and Cortex-M parts, built with its Cortex-A port. That is
now read from the firmware itself on every radio and in every release held (10 IC-7300, 31
IC-9700, 24 IC-705 and 3 IC-7610 releases): RTX's version constants, its configuration block and
its SVC handler are all present, and all four builds use the same RTX release. Icom's manuals say
"RTX" in their licence notices too. An earlier identification as FreeRTOS, made by comparison
with Renesas's RZ/A1H port, is superseded: the features it matched (the GIC's addresses, a lazy
VFP save, the save/switch/restore shape) are fixed by the chip or common to any RTOS on it.

The design the firmware builds on that kernel is the same in outline on every radio. A set of RTX
threads runs services that may block: SD-card file access, the graphics stack, screen capture,
recording, the scope's FFT and, on the three radios with a network port, a network stack and the
D-STAR gateway. The radio itself runs in one large main loop driven by a hardware tick. Work that
cannot wait for the scheduler (audio DMA halves, encoders, RTTY bit sampling) runs in a fast
timer interrupt. Knowing this matters for two reasons. Anyone adding code to the radio (jeskko's
homebrew SDK, SQ6EMM's ICAP apps) must respect RTX's rules on priorities, stacks and calls from
interrupt context. Anyone emulating a radio has to supply every interrupt a thread waits on,
because one missing interrupt can stall the whole start-up, as the IC-7300 emulator found.

Every radio now has a task catalogue, read from its newest release by
[`tools/rtx_tasks.py`](../../tools/rtx_tasks.py) and followed back through every older release.
Only the IC-7300's tasks are known in depth (jeskko traced each one by hand); on the other three,
roles are given where identical code or the strings a task reaches make them plain, and
"unknown" otherwise.

See also: [boot-chain.md](boot-chain.md) (how the kernel is reached),
[memory-map.md](memory-map.md), [../hardware/peripheral-map.md](../hardware/peripheral-map.md)
(timers, DMA channels, pins), [../links/dsp-protocol.md](../links/dsp-protocol.md),
[../links/front-panel.md](../links/front-panel.md), [settings-eeprom.md](settings-eeprom.md),
[sd-card.md](sd-card.md), [ui-and-graphics.md](ui-and-graphics.md),
[version-history.md](version-history.md), [../modding/homebrew-sdk.md](../modding/homebrew-sdk.md),
[../modding/sq6emm.md](../modding/sq6emm.md).

## At a glance

Addresses are for the newest release of each radio: IC-7300 1.42, IC-9700 E1.50, IC-705 E1.40,
IC-7610 1.45.

| | IC-7300 | IC-9700 | IC-705 | IC-7610 |
|---|---|---|---|---|
| Kernel | RTX 4.74, CMSIS-RTOS API 1.02 | RTX 4.74, API 1.02 | RTX 4.74, API 1.02 | RTX 4.74, API 1.02 |
| How sure | confirmed (static), every release | confirmed (static), every release | confirmed (static), every release | confirmed (static), every release |
| SVC handler | `0x200056dc` | `0x200056b4` | `0x20005690` | `0x20005764` |
| Thread slots (`os_maxtaskrun`) | 11 | 55 | 56 | 43 |
| Thread records in the image | 14 | 57 | 56 | 42 |
| Priority scheme | RTX's: −3..+3 (`osPriority`) | Icom's: 0..253, kernel priority = value + 1 | as the IC-9700 | RTX's: −3..+3 |
| RTX tick | 1000 Hz (`os_clockrate`); OSTM0, GIC 134 | 1000 Hz; OSTM0, GIC 134 (`os_tick_init` `0x20106d60`, handler `0x200059b8`) | 1000 Hz; source not recorded | 1000 Hz; source not recorded |
| Round robin | on, 5 ticks | on, 5 ticks | on, 5 ticks | on, 5 ticks |
| Stack-overflow check | off | off | off | off |
| Thread stack pool (`os_stack_mem`) | 40,840 bytes at `0x20416198` | 243,944 bytes at `0x204b8f60` | 129,264 bytes at `0x2049a5c0` | 230,536 bytes at `0x206d8ec8` |
| ISR request FIFO (`os_fifo`) | 16 entries | 16 | 16 | 64 |
| Fast hardware tick | MTU2 ch3 TGI3A, 250 µs, GIC 154; every 16th is the 250/s UI tick | MTU2 ch3 TGI3A, 250 µs (compare 8000 at the assumed 32 MHz P0 clock), ISR `0x20005c74`, GIC 154 | MTU2 ch4 TGI4A (TGRA_4 = 8000), ISR `0x20005c48` | a periodic timer, ISR `0x20005c0c`, counter at `0x20201500` |
| Short busy waits | OSTM1, free-running, microseconds | not recorded | not recorded | OSTM1's counter (`0xFCFEC404`), via a µs-to-ticks helper |
| SYSINFO's task count | n/a | 31 of 55 | 25 of 56, about 98 % idle | n/a |
| Main loop | `main_idle_loop` / `main_operating_loop` | `main_task` `0x200843f4` in the RTX main thread at kernel priority 244; about 130 calls a pass, woken by the 250 µs tick | not traced | `0x2005d60c`, calling app-main `0x20046170` every tick |
| Third-party code as a task | jeskko's apps run as a coroutine on the UI thread, not a task | ICAP: the lowest-priority RTX task | ICAP: the same | none |

## The kernel: Keil CMSIS-RTOS RTX 4.74

### The reference source

ARM published the source of RTX 4 under a BSD-style licence ("License for CMSIS-RTOS RTX
Implementation": Keil 1999–2009, ARM Germany 2009–2015). The Cortex-A port this page compares
against is the one in Arm Mbed OS (tag `mbed-os-5.3.0`, `rtos/rtx/TARGET_CORTEX_A`: `rt_TypeDef.h`
V4.73, `rt_CMSIS.c` V4.74, `HAL_CA9.S`, `RTX_CM_lib.h`, `RTX_Conf_CA.c`), contributed for
Renesas's RZ/A1H board, the same chip as the radios. Mbed changed two layouts for itself (a
32-bit private stack size, making a 64-byte TCB, and a stack pointer added to `osThreadDef_t`);
Icom's firmware has neither, and matches Keil's unmodified layout, also in ARM's CMSIS 4 release
of RTX (V4.80, Cortex-M) on GitHub (`ARM-software/CMSIS`, `CMSIS/RTOS/RTX`). Neither source is
copied into these docs; the layouts below are facts about the API, checked against the firmware.

What identifies the kernel in a binary:

- **Version constants.** `RTX_CM_lib.h` compiles two words into every build:
  `CMSIS_RTOS_API_Version` = `osCMSIS` = `0x00010002` (API 1.02) and `CMSIS_RTOS_RTX_Version` =
  `osCMSIS_RTX` = `(4 << 16) | minor`. Every image held has `0x0004004A`: **RTX 4.74**. No
  "RTX V4.74" string (`osKernelSystemId`) is present; nothing in RTX keeps one in the image. An
  independent static analysis, 24 Nov 2026, confirmed the `0x0004004A` word, every
  `os_active_TCB` address and thread-slot count, the idle id 255, the 52-byte TCB and all its field
  offsets, and the `MCR p15,0,Rt,c13,c0,1` write of `task_id << 8` to the CP15 Context ID register
  on the context-switch path. It likewise reads the kernel's identity (Keil CMSIS-RTOS RTX) as
  inferred from the structure, there being no vendor string to clinch it.
- **The configuration block.** The same file emits, in this order: `os_maxtaskrun` (thread slots),
  `os_stackinfo` (`OS_STKCHECK << 24 | OS_PRIVCNT << 16 | default stack bytes`), `os_rrobin`
  (`OS_ROBIN << 16 | timeout`), `os_flags` (bit 0 `OS_RUNPRIV`: threads run privileged), the two
  version words, `os_clockrate` (tick in Hz), `os_timernum`, `mp_tcb_size`, `mp_stk_size`,
  `os_stack_sz` and `os_fifo_size`, followed by RTX's own timer thread's `osThreadDef_t`. In all
  four radios these sit together in read-only data, beside the GIC's two base addresses. The
  IC-7300's is at `0x2033602c` (1.42); the "bit 0 of `0x20336038`" that `rt_init_stack` tests is
  `os_flags`.
- **`osThreadDef_t`**, 16 bytes: `{pthread, tpriority, instances, stacksize}`. armcc stores the
  `osPriority` enum in a signed halfword (its values run from −3 to `osPriorityError` = `0x84`),
  so `tpriority` occupies the low half of the second word and the high half is zero padding.
  A stack size of 0 means the default (800 bytes on all four).
- **`osPriority`**: Idle −3, Low −2, BelowNormal −1, Normal 0, AboveNormal +1, High +2,
  Realtime +3. RTX's own `svcThreadCreate` rejects anything else and passes
  `(tpriority + 4) | stacksize << 8` to `rt_tsk_create`; kernel priorities are 1 to 254, with 0
  the idle demon and 255 used during initialisation. Higher numbers run first.
- **The SVC handler** (`HAL_CA9`, `SVC_Handler`): it pushes LR and SPSR with `SRSDB`, reads the
  SVC number from the calling instruction (a halfword for Thumb callers, a word for ARM), locks
  the tick (`rt_tsk_lock`), calls the function in R12 for SVC 0 (`__svc_indirect`) or a user SVC
  table otherwise, and then loads `os_tsk` (`{run, new}`) and switches only if the two differ. The
  context save tests CPACR before stacking VFP and NEON registers and records that in the TCB.
- **`os_tsk`**, `{P_TCB run; P_TCB new}`, the running and the next thread.
- **`os_active_TCB[os_maxtaskrun]`**, a table of TCB pointers indexed by task ID − 1. The idle
  demon's TCB is separate, with task ID 255.
- **`os_fifo`**, `2 × os_fifo_size + 1` words, where interrupt handlers queue requests (`isr_`
  calls) for the kernel; overflowing it calls `os_error(OS_ERR_FIFO_OVF)`. Declared immediately
  before `os_active_TCB`.

### The evidence, per radio

`tools/rtx_tasks.py` checks each of these in every image; nothing in it is radio-specific.

| Check | IC-7300 (10 releases) | IC-9700 (31) | IC-705 (24) | IC-7610 (3) |
|---|---|---|---|---|
| `osCMSIS` 1.02 and `osCMSIS_RTX` 4.74, once in the image | yes, all | yes, all | yes, all | yes, all |
| Configuration block self-consistent (TCB pool = 12 + slots × 52; one default stack box) | yes, all | yes, all | yes, all | yes, all |
| SVC handler has all nine RTX `HAL_CA9` landmarks (SRSDB, Thumb/ARM number decode, `blx ip`, `ldm` of `os_tsk`, compare, CPACR test) | 9 of 9 | 9 of 9 | 9 of 9 | 9 of 9 |
| `svcKernelInitialize` creates the timer thread from the configuration block's record, then `svcThreadCreate` | yes | yes | yes | yes |
| `osThreadCreate` reaches `svcThreadCreate` through R12 and SVC 0 | yes | yes | yes | yes |
| Thread-create code stores `tsk_stack` at TCB + `0x28`, puts `osThreadExit` 13 words into the new stack | yes | yes | yes | yes |

**Confidence: confirmed (static) on all four radios.** The IC-7300's handler was first read by
hand on icom-emu main (22 Nov 2026); the others' are read here for the first time.

What Icom changed or configured, read from the same code:

- **The IC-9700 and IC-705 use a different priority scheme** (confirmed, static). Their
  `svcThreadCreate` reads `tpriority` as an unsigned byte, accepts up to 253 and passes
  `tpriority + 1` to `rt_tsk_create`, so they use RTX's whole range of kernel priorities rather
  than the seven `osPriority` levels. The IC-7300 and IC-7610 keep RTX's check. The record format
  is unchanged; only its interpretation differs. One consequence on the IC-9700: RTX's own timer
  thread record is defined as `osPriorityHigh` (stored 2), which under the byte scheme is kernel
  priority 3, below almost every other thread. That is how it stands from J1.02 to 1.31; from 1.32
  the record says 251 (kernel 252), just under initialisation's 255 (inferred: a fix for timer
  callbacks starved by busier threads). The IC-705 has 239 (kernel 240) in every release.
- **No stack-overflow check, by configuration.** `os_stackinfo` has `OS_STKCHECK` = 0 on all four,
  and RTX's library then supplies an empty `rt_stk_check`. The IC-7300's `bx lr` at `0x200b9400`
  (1.42), called from the task switch at `0x20005828`, is that stub. Nothing notices a thread
  overrunning its stack.
- **Every thread has a private stack.** `OS_PRIVCNT` equals the number of slots on every radio, so
  the default-stack pool holds a single box (the idle demon's) and each thread's stack comes from
  `os_stack_mem`, sized to fit. The pool jeskko found on the IC-7300 (40,840 bytes at
  `0x20416198`) is this.
- **Threads run privileged** (`OS_RUNPRIV` = 1), in System mode; see below.
- **The tick is 1 kHz with five-tick round robin** on every radio. The ISR FIFO is RTX's default 16
  except on the IC-7610, which has 64.

### What the kernel does at start-up (IC-7300)

`reset_handler` calls `kernel_start` (`0x20005290`), which runs the C++ static constructors and
the kernel's initialisation (`osKernelInitialize`, which creates RTX's timer thread), and then
creates the first application thread, `sys_monitor_task_entry`. Its record is in initialised
data: armcc copies `0x20360b54`–`0x2036166c` in the image to `0x20390000` at start-up, so the
record the code names, `0x203907c4`, is blank in the static image and is the bytes at
`0x20361318` there. The other three radios start their system monitor the same way, from a record
in copied data. The thread stack pool, `os_stack_mem`, is too small to be the only allocation: the
emulator showed RAM from just past the image's end up to somewhere between `0x20500000` and
`0x20600000` being written as start-up goes on. Code placed there by a patch is overwritten, which
is why the homebrew loader puts apps higher (see [memory-map.md](memory-map.md) and
[../modding/homebrew-sdk.md](../modding/homebrew-sdk.md)).

Tasks run privileged. `rt_init_stack` (`0x2018772c`) gives a new task CPSR `0x1f`, **System
mode**, when `os_flags` bit 0 is set, and it is; it also writes RTX's stack magic word
`0xE25A2EA5` at the bottom of each stack. The context switch writes the CP15 Context ID register
(`task_id << 8`, at `0x2000584c`). jeskko read that as per-task MMU tagging, tasks running
unprivileged with their own address-space identifier; the System-mode set-up rules out the
unprivileged part. That the register is written is confirmed; whether anything uses the value as
an ASID, rather than as a tag, is open.

### The task control block (for debuggers)

RTX 4's `struct OS_TCB` as these builds lay it out: 52 bytes, Keil's unmodified Cortex layout.
Every offset below is confirmed from the IC-7300 1.42 code that writes it (`rt_init_context`
`0x201876a8`, `rt_tsk_create` `0x20188174`, `rt_init_stack` `0x2018772c`, `svcThreadCreate` and
the SVC handler), and the 52-byte size from `mp_tcb_size` on all four radios. The IC-9700's SVC
handler writes `stack_frame` and `tsk_stack` at the same offsets.

| Offset | Size | Field | Meaning |
|---|---|---|---|
| `0x00` | 1 | `cb_type` | control block type; 0 for a TCB |
| `0x01` | 1 | `state` | 0 inactive, 1 ready, 2 running, 3 delay, 4 interval, 5 wait-or (events), 6 wait-and, 7 semaphore, 8 mailbox or message queue, 9 mutex |
| `0x02` | 1 | `prio` | current kernel priority (1–254; raised by mutex inheritance) |
| `0x03` | 1 | `task_id` | 1..`os_maxtaskrun`; index + 1 into `os_active_TCB`; 255 for the idle demon |
| `0x04` | 4 | `p_lnk` | next in the ready or wait list |
| `0x08` | 4 | `p_rlnk` | previous in a wait list |
| `0x0c` | 4 | `p_dlnk` | next in the delay list |
| `0x10` | 4 | `p_blnk` | previous in the delay list |
| `0x14` | 2 | `delta_time` | ticks until time-out, relative to the previous entry in the delay list |
| `0x16` | 2 | `interval_time` | period for interval waits |
| `0x18` | 2 | `events` | the thread's signal flags |
| `0x1a` | 2 | `waits` | the flags being waited for |
| `0x1c` | 4 | `msg` | message passing while waiting; holds the thread's argument at creation |
| `0x20` | 4 | `p_mlnk` | mutexes the thread owns |
| `0x24` | 1 | `prio_base` | priority before inheritance |
| `0x25` | 1 | `stack_frame` | how the context was saved. This **differs by radio** (an independent static analysis, 24 Nov 2026, confirmed the offset and both builds): the IC-7300 and IC-7610 context switch ORs in the value **2** and saves S0–S31 (= VFP D0–D15); the IC-9700 and IC-705 OR in the value **4** and save D0–D31 (RTX's 32-register build). So "value 2 = D0–D15" holds for the 7300 and 7610 only; a universal reading is wrong |
| `0x26` | 2 | `priv_stack` | the private stack's size in bytes (0 = default) |
| `0x28` | 4 | `tsk_stack` | saved stack pointer while not running |
| `0x2c` | 4 | `stack` | base of the stack block; the magic word `0xE25A2EA5` is at the bottom |
| `0x30` | 4 | `ptask` | entry point (the `pthread` of its `osThreadDef_t`) |

An independent static analysis, 24 Nov 2026, confirmed this layout on the IC-7610 (1.45)
in particular: the TCB stride is `0x34` (the 52 bytes above), `os_active_TCB` is indexed by thread
id, the signal fields sit at `+0x18`/`+0x1a` (`events`/`waits`), the any- and all-wait states 5
and 6 are selected at `0x20111df8` and `0x20111e26`, and the TCB initializer is `0x20112784` — all
consistent with the family TCB documented here.

To list threads on a live radio: read `os_active_TCB[0 .. os_maxtaskrun − 1]`, skip null entries,
and decode each TCB; `os_tsk.run` is the running thread (the idle demon's TCB when the CPU is
idle). The addresses, newest releases, all from `tools/rtx_tasks.py` (confirmed, static):

| | IC-7300 1.42 | IC-9700 E1.50 | IC-705 E1.40 | IC-7610 1.45 |
|---|---|---|---|---|
| `os_tsk` (`run`, then `new`) | `0x20390a70` | `0x20411918` | `0x20381e90` | `0x20201534` |
| `os_active_TCB` | `0x204201a4` | `0x204f48cc` | `0x204b9f34` | `0x20711554` |
| `os_maxtaskrun` | 11 | 55 | 56 | 43 |
| `osThreadCreate` | `0x20187044` (Thumb) | `0x202e5e08` | `0x202d49a0` | `0x2011191c` |
| `svcThreadCreate` | `0x201888f4` | `0x202e7280` | `0x202d60c8` | `0x2011314c` |
| configuration block | `0x2033602c` | `0x20313804` | `0x2030c234` | `0x2012fe70` |
| copied data (image → run) | `0x20360b54` → `0x20390000`, `0xb18` bytes | `0x20408970` → `0x20410000`, `0x19c4` | `0x20367e98` → `0x20380000`, `0x1f44` | `0x201428b8` → `0x20200000`, `0x156c` |

The kernel is Thumb code on every radio; most application code, including every thread entry
except RTX's timer thread, is ARM. Other releases' addresses: run the script.

## Ticks and timers

Each radio runs two periodic sources, and they do different jobs. On the IC-7300 the second is
divided down to give a third rate, the UI tick.

- **The RTX tick** drives the scheduler: time-outs, delays and round-robin. On the IC-7300 it is
  OSTM0 at 1 kHz (compare value 32,000 at the 32 MHz P0 clock, GIC 134); `rtos_tick_handler`
  (`0x20188084`) increments `g_rtos_tick_count` (`0x20390a78`) and services the delay lists. A
  second word, `0x20390ae8`, also counts at 1 kHz from a much higher start and has not been
  identified.
- **The fast hardware tick** drives the radio: on the IC-7300 MTU2 channel 3's compare ISR
  (`0x20005b98`, GIC 154) runs every 250 µs, 4000 times a second. It is **not** the UI tick, though
  earlier notes treated the two as one. The ISR divides
  by 16: it calls `0x20062d74` on every second interrupt (2000/s), which runs its 1000/s, 500/s
  and 250/s stages in turn, the last being `0x200631ec`. That stage increments the UI counters
  (bytes from `0x203fc60f`), so the **UI tick** is every 4 ms, 250 a second, and a 125-tick hold
  is half a second. M.SCOPE's hold threshold is 125 UI ticks (0.5 s) where the Basic Manual says
  1 second; see the open points. On the IC-9700 the same ISR polls all the SSIF audio DMA channels; on
  the IC-705 the MTU2 ch4 ISR starts ADC conversions and, on every other tick, reads the
  quadrature encoders.

The reason for two (inferred from what each does) is that the scheduler's millisecond is too
coarse for audio DMA halves at 96 kHz or for an encoder turned quickly, and too costly to run
at 4 kHz. Putting the time-critical polling in a plain ISR keeps it off the kernel's path.

**Short waits** do not use either tick. The IC-7300's `ostm1_busywait_delay_us` compares
`us × 32` against OSTM1's free-running counter. The IC-7610's power-on debounce converts a
microsecond count into timer ticks in VFP arithmetic and compares OSTM1's counter in the same
way (90 ms for the power-on check).

In the IC-7610's standby the clocks stop, so neither tick runs. Only an external interrupt (IRQ6,
from the power-sequencing logic), NMI or the RTC can wake it; see [../links/front-panel.md](../links/front-panel.md).

## The tasks

### How the catalogue is made, and how to read it

[`tools/rtx_tasks.py`](../../tools/rtx_tasks.py) finds thread records two ways and reports the
union: every call of `osThreadCreate` (its first argument traced back to a literal), and every
16-byte record shaped like an `osThreadDef_t` that something in the image refers to (this finds
records started through wrappers and tables). The columns:

- **`tpriority`** is the value stored in the record; **kernel priority** is what RTX schedules by
  (higher runs first) and is the one to compare between radios. On the IC-7300 and IC-7610 the
  `osPriority` name is given too.
- **Stack** is the record's size; "(default)" means the record says 0 and RTX gives 800 bytes.
- **Record** is the `osThreadDef_t`'s run-time address.
- **Found by**: "call" from an `osThreadCreate` call site, "data table" from a reference in data,
  "RTX config" for RTX's timer thread.
- **Role**: the IC-7300's are jeskko's names and readings (confirmed by tracing). On the other
  radios "same entry code as the IC-7300's ..." means the entry function's first 48 bytes are
  identical once branch and literal offsets are masked (confirmed that the code is the same;
  inferred that it does the same job); other roles are **inferred** from the strings the thread's
  code reaches within three calls, and are only as good as that. Everything else is unknown.

There are more records than slots on the IC-9700 (57 for 55) and the IC-7300 (14 for 11), so not
every thread can run at once; on the IC-7300 the three "thread objects" are created on demand.
Instances are 1 in every record on every radio.

Regenerate (the images are the user's own decoded main bodies; see [the IC-7300 CI-V
page](../../ic7300/civ-commands.md) for how they are named):

```
python3 tools/rtx_tasks.py dump --radio ic9700 <dir>/1.50-E/main.bin --like ic7300=<dir7300>/1.42/main.bin
python3 tools/rtx_tasks.py history --radio ic9700 <dir>/*/main.bin --like ic7300=<dir7300>/1.42/main.bin --format csv
```

`--like` borrows the IC-7300's names for identical code. Over all 68 releases the script takes
about four minutes. It contains no firmware bytes.

### IC-7300 (1.42): 14 threads, 11 slots

| Entry | `tpriority` | Kernel priority | Stack (bytes) | Record | Found by | Role |
|---|---|---|---|---|---|---|
| `0x200b94e8` | 3 (Realtime) | 7 | 2048 | `0x203907c4` | call | `sys_monitor_task_entry`: started first, by `kernel_start`; turns on the MMU and caches (SVC 1), then loops over the active slot's resources |
| `0x2007eae8` | 2 (High) | 6 | 800 (default) | `0x20328ddc` | data table | thread object 1 of 3, started through the wrapper at `0x2007ea68`; the graphics middleware's resource handling (jeskko) |
| `0x2007ef5c` | 2 (High) | 6 | 6144 | `0x2019889c` | call | `ui_graphics_lifecycle_task`: EGL and OpenVG bring-up, then presents frames |
| `0x201871f0` | 2 (High) | 6 | 800 | `0x2033605c` | RTX config | `osTimerThread`: RTX's own timer thread |
| `0x2001745c` | 1 (AboveNormal) | 5 | 8192 | `0x2019891c` | call | `voice_recording_file_task`: voice recorder to `IC-7300\Voice` |
| `0x2007eb00` | 1 (AboveNormal) | 5 | 800 (default) | `0x20328dec` | data table | thread object 2 of 3, as above |
| `0x2007eb18` | 1 (AboveNormal) | 5 | 800 (default) | `0x20328dfc` | data table | thread object 3 of 3, as above |
| `0x200b9c00` | 1 (AboveNormal) | 5 | 6144 | `0x201988ac` | call | `sdcard_file_rpc_dispatch_task`: the SD file service |
| `0x20014384` | 0 (Normal) | 4 | 2048 | `0x201988fc` | call | `rtty_decode_log_poll_task`: RTTY decode log to the SD card |
| `0x20027528` | 0 (Normal) | 4 | 6144 | `0x201988bc` | call | `sd_menu_dispatch_task`: the SD menu's actions, including firmware update |
| `0x2006bb58` | 0 (Normal) | 4 | 2048 | `0x201988cc` | call | `voice_tx_memory_control_task`: TX voice memories, control side |
| `0x2006c2c4` | 0 (Normal) | 4 | 2048 | `0x201988dc` | call | `voice_tx_memory_stream_task`: TX voice memories, file reader |
| `0x200aa580` | -1 (BelowNormal) | 3 | 4096 | `0x2019890c` | call | `bmp_capture_task`: screen capture |
| `0x200095d8` | -2 (Low) | 2 | 1024 | `0x201988ec` | call | `spectrum_scope_fft_task`: the scope's FFT |

The 11 calls of `osThreadCreate` are jeskko's 11 `itron_act_tsk` call sites. Two of his catalogue's
rows were open and are now settled (confirmed, static):

- the thread `kernel_start` starts, with "descriptor `0x203907c4`, filled at run time", **is**
  `sys_monitor_task_entry`. `0x203907c4` is in the initialised-data region armcc copies at start-up,
  and its source in the image is `0x20361318`, the record jeskko had found for
  `sys_monitor_task_entry` but could not tie to a caller. The two rows are one thread;
- `first_task_entry` (`0x201871f0`) is RTX's `osTimerThread`: its record is the one inside RTX's
  configuration block, at `osPriorityHigh` (RTX's `OS_TIMERPRIO` 5 − 3) with an 800-byte stack;
- the "task started on demand" through `0x2007ea68` is three threads, each a record in a table at
  `0x203905d4` (24-byte objects: record, then the thread ID at +8, then a function and argument at
  +16 and +20). Their entries are three small trampolines that call the object's function, and the
  records ask for the default stack. jeskko's reading is that the graphics middleware uses them.

`ui_graphics_lifecycle_task`'s record, which jeskko left blank, is `osPriorityHigh` with 6 KB.

The pattern holds: anything that waits on the SD card or the graphics engine is a task, and
little else is. The radio's own work, including CI-V, the front panel, the DSP link and the
settings writer, runs in the main loop (`main_idle_loop`, and `main_operating_loop` once the
radio is on) as per-tick handlers. Which RTX thread runs that loop has not been named;
`sys_monitor_task_entry`, the first application thread, which ends in an endless loop, is the
natural candidate (inferred).

`cold_boot_hw_init`, which runs before the main loop, releases the front-panel MCU from reset,
brings up the DSP link and its identity queries, sets up the SSIF audio and DMA, runs the
EEPROM integrity checks that decide between a full and a partial reset (see
[settings-eeprom.md](settings-eeprom.md)), and starts the graphics and capture tasks.

### IC-9700 (E1.50): 57 threads, 55 slots

SQ6EMM's SYSINFO reports **31 of 55**: 55 is `os_maxtaskrun` exactly, so the second number is the
slot count and the first is presumably the threads alive at that moment.

| Entry | `tpriority` | Kernel priority | Stack (bytes) | Record | Found by | Role |
|---|---|---|---|---|---|---|
| `0x202e5f9c` | 251 | 252 | 800 | `0x20313834` | RTX config | `osTimerThread`: RTX's own timer thread |
| `0x201fcd88` | 250 | 251 | 1024 | `0x20308364` | call | network stack or service (inferred: in the network code block) |
| `0x20106e98` | 243 | 244 | 2048 | `0x20410a74` | call | **the main thread**: turns the MMU and caches on through SVC 1, installs the RTX tick and enters Icom's main loop `0x200843f4` (the firmware study, 01 §6, §8; confirmed (static)). This page called it a system monitor from its likeness to the IC-7300's `sys_monitor_task_entry` |
| `0x201fcca4` | 238 | 239 | 2048 | `0x20308384` | call | network stack or service (inferred: in the network code block) |
| `0x2011afc0` | 233 | 234 | 6144 | `0x20308374` | call | graphics set-up (inferred: reaches the EGL/OpenVG set-up and its error messages, as the IC-7300's `ui_graphics_lifecycle_task` does) |
| `0x201fc550` | 225 | 226 | 2048 | `0x20308394` | call | network stack or service (inferred: in the network code block; added in 1.40) |
| `0x201d9bcc` | 223 | 224 | 2048 | `0x203083a4` | call | network stack or service (inferred: in the network code block) |
| `0x201fa264` | 223 | 224 | 5120 | `0x203083e4` | call | network stack or service (inferred: in the network code block; reaches the NTP server names; added in 1.20) |
| `0x201fac28` | 223 | 224 | 5120 | `0x203083c4` | call | network stack or service (inferred: in the network code block) |
| `0x201fad70` | 223 | 224 | 5120 | `0x203083d4` | call | network stack or service (inferred: in the network code block; added in 1.20) |
| `0x201fd8f8` | 223 | 224 | 32768 | `0x203083b4` | call | network stack or service (inferred: in the network code block; reaches the NTP server names) |
| `0x201f91b8` | 213 | 214 | 8192 | `0x203083f4` | call | network stack or service (inferred: in the network code block) |
| `0x2020109c` | 203 | 204 | 8192 | `0x20308404` | call | network stack or service (inferred: in the network code block) |
| `0x20201890` | 198 | 199 | 8192 | `0x20308414` | call | network stack or service (inferred: in the network code block) |
| `0x202022cc` | 193 | 194 | 8192 | `0x20308424` | call | network stack or service (inferred: in the network code block) |
| `0x201fe194` | 188 | 189 | 8192 | `0x20308434` | call | network stack or service (inferred: in the network code block) |
| `0x201fe6ec` | 188 | 189 | 8192 | `0x20308444` | call | network stack or service (inferred: in the network code block) |
| `0x20200740` | 183 | 184 | 8192 | `0x20308454` | call | network stack or service (inferred: in the network code block) |
| `0x20200900` | 183 | 184 | 8192 | `0x20308464` | call | network stack or service (inferred: in the network code block) |
| `0x20202738` | 183 | 184 | 8192 | `0x20308474` | call | network stack or service (inferred: in the network code block) |
| `0x20202ab4` | 183 | 184 | 8192 | `0x20308484` | call | network stack or service (inferred: in the network code block) |
| `0x2023c2a4` | 173 | 174 | 2048 | `0x20308554` | call | D-STAR network (inferred: builds DSVT gateway packets) |
| `0x2023c690` | 173 | 174 | 2048 | `0x20308564` | call | D-STAR network (inferred: builds DSVT gateway packets) |
| `0x2023c7c0` | 173 | 174 | 2048 | `0x20308574` | call | D-STAR network (inferred: builds DSVT gateway packets) |
| `0x2023c7f0` | 173 | 174 | 2048 | `0x20308584` | call | D-STAR network (inferred: builds DSVT gateway packets) |
| `0x2023c828` | 173 | 174 | 2048 | `0x20308594` | call | D-STAR network (inferred: builds DSVT gateway packets) |
| `0x2023c858` | 173 | 174 | 2048 | `0x203085a4` | call | D-STAR network (inferred: builds DSVT gateway packets) |
| `0x2023c8d4` | 173 | 174 | 2048 | `0x203085b4` | call | D-STAR network (inferred: builds DSVT gateway packets) |
| `0x2023c904` | 173 | 174 | 2048 | `0x20308624` | call | D-STAR network (inferred: DSVT packets); added in 1.40 |
| `0x2023c934` | 173 | 174 | 2048 | `0x203085c4` | call | D-STAR network (inferred: builds DSVT gateway packets) |
| `0x2023c9bc` | 173 | 174 | 2048 | `0x203085d4` | call | D-STAR network (inferred: builds DSVT gateway packets) |
| `0x202475b0` | 173 | 174 | 2048 | `0x20308604` | call | D-STAR network (inferred: DSVT packets); added in 1.40 |
| `0x20247a98` | 173 | 174 | 2048 | `0x20308614` | call | D-STAR network (inferred: DSVT packets); added in 1.40 |
| `0x202480b0` | 173 | 174 | 2048 | `0x20308634` | call | D-STAR network (inferred: DSVT packets); added in 1.40 |
| `0x20246108` | 168 | 169 | 2048 | `0x203085e4` | call | repeater-list download over HTTP (inferred: reaches a `GET /repeater.json` request); added in 1.40 |
| `0x20246b54` | 168 | 169 | 2048 | `0x203085f4` | call | unknown; added in 1.40, alongside the above |
| `0x2022f75c` | 163 | 164 | 2048 | `0x20308494` | call | D-STAR call-sign and repeater handling (inferred) |
| `0x20064e44` | 153 | 154 | 1024 | `0x203084a4` | call | D-STAR position data (inferred: reaches NMEA sentence-list code) |
| `0x20064e84` | 153 | 154 | 1024 | `0x203084b4` | call | D-STAR call-sign and repeater handling (inferred) |
| `0x20036c18` | 143 | 144 | 8192 | `0x203084c4` | call | DV picture, transmit side (inferred: reaches the "TX Picture History" code); it runs as a message-queue server on queue `0x20410134` (10 entries, static) |
| `0x201d5b6c` | 123 | 124 | 6144 | `0x203084d4` | call | SD file service (same entry code as the IC-7300's `sdcard_file_rpc_dispatch_task`) |
| `0x200f8af4` | 118 | 119 | 2048 | `0x20308504` | call | voice recorder / TX voice memory, as above |
| `0x200f9fe4` | 118 | 119 | 2048 | `0x203084e4` | call | voice recorder / TX voice memory, one of four (inferred: reaches the `IC-9700\VoiceTx` and WAV-header code) |
| `0x200fa1a0` | 118 | 119 | 2048 | `0x203084f4` | call | voice recorder / TX voice memory, as above |
| `0x200faba4` | 118 | 119 | 2048 | `0x20308514` | call | voice recorder / TX voice memory, as above |
| `0x20061eec` | 113 | 114 | 6144 | `0x20308524` | call | unknown |
| `0x200328a4` | 108 | 109 | 2048 | `0x20308534` | call | RTTY decode log (inferred: reaches the RTTY decode-monitor `.txt`/`.htm` writer) |
| `0x201f9a04` | 103 | 104 | 5120 | `0x20308544` | call | network stack or service (inferred: in the network code block) |
| `0x2011241c` | 53 | 54 | 4096 | `0x20308644` | call | screen capture (same entry code as the IC-7300's `bmp_capture_task`; reaches the PNG writer) |
| `0x2024b388` | 53 | 54 | 6144 | `0x20308674` | call | DV picture, receive side (inferred: "RX Picture History"); added in 1.20 |
| `0x2024b7dc` | 53 | 54 | 6144 | `0x20308684` | call | DV picture, as above; added in 1.20 |
| `0x2024c6d4` | 53 | 54 | 8192 | `0x20308694` | call | DV picture, receive side, as above; added in 1.20 |
| `0x200568b8` | 43 | 44 | 1024 | `0x20308654` | call | unknown |
| `0x201fc8c0` | 42 | 43 | 1024 | `0x20308664` | call | network stack or service (inferred: in the network code block) |
| `0x20181974` | 23 | 24 | 800 (default) | `0x203b6ff0` | data table | thread object 1 of 3 (same code as the IC-7300's three) |
| `0x2018198c` | 22 | 23 | 800 (default) | `0x203b7000` | data table | thread object 2 of 3 |
| `0x201819a4` | 22 | 23 | 800 (default) | `0x203b7010` | data table | thread object 3 of 3 |

In outline: the system monitor and RTX's timer at the top; the graphics thread; then a block of
20 network threads (kernel priorities 43–251, mostly 8 KB stacks) and 13 D-STAR gateway
threads (174); the SD file service at 124, the recorder and voice-memory threads at 119, and the
screen capture and DV picture threads near the bottom (54). The three thread objects run lowest.
Tasks met earlier while tracing the audio path, the "recorder task" `0x200f5284` that drains the
SSIF1 receive queue and `0x200f56f0` that fills the SSIF3 transmit queue, are not thread entries;
they are functions in the same region of code as the four recorder and voice-memory threads (`0x200f8af4`–`0x200faba4`),
which presumably call them (inferred). Key handling, including the timing of holds, runs in the
main loop.

### IC-705 (E1.40): 56 threads, 56 slots

SYSINFO reports **25 of 56**, and 56 is `os_maxtaskrun`. 30 of the 56 entries have code identical
to an IC-9700 thread's: the network, D-STAR, recorder and picture threads are shared.

| Entry | `tpriority` | Kernel priority | Stack (bytes) | Record | Found by | Role |
|---|---|---|---|---|---|---|
| `0x2008f5c4` | 248 | 249 | 512 | `0x2030055c` | call | unknown; started by a tail call, not a BL; reaches the DSP and front-panel version strings |
| `0x201256e0` | 243 | 244 | 4096 | `0x20380c18` | call | system monitor, started by `kernel_start` (same entry code as the IC-7300's) |
| `0x202d4b48` | 239 | 240 | 800 | `0x2030c264` | RTX config | `osTimerThread`: RTX's own timer thread |
| `0x2024e2bc` | 238 | 239 | 2048 | `0x2033d8e8` | call | WLAN (TI SimpleLink host driver), inferred |
| `0x2013d648` | 237 | 238 | 5120 | `0x2030056c` | call | graphics set-up (inferred: EGL/OpenVG set-up and its error messages) |
| `0x2024e2c0` | 229 | 230 | 2048 | `0x2033d8d8` | call | WLAN (SimpleLink), inferred |
| `0x202500a8` | 228 | 229 | 2048 | `0x2033d910` | call | the WLAN manager (inferred: reaches `Network_IF_ConnectAP`; the task in the emulator's Save Setting hang) |
| `0x20250d80` | 226 | 227 | 2048 | `0x2033d940` | call | WLAN (inferred); added in 1.11 |
| `0x201f45b8` | 225 | 226 | 2048 | `0x2030057c` | call | network stack or service (inferred: in the network code block; added in 1.30) |
| `0x201f3698` | 223 | 224 | 2048 | `0x203005ac` | call | network stack or service (inferred: in the network code block) |
| `0x201f3ff0` | 223 | 224 | 2048 | `0x2030059c` | call | network stack or service (inferred: in the network code block) |
| `0x201f54a0` | 223 | 224 | 3072 | `0x2030058c` | call | network stack or service (inferred: in the network code block; reaches the NTP server names) |
| `0x201f2f2c` | 213 | 214 | 2048 | `0x203005bc` | call | network stack or service (inferred: in the network code block) |
| `0x201f8cf8` | 203 | 204 | 2048 | `0x203005cc` | call | network stack or service (inferred: in the network code block) |
| `0x201f950c` | 198 | 199 | 3072 | `0x203005dc` | call | network stack or service (inferred: in the network code block) |
| `0x201f9eac` | 193 | 194 | 2048 | `0x203005ec` | call | network stack or service (inferred: in the network code block) |
| `0x201f5d4c` | 188 | 189 | 4096 | `0x203005fc` | call | network stack or service (inferred: in the network code block) |
| `0x201f62bc` | 188 | 189 | 2048 | `0x2030060c` | call | network stack or service (inferred: in the network code block) |
| `0x201f8344` | 183 | 184 | 5120 | `0x2030061c` | call | network stack or service (inferred: in the network code block) |
| `0x201f851c` | 183 | 184 | 2048 | `0x2030062c` | call | network stack or service (inferred: in the network code block) |
| `0x201fa334` | 183 | 184 | 6144 | `0x2030063c` | call | network stack or service (inferred: in the network code block) |
| `0x201fa6c8` | 183 | 184 | 4096 | `0x2030064c` | call | network stack or service (inferred: in the network code block) |
| `0x2022c6fc` | 173 | 174 | 2048 | `0x2030070c` | call | D-STAR network (inferred: DSVT packets) |
| `0x2022cad4` | 173 | 174 | 1024 | `0x2030071c` | call | D-STAR network (inferred: DSVT packets) |
| `0x2022cc04` | 173 | 174 | 2048 | `0x2030072c` | call | D-STAR network (inferred: DSVT packets) |
| `0x2022cc34` | 173 | 174 | 2048 | `0x2030073c` | call | D-STAR network (inferred: DSVT packets) |
| `0x2022cc6c` | 173 | 174 | 2048 | `0x2030074c` | call | D-STAR network (inferred: DSVT packets) |
| `0x2022cc9c` | 173 | 174 | 2048 | `0x2030075c` | call | D-STAR network (inferred: DSVT packets) |
| `0x2022cd18` | 173 | 174 | 512 | `0x2030076c` | call | D-STAR network (inferred: DSVT packets) |
| `0x2022cd48` | 173 | 174 | 512 | `0x203007dc` | call | D-STAR network (inferred: DSVT packets); added in 1.30 |
| `0x2022cd78` | 173 | 174 | 512 | `0x2030077c` | call | D-STAR network (inferred: DSVT packets) |
| `0x2022ce00` | 173 | 174 | 2048 | `0x2030078c` | call | D-STAR network (inferred: DSVT packets) |
| `0x202378a0` | 173 | 174 | 1024 | `0x203007bc` | call | D-STAR network (inferred: DSVT packets); added in 1.30 |
| `0x20237d64` | 173 | 174 | 1024 | `0x203007cc` | call | D-STAR network (inferred: DSVT packets); added in 1.30 |
| `0x2023836c` | 173 | 174 | 1024 | `0x203007ec` | call | D-STAR network (inferred: DSVT packets); added in 1.30 |
| `0x202363f0` | 168 | 169 | 1024 | `0x2030079c` | call | repeater-list download over HTTP (inferred: reaches a `GET /repeater.json` request); added in 1.32 |
| `0x20236e30` | 168 | 169 | 1024 | `0x203007ac` | call | unknown; added in 1.32, alongside the above |
| `0x2021fda4` | 163 | 164 | 1024 | `0x2030065c` | call | D-STAR call-sign, repeater or position handling (inferred) |
| `0x20074b10` | 153 | 154 | 1024 | `0x2030066c` | call | D-STAR call-sign, repeater or position handling (inferred) |
| `0x20074b50` | 153 | 154 | 1024 | `0x2030067c` | call | D-STAR call-sign, repeater or position handling (inferred) |
| `0x200418fc` | 143 | 144 | 3072 | `0x2030068c` | call | DV picture, transmit side (inferred) |
| `0x201ef744` | 123 | 124 | 6144 | `0x2030069c` | call | SD file service (same entry code as the IC-7300's) |
| `0x201136cc` | 118 | 119 | 2048 | `0x203006cc` | call | voice recorder / TX voice memory, one of four (inferred: `IC-705\VoiceTx`, WAV headers) |
| `0x20114bc0` | 118 | 119 | 2048 | `0x203006ac` | call | voice recorder / TX voice memory, one of four (inferred: `IC-705\VoiceTx`, WAV headers) |
| `0x20114d7c` | 118 | 119 | 2048 | `0x203006bc` | call | voice recorder / TX voice memory, one of four (inferred: `IC-705\VoiceTx`, WAV headers) |
| `0x201155d4` | 118 | 119 | 1024 | `0x203006dc` | call | voice recorder / TX voice memory, one of four (inferred: `IC-705\VoiceTx`, WAV headers) |
| `0x20071bd0` | 113 | 114 | 6144 | `0x203006ec` | call | unknown |
| `0x2003d618` | 108 | 109 | 2048 | `0x203006fc` | call | RTTY decode log (inferred, as on the IC-9700) |
| `0x20131ac0` | 53 | 54 | 4096 | `0x203007fc` | call | screen capture (same entry code as the IC-7300's `bmp_capture_task`) |
| `0x2023b5ec` | 53 | 54 | 4096 | `0x2030081c` | call | DV picture, receive side (inferred) |
| `0x2023ba40` | 53 | 54 | 5120 | `0x2030082c` | call | DV picture (inferred) |
| `0x2023c91c` | 53 | 54 | 4096 | `0x2030083c` | call | DV picture, receive side (inferred) |
| `0x20063eb0` | 43 | 44 | 1024 | `0x2030080c` | call | unknown |
| `0x2019b544` | 23 | 24 | 800 (default) | `0x2032be3c` | data table | thread object 1 of 3 (same code as the IC-7300's three) |
| `0x2019b55c` | 22 | 23 | 800 (default) | `0x2032be4c` | data table | thread object 2 of 3 |
| `0x2019b574` | 22 | 23 | 800 (default) | `0x2032be5c` | data table | thread object 3 of 3 |

The WLAN manager hands commands one at a time to TI's SimpleLink host driver through a mailbox at
`0x206ba8e4` and waits for each to clear. That arrangement explains an emulator hang: Save Setting
waits in the main task until the WLAN manager is idle, and with no CC3120 model the manager never
finished its start command. Its four records sit apart from the others (`0x2033d8d8`–`0x2033d940`),
in the SimpleLink code's own data. One more thread is created with a record built on the stack at
run time (`0x20243fc4`, in the network code); the script reports that call site as unresolved and
it is not in the table. `0x2008f5c4` is started by a tail call (`b` through armcc's ARM-to-Thumb
veneer) rather than a `bl`.

### IC-7610 (1.45): 42 threads, 43 slots

| Entry | `tpriority` | Kernel priority | Stack (bytes) | Record | Found by | Role |
|---|---|---|---|---|---|---|
| `0x200abb8c` | 3 (Realtime) | 7 | 2048 | `0x2020076c` | call | system monitor, started by `kernel_start` (same entry code as the IC-7300's) |
| `0x200cf218` | 2 (High) | 6 | 3072 | `0x201275c8` | data table | worker 1 of 12: a one-instruction stub into one shared function (`0x200cf36c`), started from a table by the wrapper at `0x200cf528`; unknown |
| `0x200cf21c` | 2 (High) | 6 | 3072 | `0x201275d8` | data table | worker 2 of 12: a one-instruction stub into one shared function (`0x200cf36c`), started from a table by the wrapper at `0x200cf528`; unknown |
| `0x20111aa4` | 2 (High) | 6 | 800 | `0x2012fea0` | RTX config | `osTimerThread`: RTX's own timer thread |
| `0x20023bcc` | 1 (AboveNormal) | 5 | 8192 | `0x201274a8` | call | unknown |
| `0x200ac338` | 1 (AboveNormal) | 5 | 6144 | `0x20127408` | call | unknown |
| `0x200ac598` | 1 (AboveNormal) | 5 | 6144 | `0x20127418` | call | unknown |
| `0x200cf220` | 1 (AboveNormal) | 5 | 2048 | `0x201275e8` | data table | worker 3 of 12: a one-instruction stub into one shared function (`0x200cf36c`), started from a table by the wrapper at `0x200cf528`; unknown |
| `0x200cf224` | 1 (AboveNormal) | 5 | 1024 | `0x201275f8` | data table | worker 4 of 12: a one-instruction stub into one shared function (`0x200cf36c`), started from a table by the wrapper at `0x200cf528`; unknown |
| `0x200f5cb4` | 1 (AboveNormal) | 5 | 2048 | `0x201274c8` | call | network stack or service (inferred: in the same code block and library as the above) |
| `0x2001ea34` | 0 (Normal) | 4 | 2048 | `0x20127468` | call | RTTY/PSK decode log (same entry code as the IC-7300's `rtty_decode_log_poll_task`) |
| `0x20040ac4` | 0 (Normal) | 4 | 6144 | `0x20127428` | call | unknown |
| `0x20097b88` | 0 (Normal) | 4 | 2048 | `0x20127438` | call | TX voice memories, control side (same entry code as the IC-7300's `voice_tx_memory_control_task`) |
| `0x2009831c` | 0 (Normal) | 4 | 2048 | `0x20127448` | call | TX voice memories, file reader (inferred: created with the one above, as on the IC-7300) |
| `0x200cf228` | 0 (Normal) | 4 | 2048 | `0x20127608` | data table | worker 5 of 12: a one-instruction stub into one shared function (`0x200cf36c`), started from a table by the wrapper at `0x200cf528`; unknown |
| `0x200f5ba8` | 0 (Normal) | 4 | 1024 | `0x201274b8` | call | network stack or service (inferred: in the same code block and library as the above) |
| `0x200f6118` | 0 (Normal) | 4 | 2048 | `0x201274d8` | call | network stack or service (same entry code as an IC-9700 network task) |
| `0x200f6670` | 0 (Normal) | 4 | 8192 | `0x201274e8` | call | network stack or service (same entry code as an IC-9700 network task) |
| `0x200f70fc` | 0 (Normal) | 4 | 32768 | `0x201274f8` | call | network stack or service (same entry code as an IC-9700 network task) |
| `0x2000d394` | -1 (BelowNormal) | 3 | 4096 | `0x20127478` | call | unknown |
| `0x2000d760` | -1 (BelowNormal) | 3 | 4096 | `0x20127488` | call | unknown |
| `0x2001cb54` | -1 (BelowNormal) | 3 | 4096 | `0x20127498` | call | unknown |
| `0x200f7b84` | -1 (BelowNormal) | 3 | 8192 | `0x20127508` | call | network stack or service (same entry code as an IC-9700 network task) |
| `0x200f8808` | -1 (BelowNormal) | 3 | 8192 | `0x20127548` | call | network stack or service (inferred: in the same code block and library as the above) |
| `0x200f8d64` | -1 (BelowNormal) | 3 | 8192 | `0x20127558` | call | network stack or service (inferred: in the same code block and library as the above) |
| `0x200fa88c` | -1 (BelowNormal) | 3 | 8192 | `0x20127528` | call | network stack or service (same entry code as an IC-9700 network task) |
| `0x200faa68` | -1 (BelowNormal) | 3 | 8192 | `0x20127538` | call | network stack or service (same entry code as an IC-9700 network task) |
| `0x200facd4` | -1 (BelowNormal) | 3 | 8192 | `0x20127568` | call | network stack or service (same entry code as an IC-9700 network task) |
| `0x200fb044` | -1 (BelowNormal) | 3 | 8192 | `0x20127578` | call | network stack or service (inferred: in the same code block and library as the above) |
| `0x200fbc6c` | -1 (BelowNormal) | 3 | 8192 | `0x20127518` | call | network stack or service (same entry code as an IC-9700 network task) |
| `0x200fc698` | -1 (BelowNormal) | 3 | 8192 | `0x20127588` | call | network stack or service (same entry code as an IC-9700 network task) |
| `0x200fd81c` | -1 (BelowNormal) | 3 | 5120 | `0x201275b8` | call | the consumer of FmUpdTSv's connections: a TCP status/handshake service, not an update path (**confirmed (static)**, [update-mechanism.md](update-mechanism.md)) |
| `0x200fe034` | -1 (BelowNormal) | 3 | 5120 | `0x201275a8` | call | "FmUpdTSv", a generic TCP accept loop posting each connection to queue `0x202013d4` (**confirmed (static)**, same page) |
| `0x20036fc8` | -2 (Low) | 2 | 1024 | `0x20127458` | call | unknown |
| `0x200cf22c` | -2 (Low) | 2 | 1024 | `0x20127618` | data table | worker 6 of 12: a one-instruction stub into one shared function (`0x200cf36c`), started from a table by the wrapper at `0x200cf528`; unknown |
| `0x200cf230` | -2 (Low) | 2 | 4096 | `0x20127628` | data table | worker 7 of 12: a one-instruction stub into one shared function (`0x200cf36c`), started from a table by the wrapper at `0x200cf528`; unknown |
| `0x200cf234` | -2 (Low) | 2 | 2048 | `0x20127638` | data table | worker 8 of 12: a one-instruction stub into one shared function (`0x200cf36c`), started from a table by the wrapper at `0x200cf528`; unknown |
| `0x200cf238` | -2 (Low) | 2 | 2048 | `0x20127648` | data table | worker 9 of 12: a one-instruction stub into one shared function (`0x200cf36c`), started from a table by the wrapper at `0x200cf528`; unknown |
| `0x200cf23c` | -2 (Low) | 2 | 9216 | `0x20127658` | data table | worker 10 of 12: a one-instruction stub into one shared function (`0x200cf36c`), started from a table by the wrapper at `0x200cf528`; unknown |
| `0x200cf240` | -2 (Low) | 2 | 8192 | `0x20127668` | data table | worker 11 of 12: a one-instruction stub into one shared function (`0x200cf36c`), started from a table by the wrapper at `0x200cf528`; unknown |
| `0x200cf244` | -2 (Low) | 2 | 8192 | `0x20127678` | data table | worker 12 of 12: a one-instruction stub into one shared function (`0x200cf36c`), started from a table by the wrapper at `0x200cf528`; unknown |
| `0x200f5c64` | -3 (Idle) | 1 | 1024 | `0x20127598` | call | network stack or service (same entry code as an IC-9700 network task) |

The IC-7610 keeps RTX's seven priorities, as the IC-7300 does, but carries the LAN radios'
network stack: 11 entries have code identical to IC-9700 threads, and the network threads sit
together at `0x200f5ba8`–`0x200fe034`. Twelve threads are started from a table by one wrapper and
all enter one function through one-instruction stubs; what they do is not known. Four other
threads have the priority and stack of an IC-7300 SD or recording thread (`0x200ac338`,
`0x200ac598`: 1, 6 KB, like the SD file service; `0x20023bcc`: 1, 8 KB, like the voice recorder;
`0x20040ac4`: 0, 6 KB, like the SD menu) but different code; that is suggestive, nothing more.
The emulator shows app-main (`0x20046170`) called on every tick from the main loop at
`0x2005d60c`, and the work under it is one synchronous call chain, not separate tasks. That
chain does not draw the screen: its DMAC ch6 copy into CS3 is the 30-second audio recorder, and
the display is drawn by the other RZ/A1H, the Sub CPU (IC6001), from its own image
([../../ic7610/firmware.md](../../ic7610/firmware.md)). Between ticks the CPU
sleeps in the RTOS idle loop (`WFE` at `0x200aba40`). The image also contains a text console and a
"debug command" shell (`0x20142xxx`, with the string "for debug command"); what reaches it on a
real radio is not known.

### How the catalogues change across releases

From `history` over every release held. A thread is followed by its entry code, so a moved
address is the same thread; no thread on any radio changes its stack size between releases.

- **IC-7300, 1.11 to 1.42:** the same 14 threads, priorities and stacks in all ten releases;
  11 slots throughout.
- **IC-9700:** J1.02 to 1.13 have 47 records and 45 slots. **1.20** adds five (two network
  threads at 224 with 5 KB, and three DV picture receive threads at 54): 52 and 50. **J1.40**
  adds seven (a network thread at 226, four D-STAR gateway threads at 174, the repeater-list
  downloader and its partner at 169): 59 and 57. **1.50** removes two network threads with 32 KB
  stacks (kernel priority 224) that had been there since J1.02: 57 and 55. The timer thread's
  priority changes at **1.32**, as described above. E and J builds of one version have the same
  threads.
- **IC-705:** J1.08 to E/J1.10 have 48 records and 49 slots; **1.11** adds a WLAN thread (227):
  49 and 50; **1.30** adds five (a network thread at 226 and four D-STAR gateway threads): 54 and
  54; **1.32** adds the repeater-list downloader and its partner (169): 56 and 56.
- **IC-7610:** 1.30 has 44 records and 45 slots; **1.44** removes two threads with 32 KB stacks
  (`osPriorityBelowNormal`) in the network block, leaving 42 and 43; 1.45 is unchanged. The
  IC-9700 dropped two 32 KB network threads in the same way at 1.50 (the code is not identical,
  so the match is inferred).

Icom sets the slot count to fit the records each release, give or take two.

## How tasks talk to each other

The IC-7300 is the only radio traced in depth. What it uses:

| Mechanism | Where it is used | Notes |
|---|---|---|
| Message queues created at start-up (`osMessageCreate`-shaped calls) | the graphics task's two buffers (handles at `0x20390634`); the SD menu task | static descriptors, no general heap |
| Signal or event-flag waits (`rtos_wait_flag`) | the graphics task waits for the OpenVG completion ISR | see the hazard below |
| A fixed-address command block | `sd_menu_dispatch_task`: the case number at `+0x44` of `0x2039011c`, its queue handle at `+0x40` | callers take a byte-flag lock, write the case, signal, then poll `+0x44` (0 done, −1 error); 28 small wrappers do this |
| The file RPC ring | `file_rpc_post_command`, used by the recording, voice-memory, RTTY-log and update code | the wait for completion is unbounded; a full ring returns 2, which no request matches, and the caller waits for ever |
| Flags in shared RAM, polled from the main loop | the CI-V reply: a handler stages the reply in `rxbuf`, sets a ready flag, and `civ_tx_pump` sends it on its next pass | see [../civ/civ-engine.md](../civ/civ-engine.md) |
| Interrupt masking as a critical section | `civ_tx_pump` masks the SCIF0 interrupts; the RTTY log's staging field is moved with interrupts off | |

Two hazards follow from this design, and both have bitten.

- **A task blocked on an interrupt blocks start-up.** The IC-7300 emulator for weeks never
  reached `main_idle_loop`. The cause was that nothing raised the OpenVG engine's completion
  interrupt (GIC 130–133). `ui_graphics_lifecycle_task` waited for it for ever, and the start-up
  sequence stopped one call short of the main loop. A small OpenVG model fixed it.
- **The SD services assume a responsive card task.** Code added to the main loop that calls the
  file RPC and meets a full ring freezes the whole UI, not just itself. The homebrew SDK's
  notes carry this warning.

On the other radios: the IC-9700's audio uses fixed queues between the tick-polled DMA handlers
and the tasks above; the IC-705's WLAN manager uses a mailbox and a busy byte (`0x20380afa`);
the IC-7610 has an 8-byte-slot queue at `0x20711350` (capacity 64) whose overflow calls a panic
stub (`0x200abaa0`, an endless loop), seen in the emulator when an interrupt producer outran its
consumer. That queue is RTX's own `os_fifo`, through which interrupt handlers pass `isr_`
requests to the kernel (inferred, strongly): the IC-7610 is the one radio configured for 64 entries
rather than 16, `os_fifo` is `2 × 64 + 1` words, and `0x20711350` plus those 516 bytes is
exactly `os_active_TCB` (`0x20711554`), which RTX declares next. The panic stub would then be
`os_error` reporting `OS_ERR_FIFO_OVF`: in the emulator, some interrupt was signalling the
kernel faster than it could drain the requests.

Links to other processors are covered on their own pages: the DSPs in
[../links/dsp-protocol.md](../links/dsp-protocol.md), the FPGAs in
[../links/fpga-link.md](../links/fpga-link.md), the front panels in [../links/front-panel.md](../links/front-panel.md) (which also records why
the IC-7610's SCIF3, once read as an internal CI-V feed, is its [REMOTE] port).

## Interrupts

All four use the RZ/A1H's ARM GIC. An external pin interrupt IRQ*n* is GIC ID 32 + *n*,
confirmed against the hardware manual's interrupt table on the IC-7300. Many peripherals that
could interrupt are instead polled, from the fast tick or the main loop.

| GIC ID | IC-7300 | IC-9700 | IC-705 |
|---|---|---|---|
| 32–39 (IRQ0–7) | IRQ1 RTC (P1_1, configured but no handler found), IRQ3 CI-V busy (P7_11), IRQ6 supply detector PDV (P1_6, IC361), IRQ7 power key (P1_7) | IRQ4 RTC 1 Hz, IRQ5 power key (GIC 37, P1_5) | IRQ0 RTC update interrupt (P8_2, falling edge) |
| 42 | | DMAINT1, scope DMA complete (ISR `0x20103098`) | |
| 75–97 | VDC5 frame timing | | |
| 130–133 | OpenVG engine completion | | |
| 134 | OSTM0, the RTX tick | | |
| 146 | MTU2 ch1 TGI1A, the RTTY bit sampler | | |
| 154 | MTU2 ch3, the 250 µs tick | MTU2 ch3 tick (ISR `0x20005c74`) | |
| 221–223 | SCIF0 (CI-V), masked by `civ_tx_pump` | | |
| 271 | | RSPI0 receive, the DV DSP link (ISR `0x2020bd40`) | |
| 277 | RSPI2 receive, the scope FPGA | | |
| 283 | | | RSPI4 receive, the IF-DSP boot stream |
| 302–304 | SDHI0 | | |
| 445 | | | the CC3120's host interrupt (edge; pin not known) |
| 521 | | | the P7_6 pin interrupt, IF-DSP boot pacing (handler `0x2011d35c`) |

The IC-7610 has two RZ/A1H CPUs, each with its own GIC. What is placed so far (corrected
25 Dec 2026: this page said only IRQ6 was mapped, and called it a power-sequencer signal; it is
the POWER key, see [../hardware/rza1h.md](../hardware/rza1h.md)):

| GIC ID | IC-7610 main CPU | IC-7610 display CPU |
|---|---|---|
| 38 (IRQ6) | the POWER key `PWRK` (P1_6), qualified for 90 ms | |
| 41 | | DMAINT0, the end of the latch-bus DMA (handler `0x2005f7ec`) |
| 42, 43, 280 | the scope read over RSPI3 | |
| 134 | OSTM0, the RTX tick | |
| 154 | MTU2 local frame tick | MTU2 local tick, the redraw wake |
| 159 | MTU2 ch4 TGI4A, the RF-FPGA reply timeout (handler `0x2009f708`) | |
| 161 | MTU2 ch4 TGI4C, the RF-FPGA reply collect at count + `0x200` (handler `0x2009f1d4`, which also sends queued writes) | |
| 170 | | **ADI**, the ADC's scan-end interrupt: ISR `0x2005e724`, priority 16, registered by `0x2005e814`; the scan feeds the eight values the main CPU reads at `CS2+0x68…+0x76` |
| 351–353 | the front-panel SCI (ERI, RXI, TXI) | |
| 359 | ETHER | |
| 497 | | the main CPU's frame-request notify: handler `0x2000b504` snapshots `CS2+0x4c`, clears `+0x4d` and, for command 1, posts control signal 2 (**confirmed (emulator)**; how the main CPU's `+0x2002` bit 14 reaches this input on the radio, presumably through IC5001, **inferred**; [../../ic7610/emulator.md](../../ic7610/emulator.md)) |

(**confirmed (static)** unless marked; the display CPU's entries from the display CPU's firmware, version
1.45, GIC 170 also from its registration in an emulator run; GIC 159 and 161 from the reply read
`0x2009db94`, [../../ic7610/firmware-implementation.md](../../ic7610/firmware-implementation.md#rf-command-words-over-scif1); details on
[../../ic7610/hardware-reference.md](../../ic7610/hardware-reference.md#4-the-rf-path-in-hardware-terms).)
The main CPU also has an IRQ-to-SVC mode switch at `0x200051c4`. The IC-9700's firmware enables IDs up to 607 at start-up, beyond the
586 the RZ/A1H manual lists; the emulator's GIC had to be enlarged to accept the writes.

`sys_monitor_task_entry` on the IC-7300 registers two handlers, named after IDs 0 and 86, that
perform full context switches. ID 0 is a GIC software-generated interrupt, which is how a
Cortex-A RTOS requests a deferred task switch from an ISR (inferred); ID 86 has not been placed.

## Disagreements and open points

- **FreeRTOS or RTX (resolved).** jeskko's notes concluded FreeRTOS from a comparison with
  Renesas's RZ/A1H FreeRTOS package, and said Icom had added user-mode tasks and per-task ASIDs
  to it. The SVC handler is RTX's on all four radios, the RTX 4.74 version words are in every
  image, and the licence notices say RTX. The FreeRTOS section is kept in his notes, marked
  superseded. The homebrew SDK's notes have since been recast in RTX terms from the disassembly
  (icom-emu `sdk/`, commit `dbc5900`). See [boot-chain.md](boot-chain.md) and
  [../modding/homebrew-sdk.md](../modding/homebrew-sdk.md). VK3TR's HB-7300 (pushed 20 Nov 2026)
  still gives the IC-7300's kernel as FreeRTOS (Renesas's RZ/A1H port with changes by Icom), taken
  from jeskko's earlier note, in its `README.md` and `docs/IC-7300_firmware_analysis.md` (§1,
  §6); the README's own summary table still says µITRON-like, the reading FreeRTOS replaced
  there. Both are **superseded** by the RTX 4.74 identification above.
- **The CMSIS-RTOS reading of the descriptors (resolved, except `0x82`).** `osThreadDef_t` and
  `osPriority` are confirmed from `osThreadCreate` (icom-emu `notes/kernel-rtos.md`, commit
  `dbc5900`) and now from RTX's own timer record in the configuration block. `0x82` as
  `osErrorISR` is still **inferred**, and the other wrappers have not been renamed against RTX's
  sources.
- **The IC-7610: "a different RTOS" (resolved: no).** The CI-V reference study says the IC-7610
  runs a different RTOS from the IC-9700 and IC-705, because its manifest version string is empty,
  its kernel-call convention differs and it has no Thumb switch tables. Its kernel is the same RTX
  4.74 with the same SVC handler and configuration layout; it keeps RTX's −3..+3 priorities
  where the IC-9700 and IC-705 use Icom's byte scheme, which is one real difference in how
  threads are created. The other observations are about the application code and its compiler
  settings, not the kernel. The note in [../civ/civ-engine.md](../civ/civ-engine.md) can be read
  in that light.
- **IC-7610: RTX or RTX5 (resolved: RTX 4.74).** The 7610 emulation note annotates a one-tick wait
  at `0x2008e1a8` as "RTX5 osDelay-style, via SVC". The image carries `osCMSIS_RTX` = 4.74 and
  RTX 4's configuration block; the annotation describes the call's shape only.
- **The IC-7300 catalogue: 13 tasks or 14 (resolved).** jeskko's catalogue has 13 rows: two of
  them are the same thread (`kernel_start`'s "unidentified" record `0x203907c4` is the run-time
  copy of `sys_monitor_task_entry`'s `0x20361318`), and one row, the on-demand task through
  `0x2007ea68`, is three threads. That makes 14 thread records, of which at most 11 can exist at
  once. The "13 boot-time activations" this page used to give is replaced.
- **The stack check: an Icom change or RTX's configuration (resolved).** The icom-emu notes
  describe the empty `rt_stk_check` as "compiled out". It is RTX's own stub for
  `OS_STKCHECK` = 0, which `os_stackinfo` shows on all four radios: a configuration choice, not a
  modification. The consequence (no overflow detection) is the same.
- **The IC-9700's audio "tasks" (corrected).** The audio-path note calls `0x200f5284` the
  "recorder task" and has `0x200f56f0` "filled by task". Neither is a thread's entry point in
  E1.50; both are presumably called from the recorder and voice-memory threads (inferred).
- **SYSINFO's numbers (resolved in part).** The second figure of "31/55" and "25/56" equals
  `os_maxtaskrun` in the current IC-9700 and IC-705 releases, so it is the slot count. That the
  first is the threads alive is still an inference from the name; SQ6EMM's source has not been
  read.
- **"RTOS tick" on the IC-705.** The 705 notes and handover call MTU2 ch4 the RTOS tick. On the
  IC-7300 the RTX tick is OSTM0 and the MTU2 tick is the radio's own; the IC-705's MTU2 tick does
  the same radio work (ADC, encoders). All four configure RTX for 1000 Hz (`os_clockrate`), and
  the IC-705's MTU2 tick is 250 µs, so it is not the RTX tick (inferred). On the IC-9700 the
  firmware study reads the RTX tick as OSTM0 at 1 ms (GIC 134), as on the IC-7300, and resolves an
  internal disagreement of its own (one part had "~8 ms" for the MTU2 tick, from the front-panel
  note) in favour of 250 µs from the register values. Which timer drives the RTX tick on the
  IC-705 and IC-7610 has not been read.
- **The IC-9700's tick period (resolved in part).** The study confirms MTU2 ch3 at 250 µs: TGRA
  8000 at a 32 MHz P0 clock, which the firmware assumes and nobody has measured (icom-emu
  `machines/ic9700/notes/firmware/01-boot-rtos.md` §8, `README.md` §5). The front-panel note says
  the hold counter advances on every second compare and that 125 counts make the 1 s hold; both
  cannot be right unless the counter is divided further, as on the IC-7300. That divider is still
  not read. In the emulator's real-time mode the tick runs at 2,200–3,800 a second instead of
  4,000, because the interrupt re-arms the compare after the audio pump and a late re-arm waits
  for the counter to wrap (`bring-up.md` gate 29), a reminder that "ticks" in a hold are not
  wall-clock time.
- **The IC-7300 catalogue's highest priority (resolved).** jeskko's table calls the file RPC task
  (priority 1) "the highest priority in the catalog", reading low numbers as urgent. RTX's
  `osThreadCreate` passes `prio + 4` to `rt_tsk_create`, and higher numbers are more urgent, so
  `sys_monitor_task_entry` (3) is the highest, then three threads at 2 (the graphics thread,
  RTX's timer and one thread object); the file RPC task shares the next level (1) with the voice
  recorder and two thread objects (icom-emu `notes/kernel-rtos.md` and `sdk/api/task-model.md`,
  commit `dbc5900`; this page's catalogue).
- **The IC-9700's timer-thread priority before 1.32 (open, inferred).** Up to 1.31 RTX's timer
  thread runs at kernel priority 3, below nearly every other thread, because the stock record
  meets Icom's byte priority scheme. Whether that caused visible symptoms (late software timers)
  in those releases is not known.
- **M.SCOPE's hold time (open).** The firmware queues a hold threshold of `0x7d`, 125 UI ticks,
  which is 0.5 s at 250 ticks a second; the IC-7300 Basic Manual says "Hold down M.SCOPE for
  1 second". The same constant is used at about 28 other call sites in 1.42. Either the manual
  rounds up or the figure is loose; nobody has timed a real radio (icom-emu
  `machines/ic7300/README.md`, open issue 6, commit `4843b56`).
- **The IC-7610 main CPU's "display render" (superseded 24 Nov 2026, Advance 54).** Earlier
  versions of this page called the synchronous chain under app-main the whole display render
  (screen state machine, compositor, the DMAC ch6 copy to the frame buffer), following the
  emulator notes of the time. The DMA path is the main CPU's 30-second audio recorder, and the
  screen is drawn by the Sub CPU from domain 2; see
  [../../ic7610/firmware.md](../../ic7610/firmware.md).
- **Unknown threads.** Most of the IC-9700, IC-705 and IC-7610 threads have only inferred roles or
  none; the IC-7610's twelve table-started workers and the IC-7300's three thread objects need
  their functions traced, statically or with the emulator's debugger.

## Evidence

Line numbers given for icom-emu `notes/kernel-rtos.md` without a commit are at commit
`3e858c0`. Commit `dbc5900` inserted the "More RTX pieces" section near the top, so from that
commit on, everything after line 64 sits 13 lines lower (checked in the audit of 23 Nov 2026).

| Claim | Source | Confidence |
|---|---|---|
| RTX 4.74, CMSIS-RTOS API 1.02, on all four radios in every release held (10 + 31 + 24 + 3) | `osCMSIS` and `osCMSIS_RTX` words, read by `tools/rtx_tasks.py` (this page, 23 Nov 2026) | confirmed (static) |
| RTX configuration (slots, stack info, round robin, `os_flags`, tick rate, pools, FIFO size) per radio | the configuration block, same tool; cross-checked TCB pool and stack box sizes | confirmed (static) |
| SVC handler is RTX's `HAL_CA9` handler on all four, every release | nine instruction landmarks of ARM's published handler, same tool | confirmed (static) |
| `svcThreadCreate`, `osThreadCreate`, `os_tsk`, `os_active_TCB` addresses | same tool, from the timer record, the SVC 0 literal and the handler | confirmed (static) |
| TCB layout, 52 bytes, offsets as tabled | IC-7300 1.42 `rt_init_context`, `rt_tsk_create`, `rt_init_stack`, `svcThreadCreate`, SVC handler; IC-9700 E1.50 SVC handler; `mp_tcb_size` on all four | confirmed (static) |
| IC-7610 (1.45) TCB stride `0x34`, `os_active_TCB` indexed by thread id, signal fields `+0x18`/`+0x1a`, any/all wait states 5/6 at `0x20111df8`/`0x20111e26`, initializer `0x20112784` | an independent static analysis, 24 Nov 2026 (tasks T08) | confirmed (static) |
| IC-9700 and IC-705 byte priority scheme (0..253, +1) | their `svcThreadCreate`, every release | confirmed (static) |
| IC-9700 timer thread at kernel priority 3 until 1.31, 252 from 1.32 | the timer record in every release | confirmed (static); the reason inferred |
| `OS_STKCHECK` = 0 on all four; the IC-7300's empty `rt_stk_check` is RTX's stub | `os_stackinfo` bit 24; RTX's `RTX_CM_lib.h` | confirmed (static) |
| Task catalogues and their history, IC-9700, IC-705, IC-7610 | `tools/rtx_tasks.py` `dump` and `history` over every release held | confirmed (static) for records, priorities, stacks; roles as marked |
| Roles "same entry code as the IC-7300's" | the script's masked 48-byte comparison (`--like`) | code identical: confirmed; role: inferred |
| Other roles (network, D-STAR, recorder, picture, WLAN) | strings reached within three calls of the entry (scratch analysis, not in the script) | inferred |
| RTX's data layouts and constants | ARM's RTX 4 source: Arm Mbed OS `mbed-os-5.3.0`, `rtos/rtx/TARGET_CORTEX_A`; ARM-software/CMSIS (CMSIS 4), `CMSIS/RTOS/RTX` | confirmed (published source) |
| "This product includes RTOS 'RTX' software", all four radios | IC-7300 Full Manual, 2021 edition; IC-9700 Instruction Manual (Basic); IC-705 Basic Manual; IC-7610 Basic Manual (each PDF page 2) | confirmed |
| "License for CMSIS-RTOS RTX Implementation", Keil 1999–2009, ARM Germany 2009–2013 | IC-705 Basic Manual A7560D-1EX-6, licence section (PDF page 97 by text extraction) | confirmed |
| IC-7300 SVC handler is RTX's (SVC number decode, R12 call, user table, run/new pair, VFP gate) | icom-emu `notes/kernel-rtos.md:44-63` | confirmed (disassembly) |
| FreeRTOS identification and why it is superseded | `notes/kernel-rtos.md:65-127`, `:46-49` | confirmed (superseded) |
| IC-7300 kernel is FreeRTOS (or "µITRON-style") | HB-7300 `README.md`; `docs/IC-7300_firmware_analysis.md` §1, §6 | superseded |
| Mode-check wrappers; SVC 0 trap; one user SVC entry | `notes/kernel-rtos.md:11-23` | confirmed |
| Context ID write, lazy VFP save in the switch | `notes/kernel-rtos.md:24-37` | confirmed (write); per-task isolation not shown, and tasks run in System mode |
| 19 wrappers, 11 return `0x82`; descriptor `{entry, priority, flags, stack}`; priority −3..3 | icom-emu `notes/kernel-rtos-history.md:43-58`, `:560-564` | confirmed |
| Those are `osThreadDef_t` and `osPriority`; `itron_act_tsk` is `osThreadCreate`; higher numbers more urgent | icom-emu `notes/kernel-rtos.md`, "More RTX pieces", and `sdk/api/task-model.md` (commit `dbc5900`) | confirmed (disassembly) |
| `0x82` is `osErrorISR` | the above, compared with CMSIS-RTOS v1's API | inferred |
| Tasks created in System mode; stack check compiled out (`0x200b9400` is `bx lr`); Context ID write | `notes/kernel-rtos.md`, "More RTX pieces" (commit `dbc5900`) | confirmed (disassembly); ASID use open |
| Memory pool `0x20416198`, 40,840 bytes; run-time writes up to `0x20500000`–`0x20600000` | `notes/kernel-rtos.md:402-440` | confirmed (static + emulator) |
| That pool is RTX's `os_stack_mem` (`os_stack_sz` = 40,840) | configuration block and `svcThreadCreate`'s literal (this page) | confirmed (static) |
| RTX tick OSTM0 1 kHz, `g_rtos_tick_count`, unexplained second counter | `notes/kernel-rtos.md:585-593` | confirmed (emulator) |
| MTU2 ch3 250 µs tick, GIC 154; UI tick 250/s; OSTM0 GIC 134 | icom-emu `machines/ic7300/README.md:261`, `:266`, `:559-562` | confirmed |
| The ISR's divide-by-16 to the UI stage `0x200631ec`; M.SCOPE threshold 125 UI ticks against the manual's 1 s | icom-emu `machines/ic7300/README.md`, open issue 6; `notes/ui-menu.md`, "UI tick counters" (commit `4843b56`) | confirmed (disassembly + emulator); the manual discrepancy open |
| OSTM1 µs busy wait | `notes/kernel-rtos.md:568-571` | confirmed |
| IC-7300 task roles (names, what each does) | `notes/kernel-rtos.md:213-263` | confirmed (static) |
| IC-7300 thread records, priorities and stacks; `kernel_start`'s record is `sys_monitor_task_entry`'s (copied-data region); three thread objects through `0x2007ea68` | `tools/rtx_tasks.py` over 1.11-1.42; region table and wrapper read by hand (this page, 23 Nov 2026) | confirmed (static) |
| `first_task_entry` is RTX's `osTimerThread` | its record is RTX's, inside the configuration block (this page) | confirmed (static) |
| SD menu task command block, lock, signal, poll | `notes/kernel-rtos.md:273-311` | confirmed (listing) |
| File RPC wrappers; unbounded wait on a full ring | `notes/kernel-rtos.md:442-481` | confirmed (static + emulator) |
| CI-V reply staging and `civ_tx_pump` masking SCIF0 | `notes/kernel-rtos.md:353-400` | confirmed |
| `cold_boot_hw_init` sequence; front MCU reset release; SSIF set-up; IRQ*n* = GIC 32+*n*; P1_6 = PDV | `notes/kernel-rtos.md:483-583` | confirmed (static, manual, schematic as read by jeskko) |
| OpenVG interrupt missing stalled start-up | `notes/kernel-rtos.md:233` | confirmed (emulator) |
| Other IC-7300 GIC IDs (VDC5, RSPI2, SDHI0, MTU2 ch1) | `machines/ic7300/README.md:266-281` | confirmed (emulator models) |
| IC-7610 GIC IDs on both CPUs; display-CPU ADI GIC 170 (`0x2005e814` → `0x200612fc(170, 0x2005e724)`, priority `0x20060260(170, 16)`) | Main 1.45; the display CPU's firmware, version 1.45; [../../ic7610/hardware-reference.md](../../ic7610/hardware-reference.md) | confirmed (static); GIC 170 confirmed (emulator) from the registration |
| IRQ3 CI-V busy, IRQ7 power key | IC-7300 session handover, 22 Nov 2026, §2 | confirmed |
| IC-9700 31 of 55 tasks (SYSINFO); MTU2 ch3 tick; keys in main loop | IC-9700 session handover, 22 Nov 2026, §2, §5 | confirmed |
| IC-9700 RTX tick OSTM0 1 ms (GIC 134); MTU2 ch3 250 µs at the assumed 32 MHz; `0x20106e98` the main thread entering `main_task` `0x200843f4` at priority 244; about 130 calls a pass; 31 threads alive | icom-emu `machines/ic9700/notes/firmware/01-boot-rtos.md` §6, §8, `README.md` §2.3, §5 (commit `97d124a`) | confirmed (static); the clock inferred |
| IC-9700 tick at 2,200–3,800/s in real-time emulation | icom-emu `machines/ic9700/notes/bring-up.md` gate 29 (commit `d16c653`) | confirmed (emulator) |
| IC-9700 audio tasks and queues; SSIF handlers polled from tick ISR GIC 154 | icom-emu `machines/ic9700/notes/audio-path.md:41-52` | confirmed (static + emulator) |
| IC-9700 hold counter on every second compare; 125 counts ≈ 1 s | `machines/ic9700/notes/front-panel.md:102-108` | confirmed (static), conflict noted |
| IC-9700 GIC enabled to ID 607; power key GIC 37; RSPI0 GIC 271; DMAINT1 GIC 42 | `machines/ic9700/notes/bring-up.md:18-20`, `:55`, `:184`; `audio-path.md:69` | confirmed |
| IC-705 RTX in the licence list | icom-emu `machines/ic705/notes/bring-up.md:44` | confirmed |
| IC-705 MTU2 ch4 tick, ADC start, encoders | `machines/ic705/notes/bring-up.md:48-51`, `:420` | confirmed (emulator) |
| IC-705 25 of 56 tasks, 98 % idle | `machines/ic705/notes/sdcard.md:141-142` | confirmed (SQ6EMM's app, in the emulator) |
| IC-705 WLAN manager, mailbox, Save Setting hang | `machines/ic705/notes/sdcard.md:63-70`; `bring-up.md:500-510` | confirmed (emulator) |
| IC-705 RTC on IRQ0; GIC 283, 445, 521 | `machines/ic705/notes/apps.md:19-30`; `bring-up.md:36`, `:186-193` | confirmed |
| ICAP apps run as the lowest-priority RTX task | SQ6EMM, icap-sdk `README.md`; internal reverse-engineering notes | confirmed (SQ6EMM) |
| IC-7610 IRQs, 48 SVCs, VFP traps, IRQ-to-SVC at `0x200051c4` | icom-emu feature/7610-fw `notes/ic7610-emulation.md:246-251` | confirmed (emulator) |
| IC-7610 OSTM1 µs helper, 90 ms power-on debounce | feature/7610-fw `notes/ic7610-emulation.md:316-321` | confirmed (static + emulator) |
| IC-7610 standby stops the ticks | feature/7610-fw `notes/ic7610-emulation.md:109-112` | confirmed |
| IC-7610 queue panic | feature/7610-fw `notes/ic7610-emulation.md:367-370` | confirmed (emulator) |
| The IC-7610 queue is `os_fifo` and the panic `os_error` | `os_fifo_size` 64, `os_active_TCB` at the queue's end (this page) | inferred |
| IC-7610 main loop, app-main every tick, one synchronous call chain, timer ISR `0x20005c0c` | feature/7610-fw `notes/ic7610-emulation.md:446-449`, `:664-668` | confirmed (emulator) |
| IC-7610 main CPU's DMAC ch6 copy to CS3 is the audio recorder; the Sub CPU draws the screen | icom-emu branch feature/7610-fw at 275d714, `notes/ic7610-emulation.md:2496-2533` (Advance 54) | confirmed (static) |
| IC-7610 idle WFE loop, debug command shell | feature/7610-fw `notes/ic7610-emulation.md:651-659` | confirmed (emulator); purpose unknown |
| IC-7610 "different RTOS" | internal reverse-engineering notes | wrong for the kernel (this page) |

Credits: the IC-7300 kernel, task and interrupt work is jeskko's (icom-emu `notes/`, MIT); the
RTX identification from the SVC handler was made on icom-emu main on 22 Nov 2026 after the Icom
Docs session pointed out the manuals' licence notice. The IC-9700, IC-705 and IC-7610 emulator
facts are the radio Emulator sessions', the IC-9700's main-thread and tick readings from the 9700
Emulator session's firmware study. SYSINFO and the ICAP runtime are SQ6EMM's (cited, not
copied). RTX is ARM's (Keil 1999-2009, ARM Germany 2009-2015), published under the BSD-style
"License for CMSIS-RTOS RTX Implementation" that the IC-705 manual reprints; it was used here as a
reference for layouts and constants, and none of its source is reproduced. The per-radio kernel
reading, the catalogues and `tools/rtx_tasks.py` are this page's (23 Nov 2026).
