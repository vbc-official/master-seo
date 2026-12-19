# Six Pillars Playbook for Google PageSpeed 100/100 Full

This playbook defines the exact deterministic engineering standards behind the 6/6 Pillars scored by `master-seo`. Passing all 6 pillars at 100/100 guarantees structural readiness for Google Lighthouse / PageSpeed Insights 100/100 across Performance, Accessibility, Best Practices, and SEO, plus Rich Snippets and Generative Engine Optimization (GEO).

## Pillar 1: Performance & Core Web Vitals (CWV)

Google evaluates real-user and lab performance primarily through LCP (<= 2.5s, target <= 1.2s), INP (<= 200ms) / TBT (<= 200ms), and CLS (<= 0.1, target 0.00).

- **Inline Critical CSS (< 14KB):** Place above-the-fold styles inside `<style>` so the first TCP round-trip (14KB) renders the hero immediately without waiting for external CSS.
- **Non-Blocking Stylesheets & Scripts:** Avoid synchronous external `<script>` tags in `<head>` or `<body>`. Use `defer` or `type="module"`. Load non-critical stylesheets asynchronously (`media="print" onload="this.media='all'"` with `<noscript>` fallback).
- **LCP Hero Prioritization:** Mark the primary above-the-fold image with `fetchpriority="high"` and `decoding="async"`, never `loading="lazy"`. Use modern formats (AVIF or WebP).
- **Zero Layout Shift (CLS = 0.00):** Every `<img>` MUST define explicit integer `width` and `height` attributes. Offscreen images use `loading="lazy"`.
- **Font Loading:** Every `@font-face` rule MUST include `font-display: swap` and prefer `.woff2` files.
- **Server Compression & Caching:** Serve Brotli (`br`) and Gzip compression, HTTP/2 or HTTP/3, and `Cache-Control: public, max-age=31536000, immutable` for versioned static assets.

## Pillar 2: Accessibility (WCAG 2.2 AA)

- **Document Language:** Root `<html lang="...">` attribute must be present and valid (e.g., `vi`, `en`).
- **Zoomable Viewport:** `<meta name="viewport" content="width=device-width, initial-scale=1">` MUST NOT disable zoom (`user-scalable=no` or `maximum-scale=1` are prohibited).
- **Keyboard Navigation & Landmarks:** Include a visible-on-focus Skip to Main Content link (`<a href="#main-content" class="skip-link">`), a `<main id="main-content">` landmark, and `<header>` / `<nav>` / `<footer>` regions.
- **Heading Hierarchy:** Exactly one `<h1>` per page. Do not skip heading levels.
- **Image Alternatives & Accessible Controls:** Every `<img>` requires a meaningful non-empty `alt` attribute (or `alt=""` with `aria-hidden="true"` only for decorative assets). Interactive links and buttons must have discernible text or `aria-label`.

## Pillar 3: Best Practices & Security

- **HTML5 Standards:** Start with `<!DOCTYPE html>` and declare `<meta charset="utf-8">` within the first 1024 bytes.
- **HTTPS Everywhere:** Eliminate mixed-content `http://` URLs in `href`, `src`, and `action` attributes.
- **Safe External Tabs:** Any link with `target="_blank"` MUST include `rel="noopener noreferrer"`.
- **No Deprecated / Unsafe APIs:** Never use `document.write()` or synchronous XHR.
- **HTTP Security Headers:** Enforce via `nginx-pagespeed-100.conf` and `_headers`:
  - `Strict-Transport-Security: max-age=63072000; includeSubDomains; preload`
  - `Content-Security-Policy`
  - `X-Content-Type-Options: nosniff`
  - `X-Frame-Options: DENY`
  - `Referrer-Policy: strict-origin-when-cross-origin`
  - `Permissions-Policy`

## Pillar 4: Technical & On-Page SEO

- **Title Tag:** Unique `<title>` between 30 and 65 characters.
- **Meta Description:** Actionable `<meta name="description">` between 110 and 165 characters.
- **Canonical & Indexing:** Explicit `<link rel="canonical" href="https://...">` and `<meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1">`.
- **Social Graph Metadata:** Complete Open Graph (`og:title`, `og:description`, `og:type`, `og:url`, `og:image`) and Twitter Card (`twitter:card`, `twitter:title`, `twitter:description`, `twitter:image`).
- **Crawl Artifacts:** Valid `robots.txt` referencing `Sitemap: https://.../sitemap.xml` and a well-formed `sitemap.xml`.

## Pillar 5: Structured Data & Rich Snippets

- Embed `<script type="application/ld+json">` containing valid JSON with `"@context": "https://schema.org"` and `"@graph"`.
- Include interconnected `@id` entities:
  - `Organization` (brand identity, logo, url)
  - `WebSite` (site-level entity)
  - `WebPage` or `Article` (headline, description, datePublished, dateModified, author)
  - `BreadcrumbList` (navigation hierarchy)
  - `FAQPage` (structured Question / acceptedAnswer items)

## Pillar 6: GEO / AI Search Citation Readiness

- **Answer-First TL;DR Block:** Provide a concise, self-contained summary near the top of `<main>` so LLMs and AI Overviews can extract a direct citation cleanly.
- **Structured Entities & FAQ:** Present verifiable bullet facts and Q&A pairs in semantic HTML (`<section>`, `<dl>` or `<details>`).
- **Author & Freshness Signals:** Expose author attribution (`<meta name="author">` + visible byline) and ISO-8601 publication/modification timestamps (`<time datetime="...">` and `article:modified_time`).
- **AI Discovery Files:** Publish `/llms.txt` (curated index) and `/llms-full.txt` (complete plain-Markdown context) at the site root.
- **AI Crawler Policy:** Explicitly allow reputable AI search and citation crawlers (`GPTBot`, `OAI-SearchBot`, `ClaudeBot`, `PerplexityBot`, `Google-Extended`) in `robots.txt` when public AI visibility is desired.
