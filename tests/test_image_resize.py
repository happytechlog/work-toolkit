"""Tests for image resizing dimension calculations."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from work_toolkit.image_resize import _target_size, image_files_in


class TargetSizeTests(unittest.TestCase):
    def test_width_preserves_aspect_ratio(self) -> None:
        self.assertEqual(_target_size((1600, 800), 400, None, False), (400, 200))

    def test_bounding_box_preserves_aspect_ratio(self) -> None:
        self.assertEqual(_target_size((1600, 800), 500, 500, False), (500, 250))

    def test_resize_does_not_upscale_by_default(self) -> None:
        self.assertEqual(_target_size((400, 200), 800, None, False), (400, 200))

    def test_resize_can_upscale(self) -> None:
        self.assertEqual(_target_size((400, 200), 800, None, True), (800, 400))


class ImageFilesInTests(unittest.TestCase):
    def test_finds_supported_images_recursively(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            nested = root / "nested"
            nested.mkdir()
            (root / "one.JPG").touch()
            (nested / "two.png").touch()
            (root / "notes.txt").touch()

            self.assertCountEqual(
                image_files_in(root), [root / "one.JPG", nested / "two.png"]
            )
