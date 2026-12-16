# md2pdf-uv

Convert Markdown files to PDF with local images embedded. A single Python script that runs with [uv](https://docs.astral.sh/uv/), so there is nothing to install into your project.

- **Works from any folder.** Image paths are resolved relative to the Markdown file, so there is no need to copy files around.
- **No silent failures on images.** If a local image is missing, the conversion stops with an error instead of producing a PDF without it.
- **Single file or batch.** Convert specific files, or a whole `input/` folder.

## Requirements

[uv](https://docs.astral.sh/uv/getting-started/installation/) installs the Python dependencies (`markdown`, `weasyprint`) on first run. [WeasyPrint](https://weasyprint.org/) also needs Pango and at least one font on the system.

macOS (Apple Silicon):

```bash
brew install uv weasyprint
```

Ubuntu:

```bash
sudo apt install -y libpango-1.0-0 libpangoft2-1.0-0 libharfbuzz-subset0 fonts-dejavu-core
```

Amazon Linux 2023:

```bash
sudo dnf install -y pango dejavu-sans-fonts dejavu-sans-mono-fonts
```

Do not skip the fonts on servers: without any fonts installed, WeasyPrint can crash.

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
| Image is an `http(s)` URL | Not embedded by the script; WeasyPrint downloads it |
| PDF already exists | Overwritten |

Tables, fenced code blocks and a `[TOC]` marker are supported. Single line breaks are kept. Code is not syntax-highlighted.

## Styling

The CSS is in `HTML_TEMPLATE` inside `md_to_pdf.py`. Braces are doubled there (`{{ }}`) because the template goes through `str.format`.

The first font in the list is DejaVu Sans. If it is missing, another font is used and page breaks may shift. For the same layout on macOS and Linux, install it on both (`brew install --cask font-dejavu` on macOS).