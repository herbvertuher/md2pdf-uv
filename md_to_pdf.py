#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["markdown", "pypandoc_binary", "typst"]
# ///
"""
Markdown → PDF converter with image support.

Usage:
    uv run md_to_pdf.py              # converts every .md in input/ → output/
    uv run md_to_pdf.py file.md      # single file (PDF is saved next to it)
    uv run md_to_pdf.py file.md -o out.pdf

uv installs the dependencies itself (see the "script" block above).
Pandoc, Typst and the fonts ship inside the wheels, so no system packages are needed.
"""

import argparse
import re
import sys
from html import escape, unescape
from pathlib import Path
from urllib.parse import unquote

import markdown
import pypandoc
import typst


INPUT_DIR = Path("input")
OUTPUT_DIR = Path("output")


# ──────────────────────────────────────────────
# Make image paths absolute and check that every file exists
# ──────────────────────────────────────────────
def resolve_images(html: str, base_dir: Path) -> str:
    def replacer(match):
        prefix, src = match.groups()
        assert not src.startswith(("http://", "https://")), f"Remote images are not supported: {src}"
        img_path = (base_dir / unquote(unescape(src))).resolve()
        assert img_path.is_file(), f"Image not found: {img_path}"
        print(f"  ✓ {img_path.name}")
        return f'{prefix}"{escape(str(img_path))}"'

    # Match <img> tags only: src="..." mentioned in a code sample must not trip the assert
    return re.sub(r'(<img\b[^>]*?\bsrc=)"([^"]*)"', replacer, html)


# ──────────────────────────────────────────────
# Typst styles
# ──────────────────────────────────────────────
TYPST_STYLE = """
#set page(paper: "a4", margin: 2cm, numbering: "1")
#set text(font: "Libertinus Serif", size: 11pt, fill: rgb("#222"))
#set par(leading: 0.7em)
#set table(stroke: 0.5pt + rgb("#ccc"), inset: 0.5em, fill: (_, y) => if y == 0 { rgb("#f0f0f0") })
#show table.cell.where(y: 0): set text(weight: "bold")
#show table: set align(left)
// The more columns, the smaller the text: 10pt for up to 6 columns, 6.5pt for 13 and more
#show table: it => {
  set text(size: calc.clamp(13 - it.columns.len() / 2, 6.5, 10) * 1pt)
  it
}
// Typst never breaks a word without spaces, so a long one would overlap the next cell.
// Break such words after _ / . - etc. If a part is still too wide, hyphenate Cyrillic
// and split anything else at any character.
#show table.cell: it => layout(cell => {
  let room = cell.width - 1em.to-absolute() // minus the left and right inset
  let fits(body) = measure(body).width <= room
  // Shorter words always fit: a character is at most about 1em wide
  let min-chars = int(calc.clamp(room / 1em.to-absolute(), 1, 200))
  show regex("\\S{" + str(min-chars) + ",}"): word => context if fits(word) { word } else {
    for part in word.text.matches(regex("[^_/.,:=-]*[_/.,:=-]?")).map(m => m.text) {
      if fits(part) { part }
      else if part.contains(regex("^[А-Яа-яІіЇїЄєҐґ'’]+$")) { text(lang: "uk", hyphenate: true, part) }
      else { part.clusters().join(sym.zws) }
      sym.zws
    }
  }
  it
})
#show figure: set block(breakable: true)
#show heading: set block(above: 1.4em, below: 0.8em)
#show raw.where(block: true): it => block(
  width: 100%, fill: rgb("#f5f5f5"), inset: 10pt, stroke: (left: 3pt + rgb("#ccc")), it,
)
#show quote.where(block: true): it => block(
  inset: (left: 12pt, y: 4pt), stroke: (left: 3pt + rgb("#aaa")), text(fill: rgb("#555"), it.body),
)
// Render links to missing anchors as plain text instead of failing
#show link: it => if type(it.dest) == label and query(it.dest).len() == 0 { it.body } else {
  text(fill: rgb("#0366d6"), it)
}
#let horizontalrule = line(length: 100%, stroke: 0.5pt + rgb("#ddd"))
"""


# ──────────────────────────────────────────────
# Convert a single file
# ──────────────────────────────────────────────
def md_to_pdf(md_path: Path, pdf_path: Path):
    print(f"\n📄 {md_path.name}  →  {pdf_path}")

    md_text = md_path.read_text(encoding="utf-8")

    extensions = ["tables", "fenced_code", "toc"]
    try:
        extensions.append("nl2br")
        body = markdown.markdown(md_text, extensions=extensions)
    except Exception:
        extensions.remove("nl2br")
        body = markdown.markdown(md_text, extensions=extensions)

    body = resolve_images(body, md_path.parent)
    source = TYPST_STYLE + pypandoc.convert_text(body, "typst", format="html")

    pdf_path.parent.mkdir(parents=True, exist_ok=True)

    # root="/" lets Typst read images by absolute path
    pdf_path.write_bytes(typst.compile(source.encode(), root="/"))
    print("  ✅ Saved")


# ──────────────────────────────────────────────
# Batch mode: input/ → output/
# ──────────────────────────────────────────────
def batch():
    if not INPUT_DIR.exists():
        sys.exit(f"Folder '{INPUT_DIR}' not found.")

    md_files = sorted(INPUT_DIR.rglob("*.md"))
    if not md_files:
        sys.exit(f"No .md files found in '{INPUT_DIR}'.")

    print(f"Files found: {len(md_files)}")
    for md_file in md_files:
        rel = md_file.relative_to(INPUT_DIR)
        pdf_path = OUTPUT_DIR / rel.with_suffix(".pdf")
        md_to_pdf(md_file, pdf_path)

    print(f"\nDone! PDFs are in '{OUTPUT_DIR}'")


# ──────────────────────────────────────────────
# CLI
# ──────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(
        description="Convert Markdown to PDF (with image support).",
        epilog=(
            "No arguments:    converts every .md in input/ → output/\n"
            "With arguments:  uv run md_to_pdf.py file.md [-o out.pdf]"
        ),
        formatter_class=argparse.RawTextHelpFormatter,
    )
    parser.add_argument("input", nargs="*", help=".md file(s) to convert")
    parser.add_argument("-o", "--output", help="Output PDF path (single input file only)")
    args = parser.parse_args()

    if not args.input:
        # default mode: input/ → output/
        batch()
        return

    if args.output and len(args.input) > 1:
        sys.exit("Option -o supports a single input file only.")

    for path_str in args.input:
        md_file = Path(path_str).resolve()
        if not md_file.exists():
            print(f"[!] Not found: {md_file}", file=sys.stderr)
            continue
        if args.output:
            pdf_path = Path(args.output)
        else:
            pdf_path = md_file.with_suffix(".pdf")
        md_to_pdf(md_file, pdf_path)


if __name__ == "__main__":
    main()