import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import tempfile
import unittest
from urllib.parse import urlparse
from xml.etree import ElementTree as ET

from build_candidate import PAGE_FILES, build


ROOT = Path(__file__).resolve().parent
DRAFTS = ROOT.parent / "service-pages"
PUBLIC_FIXTURE = ROOT / "fixtures" / "public-response.html"


class PageFacts(HTMLParser):
    def __init__(self):
        super().__init__()
        self.title = False
        self.titles = []
        self.h1 = 0
        self.canonicals = []
        self.descriptions = []
        self.robots = []
        self.links = []
        self.scripts = []
        self.script = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "title":
            self.title = True
        if tag == "h1":
            self.h1 += 1
        if tag == "link" and a.get("rel") == "canonical":
            self.canonicals.append(a.get("href"))
        if tag == "meta":
            if a.get("name") == "description":
                self.descriptions.append(a.get("content"))
            if a.get("name") == "robots":
                self.robots.append(a.get("content"))
        if tag == "a":
            self.links.append(a.get("href"))
        if tag == "script" and a.get("type") == "application/ld+json":
            self.script = True

    def handle_endtag(self, tag):
        if tag == "title":
            self.title = False
        if tag == "script":
            self.script = False

    def handle_data(self, data):
        if self.title:
            self.titles.append(data)
        if self.script:
            self.scripts.append(data)


class CandidateTests(unittest.TestCase):
    def test_requires_original_for_release_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, "not the original"):
                build(PUBLIC_FIXTURE, DRAFTS, Path(tmp) / "candidate")

    def test_private_preview_has_unique_pages_and_working_local_routes(self):
        source_bytes = PUBLIC_FIXTURE.read_bytes()
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "candidate"
            manifest = build(PUBLIC_FIXTURE, DRAFTS, output, public_fixture=True)
            self.assertEqual(hashlib.sha256(PUBLIC_FIXTURE.read_bytes()).hexdigest(),
                             hashlib.sha256(source_bytes).hexdigest())
            self.assertFalse(manifest["production_ready"])
            self.assertTrue(manifest["public_rendered_fixture"])
            self.assertEqual(len(manifest["pages"]), len(PAGE_FILES))

            sitemap = ET.parse(output / "sitemap.xml")
            urls = [node.text for node in sitemap.findall(".//{*}loc")]
            self.assertEqual(len(urls), 5)
            self.assertEqual(len(set(urls)), 5)

            titles = []
            descriptions = []
            for route in [Path("index.html")] + [Path(p["path"]) for p in manifest["pages"]]:
                html = (output / route).read_text()
                facts = PageFacts()
                facts.feed(html)
                self.assertEqual(facts.h1, 1, route)
                self.assertEqual(len(facts.canonicals), 1, route)
                self.assertEqual(len(facts.descriptions), 1, route)
                self.assertIn("noindex,nofollow", facts.robots, route)
                self.assertIn("mailto:kavrixdigital@gmail.com", " ".join(facts.links), route)
                self.assertTrue(any(link and link.startswith("https://wa.me/") for link in facts.links), route)
                self.assertEqual(len(facts.scripts), 1, route)
                schema = json.loads(facts.scripts[0])
                self.assertEqual(schema["@type"], "Organization" if route == Path("index.html") else "Service")
                self.assertEqual(schema["url"], facts.canonicals[0])
                for href in facts.links:
                    if href and href.startswith("/") and not href.startswith("//"):
                        path = urlparse(href).path.strip("/")
                        self.assertTrue((output / path / "index.html").exists() if path else
                                        (output / "index.html").exists(), href)
                titles.append("".join(facts.titles))
                descriptions.append(facts.descriptions[0])
            self.assertEqual(len(set(titles)), 5)
            self.assertEqual(len(set(descriptions)), 5)
            self.assertIn("@media(max-width:600px)", (output / "home-service-websites" / "index.html").read_text())


if __name__ == "__main__":
    unittest.main()
