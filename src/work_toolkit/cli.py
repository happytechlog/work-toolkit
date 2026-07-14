"""Command-line interface for Work Toolkit."""

from __future__ import annotations

import argparse
from pathlib import Path

from work_toolkit.image_compress import OUTPUT_FORMATS, compress_image
from work_toolkit.image_convert import convert_to_webp
from work_toolkit.image_resize import image_files_in, resize_image


class OutputSelectionCancelled(Exception):
    """Raised when the user declines to choose an output path."""


def positive_integer(value: str) -> int:
    """Convert a command-line value into a strictly positive integer."""
    return _integer_in_range(value, minimum=1, error_message="must be greater than zero")


def quality_percentage(value: str) -> int:
    """Convert a command-line value into a WebP quality percentage."""
    return _integer_in_range(value, minimum=0, maximum=100)


def compression_quality(value: str) -> int:
    """Convert a command-line value into a perceptual compression quality."""
    return _integer_in_range(value, minimum=1, maximum=100)


def palette_colors(value: str) -> int:
    """Convert a command-line value into a valid PNG palette size."""
    return _integer_in_range(value, minimum=2, maximum=256)


def _integer_in_range(
    value: str,
    *,
    minimum: int,
    maximum: int | None = None,
    error_message: str | None = None,
) -> int:
    """Convert *value* to an integer constrained to an inclusive range."""
    try:
        integer = int(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError("must be an integer") from error
    if integer < minimum or (maximum is not None and integer > maximum):
        if error_message is None:
            error_message = (
                f"must be between {minimum} and {maximum}"
                if maximum is not None
                else f"must be at least {minimum}"
            )
        raise argparse.ArgumentTypeError(error_message)
    return integer


def choose_output_path(output: Path, *, input_func=input) -> Path:
    """Return an output path, confirming before an existing file is replaced."""
    candidate = output
    while candidate.exists():
        try:
            response = input_func(f"{candidate} already exists. Overwrite it? [y/N]: ")
        except EOFError as error:
            raise OutputSelectionCancelled from error

        if response.strip().lower() in {"y", "yes"}:
            return candidate

        try:
            replacement = input_func("New output path (leave blank to cancel): ").strip()
        except EOFError as error:
            raise OutputSelectionCancelled from error
        if not replacement:
            raise OutputSelectionCancelled
        candidate = Path(replacement)

    return candidate


def _select_output_or_cancel(output: Path) -> Path | None:
    """Select an output path, reporting a user cancellation when needed."""
    try:
        return choose_output_path(output)
    except OutputSelectionCancelled:
        print("Cancelled.")
        return None


def _run_resize(args: argparse.Namespace, parser: argparse.ArgumentParser) -> None:
    """Run the resize command from parsed arguments."""
    if args.width is None and args.height is None:
        parser.error("resize requires --width, --height, or both")

    if args.directory:
        _run_directory_resize(args, parser)
        return

    output = _select_output_or_cancel(args.output)
    if output is None:
        return

    try:
        output_size = resize_image(
            args.input,
            output,
            width=args.width,
            height=args.height,
            allow_upscale=args.allow_upscale,
        )
    except (FileNotFoundError, OSError) as error:
        parser.error(f"could not resize image: {error}")
    print(f"Saved {output} ({output_size[0]}x{output_size[1]})")


def _run_directory_resize(args: argparse.Namespace, parser: argparse.ArgumentParser) -> None:
    """Resize every supported image below an input directory."""
    try:
        sources = image_files_in(args.input)
    except FileNotFoundError as error:
        parser.error(f"could not resize images: {error}")

    if not sources:
        parser.error(f"could not resize images: no image files found in {args.input}")

    saved_count = 0
    for source in sources:
        output = args.output / source.relative_to(args.input)
        selected_output = _select_output_or_cancel(output)
        if selected_output is None:
            return
        try:
            resize_image(
                source,
                selected_output,
                width=args.width,
                height=args.height,
                allow_upscale=args.allow_upscale,
            )
        except OSError as error:
            parser.error(f"could not resize image {source}: {error}")
        saved_count += 1

    print(f"Saved {saved_count} image(s) to {args.output}")


def _run_webp_conversion(
    args: argparse.Namespace, parser: argparse.ArgumentParser
) -> None:
    """Run the WebP conversion command from parsed arguments."""
    output = _select_output_or_cancel(args.output)
    if output is None:
        return

    try:
        convert_to_webp(
            args.input,
            output,
            quality=args.quality,
            lossless=args.lossless,
        )
    except (FileNotFoundError, OSError, ValueError) as error:
        parser.error(f"could not convert image: {error}")
    print(f"Saved {output}")


def _run_compression(args: argparse.Namespace, parser: argparse.ArgumentParser) -> None:
    """Run local image compression from parsed arguments."""
    if args.directory:
        _run_directory_compression(args, parser)
        return

    output = _select_output_or_cancel(args.output)
    if output is None:
        return

    try:
        input_size, output_size = compress_image(
            args.input, output, quality=args.quality, colors=args.colors
        )
    except (FileNotFoundError, OSError, ValueError) as error:
        parser.error(f"could not compress image: {error}")

    print(f"Saved {output} ({_compression_summary(input_size, output_size)})")


def _run_directory_compression(
    args: argparse.Namespace, parser: argparse.ArgumentParser
) -> None:
    """Compress supported images below an input directory."""
    try:
        sources = [
            source
            for source in image_files_in(args.input)
            if source.suffix.lower() in OUTPUT_FORMATS
        ]
    except FileNotFoundError as error:
        parser.error(f"could not compress images: {error}")

    if not sources:
        parser.error(
            f"could not compress images: no PNG, JPEG, or WebP files found in {args.input}"
        )

    input_total = 0
    output_total = 0
    for source in sources:
        output = args.output / source.relative_to(args.input)
        selected_output = _select_output_or_cancel(output)
        if selected_output is None:
            return
        try:
            input_size, output_size = compress_image(
                source,
                selected_output,
                quality=args.quality,
                colors=args.colors,
            )
        except (OSError, ValueError) as error:
            parser.error(f"could not compress image {source}: {error}")
        input_total += input_size
        output_total += output_size

    print(
        f"Saved {len(sources)} image(s) to {args.output} "
        f"({_compression_summary(input_total, output_total)})"
    )


def _compression_summary(input_size: int, output_size: int) -> str:
    """Return the human-readable size summary used by compression commands."""
    reduction = 0 if input_size == 0 else (1 - output_size / input_size) * 100
    return f"{input_size} B -> {output_size} B, {reduction:.1f}% reduction"


def build_parser() -> argparse.ArgumentParser:
    """Build the top-level command parser and its tool subcommands."""
    parser = argparse.ArgumentParser(prog="work-toolkit")
    subcommands = parser.add_subparsers(dest="command", required=True)

    resize_parser = subcommands.add_parser("resize", help="Resize an image file.")
    resize_parser.add_argument("input", type=Path, help="Source image or directory path.")
    resize_parser.add_argument("output", type=Path, help="Destination image or directory path.")
    resize_parser.add_argument(
        "--width", type=positive_integer, help="Maximum output width in pixels."
    )
    resize_parser.add_argument(
        "--height", type=positive_integer, help="Maximum output height in pixels."
    )
    resize_parser.add_argument(
        "--allow-upscale",
        action="store_true",
        help="Allow output dimensions to exceed the source image dimensions.",
    )
    resize_parser.add_argument(
        "--directory",
        action="store_true",
        help=(
            "Resize every image under INPUT into OUTPUT, preserving file names "
            "and subdirectories."
        ),
    )
    resize_parser.set_defaults(handler=_run_resize)

    webp_parser = subcommands.add_parser(
        "convert-webp", help="Convert an image file to WebP."
    )
    webp_parser.add_argument("input", type=Path, help="Source image path.")
    webp_parser.add_argument("output", type=Path, help="Destination .webp path.")
    webp_parser.add_argument(
        "--quality",
        type=quality_percentage,
        default=80,
        help="Lossy WebP quality from 0 to 100 (default: 80).",
    )
    webp_parser.add_argument(
        "--lossless", action="store_true", help="Use lossless WebP encoding."
    )
    webp_parser.set_defaults(handler=_run_webp_conversion)

    compress_parser = subcommands.add_parser(
        "compress", help="Compress an image locally without an external API."
    )
    compress_parser.add_argument("input", type=Path, help="Source image path.")
    compress_parser.add_argument(
        "output",
        type=Path,
        help="Destination .png, .jpg, .jpeg, or .webp path.",
    )
    compress_parser.add_argument(
        "--quality",
        type=compression_quality,
        default=85,
        help="JPEG/WebP quality from 1 to 100 (default: 85).",
    )
    compress_parser.add_argument(
        "--colors",
        type=palette_colors,
        default=256,
        help="Maximum PNG palette colors from 2 to 256 (default: 256).",
    )
    compress_parser.add_argument(
        "--directory",
        action="store_true",
        help=(
            "Compress PNG, JPEG, and WebP files below INPUT into OUTPUT, "
            "preserving file names and subdirectories."
        ),
    )
    compress_parser.set_defaults(handler=_run_compression)
    return parser


def main() -> None:
    """Parse CLI arguments and dispatch to the selected tool."""
    parser = build_parser()
    args = parser.parse_args()
    args.handler(args, parser)
