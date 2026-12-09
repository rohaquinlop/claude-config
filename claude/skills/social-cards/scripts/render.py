"""Render each `<section class="slide">` of an HTML page to a PNG, and all slides to one PDF.

The page reads its size from the CSS variables `--w` and `--h`, which this script sets.
If `--data` is given, the token `DATA_PLACEHOLDER` in the page is replaced with the file's JSON.
"""

import argparse
from pathlib import Path

from playwright.sync_api import sync_playwright


def parse_size(value: str) -> tuple[int, int]:
    width, height = value.lower().split("x")
    return int(width), int(height)


def build_page(html: Path, data: Path | None, width: int, height: int) -> str:
    text = html.read_text(encoding="utf-8")
    if data is not None:
        text = text.replace("DATA_PLACEHOLDER", data.read_text(encoding="utf-8"))
    size_css = f"<style>:root {{ --w: {width}px; --h: {height}px; }}</style>"
    return text.replace("</head>", f"{size_css}\n</head>", 1)


def render(html: Path, out: Path, prefix: str, data: Path | None, width: int, height: int) -> list[Path]:
    out.mkdir(parents=True, exist_ok=True)
    built = html.with_name(f".{html.stem}.build.html")
    built.write_text(build_page(html, data, width, height), encoding="utf-8")
    written: list[Path] = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": width, "height": height})
            page.goto(built.as_uri())
            page.wait_for_load_state("networkidle")
            page.evaluate("document.fonts.ready")
            slides = page.locator("section.slide")
            for i in range(slides.count()):
                png = out / f"{prefix}-{i + 1}.png"
                slides.nth(i).screenshot(path=str(png))
                written.append(png)
            pdf = out / f"{prefix}-carousel.pdf"
            page.pdf(path=str(pdf), width=f"{width}px", height=f"{height}px", print_background=True)
            written.append(pdf)
            browser.close()
    finally:
        built.unlink(missing_ok=True)
    return written


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("html", type=Path)
    parser.add_argument("--size", default="1080x1080", help="WIDTHxHEIGHT in px")
    parser.add_argument("--data", type=Path, default=None, help="JSON file that replaces DATA_PLACEHOLDER")
    parser.add_argument("--out", type=Path, default=None, help="output folder (default: next to the HTML)")
    parser.add_argument("--prefix", default="card")
    args = parser.parse_args()
    width, height = parse_size(args.size)
    html = args.html.resolve()
    for path in render(html, args.out or html.parent, args.prefix, args.data, width, height):
        print(path)


if __name__ == "__main__":
    main()
