"""Build a private, reversible Kavrix preview from the current one-file source.

Never writes to Netlify. A public rendered HTML response is allowed only for a
clearly labelled integration smoke test; it is not the authoritative deploy.
"""

from __future__ import annotations

import argparse
from html import escape
import hashlib
import json
from pathlib import Path
import re
from xml.etree import ElementTree as ET

from patch import BRAND, CANONICAL, build as build_home

PAGE_FILES = (
    "business-websites-pakistan.md",
    "home-service-websites.md",
    "whatsapp-enquiry-automation.md",
    "technical-seo-website-care.md",
)
ORIGIN = CANONICAL.rstrip("/")
NAV = (
    ("Business websites", "/business-websites-pakistan/"),
    ("Home-service websites", "/home-service-websites/"),
    ("WhatsApp workflows", "/whatsapp-enquiry-automation/"),
    ("Technical SEO", "/technical-seo-website-care/"),
)
SUPPLEMENTAL_CSS = """
<style>
.svc-page{padding:64px 0 88px;max-width:860px}
.svc-page h1{font-size:clamp(2rem,5vw,3.5rem);line-height:1.15}
.svc-page h2{margin-top:2.2rem;font-size:clamp(1.4rem,3vw,2rem)}
.svc-page h3{margin-top:1.6rem}
.svc-page p,.svc-page li{color:var(--muted);max-width:72ch}
.svc-page li{margin:.45rem 0}
.svc-page a{color:var(--cyan);text-underline-offset:3px}
.svc-links{display:flex;gap:.65rem;flex-wrap:wrap;padding:20px 0}
.svc-links a{display:inline-flex;padding:.55rem .85rem;border:1px solid var(--line);
border-radius:999px;text-decoration:none;color:var(--ink);font-size:.9rem}
.svc-links a[aria-current=page]{border-color:var(--cyan)}
@media(max-width:600px){.svc-page{padding:38px 0 64px}.svc-links a{width:100%}}
</style>"""


def metadata_and_body(markdown: str) -> tuple[dict[str, str], str]:
    match = re.match(r"\A---\n(.*?)\n---\n(.*)\Z", markdown, re.S)
    if not match:
        raise ValueError("Missing page metadata")
    meta = dict(line.split(": ", 1) for line in match.group(1).splitlines())
    if set(meta) != {"proposed_slug", "seo_title", "meta_description", "status"}:
        raise ValueError("Unexpected page metadata")
    if not re.fullmatch(r"/[a-z0-9-]+/", meta["proposed_slug"]):
        raise ValueError("Invalid route")
    if meta["status"] != "review-draft":
        raise ValueError("Expected reviewed draft status")
    if len(re.findall(r"^# ", match.group(2), re.M)) != 1:
        raise ValueError("Exactly one H1 required")
    return meta, match.group(2)


def inline(text: str) -> str:
    clean = escape(text)
    clean = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", clean)
    def link(match: re.Match) -> str:
        label, url = match.group(1), match.group(2)
        if not (url.startswith("https://") or url.startswith("mailto:")):
            raise ValueError("Unsupported link scheme")
        return f'<a href="{url}">{label}</a>'
    return re.sub(r"\[([^\]]+)\]\((https://[^)]+|mailto:[^)]+)\)", link, clean)


def render(markdown: str) -> str:
    chunks: list[str] = []
    lines = markdown.splitlines()
    paragraph: list[str] = []
    list_kind: str | None = None

    def flush() -> None:
        nonlocal list_kind
        if paragraph:
            chunks.append("<p>" + inline(" ".join(paragraph)) + "</p>")
            paragraph.clear()
        if list_kind:
            chunks.append(f"</{list_kind}>")
            list_kind = None

    for line in lines + [""]:
        if not line.strip():
            flush()
        elif line.startswith("#"):
            flush()
            match = re.match(r"^(#{1,3}) (.+)$", line)
            if not match:
                raise ValueError("Unsupported heading")
            level = len(match.group(1))
            chunks.append(f"<h{level}>{inline(match.group(2))}</h{level}>")
        elif line.startswith("- ") or re.match(r"^\d+\. ", line):
            if paragraph:
                flush()
            kind = "ul" if line.startswith("- ") else "ol"
            if list_kind != kind:
                flush()
                chunks.append(f"<{kind}>")
                list_kind = kind
            item = line[2:] if kind == "ul" else re.sub(r"^\d+\. ", "", line)
            chunks.append("<li>" + inline(item) + "</li>")
        else:
            if list_kind:
                flush()
            paragraph.append(line.strip())
    return "\n".join(chunks)


def replace_once(source: str, pattern: str, replacement: str) -> str:
    updated, count = re.subn(pattern, lambda _: replacement, source, count=1, flags=re.I | re.S)
    if count != 1:
        raise ValueError("Source metadata/layout differs; inspect developer changes")
    return updated


def page_html(home: str, meta: dict[str, str], body: str) -> str:
    if home.count('<main id="top">') != 1 or home.count("</main>") != 1:
        raise ValueError("Source main layout changed")
    if home.count("id=\"menu\"") != 1 or "kavrixdigital@gmail.com" not in home:
        raise ValueError("Source navigation or contact changed")
    head, remainder = home.split("<body>", 1)
    before_main, after_main = remainder.split('<main id="top">', 1)
    _, after_main = after_main.split("</main>", 1)
    url = ORIGIN + meta["proposed_slug"]
    title = escape(meta["seo_title"], quote=True)
    description = escape(meta["meta_description"], quote=True)
    head = replace_once(head, r"<title>.*?</title>", f"<title>{title}</title>")
    head = replace_once(head, r'<meta\s+name="description"\s+content="[^"]*">', f'<meta name="description" content="{description}">')
    head = replace_once(head, r'<meta\s+property="og:title"\s+content="[^"]*">', f'<meta property="og:title" content="{title}">')
    head = replace_once(head, r'<meta\s+property="og:description"\s+content="[^"]*">', f'<meta property="og:description" content="{description}">')
    head = replace_once(head, r'<link\s+rel="canonical"\s+href="[^"]*">', f'<link rel="canonical" href="{url}">')
    schema = {
        "@context": "https://schema.org",
        "@type": "Service",
        "name": meta["seo_title"].split(" | ")[0],
        "description": meta["meta_description"],
        "url": url,
        "provider": {"@type": "Organization", "name": BRAND["name"], "url": BRAND["url"]},
    }
    schema_tag = '<script type="application/ld+json">' + json.dumps(schema, separators=(",", ":")).replace("<", "\\u003c") + "</script>"
    head = replace_once(head, r'<script\s+type="application/ld\+json">.*?</script>', schema_tag)
    head = head.replace("</head>", SUPPLEMENTAL_CSS + f'<meta property="og:url" content="{url}"><meta name="robots" content="noindex,nofollow"></head>', 1)
    links = "".join(
        f'<a href="{slug}"' + (' aria-current="page"' if slug == meta["proposed_slug"] else "") + f'>{escape(label)}</a>'
        for label, slug in NAV
    )
    navigation = '<nav class="svc-links" aria-label="Service pages"><a href="/">Home</a>' + links + "</nav>"
    return head + "<body>" + before_main + '<main id="top"><article class="wrap svc-page">' + navigation + render(body) + navigation + "</article></main>" + after_main


def build(source_path: Path, drafts_dir: Path, output_dir: Path, public_fixture: bool = False) -> dict:
    source_bytes = source_path.read_bytes()
    source = source_bytes.decode("utf-8")
    rendered_response = "Netlify hosting facts for this site" in source
    if rendered_response and not public_fixture:
        raise ValueError("Rendered public response is not the original uploaded file")
    if source.count("<body>") != 1 or source.count("</head>") != 1:
        raise ValueError("Unexpected one-file source")
    if output_dir.exists() and any(output_dir.iterdir()):
        raise ValueError("Output directory must be empty")
    manifest = build_home(source_path, output_dir)
    home_path = output_dir / "index.html"
    home = home_path.read_text()
    if 'id="navlinks"' not in home or 'class="footer"' not in home:
        raise ValueError("Expected approved navigation/footer missing")
    links = "".join(f'<a href="{slug}">{escape(label)}</a>' for label, slug in NAV)
    home = home.replace("</main>", '<nav class="wrap svc-links" aria-label="Detailed services">' + links + "</nav></main>", 1)
    home = home.replace("</head>", SUPPLEMENTAL_CSS + '<meta name="robots" content="noindex,nofollow"></head>', 1)
    home_path.write_text(home)
    pages = []
    for file_name in PAGE_FILES:
        meta, body = metadata_and_body((drafts_dir / file_name).read_text())
        route = output_dir / meta["proposed_slug"].strip("/") / "index.html"
        route.parent.mkdir(parents=True, exist_ok=False)
        route.write_text(page_html(home, meta, body))
        pages.append({"url": ORIGIN + meta["proposed_slug"], "path": str(route.relative_to(output_dir))})
    sitemap = output_dir / "sitemap.xml"
    root = ET.parse(sitemap).getroot()
    namespace = "http://www.sitemaps.org/schemas/sitemap/0.9"
    for page in pages:
        url = ET.SubElement(root, f"{{{namespace}}}url")
        ET.SubElement(url, f"{{{namespace}}}loc").text = page["url"]
    ET.register_namespace("", namespace)
    ET.ElementTree(root).write(sitemap, encoding="utf-8", xml_declaration=True)
    manifest.update({
        "input_sha256": hashlib.sha256(source_bytes).hexdigest(),
        "public_rendered_fixture": rendered_response,
        "preview_noindex": True,
        "production_ready": False,
        "pages": pages,
        "reason": "Exact uploaded source and developer comparison required before release",
    })
    (output_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("drafts", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--public-fixture", action="store_true", help="preview only; never deploy")
    args = parser.parse_args()
    print(json.dumps(build(args.source, args.drafts, args.output, args.public_fixture), indent=2))
