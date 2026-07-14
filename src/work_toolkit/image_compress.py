"""Local, quality-focused image compression operations."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from PIL import Image


OUTPUT_FORMATS = {".jpeg": "JPEG", ".jpg": "JPEG", ".png": "PNG", ".webp": "WEBP"}


def compress_image(
    source: Path,
    destination: Path,
    *,
    quality: int = 85,
    colors: int = 256,
) -> tuple[int, int]:
    """Compress *source* into *destination* and return input/output byte sizes.

    The destination extension selects PNG, JPEG, or WebP output. PNG output uses
    an adaptive palette (up to ``colors`` entries) plus maximum lossless DEFLATE
    compression. JPEG and WebP use high-quality perceptual encoding.
    """
    if not source.is_file():
        raise FileNotFoundError(f"source image does not exist: {source}")
    if not 1 <= quality <= 100:
        raise ValueError("quality must be between 1 and 100")
    if not 2 <= colors <= 256:
        raise ValueError("colors must be between 2 and 256")

    image_format = OUTPUT_FORMATS.get(destination.suffix.lower())
    if image_format is None:
        raise ValueError("output must use a .png, .jpg, .jpeg, or .webp filename")

    # Delayed import keeps CLI parsing and non-image utilities dependency-light.
    from PIL import Image

    input_size = source.stat().st_size
    destination.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(source) as image:
        if image_format == "PNG":
            _save_png(image, destination, colors)
        elif image_format == "JPEG":
            _save_jpeg(image, destination, quality)
        else:
            image.save(destination, format="WEBP", quality=quality, method=6)

    return input_size, destination.stat().st_size


def _save_png(image: Image.Image, destination: Path, colors: int) -> None:
    """Save a palette-optimized PNG, retaining transparency when present."""
    from PIL import Image

    has_alpha = "A" in image.getbands() or "transparency" in image.info
    if has_alpha:
        optimized = image.convert("RGBA").quantize(
            colors=colors, method=Image.Quantize.FASTOCTREE
        )
    else:
        optimized = image.convert("RGB").quantize(
            colors=colors, method=Image.Quantize.MEDIANCUT
        )
    optimized.save(destination, format="PNG", optimize=True, compress_level=9)


def _save_jpeg(image: Image.Image, destination: Path, quality: int) -> None:
    """Save a visually high-quality, optimized JPEG."""
    from PIL import Image

    if "A" in image.getbands() or "transparency" in image.info:
        background = image.convert("RGBA")
        flattened = Image.new("RGB", background.size, "white")
        flattened.paste(background, mask=background.getchannel("A"))
        image = flattened
    else:
        image = image.convert("RGB")
    image.save(
        destination,
        format="JPEG",
        quality=quality,
        optimize=True,
        progressive=True,
        subsampling="4:2:0",
    )
