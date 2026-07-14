"""Tests for command-line parsing and output-path selection."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from work_toolkit.cli import OutputSelectionCancelled, build_parser, choose_output_path


class ResizeCommandTests(unittest.TestCase):
    def test_parses_a_resize_command(self) -> None:
        arguments = build_parser().parse_args(
            ["resize", "input.jpg", "output.jpg", "--width", "1200"]
        )

        self.assertEqual(arguments.width, 1200)
        self.assertIsNone(arguments.height)

    def test_rejects_non_positive_dimensions(self) -> None:
        with self.assertRaises(SystemExit):
            build_parser().parse_args(
                ["resize", "input.jpg", "output.jpg", "--height", "0"]
            )

    def test_parses_directory_resize_option(self) -> None:
        arguments = build_parser().parse_args(
            ["resize", "input", "output", "--width", "1200", "--directory"]
        )

        self.assertTrue(arguments.directory)


class WebpCommandTests(unittest.TestCase):
    def test_parses_webp_conversion_options(self) -> None:
        arguments = build_parser().parse_args(
            [
                "convert-webp",
                "input.png",
                "output.webp",
                "--quality",
                "90",
                "--lossless",
            ]
        )

        self.assertEqual(arguments.quality, 90)
        self.assertTrue(arguments.lossless)

    def test_rejects_out_of_range_webp_quality(self) -> None:
        with self.assertRaises(SystemExit):
            build_parser().parse_args(
                ["convert-webp", "input.png", "output.webp", "--quality", "101"]
            )


class CompressCommandTests(unittest.TestCase):
    def test_parses_compression_options(self) -> None:
        arguments = build_parser().parse_args(
            ["compress", "input.png", "output.png", "--quality", "90", "--colors", "128"]
        )

        self.assertEqual(arguments.quality, 90)
        self.assertEqual(arguments.colors, 128)

    def test_parses_directory_compression_option(self) -> None:
        arguments = build_parser().parse_args(
            ["compress", "input", "output", "--directory"]
        )

        self.assertTrue(arguments.directory)


class OutputPathTests(unittest.TestCase):
    def test_uses_unused_output_path_without_prompting(self) -> None:
        with TemporaryDirectory() as directory:
            output = Path(directory) / "unused.png"
            self.assertEqual(choose_output_path(output), output)

    def test_overwrites_an_existing_path_after_confirmation(self) -> None:
        with TemporaryDirectory() as directory:
            output = Path(directory) / "existing.png"
            output.touch()

            selected = choose_output_path(output, input_func=lambda _: "yes")

            self.assertEqual(selected, output)

    def test_requests_a_different_path_when_overwrite_is_declined(self) -> None:
        with TemporaryDirectory() as directory:
            output = Path(directory) / "existing.png"
            replacement = Path(directory) / "new.png"
            output.touch()
            responses = iter(["no", str(replacement)])

            selected = choose_output_path(output, input_func=lambda _: next(responses))

            self.assertEqual(selected, replacement)

    def test_blank_replacement_cancels_output_selection(self) -> None:
        with TemporaryDirectory() as directory:
            output = Path(directory) / "existing.png"
            output.touch()
            responses = iter(["no", ""])

            with self.assertRaises(OutputSelectionCancelled):
                choose_output_path(output, input_func=lambda _: next(responses))
