"""Generate a reviewable SEO overlay from the exact current Netlify index.html.

Never writes in place or deploys. Fails if the source already has a canonical or
JSON-LD so a developer change is not overwritten accidentally.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path
from xml.etree import ElementTree as ET

CANONICAL = "https://kavrixdigital.netlify.app/"
BRAND = {
    "@context": "https://schema.org",
    "@type": "Organization",
    "name": "Kavrix Digital",
    "url": CANONICAL,
    "sameAs": [
        "https://kavrixdigital-creator.github.io/",
        "https://github.com/kavrixdigital-creator",
    ],
}


def patch_html(source: str) -> str:
    if source.count("</head>") != 1 or not re.search(r"<title>\s*Kavrix Digital\b", source, re.I):
        raise ValueError("Unexpected source; inspect exact current deploy before patching")
    if re.search(r"<link\b[^>]*\brel=[\"']canonical[\"']", source, re.I):
        raise ValueError("Canonical already exists; compare developer changes")
    if re.search(r"<script\b[^>]*\btype=[\"']application/ld\+json[\"']", source, re.I):
        raise ValueError("JSON-LD already exists; compare developer changes")
    snippet = (
        '<link rel="canonical" href="' + CANONICAL + '">'
        '<script type="application/ld+json">'
        + json.dumps(BRAND, separators=(",", ":"), ensure_ascii=False).replace("<", "\\u003c")
        + '</script>'
    )
    return source.replace("</head>", snippet + "</head>", 1)


def build(source_path: Path, output_dir: Path) -> dict:
    if source_path.resolve() == (output_dir / "index.html").resolve():
        raise ValueError("Output must differ from input")
    source_bytes = source_path.read_bytes()
    source = source_bytes.decode("utf-8")
    patched = patch_html(source)
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "index.html").write_text(patched, encoding="utf-8")
    (output_dir / "robots.txt").write_text(
        "User-agent: *\nAllow: /\nSitemap: " + CANONICAL + "sitemap.xml\n", encoding="utf-8"
    )
    sitemap = '<?xml version="1.0" encoding="UTF-8"?>\n'
    sitemap += '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>'
    sitemap += CANONICAL + '</loc></url></urlset>\n'
    ET.fromstring(sitemap)
    (output_dir / "sitemap.xml").write_text(sitemap, encoding="utf-8")
    manifest = {
        "source_sha256": hashlib.sha256(source_bytes).hexdigest(),
        "patched_sha256": hashlib.sha256(patched.encode()).hexdigest(),
        "canonical": CANONICAL,
        "production_deployed": False,
    }
    (output_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Usage: python3 patch.py EXACT_CURRENT_INDEX.html OUTPUT_DIRECTORY")
    print(json.dumps(build(Path(sys.argv[1]), Path(sys.argv[2])), indent=2))
