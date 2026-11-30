# Isolated Kavrix agency SEO overlay

Target: `https://kavrixdigital.netlify.app/`. On 30 Nov 2026 the live page had a title, description and one H1 but no canonical or JSON-LD; `/robots.txt` and `/sitemap.xml` rendered Netlify's 404. The current Netlify deploy is a manual drop of one `index.html`, without a Git commit or source ZIP. This folder is **not connected to production**.

The patcher takes the **exact current deploy's original index.html** and writes a separate candidate with one canonical and factual Organization JSON-LD, plus robots.txt and a one-URL sitemap. It fails closed if a canonical or JSON-LD already exists. No site design, contact path or client data is intentionally changed.

```sh
cd seo/agency
python3 -m unittest -v test_patch.py
python3 patch.py /path/to/exact-current/index.html /path/to/isolated-candidate
```

Do not treat a Firecrawl-rendered or browser DOM capture as the original deployment file. Before any release, recover the original one-file drop, compare SHA-256 and a visual diff, verify the canonical host decision, inspect developer edits, test the candidate on a private deploy, then obtain production approval. Netlify's manual drop replaces the deployed snapshot; uploading only robots.txt/sitemap.xml would remove the homepage. Keep the original drop for atomic rollback. Search Console ownership of the GitHub Pages founder portfolio does not verify this Netlify property.
