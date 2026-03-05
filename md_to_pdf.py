#!/usr/bin/env python3
"""
Конвертер Markdown → PDF із підтримкою зображень.

Використання:
    python md_to_pdf.py              # обробляє всі .md з папки input/ → output/
    python md_to_pdf.py file.md      # один файл (PDF поруч із ним)
    python md_to_pdf.py file.md -o out.pdf

Залежності:
    pip install markdown weasyprint
"""

import argparse
import base64
import os
import re
import sys
from pathlib import Path

# На macOS бібліотеки Homebrew (pango, cairo, glib) не потрапляють у dyld-шлях
# автоматично при запуску через standalone Python (uv/pyenv тощо).
# Якщо DYLD_LIBRARY_PATH ще не містить /opt/homebrew/lib — перезапускаємо себе з ним.
if sys.platform == "darwin":
    homebrew_lib = "/opt/homebrew/lib"
    dyld = os.environ.get("DYLD_LIBRARY_PATH", "")
    if homebrew_lib not in dyld.split(":"):
        os.environ["DYLD_LIBRARY_PATH"] = homebrew_lib + (":" + dyld if dyld else "")
        os.execv(sys.executable, [sys.executable] + sys.argv)


INPUT_DIR = Path("input")
OUTPUT_DIR = Path("output")


# ──────────────────────────────────────────────
# Вбудовуємо зображення як base64, щоб PDF їх знайшов
# ──────────────────────────────────────────────
def embed_images(html: str, base_dir: Path) -> str:
    mime_map = {
        "jpg": "jpeg", "jpeg": "jpeg", "png": "png",
        "gif": "gif", "svg": "svg+xml", "webp": "webp",
    }

    def replacer(match):
        src = match.group(1)
        if src.startswith("data:") or src.startswith("http://") or src.startswith("https://"):
            return match.group(0)
        img_path = (base_dir / src).resolve()
        if not img_path.exists():
            print(f"  [!] Зображення не знайдено: {img_path}", file=sys.stderr)
            return match.group(0)
        mime = mime_map.get(img_path.suffix.lower().lstrip("."), "png")
        b64 = base64.b64encode(img_path.read_bytes()).decode()
        print(f"  ✓ {img_path.name}")
        return f'src="data:image/{mime};base64,{b64}"'

    return re.sub(r'src="([^"]*)"', replacer, html)


# ──────────────────────────────────────────────
# HTML-шаблон
# ──────────────────────────────────────────────
HTML_TEMPLATE = """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  body {{
    font-family: "DejaVu Sans", "Liberation Sans", Arial, sans-serif;
    font-size: 13px;
    line-height: 1.6;
    max-width: 800px;
    margin: 40px auto;
    color: #222;
    padding: 0 20px;
  }}
  h1, h2, h3, h4, h5, h6 {{ color: #111; margin-top: 1.4em; margin-bottom: 0.4em; }}
  h1 {{ font-size: 2em; border-bottom: 2px solid #ddd; padding-bottom: 6px; }}
  h2 {{ font-size: 1.5em; border-bottom: 1px solid #eee; padding-bottom: 4px; }}
  code {{
    background: #f5f5f5;
    padding: 2px 5px;
    border-radius: 3px;
    font-family: "DejaVu Sans Mono", "Courier New", monospace;
    font-size: 0.9em;
  }}
  pre {{
    background: #f5f5f5;
    border-left: 4px solid #ccc;
    padding: 12px 16px;
    overflow-x: auto;
    border-radius: 4px;
  }}
  pre code {{ background: none; padding: 0; }}
  blockquote {{
    border-left: 4px solid #aaa;
    margin: 0;
    padding: 4px 16px;
    color: #555;
  }}
  table {{ border-collapse: collapse; width: 100%; margin: 1em 0; }}
  th, td {{ border: 1px solid #ccc; padding: 6px 10px; text-align: left; }}
  th {{ background: #f0f0f0; font-weight: bold; }}
  img {{ max-width: 100%; height: auto; display: block; margin: 1em auto; }}
  a {{ color: #0366d6; }}
  hr {{ border: none; border-top: 1px solid #ddd; margin: 2em 0; }}
</style>
</head>
<body>
{content}
</body>
</html>"""


# ──────────────────────────────────────────────
# Конвертація одного файлу
# ──────────────────────────────────────────────
def md_to_pdf(md_path: Path, pdf_path: Path):
    print(f"\n📄 {md_path.name}  →  {pdf_path}")

    try:
        import markdown
    except ImportError:
        sys.exit("Помилка: pip install markdown")

    md_text = md_path.read_text(encoding="utf-8")

    extensions = ["tables", "fenced_code", "toc"]
    try:
        extensions.append("nl2br")
        body = markdown.markdown(md_text, extensions=extensions)
    except Exception:
        extensions.remove("nl2br")
        body = markdown.markdown(md_text, extensions=extensions)

    html = HTML_TEMPLATE.format(content=body)
    html = embed_images(html, md_path.parent)

    pdf_path.parent.mkdir(parents=True, exist_ok=True)

    try:
        from weasyprint import HTML
        HTML(string=html).write_pdf(str(pdf_path))
        print(f"  ✅ Збережено")
    except ImportError:
        sys.exit("Помилка: pip install weasyprint")


# ──────────────────────────────────────────────
# Пакетна обробка input/ → output/
# ──────────────────────────────────────────────
def batch():
    if not INPUT_DIR.exists():
        sys.exit(f"Папка '{INPUT_DIR}' не знайдена.")

    md_files = sorted(INPUT_DIR.rglob("*.md"))
    if not md_files:
        sys.exit(f"У папці '{INPUT_DIR}' не знайдено .md файлів.")

    print(f"Знайдено файлів: {len(md_files)}")
    for md_file in md_files:
        rel = md_file.relative_to(INPUT_DIR)
        pdf_path = OUTPUT_DIR / rel.with_suffix(".pdf")
        md_to_pdf(md_file, pdf_path)

    print(f"\nГотово! PDF у папці '{OUTPUT_DIR}'")


# ──────────────────────────────────────────────
# CLI
# ──────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(
        description="Конвертує Markdown у PDF (з підтримкою зображень).",
        epilog=(
            "Без аргументів: обробляє всі .md з папки input/ → output/\n"
            "З аргументами:  python md_to_pdf.py file.md [-o out.pdf]"
        ),
        formatter_class=argparse.RawTextHelpFormatter,
    )
    parser.add_argument("input", nargs="*", help=".md файл(и) для конвертації")
    parser.add_argument("-o", "--output", help="Шлях до вихідного PDF (тільки для одного файлу)")
    args = parser.parse_args()

    if not args.input:
        # режим за замовчуванням: input/ → output/
        batch()
        return

    if args.output and len(args.input) > 1:
        sys.exit("Опція -o підтримується лише для одного файлу.")

    for path_str in args.input:
        md_file = Path(path_str).resolve()
        if not md_file.exists():
            print(f"[!] Не знайдено: {md_file}", file=sys.stderr)
            continue
        if args.output:
            pdf_path = Path(args.output)
        else:
            pdf_path = md_file.with_suffix(".pdf")
        md_to_pdf(md_file, pdf_path)


if __name__ == "__main__":
    main()
