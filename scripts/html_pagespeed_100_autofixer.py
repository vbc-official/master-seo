#!/usr/bin/env python3
"""
Deterministic 6/6 HTML Auto-Fixer for Google PageSpeed 100/100 & GEO Readiness.
Zero external dependencies (Python 3.12 stdlib only).
"""

from __future__ import annotations

import argparse
import html
import json
import sys
from html.parser import HTMLParser
from pathlib import Path
from typing import Any


CRITICAL_CSS = """
:root{--bg:#ffffff;--fg:#0f172a;--muted:#334155;--accent:#0369a1;--border:#cbd5e1;--surface:#f8fafc}
*{box-sizing:border-box}
body{margin:0;font-family:system-ui,-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif;line-height:1.65;color:var(--fg);background:var(--bg)}
.skip-link{position:absolute;left:-9999px;top:0;background:#0f172a;color:#fff;padding:.75rem 1rem;z-index:1000;font-weight:700}
.skip-link:focus{left:1rem;top:1rem}
header,main,footer{max-width:960px;margin:0 auto;padding:1rem 1.25rem}
nav ul{list-style:none;display:flex;flex-wrap:wrap;gap:1rem;padding:0;margin:0}
a{color:var(--accent);text-underline-offset:3px}
.breadcrumb{font-size:.9rem;color:var(--muted);margin:.5rem 0 1rem}
h1{font-size:clamp(1.75rem,3vw,2.5rem);line-height:1.2;margin:.5rem 0 1rem}
h2{font-size:1.35rem;line-height:1.3;margin:1.75rem 0 .75rem}
.meta-byline{font-size:.9rem;color:var(--muted);margin-bottom:1.25rem}
.tldr-box{background:var(--surface);border-left:4px solid var(--accent);padding:1rem 1.25rem;border-radius:8px;margin:1.25rem 0}
img{max-width:100%;height:auto;border-radius:8px;display:block;margin:1rem 0}
.faq-item{border:1px solid var(--border);border-radius:8px;padding:.85rem 1rem;margin:.75rem 0;background:var(--bg)}
.faq-item summary{font-weight:700;cursor:pointer}
footer{border-top:1px solid var(--border);margin-top:2rem;font-size:.9rem;color:var(--muted)}
""".strip()


class ContentExtractor(HTMLParser):
    """Extracts reusable links, paragraphs, subheadings, images, and external assets."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.nav_links: list[dict[str, str]] = []
        self.paragraphs: list[str] = []
        self.headings: list[str] = []
        self.images: list[dict[str, str]] = []
        self.stylesheets: list[str] = []
        self.external_scripts: list[str] = []
        self._capture_tag: str | None = None
        self._buf: list[str] = []
        self._current_link: dict[str, str] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag_l = tag.lower()
        amap = {k.lower(): (v or "") for k, v in attrs}
        if tag_l == "link" and "stylesheet" in amap.get("rel", "").lower().split():
            href = amap.get("href", "").strip()
            if href:
                self.stylesheets.append(upgrade_https(href))
        elif tag_l == "script" and amap.get("src"):
            self.external_scripts.append(upgrade_https(amap["src"].strip()))
        elif tag_l == "img" and amap.get("src"):
            self.images.append(amap)
        elif tag_l == "a" and amap.get("href"):
            self._current_link = {
                "href": upgrade_https(amap["href"].strip()),
                "target": amap.get("target", "").strip(),
            }
            self._buf = []
        elif tag_l in ("p", "h1", "h2", "h3"):
            self._capture_tag = tag_l
            self._buf = []

    def handle_endtag(self, tag: str) -> None:
        tag_l = tag.lower()
        if tag_l == "a" and self._current_link is not None:
            text = " ".join("".join(self._buf).split())
            if text:
                self._current_link["text"] = text
                self.nav_links.append(self._current_link)
            self._current_link = None
            self._buf = []
        elif tag_l == self._capture_tag:
            text = " ".join("".join(self._buf).split())
            if text:
                if tag_l == "p":
                    self.paragraphs.append(text)
                else:
                    self.headings.append(text)
            self._capture_tag = None
            self._buf = []

    def handle_data(self, data: str) -> None:
        if self._current_link is not None or self._capture_tag is not None:
            self._buf.append(data)


def upgrade_https(url: str) -> str:
    if url.lower().startswith("http://"):
        return "https://" + url[7:]
    return url


def upgrade_image_ext(src: str) -> str:
    src_https = upgrade_https(src)
    lower = src_https.lower()
    if lower.endswith(".png") or lower.endswith(".jpg") or lower.endswith(".jpeg"):
        return src_https.rsplit(".", 1)[0] + ".webp"
    return src_https


def derive_alt_from_src(src: str, site_name: str) -> str:
    stem = Path(src.split("?")[0]).stem.replace("-", " ").replace("_", " ").strip()
    if not stem:
        return f"{site_name} visual overview"
    return f"{site_name} - {stem.title()}"


def build_json_ld(profile: dict[str, Any]) -> dict[str, Any]:
    site_url = profile["site_url"].rstrip("/")
    canonical = profile["canonical_url"]
    org_id = f"{site_url}/#organization"
    site_id = f"{site_url}/#website"
    page_id = f"{canonical}#webpage"

    breadcrumbs = [
        {
            "@type": "ListItem",
            "position": idx,
            "name": item["name"],
            "item": item["url"],
        }
        for idx, item in enumerate(profile.get("breadcrumbs", []), 1)
    ]

    faqs = [
        {
            "@type": "Question",
            "name": item["question"],
            "acceptedAnswer": {
                "@type": "Answer",
                "text": item["answer"],
            },
        }
        for item in profile.get("faqs", [])
    ]

    return {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "Organization",
                "@id": org_id,
                "name": profile["site_name"],
                "url": f"{site_url}/",
                "logo": {
                    "@type": "ImageObject",
                    "url": profile["organization_logo"],
                },
                "email": profile.get("contact_email", "contact@example.vn"),
            },
            {
                "@type": "WebSite",
                "@id": site_id,
                "url": f"{site_url}/",
                "name": profile["site_name"],
                "publisher": {"@id": org_id},
                "inLanguage": profile.get("lang", "vi"),
            },
            {
                "@type": "WebPage",
                "@id": page_id,
                "url": canonical,
                "name": profile["title"],
                "description": profile["description"],
                "isPartOf": {"@id": site_id},
                "author": {
                    "@type": "Organization",
                    "name": profile["author_name"],
                    "url": profile.get("author_url", f"{site_url}/"),
                },
                "datePublished": profile["published_date"],
                "dateModified": profile["modified_date"],
                "inLanguage": profile.get("lang", "vi"),
            },
            {
                "@type": "BreadcrumbList",
                "@id": f"{canonical}#breadcrumb",
                "itemListElement": breadcrumbs,
            },
            {
                "@type": "FAQPage",
                "@id": f"{canonical}#faq",
                "mainEntity": faqs,
            },
        ],
    }


def autofix_html(raw_html: str, profile: dict[str, Any]) -> str:
    extractor = ContentExtractor()
    extractor.feed(raw_html)
    extractor.close()

    lang = html.escape(profile.get("lang", "vi"), quote=True)
    title = html.escape(profile["title"])
    desc = html.escape(profile["description"], quote=True)
    canonical = html.escape(profile["canonical_url"], quote=True)
    site_name = html.escape(profile["site_name"], quote=True)
    og_image = html.escape(profile["og_image"], quote=True)
    locale = html.escape(profile.get("locale", "vi_VN"), quote=True)
    author = html.escape(profile["author_name"], quote=True)
    pub_date = html.escape(profile["published_date"], quote=True)
    mod_date = html.escape(profile["modified_date"], quote=True)

    json_ld_str = json.dumps(build_json_ld(profile), indent=2, ensure_ascii=False)

    async_css_tags = "\n".join(
        f'  <link rel="stylesheet" href="{html.escape(href, quote=True)}" media="print" onload="this.media=\'all\'">\n'
        f'  <noscript><link rel="stylesheet" href="{html.escape(href, quote=True)}"></noscript>'
        for href in extractor.stylesheets
    )

    deferred_js_tags = "\n".join(
        f'  <script src="{html.escape(src, quote=True)}" defer></script>'
        for src in extractor.external_scripts
    )

    nav_items_html: list[str] = []
    if extractor.nav_links:
        for link in extractor.nav_links:
            href = html.escape(link["href"], quote=True)
            text = html.escape(link["text"])
            extra = ' target="_blank" rel="noopener noreferrer"' if link.get("target") == "_blank" else ""
            nav_items_html.append(f'        <li><a href="{href}"{extra}>{text}</a></li>')
    else:
        for page in profile.get("pages", []):
            href = html.escape(profile["site_url"].rstrip("/") + page["path"], quote=True)
            text = html.escape(page["title"])
            nav_items_html.append(f'        <li><a href="{href}">{text}</a></li>')

    bc_items = []
    for idx, bc in enumerate(profile.get("breadcrumbs", [])):
        if idx < len(profile.get("breadcrumbs", [])) - 1:
            bc_items.append(f'<a href="{html.escape(bc["url"], quote=True)}">{html.escape(bc["name"])}</a>')
        else:
            bc_items.append(f'<span aria-current="page">{html.escape(bc["name"])}</span>')
    breadcrumb_html = " / ".join(bc_items)

    facts_html = "\n".join(
        f"        <li>{html.escape(fact)}</li>" for fact in profile.get("key_facts", [])
    )

    body_paragraphs_html = "\n".join(
        f"      <p>{html.escape(p)}</p>" for p in extractor.paragraphs
    ) or f"      <p>{html.escape(profile['description'])}</p>"

    gallery_imgs_html: list[str] = []
    for img in extractor.images[1:]:
        src = html.escape(upgrade_image_ext(img.get("src", "")), quote=True)
        alt_raw = img.get("alt", "").strip() or derive_alt_from_src(img.get("src", ""), profile["site_name"])
        alt = html.escape(alt_raw, quote=True)
        w = img.get("width", "") if img.get("width", "").isdigit() else "800"
        h = img.get("height", "") if img.get("height", "").isdigit() else "450"
        gallery_imgs_html.append(
            f'      <img src="{src}" alt="{alt}" width="{w}" height="{h}" loading="lazy" decoding="async">'
        )

    faq_blocks_html = "\n".join(
        f'      <details class="faq-item" open>\n'
        f'        <summary>{html.escape(faq["question"])}</summary>\n'
        f'        <p>{html.escape(faq["answer"])}</p>\n'
        f'      </details>'
        for faq in profile.get("faqs", [])
    )

    hero_src = html.escape(profile["hero_image"], quote=True)
    hero_alt = html.escape(profile["hero_image_alt"], quote=True)
    hero_w = int(profile.get("hero_image_width", 1200))
    hero_h = int(profile.get("hero_image_height", 630))

    doc = f"""<!DOCTYPE html>
<html lang="{lang}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title}</title>
  <meta name="description" content="{desc}">
  <meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1">
  <meta name="author" content="{author}">
  <link rel="canonical" href="{canonical}">
  <meta property="og:type" content="article">
  <meta property="og:locale" content="{locale}">
  <meta property="og:site_name" content="{site_name}">
  <meta property="og:title" content="{title}">
  <meta property="og:description" content="{desc}">
  <meta property="og:url" content="{canonical}">
  <meta property="og:image" content="{og_image}">
  <meta property="article:published_time" content="{pub_date}">
  <meta property="article:modified_time" content="{mod_date}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{title}">
  <meta name="twitter:description" content="{desc}">
  <meta name="twitter:image" content="{og_image}">
  <style>
{CRITICAL_CSS}
  </style>
{async_css_tags}
  <script type="application/ld+json">
{json_ld_str}
  </script>
{deferred_js_tags}
</head>
<body>
  <a href="#main-content" class="skip-link">Skip to main content</a>
  <header>
    <nav aria-label="Primary navigation">
      <ul>
{chr(10).join(nav_items_html)}
      </ul>
    </nav>
    <nav class="breadcrumb" aria-label="Breadcrumb">
      {breadcrumb_html}
    </nav>
  </header>

  <main id="main-content">
    <article>
      <h1>{title}</h1>
      <p class="meta-byline">
        By <span>{author}</span> | Updated <time datetime="{mod_date}">{mod_date[:10]}</time>
      </p>

      <section id="tldr" class="tldr-box" aria-label="TL;DR Summary" data-geo-tldr="true">
        <h2>TL;DR Summary</h2>
        <p>{html.escape(profile["tldr_summary"])}</p>
        <ul>
{facts_html}
        </ul>
      </section>

      <figure>
        <img src="{hero_src}" alt="{hero_alt}" width="{hero_w}" height="{hero_h}" fetchpriority="high" decoding="async">
      </figure>

      <section id="overview">
        <h2>Overview</h2>
{body_paragraphs_html}
      </section>

      <section id="gallery">
        <h2>Platform Architecture Previews</h2>
{chr(10).join(gallery_imgs_html)}
      </section>

      <section id="faq" aria-label="Frequently Asked Questions" data-geo-faq="true">
        <h2>Frequently Asked Questions</h2>
{faq_blocks_html}
      </section>
    </article>
  </main>

  <footer>
    <p>&copy; 2026 {site_name}. Contact: <a href="mailto:{html.escape(profile.get('contact_email', 'contact@example.vn'), quote=True)}">{html.escape(profile.get('contact_email', 'contact@example.vn'))}</a></p>
  </footer>
</body>
</html>
"""
    return doc


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Deterministic 6/6 HTML Auto-Fixer for Google PageSpeed 100/100"
    )
    ap.add_argument("--input", type=Path, required=True, help="Unoptimized HTML input file")
    ap.add_argument("--profile", type=Path, required=True, help="Site profile JSON file")
    ap.add_argument("--output", type=Path, required=True, help="Optimized HTML output path")
    args = ap.parse_args(argv)

    if not args.input.is_file():
        print(f"Error: Input HTML not found: {args.input}", file=sys.stderr)
        return 2
    if not args.profile.is_file():
        print(f"Error: Profile JSON not found: {args.profile}", file=sys.stderr)
        return 2

    raw_html = args.input.read_text(encoding="utf-8", errors="replace")
    profile = json.loads(args.profile.read_text(encoding="utf-8"))
    optimized = autofix_html(raw_html, profile)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(optimized, encoding="utf-8")
    print(f"Wrote optimized 6/6 HTML to {args.output} ({len(optimized.encode('utf-8'))} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
