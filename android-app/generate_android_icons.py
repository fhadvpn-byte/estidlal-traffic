# -*- coding: utf-8 -*-
"""توليد أيقونات أندرويد من شعار استدلال الكحلي."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent
RES = ROOT / "app" / "src" / "main" / "res"
NAVY = (15, 37, 55, 255)
DENSITIES = {
    "mdpi": 48,
    "hdpi": 72,
    "xhdpi": 96,
    "xxhdpi": 144,
    "xxxhdpi": 192,
}
FOREGROUND = {
    "mdpi": 108,
    "hdpi": 162,
    "xhdpi": 216,
    "xxhdpi": 324,
    "xxxhdpi": 432,
}


def find_logo() -> Path:
    candidates = [
        REPO / "logo.png",
        REPO / "assets" / "app_icon.png",
        REPO / "logo.png.jpeg",
        REPO / "static" / "app_icon.png",
        REPO / "static" / "icon-512.png",
    ]
    for path in candidates:
        if path.is_file():
            return path
    raise FileNotFoundError("لم يُعثر على شعار التطبيق لتوليد أيقونات أندرويد.")


def square_logo(source: Image.Image, size: int, round_mask: bool = False) -> Image.Image:
    canvas = Image.new("RGBA", (size, size), NAVY)
    fitted = source.convert("RGBA")
    fitted.thumbnail((int(size * 0.86), int(size * 0.86)), Image.Resampling.LANCZOS)
    left = (size - fitted.width) // 2
    top = (size - fitted.height) // 2
    canvas.paste(fitted, (left, top), fitted)
    if not round_mask:
        return canvas
    mask = Image.new("L", (size, size), 0)
    draw = ImageDraw.Draw(mask)
    draw.ellipse((0, 0, size - 1, size - 1), fill=255)
    rounded = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    rounded.paste(canvas, (0, 0), mask)
    return rounded


def save_png(image: Image.Image, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path, format="PNG")


def main() -> None:
    logo_path = find_logo()
    with Image.open(logo_path) as raw:
        logo = raw.convert("RGBA")
        logo.load()

    splash = square_logo(logo, 512)
    save_png(splash, RES / "drawable" / "estidlal_splash_logo.png")

    for density, size in DENSITIES.items():
        folder = RES / f"mipmap-{density}"
        save_png(square_logo(logo, size), folder / "ic_launcher.png")
        save_png(square_logo(logo, size, round_mask=True), folder / "ic_launcher_round.png")
        fg_size = FOREGROUND[density]
        save_png(square_logo(logo, fg_size), folder / "ic_launcher_foreground.png")
        save_png(Image.new("RGBA", (fg_size, fg_size), NAVY), folder / "ic_launcher_background.png")

    print(f"generated icons from {logo_path}")


if __name__ == "__main__":
    main()
