"""Tests for image format conversion validation."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from work_toolkit.image_convert import convert_to_webp


class WebpConversionTests(unittest.TestCase):
    def test_requires_a_webp_destination_filename(self) -> None:
        with TemporaryDirectory() as directory:
            source = Path(directory) / "input.png"
            source.touch()

            with self.assertRaisesRegex(ValueError, r"\.webp"):
                convert_to_webp(source, Path(directory) / "output.jpg")
