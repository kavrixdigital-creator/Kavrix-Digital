# Kavrix service-page copy — review draft

These four pages are **content drafts**, not deployed routes. They use only services and contact channels visible on the current agency homepage. Each speaks to a distinct buying situation instead of repeating the same keyword. No client outcomes, ranking guarantees, official Meta integration, pricing or response-time promises are asserted.

| Proposed route | Audience and job | Primary action |
| --- | --- | --- |
| `/business-websites-pakistan/` | Pakistani local services and professional firms needing a credible enquiry path | Discuss a website |
| `/home-service-websites/` | Independent home-service businesses in the US/Canada and other English-speaking markets | Request a scoped website review |
| `/whatsapp-enquiry-automation/` | Businesses with recurring inbound questions and human handoff needs | Map an enquiry workflow |
| `/technical-seo-website-care/` | Existing-site owners needing a measured technical cleanup | Request a focused review |

## Integration hold

1. Recover the exact current Netlify manual-drop source. Compare its SHA-256, header/footer, design tokens, navigation, contact links and any developer edits. Do not rebuild the site from a scraped DOM.
2. Use the current layout and components for these bodies; retain the existing palette, typography, navigation and disclosures. Give each published route its own title, description, H1, canonical and accessible main landmark. Keep all internal links relative and test 200 responses.
3. Add links from the current “What we build” section and relevant page cross-links once routes exist. Add only published canonical URLs to sitemap.xml. Verify no duplicate metadata, no orphan routes and no broken CTA.
4. Review every claim with the founder, especially service capacity, scope, regions and any future case study. Run mobile, accessibility, form/WhatsApp, structured data and crawl checks in a private release candidate before requesting production approval.

The canonical URLs and slugs are **proposed**. The agency's current Netlify URL is the working host, but a final canonical-domain decision must be made before launch. Search Console ownership of the separate GitHub Pages founder portfolio does not cover this host.
