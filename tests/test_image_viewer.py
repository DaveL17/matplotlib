"""
Unit tests for image_viewer.py, which supports the 'View Image...' plugin menu item.

No running Indigo instance is required.
"""
import html
import re
import sys
import tempfile
import unittest
from pathlib import Path

SERVER_PLUGIN_PATH = Path(__file__).parent.parent / "matplotlib.indigoPlugin" / "Contents" / "Server Plugin"
sys.path.insert(0, str(SERVER_PLUGIN_PATH))

import image_viewer  # noqa: E402

_PLUGIN_ID = "com.fogbert.indigoplugin.matplotlib"


class TestImageViewer(unittest.TestCase):
    """Tests for the image list, image lookup, and web page."""

    def setUp(self) -> None:
        """Create an image folder with a file outside it that must never be reachable."""
        temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)
        self.folder = Path(temp_dir.name) / "images"
        self.folder.mkdir()
        (Path(temp_dir.name) / "outside.png").touch()

    def _add(self, *names: str) -> None:
        """Create empty files in the image folder."""
        for name in names:
            (self.folder / name).touch()

    def test_names_are_filtered_and_sorted(self) -> None:
        """Only visible image files are listed, ignoring case when sorting."""
        self._add("b.png", "A.PNG", "c.svg", ".hidden.png", "notes.txt", ".DS_Store")
        (self.folder / "folder.png").mkdir()
        self.assertEqual(image_viewer.get_image_names(str(self.folder)), ["A.PNG", "b.png", "c.svg"])

    def test_unreadable_folder(self) -> None:
        """A folder that doesn't exist gives an empty list."""
        self.assertEqual(image_viewer.get_image_names(str(self.folder / "missing")), [])

    def test_resolve_image(self) -> None:
        """A listed image resolves to its full path, with or without a trailing slash on the folder."""
        self._add("chart.png")
        for folder in (str(self.folder), f"{self.folder}/"):
            self.assertEqual(Path(image_viewer.resolve_image(folder, "chart.png")), self.folder / "chart.png")

    def test_resolve_rejects_other_files(self) -> None:
        """Names that aren't listed images are rejected, including paths leading out of the folder."""
        self._add("chart.png", "notes.txt")
        outside = str(self.folder.parent / "outside.png")
        for name in ("", ".", "missing.png", "notes.txt", "../outside.png", "./chart.png", outside):
            with self.subTest(name=name):
                self.assertIsNone(image_viewer.resolve_image(str(self.folder), name))

    def test_page_escapes_names(self) -> None:
        """Special characters can't break the page, and each option's value is the original file name."""
        names = ["a b.png", "a&b;c.png", "it's.png", 'x"><script>alert(1)</script>.png', "$options.png"]
        page = image_viewer.render_page(names, _PLUGIN_ID)
        self.assertNotIn("<script>alert", page)
        self.assertEqual([html.unescape(value) for value in re.findall(r'<option value="([^"]+)"', page)], names)
        self.assertIn(f'"/message/{_PLUGIN_ID}/view_image_file/"', page)
        self.assertNotIn(" disabled>", page)

    def test_page_without_images(self) -> None:
        """With no images, the page says so and turns off the dropdown list."""
        page = image_viewer.render_page([], _PLUGIN_ID)
        self.assertIn("No images were found", page)
        self.assertEqual(page.count(" disabled>"), 1)
