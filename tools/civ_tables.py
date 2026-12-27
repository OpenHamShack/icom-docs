#!/usr/bin/env python3
"""
Read the CI-V command tables out of a decoded Icom main image.

The IC-7300, IC-9700, IC-705 and IC-7610 all accept CI-V commands through
the same two tables: a command table with one 8-byte entry per command byte,
and a handler table with one 16-byte row per (command, sub-command) pair.
common/civ/civ-engine.md describes them. This script finds both tables in an
image the user supplies, walks every entry and prints one row per
(command, sub-command): the bytes, the handler row, the flags word decoded
into its permission bits and length limits, and the three handler addresses.

It holds no Icom bytes. Everything it prints comes from the image it is
given; the only constants in it are the integers 1 to 7 (the signature
below), the load address, generic ARM instruction encodings, and the table
addresses already published in civ-engine.md (used only as a fallback, and
only after the bytes there pass the same structural check).

Usage
-----
    civ_tables.py dump --radio ic9700 main.bin [--format csv|json]
    civ_tables.py history --radio ic9700 IMAGE... [--format csv|json]

`dump` reads one image. `history` reads several releases of one radio and
reports, for every (command, sub-command), the first and last release that
has it, together with the newest release's handler addresses. A release's
name is taken from LABEL=PATH if given, otherwise from the path: a file
named like 705E140.main.bin gives "E1.40", a directory named 1.50-E or
1.42 gives that name.

Decisions, and what they assume
-------------------------------
* Finding the command table. Commands 00 to 06 exist on every radio and
  have no sub-commands, so the table always starts with seven entries whose
  base indexes are 1 to 7 and whose list pointers are null: the 32-bit
  words 1, 0, 2, 0 ... 7, 0. That 56-byte pattern has occurred exactly once
  in every image read (10 IC-7300, 31 IC-9700, 24 IC-705, 3 IC-7610
  releases). A search for an address would break on the next release;
  this does not. If the pattern is missing or ambiguous, the addresses in
  KNOWN_TABLES are tried, and each is accepted only if its first seven
  entries have that same shape.

* Counting the slots. The table is indexed by command byte, so its length
  is the dispatcher's upper bound, not something stored beside it. The
  script reads the lookup function (the code whose literal pool holds the
  table's address) and takes the bound from its `cmp rN, #imm` followed by
  an unsigned branch. It then checks that the handler table starts exactly
  8 x slots bytes on, by finding that address in the same literal pool. If
  the code cannot be read, it falls back to walking entries until a base
  index goes backwards, which is the method civ-engine.md gives by hand.

* Decoding the flags word. The four radios pack the read length and the
  set minimum and maximum data lengths at different bit positions, and the
  positions move between releases: the IC-9700 and the IC-7300 from 1.42
  at bits 7, 9 and 14; the IC-7300 up to 1.41 at 6, 8 and 13; the IC-705 at
  7, 10 and 16; the IC-7610 at 13, 15 and 20 (1.44 on) and 10, 12 and 17
  (1.30). A table of positions per radio would have been silently wrong
  for the older IC-7300 releases, so instead the script reads the three
  `ubfx` instructions in the lookup function, in the order the dispatcher
  uses them: read length, set minimum, set maximum. The permission bits
  are reported as the raw low bits plus the `tst` masks the lookup applies
  to the flags, so a reader can see which bits the code actually tests.

* Sub-commands. A list is a byte string ended by FD. Entries are as long
  as the command entry's length byte says (2 for `20` and `24` on the
  IC-9700 and IC-705, whose lookups compare that many bytes); a zero length
  with a non-null pointer means one byte. The IC-7610 stores 0 throughout
  and the IC-7300 1, and both lookups ignore the byte and match one. A leading
  FE is not a sub-command: it marks the row the dispatcher falls back to
  when the frame has no sub-command, or its next byte matches nothing in
  the list, in which case every byte after the command is data. The FE
  row is therefore reported with an empty sub-command and kind "fallback".

* The 1A 05 SET menu has a table of its own, reached through the 1A 05
  handler rather than the command table. The script follows the handler's
  first call to the item lookup, takes the highest item from its bound
  compare and reads one 4-byte entry per item (see read_menu). Item
  numbers are stable between releases (new items are appended; Icom's
  2019 and 2023 IC-9700 guides agree), but the identifiers inside the
  entries are renumbered, so history compares items by number only.
  The 25/26 VFO byte is decoded inside the handler, so those are one row.

* The code reader understands only the handful of ARM (A32) encodings it
  needs: push, bl, pc-relative ldr, movw, cmp and tst, conditional branch
  and ubfx. The lookups are ARM code in every release read; if a future
  build moved one to Thumb, the code-derived fields would come out null
  rather than guessed.
"""
from __future__ import annotations

import argparse
import collections
import csv
import json
import os
import re
import struct
import sys

LOAD = 0x20005000  # load address of the decoded main image on all four radios

# Published in common/civ/civ-engine.md, the IC-9700 version notes and the
# per-radio civ-commands.md pages. Used only if the signature search
# fails, and only after the same structural check the search applies.
KNOWN_TABLES = {
    "ic7300": [0x2017AC3C, 0x2017B284, 0x2017B294, 0x2017B32C, 0x2017CA04,
               0x2017CBEC, 0x2017DB7C, 0x20188E10, 0x2018A274, 0x2018AA2C],
    "ic9700": [0x20288A98, 0x2028A010, 0x2028EB34, 0x2028FB7C, 0x202C7A44,
               0x202C811C, 0x202D4084, 0x202D53E4, 0x202D5854, 0x202E10B8,
               0x202E10C8, 0x202E1110, 0x202E1138, 0x202E8E4C, 0x202E8E5C],
    "ic705": [0x202CC68C, 0x202CE58C, 0x202CE93C, 0x202CE824, 0x202CF3EC,
              0x202CF304, 0x202CFDB8, 0x202CFCD0, 0x202DFF0C, 0x202DFE24,
              0x202E015C, 0x202E0074, 0x202E157C, 0x202E1494, 0x202E1584,
              0x202E14A4, 0x202EAB68, 0x202EAA80, 0x202EADC0, 0x202EACE0,
              0x202EEAC0, 0x202EE9E0, 0x202DAA00, 0x202DA920],
    "ic7610": [0x2010BE1C, 0x20115F00],
}
RADIOS = sorted(KNOWN_TABLES)

SIGNATURE = b"".join(struct.pack("<II", i, 0) for i in range(1, 8))


class Image:
    def __init__(self, data: bytes, base: int = LOAD):
        self.b = data
        self.base = base
        self.end = base + len(data)

    def has(self, va: int, n: int = 1) -> bool:
        return self.base <= va and va + n <= self.end

    def u8(self, va: int) -> int:
        return self.b[va - self.base]

    def u32(self, va: int) -> int:
        return struct.unpack_from("<I", self.b, va - self.base)[0]

    def find_all(self, pat: bytes, align: int = 1):
        i = self.b.find(pat)
        while i >= 0:
            if i % align == 0:
                yield self.base + i
            i = self.b.find(pat, i + 1)


# ---------------------------------------------------------------- ARM reading

def _imm12(w: int) -> int:
    rot = ((w >> 8) & 0xF) * 2
    v = w & 0xFF
    return ((v >> rot) | (v << (32 - rot))) & 0xFFFFFFFF if rot else v


def is_push(w):      # stmdb sp!, {..., lr}
    return (w & 0xFFFF4000) == 0xE92D4000


def ldr_lit(w, pc):  # ldr rX, [pc, #+-imm] -> literal address, else None
    if (w & 0xFF7F0000) == 0xE51F0000:
        off = w & 0xFFF
        return pc + 8 + (off if w & 0x00800000 else -off)
    return None


def cmp_imm(w):      # cmp rN, #imm -> (rn, imm)
    if (w & 0xFFF0F000) == 0xE3500000:
        return (w >> 16) & 0xF, _imm12(w)
    return None


def cmp_reg(w):      # cmp rN, rM -> (rn, rm)
    if (w & 0xFFF0FFF0) == 0xE1500000:
        return (w >> 16) & 0xF, w & 0xF
    return None


def movw_imm(w):     # movw rD, #imm16 -> (rd, imm)
    if (w & 0xFFF00000) == 0xE3000000:
        return (w >> 12) & 0xF, ((w >> 4) & 0xF000) | (w & 0xFFF)
    return None


def tst_imm(w):      # tst rN, #imm
    if (w & 0xFFF0F000) == 0xE3100000:
        return (w >> 16) & 0xF, _imm12(w)
    return None


def bl_target(w, pc):  # bl <imm> (ARM to ARM) -> target, else None
    if (w & 0xFF000000) == 0xEB000000:
        off = w & 0xFFFFFF
        if off & 0x800000:
            off -= 0x1000000
        return pc + 8 + 4 * off
    return None


def ubfx(w):         # ubfx rd, rn, #lsb, #width -> (lsb, width)
    if (w & 0xFFE00070) == 0xE7E00050:
        return (w >> 7) & 0x1F, ((w >> 16) & 0x1F) + 1
    return None


def bcond(w):        # conditional branch -> condition code
    if (w & 0x0F000000) == 0x0A000000 and (w >> 28) != 0xE:
        return w >> 28
    return None


COND_NE, COND_CS, COND_CC, COND_HI = 1, 2, 3, 8


def literal_refs(img: Image, value: int):
    """Addresses of 4-aligned words equal to value (literal-pool cells)."""
    return list(img.find_all(struct.pack("<I", value), align=4))


def ldr_sites(img: Image, lit: int, reach: int = 4096):
    """ARM instructions that load the literal at lit."""
    out = []
    for pc in range(max(img.base, (lit - reach) & ~3), min(img.end - 4, lit + reach), 4):
        if ldr_lit(img.u32(pc), pc) == lit:
            out.append(pc)
    return out


def function_bounds(img: Image, site: int, limit: int = 0x1000):
    """Nearest push at or before site, up to the next push after it."""
    start = site
    while start > site - limit and not is_push(img.u32(start)):
        start -= 4
    end = site + 4
    while end < site + limit and img.has(end, 4) and not is_push(img.u32(end)):
        end += 4
    return start, end


def read_lookup(img: Image, table: int):
    """Read the lookup function that indexes the command table.

    Returns a dict with the function start, the bound (number of slots), a
    prefix command handled ahead of the bound test (the IC-7610's 29), the
    handler-table literal, the ubfx fields and the tst masks applied to the
    handler row. Any field it cannot find is None.
    """
    res = dict(function=None, bound=None, prefix=None, handler_literal=None,
               fields=[], flag_tests=[], literal_cells=[])
    for lit in literal_refs(img, table):
        sites = ldr_sites(img, lit)
        if not sites:
            continue
        res["literal_cells"].append(lit)
        start, end = function_bounds(img, sites[0])
        res["function"] = start
        words = [(pc, img.u32(pc)) for pc in range(start, end, 4)]
        for i, (pc, w) in enumerate(words[:-1]):
            c = cmp_imm(w)
            nxt = bcond(words[i + 1][1])
            # Command bytes sit in 0x20..0x3f; F0 (an early escape every
            # radio tests) and small state values fall outside that range.
            if c and 0x20 <= c[1] < 0x40:
                if nxt in (COND_CC, COND_CS) and res["bound"] is None:
                    res["bound"] = c[1]
                elif nxt == COND_NE and res["prefix"] is None:
                    res["prefix"] = c[1]
        # Every pc-relative literal the function loads, to find the handler
        # table among them.
        lits = {ldr_lit(w, pc) for pc, w in words} - {None}
        res["_lits"] = {img.u32(l) for l in lits if img.has(l, 4)}
        # Flags tests and ubfx fields: only those after the handler table
        # is loaded belong to the row; the IC-9700 and IC-705 test unrelated
        # state bytes earlier in the function.
        res["_words"] = words
        break
    return res


def finish_lookup(img: Image, look: dict, handler_table: int):
    words = look.pop("_words", [])
    lits = look.pop("_lits", set())
    look["handler_literal"] = handler_table if handler_table in lits else None
    after = None
    for pc, w in words:
        l = ldr_lit(w, pc)
        if l is not None and img.has(l, 4) and img.u32(l) == handler_table:
            after = pc
            break
    if after is None:
        return look
    for pc, w in words:
        if pc <= after:
            continue
        t = tst_imm(w)
        if t and t[1] not in look["flag_tests"]:
            look["flag_tests"].append(t[1])
        u = ubfx(w)
        if u:
            look["fields"].append(u)
    look["fields"] = look["fields"][-3:]
    return look


# ------------------------------------------------------------- table reading

def plausible_start(img: Image, va: int) -> bool:
    if not img.has(va, 56):
        return False
    return all(img.u32(va + 8 * i) & 0xFF == i + 1 and img.u32(va + 8 * i + 4) == 0
               for i in range(7))


def walk_slots(img: Image, table: int, cap: int = 64) -> int:
    """Hand method from civ-engine.md: stop where a base index goes back."""
    last = 0
    for n in range(cap):
        base = img.u8(table + 8 * n)
        if base and base < last:
            return n
        last = max(last, base)
    return cap


def find_table(img: Image, radio: str | None):
    hits = [va for va in img.find_all(SIGNATURE, align=4)]
    if len(hits) == 1:
        return hits[0], "signature"
    for va in KNOWN_TABLES.get(radio or "", []):
        if plausible_start(img, va):
            return va, "known address (signature %s)" % ("absent" if not hits else "ambiguous")
    raise SystemExit("no CI-V command table found (signature hits: %d)" % len(hits))


def sub_list(img: Image, ptr: int, length: int):
    """FD-ended list of sub-commands; length 0 with a pointer means 1."""
    n = length or 1
    subs, q = [], ptr
    while img.u8(q) != 0xFD:
        subs.append(bytes(img.b[q - img.base:q - img.base + n]))
        q += n
        if len(subs) > 255:
            raise ValueError("unterminated sub-command list at 0x%08x" % ptr)
    return subs


def bits(v: int, lsb: int, width: int) -> int:
    return (v >> lsb) & ((1 << width) - 1)


def read_tables(img: Image, radio: str | None = None):
    table, how = find_table(img, radio)
    look = read_lookup(img, table)
    slots = look["bound"]
    walked = walk_slots(img, table)
    if slots is None:
        slots = walked
    handler = table + 8 * slots
    look = finish_lookup(img, look, handler)
    fields = look["fields"] if len(look["fields"]) == 3 else None

    rows = []
    for cmd in range(slots):
        e = table + 8 * cmd
        base, length, ptr = img.u8(e), img.u8(e + 1), img.u32(e + 4)
        if base == 0:
            continue
        if ptr == 0:
            entries = [("", "none")]
        else:
            entries = []
            for pos, s in enumerate(sub_list(img, ptr, length)):
                if pos == 0 and s[0] == 0xFE:
                    entries.append(("", "fallback"))
                else:
                    entries.append((s.hex().upper(), "sub"))
        for pos, (sub, kind) in enumerate(entries):
            r = handler + 16 * (base + pos)
            flags, setf, readf, pre = struct.unpack_from("<IIII", img.b, r - img.base)
            row = dict(cmd="%02X" % cmd, sub=sub, item="", kind=kind, row=base + pos,
                       flags="0x%08x" % flags, perm=flags & 3,
                       set="0x%08x" % setf if setf else "",
                       read="0x%08x" % readf if readf else "",
                       precheck="0x%08x" % pre if pre else "")
            if fields:
                row["read_len"] = bits(flags, *fields[0])
                row["set_min"] = bits(flags, *fields[1])
                row["set_max"] = bits(flags, *fields[2])
            row["other_bits"] = ",".join(
                str(b) for b in range(2, 32)
                if flags >> b & 1 and not (fields and any(l <= b < l + w for l, w in fields)))
            rows.append(row)

    menu = None
    for r in rows:
        if r["cmd"] == "1A" and r["sub"] == "05" and r["set"]:
            menu = read_menu(img, int(r["set"], 16))
    if menu:
        for it in menu["items"]:
            rows.append(dict(cmd="1A", sub="05", item=it["item"], kind="menu",
                             menu_kind=it["kind"], menu_param=it["param"],
                             menu_id=it["id"]))

    meta = dict(command_table="0x%08x" % table, found_by=how,
                handler_table="0x%08x" % handler, slots=slots, walked_slots=walked,
                lookup_function="0x%08x" % look["function"] if look["function"] else None,
                bound_from_code=look["bound"],
                handler_table_in_pool=look["handler_literal"] is not None,
                prefix_before_bound="%02X" % look["prefix"] if look["prefix"] else None,
                flag_fields=dict(zip(("read_len", "set_min", "set_max"), fields)) if fields else None,
                flag_tests=["0x%x" % t for t in look["flag_tests"]],
                commands=len({r["cmd"] for r in rows}),
                entries=sum(1 for r in rows if r["kind"] != "menu"),
                menu_lookup=menu and menu["lookup"], menu_table=menu and menu["table"],
                menu_max_item=menu and menu["max_item"],
                menu_kinds=menu and dict(collections.Counter(
                    i["kind"] for i in menu["items"])))
    return meta, rows


# ------------------------------------------------------- 1A 05 SET menu

def read_menu(img: Image, set_handler: int):
    """Read the table behind 1A 05, the SET-menu items.

    The 1A 05 set handler passes the two BCD bytes of the item number to a
    lookup that converts them to binary, rejects 0 and anything above a
    bound, and indexes a table of 4-byte entries by number - 1. Each entry
    is {u8 param, u8 kind, u16 id}: the handler sends kind 0 to one routine
    (a stored setting, identified by id) and kind 1 to another (an item with
    its own code); any other kind is answered NG. The lookup's bound is the
    highest item the firmware can accept, which is what the guides' "highest
    documented 1A 05 index" should be compared with. Same shape on all four
    radios; found here by following the handler's first call rather than
    by address.
    """
    if not img.has(set_handler, 4):
        return None
    _, end = function_bounds(img, set_handler + 4)
    words = [(pc, img.u32(pc)) for pc in range(set_handler, end, 4)]
    calls = [bl_target(w, pc) for pc, w in words]
    calls = [c for c in calls if c]
    if not calls:
        return None
    look = calls[0]
    _, lend = function_bounds(img, look + 4)
    lw = [(pc, img.u32(pc)) for pc in range(look, lend, 4)]
    maxitem = None
    movw = {}
    for i, (pc, w) in enumerate(lw[:-1]):
        m = movw_imm(w)
        if m:
            movw[m[0]] = m[1]
        # The bound is an immediate when ARM can encode it (352 on the
        # IC-9700 1.40) and a movw'd register otherwise (342, 386, 310).
        c = cmp_imm(w)
        if c is None:
            r = cmp_reg(w)
            c = (r[0], movw[r[1]]) if r and r[1] in movw else None
        b = bcond(lw[i + 1][1])
        if c and c[1] >= 0x40 and b in (COND_HI, COND_CS):
            maxitem = c[1] if b == COND_HI else c[1] - 1
            break
    tables = {img.u32(l) for l in (ldr_lit(w, pc) for pc, w in lw) if l and img.has(l, 4)}
    hl = {img.u32(l) for l in (ldr_lit(w, pc) for pc, w in words) if l and img.has(l, 4)}
    common = [t for t in tables & hl if img.has(t, 4)]
    if maxitem is None or len(common) != 1:
        return dict(lookup="0x%08x" % look, max_item=maxitem, table=None, items=[])
    t = common[0]
    items = []
    for n in range(1, maxitem + 1):
        param, kind, ident = struct.unpack_from("<BBH", img.b, t + 4 * (n - 1) - img.base)
        items.append(dict(item="%04d" % n, kind=kind, param=param, id=ident))
    return dict(lookup="0x%08x" % look, max_item=maxitem, table="0x%08x" % t, items=items)


# ---------------------------------------------------------------- releases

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


def history(images, radio, base=LOAD):
    per = {}
    metas = {}
    for spec in images:
        label, path = spec.split("=", 1) if "=" in spec else (label_for(spec), spec)
        meta, rows = read_tables(Image(open(path, "rb").read(), base), radio)
        metas[label] = meta
        per[label] = {(r["cmd"], r["sub"], r["item"], r["kind"]): r for r in rows}
    order = sorted(per, key=version_key)
    newest = order[-1]
    keys = sorted({k for v in per.values() for k in v},
                  key=lambda k: (k[0], k[3] not in ("none", "fallback"), k[1], k[2]))
    out = []
    for k in keys:
        have = [l for l in order if k in per[l]]
        row = dict(per[have[-1]][k])
        row.update(first=have[0], last=have[-1], releases=len(have),
                   gaps=",".join(l for l in order[order.index(have[0]):order.index(have[-1]) + 1]
                                 if k not in per[l]))
        row["newest"] = have[-1] if have[-1] == newest else have[-1] + " (absent in %s)" % newest
        out.append(row)
    return dict(releases=[dict(label=l, **metas[l]) for l in order]), out


# ------------------------------------------------------------------ output

def emit(meta, rows, fmt):
    if fmt == "json":
        json.dump(dict(meta=meta, entries=rows), sys.stdout, indent=1)
        print()
        return
    for line in json.dumps(meta, indent=None).splitlines():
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
    h = sp.add_parser("history", help="several releases of one radio")
    h.add_argument("images", nargs="+")
    for p in (d, h):
        p.add_argument("--radio", choices=RADIOS)
        p.add_argument("--format", choices=("csv", "json"), default="csv")
        p.add_argument("--base", type=lambda s: int(s, 0), default=LOAD)
    a = ap.parse_args(argv)
    if a.mode == "dump":
        meta, rows = read_tables(Image(open(a.image, "rb").read(), a.base), a.radio)
    else:
        meta, rows = history(a.images, a.radio, a.base)
    emit(meta, rows, a.format)


if __name__ == "__main__":
    main()
