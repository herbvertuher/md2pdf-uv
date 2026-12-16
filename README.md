# md2pdf-uv

Convert Markdown files to PDF with local images embedded. A single Python script that runs with [uv](https://docs.astral.sh/uv/), so there is nothing to install into your project and no system packages are needed.

- **Works from any folder.** Image paths are resolved relative to the Markdown file, so there is no need to copy files around.
- **No silent failures on images.** If a local image is missing, the conversion stops with an error instead of producing a PDF without it.
- **Single file or batch.** Convert specific files, or a whole `input/` folder.

## Requirements

Only [uv](https://docs.astral.sh/uv/getting-started/installation/). On first run it downloads the Python dependencies: `markdown`, `pypandoc_binary` and `typst`. Pandoc, Typst and the fonts are bundled inside these packages, so you do not need `sudo` or any system libraries.

The downloaded packages take about 240 MB in the uv cache.

## Setup

```bash
git clone git@github.com:herbvertuher/md2pdf-uv.git ~/tools/md2pdf-uv
```

Optional alias for `~/.bashrc` or `~/.zshrc`:

```bash
alias md2pdf='uv run ~/tools/md2pdf-uv/md_to_pdf.py'
```

To update, run `git -C ~/tools/md2pdf-uv pull`.

## Usage

```bash
# One file: the PDF is saved next to it
uv run ~/tools/md2pdf-uv/md_to_pdf.py docs/report.md

# Several files
uv run ~/tools/md2pdf-uv/md_to_pdf.py docs/*.md

# Custom output path (single file only)
uv run ~/tools/md2pdf-uv/md_to_pdf.py docs/report.md -o build/report.pdf

# Batch: every .md in ./input goes to ./output, subfolders included
uv run ~/tools/md2pdf-uv/md_to_pdf.py
```

In cron or systemd, use full paths, including the one to `uv`.

## Behavior

| Case | Result |
|---|---|
| Local image is missing | Stops with exit code 1; remaining files are not converted |
| Input `.md` is missing | Prints a warning, skips the file, exit code 0 |
| Image path contains `%20` | Decoded, so `my%20plot.png` finds `my plot.png` |
| Image is an `http(s)` URL | Not supported: stops with exit code 1 |
| Image is larger than the page | Scaled down to fit |
| Link points to a missing anchor | Rendered as plain text |
| PDF already exists | Overwritten |

Tables, fenced code blocks with syntax highlighting and a `[TOC]` marker are supported. Single line breaks are kept. Table headers repeat on every page.

## How it works

Markdown → HTML (Python-Markdown) → Typst markup (Pandoc) → PDF (Typst).

## Styling

Page size, margins, fonts and colors are set in `TYPST_STYLE` inside `md_to_pdf.py`, using [Typst](https://typst.app/docs/) syntax.

The default font is Libertinus Serif, which supports Cyrillic. It is bundled, so the PDF does not depend on the fonts installed on the machine.