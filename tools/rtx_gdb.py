"""
See the RTX threads of a running Icom radio image from GDB.

All four radios run Keil CMSIS-RTOS RTX 4.74 (common/firmware/rtos-and-tasks.md).
Every thread is a 52-byte task control block reachable from os_active_TCB,
and os_tsk holds the running and the next thread. This file reads those
structures out of guest memory and adds three GDB commands:

    rtx-load PATH [RADIO]   kernel addresses for the running image: the JSON
                            that `rtx_tasks.py dump --format json` writes, or
                            the decoded image itself (read with rtx_tasks.py)
    rtx-threads             one line per thread: id, state, priority, entry,
                            saved SP, stack use, and what it waits on
    rtx-current             os_tsk.run and os_tsk.new
    rtx-thread ID|0xTCB     one thread in full, with its saved registers and a
                            best-effort backtrace

Use it with the QEMU machines' gdbstub (`-gdb tcp:127.0.0.1:PORT`, and
`-icount`; see common/tools/re-workflow.md):

    gdb-multiarch -ex 'set architecture armv7' -ex 'target remote :PORT' \\
        -ex 'source tools/rtx_gdb.py' -ex 'rtx-load rtx-1.42.json'

The module also imports without GDB: rtx_qmp.py uses the same decoder over
QMP, so a thread list from either tool is the same reading of the same bytes.
It holds no Icom bytes; its constants are RTX's published layouts and values.

Decisions, and what they rest on
--------------------------------
* Addresses are never written here. They differ in every release, and
  rtx_tasks.py already finds them from the image's own structure (the RTX
  configuration block, svcThreadCreate's literal pool, the SVC handler), so
  this reads them from its JSON or runs its finder in-process.

* The wait object. A thread blocked on a semaphore, mailbox (CMSIS message
  and mail queues are RTX mailboxes) or mutex is on that object's wait list,
  which RTX keeps sorted by priority. rt_put_prio links it in both ways for
  those three kinds: p_lnk to the next waiter, p_rlnk to the previous one, and
  the first waiter's p_rlnk is the object's control block itself. So walking
  p_rlnk back until it leaves the set of known TCBs lands on the object, and
  its cb_type (1 mailbox, 2 semaphore, 3 mutex) confirms the kind. msg is not
  used for this: it holds the message being sent, or where a received one is
  to be put, not the object.

* The time-out. A thread waiting with a time-out (and every thread in
  osDelay) is also on the delay list, whose delta_time is relative to the
  entry before it. The remaining ticks are the sum of delta_time back along
  p_blnk to the list head (os_dly, the first non-TCB reached). p_blnk is NULL
  when the thread is not on the list, which is how "waits for ever" shows.

* The saved frame. Read from the SVC handler of the IC-7300 (1.42) and the
  IC-7610 (1.45), the only place either saves a context; it is ARM's HAL_CA9
  layout. From tsk_stack upwards: when the TCB's stack_frame has value 2, the
  VFP registers S0-S31 (D0-D15, 128 bytes), then FPSCR and a pad word; when
  it has value 4 (HAL_CA9's NEON build, not seen in Icom's images), D0-D31
  (256 bytes) then the same two words; then R4-R11, R0-R3, R12, LR, PC and
  CPSR, 16 words. The thread's SP before the switch is the word after CPSR.
  A thread that has never run has rt_init_stack's frame: the same 16 words,
  PC the entry and LR osThreadExit. Both radios' handlers set value 2, not 4.

* Stack use. These builds do not fill stacks with RTX's 0xCCCCCCCC watermark
  (OS_STKINIT is clear in os_stackinfo), but stacks come from os_stack_mem,
  which is zero-initialised data. So the high-water mark is the lowest word
  above the magic word that is not zero (or not 0xCCCCCCCC, if a fill is
  found). A thread that stored zeros at its deepest point reads shallower
  than it was, and a slot reused after a thread exited keeps the last
  owner's marks, so the figure is a floor and labelled "approx". The magic
  word 0xE25A2EA5 at the bottom is checked; RTX's own check is compiled out
  (OS_STKCHECK 0), so this is the only thing that will notice an overflow.

* The backtrace. The images are stripped and the code is mostly ARM with
  armcc's frame-pointer-less prologues, so GDB's own unwinder has nothing to
  go on. The backtrace here is PC, LR, then a scan of the thread's live stack
  for words that point into code just after a BL or BLX. That is the classic
  heuristic: it shows stale return addresses as well as live ones, so read it
  as "functions this thread has been in, newest first", not as a call chain.

* The running thread's registers are the CPU's, not a saved frame. If the
  CPU is in System mode (where these threads run, OS_RUNPRIV) its SP is the
  thread's; in SVC or IRQ mode the thread's SP is banked away from the
  gdbstub, and its stack use is not reported rather than guessed.
"""
from __future__ import annotations

import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

MAGIC_WORD = 0xE25A2EA5      # rt_init_stack writes it at stack[0]
MAGIC_PATTERN = 0xCCCCCCCC   # RTX's stack-fill pattern when OS_STKINIT is set
TCB_SIZE = 52
IDLE_ID = 255                # the idle demon's task id; its TCB is not in os_active_TCB

# RTX 4 task states (rt_Task.h).
STATES = {0: "inactive", 1: "ready", 2: "running", 3: "delay", 4: "interval",
          5: "wait-or", 6: "wait-and", 7: "wait-sem", 8: "wait-mbx", 9: "wait-mut"}
WAIT_OBJ = {7: (2, "semaphore"), 8: (1, "mailbox"), 9: (3, "mutex")}   # state: (cb_type, name)
# A mailbox's state byte says which side is queued (rt_Mailbox.c, rt_CMSIS.c).
MBX_SIDE = {1: "receive, empty", 2: "send, full", 3: "mail alloc, pool empty"}
OS_PRIORITY = {-3: "Idle", -2: "Low", -1: "BelowNormal", 0: "Normal",
               1: "AboveNormal", 2: "High", 3: "Realtime"}

# struct OS_TCB, 52 bytes, Keil's Cortex layout (rtos-and-tasks.md, "The task control block").
TCB_FMT = "<BBBBIIIIHHHHIIBBHIII"
TCB_FIELDS = ("cb_type", "state", "prio", "task_id", "p_lnk", "p_rlnk", "p_dlnk", "p_blnk",
              "delta_time", "interval_time", "events", "waits", "msg", "p_mlnk",
              "prio_base", "stack_frame", "priv_stack", "tsk_stack", "stack", "ptask")
assert struct.calcsize(TCB_FMT) == TCB_SIZE

FRAME_REGS = ("r4", "r5", "r6", "r7", "r8", "r9", "r10", "r11",
              "r0", "r1", "r2", "r3", "r12", "lr", "pc", "cpsr")
CPU_MODES = {0x10: "usr", 0x11: "fiq", 0x12: "irq", 0x13: "svc", 0x16: "mon",
             0x17: "abt", 0x1a: "hyp", 0x1b: "und", 0x1f: "sys"}


# --------------------------------------------------------------- kernel addresses

def _int(v):
    return int(v, 16) if isinstance(v, str) and v else v


def load_info(path, radio=None):
    """Kernel addresses and the thread catalogue for one image: from
    rtx_tasks.py's JSON, or by running its finder on the image itself."""
    with open(path, "rb") as f:
        head = f.read(1)
    if head in (b"{", b"["):
        with open(path) as f:
            doc = json.load(f)
    else:
        sys.path.insert(0, HERE)
        import rtx_tasks
        img = rtx_tasks.Image(rtx_tasks.read_image(path))
        meta, rows = rtx_tasks.read_tasks(img, radio)
        rtx_tasks.name_rows(radio, rtx_tasks.label_for(path), rows)
        doc = dict(meta=meta, tasks=rows)
    m = doc["meta"]
    need = ("os_tsk", "os_active_TCB", "thread_slots")
    missing = [k for k in need if not m.get(k)]
    if missing:
        raise ValueError("%s: rtx_tasks.py did not find %s" % (path, ", ".join(missing)))
    if m.get("tcb_size") not in (None, TCB_SIZE):
        raise ValueError("TCB is %s bytes, this reads RTX's 52-byte layout" % m["tcb_size"])
    rule = m.get("priority_rule") or dict(kind="int16", add=4)
    entries = {}
    for t in doc.get("tasks", []):
        entries.setdefault(_int(t["entry"]), dict(name=t.get("name") or "",
                                                  tpriority=t.get("tpriority"),
                                                  stack=t.get("stack")))
    return dict(
        os_tsk=_int(m["os_tsk"]), os_active_TCB=_int(m["os_active_TCB"]),
        slots=int(m["thread_slots"]), default_stack=int(m.get("default_stack") or 800),
        rule=rule, base=_int(m.get("image_base")) or 0x20005000,
        code_end=_int(m.get("config")) or 0, entries=entries, source=path,
        rtx=m.get("rtx_version"))


def prio_text(prio, rule):
    """The kernel priority, and what the record stored to get it: an
    osPriority name on the IC-7300 and IC-7610, Icom's own byte (kernel
    priority - 1) on the IC-9700 and IC-705, which replaced RTX's check."""
    if prio == 0:
        return "0 idle"
    v = prio - rule.get("add", 4)
    if rule.get("kind") == "uint8":
        return "%d (Icom %d)" % (prio, v)
    return "%d (%s)" % (prio, OS_PRIORITY.get(v, "osPriority %+d" % v))


# ---------------------------------------------------------------------- memory

class Mem:
    """Little-endian reads from guest memory over a read(addr, n) callable,
    with a per-snapshot cache so a TCB read twice is fetched once."""

    def __init__(self, read):
        self._read = read
        self._cache = {}

    def read(self, addr, n):
        key = (addr, n)
        if key not in self._cache:
            self._cache[key] = bytes(self._read(addr, n))
        return self._cache[key]

    def u32(self, addr):
        return struct.unpack("<I", self.read(addr, 4))[0]

    def u16(self, addr):
        return struct.unpack("<H", self.read(addr, 2))[0]


# ------------------------------------------------------------------ the decoder

def read_tcb(mem, addr):
    t = dict(zip(TCB_FIELDS, struct.unpack(TCB_FMT, mem.read(addr, TCB_SIZE))))
    t["addr"] = addr
    return t


def frame_layout(stack_frame):
    """Bytes of VFP state below the 16-word core frame (see the docstring)."""
    if stack_frame & 4:
        return 256 + 8
    if stack_frame & 2:
        return 128 + 8
    return 0


def saved_regs(mem, t):
    """The registers a switched-out thread's frame holds, and its SP."""
    base = t["tsk_stack"] + frame_layout(t["stack_frame"])
    words = struct.unpack("<16I", mem.read(base, 64))
    regs = dict(zip(FRAME_REGS, words))
    regs["sp"] = base + 64
    return regs


def snapshot(mem, info, live=None, scan_stacks=True):
    """Every thread, decoded. 'live' is the CPU's registers (pc, sp, lr,
    cpsr), used for the running thread instead of its stale frame."""
    run, new = struct.unpack("<II", mem.read(info["os_tsk"], 8))
    table = struct.unpack("<%dI" % info["slots"], mem.read(info["os_active_TCB"], 4 * info["slots"]))
    tcbs = {}
    for a in table:
        if a:
            tcbs[a] = read_tcb(mem, a)
    # The idle demon's TCB is in no table; it is found when os_tsk points at
    # it and remembered, so it does not drop out of a list taken while busy.
    for a in (run, new, info.get("idle")):
        if a and a not in tcbs:
            t = read_tcb(mem, a)
            if t["task_id"] == IDLE_ID:
                tcbs[a] = t
                info["idle"] = a
    out = []
    for a, t in tcbs.items():
        t["is_run"], t["is_new"] = a == run, a == new
        t["state_name"] = STATES.get(t["state"], "state %d" % t["state"])
        t["prio_text"] = prio_text(t["prio"], info["rule"])
        e = info["entries"].get(t["ptask"] & ~1, {})
        t["name"] = e.get("name") or ("idle demon" if t["task_id"] == IDLE_ID else "")
        t["size"] = t["priv_stack"] or info["default_stack"]
        t["top"] = (t["stack"] + t["size"]) & ~7
        _wait(mem, t, tcbs)
        _stack(mem, t, live if t["is_run"] else None, scan_stacks)
        out.append(t)
    out.sort(key=lambda t: t["task_id"])
    return dict(run=run, new=new, threads=out, slots=info["slots"],
                used=sum(1 for a in table if a))


def _wait(mem, t, tcbs):
    w = []
    # The delay list: remaining ticks = own delta + every predecessor's.
    t["timeout"] = None
    if t["p_blnk"]:
        ticks, p, n = t["delta_time"], t["p_blnk"], 0
        while p in tcbs and n < 64:
            ticks += tcbs[p]["delta_time"]
            p, n = tcbs[p]["p_blnk"], n + 1
        t["timeout"] = ticks
    t["obj"] = None
    st = t["state"]
    if st in WAIT_OBJ:
        want, kind = WAIT_OBJ[st]
        p, n = t["p_rlnk"], 0
        while p in tcbs and n < 64:
            p, n = tcbs[p]["p_rlnk"], n + 1
        o = dict(addr=p, kind=kind, ahead=n)
        if p:
            cb = mem.read(p, 16)
            o["cb_type"] = cb[0]
            if cb[0] != want:
                o["note"] = "cb_type %d, expected %d" % (cb[0], want)
            if kind == "mailbox":
                _, mst, _, _, _, first, last, count, size = struct.unpack("<BBBBIHHHH", cb)
                o["detail"] = "%s, %d/%d" % (MBX_SIDE.get(mst, "state %d" % mst), count, size)
            elif kind == "semaphore":
                _, mask, tokens = struct.unpack("<BBH", cb[:4])
                o["detail"] = "%d tokens" % tokens
            else:
                level, owner = struct.unpack_from("<H", cb, 2)[0], struct.unpack_from("<I", cb, 8)[0]
                ow = tcbs.get(owner)
                o["owner"] = owner
                o["detail"] = "held by %s, level %d" % (
                    ("thread %d" % ow["task_id"]) if ow else "0x%08x" % owner, level)
        t["obj"] = o
        w.append("%s @0x%08x (%s%s)" % (kind, p, o.get("detail", "?"),
                                        "; " + o["note"] if "note" in o else ""))
    elif st in (5, 6):
        hit = t["events"] & t["waits"]
        w.append("event flags %s 0x%04x (pending 0x%04x)" %
                 ("any of" if st == 5 else "all of", t["waits"], t["events"]))
        if hit and st == 5:
            w[-1] += ", satisfied"
    elif st == 3:
        w.append("osDelay")
    elif st == 4:
        w.append("interval %d ticks" % t["interval_time"])
    if st >= 3:
        w.append("%d ticks left" % t["timeout"] if t["timeout"] is not None else "no time-out")
    # Mutexes this thread owns (MUCB.p_mlnk at +12): what a priority
    # inversion or a deadlock needs next to the waits.
    owned, p, n = [], t["p_mlnk"], 0
    while p and n < 16:
        owned.append(p)
        p, n = mem.u32(p + 12), n + 1
    t["owns"] = owned
    t["waits_on"] = ", ".join(w)


def _stack(mem, t, live, scan):
    t["magic_ok"] = t["stack"] != 0 and mem.u32(t["stack"]) == MAGIC_WORD
    t["regs"] = None
    t["sp"] = None
    if t["is_run"]:
        if live and (live.get("cpsr", 0) & 0x1f) in (0x10, 0x1f):
            t["regs"] = dict(live)
            t["sp"] = live["sp"]
        t["sp_note"] = ("live" if t["sp"] is not None else
                        "running; CPU in %s mode" % CPU_MODES.get((live or {}).get("cpsr", 0) & 0x1f, "?")
                        if live else "running; no CPU registers")
    elif t["tsk_stack"]:
        t["regs"] = saved_regs(mem, t)
        t["sp"] = t["regs"]["sp"]
        t["sp_note"] = "saved"
    t["used"] = t["top"] - t["sp"] if t["sp"] and t["stack"] <= t["sp"] <= t["top"] else None
    t["hwm"] = t["fill"] = None
    if scan and t["stack"]:
        n = (t["top"] - t["stack"] - 4) // 4
        words = struct.unpack("<%dI" % n, mem.read(t["stack"] + 4, 4 * n)) if n > 0 else ()
        fill = MAGIC_PATTERN if words and words[0] == MAGIC_PATTERN else 0
        first = next((i for i, w in enumerate(words) if w != fill), n)
        t["hwm"] = t["top"] - (t["stack"] + 4 + 4 * first)
        t["fill"] = fill


def is_return(mem, info, v):
    """Is v just after a BL or BLX in code? (ARM: BL, BLX imm, BLX reg;
    Thumb: 32-bit BL/BLX, 16-bit BLX reg.)"""
    a = v & ~1
    if not (info["base"] + 4 <= a < (info["code_end"] or info["base"] + 0x400000)):
        return False
    try:
        if v & 1:
            h1, h2 = struct.unpack("<HH", mem.read(a - 4, 4))
            return ((h1 & 0xF800) == 0xF000 and (h2 & 0xC000) == 0xC000) or (h2 & 0xFF87) == 0x4780
        if v & 3:
            return False
        w = mem.u32(a - 4)
        return ((w & 0x0F000000) == 0x0B000000 and w >> 28 != 0xF) or (w >> 25) == 0x7D \
            or (w & 0x0FFFFFF0) == 0x012FFF30
    except Exception:
        return False


def backtrace(mem, info, t, limit=16):
    """PC, LR, then return-address candidates from the live stack."""
    r = t.get("regs")
    if not r:
        return []
    out = [("pc", r["pc"]), ("lr", r["lr"])]
    sp, top = r["sp"], t["top"]
    if not (t["stack"] <= sp < top):
        return out
    n = (top - sp) // 4
    words = struct.unpack("<%dI" % n, mem.read(sp, 4 * n))
    for i, v in enumerate(words):
        if len(out) >= limit + 2:
            break
        if v not in (r["pc"], r["lr"]) and is_return(mem, info, v):
            out.append(("sp+0x%x" % (4 * i), v))
    return out


# ------------------------------------------------------------------ formatting

def where(info, addr):
    a = addr & ~1
    e = info["entries"].get(a)
    if e and e.get("name"):
        return " <%s>" % e["name"]
    return " <entry of a thread>" if e else ""


def fmt_threads(snap, info):
    L = ["RTX %s: %d threads, %d of %d slots, run=0x%08x new=0x%08x%s" % (
        info.get("rtx") or "4", len(snap["threads"]), snap["used"], snap["slots"],
        snap["run"], snap["new"], "" if snap["run"] == snap["new"] else " (switch pending)")]
    L.append("%3s %-10s %-9s %-16s %-10s %-10s %-17s %s" % (
        "id", "tcb", "state", "prio", "entry", "sp", "stack used/size", "waits on / name"))
    for t in snap["threads"]:
        st = t["state_name"] + ("*" if t["is_new"] and not t["is_run"] else "")
        use = "%s/%d" % (t["used"] if t["used"] is not None else "?", t["size"])
        if t["hwm"] is not None:
            use += " hw%d" % t["hwm"]
        if not t["magic_ok"]:
            use += " MAGIC!"
        tail = t["waits_on"] or "-"
        if t["name"]:
            tail += "  [" + t["name"] + "]"
        L.append("%3d 0x%08x %-9s %-16s 0x%08x %-10s %-17s %s" % (
            t["task_id"], t["addr"], st, t["prio_text"], t["ptask"] & ~1,
            "0x%08x" % t["sp"] if t["sp"] else "-", use, tail))
    L.append("(* = os_tsk.new; hw = high-water bytes, approx; MAGIC! = stack magic overwritten)")
    return "\n".join(L)


def fmt_current(snap, info):
    by = {t["addr"]: t for t in snap["threads"]}
    L = []
    for k in ("run", "new"):
        a = snap[k]
        t = by.get(a)
        L.append("os_tsk.%-3s = 0x%08x  %s" % (k, a, (
            "thread %d, %s, prio %s, entry 0x%08x%s" % (
                t["task_id"], t["state_name"], t["prio_text"], t["ptask"], where(info, t["ptask"])))
            if t else "(not a known TCB)"))
    return "\n".join(L)


def fmt_thread(mem, snap, info, key):
    t = next((x for x in snap["threads"] if key in (x["task_id"], x["addr"])), None)
    if not t:
        return "no thread %s" % (("0x%08x" % key) if key > 255 else key)
    L = ["thread %d  TCB 0x%08x  %s%s%s" % (
        t["task_id"], t["addr"], t["state_name"], "  (os_tsk.run)" if t["is_run"] else "",
        "  (os_tsk.new)" if t["is_new"] else "")]
    L.append("  entry       0x%08x%s (%s)" % (t["ptask"] & ~1, where(info, t["ptask"]),
                                             "thumb" if t["ptask"] & 1 else "arm"))
    L.append("  priority    %s, base %s" % (t["prio_text"], prio_text(t["prio_base"], info["rule"])))
    L.append("  waits on    %s" % (t["waits_on"] or "-"))
    if t["obj"]:
        L.append("  wait list   %d thread(s) ahead of it" % t["obj"]["ahead"])
    L.append("  events      0x%04x  waits 0x%04x  msg 0x%08x" % (t["events"], t["waits"], t["msg"]))
    L.append("  delay list  delta %d, p_blnk 0x%08x%s" % (
        t["delta_time"], t["p_blnk"], "" if t["p_blnk"] else " (not on it)"))
    if t["owns"]:
        L.append("  owns mutex  " + " ".join("0x%08x" % m for m in t["owns"]))
    L.append("  stack       0x%08x..0x%08x (%d bytes), magic %s" % (
        t["stack"], t["top"], t["size"], "ok" if t["magic_ok"] else "OVERWRITTEN"))
    L.append("  sp          %s (%s), used %s, high-water %s%s" % (
        "0x%08x" % t["sp"] if t["sp"] else "-", t.get("sp_note", ""),
        t["used"] if t["used"] is not None else "?", t["hwm"] if t["hwm"] is not None else "?",
        " (approx, fill 0x%08x)" % t["fill"] if t["fill"] is not None else ""))
    sf = t["stack_frame"]
    L.append("  stack_frame 0x%02x: %s" % (sf, "VFP D0-D31 + FPSCR saved" if sf & 4 else
                                           "VFP D0-D15 + FPSCR saved" if sf & 2 else "core registers only"))
    r = t["regs"]
    if r:
        names = ["r0", "r1", "r2", "r3", "r4", "r5", "r6", "r7", "r8", "r9", "r10", "r11",
                 "r12", "sp", "lr", "pc", "cpsr"]
        vals = ["%-4s %08x" % (n, r[n]) for n in names if n in r]
        for i in range(0, len(vals), 4):
            L.append("    " + "   ".join(vals[i:i + 4]))
        if "cpsr" in r:
            L.append("    cpsr: %s mode, %s state" % (CPU_MODES.get(r["cpsr"] & 0x1f, "?"),
                                                    "thumb" if r["cpsr"] & 0x20 else "arm"))
        L.append("  backtrace (heuristic: PC, LR, then code addresses after a call on the stack)")
        for i, (src, v) in enumerate(backtrace(mem, info, t)):
            L.append("    #%-2d 0x%08x  %-8s%s" % (i, v & ~1 if src != "pc" else v, src, where(info, v)))
    else:
        L.append("  registers   %s" % t.get("sp_note", "none"))
    return "\n".join(L)


# ------------------------------------------------------------------- GDB glue

try:
    import gdb  # noqa: F401
except ImportError:
    gdb = None

if gdb is not None:
    _state = dict(info=None)

    def _info():
        if _state["info"] is None:
            p = os.environ.get("RTX_JSON")
            if not p:
                raise gdb.GdbError("rtx: run rtx-load PATH first (or set RTX_JSON)")
            _state["info"] = load_info(p, os.environ.get("RTX_RADIO"))
        return _state["info"]

    def _mem():
        inf = gdb.selected_inferior()
        return Mem(lambda a, n: inf.read_memory(a, n).tobytes())

    def _live():
        """The CPU's registers, only if the target is stopped in a frame."""
        try:
            f = gdb.selected_frame()
            return {k: int(f.read_register(k)) & 0xFFFFFFFF for k in ("pc", "sp", "lr", "cpsr")}
        except gdb.error:
            return None

    class RtxLoad(gdb.Command):
        """rtx-load PATH [RADIO]: kernel addresses from rtx_tasks.py's JSON, or a decoded image."""

        def __init__(self):
            super().__init__("rtx-load", gdb.COMMAND_DATA, gdb.COMPLETE_FILENAME)

        def invoke(self, arg, from_tty):
            a = gdb.string_to_argv(arg)
            if not a:
                raise gdb.GdbError("usage: rtx-load PATH [RADIO]")
            try:
                _state["info"] = load_info(a[0], a[1] if len(a) > 1 else None)
            except (OSError, ValueError, SystemExit) as e:
                raise gdb.GdbError("rtx-load: %s" % e)
            i = _state["info"]
            print("RTX %s: os_tsk 0x%08x, os_active_TCB 0x%08x, %d slots, %d known entries" % (
                i["rtx"], i["os_tsk"], i["os_active_TCB"], i["slots"], len(i["entries"])))

    class RtxThreads(gdb.Command):
        """rtx-threads [--no-stack-scan]: every RTX thread, one line each."""

        def __init__(self):
            super().__init__("rtx-threads", gdb.COMMAND_DATA)

        def invoke(self, arg, from_tty):
            info = _info()
            snap = snapshot(_mem(), info, _live(), "--no-stack-scan" not in arg)
            print(fmt_threads(snap, info))

    class RtxCurrent(gdb.Command):
        """rtx-current: os_tsk.run and os_tsk.new."""

        def __init__(self):
            super().__init__("rtx-current", gdb.COMMAND_DATA)

        def invoke(self, arg, from_tty):
            info = _info()
            print(fmt_current(snapshot(_mem(), info, _live(), False), info))

    class RtxThread(gdb.Command):
        """rtx-thread ID|0xTCB: one thread in detail, with a heuristic backtrace."""

        def __init__(self):
            super().__init__("rtx-thread", gdb.COMMAND_DATA)

        def invoke(self, arg, from_tty):
            if not arg.strip():
                raise gdb.GdbError("usage: rtx-thread ID|0xTCB")
            info = _info()
            mem = _mem()
            snap = snapshot(mem, info, _live(), True)
            print(fmt_thread(mem, snap, info, int(arg.strip(), 0)))

    RtxLoad()
    RtxThreads()
    RtxCurrent()
    RtxThread()
