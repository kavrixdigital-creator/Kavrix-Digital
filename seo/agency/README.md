# Isolated Kavrix agency SEO overlay

Target: `https://kavrixdigital.netlify.app/`. On 30 Nov 2026 the live page had a title, description and one H1 but no canonical or JSON-LD; `/robots.txt` and `/sitemap.xml` rendered Netlify's 404. The current Netlify deploy is a manual drop of one `index.html`, without a linked Git commit or source ZIP. This folder is **not connected to production**.

The patcher takes the **exact current deploy's original index.html** and writes a separate candidate with one canonical and factual Organization JSON-LD, plus robots.txt and a one-URL sitemap. It fails closed if a canonical or JSON-LD already exists. No site design, contact path or client data is intentionally changed.

The separate `build_candidate.py` harness integrates the four existing Markdown service-page drafts into the current one-file layout, inheriting its header, footer, styles and menu behavior. It adds scoped page styles and cross-links. Each page gets a unique title, description, canonical and factual Service JSON-LD. The generated five-URL sitemap is for review until the routes are actually published. Every preview page has `noindex,nofollow` and the manifest says `production_ready: false`.

For a **preview-only** smoke test, `fixtures/public-response.html` records a public HTML response, which Netlify may have transformed. The builder rejects this fixture unless `--public-fixture` is supplied. This path never establishes a releasable source:

```sh
python3 -m unittest -v test_patch.py test_candidate.py
python3 build_candidate.py fixtures/public-response.html ../service-pages preview-candidate --public-fixture
```

For an original file downloaded from the exact deployed ZIP, omit `--public-fixture`, inspect the manifest hash and candidate diff, and test privately. Do not deploy generated preview files as-is: their noindex rule is deliberate and final release requires a separate checked removal after approval.

## Recover the authoritative source

The published deploy ID is `6aecd872f8ff2ccfbe4d970a` for Netlify project `kavrixdigital`. On that successful deploy's detail page, use Netlify's **Download** control to download the entire deploy ZIP, or use the Deploy file browser to download `index.html`. Netlify's documented file API can also return the original uploaded bytes with its raw media type; the connected Netlify tools here expose deployment metadata but not that file/download action. Record the retrieved file SHA-256 and keep the original ZIP for rollback. Do not treat a Firecrawl-rendered or browser DOM capture as the uploaded source.

```sh
cd seo/agency
python3 -m unittest -v test_patch.py
python3 patch.py /path/to/exact-current/index.html /path/to/isolated-candidate
```

Before any release, compare the source hash and developer changes, verify the canonical host decision, inspect the generated diff and test the complete candidate on a private deploy. Netlify's manual drop replaces the deployed snapshot; uploading only robots.txt/sitemap.xml would remove the homepage. Keep the original drop for atomic rollback. Search Console ownership of the GitHub Pages founder portfolio does not verify this Netlify property.

Netlify reference: [download an individual file or full deploy](https://docs.netlify.com/deploy/manage-deploys/manage-deploys-overview/#download-a-deploy).
