#!/usr/bin/env python3
"""Export the whole documentation set as one A4 PDF.

    python3 tools/build_pdf.py [-o build/icom-docs.pdf]

Why one file rather than a PDF per page: a reader that cannot follow internal
links (many simple PDF viewers) can still use a printed contents page with page
numbers plus full-text search, and that only works if everything is in one
document. Cross-page links are rewritten to in-document anchors anyway, so
viewers that do follow them get working links as a bonus.

How: pandoc turns each page into an HTML fragment; this script prefixes every
id with the page's own id (so the many "Evidence" headings don't collide),
rewrites `other.md#frag` links to `#other-frag`, joins the pages, and has
headless Chromium print it through the DevTools protocol, which is the only
way to get page-number footers and a PDF outline from Chromium. The contents
page needs page numbers that are only known after printing, so it prints
twice: the first pass finds where each page starts, the second fills the
numbers in. The contents page has the same length both times, so the numbers
don't move.

Needs pandoc, chromium, and the Python modules pypdf and websocket-client.
The output is a build product: it is not committed (see .gitignore).
"""
import argparse
import base64
import html
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from datetime import date
from pathlib import Path

import pypdf
import websocket

ROOT = Path(__file__).resolve().parent.parent

# Reading order: the overview first, the shared design next (hardware up to the
# protocols, then tools), then each radio, then the reference lists. BRIEF.md
# is the project's working brief, not documentation, so it is left out.
COMMON = [
    "common/family-overview.md",
    "common/hardware/rza1h.md", "common/hardware/peripheral-map.md",
    "common/hardware/flash-eeprom.md", "common/hardware/debug-access.md",
    "common/hardware/display.md",
    "common/firmware/boot-chain.md", "common/firmware/container-format.md",
    "common/firmware/update-mechanism.md", "common/firmware/memory-map.md",
    "common/firmware/rtos-and-tasks.md", "common/firmware/settings-eeprom.md",
    "common/firmware/sd-card.md", "common/firmware/ui-and-graphics.md",
    "common/firmware/version-history.md", "common/firmware/recheck-coverage.md",
    "common/modding/digital-mode-boundaries.md",
    "common/links/dsp-protocol.md", "common/links/fpga-link.md",
    "common/links/front-panel.md", "common/links/multi-cpu-images.md",
    "common/civ/overview.md", "common/civ/command-reference.md",
    "common/civ/undocumented.md", "common/civ/civ-engine.md",
    "common/civ/rs-ba1.md",
    "common/modding/risks.md", "common/modding/patch-pipeline.md",
    "common/modding/sq6emm.md", "common/modding/homebrew-sdk.md",
    "common/tools/emulators.md", "common/tools/web-panels.md",
    "common/tools/re-workflow.md",
    "common/tools/real-radio-tests.md",
]
RADIO_PAGES = ["README", "hardware", "signal-chain", "firmware", "eeprom", "civ",
               "civ-commands", "front-panel", "backup-and-recovery", "emulator",
               "open-questions"]
RADIOS = ["ic7300", "ic9700", "ic705", "ic7610"]
FIRMWARE_AUDITS = {
    "ic7300": ["firmware-audit", "hardware-reference", "firmware-implementation"],
    "ic7610": ["civ-set-items", "hardware-reference", "firmware-implementation"],
    "ic9700": ["civ-set-items", "hardware-reference", "firmware-implementation"],
    "ic705": ["firmware-architecture", "bi1bif-firmware",
              "hardware-reference", "firmware-implementation"],
}
PARTS = (
    [("Introduction", ["README.md"]),
     ("Common to the family", COMMON)]
    + [(r.upper().replace("IC", "IC-"), [f"{r}/{p}.md" for p in RADIO_PAGES]
        + [f"{r}/{p}.md" for p in FIRMWARE_AUDITS.get(r, [])])
       for r in RADIOS]
    + [("ID-5100", ["id5100/firmware.md"]),
       ("ID-51 PLUS", ["id51plus/firmware.md"]),
       ("Reference", ["GLOSSARY.md", "SOURCES.md"])]
)

# Focused books share the renderer: each is (title, subtitle, parts). A link
# to a page outside the book is left pointing at the page's path, so the
# extract reads cleanly on its own.
BOOKS = {
    "all": ("Icom radios", "Hardware and firmware reference", PARTS),
    "ic9700-civ": ("IC-9700 CI-V", "Every command: framing, the command table and the SET items", [
        ("CI-V on the family", ["common/civ/overview.md"]),
        ("IC-9700", ["ic9700/civ.md", "ic9700/civ-commands.md", "ic9700/civ-set-items.md"]),
        ("Beyond the guide", ["common/civ/undocumented.md", "common/civ/civ-engine.md",
                              "common/civ/command-reference.md"]),
    ]),
}

CSS = """
@page { size: A4; margin: 18mm 15mm 20mm 15mm; }
body { font-family: "DejaVu Sans", sans-serif; font-size: 9.5pt; line-height: 1.4; color: #000; }
h1 { font-size: 17pt; margin: 0 0 6pt; border-bottom: 1px solid #888; padding-bottom: 3pt; }
h2 { font-size: 13pt; margin: 14pt 0 4pt; }
h3 { font-size: 11pt; margin: 10pt 0 3pt; }
h4 { font-size: 10pt; }
h2, h3, h4 { break-after: avoid; }
.page { break-before: page; }
.path { font-family: "DejaVu Sans Mono", monospace; font-size: 8pt; color: #555; margin-bottom: 8pt; }
.part { break-before: page; padding-top: 80mm; text-align: center; }
.part h1 { border: none; font-size: 24pt; }
table { border-collapse: collapse; width: 100%; margin: 6pt 0; font-size: 8pt; }
th, td { border: 1px solid #999; padding: 2pt 4pt; vertical-align: top; text-align: left;
         overflow-wrap: break-word; }
th { background: #e8e8e8; }
tr { break-inside: avoid; }
/* break-word, not anywhere: "anywhere" lets a table squeeze a column of
   addresses or short words down to two letters wide. */
code { font-family: "DejaVu Sans Mono", monospace; font-size: 8pt; overflow-wrap: break-word; }
pre { background: #f3f3f3; padding: 4pt; font-size: 7.5pt; white-space: pre-wrap;
      overflow-wrap: anywhere; break-inside: avoid; }
pre code { font-size: 7.5pt; }
a { color: #0645ad; text-decoration: none; }
blockquote { margin: 4pt 0 4pt 10pt; padding-left: 6pt; border-left: 2px solid #aaa; color: #333; }
.title { text-align: center; padding-top: 60mm; }
.title h1 { border: none; font-size: 22pt; }
.toc { font-size: 9pt; }
.toc .tp { font-weight: bold; margin-top: 6pt; }
.toc .te { display: flex; }
.toc .te a { color: #000; }
.toc .te .dots { flex: 1; border-bottom: 1px dotted #888; margin: 0 4pt 3pt; }
"""


def page_id(rel):
    return re.sub(r"[^a-z0-9]+", "-", rel.lower().removesuffix(".md")).strip("-")


def md_to_html(rel):
    out = subprocess.run(
        ["pandoc", "-f", "gfm", "-t", "html5", "--wrap=none", str(ROOT / rel)],
        check=True, capture_output=True, text=True).stdout
    return out


def first_heading(rel):
    for line in (ROOT / rel).read_text().splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return rel


def rewrite(body, rel, included):
    pid = page_id(rel)
    here = (ROOT / rel).parent

    body = re.sub(r'\bid="([^"]+)"', lambda m: f'id="{pid}--{m.group(1)}"', body)

    def href(m):
        target = html.unescape(m.group(1))
        if re.match(r"[a-z]+:", target):
            return m.group(0)
        if target.startswith("#"):
            return f'href="#{pid}--{target[1:]}"'
        path, _, frag = target.partition("#")
        dest = os.path.relpath((here / path).resolve(), ROOT)
        if dest in included:
            tid = page_id(dest)
            return f'href="#{tid}--{frag}"' if frag else f'href="#{tid}"'
        return 'data-dead=""'  # a file outside the PDF (a script, BRIEF.md): keep the text only
    body = re.sub(r'href="([^"]*)"', href, body)
    body = re.sub(r'<a data-dead="">(.*?)</a>', r"\1", body, flags=re.S)
    return f'<section class="page" id="{pid}">\n<div class="path">{rel}</div>\n{body}\n</section>\n'


def build_html(pages_html, toc_numbers, commit, book):
    title, subtitle, parts = book
    toc = ['<section class="page toc" id="contents"><h1>Contents</h1>']
    for part, pages in parts:
        toc.append(f'<div class="tp">{html.escape(part)}</div>')
        for rel in pages:
            n = toc_numbers.get(rel, "000")
            toc.append(f'<div class="te"><a href="#{page_id(rel)}">'
                       f'{html.escape(first_heading(rel))}</a><span class="dots"></span>'
                       f'<span>{n}</span></div>')
    toc.append("</section>")
    out = [f"<!doctype html><html lang='en-GB'><head><meta charset='utf-8'>"
           f"<title>{html.escape(title)}: {html.escape(subtitle.lower())}</title>"
           f"<style>{CSS}</style></head><body>",
           f"<section class='title'><h1>{html.escape(title)}</h1>"
           f"<p>{html.escape(subtitle)}</p>"
           f"<p>Exported {date.today().isoformat()} from revision {commit}</p></section>",
           "\n".join(toc)]
    for part, pages in parts:
        out.append(f"<section class='part'><h1>{html.escape(part)}</h1></section>")
        out.extend(pages_html[rel] for rel in pages)
    out.append("</body></html>")
    return "\n".join(out)


class Chromium:
    def __init__(self):
        self.profile = tempfile.mkdtemp(prefix="pdf-chromium-")
        s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
        self.proc = subprocess.Popen(
            ["chromium", "--headless=new", "--disable-gpu", "--no-first-run",
             f"--remote-debugging-port={port}", f"--user-data-dir={self.profile}",
             "about:blank"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(100):
            try:
                tabs = json.load(urllib.request.urlopen(f"http://127.0.0.1:{port}/json"))
                ws = next(t["webSocketDebuggerUrl"] for t in tabs if t["type"] == "page")
                break
            except Exception:
                time.sleep(0.1)
        else:
            self.close()
            sys.exit("chromium did not start")
        self.ws = websocket.create_connection(ws, timeout=300, suppress_origin=True)
        self.n = 0

    def call(self, method, **params):
        self.n += 1
        self.ws.send(json.dumps({"id": self.n, "method": method, "params": params}))
        while True:
            msg = json.loads(self.ws.recv())
            if msg.get("id") == self.n:
                if "error" in msg:
                    raise RuntimeError(f"{method}: {msg['error']}")
                return msg["result"]

    def print_pdf(self, html_path, pdf_path):
        self.call("Page.enable")
        self.call("Page.navigate", url=html_path.as_uri())
        for _ in range(600):
            if self.call("Runtime.evaluate", expression="document.readyState")["result"]["value"] == "complete":
                break
            time.sleep(0.1)
        footer = ("<div style='font-size:7pt;width:100%;text-align:center;color:#555'>"
                  "<span class='pageNumber'></span></div>")
        r = self.call("Page.printToPDF", preferCSSPageSize=True, printBackground=True,
                      displayHeaderFooter=True, headerTemplate="<span></span>",
                      footerTemplate=footer, generateDocumentOutline=True,
                      generateTaggedPDF=True)
        pdf_path.write_bytes(base64.b64decode(r["data"]))

    def close(self):
        try:
            self.proc.terminate(); self.proc.wait(10)
        finally:
            shutil.rmtree(self.profile, ignore_errors=True)


def find_starts(pdf_path, order):
    """Map each page file to the PDF page its section starts on. Every page
    starts on a fresh sheet with its path printed under the title, so look for
    that path on successive sheets, in reading order."""
    reader = pypdf.PdfReader(str(pdf_path))
    texts = [(p.extract_text() or "") for p in reader.pages]
    starts, i = {}, 0
    for rel in order:
        while i < len(texts) and rel not in texts[i][:400]:
            i += 1
        if i == len(texts):
            sys.exit(f"could not find the start of {rel} in the PDF")
        starts[rel] = i + 1
    return starts, len(texts)


def compact(pdf_path):
    """Rewrite the PDF keeping only what its pages reference. Chromium's output
    carries a large amount of unreferenced data: on 8 Dec 2026 the 853-page
    build was 30.6 MiB, over the 30 MiB limit for sending it to a phone, and
    8.8 MB after this pass, with identical text, bookmarks and links. A
    ghostscript re-distil was tried first and took over eight minutes."""
    w = pypdf.PdfWriter()
    w.append(str(pdf_path))
    w.compress_identical_objects(remove_identicals=True, remove_orphans=True)
    tmp = pdf_path.with_suffix(".compact.pdf")
    with open(tmp, "wb") as f:
        w.write(f)
    tmp.replace(pdf_path)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--book", choices=sorted(BOOKS), default="all")
    ap.add_argument("-o", "--output")
    args = ap.parse_args()
    book = BOOKS[args.book]
    if not args.output:
        args.output = str(ROOT / "build" / ("icom-docs.pdf" if args.book == "all"
                                            else f"{args.book}.pdf"))

    order = [rel for _, pages in book[2] for rel in pages]
    missing = [r for r in order if not (ROOT / r).exists()]
    if missing:
        sys.exit(f"missing pages: {missing}")
    unlisted = sorted(str(p.relative_to(ROOT)) for p in ROOT.rglob("*.md")
                      if ".git" not in p.parts and "build" not in p.parts
                      and str(p.relative_to(ROOT)) not in order
                      and p.name != "BRIEF.md")
    if unlisted and args.book == "all":
        print(f"note: not in the reading order, left out: {unlisted}", file=sys.stderr)

    commit = subprocess.run(["git", "-C", str(ROOT), "describe", "--always", "--dirty"],
                            capture_output=True, text=True).stdout.strip() or "unknown"
    included = set(order)
    pages_html = {rel: rewrite(md_to_html(rel), rel, included) for rel in order}

    out = Path(args.output).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="pdf-build-"))
    chrome = Chromium()
    try:
        htm = work / "docs.html"
        htm.write_text(build_html(pages_html, {}, commit, book))
        chrome.print_pdf(htm, work / "pass1.pdf")
        starts, _ = find_starts(work / "pass1.pdf", order)
        htm.write_text(build_html(pages_html, starts, commit, book))
        chrome.print_pdf(htm, out)
        check, total = find_starts(out, order)
        if check != starts:
            moved = [r for r in order if check[r] != starts[r]]
            sys.exit(f"contents page numbers moved between passes: {moved[:5]}")
    finally:
        chrome.close()
        shutil.rmtree(work, ignore_errors=True)
    compact(out)
    print(f"{out}: {total} pages, {len(order)} documents, revision {commit}")


if __name__ == "__main__":
    main()
