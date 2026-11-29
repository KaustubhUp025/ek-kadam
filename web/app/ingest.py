"""Turn an uploaded photo or PDF into small images for the vision model."""
from __future__ import annotations

import io

from fastapi import HTTPException
from PIL import Image, ImageOps

MAX_SIDE = 1500
MAX_PAGES = 3
MAX_PIXELS = 25_000_000


def _shrink(image: Image.Image) -> bytes:
    image = ImageOps.exif_transpose(image).convert("RGB")
    image.thumbnail((MAX_SIDE, MAX_SIDE))
    out = io.BytesIO()
    image.save(out, "JPEG", quality=88)
    return out.getvalue()


def to_images(data: bytes) -> list[bytes]:
    try:
        if data[:5] == b"%PDF-":
            import fitz  # PyMuPDF

            pages = []
            with fitz.open(stream=data, filetype="pdf") as document:
                for page in list(document)[:MAX_PAGES]:
                    scale = min(2.0, MAX_SIDE / max(page.rect.width, page.rect.height))
                    pixmap = page.get_pixmap(matrix=fitz.Matrix(scale, scale))
                    pages.append(_shrink(Image.open(io.BytesIO(pixmap.tobytes("png")))))
            return pages
        image = Image.open(io.BytesIO(data), formats=["JPEG", "PNG", "WEBP"])
        if image.width * image.height > MAX_PIXELS:   # checked before decoding
            raise ValueError("image too large")
        return [_shrink(image)]
    except Exception as error:  # corrupt or unsupported file
        raise HTTPException(400, "This file could not be read. Use a JPG, PNG or PDF.") from error
