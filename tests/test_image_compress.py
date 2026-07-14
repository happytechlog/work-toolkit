"""Tests for local image compression."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image

from work_toolkit.image_compress import compress_image


class ImageCompressionTests(unittest.TestCase):
    def test_compresses_png_with_the_same_dimensions(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "source.png"
            destination = root / "compressed.png"
            image = Image.new("RGB", (128, 128))
            image.putdata([(index % 256, 100, 200) for index in range(128 * 128)])
            image.save(source, compress_level=0)

            input_size, output_size = compress_image(source, destination)

            self.assertEqual(input_size, source.stat().st_size)
            self.assertEqual(output_size, destination.stat().st_size)
            self.assertLess(output_size, input_size)
            with Image.open(destination) as compressed:
                self.assertEqual(compressed.size, (128, 128))

    def test_rejects_an_unsupported_destination_format(self) -> None:
        with TemporaryDirectory() as directory:
            source = Path(directory) / "source.png"
            Image.new("RGB", (1, 1)).save(source)

            with self.assertRaisesRegex(ValueError, r"output must use"):
                compress_image(source, Path(directory) / "compressed.gif")

    def test_png_compression_preserves_transparency(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "source.png"
            destination = root / "compressed.png"
            image = Image.new("RGBA", (2, 1), (10, 20, 30, 0))
            image.putpixel((1, 0), (255, 0, 0, 128))
            image.save(source)

            compress_image(source, destination)

            with Image.open(destination) as compressed:
                self.assertEqual(
                    compressed.convert("RGBA").getpixel((1, 0)), (255, 0, 0, 128)
                )
