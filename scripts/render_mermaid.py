#!/usr/bin/env python3
"""Render Mermaid source to PNG and optionally copy it to the macOS clipboard."""

from __future__ import annotations

import argparse
import html
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile


CHROME_CANDIDATES = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/usr/bin/google-chrome",
    "/usr/bin/google-chrome-stable",
    "/usr/bin/chromium",
    "/usr/bin/chromium-browser",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="Mermaid .mmd file, or - for stdin")
    parser.add_argument("output", help="Destination PNG path")
    parser.add_argument("--clipboard", action="store_true", help="Copy PNG to macOS clipboard")
    parser.add_argument(
        "--theme",
        choices=["default", "neutral", "dark", "forest", "base"],
        default="base",
    )
    parser.add_argument("--background", default="#ffffff", help="CSS background color")
    parser.add_argument("--width", type=int, default=2400, help="Viewport width in pixels")
    parser.add_argument("--height", type=int, default=3600, help="Viewport height in pixels")
    parser.add_argument("--scale", type=float, default=2.0, help="mmdc render scale")
    return parser.parse_args()


def read_source(input_arg: str) -> str:
    if input_arg == "-":
        source = sys.stdin.read()
    else:
        source = Path(input_arg).expanduser().read_text(encoding="utf-8")
    source = source.strip()
    if source.startswith("```mermaid") and source.endswith("```"):
        source = source[len("```mermaid") : -3].strip()
    if not source:
        raise ValueError("Mermaid source is empty")
    return source


def find_chrome() -> str | None:
    for candidate in CHROME_CANDIDATES:
        if Path(candidate).is_file():
            return candidate
    for command in ("google-chrome", "chromium", "chromium-browser", "msedge"):
        resolved = shutil.which(command)
        if resolved:
            return resolved
    return None


def render_with_mmdc(source_path: Path, output_path: Path, args: argparse.Namespace) -> bool:
    mmdc = shutil.which("mmdc")
    if not mmdc:
        return False
    command = [
        mmdc,
        "-i",
        str(source_path),
        "-o",
        str(output_path),
        "-t",
        args.theme,
        "-b",
        args.background,
        "-w",
        str(args.width),
        "-s",
        str(args.scale),
    ]
    subprocess.run(command, check=True)
    return True


def html_document(source: str, args: argparse.Namespace) -> str:
    escaped_source = html.escape(source)
    return f"""<!doctype html>
<html lang=\"zh-CN\">
<head>
  <meta charset=\"utf-8\">
  <style>
    html, body {{ margin: 0; background: {args.background}; }}
    body {{ padding: 48px; font-family: -apple-system, BlinkMacSystemFont, \"PingFang SC\", \"Microsoft YaHei\", sans-serif; }}
    #diagram {{ width: {max(320, args.width - 160)}px; margin: 0 auto; }}
    #diagram svg {{ width: 100% !important; height: auto !important; display: block; }}
  </style>
</head>
<body>
  <div id=\"diagram\" class=\"mermaid\">{escaped_source}</div>
  <script type=\"module\">
    import mermaid from \"https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs\";
    try {{
      mermaid.initialize({{
        startOnLoad: false,
        theme: {args.theme!r},
        flowchart: {{ htmlLabels: true, curve: \"basis\", nodeSpacing: 28, rankSpacing: 48 }}
      }});
      await mermaid.run({{ querySelector: \"#diagram\" }});
      document.documentElement.dataset.mermaidRendered = \"true\";
    }} catch (error) {{
      document.documentElement.dataset.mermaidError = String(error);
      document.body.textContent = \"MERMAID_RENDER_ERROR: \" + String(error);
    }}
  </script>
</body>
</html>
"""


def chrome_base_command(chrome: str, args: argparse.Namespace) -> list[str]:
    return [
        chrome,
        "--headless=new",
        "--disable-gpu",
        "--no-first-run",
        "--no-default-browser-check",
        "--allow-file-access-from-files",
        "--incognito",
        "--disable-extensions",
        "--virtual-time-budget=10000",
        f"--window-size={args.width},{args.height}",
    ]


def render_with_chrome(source: str, output_path: Path, args: argparse.Namespace) -> None:
    chrome = find_chrome()
    if not chrome:
        raise RuntimeError("Neither mmdc nor Chrome/Chromium is installed")

    with tempfile.TemporaryDirectory(prefix="mermaid-to-png-") as temp_dir_string:
        temp_dir = Path(temp_dir_string)
        html_path = temp_dir / "diagram.html"
        html_path.write_text(html_document(source, args), encoding="utf-8")
        url = html_path.resolve().as_uri()

        screenshot_command = chrome_base_command(chrome, args) + [
            f"--screenshot={output_path}",
            url,
        ]
        try:
            screenshot = subprocess.run(
                screenshot_command,
                text=True,
                capture_output=True,
                check=False,
                timeout=40,
            )
        except subprocess.TimeoutExpired as error:
            raise RuntimeError("Chrome Mermaid rendering timed out") from error
        if screenshot.returncode != 0 or not output_path.is_file():
            raise RuntimeError(screenshot.stderr.strip() or "Chrome did not create the PNG")


def crop_whitespace(output_path: Path, background: str, padding: int = 28) -> None:
    try:
        from PIL import Image, ImageChops
    except ImportError:
        return

    with Image.open(output_path) as image:
        image = image.convert("RGB")
        if background.lower() not in ("#ffffff", "white"):
            return
        backdrop = Image.new("RGB", image.size, "white")
        difference = ImageChops.difference(image, backdrop)
        bounding_box = difference.getbbox()
        if not bounding_box:
            raise RuntimeError("Rendered PNG is blank")
        left, top, right, bottom = bounding_box
        left = max(0, left - padding)
        top = max(0, top - padding)
        right = min(image.width, right + padding)
        bottom = min(image.height, bottom + padding)
        image.crop((left, top, right, bottom)).save(output_path, "PNG")


def copy_to_clipboard(output_path: Path) -> None:
    if platform.system() != "Darwin":
        raise RuntimeError("Image clipboard copying is currently supported only on macOS")
    script = f'set the clipboard to (read (POSIX file "{output_path}") as «class PNGf»)' 
    subprocess.run(["osascript", "-e", script], check=True)


def main() -> int:
    args = parse_args()
    if args.width < 320 or args.height < 320:
        raise ValueError("width and height must be at least 320 pixels")
    source = read_source(args.input)
    output_path = Path(args.output).expanduser().resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="mermaid-source-") as temp_dir_string:
        source_path = Path(temp_dir_string) / "diagram.mmd"
        source_path.write_text(source, encoding="utf-8")
        if not render_with_mmdc(source_path, output_path, args):
            render_with_chrome(source, output_path, args)

    crop_whitespace(output_path, args.background)
    if args.clipboard:
        copy_to_clipboard(output_path)

    print(output_path)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as error:
        print(f"error: {error}", file=sys.stderr)
        raise SystemExit(1)
