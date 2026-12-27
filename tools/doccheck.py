#!/usr/bin/env python3
"""Check the documentation for the mistakes that keep coming back.

    python3 tools/doccheck.py [--warnings]

Run it before a commit and before building the PDF. It exits non-zero if it
finds an error; warnings are printed only with --warnings.

Why a script: every check here is something a review has had to catch by hand,
more than once, after a page drifted. In December 2026 that meant private tool
names and run directories reaching the text, links to headings that had been
renamed, "still to fold" notes surviving the fold, and pages written without
the Evidence table the README promises. A reviewer reading 900 pages misses
some of these; a script does not, and it costs nothing to run.

Errors (these should never reach main):
  - provenance: names of private tools, their paths and run directories,
    home-directory paths, or a commit hash given as the state of a branch.
    The docs say how a fact is known by its evidence mark, not by which
    private tool found it.
  - links: a relative link to a file that does not exist, or to a #fragment
    that matches no heading in the target.
  - leftovers: drafting markers such as "Still to fold" or "Build in progress".

Warnings (judgement calls, worth a look):
  - a page under a radio's directory with no "Evidence" heading.

Citations pinned to a commit of a cited repository ("notes/x.md, commit
`2a29126`") are house style, so line numbers stay valid, and are not flagged;
only a hash given as the state of a branch ("main at `...`") is.

Known, accepted exceptions go in tools/doccheck-allow.txt, one per line as
"path:needle", so an exception is a reviewed decision rather than a silenced
check.

What it does not check: whether two pages give the same fact the same evidence
mark. That needs reading, not matching; the Fable reviews do it.
"""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKIP = {"BRIEF.md"}
RADIO_DIRS = {"ic705", "ic7300", "ic7610", "ic9700", "id5100", "id51plus"}

# Case-insensitive patterns. "HV" alone is not here on purpose: the schematics
# use it for high voltage (the IC-7610's IC4361 "HV voltage detector").
PROVENANCE = [
    (r"icom[- ]hv\b", "private tool name"),
    (r"\bhv/src\b", "private tool path"),
    (r"\bprivate/fw\b", "private run directory"),
    (r"\bfw/runs/", "private run directory"),
    (r"/home/\w+", "home-directory path"),
    (r"(?<![\w/])~/(?:wt|git|\.config)\b", "home-directory path"),
    (r"\bmain at `[0-9a-f]{7,40}`", "branch state given as a hash"),
]
LEFTOVERS = [
    r"still to fold",
    r"_build in progress_",
    r"\bTODO\b",
    r"\bFIXME\b",
]

LINK = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
CODE_FENCE = re.compile(r"^\s*(```|~~~)")


def slug(text):
    """The anchor GitHub and pandoc's gfm reader give a heading."""
    text = re.sub(r"`([^`]*)`", r"\1", text)
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = text.strip().lower()
    text = re.sub(r"[^\w\- ]", "", text)
    return text.replace(" ", "-")


def anchors(path, cache={}):
    if path not in cache:
        seen, out, fenced = {}, set(), False
        for line in path.read_text(encoding="utf-8").splitlines():
            if CODE_FENCE.match(line):
                fenced = not fenced
                continue
            m = None if fenced else HEADING.match(line)
            if m:
                base = slug(m.group(2))
                n = seen.get(base, 0)
                seen[base] = n + 1
                out.add(base if n == 0 else f"{base}-{n}")
            out.update(re.findall(r'<a\s+(?:name|id)="([^"]+)"', line))
        cache[path] = out
    return cache[path]


def load_allow():
    allow = set()
    f = ROOT / "tools" / "doccheck-allow.txt"
    if f.exists():
        for line in f.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                allow.add(line)
    return allow


def allowed(allow, rel, text):
    return any(a.split(":", 1)[0] == rel and a.split(":", 1)[1] in text
               for a in allow if ":" in a)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--warnings", action="store_true", help="also print warnings")
    args = ap.parse_args()
    allow = load_allow()
    errors, warnings = [], []

    pages = sorted(p for p in ROOT.rglob("*.md")
                   if "build" not in p.parts and p.name not in SKIP
                   and not any(part.startswith(".") for part in p.relative_to(ROOT).parts))
    for page in pages:
        rel = page.relative_to(ROOT).as_posix()
        text = page.read_text(encoding="utf-8")
        fenced = False
        for n, line in enumerate(text.splitlines(), 1):
            if CODE_FENCE.match(line):
                fenced = not fenced
            where = f"{rel}:{n}"
            for pat, why in PROVENANCE:
                if re.search(pat, line, re.I) and not allowed(allow, rel, line):
                    errors.append(f"{where}: provenance: {why}")
            for pat in LEFTOVERS:
                if re.search(pat, line, re.I) and not allowed(allow, rel, line):
                    errors.append(f"{where}: leftover drafting marker")
            if fenced:
                continue
            for target in LINK.findall(line):
                if re.match(r"[a-z]+:", target) or target.startswith("#") and not target[1:]:
                    continue
                file_part, _, frag = target.partition("#")
                dest = (page.parent / file_part).resolve() if file_part else page
                if not dest.exists():
                    errors.append(f"{where}: link to missing file {file_part}")
                elif frag and dest.suffix == ".md" and frag not in anchors(dest):
                    errors.append(f"{where}: link to missing heading #{frag} in "
                                  f"{dest.relative_to(ROOT).as_posix()}")
        parts = page.relative_to(ROOT).parts
        if (len(parts) == 2 and parts[0] in RADIO_DIRS
                and not re.search(r"^#{1,6}\s+Evidence\b", text, re.M | re.I)):
            warnings.append(f"{rel}: no Evidence heading")

    for e in errors:
        print("ERROR  ", e)
    if args.warnings:
        for w in warnings:
            print("warning", w)
    print(f"{len(pages)} pages: {len(errors)} errors, {len(warnings)} warnings"
          + ("" if args.warnings or not warnings else " (--warnings to list)"))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
