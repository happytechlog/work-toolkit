"""Image resizing operations, independent of the command-line interface."""

from __future__ import annotations

from pathlib import Path


IMAGE_SUFFIXES = {
    ".avif",
    ".bmp",
    ".gif",
    ".ico",
    ".jpeg",
    ".jpg",
    ".png",
    ".tif",
    ".tiff",
    ".webp",
}


def resize_image(
    source: Path,
    destination: Path,
    *,
    width: int | None = None,
    height: int | None = None,
    allow_upscale: bool = False,
) -> tuple[int, int]:
    """Resize *source* into *destination* and return the saved dimensions.

    Supplying one dimension preserves the original aspect ratio. Supplying both
    fits the image within those dimensions without cropping or distortion.
    """
    if width is None and height is None:
        raise ValueError("width or height is required")
    if width is not None and width <= 0:
        raise ValueError("width must be positive")
    if height is not None and height <= 0:
        raise ValueError("height must be positive")
    if not source.is_file():
        raise FileNotFoundError(f"source image does not exist: {source}")

    # Pillow is imported here so size-calculation helpers remain usable without
    # installing the image-processing dependency.
    from PIL import Image

    with Image.open(source) as image:
        target_size = _target_size(image.size, width, height, allow_upscale)
        resized = image.resize(target_size, Image.Resampling.LANCZOS)
        destination.parent.mkdir(parents=True, exist_ok=True)
        resized.save(destination)
    return target_size


def image_files_in(directory: Path) -> list[Path]:
    """Return image files below *directory*, in a stable order."""
    if not directory.is_dir():
        raise FileNotFoundError(f"source directory does not exist: {directory}")
    return sorted(
        (path for path in directory.rglob("*") if path.is_file() and path.suffix.lower() in IMAGE_SUFFIXES),
        key=lambda path: str(path),
    )


def _target_size(
    original_size: tuple[int, int],
    width: int | None,
    height: int | None,
    allow_upscale: bool,
) -> tuple[int, int]:
    """Calculate an aspect-ratio-preserving target size."""
    original_width, original_height = original_size
    width_scale = width / original_width if width is not None else float("inf")
    height_scale = height / original_height if height is not None else float("inf")
    scale = min(width_scale, height_scale)

    if not allow_upscale:
        scale = min(scale, 1)

    return (
        max(1, round(original_width * scale)),
        max(1, round(original_height * scale)),
    )
