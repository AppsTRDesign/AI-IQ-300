"""Pictures (generate_image, stock_photo, screenshots, edited images): the file opens as an image, all of it can be
decoded, its real format matches its name, it has real dimensions and is not one flat colour."""
from __future__ import annotations

from pathlib import Path

from .core import Finding, Result

FORMATS = {".jpg": "JPEG", ".jpeg": "JPEG", ".png": "PNG", ".gif": "GIF", ".webp": "WEBP", ".bmp": "BMP",
           ".tif": "TIFF", ".tiff": "TIFF", ".ico": "ICO"}


def verify(path: Path) -> Result:
    path = Path(path)
    target = path.name
    if not path.is_file():
        return Result.of("image", [Finding("FILE_MISSING", "error", "an image file", "no file",
                                           f"{target} is not on disk")], target=target)
    try:
        from PIL import Image
    except ImportError:
        return Result.of("image", [Finding("IMAGE_NOT_CHECKED", "unverified", "an image", "no Pillow",
                                           "the picture could not be checked (Pillow missing)", False)], target=target)
    try:
        with Image.open(path) as im:
            fmt, (w, h) = im.format, im.size
            im.load()  # decodes every byte: a cut file fails here
            small = im.convert("L").resize((min(w, 64) or 1, min(h, 64) or 1))
            lo, hi = small.getextrema()
    except Exception as e:  # noqa: BLE001 - any Pillow error means the picture is broken
        if path.suffix.lower() in (".avif", ".heic", ".heif", ".svg"):
            return Result.of("image", [Finding("IMAGE_NOT_CHECKED", "unverified", "an image", path.suffix,
                                               f"{target}: this format cannot be opened here", False)], target=target)
        return Result.of("image", [Finding("IMAGE_BROKEN", "error", "an image that opens", str(e)[:120],
                                           f"{target} is not a complete image ({str(e)[:120]})")], target=target)
    findings = []
    want = FORMATS.get(path.suffix.lower())
    if want and fmt and fmt != want:
        findings.append(Finding("IMAGE_WRONG_TYPE", "warning", want, fmt,
                                f"{target} is really {fmt} data under a {path.suffix} name"))
    if w < 8 or h < 8:
        findings.append(Finding("IMAGE_TOO_SMALL", "warning", "at least 8x8 px", f"{w}x{h}",
                                f"{target} is only {w}x{h} px"))
    if hi - lo <= 2:
        findings.append(Finding("IMAGE_BLANK", "warning", "a picture", "one flat colour",
                                f"{target} is one flat colour (blank)"))
    return Result.of("image", findings, facts={"width": w, "height": h, "format": fmt},
                     checked=["opens", "decodes", "dimensions"], target=target)
