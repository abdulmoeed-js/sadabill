"""Load and prepare a bill image for the vision model."""

from __future__ import annotations

import base64
import hashlib
import io
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageFilter, ImageOps, ImageStat, UnidentifiedImageError

MAX_LONG_EDGE = 2576   # keep fine print legible without exceeding API image limits
MIN_LONG_EDGE = 1400   # small screenshots are upscaled so digits are not lost
MIN_ACCEPTED_EDGE = 300
MAX_BYTES = 4_500_000  # stay under the 5 MB per-image API limit


class ImageError(ValueError):
    """The file is not a readable image (shown to the user as-is)."""


@dataclass
class PreparedImage:
    sha256: str            # hash of the original bytes: the cache key
    media_type: str
    b64: str
    width: int
    height: int
    sharpness: float       # edge strength; low values suggest blur
    pil: Image.Image       # for display in the app

    @property
    def looks_blurry(self) -> bool:
        return self.sharpness < 4.0

    def content_block(self) -> dict:
        return {
            "type": "image",
            "source": {"type": "base64", "media_type": self.media_type, "data": self.b64},
            "_log_note": f"<bill image sha256={self.sha256[:16]} {self.width}x{self.height}>",
        }


def prepare_image(data: bytes) -> PreparedImage:
    if not data:
        raise ImageError("The file is empty.")
    digest = hashlib.sha256(data).hexdigest()
    try:
        img = Image.open(io.BytesIO(data))
        img.load()
    except (UnidentifiedImageError, OSError) as exc:
        raise ImageError("This file can't be opened as an image. Upload a PNG or JPG photo or scan of the bill.") from exc

    img = ImageOps.exif_transpose(img)
    if img.mode not in ("RGB", "L"):
        img = img.convert("RGB")
    long_edge = max(img.size)
    if long_edge < MIN_ACCEPTED_EDGE:
        raise ImageError(f"The image is too small to read ({img.size[0]}x{img.size[1]} pixels). Use a clearer photo.")

    scale = 1.0
    if long_edge > MAX_LONG_EDGE:
        scale = MAX_LONG_EDGE / long_edge
    elif long_edge < MIN_LONG_EDGE:
        scale = MIN_LONG_EDGE / long_edge
    if scale != 1.0:
        img = img.resize((round(img.size[0] * scale), round(img.size[1] * scale)), Image.LANCZOS)

    gray = img.convert("L")
    sharpness = ImageStat.Stat(gray.filter(ImageFilter.FIND_EDGES)).mean[0]

    quality = 92
    while True:
        buf = io.BytesIO()
        img.convert("RGB").save(buf, format="JPEG", quality=quality)
        if buf.tell() <= MAX_BYTES or quality <= 60:
            break
        quality -= 8
    return PreparedImage(
        sha256=digest,
        media_type="image/jpeg",
        b64=base64.standard_b64encode(buf.getvalue()).decode("ascii"),
        width=img.size[0],
        height=img.size[1],
        sharpness=sharpness,
        pil=img,
    )


def load_image_file(path: Path) -> PreparedImage:
    if not path.exists():
        raise ImageError(f"Bill image not found: {path.name}")
    return prepare_image(path.read_bytes())


IMAGE_SUFFIXES = (".png", ".jpg", ".jpeg", ".webp")


def find_bill_image(folder: Path, bill_id: str) -> Path | None:
    for suffix in IMAGE_SUFFIXES:
        for candidate in (folder / f"{bill_id}{suffix}", folder / f"{bill_id}{suffix.upper()}"):
            if candidate.exists():
                return candidate
    return None
