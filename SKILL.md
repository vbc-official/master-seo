---
name: master-seo
description: "6/6 SEO & GEO auditor + auto-optimizer for Google PageSpeed 100/100 (CWV, A11y, Schema, llms.txt) | Kiểm tra & tự động tối ưu SEO, GEO chuẩn 6/6 đạt Google PageSpeed 100/100 Full"
---

# master-seo

> **Language Rule / Quy tắc ngôn ngữ:** Reply in the same language as the user (Vietnamese or English). Keep CLI flags, file paths, Schema.org `@type` names, HTTP header names, and Core Web Vitals metric names (`LCP`, `INP`, `CLS`, `TBT`) in their standard technical form.

## Overview

`master-seo` is a zero-dependency 6/6 SEO, GEO (Generative Engine Optimization), and Google PageSpeed 100/100 audit + auto-optimization suite. It audits local HTML and live URLs (via Google PageSpeed Insights v5 API), deterministically rewrites HTML across all 6 pillars, generates crawl/AI-search/server artifacts (`robots.txt`, `sitemap.xml`, `llms.txt`, `llms-full.txt`, `nginx-pagespeed-100.conf`, `_headers`), and inspects Core Web Vitals asset budgets.

## When to Activate

- Auditing a web page or static site for Google PageSpeed Insights 100/100 readiness (Mobile & Desktop).
- Fixing Core Web Vitals bottlenecks (14KB Critical CSS, render-blocking JS/CSS, LCP `fetchpriority="high"`, CLS image dimensions, `font-display: swap`).
- Upgrading HTML for WCAG 2.2 AA accessibility and strict HTTP security headers.
- Generating full Schema.org `@graph` JSON-LD (`Organization`, `WebSite`, `WebPage`/`Article`, `BreadcrumbList`, `FAQPage`).
- Optimizing pages for AI search citation (Answer-First TL;DR, `llms.txt`, `llms-full.txt`, AI crawler policies in `robots.txt`).

## The 6/6 Pillars Framework

1. **Performance & Core Web Vitals (CWV):** Inline critical CSS <= 14KB, zero blocking JS/CSS, explicit `width`/`height` on all images, `fetchpriority="high"` on LCP hero, `loading="lazy"` on offscreen images, `font-display: swap`, Brotli/Gzip + immutable caching.
2. **Accessibility (WCAG 2.2 AA):** `<html lang>`, zoomable viewport, skip-link, `<main>` landmark, single `<h1>`, image `alt` text, accessible control names.
3. **Best Practices & Security:** HTML5 `<!DOCTYPE html>`, UTF-8 charset, HTTPS-only assets, `rel="noopener noreferrer"` on `target="_blank"`, zero `document.write`, HSTS/CSP/X-Content-Type-Options/X-Frame-Options/Referrer-Policy headers.
4. **Technical & On-Page SEO:** `<title>` (30-65 chars), `<meta name="description">` (110-165 chars), HTTPS canonical, indexable robots meta, Open Graph + Twitter Card tags, `robots.txt` + `sitemap.xml`.
5. **Structured Data & Rich Snippets:** Valid `application/ld+json` with `https://schema.org` `@context` and `@graph` covering `Organization`, `WebSite`, `WebPage`/`Article`, `BreadcrumbList`, and `FAQPage`.
6. **GEO / AI Search Citation Readiness:** Answer-First TL;DR block, visible FAQ section, author + ISO-8601 `<time datetime>` / `article:modified_time`, `llms.txt`, `llms-full.txt`, and AI crawlers allowed in `robots.txt`.

## Workflow & CLI Usage

### 1. Audit an Existing HTML Page (Offline or Live PSI v5)

```bash
# Offline 6/6 audit
python scripts/seo_geo_pagespeed_6x6_auditor.py --input templates/sample-unoptimized-page.html

# Offline 6/6 audit with generated artifacts directory
python scripts/seo_geo_pagespeed_6x6_auditor.py --input out/optimized.html --check-dir out --markdown

# Live Google PageSpeed Insights v5 API check
python scripts/seo_geo_pagespeed_6x6_auditor.py --live-psi https://example.vn --strategy both --json
```

### 2. Auto-Fix HTML to 6/6 Standard

```bash
python scripts/html_pagespeed_100_autofixer.py \
  --input templates/sample-unoptimized-page.html \
  --profile templates/sample-site-profile.json \
  --output out/optimized.html
```

### 3. Generate SEO, GEO & Server Config Artifacts

```bash
node scripts/geo_artifacts_server_config_gen.ts \
  --profile templates/sample-site-profile.json \
  --out-dir out
```

### 4. Inspect Core Web Vitals Asset Budgets

```bash
node scripts/cwv_asset_budget_inspector.js --dir out
```

### 5. One-Command Full Pipeline

- **Linux / macOS:** `bash scripts/run_pagespeed_100.sh templates/sample-unoptimized-page.html templates/sample-site-profile.json out`
- **Windows PowerShell:** `.\scripts\Invoke-SeoGeoPageSpeed100.ps1 -InputHtml .\templates\sample-unoptimized-page.html -ProfileJson .\templates\sample-site-profile.json -OutDir .\out`

## References

- `references/six-pillars-pagespeed-100-playbook.md` - Engineering checklist for achieving 100/100 across all 6 pillars.
- `references/geo-ai-citation-optimization.md` - Answer-First structure, dual-layer JSON-LD, `llms.txt`, and AI crawler policy guide.
