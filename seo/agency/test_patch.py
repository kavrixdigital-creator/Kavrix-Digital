import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

from patch import CANONICAL, build, patch_html


class PatchTests(unittest.TestCase):
    def test_reviewable_output_and_no_in_place_write(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            original = '<!doctype html><html><head><title>Kavrix Digital — Websites</title></head><body><h1>Existing design</h1></body></html>'
            source = root / "current.html"
            source.write_text(original)
            manifest = build(source, root / "candidate")
            self.assertEqual(source.read_text(), original)
            html = (root / "candidate" / "index.html").read_text()
            self.assertEqual(html.count('rel="canonical"'), 1)
            self.assertIn("<h1>Existing design</h1>", html)
            self.assertIn('"@type":"Organization"', html)
            self.assertNotEqual(manifest["source_sha256"], manifest["patched_sha256"])
            sitemap = ET.parse(root / "candidate" / "sitemap.xml")
            self.assertEqual(sitemap.getroot()[0][0].text, CANONICAL)

    def test_conflicts_fail_closed(self):
        title = "<title>Kavrix Digital — Websites</title>"
        with self.assertRaises(ValueError):
            patch_html("<head>" + title + '<link rel="canonical" href="https://example.com/"></head>')
        with self.assertRaises(ValueError):
            patch_html("<head>" + title + '<script type="application/ld+json">{}</script></head>')
        with self.assertRaises(ValueError):
            patch_html("<head><title>Other website</title></head>")


if __name__ == "__main__":
    unittest.main()
