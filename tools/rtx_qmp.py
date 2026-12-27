#!/usr/bin/env python3
"""
List the RTX threads of a running icom-emu machine over QMP, without GDB.

The same reading as rtx_gdb.py's rtx-threads (it imports that decoder), but
guest memory comes from QMP's `human-monitor-command` running `xp`, so no
breakpoint is set and the CPU is never stopped unless --pause asks for it.
Under -icount, guest time follows instructions, so reading memory from the
monitor leaves the run exactly as it would have been; this is rule 3 of
common/tools/re-workflow.md ("prefer GDB-free QMP polling").

Usage
-----
    rtx_qmp.py --qmp unix:/path/q.sock --rtx rtx-1.42.json           # one snapshot
    rtx_qmp.py --qmp unix:/path/q.sock --rtx body.bin --radio ic7300  # finder in-process
    rtx_qmp.py --qmp tcp:127.0.0.1:4445 --rtx X.json --thread 4       # one thread in full
    rtx_qmp.py ... --every 2 --count 30 --changes                     # poll; print changes only
    rtx_qmp.py ... --json                                             # one JSON object per snapshot

--rtx is the JSON `rtx_tasks.py dump --format json` writes for the image the
machine runs, or the decoded image itself.

Decisions
---------
* Read-only. The only QMP commands sent are qmp_capabilities,
  human-monitor-command with `xp` and `info registers`, and, with --pause
  only, `stop` and `cont`. Nothing is written to guest memory or devices.
* `xp`, not `pmemsave`. pmemsave writes a file on the QEMU host, which needs
  a path both sides can see and leaves files behind; xp works over a TCP
  monitor from another host too. Output is parsed in bulk (one xp per
  contiguous range), which reads the IC-7300's eleven stacks in well under a
  second.
* Not frozen by default. The kernel's lists can change between two reads, so
  a snapshot taken while running can be torn (a thread seen in a wait list it
  has just left). os_tsk is read first and again last; if it moved, the
  snapshot says so. --pause brackets the reads with stop and cont for an exact
  picture; under -icount that costs the guest nothing but wall time.
* Running thread's registers: `info registers` gives the CPU's current-mode
  registers. In System mode (threads run there) R13 is the thread's SP; in
  IRQ or SVC mode it is not, and that thread's stack use is left blank.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import socket
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rtx_gdb as rtx  # noqa: E402  (the decoder; imports without GDB)


class Qmp:
    def __init__(self, spec):
        kind, _, where = spec.partition(":")
        if kind == "unix":
            s = socket.socket(socket.AF_UNIX)
            s.connect(where)
        elif kind == "tcp":
            host, _, port = where.rpartition(":")
            s = socket.create_connection((host or "127.0.0.1", int(port)))
        else:
            raise SystemExit("--qmp wants unix:PATH or tcp:HOST:PORT")
        # A QMP socket serves one client at a time; a second one is accepted
        # but gets no greeting until the first leaves. Say so rather than hang:
        # the panels and fw_smoke hold their machine's QMP for the whole run.
        s.settimeout(10)
        self.f = s.makefile("rw")
        try:
            self._recv()                   # greeting
        except socket.timeout:
            raise SystemExit("QMP %s: no greeting in 10 s; another client holds it. "
                             "Give QEMU a second -qmp socket for this tool." % spec)
        s.settimeout(None)
        self.cmd("qmp_capabilities")

    def _recv(self):
        while True:
            line = self.f.readline()
            if not line:
                raise SystemExit("QMP connection closed")
            msg = json.loads(line)
            if "event" not in msg:         # events are not answers; skip them
                return msg

    def cmd(self, name, **args):
        self.f.write(json.dumps({"execute": name, "arguments": args} if args
                                else {"execute": name}) + "\n")
        self.f.flush()
        r = self._recv()
        if "error" in r:
            raise RuntimeError("%s: %s" % (name, r["error"].get("desc")))
        return r.get("return")

    def hmp(self, line):
        return self.cmd("human-monitor-command", **{"command-line": line})


XP_LINE = re.compile(r"^([0-9a-fA-F]+):((?:\s+0x[0-9a-fA-F]+)+)\s*$")


def qmp_reader(q):
    """read(addr, n) over `xp /Nwx`, word-aligned, physical addresses."""
    def read(addr, n):
        lo, hi = addr & ~3, (addr + n + 3) & ~3
        out = bytearray()
        a = lo
        while a < hi:
            count = min((hi - a) // 4, 16384)
            text = q.hmp("xp /%dwx 0x%x" % (count, a))
            got = []
            for line in text.splitlines():
                m = XP_LINE.match(line.strip())
                if m:
                    got += [int(w, 16) for w in m.group(2).split()]
            if len(got) != count:
                raise RuntimeError("xp at 0x%x: %d of %d words (%s)" % (a, len(got), count,
                                                                       text.strip()[:80]))
            out += b"".join(w.to_bytes(4, "little") for w in got)
            a += 4 * count
        return bytes(out[addr - lo: addr - lo + n])
    return read


def live_regs(q):
    """The CPU's registers from `info registers` (current mode only)."""
    text = q.hmp("info registers")
    regs = {}
    for k, v in re.findall(r"\b(R\d\d|PSR)=([0-9a-fA-F]{8})", text):
        regs[k] = int(v, 16)
    if "R15" not in regs or "PSR" not in regs:
        return None
    return dict(pc=regs["R15"], sp=regs.get("R13", 0), lr=regs.get("R14", 0), cpsr=regs["PSR"],
                **{"r%d" % i: regs["R%02d" % i] for i in range(13) if "R%02d" % i in regs})


def take(q, info, pause, scan):
    if pause:
        status = q.cmd("query-status")
        was_running = status.get("running")
        if was_running:
            q.cmd("stop")
    try:
        mem = rtx.Mem(qmp_reader(q))
        snap = rtx.snapshot(mem, info, live_regs(q), scan)
        # Torn-snapshot check: os_tsk read again, uncached, after everything else.
        again = qmp_reader(q)(info["os_tsk"], 8)
        snap["torn"] = again != mem.read(info["os_tsk"], 8)
    finally:
        if pause and was_running:
            q.cmd("cont")
    snap["mem"] = mem
    return snap


def as_json(snap):
    keep = ("task_id", "addr", "state", "state_name", "prio", "prio_base", "prio_text", "ptask",
            "name", "is_run", "is_new", "events", "waits", "timeout", "obj", "owns", "waits_on",
            "sp", "used", "hwm", "size", "stack", "top", "magic_ok", "msg")
    return dict(run=snap["run"], new=snap["new"], torn=snap.get("torn"), time=time.time(),
                threads=[{k: t[k] for k in keep} for t in snap["threads"]])


def summary_key(t):
    # State and wait only: os_tsk and the TCBs are read at different moments
    # unless --pause, so "is it os_tsk.run" flaps on a running machine.
    return (t["state_name"], t["waits_on"])


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[1].strip())
    ap.add_argument("--qmp", required=True, help="unix:PATH or tcp:HOST:PORT")
    ap.add_argument("--rtx", required=True, help="rtx_tasks.py JSON, or the decoded image")
    ap.add_argument("--radio", help="for naming threads when --rtx is an image")
    ap.add_argument("--thread", help="show one thread (task id or 0xTCB) in full")
    ap.add_argument("--current", action="store_true", help="show os_tsk.run and .new only")
    ap.add_argument("--pause", action="store_true", help="stop the VM while reading (exact snapshot)")
    ap.add_argument("--no-stack-scan", action="store_true", help="skip the high-water scan")
    ap.add_argument("--json", action="store_true", help="one JSON object per snapshot")
    ap.add_argument("--every", type=float, help="poll every N wall seconds")
    ap.add_argument("--count", type=int, default=0, help="with --every: stop after N (0 = for ever)")
    ap.add_argument("--changes", action="store_true",
                    help="with --every: after the first, print only threads whose state changed")
    a = ap.parse_args(argv)
    info = rtx.load_info(a.rtx, a.radio)
    q = Qmp(a.qmp)
    prev, n = None, 0
    while True:
        snap = take(q, info, a.pause, not a.no_stack_scan and not a.current)
        stamp = time.strftime("%H:%M:%S")
        if a.json:
            print(json.dumps(as_json(snap)), flush=True)
        elif a.thread:
            print(rtx.fmt_thread(snap["mem"], snap, info, int(a.thread, 0)))
        elif a.current:
            print(rtx.fmt_current(snap, info))
        elif a.changes and prev is not None:
            now = {t["addr"]: t for t in snap["threads"]}
            for addr, t in now.items():
                p = prev.get(addr)
                if p is None or summary_key(p) != summary_key(t):
                    print("%s thread %d %s -> %s %s" % (
                        stamp, t["task_id"], p["state_name"] if p else "(new)", t["state_name"],
                        t["waits_on"]))
            for addr in set(prev) - set(now):
                print("%s thread %d gone" % (stamp, prev[addr]["task_id"]))
        else:
            if a.every:
                print("--- %s" % stamp)
            print(rtx.fmt_threads(snap, info))
        if snap.get("torn") and not a.json and not (a.changes and prev is not None):
            print("(os_tsk changed during the read: a switch happened; use --pause for an exact snapshot)")
        sys.stdout.flush()
        prev = {t["addr"]: t for t in snap["threads"]}
        n += 1
        if not a.every or (a.count and n >= a.count):
            break
        time.sleep(a.every)


if __name__ == "__main__":
    main()
