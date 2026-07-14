"""Image format conversion operations."""

from __future__ import annotations

from pathlib import Path


def convert_to_webp(
    source: Path,
    destination: Path,
    *,
    quality: int = 80,
    lossless: bool = False,
) -> None:
    """Convert *source* to a WebP image at *destination*.

    ``quality`` is a value from 0 to 100 for lossy WebP output. ``lossless``
    enables lossless WebP encoding instead.
    """
    if not source.is_file():
        raise FileNotFoundError(f"source image does not exist: {source}")
    if destination.suffix.lower() != ".webp":
        raise ValueError("WebP output must use a .webp filename")
    if not 0 <= quality <= 100:
        raise ValueError("quality must be between 0 and 100")

    # Delayed import keeps CLI parsing and non-image utilities dependency-light.
    from PIL import Image

    destination.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(source) as image:
        image.save(
            destination,
            format="WEBP",
            quality=quality,
            lossless=lossless,
            method=6,
        )
