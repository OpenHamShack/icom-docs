#!/usr/bin/env python3
"""
List the Keil CMSIS-RTOS RTX threads defined in a decoded Icom main image.

The IC-7300, IC-9700, IC-705 and IC-7610 all run ARM's CMSIS-RTOS RTX
(version 4) on the RZ/A1H. Every thread they start is described by an
osThreadDef_t, a 16-byte record {pthread, tpriority, instances, stacksize},
handed to osThreadCreate. common/firmware/rtos-and-tasks.md explains the
kernel and lists the tasks; this script is how that list was made. It
finds RTX's configuration constants, the kernel's thread-create functions,
every call of osThreadCreate and every thread record the image holds, and
prints one row per thread: entry point, priority, stack, instances and how
the record was found.

It holds no Icom bytes. The only constants in it are RTX's own published
values (osCMSIS, the version word's layout, the osPriority range, the size
of an RTX memory-box header), the load address, generic ARM and Thumb
instruction encodings, and the encodings of nine instructions from ARM's
published RTX SVC handler (SVC_MARKS), used to confirm the kernel. It also
reports the kernel's own symbols a debugger needs: os_tsk, os_active_TCB,
os_stack_mem, osThreadCreate and the SVC handler. A history mode follows each thread across the
releases of one radio. The entry address moves from release to release, so
a thread is followed by a fingerprint of its entry function (see
`fingerprint`), never by address alone.

Usage
-----
    rtx_tasks.py dump --radio ic9700 main.bin [--format text|csv|json]
    rtx_tasks.py history --radio ic9700 IMAGE... [--format text|csv|json]
    ... --like ic7300=1.42/main.bin   borrow the IC-7300's names for threads
                                      whose entry code is identical

An image is a raw main.bin (body.bin on the IC-7300) or the decoder's
main.elf. `dump --format json` is also what the debugger helpers
(rtx_gdb.py, rtx_qmp.py) read their kernel addresses from.

A release's name is taken from LABEL=PATH if given, otherwise from the path
exactly as tools/civ_tables.py does: 705E140.main.bin gives "E1.40", a
directory named 1.50-E gives "E1.50", out_145 gives "1.45".

Decisions, and what they assume
-------------------------------
* Finding the kernel. RTX's library configuration (RTX_CM_lib.h, compiled
  into the image) emits a run of constants in one place: os_maxtaskrun,
  os_stackinfo, os_rrobin, os_flags, then CMSIS_RTOS_API_Version (osCMSIS,
  0x00010002 for CMSIS-RTOS 1.02), CMSIS_RTOS_RTX_Version ((4 << 16) | minor),
  os_clockrate, os_timernum, mp_tcb_size, mp_stk_size, os_stack_sz,
  os_fifo_size and the timer thread's own osThreadDef_t. The API word
  followed by an RTX-4 version word and a plausible tick rate occurs once
  in every image read, and it is the one anchor the script needs: the RTX
  version comes from it directly, and the table of thread slots, the size of
  a task control block, the stack pool and the timer thread's record are
  read at fixed offsets around it. The offsets are those of all four radios'
  builds; each value is then checked against the others (the TCB pool must
  be 12 header bytes plus a whole number of TCBs per slot, the stack box
  must be the default stack plus its 8-byte-aligned header) so a different
  layout is reported as such rather than misread.

* Finding the create functions. The timer thread's record is referenced
  once, from svcKernelInitialize, and the first call after that reference
  is svcThreadCreate. osThreadCreate is the function that loads
  svcThreadCreate's address into IP for an SVC 0, RTX's __svc_indirect
  convention. Searching for code shapes like these, rather than addresses,
  is what lets one script read 68 releases.

* Priorities. The IC-7300 and IC-7610 keep RTX's check: tpriority is a
  signed halfword from -3 (osPriorityIdle) to +3 (osPriorityRealtime), and
  the kernel priority is tpriority + 4. The IC-9700 and IC-705 builds
  replace it: tpriority is read as an unsigned byte, accepted up to 253, and
  the kernel priority is tpriority + 1, so those radios use RTX's full
  1..254 range and the osPriority names do not apply. The script reads
  which by decoding svcThreadCreate (a signed-halfword or byte load from
  offset 4, then the add), and prints both the stored value and the kernel
  priority, which is the one to compare across radios (higher runs first).

* Finding the records. Two ways, and the union is reported:
  - every call of osThreadCreate (ARM BL/BLX and Thumb BL/BLX), with r0
    traced back through a literal load, a MOVW/MOVT pair, MOV or ADD within
    the same basic block. A call whose r0 comes from memory (a wrapper that
    takes the record from a structure) is reported as a dynamic call site;
  - a scan for 16-byte records shaped like osThreadDef_t (an entry inside
    the image, a priority the build's check accepts, one to eight
    instances, a stack size that is zero or a multiple of 8) that something
    refers to, as a literal word or a MOVW/MOVT pair. This finds the
    records the dynamic call sites use, which sit in data tables.
  armcc places initialised writable data after the code and copies it to
  its run address at start-up; a record there is referred to by its run
  address, which the static image never holds. The script reads armcc's
  region table (load, run, size, handler) to translate, and reports both.
  This is how the IC-7300's "unidentified" task started by kernel_start
  (record 0x203907c4, blank in the image) turned out to be the record at
  0x20361318 in the image, the system monitor task.

* Following threads across releases. Addresses move, so each entry function
  is fingerprinted: its first 48 bytes, with the bits that encode branch
  offsets and literal offsets masked, hashed. Two releases' threads are
  matched by fingerprint and the record's priority, stack and instances,
  best match first; a thread whose fingerprint changed but whose record and
  position in the record table did not is matched with a lower score. Names
  come only from NAMES, a table of entry addresses already published in the
  docs, and are carried along each chain; with --like, a thread whose
  entry fingerprint equals a named thread's on another radio borrows that
  name, labelled with the radio it came from. RTX's timer thread is named
  from where its record is, not from any table.

* The instruction readers understand only the encodings listed in their
  comments. Where a call site's r0 is set by anything else, the record is
  reported as unresolved rather than guessed.
"""
from __future__ import annotations

import argparse
import collections
import csv
import hashlib
import json
import os
import re
import struct
import sys

LOAD = 0x20005000      # load address of the decoded main image on all four radios
OS_CMSIS = 0x00010002  # osCMSIS for CMSIS-RTOS API 1.02 (cmsis_os.h)
BOX_HDR = 12           # an RTX memory box's header (rt_MemBox.c: free, end, blk_size)

OS_PRIORITY = {-3: "osPriorityIdle", -2: "osPriorityLow", -1: "osPriorityBelowNormal",
               0: "osPriorityNormal", 1: "osPriorityAboveNormal", 2: "osPriorityHigh",
               3: "osPriorityRealtime"}

# Names already published in the docs, by entry address in one release.
# Used only to label rows; every address is found again from the image.
NAMES = {
    "ic7300": {"1.42": {
        0x200B94E8: "sys_monitor_task_entry",
        0x2007EF5C: "ui_graphics_lifecycle_task",
        0x200B9C00: "sdcard_file_rpc_dispatch_task",
        0x20027528: "sd_menu_dispatch_task",
        0x2006BB58: "voice_tx_memory_control_task",
        0x2006C2C4: "voice_tx_memory_stream_task",
        0x200095D8: "spectrum_scope_fft_task",
        0x20014384: "rtty_decode_log_poll_task",
        0x200AA580: "bmp_capture_task",
        0x2001745C: "voice_recording_file_task",
    }},
    "ic9700": {},
    "ic705": {},
    "ic7610": {},
}
RADIOS = sorted(NAMES)


def read_image(path: str, base: int = LOAD) -> bytes:
    """The image's bytes as they sit in memory from 'base'. A raw main.bin is
    returned as is. An ELF wrapping of it (SQ6EMM's decoder writes main.elf
    beside main.bin) is unwrapped to the loadable segment at 'base': read as
    raw bytes, its 4 KB of headers would shift every address the script
    reports, and nothing downstream could tell."""
    data = open(path, "rb").read()
    if data[:4] != b"\x7fELF":
        return data
    if data[4] != 1 or data[5] != 1:
        raise SystemExit("%s: only 32-bit little-endian ELF is read" % path)
    phoff, = struct.unpack_from("<I", data, 28)
    phentsize, phnum = struct.unpack_from("<HH", data, 42)
    for i in range(phnum):
        typ, off, vaddr, _, filesz = struct.unpack_from("<5I", data, phoff + i * phentsize)
        if typ == 1 and vaddr == base:        # PT_LOAD at the load address
            return data[off:off + filesz]
    raise SystemExit("%s: no loadable segment at 0x%08x" % (path, base))


class Image:
    def __init__(self, data: bytes, base: int = LOAD):
        self.b = data
        self.base = base
        self.end = base + len(data)
        self.regions = []      # (load, run, size) copied by armcc's scatter-loader
        n = len(data) // 4
        self.w = struct.unpack("<%dI" % n, data[:4 * n])   # every aligned word

    def has(self, va: int, n: int = 1) -> bool:
        return self.base <= va and va + n <= self.end

    def u16(self, va):
        return struct.unpack_from("<H", self.b, va - self.base)[0]

    def u32(self, va):
        return struct.unpack_from("<I", self.b, va - self.base)[0]

    def words(self):
        return ((w,) for w in self.w)

    def to_run(self, va):
        for load, run, size in self.regions:
            if load <= va < load + size:
                return run + (va - load)
        return va

    def to_load(self, va):
        for load, run, size in self.regions:
            if run <= va < run + size:
                return load + (va - run)
        return va


# ------------------------------------------------------------ instruction decoding
# ARM (A32) encodings used: BL, BLX imm, LDR literal, MOVW/MOVT, MOV reg,
# ADD imm, PUSH. Thumb (T32) encodings used: BL/BLX, LDR literal (16 and 32
# bit), MOVW/MOVT, MOV (high register form), ADDS imm3/imm8, ADD.W imm,
# LDRB/LDRSH from [rn, #4], PUSH.

def _imm12(w):
    rot = ((w >> 8) & 0xF) * 2
    v = w & 0xFF
    return ((v >> rot) | (v << (32 - rot))) & 0xFFFFFFFF if rot else v


def arm_branch(w, pc):
    """BL (ARM to ARM) or BLX imm (ARM to Thumb): (target, thumb) or None."""
    if (w & 0x0F000000) == 0x0B000000 and (w >> 28) != 0xF:
        off = w & 0xFFFFFF
        off -= (1 << 24) if off & 0x800000 else 0
        return pc + 8 + 4 * off, False
    if (w >> 25) == 0x7D:
        off = w & 0xFFFFFF
        off -= (1 << 24) if off & 0x800000 else 0
        return pc + 8 + 4 * off + ((w >> 24) & 1) * 2, True
    return None


def thumb_branch(h1, h2, pc):
    """Thumb BL (to Thumb) or BLX (to ARM): (target, thumb) or None."""
    if (h1 & 0xF800) != 0xF000 or (h2 & 0xC000) != 0xC000:
        return None
    s = (h1 >> 10) & 1
    i1 = 1 ^ (((h2 >> 13) & 1) ^ s)
    i2 = 1 ^ (((h2 >> 11) & 1) ^ s)
    off = (s << 24) | (i1 << 23) | (i2 << 22) | ((h1 & 0x3FF) << 12) | ((h2 & 0x7FF) << 1)
    if s:
        off -= 1 << 25
    if h2 & 0x1000:
        return pc + 4 + off, True
    return ((pc + 4) & ~3) + off, False


def arm_ldr_lit(w, pc):          # ldr rT, [pc, #+-imm12] -> (rt, literal address)
    if (w & 0x0F7F0000) == 0x051F0000 and (w >> 28) == 0xE:
        off = w & 0xFFF
        return (w >> 12) & 0xF, pc + 8 + (off if w & 0x00800000 else -off)
    return None


def thumb_ldr_lit(img, va):      # -> (rt, literal address, size) or None
    h1 = img.u16(va)
    if (h1 & 0xF800) == 0x4800:
        return (h1 >> 8) & 7, ((va + 4) & ~3) + (h1 & 0xFF) * 4, 2
    if (h1 & 0xFF7F) == 0xF85F and img.has(va + 2, 2):
        h2 = img.u16(va + 2)
        off = h2 & 0xFFF
        return (h2 >> 12) & 0xF, ((va + 4) & ~3) + (off if h1 & 0x80 else -off), 4
    return None


def arm_movw(w):                 # -> (rd, imm16, is_movt) or None
    if (w & 0x0FB00000) == 0x03000000 and (w >> 28) == 0xE:
        return (w >> 12) & 0xF, ((w >> 4) & 0xF000) | (w & 0xFFF), bool(w & 0x00400000)
    return None


def thumb_movw(h1, h2):          # -> (rd, imm16, is_movt) or None
    if (h1 & 0xFB70) == 0xF240 and not h2 & 0x8000:
        imm = ((h1 & 0xF) << 12) | (((h1 >> 10) & 1) << 11) | (((h2 >> 12) & 7) << 8) | (h2 & 0xFF)
        return (h2 >> 8) & 0xF, imm, bool(h1 & 0x80)
    return None


# Byte patterns that pre-select Thumb positions worth decoding, so a 4 MB
# image is not unpacked halfword by halfword in Python: BL/BLX (first
# halfword 0xF000-0xF7FF, second with its top two bits set) and MOVW/MOVT
# (first halfword 0xF240/0xF2C0, with the i bit 0xF640/0xF6C0).
THUMB_BL = re.compile(rb"(?=[\x00-\xff][\xf0-\xf7][\x00-\xff][\xc0-\xff])", re.S)
THUMB_MOVW = re.compile(rb"(?=[\x40-\x4f\xc0-\xcf][\xf2\xf6][\x00-\xff][\x00-\x7f])", re.S)


def _thumb_sites(b, pat):
    for m in pat.finditer(b):
        i = m.start()
        if i % 2 == 0 and i + 4 <= len(b):
            yield i


# --------------------------------------------------------------- reference index

class Refs:
    """Where each 32-bit value is referred to: as a literal word, or built by
    a MOVW/MOVT pair (ARM or Thumb, same register, within 8 instructions)."""

    def __init__(self, img: Image):
        self.lit = collections.defaultdict(list)
        b, base = img.b, img.base
        for i, (w,) in enumerate(img.words()):
            self.lit[w].append(base + 4 * i)
        self.built = collections.defaultdict(list)
        pend = {}
        for i, (w,) in enumerate(img.words()):
            m = arm_movw(w)
            if m:
                rd, imm, top = m
                key = ("a", rd)
                if not top:
                    pend[key] = (imm, i)
                elif key in pend and i - pend[key][1] <= 8:
                    self.built[(imm << 16) | pend[key][0]].append(base + 4 * i)
        pend = {}
        for i in _thumb_sites(b, THUMB_MOVW):
            h1, h2 = struct.unpack_from("<HH", b, i)
            m = thumb_movw(h1, h2)
            if m:
                rd, imm, top = m
                key = ("t", rd)
                if not top:
                    pend[key] = (imm, i)
                elif key in pend and i - pend[key][1] <= 32:
                    self.built[(imm << 16) | pend[key][0]].append(base + i)

    def to(self, va):
        return self.lit.get(va, []) + self.built.get(va, [])


# ---------------------------------------------------------------- the RTX config

def read_regions(img: Image, code_end: int):
    """armcc's region table: consecutive {load, run, size, handler} records.
    What marks the real one: every handler is code (below code_end), the
    last record zero-initialises (its load and run addresses are equal),
    and the first copies a block whose end in the image is exactly where the
    next record's load address begins, because armcc lays the load view out
    contiguously. Weaker tests picked up string tables in older IC-7300
    releases. Records sharing the zero-initialiser's handler clear memory;
    the others copy. Compressed regions would need the decompressor and are
    not handled; none has been seen."""
    w, base = img.w, img.base
    for k in range(len(w) - 8):
        if not (base <= w[k + 3] < code_end and w[k + 1] >= 0x20000000):
            continue
        run = []
        j = k
        while j + 4 <= len(w):
            ld, rn, sz, h = w[j:j + 4]
            if not (base <= h < code_end and 0 < sz < 0x1000000 and rn >= 0x20000000):
                break
            run.append((ld, rn, sz, h))
            j += 4
            if ld == rn:          # the zero-initialiser ends the table
                break
        if len(run) < 2 or run[-1][0] != run[-1][1]:
            continue
        (ld0, rn0, sz0, h0), (ld1, _, _, _) = run[0], run[1]
        if ld0 == rn0 or ld0 + sz0 != ld1 or not img.has(ld0, sz0):
            continue
        zero = run[-1][3]
        return [(ld, rn, sz) for ld, rn, sz, h in run
                if h != zero and ld != rn and img.has(ld, sz)]
    return []


def find_config(img: Image):
    hits = []
    for off in range(0, len(img.b) - 40, 4):
        if struct.unpack_from("<I", img.b, off)[0] != OS_CMSIS:
            continue
        ver, rate = struct.unpack_from("<II", img.b, off + 4)
        if ver >> 16 == 4 and (ver & 0xFFFF) < 100 and 10 <= rate <= 100000:
            hits.append(img.base + off)
    if len(hits) != 1:
        raise SystemExit("RTX configuration: %d candidates for the osCMSIS/RTX-version pair"
                         % len(hits))
    a = hits[0]
    g = lambda k: img.u32(a + 4 * k)
    c = dict(
        anchor=a,
        os_maxtaskrun=g(-4) & 0xFFFF,
        os_stackinfo=g(-3),
        os_rrobin=g(-2),
        os_flags=g(-1) & 0xFF,
        osCMSIS=g(0),
        osCMSIS_RTX=g(1),
        os_clockrate=g(2),
        os_timernum=g(3),
        mp_tcb_size=g(4),
        mp_stk_size=g(5),
        os_stack_sz=g(6),
        os_fifo_size=g(7) & 0xFF,
        timer_def=a + 4 * 8,
    )
    si = c["os_stackinfo"]
    c["stack_check"] = bool(si >> 24)
    c["priv_count"] = (si >> 16) & 0xFF
    c["default_stack"] = si & 0xFFFF
    c["round_robin"] = bool(c["os_rrobin"] >> 16)
    c["robin_timeout"] = c["os_rrobin"] & 0xFFFF
    c["run_privileged"] = bool(c["os_flags"] & 1)
    c["rtx_version"] = "%d.%02d" % (c["osCMSIS_RTX"] >> 16, c["osCMSIS_RTX"] & 0xFFFF)
    c["cmsis_api"] = "%d.%02d" % (c["osCMSIS"] >> 16, c["osCMSIS"] & 0xFFFF)
    # Cross-checks: the TCB pool holds os_maxtaskrun TCBs behind a box header,
    # and with every thread given a private stack the default-stack box holds
    # one stack (for the idle demon) behind an 8-byte-aligned header.
    n = c["os_maxtaskrun"]
    tcb, rem = divmod(c["mp_tcb_size"] - BOX_HDR, n) if n else (0, 1)
    c["tcb_size"] = tcb if rem == 0 else None
    c["checks"] = dict(
        tcb_pool=rem == 0 and 40 <= tcb <= 128,
        stack_box=c["mp_stk_size"] == 16 + c["default_stack"] * max(1, n - c["priv_count"] + 1),
    )
    return c


# --------------------------------------------------------- functions and calls

def thumb_func_start(img, va, limit=0x400):
    """Walk back to the nearest Thumb PUSH {..., lr} (16- or 32-bit)."""
    p = va & ~1
    while p > va - limit and img.has(p - 2, 2):
        p -= 2
        h = img.u16(p)
        if (h & 0xFF00) == 0xB500:
            return p
        if h == 0xE92D and img.has(p + 2, 2) and img.u16(p + 2) & 0x4000:
            return p
    return None


def arm_func_start(img, va, limit=0x800):
    p = va & ~3
    while p > va - limit and img.has(p - 4, 4):
        p -= 4
        if (img.u32(p) & 0xFFFF4000) == 0xE92D4000:
            return p
    return None


def calls_to(img, target, thumb_target):
    """All call sites (ARM and Thumb) whose destination is the function at
    target: BL/BLX to it, plus BL or a tail-call B to armcc's ARM-to-Thumb
    veneer ("add ip, pc, #1; bx ip") when one sits just before a Thumb
    function. The IC-705 starts one thread through such a tail call."""
    want = {(target, thumb_target)}
    if thumb_target and img.has(target - 8, 8) and \
            (img.u32(target - 8), img.u32(target - 4)) == (0xE28FC001, 0xE12FFF1C):
        want.add((target - 8, False))
    out = []
    b, base = img.b, img.base
    for i, (w,) in enumerate(img.words()):
        pc = base + 4 * i
        r = arm_branch(w, pc)
        if not r and (w & 0xFF000000) == 0xEA000000:               # b (tail call)
            off = w & 0xFFFFFF
            off -= (1 << 24) if off & 0x800000 else 0
            r = (pc + 8 + 4 * off, False)
        if r and r in want:
            out.append((pc, "arm"))
    for i in _thumb_sites(b, THUMB_BL):
        h1, h2 = struct.unpack_from("<HH", b, i)
        r = thumb_branch(h1, h2, base + i)
        if r and r in want:
            out.append((base + i, "thumb"))
    return out


def first_call_after(img, va, mode, span=24):
    """The first BL/BLX in the 'span' instructions after va."""
    p = va
    for _ in range(span):
        if mode == "arm":
            r = arm_branch(img.u32(p), p)
            p += 4
        else:
            h1 = img.u16(p)
            if (h1 & 0xF800) in (0xF000, 0xE800, 0xF800):
                r = thumb_branch(h1, img.u16(p + 2), p)
                p += 4
            else:
                r = None
                p += 2
        if r:
            return r
    return None


def literal_loads(img, lit):
    """Instructions that load the word at address lit: (va, mode, rt)."""
    out = []
    for p in range(max(img.base, lit - 4096), min(lit + 4, img.end - 4), 2):
        if p % 4 == 0:
            r = arm_ldr_lit(img.u32(p), p)
            if r and r[1] == lit:
                out.append((p, "arm", r[0]))
        r = thumb_ldr_lit(img, p)
        if r and r[1] == lit:
            out.append((p, "thumb", r[0]))
    return out


def find_create(img, cfg, refs):
    """svcThreadCreate (first call after the timer record is loaded) and
    osThreadCreate (the function that puts svcThreadCreate in IP for SVC 0)."""
    svc = None
    for lit in refs.lit.get(cfg["timer_def"], []):
        for va, mode, rt in literal_loads(img, lit):
            if rt != 0:
                continue
            r = first_call_after(img, va, mode)
            if r:
                svc = r
                break
        if svc:
            break
    if not svc:
        raise SystemExit("svcThreadCreate: no call after the timer thread's record is loaded")
    svc_va, svc_thumb = svc
    word = svc_va | (1 if svc_thumb else 0)
    osc = None
    for lit in refs.lit.get(word, []):
        for va, mode, rt in literal_loads(img, lit):
            if rt == 12:  # IP, __svc_indirect
                start = thumb_func_start(img, va) if mode == "thumb" else arm_func_start(img, va)
                if start:
                    osc = (start, mode == "thumb")
                    break
        if osc:
            break
    return svc, osc


# The SVC handler of RTX's Cortex-A port (HAL_CA9), as published by ARM,
# reduced to the instructions that make it RTX's rather than any kernel's.
# These are the standard ARM encodings of those source lines, not bytes
# taken from Icom's image.
SVC_MARKS = (
    ("srsdb sp!, #SVC", 0xF96D0513),      # push LR_svc and SPSR
    ("mrs r4, spsr", 0xE14F4000),
    ("tst r4, #T", 0xE3140020),           # caller in Thumb state?
    ("ldrhne r4, [lr, #-2]", 0x115E40B2),  # Thumb: the SVC number
    ("ldreq r4, [lr, #-4]", 0x051E4004),   # ARM: the SVC number
    ("blx ip", 0xE12FFF3C),               # SVC 0: __svc_indirect
    ("ldm lr, {r4, lr}", 0xE89E4010),     # os_tsk.run, os_tsk.new
    ("cmp r4, lr", 0xE154000E),
    ("mrc p15 CPACR", 0xEE111F50),        # lazy VFP: is the FPU enabled?
)


def read_svc(img):
    """The SVC vector (0x08, 'ldr pc, [pc, #imm]') to the handler; which of
    the RTX marks it contains; and os_tsk, the literal loaded into LR just
    before the run/new pair is compared."""
    vec = img.base + 8
    r = arm_ldr_lit(img.u32(vec), vec)
    if not r or r[0] != 15:
        return None
    h = img.u32(r[1])
    words = [img.u32(h + 4 * i) for i in range(160) if img.has(h + 4 * i, 4)]
    marks = [name for name, enc in SVC_MARKS if enc in words]
    os_tsk = None
    if 0xE89E4010 in words:
        i = words.index(0xE89E4010)
        lr = arm_ldr_lit(words[i - 1], h + 4 * (i - 1))
        if lr and lr[0] == 14:
            os_tsk = img.u32(lr[1])
    return dict(handler=h, marks=marks, of=len(SVC_MARKS), os_tsk=os_tsk)


def svc_literals(img, svc, span=0x100):
    """Literal words loaded by svcThreadCreate (Thumb), in order of use.
    Its pool holds os_stack_mem (loaded twice: allocate and free), the
    os_active_TCB table and osThreadExit (odd, a Thumb address)."""
    va, thumb = svc
    vals = []
    p = va
    pool = va + span          # the function ends where its literal pool begins
    while p < pool and img.has(p, 4):
        h1 = img.u16(p)
        r = thumb_ldr_lit(img, p) if thumb else arm_ldr_lit(img.u32(p), p)
        if r and img.has(r[1], 4) and r[1] > p:
            vals.append(img.u32(r[1]))
            pool = min(pool, r[1])
        p += (4 if (h1 & 0xF800) in (0xE800, 0xF000, 0xF800) else 2) if thumb else 4
    once = [v for v in vals if vals.count(v) == 1 and not v & 1 and not img.has(v)]
    return dict(os_active_TCB=once[0] if len(once) == 1 else None,
                os_stack_mem=next((v for v in vals if vals.count(v) > 1), None))


def priority_rule(img, svc):
    """Read how svcThreadCreate takes tpriority: (load kind, added constant,
    the check's bounds). Only Thumb builds have been seen; ARM gives None."""
    va, thumb = svc
    if not thumb:
        return None
    kind = add = None
    lo, hi = None, None
    p = va
    for _ in range(40):
        h1 = img.u16(p)
        h2 = img.u16(p + 2)
        if kind is None:
            if h1 & 0xFFF0 == 0xF9B0 and h2 & 0x0FFF == 4:       # ldrsh.w rt, [rn, #4]
                kind = "int16"
            elif (h1 & 0xF800) == 0x7800 and ((h1 >> 6) & 0x1F) == 4:  # ldrb rt, [rn, #4]
                kind = "uint8"
        else:
            if (h1 & 0xFBF0) == 0xF110 and (h2 & 0x0F00) == 0x0F00:   # cmn.w rn, #imm
                lo = -_t32_imm(h1, h2)
            elif (h1 & 0xF800) == 0x2800:                            # cmp rn, #imm8
                hi = h1 & 0xFF
            elif (h1 & 0xFE00) == 0x1C00:                            # adds rd, rn, #imm3
                add = (h1 >> 6) & 7
            elif (h1 & 0xF800) == 0x3000:                            # adds rd, #imm8
                add = h1 & 0xFF
            if add is not None:
                break
        p += 4 if (h1 & 0xF800) in (0xE800, 0xF000, 0xF800) else 2
    if kind is None or add is None:
        return None
    if lo is None:
        lo = 0 if kind == "uint8" else None
    return dict(kind=kind, add=add, min=lo, max=hi)


def _t32_imm(h1, h2):
    i = (h1 >> 10) & 1
    imm3 = (h2 >> 12) & 7
    imm8 = h2 & 0xFF
    v = (i << 11) | (imm3 << 8) | imm8
    if v >> 10 == 0:
        return imm8   # only the plain-byte form is needed here
    return _imm12(v)


# ------------------------------------------------------------- the r0 tracer

def arm_r0(img, site, span=12):
    """Trace r0 at an ARM call site back through this block."""
    want = 0
    lo = None
    p = site
    for _ in range(span):
        p -= 4
        if not img.has(p, 4):
            break
        w = img.u32(p)
        if arm_branch(w, p) or (w & 0x0E000000) == 0x0A000000 or (w & 0x0FFFFFF0) == 0x012FFF10:
            break                                        # crossed a call or a branch
        r = arm_ldr_lit(w, p)
        if r and r[0] == want:
            return ("lit", img.u32(r[1]) + (lo or 0)) if img.has(r[1], 4) else None
        m = arm_movw(w)
        if m and m[0] == want:
            if m[2]:
                hi16 = m[1]
                q = p
                for _ in range(8):
                    q -= 4
                    m2 = arm_movw(img.u32(q))
                    if m2 and m2[0] == want and not m2[2]:
                        return ("movw", (hi16 << 16) | m2[1])
            return None
        if (w & 0x0FEF0FF0) == 0x01A00000 and (w >> 12) & 0xF == want:   # mov rd, rm
            want = w & 0xF
            continue
        if (w & 0x0FE00000) == 0x02800000 and (w >> 12) & 0xF == want:   # add rd, rn, #imm
            lo = (lo or 0) + _imm12(w)
            want = (w >> 16) & 0xF
            continue
        if ((w >> 12) & 0xF) == want and (w & 0x0C000000) in (0x00000000, 0x04000000):
            return ("mem", None) if (w & 0x0C100000) == 0x04100000 else None
        if (w & 0x0E100000) == 0x08100000 and (w >> want) & 1:            # ldm with rd
            return ("mem", None)
    return None


def thumb_r0(img, site, span=16):
    """Trace r0 at a Thumb call site back (16-bit forms and LDR.W literal)."""
    want = 0
    p = site
    seen = 0
    while seen < span:
        # step back one instruction: try 2, then 4 bytes
        cand = []
        for k in (2, 4):
            q = p - k
            if img.has(q, k):
                h = img.u16(q)
                is32 = (h & 0xF800) in (0xE800, 0xF000, 0xF800)
                if (k == 4) == is32:
                    cand.append(q)
        if not cand:
            break
        p = cand[0]
        seen += 1
        h1 = img.u16(p)
        if (h1 & 0xF800) in (0xE800, 0xF000, 0xF800):
            h2 = img.u16(p + 2)
            if thumb_branch(h1, h2, p):
                break
            r = thumb_ldr_lit(img, p)
            if r and r[0] == want:
                return ("lit", img.u32(r[1])) if img.has(r[1], 4) else None
            m = thumb_movw(h1, h2)
            if m and m[0] == want:
                return None
            continue
        if (h1 & 0xF000) == 0xD000 or (h1 & 0xF800) == 0xE000 or (h1 & 0xFF00) == 0x4700:
            break
        r = thumb_ldr_lit(img, p)
        if r and r[0] == want:
            return ("lit", img.u32(r[1])) if img.has(r[1], 4) else None
        if (h1 & 0xFF00) == 0x4600 and ((h1 >> 4) & 8 | (h1 & 7)) == want:  # mov rd, rm
            want = (h1 >> 3) & 0xF
            continue
        if (h1 & 0xFFC0) == 0x0000 and (h1 & 7) == want:                    # movs rd, rm
            want = (h1 >> 3) & 7
            continue
        if (h1 & 0xF800) in (0x6800, 0x7800, 0x8800, 0x9800) and (h1 & 7) == want:
            return ("mem", None)
    return None


# -------------------------------------------------------------- the records

def def_ok(img, va, rule):
    """Is there an osThreadDef_t-shaped record at va (an image address)?"""
    if not img.has(va, 16) or va % 4:
        return False
    k = (va - img.base) // 4
    f, pr, ins, st = img.w[k:k + 4]
    if not img.has(f & ~1) or (not f & 1 and f & 3):
        return False
    if not 1 <= ins <= 8:
        return False
    if not (st == 0 or (st % 8 == 0 and 0x80 <= st <= 0x100000)):
        return False
    return decode_prio(pr, rule) is not None


def decode_prio(word, rule):
    if rule and rule["kind"] == "uint8":
        if word >> 8:
            return None
        if rule["max"] is not None and word > rule["max"]:
            return None
        return word
    if word >> 16:
        return None
    v = word - 0x10000 if word & 0x8000 else word
    return v if -3 <= v <= 3 else None


def fingerprint(img, entry):
    """A hash of the entry function's first 48 bytes with branch and literal
    offsets masked, so the same function at a new address matches. The bytes
    are hashed in memory and never printed."""
    va = entry & ~1
    # The IC-7610 starts twelve threads through a row of one-instruction
    # stubs that all branch to one function; hash the function, not the row.
    if not entry & 1 and img.has(va, 4) and (img.u32(va) & 0xFF000000) == 0xEA000000:
        off = img.u32(va) & 0xFFFFFF
        off -= (1 << 24) if off & 0x800000 else 0
        if img.has(va + 8 + 4 * off, 4):
            va += 8 + 4 * off
    n = min(48, img.end - va)
    raw = bytearray(img.b[va - img.base: va - img.base + n])
    if entry & 1:
        i = 0
        while i + 4 <= len(raw):
            h1, h2 = struct.unpack_from("<HH", raw, i)
            if (h1 & 0xF800) in (0xE800, 0xF000, 0xF800):
                if (h1 & 0xF800) == 0xF000 and (h2 & 0xC000) == 0xC000:
                    struct.pack_into("<HH", raw, i, 0xF000, h2 & 0xD000)
                elif (h1 & 0xFF7F) == 0xF85F:
                    struct.pack_into("<H", raw, i + 2, h2 & 0xF000)
                i += 4
            else:
                if (h1 & 0xF800) == 0x4800:
                    struct.pack_into("<H", raw, i, h1 & 0xFF00)
                i += 2
    else:
        for i in range(0, len(raw) - 3, 4):
            w = struct.unpack_from("<I", raw, i)[0]
            if (w & 0x0E000000) == 0x0A000000:
                w &= 0xFF000000
            elif (w & 0x0F7F0000) == 0x051F0000:
                w &= 0xFFFFF000
            struct.pack_into("<I", raw, i, w)
    return hashlib.sha1(bytes(raw)).hexdigest()[:12]


def read_tasks(img: Image, radio=None):
    cfg = find_config(img)
    img.regions = read_regions(img, cfg["anchor"])
    refs = Refs(img)
    svc, osc = find_create(img, cfg, refs)
    rule = priority_rule(img, svc)
    svch = read_svc(img)
    lits = svc_literals(img, svc)
    recs = {}

    def add(run_va, how):
        load = img.to_load(run_va)
        if not def_ok(img, load, rule):
            return False
        r = recs.setdefault(run_va, dict(load=load, how=[]))
        if how not in r["how"]:
            r["how"].append(how)
        return True

    add(cfg["timer_def"], "rtx-config")
    sites = []
    if osc:
        for site, mode in calls_to(img, osc[0], osc[1]):
            t = arm_r0(img, site) if mode == "arm" else thumb_r0(img, site)
            if t and t[0] in ("lit", "movw") and add(t[1], "call 0x%08x" % site):
                sites.append(dict(site=site, mode=mode, record=t[1]))
            elif t and t[0] in ("lit", "movw"):
                sites.append(dict(site=site, mode=mode, record=None,
                                  r0="0x%08x, not a record" % t[1]))
            else:
                sites.append(dict(site=site, mode=mode,
                                  record=None, r0="from memory" if t else "unresolved"))
    # The structural scan, kept only where something refers to the record.
    w = img.w
    for k in range(len(w) - 4):
        if not 1 <= w[k + 2] <= 8:          # cheap pre-test: the instances word
            continue
        va = img.base + 4 * k
        if va in recs or not def_ok(img, va, rule):
            continue
        # armcc emits code before read-only data, and RTX's constants are
        # read-only data, so an entry at or above them is not code: this is
        # what keeps string tables that happen to fit the shape out.
        if img.u32(va) & ~1 >= cfg["anchor"]:
            continue
        run = img.to_run(va)
        where = refs.to(run)
        if where:
            add(run, "data ref 0x%08x" % img.to_run(where[0]))
    rows = []
    for n, (run, r) in enumerate(sorted(recs.items(), key=lambda kv: kv[1]["load"])):
        f, pr, ins, st = struct.unpack_from("<4I", img.b, r["load"] - img.base)
        p = decode_prio(pr, rule)
        kprio = p + (rule["add"] if rule else 4)
        rows.append(dict(
            record="0x%08x" % run,
            record_in_image="0x%08x" % r["load"] if r["load"] != run else "",
            entry="0x%08x" % (f & ~1),
            mode="thumb" if f & 1 else "arm",
            tpriority=p,
            priority_name=OS_PRIORITY.get(p, "") if not rule or rule["kind"] == "int16" else "",
            rtx_priority=kprio,
            stack=st if st else cfg["default_stack"],
            stack_default=st == 0,
            instances=ins,
            found=";".join(r["how"]),
            fingerprint=fingerprint(img, f),
        ))
    meta = dict(
        rtx_version=cfg["rtx_version"], cmsis_api=cfg["cmsis_api"],
        image_base="0x%08x" % img.base,
        config="0x%08x" % (cfg["anchor"] - 16),
        thread_slots=cfg["os_maxtaskrun"], private_stacks=cfg["priv_count"],
        default_stack=cfg["default_stack"], stack_check=cfg["stack_check"],
        round_robin=cfg["round_robin"], robin_timeout_ticks=cfg["robin_timeout"],
        tick_hz=cfg["os_clockrate"], run_privileged=cfg["run_privileged"],
        tcb_size=cfg["tcb_size"], tcb_pool_bytes=cfg["mp_tcb_size"],
        stack_pool_bytes=cfg["os_stack_sz"], isr_fifo_entries=cfg["os_fifo_size"],
        checks=cfg["checks"],
        svc_handler="0x%08x" % svch["handler"] if svch else None,
        svc_marks="%d of %d" % (len(svch["marks"]), svch["of"]) if svch else None,
        os_tsk="0x%08x" % svch["os_tsk"] if svch and svch["os_tsk"] else None,
        os_active_TCB="0x%08x" % lits["os_active_TCB"] if lits["os_active_TCB"] else None,
        os_stack_mem="0x%08x" % lits["os_stack_mem"] if lits["os_stack_mem"] else None,
        svcThreadCreate="0x%08x" % svc[0],
        osThreadCreate="0x%08x" % osc[0] if osc else None,
        priority_rule=rule,
        rw_regions=["0x%08x->0x%08x+0x%x" % x for x in img.regions],
        call_sites=["0x%08x %s" % (s["site"], ("0x%08x" % s["record"]) if s["record"]
                                   else s["r0"]) for s in sites],
        records=len(rows),
    )
    return meta, rows


# ----------------------------------------------------------------- history

def label_for(path: str) -> str:
    name = os.path.basename(path)
    m = re.match(r"^\d{3,4}([EJ]?)(\d)(\d\d)\b", name)        # 705E140.main.bin
    if m:
        return "%s%s.%s" % (m.group(1), m.group(2), m.group(3))
    d = os.path.basename(os.path.dirname(os.path.abspath(path)))
    m = re.match(r"^(\d\.\d\d)(?:-([EJ]))?$", d)               # 1.50-E, 1.42
    if m:
        return (m.group(2) or "") + m.group(1)
    m = re.search(r"(\d)(\d\d)$", d)                           # out_145, v130
    if m:
        return "%s.%s" % m.groups()
    return d


def version_key(label: str):
    m = re.match(r"^([EJ]?)(\d+)\.(\d+)$", label)
    if not m:
        return (999, 999, label)
    return (int(m.group(2)), int(m.group(3)), m.group(1))


def _score(a, b):
    s = 0
    if a["fingerprint"] == b["fingerprint"]:
        s += 4
    if a["tpriority"] == b["tpriority"]:
        s += 2
    if a["stack"] == b["stack"]:
        s += 2
    if a["instances"] == b["instances"]:
        s += 1
    if a["_ord"] == b["_ord"]:
        s += 1
    return s


def name_rows(radio, label, rows, like=None):
    """Name rows from NAMES; failing that, from 'like', a map from
    fingerprint to the name a thread has on another radio. A borrowed name
    says where it came from, because it rests only on identical code."""
    known = NAMES.get(radio or "", {}).get(label.lstrip("EJ"), {})
    for r in rows:
        r["name"] = known.get(int(r["entry"], 16), "")
        if not r["name"] and "rtx-config" in r["found"]:
            r["name"] = "osTimerThread (RTX)"     # by definition: RTX's own record
        if not r["name"] and like and r["fingerprint"] in like:
            r["name"] = like[r["fingerprint"]]


def like_names(specs, base=LOAD):
    """--like RADIO=PATH: read another radio's image, name its threads from
    NAMES, and return {fingerprint: "name (as on RADIO)"} for every
    fingerprint that carries exactly one name there."""
    out, clash = {}, set()
    for spec in specs or ():
        radio, path = spec.split("=", 1)
        _, rows = read_tasks(Image(read_image(path, base), base), radio)
        name_rows(radio, label_for(path), rows)
        for r in rows:
            if not r["name"]:
                continue
            fp, nm = r["fingerprint"], "%s (as on %s)" % (r["name"], radio.upper().replace("IC", "IC-"))
            if out.get(fp, nm) != nm:
                clash.add(fp)
            out[fp] = nm
    for fp in clash:
        del out[fp]
    return out


def history(images, radio, base=LOAD, like=None):
    per, metas = {}, {}
    for spec in images:
        label, path = spec.split("=", 1) if "=" in spec else (label_for(spec), spec)
        meta, rows = read_tasks(Image(read_image(path, base), base), radio)
        for i, r in enumerate(rows):
            r["_ord"] = i
        name_rows(radio, label, rows, like)
        per[label], metas[label] = rows, meta
    order = sorted(per, key=version_key)
    # Chains are built newest first, so a thread keeps the newest release's
    # record as its reference and older releases are matched against it.
    chains = [dict(rows={order[-1]: r}) for r in per[order[-1]]]
    for label in reversed(order[:-1]):
        pairs = []
        for ci, c in enumerate(chains):
            ref = c["rows"][min(c["rows"], key=version_key)]
            for ri, r in enumerate(per[label]):
                s = _score(ref, r)
                if s >= 5:
                    pairs.append((s, ci, ri))
        used_c, used_r = set(), set()
        for s, ci, ri in sorted(pairs, key=lambda x: -x[0]):
            if ci in used_c or ri in used_r:
                continue
            chains[ci]["rows"][label] = per[label][ri]
            used_c.add(ci)
            used_r.add(ri)
        for ri, r in enumerate(per[label]):
            if ri not in used_r:
                chains.append(dict(rows={label: r}))
    out = []
    for c in chains:
        have = sorted(c["rows"], key=version_key)
        last = c["rows"][have[-1]]
        name = next((c["rows"][l]["name"] for l in reversed(have) if c["rows"][l]["name"]), "")
        span = order[order.index(have[0]):order.index(have[-1]) + 1]
        changed = sorted({(c["rows"][l]["tpriority"], c["rows"][l]["stack"]) for l in have})
        out.append(dict(
            name=name or "unknown",
            first=have[0], last=have[-1], releases=len(have),
            gaps=",".join(l for l in span if l not in c["rows"]),
            entry=last["entry"], record=last["record"], tpriority=last["tpriority"],
            rtx_priority=last["rtx_priority"], stack=last["stack"],
            instances=last["instances"],
            variants=" ".join("%s/%#x" % v for v in changed) if len(changed) > 1 else "",
            newest=have[-1] if have[-1] == order[-1] else have[-1] + " (absent in %s)" % order[-1],
        ))
    out.sort(key=lambda r: (r["last"] != order[-1], -r["rtx_priority"], r["record"]))
    rel = [dict(label=l, rtx=metas[l]["rtx_version"], slots=metas[l]["thread_slots"],
                records=metas[l]["records"], osThreadCreate=metas[l]["osThreadCreate"],
                call_sites=len(metas[l]["call_sites"]), priority=metas[l]["priority_rule"],
                svc_marks=metas[l]["svc_marks"], os_tsk=metas[l]["os_tsk"],
                os_active_TCB=metas[l]["os_active_TCB"],
                checks=metas[l]["checks"]) for l in order]
    return dict(releases=rel), out


# ------------------------------------------------------------------ output

def emit(meta, rows, fmt):
    rows = [{k: v for k, v in r.items() if not k.startswith("_")} for r in rows]
    if fmt == "json":
        json.dump(dict(meta=meta, tasks=rows), sys.stdout, indent=1)
        print()
        return
    if fmt == "text":
        for k, v in meta.items():
            if isinstance(v, list) and v and isinstance(v[0], dict):
                print("%s:" % k)
                for x in v:
                    print("  " + json.dumps(x))
            else:
                print("%s: %s" % (k, v if not isinstance(v, (dict, list)) else json.dumps(v)))
        print()
    else:
        for line in json.dumps(meta).splitlines():
            print("# " + line)
    cols = []
    for r in rows:
        for k in r:
            if k not in cols:
                cols.append(k)
    w = csv.DictWriter(sys.stdout, cols, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sp = ap.add_subparsers(dest="mode", required=True)
    d = sp.add_parser("dump", help="one image")
    d.add_argument("image")
    d.add_argument("--label", help="release name, for the NAMES table")
    h = sp.add_parser("history", help="several releases of one radio")
    h.add_argument("images", nargs="+")
    for p in (d, h):
        p.add_argument("--radio", choices=RADIOS)
        p.add_argument("--format", choices=("text", "csv", "json"), default="text")
        p.add_argument("--base", type=lambda s: int(s, 0), default=LOAD)
        p.add_argument("--like", action="append", metavar="RADIO=PATH",
                       help="borrow names from another radio's image by identical entry code")
    a = ap.parse_args(argv)
    like = like_names(a.like, a.base)
    if a.mode == "dump":
        meta, rows = read_tasks(Image(read_image(a.image, a.base), a.base), a.radio)
        name_rows(a.radio, a.label or label_for(a.image), rows, like)
    else:
        meta, rows = history(a.images, a.radio, a.base, like)
    emit(meta, rows, a.format)


if __name__ == "__main__":
    main()
