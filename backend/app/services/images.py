"""Validate uploaded images and store them on disk."""

import uuid
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageOps, UnidentifiedImageError

ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}
# Stored copies are downscaled: plenty for reading a receipt, small enough for free-tier storage.
MAX_STORED_SIDE = 2000
JPEG_QUALITY = 85
# Pillow refuses images above twice this size (decompression-bomb protection).
Image.MAX_IMAGE_PIXELS = 40_000_000


class InvalidImageError(Exception):
    pass


def load_image(data: bytes) -> Image.Image:
    """Decode an upload, rejecting anything that is not a real JPEG/PNG/WebP image."""
    try:
        with Image.open(BytesIO(data)) as probe:
            if probe.format not in ALLOWED_FORMATS:
                raise InvalidImageError(f"Unsupported image format: {probe.format}")
            probe.verify()
        image = Image.open(BytesIO(data))
        # Phone photos are often stored sideways with a rotation flag.
        image = ImageOps.exif_transpose(image)
        image.load()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise InvalidImageError("Not a valid image") from exc
    return image


def save_image(image: Image.Image, upload_dir: Path) -> str:
    """Store a re-encoded JPEG copy and return its file name.

    Re-encoding drops all metadata, including EXIF GPS coordinates.
    """
    upload_dir.mkdir(parents=True, exist_ok=True)
    filename = f"{uuid.uuid4().hex}.jpg"
    copy = image.convert("RGB")
    copy.thumbnail((MAX_STORED_SIDE, MAX_STORED_SIDE))
    copy.save(upload_dir / filename, "JPEG", quality=JPEG_QUALITY, optimize=True)
    return filename
