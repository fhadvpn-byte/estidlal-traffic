# -*- coding: utf-8 -*-
"""تحويل صورة البصمة إلى ختم شفاف جاهز للطباعة على المحضر."""

from __future__ import annotations

import base64
from io import BytesIO

from PIL import Image, ImageFilter, ImageOps


def process_fingerprint_bytes(raw: bytes) -> str:
    image = Image.open(BytesIO(raw))
    image = ImageOps.exif_transpose(image).convert("L")
    image.thumbnail((720, 720))
    cropped = _crop_margins(image)
    cleaned = _adaptive_ink(cropped)
    buffer = BytesIO()
    cleaned.save(buffer, format="PNG")
    encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
    return f"data:image/png;base64,{encoded}"


def _crop_margins(gray: Image.Image) -> Image.Image:
    mask = gray.point(lambda pixel: 0 if pixel < 242 else 255)
    ink = ImageOps.invert(mask)
    box = ink.getbbox()
    if not box:
        return gray
    pad = 10
    left = max(0, box[0] - pad)
    top = max(0, box[1] - pad)
    right = min(gray.width, box[2] + pad)
    bottom = min(gray.height, box[3] + pad)
    if right - left < 8 or bottom - top < 8:
        return gray
    return gray.crop((left, top, right, bottom))


def _adaptive_ink(gray: Image.Image) -> Image.Image:
    radius = max(6, min(gray.size) // 16)
    local = gray.filter(ImageFilter.BoxBlur(radius))
    source = gray.load()
    average = local.load()
    result = Image.new("RGBA", gray.size, (0, 0, 0, 0))
    pixels = result.load()
    width, height = gray.size
    for y in range(height):
        for x in range(width):
            value = source[x, y]
            threshold = max(0, average[x, y] - 18)
            if value < threshold and value < 210:
                darkness = 255 - value
                alpha = min(255, 90 + int(darkness * 0.7))
                pixels[x, y] = (12, 12, 12, alpha)
    return result
